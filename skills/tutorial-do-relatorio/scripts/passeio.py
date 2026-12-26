#!/usr/bin/env python3
"""Passeio guiado numa página de relatório Power BI (PBIP/PBIR): propõe os passos e monta tudo.

Uso:
    python passeio.py propor <Projeto.pbip | Projeto.Report> --pagina "Visão Geral" [-o ficha.json]
    python passeio.py montar <Projeto.pbip | Projeto.Report> --ficha ficha.json [--fontes <pasta com Poppins>]
    python passeio.py ver <Projeto.pbip> --pagina "Visão Geral" --passo 1 --copia <pasta nova>

`propor` lê a página e sugere os passos (boas-vindas, filtros, menu, dica ao passar o mouse, filtro cruzado, interação editada, drill, botões de ação e botões do mapa) com a posição real
dos visuais; o texto de cada passo é para a pessoa revisar. `montar` desenha uma imagem 1920x1080 por passo
(fundo escurecido, alvo destacado, cartão e botões no estilo do Background Builder), grava as imagens, os botões
invisíveis de ação, o botão de entrada e os favoritos. É idempotente: rodar de novo refaz o mesmo conjunto.

`ver` copia o projeto para uma pasta nova com um passo à mostra (a captura não clica em favorito): rode
`capturar_relatorio.ps1` na cópia. Só biblioteca padrão e Pillow (`python -m pip install pillow`). Só canvas 1920x1080 (padrão do plugin). Não abre o Desktop e não envia nada a lugar nenhum.
"""
import argparse, hashlib, json, math, os, pathlib, shutil, sys, unicodedata

for _fluxo in (sys.stdout, sys.stderr):  # console cp1252 do Windows não pode quebrar com acento
    if hasattr(_fluxo, "reconfigure"):
        _fluxo.reconfigure(encoding="utf-8", errors="replace")

SCH_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.12.0/schema.json"
SCH_BOOKMARK = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/bookmark/2.3.0/schema.json"
SCH_BOOKMARKS = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/bookmarksMetadata/1.0.0/schema.json"
MAX_PASSOS = 12
LINHA = 48  # altura de cada linha da legenda, px

TEXTOS = {
    "pt-BR": dict(voltar="Voltar", proximo="Próximo", pular="Pular", comecar="Começar", concluir="Concluir", passo="Passo {i} de {n}",
                  guiado="Passeio guiado", entrada="Como usar",
                  boas_vindas=("Bem-vindo", "Você não precisa conhecer o Power BI. Veja, passo a passo, onde clicar e o que cada botão faz. Nenhum clique seu estraga o relatório."),
                  filtros=("Filtros", "Escolha aqui o período e os outros campos para ver só o que interessa. Os números da página mudam conforme a escolha. Limpar volta ao começo."),
                  menu=("Menu das páginas", "Cada página responde a uma pergunta. Clique no nome para abrir. A página em que você está fica marcada."),
                  dica=("Pare o mouse para ver um resumo", "Pare o mouse sobre um item do gráfico, sem clicar: um quadro mostra os números dele. Funciona em quase todos os gráficos."),
                  interacao=("Quadros que não mudam com o filtro", "Alguns quadros ignoram um filtro de propósito, para permitir a comparação. Pare o mouse no ícone de ajuda, no alto do quadro, para ver qual."),
                  drill=("Abrir e fechar níveis", "Alguns quadros têm níveis, como ano e mês. Estes botões aparecem no alto, com o mouse sobre o quadro. Apagado, não há mais nível para abrir."),
                  leg_drill=dict(mais_menos="Ao lado da linha: abre (+) ou fecha (−) só ela", sobe="Volta um nível", desce="Liga o detalhar: depois, clique em um item para abrir só ele",
                                 desce_tudo="Passa todos os itens para o próximo nível", garfo="Mostra o próximo nível junto com o atual",
                                 seletor="Linha ou Coluna: escolhe onde os botões agem"),
                  acoes=("Botões de cada quadro", "Passe o mouse sobre qualquer quadro, em qualquer página: estes botões aparecem no canto dele."),
                  leg_acoes=dict(funil="Pare o mouse aqui para ver os filtros que agem no quadro", foco="Amplia o quadro. Para sair, Voltar ao relatório, no alto",
                                 pontos="Mais opções, como ordenar e exportar, se permitido"),
                  cruzado=("Clique em um item para filtrar", "O item clicado se destaca e o resto fica esmaecido, também nos outros gráficos. Cartões, tabelas e matrizes mostram só ele."),
                  cruzado_cena="O item clicado se destaca e o resto fica esmaecido, também nos outros gráficos. Cartões, tabelas, matrizes e painéis ilustrados mostram só ele. Clicar em um painel ilustrado não muda nada: ele só responde.",
                  leg_cruzado=dict(clique="Clique em um item para destacá-lo na página", ctrl="Segure Ctrl e clique para escolher mais de um",
                                   desfazer="Clique de novo no mesmo item: todos voltam"),
                  detalhe=("Abra a página de um item só", "Alguns itens têm uma página própria, com tudo sobre eles."),
                  leg_detalhe=dict(direito="Clique no item com o botão direito do mouse", menu="Escolha Drillthrough (ou Detalhamento) e a página",
                                   volta="Na página que abrir, o botão Voltar traz você de volta"),
                  arvore=("Abra a árvore ramo a ramo", "Leia da esquerda para a direita: cada coluna divide o valor da anterior."),
                  leg_arvore=dict(clique="Clique em um item para abrir o ramo dele", fecha="O × no alto da coluna fecha aquele nível",
                                  mais="O +, ao lado de um item, abre mais um nível", setas="As setas mostram os itens que não couberam"),
                  mapa=("Botões do mapa", "Cada círculo é um lugar. Arraste para mover o mapa e use a roda do mouse para aproximar."),
                  leg_mapa=dict(estilo="Muda a aparência do mapa: ruas, satélite e outras", zoom="O mais aproxima; o menos afasta", inclinar="Inclina o mapa", bussola="Gira o mapa",
                                selecao="Seleciona os itens de uma área que você desenhar"),
                  veja="Veja em {paginas}.", e=" e ",
                  selos=dict(geral="Vale em todas as páginas", **dict.fromkeys(("dica", "cruzado", "detalhe"), "Vale em quase todas as páginas"), fora="Vale nas outras páginas", drill="Vale em todo quadro com níveis", mapa="Vale em todos os mapas", arvore="Nesta página", interacao="Nesta página"),
                  icones=dict(clique="Clique em uma coluna do gráfico", ctrl="Tecla Ctrl", desfazer="Clique com todas as colunas de volta", direito="Botão direito do mouse", menu="Menu", volta="Seta para a esquerda",
                              fecha="Xis", mais="Mais", setas="Setas para cima e para baixo", estilo="Mapa dobrado", zoom="Mais e menos do mapa",
                              inclinar="Trapézio", bussola="Bússola", selecao="Ponteiro", mais_menos="Mais e menos", sobe="Seta para cima", desce="Seta para baixo", desce_tudo="Seta dupla para baixo", garfo="Garfo",
                              seletor="Seletor", funil="Funil", foco="Quadro com seta", pontos="Três pontos", ajuda="Interrogação"),
                  alt_entrada="abre um passeio guiado por esta página", tip_entrada="Abrir o passeio guiado por esta página",
                  tip_prox="Próximo passo", tip_prev="Passo anterior", tip_pular="Pular o passeio", tip_comecar="Começar o passeio", tip_concluir="Concluir o passeio"),
    "en-US": dict(voltar="Back", proximo="Next", pular="Skip", comecar="Start", concluir="Done", passo="Step {i} of {n}",
                  guiado="Guided tour", entrada="How to use",
                  boas_vindas=("Welcome", "You don't need to know Power BI. See, step by step, where to click and what each button does. No click of yours can break the report."),
                  filtros=("Filters", "Pick the period and the other fields to see only what matters. The numbers on the page follow your choice. Clear returns to the start."),
                  menu=("Page menu", "Each page answers one question. Click a name to open it. The page you are on is highlighted."),
                  dica=("Hover to see a summary", "Rest the mouse on an item, without clicking: a box shows its numbers. It works on almost every chart."),
                  interacao=("Visuals that ignore a filter", "Some visuals deliberately ignore a filter so you can compare. Hover the help icon at the top of the visual to see which one."),
                  drill=("Open and close levels", "Some visuals have levels, such as year and month. These buttons appear at the top while you hover the visual. When dimmed, there is no further level."),
                  leg_drill=dict(mais_menos="Next to a row: opens (+) or closes (−) only it", sobe="Goes back one level", desce="Turns on drill mode: then click an item to open only it",
                                 desce_tudo="Moves every item to the next level", garfo="Shows the next level along with the current one",
                                 seletor="Rows or Columns: picks where the buttons act"),
                  acoes=("Buttons on every visual", "Hover any visual, on any page: these buttons appear at its corner."),
                  leg_acoes=dict(funil="Hover here to see the filters acting on the visual", foco="Enlarges the visual. To leave, Back to report, at the top",
                                 pontos="More options, such as sort and export, if allowed"),
                  cruzado=("Click an item to filter", "The item you click stands out and the rest fades, in the other charts too. Cards, tables and matrices show only that item."),
                  cruzado_cena="The item you click stands out and the rest fades, in the other charts too. Cards, tables, matrices and illustrated panels show only that item. Clicking an illustrated panel changes nothing: it only responds.",
                  leg_cruzado=dict(clique="Click an item to highlight it on the page", ctrl="Hold Ctrl and click to pick more than one",
                                   desfazer="Click the same item again: everything comes back"),
                  detalhe=("Open the page of a single item", "Some items have their own page, with everything about them."),
                  leg_detalhe=dict(direito="Click the item with the right mouse button", menu="Choose Drill through and the page",
                                   volta="On the page that opens, the Back button brings you back"),
                  arvore=("Open the tree branch by branch", "Read from left to right: each column splits the value of the previous one."),
                  leg_arvore=dict(clique="Click an item to open its branch", fecha="The × at the top of a column closes that level",
                                  mais="The +, next to an item, opens one more level", setas="The arrows show the items that did not fit"),
                  mapa=("Map buttons", "Each circle is a place. Drag to move the map and use the mouse wheel to zoom."),
                  leg_mapa=dict(estilo="Changes how the map looks: road, satellite and others", zoom="Plus zooms in; minus zooms out", inclinar="Tilts the map", bussola="Rotates the map",
                                selecao="Selects the items inside an area you draw"),
                  veja="See it in {paginas}.", e=" and ",
                  selos=dict(geral="Works on every page", **dict.fromkeys(("dica", "cruzado", "detalhe"), "Works on almost every page"), fora="Works on the other pages", drill="Works on every visual with levels", mapa="Works on every map", arvore="On this page", interacao="On this page"),
                  icones=dict(clique="Click on a chart column", ctrl="Ctrl key", desfazer="Click with all columns back", direito="Right mouse button", menu="Menu", volta="Left arrow",
                              fecha="Cross", mais="Plus", setas="Up and down arrows", estilo="Folded map", zoom="Map plus and minus",
                              inclinar="Trapezoid", bussola="Compass", selecao="Pointer", mais_menos="Plus and minus", sobe="Up arrow", desce="Down arrow", desce_tudo="Double down arrow", garfo="Fork",
                              seletor="Selector", funil="Funnel", foco="Frame with arrow", pontos="Three dots", ajuda="Question mark"),
                  alt_entrada="opens a guided tour of this page", tip_entrada="Open the guided tour of this page",
                  tip_prox="Next step", tip_prev="Previous step", tip_pular="Skip the tour", tip_comecar="Start the tour", tip_concluir="Finish the tour"),
}
TEXTOS["es-ES"] = dict(TEXTOS["en-US"], voltar="Atrás", proximo="Siguiente", pular="Omitir", comecar="Empezar", concluir="Terminar",
                       passo="Paso {i} de {n}", guiado="Recorrido guiado", entrada="Cómo usar",
                       cruzado=("Haga clic en un elemento para filtrar", "El elemento elegido se destaca y el resto se atenúa, también en los otros gráficos. Las tarjetas, tablas y matrices muestran solo ese elemento."),
                       cruzado_cena="El elemento elegido se destaca y el resto se atenúa, también en los otros gráficos. Tarjetas, tablas, matrices y paneles ilustrados muestran solo ese elemento. Hacer clic en un panel ilustrado no cambia nada: solo responde.",
                       leg_cruzado=dict(clique="Haga clic en un elemento para destacarlo en la página", ctrl="Mantenga Ctrl y haga clic para elegir varios",
                                        desfazer="Haga clic de nuevo en el mismo elemento: todo vuelve"))


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()


