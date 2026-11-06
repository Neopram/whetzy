#!/usr/bin/env python3
"""release_check.py — puerta de salida a tiendas (Android, iOS, web).

Un comando, sin red ni cuentas: falla (exit 1) si algo que Google Play o App Store
rechazan por descuido no cuadra. Lo que NO comprueba: compilar el AAB/IPA, la firma
real, el cuestionario de clasificación ni la política de pagos de cada tienda.

Uso: python scripts/release_check.py [--root RUTA]
Niveles: FAIL (bloquea) y WARN (se imprime, no bloquea).
"""

from __future__ import annotations

import argparse
import json
import plistlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
Finding = tuple[str, str]  # (nivel, mensaje)


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


def check_app_ids(root: Path) -> list[Finding]:
    cap = re.search(r"appId:\s*'([^']+)'", _read(root / "frontend/capacitor.config.ts"))
    gradle = re.search(
        r'applicationId\s+"([^"]+)"', _read(root / "frontend/android/app/build.gradle")
    )
    ios = set(
        re.findall(
            r"PRODUCT_BUNDLE_IDENTIFIER = ([^;]+);",
            _read(root / "frontend/ios/App/App.xcodeproj/project.pbxproj"),
        )
    )
    ids = {
        "capacitor": cap.group(1) if cap else None,
        "android": gradle.group(1) if gradle else None,
    }
    out: list[Finding] = []
    for k, v in ids.items():
        if v is None:
            out.append(("FAIL", f"no encuentro el id de la app en {k}"))
    if not ios:
        out.append(
            ("FAIL", "no encuentro PRODUCT_BUNDLE_IDENTIFIER en el proyecto de iOS")
        )
    all_ids = {v for v in ids.values() if v} | ios
    if len(all_ids) > 1:
        out.append(
            (
                "FAIL",
                f"el id de la app no coincide entre plataformas: {sorted(all_ids)}",
            )
        )
    return out


def check_versions(root: Path) -> list[Finding]:
    pkg = json.loads(_read(root / "frontend/package.json") or "{}").get("version")
    gradle = _read(root / "frontend/android/app/build.gradle")
    name = re.search(r'versionName\s+"([^"]+)"', gradle)
    ios = set(
        re.findall(
            r"MARKETING_VERSION = ([^;]+);",
            _read(root / "frontend/ios/App/App.xcodeproj/project.pbxproj"),
        )
    )
    vals = {"package.json": pkg, "android versionName": name.group(1) if name else None}
    out: list[Finding] = []
    for k, v in vals.items():
        if not v:
            out.append(("FAIL", f"sin versión en {k}"))
    if not ios:
        out.append(("FAIL", "sin MARKETING_VERSION en iOS"))
    norm = {v for v in vals.values() if v} | ios
    if len(norm) > 1:
        out.append(
            ("FAIL", f"versión distinta entre plataformas: {vals} · iOS {sorted(ios)}")
        )
    return out


def check_signing(root: Path) -> list[Finding]:
    out: list[Finding] = []
    gradle = _read(root / "frontend/android/app/build.gradle")
    if (
        'System.getenv("WHETZY_KEYSTORE_PATH")' not in gradle
        or "signingConfigs" not in gradle
    ):
        out.append(
            (
                "FAIL",
                "build.gradle no define la firma de release por variables de entorno",
            )
        )
    if re.search(r"(storePassword|keyPassword)\s*=?\s*['\"]", gradle):
        out.append(("FAIL", "build.gradle lleva una contraseña de firma escrita"))
    ls = subprocess.run(
        ["git", "-C", str(root), "ls-files"],
        capture_output=True,
        text=True,
        check=False,
    )
    if ls.returncode != 0:
        out.append(("WARN", "git ls-files falló: no se pudo comprobar si hay material de firma versionado"))
    tracked = ls.stdout.splitlines()
    leaked = [
        f
        for f in tracked
        if f.endswith((".jks", ".keystore", ".p12", ".mobileprovision"))
    ]
    if leaked:
        out.append(("FAIL", f"hay material de firma versionado: {leaked}"))
    return out


FIGURE = re.compile(
    r"\b\d[\d.,]*\+?\s*(tracks|rutas|caminos|(learning )?paths|cursos|courses|lecciones|lessons|"
    r"preguntas|questions|skills|habilidades|certificaciones|certifications)\b",
    re.IGNORECASE,
)


