"""Capítulo "Como usar o relatório" do manual do usuário: só ensina o que o relatório tem.

Os assuntos e os ícones vêm da mesma leitura do passeio guiado (`passeio.py propor`), para o manual e o passeio
dizerem a mesma coisa. O texto padrão é um ponto de partida: quem escreve o manual o adapta ao relatório.
"""
import importlib.util
import pathlib
import re

PASSEIO = pathlib.Path(__file__).resolve().parents[2] / "tutorial-do-relatorio/scripts/passeio.py"
PREFIXO = "Como usar: "
ALTURA_FIGURA = 3200  # DXA: com cinco botões na tabela, o assunto ainda cabe numa folha
EXPERIMENTE, ERRADO = "Experimente", "Se algo parecer errado"
INSTRUCAO = ("Adapte o texto ao relatório (nomes que aparecem na tela). Em Experimente, escreva uma pergunta do negócio que o "
             "leitor responde com este recurso e a resposta conferida nos dados.")

TITULO = {"cruzado": "Filtrar clicando em um gráfico", "mais": "Ver mais sobre um item", "acoes": "Botões de cada quadro",
          "drill": "Abrir os níveis de um quadro", "arvore": "Abrir a árvore ramo a ramo", "mapa": "Usar o mapa",
          "interacao": "Quadros que não mudam com o filtro"}
ORDEM = list(TITULO)
# (para que serve, onde vale, passos, se algo parecer errado); o gesto é geral, a figura é um exemplo
CORPO = {
    "cruzado": ("Serve para destacar um item na página inteira, sem mexer nos filtros.", "Vale em quase todas as páginas",
                ["Clique em um item do gráfico, como uma coluna ou uma barra.", "Veja a página responder: o item clicado se destaca e o resto fica esmaecido, também nos outros gráficos. Cartões, tabelas e matrizes mostram só ele.",
                 "Para escolher mais de um item, segure a tecla **Ctrl** e clique nos outros.", "Para desfazer, clique de novo no mesmo item."],
                "Os números mudaram sozinhos? Deve haver um item selecionado. Clique nele de novo ou em uma área vazia do gráfico."),
    "drill": ("Serve para começar pelo resumo e abrir só o que interessa: do ano para o mês, por exemplo.", "Vale em todo quadro com níveis",
              ["Passe o mouse sobre o quadro: os botões aparecem no canto marcado na figura.", "Escolha o botão pela tabela abaixo."],
              "Botão apagado? Não há mais nível para abrir. O clique abre um nível em vez de selecionar? A seta para baixo ficou ligada. Clique nela de novo para desligar."),
    "acoes": ("Servem para conferir, ampliar ou levar o conteúdo de um quadro.", "Vale em todas as páginas",
              ["Passe o mouse sobre o quadro: os botões aparecem no canto marcado na figura.", "Escolha o botão pela tabela abaixo."],
              "Não achou a opção de exportar? Ela depende da permissão dada por quem publicou o relatório."),
    "arvore": ("Serve para descobrir de onde vem um número, dividindo-o passo a passo.", "Vale em toda árvore como esta",
               ["Leia da esquerda para a direita: cada coluna divide o valor da anterior.", "Use os cliques da tabela abaixo para abrir e fechar os ramos."],
               "Perdeu-se nos ramos? Feche as colunas da direita para a esquerda, pelo × no alto, até voltar ao começo."),
    "mapa": ("Serve para ver onde os números acontecem.", "Vale em todos os mapas",
             ["Passe o mouse sobre um círculo para ler os valores. Arraste o mapa para mover; a roda do mouse aproxima.",
              "Use os botões da direita, explicados na tabela abaixo."],
             "Perdeu o lugar no mapa? Afaste com o botão de menos até ver tudo de novo. O mapa precisa de internet para aparecer."),
    "mais": ("Serve para sair do resumo e conhecer um item de perto.", "Vale em quase todas as páginas", [], "A opção não aparece no menu? Clique bem em cima de um item, não no fundo do gráfico."),
    "interacao": ("Alguns quadros ignoram um filtro de propósito, para permitir a comparação.", "Só em alguns quadros",
                  ["Passe o mouse sobre o quadro e procure o ícone [icone:ajuda] no canto marcado na figura.", "Pare o mouse no ícone para ler qual filtro não vale ali."],
                  "O filtro mudou a página, mas este quadro ficou igual? É o esperado: ele mostra sempre o conjunto completo."),
}
# relatório com cena (imagem desenhada por medida): ela responde ao clique dos gráficos, mas não filtra
CENA_PASSO = ("Cartões, tabelas e matrizes mostram", "Cartões, tabelas, matrizes e painéis ilustrados mostram")
CENA_ERRADO = ("**Cliquei em um painel ilustrado e nada aconteceu?** É o esperado. Esses painéis são desenhos que acompanham os filtros e os "
               "cliques feitos nos gráficos, mas não filtram a página. Para filtrar, clique em um dos gráficos ou use os filtros.")
