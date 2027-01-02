#!/usr/bin/env python3
"""Desenha um lugar em 3D (armazém, hotel, estacionamento, prateleira) a partir de uma planilha de endereços.

Uso:
    python lugar_3d.py "<enderecos.csv>" --saida "<pasta dos dados>" [--nome "Armazém"]
        [--endereco Endereço] [--rua Rua] [--vao Vão] [--nivel Nível] [--sem-estrutura]

O CSV (UTF-8, vírgula ou ponto e vírgula) tem uma linha por endereço: o nome dele, a fileira em que está (rua, ala), a
posição na fileira (vão, quarto, vaga) e a altura (nível, andar; 1 é o chão). Sem a coluna de altura, tudo fica no chão.
Endereço repetido com o mesmo lugar (a mesma planta em vários centros) entra uma vez só.

Grava na pasta de saída:
    Peças do Lugar.csv      Endereço, Peça (o código que liga cada linha à sua caixa no desenho)
    Desenho do Lugar.csv    uma célula com o desenho inteiro, para o modelo repetir em todas as linhas
    lugar.ifc               o mesmo desenho em arquivo, para abrir em qualquer visualizador IFC

Nada sai do computador: o script só lê o CSV e grava os três arquivos. Como ligar ao visual: references/lugares-em-3d.md.
Saída 0 = gravou; 1 = a planilha tem um problema ou o desenho não cabe em uma célula (nada é gravado).
"""
import argparse
import base64
import csv
import hashlib
import io
import json
import pathlib
import sys
import unicodedata
import zlib

for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

LIMITE = 30000  # o texto de uma célula do modelo vai até 32.766; a folga cobre o invólucro em JSON
ALFABETO = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"  # o do GlobalId do IFC
LARGURA, FUNDO, ALTURA = 2.6, 1.2, 1.5  # de cada endereço, em metros
CORES = {"piso": "#E6E9EE", "aco": "#22385A", "viga": "#E8833A", "caixa": "#AEB7C4"}


class Problema(Exception):
    """Erro da planilha, dito em palavras comuns."""


def codigo_da_peca(endereco):
    """Os 22 caracteres do GlobalId, sempre os mesmos para o mesmo endereço."""
    x, texto = int.from_bytes(hashlib.sha256(endereco.encode()).digest()[:16], "big"), ""
    for _ in range(22):
        texto = ALFABETO[x % 64] + texto
        x //= 64
    return texto


def em_numeros(codigo):
    """O código com três algarismos por letra: o Power BI não diferencia maiúsculas, e dois códigos virariam um."""
    return "".join(f"{ord(letra):03d}" for letra in codigo)


def ler(arquivo, colunas):
    """[(endereço, rua, vão, nível)] sem repetição, na ordem da planilha."""
    texto = pathlib.Path(arquivo).read_text(encoding="utf-8-sig")
    cabecalho = texto.split("\n", 1)[0]
    linhas = csv.DictReader(io.StringIO(texto), delimiter=";" if cabecalho.count(";") > cabecalho.count(",") else ",")
    faltam = [c for c in colunas[:3] if c not in (linhas.fieldnames or [])]
    if faltam:
        raise Problema(f"faltam colunas: {', '.join(faltam)}. A planilha tem: {', '.join(linhas.fieldnames or [])}")
    lugares, ocupados = {}, {}
    for n, linha in enumerate(linhas, 2):
        endereco, rua, vao = ((linha[c] or "").strip() for c in colunas[:3])
        nivel = (linha.get(colunas[3]) or "").strip() if colunas[3] in linhas.fieldnames else "1"
        try:
            onde = (rua, int(vao), int(nivel))
        except ValueError:
            raise Problema(f"linha {n}: a posição e a altura precisam ser números inteiros (vieram '{vao}' e '{nivel}')") from None
        if not endereco or not rua or onde[1] < 1 or onde[2] < 1:
            raise Problema(f"linha {n}: endereço, fileira, posição e altura são obrigatórios, e os números começam em 1")
        if lugares.setdefault(endereco, onde) != onde:
            raise Problema(f"linha {n}: o endereço {endereco} aparece em dois lugares")
        if ocupados.setdefault(onde, endereco) != endereco:
            raise Problema(f"linha {n}: {endereco} e {ocupados[onde]} estão no mesmo lugar")
    if not lugares:
        raise Problema("a planilha não tem nenhum endereço")
    return [(e, *onde) for e, onde in lugares.items()]


