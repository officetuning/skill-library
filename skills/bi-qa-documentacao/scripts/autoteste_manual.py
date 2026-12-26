#!/usr/bin/env python3
"""Autoteste do gerador de manuais, com projeto mínimo inventado (só biblioteca padrão).

Uso:
    python autoteste_manual.py
"""
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from autoteste_qa import caso, conferir, escrever  # noqa: E402
import autoteste_qa as base  # noqa: E402

P = [{"nome": "Visão Geral", "tipo": "pagina"}, {"nome": "Detalhe", "tipo": "detalhe"}]


def testar_texto(T):
    import manual_texto as mt

    titulos = [s["titulo"] for s in mt.secoes("usuario", P)]
    conferir("texto: usuário tem uma seção por página",
             "Página: Visão Geral" in titulos and "Página: Detalhe" in titulos, str(titulos))
    conferir("texto: seções fixas do usuário",
             {"Para que serve", "De onde vêm os dados", "Navegar e filtrar", "Glossário"} <= set(titulos), str(titulos))
    conferir("texto: técnico não tem seção por página",
             not any(s["titulo"].startswith("Página:") for s in mt.secoes("tecnico", P)))
    lido = mt.ler(mt.esqueleto("usuario", P))
    conferir("texto: esqueleto tem todas as seções e todas vazias",
             list(lido) == titulos and not any(lido.values()), str(lido))
    lido = mt.ler("﻿## A\r\n\r\n- x\r\n- y\r\n")
    conferir("texto: BOM e CRLF", lido == {"A": [("lista", ["x", "y"])]}, str(lido))
    lido = mt.ler("## A\nlinha um\nlinha dois\n\n### Sub\n| a | b |\n|---|---|\n| 1 | 2 |\n<!-- fora\n## não é seção -->\n")
    conferir("texto: parágrafo, subtítulo, tabela e comentário",
             lido == {"A": [("p", "linha um linha dois"), ("h3", "Sub"), ("tabela", [["a", "b"], ["1", "2"]])]}, str(lido))


def png(caminho, largura=40, altura=20):
    """PNG cinza mínimo e válido."""
    import struct
    import zlib

    def bloco(tipo, dado):
        return struct.pack(">I", len(dado)) + tipo + dado + struct.pack(">I", zlib.crc32(tipo + dado))

    linhas = b"".join(b"\x00" + b"\x88" * largura for _ in range(altura))
    pathlib.Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(caminho).write_bytes(b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", largura, altura, 8, 0, 0, 0, 0))
                                      + bloco(b"IDAT", zlib.compress(linhas)) + bloco(b"IEND", b""))


def cheio(tipo="usuario", paginas=P):
    """Texto com todas as seções preenchidas."""
    import manual_texto as mt
    return "".join(f"## {s['titulo']}\nTexto do cliente.\n\n" for s in mt.secoes(tipo, paginas))


def testar_conferir(T):
    import manual_conferir as mc
    import manual_texto as mt

    telas = T / "telas"
    png(telas / "01-Visão Geral.png")
    png(telas / "02-Detalhe.png")

    def problemas(texto, pasta=telas, paginas=P):
        return mc.conferir_manual("usuario", mt.ler(texto), paginas, pasta, ["Vendas", "Cliente"])

    conferir("conferir: completo passa", problemas(cheio()) == [], str(problemas(cheio())))
    for nome, texto, trecho in (
        ("seção vazia reprova", cheio().replace("## Glossário\nTexto do cliente.", "## Glossário"), "Glossário"),
        ("página sem texto reprova", cheio().replace("## Página: Detalhe\nTexto do cliente.", ""), "Página: Detalhe"),
        ("seção desconhecida reprova", cheio() + "## Inventada\nx\n", "Inventada"),
        ("DAX no manual do usuário reprova", cheio() + "A fórmula DAX soma.\n", "DAX"),
        ("tabela do modelo entre aspas reprova", cheio() + "Ver 'Vendas'[Valor].\n", "Vendas"),
    ):
        r = problemas(texto)
        conferir("conferir: " + nome, any(trecho in m for m in r), str(r))
    r = problemas(cheio() + "O cliente compra; a medida de segurança também.\n")
    conferir("conferir: nome de tabela como palavra comum passa", not any("Cliente" in m for m in r), str(r))
    r = problemas(cheio(), T / "vazia")
    conferir("conferir: página sem imagem reprova", any("sem imagem" in m for m in r), str(r))
    png(T / "especial" / "03-Vendas_ Real_Meta_.png")
    conferir("conferir: nome com : / ? acha a imagem",
             mc.captura_de("Vendas: Real/Meta?", T / "especial") is not None)
    r = mc.conferir_manual("tecnico", mt.ler(cheio("tecnico") + "DAX\n"), P, None, [])
    conferir("conferir: técnico cobra imagem, não cobra termo",
             len(r) == 2 and all("sem imagem" in m for m in r), str(r))


