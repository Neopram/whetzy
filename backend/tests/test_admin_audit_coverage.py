"""Toda ruta de administración que muta deja una fila en `admin_action_log` (54.2).

La matriz de autorización (`tests/authz_matrix.json`) dice quién pasa; esta dice qué queda
escrito. Una ruta nueva de política `admin` u `owner_2fa` con método POST/PUT/PATCH/DELETE
que no llegue (por llamadas dentro de su módulo) a `admin_log.record` o
`AdminActionLog(...)` pone la suite en rojo. Si de verdad no debe auditar, va en `EXENTAS`
con el motivo por escrito.
"""

from __future__ import annotations

import ast
import inspect
from collections import deque
from functools import cache
from types import ModuleType
from typing import Any

from app.core.authz import _routes, policy_of
from app.main import app

MUTATING = {"POST", "PUT", "PATCH", "DELETE"}
AUDIT_CALLS = {"admin_log.record", "AdminActionLog"}

# «MÉTODO /ruta» → motivo. Añadir aquí exige justificarlo en el PR.
EXENTAS: dict[str, str] = {
    # POST que calculan y devuelven; el endpoint no escribe en la base. Revisados sus servicios
    # (content_qa y duplicate_detector solo hacen select). `content/generate` SÍ persiste (lo hace
    # content_agent) y por eso no está aquí. Si alguno empieza a escribir, quitarlo.
    "POST /api/v1/content/qa": "revisa una pregunta y devuelve el veredicto; no persiste",
    "POST /api/v1/content/qa/batch": "revisa varias y devuelve los veredictos; no persiste",
    "POST /api/v1/content/duplicates": "busca duplicados y devuelve la lista; no persiste",
    # Content Studio (#363): admin_studio.py dice, y se comprobó, que ninguna ruta persiste nada.
    "POST /api/v1/admin/content/studio/validate": "valida un borrador; cálculo puro",
    "POST /api/v1/admin/content/studio/diff": "construye el parche y su efecto; cálculo puro",
}


@cache
def _call_graph(module_name: str) -> dict[str, set[str]]:
    module: ModuleType = inspect.getmodule(__import__(module_name, fromlist=["x"]))  # type: ignore[assignment]
    tree = ast.parse(inspect.getsource(module))
    graph: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            called: set[str] = set()
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call):
                    f = sub.func
                    if isinstance(f, ast.Name):
                        called.add(f.id)
                    elif isinstance(f, ast.Attribute):
                        # `admin_log.record(...)` se distingue de cualquier otro `.record` (p. ej. un
                        # contador); el resto de llamadas por atributo se siguen por su nombre.
                        owner = f.value.id if isinstance(f.value, ast.Name) else ""
                        called.add(f"{owner}.{f.attr}" if owner == "admin_log" else f.attr)
            graph[node.name] = called
    return graph


def audits(endpoint: Any) -> bool:
    graph = _call_graph(endpoint.__module__)
    seen: set[str] = set()
    queue = deque([endpoint.__name__])
    while queue:
        name = queue.popleft()
        if name in seen:
            continue
        seen.add(name)
        for callee in graph.get(name, ()):
            if callee in AUDIT_CALLS:
                return True
            if callee in graph:
                queue.append(callee)
    return False


def _admin_mutations() -> list[tuple[str, Any]]:
    out = []
    for route in _routes(app):
        if route.dependant is None or policy_of(route.dependant) not in {"admin", "owner_2fa"}:
            continue
        for method in sorted(route.methods & MUTATING):
            out.append((f"{method} {route.path}", route.endpoint))
    return out


def test_hay_rutas_de_administracion_que_mutan() -> None:
    # Si esto es 0 la guarda no vigila nada (p. ej. cambió cómo se leen las rutas).
    assert len(_admin_mutations()) >= 8


def test_toda_mutacion_de_administracion_audita() -> None:
    sin_rastro = [key for key, fn in _admin_mutations() if key not in EXENTAS and not audits(fn)]
    assert not sin_rastro, (
        "Rutas de administración que mutan sin dejar fila en admin_action_log "
        "(usa services.admin_log.record, o añade a EXENTAS con motivo):\n  "
        + "\n  ".join(sin_rastro)
    )


def test_las_exentas_siguen_existiendo() -> None:
    existentes = {key for key, _ in _admin_mutations()}
    assert set(EXENTAS) <= existentes, "EXENTAS lista rutas que ya no existen"
