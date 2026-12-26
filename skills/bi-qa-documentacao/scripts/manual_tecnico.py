"""Corpo do manual técnico: o que é fato sai do modelo e do relatório, o resto vem do texto."""
import re

import tmdl_parser as tp
from manual_codigo import formatar
from manual_conferir import captura_de

SVG = "data:image/svg+xml"
APENDICE = "Apêndice: medidas que desenham"
LIMITE_CODIGO = 5000  # partição maior é tabela digitada no modelo


def _coluna_de(ref):
    tabela = tp._tabela_da_coluna(ref)
    coluna = re.sub(r"^('(?:[^']|'')*'|[^.]*)\.?", "", ref.strip())
    if len(coluna) > 1 and coluna[0] == coluna[-1] == "'":
        coluna = coluna[1:-1].replace("''", "'")
    return f"{tabela}[{coluna}]"


def montar_tecnico(doc, texto, modelo, paginas, blocos, capturas, codigo_svg=False):
    tabelas = modelo["tabelas"]

    def secao(titulo):
        doc.titulo(titulo, 1)
        blocos(doc, texto[titulo])

    def codigo(conteudo, lingua):
        if len(conteudo) > LIMITE_CODIGO:
            doc.paragrafo("Dados digitados no próprio modelo; o conteúdo fica no projeto.")
        else:
            doc.codigo(formatar(conteudo, lingua), lingua)

    secao("Visão geral")

    doc.titulo("Arquitetura", 1)
    doc.tabela([["Tabela", "Papel", "Armazenamento", "Colunas", "Medidas", "Oculta"]] + [
        [t["nome"], t["papel"], t["modo"] or "-", str(len(t["colunas"])), str(len(t["medidas"])),
         "sim" if t["oculta"] else "não"] for t in tabelas],
        [8, 4, 5, 4, 4, 3])
    if modelo["relacionamentos"]:
        doc.titulo("Relacionamentos", 2)
        doc.tabela([["De", "Para", "Cardinalidade", "Filtro", "Ativo"]] + [
            [_coluna_de(r.get("fromColumn", "")), _coluna_de(r.get("toColumn", "")),
             " para ".join("muitos" if r.get(lado + "Cardinality", padrao) == "many" else "um"
                           for lado, padrao in (("from", "many"), ("to", "one"))),
             "nos dois sentidos" if r["crossFilteringBehavior"] == "bothDirections" else "um sentido",
             "não" if r["isActive"] == "false" else "sim"] for r in modelo["relacionamentos"]], [4, 4, 3, 2, 1])

    secao("Fontes e Power Query")
    if modelo["expressoes"]:
        doc.titulo("Consultas e parâmetros", 2)
        for e in modelo["expressoes"]:
            doc.titulo(e["nome"], 3)
            if e["grupo"]:
                doc.paragrafo(f"Grupo: {e['grupo']}")
            codigo(e["codigo"], "m")
    doc.titulo("Tabelas carregadas", 2)
    for t in tabelas:
        for fonte in t["fontes"]:
            doc.titulo(t["nome"], 3)
            codigo(fonte, "dax" if t["calculada"] else "m")

    doc.titulo("Dicionário de dados", 1)
    for t in tabelas:
        if not t["colunas"]:
            continue
        doc.titulo(t["nome"], 2)
        if t["descricao"]:
            doc.paragrafo(t["descricao"])
        doc.tabela([["Coluna", "Tipo", "Descrição"]] + [
            [c["nome"] + (" (oculta)" if c["props"].get("isHidden") else ""),
             c["props"].get("dataType", "-"), c["descricao"] or ""] for c in t["colunas"]], [3, 2, 7])

    pastas, desenhos = {}, []
    for t in tabelas:
        for m in t["medidas"]:
            if SVG in (m["expressao"] or ""):
                desenhos.append(m)
            else:
                pastas.setdefault(m["props"].get("displayFolder") or "Sem pasta", []).append(m)

    dona = {m["nome"]: t["nome"] for t in tabelas for m in t["medidas"]}

    def medida(m, com_codigo=True):
        doc.titulo(m["nome"], 3)
        formato = m["props"].get("formatString") or ("dinâmico" if m["props"].get("formatStringDefinition") else "sem formato")
        doc.paragrafo(f"Tabela: {dona[m['nome']]} · Formato: {formato}")
        if m["descricao"]:
            doc.paragrafo(m["descricao"])
        if com_codigo and m["expressao"]:
            doc.codigo(formatar(m["expressao"], "dax"), "dax")

    doc.titulo("Medidas", 1)
    grupo_desenhos = "Desenhos (código no apêndice)" if codigo_svg else "Desenhos"
    todas = {**pastas, **({grupo_desenhos: desenhos} if desenhos else {})}
    if todas:
        doc.tabela([["Pasta", "Medidas"]] + [[p, ", ".join(m["nome"] for m in ms)] for p, ms in sorted(todas.items())], [1, 3])
    for pasta, medidas in sorted(todas.items()):
        doc.titulo(pasta, 2)
        if pasta not in pastas and not codigo_svg:
            doc.paragrafo("O código destas medidas é extenso e fica no projeto; para incluí-lo, "
                          "gere o manual com --codigo-svg.")
        for m in medidas:
            medida(m, com_codigo=pasta in pastas)

    doc.titulo("Páginas", 1)
    for p in paginas:
        doc.titulo(p["nome"], 2)
        doc.figura(captura_de(p["nome"], capturas), f"Tela da página {p['nome']}")
        rotulo = {"dica": "Dica", "detalhe": "Detalhe"}.get(p["tipo"], "Página comum")
        doc.paragrafo(f"{rotulo} · {p['tamanho']}" + (" · oculta" if p["oculta"] else ""))
        if p["elementos"]:
            doc.tabela([["Visual", "Posição e tamanho", "Campos", "Outras propriedades"]] + [
                [e["tipo"] + (f": {e['titulo']}" if e["titulo"] else ""), e["posicao"],
                 "; ".join(e["campos"]), "; ".join(e["extras"])] for e in p["elementos"]], [3, 2, 4, 3])
        if p.get("ocultos"):
            doc.paragrafo(f"Fora da lista: {p['ocultos']} imagens e botões ocultos, que só um favorito mostra (como os do passeio guiado).")

    secao("Operação e atualização")
    secao("Pendências e histórico")
    if desenhos and codigo_svg:
        doc.titulo(APENDICE, 1)
        for m in desenhos:
            medida(m)
