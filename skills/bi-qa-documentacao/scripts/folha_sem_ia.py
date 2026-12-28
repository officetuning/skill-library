#!/usr/bin/env python3
"""Gera "Como mexer sem a IA.docx": a folha de manutenção deste relatório, para quem vai cuidar dele com as próprias mãos.

Uso:
    python folha_sem_ia.py <Projeto>.pbip [--saida <arquivo>.docx] [--cor RRGGBB]

Lê os arquivos do projeto e escreve com os nomes de verdade: tema, filtros, medidas mais usadas (fórmula e
descrição), fontes e relações. Avisa o que está desenhado na imagem de fundo e não muda com o tema.
Não substitui o manual do usuário, que ensina a ler o relatório. Saída 2: projeto que não deu para ler.
"""
import argparse
import collections
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from conferir_fontes import achados, achar  # noqa: E402
from conferir_relacoes import relacoes  # noqa: E402
from docx_simples import Documento  # noqa: E402
from tmdl_parser import parse_model  # noqa: E402

COR = re.compile(r"#[0-9A-Fa-f]{6}\b")
DESENHO = re.compile(r"data:image/svg|<svg", re.I)
MEDIDAS = 6
LINHAS = 14  # fórmula maior que isso não cabe numa folha curta
VARIACAO = re.compile(r"\((AA|Δ|Δ%|Δi)\)\s*$")  # acompanha a medida principal


