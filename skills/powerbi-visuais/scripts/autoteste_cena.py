#!/usr/bin/env python3
"""Autoteste de cena.py, icones.py e icones_cena.py, sem navegador (roda no CI)."""
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import cena  # noqa: E402
import icones  # noqa: E402
import icones_cena  # noqa: E402

feitos = 0


def conferir(nome, condicao):
    global feitos
    feitos += 1
    if not condicao:
        print("FALHOU:", nome)
        sys.exit(1)


def cadeias(dax):
    """Conteúdo das cadeias DAX que entram na data URI."""
    return [m.replace('""', '"') for m in re.findall(r'"((?:[^"]|"")*)"', dax.split("RETURN", 1)[1])]


tema = cena.Tema("#7548d6", "#132845")
for sujeito in cena.SUJEITOS:
    for cenario in cena.CENARIOS:
        c = cena.Cena('Peso & <entrega> "100%" #1', "Subtítulo 50% #2", "Chamada", "legenda", "[Medida]", sujeito, cenario,
                      nota='FORMAT ( [N], "0" ) & " itens"', exemplo=1.364, exemplo_nota="<x> & y")
        cena.conferir(c, tema)
        conferir(f"xml {sujeito}/{cenario}", True)
        dax = c.dax(tema)
        conferir(f"tamanho {sujeito}/{cenario}", len(dax) < cena.LIMITE_DAX)
        partes = [p for p in cadeias(dax)[1:] if "<" in p and ">" in p]
        conferir(f"sem # solto {sujeito}/{cenario}", not any("#" in p for p in partes))
        conferir(f"sem % solto {sujeito}/{cenario}", not any(re.search(r"%(?![0-9A-F]{2})", p) for p in partes))
        conferir(f"nota escapada {sujeito}", dax.index('"%", "%25"') < dax.index('"&", "&amp;"'))
        conferir(f"estado vazio {sujeito}", "Sem dados para este recorte" in dax and "ISBLANK ( vP )" in dax)

c = cena.Cena("T", "S", "C", "l", "[M]", "caixas")
conferir("degrau some e aparece", cena.Degrau(0.5).previa(0.49) == "0" and cena.Degrau(0.5).previa(0.5) == "1")
conferir("ligado limita a 100%", cena.Ligado(200, 10).previa(2.2) == "210" and cena.Ligado(200).previa(-1) == "0")
conferir("número real acima de 100%", "136,4%" in c.svg(tema, 1.364))
conferir("nada por preencher", "{{" not in c.svg(tema) and "{{" not in c.dax(tema))
ET.fromstring(c.svg(tema, "vazio"))

for ruim in ({"sujeito": "foguete"}, {"sujeito": "caixas", "cenario": "lua"}):
    try:
        cena.Cena("T", "S", "C", "l", "[M]", **ruim)
        conferir("recusa " + str(ruim), False)
    except ValueError:
        conferir("recusa", True)

with tempfile.TemporaryDirectory() as tmp:
    r = cena.exemplo(tmp, foto=False)
    t = (pathlib.Path(tmp) / "medidas.tmdl").read_text(encoding="utf-8")
    conferir("uma imagem e uma leitura por cena", t.count("dataCategory: ImageUrl") == r["cenas"]
             and t.count("measure 'Leitura ") == r["cenas"])
    conferir("toda medida de texto sai com formatString @", t.count("formatString: @") == 2 * r["cenas"])
    conferir("folha de prévia", (pathlib.Path(tmp) / "previa.html").read_text(encoding="utf-8").count("<img") == r["cenas"])
    for nome in icones.DESENHOS:
        ET.fromstring(icones.svg(nome, "#123456"))
    conferir("ícones são XML", len(icones.DESENHOS) >= 16)
    for pares, cor in (({"ícone": "moeda"}, "#123456"), ({"a": "nada"}, "#123456"), ({"a": "moeda"}, "red")):
        try:
            icones.gerar(tmp, pares, cor, foto=False)
            conferir("recusa ícone", False)
        except ValueError:
            conferir("recusa ícone", True)

