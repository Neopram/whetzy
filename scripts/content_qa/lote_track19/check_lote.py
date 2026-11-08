"""Comprobación a máquina de un candidato de skill de track19 (37.6 nivel B, exento de ejecución).

    python check_lote.py CANDIDATO.json FRAGMENTOS.json        # skill nueva: 10 preguntas + lección + término
    python check_lote.py TERMINOS.json FRAGMENTOS_DIR --terminos  # términos de skills existentes

Imprime un problema por línea y «OK» si no hay ninguno; sale con 1 si hay problemas. Comprueba la forma de
cada pregunta (tipos mcq, true_false y fill_blank; 4+4 opciones, la correcta ni vacía ni la más larga,
paridad ES/EN), los ids, la cita literal (fuentes `reusar`: `quote` aparece en el fragmento) o la copia
≤ 8 palabras (fuentes `cita`), el YAML de los bloques ```yaml (PyYAML), el campo `code` prohibido,
la lección (150–300 palabras ES y EN, ejemplo y salida, language text|yaml) y el término.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

TIPOS = {"mcq", "true_false", "fill_blank"}
MAX_COPIA = 8
CAMPOS_Q = ["id", "skill_id", "type", "difficulty_tier", "question_es", "question_en", "explanation_es", "explanation_en", "fid"]


def norm(t: str) -> list[str]:
    return re.findall(r"[a-záéíóúñü0-9_\-\.]+", t.lower())


def nspace(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


def racha(palabras: list[str], src: list[str]) -> int:
    s = " " + " ".join(src) + " "
    best = 0
    for a in range(len(palabras)):
        b = a + best + 1
        while b <= min(len(palabras), a + 60) and " " + " ".join(palabras[a:b]) + " " in s:
            best = b - a
            b += 1
    return best


def yaml_roto(texto: str) -> list[str]:
    out = []
    for b in re.findall(r"```(?:yaml|yml)\n(.*?)```", texto, re.DOTALL | re.IGNORECASE):
        try:
            list(yaml.safe_load_all(b))
        except yaml.YAMLError as e:
            out.append(str(e).splitlines()[0][:80])
    return out


def revisa_termino(te: dict, frs: dict, p: list[str], pre: str = "") -> None:
    for c in ("term_es", "term_en", "definition_es", "definition_en"):
        if not te.get(c):
            p.append(f"{pre}término: falta {c}")
    fr = frs.get(te.get("fid", ""))
    if te.get("fid") and not fr:
        p.append(f"{pre}término: fid {te.get('fid')} no está en los fragmentos")
    if fr and fr["mark"] == "cita":
        n = racha(norm(te.get("definition_en", "")), norm(fr["texto"]))
        if n > MAX_COPIA:
            p.append(f"{pre}término: copia {n} palabras seguidas del fragmento {fr['fid']}")
    if fr and fr["mark"] == "reusar" and te.get("quote") and nspace(te["quote"]) not in nspace(fr["texto"]):
        p.append(f"{pre}término: quote no aparece literal en {fr['fid']}")


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    cand = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    p: list[str] = []
    if "--terminos" in sys.argv:
        base = Path(sys.argv[2])
        for te in cand.get("terms", []):
            sk = te.get("skill_id", "")
            f = base / sk / "fragmentos.json"
            if not f.exists():
                p.append(f"{sk}: sin paquete de fragmentos")
                continue
            frs = {x["fid"]: x for x in json.loads(f.read_text(encoding="utf-8"))}
            revisa_termino(te, frs, p, f"{sk} ")
        print("\n".join(p) if p else "OK")
        return 1 if p else 0
    frs = {f["fid"]: f for f in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))}
    sk = cand.get("skill_id", "")
    qs = cand.get("questions", [])
    if len(qs) != 10:
        p.append(f"hay {len(qs)} preguntas, deben ser 10")
    digitos = sk.replace("sk", "")
    for i, q in enumerate(qs, 1):
        t = f"{q.get('id')}"
        for c in CAMPOS_Q:
            if not q.get(c):
                p.append(f"{t}: falta {c}")
        if q.get("id") != f"q{digitos}{i:03d}":
            p.append(f"{t}: el id debe ser q{digitos}{i:03d}")
        if q.get("skill_id") != sk:
            p.append(f"{t}: skill_id distinto de {sk}")
        if "code" in q:
            p.append(f"{t}: lleva campo `code`")
        ty = q.get("type")
        if ty not in TIPOS:
            p.append(f"{t}: tipo {ty} no permitido")
            continue
        if q.get("difficulty_tier") not in ("easy", "medium", "hard"):
            p.append(f"{t}: difficulty_tier inválido")
        oe, on = q.get("options_es"), q.get("options_en")
        if ty == "mcq":
            if not (isinstance(oe, list) and isinstance(on, list) and len(oe) == 4 and len(on) == 4):
                p.append(f"{t}: hacen falta 4 opciones en ES y en EN")
            else:
                ci = q.get("correct_index")
                if not isinstance(ci, int) or not 0 <= ci < 4:
                    p.append(f"{t}: correct_index inválido")
                else:
                    if len({o.strip().lower() for o in on}) != 4 or len({o.strip().lower() for o in oe}) != 4:
                        p.append(f"{t}: opciones repetidas")
                    for idi, ops in (("EN", on), ("ES", oe)):
                        lg = [len(o) for o in ops]
                        if lg.count(lg[ci]) == 1 and lg[ci] in (max(lg), min(lg)) and max(lg) != min(lg):
                            p.append(f"{t}: la correcta es la única opción más {'larga' if lg[ci] == max(lg) else 'corta'} ({idi})")
                    if any(not o.strip() for o in on + oe):
                        p.append(f"{t}: opción vacía")
        elif ty == "true_false":
            if oe != ["Verdadero", "Falso"] or on != ["True", "False"] or q.get("correct_index") not in (0, 1):
                p.append(f"{t}: true_false debe llevar Verdadero/Falso, True/False y correct_index 0/1")
        elif ty == "fill_blank":
            if "___" not in q.get("question_es", "") or "___" not in q.get("question_en", ""):
                p.append(f"{t}: fill_blank sin hueco ___")
            if not q.get("correct_answer_es") or not q.get("correct_answer_en"):
                p.append(f"{t}: fill_blank sin correct_answer")
            if oe or on:
                p.append(f"{t}: fill_blank no lleva opciones")
        todo = " ".join(str(x) for x in [q.get("question_es"), q.get("question_en"), *(oe or []), *(on or []), q.get("explanation_es"), q.get("explanation_en")] if x)
        for e in yaml_roto(todo):
            p.append(f"{t}: YAML inválido en un bloque ```yaml ({e})")
        fr = frs.get(q.get("fid", ""))
        if not fr:
            p.append(f"{t}: fid {q.get('fid')} no está en los fragmentos")
        elif fr["mark"] == "reusar":
            qt = q.get("quote", "")
            if len(qt.split()) < 4 or nspace(qt) not in nspace(fr["texto"]):
                p.append(f"{t}: quote no aparece literal en el fragmento {fr['fid']}")
        else:
            en = norm(" ".join(str(x) for x in [q.get("question_en"), *(on or []), q.get("correct_answer_en"), q.get("explanation_en")] if x))
            n = racha(en, norm(fr["texto"]))
            if n > MAX_COPIA:
                p.append(f"{t}: copia {n} palabras seguidas del fragmento {fr['fid']} (variante cita, máximo {MAX_COPIA})")
    pos = [q["correct_index"] for q in qs if q.get("type") == "mcq" and isinstance(q.get("correct_index"), int)]
    if pos and max(pos.count(k) for k in range(4)) > max(3, (len(pos) * 3) // 5):
        p.append(f"correcta en la misma posición en demasiadas preguntas: {[pos.count(k) for k in range(4)]}")
    le = cand.get("lesson") or {}
    for c in ("title_es", "title_en", "description_es", "description_en", "body_es", "body_en", "example_code", "example_output"):
        if not le.get(c):
            p.append(f"lección: falta {c}")
    if le.get("language") not in ("text", "yaml"):
        p.append("lección: language debe ser text (HCL) o yaml")
    if not isinstance(le.get("duration_minutes"), int) or not 20 <= le["duration_minutes"] <= 60:
        p.append("lección: duration_minutes debe ser un entero entre 20 y 60")
    for lang in ("es", "en"):
        n = len(re.findall(r"\S+", le.get("body_" + lang, "")))
        if not 150 <= n <= 300:
            p.append(f"lección: body_{lang} tiene {n} palabras (150–300)")
    if le.get("language") == "yaml" and le.get("example_code"):
        try:
            list(yaml.safe_load_all(le["example_code"]))
        except yaml.YAMLError as e:
            p.append(f"lección: example_code no es YAML válido ({str(e).splitlines()[0][:80]})")
    for f in frs.values():
        if f["mark"] != "cita":
            continue
        for lang in ("es", "en"):
            n = racha(norm(le.get("body_" + lang, "")), norm(f["texto"]))
            if n > MAX_COPIA:
                p.append(f"lección body_{lang}: copia {n} palabras seguidas de una fuente `cita` ({f['fid']})")
    revisa_termino(cand.get("term") or {}, frs, p)
    print("\n".join(p) if p else "OK")
    return 1 if p else 0


if __name__ == "__main__":
    sys.exit(main())