QUERO = {
    "cruzado": [("destacar um item na página", "clico nele; clico de novo para desfazer"), ("escolher vários itens", "seguro Ctrl e clico em cada um")],
    "drill": [("abrir ou voltar um nível", "passo o mouse no quadro e uso [icone:garfo] para abrir e [icone:sobe] para voltar")],
    "acoes": [("ver um quadro maior", "passo o mouse nele e clico em [icone:foco]"), ("saber quais filtros agem num quadro", "passo o mouse nele e paro em [icone:funil]"),
              ("ordenar ou exportar", "passo o mouse no quadro e clico em [icone:pontos]")],
    "arvore": [("abrir um ramo da árvore", "clico no item; o [icone:fecha] no alto da coluna fecha o nível")],
    "mapa": [("aproximar o mapa", "uso a roda do mouse ou [icone:zoom]")],
    "mais": [("um resumo rápido de um item", "paro o mouse em cima dele"), ("a página só daquele item", "clico com o botão direito nele e escolho o detalhamento")],
    "interacao": [("saber por que um quadro não mudou", "passo o mouse nele e paro em [icone:ajuda]")],
}


def _passeio():
    spec = importlib.util.spec_from_file_location("passeio_do_relatorio", PASSEIO)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _dentro(alvo, caixa):
    return alvo[0] <= caixa[0] and alvo[1] <= caixa[1] and caixa[0] + caixa[2] <= alvo[0] + alvo[2] and caixa[1] + caixa[3] <= alvo[1] + alvo[3]


def _literal(visual, grupo, prop):
    try:
        return visual["visualContainerObjects"][grupo][0]["properties"][prop]["expr"]["Literal"]["Value"].strip("'")
    except (KeyError, IndexError, TypeError):
        return ""


def _campo(projecao):
    if projecao.get("displayName"):
        return projecao["displayName"]
    campo = projecao.get("field", {})
    return next((v["Property"] for v in campo.values() if isinstance(v, dict) and v.get("Property")), projecao.get("nativeQueryRef", ""))


def nome_na_tela(visual, reserva):
    """Título escrito no visual; sem ele, o automático do Desktop ("A e B por C")."""
    if _literal(visual, "title", "text"):
        return _literal(visual, "title", "text")
    papeis = visual.get("query", {}).get("queryState", {})
    nomes = lambda *quais: [_campo(x) for q in quais for x in papeis.get(q, {}).get("projections", [])]
    valores = nomes("Y", "Y2") or nomes("Values")
    valores += nomes("Tooltips") if valores else []
    eixo = nomes("Category", "Axis", "Rows") + nomes("Series", "Columns")
    if not valores:
        return reserva(visual)
    e = lambda lista: lista[0] if len(lista) == 1 else ", ".join(lista[:-1]) + " e " + lista[-1]
    return e(valores) + (f" por {e(eixo)}" if eixo else "")


