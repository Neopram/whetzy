"""S-6: el bloqueo por (correo, IP) no frena a quien reparte los intentos entre IPs.

Con un intento por IP nunca se llegaba a 5 fallos en la misma pareja, así que
`check_lockout` no bloqueaba jamás. Ahora los fallos de la cuenta, sumados de
todas las IPs, activan una espera progresiva con umbral alto y tope, para que
no sirva para dejar fuera a la persona legítima.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    ACCOUNT_LOCKOUT_FAILURES,
    ACCOUNT_LOCKOUT_MAX_DELAY_SECONDS,
    check_lockout,
    record_login_attempt,
)
from app.models.auth import LoginAttempt


async def _fallos(db: AsyncSession, email: str, n: int, *, hace_s: float = 0.0, ip_base: str = "198.51.100.") -> None:
    ahora = datetime.now(UTC) - timedelta(seconds=hace_s)
    for i in range(n):
        db.add(LoginAttempt(email=email, ip=f"{ip_base}{i % 250}.{i // 250}", success=False, created_at=ahora))
    await db.commit()


@pytest.mark.asyncio
async def test_los_fallos_repartidos_entre_ips_bloquean_la_cuenta(db_session: AsyncSession):
    await _fallos(db_session, "v@example.com", ACCOUNT_LOCKOUT_FAILURES + 3)
    assert await check_lockout("v@example.com", "203.0.113.77", db_session) is True


@pytest.mark.asyncio
async def test_por_debajo_del_umbral_no_bloquea(db_session: AsyncSession):
    await _fallos(db_session, "v@example.com", ACCOUNT_LOCKOUT_FAILURES - 1)
    assert await check_lockout("v@example.com", "203.0.113.77", db_session) is False


@pytest.mark.asyncio
async def test_otro_correo_no_se_ve_afectado(db_session: AsyncSession):
    await _fallos(db_session, "v@example.com", ACCOUNT_LOCKOUT_FAILURES + 3)
    assert await check_lockout("otra@example.com", "203.0.113.77", db_session) is False


@pytest.mark.asyncio
async def test_la_espera_tiene_tope(db_session: AsyncSession):
    # Muchos fallos, el último hace más que el tope: ya no se espera.
    await _fallos(db_session, "v@example.com", ACCOUNT_LOCKOUT_FAILURES + 200, hace_s=ACCOUNT_LOCKOUT_MAX_DELAY_SECONDS + 5)
    assert await check_lockout("v@example.com", "203.0.113.77", db_session) is False


@pytest.mark.asyncio
async def test_un_acceso_correcto_desde_cualquier_ip_reinicia_la_cuenta(db_session: AsyncSession):
    await _fallos(db_session, "v@example.com", ACCOUNT_LOCKOUT_FAILURES + 3, hace_s=1)
    await record_login_attempt("v@example.com", "192.0.2.5", True, db_session)
    assert await check_lockout("v@example.com", "203.0.113.77", db_session) is False


@pytest.mark.asyncio
async def test_los_fallos_viejos_salen_de_la_ventana(db_session: AsyncSession):
    await _fallos(db_session, "v@example.com", ACCOUNT_LOCKOUT_FAILURES + 3, hace_s=16 * 60)
    assert await check_lockout("v@example.com", "203.0.113.77", db_session) is False
