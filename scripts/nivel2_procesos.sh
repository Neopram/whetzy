# shellcheck shell=bash
# Procesos que el nivel 2 (scripts/ci_local.sh) deja vivos y puertos que pisa.
# Solo define funciones: lo carga ci_local.sh con `.` y lo prueba
# backend/tests/test_nivel2_procesos.py sin correr el nivel 2 entero.
#
# Por que existe (2026-10-29): el e2e de `ba950e31` agoto los 2700 s, `timeout`
# mato a Playwright y el `uvicorn` de su `webServer` siguio en :8000 con 1h19m,
# el cwd en el worktree ya borrado. La corrida siguiente murio al instante con
# «http://127.0.0.1:8000/health is already used». Matar el grupo de procesos
# del paso NO lo habria evitado: Playwright lanza cada webServer con
# `detached: process.platform !== "win32"` (launchProcess de playwright-core),
# y en POSIX eso es setsid(): sesion y grupo propios, fuera del de `timeout`.
# Al morir Playwright, init lo adopta y ya nada lo enlaza con el paso.
#
# Lo que si lo enlaza es el entorno: se hereda aunque el proceso cambie de
# sesion o de padre, y Playwright pasa `...process.env` al webServer. Cada paso
# corre con WHETZY_NIVEL2_ARBOL=<worktree desechable del carril>, y al acabar se
# mata lo que lleve ESA marca exacta. Un proceso ajeno no la lleva y otro carril
# lleva otro worktree: no se tocan.
#
# Solo Linux (hace falta /proc). En Windows/Mac estas funciones no hacen nada y
# ci_local.sh sigue con su camino de siempre (taskkill /T, paso.winpid).

if [ "$(uname -s 2>/dev/null)" = "Linux" ] && [ -r /proc/self/environ ]; then
  NIVEL2_PROCS_LINUX=1
else
  NIVEL2_PROCS_LINUX=0
fi

_lleva_marca() {  # _lleva_marca <pid> <arbol>
  grep -qzxF -- "WHETZY_NIVEL2_ARBOL=$2" "/proc/$1/environ" 2>/dev/null
}

# Este bash y sus antecesores nunca se matan, lleven lo que lleven encima.
_ancestros() {
  local pid=$$
  while [ -n "$pid" ] && [ "$pid" -gt 1 ] 2>/dev/null; do
    echo "$pid"
    pid="$(awk '/^PPid:/ {print $2}' "/proc/$pid/status" 2>/dev/null)"
  done
}

_cmd_de() {  # _cmd_de <pid>: la linea de comando, recortada, para los mensajes
  tr '\0' ' ' < "/proc/$1/cmdline" 2>/dev/null | cut -c1-120
}

# Mata todo proceso con la marca de <arbol>. Repite hasta 3 barridos: entre leer
# /proc y matar, un shell del paso puede haber lanzado otro hijo.
_matar_marcados() {  # _matar_marcados <arbol>
  [ "$NIVEL2_PROCS_LINUX" = "1" ] || return 0
  local arbol="$1" ronda f pid propios encontrados
  [ -n "$arbol" ] || return 0
  propios=" $(_ancestros | tr '\n' ' ') $BASHPID "
  for ronda in 1 2 3; do
    encontrados=0
    for f in $(grep -slzxF -- "WHETZY_NIVEL2_ARBOL=$arbol" /proc/[0-9]*/environ 2>/dev/null); do
      pid="${f#/proc/}"; pid="${pid%/environ}"
      case "$propios" in *" $pid "*) continue ;; esac
      echo "[limpieza] pid $pid ($(_cmd_de "$pid")) quedaba vivo del paso; lo mato"
      kill -9 "$pid" 2>/dev/null && encontrados=1
    done
    [ "$encontrados" = "1" ] || return 0
    sleep 0.2
  done
}

# El grupo de procesos del paso (`timeout` se pone en uno propio). Antes de
# matar `-pgid` se exige que algun miembro lleve la marca: si `timeout` ya
# salio y su PID lo reutilizo otro proceso como lider de grupo, ese grupo no
# es nuestro y no se toca.
_matar_grupo() {  # _matar_grupo <pgid> <arbol>
  [ "$NIVEL2_PROCS_LINUX" = "1" ] || return 0
  local pgid="$1" arbol="$2" p
  for p in $(pgrep -g "$pgid" 2>/dev/null); do
    if _lleva_marca "$p" "$arbol"; then
      kill -9 -- "-$pgid" 2>/dev/null
      return 0
    fi
  done
}

# Lanza un paso al fondo, marcado y con limite. Deja el PID en PASO_PID: el
# `wait` tiene que hacerlo este mismo shell (lo hace `_cerrar_paso`).
_lanzar_paso() {  # _lanzar_paso <arbol> <limite_s> <gracia_s> <dir> <comando...>
  local arbol="$1" limite="$2" gracia="$3" dir="$4"; shift 4
  ( cd "$dir" && export WHETZY_NIVEL2_ARBOL="$arbol" \
      && exec timeout --kill-after="$gracia" "$limite" "$@" ) &
  PASO_PID=$!
}