def assuntos_do_relatorio(relatorio, paginas, nome_de):
    """[{id, secao, pagina, visual, caixa, pontos, icones, tela, instrucao, texto}] do que as páginas à vista têm."""
    ps = _passeio()
    cena = False
    achados, por_id = {}, {p["id"]: p["nome"] for p in paginas if p["tipo"] == "dica"}
    tem_detalhe = any(p["tipo"] == "detalhe" for p in paginas)
    for p in paginas:
        if p["tipo"] != "pagina" or p["oculta"]:
            continue
        pasta, pj = ps.achar_pagina(pathlib.Path(relatorio), p["id"])
        visiveis = [(d, pos) for d, pos in ps.visuais(pasta) if not d.get("isHidden") and d.get("visual")]
        cena = cena or ps.tem_cena(visiveis)
        tela = (pj.get("width") or 1280, pj.get("height") or 720)
        passos = {s["tipo"]: s for s in ps.propor(pathlib.Path(relatorio), p["id"], "pt-BR", so_padrao=False, completar=False)["passos"]}
        for d, pos in sorted(visiveis, key=lambda x: (x[1].get("y", 0), x[1].get("x", 0))):
            alvo = _literal(d["visual"], "visualTooltip", "section")
            if alvo in por_id and "mais" not in passos:
                passos["mais"] = {"alvo": ps.uniao([ps.caixa(pos)], 8), "dica": por_id[alvo]}
        for tipo, passo in passos.items():
            if tipo not in TITULO or not passo["alvo"]:
                continue
            icones = [(i["icone"], i["texto"]) for i in passo.get("legenda", [])]
            if tipo in achados and len(icones) <= len(achados[tipo]["icones"]):
                continue  # fica a página que mostra mais botões; no empate, a primeira
            dono = [(d, pos) for d, pos in visiveis if _dentro(passo["alvo"], ps.caixa(pos))]
            caixa = ps.caixa(dono[0][1]) if dono else passo["alvo"]
            nome = nome_na_tela(dono[0][0]["visual"], nome_de) if dono else ""
            canto = (caixa[0] + caixa[2] - 28, caixa[1] + 26)
            centro = (caixa[0] + caixa[2] / 2, caixa[1] + caixa[3] * .6)
            recorte, pontos = ps.uniao([caixa], 2), [(1, *centro)]
            corte = {"drill": .5, "acoes": .28, "arvore": .5}.get(tipo)  # basta o topo: é onde os botões aparecem
            if corte:
                recorte[3] = min(recorte[3], int(recorte[2] * corte))
            if tipo in ("drill", "acoes", "interacao"):
                pontos = [(1, *canto)]
            elif tipo == "mapa":
                pontos.append((2, caixa[0] + caixa[2] - 96, caixa[1] + caixa[3] * .62))
            elif tipo == "cruzado":
                mudos = {i.get("target") for i in pj.get("visualInteractions") or [] if i.get("type") == "NoFilter" and dono and i.get("source") == dono[0][0].get("name")}
                fora = ("slicer", "image", "textbox", "shape", "pageNavigator", "actionButton")
                vizinhos = [ps.caixa(pos) for d, pos in visiveis if dono and d is not dono[0][0] and d.get("name") not in mudos
                            and d["visual"].get("visualType") not in fora and pos.get("height", 0) > 64]
                if vizinhos:
                    perto = min(vizinhos, key=lambda c: abs(c[1] - caixa[1]) * 3 + abs(c[0] - caixa[0]))
                    recorte = ps.uniao([caixa, perto], 2)
                    pontos.append((2, perto[0] + perto[2] / 2, perto[1] + perto[3] * .6))
            achados[tipo] = {"id": tipo, "secao": PREFIXO + TITULO[tipo], "pagina": p["nome"], "visual": nome, "caixa": recorte, "pontos": pontos,
                             "icones": icones, "tela": tela, "dica": passo.get("dica")}
    if tem_detalhe and "mais" not in achados:
        achados["mais"] = {"id": "mais", "secao": PREFIXO + TITULO["mais"], "pagina": None, "visual": "", "caixa": None, "pontos": [], "icones": [], "tela": None, "dica": None}
    saida = [achados[t] for t in ORDEM if t in achados]
    for a in saida:
        a["instrucao"] = INSTRUCAO + (f" Figura: página {a['pagina']}." if a["pagina"] else "")
        a["texto"] = _texto(a, tem_detalhe, cena)
    if saida:
        linhas = [("mudar de página", "uso o menu no topo"), ("voltar à visão completa", "clico em Limpar filtros")] + [q for a in saida for q in QUERO[a["id"]]
                  if a["id"] != "mais" or (a["dica"] if "resumo" in q[0] else tem_detalhe)]
        saida.append({"id": "consulta", "secao": "Consulta rápida", "pagina": None, "icones": [],
                      "instrucao": "Uma folha para imprimir. Confira os nomes dos botões na tela.",
                      "texto": "\n| Quero… | Faço assim |\n|---|---|\n" + "".join(f"| {a} | {b} |\n" for a, b in linhas)})
    return saida


