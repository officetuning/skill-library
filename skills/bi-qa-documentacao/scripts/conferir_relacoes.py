#!/usr/bin/env python3
"""Confere as relações do modelo antes de criar medidas: relação errada contamina todos os números, sem dar erro.

Uso:
    python conferir_relacoes.py <Projeto>.SemanticModel/definition [--consultas relacoes.dax]

Lê só os arquivos. [corrigir]: tabela ou coluna que não existe, tipos diferentes nos dois lados.
[decidir]: filtro nos dois sentidos, muitos para muitos, relação inativa que nenhuma medida ativa, tabela com
medidas ou de fatos sem relação, e tabela presente que também está marcada como removida (PBI_RemovedChildren).
--consultas grava uma consulta DAX por relação, para rodar com consulta_motor.ps1 e ler com ler_xml.py: conta
chaves sem par, linhas com chave vazia e chaves repetidas no lado "um". Isso os arquivos não mostram.

Saída 1: há [corrigir]. 0: não há (leia os [decidir]). 2: modelo que não deu para ler.
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tmdl_parser import _tabela_da_coluna, _unquote, caminho_longo, parse_model  # noqa: E402

AUTOMATICA = re.compile(r"^(LocalDateTable|DateTableTemplate)_")
REMOVIDAS = re.compile(r"^\s*annotation PBI_RemovedChildren\s*=\s*(\[.*\])\s*$")


def partes(ref):
    """`'Minha Tabela'.'Minha Coluna'` -> (tabela, coluna)."""
    tabela = _tabela_da_coluna(ref)
    inicio = len(tabela.replace("'", "''")) + 2 if ref.strip().startswith("'") else len(tabela)
    return tabela, _unquote(ref.strip()[inicio + 1:])


def nome_dax(tabela, coluna=None):
    return "'" + tabela.replace("'", "''") + "'" + (f"[{coluna.replace(']', ']]')}]" if coluna is not None else "")


def relacoes(modelo):
    for r in modelo["relacionamentos"]:
        if r.get("fromColumn") and r.get("toColumn"):
            de, para = partes(r["fromColumn"]), partes(r["toColumn"])
            if not AUTOMATICA.match(para[0]):
                yield r, de, para


def marcadas_como_removidas(definicao):
    """Tabelas presentes no modelo que a própria fonte lista como removidas: (tabela, expressão)."""
    expressoes = definicao / "expressions.tmdl"
    if not expressoes.is_file():
        return []
    atual, marcadas = None, {}
    for linha in expressoes.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"expression\s+('(?:[^']|'')+'|[^\s=]+)", linha)
        if m:
            atual = _unquote(m[1])
        m = REMOVIDAS.match(linha)
        if m and atual:
            try:
                itens = json.loads(m[1])
            except ValueError:
                continue
            for i in itens:
                objeto = (i.get("remoteItemId") or {}).get("analysisServicesObject") or {}
                if i.get("objectType") == "Table" and objeto.get("sourceLineageTag"):
                    marcadas.setdefault(atual, set()).add(objeto["sourceLineageTag"])
    achadas = []
    for arquivo in sorted((definicao / "tables").glob("*.tmdl")):
        texto = arquivo.read_text(encoding="utf-8-sig")
        nome = re.search(r"(?m)^table\s+('(?:[^']|'')+'|\S+)", texto)
        etiqueta = re.search(r"(?m)^(?:\t| {4})sourceLineageTag:\s*(.+?)\s*$", texto)
        fonte = re.search(r"(?m)^\s+expressionSource:\s*(.+?)\s*$", texto)
        if nome and etiqueta and fonte and etiqueta[1] in marcadas.get(_unquote(fonte[1]), ()):
            achadas.append((_unquote(nome[1]), _unquote(fonte[1])))
    return achadas


def conferir(modelo, definicao):
    corrigir, decidir = [], []
    colunas = {(t["nome"], c["nome"]): (c.get("props") or {}).get("dataType") for t in modelo["tabelas"] for c in t["colunas"]}
    tabelas = {t["nome"] for t in modelo["tabelas"]}
    formulas = "\n".join(str(m["expressao"]) for t in modelo["tabelas"] for m in t["medidas"] if m["expressao"])
    limpas = re.sub(r"[\s']", "", formulas).lower()
    ligadas = set()
    for r, de, para in relacoes(modelo):
        nome = f"{de[0]}[{de[1]}] → {para[0]}[{para[1]}]"
        ligadas |= {de[0], para[0]}
        ausentes = [f"{t}[{c}]" for t, c in (de, para) if (t, c) not in colunas]
        if ausentes:
            faltam = [t for t, _ in (de, para) if t not in tabelas]
            corrigir.append(f"{nome}: não existe " + (f"a tabela {faltam[0]}" if faltam else "a coluna " + ausentes[0]))
            continue
        tipos = colunas[de], colunas[para]
        if all(tipos) and tipos[0] != tipos[1]:
            corrigir.append(f"{nome}: tipos diferentes ({tipos[0]} e {tipos[1]}); a ligação pode falhar ou ficar lenta")
        if r["crossFilteringBehavior"] == "bothDirections" and r.get("fromCardinality") != "one":
            decidir.append(f"{nome}: filtra nos dois sentidos; confirme se é mesmo preciso, porque pode mudar totais de outras tabelas")
        if r.get("toCardinality") == "many":
            decidir.append(f"{nome}: muitos para muitos; o total pode não ser a soma das linhas")
        if r["isActive"] == "false":
            pares = [re.sub(r"[\s']", "", f"{a[0]}[{a[1]}],{b[0]}[{b[1]}]").lower() for a, b in ((de, para), (para, de))]
            if not any(f"userelationship({p})" in limpas for p in pares):
                decidir.append(f"{nome}: inativa e nenhuma medida a ativa; serve para algo?")
    soltas = []
    for t in modelo["tabelas"]:
        if t["nome"] in ligadas or not t["colunas"] or t.get("modo") == "calculationGroup" or AUTOMATICA.match(t["nome"] or ""):
            continue
        if t["papel"] == "Fato" or (t["papel"] != "Interna" and t["medidas"]):
            soltas.append(t["nome"])
    if soltas:
        decidir.append(f"sem nenhuma relação: {', '.join(soltas)}. Os filtros das outras tabelas não chegam nelas; é de propósito?")
    for tabela, fonte in marcadas_como_removidas(definicao):
        decidir.append(f"{tabela}: está no modelo e também na lista de removidas da fonte {fonte} (PBI_RemovedChildren, em "
                       "expressions.tmdl). Há relato de tabela que some ao abrir no Desktop: guarde uma cópia, abra e veja se ela continua lá")
    return corrigir, decidir


def consulta(de, para):
    muitos, k, um, c = nome_dax(de[0]), nome_dax(*de), nome_dax(para[0]), nome_dax(*para)
    rotulo = f"{de[0]}[{de[1]}] -> {para[0]}[{para[1]}]".replace('"', '""')
    return f"""EVALUATE