class Ifc:
    """O mínimo do formato IFC4: blocos coloridos, um objeto por endereço."""

    def __init__(self, nome):
        self.nome, self.linhas, self.perfis, self.estilos, self.objetos = self.texto(nome), [], {}, {}, []
        p = self.add
        self.eixo = p(f"IFCAXIS2PLACEMENT3D({self.ponto(0, 0, 0)},$,$)")
        self.eixo2 = p(f"IFCAXIS2PLACEMENT2D({self.ponto(0, 0)},$)")
        self.cima = p("IFCDIRECTION((0.,0.,1.))")
        org = p(f"IFCORGANIZATION($,'{self.nome}',$,$,$)")
        pessoa = p(f"IFCPERSON($,'{self.nome}',$,$,$,$,$,$)")
        autor = p(f"IFCPERSONANDORGANIZATION({pessoa},{org},$)")
        programa = p(f"IFCAPPLICATION({org},'1','{self.nome}','{self.nome}')")
        self.dono = p(f"IFCOWNERHISTORY({autor},{programa},$,.ADDED.,$,$,$,0)")
        unidades = ",".join(p(f"IFCSIUNIT(*,.{a}.,$,.{b}.)") for a, b in (
            ("LENGTHUNIT", "METRE"), ("AREAUNIT", "SQUARE_METRE"), ("VOLUMEUNIT", "CUBIC_METRE"), ("PLANEANGLEUNIT", "RADIAN")))
        medidas = p(f"IFCUNITASSIGNMENT(({unidades}))")
        self.contexto = p(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,{self.eixo},$)")
        self.local = p(f"IFCLOCALPLACEMENT($,{self.eixo})")
        g = self.guid
        projeto = p(f"IFCPROJECT('{g('projeto')}',{self.dono},'{self.nome}',$,$,$,$,({self.contexto}),{medidas})")
        terreno = p(f"IFCSITE('{g('terreno')}',{self.dono},'Terreno',$,$,{self.local},$,$,.ELEMENT.,$,$,$,$,$)")
        predio = p(f"IFCBUILDING('{g('predio')}',{self.dono},'{self.nome}',$,$,{self.local},$,$,.ELEMENT.,$,$,$)")
        self.andar = p(f"IFCBUILDINGSTOREY('{g('terreo')}',{self.dono},'Terreo',$,$,{self.local},$,$,.ELEMENT.,0.)")
        for pai, filho in ((projeto, terreno), (terreno, predio), (predio, self.andar)):
            p(f"IFCRELAGGREGATES('{g(pai + filho)}',{self.dono},$,$,{pai},({filho}))")

    @staticmethod
    def texto(valor):
        """Sem acento e com a aspa dobrada: o arquivo IFC é ASCII."""
        puro = unicodedata.normalize("NFD", str(valor)).encode("ascii", "ignore").decode()
        return puro.replace("\\", "/").replace("'", "''")

    @staticmethod
    def guid(nome):
        return codigo_da_peca("\x00estrutura:" + nome)  # nunca coincide com o de um endereço

    @staticmethod
    def numero(valor):
        return f"{float(valor):.2f}".rstrip("0")

    def add(self, linha):
        self.linhas.append(linha)
        return f"#{len(self.linhas)}"

    def ponto(self, *c):
        return self.add("IFCCARTESIANPOINT((" + ",".join(map(self.numero, c)) + "))")

    def estilo(self, cor):
        if cor not in self.estilos:
            tom = ",".join(str(round(int(cor[i:i + 2], 16) / 255, 2)) for i in (1, 3, 5))
            pintura = self.add(f"IFCSURFACESTYLERENDERING({self.add(f'IFCCOLOURRGB($,{tom})')},0.,$,$,$,$,$,$,.NOTDEFINED.)")
            self.estilos[cor] = self.add(f"IFCSURFACESTYLE($,.BOTH.,({pintura}))")
        return self.estilos[cor]

    def bloco(self, x0, x1, y0, y1, z, altura, cor):
        medida = (round(x1 - x0, 2), round(y1 - y0, 2))
        if medida not in self.perfis:
            self.perfis[medida] = self.add(f"IFCRECTANGLEPROFILEDEF(.AREA.,$,{self.eixo2},{self.numero(medida[0])},{self.numero(medida[1])})")
        onde = self.add(f"IFCAXIS2PLACEMENT3D({self.ponto((x0 + x1) / 2, (y0 + y1) / 2, z)},$,$)")
        solido = self.add(f"IFCEXTRUDEDAREASOLID({self.perfis[medida]},{onde},{self.cima},{self.numero(altura)})")
        self.add(f"IFCSTYLEDITEM({solido},({self.estilo(CORES[cor])}),$)")
        return solido

    def objeto(self, guid, nome, blocos):
        forma = self.add(f"IFCSHAPEREPRESENTATION({self.contexto},'Body','SweptSolid',({','.join(blocos)}))")
        produto = self.add(f"IFCPRODUCTDEFINITIONSHAPE($,$,({forma}))")
        self.objetos.append(self.add(
            f"IFCBUILDINGELEMENTPROXY('{guid}',{self.dono},'{self.texto(nome)}',$,$,{self.local},{produto},$,$)"))

    def fechar(self):
        self.add(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{self.guid('conteudo')}',{self.dono},$,$,({','.join(self.objetos)}),{self.andar})")
        return ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');\n"
                "FILE_NAME('lugar.ifc','2027-01-01T00:00:00',(''),(''),'','','');\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
                + "\n".join(f"#{i}={linha};" for i, linha in enumerate(self.linhas, 1)) + "\nENDSEC;\nEND-ISO-10303-21;\n")