def testar_docx(T):
    import re
    import xml.dom.minidom
    import zipfile
    import docx_simples as ds

    png(T / "f.png")
    d = ds.Documento("Relatório & <Teste>", "1FA8A0", "uso interno")
    d.capa("Manual do usuário")
    d.sumario()
    d.titulo("Capítulo", 1)
    d.paragrafo('a < b & "c" e **forte**\x0b')
    d.lista(["um", "dois"])
    d.tabela([["Pergunta", "Onde olhar"], ["x", "y"]])
    d.figura(T / "f.png", 'Tela "inicial" <1>')
    d.codigo("let\n  a = 1\nin a")
    saida = T / "d.docx"
    d.salvar(saida)
    with zipfile.ZipFile(saida) as z:
        partes = {n: z.read(n) for n in z.namelist()}
    ruins = []
    for nome, dado in partes.items():
        if nome.endswith((".xml", ".rels")):
            try:
                xml.dom.minidom.parseString(dado)
            except Exception as e:
                ruins.append(f"{nome}: {e}")
    conferir("docx: todo XML é válido", not ruins, str(ruins))
    corpo = partes["word/document.xml"].decode("utf-8")
    rels = partes["word/_rels/document.xml.rels"].decode("utf-8")
    conferir("docx: texto escapado e negrito", "a &lt; b &amp; " in corpo and "<w:b/>" in corpo and "**" not in corpo)
    conferir("docx: sumário até o nível 2", 'TOC \\o "1-2"' in corpo)
    alvo = re.search(r'r:embed="(\w+)"', corpo)
    conferir("docx: figura com descrição e relação", "descr=\"Tela &quot;inicial&quot; &lt;1&gt;\"" in corpo
             and bool(alvo) and f'Id="{alvo[1]}"' in rels and any(n.startswith("word/media/") for n in partes))
    conferir("docx: estilos de título nativos", b'w:styleId="Heading2"' in partes["word/styles.xml"]
             and 'w:val="Heading1"' in corpo)
    conferir("docx: rodapé", b"uso interno" in partes["word/footer1.xml"])


def projeto(T, ligado=False):
    """PBIP mínimo com uma página, uma de detalhe e um segmentador."""
    import json
    base_ = T / ("ligado" if ligado else "proj")
    escrever(base_ / "P.pbip", json.dumps({"artifacts": [{"report": {"path": "P.Report"}}]}))
    ref = {"byConnection": {}} if ligado else {"byPath": {"path": "../P.SemanticModel"}}
    escrever(base_ / "P.Report/definition.pbir", json.dumps({"datasetReference": ref}))
    escrever(base_ / "P.SemanticModel/definition/tables/Vendas.tmdl",
             "table Vendas\n\n\tcolumn Ano\n\t\tsourceColumn: Ano\n")
    pages = base_ / "P.Report/definition/pages"
    escrever(pages / "pages.json", json.dumps({"pageOrder": ["a", "b"]}))
    escrever(pages / "a/page.json", json.dumps({"displayName": "Visão Geral"}))
    escrever(pages / "b/page.json", json.dumps({"displayName": "Detalhe", "pageBinding": {"type": "Drillthrough"}}))

    def v(tipo, coluna, titulo=None):
        corpo = {"visualType": tipo, "query": {"queryState": {"Values": {"projections": [
            {"field": {"Column": {"Expression": {"SourceRef": {"Entity": "Vendas"}}, "Property": coluna}}}]}}}}
        if titulo:
            corpo["visualContainerObjects"] = {"title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{titulo}'"}}}}}]}
        return json.dumps({"name": coluna, "position": {"x": 376, "y": 384, "width": 496, "height": 320}, "visual": corpo})

    escrever(pages / "a/visuals/s/visual.json", v("slicer", "Ano"))
    escrever(pages / "a/visuals/g/visual.json", v("barChart", "Valor", "Faturado por mês"))
    return base_ / "P.pbip"