def achar_relatorio(caminho):
    p = pathlib.Path(caminho)
    if p.suffix.lower() == ".pbip":
        achados = sorted(p.parent.glob("*.Report"))
        if not achados:
            sys.exit("Não achei a pasta .Report ao lado do .pbip.")
        p = achados[0]
    if (p / "definition").is_dir():
        return p
    if p.name == "definition" and (p.parent / "definition").is_dir():
        return p.parent
    sys.exit(f"Aponte para o .pbip ou para a pasta <Projeto>.Report (sem 'definition' dentro em {p}).")


def ler(p):
    return json.loads(pathlib.Path(p).read_bytes().decode("utf-8-sig"))


def gravar(p, d):
    p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(d, ensure_ascii=False, indent=2) + "\n").replace("\n", "\r\n").encode("utf-8"))


def achar_pagina(rel, nome):
    pastas = [d for d in (rel / "definition" / "pages").iterdir() if (d / "page.json").is_file()]
    for d in pastas:
        pj = ler(d / "page.json")
        if nome in (d.name, pj.get("displayName")) or sem_acento(nome) == sem_acento(pj.get("displayName", "")):
            return d, pj
    sys.exit("Página não encontrada. Páginas: " + ", ".join(ler(d / "page.json").get("displayName", d.name) for d in pastas))


def visuais(pasta):
    saida = []
    for f in (pasta / "visuals").glob("*/visual.json"):
        d = ler(f); pos = d.get("position", {})
        saida.append((d, pos))
    return saida


def uniao(caixas, folga=0):
    x0 = min(c[0] for c in caixas); y0 = min(c[1] for c in caixas)
    x1 = max(c[0] + c[2] for c in caixas); y1 = max(c[1] + c[3] for c in caixas)
    return [int(x0 - folga), int(y0 - folga), int(x1 - x0 + 2 * folga), int(y1 - y0 + 2 * folga)]


def g8(v):
    return int(round(v / 8.0) * 8)


def caixa(pos):
    return [pos.get(k, 0) for k in ("x", "y", "width", "height")]


def lado_do_cartao(u, altura=332):
    """Lado em que o cartão (560 px de largura) cabe sem cobrir o alvo [x, y, largura, altura]."""
    x, y, w, h = u
    if y - 72 - altura >= 16: return "acima"
    if y + h + 72 + altura <= 1064: return "abaixo"
    if x + w + 40 + 560 <= 1904: return "direita"
    if x - 40 - 560 >= 16: return "esquerda"
    return "acima" if y > 1080 - y - h else "abaixo"


