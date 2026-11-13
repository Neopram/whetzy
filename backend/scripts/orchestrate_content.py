#!/usr/bin/env python3
"""Orquestador del pipeline de contenido de Whetzy.

Encadena, en orden y como subprocesos (cada paso es un CLI ya existente):

1. Carga idempotente del catalogo:  python -m app.services.content_loader
2. QA estructural del banco:        python scripts/check_question_bank.py
3. Guarda de diversidad (ADR-46):   python scripts/question_diversity.py
4. Reporte consolidado de estado.

Uso:
    cd backend && python scripts/orchestrate_content.py

Zero-Loss (S.12/ADR-49): no borra nada. El loader solo hace upsert y retira
logicamente con is_active=False; los QA son de solo lectura.
"""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
REPO = BACKEND.parent
PY = sys.executable
TIMEOUT_SECONDS = 1800


def _run(label: str, args: list[str], cwd: Path) -> tuple[str, str | None]:
    """Ejecuta un paso como subproceso y devuelve (estado, detalle)."""
    printable = " ".join(str(a) for a in args)
    print(f"  -> {printable}")
    try:
        proc = subprocess.run(
            args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
    except Exception as exc:  # noqa: BLE001 - el reporte necesita el motivo
        print(f"  [FAIL] {label}: excepcion {exc}")
        return "FAIL", str(exc)

    out_lines = (proc.stdout or "").strip().splitlines()
    for line in out_lines[-10:]:
        print(f"     {line}")

    if proc.returncode == 0:
        print(f"  [OK] {label}")
        return "OK", None

    err_lines = (proc.stderr or "").strip().splitlines()
    for line in err_lines[-10:]:
        print(f"     {line}")
    print(f"  [FAIL] {label} (exit {proc.returncode})")
    return "FAIL", f"exit {proc.returncode}"


def run_orchestration() -> bool:
    print("=" * 60)
    print("PIPELINE ORQUESTADO Whetzy - Content Recovery")
    print("=" * 60)
    print(f"Fecha inicio: {datetime.now().isoformat()}")
    print(f"Backend: {BACKEND}")
    print(f"Repo:    {REPO}")
    print()

    results: dict[str, str] = {}

    steps = [
        (
            "content_loader",
            "carga idempotente del catalogo",
            [PY, "-m", "app.services.content_loader"],
            BACKEND,
        ),
        (
            "check_question_bank",
            "QA estructural del banco",
            [PY, str(REPO / "scripts" / "check_question_bank.py")],
            REPO,
        ),
        (
            "question_diversity",
            "guarda de diversidad (ADR-46)",
            [PY, str(REPO / "scripts" / "question_diversity.py")],
            REPO,
        ),
    ]

    total = len(steps)
    for index, (label, description, args, cwd) in enumerate(steps, start=1):
        print(f"[{index}/{total}] {label}: {description}...")
        status, detail = _run(label, args, cwd)
        results[label] = status if detail is None else f"{status}: {detail}"
        if status == "FAIL":
            _generate_report(results)
            return False

    print(f"[{total + 1}/{total + 1}] Generando reporte consolidado...")
    _generate_report(results)
    print("=" * 60)
    print("PIPELINE COMPLETADO - TODOS LOS PASOS EXITOSOS")
    print("=" * 60)
    return True


def _generate_report(results: dict[str, str]) -> None:
    passed = sum(1 for v in results.values() if v == "OK")
    failed = sum(1 for v in results.values() if v.startswith("FAIL"))
    warnings = sum(1 for v in results.values() if v.startswith("WARNING"))

    print()
    print("--- REPORTE CONSOLIDADO ---")
    print(f"Fecha: {datetime.now().isoformat()}")
    print(f"Total de pasos ejecutados: {len(results)}")
    print(f"Exitosos: {passed}")
    print(f"Advertencias: {warnings}")
    print(f"Fallidos: {failed}")
    print()

    for step, result in results.items():
        if result == "OK":
            icon = "[OK]"
        elif result.startswith("FAIL"):
            icon = "[FAIL]"
        else:
            icon = "[WARN]"
        print(f"  {icon} {step}: {result}")

    print()
    if failed > 0:
        print("ESTADO: FALLO DETECTADO - Revisar errores antes de continuar")
    elif warnings > 0:
        print("ESTADO: ADVERTENCIAS - Revisar antes de produccion")
    else:
        print("ESTADO: TODOS LOS PASOS EXITOSOS")
    print("--- FIN REPORTE ---")


if __name__ == "__main__":
    sys.exit(0 if run_orchestration() else 1)