def testar_gerar(T):
    import zipfile
    import gerar_manual as gm

    pbip = projeto(T)
    paginas = gm.ler_paginas(pbip.parent / "P.Report")
    conferir("gerar: tipos, filtros e quadros", [p["tipo"] for p in paginas] == ["pagina", "detalhe"]
             and paginas[0]["filtros"] == ["Ano"] and paginas[0]["quadros"] == ["Faturado por mês"], str(paginas))
    texto, telas, saida = T / "manual-usuario.md", T / "telas-g", T / "manual.docx"
    png(telas / "01-Visão Geral.png")
    png(telas / "02-Detalhe.png")
    png(telas / "09-Página Antiga.png")
    args = ["usuario", pbip, "--texto", texto, "--capturas", telas, "--saida", saida]
    caso("gerar: esqueleto lista os quadros", "gerar_manual.py", args + ["--esqueleto"], 0, ["manual-usuario.md"])
    conferir("gerar: esqueleto cita o quadro da página", "Faturado por mês" in texto.read_text(encoding="utf-8"))
    caso("gerar: esqueleto não sobrescreve", "gerar_manual.py", args + ["--esqueleto"], 2, ["já existe"])
    caso("gerar: seção vazia reprova", "gerar_manual.py", args, 1, ["seção vazia"])
    conferir("gerar: reprovado não grava", not saida.exists())
    escrever(texto, cheio(paginas=paginas))
    caso("gerar: texto antigo sem o capítulo de uso reprova", "gerar_manual.py", args, 1, ["Como usar: Ver mais sobre um item", "Consulta rápida"])
    preenchido = cheio(paginas=paginas) + "## Como usar: Ver mais sobre um item\nTexto.\n### Experimente\nx\n\n## Como usar: Botões de cada quadro\n[icone:funil] [icone:foco] [icone:pontos]\n### Experimente\nx\n\n## Consulta rápida\nTexto.\n"
    escrever(texto, preenchido)
    caso("gerar: completo", "gerar_manual.py", args, 0, ["Página Antiga"])
    caso("gerar: de novo", "gerar_manual.py", args, 0)
    conferir("gerar: texto não muda", texto.read_text(encoding="utf-8") == preenchido)
    with zipfile.ZipFile(saida) as z:
        corpo = z.read("word/document.xml").decode("utf-8")
        figuras = [n for n in z.namelist() if n.startswith("word/media/")]
    conferir("gerar: só imagens de páginas que existem (duas telas, a figura dos botões e os três ícones)", len(figuras) == 6, str(figuras))
    conferir("gerar: tabela de filtros", "Filtro" in corpo and "Ano" in corpo)
    preso = T / "preso.docx"
    preso.mkdir()  # destino que não se deixa gravar, como um .docx aberto no Word
    caso("gerar: destino preso", "gerar_manual.py", args[:-1] + [preso], 2, ["feche no Word"])
    ligado = projeto(T, ligado=True)
    caso("gerar: modelo publicado", "gerar_manual.py", ["usuario", ligado] + args[2:], 2, ["byConnection"])


