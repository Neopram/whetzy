"""Transactional email service for Whetzy.

El proveedor se **deduce de las credenciales que haya**, no de una variable
aparte: `RESEND_API_KEY` -> Resend, si no `SMTP_USER`+`SMTP_PASSWORD` -> SMTP,
y si no hay nada, `log`. `EMAIL_PROVIDER` solo sirve para forzar uno.

Antes hacian falta dos variables correctas a la vez (`EMAIL_PROVIDER=resend`
**y** la clave) y acertar una sola no bastaba: el envio caia al log sin decir
nada. Con `EMAIL_PROVIDER` valiendo `smtp` por defecto y `SMTP_USER` vacio, eso
es lo que pasaba en produccion — `POST /auth/forgot-password` devolvia 200, la
pantalla decia «te hemos enviado un enlace» y no salia nada de la maquina. Quien
olvidaba su contrasena perdia la cuenta (ledger H.30).

Un envio sigue sin poder tumbar la peticion que lo dispara —no se le puede decir
a quien pide un reset si su correo existe, ni hacerle esperar a un SMTP lento—,
pero ahora **un fallo se ve**: marcador `email_not_configured` en cada envio
perdido, y `POST /admin/email/test` para comprobarlo de verdad sin adivinar.

El envio es bloqueante (smtplib, HTTP) y estas funciones se llaman desde
endpoints async, asi que se despacha en un hilo: antes, un SMTP con 10 s de
timeout congelaba el bucle de eventos entero.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import smtplib
import ssl
import time
import uuid
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape as _escape_html
from pathlib import Path

logger = logging.getLogger("whetzy.email")


class EmailProviderRejectedError(RuntimeError):
    """An explicit provider response proves this email attempt was rejected."""

    def __init__(self, provider: str, status_code: int | None = None) -> None:
        self.provider = provider
        self.status_code = status_code
        suffix = f" with status {status_code}" if status_code is not None else ""
        super().__init__(f"{provider} explicitly rejected the email{suffix}")


class EmailProviderOutcomeUnknownError(RuntimeError):
    """A provider response does not prove whether the email was accepted."""

    def __init__(self, provider: str, status_code: int) -> None:
        self.provider = provider
        self.status_code = status_code
        super().__init__(f"{provider} returned an ambiguous HTTP response ({status_code})")


_RESEND_DEFINITE_REJECTION_STATUSES = frozenset({400, 401, 403, 404, 413, 415, 422, 429})
_SMTP_DEFINITE_REJECTION_ERRORS = (
    smtplib.SMTPAuthenticationError,
    smtplib.SMTPConnectError,
    smtplib.SMTPHeloError,
    smtplib.SMTPNotSupportedError,
    smtplib.SMTPRecipientsRefused,
    smtplib.SMTPSenderRefused,
    smtplib.SMTPDataError,
)


def _smtp_rejection_status_code(exc: Exception) -> int | None:
    if isinstance(exc, smtplib.SMTPRecipientsRefused):
        codes = {
            int(response[0])
            for response in exc.recipients.values()
            if isinstance(response, tuple) and response
        }
        return next(iter(codes)) if len(codes) == 1 else None
    code = getattr(exc, "smtp_code", None)
    return int(code) if isinstance(code, int) else None

# Los envios en segundo plano se guardan aqui mientras corren: una tarea de
# asyncio sin referencia viva puede recogerla el GC a media ejecucion.
_en_vuelo: set[asyncio.Task[None]] = set()

# ── Templates ─────────────────────────────────────────────────────────────────

_TEMPLATES: dict[str, dict[str, dict[str, str]]] = {
    "welcome": {
        "es": {
            "subject": "Bienvenido/a a Whetzy, {name}!",
            "html": """\
<h2>Hola, {name}!</h2>
<p>Tu cuenta en <strong>Whetzy</strong> está lista. Elige una ruta y responde tus
primeras preguntas: el motor aprende cómo estudias desde la primera.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Ir a Whetzy</a></p>
<p>Si no creaste esta cuenta, ignora este correo.</p>""",
        },
        "en": {
            "subject": "Welcome to Whetzy, {name}!",
            "html": """\
