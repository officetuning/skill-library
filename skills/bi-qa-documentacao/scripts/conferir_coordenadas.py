#!/usr/bin/env python3
"""Diz se cada latitude e longitude cai dentro do município que a linha diz, pela malha oficial do IBGE (só Brasil).

Uso:
    python conferir_coordenadas.py <arquivo.csv> --codigo "<coluna>" --lat "<coluna>" --lon "<coluna>" --malha <pasta>

Nomes trocados entre si e sinal invertido não mudam nenhum total: só o mapa mostra, e com milhares de pontos ninguém vê.
--codigo é a coluna com o código do IBGE de 7 dígitos. O script baixa a malha de cada estado do arquivo para a pasta de
--malha (endereço público do IBGE; só o código do estado sai do computador) e a reaproveita na próxima vez.
O contorno é simplificado: ponto a menos de --folga km (padrão 5) da divisa do próprio município é aceito.
O arquivo da pessoa nunca é mudado. Endereço dentro do município certo e na rua errada passa: o script não vê.
Saída 0: todos no lugar. 1: há ponto fora, vazio ou com código que não existe. 2: não deu para conferir.
"""
import argparse
import csv
import json
import math
import pathlib
import sys
import urllib.request

ENDERECO = ("https://servicodados.ibge.gov.br/api/v3/malhas/estados/{uf}"
            "?formato=application/vnd.geo%2Bjson&qualidade=intermediaria&intrarregiao=municipio")
ESTADOS = {"11", "12", "13", "14", "15", "16", "17", "21", "22", "23", "24", "25", "26", "27", "28", "29", "31", "32", "33",
           "35", "41", "42", "43", "50", "51", "52", "53"}


def ler_csv(caminho):
    for codificacao in ("utf-8-sig", "cp1252"):
        try:
            with open(caminho, encoding=codificacao, newline="") as f:
                texto = f.read()
            break
        except UnicodeDecodeError:
            continue
    cabecalho = texto.split("\n", 1)[0]
    separador = max(";,\t|", key=cabecalho.count)
    return list(csv.DictReader(texto.splitlines(), delimiter=separador))


def numero(texto):
    try:
        return float(str(texto).strip().replace(",", "."))
    except ValueError:
        return None


def malha_do_estado(uf, pasta):
    """{código do município: [polígonos]}; cada polígono é [contorno, furos...]."""
    arquivo = pasta / f"malha-{uf}.json"
    if not arquivo.is_file():
        pasta.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(ENDERECO.format(uf=uf), timeout=60) as r:
            bruto = r.read()
        json.loads(bruto)  # resposta que não é a malha não fica guardada
        arquivo.write_bytes(bruto)
    saida = {}
    for f in json.loads(arquivo.read_text(encoding="utf-8"))["features"]:
        g = f["geometry"]
        saida[str(f["properties"]["codarea"])] = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    return saida


def no_anel(x, y, anel):
    dentro = False
    for (x1, y1, *_), (x2, y2, *_) in zip(anel, anel[1:] + anel[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            dentro = not dentro
    return dentro


def dentro(x, y, poligonos):
    return any(no_anel(x, y, p[0]) and not any(no_anel(x, y, furo) for furo in p[1:]) for p in poligonos)


def distancia_km(x, y, poligonos):
    """Até a divisa mais próxima, num plano local (basta para dezenas de quilômetros)."""
    kx, ky = 111.32 * math.cos(math.radians(y)), 110.57
    menor = math.inf
    for p in poligonos:
        for anel in p:
            for (x1, y1, *_), (x2, y2, *_) in zip(anel, anel[1:] + anel[:1]):
                ax, ay, bx, by = (x1 - x) * kx, (y1 - y) * ky, (x2 - x) * kx, (y2 - y) * ky
                dx, dy = bx - ax, by - ay
                t = 0 if dx == dy == 0 else max(0, min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
                menor = min(menor, math.hypot(ax + t * dx, ay + t * dy))
    return menor


def conferir(linhas, coluna, lat, lon, pasta, folga):
    malhas, problemas, certos = {}, [], 0
    for i, linha in enumerate(linhas, 2):
        codigo = str(linha.get(coluna) or "").strip().removesuffix(".0")
        y, x = numero(linha.get(lat)), numero(linha.get(lon))
        if y is None or x is None:
            problemas.append(f"linha {i}, {codigo}: latitude ou longitude vazia ou que não é número")
            continue
        if len(codigo) != 7 or codigo[:2] not in ESTADOS:
            problemas.append(f"linha {i}: '{codigo}' não é código do IBGE de 7 dígitos")
            continue
        uf = codigo[:2]
        if uf not in malhas:
            malhas[uf] = malha_do_estado(uf, pasta)
        proprio = malhas[uf].get(codigo)
        if proprio is None:
            problemas.append(f"linha {i}: {codigo} não existe na malha do IBGE")
        elif dentro(x, y, proprio) or distancia_km(x, y, proprio) <= folga:
            certos += 1
        else:
            outro = next((c for c, p in malhas[uf].items() if c != codigo and dentro(x, y, p)), None)
            onde = f"cai em {outro}" if outro else "fora do estado (sinal ou ordem trocada?)"
            problemas.append(f"linha {i}, {codigo}: {distancia_km(x, y, proprio):.0f} km fora; {onde}")
    return certos, problemas


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo")
    ap.add_argument("--codigo", required=True)
    ap.add_argument("--lat", required=True)
    ap.add_argument("--lon", required=True)
    ap.add_argument("--malha", required=True, help="pasta onde a malha do IBGE fica guardada")
    ap.add_argument("--folga", type=float, default=5.0, help="km aceitos além da divisa")
    a = ap.parse_args()
    try:
        linhas = ler_csv(a.arquivo)
        faltam = [c for c in (a.codigo, a.lat, a.lon) if not linhas or c not in linhas[0]]
        if faltam:
            print(f"Não conferido: {'arquivo sem linhas' if not linhas else 'não achei a coluna ' + ', '.join(faltam)}.")
            return 2
        certos, problemas = conferir(linhas, a.codigo, a.lat, a.lon, pathlib.Path(a.malha), a.folga)
    except (OSError, ValueError, KeyError) as erro:
        print(f"Não conferido: {erro}")
        return 2
    for p in problemas[:40]:
        print(f"- {p}")
    if len(problemas) > 40:
        print(f"- e mais {len(problemas) - 40}")
    print(f"{certos} de {len(linhas)} pontos no município certo; {len(problemas)} a corrigir. Confira cada um na fonte antes de trocar.")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
