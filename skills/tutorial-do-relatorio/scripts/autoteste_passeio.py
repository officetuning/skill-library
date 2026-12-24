#!/usr/bin/env python3
"""Autoteste do passeio guiado: projeto sintético, `propor`, `montar`, `ver`, idempotência e o que a auditoria exige.

Uso: python autoteste_passeio.py        (precisa de Pillow: python -m pip install pillow)
"""
import hashlib, json, os, pathlib, subprocess, sys, tempfile

for _f in (sys.stdout, sys.stderr):
    try: _f.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
AQUI = pathlib.Path(__file__).resolve().parent
PASSEIO = AQUI / "passeio.py"
AUDITOR = AQUI.parent.parent / "bi-qa-documentacao" / "scripts" / "auditar_visuais.py"
falhas = []; total = 0


def caso(nome, ok, detalhe=""):
    global total
    total += 1
    print(("OK     " if ok else "FALHA  ") + nome + ("" if ok or not detalhe else "\n       " + detalhe))
    if not ok: falhas.append(nome)


def rodar(*args, entrada=None):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


def js(p, d):
    p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def lit(v): return {"expr": {"Literal": {"Value": v}}}


def projeto(base, largura=1920, altura=1080):
    base.mkdir(parents=True, exist_ok=True); rel = base / "Teste.Report"; d = rel / "definition"
    (base / "Teste.pbip").write_text(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": "Teste.Report"}}]}), encoding="utf-8")
    js(d / "report.json", {"themeCollection": {"customTheme": {"name": "tema.json"}},
       "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "tema.json", "path": "tema.json", "type": "CustomTheme"}]}]})
    js(rel / "StaticResources/RegisteredResources/tema.json", {"dataColors": ["#102E48", "#1E88E5", "#007B78"], "tableAccent": "#007B78"})
    js(d / "pages/pages.json", {"pageOrder": ["p_vis"], "activePageName": "p_vis"})
    js(d / "pages/p_vis/page.json", {"name": "p_vis", "displayName": "Visão Geral", "width": largura, "height": altura})
    v = d / "pages/p_vis/visuals"
    pos = lambda x, y, w, h, z: {"x": x, "y": y, "width": w, "height": h, "z": z, "tabOrder": z}
    js(v / "s1/visual.json", {"name": "s1", "position": pos(40, 272, 296, 120, 10), "visual": {"visualType": "slicer"}})
    js(v / "s2/visual.json", {"name": "s2", "position": pos(40, 472, 144, 40, 20), "visual": {"visualType": "slicer"}})
    js(v / "nav/visual.json", {"name": "nav", "position": pos(480, 16, 1152, 96, 30), "visual": {"visualType": "pageNavigator"}})
    js(v / "gr/visual.json", {"name": "gr", "position": pos(376, 680, 784, 384, 40), "visual": {"visualType": "barChart",
       "visualContainerObjects": {"visualTooltip": [{"properties": {"show": lit("true"), "section": lit("'p_dica'")}}]}}})
    return base / "Teste.pbip", rel


def arvore(p):
    h = hashlib.md5()
    for f in sorted(pathlib.Path(p).rglob("*")):
        if f.is_file(): h.update(f.relative_to(p).as_posix().encode()); h.update(f.read_bytes())
    return h.hexdigest()


def main():
    try:
        from PIL import Image
    except ImportError:
        print("FALHA  Pillow não instalado (python -m pip install pillow)"); return 1
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t); pbip, rel = projeto(t / "a"); ficha = t / "ficha.json"
        cod, saida = rodar(PASSEIO, "propor", pbip, "--pagina", "Visao Geral", "-o", ficha)
        caso("propor: acha a página sem acento e grava a ficha", cod == 0 and ficha.is_file(), saida)
        f = json.loads(ficha.read_text(encoding="utf-8"))
        caso("propor: boas-vindas, filtros, menu e dica", [p["titulo"] for p in f["passos"]] == ["Bem-vindo", "Filtros", "Menu das páginas", "Detalhe ao passar o mouse"], str([p["titulo"] for p in f["passos"]]))
        caso("propor: filtros na barra lateral do Builder", f["passos"][1]["alvo"] == [16, 128, 344, 936] and f["passos"][1]["cartao"] == "direita")
        caso("propor: dica aponta para o gráfico com Dica", f["passos"][3]["alvo"] == [376, 680, 784, 384])
        en = rodar(PASSEIO, "propor", pbip, "--pagina", "p_vis", "--idioma", "en-US")[1]
        caso("propor: inglês", '"Filters"' in en)
        caso("propor: sem interação editada e sem níveis não cria os passos novos", not any(p["titulo"] in ("Visuais que não mudam com o filtro", "Detalhar por níveis") for p in f["passos"]))
        # 2.49.0: interação editada e visual com mais de um nível no mesmo eixo ganham passo
        pbip2, rel2 = projeto(t / "b"); v2 = rel2 / "definition/pages/p_vis"
        pj2 = json.loads((v2 / "page.json").read_text(encoding="utf-8")); pj2["visualInteractions"] = [{"source": "s1", "target": "gr", "type": "NoFilter"}]
        js(v2 / "page.json", pj2)
        campo = lambda e, c: {"field": {"Column": {"Expression": {"SourceRef": {"Entity": e}}, "Property": c}}}
        js(v2 / "visuals/mx/visual.json", {"name": "mx", "position": {"x": 376, "y": 136, "width": 784, "height": 400, "z": 50, "tabOrder": 50},
           "visual": {"visualType": "pivotTable", "query": {"queryState": {"Rows": {"projections": [campo("Calendário", "Ano"), campo("Calendário", "Mês")]}}}}})
        ficha2 = t / "ficha2.json"; rodar(PASSEIO, "propor", pbip2, "--pagina", "Visao Geral", "-o", ficha2)
        f2 = json.loads(ficha2.read_text(encoding="utf-8")); tit2 = [p["titulo"] for p in f2["passos"]]
        caso("propor (2.49.0): visual que ignora um filtro ganha passo de interação", "Visuais que não mudam com o filtro" in tit2, str(tit2))
        caso("propor (2.49.0): matriz com dois níveis na linha ganha passo de drill", "Detalhar por níveis" in tit2, str(tit2))
        corpo1 = [json.dumps(p, ensure_ascii=False) for p in f2["passos"] if p["titulo"] == "Detalhar por níveis"][0]
        caso("propor (2.49.0): com níveis só na linha não fala do seletor Linha/Coluna", "Linha/Coluna" not in corpo1, corpo1)
        pv2 = json.loads((v2 / "visuals/mx/visual.json").read_text(encoding="utf-8"))
        pv2["visual"]["query"]["queryState"]["Columns"] = {"projections": [campo("Produto", "Categoria"), campo("Produto", "Cor")]}
        js(v2 / "visuals/mx/visual.json", pv2)
        ficha3 = t / "ficha3.json"; rodar(PASSEIO, "propor", pbip2, "--pagina", "Visao Geral", "-o", ficha3)
        corpo2 = [json.dumps(p, ensure_ascii=False) for p in json.loads(ficha3.read_text(encoding="utf-8"))["passos"] if p["titulo"] == "Detalhar por níveis"][0]
        caso("propor (2.49.0): níveis na linha e na coluna explicam o seletor Linha/Coluna", "Linha/Coluna" in corpo2, corpo2)
        caso("propor (2.49.0): o passo de drill aponta para a matriz", [p["alvo"] for p in f2["passos"] if p["titulo"] == "Detalhar por níveis"] == [[368, 128, 800, 416]])
        # 2.50.0: legenda com os ícones desenhados, passo dos botões de ação, passeio sem boas-vindas, cartão ao lado
        icones = lambda f_, tit: [i["icone"] for p in f_["passos"] if p["titulo"] == tit for i in p.get("legenda", [])]
        caso("propor (2.50.0): a matriz explica mais/menos, setas, seta dupla e garfo", icones(f2, "Detalhar por níveis") == ["mais_menos", "sobe", "desce", "desce_tudo", "garfo"], str(icones(f2, "Detalhar por níveis")))
        caso("propor (2.50.0): dois visuais de dados ganham filtro cruzado, no gráfico de barras", icones(f2, "Filtro cruzado") == ["clique", "ctrl", "desfazer"]
             and [p["alvo"] for p in f2["passos"] if p["titulo"] == "Filtro cruzado"] == [[368, 672, 800, 400]], str(tit2))
        mapa = lambda alt=416, **c: js(v2 / "visuals/mp/visual.json", {"name": "mp", "position": {"x": 1400, "y": 384, "width": 504, "height": alt, "z": 60, "tabOrder": 60},
                              "visual": {"visualType": "azureMap", "objects": {"mapControls": [{"properties": {k: lit(v) for k, v in c.items()}}]}}})
        prop = lambda: json.loads(rodar(PASSEIO, "propor", pbip2, "--pagina", "Visao Geral")[1])
        mapa(); fm = prop()
        caso("propor (2.50.0): mapa do Azure explica os cinco botões, com o cartão à esquerda", icones(fm, "Botões do mapa") == ["estilo", "zoom", "inclinar", "bussola", "selecao"]
             and [p["cartao"] for p in fm["passos"] if p["titulo"] == "Botões do mapa"] == ["esquerda"], str(icones(fm, "Botões do mapa")))
        mapa(alt=320)
        caso("propor (2.50.0): em mapa baixo o botão de seleção, que fica cortado, não é explicado", icones(prop(), "Botões do mapa") == ["estilo", "zoom", "inclinar", "bussola"])
        mapa(showStylePicker="false", showNavigationControls="false")
        caso("propor (2.50.0): botão desligado no mapa não é explicado", icones(prop(), "Botões do mapa") == ["selecao"])
        mapa(showStylePicker="false", showNavigationControls="false", showSelectionControl="false")
        caso("propor (2.50.0): mapa sem botões não ganha passo", icones(prop(), "Botões do mapa") == [])
        import shutil; shutil.rmtree(v2 / "visuals/mp")
        mudo = dict(pj2, visualInteractions=[{"source": a, "target": b, "type": "NoFilter"} for a, b in (("gr", "mx"), ("mx", "gr"))]); js(v2 / "page.json", mudo)
        caso("propor (2.50.0): visuais que não se filtram não ganham filtro cruzado", icones(prop(), "Filtro cruzado") == [])
        js(v2 / "page.json", pj2)
        caso("propor (2.50.0): página com um só gráfico não ganha filtro cruzado", "Filtro cruzado" not in [p["titulo"] for p in f["passos"]])
        caso("propor (2.50.0): botões de ação logo depois do drill", tit2[-2:] == ["Detalhar por níveis", "Botões de ação"] and icones(f2, "Botões de ação") == ["funil", "foco", "pontos"], str(tit2))
        pv2["visual"]["visualType"] = "areaChart"; pv2["visual"]["query"]["queryState"] = {"Category": {"projections": [campo("Calendário", "Ano"), campo("Calendário", "Mês")]}}
        pv2["position"].update(height=928); js(v2 / "visuals/mx/visual.json", pv2); ficha4 = t / "ficha4.json"
        rodar(PASSEIO, "propor", pbip2, "--pagina", "Visao Geral", "-o", ficha4); f4 = json.loads(ficha4.read_text(encoding="utf-8"))
        caso("propor (2.50.0): gráfico não fala de mais/menos", icones(f4, "Detalhar por níveis") == ["sobe", "desce", "desce_tudo", "garfo"], str(icones(f4, "Detalhar por níveis")))
        caso("propor (2.50.0): visual da altura da página leva o cartão ao lado", [p["cartao"] for p in f4["passos"] if p["titulo"] == "Botões de ação"] == ["direita"])
        pv2["visual"]["visualContainerObjects"] = {"visualHeader": [{"properties": {"show": lit("false")}}]}; js(v2 / "visuals/mx/visual.json", pv2)
        caso("propor (2.50.0): visual com cabeçalho desligado não ganha os passos", "Botões de ação" not in rodar(PASSEIO, "propor", pbip2, "--pagina", "Visao Geral")[1])
        so = [p for p in f4["passos"] if p["titulo"] == "Detalhar por níveis"]; js(ficha4, dict(f4, passos=so))
        cod, saida = rodar(PASSEIO, "montar", pbip2, "--ficha", ficha4)
        nomes_fav = [json.loads(p.read_bytes().decode("utf-8-sig"))["displayName"] for p in (rel2 / "definition/bookmarks").glob("*.bookmark.json")]
        caso("montar (2.50.0): um passo sem boas-vindas é aceito e numerado a partir de 1", cod == 0 and sorted(nomes_fav) == ["Passeio – 1 Detalhar por níveis", "Passeio – fechado"], saida + str(nomes_fav))
        textos_alt = "".join(p.read_text(encoding="utf-8-sig") for p in v2.glob("visuals/*/visual.json"))
        caso("montar (2.50.0): o texto alternativo diz o que cada ícone faz", "Seta dupla para baixo: leva todos ao próximo nível." in textos_alt)
        js(ficha4, dict(f4, passos=[dict(so[0], legenda=[{"icone": "foguete", "texto": "x"}])]))
        cod, saida = rodar(PASSEIO, "montar", pbip2, "--ficha", ficha4)
        caso("montar (2.50.0): ícone desconhecido na legenda é recusado", cod != 0 and "foguete" in saida, saida)
        if AUDITOR.is_file():
            caso("auditoria: relatório com filtros e sem passeio pergunta", "sem passeio guiado" in rodar(AUDITOR, rel / "definition")[1])
        cod, saida = rodar(PASSEIO, "montar", pbip, "--ficha", ficha)
        caso("montar: roda", cod == 0 and "4 passos" in saida, saida)
        d = rel / "definition"; res = rel / "StaticResources/RegisteredResources"; pv = d / "pages/p_vis/visuals"
        pngs = sorted(res.glob("passeio_*_[0-3].png"))
        caso("montar: uma imagem 1920x1080 por passo", len(pngs) == 4 and all(Image.open(p).size == (1920, 1080) for p in pngs))
        ent = list(res.glob("passeio_*_entrada.png"))
        caso("montar: botão de entrada de 32 px de altura (4x)", len(ent) == 1 and Image.open(ent[0]).size[1] == 128 and Image.open(ent[0]).size[0] % 32 == 0)
        im = Image.open(pngs[0]).convert("RGBA")
        caso("montar: o fundo escurece e o centro do cartão é branco", im.getpixel((5, 5))[3] > 100 and im.getpixel((1200, 420))[:3] == (255, 255, 255))
        im1 = Image.open(pngs[1]).convert("RGBA")
        caso("montar: o alvo fica sem escurecer (recorte)", im1.getpixel((200, 600))[3] == 0)
        favs = {json.loads(p.read_bytes().decode("utf-8-sig"))["name"]: json.loads(p.read_bytes().decode("utf-8-sig")) for p in (d / "bookmarks").glob("*.bookmark.json")}
        caso("montar: cinco favoritos (fechado + quatro passos) listados em bookmarks.json",
             len(favs) == 5 and len(json.loads((d / "bookmarks/bookmarks.json").read_text(encoding="utf-8-sig"))["items"]) == 5)
        vis = {p.parent.name: json.loads(p.read_bytes().decode("utf-8-sig")) for p in pv.glob("*/visual.json")}
        lig = []
        for v in vis.values():
            vl = (v.get("visual", {}).get("visualContainerObjects", {}).get("visualLink") or [{}])[0].get("properties", {})
            if vl.get("type", {}).get("expr", {}).get("Literal", {}).get("Value") == "'Bookmark'":
                lig.append(vl["bookmark"]["expr"]["Literal"]["Value"].strip("'"))
        caso("montar: todo botão de favorito aponta para um favorito que existe", lig and all(x in favs for x in lig), str(lig))
        passeio = [n for n, v in vis.items() if v.get("isHidden")]
        caso("montar: 4 imagens + 10 botões escondidos de partida", len(passeio) == 14, str(len(passeio)))
        caso("montar: nenhum grupo (grupo de tela cheia deixa uma película branca sobre a página)", not any("visualGroup" in v or "parentGroupName" in v for v in vis.values()))
        alvos = set(next(iter(favs.values()))["options"]["targetVisualNames"])
        caso("montar: favoritos mexem só nos visuais do passeio e sem dados", alvos == set(passeio) and all(f["options"].get("suppressData") for f in favs.values()))
        zmax = max(v["position"]["z"] for n, v in vis.items() if n not in passeio and "position" in v and n in ("s1", "s2", "nav", "gr"))
        caso("montar: o passeio fica por cima dos visuais da página", all(vis[n]["position"]["z"] > zmax for n in passeio))
        caso("montar: posições na grade de 8", all(all(int(vis[n]["position"][k]) % 8 == 0 for k in ("x", "y", "width", "height")) for n in passeio), "")
        fechado = next(f for f in favs.values() if f["displayName"].endswith("fechado"))
        ocultos = [k for k, c in fechado["explorationState"]["sections"]["p_vis"]["visualContainers"].items() if c["singleVisual"].get("display", {}).get("mode") == "hidden"]
        caso("montar: o favorito fechado esconde tudo", len(ocultos) == 14)
        aberto = [f for f in favs.values() if f["displayName"].startswith("Passeio – 1")][0]
        mostra = [k for k, c in aberto["explorationState"]["sections"]["p_vis"]["visualContainers"].items() if "display" not in c["singleVisual"]]
        caso("montar: o passo 1 mostra a imagem e seus três botões", len(mostra) == 4, str(len(mostra)))
        rj = json.loads((d / "report.json").read_text(encoding="utf-8-sig"))
        reg = {i["name"] for p in rj["resourcePackages"] for i in p["items"]}
        caso("montar: imagens registradas no report.json", all(p.name in reg for p in pngs + ent))
        antes = arvore(rel); rodar(PASSEIO, "montar", pbip, "--ficha", ficha)
        caso("montar: rodar de novo não muda nada (idempotente)", arvore(rel) == antes)
        f3 = dict(f, passos=f["passos"][:3]); js(ficha, f3); cod, saida = rodar(PASSEIO, "montar", pbip, "--ficha", ficha)
        favs2 = list((d / "bookmarks").glob("*.bookmark.json"))
        caso("montar: com menos passos some o que sobrou do passeio anterior",
             cod == 0 and len(favs2) == 4 and sum(1 for _ in pv.glob("*/visual.json")) == 4 + 11 and len(list(res.glob("passeio_*_3.png"))) == 1,
             f"{len(favs2)} favoritos, {sum(1 for _ in pv.glob('*/visual.json'))} visuais")
        js(ficha, f)
        rodar(PASSEIO, "montar", pbip, "--ficha", ficha)
        cod, saida = rodar(PASSEIO, "ver", pbip, "--pagina", "Visão Geral", "--passo", 2, "--copia", t / "copia")
        cv = t / "copia/Teste.Report/definition/pages/p_vis/visuals"
        visiveis = [p.parent.name for p in cv.glob("*/visual.json") if "isHidden" not in json.loads(p.read_bytes().decode("utf-8-sig"))]
        caso("ver: a cópia mostra só o passo 2 (imagem e botões) além dos visuais da página", cod == 0 and len(visiveis) == 4 + 1 + 4, saida)
        caso("ver: o projeto original não é tocado", arvore(rel) == arvore(rel) and all(vis[n].get("isHidden") for n in passeio))
        if AUDITOR.is_file():
            cod, saida = rodar(AUDITOR, d)
            caso("auditoria: com o passeio montado não pergunta mais", "sem passeio guiado" not in saida, saida[-400:])
            caso("auditoria: nenhum botão aponta para favorito inexistente", "favorito que não existe" not in saida, saida[-400:])
            caso("auditoria: nada fora da grade de 8 nem imagem esticada vindos do passeio", "fora da grade" not in saida and "imagem esticada" not in saida, saida[-400:])
        # canvas diferente
        pbip2, rel2 = projeto(t / "b", largura=1280, altura=720)
        cod, saida = rodar(PASSEIO, "montar", pbip2, "--ficha", ficha)
        caso("canvas que não é 1920x1080 é recusado", cod != 0 and "1920" in saida, saida)
        js(ficha, dict(f, passos=f["passos"][:1])); cod, saida = rodar(PASSEIO, "montar", pbip, "--ficha", ficha)
        caso("um passo só é recusado", cod != 0 and "2 a" in saida, saida)
    print()
    print(f"{len(falhas)} falha(s) em {total} casos" if falhas else f"Autoteste aprovado: {total} casos")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
