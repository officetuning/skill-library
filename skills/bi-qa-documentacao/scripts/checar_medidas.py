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
E as casas decimais: **uma** casa só em percentual, pontos percentuais e valor abreviado em
mil, mi ou bi (`powerbi-visuais/references/cartoes-e-titulos.md`). Olha o `formatString` de
medidas e colunas e o `FORMAT` com formato literal. Coordenada de SVG (`"en-US"` ou
`SUBSTITUTE(..., ",", ".")`) fica de fora; `FORMAT` sem unidade reconhecida ao lado só vai para
"conferir". Não olha formato dinâmico nem funções do usuário.
Acusa letra fora de aspas em formato numérico, no `formatString` e no `FORMAT`: `US$ #,0` aparece
quebrado no cartão; o certo é `"US$" #,0`.
Acusa a vírgula usada como decimal: `R$ 0,00` no formato lê a vírgula como separador de milhar e mostra "000" no zero; o certo
é `0.00`, e o Power BI troca pelo sinal do idioma.
Acusa medida e coluna com o mesmo nome **na mesma tabela** (sem diferenciar maiúsculas): o Desktop não abre o projeto.
Acusa a medida visível (em tabela visível) sem `formatString` nem formato dinâmico: texto leva `@`
(`powerbi-boas-praticas/references/regras-bpa.md`, 6.1).
Acusa a tabela calculada com `CALENDAR` ou `GENERATESERIES` que usa `MIN`/`MAX` da fato sem `COALESCE`: o Desktop
avalia a tabela ao abrir, mesmo sem dados, e recusa argumento em branco
(`powerbi-boas-praticas/references/tabela-calculada-e-periodo.md`, seção 4).
Acusa a tabela calculada cuja expressão chama uma medida que (direta ou por outras medidas) lê a própria tabela:
dependência circular, que o Desktop recusa (mesma referência, seção 5).
Sai com código 1 se encontrar alguma. Para mover, use `mover_medidas.py`.
"""
import argparse
import collections
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tmdl_parser as tp  # noqa: E402
from checar_svg import chamadas, literal, separar  # noqa: E402

for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def oculta(coluna):
    return "isHidden" in coluna.get("props", {}) or coluna.get("oculta", False)


FORMATO_DELTA_PCT = "#,0.00%;(#,0.00%);#,0.00%"
SUFIXOS = (" (AV)", " (AA)", " (Δ)", " (Δ%)", " (Δi)", " (Δ Cor)", " (Δi Cor)")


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


UMA_CASA = re.compile(r"\.[0#](?![0#])")
TEXTO_DO_FORMATO = re.compile(r'"[^"]*"|\\.')
ABREVIADO = r"(?:mil|mi|bi)\b"
UNIDADE_NO_FORMATO = re.compile(r"\bp\.?p\b|\b" + ABREVIADO)
UNIDADE_DEPOIS = re.compile(r"\s*(?:%|pp\b|p\.p\.|" + ABREVIADO + ")")
MOEDA_ANTES = re.compile(r"(?:R\$|US\$|€|£)\s*$")
MULTIPLO_DEPOIS = re.compile(r"\s*×")


def uma_casa(formato):
    """Formato com exatamente uma casa que não é percentual, pp nem valor abreviado."""
    simbolos = TEXTO_DO_FORMATO.sub("", formato)
    textos = " ".join(TEXTO_DO_FORMATO.findall(formato)).replace('"', " ")
    return bool(UMA_CASA.search(simbolos)) and not (
        "%" in simbolos
        or re.search(r"[0#],+(?=\.)", simbolos)  # vírgula de escala: mil, mi, bi
        or UNIDADE_NO_FORMATO.search(textos))


def formato_ambiguo(formato):
    """Letras fora de aspas que o motor pode ler como data ou hora num formato numérico (US$ sem aspas)."""
    limpo = re.sub(r'"[^"]*"|\\.|[Ee][+-]0+', "", formato)
    if not re.search(r"[#0]", limpo):
        return []  # formato de data, texto (@) ou nomeado
    return sorted(set(re.findall(r"[dmyhsqwn]", limpo, re.I)))


def virgula_decimal(formato):
    """Trechos do formato com vírgula entre zeros ("0,00"): para o motor ela é separador de milhar, e o zero sai "000"."""
    return [t for t in re.sub(r'"[^"]*"|\\.', "", formato).split(";") if re.search(r"0,0", t)]


def zeros_a_mais(modelo):
    """'Tabela[nome]: formato' de cada formatString ou FORMAT com vírgula no lugar do ponto decimal."""
    saida = []
    for t in modelo["tabelas"]:
        for objeto in t["medidas"] + t["colunas"]:
            onde = f"{t['nome']}[{objeto['nome']}]"
            formato = objeto["props"].get("formatString", "")
            if virgula_decimal(formato):
                saida.append(f"{onde}: {formato}")
            codigo, cadeias = separar(objeto["expressao"] or "")
            for _, args in chamadas(codigo, "FORMAT"):
                no_dax = literal(args[1], cadeias) if len(args) > 1 else None
                if no_dax and virgula_decimal(no_dax):
                    saida.append(f'{onde}: FORMAT "{no_dax}"')
    return saida


def nomes_repetidos(modelo):
    """'Tabela[nome]' de cada medida com o nome de uma coluna da mesma tabela (o Desktop recusa abrir)."""
    saida = []
    for t in modelo["tabelas"]:
        colunas = {c["nome"].casefold() for c in t["colunas"]}
        saida += [f"{t['nome']}[{m['nome']}]" for m in t["medidas"] if m["nome"].casefold() in colunas]
    return saida


def letras_soltas(modelo):
    """'Tabela[nome]: formato' de cada formatString ou FORMAT numérico com letra fora de aspas."""
    saida = []
    for t in modelo["tabelas"]:
        for objeto in t["medidas"] + t["colunas"]:
            onde = f"{t['nome']}[{objeto['nome']}]"
            formato = objeto["props"].get("formatString", "")
            if formato_ambiguo(formato):
                saida.append(f"{onde}: {formato}")
            codigo, cadeias = separar(objeto["expressao"] or "")
            for _, args in chamadas(codigo, "FORMAT"):
                no_dax = literal(args[1], cadeias) if len(args) > 1 else None
                if no_dax and formato_ambiguo(no_dax):
                    saida.append(f'{onde}: FORMAT "{no_dax}"')
    return saida


def formats_no_dax(expressao):
    """(reprova, formato) de cada FORMAT com uma casa fora de percentual, pp e abreviado."""
    codigo, cadeias = separar(expressao)
    coordenadas = {args[0] for _, args in chamadas(codigo, "SUBSTITUTE")
                   if len(args) > 2 and literal(args[1], cadeias) == ","}
    for inicio, args in chamadas(codigo, "FORMAT"):
        formato = literal(args[1], cadeias) if len(args) > 1 else None
        if not formato or not uma_casa(formato):
            continue
        if len(args) > 2 and (literal(args[2], cadeias) or "").lower() == "en-us":
            continue
        nivel, fim = 0, len(codigo)
        for i in range(codigo.index("(", inicio), len(codigo)):
            nivel += {"(": 1, ")": -1}.get(codigo[i], 0)
            if not nivel:
                fim = i + 1
                break
        if codigo[inicio:fim] in coordenadas:
            continue
        depois = re.match(r"\s*&\s*§(\d+)§", codigo[fim:])
        if depois and UNIDADE_DEPOIS.match(cadeias[int(depois[1])]):
            continue
        antes = re.search(r"§(\d+)§\s*&\s*$", codigo[:inicio])
        reprova = (antes and MOEDA_ANTES.search(cadeias[int(antes[1])])
                   or depois and MULTIPLO_DEPOIS.match(cadeias[int(depois[1])]))
        yield bool(reprova), formato


def casas_decimais(modelo):
    """(reprovados, a conferir), cada item como 'Tabela[nome]: formato'."""
    reprovados, conferir = [], []
    for t in modelo["tabelas"]:
        for objeto in t["medidas"] + t["colunas"]:
            onde = f"{t['nome']}[{objeto['nome']}]"
            formato = objeto["props"].get("formatString", "")
            if uma_casa(formato):
                reprovados.append(f"{onde}: {formato}")
            for reprova, no_dax in formats_no_dax(objeto["expressao"] or ""):
                (reprovados if reprova else conferir).append(f'{onde}: FORMAT "{no_dax}"')
    return reprovados, conferir


def tabelas_calculadas(definicao):
    """{tabela: DAX da partição calculada}, lido dos .tmdl (o parser guarda só o fato de ser calculada)."""
    saida = {}
    for arq in sorted(pathlib.Path(definicao).glob("tables/*.tmdl")):
        linhas = arq.read_text(encoding="utf-8-sig").splitlines()
        tabela, i = None, 0
        while i < len(linhas):
            m = re.match(r"table\s+(.+?)\s*$", linhas[i])
            if m:
                tabela = tp._unquote(m[1])
            if tabela and re.match(r"\tpartition .*=\s*calculated\s*$", linhas[i]):
                i += 1
                corpo = []
                while i < len(linhas) and (not linhas[i].strip() or tp._indent(linhas[i]) >= 2):
                    corpo.append(linhas[i])
                    i += 1
                texto = "\n".join(corpo)
                texto = re.sub(r"^\s*mode:.*$|^\s*source\s*=\s*", "", texto, flags=re.M)
                saida[tabela] = (saida.get(tabela, "") + "\n" + texto).strip()
                continue
            i += 1
    return saida


def sem_comentarios(dax):
    return re.sub(r"//[^\n]*|--[^\n]*|/\*.*?\*/", "", dax, flags=re.S)


def calendario_sem_coalesce(calculadas):
    """Tabelas calculadas com CALENDAR/GENERATESERIES e MIN/MAX sem COALESCE, ISBLANK ou IF (em branco ao abrir sem dados)."""
    achadas = []
    for nome, dax in calculadas.items():
        dax = sem_comentarios(dax)
        if (re.search(r"\b(CALENDAR|GENERATESERIES)\s*\(", dax, re.I) and re.search(r"\b(MIN|MAX|MINX|MAXX)\s*\(", dax, re.I)
                and not re.search(r"\b(COALESCE|ISBLANK|IF)\s*\(", dax, re.I)):
            achadas.append(nome)
    return achadas


def dependencia_circular(modelo, calculadas):
    """'Tabela <- [medida]': a expressão da tabela calculada chega a uma medida que lê a própria tabela."""
    medidas = {m["nome"]: sem_comentarios(m.get("expressao") or "") for t in modelo["tabelas"] for m in t["medidas"]}
    bare = re.compile(r"(?<![\w'])\[([^\[\]]+)\]")
    achadas = []
    for tabela, dax in calculadas.items():
        le_a_tabela = re.compile(r"(?<![\w'])" + re.escape(tabela) + r"\[|'" + re.escape(tabela.replace("'", "''")) + r"'\[")
        vistas, fila, culpadas = set(), [n for n in bare.findall(sem_comentarios(dax)) if n in medidas], []
        while fila:
            n = fila.pop()
            if n in vistas:
                continue
            vistas.add(n)
            if le_a_tabela.search(medidas[n]):
                culpadas.append(n)
            fila += [x for x in bare.findall(medidas[n]) if x in medidas]
        achadas += [f"{tabela} <- [{n}]" for n in sorted(culpadas)]
    return achadas


def sem_formato(modelo):
    """'Tabela[medida]' de cada medida visível sem formatString nem formato dinâmico (como no BPA)."""
    return [f"{t['nome']}[{m['nome']}]" for t in modelo["tabelas"] if not t["oculta"] for m in t["medidas"]
            if not oculta(m) and not m["props"].get("formatString") and "formatStringDefinition" not in m["props"]]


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
    reprovados, conferir = casas_decimais(modelo)
    for titulo, itens in (("uma casa decimal fora de percentual, pp e mil/mi/bi", reprovados),
                          ("conferir a unidade do FORMAT com uma casa", conferir)):
        if itens:
            print(f"## {titulo} ({len(itens)})")
            for item in itens[:12]:
                print("   ", item)
            if len(itens) > 12:
                print("    ...")
    print(f"{len(reprovados)} formato(s) com uma casa; {len(conferir)} a conferir.")
    soltas = letras_soltas(modelo)
    if soltas:
        print(f"## letra fora de aspas em formato numérico (US$ vira data/hora) ({len(soltas)})")
        for item in soltas[:12]:
            print("   ", item)
        if len(soltas) > 12:
            print("    ...")
    print(f"{len(soltas)} formato(s) com letra solta.")
    zeros, repetidos = zeros_a_mais(modelo), nomes_repetidos(modelo)
    for titulo, itens in (('vírgula no lugar do ponto decimal (o zero aparece como "000"; use 0.00)', zeros),
                          ("medida com o nome de uma coluna da mesma tabela (o Desktop não abre o projeto)", repetidos)):
        if itens:
            print(f"## {titulo} ({len(itens)})")
            for item in itens[:12]:
                print("   ", item)
            if len(itens) > 12:
                print("    ...")
    print(f"{len(zeros)} formato(s) com vírgula decimal; {len(repetidos)} nome(s) repetido(s) em medida e coluna.")
    sem = sem_formato(modelo)
    if sem:
        print(f"## medida sem formatString (texto leva @) ({len(sem)})")
        for item in sem[:12]:
            print("   ", item)
        if len(sem) > 12:
            print("    ...")
    print(f"{len(sem)} medida(s) sem formatString.")
    calculadas = tabelas_calculadas(a.definicao)
    sem_coal = calendario_sem_coalesce(calculadas)
    if sem_coal:
        print(f"## tabela calculada com CALENDAR/GENERATESERIES e MIN/MAX sem COALESCE (o Desktop recusa ao abrir sem dados) ({len(sem_coal)})")
        for item in sem_coal:
            print("   ", item)
    print(f"{len(sem_coal)} tabela(s) calculada(s) sem COALESCE nos limites.")
    circ = dependencia_circular(modelo, calculadas)
    if circ:
        print(f"## tabela calculada que depende de medida que lê a própria tabela (dependência circular) ({len(circ)})")
        for item in circ:
            print("   ", item)
    print(f"{len(circ)} dependência(s) circular(es) em tabela calculada.")
    sys.exit(1 if achadas or sem_nada or n_desvios or reprovados or soltas or zeros or repetidos or sem or sem_coal or circ else 0)


if __name__ == "__main__":
    main()
