> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Auditoría de seguridad

Alcance: lectura de código de `origin/master` (`7b145b8f`) y de las ramas de esta auditoría; **una** petición `GET` de solo lectura a producción (`/metrics`, ver S-2) y otra a `/api/v1/auth/oauth/providers` (devuelve `{"providers":["google"]}`). **No** se ejecutaron pruebas destructivas, ni intentos de explotación, ni se modificó ningún dato. Ningún secreto, token ni credencial aparece en este documento (solo **nombres** de variables).

## 1. Lectura rápida

| Clasificación | Qué significa en este documento |
|---|---|
| **Vulnerabilidad confirmada** | Comportamiento observado en el código (y, cuando se indica, en un `GET` de solo lectura) que permite un efecto no deseado bajo condiciones descritas |
| **Sospecha** | Patrón que podría ser explotable, sin prueba de explotación ni comprobación de datos reales |
| **Recomendación** | Endurecimiento sin vulnerabilidad concreta |

### 1.1 Hallazgos

| ID | Clase | Severidad (mi juicio) | Hallazgo | Evidencia | Condición de explotación | Mitigación | Prueba existente |
|---|---|---|---|---|---|---|---|
| S-1 | Remediación presente en rama #488; no verificada | Media-alta | El snapshot 2026-11-02 identificó 10 rutas que aceptaban `X-Admin-Key` en claro. La rama actual protege las 5 rutas de `content.py`, 4 de `analytics.py` y 1 de `push.py` con firma HMAC de método, ruta, query y cuerpo; la clave en claro se rechaza. Hay tests de firma y cobertura estructural de las 10 rutas, aún sin ejecución. | `backend/app/core/admin_auth.py`, `admin_signing.py`, endpoints `content.py`, `analytics.py`, `push.py`, `scripts/admin_request.py` | Ejecutar pruebas de rutas y rotar la clave si alguna vez se expuso; confirmar inventario de otros routers admin | 10 dependencias HMAC protegidas en esta superficie; la revisión no cubre automáticamente todos los routers futuros. No desplegado. |
| S-2 | Confirmada | Baja | `/metrics` es público. `GET https://api.whetzy.com/metrics` → HTTP 200, 31.124 bytes, 88 series, etiquetas `method/path/status/le`, sin datos personales | `backend/app/main.py:184`, `core/metrics.py:88`; probe de esta misión | Cualquiera: ve rutas, tráfico y latencias | Restringir por red o token en el borde (Cloudflare/Railway) | Ninguna |
| S-3 | Confirmada | Media-baja | `POST /auth/refresh` emite un par nuevo **sin revocar el refresh anterior**; el refresh JWT sigue válido hasta caducar (30 días) o hasta subir `jwt_version`. No hay detección de reutilización (el refresh opaco con detección, `refresh_token_rotation`, no tiene llamadores en la app) | `auth.py:300-401`, `security.py:360-463` | Robo del refresh (la cookie es HttpOnly: requiere XSS/robo de dispositivo). `logout` sube `jvs` y lo corta | Rotar y revocar en servidor; usar el refresh opaco ya escrito | `tests/test_auth_hardening.py:175,207` cubre el refresh opaco, no el vigente |
| S-4 | Remediación presente en rama #488; no verificada | Baja | El snapshot 2026-11-02 describía que activar 2FA no subía `jwt_version`. La rama actual llama `enable_2fa(..., cut_other_sessions=True)`, incrementa `jwt_version` y revoca sesiones anteriores; se añadió test específico, aún sin ejecución. | `backend/app/core/security.py` y `auth_hardening.py`; `backend/tests/test_auth_hardening.py` | La remediación solo se acepta tras ejecutar el test y revisar el SHA final | Test de activación 2FA comprueba incremento + revocación; endpoint emite sesión nueva. No desplegado. |
| S-5 | Remediación presente en rama #488; no verificada | Baja-media | El snapshot 2026-11-02 observó que `verify_2fa` no consumía el paso TOTP; la rama actual compara y consume `last_used` con UPDATE condicional. Se añadió test que intenta reutilizar el mismo paso. | `backend/app/core/security.py`; `backend/tests/test_auth_hardening.py` | Ejecutar prueba de repetición y prueba concurrente de dos verificaciones | TOTP aceptado una sola vez por paso; backup codes se consumen por separado. No desplegado. |
| S-6 | Parcial; permanece abierta | Media | El bloqueo progresivo sigue contando fallos por **par (email, IP)**, no por cuenta sola; rotar IP todavía puede evadir esa capa. La rama #488 sustituye el rate limit global por proceso por contadores PostgreSQL compartidos y HMAC por ventana, pero aún no se ha probado. | `core/security.py:303-357`; `core/rate_limiter.py`; `core/services/shared_controls.py` | Credential stuffing distribuido con rotación IP; abuso si el rate-limit PG falla (devuelve 503 en rama) | Mantener el bloqueo progresivo y evaluar contador por cuenta con privacidad; ejecutar prueba multi-worker y load test del upsert PG | Tests escritos en `test_rate_limiter.py`, `test_rate_limit_buckets.py` e integración Postgres; no ejecutados |
| S-7 | Confirmada (según el dueño), **no verificada en Railway** | Media-alta si es cierta | `ENVIRONMENT=production` no está fijado en Railway (declaración del dueño; el dueño se comprometió a fijarlo). Consecuencias en el código si el valor ≠ `production`: existe el proveedor OAuth `test` (`oauth.py:129-134`, rama sin credenciales `:185,:294`); `init_db()` crea tablas; CORS conserva localhost; `force_question_id` permite elegir pregunta; correo a fichero | Tabla de 16 diferencias en §3 | Depende del valor real. `/oauth/providers` lista solo `google` (no incluye `test` por diseño) y por tanto **no** sirve para comprobarlo | Fijar `ENVIRONMENT=production` (acción del dueño) y verificar con una petición de solo lectura que `test` da 404 **solo si el dueño lo autoriza** (la petición crea una fila `oauth_states`) | `test_oauth.py` (ruta de prueba) |
| S-8 | Confirmada | Baja-media | Direcciones de correo en logs de aplicación: `email.py:546,653,661,663` registra `to=<email>`; `admin_auth.py:57-61` registra IP | Lectura | Acceso a los logs de Railway | Hashear o truncar; el log JSON además deja `user_id` siempre en `-` (`logging.py:39-40`, `set_user_id` sin llamadores) | Ninguna |
| S-9 | Confirmada | Baja | El web push no puede mostrar notificaciones: `frontend/public/sw.js` solo tiene listeners `install`, `activate` y `fetch` (líneas 33, 43, 58): **ni `push` ni `notificationclick`**. La suscripción y el envío existen (`push_service.py`), pero el cliente no muestra nada | `grep addEventListener` en esta misión | — (fallo funcional, no de seguridad) | Añadir el manejador en el SW | Ninguna |
| S-10 | Confirmada | Baja | `antifraud.py:27` usa una sal por defecto pública (`ANTIFRAUD_SALT` ausente → `"whetzy-antifraud-default-salt"`); la huella de dispositivo la **envía el cliente** (`X-Device-Fingerprint`, `economy.py:191-192`), por lo que el antifraude de referidos por dispositivo es evadible | `services/antifraud.py:27`; `economy.py:191-192` | Cualquier usuario cambia la cabecera | Sal obligatoria en producción; no confiar en la huella como único control | `tests/unit` de antifraude (no miden la evasión) |
| S-11 | Sospecha | Baja | GitHub OAuth toma el `email` de `/user` sin comprobar `verified` y enlaza con una cuenta existente **verificada** sin preguntar (`oauth.py:416-426,463-530`) | Lectura. GitHub solo deja elegir como correo público uno verificado, por lo que la explotación práctica es dudosa | Que GitHub devuelva un email no verificado | Exigir `verified` en `/user/emails` siempre | `test_oauth.py` |
| S-12 | Sospecha | Baja | Apple Sign-In no está verificado contra Apple (docstring de `apple_signin.py:1-5`, H.2) | Lectura | — | Probar con cuenta de desarrollador | `test_oauth_apple.py` (simulado) |
| S-13 | Recomendación | — | `/metrics`, `/docs`, `/redoc`: `/docs` depende de `DEBUG`, no de `ENVIRONMENT` (`main.py:96-97`) | Lectura | — | Atar `/docs` al entorno | — |
| S-14 | Recomendación | — | Dependencias: `pip-audit` ignora 9 avisos (`PYSEC-2026-161, 248, 249, 1942, 1941, 2281, 2280, 1325, 4298`, `ci.yml:45-55`); sin runners en GitHub no se ejecutan hoy. **No ejecuté `pip-audit` ni `npm audit`** en esta misión | `.github/workflows/ci.yml` | — | Re-ejecutar y revisar los 9 ignorados | `ci.yml` (cuando haya runner) |
| S-15 | Recomendación | — | El almacén de nonces del HMAC es por proceso (`admin_auth.py:34-41` y la rama `admin-hmac`): con 2 workers, un nonce capturado puede reutilizarse en el otro worker dentro de 600 s | Lectura | Captura de una petición firmada | Almacén compartido (Redis/BD) | — |
| S-16 | Recomendación | — | Ficheros `backend/backup.sql` y `backup_local.sql` versionados (vacíos). Riesgo de volcar datos reales al repo | `git ls-files` | — | Eliminar del índice y añadir a `.gitignore` | — |

