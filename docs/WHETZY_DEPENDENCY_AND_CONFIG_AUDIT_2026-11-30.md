# Whetzy — inventario de dependencias y configuración
**Fecha:** 2026-11-30 · **PR:** #489 · **Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**SHA auditado:** `e6b7f6e896cd886e36532fb2739946b92d470a69`

## T09 — Inventario de dependencias (estático)

### Backend Python
- `backend/requirements.txt`: 34 entradas activas de dependencias; las 34 usan versiones directas exactas con `==`.
- No se encontró `uv.lock`, `poetry.lock`, `Pipfile.lock` ni un lockfile Python equivalente en el árbol.
- El pinning directo no congela todas las dependencias transitivas: sin hashes/lock completo, dos instalaciones futuras pueden resolver transitive dependencies diferentes si cambian los metadatos upstream.
- CI instala requirements y herramientas adicionales por separado (pip-audit, pytest-cov, mypy, Ruff, types-passlib); el entorno completo no está descrito por un lock único.

### Frontend Node
- `frontend/package.json`: 25 dependencies, 16 devDependencies y 1 optionalDependency.
- `frontend/package-lock.json`: lockfileVersion 3, 389 entradas package (sin contar raíz); las 389 tienen `resolved`, `integrity` y `license` en los datos estáticos examinados.
- CI usa `npm ci`, que consume el lockfile, y `npm audit --audit-level=high`.

### GitHub Actions / supply chain
- 13 referencias `uses:` observadas en `.github/workflows/ci.yml`; se usan tags mayores (`@v7`, `@v6`), no SHA completos inmutables.
- Es una oportunidad de endurecimiento supply-chain: revisar publisher, release/tag y compatibilidad y fijar SHA completo con comentario de versión; no cambiar automáticamente en esta tanda.
- No se encontró lockfile Python; la reproducibilidad backend es inferior a la de npm.

### Licencias
- El lockfile registra metadatos de licencia en todos los paquetes examinados, pero eso no equivale a aprobación legal de compatibilidad para redistribución/comercialización.
- `scripts/check_source_licenses.py` protege el índice de fuentes educativas, no sustituye un inventario SBOM de dependencias ni un análisis legal de cada licencia transitive.
- `requirements.txt` tiene versiones directas exactas; no se verificó la licencia transitiva del entorno Python en esta sesión.

## T10 — Configuración y secretos (inspección acotada)

- `.gitignore` excluye `.env` y `*.local.env`; `.dockerignore` excluye `.env` y `*.local.env`.
- Los únicos archivos con nombre `.env` rastreados en el árbol son `.env.example` y `frontend/.env.production`.
- `.env.example` es un template de configuración que enumera nombres de variables secretas y públicas; no se publica aquí ningún valor.
- `frontend/.env.production` contiene claves `VITE_*` para configuración pública de build (URL API y correo de feedback); no debe alojar secretos porque Vite los expone al bundle.
- El Dockerfile copia requirements, backend app/alembic/scripts y content; no copia `frontend/.env.production` ni el árbol frontend.
- No se leyó ni se consultó el contenido de GitHub Actions Secrets/Variables. No se ejecutó Gitleaks/TruffleHog ni un secret scanner equivalente.

## Hallazgos y acciones

| ID | Hallazgo | Severidad | Acción |
|---|---|---|---|
| DEP-01 | Backend solo fija versiones directas; no lock transitivo ni hashes | MEDIUM | Evaluar lock reproducible (pip-tools/uv) sin cambiar stack, revisar impacto Railway/CI |
| DEP-02 | Actions referenciadas por tag mayor, no SHA inmutable | MEDIUM | Pinning por SHA tras verificar versiones y permisos |
| DEP-03 | Lock npm tiene integrity/licencia en 389 entradas | POSITIVE | Mantener `npm ci` y lock en PR |
| SEC-ENV-01 | `.env` excluido por git/docker ignore; envs rastreados son template y VITE config | PARTIAL | Ejecutar secret scan sobre historial/branch y revisar build artifact |
| SEC-ENV-02 | Secrets de GitHub no visibles desde esta conexión | UNKNOWN | Revisión autorizada de settings/permisos por owner/admin |

## Estado

- T09: PASS — inventario estático de manifiestos/lockfiles.
- T09 seguridad de dependencias: UNVERIFIED — no se ejecutaron pip-audit/npm audit en runner.
- T10: IN_PROGRESS — higiene de archivos/config documentada; escaneo de secretos e historial pendiente.
- No se actualizaron dependencias ni actions; no se modificó código de runtime.
