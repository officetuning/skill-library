#!/usr/bin/env python3
"""Põe a tabela do dicionário no lugar certo da página Sobre. Ninguém calcula nem copia coordenada.

    python posicionar_dicionario.py <Projeto>.Report/definition              # só mostra o que mudaria
    python posicionar_dicionario.py <Projeto>.Report/definition --aplicar    # grava (Desktop fechado)

A conta é uma só, e o auditor (`auditar_visuais.py`) usa esta mesma função: cartão "Dicionário de Dados" do
fundo em uso, lido do layout.json da coleção do Builder; x + 8, y + 80, largura - 16, altura - 88.
O slot `dictionaryTable` do layout.json é ignorado: até o Builder 1.042 ele traz outra área, menor.

Sem o layout.json da coleção na pasta do projeto, só vale a Sobre padrão (656, 592) 608x376 ou, com
`--feito-com`, a Sobre com o bloco "Feito com": (568, 592) 784x376.

Se a Sobre não tem a tabela, `--criar` a monta a partir do molde salvo pelo Desktop.
Larguras das colunas são caso a caso: as que existem e cabem ficam; sem elas, ou se a soma passa do espaço, entram as
do padrão. Para escolher: --larguras "Campo/Medida=150,Tipo de Dados=80,Tipo=66,Descrição=188,Tabela=68".

Sai 0 quando está certo (ou gravou), 1 quando há o que mudar, 2 quando não deu para decidir.
"""
import argparse
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tmdl_parser import caminho_longo  # noqa: E402

PADRAO, FEITO_COM, ANTIGO = (656, 592, 608, 376), (568, 592, 784, 376), (656, 656, 608, 312)
MOLDE = pathlib.Path(__file__).resolve().parents[2] / "powerbi-visuais/references/modelos/dicionario.json"
COLUNAS = ("Campo/Medida", "Tipo de Dados", "Tipo", "Descrição", "Tabela")
LARGURAS = {608: (150, 80, 66, 188, 68), 784: (200, 110, 66, 296, 78)}
FOLGA = 28  # margens e barra vertical [visto no Desktop: em 608, 576 cabe e 583 já rola; em 784, 750 cabe]


def paginas_do_builder(definicao):
    """Páginas dos layout.json do Builder cujo PNG é o registrado no relatório (o fundo que está em uso)."""
    relatorio = definicao.resolve().parent
    try:
        registrados = {f.read_bytes() for f in (relatorio / "StaticResources/RegisteredResources").glob("*.png")}
        layouts = list(relatorio.parent.rglob("*- layout.json"))
    except OSError:
        return []
    paginas = []
    for arquivo in layouts:
        try:
            for pagina in json.loads(arquivo.read_text(encoding="utf-8-sig"))["pages"]:
                if (arquivo.parent / pagina["png"]).read_bytes() in registrados:
                    paginas.append(pagina)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue  # arquivo que não é um layout do Builder
    return paginas


def retangulo(definicao):
    """(x, y, largura, altura) da tabela, a partir do cartão do fundo em uso; None sem layout.json que o prove."""
    achados = set()
    for pagina in paginas_do_builder(definicao):
        if pagina.get("type") != "sobre":
            continue
        try:
            achados.update((round(s["x"]) + 8, round(s["y"]) + 80, round(s["w"]) - 16, round(s["h"]) - 88)
                           for s in pagina["slots"] if s.get("role") == "dicionario")
        except (KeyError, TypeError, AttributeError):
            return None
    return achados.pop() if len(achados) == 1 else None


def literal(valor):
    return {"expr": {"Literal": {"Value": valor}}}


def valor_de(prop):
    try:
        return prop["expr"]["Literal"]["Value"]
    except (KeyError, TypeError):
        return None


def larguras_de(visual):
    """{coluna: largura} gravadas, só as das projeções da tabela."""
    projecoes = visual.get("query", {}).get("queryState", {}).get("Values", {}).get("projections", [])
    refs = {p.get("queryRef"): p.get("nativeQueryRef") for p in projecoes}
    saida = {}
    for e in visual.get("objects", {}).get("columnWidth", []):
        ref, v = (e.get("selector") or {}).get("metadata"), valor_de(e.get("properties", {}).get("value"))
        if ref in refs and v:
            saida[ref] = float(v.rstrip("DLM"))
    return refs, saida


def soma_que_passa(visual, largura):
    """Soma das larguras quando todas estão gravadas e não cabem (abre rolagem lateral); senão None."""
    refs, atuais = larguras_de(visual)
    soma = sum(atuais.values())
    return round(soma) if refs and len(atuais) == len(refs) and round(soma) > largura - FOLGA else None


def propriedades(alvo, grupo, **props):
    """Grava no item sem seletor do grupo, sem apagar o que já existe nele."""
    itens = alvo.setdefault(grupo, [])
    item = next((i for i in itens if "selector" not in i), None)
    if item is None:
        item = {}
        itens.append(item)
    item.setdefault("properties", {}).update(props)