**Pendiente de decisión del dueño (registrado, no resuelto):** rotación de la clave de Groq (C-08/H.12 del ledger — «Estuvo commite…» según `docs/AUTONOMOUS_STATE.md`; no verifiqué si ya se rotó).

### 1.2 Investigaciones previas ya cerradas con cambio de código (ramas, no integradas)

| ID | Tema | Rama / PR | Estado |
|---|---|---|---|
| H2 | HMAC obligatorio en rutas de script | `…-admin-hmac` (sin PR) | IMPLEMENTED + TESTED (suite 2963 pass, 1 fallo = bomba de fecha ya arreglada en `…-fix-fecha-precios`) |
| H6 | Reembolso revoca, no borra | #409 | IMPLEMENTED, TESTED parcial |
| H7 | Cifras del catálogo ocultas a Free/anónimos | #410 | IMPLEMENTED, TESTED parcial; **la API sigue enviando el tamaño del examen** (decisión mía documentada) |
| H1, H3 | `ENVIRONMENT=production` | Acción del dueño | Pendiente |

Ninguna está MERGED ni VERIFIED IN PRODUCTION. El verificador adversario del protocolo §7 no se ha ejecutado sobre ellas.

## 2. Diagramas

### Diagrama 4 — Autenticación, sesión y renovación (comportamiento real)