def legenda(textos, chaves):
    return [dict(icone=k, texto=textos[k]) for k in chaves]


def altura_com_legenda(leg):
    return 304 + LINHA * len(leg)  # cartão com três linhas de texto


ORDEM = ("boas_vindas", "filtros", "menu", "dica", "cruzado", "detalhe", "acoes", "drill", "arvore", "mapa", "interacao")


def _coluna(campo):
    c = campo.get("Column") or {}
    return (c["Expression"]["SourceRef"].get("Entity"), c.get("Property")) if c.get("Expression", {}).get("SourceRef") else None


def tem_cabecalho(d):
    cab = (d.get("visual", {}).get("visualContainerObjects", {}).get("visualHeader") or [{}])[0].get("properties", {}).get("show", {})
    return cab.get("expr", {}).get("Literal", {}).get("Value") != "false"


def quadros_com_niveis(vs):
    """[x, y, largura, altura, linha e coluna com níveis, é matriz] de cada quadro com mais de um campo no mesmo eixo."""
    niveis = []
    for d, p in vs:
        v = d.get("visual", {}); papeis = v.get("query", {}).get("queryState", {})
        if d.get("isHidden") or v.get("visualType") in ("slicer", "cardVisual", "tableEx", "textbox", "image", "pageNavigator", "actionButton") or not tem_cabecalho(d):
            continue  # sem cabeçalho não há botões para explicar
        varios = lambda r: len(papeis.get(r, {}).get("projections", [])) > 1
        if any(varios(r) for r in ("Category", "Axis", "Rows", "Columns")):
            niveis.append(caixa(p) + [varios("Rows") and varios("Columns"), v.get("visualType") == "pivotTable"])
    return sorted(niveis, key=lambda c: (c[1], c[0]))


def tem_cena(pares):
    """Cena: visual de imagem desenhado por uma medida. Responde aos filtros, mas não filtra nada quando é clicada."""
    return any(d.get("visual", {}).get("visualType") == "image" and not d.get("isHidden") and '"Measure"' in json.dumps(d["visual"].get("objects", {})) for d, _ in pares)


def licoes_das_outras(rel, pasta, idioma, faltam):
    """Gestos que a página não tem, mas o relatório tem: quem começa por ela também aprende (cartão no centro, sem alvo)."""
    T = TEXTOS.get(idioma, TEXTOS["pt-BR"]); raiz = rel / "definition" / "pages"
    ordem = ler(raiz / "pages.json").get("pageOrder", []) if (raiz / "pages.json").is_file() else []
    achados = {}
    for pj in sorted(raiz.glob("*/page.json"), key=lambda f: (ordem.index(f.parent.name) if f.parent.name in ordem else 99, f.parent.name)):
        d = ler(pj)
        if pj.parent == pasta or d.get("visibility") == "HiddenInViewMode" or d.get("type") == "Tooltip": continue
        for st in propor(rel, pj.parent.name, idioma, False, False)["passos"]:
            if st["tipo"] in faltam: achados.setdefault(st["tipo"], []).append((d.get("displayName", pj.parent.name), st))
    saida = []
    for lista in achados.values():
        st = max((s for _, s in lista), key=lambda s: len(s.get("legenda") or []))
        if st["tipo"] == "cruzado":  # a cena citada é a desta página, não a da outra
            st = dict(st, corpo=T["cruzado_cena"] if tem_cena(visuais(pasta)) else T["cruzado"][1])
        saida.append(dict(st, corpo=f"{st['corpo']} {T['veja'].format(paginas=T['e'].join(n for n, _ in lista[:2]))}", alvo=None, cartao="centro", selo=T["selos"]["fora"]))
    return saida