def testar_navegar(T):
    """2.51.0: capítulo "Como usar o relatório", só com o que o relatório tem."""
    import json
    import re
    import zipfile
    import gerar_manual as gm
    import manual_navegar as mn
    import manual_texto as mt

    lit = lambda v: {"expr": {"Literal": {"Value": v}}}
    pbip = projeto(T / "nav")
    rel = pbip.parent / "P.Report"
    pages = rel / "definition/pages"
    escrever(pages / "pages.json", json.dumps({"pageOrder": ["a", "b", "c"]}))
    escrever(pages / "a/page.json", json.dumps({"displayName": "Visão Geral", "width": 1920, "height": 1080,
             "visualInteractions": [{"source": "s", "target": "m", "type": "NoFilter"}]}))
    escrever(pages / "c/page.json", json.dumps({"displayName": "Dica do Canal", "type": "Tooltip"}))
    campo = lambda c: {"field": {"Column": {"Expression": {"SourceRef": {"Entity": "Vendas"}}, "Property": c}}}

    def v(nome, tipo, x, y, w, h, papeis=None, conteiner=None, objetos=None):
        escrever(pages / f"a/visuals/{nome}/visual.json", json.dumps({"name": nome, "position": {"x": x, "y": y, "width": w, "height": h}, "visual": {
            "visualType": tipo, "query": {"queryState": {p: {"projections": [campo(c) for c in cs]} for p, cs in (papeis or {}).items()}},
            "visualContainerObjects": conteiner or {}, "objects": objetos or {}}}))
    v("n", "pageNavigator", 480, 16, 1152, 96)
    v("s", "slicer", 40, 200, 296, 80, {"Values": ["Ano"]})
    v("l", "actionButton", 200, 152, 136, 32, None, {"visualLink": [{"properties": {"type": lit("'ClearAllSlicers'")}}]})
    v("g", "barChart", 376, 136, 480, 320, {"Category": ["Canal"], "Y": ["Faturado", "Pedidos"]}, {"visualTooltip": [{"properties": {"section": lit("'c'")}}]})
    v("m", "pivotTable", 880, 136, 480, 320, {"Rows": ["Ano", "Mês"], "Values": ["Faturado"]})
    v("z", "azureMap", 1376, 136, 504, 416, {"Category": ["UF"], "Size": ["Faturado"]}, None, {"mapControls": [{"properties": {"showStylePicker": lit("false")}}]})
    paginas = gm.ler_paginas(rel)
    assuntos = mn.assuntos_do_relatorio(rel, paginas, gm.titulo_ou_campos)
    por = {a["id"]: a for a in assuntos}
    conferir("navegar: um assunto por recurso do relatório", [a["id"] for a in assuntos] == ["cruzado", "mais", "acoes", "drill", "mapa", "interacao", "consulta"], str(list(por)))
    conferir("navegar: nome igual ao título automático da tela", por["cruzado"]["visual"] == "Faturado e Pedidos por Canal", por["cruzado"]["visual"])
    conferir("navegar: botão desligado no mapa fica de fora", "estilo" not in [i for i, _ in por["mapa"]["icones"]] and "zoom" in [i for i, _ in por["mapa"]["icones"]])
    conferir("navegar: a figura do filtro cruzado marca o gráfico e quem responde", len(por["cruzado"]["pontos"]) == 2, str(por["cruzado"]["pontos"]))
    conferir("navegar (2.55.0): sem cena, o clique destaca nos gráficos e não fala de painel ilustrado", "esmaecido" in por["cruzado"]["texto"] and "ilustrado" not in por["cruzado"]["texto"], por["cruzado"]["texto"])
    v("cn", "image", 376, 480, 480, 320, None, None, {"image": [{"properties": {"sourceUrl": {"expr": {"Measure": {"Property": "Imagem"}}}}}]})
    com_cena = {a["id"]: a for a in mn.assuntos_do_relatorio(rel, paginas, gm.titulo_ou_campos)}["cruzado"]["texto"]
    conferir("navegar (2.55.0): com cena, explica que clicar nela não filtra", "painéis ilustrados mostram só ele" in com_cena and "Cliquei em um painel ilustrado e nada aconteceu?" in com_cena, com_cena)
    shutil.rmtree(pages / "a/visuals/cn")
    simples = mn.assuntos_do_relatorio(projeto(T / "nav2").parent / "P.Report", gm.ler_paginas(projeto(T / "nav2").parent / "P.Report"), gm.titulo_ou_campos)
    conferir("navegar: relatório simples não ensina drill nem mapa", [a["id"] for a in simples] == ["mais", "acoes", "consulta"], str([a["id"] for a in simples]))

    conferir("navegar: o texto diz onde o gesto vale e trata a figura como exemplo", "**Vale em todas as páginas.** A figura mostra um exemplo" in por["acoes"]["texto"], por["acoes"]["texto"][:200])
    esq = mt.esqueleto("usuario", paginas, assuntos)
    falta = mn.conferir_assuntos(mt.ler(esq), assuntos)
    conferir("navegar: Experimente vazio reprova em cada assunto", len(falta) == 6 and all("Experimente" in f for f in falta), str(falta))
    pronto = esq.replace("### Experimente\n", "### Experimente\nQual canal vendeu mais? O Balcão.\n")
    pronto = re.sub(r"(## [^\n]+\n<!--[^\n]*-->\n)\n(?=## |\Z)", r"\1Texto do cliente.\n\n", pronto)
    conferir("navegar: texto completo passa", mn.conferir_assuntos(mt.ler(pronto), assuntos) == [], str(mn.conferir_assuntos(mt.ler(pronto), assuntos)))
    sem = mn.conferir_assuntos(mt.ler(re.sub(r"\| \[icone:garfo\][^\n]*\n", "", pronto, count=1)), assuntos)
    conferir("navegar: botão do relatório sem explicação reprova", any("sem explicação" in p and "garfo" in p for p in sem), str(sem))
    demais = mn.conferir_assuntos(mt.ler(pronto.replace("| [icone:zoom] |", "| [icone:estilo] |\n| [icone:zoom] |", 1)), assuntos)
    conferir("navegar: botão que o relatório não mostra reprova", any("não mostra" in p and "estilo" in p for p in demais), str(demais))
    conferir("navegar: ícone desconhecido reprova", any("foguete" in p for p in mn.conferir_assuntos(mt.ler(pronto.replace("[icone:zoom]", "[icone:foguete]")), assuntos)))

    from PIL import Image, ImageDraw
    limpa = Image.new("RGB", (400, 300), "#FFFFFF")
    ImageDraw.Draw(limpa).rectangle([40, 60, 120, 200], fill="#001942")
    ImageDraw.Draw(limpa).line([200, 20, 200, 280], fill="#001942")
    com_grade = limpa.copy()
    for x in range(0, 400, 5):
        com_grade.putpixel((x, 250 if x != 200 else 251), (0, 0, 0))
    com_grade.putpixel((300, 100), (0, 0, 0))
    limpa.putpixel((300, 100), (0, 0, 0))
    feita = mn.sem_grade(com_grade)
    conferir("navegar: grade de edição some, linha fina e ponto solto ficam", feita.getpixel((300, 250)) == (255, 255, 255)
             and all(feita.getpixel(p) == limpa.getpixel(p) for p in ((200, 100), (40, 60), (300, 100), (80, 150))))

    telas, texto, saida = T / "telas-n", T / "nav.md", T / "nav.docx"
    for nome in ("01-Visão Geral", "02-Detalhe", "03-Dica do Canal"):
        png(telas / f"{nome}.png", 960, 540)
    escrever(texto, pronto)
    caso("navegar: gera o manual", "gerar_manual.py", ["usuario", pbip, "--texto", texto, "--capturas", telas, "--saida", saida], 0)
    if saida.exists():
        with zipfile.ZipFile(saida) as z:
            corpo = z.read("word/document.xml").decode("utf-8")
        import xml.dom.minidom
        xml.dom.minidom.parseString(corpo.encode("utf-8"))
        conferir("navegar: ícones viram imagem com texto alternativo", "[icone:" not in corpo and 'descr="Garfo"' in corpo)
        conferir("navegar: capítulo, caixa de exemplo e consulta rápida", all(t in corpo for t in ("Como usar o relatório", "Experimente", "Se algo parecer errado", "Consulta rápida")))
        conferir("navegar: figura descrita", "com os pontos do passo a passo" in corpo and "Limpar filtros numerados" in corpo)