```mermaid
sequenceDiagram
    participant B as Navegador
    participant A as API auth.py
    participant S as core/security.py
    participant D as PostgreSQL
    B->>A: POST /auth/login email + password
    A->>S: bloqueo progresivo por par email+IP
    S->>D: lee login_attempts 15 min
    A->>D: busca usuario, compara bcrypt o hash ficticio
    alt 2FA activa
        A-->>B: MfaChallenge mfa_token 5 min
        B->>A: POST /auth/2fa/login código TOTP o respaldo
        A->>S: verify_2fa sin comparar last_used
    end
    A->>D: create_session UserSession max 5 activas
    A-->>B: cookies HttpOnly whetzy_access 30 min y whetzy_refresh 30 d + tokens en JSON
    B->>A: petición con cookie o Bearer
    A->>S: get_current_user comprueba jvs y sid vivo
    B->>A: POST /auth/refresh
    A->>D: sesión viva y jvs ok
    A-->>B: par nuevo, el refresh anterior sigue valiendo
    B->>A: POST /auth/logout
    A->>D: jwt_version +1 y todas las UserSession revocadas
```

### Diagrama 5 — Capas de autorización

```mermaid
flowchart TD
    R["Petición"] --> RL["Límite de tasa por IP y cubo<br/>auth / tutor / api"]
    RL --> CS{"POST/PUT/PATCH/DELETE<br/>con cookie de sesión?"}
    CS -->|si| OR{"Origin o Referer<br/>en la lista permitida?"}
    OR -->|no| F403["403 CSRF"]
    OR -->|si| ROUTE
    CS -->|no| ROUTE["Ruta"]
    ROUTE --> P{"Política de la ruta"}
    P -->|public| OK["ejecuta"]
    P -->|user| U["get_current_user<br/>Bearer o cookie, jvs, sid"]
    U --> T{"require_tier?<br/>free 0, plus 1, pro 2, creator 3"}
    T -->|"no llega"| F2["403 tier"]
    T --> OK
    P -->|admin JWT| O["require_owner_2fa<br/>role owner + 2FA"]
    O --> OK
    P -->|admin clave| K["X-Admin-Key en claro<br/>sin 2FA, sin comprobar entorno"]
    K --> OK
```

### Diagrama 6 — Puntos de fallo de seguridad (resumen visual)

```mermaid
flowchart LR
    A["Atacante"] -->|"S-1 clave admin filtrada"| C["Edición de contenido, analítica, push"]
    A -->|"S-6 rotar IP"| L["Credential stuffing sin bloqueo por cuenta"]
    A -->|"S-5 reutilizar TOTP"| T["Segundo factor reutilizable ~90 s"]
    A -->|"S-3 robo de refresh"| R["Sesión viva hasta 30 días"]
    A -->|"S-2"| M["/metrics público: rutas y tráfico"]
    O["Dueño"] -->|"S-7 ENVIRONMENT sin fijar"| E["Proveedor OAuth test, CORS localhost, init_db"]
```

## 3. Lectura de subsistema (auth, autorización, privacidad)

## 1. Cómo se autentica un usuario

**Email y contraseña**
- Registro: `backend/app/api/v1/endpoints/auth.py:110-183`. Exige `age_confirmed` (auth.py:116). Hash bcrypt (security.py:56-57). Contraseña 8-128 caracteres (`backend/app/schemas/user.py:32`). Abre sesión y devuelve tokens (auth.py:167-180). No exige email verificado para entrar.
- Login: `auth.py:213-298`. Email normalizado a minúsculas (auth.py:231). Bloqueo progresivo (auth.py:234-249). Comparación con hash ficticio si no existe usuario (auth.py:255-256, `_DUMMY_HASH` en security.py:44). Cuenta inactiva sin gracia de borrado → 403 (auth.py:276-286).
- Verificación de contraseña: `security.py:60-66`. Bcrypt con 12 rondas (security.py:35) y truncado a 72 bytes (security.py:36, 39-40).
- Login completo: `complete_login`, `auth.py:184-210` (recupera cuenta en gracia, registra intento, crea sesión, emite tokens, pone cookies).