def propor(rel, pagina, idioma, so_padrao=True, completar=True):
    pasta, pj = achar_pagina(rel, pagina)
    if so_padrao and (pj.get("width"), pj.get("height")) != (1920, 1080):
        sys.exit("O passeio só trata página de 1920x1080 (padrão do plugin).")
    T = TEXTOS.get(idioma, TEXTOS["pt-BR"]); vs = visuais(pasta)
    visiveis = [(d, p) for d, p in vs if not d.get("isHidden")]
    passos = [dict(tipo="boas_vindas", titulo=T["boas_vindas"][0], corpo=T["boas_vindas"][1], alvo=None, cartao="centro")]
    seg = [caixa(p) for d, p in visiveis if d.get("visual", {}).get("visualType") == "slicer"]
    entrada = None
    if seg:
        u = uniao(seg)
        if u[0] <= 64 and u[0] + u[2] <= 360:
            passos.append(dict(tipo="filtros", titulo=T["filtros"][0], corpo=T["filtros"][1], alvo=[16, 128, 344, 936], cartao="direita"))
            entrada = dict(x=40, y=1016, nota="pé da barra lateral de filtros (padrão do Builder)")
        else:
            passos.append(dict(tipo="filtros", titulo=T["filtros"][0], corpo=T["filtros"][1], alvo=uniao(seg, 16), cartao="abaixo" if u[1] < 400 else "acima"))
    nav = [caixa(p) for d, p in visiveis if d.get("visual", {}).get("visualType") == "pageNavigator"]
    if nav:
        passos.append(dict(tipo="menu", titulo=T["menu"][0], corpo=T["menu"][1], alvo=uniao(nav), cartao="abaixo"))
    def tem_dica(d):
        p = (d.get("visual", {}).get("visualContainerObjects", {}).get("visualTooltip") or [{}])[0].get("properties", {})
        v = lambda k: p.get(k, {}).get("expr", {}).get("Literal", {}).get("Value", "")
        return v("show") != "false" and (v("show") == "true" or v("section").strip("'") not in ("", "___AUTO___"))
    faceis = ("bar", "column", "donut", "pie", "treemap", "funnel")  # onde o item é mais fácil de acertar com o mouse
    dicas = sorted((not any(k in d["visual"].get("visualType", "").lower() for k in faceis), p.get("y", 0), p.get("x", 0), caixa(p)) for d, p in visiveis if tem_dica(d))
    if dicas:
        u = uniao([dicas[0][3]], 8)
        passos.append(dict(tipo="dica", titulo=T["dica"][0], corpo=T["dica"][1], alvo=u, cartao=lado_do_cartao(u)))
    # filtro cruzado: página com dois ou mais visuais de dados que respondem uns aos outros
    dados = [(d["visual"]["visualType"], caixa(p), d.get("name")) for d, p in visiveis if d.get("visual", {}).get("visualType") and d["visual"]["visualType"] not in
             ("slicer", "advancedSlicerVisual", "cardVisual", "card", "multiRowCard", "textbox", "image", "shape", "pageNavigator", "bookmarkNavigator", "actionButton")]
    mudos = {(i.get("source"), i.get("target")) for i in (pj.get("visualInteractions") or []) if i.get("type") == "NoFilter"}
    fontes_cruz = [x for x in dados if any((x[2], y[2]) not in mudos for y in dados if y[2] != x[2])]
    if fontes_cruz:  # o clique é mais claro em barra, coluna ou rosca
        fontes_cruz.sort(key=lambda x: (not any(k in x[0].lower() for k in faceis), x[1][1], x[1][0]))
        u = uniao([fontes_cruz[0][1]], 8); leg = legenda(T["leg_cruzado"], ["clique", "ctrl", "desfazer"])
        passos.append(dict(tipo="cruzado", titulo=T["cruzado"][0], corpo=T["cruzado_cena"] if tem_cena(visiveis) else T["cruzado"][1], legenda=leg, alvo=u, cartao=lado_do_cartao(u, altura_com_legenda(leg))))
    # Detalhe: algum visual da página mostra o campo que abre uma página de detalhamento do relatório
    chaves_det = set()
    for outra in (rel / "definition" / "pages").glob("*/page.json"):
        vinculo = ler(outra).get("pageBinding") or {}
        if vinculo.get("type") == "Drillthrough": chaves_det |= {_coluna(par.get("fieldExpr", {})) for par in vinculo.get("parameters", [])}
    chaves_det.discard(None)
    abre = [caixa(p) for d, p in visiveis if d.get("name") in {x[2] for x in dados if x[0] != "decompositionTreeVisual"} and chaves_det & {_coluna(x.get("field", {})) for r in d["visual"].get("query", {}).get("queryState", {}).values() for x in r.get("projections", [])}]
    if abre:
        u = uniao([sorted(abre, key=lambda c: (c[1], c[0]))[0]], 8); leg = legenda(T["leg_detalhe"], ["direito", "menu", "volta"])
        passos.append(dict(tipo="detalhe", titulo=T["detalhe"][0], corpo=T["detalhe"][1], legenda=leg, alvo=u, cartao=lado_do_cartao(u, altura_com_legenda(leg))))
    # interação editada: visual que ignora (NoFilter) uma segmentação ou outro visual da página
    nomes = {d.get("name"): caixa(p) for d, p in visiveis}
    alvos = [nomes[i["target"]] for i in (pj.get("visualInteractions") or []) if i.get("type") == "NoFilter" and i.get("target") in nomes]
    if alvos:
        u = uniao(alvos, 8)
        passos.append(dict(tipo="interacao", titulo=T["interacao"][0], corpo=T["interacao"][1], alvo=u, cartao=lado_do_cartao(u)))
    # drill: matriz ou gráfico com mais de um nível no mesmo eixo (ou linha)
    niveis = quadros_com_niveis(vs)
    com_cabecalho = [caixa(p) for d, p in visiveis if d.get("name") in {x[2] for x in dados} and tem_cabecalho(d)]
    if niveis or com_cabecalho:
        u = uniao([niveis[0][:4] if niveis else sorted(com_cabecalho, key=lambda c: (c[1], c[0]))[0]], 8); leg = legenda(T["leg_acoes"], ["funil", "foco", "pontos"])
        passos.append(dict(tipo="acoes", titulo=T["acoes"][0], corpo=T["acoes"][1], legenda=leg, alvo=u, cartao=lado_do_cartao(u, altura_com_legenda(leg))))
    if niveis:
        u = uniao([niveis[0][:4]], 8)
        chaves = (["mais_menos"] if niveis[0][5] else []) + ["sobe", "desce", "desce_tudo", "garfo"] + (["seletor"] if niveis[0][4] else [])
        leg = legenda(T["leg_drill"], chaves)
        passos.append(dict(tipo="drill", titulo=T["drill"][0], corpo=T["drill"][1], legenda=leg, alvo=u, cartao=lado_do_cartao(u, altura_com_legenda(leg))))
    arvores = [caixa(p) for d, p in visiveis if d.get("visual", {}).get("visualType") == "decompositionTreeVisual"]
    if arvores:
        u = uniao(arvores[:1], 8); leg = legenda(T["leg_arvore"], ["clique", "fecha", "mais", "setas"])
        passos.append(dict(tipo="arvore", titulo=T["arvore"][0], corpo=T["arvore"][1], legenda=leg, alvo=u, cartao=lado_do_cartao(u, altura_com_legenda(leg))))
    # mapa do Azure: os botões que o autor não desligou
    for d, p in sorted(visiveis, key=lambda x: (x[1].get("y", 0), x[1].get("x", 0))):
        if d.get("visual", {}).get("visualType") != "azureMap": continue
        ctl = {}
        for o in d["visual"].get("objects", {}).get("mapControls", []): ctl.update(o.get("properties", {}))
        ligado = lambda k: ctl.get(k, {}).get("expr", {}).get("Literal", {}).get("Value") != "false"
        chaves = (["estilo"] if ligado("showStylePicker") else []) + (["zoom", "inclinar", "bussola"] if ligado("showNavigationControls") else []) + (["selecao"] if ligado("showSelectionControl") else [])
        if "selecao" in chaves and "zoom" in chaves and p.get("height", 0) < 352: chaves.remove("selecao")  # mapa baixo corta o último botão
        if chaves:
            u = uniao([caixa(p)], 8); leg = legenda(T["leg_mapa"], chaves)
            passos.append(dict(tipo="mapa", titulo=T["mapa"][0], corpo=T["mapa"][1], legenda=leg, alvo=u, cartao=lado_do_cartao(u, altura_com_legenda(leg)))); break
    passos.sort(key=lambda st: ORDEM.index(st["tipo"]))  # a mesma ordem em todas as páginas
    for st in passos[1:]:
        st["selo"] = T["selos"].get(st["tipo"], T["selos"]["geral"])
    if completar and len(passos) > 1:
        passos += licoes_das_outras(rel, pasta, idioma, {"dica", "cruzado", "detalhe", "drill"} - {st["tipo"] for st in passos})
        passos.sort(key=lambda st: ORDEM.index(st["tipo"]))
    return dict(pagina=pj.get("displayName", pasta.name), idioma=idioma, entrada=entrada or dict(x=40, y=1016, nota="escolha um lugar livre"), passos=passos,
                _leia="Revise titulo e corpo de cada passo (até 4 linhas de 55 caracteres), o alvo [x,y,largura,altura] e o cartao (direita|esquerda|abaixo|acima|centro). legenda (opcional): ícone desenhado e texto de até duas linhas, até 6. selo (opcional): diz onde o gesto vale.")