def check_listing(root: Path) -> list[Finding]:
    """Límites de Play y, desde ADR-98, ninguna cifra del catálogo en el texto de las fichas."""
    text = _read(root / "docs/store/android/listing.md")
    out: list[Finding] = []
    sec = re.search(r"## Descripción corta.*?\n(.*?)\n---", text, re.DOTALL)
    if not sec:
        return [("FAIL", "listing.md no tiene «Descripción corta»")]
    langs = dict(re.findall(r"\*\*(ES|EN):\*\*\s*(.+)", sec.group(1)))
    copy = {f"Play, descripción corta {k}": v for k, v in langs.items()}
    ios = _read(root / "docs/store/ios/listing.md")
    long_ = re.search(r"## Descripción larga.*?(?=\n## |\Z)", ios, re.DOTALL)
    if long_:
        copy["App Store, descripción larga"] = long_.group(0)
    else:
        out.append(("FAIL", "ios/listing.md no tiene «Descripción larga»"))
    for lang in ("ES", "EN"):
        d = langs.get(lang)
        if d is None:
            out.append(("FAIL", f"falta la descripción corta {lang}"))
        elif len(d) > 80:
            out.append(
                ("FAIL", f"descripción corta {lang}: {len(d)} caracteres (máx. 80)")
            )
    for where, t in copy.items():
        m = FIGURE.search(t)
        if m:
            out.append(
                (
                    "FAIL",
                    f"{where} publica una cifra del catálogo (ADR-98): «{m.group(0)}»",
                )
            )
    return out


def check_assets(root: Path) -> list[Finding]:
    base = root / "docs/store/screenshots"
    out: list[Finding] = []
    for lang in ("es", "en"):
        shots = list((base / "android-phone" / lang).glob("*.jpg"))
        if len(shots) < 2:
            out.append(
                (
                    "FAIL",
                    f"Play pide ≥2 capturas de teléfono en {lang}; hay {len(shots)}",
                )
            )
        if not (base / "android-feature-graphic" / f"{lang}.jpg").exists():
            out.append(("FAIL", f"falta el gráfico destacado {lang}"))
    return out


def check_ios_privacy(root: Path) -> list[Finding]:
    p = root / "frontend/ios/App/App/PrivacyInfo.xcprivacy"
    if not p.exists():
        return [("FAIL", "falta PrivacyInfo.xcprivacy")]
    try:
        d = plistlib.loads(p.read_bytes())
    except Exception as e:  # noqa: BLE001 — cualquier plist roto es un fallo
        return [("FAIL", f"PrivacyInfo.xcprivacy no se puede leer: {e}")]
    if "NSPrivacyTracking" not in d:
        return [("FAIL", "PrivacyInfo.xcprivacy sin NSPrivacyTracking")]
    return []


def check_codemagic(root: Path) -> list[Finding]:
    """build.gradle lee WHETZY_VERSION_CODE; si Codemagic no la define, cada tag publicaría versionCode 1."""
    gradle = _read(root / "frontend/android/app/build.gradle")
    cm = _read(root / "codemagic.yaml")
    if 'System.getenv("WHETZY_VERSION_CODE")' in gradle and "WHETZY_VERSION_CODE" not in cm:
        return [
            (
                "WARN",
                (
                    "codemagic.yaml no define WHETZY_VERSION_CODE: cada release saldría con versionCode 1 "
                    "y Play rechazaría la segunda subida"
                ),
            )
        ]
    return []


def check_legal_routes(root: Path) -> list[Finding]:
    src = _read(root / "frontend/src/pages/LegalScreen.tsx") + _read(
        root / "frontend/src/pages/DeleteAccountScreen.tsx"
    )
    out: list[Finding] = []
    if not src.strip():
        return [("FAIL", "faltan las pantallas legales y de borrado de cuenta")]
    return out


CHECKS = [
    check_app_ids,
    check_versions,
    check_signing,
    check_listing,
    check_assets,
    check_ios_privacy,
    check_legal_routes,
    check_codemagic,
]


def run(root: Path) -> list[Finding]:
    return [f for c in CHECKS for f in c(root)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args()
    findings = run(Path(args.root))
    for lvl, msg in findings:
        print(f"{lvl}: {msg}")
    fails = [f for f in findings if f[0] == "FAIL"]
    print(f"release_check: {len(fails)} FAIL, {len(findings) - len(fails)} WARN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