# ícones coloridos: todo desenho e todo selo são XML, seguem o tema e não se repetem
nomes_i = icones_cena.desenhos("#071D41", "#FF8C42")
conferir("kit colorido completo", len(nomes_i) >= 170)
for i, nome in enumerate(nomes_i):
    ET.fromstring(icones_cena.svg(nome, "#071D41", "#FF8C42", i))
for sel in icones_cena.SELOS:
    ET.fromstring(icones_cena.svg("pessoa+" + sel, "#071D41", "#FF8C42"))
conferir("ícone segue as cores do tema", "#123456" in icones_cena.svg("moeda", "#123456", "#FF8C42")
         and icones_cena.svg("carrinho", "#071D41", "#FF8C42") != icones_cena.svg("carrinho", "#071D41", "#7548D6"))
vistos = {}
for nome in nomes_i:
    vistos.setdefault(nomes_i[nome], []).append(nome)
conferir("desenho igual com dois nomes: %s" % [v for v in vistos.values() if len(v) > 1], all(len(v) == 1 for v in vistos.values()))
with tempfile.TemporaryDirectory() as tmp:
    t_json = pathlib.Path(tmp) / "Tema.json"
    t_json.write_text(json.dumps({"dataColors": ["#071D41", "#1E88E5", "#FF8C42"], "tableAccent": "#7548D6"}), encoding="utf-8")
    conferir("cores saem do Tema.json", icones_cena.cores_do_tema(t_json) == ("#071D41", "#7548D6"))
    conferir("gera a prévia", icones_cena.gerar(tmp, {"a": "moeda", "b": "pessoa+ok"}, "#071D41", "#FF8C42", foto=False)["icones"] == 2
             and (pathlib.Path(tmp) / "previa.html").exists())
    for pares, cor in (({"ícone": "moeda"}, "#071D41"), ({"a": "nada"}, "#071D41"), ({"a": "pessoa+nada"}, "#071D41"),
                       ({"a": "moeda"}, "red"), ({"a": "moeda", "b": "moeda"}, "#071D41")):
        try:
            icones_cena.gerar(tmp, pares, cor, "#FF8C42", foto=False)
            conferir("recusa ícone colorido " + str(pares), False)
        except ValueError:
            conferir("recusa ícone colorido", True)

with tempfile.TemporaryDirectory() as tmp:
    j = pathlib.Path(tmp) / "cenas.json"
    cenas_j = [{"titulo": "Pedidos & <atendidos>", "subtitulo": "S", "chamada": "C", "legenda": "l", "valor": "[M]",
                "sujeito": "moedas", "cenario": "praca"}]

    def cli(dados):
        j.write_text(json.dumps(dados), encoding="utf-8")
        return subprocess.run([sys.executable, str(pathlib.Path(__file__).parent / "cena.py"), "--cenas", str(j),
                               "--saida", str(pathlib.Path(tmp) / "s"), "--sem-foto"], capture_output=True, text=True)

    r = cli({"tema": {"destaque": "#336699", "navy": "#001133"}, "cenas": cenas_j})
    conferir("linha de comando gera", r.returncode == 0)
    nome = json.loads(r.stdout)["medidas"][0]["cena"]
    conferir("devolve o nome exato da medida", "measure '%s'" % nome in
             (pathlib.Path(tmp) / "s" / "medidas.tmdl").read_text(encoding="utf-8"))
    conferir("sem cores recusa", cli({"cenas": cenas_j}).returncode == 2)
    conferir("campo errado recusa", cli({"tema": {"destaque": "#336699", "navy": "#001133"},
                                         "cenas": [{"titulo": "x"}]}).returncode == 2)

