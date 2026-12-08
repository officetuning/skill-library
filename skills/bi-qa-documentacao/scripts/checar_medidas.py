#!/usr/bin/env python3
"""Acusa medidas fora do padrão: concentradas em tabela só de medidas ou comparativo fora da regra.

Uso:
    python checar_medidas.py "<Projeto>.SemanticModel/definition" [--minimo 5]

A orientação de modelagem é distribuir as medidas pelas tabelas a que pertencem e
organizá-las por pasta de exibição ("Distribute measures across relevant tables",
microsoft/skills-for-fabric, semantic-model-authoring). Uma tabela é tratada como
"só de medidas" quando guarda pelo menos --minimo medidas e não tem coluna visível.
Acusa também a tabela **vazia** (sem coluna e sem medida), que o Desktop não carrega.
No comparativo com o ano anterior (medida-base que tem `(AA)`), confere também o formato do
`(Δ%)` e a pasta de exibição `<base> Δ` de toda a família
(`powerbi-visuais/references/comparativo-ano-anterior.md`).
Sai com código 1 se encontrar alguma. Para mover, use `mover_medidas.py`.
"""
import argparse
import collections
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tmdl_parser as tp  # noqa: E402

for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def oculta(coluna):
    return "isHidden" in coluna.get("props", {}) or coluna.get("oculta", False)


FORMATO_DELTA_PCT = "#,0.00%;(#,0.00%);#,0.00%"
SUFIXOS = (" (AV)", " (AA)", " (Δ)", " (Δ%)", " (Δi)", " (Δ Cor)")


def desvios_do_comparativo(modelo):
    """(regra, detalhe) das famílias (AV)/(AA)/(Δ…) fora do formato ou da pasta."""
    medidas = [m for t in modelo["tabelas"] for m in t["medidas"]]
    nomes = {m["nome"] for m in medidas}
    saida = []
    for m in medidas:
        sufixo = next((s for s in SUFIXOS if m["nome"].endswith(s)), None)
        if not sufixo:
            continue
        base = m["nome"][:-len(sufixo)]
        if base + " (AA)" not in nomes:
            continue
        if sufixo == " (Δ%)" and m["props"].get("formatString") != FORMATO_DELTA_PCT:
            saida.append((f"formato do (Δ%) diferente de {FORMATO_DELTA_PCT}",
                          f"{m['nome']}: {m['props'].get('formatString', '(sem formato)')}"))
        pasta = m["props"].get("displayFolder", "")
        if pasta.replace("/", "\\").split("\\")[-1] != base + " Δ":
            saida.append(("medida do comparativo fora da pasta '<base> Δ'", f"{m['nome']}: {pasta or '(sem pasta)'}"))
    return saida


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("definicao")
    ap.add_argument("--minimo", type=int, default=5)
    a = ap.parse_args()
    modelo = tp.parse_model(pathlib.Path(a.definicao))
    total = sum(len(t["medidas"]) for t in modelo["tabelas"])
    achadas = []
    for t in modelo["tabelas"]:
        n = len(t["medidas"])
        if n >= a.minimo and all(oculta(c) for c in t["colunas"]):
            achadas.append((t["nome"], n, collections.Counter(m["props"].get("displayFolder", "(sem pasta)") for m in t["medidas"])))
    print(f"{total} medidas no modelo")
    for nome, n, pastas in achadas:
        print(f"## tabela só de medidas: {nome} ({n} de {total})")
        for pasta, q in pastas.most_common():
            print(f"    {q:3} em {pasta}")
    sem_nada = [t["nome"] for t in modelo["tabelas"] if not t["colunas"] and not t["medidas"] and t.get("modo") != "calculationGroup"]
    for nome in sem_nada:
        print(f"## tabela vazia (o Desktop desabilita o carregamento): {nome}")
    print(f"\n{len(achadas)} tabela(s) só de medidas; {len(sem_nada)} vazia(s).")
    desvios = collections.defaultdict(list)
    for regra, detalhe in desvios_do_comparativo(modelo):
        desvios[regra].append(detalhe)
    for regra, itens in desvios.items():
        print(f"## {regra} ({len(itens)})")
        for item in itens[:12]:
            print("   ", item)
        if len(itens) > 12:
            print("    ...")
    n_desvios = sum(map(len, desvios.values()))
    print(f"{n_desvios} desvio(s) no comparativo com o ano anterior.")
    sys.exit(1 if achadas or sem_nada or n_desvios else 0)


if __name__ == "__main__":
    main()
