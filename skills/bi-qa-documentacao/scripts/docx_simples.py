"""Grava um .docx só com a biblioteca padrão: títulos nativos, sumário, tabelas, figuras e código."""
import pathlib
import re
import struct
import zipfile

from manual_codigo import colorir

CORES = {"palavra": "0000FF", "funcao": "0070C0", "texto": "A31515", "numero": "098658", "comentario": "008000"}
LARGURA = 9360  # DXA: carta/A4 com margens de 1"
EMU_POR_DXA = 635
ALTURA_MAXIMA = 11800  # DXA: figura alta é reduzida para caber na folha
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CABECA = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def esc(texto):
    texto = re.sub(r"[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]", "", str(texto))
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _run(texto, props=""):
    return f'<w:r><w:rPr>{props}</w:rPr><w:t xml:space="preserve">{esc(texto)}</w:t></w:r>'


def _runs(texto, props=""):
    partes = re.split(r"\*\*(.+?)\*\*", str(texto))
    return "".join(_run(p, ("<w:b/>" if i % 2 else "") + props) for i, p in enumerate(partes) if p)


def _p(conteudo, estilo=None, extra=""):
    ppr = (f'<w:pStyle w:val="{estilo}"/>' if estilo else "") + extra
    return f"<w:p><w:pPr>{ppr}</w:pPr>{conteudo}</w:p>"


