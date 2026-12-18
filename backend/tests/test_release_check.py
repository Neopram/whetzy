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
    "codemagic.yaml",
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


@pytest.fixture(autouse=True)
def _sin_git_del_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    """El pre-push exporta GIT_DIR (y compañía): sin quitarlas, el `git init`/`git add` de la
    copia temporal escribía en el repo real: `release.keystore` en el índice y `core.bare = true` en su config."""
    for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_PREFIX"):
        monkeypatch.delenv(var, raising=False)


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


# --- Revisión adversaria (§7, 2026-11-06): huecos que dejaba la primera versión ---------------------------


def warns(root: Path) -> list[str]:
    return [m for lvl, m in rc.run(root) if lvl == "WARN"]


def test_main_devuelve_0_sin_fallos_y_1_con_un_fallo(root: Path, monkeypatch, capsys):
    """La afirmación central del script es su código de salida; ningún test lo ejecutaba."""
    monkeypatch.setattr("sys.argv", ["release_check.py", "--root", str(root)])
    assert rc.main() == 0
    edit(root, "frontend/package.json", '"version": "1.0.0"', '"version": "1.2.0"')
    assert rc.main() == 1
    assert "FAIL" in capsys.readouterr().out


@pytest.mark.parametrize(
    "linea",
    ["storePassword 'x'", "storePassword = 'x'", 'storePassword="x"', "keyPassword = \"x\""],
)
def test_contrasena_escrita_en_cualquier_forma_falla(root: Path, linea: str):
    p = root / "frontend/android/app/build.gradle"
    p.write_text(p.read_text(encoding="utf-8") + f"\n// {linea}\n    {linea}\n", encoding="utf-8")
    assert any("contraseña de firma" in m for m in fails(root))


@pytest.mark.parametrize(
    "texto",
    ["730+ skills", "35 caminos", "11 cursos", "35 learning paths", "730 lecciones", "11 courses",
     "más de 700 preguntas", "1.000 questions"],
)
def test_cifras_del_catalogo_en_otras_formas_se_detectan(texto: str):
    assert rc.FIGURE.search(texto), texto


@pytest.mark.parametrize("texto", ["Todas las rutas", "Every path", "cursos y certificaciones", "Python 3"])
def test_texto_sin_cifras_no_dispara_el_detector(texto: str):
    assert not rc.FIGURE.search(texto), texto


def test_git_roto_no_da_verde_en_silencio(
    root: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
):
    # Fuera del árbol de `root`: dentro, `git` encontraría el repositorio padre y no fallaría.
    sin_git = tmp_path_factory.mktemp("sin_git")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(sin_git.parent))
    shutil.copytree(root, sin_git, ignore=shutil.ignore_patterns(".git"), dirs_exist_ok=True)
    assert any("git" in m for m in warns(sin_git))


def test_codemagic_sin_version_code_avisa(root: Path):
    """build.gradle lee WHETZY_VERSION_CODE; si Codemagic no la define, cada tag publicaría versionCode 1."""
    assert any("WHETZY_VERSION_CODE" in m for m in warns(root))
    p = root / "codemagic.yaml"
    p.write_text(p.read_text(encoding="utf-8") + "\n  WHETZY_VERSION_CODE: $BUILD_NUMBER\n", encoding="utf-8")
    assert not any("WHETZY_VERSION_CODE" in m for m in warns(root))
