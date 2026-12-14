"""Los dos endpoints que responden «¿sale el correo?» (H.30).

Existen porque durante un dia entero nadie pudo contestar esa pregunta sin leer
el codigo: `POST /auth/forgot-password` devolvia 200 tanto si el correo salia
como si se escribia en un log y se perdia.
"""

from __future__ import annotations

import smtplib
import uuid

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.security import create_access_token
from app.models.admin import AdminActionLog

ADMIN = "/api/v1/admin"

def _h(user) -> dict[str, str]:
    token = getattr(user, "token", None) or create_access_token(user.id)
    return {"Authorization": f"Bearer {token}"}


def _mutation_headers(user) -> dict[str, str]:
    return {**_h(user), "Idempotency-Key": str(uuid.uuid4())}


class TestEmailStatus:
    async def test_dice_que_no_esta_configurado_cuando_no_lo_esta(
        self, client, owner2fa, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(settings, "EMAIL_PROVIDER", "auto")
        monkeypatch.setattr(settings, "RESEND_API_KEY", "")
        monkeypatch.setattr(settings, "SMTP_USER", "")
        monkeypatch.setattr(settings, "SMTP_PASSWORD", "")

        r = await client.get(f"{ADMIN}/email/status", headers=_h(owner2fa))

        assert r.status_code == 200, r.text
        assert r.json()["configured"] is False
        assert r.json()["provider"] == "log"

    async def test_refleja_la_clave_sin_devolverla(
        self, client, owner2fa, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(settings, "RESEND_API_KEY", "re_no_debe_aparecer")

        r = await client.get(f"{ADMIN}/email/status", headers=_h(owner2fa))

        cuerpo = r.text
        assert r.json()["configured"] is True
        assert r.json()["provider"] == "resend"
        assert "re_no_debe_aparecer" not in cuerpo

    async def test_solo_el_owner(self, client, auth_headers) -> None:
        r = await client.get(f"{ADMIN}/email/status", headers=auth_headers)
        assert r.status_code == 403

    async def test_sin_sesion_es_401(self, client) -> None:
        r = await client.get(f"{ADMIN}/email/status")
        assert r.status_code == 401


class TestEmailTest:
    async def test_sin_proveedor_devuelve_503_con_el_motivo(
        self, client, owner2fa, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Aqui el fallo si tiene que subir: es la comprobacion, no un envio real."""
        monkeypatch.setattr(settings, "EMAIL_PROVIDER", "auto")
        monkeypatch.setattr(settings, "RESEND_API_KEY", "")
        monkeypatch.setattr(settings, "SMTP_USER", "")
        monkeypatch.setattr(settings, "SMTP_PASSWORD", "")

        r = await client.post(f"{ADMIN}/email/test", headers=_mutation_headers(owner2fa))

        assert r.status_code == 503
        assert "pendiente" in r.json()["detail"]

    async def test_envia_al_propio_owner_por_defecto(
        self, client, owner2fa, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from app.services import email as email_service

        monkeypatch.setattr(settings, "RESEND_API_KEY", "re_test_key")
        enviados: list[tuple[str, str, str]] = []
        monkeypatch.setattr(
            email_service,
            "_send_resend",
            lambda to, s, h: enviados.append((to, s, h)),
        )

        r = await client.post(f"{ADMIN}/email/test", headers=_mutation_headers(owner2fa))

        assert r.status_code == 200, r.text
        assert r.json() == {"sent": True, "provider": "resend", "to": owner2fa.email}
        assert enviados[0][0] == owner2fa.email

    async def test_rechazo_explicito_del_proveedor_se_guarda_como_failed_y_no_se_reenvia(
        self, client, db_session, owner2fa, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from app.services import email as email_service

        calls = 0
        key = uuid.uuid4()

        def reject(to: str, subject: str, html: str) -> None:
            nonlocal calls
            calls += 1
            raise email_service.EmailProviderRejectedError("resend", status_code=403)

        monkeypatch.setattr(email_service, "_send_now", reject)
        headers = {**_h(owner2fa), "Idempotency-Key": str(key)}

        first = await client.post(f"{ADMIN}/email/test", headers=headers)

        assert first.status_code == 503
        assert "rechazó explícitamente" in first.json()["detail"]
        row = await db_session.scalar(
            select(AdminActionLog).where(AdminActionLog.idempotency_key == key)
        )
        assert row is not None
        assert row.result == "failed"
        assert row.reason == "provider_rejected:resend:403"
        assert row.data == {"status_code": 503}

        replay = await client.post(f"{ADMIN}/email/test", headers=headers)

        assert replay.status_code == 409
        assert replay.json()["detail"] == "action_previously_failed"
        assert calls == 1

    @pytest.mark.parametrize(
        ("http_status", "definitive_rejection"),
        [
            (400, True), (401, True), (403, True), (404, True),
            (413, True), (415, True), (422, True), (429, True),
            (408, False), (409, False), (425, False),
            (500, False), (502, False), (503, False),
        ],
    )
    def test_resend_http_outcomes_are_classified_conservatively(
        self, monkeypatch: pytest.MonkeyPatch, http_status: int, definitive_rejection: bool
    ) -> None:
        from app.services import email as email_service

        class Response:
            status_code = http_status
            text = "sensitive provider response body must not leak"

        monkeypatch.setattr("httpx.post", lambda *args, **kwargs: Response())

        if definitive_rejection:
            with pytest.raises(email_service.EmailProviderRejectedError) as caught:
                email_service._send_resend("qa@example.test", "subject", "<p>body</p>")
            assert caught.value.provider == "resend"
            assert caught.value.status_code == http_status
        else:
            with pytest.raises(email_service.EmailProviderOutcomeUnknownError) as caught:
                email_service._send_resend("qa@example.test", "subject", "<p>body</p>")
            assert caught.value.provider == "resend"
            assert caught.value.status_code == http_status
        assert "sensitive provider response body" not in str(caught.value)

    def test_smtp_explicit_recipient_refusal_is_classified_as_rejection(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from app.services import email as email_service

        class FakeSMTP:
            def __init__(self, *args, **kwargs) -> None:
                pass

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

            def sendmail(self, sender, recipient, message):
                raise smtplib.SMTPRecipientsRefused(
                    {recipient: (550, b"synthetic recipient rejection")}
                )

        monkeypatch.setattr(settings, "SMTP_USE_TLS", False)
        monkeypatch.setattr(settings, "SMTP_USER", "")
        monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)

        with pytest.raises(email_service.EmailProviderRejectedError) as caught:
            email_service._send_smtp("qa@example.test", "subject", "<p>body</p>")

        assert caught.value.provider == "smtp"
        assert caught.value.status_code == 550

    async def test_solo_el_owner(self, client, auth_headers) -> None:
        r = await client.post(f"{ADMIN}/email/test", headers={**auth_headers, "Idempotency-Key": str(uuid.uuid4())})
        assert r.status_code == 403