def ajustar(dados, caixa, larguras=None):
    dados["position"].update(zip(("x", "y", "width", "height"), caixa))
    visual = dados["visual"]
    c, o = visual.setdefault("visualContainerObjects", {}), visual.setdefault("objects", {})
    for grupo in ("background", "border", "visualHeader", "actionButtonSection"):
        propriedades(c, grupo, show=literal("false"))
    if c.get("title"):
        propriedades(c, "title", show=literal("false"))
    propriedades(c, "padding", **{k: literal("8D") for k in ("top", "bottom", "left", "right")})
    propriedades(o, "columnHeaders", columnAdjustment=literal("'growToFit'"), wordWrap=literal("true"))
    refs, atuais = larguras_de(visual)
    if larguras or len(atuais) < len(refs) or soma_que_passa(visual, caixa[2]):
        padrao = dict(zip(COLUNAS, LARGURAS.get(caixa[2], LARGURAS[608])))
        base = larguras or {**padrao, **{refs[r]: round(v) for r, v in atuais.items()}}  # completa só a que falta
        if not larguras and sum(base.values()) > caixa[2] - FOLGA:
            base = padrao
        if set(refs.values()) <= set(base):
            o["columnWidth"] = [{"properties": {"value": literal(f"{base[nome]}D")}, "selector": {"metadata": ref}}
                                for ref, nome in refs.items()]
        else:
            print("Larguras mantidas: as colunas têm outros nomes. Informe --larguras com os nomes do visual.")
    return dados


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("definicao")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--criar", action="store_true")
    ap.add_argument("--feito-com", action="store_true")
    ap.add_argument("--larguras")
    a = ap.parse_args()
    definicao = caminho_longo(a.definicao)
    paginas = [p for p in sorted((definicao / "pages").glob("*/page.json"))
               if json.loads(p.read_text(encoding="utf-8-sig")).get("displayName") == "Sobre"]
    if len(paginas) != 1:
        print(f"Página Sobre não encontrada em {a.definicao}. Aponte para <Projeto>.Report/definition.")
        return 2
    if (a.aplicar or a.criar) and sys.platform == "win32" and b"PBIDesktop" in subprocess.run(["tasklist"], capture_output=True).stdout:
        print("Power BI Desktop aberto: feche antes de gravar. Nada mudou.")
        return 2
    larguras = None
    if a.larguras:
        try:
            larguras = {n.strip(): int(v) for n, v in (par.rsplit("=", 1) for par in a.larguras.split(","))}
        except ValueError:
            print('Formato de --larguras: "Campo/Medida=150,Tipo de Dados=80,..."')
            return 2
    pelo_fundo = retangulo(definicao)
    caixa = pelo_fundo or (FEITO_COM if a.feito_com else PADRAO)
    if a.feito_com and pelo_fundo and pelo_fundo != FEITO_COM:
        print(f"O fundo em uso não é o da Sobre com \"Feito com\": o cartão dele pede {pelo_fundo}.")
    origem = "cartão do fundo (layout.json)" if pelo_fundo else "Sobre padrão do Builder; sem o layout.json do fundo em uso, confira na captura"
    pasta = paginas[0].parent / "visuals"
    tabelas = []
    for v in sorted(pasta.glob("*/visual.json")):
        dados = json.loads(v.read_text(encoding="utf-8-sig"))
        if dados.get("visual", {}).get("visualType") == "tableEx":
            tabelas.append((v, dados))
    do_dicionario = [t for t in tabelas if '"Entity": "Dicionário"' in json.dumps(t[1], ensure_ascii=False)] or tabelas
    if len(do_dicionario) > 1:
        print("Mais de uma tabela na Sobre: deixe só a do dicionário.")
        return 2
    if do_dicionario:
        arquivo, dados = do_dicionario[0]
    elif a.criar:
        arquivo = pasta / "dicionariodedados000/visual.json"
        dados = json.loads(MOLDE.read_text(encoding="utf-8"))
        dados["name"] = arquivo.parent.name
    else:
        print("A Sobre não tem a tabela do dicionário. Rode com --criar (a tabela `Dicionário` precisa existir no modelo).")
        return 1
    antes = json.dumps(dados, ensure_ascii=False) if do_dicionario else ""
    era = tuple(dados["position"].get(k) for k in ("x", "y", "width", "height")) if do_dicionario else "não existia"
    ajustar(dados, caixa, larguras)
    if json.dumps(dados, ensure_ascii=False) == antes:
        print(f"Dicionário no lugar: {caixa}. Fonte: {origem}.")
        return 0
    if soma := soma_que_passa(dados["visual"], caixa[2]):
        print(f"As larguras somam {soma} e cabem {caixa[2] - FOLGA}: a tabela ganharia rolagem lateral. Nada mudou.")
        return 2
    if era == caixa:
        print(f"Dicionário na posição certa {caixa}; falta ajustar larguras, preenchimento ou botões. Fonte: {origem}.")
    else:
        print(f"Dicionário: {era} -> {caixa}. Fonte: {origem}.")
    if not (a.aplicar or a.criar):
        print("Nada foi gravado. Rode de novo com --aplicar.")
        return 1
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_bytes(json.dumps(dados, ensure_ascii=False, indent=2).replace("\n", "\r\n").encode("utf-8"))
    print("Gravado. Capture a Sobre e olhe: tabela logo abaixo do título, sem rolagem lateral.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