def testar_power_query(T):
    import tmdl_parser as tp

    d = T / "pq"
    escrever(d / "tables/Vendas.tmdl", "table Vendas\n\n\tcolumn Ano\n\t\tsourceColumn: Ano\n\n"
             "\tpartition Vendas = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n\t\t\t\t    a = 1\n\n\t\t\t\tin a\n\n"
             "\tannotation PBI_ResultType = Table\n")
    escrever(d / "tables/Calc.tmdl", "table Calc\n\n\tpartition Calc = calculated\n\t\tsource = ```\n\t\t\t\tROW ( \"a\", 1 )\n\t\t\t\t```\n")
    modelo = tp.parse_model(d)
    fontes = {t["nome"]: t["fontes"] for t in modelo["tabelas"]}
    conferir("pq: partição de várias linhas inteira", fontes["Vendas"] == ["let\n    a = 1\n\nin a"], repr(fontes["Vendas"]))
    conferir("pq: partição entre crases", fontes["Calc"] == ['ROW ( "a", 1 )'], repr(fontes["Calc"]))
    conferir("pq: sem expressions.tmdl é lista vazia", modelo["expressoes"] == [], str(modelo["expressoes"]))
    escrever(d / "expressions.tmdl", "expression Caminho = \"C:/dados\" meta [IsParameterQuery=true]\n\tlineageTag: 1\n\n"
             "expression 'Cns Base' =\n\t\tlet\n\t\t  x = 2\n\t\tin x\n\tqueryGroup: 'Funções'\n\n\tannotation a = b\n")
    ex = tp.parse_model(d)["expressoes"]
    conferir("pq: expressões com grupo", ex == [
        {"nome": "Caminho", "grupo": None, "codigo": '"C:/dados" meta [IsParameterQuery=true]'},
        {"nome": "Cns Base", "grupo": "Funções", "codigo": "let\n  x = 2\nin x"}], repr(ex))


