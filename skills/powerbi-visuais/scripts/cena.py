#!/usr/bin/env python3
"""Cena composta em SVG para o Power BI: desenha em camadas, compila para medida DAX e gera a prévia.

Método em references/cena-composta.md. Só biblioteca padrão; a imagem da prévia usa o Edge ou o Chrome sem janela.

Uso (o agente escreve um arquivo de cenas e roda):

    from cena import Cena, Tema, gerar
    tema = Tema(destaque="#7548d6", navy="#132845")
    cenas = [Cena("Pedidos atendidos", "Parcela dos pedidos do período já atendida",
                  chamada="Atendimento", legenda="dos pedidos recebidos",
                  valor="DIVIDE ( [# Atendidos], [# Pedidos] )", nota='FORMAT ( [# Pedidos], "#,0" ) & " pedidos"',
                  cenario="galpao", sujeito="caixas", exemplo=0.7, exemplo_nota="100 pedidos")]
    gerar(cenas, tema, "Cenas")        # Cenas/previa.html, previa.png, medidas.tmdl, um .svg por cena

Sem escrever Python (qualquer assistente), com um JSON de cenas:

    python cena.py --cenas cenas.json --saida Cenas
    # {"tema": {"destaque": "#RRGGBB", "navy": "#RRGGBB"},
    #  (opcional, do tema: "fonte", "titulo_px", "subtitulo_px", "cor_titulo", "cor_subtitulo"; `--tipografia-do-tema` lê do Tema.json)
    #  "cenas": [{"titulo": "...", "subtitulo": "...", "chamada": "...", "legenda": "...", "valor": "[Medida]",
    #             "sujeito": "caixas", "cenario": "cidade", "nota": "...", "exemplo": 0.7, "exemplo_nota": "..."}]}

    python cena.py --exemplo <pasta>    # gera um exemplo de cada sujeito
"""
import argparse
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET

LARGURA, ALTURA = 728, 360          # o visual ocupa 728 x 360 na página; título e subtítulo são desenhados aqui
MIN_L, MIN_A = 464, 264             # menor cena aceita: o desenho base é reduzido (escala de 0,62 a 1) e título e subtítulo ficam em 20 e 16 px
QUADRO_L, QUADRO_A = 694, 266       # área da ilustração, a 17 px da borda (a margem do título nativo)
LIMITE_DAX = 32000
GRADE_DE_TESTE = (0, 0.01, 0.25, 0.5, 1, 1.364, 2.2)


