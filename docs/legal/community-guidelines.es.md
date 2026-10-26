---
title: "Normas de la comunidad y cómo reportar"
last_updated: "2026-10-02"
effective_date: "pendiente de publicar"
language: "es"
status: "BORRADOR — pendiente de revisión profesional (H.20) y de que el dueño confirme el contacto de soporte. Lo esencial (§7 de los Términos: normas y qué pasa con un reporte) está publicado desde ADR-76"
version: "1.0.0"
---

# Normas de la comunidad y cómo reportar

**BORRADOR — no publicado.** Ningún usuario ve este texto todavía; no está cargado por
ninguna clave i18n ni ruta de la app. Se escribe para cubrir el mínimo que exige Apple App
Store Review Guideline **1.2 / 1.2.1** (contenido generado por el usuario): al menos uno de
filtro de contenido objetable, mecanismo de reporte, capacidad de bloquear, o información de
contacto publicada. Confirmado en `docs/store/app-store-review-checklist.md` (filas 1.2 y
1.2.1, 2026-09-30): hoy no hay ninguno de los cuatro.

## 1. A qué se aplica

El nombre de usuario (`username`) y el nombre visible (`display_name`) que cada persona elige
al registrarse son el único texto que otro usuario puede ver hoy en Whetzy: en los retos de
duelo (te reta por `username`, aparece en la notificación "X te retó a un duelo") y en las
tablas de ligas. Whetzy no tiene foros, comentarios, mensajes ni contenido que un usuario
publique para que otros lo lean — estas normas cubren solo el nombre elegido.

## 2. Qué no está permitido en un nombre de usuario o nombre visible

- Insultos, lenguaje de odio o acoso dirigido a una persona o grupo.
- Suplantación de otra persona, de Whetzy o de su equipo.
- Contenido sexual explícito, violento o ilegal.
- Información de contacto de terceros sin su permiso.

## 3. Cómo reportar a otro usuario

En la liga y en tus duelos, junto al nombre de cada persona hay un botón «⋯»: **Reportar o
bloquear**. Eliges el motivo (nombre inapropiado, acoso, spam u otra cosa) y lo envías; nos
llega al momento y lo revisamos. También puedes escribirnos a
**[CONTACTO DE SOPORTE PENDIENTE DE CONFIRMAR — `support@whetzy.com`, que la app ya muestra en
Perfil → Ajustes → Ayuda y contacto; el dominio tiene el enrutado de correo de Cloudflare
activo, pero nadie ha confirmado que exista la regla de ese buzón]** con el nombre de usuario
exacto y, si puedes, una captura.

## 4. Bloquear a otro usuario

En el mismo botón «⋯», **Bloquear**: esa persona no podrá retarte a duelos, no podréis jugar los
duelos que teníais pendientes y no os veréis en la liga. Lo deshaces en Perfil → Ajustes →
Usuarios bloqueados.

## 5. Qué hacemos con un reporte

Revisamos el nombre reportado contra las normas del punto 2. Si lo incumple, lo sustituimos
por un nombre genérico y avisamos a la cuenta correspondiente por correo. Reincidencia
repetida puede llevar a la suspensión de la cuenta.

---

**Estado**: BORRADOR, no publicado. Pendiente: (a) que el dueño confirme el buzón de
contacto; (b) revisión profesional (H.20); (c) decidir si esto vive en
`frontend/src/i18n/{es,en}/legal.json` como página propia o dentro de los Términos publicados.
Reportar y bloquear ya están en la app (App Store 1.2, 2026-10-26): los reportes avisan al dueño
por correo y esperan en Admin → Reportes hasta que los resuelve.
