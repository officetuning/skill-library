#!/usr/bin/env python3
"""Bandeiras de países, estados e municípios para tabelas, Dicas, Detalhes e cenas.

  python bandeiras.py <pasta de saída> --nomes "Brasil; Quênia; São Paulo"
  python bandeiras.py <pasta> --arquivo paises.csv --coluna "País"
  python bandeiras.py <pasta> --tipo municipio --arquivo cidades.csv --coluna Município --uf UF
  python bandeiras.py <pasta> --tipo municipio --nomes "Santos/SP; 3550308"
  python bandeiras.py --lista [--tipo estado]

Grava na pasta: um PNG de 120×80 por bandeira, `Bandeiras.csv` (nome, código e a imagem em texto, pronta
para a coluna com categoria "URL da Imagem"), `Fontes.csv` (arquivo, licença e página) e `previa.html`.
Países, estados e capitais já estão no plugin. Os outros municípios são baixados do Wikimedia Commons (só os
pedidos; só domínio público ou CC0) e precisam do Pillow. Sai com 1 se faltou alguma, e diz quais.
"""
import argparse
import base64
import collections
import concurrent.futures
import csv
import hashlib
import html
import io
import pathlib
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

BASE = pathlib.Path(__file__).resolve().parent.parent / "bandeiras"
LIVRES = ("Public domain", "CC0")
LIMITE = 32766  # caracteres que o Power BI aceita numa imagem em texto
AGENTE = {"User-Agent": "data-analyst-advisor-bandeiras/1.0"}


def chave(t):
    t = unicodedata.normalize("NFD", str(t)).encode("ascii", "ignore").decode().lower()
    return " ".join("".join(c if c.isalnum() else " " for c in t).split())