def testar_tecnico(T):
    import json
    import re
    import zipfile

    pbip = projeto(T / "tec")
    base_ = pbip.parent
    escrever(base_ / "P.SemanticModel/definition/tables/Medidas.tmdl",
             "table Medidas\n\n\t/// Soma do valor.\n\tmeasure Faturado = SUM ( Vendas[Valor] )\n\t\tdisplayFolder: Vendas\n\n"
             "\t\tformatString: #,0.00\n\n\tmeasure Anel = \"data:image/svg+xml;utf8,<svg/>\"\n\t\tdisplayFolder: Arte\n")
    escrever(base_ / "P.SemanticModel/definition/roles/R.tmdl", "role R\n\ttablePermission Vendas = [Regiao] = \"SEGREDO_RLS\"\n")
    escrever(base_ / "P.SemanticModel/definition/relationships.tmdl",
             "relationship r1\n\tfromColumn: Vendas.Ano\n\ttoColumn: Medidas.Ano\n")
    pages = base_ / "P.Report/definition/pages"
    pagina = json.loads((pages / "a/page.json").read_text(encoding="utf-8"))
    pagina["filterConfig"] = {"filters": [{"filter": {"Values": ["SEGREDO_FILTRO"]}}]}
    escrever(pages / "a/page.json", json.dumps(pagina))
    for nome, tipo in (("n", "pageNavigator"), ("k", "actionButton"), ("l", "listSlicer")):
        escrever(pages / f"a/visuals/{nome}/visual.json", json.dumps({"visual": {"visualType": tipo, "visualContainerObjects": {
            "title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'NaoListar {tipo}'"}}}}}]}}}))
    grafico = pages / "a/visuals/g/visual.json"
    v = json.loads(grafico.read_text(encoding="utf-8"))
    v["position"] = {"x": 40.0, "y": 80.5, "width": 600, "height": 320}
    v["filterConfig"] = {"filters": [{"field": {"Column": {"Expression": {"SourceRef": {"Entity": "Vendas"}}, "Property": "Ano"}},
                                      "filter": {"Values": ["SEGREDO_VISUAL"]}}]}
    v["visual"]["visualContainerObjects"]["visualTooltip"] = [{"properties": {"section": {"expr": {"Literal": {"Value": "'b'"}}}}}]
    escrever(grafico, json.dumps(v))
    escrever(pages / "a/visuals/i/visual.json", json.dumps({"visual": {"visualType": "image", "objects": {"general": [{"properties": {
        "imageUrl": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "Medidas"}}, "Property": "Anel"}}}}}]}}}))
    for k in range(3):  # 2.56.0: peças ocultas do passeio
        escrever(pages / f"a/visuals/oc{k}/visual.json", json.dumps({"isHidden": True, "position": {"x": 7770 + k},
                 "visual": {"visualType": "actionButton" if k else "image"}}))
    escrever(base_ / "P.SemanticModel/definition/tables/Digitada.tmdl",
             "table Digitada\n\n\tcolumn A\n\t\tdataType: string\n\n\tpartition Digitada = m\n\t\tmode: import\n\t\tsource =\n"
             "\t\t\t\tlet\n\t\t\t\t    F = \"" + "x" * 6000 + "\"\n\t\t\t\tin\n\t\t\t\t    F\n")
    texto, saida, telas = T / "manual-tecnico.md", T / "tecnico.docx", T / "telas-t"
    png(telas / "01-Visão Geral.png")
    png(telas / "02-Detalhe.png")
    args = ["tecnico", pbip, "--texto", texto, "--saida", saida, "--capturas", telas]
    caso("técnico: esqueleto", "gerar_manual.py", args + ["--esqueleto"], 0)
    caso("técnico: seção vazia reprova", "gerar_manual.py", args, 1, ["Visão geral"])
    escrever(texto, cheio("tecnico"))
    caso("técnico: sem capturas reprova", "gerar_manual.py", args[:-2], 1, ["sem imagem"])
    caso("técnico: completo", "gerar_manual.py", args, 0)
    with zipfile.ZipFile(saida) as z:
        corpo = z.read("word/document.xml").decode("utf-8")
    titulos = [(int(n), t) for n, t in re.findall(
        r'<w:pStyle w:val="Heading(\d)"/>.*?<w:t xml:space="preserve">(.*?)</w:t>', corpo)]
    conferir("técnico: pasta no nível 2 e medida no nível 3",
             (2, "Vendas") in titulos and (3, "Faturado") in titulos, str(titulos))
    apendice = titulos.index((1, "Apêndice: medidas que desenham")) if (1, "Apêndice: medidas que desenham") in titulos else 10 ** 6
    conferir("técnico: desenho listado uma vez, sem código nem apêndice", "data:image/svg+xml" not in corpo
             and titulos.count((3, "Anel")) == 1 and apendice == 10 ** 6 and "--codigo-svg" in corpo
             and "código no apêndice" not in corpo, str(titulos))
    import manual_tecnico as mtec
    coluna = mtec._coluna_de("'Caixa d''Água'.'Data d''Entrega'")
    conferir("técnico: apóstrofo em relacionamento", coluna == "Caixa d'Água[Data d'Entrega]", coluna)
    caso("técnico: com o código do desenho", "gerar_manual.py", args + ["--codigo-svg"], 0)
    with zipfile.ZipFile(saida) as z:
        com_svg = z.read("word/document.xml").decode("utf-8")
    conferir("técnico: --codigo-svg inclui o código uma vez", com_svg.count("data:image/svg+xml") == 1)
    caso("técnico: cor inválida recusada", "gerar_manual.py", args + ["--cor", "azul"], 2, ["--cor"])
    import gerar_manual as gm
    titulo = {"visualContainerObjects": {"title": [{"properties": {"text": {"expr": {"Literal": {"Value": "'Caixa d''Água'"}}}}}]}}
    conferir("técnico: apóstrofo do título não duplica", gm.titulo_ou_campos(titulo) == "Caixa d'Água"
             and gm.literal(titulo["visualContainerObjects"], "title", "text") == "Caixa d'Água")
    conferir("técnico: código formatado e colorido", "w:color w:val=\"0070C0\"" in corpo and ">SUM<" in corpo)
    conferir("técnico: formato e tabela da medida", "Tabela: Medidas" in corpo and "Formato: #,0.00" in corpo)
    conferir("técnico: cardinalidade e tabela oculta", "muitos para um" in corpo and "Oculta" in corpo)
    conferir("técnico: visual pelo título", "Faturado por mês" in corpo)
    with zipfile.ZipFile(saida) as z:
        figuras = [n for n in z.namelist() if n.startswith("word/media/")]
    conferir("técnico: uma imagem por página", len(figuras) == 2, str(figuras))
    conferir("técnico: posição e tamanho", "x 40, y 80" in corpo and "600 × 320" in corpo)
    conferir("técnico: medida que desenha a imagem", "Imagem: Medidas[Anel]" in corpo)
    conferir("técnico: campo por papel", "Values: Vendas[Valor]" in corpo)
    conferir("técnico: filtro do visual só pelo campo e Dica pelo nome",
             "Filtro: Vendas[Ano]" in corpo and "Dica: Detalhe" in corpo)
    conferir("técnico: segmentação, botão e navegador também listados",
             all(f"NaoListar {t}" in corpo for t in ("pageNavigator", "actionButton", "listSlicer")))
    conferir("técnico (2.56.0): peças ocultas do passeio saem da lista e viram uma frase",
             "x 777" not in corpo and "Fora da lista: 3 imagens e botões ocultos" in corpo)
    conferir("técnico (2.56.0): tabela digitada não diz um número de linhas errado",
             "Dados digitados no próprio modelo; o conteúdo fica no projeto." in corpo and "x" * 100 not in corpo)
    conferir("técnico: RLS e filtro salvo não entram", "SEGREDO" not in corpo)


