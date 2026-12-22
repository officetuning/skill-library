#!/usr/bin/env python3
"""Confere a tabela `Dicionário` do modelo contra o próprio modelo (descrição `///` e fórmula DAX).

Uso:
    python conferir_dicionario.py <Projeto>.SemanticModel/definition

O dicionário é um JSON comprimido, em base64, dentro da partição M: depois de uma mudança no
modelo ele fica para trás sem que nada acuse. Este script decodifica as linhas e compara, por
tabela e campo ou medida: linha que falta, linha que sobrou, descrição do campo, descrição da
tabela e fórmula DAX (com os espaços normalizados).

Saída: 0 = dicionário confere; 1 = há divergência; 2 = não achou ou não leu a tabela `Dicionário`.
Só lê arquivos; não altera nada.
"""
from __future__ import annotations

import base64
import json
import pathlib
import re
import sys
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tmdl_parser import caminho_longo, parse_model  # noqa: E402

COLUNAS = ["Tabela", "Descrição da Tabela", "Tipo", "Campo/Medida", "Fórmula DAX", "Descrição", "Tipo de Dados"]
BASE64 = re.compile(r'Binary\.FromText\(\s*"([A-Za-z0-9+/=\s]+)"')


class FormatoDoMotor(ValueError):
    """Conteúdo que o Python lê, mas o motor M do Power BI recusa."""


def normalizar(texto) -> str:
    return re.sub(r"\s+", " ", texto or "").strip()


def ler_linhas(arquivo: pathlib.Path) -> list[dict]:
    achado = BASE64.search(arquivo.read_text(encoding="utf-8-sig"))
    if not achado:
        raise ValueError("a partição não tem Binary.FromText com o conteúdo em base64")
    bruto = base64.b64decode(re.sub(r"\s+", "", achado.group(1)))
    dados = None
    for janela in (-15, 15, 47):  # deflate puro, zlib, gzip
        try:
            dados = json.loads(zlib.decompress(bruto, janela).decode("utf-8-sig"))
        except (zlib.error, ValueError):
            continue
        if janela != -15:
            # Python lê os três, mas Binary.Decompress(..., Compression.Deflate) do Power Query só lê o puro
            raise FormatoDoMotor("o conteúdo está em " + ("zlib" if janela == 15 else "gzip") + ", e o Power Query "
                                 "(Compression.Deflate) só lê deflate puro: o refresh daria DataFormat.Error. "
                                 "Regrave com zlib.compressobj(9, zlib.DEFLATED, -15)")
        break
    if dados is None:
        raise ValueError("não foi possível descomprimir o conteúdo do dicionário")
    linhas = []
    for linha in dados:
        if isinstance(linha, dict):
            linhas.append({c: linha.get(c) for c in COLUNAS})
        else:
            linhas.append(dict(zip(COLUNAS, linha)))
    return linhas


def curto(texto, n=70) -> str:
    texto = normalizar(texto)
    return texto if len(texto) <= n else texto[: n - 1] + "…"


def conferir(definicao) -> tuple[int, list[str]]:
    d = caminho_longo(definicao)
    arquivo = next((p for p in (d / "tables").glob("*.tmdl") if p.stem.casefold() in ("dicionário", "dicionario")), None)
    if arquivo is None:
        return 2, ["Tabela `Dicionário` não encontrada em tables/."]
    try:
        linhas = ler_linhas(arquivo)
    except FormatoDoMotor as erro:
        return 1, [f"Dicionário que o Power BI não abre: {erro}."]
    except ValueError as erro:
        return 2, [f"Não consegui ler o dicionário: {erro}."]
    modelo = parse_model(d)
    esperado = {}
    for t in modelo["tabelas"]:
        for tipo, itens in (("Medida", t["medidas"]), ("Campo", t["colunas"])):
            for o in itens:
                esperado[(t["nome"], o["nome"], tipo)] = (t, o)
    em_linhas = {}
    for l in linhas:
        tipo = "Medida" if l["Tipo"] == "Medida" else "Campo"
        em_linhas[(l["Tabela"], l["Campo/Medida"], tipo)] = l
    achados = []
    for chave in sorted(set(esperado) - set(em_linhas)):
        achados.append(f"Falta no dicionário: {chave[0]}[{chave[1]}] ({chave[2].lower()}).")
    for chave in sorted(set(em_linhas) - set(esperado)):
        achados.append(f"Sobra no dicionário (não existe no modelo): {chave[0]}[{chave[1]}].")
    for chave, (t, o) in esperado.items():
        l = em_linhas.get(chave)
        if not l:
            continue
        onde = f"{chave[0]}[{chave[1]}]"
        if normalizar(l["Descrição"]) != normalizar(o["descricao"]):
            achados.append(f"Descrição diferente em {onde}: dicionário \"{curto(l['Descrição'])}\" x modelo \"{curto(o['descricao'])}\".")
        if normalizar(l["Descrição da Tabela"]) != normalizar(t["descricao"]):
            achados.append(f"Descrição da tabela diferente em {onde}: dicionário \"{curto(l['Descrição da Tabela'])}\" x modelo \"{curto(t['descricao'])}\".")
        if chave[2] == "Medida" and normalizar(l["Fórmula DAX"]) != normalizar(o["expressao"]):
            achados.append(f"Fórmula diferente em {onde}: dicionário \"{curto(l['Fórmula DAX'])}\" x modelo \"{curto(o['expressao'])}\".")
    return (1 if achados else 0), achados


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    codigo, achados = conferir(sys.argv[1])
    for a in achados:
        print(a)
    if codigo == 0:
        print("Dicionário confere com o modelo (linhas, descrições e fórmulas).")
    elif codigo == 1:
        print(f"\n{len(achados)} divergência(s). Regere o dicionário a partir do modelo (dicionario-de-dados.md).")
    return codigo


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