<h2>Hi, {name}!</h2>
<p>Your <strong>Whetzy</strong> account is ready. Pick a track and answer your
first questions: the engine learns how you study from the very first one.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Go to Whetzy</a></p>
<p>If you didn't create this account, ignore this email.</p>""",
        },
    },
    "email_verification": {
        "es": {
            "subject": "Verifica tu email en Whetzy",
            "html": """\
<h2>Hola, {name}!</h2>
<p>Verifica tu dirección de email haciendo clic en el botón de abajo.
El enlace expira en <strong>24 horas</strong>.</p>
<p><a class="btn" href="{verify_url}" style="{btn}">Verificar email</a></p>
<p>O copia este enlace en tu navegador:<br>{verify_url}</p>
<p>Si no creaste esta cuenta, ignora este correo.</p>""",
        },
        "en": {
            "subject": "Verify your Whetzy email",
            "html": """\
<h2>Hi, {name}!</h2>
<p>Verify your email address by clicking the button below.
The link expires in <strong>24 hours</strong>.</p>
<p><a class="btn" href="{verify_url}" style="{btn}">Verify email</a></p>
<p>Or copy this link into your browser:<br>{verify_url}</p>
<p>If you didn't create this account, ignore this email.</p>""",
        },
    },
    "password_reset": {
        "es": {
            "subject": "Restablece tu contraseña de Whetzy",
            "html": """\
<h2>Hola, {name}!</h2>
<p>Recibimos una solicitud para restablecer tu contraseña.
El enlace expira en <strong>1 hora</strong> y solo puede usarse una vez.</p>
<p><a class="btn" href="{reset_url}" style="{btn}">Restablecer contraseña</a></p>
<p>O copia este enlace en tu navegador:<br>{reset_url}</p>
<p>Si no solicitaste este cambio, ignora este correo. Tu contraseña no cambiará.</p>""",
        },
        "en": {
            "subject": "Reset your Whetzy password",
            "html": """\
<h2>Hi, {name}!</h2>
<p>We received a request to reset your password.
The link expires in <strong>1 hour</strong> and can only be used once.</p>
<p><a class="btn" href="{reset_url}" style="{btn}">Reset password</a></p>
<p>Or copy this link into your browser:<br>{reset_url}</p>
<p>If you didn't request this, ignore this email. Your password won't change.</p>""",
        },
    },
    "support_ticket": {
        "es": {
            "subject": "Tu ticket de soporte #{ticket_id} en Whetzy",
            "html": """\
<h2>Hola, {name}!</h2>
<p>Recibimos tu solicitud de soporte (#{ticket_id}).</p>
<p><strong>Asunto:</strong> {subject}</p>
<p>Nuestro equipo revisará tu consulta dentro de 24 horas y te responderemos pronto.</p>
<p>Gracias por usar <strong>Whetzy</strong>.</p>""",
        },
        "en": {
            "subject": "Your Whetzy support ticket #{ticket_id}",
            "html": """\
<h2>Hi, {name}!</h2>
<p>We received your support request (#{ticket_id}).</p>
<p><strong>Subject:</strong> {subject}</p>
<p>Our team will review your inquiry within 24 hours and get back to you soon.</p>
<p>Thank you for using <strong>Whetzy</strong>.</p>""",
        },
    },
    "reactivation": {
        "es": {
            "subject": "Te extrañamos en Whetzy, {name} — tienes un regalo",
            "html": """\
<h2>Hola, {name}!</h2>
<p>Hace un tiempo que no practicas en <strong>Whetzy</strong>. Sabemos que la
constancia es lo más difícil, así que te dejamos un código con créditos gratis
para que retomes sin excusas:</p>
<p style="text-align:center;font-size:24px;font-weight:bold;
letter-spacing:2px;color:#0072B5;">{code}</p>
<p>El código vale <strong>{credits} créditos</strong> y expira en <strong>72 horas</strong>. Canjéalo en Yo → Cartera → Código promocional.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Volver a Whetzy</a></p>""",
        },
        "en": {
            "subject": "We miss you at Whetzy, {name} — here's a gift",
            "html": """\
<h2>Hi, {name}!</h2>
<p>It's been a while since you practiced on <strong>Whetzy</strong>. We know
consistency is the hardest part, so here's a free credit code to help you
get back on track:</p>
<p style="text-align:center;font-size:24px;font-weight:bold;
letter-spacing:2px;color:#0072B5;">{code}</p>
<p>The code is worth <strong>{credits} credits</strong> and expires in <strong>72 hours</strong>. Redeem it in You → Wallet → Promo code.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Back to Whetzy</a></p>""",
        },
    },
    "credit_expiry": {
        "es": {
            "subject": "{name}, {credits} créditos de Whetzy caducan el {expiry_date}",
            "html": """\
<h2>Hola, {name}!</h2>
<p>El <strong>{expiry_date}</strong> caducan <strong>{credits} créditos</strong> de tu
cartera de Whetzy. Los créditos caducan a los 90 días de ganarlos.</p>
<p>Puedes gastarlos antes en Yo → Cartera.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Ir a Whetzy</a></p>""",
        },
        "en": {
            "subject": "{name}, {credits} Whetzy credits expire on {expiry_date}",
            "html": """\
<h2>Hi, {name}!</h2>
<p>On <strong>{expiry_date}</strong>, <strong>{credits} credits</strong> in your Whetzy
wallet expire. Credits expire 90 days after you earn them.</p>
<p>You can spend them before then in You → Wallet.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Go to Whetzy</a></p>""",
        },
    },
    "renewal_reminder": {
        "es": {
            "subject": "Tu suscripción Whetzy se renueva el {renewal_date}",
            "html": """\
<h2>Hola, {name}!</h2>
<p>Tu suscripción <strong>{plan_name}</strong> se renovará automáticamente
el <strong>{renewal_date}</strong> por <strong>{amount}</strong>.</p>
<p>Si deseas cancelar la renovación automática, puedes hacerlo desde
Yo → Cancelar suscripción en la app antes de esa fecha. Conservas el acceso
hasta el final del periodo pagado.</p>
<p>Gracias por seguir aprendiendo con <strong>Whetzy</strong>.</p>
<p style="font-size:12px;color:#888;">Si tienes preguntas sobre tu suscripción,
contacta a support@whetzy.com</p>""",
        },
        "en": {
            "subject": "Your Whetzy subscription renews on {renewal_date}",
            "html": """\
<h2>Hi, {name}!</h2>
<p>Your <strong>{plan_name}</strong> subscription will automatically renew
on <strong>{renewal_date}</strong> for <strong>{amount}</strong>.</p>
<p>If you wish to cancel automatic renewal, you can do so from
You → Cancel subscription in the app before that date. You keep access
until the end of the paid period.</p>
<p>Thank you for continuing to learn with <strong>Whetzy</strong>.</p>
<p style="font-size:12px;color:#888;">If you have questions about your subscription,
contact support@whetzy.com</p>""",
        },
    },
    "newsletter_confirm": {
        "es": {
            "subject": "Confirma tu suscripción al newsletter de Whetzy",
            "html": """\
<h2>¡Casi listo!</h2>
<p>Confirma que quieres recibir el newsletter de <strong>Whetzy</strong> —
novedades del motor, nuevos tracks y certificaciones— haciendo clic abajo.</p>
<p><a class="btn" href="{confirm_url}" style="{btn}">Confirmar suscripción</a></p>
<p>O copia este enlace en tu navegador:<br>{confirm_url}</p>
<p>Si no pediste esto, ignora este correo: no se suscribe nadie sin confirmar.</p>""",
        },
        "en": {
            "subject": "Confirm your Whetzy newsletter subscription",
            "html": """\
<h2>Almost there!</h2>
<p>Confirm you want the <strong>Whetzy</strong> newsletter — engine updates,
new tracks and certifications — by clicking below.</p>
<p><a class="btn" href="{confirm_url}" style="{btn}">Confirm subscription</a></p>
<p>Or copy this link into your browser:<br>{confirm_url}</p>
<p>If you didn't ask for this, ignore this email: nobody gets subscribed without confirming.</p>""",
        },
    },
    "newsletter_monthly": {
        "es": {
            "subject": "Whetzy — tu newsletter mensual",
            "html": """\
<h2>Hola:</h2>
<p>Gracias por seguir <strong>Whetzy</strong>. Aquí tienes tu enlace para seguir
practicando cuando quieras.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Ir a Whetzy</a></p>""",
        },
        "en": {
            "subject": "Whetzy — your monthly newsletter",
            "html": """\
<h2>Hello,</h2>
<p>Thanks for following <strong>Whetzy</strong>. Here is your link to keep
practicing whenever you like.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Go to Whetzy</a></p>""",
        },
    },
    "support_resolved": {
        "es": {
            "subject": "Tu ticket de soporte {ticket_id} ha sido resuelto",
            "html": """\
<h2>Hola, {name}!</h2>
<p>Tu ticket de soporte (#{ticket_id}) ha sido marcado como resuelto.</p>
<p><strong>Solución:</strong></p>
<p>{resolution}</p>
<p>Si tienes más preguntas, responde a este email o contáctanos en support@whetzy.com</p>
<p>Gracias por tu paciencia.</p>""",
        },
        "en": {
            "subject": "Your support ticket {ticket_id} has been resolved",
            "html": """\
<h2>Hi, {name}!</h2>
<p>Your support ticket (#{ticket_id}) has been marked as resolved.</p>
<p><strong>Resolution:</strong></p>
<p>{resolution}</p>
<p>If you have further questions, reply to this email or contact us at support@whetzy.com</p>
<p>Thank you for your patience.</p>""",
        },
    },
    # Dueño, 2026-10-28: avisos de seguridad. Solo salen cuando el cambio se hizo
    # (un código o una contraseña equivocados no avisan) y son de servicio: sin baja.
    "security_2fa_on": {
        "es": {
            "subject": "Activaste la verificación en dos pasos en Whetzy",
            "html": """\
<h2>Hola, {name}!</h2>
<p>La verificación en dos pasos ya está activada en tu cuenta. Desde ahora, al
iniciar sesión te pediremos también un código de tu app de autenticación.</p>
<p>Guarda los códigos de respaldo en un lugar seguro: te dejan entrar si pierdes el teléfono.</p>
<p><strong>¿No fuiste tú?</strong> Escríbenos ya a support@whetzy.com y protegemos tu cuenta.</p>""",
        },
        "en": {
            "subject": "You turned on two-step verification on Whetzy",
            "html": """\
<h2>Hi, {name}!</h2>
<p>Two-step verification is now on for your account. From now on, signing in
will also ask for a code from your authenticator app.</p>
<p>Keep your backup codes somewhere safe: they let you in if you lose your phone.</p>
<p><strong>Wasn't you?</strong> Email support@whetzy.com right away and we'll secure your account.</p>""",
        },
    },
    "security_2fa_off": {
        "es": {
            "subject": "Desactivaste la verificación en dos pasos en Whetzy",
            "html": """\
<h2>Hola, {name}!</h2>
<p>La verificación en dos pasos está desactivada: tu cuenta vuelve a pedir solo la
contraseña. Puedes activarla de nuevo desde tu perfil.</p>
<p><strong>¿No fuiste tú?</strong> Escríbenos ya a support@whetzy.com y protegemos tu cuenta.</p>""",
        },
        "en": {
            "subject": "You turned off two-step verification on Whetzy",
            "html": """\
<h2>Hi, {name}!</h2>
<p>Two-step verification is off: your account asks for your password only again.
You can turn it back on from your profile.</p>
<p><strong>Wasn't you?</strong> Email support@whetzy.com right away and we'll secure your account.</p>""",
        },
    },
    "security_password": {
        "es": {
            "subject": "Tu contraseña de Whetzy cambió",
            "html": """\
<h2>Hola, {name}!</h2>
<p>La contraseña de tu cuenta se acaba de cambiar y cerramos las demás sesiones abiertas.</p>
<p>Si no fuiste tú, restablécela ya desde «¿Olvidaste tu contraseña?» al iniciar sesión.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Ir a Whetzy</a></p>
<p><strong>¿No fuiste tú?</strong> Escríbenos ya a support@whetzy.com y protegemos tu cuenta.</p>""",
        },
        "en": {
            "subject": "Your Whetzy password changed",
            "html": """\
<h2>Hi, {name}!</h2>
<p>Your account password was just changed and we signed out your other sessions.</p>
<p>If it wasn't you, reset it now from "Forgot your password?" when signing in.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Go to Whetzy</a></p>
<p><strong>Wasn't you?</strong> Email support@whetzy.com right away and we'll secure your account.</p>""",
        },
    },
    "account_deletion": {
        "es": {
            "subject": "Tu cuenta de Whetzy se borrará el {purge_date}",
            "html": """\
<h2>Hola, {name}!</h2>
<p>Pediste borrar tu cuenta. Ya está desactivada, y el <strong>{purge_date}</strong>
la borraremos para siempre junto con tu progreso.</p>
<p>Si cambias de idea, inicia sesión antes de esa fecha y la recuperas tal como estaba.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Recuperar mi cuenta</a></p>
<p><strong>¿No fuiste tú?</strong> Escríbenos ya a support@whetzy.com y protegemos tu cuenta.</p>""",
        },
        "en": {
            "subject": "Your Whetzy account will be deleted on {purge_date}",
            "html": """\
<h2>Hi, {name}!</h2>
<p>You asked to delete your account. It is already deactivated, and on
<strong>{purge_date}</strong> we will delete it for good, along with your progress.</p>
<p>If you change your mind, sign in before that date and you get it back as it was.</p>
<p><a class="btn" href="{base_url}" style="{btn}">Recover my account</a></p>
<p><strong>Wasn't you?</strong> Email support@whetzy.com right away and we'll secure your account.</p>""",
        },
    },
    # 1.2 (App Store): aviso al dueño de cada reporte entre usuarios, para
    # responder a tiempo. Va a `OWNER_EMAIL`; los nombres los eligen alumnos y
    # `_render` los escapa.
    "user_report_alert": {
        "es": {
            "subject": "Nuevo reporte en Whetzy: {reported}",
            "html": """\
<h2>Nuevo reporte</h2>
<p><strong>{reporter}</strong> reportó a <strong>{reported}</strong>.</p>
<p><strong>Motivo:</strong> {reason} · <strong>Dónde:</strong> {context}</p>
<p>Revísalo en la bandeja de reportes del panel: <a href="{reports_url}">{reports_url}</a></p>""",
        },
        "en": {
            "subject": "New report on Whetzy: {reported}",
            "html": """\
<h2>New report</h2>
<p><strong>{reporter}</strong> reported <strong>{reported}</strong>.</p>
<p><strong>Reason:</strong> {reason} · <strong>Where:</strong> {context}</p>
<p>Review it in the panel's reports inbox: <a href="{reports_url}">{reports_url}</a></p>""",
        },
    },
}