# largura e altura por cena: o visual `image` usa Fit, então o desenho precisa ter a proporção do espaço
with tempfile.TemporaryDirectory() as tmp:
    base = dict(titulo="T", subtitulo="S", chamada="C", legenda="l", valor="[M]", sujeito="moedas", cenario="praca")
    t = cena.Tema("#336699", "#001133")
    for l, a in ((728, 360), (752, 392), (760, 464), (936, 376), (1888, 160 + 200), (536, 344), (504, 304), (504, 368), (464, 264)):
        c = cena.Cena(**base, largura=l, altura=a)
        cena.conferir(c, t)
        raiz = ET.fromstring(c.svg(t))
        conferir("svg %dx%d tem o tamanho pedido" % (l, a), (raiz.get("width"), raiz.get("height")) == (str(l), str(a))
                 and raiz.get("viewBox") == "0 0 %d %d" % (l, a))
        conferir("dax %dx%d cabe no limite" % (l, a), len(c.dax(t)) < cena.LIMITE_DAX)
        topo = [(e.get("x"), e.get("y"), e.get("font-size")) for e in raiz.iter("{http://www.w3.org/2000/svg}text")][:2]
        conferir("título e subtítulo de %dx%d em x=17, 20 e 16 px" % (l, a), topo == [("17", "36", "20"), ("17", "60", "16")])
    conferir("tamanho padrão não muda", ET.fromstring(cena.Cena(**base).svg(t)).get("width") == "728")
    for l, a in ((460, 300), (504, 260), (2000, 360), (728, 1200)):
        try:
            cena.Cena(**base, largura=l, altura=a)
            conferir("recusa %dx%d" % (l, a), False)
        except ValueError:
            conferir("recusa %dx%d" % (l, a), True)
    conferir("globais voltam ao normal", cena.QUADRO_A == 266)
    j2 = pathlib.Path(tmp) / "c.json"
    j2.write_text(json.dumps({"tema": {"destaque": "#336699", "navy": "#001133"}, "cenas": [dict(base, largura=760, altura=456)]}), encoding="utf-8")
    r2 = cena.de_json(j2, pathlib.Path(tmp) / "o", foto=False)
    conferir("json aceita largura e altura", "width='760' height='456'" in (pathlib.Path(tmp) / "o" / "01.svg").read_text(encoding="utf-8"))

# 2.49.0: título e subtítulo seguem o tema (fonte, tamanho e cor do gráfico)
tema_t = cena.Tema(destaque="#336699", navy="#001133", fonte="Georgia", titulo_px=24, subtitulo_px=18, cor_titulo="#101010", cor_subtitulo="#707070")
svg_t = ET.fromstring(cena.Cena(**base).svg(tema_t))
txt = list(svg_t.iter("{http://www.w3.org/2000/svg}text"))[:2]
conferir("tema com 24 e 18 px: tamanho, linha de base, cor e fonte do título e do subtítulo",
         [(e.get("font-size"), e.get("y"), e.get("fill")) for e in txt] == [("24", "40", "#101010"), ("18", "67", "#707070")] and svg_t.get("font-family") == "Georgia")
padrao = [(e.get("font-size"), e.get("y"), e.get("fill")) for e in list(ET.fromstring(cena.Cena(**base).svg(cena.Tema())).iter("{http://www.w3.org/2000/svg}text"))[:2]]
conferir("sem tema, o padrão é 20 e 16 px com as cores do tema base (#242424 e #616161)", padrao == [("20", "36", "#242424"), ("16", "60", "#616161")])
for bad in (dict(titulo_px=40), dict(subtitulo_px=4), dict(cor_titulo="azul")):
    try:
        cena.Tema(**bad); conferir("recusa %s" % bad, False)
    except ValueError:
        conferir("recusa %s" % bad, True)
tmp = tempfile.mkdtemp()
jt = pathlib.Path(tmp) / "tema.json"; jb = pathlib.Path(tmp) / "base.json"
jt.write_text(json.dumps({"textClasses": {"title": {"fontFace": "Segoe UI", "fontSize": 22}}, "visualStyles": {"*": {"*": {"subTitle": [{"fontSize": 14}]}}}}), encoding="utf-8")
jb.write_text(json.dumps({"foreground": "#242424", "foregroundNeutralSecondary": "#616161", "visualStyles": {"*": {"*": {"subTitle": [{"fontSize": 12}]}}}}), encoding="utf-8")
conferir("tipografia_do_tema lê fonte, 22 px, 14 pt (19 px) e as cores do tema base",
         cena.tipografia_do_tema(jt, jb) == {"fonte": "Segoe UI", "titulo_px": 22, "subtitulo_px": 19, "cor_titulo": "#242424", "cor_subtitulo": "#616161"})
conferir("tipografia_do_tema sem o subtítulo no tema usa o do tema base (12 pt = 16 px)",
         cena.tipografia_do_tema(jb, jb).get("subtitulo_px") == 16)

print(f"Autoteste aprovado: {feitos} casos")
