#!/usr/bin/env python3
"""Mostra as regras que a revisão final cobra, por fase de montagem do relatório.

Uso:
  regua.py <fase> [<fase> ...]   regras das fases (plano, modelo, fundos, paginas, visuais, detalhe-dica, svg, fechamento)
  regua.py --plano               seção "o que será cobrado" para o plano que a pessoa aprova (todas as fases de construção)
  regua.py --fases               lista as fases
  regua.py --recibo <fase> <arquivo>   confere se o recibo da fase tem uma linha por regra (veja abaixo)

Recibo: um arquivo de texto do projeto (por exemplo "Conferência das regras.md") com uma linha por regra da fase:
  - PA2: conferido: vão medido entre os 4 visuais da Visão Geral, todos 16
  - PA9: não se aplica: relatório sem Início personalizado
Linha sem "conferido" ou "não se aplica" e sem o como/porquê depois não vale. Sem recibo completo, a fase não terminou.

Lê bi-qa-documentacao/references/regras-por-fase.json, o mesmo catálogo que o autoteste mantém em sincronia com o
auditor: o que se lê aqui antes de montar é o que a auditoria cobra depois.
"""
import json
import pathlib
import re
import sys

CATALOGO = pathlib.Path(__file__).resolve().parents[2] / "bi-qa-documentacao/references/regras-por-fase.json"
CONSTRUCAO = ["modelo", "fundos", "paginas", "visuais", "detalhe-dica", "svg"]
LINHA_DO_RECIBO = re.compile(r"^\s*[-*]?\s*([A-Z]{2}\d+)\s*:\s*(conferido|n[ãa]o se aplica)\s*:\s*(\S.*)$", re.I)


def faltam_no_recibo(regras, fase, texto):
    """Ids das regras da fase sem linha válida no recibo."""
    feitas = {m[1].upper() for linha in texto.splitlines() if (m := LINHA_DO_RECIBO.match(linha))}
    return [r["id"] for r in regras if r["fase"] == fase and r["id"] not in feitas]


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
    if argumentos and argumentos[0] == "--recibo":
        if len(argumentos) != 3 or argumentos[1] not in fases:
            print("Uso: regua.py --recibo <fase> <arquivo do recibo>. Fases: " + ", ".join(fases))
            return 2
        try:
            texto = pathlib.Path(argumentos[2]).read_text(encoding="utf-8-sig")
        except OSError as erro:
            print(f"Recibo não encontrado: {erro}")
            return 2
        faltam = faltam_no_recibo(regras, argumentos[1], texto)
        if faltam:
            print(f"Recibo da fase {argumentos[1]} incompleto. Faltam: " + ", ".join(faltam))
            return 1
        print(f"Recibo da fase {argumentos[1]} completo.")
        return 0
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
