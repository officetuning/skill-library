#!/usr/bin/env python3
"""Gera o manual do usuário ou o técnico (.docx) a partir do PBIP, do texto e das capturas.

Uso:
    python gerar_manual.py usuario "<Projeto>.pbip" --texto manual-usuario.md --capturas <pasta> --saida manual.docx
    (acrescente --esqueleto para criar o arquivo de texto com as seções vazias)

As capturas são as do capturar_relatorio.ps1. Sai com 1 se o conferidor reprovar (nada é gravado)
e com 2 se não conseguir ler a entrada.
"""
import argparse
import json
import re
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tmdl_parser as tp  # noqa: E402
from check_visual_bindings import field_refs  # noqa: E402
from docx_simples import Documento  # noqa: E402
from manual_conferir import captura_de, conferir_manual  # noqa: E402
from manual_navegar import assuntos_do_relatorio, montar_navegar, tela_limpa  # noqa: E402
from manual_tecnico import montar_tecnico  # noqa: E402
from manual_texto import esqueleto, ler  # noqa: E402

for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SEM_QUADRO = {"pageNavigator", "actionButton", "image", "textbox", "shape", "basicShape", None}


def ler_json(caminho):
    return json.loads(tp.caminho_longo(caminho).read_text(encoding="utf-8-sig"))


def pastas(pbip):
    """(relatório, definição do modelo) de um .pbip com modelo local."""
    relatorio = pbip.parent / ler_json(pbip)["artifacts"][0]["report"]["path"]
    ref = ler_json(relatorio / "definition.pbir")["datasetReference"]
    if "byPath" not in ref:
        raise ValueError("modelo publicado (byConnection): sem arquivos locais para documentar")
    return relatorio, relatorio / ref["byPath"]["path"] / "definition"


def texto_literal(valor):
    """Texto de um Literal do PBIR: sem as aspas de fora; '' vale um apóstrofo."""
    if len(valor) > 1 and valor[0] == valor[-1] == "'":
        return valor[1:-1].replace("''", "'")
    return valor


def titulo_ou_campos(visual):
    """Título escrito no visual; sem ele, os nomes dos campos."""
    try:
        valor = visual["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"]
        if texto_literal(valor):
            return texto_literal(valor)
    except (KeyError, IndexError):
        pass
    refs = []
    field_refs(visual, refs)
    return ", ".join(dict.fromkeys(campo for _, campo in refs))


def literal(objetos, nome, prop):
    try:
        return texto_literal(objetos[nome][0]["properties"][prop]["expr"]["Literal"]["Value"])
    except (KeyError, IndexError):
        return ""


def campos(parte):
    """'Tabela[Campo]' citados no trecho; nunca os valores filtrados."""
    refs = []
    field_refs(parte, refs)
    return ", ".join(dict.fromkeys(f"{tabela}[{campo}]" for tabela, campo in refs))


def elemento(dados, nomes):
    """Propriedades de um visual para o manual técnico."""
    visual, pos = dados["visual"], dados.get("position", {})
    contem = visual.get("visualContainerObjects", {})
    consulta = visual.get("query", {})
    papeis = [f"{papel}: {campos(v)}" for papel, v in consulta.get("queryState", {}).items() if campos(v)]
    if visual.get("visualType") == "image" and campos(visual.get("objects", {})):
        papeis.append(f"Imagem: {campos(visual['objects'])}")
    extras = [f"Filtro: {campos(f.get('field', {}))}" for f in dados.get("filterConfig", {}).get("filters", [])
              if campos(f.get("field", {}))]
    ordem = campos(consulta.get("sortDefinition", {}))
    if ordem:
        extras.append(f"Ordenado por {ordem}")
    dica = literal(contem, "visualTooltip", "section")
    if dica:
        extras.append(f"Dica: {nomes.get(dica, dica)}")
    if dados.get("isHidden"):
        extras.append("oculto")
    posicao = (f"x {pos.get('x', 0):.0f}, y {pos.get('y', 0):.0f}; "
               f"{pos.get('width', 0):.0f} × {pos.get('height', 0):.0f}")
    return {"tipo": visual.get("visualType") or "-", "titulo": literal(contem, "title", "text"),
            "posicao": posicao, "campos": papeis, "extras": extras,
            "ordem": (pos.get("y", 0), pos.get("x", 0))}


def ler_paginas(relatorio):
    base = pathlib.Path(relatorio) / "definition/pages"
    ordem = ler_json(base / "pages.json")["pageOrder"]
    paginas = {ident: ler_json(base / ident / "page.json") for ident in ordem}
    nomes = {i: p.get("displayName", i) for i, p in paginas.items()}
    nomes.update({p["name"]: p.get("displayName", i) for i, p in paginas.items() if p.get("name")})
    saida = []
    for ident, pagina in paginas.items():
        tipo = ("dica" if pagina.get("type") == "Tooltip"
                else "detalhe" if pagina.get("pageBinding", {}).get("type") == "Drillthrough" else "pagina")
        filtros, quadros, elementos, ocultos = [], [], [], 0
        for arq in sorted((base / ident / "visuals").glob("*/visual.json")):
            dados = ler_json(arq)
            visual = dados.get("visual", {})
            if dados.get("isHidden") and visual.get("visualType") in ("image", "actionButton"):
                ocultos += 1  # peças do passeio: dezenas por página, sem campo nenhum
            elif visual:
                elementos.append(elemento(dados, nomes))
            if visual.get("visualType") in SEM_QUADRO:
                continue
            nome = titulo_ou_campos(visual)
            if nome:
                (filtros if "slicer" in visual["visualType"].lower() else quadros).append(nome)
        saida.append({"id": ident, "nome": pagina.get("displayName", ident), "tipo": tipo, "filtros": filtros, "quadros": quadros,
                      "elementos": sorted(elementos, key=lambda e: e["ordem"]), "oculta": pagina.get("visibility") == "HiddenInViewMode", "ocultos": ocultos,
                      "tamanho": f"{pagina.get('width', 1280):.0f} × {pagina.get('height', 720):.0f}"})
    return saida


