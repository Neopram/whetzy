> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Decisiones y trabajo pendiente

## 1. Decisiones irreversibles (índice de ADR)

Texto íntegro en [`docs/DECISIONS.md`](docs/DECISIONS.md) (2.477 líneas en `master`, ADR-1…ADR-98). Esta tabla es el índice generado de sus títulos; **no la modifiqué ni resumí el contenido**.

| ADR | Título | Ubicación |
|---|---|---|
| ADR-1 | Monolith, not microservices (2026-09-07) | `docs/DECISIONS.md:3` |
| ADR-2 | Groq + qwen3.8-27b for AI tutor (2026-09-07) | `docs/DECISIONS.md:13` |
| ADR-3 | Alembic with auto-stamp in start.sh (2026-09-08) | `docs/DECISIONS.md:23` |
| ADR-4 | DKT with torch optional + EWA fallback (2026-09-08) | `docs/DECISIONS.md:35` |
| ADR-5 | Ledger-based orchestration (2026-09-08) | `docs/DECISIONS.md:45` |
| ADR-6 | Parallel workers over shared files (2026-09-08) | `docs/DECISIONS.md:55` |
| ADR-7 | Recurring cron task for session continuity (2026-09-08) | `docs/DECISIONS.md:65` |
| ADR-8 | Raw token never stored; SHA-256 hash only (2026-09-08) | `docs/DECISIONS.md:75` |
| ADR-9 | Executable practice is measured per track, and some tracks are exempt (2026-09-15) | `docs/DECISIONS.md:83` |
| ADR-10 | JavaScript runtime via Blob-URL Web Worker, not eval or iframe (2026-09-18) | `docs/DECISIONS.md:136` |
| ADR-11 | Contenido solo desde fuentes gratuitas y legales (2026-09-18) | `docs/DECISIONS.md:171` |
| ADR-12 | Herramientas externas de autoría fuera de la app; `notebooklm-mcp` no se adopta (2026-09-18) | `docs/DECISIONS.md:199` |
| ADR-13 | Social login antes de tiendas; Sign in with Apple obligatorio en cuanto exista otro OAuth (2026-09-18) | `docs/DECISIONS.md:226` |
| ADR-14 | Modelos y tokens: sin Opus ni Fable en sesiones autónomas; Haiku por defecto (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:246` |
| ADR-15 | Coste cero hasta 5.000 usuarios (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:267` |
| ADR-16 | Rail de pagos y entidad: decidir con datos, no con prisa (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:284` |
| ADR-17 | Español e inglés son dos segmentos, un producto (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:306` |
| ADR-18 | Despliegue autónomo: un solo push verificado por sesión (ACEPTADA 2026-09-18; resuelve H.16) | `docs/DECISIONS.md:322` |
| ADR-19 | Preparado para un millón sin pagar por un millón (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:343` |
| ADR-20 | Verificación adversaria obligatoria para cada DONE (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:358` |
| ADR-21 | Precio Pro $14.99/mes (2026-09-18) | `docs/DECISIONS.md:373` |
| ADR-22 | B2B antes que escalar B2C (2026-09-18) | `docs/DECISIONS.md:395` |
| ADR-23 | YouTube como canal de distribución primario (2026-09-18) | `docs/DECISIONS.md:409` |
| ADR-24 | Ventana de adquisición Coursera+Udemy (2026-09-18) | `docs/DECISIONS.md:419` |
| ADR-25 | Meta de contenido: 100 cursos × 27 tracks (2026-09-18) | `docs/DECISIONS.md:429` |
| ADR-26 | Serie 24 scope completo: UI/UX + competencia + video (2026-09-18) | `docs/DECISIONS.md:459` |
| ADR-27 | Distribución dual ES + EN con canales separados (2026-09-18) | `docs/DECISIONS.md:469` |
| ADR-28 | Segmentos de usuario: 5 personas con flujos diferenciados (2026-09-18) | `docs/DECISIONS.md:479` |
| ADR-29 | Marketplace de instructores: revenue share 70/30 (2026-09-18) | `docs/DECISIONS.md:487` |
| ADR-30 | Stack de producción de video 100% gratuito y legal (2026-09-18) | `docs/DECISIONS.md:499` |
| ADR-31 | Competencia indirecta: coexistir y posicionarse como "el siguiente paso" (2026-09-18) | `docs/DECISIONS.md:507` |
| ADR-32 | Métricas de producto: benchmarks del mercado como norte (2026-09-18) | `docs/DECISIONS.md:515` |
| ADR-33 | No hay token ni criptomoneda propia (RECHAZADO 2026-09-18) | `docs/DECISIONS.md:533` |
| ADR-34 | Créditos Whetzy: economía cerrada, sin valor externo (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:575` |
| ADR-35 | Referidos por activación y códigos autogenerados de cinco tipos (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:599` |
| ADR-36 | Stablecoin como rail de pago, nunca como activo (ACEPTADA 2026-09-18; subordinada a H.19) | `docs/DECISIONS.md:632` |
| ADR-37 | Credenciales verificables: Open Badges 3.0 obligatorio, cNFT opcional (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:653` |
| ADR-38 | track32 Solana/Web3 developer en español; segmento 6; Superteam como canal (ACEPTADA 2026-09-18) | `docs/DECISIONS.md:673` |
| ADR-39 | El panel `/admin` se autentica solo con JWT `role=owner`; `X-Admin-Key` no se extiende a él (ACEPTADA 2026-09-19) | `docs/DECISIONS.md:700` |
| ADR-40 | La memoria del proyecto es el repositorio, no un servicio externo (ACEPTADA 2026-09-19) | `docs/DECISIONS.md:731` |
| ADR-41 | Precios y reparto del marketplace: Pro 14,99 $, Pro Max 19,99 $, Creador 99,99 $, 80/20 por venta (DUEÑO, 2026-09-24) | `docs/DECISIONS.md:796` |
| ADR-45 | Control total de la sesión: rama + PR; `master` lo fusiona el dueño a mano (ACEPTADA 2026-09-24; era «ADR-41» en el PR #7 hasta que `master` ocupó ese | `docs/DECISIONS.md:843` |
| ADR-46 | Catálogo total: todos los tracks de la industria, ≥ 50 cursos por track, sobre un corpus abierto descargado y verificado (ACEPTADA 2026-09-24) (meta de volumen sustituida por ADR-54; histórica) | `docs/DECISIONS.md:877` |
| ADR-47 | Valores por defecto de la cola humana, para que la sesión no se detenga (ACEPTADA 2026-09-24; numerada 47 el 2026-09-25 porque `master` ya tenía ADR-4 | `docs/DECISIONS.md:927` |
| ADR-48 | Documentos de planificación paralelos se archivan; el ledger es el único plan (ACEPTADA 2026-09-24) | `docs/DECISIONS.md:966` |
| ADR-49 | Pro Max = tutor IA ilimitado; certificación a 39,99 $ de pago único (DUEÑO, 2026-09-25) | `docs/DECISIONS.md:981` |
| ADR-50 | Aprobación en bloque del dueño y decisiones de la noche del 2026-09-26 (DUEÑO en bloque; valores elegidos por la sesión) | `docs/DECISIONS.md:1028` |
| ADR-51 | Decisiones de la sesión del 2026-09-26 por la noche (delegación total del dueño; valores elegidos por la sesión) | `docs/DECISIONS.md:1081` |
| ADR-52 | Política de modelos del dueño (DUEÑO, 2026-09-27; sustituye la línea de modelos de ADR-50 y su enmienda del 2026-09-26) | `docs/DECISIONS.md:1099` |
| ADR-53 | Plan del catálogo por cobertura: suelo competitivo, ideal por temario, simulacros reservados y prioridad por demanda (DUEÑO, 2026-09-30; cifras elegid (sustituido por ADR-54; histórico) | `docs/DECISIONS.md:1150` |
| ADR-54 | Catálogo uniforme 32 × 10 (2026-10-01, decisión del dueño). Sustituye el suelo y el ideal de ADR-53. | `docs/DECISIONS.md:1275` |
| ADR-55 | Fuente legal canónica: lo publicado (2026-10-01; el dueño lo delegó en la sesión: «investiga, asume los roles que debas») | `docs/DECISIONS.md:1349` |
| ADR-56 | Fin de la pausa de sesiones (DUEÑO, 2026-10-01) | `docs/DECISIONS.md:1388` |
| ADR-57 | Referidos abiertos ya, sin esperar al «cuándo» de ADR-35 (DUEÑO, 2026-10-01) | `docs/DECISIONS.md:1403` |
| ADR-58 | Los créditos no compran simulacros ni cursos: el acceso lo da el plan; política de privacidad con IP y navegador (DUEÑO, 2026-10-02) | `docs/DECISIONS.md:1452` |
| ADR-59 | Autoría de contenido: Sonnet 5 escribe desde la fuente, por `Workflow`, en paralelo al piloto (DUEÑO, 2026-10-03; enmienda la fila de autoría de ADR-5 | `docs/DECISIONS.md:1471` |
| ADR-60 | Decisiones de producto del 2026-10-10: Knowledge/Retention/Readiness, principio rector y Career Path (DUEÑO) | `docs/DECISIONS.md:1520` |
| ADR-61 | Decisiones del dueño tras la auditoría de integración y de docs (DUEÑO, 2026-10-09; transcrito el 2026-10-16 por la Oleada 0; **confirmado fiel por el | `docs/DECISIONS.md:1595` |
| ADR-62 | Contenido nuevo en espera por consumo de tokens; el contenido de estudio queda como deuda registrada (PROPUESTA de la sesión, 2026-10-16; **firmada po | `docs/DECISIONS.md:1648` |
| ADR-63 | Política de evidencia por fuente y prior del onboarding (PROPUESTA de la sesión, 2026-10-16; **firmada por delegación el 2026-10-22**, ADR-69 #5) | `docs/DECISIONS.md:1662` |
| ADR-65 | Flujo del alumno listo para pruebas (DECIDIDO por delegación expresa del dueño, 2026-10-17) | `docs/DECISIONS.md:1688` |
| ADR-66 | Alta con correo (DECIDIDO por el dueño, 2026-10-17, al fusionar #240) | `docs/DECISIONS.md:1739` |
| ADR-67 | Decisiones D1–D4 de la serie 46 (DECIDIDO por el dueño, 2026-10-19) | `docs/DECISIONS.md:1757` |
| ADR-68 | Fin del veto a la analítica y pase de movimiento por toda la app (DECIDIDO por el dueño, 2026-10-20) | `docs/DECISIONS.md:1772` |
| ADR-69 | Decisiones delegadas del 2026-10-22: cola humana con su valor recomendado (DECIDIDO por delegación expresa del dueño) | `docs/DECISIONS.md:1789` |
| ADR-70 | Decisiones del dueño del 2026-10-22: precios que faltaban, titular, edad mínima y contenido (DUEÑO; y por delegación lo marcado) | `docs/DECISIONS.md:1818` |
| ADR-71 | Decisiones de UI del 2026-10-23, tomadas por delegación del dueño (DELEGACIÓN) | `docs/DECISIONS.md:1841` |
| ADR-72 | Lenguaje visual «estilo Duo» aprobado por el dueño el 2026-10-25: relieve, efectos y un solo PR (DUEÑO) | `docs/DECISIONS.md:1853` |
| ADR-73 | Porcentajes que quedaban ante el alumno e iconos que faltaban, 2026-10-25 (DELEGACIÓN) | `docs/DECISIONS.md:1867` |
| ADR-74 | Compras dentro de la app: RevenueCat con StoreKit y Google Play Billing, 2026-10-26 (DUEÑO) | `docs/DECISIONS.md:1882` |
| ADR-75 | Hoy: una sola acción, el detalle plegado (DUEÑO, 2026-10-26) | `docs/DECISIONS.md:1896` |
| ADR-76 | Huecos legales del 2026-10-26: ley griega, analítica, normas y marcas (DUEÑO) | `docs/DECISIONS.md:1909` |
| ADR-77 | Paddle solo en la web y la app nativa solo con email, 2026-10-26 (DUEÑO) | `docs/DECISIONS.md:1927` |
| ADR-78 | Proyectos: verificación, contenido, tutor, creadores, entradas y créditos (PROPUESTA de la sesión, 2026-10-26; FIRMADA por el dueño el 2026-10-27, H.6 | `docs/DECISIONS.md:1943` |
| ADR-79 | Tipografía disciplinada sin rediseño (DUEÑO, 2026-10-26) | `docs/DECISIONS.md:2020` |
| ADR-80 | Sistema Evidencia: una gramática visual para toda la app y la landing (PROPUESTA de la sesión, 2026-10-26; el dueño pidió proceder; FIRMADA el 2026-10 | `docs/DECISIONS.md:2046` |
| ADR-81 | Decisiones del dueño del 2026-10-27: orden de trabajo, B1–B7, datos y CI (DUEÑO, 2026-10-27) | `docs/DECISIONS.md:2115` |
| ADR-82 | Serie 52: la interfaz al nivel gráfico de las referencias; dirección 52.0 aprobada (DUEÑO, 2026-10-28) | `docs/DECISIONS.md:2132` |
| ADR-83 | El examen certificador se cobra ya y también se desbloquea con créditos (DUEÑO, 2026-10-28; aclara ADR-58) | `docs/DECISIONS.md:2151` |
| ADR-84 | Titular en los textos legales, qué se cobra en noviembre y banco reservado (DUEÑO, 2026-10-29) | `docs/DECISIONS.md:2167` |
| ADR-85 | Vuelve el contenido nuevo, por lotes y empezando por la práctica de certificación (DUEÑO, 2026-10-29) | `docs/DECISIONS.md:2183` |
| ADR-86 | Serie 53: Whetzy idéntico a las maquetas neón; la ejecuta `dreamy-faraday` (DUEÑO, 2026-10-30; sustituye ADR-82 #3 y #4 en lo visual) | `docs/DECISIONS.md:2199` |
| ADR-87 | Sistema de diseño global v2: una sola norma para toda la app (DUEÑO, 2026-10-31; amplía ADR-86) | `docs/DECISIONS.md:2218` |
| ADR-88 | «Idéntico a la maqueta»: qué significa y cómo se mide (DUEÑO, 2026-10-31; amplía ADR-86 y ADR-87) | `docs/DECISIONS.md:2262` |
| ADR-89 | Control total del dueño para cerrar la serie 53: las pantallas sin maqueta se construyen con el lenguaje neón, sin lámina previa (DUEÑO, 2026-10-31; e | `docs/DECISIONS.md:2284` |
| ADR-90 | Modelos de autoría y revisión: Haiku 5.5 escribe y revisa bajo la puerta G1 (PROPUESTA, 2026-10-31; pendiente de firma del dueño) | `docs/DECISIONS.md:2294` |
| ADR-91 | Tamaño por track según su temario, no por la media del mercado (PROPUESTA, 2026-10-31; pendiente de firma del dueño) | `docs/DECISIONS.md:2325` |
| ADR-92 | Lección larga: formato, esquema y autoría (PROPUESTA, 2026-10-31; pendiente de firma del dueño) | `docs/DECISIONS.md:2345` |
| ADR-93 | Sistema visual v3: Manrope, escala 32/24/18/16/14/12/11, paleta y estados; sin barra de escritorio (DUEÑO, 2026-10-31; enmienda ADR-87 #3, #4 y #6) | `docs/DECISIONS.md:2369` |
| ADR-94 | Vender el resultado, no la receta: qué se publica del motor adaptativo (DUEÑO, 2026-11-01; enmienda ADR-71 y ADR-80 §E) | `docs/DECISIONS.md:2382` |
| ADR-95 | Command Center: sin escritura en producción, costes de IA con fuente verificable y módulos futuros condicionados (DUEÑO, 2026-11-01; transcrita) | `docs/DECISIONS.md:2396` |
| ADR-96 | Enmienda propuesta a ADR-72 y ADR-82 #5: el camino de Rutas es una lista y su nodo no lleva relieve (propuesta de la sesión, 2026-10-31; **FIRMADA por | `docs/DECISIONS.md:2420` |
| ADR-97 | Aceptación en bloque del 2026-11-01: las recomendaciones de la sesión coordinadora pasan a ser decisiones del dueño (DUEÑO, 2026-11-01) | `docs/DECISIONS.md:2443` |
| ADR-98 | Cuatro decisiones del dueño tras el informe de una sesión paralela (DUEÑO, 2026-11-01) | `docs/DECISIONS.md:2465` |

Decisiones relevantes **no** recogidas todavía en `master`: **ADR nº 99 de esa rama** (HMAC obligatorio, rama `…-admin-hmac`). Compruébese que ningún otro PR use el mismo número antes de fusionar.

## 2. Decisiones del dueño en esta sesión (2026-11-02), transcritas del chat

| Tema | Decisión | Implementación |
|---|---|---|
| H1 | `ENVIRONMENT=production` no está fijado en Railway; el dueño lo configurará | Pendiente (dueño) |
| H2 | Eliminar `X-Admin-Key` en claro; HMAC en todas las rutas | Rama `admin-hmac` (sin PR) |
| H4 | `Float` → `Numeric(10,2)` | #408 |
| H5 | Índice concurrente parcial | #408 |
| H6 | Opción B: marcar revocada, no borrar | #409 |
| H7 | Opción C: ocultar cifras del catálogo a anónimos y Free (también certificación y habilidades por ruta) | #410 (la API conserva el tamaño del examen; decisión mía a revisar) |
| H8 | Copy de Free sin «sin límite» | #407 |
| H9, H10 | Accesibilidad de campos y foco | #407 |
| Cifras de planes (ADR-98) | Pro Max incluye certificaciones; regalos pueden ser masivos; sesión por defecto 40 min; ocultar cifras del banco | ADR-98 en `master`; implementación parcial |
| Restricciones | No tocar `master`, no fusionar, no `--no-verify`, no migrar producción, no cambiar secretos/precios/límites, no marcar DONE sin pruebas | Respetadas |

## 3. Cola de bloqueos humanos (ledger, `python scripts/ledger.py blocked`)

Salida literal del comando sobre `master`:

```text
Cola HUMAN-BLOCKED (43):

  H.16     DECIDIDA (ADR-50p) — dueño: proteger `master` (PR obligatorio) en GitHub → Branches; sta
  H.12     PRI 0 de seguridad — rotar la `GROQ_API_KEY`. Estuvo commite…
  H.13     CERRADA 2026-10-22 (ADR-70): runners de vuelta desde el 2026-10-21; CI verde en #322
  H.2      Apple Developer Program — y desde 2026-09-18 también bloquea…
  H.3      Google Play Console
  H.5      Submisión a stores
  H.14     iOS no se puede generar ni compilar en este PC (Windows, sin…
  H.6      Cadena de sesiones
  H.7      Rutina remota — única forma de no depender de la app abierta
  H.9      Dispositivo físico o emulador con lector de pantalla real pa…
  H.10     Cohorte beta ≥ 30 usuarios reales (11.8)
  H.17     Ver H.13
  H.18     La cadena solo corre con la app Claude abierta y el PC despi…
  H.20     DECIDIDO (ADR-70): aplazada hasta tener ingresos; textos publicados sin revisión ni marc
  H.23     Abrir la Serie 26 (distribución ES) cuando 24.14 esté DONE
  H.25     DECIDIDO (ADR-70): se aplaza a la primera venta de un instructor (28.7)
  H.27     DECIDIDO (ADR-70): solo Open Badges, sin cNFT (29.10)
  H.28     Grant / bounty de la Solana Foundation o Superteam para trac…
  H.29     DECIDIDO 2026-10-01 (web = Paddle, tiendas = RevenueCat, sin Stripe). Web: `/checkout` h
  H.35     DECIDIDO (ADR-70): anual Pro 149,99 $ y Pro Max 199,99 $ (apagado en piloto); LatAm −40 
  H.38     Afiliación con Python Institute y CompTIA (38.3)
  H.39     3 pilotos B2B gratuitos (38.2, ADR-22)
  H.40     Reclutar 5 instructores fundadores (28.9)
  H.42     DECIDIDA 2026-09-26 (ADR-50j): analítica = PostHog; Mixpanel no se instrumenta
  H.44     Terminar o quitar Firecrawl, Amplitude, Mailchimp y Lusha (a medio conectar)
  H.45     Conectar redes (X, LinkedIn…) en Metricool/Typefully para que la distribución deje de se
  H.46     ¿Monitor de uptime de Sentry para `/health`? (puede consumir cuota de pago)
  H.49     DECIDIDA 2026-09-28 — dueño: la voz a texto del tutor (40.6) usa el mismo proveedor que 
  H.48     CERRADA (ADR-70): no hace falta; ningún código llama a la API
  H.47     ¿Mantener el correo personal del dueño como contacto en la página pública `/evidence` (`
  H.50     Descarga del corpus (`scripts/corpus/`) en el setup script del entorno cloud, para que `
  H.51     Firmar ADR-63 (evidencia por fuente) y los valores del prior. Recomendado: 0,10/0,20/0,3
  H.52     Duelos: opt-out de ligas ⇒ no retar ni ser retado; caducidad a 7 días; sin XP; desempate
  H.53     `exam_pass_predictor` (sin importadores en `backend/app`): retirarlo a `ml/` (recomendad
  H.54     DECIDIDO (ADR-70): ADR-61 fiel, edad mínima 16; titular persona física; Chipre y el códi
  H.55     Deuda de contenido de estudio: 12.166 preguntas frente a 730 lecciones y 1.058 términos.
  H.56     «Panel de equipo» prometido en `docs/legal/b2b_pilot_offer_*.md` sin producto. Recomenda
  H.57     Modelos: CLAUDE.md dice Haiku 4.5 y prohíbe Fable; el entorno ofrece otros. La tabla no 
  H.58     Las 119 preguntas del barrido de la Oleada 0 (`docs/archive/verificacion/claims-2026-10-
  H.62     Hecha 2026-10-17 — verificación en dos pasos activa en la cuenta del dueño (requisito B7
  H.64     DECIDIDA 2026-10-27: ADR-78 firmada (D2 mantiene la pausa; racha y dominio del perfil, a
  H.65     DECIDIDA 2026-10-27: ADR-80 firmada (C completa) → 49.4, 50.5
  H.66     CI sin runner otra vez (`runner_id: 0`, 2 s; serie 49 y #345): revisar Actions (ADR-81 #

Como se desbloquea cada una: python scripts/ledger.py show <ID>
```

## 4. Trabajo pendiente consolidado

| Origen | Pendiente | Dónde seguir |
|---|---|---|
| H1 / H3 | Fijar `ENVIRONMENT=production`; verificar H3 después | Dueño |
| 8 ramas de esta sesión | Nivel 2 completo, §7 adversario, PR (3 sin PR), integración en el orden de [`WHETZY_GITHUB_DEPLOYMENT_ORDER.md`](WHETZY_GITHUB_DEPLOYMENT_ORDER.md) | Siguiente IA |
| Líneas base visuales | Regenerar landing, hoy-misiones, evidence/tracks/marketplace en el entorno de referencia | Entorno de referencia |
| Pantalla Hoy | Barras por módulo, botón 3D «Ver mis estadísticas» y pantalla de estadísticas | Frontend |
| ADR-98 | Partes sin implementar | `docs/DECISIONS.md:2465` |
| Ajustes | Fases 2 y 3 | `docs/AUTONOMOUS_STATE.md` (buscar con `python scripts/ledger.py`) |
| X-Admin-Key | Identificar llamadores externos antes de fusionar H2; almacén compartido de nonces | Dueño |
| Contenido | Decisión del Plan C (piloto 6/10) | Dueño (sesión «Contenido con Haiku 5.5») |
| Seguridad | Rotación de la clave de Groq (C-08/H.12); S-3…S-6, S-8, S-10 | Siguiente IA |
| Tiendas | Cuentas, keystore, SDK Android, verificar login con Apple | Dueño |
| Documentación | Reconciliar `docs/COMMAND_CENTER.md:20,72-81` con el código | Siguiente IA |
| Auditorías abiertas | cascadas/deriva (D-1), carreras de pagos (Pg-*), naive datetimes (D-7) | Siguiente IA |
| `/metrics` | Protegerlo | Dueño/infra |

## 5. Cuestiones abiertas del análisis de dimensiones (sin ADR; no se pide resolverlas ahora)

Documentadas para que no se pierdan. **No se crea ningún ADR** ni se solicita aprobación de implementación alguna.

1. ¿Se mantiene la opción C de ADR-98 de forma literal (ocultar también el tamaño del examen en la API) o se acepta que la pantalla de simulacros lo necesite? (discrepancia D-08)
2. Para la dimensión 145 (reproducir qué modelo/plantilla/fuentes generaron una respuesta): si algún día se registra, ¿solo versiones e ids, sin texto, respetando ADR-95 #8?
3. ¿Qué fuente de precios de LLM aporta el dueño y con qué fecha (dimensión 133)?
4. ¿Qué causa tiene el fallo del CI remoto y quién lo resuelve (dimensiones 85 y 98)?
5. ¿Qué valor tiene realmente `ENVIRONMENT` en producción? (dimensiones 46, 50, 90)
6. ¿Quién llama hoy a las rutas con `X-Admin-Key`? (dimensiones 47 y 129)
7. ¿Se aprueba la lista de 9 dimensiones nuevas y las 6 diferidas como inventario de referencia? (ya incorporada al cuadro v2 como análisis documental)
8. Ubicación futura de cualquier fichero de evidencias, si algún día existiera: fuera de alcance mientras no haya un encargo de implementación.

El **marco de aseguramiento** (`WHETZY_ASSURANCE_FRAMEWORK.md`) queda como material de referencia del método; sus secciones de integración y fases **no están autorizadas ni en curso**.


## Referencia transversal de alcance — 2026-11-29

El catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` incorpora quince dominios D01–D15 y sus criterios de auditoría/aceptación. Es una referencia de alcance, no un estado de implementación. Antes de crear trabajo, reconciliar con `docs/AUTONOMOUS_STATE.md`, decisiones ADR, código, contratos, pruebas ejecutadas y riesgos. Las doce oleadas existentes se conservan; no crear una serie paralela ni cambiar estados por documentación.
