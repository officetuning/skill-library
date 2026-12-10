#!/usr/bin/env python3
"""Autoteste do gerador de manuais, com projeto mínimo inventado (só biblioteca padrão).

Uso:
    python autoteste_manual.py
"""
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from autoteste_qa import caso, conferir, escrever  # noqa: E402
import autoteste_qa as base  # noqa: E402

P = [{"nome": "Visão Geral", "tipo": "pagina"}, {"nome": "Detalhe", "tipo": "detalhe"}]


def testar_texto(T):
    import manual_texto as mt

    titulos = [s["titulo"] for s in mt.secoes("usuario", P)]
    conferir("texto: usuário tem uma seção por página",
             "Página: Visão Geral" in titulos and "Página: Detalhe" in titulos, str(titulos))
    conferir("texto: seções fixas do usuário",
             {"Para que serve", "De onde vêm os dados", "Navegar e filtrar", "Glossário"} <= set(titulos), str(titulos))
    conferir("texto: técnico não tem seção por página",
             not any(s["titulo"].startswith("Página:") for s in mt.secoes("tecnico", P)))
    lido = mt.ler(mt.esqueleto("usuario", P))
    conferir("texto: esqueleto tem todas as seções e todas vazias",
             list(lido) == titulos and not any(lido.values()), str(lido))
    lido = mt.ler("﻿## A\r\n\r\n- x\r\n- y\r\n")
    conferir("texto: BOM e CRLF", lido == {"A": [("lista", ["x", "y"])]}, str(lido))
    lido = mt.ler("## A\nlinha um\nlinha dois\n\n### Sub\n| a | b |\n|---|---|\n| 1 | 2 |\n<!-- fora\n## não é seção -->\n")
    conferir("texto: parágrafo, subtítulo, tabela e comentário",
             lido == {"A": [("p", "linha um linha dois"), ("h3", "Sub"), ("tabela", [["a", "b"], ["1", "2"]])]}, str(lido))


def main():
    T = pathlib.Path(tempfile.mkdtemp(prefix="manual-"))
    try:
        for nome, funcao in sorted((n, f) for n, f in globals().items() if n.startswith("testar_")):
            funcao(T)
    finally:
        shutil.rmtree(base.real(T), ignore_errors=True)
    if base.falhas:
        print(f"\n{len(base.falhas)} falha(s) em {base.total} casos")
        sys.exit(1)
    print(f"\nAutoteste aprovado: {base.total} casos")


if __name__ == "__main__":
    main()