# ---------------------------------------------------------------- desenho
def cor(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def cores_do_tema(rel, ficha):
    navy, teal = "#102E48", "#007B78"
    try:
        rj = ler(rel / "definition" / "report.json")
        nome = rj["themeCollection"]["customTheme"]["name"]
        for pacote in rj.get("resourcePackages", []):
            for it in pacote.get("items", []):
                if it.get("name") == nome:
                    t = ler(rel / "StaticResources" / "RegisteredResources" / it["path"])
                    navy = (t.get("dataColors") or [navy])[0]; teal = t.get("tableAccent") or (t.get("dataColors") or [0, 0, teal])[2]
    except Exception:
        pass
    c = ficha.get("cores", {}); navy, teal = cor(c.get("navy", navy)), cor(c.get("teal", teal))
    tint = tuple(int(v + (255 - v) * 0.88) for v in teal)
    return navy, teal, tint


def achar_fontes(pasta):
    cand = [pathlib.Path(pasta)] if pasta else []
    cand += [pathlib.Path(r"C:\Windows\Fonts"), pathlib.Path(os.environ.get("LOCALAPPDATA", ".")) / "Microsoft/Windows/Fonts"]
    for c in cand:
        if all((c / f"Poppins-{w}.ttf").is_file() for w in ("Regular", "SemiBold", "Bold")):
            return {w: str(c / f"Poppins-{w}.ttf") for w in ("Regular", "SemiBold", "Bold")}, True
    w = pathlib.Path(r"C:\Windows\Fonts")
    return {"Regular": str(w / "segoeui.ttf"), "SemiBold": str(w / "seguisb.ttf"), "Bold": str(w / "segoeuib.ttf")}, False


def desenhar_icone(d, k, cx, cy, sz, sc, traco, fonte, wd=2.2):
    """Ícone de linha centrado em (cx, cy), com `sz` px na escala `sc`. O manual do usuário usa os mesmos."""
    u = sz / 2 * sc; x, y = cx * sc, cy * sc; w = int(wd * sc); c = traco
    if k == "check": d.line([(x - .6 * u, y), (x - .15 * u, y + .5 * u), (x + .65 * u, y - .5 * u)], fill=c, width=w, joint="curve")
    if k in ("next", "prev"):
        s = 1 if k == "next" else -1
        d.line([(x - .7 * u, y), (x + .7 * u, y)], fill=c, width=w)
        d.line([(x + s * .15 * u, y - .55 * u), (x + s * .7 * u, y), (x + s * .15 * u, y + .55 * u)], fill=c, width=w, joint="curve")
    if k == "x":
        d.line([(x - .5 * u, y - .5 * u), (x + .5 * u, y + .5 * u)], fill=c, width=w); d.line([(x - .5 * u, y + .5 * u), (x + .5 * u, y - .5 * u)], fill=c, width=w)
    if k == "help":
        d.ellipse([x - .85 * u, y - .85 * u, x + .85 * u, y + .85 * u], outline=c, width=w)
        d.arc([x - .32 * u, y - .55 * u, x + .32 * u, y + .05 * u], 200, 420, fill=c, width=w); d.line([(x, y + .05 * u), (x, y + .25 * u)], fill=c, width=w)
        d.ellipse([x - .07 * u, y + .45 * u, x + .07 * u, y + .59 * u], fill=c)
    # botões do cabeçalho do visual: só aparecem com o mouse em cima, então o passo os desenha
    L = lambda *pts: d.line([(x + a * u, y + b * u) for a, b in pts], fill=c, width=w, joint="curve")
    def seta(dx, y0, y1, ponta=.38):
        s = 1 if y1 > y0 else -1
        L((dx, y0), (dx, y1)); L((dx - ponta, y1 - s * ponta), (dx, y1), (dx + ponta, y1 - s * ponta))
    if k == "sobe": seta(0, .8, -.8, .5)
    if k == "desce": seta(0, -.8, .8, .5)
    if k == "desce_tudo": seta(-.45, -.8, .8, .32); seta(.45, -.8, .8, .32)
    if k == "garfo":
        L((0, -.85), (0, -.2)); L((-.5, .75), (-.5, -.2), (.5, -.2), (.5, .75))
        for dx in (-.5, .5): L((dx - .28, .47), (dx, .75), (dx + .28, .47))
    if k == "mais_menos":
        for dx in (-.62, .62):
            d.rectangle([x + (dx - .48) * u, y - .48 * u, x + (dx + .48) * u, y + .48 * u], outline=c, width=max(1, int(w * .8)))
            L((dx - .25, 0), (dx + .25, 0))
        L((-.62, -.25), (-.62, .25))
    if k == "seletor":
        d.rounded_rectangle([x - u, y - .55 * u, x + u, y + .55 * u], int(.2 * u), outline=c, width=w); L((.15, -.12), (.42, .18), (.69, -.12))
    if k == "funil": L((-.85, -.75), (.85, -.75), (.2, .1), (.2, .8), (-.2, .55), (-.2, .1), (-.85, -.75), (.85, -.75))
    if k == "foco":
        L((-.1, -.7), (-.8, -.7), (-.8, .75), (.75, .75), (.75, .1)); L((-.1, .05), (.85, -.85)); L((.3, -.85), (.85, -.85), (.85, -.3))
    def ponteiro(dx, dy, e, cheio=True):
        P = [(x + (dx + a * e) * u, y + (dy + b * e) * u) for a, b in ((-.6, -.85), (.65, .05), (.1, .15), (.4, .75), (.1, .88), (-.2, .28), (-.6, .62))]
        d.line(P + P[:2], fill=(255, 255, 255), width=int(w * 2.2), joint="curve"); d.polygon(P, fill=c)
    if k == "selecao": ponteiro(0, 0, 1)
    if k in ("clique", "desfazer"):  # o gráfico com uma coluna escolhida; e com todas de volta
        for n, (x0, topo) in enumerate(((-1.1, -.15), (-.6, -.95), (-.1, -.5))):
            caixa_ = [x + x0 * u, y + topo * u, x + (x0 + .38) * u, y + .8 * u]
            if k == "desfazer" or n == 1: d.rectangle(caixa_, fill=c)
            else: d.rectangle(caixa_, outline=c, width=max(1, int(w * .6)))
        ponteiro(.8, .5, .55)
    if k == "ctrl":
        d.rounded_rectangle([x - u, y - .62 * u, x + u, y + .62 * u], int(.22 * u), outline=c, width=max(1, int(w * .8)))
        d.text((x, y), "Ctrl", font=fonte(sz * .4, sc), fill=c, anchor="mm")
    if k == "direito":  # mouse com o botão da direita cheio
        d.pieslice([x - .62 * u, y - .95 * u, x + .62 * u, y + .29 * u], 270, 360, fill=c); d.rectangle([x, y - .33 * u, x + .62 * u, y - .1 * u], fill=c)
        d.rounded_rectangle([x - .62 * u, y - .95 * u, x + .62 * u, y + .95 * u], int(.62 * u), outline=c, width=w); L((-.62, -.1), (.62, -.1)); L((0, -.95), (0, -.1))
    if k == "menu":  # lista com a linha do meio escolhida
        d.rounded_rectangle([x - .85 * u, y - .95 * u, x + .85 * u, y + .95 * u], int(.18 * u), outline=c, width=w)
        d.rectangle([x - .55 * u, y - .14 * u, x + .55 * u, y + .2 * u], fill=c)
        for dy in (-.5, .56): d.line([(x - .55 * u, y + dy * u), (x + .3 * u, y + dy * u)], fill=c, width=max(1, int(w * .7)))
    if k == "volta": L((-.85, 0), (.85, 0)); L((-.25, -.6), (-.85, 0), (-.25, .6))
    if k == "fecha": L((-.6, -.6), (.6, .6)); L((-.6, .6), (.6, -.6))
    if k == "mais": L((-.75, 0), (.75, 0)); L((0, -.75), (0, .75))
    if k == "setas": L((-.55, -.35), (0, -.85), (.55, -.35)); L((-.55, .35), (0, .85), (.55, .35))
    if k == "estilo":  # mapa dobrado em três
        L((-.95, -.5), (-.32, -.85), (.32, -.5), (.95, -.85), (.95, .5), (.32, .85), (-.32, .5), (-.95, .85), (-.95, -.5), (-.32, -.85))
        L((-.32, -.85), (-.32, .5)); L((.32, -.5), (.32, .85))
    if k == "zoom": L((-.95, 0), (-.2, 0)); L((-.575, -.375), (-.575, .375)); L((.25, 0), (1, 0))
    if k == "inclinar": d.polygon([(x + a * u, y + b * u) for a, b in ((-.4, -.5), (.4, -.5), (.8, .55), (-.8, .55))], fill=c)
    if k == "bussola": L((0, -.9), (.42, 0), (0, .9), (-.42, 0), (0, -.9), (.42, 0)); L((-.42, 0), (.42, 0))
    if k == "pontos":
        for dx in (-.65, 0, .65): d.ellipse([x + (dx - .19) * u, y - .19 * u, x + (dx + .19) * u, y + .19 * u], fill=c)


TILE = (44, 40)  # área do ícone na legenda, px
TAMANHO_ICONE = {"mais_menos": 32, "ctrl": 36, "zoom": 30, "clique": 30, "desfazer": 30}
ICONE_PADRAO = 24


def icone_png(nome, cor_hex, fontes_dir=None, sc=6):
    """PNG (bytes) do ícone em 44x40 com fundo claro, para uso fora do passeio."""
    import io
    from PIL import Image, ImageDraw, ImageFont
    base = cor(cor_hex); FT, _ = achar_fontes(fontes_dir)
    img = Image.new("RGBA", (TILE[0] * sc, TILE[1] * sc), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, TILE[0] * sc - 1, TILE[1] * sc - 1], 8 * sc, fill=tuple(int(v + (255 - v) * .9) for v in base) + (255,))
    desenhar_icone(d, {"ajuda": "help"}.get(nome, nome), TILE[0] / 2, TILE[1] / 2, TAMANHO_ICONE.get(nome, ICONE_PADRAO), sc, base, lambda t, e: ImageFont.truetype(FT["SemiBold"], int(t * e)))
    s = io.BytesIO(); img.save(s, "PNG"); return s.getvalue()


