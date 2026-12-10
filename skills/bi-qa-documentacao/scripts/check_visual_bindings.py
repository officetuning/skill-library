"""Camada 3 do QA: todo campo usado em visual.json existe no modelo TMDL?

Uso:
    python check_visual_bindings.py <Projeto>.SemanticModel/definition <Projeto>.Report/definition

Sai com código 1 se houver referência quebrada (quebra o pipeline) e com 2 se o
relatório não puder ser lido (sem `pages`, ou pasta de visual sem `visual.json`).
Percorre o JSON inteiro de cada visual.json atrás de dois tipos de nó:
{"Expression": {"SourceRef": {"Entity": <tabela>}}, "Property": <campo>}
(colunas, medidas e agregações) e
{"HierarchyLevel": {"Expression": {"Hierarchy": ...}, "Level": <nível>}}
(níveis de hierarquia do modelo, e também a hierarquia inteira, sem nível;
hierarquias automáticas de data ficam de fora).
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from tmdl_parser import caminho_longo, model_fields, parse_model, visuais_ilegiveis  # noqa: E402

# Saída em UTF-8 mesmo redirecionada no Windows (cp1252), onde ✔️ e ❗ derrubavam o script.
for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def field_refs(node, found: list[tuple[str, str]]):
    if isinstance(node, dict):
        prop = node.get("Property")
        entity = (((node.get("Expression") or {}).get("SourceRef") or {}).get("Entity"))
        if isinstance(prop, str) and isinstance(entity, str):
            found.append((entity, prop))
        for v in node.values():
            field_refs(v, found)
    elif isinstance(node, list):
        for v in node:
            field_refs(v, found)


def _hierarquia(no) -> tuple:
    """(tabela, hierarquia) de um nó {"Expression": {"SourceRef": ...}, "Hierarchy": nome}."""
    entity = ((no.get("Expression") or {}).get("SourceRef") or {}).get("Entity")
    return entity, no.get("Hierarchy")


def hierarchy_refs(node, found: list[tuple[str, str, str | None]]):
    """(tabela, hierarquia, nível) de cada referência a hierarquia do modelo.

    Nível `None` = a hierarquia inteira. Referências por apelido (`SourceRef.Source`) e
    hierarquias automáticas de data (`PropertyVariationSource`) ficam de fora.
    """
    if isinstance(node, dict):
        hl = node.get("HierarchyLevel")
        if isinstance(hl, dict):
            ref = (*_hierarquia((hl.get("Expression") or {}).get("Hierarchy") or {}), hl.get("Level"))
            if all(isinstance(x, str) for x in ref):
                found.append(ref)
            return  # a hierarquia dentro do nível já foi conferida
        h = node.get("Hierarchy")
        if isinstance(h, dict):
            ref = _hierarquia(h)
            if all(isinstance(x, str) for x in ref):
                found.append((*ref, None))
        for v in node.values():
            hierarchy_refs(v, found)
    elif isinstance(node, list):
        for v in node:
            hierarchy_refs(v, found)


def model_levels(model) -> set[tuple[str, str, str | None]]:
    """Níveis do modelo; `(tabela, hierarquia, None)` representa a hierarquia inteira."""
    hierarquias = [(t["nome"], h) for t in model["tabelas"] for h in t["hierarquias"]]
    return {(t, h["nome"], n) for t, h in hierarquias for n in [*h["niveis"], None]}


def ordenacao_sem_mdx(model_dir: str) -> list[str]:
    """Colunas usadas em sortByColumn com isAvailableInMdx false: o Desktop recusa abrir o modelo."""
    achadas = []
    for arq in sorted((caminho_longo(model_dir) / "tables").glob("*.tmdl")):
        texto = arq.read_text(encoding="utf-8-sig")
        nome = lambda s: s.strip().strip("'")
        usadas = {nome(m) for m in re.findall(r"^\s+sortByColumn:\s*(.+?)\s*$", texto, re.M)}
        for bloco in re.split(r"^(?=\t(?:column|measure|hierarchy|partition|annotation)\b)", texto, flags=re.M):
            m = re.match(r"\tcolumn\s+('[^']+'|[^\s=]+)", bloco)
            if m and nome(m[1]) in usadas and re.search(r"^\s+isAvailableInM[Dd][Xx]:\s*false", bloco, re.M):
                achadas.append(f"{arq.stem}[{nome(m[1])}]")
    return achadas


def main(model_dir: str, report_dir: str) -> int:
    modelo = parse_model(model_dir)
    campos, niveis = model_fields(modelo), model_levels(modelo)
    pages = caminho_longo(report_dir) / "pages"
    if not pages.is_dir():
        print(f"Pasta 'pages' não encontrada em {report_dir}. O relatório está em PBIR?", file=sys.stderr)
        return 2
    if ilegiveis := visuais_ilegiveis(pages):
        print(f"Pasta de visual sem visual.json em {report_dir}: {', '.join(ilegiveis)}", file=sys.stderr)
        return 2

    quebrados = []
    total = 0
    for vj in sorted(pages.rglob("visual.json")):
        visual = json.loads(vj.read_text(encoding="utf-8-sig"))
        refs: list[tuple[str, str]] = []
        field_refs(visual, refs)
        nivel_refs: list[tuple[str, str, str | None]] = []
        hierarchy_refs(visual, nivel_refs)
        for ref in sorted(set(refs)):
            total += 1
            if ref not in campos:
                quebrados.append((vj.relative_to(pages), f"'{ref[0]}'[{ref[1]}]"))
        for ref in sorted(set(nivel_refs), key=str):
            total += 1
            if ref not in niveis:
                nivel = f", nível {ref[2]}" if ref[2] else ""
                quebrados.append((vj.relative_to(pages), f"'{ref[0]}' hierarquia {ref[1]}{nivel}"))

    if sem_mdx := ordenacao_sem_mdx(model_dir):
        print("❗ coluna de ordenação (sortByColumn) com isAvailableInMdx false; o Desktop não abre o projeto:")
        for c in sem_mdx:
            print(f"  {c}")
        return 1
    if quebrados:
        print(f"❗ {len(quebrados)} referência(s) sem correspondente no modelo:")
        for arquivo, descricao in quebrados:
            print(f"  {arquivo}: {descricao}")
        return 1
    print(f"✔️ {total} referência(s) conferidas; todas existem no modelo.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