def testar_revisao(T):
    import manual_conferir as mc
    import manual_texto as mt

    telas = T / "velhas"
    for nome in ("01-Visão Geral.png", "02-Detalhe.png", "05-Visão Geral.png"):
        png(telas / nome)
    r = mc.conferir_manual("usuario", mt.ler(cheio()), P, telas, [])
    conferir("revisão: duas capturas da mesma página reprovam",
             any("01-Visão Geral.png" in m and "05-Visão Geral.png" in m for m in r), str(r))
    lido = mt.ler("## A\n1. abrir\n2) filtrar\n3. ler\ne conferir\n")
    conferir("revisão: lista numerada, um passo por parágrafo",
             lido == {"A": [("p", "1. abrir"), ("p", "2) filtrar"), ("p", "3. ler e conferir")]}, str(lido))


def testar_codigo(T):
    import manual_codigo as mc

    def f(nome, entrada, lingua, saida):
        r = mc.formatar(entrada, lingua)
        conferir("código: " + nome, r == saida, repr(r))

    f("DAX com dois argumentos quebra", 'CALCULATE([Vendas],Produto[Cor]="Azul")', "dax",
      'CALCULATE (\n    [Vendas],\n    Produto[Cor] = "Azul"\n)')
    f("DAX com um argumento fica na linha", "SUM(Vendas [Valor])", "dax", "SUM ( Vendas[Valor] )")
    f("DAX com função dentro quebra", "SUM(ABS([x]))", "dax", "SUM (\n    ABS ( [x] )\n)")
    f("VAR e RETURN", "VAR a=[x] RETURN IF(a>0,-1,a)", "dax",
      "VAR a = [x]\nRETURN\n    IF (\n        a > 0,\n        -1,\n        a\n    )")
    f("comentário fica e quebra a linha", "[a] -- nota\n+ 1", "dax", "[a] -- nota\n+ 1")
    f("M com let e in", 'let Origem=Excel.Workbook(File.Contents(pCaminho),null,true),Tipado=Table.TransformColumnTypes(Origem,{{"Data",type date},{"Valor",Currency.Type}}) in Tipado', "m",
      'let\n    Origem = Excel.Workbook ( File.Contents ( pCaminho ), null, true ),\n    Tipado =\n        Table.TransformColumnTypes (\n            Origem,\n            { { "Data", type date }, { "Valor", Currency.Type } }\n        )\nin\n    Tipado')
    f("M: campo com espaço e registro", 'each [Nome do Produto]&Csv.Document(x,[Delimiter=",",Columns=2])', "m",
      'each [Nome do Produto] & Csv.Document ( x, [ Delimiter = ",", Columns = 2 ] )')
    longo = 'VAR s="<g/>" RETURN "data:image/svg+xml;utf8,"&s&"' + "<rect/>" * 14 + '"'
    r = mc.formatar(longo, "dax")
    conferir("código: operador abre a linha nova", '\n    "data:image/svg+xml;utf8,"\n    & s\n    & "<rect/>' in r, repr(r[-90:]))
    for entrada, lingua in ((longo, "dax"), ('#"Passo 1" = Table.SelectRows(x, each [a] <> null and [b] >= 2) // fim\n', "m"),
                            ("EVALUATE FILTER('T x', [a] IN {1,2} && NOT ISBLANK([b])) /* c */", "dax"), ("((", "dax"), ('"aberto', "m")):
        conferir("código: só espaços mudam em " + entrada[:25],
                 [t for t, _ in mc.tokens(mc.formatar(entrada, lingua), lingua)] == [t for t, _ in mc.tokens(entrada, lingua)])
    def igual(nome, entrada, lingua, trecho):
        r = mc.formatar(entrada, lingua)
        conferir("código: " + nome, trecho in r, repr(r))

    igual("M hexadecimal inteiro", "Character.FromNumber(0x1F600)", "m", "( 0x1F600 )")
    igual("M número que começa com ponto", "x * .5", "m", "x * .5")
    igual("DAX número que começa com ponto", "[x] * .5", "dax", "[x] * .5")
    igual("DAX literal de data", 'DATEDIFF(dt"2020-01-01",[d],DAY)', "dax", 'dt"2020-01-01",')
    igual("M campo opcional seguido de ??", "each [x]? ?? 0", "m", "[x]? ?? 0")
    igual("M literal verbatim", 'a & #!"abc"', "m", '#!"abc"')
    r = mc.formatar("[x // ver ]\n = 1]", "m")
    conferir("código: comentário dentro de colchete não engole o resto", "// ver ]\n" in r, repr(r))
    igual("DAX AND é função", "AND([a] > 1, [b] < 2)", "dax", "AND (\n    [a] > 1,\n    [b] < 2\n)")
    igual("let depois de =>", "(x) => let a = x + 1, b = a * 2 in b", "m",
          "( x ) =>\n    let\n        a = x + 1,\n        b = a * 2\n    in\n        b")
    igual("let dentro de argumento", 'Table.AddColumn(Origem, "Nova", each let a = [x], b = a * 2 in b, type text)', "m",
          "    each\n        let\n            a = [x],\n            b = a * 2\n        in\n            b,\n    type text")
    igual("let dentro de let", "let a = 1, b = let c = 2, d = 3 in c + d in b", "m",
          "    b =\n        let\n            c = 2,\n            d = 3\n        in\n            c + d\nin\n    b")
    condicao = '[Departamento] <> null and [Colaborador] <> null'
    igual("DAX: in minúsculo não junta argumentos", "CALCULATE([V], T[c] in {1,2}, T[d] = 1)", "dax",
          "T[c] in { 1, 2 },\n    T[d] = 1")
    junta = '"(" & vDDD & ") " & vInicio & "**-**" & vFim'
    igual("quebra no operador de menor precedência", f"if {condicao} then {junta} else null", "m", "\n" + "then " + junta + "\n")

    igual("M comentário antes da vírgula", "let a = 1 // c\n, b = 2 in b", "m", "a = 1 // c\n    ,\n    b = 2")
    igual("DAX RETURN seguido de VAR", "VAR a = 1 RETURN VAR b = 2 RETURN b", "dax",
          "VAR a = 1\nRETURN\n    VAR b = 2\n    RETURN\n        b")
    igual("DAX dois menos não viram comentário", "IF(a,-1,- -2)", "dax", "- -2\n)")
    igual("DAX ponto e vírgula separa argumentos", "CALCULATE([V]; T[c] = 0,5)", "dax", "CALCULATE (\n    [V];\n    T[c] = 0,5\n)")
    igual("DAX NOT com função dentro quebra", "NOT(ISBLANK([a]))", "dax", "NOT (\n    ISBLANK ( [a] )\n)")
    passo = 'let #"Navegação 1" = Origem{[Item = "TabDimMotivoDesligamento", Kind = "Sheet"]}[Data], b = 1 in b'
    r = mc.formatar(passo, "m")
    conferir("código: o que vem depois do grupo conta na largura", max(map(len, r.split("\n"))) <= 90, repr(r))
    r = mc.formatar("let " + "a" * 40 + " = Table.Buffer(" + "b" * 26 + "), c = 1 in c", "m")
    conferir("código: a vírgula do passo conta na largura", max(map(len, r.split("\n"))) <= 90, repr(r))
    cor = dict(mc.colorir('VAR Order = 1 RETURN AND(Order, TRUE())', "dax"))
    conferir("código: AND( e TRUE( são funções", cor["AND"] == "funcao" and cor["TRUE"] == "funcao", str(cor))
    conferir("código: variável com nome de palavra reservada sem cor", cor["Order"] is None, str(cor))
    cor = dict(mc.colorir('#"minha fn"(1)', "m"))
    conferir("código: função de nome citado ganha cor", cor['#"minha fn"'] == "funcao", str(cor))

    import time
    inicio = time.time()
    mc.formatar(" ".join(["f(a,b)"] * 3000), "dax")
    gasto = time.time() - inicio
    conferir("código: muitos grupos lado a lado não travam", gasto < 4, f"{gasto:.1f} s")

    cores = mc.colorir('IF([a], "x", 1) // c', "dax")
    conferir("código: categorias de cor",
             {("IF", "funcao"), ('"x"', "texto"), ("1", "numero"), ("// c", "comentario")} <= set(cores)
             and "".join(t for t, _ in cores) == 'IF([a], "x", 1) // c', str(cores))


def main():
    T = pathlib.Path(tempfile.mkdtemp(prefix="manual-"))
    try:
        for nome, funcao in sorted((n, f) for n, f in globals().items() if n.startswith("testar_")):
            funcao(T)
    finally:
        shutil.rmtree(base.real(T), ignore_errors=True)
    if base.falhas:
        print(f"\n{len(base.falhas)} falha(s) em {base.total} casos")
        sys.exit(1)
    print(f"\nAutoteste aprovado: {base.total} casos")


if __name__ == "__main__":
    main()