def _render(template_name: str, lang: str, **kwargs: str) -> tuple[str, str]:
    """Return (subject, html_body) for template + language.

    El cuerpo se interpola con cada valor escapado: `name` es el
    `display_name` que el alumno elige al registrarse (sin filtro de HTML,
    solo una lista de palabras bloqueadas, `schemas/user.py`), y antes de
    esto se metía tal cual en la plantilla — `<img src=x onerror=...>` como
    nombre viajaba sin tocar hasta el cliente de correo que lo renderizara.
    El asunto no se escapa: es texto plano para la cabecera `Subject`, no
    HTML, y un alumno que se llama O'Brien no debe ver entidades ahí.
    """
    lang_key = lang if lang in ("es", "en") else "es"
    tpl = _TEMPLATES[template_name][lang_key]
    subject = tpl["subject"].format(**kwargs)
    safe_kwargs = {key: _escape_html(str(value)) for key, value in kwargs.items()}
    body = tpl["html"].format(**{**safe_kwargs, "btn": _BUTTON})
    unsubscribe_url = kwargs.get("unsubscribe_url")
    return subject, _wrap(body, lang_key, str(unsubscribe_url) if unsubscribe_url else None)


# ── Plantilla común (dueño, 2026-10-28) ───────────────────────────────────────
# Valores literales: los clientes de correo no entienden variables CSS. Mismos
# colores que design-tokens.css: el cian de marca con texto oscuro en el botón
# (el blanco sobre #00BFFF da 2,12:1, design/brand/README.md) y el cian del tema
# claro (#0072B5) para el texto de marca sobre blanco.
_BUTTON = (
    "display:inline-block;background:#00BFFF;color:#0A0E1A;font-weight:700;"
    "padding:12px 24px;border-radius:10px;text-decoration:none;"
)
_LINK = "color:#0072B5;"