def desenhar(lugares, nome, estrutura=True):
    """O visual olha do canto da frente, à direita: fileiras ao longo de x, com corredor largo para nenhuma esconder a de trás."""
    ruas = list(dict.fromkeys(rua for _, rua, _, _ in lugares))
    vaos, niveis = max(v for _, _, v, _ in lugares), max(n for *_, n in lugares)
    passo = FUNDO + max(3.0, 1.1 * niveis * ALTURA)
    comprimento, fundo = vaos * LARGURA, (len(ruas) - 1) * passo + FUNDO
    d = Ifc(nome)
    d.objeto(d.guid("piso"), "Piso", [d.bloco(-2, comprimento + 2, -2, fundo + 2, -.2, .2, "piso")])
    if estrutura:
        for i, rua in enumerate(ruas):
            y = i * passo
            dela = [(v, n) for _, r, v, n in lugares if r == rua]
            fim, topo = max(v for v, _ in dela), max(n for _, n in dela)
            blocos = [d.bloco(v * LARGURA - .05, v * LARGURA + .05, y + f, y + f + .1, 0, topo * ALTURA, "aco")
                      for v in range(fim + 1) for f in (0, FUNDO - .1)]
            blocos += [d.bloco(0, fim * LARGURA, y + f, y + f + .06, n * ALTURA + .12, .12, "viga")
                       for n in range(topo) for f in (0, FUNDO - .06)]
            d.objeto(d.guid("estrutura " + rua), f"Estrutura {rua}", blocos)
    for endereco, rua, vao, nivel in lugares:
        x, y, z = (vao - 1) * LARGURA + .2, ruas.index(rua) * passo + .05, (nivel - 1) * ALTURA + .24
        d.objeto(codigo_da_peca(endereco), endereco, [d.bloco(x, x + LARGURA - .4, y, y + FUNDO - .1, z, 1.02, "caixa")])
    return d.fechar(), ruas, vaos, niveis


def comprimir(ifc):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return base64.urlsafe_b64encode(c.compress(ifc.encode("ascii")) + c.flush()).decode().rstrip("=")


def gravar_csv(caminho, linhas):
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(linhas)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("enderecos")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--nome", default="Lugar")
    ap.add_argument("--endereco", default="Endereço")
    ap.add_argument("--rua", default="Rua")
    ap.add_argument("--vao", default="Vão")
    ap.add_argument("--nivel", default="Nível")
    ap.add_argument("--sem-estrutura", action="store_true", help="só o piso e as caixas: cabem mais endereços")
    a = ap.parse_args()
    try:
        lugares = ler(a.enderecos, (a.endereco, a.rua, a.vao, a.nivel))
        ifc, ruas, vaos, niveis = desenhar(lugares, a.nome, not a.sem_estrutura)
        desenho = comprimir(ifc)
        if len(desenho) > LIMITE:
            dica = "divida o lugar em partes, uma escolha por vez" if a.sem_estrutura else "tente --sem-estrutura ou divida o lugar em partes"
            raise Problema(f"o desenho de {len(lugares)} endereços tem {len(desenho)} letras e uma célula aceita {LIMITE}: {dica}")
    except (Problema, OSError, UnicodeDecodeError) as erro:
        print(f"Não desenhei: {erro}")
        sys.exit(1)
    saida = pathlib.Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    gravar_csv(saida / "Peças do Lugar.csv", [["Endereço", "Peça"]] + [[e, em_numeros(codigo_da_peca(e))] for e, *_ in lugares])
    gravar_csv(saida / "Desenho do Lugar.csv", [["Desenho"], [json.dumps({"filename": "lugar.ifc", "index": 0, "data": desenho})]])
    (saida / "lugar.ifc").write_text(ifc, encoding="ascii", newline="\n")
    print(f"{len(lugares)} endereços em {len(ruas)} fileira(s), até {vaos} posições e {niveis} nível(is).")
    print(f"Desenho com {len(desenho)} de {LIMITE} letras. Arquivos em {saida}")
    if len(ruas) > 1 and niveis > 3:
        print("Atenção: com mais de três níveis, a fileira da frente pode esconder as de trás. Olhe o desenho antes de montar a página.")


if __name__ == "__main__":
    main()
