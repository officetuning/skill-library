#!/usr/bin/env python3
"""Mostra as regras que a revisão final cobra, por fase de montagem do relatório.

Uso:
  regua.py <fase> [<fase> ...]   regras das fases (plano, modelo, fundos, paginas, visuais, detalhe-dica, svg, fechamento)
  regua.py --plano               seção "o que será cobrado" para o plano que a pessoa aprova (todas as fases de construção)
  regua.py --fases               lista as fases

Lê bi-qa-documentacao/references/regras-por-fase.json, o mesmo catálogo que o autoteste mantém em sincronia com o
auditor: o que se lê aqui antes de montar é o que a auditoria cobra depois.
"""
import json
import pathlib
import sys

CATALOGO = pathlib.Path(__file__).resolve().parents[2] / "bi-qa-documentacao/references/regras-por-fase.json"
CONSTRUCAO = ["modelo", "fundos", "paginas", "visuais", "detalhe-dica", "svg"]


def main(argumentos):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if not CATALOGO.is_file():
        print(f"Catálogo não encontrado: {CATALOGO}")
        return 2
    cat = json.loads(CATALOGO.read_text(encoding="utf-8"))
    fases, regras = cat["fases"], cat["regras"]
    if not argumentos or argumentos == ["--fases"]:
        for f, d in fases.items():
            print(f"{f}: {d}")
        return 0 if argumentos else 2
    plano = argumentos == ["--plano"]
    pedidas = CONSTRUCAO if plano else argumentos
    desconhecidas = [f for f in pedidas if f not in fases]
    if desconhecidas:
        print("Fase desconhecida: " + ", ".join(desconhecidas) + ". Fases: " + ", ".join(fases))
        return 2
    for f in pedidas:
        print(f"## {f}: {fases[f]}")
        for r in (r for r in regras if r["fase"] == f):
            print(f"- {r['id']} {r['regra']}" + ("" if plano else f"\n  confere: {r['confere']} (skill {r['skill']})"))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