_FOOTER = {
    "es": {
        "why": "Recibes este correo por tu cuenta en Whetzy o porque lo pediste.",
        "unsub": '¿No quieres más correos como este? <a href="{url}" style="{link}">Darte de baja</a> con un clic.',
        "terms": "Términos",
        "privacy": "Privacidad",
    },
    "en": {
        "why": "You get this email because of your Whetzy account or because you asked for it.",
        "unsub": 'Don\'t want emails like this? <a href="{url}" style="{link}">Unsubscribe</a> in one click.',
        "terms": "Terms",
        "privacy": "Privacy",
    },
}


def _wrap(body: str, lang: str, unsubscribe_url: str | None) -> str:
    """El marco de todos los correos: el logotipo en texto (una imagen la
    bloquean muchos clientes), el cuerpo, y un pie con quién escribe (Whetzy, sin
    nombre de persona: decisión del dueño del 2026-10-28), adónde responder, por
    qué llega y los Términos y la Privacidad. Solo el marketing lleva la baja."""
    from app.core.config import settings

    base = settings.FRONTEND_BASE_URL.rstrip("/")
    f = _FOOTER[lang]
    unsub = (
        f'<p style="margin:8px 0 0;">{f["unsub"].format(url=_escape_html(unsubscribe_url), link=_LINK)}</p>'
        if unsubscribe_url
        else ""
    )
    return f"""\
<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head>
<body style="margin:0;padding:24px 12px;background:#F5F7FB;color:#1A1A2E;font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;font-size:16px;line-height:1.5;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;">
<tr><td style="padding:0 8px 16px;font-size:22px;font-weight:800;letter-spacing:-0.02em;">Whet<span style="color:#0072B5;">zy</span></td></tr>
<tr><td style="background:#FFFFFF;border-radius:16px;padding:28px 24px;">
{body}
</td></tr>
<tr><td style="padding:16px 8px 0;font-size:13px;color:#5B6478;">
<p style="margin:0;">Whetzy · <a href="mailto:support@whetzy.com" style="{_LINK}">support@whetzy.com</a></p>
<p style="margin:8px 0 0;">{f["why"]}</p>{unsub}
<p style="margin:8px 0 0;"><a href="{base}/terms" style="{_LINK}">{f["terms"]}</a> · <a href="{base}/privacy" style="{_LINK}">{f["privacy"]}</a></p>
</td></tr>
</table>
</body></html>"""