**OAuth (`backend/app/api/v1/endpoints/oauth.py`)**
- Proveedores: GitHub, Google y Apple (`oauth.py:88-121`). Un proveedor sin credenciales responde 404 en `/start` (oauth.py:165-166). Lista de configurados en `oauth.py:143-154`.
- `/start` (oauth.py:158-228): `state` aleatorio guardado en BD con TTL de 10 min (oauth.py:61, 176-183), PKCE S256 (oauth.py:64-72, 202), cookie HttpOnly con el `state` (oauth.py:221).
- `/callback` GET (oauth.py:231-242). Apple vuelve por POST `/apple/callback` (oauth.py:245-261).
- `_complete` (oauth.py:264-375): el `state` de la query debe igualar la cookie (oauth.py:274). Se valida y consume en BD, con caducidad (oauth.py:278-290). Se canjea el código con PKCE (oauth.py:376-402).
- Identidad: Google exige `email_verified` (oauth.py:431-433). GitHub toma `email` de `/user` sin mirar `verified` y solo consulta `/user/emails` (primary y verified) si falta (oauth.py:416-426). Apple exige `id_token` firmado, `nonce`, `aud` e `iss` (`backend/app/services/apple_signin.py:73-94`) y `email_verified` (apple_signin.py:97-104).
- Cuenta: `_find_or_create_user` (oauth.py:463-530). Si ya existe una cuenta con ese email sin verificar, se rechaza (oauth.py:489-490). Si existe y está verificada, se enlaza sin preguntar. Las cuentas nuevas nacen con `email_verified=True` (oauth.py:508).
- Con 2FA activa, OAuth no abre sesión: deja cookie `whetzy_mfa` y redirige a `/auth?mfa=1` (oauth.py:349-357).

**Segundo factor (TOTP) y códigos de respaldo**
- Alta: `backend/app/api/v1/endpoints/auth_hardening.py:126-145` (`setup`, QR en SVG). La API no deja rehacer si ya está activa (`security.py:639-641`, 409).
- Activación: `auth_hardening.py:147-168`. TOTP con `valid_window=1` (`security.py:685`).
- Verificación en sesión: `auth_hardening.py:185-205` y `security.py:695-740`. Acepta TOTP o un código de respaldo de un solo uso (`security.py:721-737`).
- Desactivación: `auth_hardening.py:239-256`. Exige un código.
- Login en dos pasos: el login devuelve `MfaChallenge` con `mfa_token` (`auth.py:288-295`). `POST /auth/2fa/login` (`auth_hardening.py:259-298`) valida el token, el `jvs` y el bloqueo, y completa el login.

## 2. Tokens, sesiones, cookies y CSRF

**Tipos de token** (`backend/app/core/security.py`)

| Token | Algoritmo | Caducidad | Lectura |
|---|---|---|---|
| access | HS256 por defecto (`config.py:65`); RS256 si `JWT_PRIVATE_KEY` (security.py:70-77) | 30 min (`config.py:68`, security.py:110) | claims `sub,type,iat,exp,jvs,sid` (security.py:88-99) |
| refresh (JWT) | igual | 30 días (`config.py:69`, security.py:134) | `type=refresh` |
| mfa | igual | 5 min (security.py:121-125) | no es sesión; `verify_token` exige el tipo |
| unsubscribe | igual | 400 días (security.py:114-118) | solo para el enlace de baja |

- Verificación: prueba RS256 con `JWT_PUBLIC_KEY` y luego HS256 con `SECRET_KEY` (security.py:141-150). Exige el tipo esperado (security.py:153-174).
- Refresh opaco en BD (`create_opaque_refresh_token`, `refresh_token_rotation`, security.py:360-463, con detección de reutilización): **no tiene llamadores en la app**. Solo lo usan tests (`backend/tests/test_auth_hardening.py:175,207`).
- Tokens de un solo uso en BD, guardados por SHA-256: verificación de email 24 h (auth.py:154, 658; uso con UPDATE condicional en auth.py:580-600); reset de contraseña 1 h (auth.py:680; `used` en auth.py:~736-740).

**Rotación y revocación**
- `POST /auth/refresh` (auth.py:300-401) emite un par nuevo y **no revoca el refresh anterior**. Solo actualiza `last_activity` de la sesión (auth.py:368-372). Comprueba `jvs` (auth.py:353) y sesión viva (auth.py:365).
- Cada request autenticada comprueba `jvs == user.jwt_version` (security.py:219-223) y que la sesión (`sid`) no esté revocada (security.py:226; `session_is_live` en security.py:235-251). Un token sin `sid` (anterior) sigue valiendo hasta caducar (security.py:245-247).
- `jwt_version` sube en: logout (auth.py:421), cambio de contraseña (auth.py:533), reset (security.py / auth.py:736), cierre de sesiones desde admin (`admin_users.py:230-237`), borrado de cuenta (`account_deletion.py:142`) y purga (`account_deletion.py:238`).
- `POST /auth/logout` (auth.py:403-441) cierra **todas** las sesiones del usuario: sube `jvs` y marca todas sus `UserSession` como revocadas (auth.py:421-430).
- Sesiones: `create_session` (security.py:469-516) guarda fingerprint SHA-256 de UA+IP y, si hay 5 activas en los últimos 30 días, revoca la más antigua (security.py:494-505).
- El comentario de auth.py:350 dice que activar 2FA sube `jwt_version`. `enable_2fa` (security.py:668-693) no lo hace.

