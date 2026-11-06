"""S-8: la dirección de correo no se escribe entera en los logs.

Un log de Railway lo leen más manos que la base de datos y se conserva sin la
política de borrado de la cuenta. El destinatario sale enmascarado (`a***@dominio`):
se sigue pudiendo seguir un envío concreto por el dominio y el asunto.
"""

from __future__ import annotations

import logging

import pytest

from app.services import email as email_svc

DIRECCION = "persona.privada@ejemplo-real.com"


@pytest.fixture(autouse=True)
def _sin_efectos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(email_svc, "_write_outbox", lambda *a, **k: None)


@pytest.mark.parametrize(
    ("entrada", "salida"),
    [
        (DIRECCION, "p***@ejemplo-real.com"),
        ("a@x.io", "a***@x.io"),
        ("  Mayus@Dom.com ", "M***@Dom.com"),
        ("sin-arroba", "***"),
        ("", "***"),
    ],
)
def test_mask_email(entrada: str, salida: str) -> None:
    assert email_svc.mask_email(entrada) == salida


def test_sin_proveedor_el_log_no_lleva_la_direccion(monkeypatch, caplog) -> None:
    monkeypatch.setattr(email_svc, "resolve_provider", lambda: "log")
    with caplog.at_level(logging.INFO, logger=email_svc.logger.name):
        email_svc._entregar(DIRECCION, "Asunto", "<p>hola</p>")
    assert DIRECCION not in caplog.text
    assert "p***@ejemplo-real.com" in caplog.text
    assert "email_not_configured" in caplog.text


def test_envio_correcto_el_log_no_lleva_la_direccion(monkeypatch, caplog) -> None:
    monkeypatch.setattr(email_svc, "resolve_provider", lambda: "resend")
    monkeypatch.setattr(email_svc, "_send_now", lambda *a, **k: "resend")
    with caplog.at_level(logging.INFO, logger=email_svc.logger.name):
        email_svc._entregar(DIRECCION, "Asunto", "<p>hola</p>")
    assert DIRECCION not in caplog.text
    assert "email_sent" in caplog.text and "p***@ejemplo-real.com" in caplog.text


def test_envio_fallido_el_log_no_lleva_la_direccion(monkeypatch, caplog) -> None:
    def falla(*a, **k):
        raise RuntimeError("proveedor caído")

    monkeypatch.setattr(email_svc, "resolve_provider", lambda: "resend")
    monkeypatch.setattr(email_svc, "_send_now", falla)
    with caplog.at_level(logging.INFO, logger=email_svc.logger.name):
        email_svc._entregar(DIRECCION, "Asunto", "<p>hola</p>")
    assert DIRECCION not in caplog.text
    assert "email_failed" in caplog.text and "EMAIL (log-only)" in caplog.text


@pytest.mark.parametrize(
    "mensaje",
    [
        # Resend: un 422 nombra al destinatario en el cuerpo.
        f'Resend 422: {{"message":"Invalid `to` field: {DIRECCION}"}}',
        # smtplib.SMTPRecipientsRefused: el dict de rechazados lleva la dirección.
        f"{{'{DIRECCION}': (550, b'5.1.1 <{DIRECCION}>: user unknown')}}",
    ],
)
def test_el_mensaje_del_proveedor_no_cuela_la_direccion(monkeypatch, caplog, mensaje: str) -> None:
    def falla(*a, **k):
        raise RuntimeError(mensaje)

    monkeypatch.setattr(email_svc, "resolve_provider", lambda: "resend")
    monkeypatch.setattr(email_svc, "_send_now", falla)
    with caplog.at_level(logging.INFO, logger=email_svc.logger.name):
        email_svc._entregar(DIRECCION, "Asunto", "<p>hola</p>")
    assert DIRECCION not in caplog.text
    assert "email_failed" in caplog.text and "RuntimeError" in caplog.text


def test_redact_emails_tapa_todas_y_deja_el_resto() -> None:
    texto = f"a {DIRECCION}, b <otra@x.io> c"
    assert email_svc.redact_emails(texto) == "a p***@ejemplo-real.com, b <o***@x.io> c"


def test_el_arranque_del_dueno_no_imprime_su_correo(monkeypatch, capsys) -> None:
    import asyncio

    from app.services import bootstrap_owner

    class _Sesion:
        async def __aenter__(self):
            return object()

        async def __aexit__(self, *a):
            return False

    async def _ensure(db, email, password):
        return "created"

    monkeypatch.setattr(bootstrap_owner, "AsyncSessionLocal", _Sesion)
    monkeypatch.setattr(bootstrap_owner, "ensure_owner", _ensure)
    monkeypatch.setattr(bootstrap_owner.settings, "OWNER_EMAIL", DIRECCION)
    asyncio.run(bootstrap_owner.main())
    salida = capsys.readouterr().out
    assert DIRECCION not in salida
    assert "[owner] created: p***@ejemplo-real.com" in salida