def _misturar(cor, com, quanto):
    a = [int(cor[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(com[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join("%02x" % round(x * (1 - quanto) + y * quanto) for x, y in zip(a, b))


class Tema:
    """As cores da cena saem do tema do relatório: destaque e navy; a secundária é o contraponto quente."""

    def __init__(self, destaque="#7548d6", navy="#132845", secundaria="#ffad52", fonte="Segoe UI", titulo_px=20, subtitulo_px=16,
                 cor_titulo="#242424", cor_subtitulo="#616161"):
        # título e subtítulo da cena têm o tamanho, a fonte e a cor do título e do subtítulo do gráfico, que vêm do tema
        # (use `tipografia_do_tema` ou `--tipografia-do-tema` para ler do Tema.json em vez de digitar)
        for cor in (destaque, navy, secundaria, cor_titulo, cor_subtitulo):
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", cor):
                raise ValueError("cor precisa ser #RRGGBB: %r" % cor)
        if not (8 <= titulo_px <= 28 and 8 <= subtitulo_px <= 22):
            raise ValueError("titulo_px entre 8 e 28 e subtitulo_px entre 8 e 22 (o quadro da cena começa em y=77)")
        self.fonte, self.titulo_px, self.subtitulo_px = fonte, int(titulo_px), int(subtitulo_px)
        self.cor_titulo, self.cor_subtitulo = cor_titulo, cor_subtitulo
        self.destaque, self.navy, self.secundaria, self.branco = destaque, navy, secundaria, "#ffffff"
        self.claro = _misturar(destaque, "#ffffff", 0.4)
        self.escuro = _misturar(destaque, navy, 0.35)
        self.azul = _misturar(navy, "#6f9fd8", 0.35)
        self.neve = _misturar(destaque, "#ffffff", 0.93)


def tipografia_do_tema(tema_json, base_json=None):
    """Título e subtítulo da cena = os do gráfico, que o tema determina. Devolve os campos de `tema` do JSON de cenas.

    Fonte e tamanho do título vêm do `textClasses.title` do Tema.json; o subtítulo, do `subTitle.fontSize` (em pt, ×4/3 em px) do
    tema personalizado ou, sem ele, do tema base; as cores do título e do subtítulo são `foreground` e `foregroundNeutralSecondary`
    do tema base Fluent 2 (o que o gráfico mostra no Desktop de dezembro de 2026). Sem o tema base, ficam os padrões."""
    def ler(a):
        return json.loads(pathlib.Path(a).read_text(encoding="utf-8-sig")) if a else {}
    tema, base = ler(tema_json), ler(base_json)

    def sub_pt(d):
        try:
            return d["visualStyles"]["*"]["*"]["subTitle"][0]["fontSize"]
        except (KeyError, IndexError, TypeError):
            return None
    saida = {}
    classe = (tema.get("textClasses") or {}).get("title") or {}
    if classe.get("fontFace"):
        saida["fonte"] = classe["fontFace"]
    if classe.get("fontSize"):
        saida["titulo_px"] = int(round(classe["fontSize"]))
    pt = sub_pt(tema) or sub_pt(base)
    if pt:
        saida["subtitulo_px"] = int(round(pt * 4 / 3))
    if base.get("foreground"):
        saida["cor_titulo"] = base["foreground"]
    if base.get("foregroundNeutralSecondary"):
        saida["cor_subtitulo"] = base["foregroundNeutralSecondary"]
    return saida


# ---------------------------------------------------------------- primitivas
def g(x, y, s, corpo):
    return f"<g transform='translate({x} {y}) scale({s})'>{corpo}</g>"


def rect(x, y, w, h, cor, r=0):
    return f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='{r}' fill='{cor}'/>"


def circle(x, y, r, cor):
    return f"<circle cx='{x}' cy='{y}' r='{r}' fill='{cor}'/>"


def path(d, cor, borda="none", w=1):
    return f"<path d='{d}' fill='{cor}' stroke='{borda}' stroke-width='{w}' stroke-linejoin='round'/>"


def line(d, cor, w=1):
    return path(d, "none", cor, w)


def texto(x, y, tam, t, cor, peso=400):
    return f"<text x='{x}' y='{y}' font-size='{tam}' font-weight='{peso}' fill='{cor}'>{t}</text>"


def grad(nome, cores, vertical=True):
    paradas = "".join(f"<stop offset='{i / (len(cores) - 1):.3f}' stop-color='{c}'/>" for i, c in enumerate(cores))
    return (f"<linearGradient id='{nome}' x2='{0 if vertical else 1}' y2='{1 if vertical else 0}'>"
            f"{paradas}</linearGradient>")


def xml(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Ligado:
    """Número do desenho que acompanha o dado: base + largura x proporção (limitada a 0..1)."""

    def __init__(self, largura, base=0):
        self.largura, self.base = largura, base

    def dax(self):
        return f'FORMAT ( {self.base} + ROUND ( {self.largura} * vR, 0 ), "0", "en-US" )'

    def previa(self, r):
        return str(self.base + round(self.largura * max(0, min(1, r))))


# ---------------------------------------------------------------- camadas do cenário
def _ceu(t):
    a = rect(0, 0, QUADRO_L, QUADRO_A, "url(#ceu)") + circle(584, 62, 40, "#fff1bd") + circle(584, 62, 33, "#fff9dd")
    for x, y, s in ((310, 54, .83), (460, 29, .61), (615, 79, .7)):
        a += g(x, y, s, path("M0 0Q5 -13 21 -10C28 -33 63 -31 71 -10Q95 -14 101 0Z", t.branco))
    a += path("M0 162L284 113L340 128L423 74L468 98L500 88L586 128L669 74L700 91V206H0Z",
              _misturar(t.navy, "#ffffff", .75))
    return a


def _skyline(t):
    a = ""
    corpo, sombra, janela = (_misturar(t.navy, "#ffffff", p) for p in (.62, .55, .85))
    for j in range(14):
        x, h = 262 + j * 32, 20 + (j * 17 + 13) % 63
        y = 172 - h
        a += rect(x, y, 29, h, corpo, 2) + rect(x + 22, y, 7, h, sombra)
        a += "".join(rect(x + 4, y + z, 13, 3, janela) for z in range(7, h - 2, 10))
    return a


def _arvore(t, x, y, s):
    return g(x, y, s, rect(-2, -30, 4, 32, t.azul) + circle(0, -41, 15, "#4486a0") + circle(-6, -30, 11, "#398398")
             + circle(8, -27, 10, "#24667c"))


def _pista(t, y):
    return (rect(0, y, QUADRO_L, QUADRO_A - y, "url(#asfalto)") + rect(0, y, QUADRO_L, 4, _misturar(t.navy, "#ffffff", .75))
            + "".join(rect(x, y + 40, 34, 3, _misturar(t.navy, "#ffffff", .7)) for x in range(0, QUADRO_L, 61)))


def _galpao(t, x, y, s):
    a = rect(0, 0, 282, 109, "url(#aco)") + path("M0 0L220 -25L282 0Z", _misturar(t.navy, "#ffffff", .6))
    a += rect(-5, 0, 292, 11, t.azul) + rect(0, 13, 282, 5, t.destaque)
    for j in range(4):
        u = j * 68 + 9
        a += rect(u, 43, 56, 66, t.navy, 2) + rect(u + 4, 46, 48, 59, "#7191ae")
        a += "".join(rect(u + 4, v, 48, 2, "#aec5d7") for v in range(49, 100, 8))
    return g(x, y, s, a)


def _casa(t, x, y, s, telhado):
    a = rect(0, -64, 87, 64, "url(#aco)") + path("M-7 -62L45 -99L96 -62Z", telhado) + rect(34, -36, 19, 36, telhado)
    a += "".join(rect(u, -45, 19, 24, t.azul, 2) for u in (7, 60))
    return g(x, y, s, a)


def _roda(t, x, y, r):
    a = "".join(circle(x, y, round(r * k, 1), c) for k, c in
                ((1, t.navy), (.76, "#2f4061"), (.58, "#c5d8ec"), (.43, "#7590ac"), (.23, t.navy)))
    return a + "".join(circle(round(x + math.cos(i) * r * .4, 1), round(y + math.sin(i) * r * .4, 1), 1, t.branco)
                       for i in range(6))


def _caixa(t, x, y, w, h, cor):
    return g(x, y, 1, rect(0, 0, w, h, cor, 2) + path(f"M0 0L9 -7H{w + 9}L{w} 0Z", _misturar(cor, "#ffffff", .45))
             + path(f"M{w} 0l9 -7v{h}l-9 7Z", _misturar(cor, "#000000", .25))
             + rect(round(w * .42), 0, round(w * .16), h, _misturar(cor, "#ffffff", .65)))


# ---------------------------------------------------------------- sujeitos (a parte que responde ao dado)
def _caminhao(t):
    """A carga enche o baú na proporção do valor."""
    a = rect(7, 101, 294, 17, t.navy, 5) + rect(196, 91, 39, 19, "url(#aco)", 3)
    a += path("M227 101V27Q227 20 236 20H261Q271 20 278 34L295 70L302 78V106H288Q270 73 251 105Z", "url(#cabine)", t.navy, 2)
    a += path("M242 32H270L286 66H242Z", "url(#vidro)", t.navy, 2) + rect(290, 93, 12, 6, "#ffe1a0", 2)
    a += rect(4, 1, 217, 100, "url(#aco)", 5) + rect(11, 8, 203, 85, _misturar(t.navy, "#ffffff", .78), 2)
    a += rect(11, 8, "{{carga}}", 85, "url(#tinta)", 2)
    a += "".join(line(f"M{x} 9v83", t.branco, 1) for x in range(22, 214, 13))
    a += "".join(_roda(t, x, 114, 18) for x in (44, 86, 270))
    return g(300, 88, 1.1, a), {"carga": Ligado(203)}


def _caixas(t):
    """A pilha cresce de baixo para cima: cada caixa aparece quando o valor a alcança."""
    a, ligados = "", {}
    lugares = [(330, 172), (398, 172), (466, 172), (534, 172), (364, 122), (432, 122), (500, 122), (398, 72), (466, 72), (432, 22)]
    for i, (x, y) in enumerate(lugares):
        a += f"<g opacity='.18'>{_caixa(t, x, y + 8, 60, 46, _misturar(t.navy, '#ffffff', .5))}</g>"
        a += f"<g opacity='{{{{caixa{i}}}}}'>{_caixa(t, x, y + 8, 60, 46, t.destaque if i % 3 else t.secundaria)}</g>"
        ligados[f"caixa{i}"] = Degrau((i + 1) / len(lugares))
    return a, ligados


def _moedas(t):
    """Colunas de moedas: a altura total acompanha o valor."""
    a, ligados = "", {}
    ouro, borda = "#ffcc66", "#c98a1d"
    for col, x in enumerate((340, 420, 500, 580)):
        for n in range(3 + col * 2):
            nome = f"m{col}_{n}"
            y = 200 - n * 14
            a += (f"<g opacity='{{{{{nome}}}}}'><ellipse cx='{x}' cy='{y}' rx='30' ry='9' fill='{borda}'/>"
                  f"<ellipse cx='{x}' cy='{y - 4}' rx='30' ry='9' fill='{ouro}'/></g>")
            total = sum(3 + c * 2 for c in range(4))
            ordem = sum(3 + c * 2 for c in range(col)) + n + 1
            ligados[nome] = Degrau(ordem / total)
    return a, ligados


def _casas(t):
    """Uma esteira leva as encomendas até as casas; a caixa anda na proporção do valor."""
    a = (_casa(t, 330, 190, .84, t.destaque) + _casa(t, 450, 188, 1.0, t.secundaria) + _casa(t, 575, 188, 1.15, t.azul)
         + rect(300, 213, 360, 30, t.navy, 15) + "".join(_roda(t, x, 228, 10) for x in range(318, 650, 30)))
    a += "<g transform='translate({{andar}} 0)'>" + _caixa(t, 0, 165, 58, 46, t.destaque) + "</g>"
    return a, {"andar": Ligado(282, 318)}


def _predios(t):
    """Os andares acendem de baixo para cima conforme o valor."""
    a, ligados = "", {}
    predios = ((340, 5), (420, 8), (500, 6), (580, 9))
    total = sum(n for _, n in predios)
    ordem = 0
    for i, (x, andares) in enumerate(predios):
        a += rect(x, 222 - andares * 20 - 8, 62, andares * 20 + 8, "url(#aco)", 3)
        for n in range(andares):
            ordem += 1
            y = 222 - (n + 1) * 20
            a += rect(x + 8, y + 4, 46, 11, _misturar(t.navy, "#ffffff", .55), 2)
            a += f"<g opacity='{{{{and{ordem}}}}}'>{rect(x + 8, y + 4, 46, 11, t.destaque, 2)}</g>"
            ligados[f"and{ordem}"] = Degrau(ordem / total)
    return a, ligados


class Degrau:
    """Aparece (1) quando o valor alcança o limite; some (0) abaixo dele."""

    def __init__(self, limite):
        self.limite = round(limite - 0.0001, 4)

    def dax(self):
        return f'IF ( vR >= {self.limite}, "1", "0" )'

    def previa(self, r):
        return "1" if max(0, min(1, r)) >= self.limite else "0"


SUJEITOS = {"caminhao": _caminhao, "caixas": _caixas, "moedas": _moedas, "casas": _casas, "predios": _predios}
CENARIOS = {
    "galpao": lambda t: _skyline(t) + _galpao(t, 420, 93, .9) + _arvore(t, 330, 190, .9) + _pista(t, 190),
    "cidade": lambda t: _skyline(t) + _arvore(t, 300, 196, 1.0) + _arvore(t, 668, 196, 1.1) + _pista(t, 196),
    "campo": lambda t: path("M0 184Q144 106 320 148T700 138V266H0Z", _misturar(t.navy, "#ffffff", .45))
    + _arvore(t, 300, 200, 1.2) + _arvore(t, 660, 196, 1.3) + _pista(t, 200),
    # sem estrada, para assunto que não é de transporte (finanças, pessoas, comercial)
    "praca": lambda t: _skyline(t) + _arvore(t, 292, 204, 1.1) + _arvore(t, 668, 204, 1.0)
    + rect(0, 204, QUADRO_L, QUADRO_A - 204, _misturar(t.navy, "#ffffff", .7))
    + rect(0, 204, QUADRO_L, 4, _misturar(t.navy, "#ffffff", .5)),
}


class Cena:
    def __init__(self, titulo, subtitulo, chamada, legenda, valor, sujeito, cenario="cidade", numero=None,
                 nota='""', exemplo=0.5, exemplo_numero=None, exemplo_nota="", desenho=None, ligados=None,
                 largura=LARGURA, altura=ALTURA):
        if desenho is None and sujeito not in SUJEITOS:
            raise ValueError("sujeito desconhecido: %r (use %s ou passe desenho=)" % (sujeito, ", ".join(SUJEITOS)))
        if cenario not in CENARIOS:
            raise ValueError("cenário desconhecido: %r (use %s)" % (cenario, ", ".join(CENARIOS)))
        self.titulo, self.subtitulo, self.chamada, self.legenda = titulo, subtitulo, chamada, legenda
        self.valor, self.sujeito, self.cenario, self.nota = valor, sujeito, cenario, nota
        self.numero = numero or 'FORMAT ( vP * 100, "0.0" ) & "%25"'
        self.exemplo, self.exemplo_nota = exemplo, exemplo_nota
        self.exemplo_numero = exemplo_numero or ("%.1f%%" % (exemplo * 100)).replace(".", ",")
        self.desenho, self.ligados = desenho, ligados or {}
        # o visual `image` usa Fit: a cena só ocupa o espaço inteiro se for desenhada na proporção dele
        if not (MIN_L <= largura <= 1920 and MIN_A <= altura <= 1080):
            raise ValueError("largura de %d a 1920 e altura de %d a 1080 (o desenho base é %dx%d)" % (MIN_L, MIN_A, LARGURA, ALTURA))
        self.largura, self.altura = int(largura), int(altura)

    def _escala(self):
        """(escala, largura de projeto, altura de projeto). Abaixo de 728 x 360 o quadro é desenhado no tamanho base,
        com a largura e a altura de projeto ajustadas à proporção do espaço, e reduzido por `escala`;
        título e subtítulo não encolhem (20 e 16 px, como nos gráficos vizinhos)."""
        s = min(1.0, (self.largura - 34) / QUADRO_L, (self.altura - 94) / QUADRO_A)
        if s >= 1:
            return 1.0, self.largura, self.altura
        return s, max(LARGURA, round((self.largura - 34) / s) + 34), max(ALTURA, round((self.altura - 94) / s) + 94)

    def _molde(self, t, vazio=False):
        """SVG com marcadores {{nome}} e o dicionário do que cada marcador acompanha."""
        global QUADRO_A
        self._s, ld, ad = self._escala()
        dx, dy = ld - LARGURA, ad - ALTURA
        guardado, QUADRO_A = QUADRO_A, QUADRO_A + dy - dy // 2   # a altura extra se reparte: metade vira céu no alto, metade chão
        try:
            return self._montar(t, vazio, dx, dy, QUADRO_L + dx, QUADRO_A + dy // 2)
        finally:
            QUADRO_A = guardado

    def _montar(self, t, vazio, dx, dy, ql, qa):
        topo = dy // 2
        defs = (grad("ceu", ["#cbdcf9", "#ffebdc", "#fff3da"]) + grad("cabine", [t.claro, t.destaque, t.escuro])
                + grad("aco", ["#ffffff", "#e9effe", "#b0c4e1"]) + grad("vidro", ["#65c6e6", "#27456a", t.navy])
                + grad("asfalto", [_misturar(t.navy, "#ffffff", .25), t.navy])
                + grad("tinta", [t.claro, t.escuro], False)
                + f"<linearGradient id='veu' x2='1' y2='0'><stop stop-color='{t.neve}'/><stop offset='.3' stop-color='{t.neve}'/>"
                  f"<stop offset='.5' stop-color='{t.neve}' stop-opacity='0'/></linearGradient>"
                + f"<clipPath id='quadro'><rect width='{ql}' height='{qa}' rx='10'/></clipPath>")
        a = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{self.largura}' height='{self.altura}' viewBox='0 0 {self.largura} {self.altura}' "
             f"font-family='{t.fonte}'><defs>{defs}</defs>")
        y_tit = 16 + t.titulo_px  # 20 px: linha de base em y=36; 16 px de subtítulo: y=60
        a += (texto(17, y_tit, t.titulo_px, xml(self.titulo), t.cor_titulo)
              + texto(17, y_tit + round(1.5 * t.subtitulo_px), t.subtitulo_px, xml(self.subtitulo), t.cor_subtitulo))
        escala = "" if self._s >= 1 else " scale(%s)" % ("%.4f" % self._s).rstrip("0")
        a += "<g transform='translate(17 77)%s' clip-path='url(#quadro)'>" % escala
        if vazio:
            a += rect(0, 0, ql, qa, t.neve) + texto(20, 140, 18, "Sem dados para este recorte", t.azul)
            return a + "</g></svg>", {}
        corpo, ligados = self.desenho if self.desenho is not None else SUJEITOS[self.sujeito](t)
        ligados = dict(ligados, **self.ligados, barra=Ligado(201))
        arte = _ceu(t) + CENARIOS[self.cenario](t) + corpo + rect(0, 0, QUADRO_L, QUADRO_A, "url(#veu)")
        # largura extra: a ilustração fica encostada na direita e a esquerda é o próprio véu (onde mora o texto)
        if dx or dy:
            faixa = (rect(0, 0, QUADRO_L, topo, "#cbdcf9") + rect(0, 0, QUADRO_L, topo, "url(#veu)")) if topo else ""
            a += rect(0, 0, ql, qa, t.neve) + g(dx, 0, 1, faixa + g(0, topo, 1, arte))
        else:
            a += arte
        a += f"<g transform='translate(0 {topo})'>"
        a += rect(20, 35, 22, 4, t.destaque, 2) + texto(20, 69, 18, xml(self.chamada), t.navy, 600)
        a += texto(17, 132, 53, "{{numero}}", t.navy, 600) + texto(20, 163, 18, xml(self.legenda), t.azul)
        a += rect(20, 190, 201, 7, _misturar(t.navy, "#ffffff", .82), 3) + rect(20, 190, "{{barra}}", 7, t.destaque, 3)
        a += texto(20, 224, 15, "{{nota}}", t.azul, 600) + "</g>"
        return a + "</g></svg>", ligados

    def svg(self, t, valor=None):
        """SVG pronto com um valor de exemplo; None de propósito em valor= "vazio" mostra o estado sem dados."""
        if valor == "vazio":
            return self._molde(t, vazio=True)[0]
        v = self.exemplo if valor is None else valor
        molde, ligados = self._molde(t)
        numero = self.exemplo_numero if valor is None else ("%.1f%%" % (v * 100)).replace(".", ",")
        trocas = {"numero": xml(numero), "nota": xml(self.exemplo_nota)}
        trocas.update({k: o.previa(v) for k, o in ligados.items()})
        return re.sub(r"\{\{(\w+)\}\}", lambda m: trocas[m.group(1)], molde)

    def dax(self, t):
        molde, ligados = self._molde(t)
        vazio = self._molde(t, vazio=True)[0]
        partes = re.split(r"\{\{(\w+)\}\}", molde)
        termos = []
        for i, p in enumerate(partes):
            if i % 2 == 0:
                if p:
                    termos.append(cadeia(p))
            elif p == "numero":
                termos.append("vTxt")
            elif p == "nota":
                termos.append("vNota")
            else:
                termos.append(ligados[p].dax())
        # nomes e textos vindos do dado não podem quebrar o XML nem a data URI
        seguro = "@NOTA@"  # o "%" primeiro, para não escapar de novo o que as outras trocas criam
        for de, para in (('"%"', '"%25"'), ('"&"', '"&amp;"'), ('"<"', '"&lt;"'), ('"#"', '"%23"'), ('"\'"', '"&apos;"')):
            seguro = f"SUBSTITUTE ( {seguro}, {de}, {para} )"
        cab = (f"VAR vP = {self.valor} VAR vR = MAX ( 0, MIN ( 1, vP ) ) "
               f"VAR vTxt = {self.numero} VAR vNota = {seguro.replace("@NOTA@", self.nota)} ")
        dax = cab + 'RETURN "data:image/svg+xml;utf8," & IF ( ISBLANK ( vP ), ' + cadeia(vazio) + ", " + " & ".join(termos) + " )"
        if len(dax) >= LIMITE_DAX:
            raise ValueError("%s: DAX com %d caracteres (limite %d); simplifique o desenho" % (self.titulo, len(dax), LIMITE_DAX))
        return dax

    def leitura(self):
        """Texto alternativo por medida: o que a cena diz, em palavras."""
        frase = (self.titulo + ". " + self.subtitulo + ". ").replace('"', '""')
        return f'VAR vP = {self.valor} RETURN "{frase}" & IF ( ISBLANK ( vP ), "Sem dados para este recorte", FORMAT ( vP, "0.0%" ) )'


def cadeia(s):
    """Trecho fixo do SVG como texto DAX dentro de uma data URI: % e # escapados."""
    return '"' + s.replace('"', '""').replace("%", "%25").replace("#", "%23") + '"'


def conferir(cena, tema):
    """O XML precisa abrir em toda a grade de valores, inclusive acima de 100% e sem dados."""
    for v in GRADE_DE_TESTE + ("vazio",):
        ET.fromstring(cena.svg(tema, v))


def tmdl(cena, tema, nome):
    def medida(n, expressao, extra):
        return (f"\t/// {cena.subtitulo}.\n\tmeasure '{n}' = {expressao}\n\t\tformatString: @\n\t\tdisplayFolder: Cenas\n{extra}"
                f"\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, n)}\n")
    return (medida(f"Cena {nome}", cena.dax(tema), "\t\tdataCategory: ImageUrl\n") + "\n"
            + medida(f"Leitura {nome}", cena.leitura(), ""))


def navegador():
    for c in ("msedge", "google-chrome", "chromium", "chrome"):
        if shutil.which(c):
            return shutil.which(c)
    for c in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if pathlib.Path(c).is_file():
            return c
    return None


def fotografar(html, png, largura, altura):
    """Edge ou Chrome sem janela e com perfil isolado; nunca encerra o navegador da pessoa."""
    exe = navegador()
    if not exe:
        return False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                        "--default-background-color=00000000", f"--user-data-dir={perfil}",
                        f"--window-size={largura},{altura}", f"--screenshot={pathlib.Path(png).resolve()}",
                        pathlib.Path(html).resolve().as_uri()], capture_output=True, timeout=60)
    return pathlib.Path(png).is_file()


def gerar(cenas, tema, pasta, foto=True):
    """Grava um .svg por cena, medidas.tmdl e a folha de prévia (previa.html e, se houver navegador, previa.png)."""
    pasta = pathlib.Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    blocos, cartoes, nomes = [], [], []
    for i, c in enumerate(cenas, 1):
        conferir(c, tema)
        nome = re.sub(r'[\\/:*?"<>|\'\[\]]', " ", c.titulo).strip()
        (pasta / f"{i:02d}.svg").write_text(c.svg(tema), encoding="utf-8")
        blocos.append(tmdl(c, tema, nome))
        nomes.append({"cena": f"Cena {nome}", "leitura": f"Leitura {nome}"})
        # cada SVG vai como imagem: os ids internos de uma cena não podem valer para a outra
        cartoes.append(f"<img src='{i:02d}.svg' width='{c.largura}' height='{c.altura}'>")
    (pasta / "medidas.tmdl").write_text("\n".join(blocos), encoding="utf-8")
    html = ("<!doctype html><meta charset='utf-8'><style>body{margin:12px;background:#eef0f6;display:grid;"
            "display:flex;flex-wrap:wrap;gap:12px;width:1500px}img{background:#fff;border-radius:8px}</style>" + "".join(cartoes))
    (pasta / "previa.html").write_text(html, encoding="utf-8")
    larg_f, alt_f, x_f, y_f = 1500, 0, 0, 0
    for c in cenas:                      # a folha de prévia empacota as cenas em linhas de 1500 px
        if x_f and x_f + c.largura > larg_f:
            x_f, y_f = 0, y_f + alt_f + 12
            alt_f = 0
        x_f += c.largura + 12
        alt_f = max(alt_f, c.altura)
    tirada = foto and fotografar(pasta / "previa.html", pasta / "previa.png", larg_f + 40, y_f + alt_f + 50)
    return {"cenas": len(cenas), "medidas": nomes, "pasta": str(pasta), "previa_png": bool(tirada)}


def de_json(arquivo, pasta, foto=True):
    """Lê {"tema": {...}, "cenas": [...]}; as cores são obrigatórias para o relatório não sair com a cor de outro."""
    dados = json.loads(pathlib.Path(arquivo).read_text(encoding="utf-8-sig"))
    cores = dados.get("tema") or {}
    if not cores.get("destaque") or not cores.get("navy"):
        raise ValueError('informe "tema": {"destaque": "#RRGGBB", "navy": "#RRGGBB"} com as cores do Tema.json do relatório')
    if not dados.get("cenas"):
        raise ValueError('informe a lista "cenas"')
    try:
        cenas = [Cena(**c) for c in dados["cenas"]]
    except TypeError as e:
        raise ValueError("campo faltando ou desconhecido numa cena: %s" % e)
    return gerar(cenas, Tema(**cores), pasta, foto)


def exemplo(pasta, tema=None, foto=True):
    tema = tema or Tema()
    casos = [("caminhao", "galpao", "Peso entregue", 0.657), ("caixas", "galpao", "Pedidos atendidos", 0.72),
             ("moedas", "praca", "Meta de receita", 0.58), ("casas", "cidade", "Entregas no prazo", 0.4),
             ("predios", "cidade", "Ocupação das unidades", 0.83)]
    return gerar([Cena(tit, "Parcela realizada no período selecionado", chamada=tit, legenda="do total previsto",
                       valor="DIVIDE ( [Realizado], [Previsto] )", sujeito=s, cenario=cen, exemplo=v,
                       exemplo_nota="dados de exemplo") for s, cen, tit, v in casos], tema, pasta, foto)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="cenas compostas em SVG para o Power BI")
    modo = ap.add_mutually_exclusive_group(required=True)
    modo.add_argument("--cenas", metavar="JSON")
    modo.add_argument("--exemplo", metavar="PASTA")
    modo.add_argument("--tipografia-do-tema", metavar="TEMA_JSON", help="imprime fonte, tamanhos e cores do título e subtítulo do tema")
    ap.add_argument("--base", metavar="TEMA_BASE_JSON", help="com --tipografia-do-tema: o tema base (Fluent2-....json)")
    ap.add_argument("--saida", default="Cenas")
    ap.add_argument("--sem-foto", action="store_true")
    a = ap.parse_args()
    if a.tipografia_do_tema:
        print(json.dumps(tipografia_do_tema(a.tipografia_do_tema, a.base), ensure_ascii=False))
        sys.exit(0)
    try:
        r = de_json(a.cenas, a.saida, not a.sem_foto) if a.cenas else exemplo(a.exemplo, foto=not a.sem_foto)
    except (ValueError, OSError) as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(r))  # só ASCII: o console de qualquer máquina aceita