**Cookies** (`backend/app/core/cookies.py`), valores leídos del código:
- `whetzy_access` y `whetzy_refresh`: `HttpOnly=True` (cookies.py:67), `path="/"` (cookies.py:70), `Secure = COOKIE_SECURE or cross_site` (cookies.py:60; `COOKIE_SECURE` por defecto True, `config.py:71`), `SameSite` "none" si producción sin `COOKIE_DOMAIN`, si no "lax" (cookies.py:55, 61). `Domain=COOKIE_DOMAIN` solo si está definido (cookies.py:72-73). `max_age`: 30 min el access (cookies.py:88), 30 días el refresh (cookies.py:94).
- `whetzy_logged_in=1`: `HttpOnly=False` (cookies.py:101), 30 días.
- `whetzy_mfa`: HttpOnly, 5 min (cookies.py:117-133).
- `whetzy_oauth_state` y `whetzy_oauth_lang`: HttpOnly, 10 min. Para Apple, `SameSite=None` y `Secure` (cookies.py:139-146, 149-179).
- Los tokens también van en el cuerpo JSON de login, registro y refresh (`schemas/user.py:117-120`).
- `get_current_user` acepta Bearer y, si falta, la cookie (security.py:186-190).

**CSRF** (`backend/app/core/csrf.py`, montado en `backend/app/main.py:105-110`)
- Aplica a POST, PUT, PATCH y DELETE (csrf.py:38) **solo si la petición trae cookie de sesión** (csrf.py:67).
- Exige `Origin`, o el origen del `Referer`, dentro de `settings.active_cors_origins` (csrf.py:42-53, 68-74). `Origin: null` se rechaza.
- Excepción por ruta exacta: `/api/v1/auth/oauth/apple/callback` (main.py:109; csrf.py:18-23, 65-66).

## 3. Roles, niveles de plan y comprobaciones

**Roles de cuenta**
- `User.role` ∈ {`user`, `owner`} (`backend/app/models/user.py:144`). `User.is_admin` es un flag aparte (user.py:55). `is_owner` compara `role == "owner"` (user.py:116).
- El dueño se crea o actualiza al arrancar (`backend/app/services/bootstrap_owner.py:66-76`).
- `require_owner` y `require_admin` (`backend/app/api/v1/endpoints/admin.py:44-77`): exigen `role == "owner"` (403) y 2FA activa (403 `2fa_required`). `require_admin` es un alias de `require_owner`.
- Aplicación: `admin_academic.py:18` y `admin_studio.py:25` (router entero), `admin_users.py` (`require_owner_2fa` en líneas 74, 114, 246, 310), `admin_moderation.py:58,119`, `ml.py:33,89,94`.
- Acceso por clave de administrador (no JWT), `static_key_matches` (`backend/app/core/admin_auth.py:44-62`): `content.py:27-29` (5 rutas), `analytics.py` (4 rutas), `push.py:36-42`.

**Niveles de plan** (`backend/app/core/entitlements.py`)
- Rangos: free 0, plus 1, pro 2, creator 3 (entitlements.py:33-38).
- `effective_tier` (entitlements.py:74-83): mayor de la suscripción pagada y del plan ganado por referidos, si ambos siguen en fecha. Con `is_premium` y sin tier, cuenta como plus (entitlements.py:77-78). Si la suscripción caducó, cuenta como free (entitlements.py:79-80).
- `user_meets_tier` (entitlements.py:46-63) y `require_tier` (entitlements.py:87-101, 403 si no llega).
- Usos: `tutor.py:65` (`require_tier("plus")`), `tutor.py:68` (modo profundo exige pro), `quiz.py:37` (examen exige plus, salvo `is_admin`), `content_quota.py:50`, `tutor_quota.py:50` (bypass para admin u owner), `instructor_marketplace.py:170-171` (creator, o admin u owner), `models/user.py:133` (`tutor_deep_access` = pro), `models/user.py:143`, `certification.py:106`.
- `require_tier` no contempla el rol owner: el bypass vive en cada sitio concreto.

**Matriz de autorización** (`backend/app/core/authz.py`, `backend/tests/authz_matrix.json`)
- Cada ruta se clasifica por sus dependencias: `admin` si cuelga de `require_admin`, `require_owner`, `_require_admin_key` o `_require_admin` (authz.py:36-44); `user` si cuelga de `get_current_user` (authz.py:45-50); `public` en otro caso (authz.py:79-85).
- El JSON tiene 192 filas: 90 `user`, 60 `admin`, 42 `public`. Lo compara `backend/tests/test_authz_matrix.py`.

## 4. Rutas de script con firma HMAC

- **No existe `backend/app/core/admin_signing.py`.** La firma HMAC está en `backend/app/core/admin_auth.py`.
- En el snapshot base, el almacén de nonces era memoria por proceso. En la rama #488, staging/production usa claim atómico PostgreSQL y persiste solo SHA-256; esta variante está pendiente de tests y despliegue.
- `require_admin` (admin_auth.py:116-145) acepta HMAC o clave en claro. La clave en claro se rechaza si `ENVIRONMENT == production` (admin_auth.py:136-140).
- **Ninguna ruta usa `require_admin` de `admin_auth`.** Solo lo importan `authz.py:40` y `tests/unit/test_admin_auth.py`. Las rutas usan `static_key_matches` (admin_auth.py:44-62): comparación en tiempo constante, sin distinguir entorno, y registra cada uso con método, ruta e IP, nunca la clave.
- No encontré en el repo ningún cliente que firme con `X-Admin-Signature`.
- Sin `CONTENT_ADMIN_KEY` no se abre nada (admin_auth.py:53-54, 71-73).