def _texto(a, tem_detalhe, cena=False):
    serve, vale, passos, errado = CORPO[a["id"]]
    if a["id"] == "cruzado" and cena:
        passos, errado = [p.replace(*CENA_PASSO) for p in passos], f"{errado}\n\n{CENA_ERRADO}"
    exemplo = f" A figura mostra um exemplo: **{a['visual']}**, na página {a['pagina']}." if a["visual"] and a["pagina"] else ""
    if a["id"] == "mais":
        passos = (["Pare o mouse sobre um item do gráfico, sem clicar.", "Leia o resumo que aparece ao lado."] if a["dica"] else []) + (
            ["Para ir mais fundo, clique com o botão direito no item, escolha **Drillthrough/Detalhamento** e a página de destino.",
             "Use o botão **Voltar** da página para retornar."] if tem_detalhe else [])
    linhas = ["", f"{serve} **{vale}.**{exemplo}", "", "### Passo a passo"] + [f"{n}. {t}" for n, t in enumerate(passos, 1)]
    if a["icones"]:
        linhas += ["", "| Botão | O que faz |", "|---|---|"] + [f"| [icone:{i}] | {t[:1].upper() + t[1:]} |" for i, t in a["icones"]]
    return "\n".join(linhas + ["", f"### {EXPERIMENTE}", "", f"### {ERRADO}", errado, ""])


def _partes(blocos):
    """{subtítulo: [blocos]}; o que vem antes do primeiro subtítulo fica em ''."""
    saida, atual = {"": []}, ""
    for tipo, valor in blocos:
        if tipo == "h3":
            atual = valor
            saida[atual] = []
        else:
            saida[atual].append((tipo, valor))
    return saida


def conferir_assuntos(texto_lido, assuntos):
    """Reprova assunto sem exemplo, botão do relatório sem explicação e botão explicado que o relatório não tem."""
    problemas = []
    conhecidos = set(_passeio().TEXTOS["pt-BR"]["icones"])
    for a in assuntos:
        blocos = texto_lido.get(a["secao"])
        if not blocos:
            continue  # seção vazia já é reprovada
        usados = set(re.findall(r"\[icone:(\w+)\]", str(blocos)))
        problemas += [f"ícone desconhecido em '{a['secao']}': {i}" for i in sorted(usados - conhecidos)]
        if a["id"] == "consulta":
            continue
        if not _partes(blocos).get(EXPERIMENTE):
            problemas.append(f"'{EXPERIMENTE}' sem exemplo em '{a['secao']}'")
        tem = {i for i, _ in a["icones"]}
        problemas += [f"botão sem explicação em '{a['secao']}': {i}" for i, _ in a["icones"] if i not in usados]
        if tem:
            problemas += [f"botão que o relatório não mostra em '{a['secao']}': {i}" for i in sorted((usados & conhecidos) - tem)]
    return problemas