def _to_text(html: str) -> str:
    """La versión en texto plano de un cuerpo HTML: la ven los clientes sin HTML
    y la usan los filtros de spam. Un enlace queda como «texto (url)»."""
    import re
    from html import unescape

    text = re.sub(r"(?is)<head.*?</head>", "", html)

    def _enlace(m: re.Match[str]) -> str:
        url, label = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
        url = url.removeprefix("mailto:")
        return url if not label or label == url else f"{label} ({url})"

    text = re.sub(r'(?is)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', _enlace, text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</(p|h[1-6]|tr|div|li)>", "\n\n", text)
    text = unescape(re.sub(r"<[^>]+>", "", text))
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


# ── Providers ─────────────────────────────────────────────────────────────────


def _unsubscribe_headers(unsubscribe_url: str | None) -> dict[str, str]:
    """Cabeceras de baja. Solo el marketing (boletín, reactivación, caducidad de
    créditos) se da de baja, y lo hace con un clic: enlace https y «One-Click»
    (RFC 8058, el que piden Gmail y Yahoo), que no depende de que nadie lea un
    buzón. El correo de servicio no anuncia baja.

    Hasta el 2026-10-28 todos llevaban además `mailto:noreply@whetzy.com`, que no
    tiene regla en Cloudflare Email Routing y caía en el catch-all en «Drop»: una
    baja por correo se perdía sin aviso."""
    if unsubscribe_url is None:
        return {}
    return {
        "List-Unsubscribe": f"<{unsubscribe_url}>",
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    }


def _send_smtp(to: str, subject: str, html: str, unsubscribe_url: str | None = None) -> None:
    from app.core.config import settings

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM_ADDRESS}>"
    msg["To"] = to
    msg["Reply-To"] = settings.EMAIL_REPLY_TO
    for name, value in _unsubscribe_headers(unsubscribe_url).items():
        msg[name] = value
    msg.attach(MIMEText(_to_text(html), "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
            if settings.SMTP_USE_TLS:
                smtp.starttls(context=context)
            if settings.SMTP_USER:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.sendmail(settings.EMAIL_FROM_ADDRESS, to, msg.as_string())
    except _SMTP_DEFINITE_REJECTION_ERRORS as exc:
        # A protocol-level negative response proves that SMTP did not accept
        # this message. Disconnects/timeouts are deliberately not caught here.
        raise EmailProviderRejectedError(
            "smtp", status_code=_smtp_rejection_status_code(exc)
        ) from exc


def _send_resend(to: str, subject: str, html: str, unsubscribe_url: str | None = None) -> None:
    """Send via Resend and preserve the distinction between rejection and ambiguity.

    Only explicitly enumerated client/rate-limit responses prove this request
    was rejected. 408/409/425, other unclassified statuses, 5xx and transport
    exceptions remain outcome-unknown; response bodies are never copied into
    exceptions or audit records.
    """
    import httpx

    from app.core.config import settings

    resp = httpx.post(
        "https://api.resend.com/emails",
        json={
            "from": f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM_ADDRESS}>",
            "to": [to],
            "reply_to": settings.EMAIL_REPLY_TO,
            "subject": subject,
            "html": html,
            "text": _to_text(html),
            "headers": _unsubscribe_headers(unsubscribe_url),
        },
        headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
        timeout=10.0,
    )
    if resp.status_code in _RESEND_DEFINITE_REJECTION_STATUSES:
        raise EmailProviderRejectedError("resend", status_code=resp.status_code)
    if resp.status_code >= 400:
        raise EmailProviderOutcomeUnknownError("resend", status_code=resp.status_code)


def mask_email(address: str) -> str:
    """S-8: la dirección para un log, sin dejar el correo entero: `p***@dominio`."""
    local, sep, domain = address.strip().partition("@")
    if not sep or not local or not domain:
        return "***"
    return f"{local[0]}***@{domain}"


_EMAIL_RE = re.compile(r"[^\s@<>\"'(),;:]+@[^\s@<>\"'(),;:]+")


def redact_emails(text: str) -> str:
    """S-8: el texto de un error con cada dirección enmascarada.

    Resend (un 422) y `smtplib` (`SMTPRecipientsRefused`) nombran al destinatario
    en el mensaje de la excepción; un `logger.exception` lo copiaba entero.
    """
    return _EMAIL_RE.sub(lambda m: mask_email(m.group(0)), text)


def _send_log(to: str, subject: str, html: str) -> None:
    logger.info(
        "EMAIL (log-only) to=%s subject=%r body_chars=%d",
        mask_email(to), subject, len(html),
    )
    _write_outbox(to, subject, html)


def _write_outbox(to: str, subject: str, html: str) -> None:
    """45.4: el e2e lee aquí el enlace del correo. Solo fuera de producción."""
    from app.core.config import settings

    if not settings.EMAIL_OUTBOX_DIR or settings.ENVIRONMENT == "production":
        return
    outbox = Path(settings.EMAIL_OUTBOX_DIR)
    outbox.mkdir(parents=True, exist_ok=True)
    name = f"{time.time_ns()}-{uuid.uuid4().hex[:8]}.json"
    (outbox / name).write_text(
        json.dumps({"to": to, "subject": subject, "html": html}, ensure_ascii=False),
        encoding="utf-8",
    )


# ── Public API ─────────────────────────────────────────────────────────────────


def resolve_provider() -> str:
    """Proveedor que se usaria ahora mismo: 'resend', 'smtp' o 'log'.

    Se deduce de las credenciales presentes. `EMAIL_PROVIDER` solo fuerza uno, y
    si el forzado no tiene credenciales se dice en voz alta en vez de degradar a
    `log` en silencio — degradar en silencio es justamente lo que dejo a los
    usuarios sin poder recuperar su contrasena.
    """
    from app.core.config import settings

    forzado: str | None = (settings.EMAIL_PROVIDER or "").strip().lower()
    if forzado == "log":
        return "log"
    if forzado in ("", "auto"):
        forzado = None

    tiene = {
        "resend": bool(settings.RESEND_API_KEY),
        "smtp": bool(settings.SMTP_USER and settings.SMTP_PASSWORD),
    }
    if forzado is not None and forzado in tiene:
        if tiene[forzado]:
            return forzado
        logger.warning(
            "EMAIL_PROVIDER=%s pero le faltan credenciales; se buscan otras", forzado
        )
    if tiene["resend"]:
        return "resend"
    if tiene["smtp"]:
        return "smtp"
    return "log"


def is_configured() -> bool:
    """True si un correo saldria de verdad de la maquina."""
    return resolve_provider() != "log"


def describe_config() -> dict[str, object]:
    """Lo que hace falta para responder «llega el correo?» sin adivinar."""
    from app.core.config import settings

    provider = resolve_provider()
    return {
        "provider": provider,
        "configured": provider != "log",
        "forced_by_env": (settings.EMAIL_PROVIDER or "").strip().lower() or None,
        "from": f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM_ADDRESS}>",
        "frontend_base_url": settings.FRONTEND_BASE_URL,
        "has_resend_key": bool(settings.RESEND_API_KEY),
        "has_smtp_credentials": bool(settings.SMTP_USER and settings.SMTP_PASSWORD),
    }