def ler(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def andar(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from andar(v)
    elif isinstance(x, list):
        for v in x:
            yield from andar(v)


def vezes(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def campo(no, tipo):
    c = no.get(tipo)
    if isinstance(c, dict) and "Property" in c:
        return (c.get("Expression", {}).get("SourceRef", {}) or {}).get("Entity"), c["Property"]
    return None


def estudar(relatorio):
    """O que o relatório usa, página a página."""
    s = {"filtros": {}, "uso": collections.Counter(), "fundos": [], "cores": 0, "paginas": [], "passeio": False}
    s["tema"] = ((ler(relatorio / "report.json").get("themeCollection") or {}).get("customTheme") or {}).get("name")
    for nome in ler(relatorio / "pages/pages.json").get("pageOrder", []):
        pasta = relatorio / "pages" / nome
        pagina = ler(pasta / "page.json")
        titulo = pagina.get("displayName", nome)
        s["paginas"].append(titulo)
        if "ResourcePackageItem" in json.dumps((pagina.get("objects") or {}).get("background", "")):
            s["fundos"].append(titulo)
        for arquivo in sorted(pasta.glob("visuals/*/visual.json")):
            bruto = ler(arquivo)
            v = bruto.get("visual") or {}
            s["passeio"] |= "passeio_" in json.dumps(v)  # imagens gravadas pela skill tutorial-do-relatorio
            if COR.search(json.dumps(v)):
                s["cores"] += 1
            if v.get("visualType") == "slicer":
                for no in andar(v.get("query")):
                    c = campo(no, "Column")
                    if c:
                        f = s["filtros"].setdefault(c, {"paginas": [], "grupo": bool(v.get("syncGroup"))})
                        f["paginas"].append(titulo)
                        break
            for c in {campo(no, "Measure") for no in andar(v)} - {None}:
                s["uso"][c[1]] += 1
    return s


def escrever(doc, nome, modelo, s):
    medidas = {m["nome"]: (t["nome"], m) for t in modelo["tabelas"] for m in t["medidas"]}
    desenham = {n for n, (_, m) in medidas.items() if DESENHO.search(str(m["expressao"]))}
    com_cor = [n for n, (_, m) in medidas.items() if COR.search(str(m["expressao"]))]
    doc.titulo("Como mexer sem a IA", 1, False)
    doc.paragrafo(f"Relatório: **{nome}**. Esta folha é para quem vai cuidar dele no Power BI Desktop. "
                  "Os nomes dos menus podem mudar um pouco conforme a versão.")
    doc.quadro("Antes de qualquer mudança", [
        "1. Feche o Power BI Desktop e copie a pasta inteira do projeto, com a data no nome.",
        "2. Anote três números que você conhece (por exemplo, o total do ano). No fim, confira se eles continuam iguais.",
        "3. Mude uma coisa por vez. Deu errado? Feche sem salvar ou volte para a cópia."], "FFF7E6")

    doc.titulo("Trocar uma cor", 2)
    doc.passo(1, "Em **Exibição**, abra a lista de **Temas** e escolha **Personalizar o tema atual**.")
    doc.passo(2, "Troque a cor e aplique. Os gráficos que seguem o tema mudam juntos.", True)
    avisos = []
    if s["tema"]:
        avisos.append(f"O tema deste relatório é o arquivo **{s['tema']}**.")
    if s["fundos"]:
        avisos.append(f"**{vezes(len(s['fundos']), 'página tem', 'páginas têm')} uma imagem de fundo.** O que está desenhado nela (faixa, moldura, ícones) "
                      "não muda com o tema: é preciso gerar as imagens de novo no Background Builder ou trocar o fundo.")
    if s["cores"]:
        avisos.append(f"{vezes(s['cores'], 'visual tem', 'visuais têm')} alguma cor escolhida à mão. Neles, mude em **Formatar visual**.")
    if com_cor:
        avisos.append(f"{vezes(len(com_cor), 'medida tem', 'medidas têm')} cor escrita na fórmula, como **{com_cor[0]}**. Nelas, a cor muda na própria fórmula "
                      "(o código que começa com #).")
    doc.lista(avisos)

    doc.titulo("Tirar ou acrescentar um filtro", 2)
    if s["filtros"]:
        doc.tabela([["Filtro", "Tabela", "Páginas", "Ligado entre páginas"]] + [
            [c, t or "", str(len(f["paginas"])), "sim" if f["grupo"] else "não"] for (t, c), f in s["filtros"].items()], [3, 3, 1, 2])
        doc.passo(1, "Clique no filtro e aperte **Delete**. Repita em **cada página** em que ele aparece.")
        # segmentação sincronizada com fieldChanges leva a troca de campo às outras páginas
        doc.passo(2, "Para trocar o campo de um filtro **ligado entre páginas**, você escolhe: troque direto, e ele muda em todas as "
                     "páginas ligadas; ou, para mudar só nesta, primeiro desligue a ligação em **Exibição**, **Sincronizar "
                     "segmentações**, e depois troque.")
        doc.passo(3, "Para acrescentar, copie um filtro que já existe, cole, escolha **Não sincronizar** (senão a troca de campo vale "
                     "também para o original) e troque o campo. Para levá-lo a outras páginas, marque-as em **Sincronizar "
                     "segmentações**.", True)
        if s["fundos"]:
            doc.paragrafo("**Atenção ao espaço vazio:** se o nome ou a moldura do filtro fizer parte da imagem de fundo, ele continua "
                          "aparecendo mesmo sem o filtro. Nesse caso, gere o fundo de novo no Background Builder.")
        if s["passeio"]:
            doc.paragrafo("**O passeio \"Como usar\" é feito de imagens.** Se você mudar os filtros de lugar, ele continua mostrando o "
                          "lugar antigo: monte o passeio de novo ou tire o botão.")
    else:
        doc.paragrafo("Este relatório não tem filtros na tela.")

    doc.titulo("Mudar uma conta", 2)
    doc.passo(1, "No painel **Dados**, procure a medida pelo nome e clique nela. A fórmula aparece no alto.")
    doc.passo(2, "Copie a fórmula atual para um bloco de notas antes de mudar.")
    doc.passo(3, "Mude, aperte **Enter** e confira os três números que você anotou.", True)
    internas = {t["nome"] for t in modelo["tabelas"] if t["papel"] == "Interna"}
    principais = [n for n, _ in s["uso"].most_common() if n in medidas and n not in desenham and medidas[n][0] not in internas
                  and not VARIACAO.search(n) and len(str(medidas[n][1]["expressao"]).splitlines()) <= LINHAS][:MEDIDAS]
    if principais:
        doc.paragrafo("As medidas que mais aparecem nas telas. As outras estão no painel **Dados** e, se houver, no dicionário da página Sobre.")
    for n in principais:
        tabela, m = medidas[n]
        doc.titulo(n, 3)
        doc.paragrafo(f"Tabela **{tabela}** · {vezes(s['uso'][n], "visual usa", "visuais usam")}. {m['descricao'] or 'Sem descrição: pergunte a quem criou antes de mudar.'}")
        doc.codigo(m["expressao"] or "", "dax")
        doc.paragrafo("")
    if desenham:
        doc.paragrafo(f"{vezes(len(desenham), 'medida faz', 'medidas fazem')} **desenhos** (o código tem muitas linhas com sinais < e >). Não mude sem ajuda: "
                      "um sinal a menos apaga o desenho.")

    doc.titulo("Atualizar os dados", 2)
    fontes = achados(modelo)
    doc.passo(1, "Troque os arquivos de dados, **com o mesmo nome e as mesmas colunas**.")
    doc.passo(2, "Em **Página Inicial**, clique em **Atualizar**.", True)
    if fontes:
        doc.paragrafo("Onde os dados estão hoje:")
        doc.lista([f"{texto} (em {', '.join(sorted(set(onde))[:3])})" for (_, texto), onde in fontes.items()])
    simples = [e["nome"] for e in modelo["expressoes"] if "IsParameterQuery=true" in e["codigo"].replace(" ", "")]
    if simples:
        doc.paragrafo(f"Mudou de pasta? Em **Transformar dados**, **Editar parâmetros**, troque: {', '.join(simples)}.")

    doc.titulo("O que não mudar sem ajuda", 2)
    ligadas = sorted({f"{a[0]} com {b[0]}" for _, a, b in relacoes(modelo)})
    itens = ["**Nome de tabela ou coluna na planilha de origem:** a atualização deixa de funcionar."]
    if ligadas:
        itens.insert(0, "**As ligações entre as tabelas.** Uma ligação errada muda todos os números e não mostra erro. Hoje são: "
                     + "; ".join(ligadas[:12]) + (f"; e mais {len(ligadas) - 12}" if len(ligadas) > 12 else "") + ".")
    itens.append("**Excluir uma medida:** outras podem depender dela.")
    doc.lista(itens)


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pbip")
    ap.add_argument("--saida")
    ap.add_argument("--cor", default="1F3A5F")
    a = ap.parse_args()
    pbip = pathlib.Path(a.pbip)
    try:
        if pbip.suffix.lower() != ".pbip":
            raise ValueError("aponte para o arquivo .pbip")
        definicao, relatorio = achar(a.pbip)
        modelo, s = parse_model(definicao), estudar(relatorio)
    except (SystemExit, OSError, ValueError, KeyError, IndexError) as erro:
        print(f"Folha não gerada: {erro}")
        return 2
    destino = pathlib.Path(a.saida) if a.saida else pbip.parent / "Como mexer sem a IA.docx"
    doc = Documento(f"{pbip.stem}: como mexer sem a IA", a.cor, "Copie a pasta do projeto antes de mudar")
    escrever(doc, pbip.stem, modelo, s)
    doc.salvar(destino)
    print(f"Folha gerada: {destino}\nAbra e leia antes de entregar: ela mostra caminhos de arquivo e fórmulas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