## 5. Límites de tasa y bloqueos

**Límite por IP** (`backend/app/core/security_middleware.py`, `rate_limiter.py`)
- Clave de IP: `client_ip` lee `X-Forwarded-For` por la derecha, saltando `TRUSTED_PROXY_HOPS` (security_middleware.py:37-52; `config.py:48,50`). `TRUST_PROXY_HEADERS` vale True por defecto.
- Cubos y claves (security_middleware.py:80-89, 115-119): `"{ip}:auth"` para login, register, forgot, reset, resend, verify-email, `/auth/oauth` y `/auth/2fa`, con `AUTH_RATE_LIMIT`=60 por minuto (`config.py:85`, `main.py:125-129`). `"{ip}:tutor"` para `/api/v1/tutor`, con el mismo límite. `"{ip}:api"` para el resto, con `DEFAULT_RATE_LIMIT`=120 (`config.py:86`). `/health`, `/docs` y `/redoc` quedan fuera (security_middleware.py:112-113).
- Ventana fija de 60 s. Cuenta todas las peticiones, no solo las fallidas. 429 con `Retry-After` (security_middleware.py:121-127).
- Almacén en el snapshot histórico: `InMemoryRateLimiter` por worker o Redis opcional. En la rama #488, staging/production selecciona `PostgresRateLimiter` independientemente de `REDIS_URL`; el contador de ventana compartida se actualiza mediante upsert condicional y la clave IP+cubo se guarda como HMAC. En desarrollo local sigue disponible memoria y Redis opt-in.
- Estadísticas de denegaciones por IP y cubo para el panel (rate_limiter.py:19-49).

**Bloqueo progresivo por cuenta** (`security.py:303-357`)
- Clave: **par (email, IP)**, no la cuenta sola.
- Cuenta fallos en `login_attempts` de los últimos 15 min (security.py:303-304, 307-318). A partir de 5 fallos, espera `2^(n-5)` s desde el último (security.py:320-327). Responde 429 (auth.py:247).
- Un login correcto borra los fallos de ese par (security.py:343-355).
- También cuentan los códigos 2FA erróneos, en `/auth/2fa/verify` y `/auth/2fa/disable` (`auth_hardening.py:171-182`, 227-230, 286-291) y en `/auth/2fa/login`.
- Desbloqueo manual: acción `unlock` de admin, que borra todos los fallos de ese email, sea cual sea la IP (`admin_users.py:263-267`).

## 6. Ciclo de vida de la cuenta

- **Alta** (auth.py:110-183): fila en `users` con `email_verified=False`. Token de verificación de 24 h. Sesión inmediata.
- **Verificación**: `POST /auth/verify-email` (auth.py:546-607). `resend-verification` invalida los enlaces anteriores (auth.py:624-665). **El login no exige email verificado.** La falta de verificación bloquea economía y antifraude (`economy.py:440`, `antifraud.py:112`).
- **Suspensión** (back-office): `account_lifecycle.suspend` fija `suspended_at` (account_lifecycle.py:119-126) y `is_active` se deriva de la suspensión y del borrado (account_lifecycle.py:114-117). Con `is_active=False`, `get_current_user` responde 403 (security.py:213-215) y el login también (auth.py:276-286).
- **Borrado** (`DELETE /auth/me/account`, auth.py:448-473; `account_deletion.py:129-155`):
  - Desactiva la cuenta, sube `jwt_version`, revoca refresh_tokens y cancela la suscripción en Paddle si existe (`account_deletion.py:141-152`).
  - Abre una solicitud `gdpr_requests` tipo `deletion` con 30 días de gracia (`account_deletion.py:43`).
  - Recuperación: si se inicia sesión durante la gracia y no hay suspensión, se cancela el borrado (`account_deletion.py:156-190`; auth.py:192). Una contraseña sola no basta, hace falta el segundo factor (auth.py:276-277, 288-295).
- **Purga**: bucle cada 6 h con lock consultivo (`account_deletion.py:44`, 304-; arranque en `main.py:74`). `purge_due` (account_deletion.py:265-) y `_purge_user` (account_deletion.py:193-262):
  - Borra, en orden, las tablas de `_OWNED_TABLES` (account_deletion.py:51-77, que incluye `user_sessions`, `refresh_tokens`, `user_2fa`, `push_subscriptions`, `oauth_accounts`) y los `login_attempts` por email (account_deletion.py:211).
  - Desvincula `analytics_events`, `audit_log` y `campaign_clicks` (`_DETACHED_TABLES`, account_deletion.py:79).
  - Anonimiza la fila de `users`: email `deleted-…@deleted.invalid`, sin contraseña, sin nombre, sin tier (account_deletion.py:229-262).