def _send_now(to: str, subject: str, html: str, unsubscribe_url: str | None = None) -> str:
    """Envia en este hilo y **propaga el fallo**. Devuelve el proveedor usado.

    Es la ruta que usa `POST /admin/email/test`: ahi si se quiere la excepcion
    con el motivo, no un log que hay que ir a buscar.
    """
    provider = resolve_provider()
    # Solo el marketing pasa `unsubscribe_url`: el correo de servicio llama igual
    # que siempre.
    extra = {"unsubscribe_url": unsubscribe_url} if unsubscribe_url else {}
    if provider == "resend":
        _send_resend(to, subject, html, **extra)
    elif provider == "smtp":
        _send_smtp(to, subject, html, **extra)
    else:
        raise RuntimeError(
            "Sin proveedor de correo: define RESEND_API_KEY, o SMTP_USER y "
            "SMTP_PASSWORD, en el entorno del backend"
        )
    return provider


def _entregar(to: str, subject: str, html: str, unsubscribe_url: str | None = None) -> None:
    """Un envio, con el fallo registrado de forma que se pueda encontrar."""
    provider = resolve_provider()
    if provider == "log":
        # Ni excepcion (rompería el registro y el reset) ni silencio: un marcador
        # que se puede grepear en los logs de Railway y que dice que falta.
        logger.error(
            "email_not_configured to=%s subject=%r — no sale de la maquina. "
            "Define RESEND_API_KEY (o SMTP_USER y SMTP_PASSWORD). Ledger H.30",
            mask_email(to), subject,
        )
        _send_log(to, subject, html)
        return
    try:
        _send_now(to, subject, html, unsubscribe_url)
        logger.info("email_sent provider=%s to=%s subject=%r", provider, mask_email(to), subject)
    except Exception as exc:  # noqa: BLE001 — cualquier fallo del proveedor cae al log, no rompe el alta
        # Sin `logger.exception`: el traceback lleva el mensaje del proveedor, que
        # suele nombrar al destinatario. Tipo y mensaje, con las direcciones tapadas.
        logger.error(
            "email_failed provider=%s to=%s subject=%r error=%s: %s",
            provider, mask_email(to), subject, type(exc).__name__, redact_emails(str(exc)),
        )
        _send_log(to, subject, html)


