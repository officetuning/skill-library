#!/usr/bin/env python3
"""Confere as relações do modelo antes de criar medidas: relação errada contamina todos os números, sem dar erro.

Uso:
    python conferir_relacoes.py <Projeto>.SemanticModel/definition [--consultas relacoes.dax] [--filtros <Projeto>.Report/definition]
    python conferir_relacoes.py --ler resposta.json

Lê só os arquivos. [corrigir]: tabela ou coluna que não existe, tipos diferentes nos dois lados.
[decidir]: filtro nos dois sentidos, muitos para muitos, relação inativa que nenhuma medida ativa, tabela com
medidas ou de fatos sem relação, tabela presente que também está marcada como removida (PBI_RemovedChildren) e
corte em "hoje" que vale para a dimensão e não para a tabela ligada a ela (cria "(Em branco)" nos filtros).
--filtros lê as segmentações do relatório: põe em --consultas uma consulta por campo, que conta itens vazios na
lista, e aponta a segmentação solta que alimenta medida (simulador: exige casos refeitos por fora).
--ler lê a resposta de consulta_motor.ps1 e diz o que cada contagem significa.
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
from conferir_fontes import FUSO, RELOGIO, sem_comentario  # noqa: E402
from ler_xml import carregar  # noqa: E402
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


def cortadas_em_hoje(modelo):
    """{tabela: código M} das que descartam linhas depois de hoje. "Até hoje mais 90 dias" não é corte."""
    def relogio(codigo):
        return RELOGIO.search(codigo) or FUSO.search(codigo)
    nomes = [re.escape(e["nome"]) for e in modelo["expressoes"]
             if relogio(e["codigo"]) and "Table." not in e["codigo"] and "=>" not in e["codigo"]]
    hoje = r'(?:#"(?:%s)"|\b(?:%s)\b)' % (("|".join(nomes),) * 2) if nomes else r"(?!)"
    corta = {}
    for t in modelo["tabelas"]:
        codigo = sem_comentario("\n".join(t["fontes"]))
        if re.search(r"Table\.SelectRows\([^\n]*?<=?\s*(?:%s|Date\.From\(\s*DateTime)" % hoje, codigo):
            corta[t["nome"]] = codigo
    return corta


def consulta_a(codigo, tabela):
    """O código M lê a consulta `tabela` (ou o arquivo com o nome dela)? Nome dentro de outro texto não conta."""
    nome = re.escape(tabela)
    sem_textos = re.sub(r'(?<!#)"(?:[^"]|"")*"', '""', sem_comentario(codigo))
    return bool(re.search(r'#"%s"|(?<![\w\[#"])%s(?![\w\]"])' % (nome, nome), sem_textos)
                or re.search(r'[/\\]%s\.\w+"' % nome, codigo))


def campos_dos_filtros(relatorio):
    """{(tabela, coluna)} das segmentações do relatório."""
    achados = set()
    for v in sorted((caminho_longo(relatorio) / "pages").glob("*/visuals/*/visual.json")):
        visual = json.loads(v.read_text(encoding="utf-8-sig")).get("visual") or {}
        if visual.get("visualType") not in ("slicer", "advancedSlicerVisual", "listSlicer", "textSlicer"):
            continue
        for papel in ((visual.get("query") or {}).get("queryState") or {}).values():
            for p in papel.get("projections", []):
                c = (p.get("field") or {}).get("Column")
                if c:
                    achados.add((c["Expression"]["SourceRef"].get("Entity"), c["Property"]))
    return achados


def simuladores(modelo, filtros):
    """Tabelas sem relação, escolhidas numa segmentação e lidas por alguma medida."""
    ligadas = {t for _, de, para in relacoes(modelo) for t in (de[0], para[0])}
    formulas = "\n".join(str(m["expressao"]) for t in modelo["tabelas"] for m in t["medidas"] if m["expressao"])
    return sorted({t for t, _ in filtros if t and t not in ligadas
                   and re.search(r"(?:'%s'|(?<!\w)%s)\s*\[" % (re.escape(t.replace("'", "''")), re.escape(t)), formulas)})


def conferir(modelo, definicao, filtros=()):
    corrigir, decidir = [], []
    corta = cortadas_em_hoje(modelo)
    codigo = {t["nome"]: "\n".join(t["fontes"]) for t in modelo["tabelas"]}
    for _, de, para in relacoes(modelo):
        # quem consulta a dimensão no próprio código já se limita a quem está nela
        if para[0] in corta and de[0] not in corta and not consulta_a(codigo.get(de[0], ""), para[0]):
            decidir.append(f"{para[0]} descarta o que vem depois de hoje e {de[0]}, ligada a ela, não: linha de {de[0]} que aponta "
                           f"para item descartado vira \"(Em branco)\" nos filtros. Corte as duas ou confirme que não há caso")
    for t in simuladores(modelo, filtros):
        decidir.append(f"{t}: escolha solta que muda o resultado de medida (simulador ou calculadora). Refaça casos por fora "
                       "antes de entregar (references/conferir-numeros-na-fonte.md, \"Simulador e calculadora\")")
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


def consulta_filtro(tabela, coluna):
    c = nome_dax(tabela, coluna)
    rotulo = f"{tabela}[{coluna}]".replace('"', '""')
    return f"""EVALUATE