def ler(nome):
    with open(BASE / nome, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def indice(tipo=None):
    """{chave do nome ou do código: {código: registro}}; mais de um código = nome ambíguo."""
    d = collections.defaultdict(dict)
    if tipo == "municipio":
        for r in ler("municipios.csv"):
            r = dict(r, Tipo="municipio", Português=r["Município"])
            for n in (r["Código"], r["Código"][:6], r["Município"], f"{r['Município']} {r['UF']}"):
                d[chave(n)][r["Código"]] = r
        return d
    for r in ler("bandeiras.csv"):
        estado = r["Tipo"] == "estado"
        if tipo and estado != (tipo == "estado"):
            continue
        nomes = [r["Código"], r["Código3"], r["Português"], r["Inglês"], r["Espanhol"], *r["Outros nomes"].split("|")]
        if estado:
            nomes.append(r["Código"][3:])  # a sigla SP; sem --tipo, PA pode ser Pará ou Panamá
        for n in nomes:
            if n:
                d[chave(n)][r["Código"]] = r
    return d


def endereco(arquivo, largura):
    """Endereço direto no servidor de imagens: a miniatura de 250 px, ou o original quando ele é menor."""
    nome = arquivo.replace(" ", "_")
    h = hashlib.md5(nome.encode()).hexdigest()
    q = urllib.parse.quote(nome)
    base = "https://upload.wikimedia.org/wikipedia/commons/"
    if largura <= 250 and not nome.lower().endswith(".svg"):
        return f"{base}{h[0]}/{h[:2]}/{q}"
    fim = ".png" if nome.lower().endswith(".svg") else ""
    return f"{base}thumb/{h[0]}/{h[:2]}/{q}/250px-{q}{fim}"


TRAVA = threading.Lock()
proximo = [0.0]
recusado = []  # a regra do Wikimedia para programas: ao ser recusado, para em vez de insistir
AVISO = "o Wikimedia recusou o programa por agora; rode de novo mais tarde (continua de onde parou) ou baixe à mão"


def baixar(arquivo, largura=1000, intervalo=2.0):
    """Um pedido por vez, com intervalo: o Wikimedia recusa (429) quem pede dezenas de imagens seguidas."""
    alvos = [endereco(arquivo, largura),
             "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(arquivo) + "?width=250"]
    for i in range(5):
        if recusado:
            raise OSError(AVISO)
        with TRAVA:
            time.sleep(max(0, proximo[0] - time.time()))
            proximo[0] = time.time() + intervalo
        try:
            with urllib.request.urlopen(urllib.request.Request(alvos[0], headers=AGENTE), timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404) and len(alvos) > 1:
                alvos.pop(0)  # arquivo renomeado: o segundo endereço segue o redirecionamento
            elif e.code in (403, 429) and "robot policy" in str(e.reason):
                recusado.append(1)
            elif e.code not in (429, 503) or i == 4:
                raise
            else:
                with TRAVA:
                    proximo[0] = time.time() + min(60, int(e.headers.get("Retry-After") or 10 * (i + 1)))
    raise OSError(AVISO)


def moldura(dados, contorno=True):
    """PNG de 120×80 com fundo transparente, a bandeira inteira no centro e um contorno cinza fino."""
    from PIL import Image, ImageDraw
    im = Image.open(io.BytesIO(dados)).convert("RGBA")
    k = min(116 / im.width, 76 / im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    tela = Image.new("RGBA", (120, 80), (0, 0, 0, 0))
    x, y = (120 - im.width) // 2, (80 - im.height) // 2
    tela.paste(im, (x, y))
    if contorno:
        ImageDraw.Draw(tela).rectangle((x - 1, y - 1, x + im.width, y + im.height), outline=(150, 158, 170, 255))
    s = io.BytesIO()
    tela.quantize(64, method=Image.Quantize.FASTOCTREE).save(s, "PNG", optimize=True)
    return s.getvalue()


def imagem(r, pasta=None):
    """Do plugin, da pasta de saída (rodar de novo continua de onde parou) ou do Wikimedia."""
    for pronto in (BASE / "png", pasta):
        if pronto and (pronto / f"{r['Código']}.png").exists():
            return (pronto / f"{r['Código']}.png").read_bytes()
    dados = moldura(baixar(r["Arquivo"], int(r["Largura"])))
    if pasta:
        (pasta / f"{r['Código']}.png").write_bytes(dados)
    return dados


def gerar(pasta, pedidos, tipo=None):
    """pedidos: nomes, siglas ou códigos; município com nome repetido pede a UF ("Santos/SP")."""
    pasta = pathlib.Path(pasta)
    d = indice(tipo)
    achados, faltas = [], []
    for p in dict.fromkeys(x.strip() for x in pedidos if x and x.strip()):
        c = d.get(chave(p), {})
        if len(c) == 1:
            r = next(iter(c.values()))
            if r["Arquivo"]:
                achados.append((p, r))
            else:
                faltas.append((p, "a bandeira existe no Commons, mas exige crédito ao autor: fora do índice; deixe em branco"
                               if r["Licença"] else "não encontrei arquivo que sirva: deixe em branco"))
        elif c:
            faltas.append((p, "mais de um com esse nome: " + ", ".join(
                f"{r['Português']}/{r['UF']}" if r["Tipo"] == "municipio" else f"{r['Português']} ({r['Código']})"
                for r in c.values()) + (". Diga a UF" if tipo == "municipio" else ". Use --tipo")))
        else:
            faltas.append((p, "não encontrado; confira a grafia" + ("" if tipo else " ou use --tipo municipio")))
    unicos = {r["Código"]: r for _, r in achados}

    def um(r):
        try:
            return r["Código"], imagem(r, pasta), None
        except ImportError:
            return r["Código"], None, "precisa do Pillow (python -m pip install pillow)"
        except Exception as e:  # rede, arquivo renomeado, formato: a falta é dita, não escondida
            return r["Código"], None, f"não baixou: {e}"
    pasta.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        dados = {c: (b, e) for c, b, e in ex.map(um, unicos.values())}
    linhas, fontes, previa = [], {}, []
    for p, r in achados:
        b, erro = dados[r["Código"]]
        texto = "" if erro else "data:image/png;base64," + base64.b64encode(b).decode()
        if erro or len(texto) > LIMITE:
            faltas.append((p, erro or "imagem grande demais para o Power BI"))
            continue
        (pasta / f"{r['Código']}.png").write_bytes(b)
        linhas.append([p, r["Código"], r["Português"], texto])
        fontes[r["Código"]] = [r["Código"], r["Português"], r["Arquivo"], r["Licença"],
                               "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(r["Arquivo"].replace(" ", "_"))]
        previa.append(f'<figure><img src="{r["Código"]}.png" alt=""><figcaption>{html.escape(p)}</figcaption></figure>')
    for nome, cab, ls in (("Bandeiras.csv", ["Nome", "Código", "Nome Oficial", "Bandeira"], linhas),
                          ("Fontes.csv", ["Código", "Nome", "Arquivo", "Licença", "Página"], list(fontes.values()))):
        with open(pasta / nome, "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, delimiter=";").writerows([cab] + ls)
    (pasta / "previa.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Bandeiras</title><style>body{font:13px Segoe UI;display:flex;"
        "flex-wrap:wrap;gap:12px}figure{margin:0;width:120px;text-align:center}</style>" + "".join(previa), encoding="utf-8")
    return linhas, faltas


def do_arquivo(caminho, coluna, uf=None):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        cab = f.readline()
        f.seek(0)
        ls = list(csv.DictReader(f, delimiter=max(";,\t", key=cab.count)))
    for c in (coluna, uf):
        if c and (not ls or c not in ls[0]):
            raise ValueError(f"coluna {c!r} não existe em {caminho}")
    return [f"{r[coluna]}/{r[uf]}" if uf else r[coluna] for r in ls if (r[coluna] or "").strip()]


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="bandeiras de países, estados e municípios")
    ap.add_argument("pasta", nargs="?")
    ap.add_argument("--nomes", help="separados por ponto e vírgula")
    ap.add_argument("--arquivo", help="CSV com os nomes")
    ap.add_argument("--coluna")
    ap.add_argument("--uf", help="coluna da UF no CSV (municípios)")
    ap.add_argument("--tipo", choices=["pais", "estado", "municipio"])
    ap.add_argument("--lista", action="store_true")
    a = ap.parse_args()
    if a.lista:
        for r in {id(r): r for c in indice(a.tipo).values() for r in c.values()}.values():
            print(r["Código"], r["Português"], r.get("UF", ""), "" if r["Arquivo"] else "(sem bandeira no índice)")
        return 0
    if not a.pasta or not (a.nomes or (a.arquivo and a.coluna)):
        ap.error("informe a pasta e --nomes, ou --arquivo com --coluna")
    try:
        pedidos = a.nomes.split(";") if a.nomes else do_arquivo(a.arquivo, a.coluna, a.uf)
        linhas, faltas = gerar(a.pasta, pedidos, a.tipo)
    except (OSError, ValueError) as e:
        print(e, file=sys.stderr)
        return 2
    print(f"{len(linhas)} bandeira(s) em {a.pasta}")
    for p, motivo in faltas:
        print(f"FALTA {p}: {motivo}")
    return 1 if faltas else 0


if __name__ == "__main__":
    sys.exit(main())