def sem_grade(img):
    """Tira os pontinhos da grade de edição do Desktop, que a captura traz e o leitor nunca vê.

    Só mexe em pixel escuro isolado (sem vizinho escuro) numa linha ou coluna cheia deles: texto e gráfico ficam.
    """
    from PIL import Image, ImageChops, ImageFilter
    img = img.convert("RGB")
    limpa = img.filter(ImageFilter.MedianFilter(3))
    escuro = ImageChops.subtract(limpa.convert("L"), img.convert("L")).point(lambda v: 255 if v > 12 else 0)
    vizinhos = escuro.filter(ImageFilter.Kernel((3, 3), [1, 1, 1, 1, 0, 1, 1, 1, 1], scale=8))
    sos = ImageChops.multiply(escuro, vizinhos.point(lambda v: 0 if v else 255))
    larg, alt = img.size
    minimo = 255 * .025
    colunas = sos.resize((larg, 1), Image.BOX).point(lambda v: 255 if v > minimo else 0).resize((larg, alt))
    linhas = sos.resize((1, alt), Image.BOX).point(lambda v: 255 if v > minimo else 0).resize((larg, alt))
    return Image.composite(limpa, img, ImageChops.multiply(sos, ImageChops.lighter(colunas, linhas)))


def tela_limpa(captura):
    """PNG (bytes) da página inteira sem a grade de edição."""
    import io
    from PIL import Image
    s = io.BytesIO()
    sem_grade(Image.open(captura)).save(s, "PNG")
    return s.getvalue()


def _figura(captura, caixa, tela, pontos, cor, ao_lado=None, altura_maxima=ALTURA_FIGURA):
    """PNG (bytes): recorte da captura com pontos numerados; `ao_lado` é outra captura posta à direita."""
    import io
    from PIL import Image, ImageDraw, ImageFont
    inteira = sem_grade(Image.open(captura))
    k = inteira.width / tela[0]
    x0, y0 = max(0, caixa[0] * k), max(0, caixa[1] * k)
    img = inteira.crop((int(x0), int(y0), int(min(inteira.width, (caixa[0] + caixa[2]) * k)), int(min(inteira.height, (caixa[1] + caixa[3]) * k))))
    marcas = [(n, x * k - x0, y * k - y0) for n, x, y in pontos]
    if ao_lado:
        outra = sem_grade(Image.open(ao_lado))
        outra = outra.resize((int(outra.width * img.height / outra.height), img.height), Image.LANCZOS)
        folha = Image.new("RGB", (img.width + 48 + outra.width, img.height), "white")
        folha.paste(img, (0, 0))
        folha.paste(outra, (img.width + 48, 0))
        marcas.append((len(marcas) + 1, img.width + 48 + outra.width - 36, 36))
        img = folha
    escala = max(1, 1600 / img.width)
    img = img.resize((int(img.width * escala), int(img.height * escala)), Image.LANCZOS)
    d, r = ImageDraw.Draw(img), 170 * max(img.width / 9000, img.height / altura_maxima)  # ~8,5 pt de raio no papel
    fonte = ImageFont.truetype(_passeio().achar_fontes(None)[0]["Bold"], int(r * 1.15))
    for n, x, y in marcas:
        x, y = min(max(x * escala, r + 4), img.width - r - 4), min(max(y * escala, r + 4), img.height - r - 4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=f"#{cor}", outline="white", width=max(3, int(r / 7)))
        d.text((x, y), str(n), font=fonte, fill="white", anchor="mm")
    d.rectangle([0, 0, img.width - 1, img.height - 1], outline="#D0D5DD", width=2)
    s = io.BytesIO()
    img.save(s, "PNG")
    return s.getvalue()


def _guia(relatorio, paginas):
    """(página, tela, pontos) da figura de Navegar: menu, filtros e Limpar filtros."""
    ps = _passeio()
    for p in paginas:
        if p["tipo"] != "pagina" or p["oculta"] or not p["filtros"]:
            continue
        pasta, pj = ps.achar_pagina(pathlib.Path(relatorio), p["id"])
        achadas = {}
        for d, pos in ps.visuais(pasta):
            v, c = d.get("visual", {}), ps.caixa(pos)
            if d.get("isHidden") or not c[2]:
                continue
            if v.get("visualType") == "pageNavigator":
                achadas["menu"] = (c[0], c[1] + c[3] / 2)
            elif "slicer" in v.get("visualType", "").lower() and ("filtro" not in achadas or c[1] < achadas["filtro"][1]):
                achadas["filtro"] = (c[0] + c[2], c[1])
            elif _literal(v, "visualLink", "type") == "ClearAllSlicers":
                achadas["limpar"] = (c[0] + c[2] + 16, c[1] + c[3] / 2)
        if "menu" in achadas and "filtro" in achadas:
            return p["nome"], (pj.get("width") or 1280, pj.get("height") or 720), [(n, *achadas[k]) for n, k in enumerate(("menu", "filtro", "limpar"), 1) if k in achadas]
    return None


