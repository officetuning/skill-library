#!/usr/bin/env python3
"""Ícones de linha para os cartões: um traço, uma cor, pontas redondas, fundo transparente.

    python icones.py "<pasta>" --cor "#7548d6" faturado=moeda entregas=caminhao prazo=relogio
    python icones.py --lista

Cada par é arquivo=desenho. Gera <arquivo>.png de 96 px (Edge ou Chrome sem janela) e previa.html.
Use nomes de arquivo sem acento. Com o destaque do tema perto de uma cor de sentimento, passe um cinza neutro.
"""
import argparse
import concurrent.futures
import pathlib
import re
import sys
import tempfile

from cena import fotografar

# viewBox 48x48; só formas simples, com o detalhe que diz o assunto
DESENHOS = {
    "moeda": "<circle cx='24' cy='24' r='18'/><path d='M29 17c-2-3-11-3-11 2s12 3 12 9-10 6-13 2M24 11v4m0 18v4'/>",
    "recibo": "<path d='M11 6h26v36l-5-4-4 4-4-4-4 4-4-4-5 4Z'/><path d='M17 15h14M17 22h14M17 29h8'/>",
    "caixa": "<path d='M24 5l17 9v20l-17 9-17-9V14Z'/><path d='M7 14l17 9 17-9M24 23v20M15 9.5l17 9'/>",
    "pessoas": "<circle cx='18' cy='16' r='7'/><path d='M5 40c0-9 6-13 13-13s13 4 13 13'/><path d='M31 10a7 7 0 010 13M36 29c5 2 7 6 7 11'/>",
    "etiqueta": "<path d='M6 7h17l19 19-16 16L7 23Z'/><circle cx='15' cy='16' r='3'/>",
    "relogio": "<circle cx='24' cy='24' r='18'/><path d='M24 13v11l8 5'/>",
    "caminhao": "<path d='M4 12h24v22H4ZM28 20h9l7 8v6H28'/><circle cx='13' cy='36' r='4'/><circle cx='36' cy='36' r='4'/>",
    "percentual": "<path d='M11 37L37 11'/><circle cx='14' cy='14' r='5'/><circle cx='34' cy='34' r='5'/>",
    "balanca": "<path d='M24 7v34M14 41h20M8 13h32M8 13L3 26h10ZM40 13l-5 13h10Z'/>",
    "pino": "<path d='M24 43S10 29 10 19a14 14 0 0128 0c0 10-14 24-14 24Z'/><circle cx='24' cy='19' r='5'/>",
    "predio": "<path d='M10 42V7h20v35M30 20h9v22M5 42h38'/><path d='M16 14h2m6 0h2m-10 8h2m6 0h2m-10 8h2m6 0h2'/>",
    "calendario": "<path d='M7 11h34v31H7ZM7 20h34M15 6v9M33 6v9'/><path d='M15 28h4m10 0h4m-18 7h4'/>",
    "alvo": "<circle cx='22' cy='26' r='17'/><circle cx='22' cy='26' r='9'/><path d='M22 26L41 7M34 7h7v7'/>",
    "subida": "<path d='M6 35l12-12 8 7 16-18'/><path d='M31 12h11v11M6 42h36'/>",
    "pessoa-ok": "<circle cx='19' cy='15' r='8'/><path d='M5 41c0-10 6-14 14-14 4 0 7 1 9 3'/><path d='M29 36l5 5 9-10'/>",
    "ampulheta": "<path d='M11 6h26M11 42h26M14 6c0 12 10 13 10 18s-10 6-10 18M34 6c0 12-10 13-10 18s10 6 10 18'/>",
}


def svg(desenho, cor, tamanho=96):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{tamanho}' height='{tamanho}' viewBox='0 0 48 48' fill='none' "
            f"stroke='{cor}' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'>{DESENHOS[desenho]}</svg>")


def gerar(pasta, pares, cor, foto=True):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", cor):
        raise ValueError("cor precisa ser #RRGGBB: %r" % cor)
    for arquivo, desenho in pares.items():
        if desenho not in DESENHOS:
            raise ValueError("desenho desconhecido: %r (veja --lista)" % desenho)
        if not re.fullmatch(r"[A-Za-z0-9_-]+", arquivo):
            raise ValueError("nome de arquivo sem acento nem espaço: %r" % arquivo)
    pasta = pathlib.Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "previa.html").write_text(
        "<!doctype html><meta charset='utf-8'><body style='font:14px Segoe UI;display:flex;flex-wrap:wrap;gap:20px'>"
        + "".join(f"<figure style='margin:8px;text-align:center'>{svg(d, cor)}<figcaption>{a}</figcaption></figure>"
                  for a, d in pares.items()), encoding="utf-8")
    feitos = []
    if foto:
        with tempfile.TemporaryDirectory() as tmp:
            def um(par):
                html = pathlib.Path(tmp) / f"{par[0]}.html"
                html.write_text("<!doctype html><style>html,body{margin:0;background:transparent}svg{display:block}"
                                "</style>" + svg(par[1], cor), encoding="utf-8")
                return par[0] if fotografar(html, pasta / f"{par[0]}.png", 96, 96) else None
            with concurrent.futures.ThreadPoolExecutor(4) as ex:
                feitos = [f for f in ex.map(um, pares.items()) if f]
    return {"icones": len(pares), "png": len(feitos), "pasta": str(pasta)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="ícones de linha para os cartões")
    ap.add_argument("pasta", nargs="?")
    ap.add_argument("pares", nargs="*", metavar="arquivo=desenho")
    ap.add_argument("--cor", help="destaque do tema; cinza neutro se ele for perto de cor de sentimento")
    ap.add_argument("--lista", action="store_true")
    a = ap.parse_args()
    if a.lista:
        print(" ".join(sorted(DESENHOS)))
        sys.exit(0)
    if not a.pasta or not a.cor or not a.pares or any("=" not in p for p in a.pares):
        ap.error("informe a pasta, --cor e ao menos um arquivo=desenho")
    try:
        r = gerar(a.pasta, dict(p.split("=", 1) for p in a.pares), a.cor)
    except ValueError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    print(r)
    sys.exit(0 if r["png"] == r["icones"] else 1)