def desenhar(ficha, rel, saida_png, fontes_dir):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    NAVY, TEAL, TINT = cores_do_tema(rel, ficha); WHITE = (255, 255, 255)
    FT, poppins = achar_fontes(fontes_dir)
    if not poppins:
        print("AVISO: Poppins (fonte do Builder) não encontrada; usei Segoe UI. Baixe Poppins (licença livre) e passe --fontes <pasta>.", file=sys.stderr)
    S = 2; W, H = 1920 * S, 1080 * S
    T = TEXTOS.get(ficha.get("idioma", "pt-BR"), TEXTOS["pt-BR"]); T = dict(T, **ficha.get("textos", {}))
    F = lambda w, s, sc=S: ImageFont.truetype(FT[w], int(s * sc))
    rr = lambda d, box, r, sc=S, **k: d.rounded_rectangle([int(v * sc) for v in box], int(r * sc), **k)

    def envolver(txt, font, maxw, d):
        saida, linha = [], ""
        for w in txt.split():
            t = (linha + " " + w).strip()
            if d.textlength(t, font=font) <= maxw * S: linha = t
            else: saida.append(linha); linha = w
        saida.append(linha); return saida

    icone = lambda d, k, cx, cy, sz, sc, wd=1.8: desenhar_icone(d, k, cx, cy, sz, sc, NAVY, lambda t, e: F("SemiBold", t, e), wd)

    def botao(img, x, y, w, h, texto, ico, sc, fill=WHITE, lado="left", fs=16):
        d = ImageDraw.Draw(img); rr(d, (x, y, x + w, y + h), 8, sc=sc, fill=fill + (255,), outline=NAVY + (255,), width=int(1.5 * sc))
        f = F("SemiBold", fs, sc); tw = d.textlength(texto, font=f) / sc; isz = fs + 2; gap = 8; sx = x + (w - (tw + gap + isz)) / 2
        if lado == "left": ix, tx = sx + isz / 2, sx + isz + gap
        else: tx, ix = sx, sx + tw + gap + isz / 2
        d.text((tx * sc, (y + h / 2) * sc), texto, font=f, fill=NAVY, anchor="lm"); icone(d, ico, ix, y + h / 2, isz, sc)

    passos = ficha["passos"]; n = len(passos); CW = 560; layout = []; bv = tem_boas_vindas(passos)
    for i, st in enumerate(passos):
        tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10))); linhas = envolver(st["corpo"], F("Regular", 16), CW - 64, tmp)
        if len(linhas) > 4: print(f"AVISO: o texto do passo {i} tem {len(linhas)} linhas; encurte para até 4.", file=sys.stderr)
        leg = st.get("legenda") or []; topo_leg = 128 + len(linhas) * 26 + 12
        for it in leg:
            if len(envolver(it["texto"], F("Regular", 16), CW - 64 - TILE[0] - 16, tmp)) > 2: print(f"AVISO: a legenda '{it['texto']}' do passo {i} passa de duas linhas; encurte.", file=sys.stderr)
        CH = g8(topo_leg + len(leg) * LINHA + (24 if leg else 12) + 72)
        alvo = st.get("alvo"); modo = st.get("cartao", "centro")
        if not alvo or modo == "centro": cx, cy = (1920 - CW) // 2, (1080 - CH) // 2
        else:
            x, y, w, h = alvo
            if modo == "direita": cx, cy = x + w + 40, y + h // 2 - CH // 2
            elif modo == "esquerda": cx, cy = x - 40 - CW, y + h // 2 - CH // 2
            elif modo == "abaixo": cx, cy = x + w // 2 - CW // 2, y + h + 72
            else: cx, cy = x + w // 2 - CW // 2, y - CH - 72
        cx = g8(min(max(cx, 16), 1920 - 16 - CW)); cy = g8(min(max(cy, 16), 1080 - 16 - CH))
        cobre = bool(alvo) and cx < alvo[0] + alvo[2] and cx + CW > alvo[0] and cy < alvo[1] + alvo[3] and cy + CH > alvo[1]
        if cobre and st.get("tipo") in ("acoes", "drill"): cx = g8(alvo[0] + 24)  # os botões ficam no alto à direita do quadro: cartão à esquerda
        elif cobre: cx = g8(min(alvo[0] + alvo[2] - CW - 24, 1920 - 16 - CW))  # não coube fora: canto direito, sem seta
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dim = Image.new("RGBA", (W, H), NAVY + (165,))
        if alvo:
            m = Image.new("L", (W, H), 255); rr(ImageDraw.Draw(m), (alvo[0] - 6, alvo[1] - 6, alvo[0] + alvo[2] + 6, alvo[1] + alvo[3] + 6), 24, fill=0)
            dim.putalpha(m.point(lambda v: int(v * 165 / 255)))
        img.alpha_composite(dim); d = ImageDraw.Draw(img)
        if alvo: rr(d, (alvo[0] - 6, alvo[1] - 6, alvo[0] + alvo[2] + 6, alvo[1] + alvo[3] + 6), 24, outline=WHITE + (255,), width=4 * S)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rr(ImageDraw.Draw(sh), (cx, cy + 8, cx + CW, cy + CH + 8), 24, fill=(0, 0, 0, 120))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16 * S))); d = ImageDraw.Draw(img)
        rr(d, (cx, cy, cx + CW, cy + CH), 24, fill=WHITE + (255,)); px = cx + 32
        chip = T["guiado"] if (bv and i == 0) or n == 1 else T["passo"].format(i=i if bv else i + 1, n=n - 1 if bv else n); fc = F("SemiBold", 14)
        rr(d, (px, cy + 32, px + d.textlength(chip, font=fc) / S + 24, cy + 60), 14, fill=TINT + (255,)); d.text(((px + 12) * S, (cy + 46) * S), chip, font=fc, fill=NAVY, anchor="lm")
        if st.get("selo"):  # selo: o gesto vale em toda parte ou só aqui
            sx = px + d.textlength(chip, font=fc) / S + 24 + 8; selo = st["selo"]; sw = d.textlength(selo, font=fc) / S + 24
            rr(d, (sx, cy + 32, sx + sw, cy + 60), 14, outline=NAVY + (255,), width=int(1.5 * S)); d.text(((sx + 12) * S, (cy + 46) * S), selo, font=fc, fill=NAVY, anchor="lm")
        ft = F("Bold", 24); d.text((px * S, (cy + 92) * S), st["titulo"], font=ft, fill=NAVY, anchor="ls")
        tw = d.textlength(st["titulo"], font=ft) / S; wy = cy + 104
        d.line([((px + k / 2) * S, (wy + 2.2 * math.sin(k / 12.0)) * S) for k in range(0, int(min(tw, 200)) * 2 + 1)], fill=TEAL + (255,), width=3 * S, joint="curve")
        for k, l in enumerate(linhas): d.text((px * S, (cy + 128 + k * 26) * S), l, font=F("Regular", 16), fill=NAVY, anchor="lt")
        for k, it in enumerate(leg):
            ly = cy + topo_leg + k * LINHA
            rr(d, (px, ly, px + TILE[0], ly + TILE[1]), 8, fill=TINT + (255,)); icone(d, {"ajuda": "help"}.get(it["icone"], it["icone"]), px + TILE[0] / 2, ly + TILE[1] / 2, TAMANHO_ICONE.get(it["icone"], ICONE_PADRAO), S, 2.2)
            frases = envolver(it["texto"], F("Regular", 16), CW - 64 - TILE[0] - 16, d)
            for m, frase in enumerate(frases): d.text(((px + TILE[0] + 16) * S, (ly + TILE[1] / 2 + (m - (len(frases) - 1) / 2) * 21) * S), frase, font=F("Regular", 16), fill=NAVY, anchor="lm")
        by = cy + CH - 72; hits = {}; nx = cx + CW - 32 - 136
        rot = (T["concluir"], "check", "left") if i == n - 1 else ((T["comecar"] if bv and i == 0 else T["proximo"]), "next", "right")
        botao(img, nx, by, 136, 40, rot[0], rot[1], S, fill=TINT, lado=rot[2]); hits["nxt"] = [nx, by, 136, 40]
        if i > 0: botao(img, nx - 144, by, 136, 40, T["voltar"], "prev", S); hits["prev"] = [nx - 144, by, 136, 40]
        if i < n - 1: botao(img, px, by, 104, 40, T["pular"], "x", S); hits["skip"] = [px, by, 104, 40]
        d = ImageDraw.Draw(img)
        if alvo and not cobre:
            x, y, w, h = alvo
            if modo == "direita": p0, p1 = (cx, cy + CH * .4), (x + w + 14, cy + CH * .4)
            elif modo == "esquerda": p0, p1 = (cx + CW, cy + CH * .4), (x - 14, cy + CH * .4)
            elif modo == "abaixo": p0, p1 = (cx + CW * .25, cy), (min(max(x + w * .5, cx + 40), cx + CW - 40), y + h + 14)
            else: p0, p1 = (cx + CW * .5, cy + CH), (cx + CW * .5, y - 14)
            d.line([(p0[0] * S, p0[1] * S), (p1[0] * S, p1[1] * S)], fill=WHITE + (255,), width=5 * S)
            ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
            for da in (2.6, -2.6):
                q = (p1[0] + 24 * math.cos(ang + da), p1[1] + 24 * math.sin(ang + da)); d.line([(p1[0] * S, p1[1] * S), (q[0] * S, q[1] * S)], fill=WHITE + (255,), width=5 * S)
        arq = saida_png(i); img.resize((1920, 1080), Image.LANCZOS).save(arq); hits["card"] = [cx, cy, CW, CH]; layout.append(hits)
    sc = 4; tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10))); fe = F("SemiBold", 14, sc)
    tw = tmp.textlength(T["entrada"], font=fe) / sc; ew = int(math.ceil((tw + 16 + 8 + 16 + 8) / 8) * 8)
    e = Image.new("RGBA", (ew * sc, 32 * sc), (0, 0, 0, 0)); botao(e, 0, 0, ew, 32, T["entrada"], "help", sc, fs=14); e.save(saida_png("entrada"))
    return layout, ew, T


