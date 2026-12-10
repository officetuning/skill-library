#!/usr/bin/env python3
"""Procura dado sensível na devolutiva antes de o aluno revisar: e-mail, caminho de arquivo e valor.

Uso:
    python checar_devolutiva.py devolutiva-AAAA-MM-DD.md

Sai com 0 sem achado, 1 com achado e 2 se não conseguir ler. Nome de empresa ou de pessoa
o script NÃO detecta: isso é releitura de quem escreve e revisão do aluno.
"""
import pathlib
import re
import sys

PADROES = (
    ("email", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("caminho", re.compile(r"(?<![\w])[A-Za-z]:[\\/][^\s\"'`]*|\\\\[\w.-]+\\[^\s\"'`]+|(?<![\w.])/(?:home|Users)/[^\s\"'`]+")),
    ("valor", re.compile(r"(?:R\$|US\$|\$|€|£)\s?\d[\d.,]*")),
)


def achados(texto):
    """[(linha, tipo, trecho)] na ordem em que aparecem."""
    saida = []
    for numero, linha in enumerate(texto.lstrip("\ufeff").splitlines(), 1):
        da_linha = [(m.start(), numero, tipo, m[0]) for tipo, padrao in PADROES for m in padrao.finditer(linha)]
        saida += [item[1:] for item in sorted(da_linha)]
    return saida


def main():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        texto = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as erro:
        print(f"Não foi possível ler: {erro}", file=sys.stderr)
        return 2
    lista = achados(texto)
    for numero, tipo, trecho in lista:
        print(f"linha {numero}: {tipo}: {trecho}")
    print(f"{len(lista)} achado(s): corrija e rode de novo." if lista else
          "Sem e-mail, caminho ou valor. Releia atrás de nomes de empresa e de pessoa.")
    return 1 if lista else 0


if __name__ == "__main__":
    sys.exit(main())
