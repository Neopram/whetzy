"""Guarda de `scripts/release_check.py`: cada comprobación se prueba en rojo sobre una copia mínima."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "release_check", REPO / "scripts" / "release_check.py"
)
rc = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
spec.loader.exec_module(rc)  # type: ignore[union-attr]

FILES = [
    "frontend/capacitor.config.ts",
    "frontend/package.json",
    "frontend/android/app/build.gradle",
    "frontend/ios/App/App.xcodeproj/project.pbxproj",
    "frontend/ios/App/App/PrivacyInfo.xcprivacy",
    "frontend/src/pages/LegalScreen.tsx",
    "frontend/src/pages/DeleteAccountScreen.tsx",
    "docs/store/android/listing.md",
    "docs/store/ios/listing.md",
]
for lang in ("es", "en"):
    FILES.append(f"docs/store/screenshots/android-feature-graphic/{lang}.jpg")
    FILES += [
        f"docs/store/screenshots/android-phone/{lang}/{n}.jpg"
        for n in ("01-hoy", "02-pregunta")
    ]


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    for f in FILES:
        dst = tmp_path / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / f, dst)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def fails(root: Path) -> list[str]:
    return [m for lvl, m in rc.run(root) if lvl == "FAIL"]


def edit(root: Path, rel: str, old: str, new: str) -> None:
    p = root / rel
    s = p.read_text(encoding="utf-8")
    assert old in s, f"{old!r} no está en {rel}"
    p.write_text(s.replace(old, new, 1), encoding="utf-8")


def test_el_repo_actual_pasa():
    assert [m for lvl, m in rc.run(REPO) if lvl == "FAIL"] == []


def test_copia_minima_pasa(root: Path):
    assert fails(root) == []


def test_version_distinta_falla(root: Path):
    edit(root, "frontend/package.json", '"version": "1.0.0"', '"version": "1.2.0"')
    assert any("versión distinta" in m for m in fails(root))


def test_ios_1_0_contra_android_1_0_0_falla(root: Path):
    """Ya no se tratan como iguales: la versión es la misma cadena en las tres plataformas."""
    edit(
        root,
        "frontend/ios/App/App.xcodeproj/project.pbxproj",
        "MARKETING_VERSION = 1.0.0;",
        "MARKETING_VERSION = 1.0;",
    )
    assert any("versión distinta" in m for m in fails(root))


def test_id_de_app_distinto_falla(root: Path):
    edit(
        root,
        "frontend/android/app/build.gradle",
        'applicationId "app.whetzy"',
        'applicationId "app.otro"',
    )
    assert any("no coincide" in m for m in fails(root))


def test_sin_firma_por_entorno_falla(root: Path):
    edit(
        root,
        "frontend/android/app/build.gradle",
        'System.getenv("WHETZY_KEYSTORE_PATH")',
        'System.getenv("OTRA")',
    )
    assert any("firma de release" in m for m in fails(root))


def test_contrasena_escrita_falla(root: Path):
    edit(
        root,
        "frontend/android/app/build.gradle",
        "storePassword System.getenv",
        "storePassword 'abc' //",
    )
    assert any("contraseña" in m for m in fails(root))


def test_keystore_versionado_falla(root: Path):
    (root / "release.keystore").write_bytes(b"x")
    subprocess.run(["git", "-C", str(root), "add", "release.keystore"], check=True)
    assert any("material de firma" in m for m in fails(root))


def test_descripcion_corta_larga_falla(root: Path):
    edit(root, "docs/store/android/listing.md", "**ES:** ", "**ES:** " + "x" * 90)
    assert any("máx. 80" in m for m in fails(root))


def test_cifra_en_la_descripcion_corta_de_play_falla(root: Path):
    edit(
        root,
        "docs/store/android/listing.md",
        "y prepara certificaciones",
        "y 35 tracks",
    )
    assert any("Play" in m and "cifra" in m for m in fails(root))


def test_cifra_en_la_descripcion_larga_de_ios_falla(root: Path):
    edit(
        root,
        "docs/store/ios/listing.md",
        "**Todas las rutas.**",
        "**35 tracks. 730 habilidades.**",
    )
    assert any("App Store" in m and "cifra" in m for m in fails(root))


def test_las_fichas_actuales_no_llevan_cifras():
    assert [m for lvl, m in rc.run(REPO) if "cifra" in m] == []


def test_pocas_capturas_falla(root: Path):
    (root / "docs/store/screenshots/android-phone/es/02-pregunta.jpg").unlink()
    assert any("≥2 capturas" in m for m in fails(root))


def test_sin_grafico_destacado_falla(root: Path):
    (root / "docs/store/screenshots/android-feature-graphic/en.jpg").unlink()
    assert any("gráfico destacado" in m for m in fails(root))


def test_manifiesto_de_privacidad_roto_falla(root: Path):
    (root / "frontend/ios/App/App/PrivacyInfo.xcprivacy").write_text(
        "<no es plist", encoding="utf-8"
    )
    assert any("PrivacyInfo" in m for m in fails(root))