def montar_navegar(doc, texto, paginas, capturas, assuntos, relatorio, filtros, blocos_simples):
    from manual_conferir import captura_de
    claro = "".join(f"{int(int(doc.cor[i:i + 2], 16) + (255 - int(doc.cor[i:i + 2], 16)) * .93):02X}" for i in (0, 2, 4))
    if assuntos:
        ps = _passeio()
        doc.icones = {n: (ps.icone_png(n, doc.cor), r) for n, r in ps.TEXTOS["pt-BR"]["icones"].items()}

    def corpo(blocos, figura=None):
        """Abertura, figura, passos, tabela e as caixas de exemplo e de ajuda."""
        partes = _partes(blocos)
        abertura = partes.pop("")
        quando = 1 if abertura and abertura[0][0] == "p" and not re.match(r"\d", abertura[0][1]) else 0
        blocos_simples(doc, abertura[:quando])
        if figura:
            figura()
        resto = [("", abertura[quando:])] + list(partes.items())
        for titulo, conteudo in resto:
            if titulo in (EXPERIMENTE, ERRADO):
                frases = [f for t, v in conteudo for f in (v if t == "lista" else [" · ".join(c) for c in v] if t == "tabela" else [v])]
                doc.quadro(titulo, frases, claro if titulo == EXPERIMENTE else "F5F6F8")
                continue
            if titulo:
                doc.titulo(titulo, 3)
            for n, (tipo, valor) in enumerate(conteudo):
                passo = tipo == "p" and re.match(r"(\d{1,2})[.)]\s+(.*)", valor, re.S)
                if passo:
                    doc.passo(passo[1], passo[2], not re.match(r"\d{1,2}[.)]", str((conteudo + [("", "")])[n + 1][1])))
                elif tipo == "tabela" and "[icone:" in str(valor):
                    doc.tabela(valor, [1, 6])
                else:
                    blocos_simples(doc, [(tipo, valor)])

    doc.titulo("Como usar o relatório", 1)
    doc.titulo("Navegar e filtrar", 2)
    guia = _guia(relatorio, paginas) if assuntos else None

    def tela_guia():
        nome, tela, pontos = guia
        doc.figura(_figura(captura_de(nome, capturas), (0, 0, *tela), tela, pontos, doc.cor, altura_maxima=5200),
                   f"Tela da página {nome} com o menu, os filtros e o botão Limpar filtros numerados", 5200)
    corpo(texto["Navegar e filtrar"], tela_guia if guia else None)
    if len(filtros) > 2 and len({linha[1] for linha in filtros[1:]}) == 1:
        doc.paragrafo(f"Todos os filtros valem nestas páginas: {filtros[1][1]}.")
    elif len(filtros) > 1:
        doc.tabela(filtros, [1, 2])
    for a in assuntos:
        if a["id"] == "consulta":
            doc.titulo(a["secao"], 1)
            blocos_simples(doc, texto[a["secao"]])
            continue
        doc.titulo(a["secao"][len(PREFIXO):], 2, True)

        def recorte(a=a):
            dica = captura_de(a["dica"], capturas) if a.get("dica") else None
            doc.figura(_figura(captura_de(a["pagina"], capturas), a["caixa"], a["tela"], a["pontos"], doc.cor, dica),
                       f"{a['visual'] or 'Quadro'}, na página {a['pagina']}, com os pontos do passo a passo", ALTURA_FIGURA)
        corpo(texto[a["secao"]], recorte if a["pagina"] and a["caixa"][2] else None)
