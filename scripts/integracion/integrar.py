#!/usr/bin/env python3
"""integrar.py — integra varios PR en uno solo, con los choques mecánicos resueltos y verificados.

Subcomandos
  plan     BRANCH...   Qué pasaría: commits por delante, conflictos previstos, avisos (revert previo…).
  run      BRANCH...   Crea la rama de integración y fusiona cada rama (merge --no-ff). NO hace push.
  figuras  [--check]   Pone (o comprueba) las cifras del catálogo con las de project_snapshot.py.
  puertas  [--completa] Pasa las puertas de verificación y da el veredicto (0 verde, 1 rojo, 2 incompleto).

Ejemplos
  python scripts/integracion/integrar.py plan origin/claude/web-track26 origin/claude/web-track27
  python scripts/integracion/integrar.py run --nombre claude/yo-integracion-4 --worktree ../wint4 \\
        origin/claude/web-track26 origin/claude/web-track27
  python scripts/integracion/integrar.py puertas --completa --json informe.json

Qué resuelve solo (y qué no)
  - docs/CHANGELOG.md, STATUS.md, DECISIONS.md, AUTONOMOUS_STATE.md ........ unión (ours + theirs)
  - catalog.ts, CATALOGO_MAESTRO.md, ARCHITECTURE.md ...................... se queda ours y se recalculan
  - backend/tests/content/*.json (objetos) ................................. unión por clave, 3 bandas
  - content/sources/index.json .............................................. unión por url
  - cualquier otro fichero (código, tests, SQL, i18n…) ...................... PARA y lo decide una persona

Nunca hace push, nunca fusiona a master, nunca usa --no-verify.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import figuras as fig  # noqa: E402
import puertas as pu  # noqa: E402
from resolvers import (  # noqa: E402
    Divergencia, FormatoInesperado, fusionar_fuentes, fusionar_json_dict, hay_marcas, resolver_marcas,
)

UNION = {"docs/CHANGELOG.md", "docs/STATUS.md", "docs/DECISIONS.md", "docs/AUTONOMOUS_STATE.md"}
OURS_Y_CIFRAS = {"frontend/src/lib/catalog.ts", "docs/CATALOGO_MAESTRO.md", "docs/ARCHITECTURE.md"}
FUENTES = "content/sources/index.json"
DIRECTORIOS_CONTENIDO = ("content/questions", "content/lessons", "content/glossary")


class Parada(Exception):
    """El orquestador se detiene sin tocar nada más; el mensaje dice qué decidir."""


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=check)


def clase(ruta: str) -> str:
    if ruta in UNION:
        return "union"
    if ruta in OURS_Y_CIFRAS:
        return "cifras"
    if ruta == FUENTES:
        return "fuentes"
    if ruta.startswith("backend/tests/content/") and ruta.endswith(".json"):
        return "json"
    return "manual"


def mostrar(root: Path, ref: str, ruta: str) -> str | None:
    r = git(root, "show", f"{ref}:{ruta}", check=False)
    return r.stdout if r.returncode == 0 else None


# ------------------------------------------------------------------------------------------ plan
def cmd_plan(args: argparse.Namespace) -> int:
    root, base = Path(args.repo).resolve(), args.base
    git(root, "fetch", "-q", "origin", check=False)
    problemas = 0
    for rama in args.ramas:
        ahead = git(root, "rev-list", "--count", f"{base}..{rama}", check=False).stdout.strip() or "?"
        mt = git(root, "merge-tree", "--write-tree", "--name-only", "--no-messages", base, rama, check=False)
        conflictos = [l for l in mt.stdout.splitlines()[1:] if l and not l.startswith(("CONFLICT", "Auto-merging"))] if mt.returncode else []
        avisos = []
        # Si la rama ya fue fusionada y revertida en la base, volver a fusionarla suele traer solo los commits nuevos.
        revertida = git(root, "log", base, "-F", "--grep", f'Revert "Integra', "--format=%s", check=False).stdout
        corto = rama.split("origin/")[-1]
        if any(corto in l for l in revertida.splitlines()):
            avisos.append("fue fusionada y REVERTIDA antes en la base: tras fusionar, verifica que su contenido está entero")
        clases = {c: [x for x in conflictos if clase(x) == c] for c in ("union", "cifras", "fuentes", "json", "manual")}
        manual = clases["manual"]
        if manual:
            problemas += 1
        print(f"{rama}\n  commits por delante: {ahead}")
        print(f"  conflictos previstos: {len(conflictos)}"
              + "".join(f"\n    {c:7s} {len(v)}" for c, v in clases.items() if v))
        if manual:
            print(f"  ⚠ requieren decisión humana: {manual[:6]}")
        for a in avisos:
            print(f"  ⚠ {a}")
    print("\nResultado:", "hay ramas con conflictos manuales" if problemas else "todo lo previsto se resuelve solo")
    return 1 if problemas else 0


# ------------------------------------------------------------------------------------------ run
def _resolver_conflictos(root: Path, rama: str) -> list[str]:
    hechas = []
    for ruta in git(root, "diff", "--name-only", "--diff-filter=U").stdout.split():
        c = clase(ruta)
        if c == "manual":
            raise Parada(f"{rama}: conflicto en {ruta}, que no es de los que se resuelven solos")
        ours, theirs, base = mostrar(root, ":2", ruta), mostrar(root, ":3", ruta), mostrar(root, ":1", ruta)
        if ours is None or theirs is None:
            raise Parada(f"{rama}: {ruta} fue borrado en un lado (conflicto modify/delete)")
        try:
            if c == "json":
                nuevo = fusionar_json_dict(base, ours, theirs)
            elif c == "fuentes":
                nuevo = fusionar_fuentes(base, ours, theirs)
            else:
                texto = (root / ruta).read_text(encoding="utf-8")
                nuevo, _ = resolver_marcas(texto, "union" if c == "union" else "ours")
        except (Divergencia, FormatoInesperado) as e:
            raise Parada(f"{rama}: {ruta}: {e}") from e
        (root / ruta).write_text(nuevo, encoding="utf-8")
        git(root, "add", ruta)
        hechas.append(f"{ruta} [{c}]")
    return hechas


def _contenido_completo(root: Path, base: str, rama: str) -> None:
    """Todo fichero de contenido que la rama tiene y la base original no, tiene que existir tras el merge.

    Se compara contra la base, NO contra el merge-base: si la rama se fusionó y se revirtió antes, su
    merge-base ya la incluye y volver a fusionarla solo trae los commits nuevos, dejando el resto borrado
    (pasó con track26/track27 el 2026-11-06). Si la base borró a propósito un fichero, esto también salta:
    es una parada para mirar, no un error silencioso."""
    añadidos = git(root, "diff", "--name-only", "--diff-filter=A", base, rama, "--", *DIRECTORIOS_CONTENIDO).stdout.split()
    faltan = [f for f in añadidos if not (root / f).exists()]
    if faltan:
        raise Parada(f"{rama}: tras el merge faltan {len(faltan)} ficheros de contenido que la rama tiene "
                     f"(¿fusionada y revertida antes? ¿borrados a propósito en la base?): {faltan[:4]}")


def cmd_run(args: argparse.Namespace) -> int:
    repo, base = Path(args.repo).resolve(), args.base
    git(repo, "fetch", "-q", "origin", check=False)
    root = repo
    if args.worktree:
        root = Path(args.worktree).resolve()
        git(repo, "worktree", "add", "-b", args.nombre, str(root), base)
    else:
        if git(repo, "status", "--porcelain").stdout.strip():
            raise SystemExit("El árbol no está limpio: usa --worktree DIR o limpia antes.")
        git(repo, "switch", "-c", args.nombre, base)
    informe: list[dict] = []
    try:
        for rama in args.ramas:
            r = git(root, "merge", "--no-ff", "--no-commit", rama, check=False)
            hechas = []
            if r.returncode != 0:
                hechas = _resolver_conflictos(root, rama)
            sucios = [f for f in git(root, "diff", "--cached", "--name-only").stdout.split()
                      if (root / f).is_file() and hay_marcas((root / f).read_text(encoding="utf-8", errors="replace"))]
            if sucios:
                raise Parada(f"{rama}: quedan marcas de conflicto en {sucios[:4]}")
            _contenido_completo(root, base, rama)  # antes de commitear: así todavía se puede abortar
            git(root, "commit", "-q", "-m", f"Integra {rama.split('origin/')[-1]}")
            informe.append({"rama": rama, "resueltos": hechas})
            print(f"OK  {rama}" + (f"  ({len(hechas)} conflictos resueltos solos)" if hechas else ""))
    except Parada as e:
        git(root, "merge", "--abort", check=False)
        print(f"\nPARADA: {e}\nLa rama {args.nombre} queda en el último merge bueno ({len(informe)} integradas).", file=sys.stderr)
        _volcar(args, informe, parada=str(e))
        return 3
    if args.sin_cifras:
        _volcar(args, informe, parada=None)
        print(f"Rama lista: {args.nombre} (sin push; cifras NO recalculadas por --sin-cifras).")
        return 0
    snap = fig.leer_snapshot(root, args.python)
    cambios = fig.aplicar(root, snap, escribir=True)
    if cambios:
        git(root, "commit", "-q", "-am", "Integración: cifras del catálogo con la suma real\n\n"
            + "\n".join(f"- {f}: {', '.join(v)}" for f, v in cambios.items()))
    print(f"\nCifras: {snap['questions']} preguntas, {snap['skills']} skills, {snap['glossary_terms']} términos, {snap['courses']} cursos")
    _volcar(args, informe, parada=None, cifras=snap)
    print(f"Rama lista: {args.nombre} (sin push). Siguiente: puertas --completa, y después push por el hook.")
    return 0


def _volcar(args: argparse.Namespace, informe: list[dict], parada: str | None, cifras: dict | None = None) -> None:
    if args.json:
        Path(args.json).write_text(json.dumps({"integradas": informe, "parada": parada, "cifras": cifras}, indent=2, ensure_ascii=False), encoding="utf-8")


# ------------------------------------------------------------------------------------------ figuras / puertas
def cmd_figuras(args: argparse.Namespace) -> int:
    root = Path(args.repo).resolve()
    snap = fig.leer_snapshot(root, args.python)
    cambios = fig.aplicar(root, snap, escribir=not args.check)
    if not cambios:
        print("Las cifras ya coinciden con project_snapshot.py")
        return 0
    for f, v in cambios.items():
        print(f"{'DESFASADO' if args.check else 'actualizado'}: {f} ({', '.join(v)})")
    return 1 if args.check else 0


def cmd_puertas(args: argparse.Namespace) -> int:
    root = Path(args.repo).resolve()
    todas = pu.catalogo(args.python)
    elegidas = [p for p in todas if args.completa or p.nivel == "rapida"]
    if args.solo:
        elegidas = [p for p in todas if any(s.lower() in p.nombre.lower() for s in args.solo)]
    res = pu.correr(root, elegidas, en_vivo=lambda r: print(f"[{r.estado:7s}] {r.nombre}  ({r.segundos:.0f}s)" + (f"\n          {r.detalle}" if r.detalle else ""), flush=True))
    texto, codigo = pu.veredicto(res)
    print(f"\nVEREDICTO: {texto}\nNO EJECUTABLE AQUÍ, a propósito: regresión visual (necesita el Chromium de las capturas) y e2e (necesita BD de pruebas).")
    if args.json:
        Path(args.json).write_text(json.dumps({"veredicto": texto, "puertas": pu.a_json(res)}, indent=2, ensure_ascii=False), encoding="utf-8")
    return codigo


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".", help="raíz del repo (por defecto, el directorio actual)")
    ap.add_argument("--python", default=sys.executable, help="intérprete con las dependencias del backend")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("ramas", nargs="+"); p.add_argument("--base", default="origin/master"); p.set_defaults(f=cmd_plan)
    r = sub.add_parser("run"); r.add_argument("ramas", nargs="+"); r.add_argument("--base", default="origin/master")
    r.add_argument("--nombre", required=True); r.add_argument("--worktree"); r.add_argument("--json")
    r.add_argument("--sin-cifras", action="store_true", help="no recalcular cifras (repos sin project_snapshot, o pruebas)"); r.set_defaults(f=cmd_run)
    f = sub.add_parser("figuras"); f.add_argument("--check", action="store_true"); f.set_defaults(f=cmd_figuras)
    g = sub.add_parser("puertas"); g.add_argument("--completa", action="store_true"); g.add_argument("--solo", nargs="*")
    g.add_argument("--json"); g.set_defaults(f=cmd_puertas)
    args = ap.parse_args(argv)
    return args.f(args)


if __name__ == "__main__":
    sys.exit(main())
