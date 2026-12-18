# Whetzy — auditoría estática de autenticación y privacidad
**Fecha:** 2026-11-30 · **PR:** #489 · **Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**SHA auditado:** `d543e4ef704ede471991d9d3f4669af7056141cf`

## Resultado ejecutivo

El código presenta controles relevantes y pruebas específicas: matriz de autorización de 193 rutas, sesiones revocables, 2FA TOTP con protección de replay, rate limiting, exportación RGPD clasificada por FK, purga con 30 días de gracia y pseudonimización, y pruebas de regresión para export/purge. La implementación está documentada, pero **ninguna de estas suites se considera verificada en esta sesión**, porque no hay run CI que haya iniciado jobs.

Esta es una auditoría estática focalizada, no un pentest, revisión legal ni certificación GDPR.

## 1. Autorización de rutas

- `backend/app/core/authz.py` deriva la política desde las dependencias FastAPI: admin, user o public.
- `backend/tests/authz_matrix.json` contiene 193 rutas: 60 admin, 91 user y 42 public.
- `backend/tests/test_authz_matrix.py` contrasta el mapa con el código y comprueba acceso de alumno, ausencia de credenciales y dueño sin 2FA frente a rutas admin.
- Las rutas públicas incluyen callbacks OAuth, webhooks y recursos de lectura; el hecho de ser public en la matriz no significa que todas sean anónimas sin controles internos. Webhooks/callbacks deben verificar firma/state dentro de sus handlers.
- Límite: la matriz detecta cambios de política según el grafo de dependencias, pero no sustituye pruebas de autorización a nivel de objeto/tenant ni revisión de lógica de cada endpoint.

## 2. Sesiones, autenticación y 2FA

- `auth_hardening.py` expone sesiones y revocación por UUID; setup/enable/disable 2FA y login MFA.
- `test_auth_hardening.py` cubre lockout, rotación, sesiones, 2FA y auditoría.
- `test_2fa_login.py` cubre password sin sesión cuando MFA está activado, backup code de un uso, lockout, setup y disable con código.
- `test_2fa_sesiones.py` cubre invalidación de tokens/sesiones anteriores y supervivencia de la sesión recién emitida.
- `security.py` consume un paso TOTP una sola vez; los backup codes se guardan como hashes y se retiran tras uso.
- `security_middleware.py` limita auth/tutor a 12 peticiones por minuto y API general a 120; falla cerrado con 503 si el store de rate limit no está disponible. Confía en X-Real-IP solo cuando `TRUST_PROXY_HEADERS` está habilitado; si no, usa peer socket.
- Auditoría: `log_audit_event` no interrumpe el flujo principal si falla el almacenamiento; registra excepción. Debe confirmarse que los eventos críticos tienen monitorización/alerta de fallos y que el volumen de logs no revela PII.

## 3. Exportación de datos

- `GET /api/v1/export/data` llama al servicio `data_export.py`, versión 4.
- El servicio clasifica tablas que referencian users, separa EXPORTED/EXCLUDED, excluye columnas secretas (password hash, TOTP secret, backup codes, token hashes y claves push) y minimiza datos de terceros.
- Tablas antifraude `device_fingerprints` y `fraud_review_queue` están excluidas por decisión pendiente del titular.
- Login attempts y newsletter se buscan por email porque no tienen FK directa a users.
- `test_export_complete.py` incluye pruebas para clasificación de cada tabla, secretos, datos de terceros, registro de export y snapshots de exámenes.
- Pendiente: ejecutar tests, validar export real con fixtures completas y confirmar que nuevas tablas/columnas pasan por el guard de clasificación.

## 4. Borrado y retención

- `account_deletion.py` define 30 días de gracia, desactivación inmediata, recuperación durante gracia y purga posterior.
- La fila users no se elimina físicamente: se sustituyen datos personales y se purgan tablas de aprendizaje; se mantienen registros económicos, antifraude, solicitudes GDPR y ciertos registros administrativos.
- El propio servicio califica el resultado como **seudonimización operativa**, no anonimización irreversible. Los IDs persistentes y relaciones pueden seguir siendo correlacionables.
- `account_lifecycle.py` separa suspensión, borrado pendiente y cuenta purgada; evita que reactivar/suspender contradiga la solicitud GDPR.
- `test_account_deletion.py` incluye idempotencia, carrera de gracia, retención antes de 30 días, purga, clasificación de todas las tablas con FK y snapshots de placement/exam.
- `test_account_deletion_race_pg.py` existe para carrera PostgreSQL, pero no se ejecutó.
- La matriz `WHETZY_DATA_RETENTION_MATRIX_2026-11-29.md` reconoce decisiones de TTL, copias, réplicas, backups y proveedores pendientes. El ledger provider-event tiene purga por cuenta tras gracia, pero TTL para cuentas activas requiere decisión del owner (RET-10).
- La matriz legal multi-jurisdicción `docs/legal/privacy-matrix.md` está explícitamente marcada como NO FIABLE/DRAFT y no debe usarse como fuente de verdad ni publicarse.

## 5. Declaraciones públicas / precisión legal

- `privacy.py` devuelve resumen público de derechos GDPR/CCPA/UK GDPR y disclosure CCPA; describe procesadores/categorías y afirma que Whetzy no vende datos.
- La existencia del endpoint no prueba por sí sola que todos los derechos estén operativamente implementados en UI, ni que cada plazo/retención o DPA esté aprobado.
- Las descripciones de borrado deben seguir diferenciando eliminación de datos personales, retención legal/contable, pseudonimización, periodo de gracia y backups.
- Cualquier cambio de texto legal requiere revisión y decisión del owner; esta auditoría no emite opinión jurídica.

## 6. Hallazgos y gaps

| ID | Hallazgo | Severidad | Estado |
|---|---|---|---|
| AUTH-01 | Matriz cubre 193 rutas y tests de acceso existen | POSITIVE | ejecución pendiente |
| AUTH-02 | Falta evidencia runtime de authz/2FA/session tests | HIGH | BLOCKED por CI |
| PRIV-01 | Exportación v4 clasifica tablas y excluye secretos/PII de terceros | POSITIVE | ejecución y revisión de completitud pendientes |
| PRIV-02 | Borrado es 30-day grace + pseudonimización; no eliminación física total | HIGH / legal accuracy | debe alinearse texto, retención y expectativas |
| PRIV-03 | Retención de eventos/backups/replicas y TTL de cuentas activas sin cerrar | HIGH | decisiones/ensayos pendientes |
| PRIV-04 | Dos tablas antifraude excluidas de exportación por decisión pendiente | MEDIUM | requiere decisión del owner y base jurídica |
| PRIV-05 | Privacy matrix multi-jurisdicción marcada no fiable | HIGH | no usar; reemplazar con matriz basada en fuentes oficiales y counsel |
| OPS-01 | Fallo de audit log se captura sin interrumpir flujo | MEDIUM | alertas/monitorización por probar |

## Estado T11

- Auditoría estática de auth/privacy: IN_PROGRESS (mapeo inicial de código y pruebas).
- Test execution: NOT RUN.
- Pentest/independent review: NOT RUN.
- Legal approval: NOT GRANTED.
- No se cambiaron políticas, textos legales, endpoints ni tablas.
