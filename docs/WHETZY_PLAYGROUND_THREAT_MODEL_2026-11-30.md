# Whetzy — threat model inicial del playground
**Fecha:** 2026-11-30 · **PR:** #489 · **Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**SHA auditado:** `36037f6a3e941fa8ed4bb9e4f36ae98a98fc324e`  
**Issue de seguimiento:** #492 — P0 same-origin Worker / origin storage.

## Alcance observado

Archivos leídos:
- `frontend/public/js-worker.js`
- `frontend/src/hooks/useRuntime.ts`
- `frontend/e2e/sandbox.spec.ts`
- `docs/DECISIONS.md` — ADR-10 y enmienda 2026-11-30
- Issue #492.

No se ejecutaron navegadores ni tests. Este es un análisis estático, no una prueba de explotación ni de aislamiento.

## Modelo de amenaza

El código del alumno debe considerarse hostil. Debe poder ejecutar ejercicios JS/Python/SQL, producir salida y ser terminado por timeout, pero no debe poder:
- leer o modificar datos del origen de la aplicación (IndexedDB/CacheStorage y otros recursos aplicables);
- acceder al DOM/ventana host, credenciales, cookies o secretos;
- comunicarse con red externa ni APIs internas salvo permisos explícitos de runtime;
- cargar scripts, crear workers anidados, navegar el contexto host o falsificar el resultado confiable;
- agotar CPU/memoria de forma que degrade la sesión más allá de límites aprobados.

## Observaciones verificadas en código

1. `useRuntime.ts` crea `new Worker('/js-worker.js')` en el origen de la aplicación y termina el worker desde el host tras 5.000 ms. El resultado se recibe por `MessageChannel` transferido.
2. `js-worker.js` ejecuta el código mediante `new Function`, captura console y envía el resultado por el puerto recibido.
3. La prueba E2E comprueba CSP `connect-src 'none'`, `worker-src 'none'`, bloqueo de `importScripts`, worker anidado y falsificación por `self.postMessage`.
4. La prueba E2E incluye además una sonda de IndexedDB y CacheStorage que crea secretos marcadores en el origen host y espera que el Worker no pueda leerlos.
5. Un Dedicated Worker creado desde `/js-worker.js` mantiene el origen de la aplicación. IndexedDB y CacheStorage son APIs de almacenamiento por origen; las directivas CSP citadas no son un mecanismo para revocar esas APIs. Por tanto, la arquitectura actual no acredita aislamiento del almacenamiento. La sonda añadida parece incompatible con las capacidades de un worker same-origin y se espera que revele el acceso si se ejecuta en un navegador compatible; **no se declara test FAIL porque no se ha ejecutado**.
6. `localStorage`/DOM no están disponibles en DedicatedWorkerGlobalScope de la misma forma que en Window; no extrapolar el hallazgo de IndexedDB/CacheStorage a todas las APIs.
7. ADR-10 rechazó históricamente el iframe sandbox y eligió Worker; la enmienda 2026-11-30 admite que el cambio a un Worker same-origin no resuelve el riesgo de storage. Issue #492 mantiene P0 abierto y pide decisión de diseño supersedente.

## Riesgo

<badge color="danger">P0 — release blocker</badge>

La aplicación no puede afirmar aislamiento de datos de origen para el runtime JS actual. CSP de red y MessagePort mejoran restricciones específicas, pero no convierten un Worker same-origin en un origen aislado.

## Opciones que requieren decisión explícita

A. **Iframe con opaque origin**: iframe `sandbox="allow-scripts"` sin `allow-same-origin`, crear worker dentro de ese contexto o ejecutar con un modelo equivalente; revisar CSP de frame/worker, lifecycle, compatibilidad, output capture, timeout y accesibilidad. No adoptarlo sin enmienda de ADR-10 aprobada.

B. **Origen dedicado separado**: servir ejecución desde un site/origen aislado sin cookies ni secretos compartidos, revisar CORS/COOP/CSP, mensajes y límites; requiere infraestructura, DNS, despliegue y threat review.

No se elige A ni B en esta sesión. El dueño debe aprobar la arquitectura que sustituye la decisión anterior. No debilitar CSP como workaround.

## Plan de pruebas de aceptación

- IndexedDB: abrir DB conocida y DB probe; listar/leer/modificar; esperar denegación real.
- CacheStorage: abrir, enumerar, leer, modificar y borrar caches host.
- Cookie/storage: verificar cookie access, Cookie Store API si disponible, local/session storage indirecto y APIs expuestas.
- Red: fetch, XHR, WebSocket, EventSource, sendBeacon y navegación/redirect.
- Código: importScripts, dynamic import, nested Worker/SharedWorker, WASM y blob URLs.
- Host: DOM/window, parent/top navigation, origin, postMessage forgery, MessagePort transfer/ownership.
- Recursos: bucle infinito, allocations, output flood, cancellation, timeout, termination y recuperación.
- Matriz: Chromium, Firefox y WebKit, versión del navegador, SHA exacto, logs y artefactos Playwright.

## Estado de aceptación

- Threat model estático: IN_PROGRESS.
- Hallazgo P0: CONFIRMED como debilidad de diseño same-origin; exploit en navegador aún no ejecutado.
- Sonda IDB/CacheStorage: presente en E2E, no ejecutada.
- ADR supersedente: requiere decisión del dueño.
- Remediación: NOT STARTED.
- Release: BLOCKED.