# ---------------------------------------------------------------- gravação
def tem_boas_vindas(passos):
    return bool(passos) and not passos[0].get("alvo")


def montar(rel, ficha, fontes):
    pasta, pj = achar_pagina(rel, ficha["pagina"]); pid = pasta.name
    if (pj.get("width"), pj.get("height")) != (1920, 1080): sys.exit("O passeio só trata página de 1920x1080.")
    passos = ficha["passos"]; n = len(passos)
    bv = tem_boas_vindas(passos)
    if not (2 if bv else 1) <= n <= MAX_PASSOS: sys.exit(f"Use de 2 a {MAX_PASSOS} passos (boas-vindas incluída), ou de 1 a {MAX_PASSOS} sem boas-vindas.")
    for st in passos:
        ruins = [it.get("icone") for it in st.get("legenda") or [] if it.get("icone") not in TEXTOS["pt-BR"]["icones"]]
        if ruins: sys.exit(f"Ícone de legenda desconhecido: {', '.join(map(str, ruins))}. Use: {', '.join(TEXTOS['pt-BR']['icones'])}.")
        if len(st.get("legenda") or []) > 6: sys.exit(f"O passo '{st['titulo']}' tem mais de 6 linhas de legenda.")
    slug = "".join(c for c in sem_acento(pid) if c.isalnum())[:20] or "pagina"
    nm = lambda s: hashlib.md5(f"passeio-{pid}-{s}".encode()).hexdigest()[:20]
    res = rel / "StaticResources" / "RegisteredResources"; res.mkdir(parents=True, exist_ok=True)
    png = lambda i: str(res / f"passeio_{slug}_{i}.png")
    layout, ew, T = desenhar(ficha, rel, png, fontes)
    V = pasta / "visuals"; lit = lambda v: {"expr": {"Literal": {"Value": v}}}; oculto = lambda: {"show": lit("false")}
    # limpa o que o passeio anterior desta página gravou (nomes derivados da página)
    velhos = {nm("entrada")} | {nm(f"img{i}") for i in range(MAX_PASSOS)} | {nm(f"btn{i}{k}") for i in range(MAX_PASSOS) for k in ("nxt", "prev", "skip")}
    for p in list(V.glob("*")):
        if p.name in velhos: shutil.rmtree(p)
    outros = [ler(f).get("position", {}) for f in V.glob("*/visual.json")]
    z = max([int(p.get("z", 0)) for p in outros] + [0]) + 100; tab = max([int(p.get("tabOrder", 0)) for p in outros] + [0]) + 100
    BM = {"fechado": "Bookmark" + nm("fav-fechado"), **{i: "Bookmark" + nm(f"fav-{i}") for i in range(n)}}
    alvo_de = lambda i, k: BM["fechado"] if (k == "skip" or (k == "nxt" and i == n - 1)) else BM[i + 1 if k == "nxt" else i - 1]
    tip = lambda i, k: (T["tip_concluir"] if i == n - 1 else T["tip_comecar"] if i == 0 and bv else T["tip_prox"]) if k == "nxt" else (T["tip_prev"] if k == "prev" else T["tip_pular"])
    alvos = []
    def filho(nome, pos, visual, zi):
        gravar(V / nome / "visual.json", {"$schema": SCH_VISUAL, "name": nome, "position": {**pos, "z": zi, "tabOrder": zi}, "visual": visual, "isHidden": True})
    zi = z + 200
    for i, st in enumerate(passos):
        zi += 100
        alt = f"{T['guiado']}, {st['titulo']}: {st['corpo']}" + "".join(f" {T['icones'][it['icone']]}: {it['texto']}." for it in st.get("legenda") or [])
        filho(nm(f"img{i}"), {"x": 0, "y": 0, "width": 1920, "height": 1080}, {"visualType": "image", "objects": {
            "general": [{"properties": {"imageUrl": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": f"passeio_{slug}_{i}.png"}}}}}],
            "image": [{"properties": {"fit": lit("'Fit'")}}]},
            "visualContainerObjects": {"border": [{"properties": oculto()}], "background": [{"properties": oculto()}], "general": [{"properties": {"altText": lit("'%s'" % alt.replace("'", "''"))}}]},
            "drillFilterOtherVisuals": True}, zi)
        alvos.append(nm(f"img{i}"))
        for k in ("skip", "prev", "nxt"):
            if k not in layout[i]: continue
            zi += 10; x, y, w, h = layout[i][k]; t = tip(i, k)
            filho(nm(f"btn{i}{k}"), {"x": x, "y": y, "width": w, "height": h}, {"visualType": "actionButton", "objects": {
                "icon": [{"properties": {"shapeType": lit("'blank'")}, "selector": {"id": "default"}}, {"properties": oculto()}],
                "text": [{"properties": oculto()}], "fill": [{"properties": oculto()}]},
                "visualContainerObjects": {"visualLink": [{"properties": {"show": lit("true"), "type": lit("'Bookmark'"), "bookmark": lit("'%s'" % alvo_de(i, k)), "tooltip": lit("'%s'" % t)}}],
                                           "background": [{"properties": oculto()}], "border": [{"properties": oculto()}], "general": [{"properties": {"altText": lit("'%s'" % t)}}]},
                "drillFilterOtherVisuals": True}, zi)
            alvos.append(nm(f"btn{i}{k}"))
    ent = ficha.get("entrada", {"x": 40, "y": 1016}); ex, ey = g8(ent["x"]), g8(ent["y"])
    gravar(V / nm("entrada") / "visual.json", {"$schema": SCH_VISUAL, "name": nm("entrada"), "position": {"x": ex, "y": ey, "width": ew, "height": 32, "z": z + 100, "tabOrder": tab},
        "visual": {"visualType": "image", "objects": {
            "general": [{"properties": {"imageUrl": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": f"passeio_{slug}_entrada.png"}}}}}],
            "image": [{"properties": {"fit": lit("'Fit'")}}]},
            "visualContainerObjects": {"visualLink": [{"properties": {"show": lit("true"), "type": lit("'Bookmark'"), "bookmark": lit("'%s'" % BM[0]), "tooltip": lit("'%s'" % T["tip_entrada"])}}],
                                       "border": [{"properties": oculto()}], "background": [{"properties": oculto()}],
                                       "general": [{"properties": {"altText": lit("'%s: %s'" % (T["entrada"], T["alt_entrada"]))}}]}, "drillFilterOtherVisuals": True}})
    # favoritos: só os visuais do passeio (targetVisualNames); a escolha de filtros do leitor não muda
    bdir = rel / "definition" / "bookmarks"; bdir.mkdir(exist_ok=True)
    titulos = {"fechado": "Passeio – fechado", **{i: "Passeio – boas-vindas" if bv and i == 0 else f"Passeio – {i if bv else i + 1} {passos[i]['titulo']}" for i in range(n)}}
    def estado(mostrar):
        est = {}
        for i in range(n):
            vis = {"display": {"mode": "hidden"}} if i != mostrar else {}
            est[nm(f"img{i}")] = {"singleVisual": {"visualType": "image", "objects": {}, **vis}}
            for k in ("skip", "prev", "nxt"):
                if k in layout[i]: est[nm(f"btn{i}{k}")] = {"singleVisual": {"visualType": "actionButton", "objects": {}, **vis}}
        return est
    for chave, nome in BM.items():
        gravar(bdir / f"{nome}.bookmark.json", {"$schema": SCH_BOOKMARK, "displayName": titulos[chave], "name": nome,
               "options": {"targetVisualNames": alvos, "suppressData": True},
               "explorationState": {"version": "1.3", "activeSection": pid, "sections": {pid: {"visualContainers": estado(-1 if chave == "fechado" else chave)}}}})
    lista = ler(bdir / "bookmarks.json") if (bdir / "bookmarks.json").is_file() else {"$schema": SCH_BOOKMARKS, "items": []}
    velhos_fav = {"Bookmark" + nm("fav-fechado")} | {"Bookmark" + nm(f"fav-{i}") for i in range(MAX_PASSOS)}
    ativos = set(BM.values())
    for nome in velhos_fav - ativos: (bdir / f"{nome}.bookmark.json").unlink(missing_ok=True)
    lista["items"] = [x for x in lista["items"] if x["name"] not in velhos_fav - ativos]
    for nome in BM.values():
        if nome not in {x["name"] for x in lista["items"]}: lista["items"].append({"name": nome})
    gravar(bdir / "bookmarks.json", lista)
    rj = ler(rel / "definition" / "report.json"); pacote = next(p for p in rj["resourcePackages"] if p["name"] == "RegisteredResources")
    for i in list(range(n)) + ["entrada"]:
        nome = f"passeio_{slug}_{i}.png"
        if not any(x["name"] == nome for x in pacote["items"]): pacote["items"].append({"name": nome, "path": nome, "type": "Image"})
    gravar(rel / "definition" / "report.json", rj)
    print(f"Passeio montado na página '{pj.get('displayName')}': {n} passos, {len(alvos)} visuais ocultos, {len(BM)} favoritos, botão de entrada em ({ex},{ey}).")


def ver(projeto, pagina, passo, copia):
    pbip = pathlib.Path(projeto)
    if pbip.suffix.lower() != ".pbip": sys.exit("Para `ver`, aponte para o arquivo .pbip.")
    rel = achar_relatorio(pbip); destino = pathlib.Path(copia)
    if destino.exists() and any(destino.iterdir()): sys.exit("A pasta da cópia precisa estar vazia ou não existir.")
    destino.mkdir(parents=True, exist_ok=True); shutil.copy2(pbip, destino / pbip.name)
    for pasta in pbip.parent.glob("*.SemanticModel"): shutil.copytree(pasta, destino / pasta.name)
    shutil.copytree(rel, destino / rel.name)
    pasta, pj = achar_pagina(destino / rel.name, pagina); pid = pasta.name
    nm = lambda s: hashlib.md5(f"passeio-{pid}-{s}".encode()).hexdigest()[:20]
    mostrar = [nm(f"img{passo}")] + [nm(f"btn{passo}{k}") for k in ("nxt", "prev", "skip")]
    achou = 0
    for nome in mostrar:
        f = pasta / "visuals" / nome / "visual.json"
        if f.is_file():
            d = ler(f); d.pop("isHidden", None); gravar(f, d); achou += 1
    if not achou: sys.exit(f"Passo {passo} não encontrado: monte o passeio antes.")
    print(f"Cópia com o passo {passo} à mostra em {destino}. Capture a página nela; o projeto original não foi tocado.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("propor"); a.add_argument("projeto"); a.add_argument("--pagina", required=True); a.add_argument("--idioma", default="pt-BR"); a.add_argument("-o", "--saida")
    b = sub.add_parser("montar"); b.add_argument("projeto"); b.add_argument("--ficha", required=True); b.add_argument("--fontes")
    c = sub.add_parser("ver"); c.add_argument("projeto"); c.add_argument("--pagina", required=True); c.add_argument("--passo", type=int, required=True); c.add_argument("--copia", required=True)
    x = ap.parse_args()
    if x.cmd == "ver": return ver(x.projeto, x.pagina, x.passo, x.copia)
    rel = achar_relatorio(x.projeto)
    if x.cmd == "propor":
        f = propor(rel, x.pagina, x.idioma); txt = json.dumps(f, ensure_ascii=False, indent=2)
        if x.saida: pathlib.Path(x.saida).write_text(txt, encoding="utf-8"); print("Ficha gravada em", x.saida)
        else: print(txt)
    else:
        montar(rel, json.loads(pathlib.Path(x.ficha).read_bytes().decode("utf-8-sig")), x.fontes)


if __name__ == "__main__":
    main()