- **Tablas que se conservan y por qué** (`_KEPT_TABLES`, account_deletion.py:85-99): `certification_purchases`, `paddle_subscriptions`, `stripe_customers` (registro de pago); `credit_ledger`, `credit_expense_caps`, `promo_code_redemptions`, `referral_codes`, `referrals` (registro económico); `fraud_review_queue` (antifraude); `duels` (también es del otro alumno); `gdpr_requests` (prueba del cumplimiento); `admin_action_log` (registro del titular). El motivo está en el propio fichero (account_deletion.py:12-19 del docstring). Se conservan porque apuntan a una fila de `users` ya anonimizada.
- **Exportación** (`GET /export/data`, `backend/app/api/v1/endpoints/export.py:24-34`): `data_export.build_export` (`backend/app/services/data_export.py:152-204`) recorre toda tabla con FK a `users` (data_export.py:126-134) y deja constancia como `gdpr_requests` tipo `export` (data_export.py:207-211).

## 7. Datos personales y retención declarados en el código

- **Retención** (`backend/app/services/periodic.py`):
  - 90 días: `login_attempts`, `audit_log` (periodic.py:57, 327-328); sesiones sin actividad (periodic.py:331).
  - 30 días: `device_fingerprints` (periodic.py:58, 332).
  - 90 días: user-agent y referrer de `campaign_clicks` (periodic.py:342-349).
  - 90 días: IP de `admin_action_log` (periodic.py:355-363).
  - `analytics_events`: sin plazo; `ANALYTICS_EVENTS_RETENTION_DAYS=0` (`config.py:236`; periodic.py:366-375).
  - La purga corre desde `periodic_jobs_loop` (periodic.py:443).
- **Exclusiones de la exportación** (`data_export.py:41-43`, 97-100): `hashed_password`, `secret_key`, `backup_codes`, `token_hash`, `p256dh`, `auth`. Las huellas de dispositivo y la cola antifraude no salen (`EXCLUDED`).
- **Declaración CCPA** (`backend/app/api/v1/endpoints/privacy.py:78-` y `:122-`): categorías, destinatarios (Railway, Cloudflare, Stripe, Groq) y "no se vende".
- **Logs**:
  - `user_id` del log JSON siempre queda en "-": `set_user_id` no se llama en ningún sitio (`backend/app/core/logging.py:39-40, 54`).
  - El log de acceso usa solo la ruta sin query (logging.py:118-124).
  - El log de correo registra `to=` (email.py:545-548, 661).
  - El log de administración registra la IP (admin_auth.py:57-61).
  - La auditoría guarda IP y user-agent en `audit_log` (security.py:743-795; `models/auth.py:113-114`).
- **Sentry**: `send_default_pii=False` (`backend/app/core/error_tracking.py:50`), sin `before_send`. `set_user_context` retorna si el id es "-" (error_tracking.py:67-68), así que nunca se adjunta usuario desde el middleware.
- Campos personales del modelo: `users` (`backend/app/models/user.py`): email, username, display_name, language, ccpa_opt_out (user.py:189), marketing_emails_opt_out (user.py:66), age_confirmed (user.py:184).

## 8. Diferencias entre ENVIRONMENT=production y development

`ENVIRONMENT` vale `development` por defecto (`config.py:35`). Cada diferencia:

1. `config.py:131-154`: en producción, `SECRET_KEY` debe ser distinta de las de ejemplo y tener 32 caracteres o más, o el arranque falla.
2. `config.py:166-172`: en producción se quitan los orígenes localhost y 127.0.0.1 de CORS. En otros entornos no.
3. `cookies.py:55-62`: en producción sin `COOKIE_DOMAIN`, las cookies van con `SameSite=None` y `Secure`. En otros entornos, `SameSite=Lax` (salvo `COOKIE_SECURE`).
4. `main.py:41-43`: en development, `init_db()` crea tablas al arrancar. En producción no.
5. `main.py:59-66`: si no hay proveedor de correo, en producción es `logger.error`; en otro caso, `info`.
6. `main.py:132`: HSTS activo si `ENVIRONMENT != development`, es decir, también en staging.
7. `auth.py:610-621`: en producción sin proveedor de correo, `forgot-password` y `resend-verification` responden 503.
8. `email.py:556`: la salida de correo a fichero (`EMAIL_OUTBOX_DIR`) se desactiva en producción.
9. `oauth.py:129-134`: el proveedor de prueba `test` existe si `ENVIRONMENT != production`. Incluye staging. Su rama de login sin credenciales está en `oauth.py:185` y `oauth.py:294`.
10. `quiz.py:612-617`: `force_question_id` responde 403 en producción.
11. `admin_auth.py:136-140`: la clave en claro se rechaza en producción **solo dentro de `require_admin`**, que no usan rutas. `static_key_matches` (las rutas reales) no mira el entorno.
12. `seed.py:105` y `content_loader.py:460`: ramas solo en development (solo leí la línea por grep).
13. `error_tracking.py:42-43`: el sample rate por entorno solo aplica si no se pasa. `main.py:31` pasa siempre `SENTRY_TRACES_SAMPLE_RATE` (`config.py:226`, 0.1), así que no hay diferencia real.
14. `main.py:96-97`: `/docs` y `/redoc` dependen de `DEBUG`, no de `ENVIRONMENT`. Son iguales en todos los entornos.
15. `main.py:26`: el nivel de log depende de `DEBUG`.
16. Fuera de `ENVIRONMENT`: `PADDLE_ENVIRONMENT` decide sandbox o production en pagos (`config.py:379`, `paddle_billing.py:53`).