ROW (
    "Filtro", "{rotulo}",
    "Itens", COUNTROWS ( VALUES ( {c} ) ) + 0,
    "Itens vazios", COUNTROWS ( FILTER ( VALUES ( {c} ), TRIM ( {c} & "" ) = "" ) ) + 0
)"""


def ler(resposta):
    """Traduz a resposta do motor. Devolve (corrigir, decidir, linhas lidas)."""
    corrigir, decidir, lidas = [], [], 0
    for linhas in carregar(resposta).values():
        for r in linhas:
            n = {k: int(float(v)) for k, v in r.items() if re.fullmatch(r"-?\d+(\.\d+)?([eE][+-]?\d+)?", v or "")}
            if "Filtro" in r and "Itens vazios" in n:
                lidas += 1
                if n["Itens vazios"]:
                    corrigir.append(f"filtro {r['Filtro']}: a lista mostra (Em branco) para o leitor")
                elif not n.get("Itens"):
                    corrigir.append(f"filtro {r['Filtro']}: a lista está vazia")
            elif "Relação" in r and "Chaves sem par" in n:
                lidas += 1
                if n["Chaves sem par"]:
                    decidir.append(f"{r['Relação']}: {n['Chaves sem par']} chave(s) sem par em {n.get('Linhas sem par', 0)} linha(s): cadastro faltando ou erro de carga?")
                if n.get("Linhas com chave vazia"):
                    decidir.append(f"{r['Relação']}: {n['Linhas com chave vazia']} linha(s) com a chave vazia; é esperado?")
                if n.get("Chaves repetidas no lado um"):
                    decidir.append(f"{r['Relação']}: {n['Chaves repetidas no lado um']} chave(s) repetida(s) no lado um")
    return corrigir, decidir, lidas


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("definicao", nargs="?")
    ap.add_argument("--consultas")
    ap.add_argument("--filtros", metavar="RELATORIO", help="pasta <Projeto>.Report/definition")
    ap.add_argument("--ler", metavar="RESPOSTA", help="resposta de consulta_motor.ps1")
    a = ap.parse_args()
    if a.ler:
        try:
            corrigir, decidir, lidas = ler(a.ler)
        except (OSError, ValueError, SyntaxError) as erro:
            print(f"Resposta não lida: {erro}")
            return 2
        for marca, itens in (("corrigir", corrigir), ("decidir", decidir)):
            for i in itens:
                print(f"[{marca}] {i}")
        print(f"{lidas} contagem(ns) lida(s): {len(corrigir)} a corrigir, {len(decidir)} a decidir.")
        if not lidas:
            print("Nenhuma contagem na resposta: nada foi conferido (veja se as consultas deram erro).")
            return 2
        return 1 if corrigir else 0
    if not a.definicao:
        ap.error("diga a pasta definition do modelo, ou use --ler")
    try:
        modelo = parse_model(a.definicao)
        filtros = campos_dos_filtros(a.filtros) if a.filtros else set()
    except (SystemExit, OSError, ValueError) as erro:
        print(f"Relações não conferidas: {erro}")
        return 2
    corrigir, decidir = conferir(modelo, caminho_longo(a.definicao), filtros)
    for marca, itens in (("corrigir", corrigir), ("decidir", decidir)):
        for i in itens:
            print(f"[{marca}] {i}")
    total = len(list(relacoes(modelo)))
    print(f"{total} relação(ões) lida(s): {len(corrigir)} a corrigir, {len(decidir)} a decidir.")
    if a.consultas:
        existe = {(t["nome"], c["nome"]) for t in modelo["tabelas"] for c in t["colunas"]}
        blocos = [consulta(de, para) for _, de, para in relacoes(modelo) if de in existe and para in existe]
        blocos += [consulta_filtro(*f) for f in sorted(filtros & existe)]
        if blocos:
            pathlib.Path(a.consultas).write_text("\n---\n".join(blocos) + "\n", encoding="utf-8")
            print(f"{len(blocos)} consulta(s) em {a.consultas}: rode com consulta_motor.ps1; sem isso, nada foi contado. Depois, --ler na resposta.")
        else:
            print("Nenhuma relação nem filtro para consultar: nada foi gravado.")
    elif total:
        print("Chaves sem par não aparecem nos arquivos: gere as consultas com --consultas.")
    return 1 if corrigir else 0


if __name__ == "__main__":
    sys.exit(main())