class Documento:
    def __init__(self, titulo, cor, rodape):
        self.nome, self.cor, self.rodape = titulo, cor.lstrip("#"), rodape
        self.corpo, self.figuras, self.icones = [], [], {}  # icones: nome -> (png, texto alternativo)

    def capa(self, subtitulo):
        self.corpo.append(_p(_run(self.nome), "Title") + _p(_run(subtitulo), "Subtitle"))

    def sumario(self):
        self.corpo.append(
            _p(_run("Sumário", f'<w:b/><w:color w:val="{self.cor}"/><w:sz w:val="28"/>'), extra="<w:pageBreakBefore/>")
            + _p('<w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>'
                 '<w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r>'
                 '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                 + _run("Atualize o campo para ver o sumário (F9).")
                 + '<w:r><w:fldChar w:fldCharType="end"/></w:r>'))

    def titulo(self, texto, nivel, nova_folha=None):
        """Título 1 abre folha nova, a menos que `nova_folha` diga o contrário."""
        quebra = "<w:pageBreakBefore/>" if (nivel == 1 if nova_folha is None else nova_folha) else ""
        self.corpo.append(_p(_run(texto), f"Heading{nivel}", quebra))

    def paragrafo(self, texto):
        self.corpo.append(_p(self._texto(texto)))

    def lista(self, itens):
        self.corpo += [_p(self._texto(i), "ListBullet", '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>')
                       for i in itens]

    def tabela(self, linhas, pesos=None):
        colunas = max(map(len, linhas))
        pesos = pesos or [1] * colunas
        larguras = [LARGURA * p // sum(pesos) for p in pesos]
        borda = "".join(f'<w:{l} w:val="single" w:sz="4" w:color="D0D5DD"/>'
                        for l in ("top", "left", "bottom", "right", "insideH", "insideV"))
        saida = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(larguras)}" w:type="dxa"/><w:tblBorders>{borda}</w:tblBorders>'
                 '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="50" w:type="dxa"/><w:left w:w="100" w:type="dxa"/>'
                 '<w:bottom w:w="50" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
                 + "".join(f'<w:gridCol w:w="{w}"/>' for w in larguras) + "</w:tblGrid>"]
        for n, linha in enumerate(linhas):
            saida.append("<w:tr>" + ("<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>" if not n else "<w:trPr><w:cantSplit/></w:trPr>"))
            for i, largura in enumerate(larguras):
                fundo = f'<w:shd w:val="clear" w:color="auto" w:fill="{self.cor}"/>' if not n else ""
                props = '<w:b/><w:color w:val="FFFFFF"/><w:sz w:val="18"/>' if not n else '<w:sz w:val="18"/>'
                saida.append(f'<w:tc><w:tcPr><w:tcW w:w="{largura}" w:type="dxa"/>{fundo}<w:vAlign w:val="center"/></w:tcPr>'
                             + _p(self._texto(linha[i] if i < len(linha) else "", props), extra='<w:spacing w:after="0"/>')
                             + "</w:tc>")
            saida.append("</w:tr>")
        self.corpo.append("".join(saida) + "</w:tbl>" + _p(""))

    def _texto(self, texto, props=""):
        """Runs do texto; [icone:nome] vira a imagem registrada em `icones`."""
        saida = []
        for i, parte in enumerate(re.split(r"\[icone:(\w+)\]", str(texto))):
            if i % 2 and parte in self.icones:
                saida.append(self._imagem(*self.icones[parte][:1], 20 * 12700, 17 * 12700, self.icones[parte][1], "<w:rPr><w:position w:val=\"-10\"/></w:rPr>"))
            elif parte:
                saida.append(_runs(parte, props))
        return "".join(saida)

    def passo(self, numero, texto, ultimo=False):
        """Passo de um roteiro: número na cor do documento e texto recuado."""
        self.corpo.append(_p(_run(f"{numero}", f'<w:b/><w:color w:val="{self.cor}"/><w:sz w:val="24"/>') + "<w:r><w:tab/></w:r>" + self._texto(texto),
                             extra='<w:tabs><w:tab w:val="left" w:pos="440"/></w:tabs><w:spacing w:after="' + ("160" if ultimo else "60") + '"/><w:ind w:left="440" w:hanging="440"/>'))

    def quadro(self, titulo, partes, fundo):
        """Caixa com título e parágrafos, que não se divide entre folhas."""
        dentro = _p(_run(titulo, f'<w:b/><w:color w:val="{self.cor}"/>'), extra='<w:keepNext/><w:spacing w:after="40"/>')
        dentro += "".join(_p(self._texto(t), extra='<w:spacing w:after="40"/>') for t in partes)
        lado = f'<w:left w:val="single" w:sz="24" w:color="{self.cor}"/>'
        self.corpo.append(f'<w:tbl><w:tblPr><w:tblW w:w="{LARGURA}" w:type="dxa"/><w:tblBorders>{lado}</w:tblBorders><w:tblLayout w:type="fixed"/>'
                          '<w:tblCellMar><w:top w:w="100" w:type="dxa"/><w:left w:w="180" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/>'
                          f'<w:right w:w="180" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid><w:gridCol w:w="{LARGURA}"/></w:tblGrid>'
                          f'<w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:w="{LARGURA}" w:type="dxa"/>'
                          f'<w:shd w:val="clear" w:color="auto" w:fill="{fundo}"/></w:tcPr>{dentro}</w:tc></w:tr></w:tbl>' + _p("", extra='<w:spacing w:after="60"/>'))

    def figura(self, png, alt, altura_maxima=ALTURA_MAXIMA):
        dado = png if isinstance(png, bytes) else pathlib.Path(png).read_bytes()
        largura, altura = struct.unpack(">II", dado[16:24])  # cabeçalho IHDR
        cx = LARGURA * EMU_POR_DXA
        cy = cx * altura // largura
        if cy > altura_maxima * EMU_POR_DXA:
            cx, cy = cx * altura_maxima * EMU_POR_DXA // cy, altura_maxima * EMU_POR_DXA
        self.corpo.append(_p(self._imagem(dado, cx, cy, alt)))

    def _imagem(self, dado, cx, cy, alt, props=""):
        self.figuras.append(dado)
        n = len(self.figuras)
        return (
            f'<w:r>{props}<w:drawing><wp:inline><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="{n}" name="Figura {n}" descr="{esc(alt)}"/><a:graphic>'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
            f'<pic:nvPicPr><pic:cNvPr id="{n}" name="figura{n}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="img{n}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData>'
            "</a:graphic></wp:inline></w:drawing></w:r>")

    def codigo(self, texto, lingua=None):
        """Bloco monoespaçado; com `lingua` ("dax" ou "m"), colorido."""
        texto = str(texto).replace("\r", "")
        linhas = [[]]
        for trecho, categoria in colorir(texto, lingua) if lingua else [(texto, None)]:
            for n, pedaco in enumerate(trecho.split("\n")):
                if n:
                    linhas.append([])
                if pedaco:
                    linhas[-1].append(_run(pedaco, f'<w:color w:val="{CORES[categoria]}"/>' if categoria else ""))
        self.corpo += [_p("".join(runs), "Codigo") for runs in linhas]

    def _estilos(self):
        def estilo(ident, nome, rpr, ppr=""):
            return (f'<w:style w:type="paragraph" w:styleId="{ident}"><w:name w:val="{nome}"/>'
                    f'<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
                    f"<w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>")

        cor = f'<w:color w:val="{self.cor}"/>'
        titulos = "".join(estilo(f"Heading{n}", f"heading {n}", f'<w:b/>{cor}<w:sz w:val="{t}"/>',
                                 f'<w:keepNext/><w:spacing w:before="200" w:after="120"/><w:outlineLvl w:val="{n - 1}"/>')
                          for n, t in ((1, 32), (2, 26), (3, 22)))
        return (f'{CABECA}<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>'
                '<w:rFonts w:ascii="Segoe UI" w:hAnsi="Segoe UI" w:cs="Segoe UI"/><w:sz w:val="20"/>'
                '<w:lang w:val="pt-BR"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>'
                '<w:spacing w:after="120"/></w:pPr></w:pPrDefault></w:docDefaults>'
                '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
                + titulos
                + estilo("Title", "Title", f'<w:b/>{cor}<w:sz w:val="56"/>', '<w:spacing w:before="2400"/>')
                + estilo("Subtitle", "Subtitle", '<w:color w:val="667085"/><w:sz w:val="32"/>')
                + estilo("ListBullet", "List Bullet", "", '<w:spacing w:after="40"/>')
                + estilo("Codigo", "Código", '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="16"/>',
                         '<w:shd w:val="clear" w:color="auto" w:fill="F3F4F6"/><w:spacing w:after="0"/>')
                + "".join(estilo(f"TOC{n}", f"toc {n}", "", f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{LARGURA}"/></w:tabs>'
                                 f'<w:spacing w:after="40"/><w:ind w:left="{(n - 1) * 220}"/>') for n in (1, 2))
                + "</w:styles>")

    def salvar(self, destino):
        imagens = "".join(f'<Relationship Id="img{n}" Type="{REL}/image" Target="media/figura{n}.png"/>'
                          for n in range(1, len(self.figuras) + 1))
        w = "application/vnd.openxmlformats-officedocument.wordprocessingml"
        tipos = "".join(f'<Override PartName="/word/{n}.xml" ContentType="{w}.{t}+xml"/>' for n, t in
                        (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"),
                         ("footer1", "footer"), ("settings", "settings")))
        relacoes = "".join(f'<Relationship Id="{i}" Type="{REL}/{t}" Target="{t if t != "footer" else "footer1"}.xml"/>'
                           for i, t in (("s", "styles"), ("n", "numbering"), ("f", "footer"), ("c", "settings")))
        pagina = ('<w:sectPr><w:footerReference w:type="default" r:id="f"/><w:pgSz w:w="12240" w:h="15840"/>'
                  '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" '
                  'w:footer="720" w:gutter="0"/><w:titlePg/></w:sectPr>')
        partes = {
            "[Content_Types].xml": f'{CABECA}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            f'<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>{tipos}</Types>',
            "_rels/.rels": f'{CABECA}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="d" Type="{REL}/officeDocument" Target="word/document.xml"/></Relationships>',
            "word/_rels/document.xml.rels": f'{CABECA}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f"{relacoes}{imagens}</Relationships>",
            "word/document.xml": f'{CABECA}<w:document {NS}><w:body>{"".join(self.corpo)}{pagina}</w:body></w:document>',
            "word/styles.xml": self._estilos(),
            "word/numbering.xml": f'{CABECA}<w:numbering {NS}><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0">'
            '<w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:pPr><w:ind w:left="720" w:hanging="360"/>'
            '</w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>',
            "word/footer1.xml": f'{CABECA}<w:ftr {NS}>' + _p(
                _run(f"{self.nome} · {self.rodape} · ", '<w:color w:val="667085"/><w:sz w:val="16"/>')
                + '<w:fldSimple w:instr=" PAGE "><w:r><w:t>1</w:t></w:r></w:fldSimple>', extra='<w:jc w:val="right"/>') + "</w:ftr>",
            "word/settings.xml": f'{CABECA}<w:settings {NS}><w:defaultTabStop w:val="720"/></w:settings>',
        }
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            for nome, texto in partes.items():
                z.writestr(nome, texto)
            for n, dado in enumerate(self.figuras, 1):
                z.writestr(f"word/media/figura{n}.png", dado)