## 9. Tests de seguridad existentes (solo rutas)

- `backend/tests/test_auth_hardening.py`, `backend/tests/test_auth_hardening_integration.py`, `backend/tests/integration/test_p0b_auth_hardening.py`
- `backend/tests/unit/test_2fa_login.py`, `backend/tests/unit/test_jwt_alg_confusion.py`, `backend/tests/unit/test_jwt_rs256.py`
- `backend/tests/unit/test_admin_auth.py` (HMAC y clave en claro)
- `backend/tests/unit/test_admin_owner_only.py`, `backend/tests/unit/test_entitlements.py`
- `backend/tests/unit/test_cookies.py`, `backend/tests/unit/test_security_headers.py`
- `backend/tests/integration/test_csrf_origin.py`, `backend/tests/test_e2e_cors_contract.py`
- `backend/tests/integration/test_oauth.py`, `backend/tests/integration/test_oauth_apple.py`, `backend/tests/integration/test_oauth_idioma.py`
- `backend/tests/unit/test_account_deletion.py`, `backend/tests/integration/test_account_lifecycle.py`, `backend/tests/integration/test_export_complete.py`
- `backend/tests/test_authz_matrix.py`, `backend/tests/test_rate_limiter.py`, `backend/tests/test_rate_limit_buckets.py`
- `backend/tests/test_privacy_endpoints.py`, `backend/tests/test_admin_audit_coverage.py`

No ejecuté ningún test. Solo comprobé que existen.

## NO VERIFICADO

- No leí el contenido de los tests, solo sus rutas. No ejecuté nada.
- No leí `.env` ni valores de producción. Las variables de Railway y Cloudflare no se revisaron.
- Apple: según su propio docstring (`apple_signin.py:1-5`), no está verificado contra Apple (H.2).
- `models/oauth.py`, `models/password_reset.py`, `models/email_verification.py`, `schemas/user.py` (salvo las líneas citadas) y `services/user_lookup.py` no los leí.
- `admin_users.py` y `admin_moderation.py` solo los leí por sus guardas, no las acciones completas. `reports.py` no lo leí.
- `privacy.py` (derechos y textos) y los textos legales de i18n (`legal.*`) no los leí.
- `bootstrap_owner.py` solo leí las líneas 66-78.
- `quiz.py:612`, `seed.py:105`, `content_loader.py:460` y `telemetry.py:34` los conozco solo por grep.
- Si en producción hay `REDIS_URL` real o no, no lo sé. Sin Redis, el límite de tasa es por proceso.
- `refresh_tokens` recibe filas nuevas solo desde código sin llamadores; no comprobé si quedan filas antiguas en producción.


## 4. Lo que **no** se revisó en esta auditoría

- Contenido de los tests de seguridad (solo sus rutas); `pip-audit`/`npm audit` no se ejecutaron; secretos de Railway/Cloudflare no se leyeron; no hubo pruebas dinámicas (DAST), ni revisión de XSS en el frontend, ni de cabeceras reales en producción (salvo `/metrics`). La ausencia de un hallazgo en este documento **no** prueba su ausencia en el sistema.


## Addendum de seguridad — 2026-11-28, rama #488

Este informe conserva sus observaciones del snapshot `7b145b8f` (2026-11-02). Las filas que siguen abiertas no se cierran por el mero hecho de escribir mitigaciones en una rama.

- **W1 anti-replay HMAC:** la rama #488 añade claim PostgreSQL atómico y almacenamiento de hash SHA-256; falla con 503 si la DB no está disponible. No se ha probado ni desplegado.
- **S-4 2FA:** el código actual de la rama activa 2FA con `cut_other_sessions=True`, sube `jwt_version` y revoca sesiones; se añadió test de regresión para esa transición. Está escrito, no ejecutado; por tanto la remediación queda pendiente de aceptación.
- **S-6:** el rate limit por IP+cubo usa PostgreSQL compartido en la rama #488 y falla cerrado con 503 si falla la DB. La debilidad independiente del bloqueo progresivo por par email+IP sigue abierta; rotar IP todavía evade esa capa. No se afirma que la protección de producción haya cambiado.
- **S-1** tiene remediación de las 10 rutas script-admin originales en la rama #488; se añadió cobertura estructural de las diez dependencias HMAC. Aún hay que ejecutar pruebas y revisar otros routers o superficies administrativas no incluidas en `content.py`, `analytics.py` y `push.py`.

Los workflows observados no ejecutaron ningún step (`steps=[]`); no hay resultados PASS/FAIL de pruebas. No se inspeccionaron Railway, secretos, logs privados ni variables de producción.
