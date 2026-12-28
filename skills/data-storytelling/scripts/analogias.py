#!/usr/bin/env python3
"""Sugere comparações do dia a dia para um número ("equivale a 3 Maracanãs lotados").

  python analogias.py 250000 pessoas
  python analogias.py 12000 km            (converte para a unidade do banco)
  python analogias.py 5000 m --medida altura
  python analogias.py --lista

Lê references/medidas-para-analogias.csv (valor, precisão e fonte de cada medida).
Só sugere: quem escolhe a comparação que o leitor reconhece é a pessoa.
"""
import argparse
import csv
import pathlib
import re
import sys

BANCO = pathlib.Path(__file__).resolve().parent.parent / "references" / "medidas-para-analogias.csv"
UNIDADES = {  # unidade digitada: (unidade do banco, fator)
    "pessoas": ("pessoas", 1), "m": ("m", 1), "km": ("m", 1000), "cm": ("m", .01), "mm": ("m", .001),
    "m²": ("m²", 1), "m2": ("m²", 1), "ha": ("m²", 1e4), "km²": ("m²", 1e6), "km2": ("m²", 1e6),
    "m³": ("m³", 1), "m3": ("m³", 1), "l": ("m³", .001), "litros": ("m³", .001),
    "kg": ("kg", 1), "g": ("kg", .001), "t": ("kg", 1000), "s": ("s", 1), "min": ("s", 60), "h": ("s", 3600),
    "dias": ("s", 86400),
}


def ler():
    with open(BANCO, encoding="utf-8-sig", newline="") as f:
        return [dict(r, valor=float(r["Valor"].replace(",", "."))) for r in csv.DictReader(f, delimiter=";")]


def do_texto(t):
    """Número digitado à brasileira: 250.000 é milhar; 2,5 e 2.5 são decimais."""
    t = t.strip()
    if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+(,\d+)?", t):
        t = t.replace(".", "")
    return float(t.replace(",", "."))


def numero(x):
    casas = 0 if x >= 100 or abs(x - round(x)) < .005 else 1 if x >= 10 else 2
    return f"{x:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def sugerir(valor, unidade, medida=None, minimo=.5, maximo=1000):
    """Vezes que cada item do banco cabe no valor; as mais fáceis de imaginar (1 a 20) primeiro."""
    if unidade.lower() not in UNIDADES:
        raise ValueError(f"unidade desconhecida: {unidade}. Use: {' '.join(sorted(UNIDADES))}")
    if valor <= 0:
        raise ValueError("o valor precisa ser maior que zero")
    base, fator = UNIDADES[unidade.lower()]
    achados = []
    for r in ler():
        if r["Unidade"] != base or (medida and r["Medida"] != medida):
            continue
        vezes = valor * fator / r["valor"]
        if minimo <= vezes <= maximo:
            achados.append((0 if 1 <= vezes <= 20 else 1, vezes, r))
    return [(v, r) for _, v, r in sorted(achados, key=lambda t: t[:2])]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="comparações para um número")
    ap.add_argument("valor", nargs="?", help="250000, 250.000 ou 2,5")
    ap.add_argument("unidade", nargs="?")
    ap.add_argument("--medida", help="só esta medida: capacidade, altura, distância, peso...")
    ap.add_argument("--lista", action="store_true")
    a = ap.parse_args()
    if a.lista:
        for r in ler():
            print(f"{r['Assunto']} · {r['Medida']}: {r['Valor']} {r['Unidade']} ({r['Precisão']})")
        return 0
    if not a.valor or not a.unidade:
        ap.error("informe o valor e a unidade, por exemplo: 250000 pessoas")
    try:
        achados = sugerir(do_texto(a.valor), a.unidade, a.medida)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    if not achados:
        print("nenhuma comparação boa no banco; pesquise uma medida com fonte e registre no projeto")
        return 1
    for vezes, r in achados:
        print(f"{numero(vezes)} × {r['Assunto']} ({r['Medida']}; {r['Precisão']}{'; ' + r['Observação'] if r['Observação'] else ''})")
        print(f"    {r['Fonte']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
