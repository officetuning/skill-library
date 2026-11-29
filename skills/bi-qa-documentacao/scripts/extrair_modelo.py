"""Extrai o modelo TMDL (e, opcionalmente, as páginas PBIR) para um JSON
intermediário que alimenta a geração da documentação .docx.

Uso:
    python extrair_modelo.py <Projeto>.SemanticModel/definition [<Projeto>.Report/definition] --saida modelo.json

Prefira `--saida` a redirecionar com `>`: no Windows PowerShell 5.1 o redirecionamento
regrava o texto em UTF-16, que o `gerar_docx.js` não lê.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from check_visual_bindings import field_refs, hierarchy_refs  # noqa: E402
from tmdl_parser import caminho_longo, parse_model, visuais_ilegiveis  # noqa: E402


def git_info(path: str) -> dict:
    try:
        commit = subprocess.run(["git", "-C", path, "rev-parse", "--short", "HEAD"],
                                capture_output=True, text=True, check=True).stdout.strip()
        data = subprocess.run(["git", "-C", path, "log", "-1", "--format=%cI"],
                              capture_output=True, text=True, check=True).stdout.strip()
        return {"commit": commit, "data": data}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "data": None}


def paginas(report_dir: str) -> list[dict]:
    pages_dir = caminho_longo(report_dir) / "pages"
    problema = None
    if not pages_dir.is_dir():
        problema = f"Pasta 'pages' não encontrada em {report_dir}. Aponte para <Projeto>.Report/definition."
    elif ilegiveis := visuais_ilegiveis(pages_dir):
        problema = f"Pasta de visual sem visual.json em {report_dir}: {', '.join(ilegiveis)}"
    if problema:
        print(problema, file=sys.stderr)
        sys.exit(2)
    ordem = []
    meta = pages_dir / "pages.json"
    if meta.exists():
        ordem = json.loads(meta.read_text(encoding="utf-8-sig")).get("pageOrder", [])
    saida = []
    for pj in sorted(pages_dir.glob("*/page.json")):
        page = json.loads(pj.read_text(encoding="utf-8-sig"))
        visuais = []
        for vj in sorted(pj.parent.glob("visuals/*/visual.json")):
            v = json.loads(vj.read_text(encoding="utf-8-sig"))
            refs: list = []
            field_refs(v, refs)
            niveis: list = []
            hierarchy_refs(v, niveis)
            visuais.append({
                "nome": v.get("name", vj.parent.name),
                "tipo": (v.get("visual") or {}).get("visualType"),
                "campos": [f"'{t}'[{c}]" for t, c in sorted(set(refs))]
                          + [f"'{t}' › {h}" + (f" › {n}" if n else "") for t, h, n in sorted(set(niveis), key=str)],
            })
        saida.append({"id": pj.parent.name, "nome": page.get("displayName", pj.parent.name), "visuais": visuais})
    pos = {pid: i for i, pid in enumerate(ordem)}
    saida.sort(key=lambda p: pos.get(p["id"], len(pos)))
    return saida


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modelo")
    ap.add_argument("relatorio", nargs="?")
    ap.add_argument("--saida", help="arquivo JSON, gravado em UTF-8 (sem isto, vai para a saída padrão)")
    a = ap.parse_args()
    modelo = parse_model(a.modelo)
    modelo["origem"] = git_info(a.modelo)
    if a.relatorio:
        modelo["paginas"] = paginas(a.relatorio)
    texto = json.dumps(modelo, ensure_ascii=False, indent=2)
    if a.saida:
        caminho_longo(a.saida).write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)


if __name__ == "__main__":
    main()