def blocos(doc, conteudo):
    for tipo, valor in conteudo:
        if tipo == "p":
            doc.paragrafo(valor)
        elif tipo == "lista":
            doc.lista(valor)
        elif tipo == "tabela":
            doc.tabela(valor)
        else:
            doc.titulo(valor, 3)


def filtros_por_pagina(paginas):
    onde = {}
    for p in paginas:
        for f in p["filtros"]:
            onde.setdefault(f, []).append(p["nome"])
    return [["Filtro", "Páginas"]] + [[f, ", ".join(nomes)] for f, nomes in onde.items()]


def montar_usuario(doc, texto, paginas, capturas, assuntos=(), relatorio=None):
    def secao(titulo, nivel=1):
        curtas = ("Palavras e sinais do relatório", "De onde vêm os dados", "Perguntas frequentes", "Glossário", "Ficha")
        doc.titulo(titulo, nivel, titulo not in curtas)  # seção curta segue na mesma folha
        blocos(doc, texto[titulo])

    for titulo in ("Para que serve", "Palavras e sinais do relatório", "De onde vêm os dados"):
        secao(titulo)
    montar_navegar(doc, texto, paginas, capturas, assuntos, relatorio, filtros_por_pagina(paginas), blocos)
    for capitulo, tipos in (("Páginas", ("pagina",)), ("Dica e Detalhe", ("dica", "detalhe"))):
        grupo = [p for p in paginas if p["tipo"] in tipos]
        if grupo:
            doc.titulo(capitulo, 1)
        for anterior, p in zip([None] + grupo, grupo):
            doc.titulo(p["nome"], 2, anterior is not None and {anterior["tipo"], p["tipo"]} != {"dica"})
            doc.figura(tela_limpa(captura_de(p["nome"], capturas)), f"Tela da página {p['nome']}", *([4000] if p["tipo"] == "dica" else []))
            blocos(doc, texto[f"Página: {p['nome']}"])
    for titulo in ("Cuidados na leitura", "Perguntas frequentes", "Glossário", "Ficha"):
        secao(titulo)


def cor(valor):
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", valor):
        raise argparse.ArgumentTypeError(f"cor inválida: {valor} (use 6 dígitos, como 1F4E79)")
    return valor.lstrip("#")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tipo", choices=["usuario", "tecnico"])
    ap.add_argument("projeto", type=pathlib.Path)
    ap.add_argument("--texto", type=pathlib.Path, required=True)
    ap.add_argument("--capturas", type=pathlib.Path)
    ap.add_argument("--saida", type=pathlib.Path, required=True)
    ap.add_argument("--esqueleto", action="store_true")
    ap.add_argument("--cor", default="1F4E79", type=cor, help="cor dos títulos, 6 dígitos hexadecimais")
    ap.add_argument("--codigo-svg", action="store_true",
                    help="inclui no apêndice o código das medidas que desenham SVG")
    a = ap.parse_args()
    try:
        relatorio, modelo = pastas(a.projeto)
        paginas = ler_paginas(relatorio)
        modelo = tp.parse_model(modelo)
        tabelas = [t["nome"] for t in modelo["tabelas"]]
        assuntos = assuntos_do_relatorio(relatorio, paginas, titulo_ou_campos) if a.tipo == "usuario" else []
        if a.esqueleto:
            if a.texto.exists():
                raise ValueError(f"{a.texto} já existe: não sobrescrevo o texto")
            a.texto.write_text(esqueleto(a.tipo, paginas, assuntos), encoding="utf-8")
            print(f"Preencha {a.texto} e gere sem --esqueleto.")
            return 0
        texto = ler(a.texto.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, KeyError, SystemExit) as erro:
        print(f"Não foi possível ler: {erro}", file=sys.stderr)
        return 2
    problemas = conferir_manual(a.tipo, texto, paginas, a.capturas, tabelas, assuntos)
    if problemas:
        print("\n".join(problemas))
        print(f"{len(problemas)} problema(s): nada foi gravado.")
        return 1
    usuario = a.tipo == "usuario"
    if a.capturas:
        usadas = {captura_de(p["nome"], a.capturas) for p in paginas}
        for sobra in sorted(set(a.capturas.glob("*.png")) - usadas):
            print(f"aviso: imagem sem página no relatório, fora do manual: {sobra.name}")
    doc = Documento(a.projeto.stem, a.cor, "uso interno")
    doc.capa("Manual do usuário" if usuario else "Manual técnico")
    doc.sumario()
    if usuario:
        try:
            montar_usuario(doc, texto, paginas, a.capturas, assuntos, relatorio)
        except ImportError:
            print("Falta o Pillow, que desenha as figuras: python -m pip install pillow", file=sys.stderr)
            return 2
    else:
        montar_tecnico(doc, texto, modelo, paginas, blocos, a.capturas, a.codigo_svg)
    try:
        doc.salvar(a.saida)
    except OSError as erro:
        print(f"Não foi possível gravar {a.saida} (se estiver aberto, feche no Word): {erro}", file=sys.stderr)
        return 2
    print(f"Gravado: {a.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