# Espera el paso y limpia lo que deje vivo, acabe como acabe: un webServer
# sobrevive igual a un Playwright que sale en verde. Devuelve el codigo del paso.
_cerrar_paso() {  # _cerrar_paso <pid> <arbol>
  local pid="$1" arbol="$2" rc
  wait "$pid"
  rc=$?
  _matar_grupo "$pid" "$arbol"
  _matar_marcados "$arbol"
  return "$rc"
}

# Los puertos de los webServer de playwright.config.ts (`url: 'http://…:NNNN…'`).
# `baseURL:` no entra: va en mayusculas.
_puertos_e2e() {  # _puertos_e2e <playwright.config.ts>
  grep -oE "url: '[a-z]+://[^']*:[0-9]+" "$1" 2>/dev/null | grep -oE '[0-9]+$' | sort -un
}

_dueno_puerto() {  # _dueno_puerto <puerto>: PIDs que escuchan en el (vacio si no se sabe)
  if command -v lsof >/dev/null 2>&1; then
    lsof -t -nP -iTCP:"$1" -sTCP:LISTEN 2>/dev/null | sort -un
  elif command -v fuser >/dev/null 2>&1; then
    fuser -n tcp "$1" 2>/dev/null | tr -s ' ' '\n' | grep -E '^[0-9]+$' | sort -un
  fi
}

# Ocupado si alguien escucha (lsof/fuser) o si acepta una conexion por IPv4 o
# IPv6 (vite en `localhost` puede escuchar solo en ::1).
_puerto_ocupado() {  # _puerto_ocupado <puerto>
  local h
  [ -n "$(_dueno_puerto "$1")" ] && return 0
  for h in 127.0.0.1 ::1; do
    timeout 2 bash -c 'exec 3<>"/dev/tcp/$0/$1"' "$h" "$1" 2>/dev/null && return 0
  done
  return 1
}

# ¿Es <pid> un sobrante de este carril? Lleva la marca, o su cwd esta dentro del
# worktree desechable (con « (deleted)» si el worktree ya se borro).
_es_del_arbol() {  # _es_del_arbol <pid> <arbol>
  local cwd
  _lleva_marca "$1" "$2" && return 0
  cwd="$(readlink "/proc/$1/cwd" 2>/dev/null)"
  cwd="${cwd% (deleted)}"
  [ -n "$cwd" ] || return 1
  [ "$cwd" = "$2" ] && return 0
  case "$cwd" in "$2"/*) return 0 ;; esac
  return 1
}

# Antes del e2e: cada puerto de webServer tiene que estar libre. Con CI=1
# Playwright no reutiliza un servidor ya en marcha: si el puerto esta pillado,
# falla en el arranque, pero tras migrar y sembrar la BD. Aqui se falla antes,
# diciendo quien lo tiene. Un sobrante de ESTE carril se mata; lo demas no se
# toca nunca, ni por nombre ni por puerto a secas. Devuelve 1 si queda alguno.
_verificar_puertos_e2e() {  # _verificar_puertos_e2e <arbol> <playwright.config.ts>
  [ "$NIVEL2_PROCS_LINUX" = "1" ] || return 0
  local arbol="$1" cfg="$2" puertos p pid pids ajeno intento malo=0
  puertos="$(_puertos_e2e "$cfg")"
  if [ -z "$puertos" ]; then
    echo "[puertos] no saco ningun puerto de webServer de $cfg: no puedo comprobar que esten libres"
    return 1
  fi
  for p in $puertos; do
    _puerto_ocupado "$p" || continue
    pids="$(_dueno_puerto "$p")"
    if [ -z "$pids" ]; then
      echo "[puertos] :$p ocupado y no se de quien (sin lsof ni fuser, o de otro usuario); no toco nada"
      malo=1; continue
    fi
    ajeno=0
    for pid in $pids; do
      if _es_del_arbol "$pid" "$arbol"; then
        echo "[puertos] :$p lo tiene pid $pid ($(_cmd_de "$pid")), sobrante de este nivel 2; lo mato"
        kill -9 "$pid" 2>/dev/null
      else
        echo "[puertos] :$p ocupado por pid $pid ($(_cmd_de "$pid"), cwd $(readlink "/proc/$pid/cwd" 2>/dev/null)): no es de este nivel 2, no lo toco"
        ajeno=1
      fi
    done
    if [ "$ajeno" = "1" ]; then malo=1; continue; fi
    for intento in 1 2 3 4 5 6 7 8 9 10; do
      _puerto_ocupado "$p" || break
      sleep 0.5
    done
    if _puerto_ocupado "$p"; then
      echo "[puertos] :$p sigue ocupado tras matar el sobrante"
      malo=1
    fi
  done
  return "$malo"
}
