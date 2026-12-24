#!/usr/bin/env python3
"""Passeio guiado numa página de relatório Power BI (PBIP/PBIR): propõe os passos e monta tudo.

Uso:
    python passeio.py propor <Projeto.pbip | Projeto.Report> --pagina "Visão Geral" [-o ficha.json]
    python passeio.py montar <Projeto.pbip | Projeto.Report> --ficha ficha.json [--fontes <pasta com Poppins>]
    python passeio.py ver <Projeto.pbip> --pagina "Visão Geral" --passo 1 --copia <pasta nova>

`propor` lê a página e sugere os passos (boas-vindas, filtros, menu, dica ao passar o mouse) com a posição real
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
MAX_PASSOS = 8

TEXTOS = {
    "pt-BR": dict(voltar="Voltar", proximo="Próximo", pular="Pular", comecar="Começar", concluir="Concluir", passo="Passo {i} de {n}",
                  guiado="Passeio guiado", entrada="Como usar",
                  boas_vindas=("Bem-vindo", "Um passeio de um minuto mostra onde filtrar, como navegar e como ver o detalhe de cada item."),
                  filtros=("Filtros", "Recorte por período e pelos demais campos. Aplicar confirma a escolha e Limpar volta à visão completa."),
                  menu=("Menu das páginas", "Cada página responde a uma pergunta. Use o menu para passar de uma para a outra."),
                  dica=("Detalhe ao passar o mouse", "Passe o mouse sobre um item do gráfico: a dica mostra o resumo dele sem sair da página."),
                  interacao=("Visuais que não mudam com o filtro", "Alguns visuais ignoram de propósito um filtro ou outro gráfico. Passe o mouse no ícone de ajuda do cabeçalho para ver qual."),
                  drill=("Detalhar por níveis", "Passe o mouse no visual: a seta para cima sobe um nível, a seta para baixo liga o modo detalhar e o garfo expande todos os itens."),
                  drill2=("Detalhar por níveis", "Seta para cima sobe um nível, seta para baixo liga o modo detalhar e o garfo expande todos. Com linha e coluna, o seletor Linha/Coluna escolhe qual nível mexer."),
                  alt_entrada="abre um passeio guiado por esta página", tip_entrada="Abrir o passeio guiado por esta página",
                  tip_prox="Próximo passo", tip_prev="Passo anterior", tip_pular="Pular o passeio", tip_comecar="Começar o passeio", tip_concluir="Concluir o passeio"),
    "en-US": dict(voltar="Back", proximo="Next", pular="Skip", comecar="Start", concluir="Done", passo="Step {i} of {n}",
                  guiado="Guided tour", entrada="How to use",
                  boas_vindas=("Welcome", "A one-minute tour shows where to filter, how to navigate and how to see the detail of each item."),
                  filtros=("Filters", "Slice by period and the other fields. Apply confirms your choice and Clear returns to the full view."),
                  menu=("Page menu", "Each page answers one question. Use the menu to move from one to the next."),
                  dica=("Detail on hover", "Hover over an item in the chart: the tooltip shows its summary without leaving the page."),
                  interacao=("Visuals that ignore a filter", "Some visuals deliberately ignore a filter or another chart. Hover the help icon in the visual header to see which one."),
                  drill=("Drill by levels", "Hover the visual: the up arrow goes up one level, the down arrow turns on drill mode and the fork expands every item."),
                  drill2=("Drill by levels", "Up arrow goes up a level, down arrow turns on drill mode and the fork expands all. With rows and columns, the Row/Column selector picks which level to move."),
                  alt_entrada="opens a guided tour of this page", tip_entrada="Open the guided tour of this page",
                  tip_prox="Next step", tip_prev="Previous step", tip_pular="Skip the tour", tip_comecar="Start the tour", tip_concluir="Finish the tour"),
}
TEXTOS["es-ES"] = dict(TEXTOS["en-US"], voltar="Atrás", proximo="Siguiente", pular="Omitir", comecar="Empezar", concluir="Terminar",
                       passo="Paso {i} de {n}", guiado="Recorrido guiado", entrada="Cómo usar")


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
    return [pos["x"], pos["y"], pos["width"], pos["height"]]


def propor(rel, pagina, idioma):
    pasta, pj = achar_pagina(rel, pagina)
    if (pj.get("width"), pj.get("height")) != (1920, 1080):
        sys.exit("O passeio só trata página de 1920x1080 (padrão do plugin).")
    T = TEXTOS.get(idioma, TEXTOS["pt-BR"]); vs = visuais(pasta)
    visiveis = [(d, p) for d, p in vs if not d.get("isHidden")]
    passos = [dict(titulo=T["boas_vindas"][0], corpo=T["boas_vindas"][1], alvo=None, cartao="centro")]
    seg = [caixa(p) for d, p in visiveis if d.get("visual", {}).get("visualType") == "slicer"]
    entrada = None
    if seg:
        u = uniao(seg)
        if u[0] <= 64 and u[0] + u[2] <= 360:
            passos.append(dict(titulo=T["filtros"][0], corpo=T["filtros"][1], alvo=[16, 128, 344, 936], cartao="direita"))
            entrada = dict(x=40, y=1016, nota="pé da barra lateral de filtros (padrão do Builder)")
        else:
            passos.append(dict(titulo=T["filtros"][0], corpo=T["filtros"][1], alvo=uniao(seg, 16), cartao="abaixo" if u[1] < 400 else "acima"))
    nav = [caixa(p) for d, p in visiveis if d.get("visual", {}).get("visualType") == "pageNavigator"]
    if nav:
        passos.append(dict(titulo=T["menu"][0], corpo=T["menu"][1], alvo=uniao(nav), cartao="abaixo"))
    dicas = [caixa(p) for d, p in visiveis
             if ((d.get("visual", {}).get("visualContainerObjects", {}).get("visualTooltip") or [{}])[0].get("properties", {}).get("show", {})
                 .get("expr", {}).get("Literal", {}).get("Value")) == "true"]
    if dicas:
        u = uniao(dicas)
        passos.append(dict(titulo=T["dica"][0], corpo=T["dica"][1], alvo=u, cartao="acima" if u[1] > 420 else "abaixo"))
    # interação editada: visual que ignora (NoFilter) uma segmentação ou outro visual da página
    nomes = {d.get("name"): caixa(p) for d, p in visiveis}
    alvos = [nomes[i["target"]] for i in (pj.get("visualInteractions") or []) if i.get("type") == "NoFilter" and i.get("target") in nomes]
    if alvos:
        u = uniao(alvos, 8)
        passos.append(dict(titulo=T["interacao"][0], corpo=T["interacao"][1], alvo=u, cartao="acima" if u[1] > 420 else "abaixo"))
    # drill: matriz ou gráfico com mais de um nível no mesmo eixo (ou linha)
    niveis = []
    for d, p in visiveis:
        v = d.get("visual", {}); papeis = v.get("query", {}).get("queryState", {})
        if v.get("visualType") in ("slicer", "cardVisual", "tableEx", "textbox", "image", "pageNavigator", "actionButton"):
            continue
        if any(len(papeis.get(r, {}).get("projections", [])) > 1 for r in ("Category", "Axis", "Rows", "Columns")):
            niveis.append(caixa(p) + [all(len(papeis.get(r, {}).get("projections", [])) > 1 for r in ("Rows", "Columns"))])
    if niveis:
        niveis.sort(key=lambda c: (c[1], c[0]))
        u = uniao([niveis[0][:4]], 8)
        passos.append(dict(titulo=T["drill"][0], corpo=T["drill2" if niveis[0][4] else "drill"][1], alvo=u, cartao="acima" if u[1] > 420 else "abaixo"))
    return dict(pagina=pj.get("displayName", pasta.name), idioma=idioma, entrada=entrada or dict(x=40, y=1016, nota="escolha um lugar livre"), passos=passos,
                _leia="Revise titulo e corpo de cada passo (até 4 linhas de 55 caracteres), o alvo [x,y,largura,altura] e o cartao (direita|abaixo|acima|centro).")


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

    def icone(d, k, cx, cy, sz, sc, wd=1.8):
        u = sz / 2 * sc; x, y = cx * sc, cy * sc; w = int(wd * sc); c = NAVY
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

    def botao(img, x, y, w, h, texto, ico, sc, fill=WHITE, lado="left", fs=16):
        d = ImageDraw.Draw(img); rr(d, (x, y, x + w, y + h), 8, sc=sc, fill=fill + (255,), outline=NAVY + (255,), width=int(1.5 * sc))
        f = F("SemiBold", fs, sc); tw = d.textlength(texto, font=f) / sc; isz = fs + 2; gap = 8; sx = x + (w - (tw + gap + isz)) / 2
        if lado == "left": ix, tx = sx + isz / 2, sx + isz + gap
        else: tx, ix = sx, sx + tw + gap + isz / 2
        d.text((tx * sc, (y + h / 2) * sc), texto, font=f, fill=NAVY, anchor="lm"); icone(d, ico, ix, y + h / 2, isz, sc)

    passos = ficha["passos"]; n = len(passos); CW = 560; layout = []
    for i, st in enumerate(passos):
        tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10))); linhas = envolver(st["corpo"], F("Regular", 16), CW - 64, tmp)
        if len(linhas) > 4: print(f"AVISO: o texto do passo {i} tem {len(linhas)} linhas; encurte para até 4.", file=sys.stderr)
        CH = g8(128 + len(linhas) * 26 + 24 + 72)
        alvo = st.get("alvo"); modo = st.get("cartao", "centro")
        if not alvo or modo == "centro": cx, cy = (1920 - CW) // 2, (1080 - CH) // 2
        else:
            x, y, w, h = alvo
            if modo == "direita": cx, cy = x + w + 40, y + h // 2 - CH // 2
            elif modo == "abaixo": cx, cy = x + w // 2 - CW // 2, y + h + 72
            else: cx, cy = x + w // 2 - CW // 2, y - CH - 72
        cx = g8(min(max(cx, 16), 1920 - 16 - CW)); cy = g8(min(max(cy, 16), 1080 - 16 - CH))
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dim = Image.new("RGBA", (W, H), NAVY + (165,))
        if alvo:
            m = Image.new("L", (W, H), 255); rr(ImageDraw.Draw(m), (alvo[0] - 6, alvo[1] - 6, alvo[0] + alvo[2] + 6, alvo[1] + alvo[3] + 6), 24, fill=0)
            dim.putalpha(m.point(lambda v: int(v * 165 / 255)))
        img.alpha_composite(dim); d = ImageDraw.Draw(img)
        if alvo: rr(d, (alvo[0] - 6, alvo[1] - 6, alvo[0] + alvo[2] + 6, alvo[1] + alvo[3] + 6), 24, outline=WHITE + (255,), width=4 * S)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rr(ImageDraw.Draw(sh), (cx, cy + 8, cx + CW, cy + CH + 8), 24, fill=(0, 0, 0, 120))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16 * S))); d = ImageDraw.Draw(img)
        rr(d, (cx, cy, cx + CW, cy + CH), 24, fill=WHITE + (255,)); px = cx + 32
        chip = T["guiado"] if i == 0 else T["passo"].format(i=i, n=n - 1); fc = F("SemiBold", 14)
        rr(d, (px, cy + 32, px + d.textlength(chip, font=fc) / S + 24, cy + 60), 14, fill=TINT + (255,)); d.text(((px + 12) * S, (cy + 46) * S), chip, font=fc, fill=TEAL, anchor="lm")
        ft = F("Bold", 24); d.text((px * S, (cy + 92) * S), st["titulo"], font=ft, fill=NAVY, anchor="ls")
        tw = d.textlength(st["titulo"], font=ft) / S; wy = cy + 104
        d.line([((px + k / 2) * S, (wy + 2.2 * math.sin(k / 12.0)) * S) for k in range(0, int(min(tw, 200)) * 2 + 1)], fill=TEAL + (255,), width=3 * S, joint="curve")
        for k, l in enumerate(linhas): d.text((px * S, (cy + 128 + k * 26) * S), l, font=F("Regular", 16), fill=NAVY, anchor="lt")
        by = cy + CH - 72; hits = {}; nx = cx + CW - 32 - 136
        rot = (T["comecar"], "next", "right") if i == 0 else ((T["concluir"], "check", "left") if i == n - 1 else (T["proximo"], "next", "right"))
        botao(img, nx, by, 136, 40, rot[0], rot[1], S, fill=TINT, lado=rot[2]); hits["nxt"] = [nx, by, 136, 40]
        if i > 0: botao(img, nx - 144, by, 136, 40, T["voltar"], "prev", S); hits["prev"] = [nx - 144, by, 136, 40]
        if i < n - 1: botao(img, px, by, 104, 40, T["pular"], "x", S); hits["skip"] = [px, by, 104, 40]
        d = ImageDraw.Draw(img)
        if alvo:
            x, y, w, h = alvo
            if modo == "direita": p0, p1 = (cx, cy + CH * .4), (x + w + 14, cy + CH * .4)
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
def montar(rel, ficha, fontes):
    pasta, pj = achar_pagina(rel, ficha["pagina"]); pid = pasta.name
    if (pj.get("width"), pj.get("height")) != (1920, 1080): sys.exit("O passeio só trata página de 1920x1080.")
    passos = ficha["passos"]; n = len(passos)
    if not 2 <= n <= MAX_PASSOS: sys.exit(f"Use de 2 a {MAX_PASSOS} passos (boas-vindas incluída).")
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
    tip = lambda i, k: (T["tip_concluir"] if i == n - 1 else T["tip_comecar"] if i == 0 else T["tip_prox"]) if k == "nxt" else (T["tip_prev"] if k == "prev" else T["tip_pular"])
    alvos = []
    def filho(nome, pos, visual, zi):
        gravar(V / nome / "visual.json", {"$schema": SCH_VISUAL, "name": nome, "position": {**pos, "z": zi, "tabOrder": zi}, "visual": visual, "isHidden": True})
    zi = z + 200
    for i, st in enumerate(passos):
        zi += 100
        alt = f"{T['guiado']}, {st['titulo']}: {st['corpo']}"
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
    titulos = {"fechado": "Passeio – fechado", **{i: f"Passeio – {i} {passos[i]['titulo']}" if i else "Passeio – boas-vindas" for i in range(n)}}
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
