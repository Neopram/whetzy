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
