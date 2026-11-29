#!/usr/bin/env python3
"""Confere o cabeçalho (frontmatter) de cada skills/*/SKILL.md, só com a biblioteca padrão.

Uso:
    python checar_cabecalhos.py [pasta do repositório]

Um cabeçalho com YAML inválido não impede a instalação: o Claude Code carrega a skill sem
nome nem descrição. A conferência cobre o formato usado aqui, uma linha "chave: valor"
por campo. Sai com código 1 se algum cabeçalho tiver problema e 2 se não achar skills.
Para a conferência completa, use também `claude plugin validate .`.
"""
import json
import pathlib
import re
import sys

OBRIGATORIOS = ("name", "description")
NAO_INICIA = tuple("[]{}&*!|>%@`#,\"'") + ("- ", "? ", ": ")


def problema_do_valor(valor):
    if valor.startswith('"'):
        try:
            lido = json.loads(valor)
        except ValueError:
            return "aspas duplas sem fechar ou com aspas internas sem barra"
        return "" if lido.strip() else "valor vazio"
    if valor.startswith("'"):
        if len(valor) < 2 or not valor.endswith("'") or "'" in valor[1:-1].replace("''", ""):
            return "aspas simples sem fechar ou com apóstrofo não duplicado"
        return "" if valor[1:-1].strip() else "valor vazio"
    if not valor:
        return "valor vazio"
    if ": " in valor or valor.endswith(":"):
        return "contém ': ' sem aspas (coloque o valor entre aspas)"
    if " #" in valor:
        return "contém ' #' sem aspas (o resto vira comentário)"
    if valor.startswith(NAO_INICIA):
        return "começa com caractere reservado do YAML (coloque o valor entre aspas)"
    return ""


def conferir(arquivo):
    texto = arquivo.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    bloco = re.match(r"---\n(.*?)\n---\n", texto, re.S)
    if not bloco:
        return ["sem cabeçalho entre linhas '---' no começo do arquivo"]
    achados, chaves = [], []
    for linha in bloco.group(1).split("\n"):
        campo = re.match(r"([A-Za-z][\w-]*):(?: +(.*))?$", linha)
        if not campo:
            achados.append(f"linha fora do formato 'chave: valor': {linha[:60]!r}")
            continue
        chave, valor = campo.group(1), (campo.group(2) or "").rstrip()
        if chave in chaves:
            achados.append(f"campo '{chave}' repetido")
        chaves.append(chave)
        if problema := problema_do_valor(valor):
            achados.append(f"campo '{chave}': {problema}")
    achados += [f"falta o campo '{c}'" for c in OBRIGATORIOS if c not in chaves]
    return achados


def main():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    raiz = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    arquivos = sorted(raiz.glob("skills/*/SKILL.md"))
    if not arquivos:
        print(f"Nenhum skills/*/SKILL.md em {raiz}", file=sys.stderr)
        return 2
    ruins = 0
    for arquivo in arquivos:
        for achado in conferir(arquivo):
            ruins += 1
            print(f"{arquivo.parent.name}: {achado}")
    if ruins:
        return 1
    print(f"Cabeçalhos conferidos: {len(arquivos)} skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())