def _dispatch(to: str, subject: str, html: str, unsubscribe_url: str | None = None) -> None:
    """Despacha sin bloquear al que llama.

    `smtplib` y el POST a Resend son bloqueantes, y todos los que llaman aqui son
    endpoints async: hacerlo en el hilo del bucle congela el servidor entero
    mientras dure el envio (hasta 10 s de timeout). Si hay bucle, va a un hilo.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        _entregar(to, subject, html, unsubscribe_url)
        return

    tarea = loop.create_task(asyncio.to_thread(_entregar, to, subject, html, unsubscribe_url))
    _en_vuelo.add(tarea)
    tarea.add_done_callback(_en_vuelo.discard)


def send_welcome(to: str, name: str, lang: str = "es") -> None:
    from app.core.config import settings

    subject, html = _render("welcome", lang, name=name, base_url=settings.FRONTEND_BASE_URL)
    _dispatch(to, subject, html)


def send_email_verification(to: str, name: str, token: str, lang: str = "es") -> None:
    from app.core.config import settings

    # 45.2 (ADR-66 E5): el enlace lleva el idioma, para que la página salga en él.
    link_lang = lang if lang in ("es", "en") else "es"
    verify_url = f"{settings.FRONTEND_BASE_URL}/verify-email?token={token}&lang={link_lang}"
    subject, html = _render("email_verification", lang, name=name, verify_url=verify_url)
    _dispatch(to, subject, html)


def send_password_reset(to: str, name: str, token: str, lang: str = "es") -> None:
    from app.core.config import settings

    reset_url = f"{settings.FRONTEND_BASE_URL}/reset-password?token={token}"
    subject, html = _render("password_reset", lang, name=name, reset_url=reset_url)
    _dispatch(to, subject, html)




def send_support_ticket(to: str, name: str, ticket_id: str, subject: str, lang: str = "es") -> None:
    """Send support ticket acknowledgment email."""
    subject_line, html = _render("support_ticket", lang, name=name, ticket_id=ticket_id, subject=subject)
    _dispatch(to, subject_line, html)


def send_report_alert(to: str, *, reporter: str, reported: str, reason: str, context: str, lang: str = "es") -> None:
    """Avisa al dueño de un reporte nuevo (App Store 1.2: «timely responses to concerns»)."""
    from app.core.config import settings

    subject, html = _render(
        "user_report_alert", lang, reporter=reporter, reported=reported, reason=reason, context=context,
        reports_url=f"{settings.FRONTEND_BASE_URL}/admin",
    )
    _dispatch(to, subject, html)


def send_support_resolved(to: str, name: str, ticket_id: str, resolution: str, lang: str = "es") -> None:
    """Send support ticket resolution email."""
    subject_line, html = _render("support_resolved", lang, name=name, ticket_id=ticket_id, resolution=resolution)
    _dispatch(to, subject_line, html)


def send_reactivation(
    to: str, name: str, code: str, credits: int, unsubscribe_url: str, lang: str = "es"
) -> None:
    """Marketing: lleva enlace de baja de un clic (cuerpo y cabecera)."""
    from app.core.config import settings

    subject, html = _render(
        "reactivation", lang, name=name, code=code, credits=str(credits),
        base_url=settings.FRONTEND_BASE_URL, unsubscribe_url=unsubscribe_url,
    )
    _dispatch(to, subject, html, unsubscribe_url)


def send_credit_expiry_warning(
    to: str, name: str, credits: int, expiry_date: str, unsubscribe_url: str, lang: str = "es"
) -> None:
    """Aviso 7 días antes de una caducidad ≥ 200 créditos (ECONOMIA §2.4). Es
    una palanca de retención, así que va como marketing: con baja de un clic."""
    from app.core.config import settings

    subject, html = _render(
        "credit_expiry", lang, name=name, credits=str(credits), expiry_date=expiry_date,
        base_url=settings.FRONTEND_BASE_URL, unsubscribe_url=unsubscribe_url,
    )
    _dispatch(to, subject, html, unsubscribe_url)


def send_newsletter_confirmation(to: str, token: str, lang: str = "es") -> None:
    from app.core.config import settings

    confirm_url = f"{settings.API_PUBLIC_BASE_URL}/api/v1/newsletter/confirm?token={token}"
    subject, html = _render("newsletter_confirm", lang, confirm_url=confirm_url)
    _dispatch(to, subject, html)


def send_newsletter_monthly(to: str, unsubscribe_url: str, lang: str = "es") -> None:
    """Newsletter mensual (26.10). Marketing: lleva baja de un clic (RFC 8058)."""
    from app.core.config import settings

    subject, html = _render(
        "newsletter_monthly", lang, base_url=settings.FRONTEND_BASE_URL, unsubscribe_url=unsubscribe_url
    )
    _dispatch(to, subject, html, unsubscribe_url)


def send_renewal_reminder(
    to: str, name: str, plan_name: str, renewal_date: str, amount: str, lang: str = "es",
) -> None:
    subject, html = _render(
        "renewal_reminder", lang,
        name=name, plan_name=plan_name, renewal_date=renewal_date, amount=amount,
    )
    _dispatch(to, subject, html)


SECURITY_EVENTS = {
    "2fa_enabled": "security_2fa_on",
    "2fa_disabled": "security_2fa_off",
    "password_changed": "security_password",
}


def send_security_notice(to: str, name: str, event: str, lang: str = "es") -> None:
    """Aviso de un cambio de seguridad ya hecho (`SECURITY_EVENTS`)."""
    from app.core.config import settings

    subject, html = _render(SECURITY_EVENTS[event], lang, name=name, base_url=settings.FRONTEND_BASE_URL)
    _dispatch(to, subject, html)


def send_account_deletion(to: str, name: str, purge_date: str, lang: str = "es") -> None:
    """Confirma la petición de borrado, con la fecha y cómo recuperar la cuenta."""
    from app.core.config import settings

    subject, html = _render(
        "account_deletion", lang, name=name, purge_date=purge_date, base_url=settings.FRONTEND_BASE_URL
    )
    _dispatch(to, subject, html)