VAR vPares = DISTINCT ( {c} )
VAR vSemPar = FILTER ( DISTINCT ( {k} ), NOT ISBLANK ( {k} ) && NOT ( {k} IN vPares ) )
RETURN
    ROW (
        "Relação", "{rotulo}",
        "Linhas", COUNTROWS ( {muitos} ),
        "Chaves sem par", COUNTROWS ( vSemPar ) + 0,
        "Linhas sem par", CALCULATE ( COUNTROWS ( {muitos} ), vSemPar ) + 0,
        "Linhas com chave vazia", COUNTROWS ( FILTER ( {muitos}, ISBLANK ( {k} ) ) ) + 0,
        "Chaves repetidas no lado um", COUNTROWS ( {um} ) - COUNTROWS ( vPares )
    )"""


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("definicao")
    ap.add_argument("--consultas")
    a = ap.parse_args()
    try:
        modelo = parse_model(a.definicao)
    except (SystemExit, OSError, UnicodeDecodeError) as erro:
        print(f"Relações não conferidas: {erro}")
        return 2
    corrigir, decidir = conferir(modelo, caminho_longo(a.definicao))
    for marca, itens in (("corrigir", corrigir), ("decidir", decidir)):
        for i in itens:
            print(f"[{marca}] {i}")
    total = len(list(relacoes(modelo)))
    print(f"{total} relação(ões) lida(s): {len(corrigir)} a corrigir, {len(decidir)} a decidir.")
    if a.consultas:
        existe = {(t["nome"], c["nome"]) for t in modelo["tabelas"] for c in t["colunas"]}
        blocos = [consulta(de, para) for _, de, para in relacoes(modelo) if de in existe and para in existe]
        if blocos:
            pathlib.Path(a.consultas).write_text("\n---\n".join(blocos) + "\n", encoding="utf-8")
            print(f"{len(blocos)} consulta(s) em {a.consultas}: rode com consulta_motor.ps1; sem isso, as chaves não foram conferidas.")
        else:
            print("Nenhuma relação para consultar: nada foi gravado.")
    elif total:
        print("Chaves sem par não aparecem nos arquivos: gere as consultas com --consultas.")
    return 1 if corrigir else 0


if __name__ == "__main__":
    sys.exit(main())
