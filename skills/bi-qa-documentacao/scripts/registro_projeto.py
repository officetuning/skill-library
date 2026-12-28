#!/usr/bin/env python3
"""Escreve ou confere o "Registro do projeto.md": tabelas, medidas, páginas e link, lidos dos próprios arquivos.

Uso:
    python registro_projeto.py <Projeto>.pbip [--pasta <pasta do registro>] [--link https://...]
    python registro_projeto.py <Projeto>.pbip [--pasta ...] --conferir

Só mexe no bloco entre os marcadores; o texto escrito à mão fica como está. Se nada mudou, não regrava (nem a data).
--link fica guardado para as próximas vezes; --link "" apaga. --pasta: quando o .pbip está numa subpasta.
--conferir não grava: sai com 1 se o bloco faltar ou não bater com os arquivos. Compara nomes de tabelas e páginas
e a quantidade de medidas, não a fórmula de cada uma.
Saída 2: projeto ou registro que não deu para ler; nada é gravado.
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tmdl_parser import caminho_longo, parse_model  # noqa: E402

NOME = "Registro do projeto.md"
INICIO = "<!-- registro:inicio (gerado por registro_projeto.py; escreva fora deste bloco) -->"
FIM = "<!-- registro:fim -->"
BLOCO = re.compile(r"<!-- registro:inicio.*?<!-- registro:fim -->", re.S)
DATA = re.compile(r"^Atualizado em .*$", re.M)
LINK = re.compile(r"^- Relatório publicado: (\S+)$", re.M)


class Ilegivel(Exception):
    pass


def ler_json(caminho):
    try:
        return json.loads(caminho_longo(caminho).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as erro:
        raise Ilegivel(f"não foi possível ler {pathlib.Path(caminho).name}: {erro}")


def ler_modelo(relatorio):
    """Tabelas do modelo apontado pelo relatório; None quando o modelo está publicado, fora da pasta."""
    referencia = ler_json(relatorio / "definition.pbir").get("datasetReference", {})
    caminho = (referencia.get("byPath") or {}).get("path")
    if not caminho:
        return None
    definicao = pathlib.Path(os.path.normpath(relatorio / caminho)) / "definition"
    if not caminho_longo(definicao).is_dir():
        raise Ilegivel(f"modelo sem a pasta definition: {caminho}")
    if not caminho_longo(definicao / "tables").is_dir():
        return []  # projeto recém-criado, ainda sem tabela
    return parse_model(definicao)["tabelas"]


def ler_paginas(relatorio):
    pasta = relatorio / "definition/pages"
    paginas = []
    for nome in ler_json(pasta / "pages.json").get("pageOrder", []):
        pagina = ler_json(pasta / nome / "page.json")
        paginas.append((pagina.get("displayName", nome), pagina.get("visibility") == "HiddenInViewMode"))
    return paginas


def plural(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def montar(pbip, pasta, link):
    artefatos = ler_json(pbip).get("artifacts") or [{}]
    caminho = (artefatos[0].get("report") or {}).get("path")
    if not caminho:
        raise Ilegivel("o .pbip não aponta um relatório")
    relatorio = pathlib.Path(os.path.normpath(pbip.parent / caminho))
    tabelas, paginas = ler_modelo(relatorio), ler_paginas(relatorio)
    linhas = [INICIO, "## Situação do projeto", "", f"Atualizado em {datetime.date.today():%d/%m/%Y}", "",
              f"- Arquivo de trabalho: `{pathlib.Path(os.path.relpath(pbip, pasta)).as_posix()}`"]
    if link:
        linhas.append(f"- Relatório publicado: {link}")
    if tabelas is None:
        linhas.append("- Modelo: publicado no serviço, fora desta pasta (não lido)")
    else:
        medidas = sum(len(t["medidas"]) for t in tabelas)
        linhas.append(f"- Modelo: {plural(len(tabelas), 'tabela', 'tabelas')} e {plural(medidas, 'medida', 'medidas')}")
    linhas.append(f"- Relatório: {plural(len(paginas), 'página', 'páginas')}")
    if tabelas:
        linhas += ["", "### Tabelas", ""]
        for t in sorted(tabelas, key=lambda t: str(t["nome"]).casefold()):
            notas = ([plural(len(t["medidas"]), "medida", "medidas")] if t["medidas"] else []) + (["oculta"] if t["oculta"] else [])
            linhas.append(f"- {t['nome']}" + (f" ({', '.join(notas)})" if notas else ""))
    if paginas:
        linhas += ["", "### Páginas", ""] + [f"- {nome}" + (" (oculta)" if oculta else "") for nome, oculta in paginas]
    return "\n".join(linhas + ["", FIM])


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pbip")
    ap.add_argument("--pasta")
    ap.add_argument("--link")
    ap.add_argument("--conferir", action="store_true")
    a = ap.parse_args()
    pbip = pathlib.Path(os.path.abspath(a.pbip))
    pasta = pathlib.Path(os.path.abspath(a.pasta)) if a.pasta else pbip.parent
    registro = caminho_longo(pasta / NOME)
    try:
        if pbip.suffix.lower() != ".pbip" or not caminho_longo(pbip).is_file():
            raise Ilegivel(f"aponte para o arquivo .pbip: {a.pbip}")
        if not caminho_longo(pasta).is_dir():
            raise Ilegivel(f"pasta do registro não encontrada: {pasta}")
        if a.link and not re.fullmatch(r"https://\S+", a.link):
            raise Ilegivel("--link precisa ser um endereço https://")
        bruto = registro.read_bytes() if registro.is_file() else b""
        try:
            atual = bruto.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise Ilegivel(f"{NOME} não está em UTF-8; salve em UTF-8 antes")
        blocos = BLOCO.findall(atual)
        if atual.count("<!-- registro:inicio") != len(blocos) or atual.count(FIM) != len(blocos) or len(blocos) > 1:
            raise Ilegivel(f"marcadores do bloco faltando ou repetidos em {NOME}; conserte à mão")
        velho = blocos[0].replace("\r\n", "\n") if blocos else ""
        guardado = LINK.search(velho)
        link = a.link if a.link is not None else (guardado[1] if guardado else "")
        novo = montar(pbip, pasta, link)
    except Ilegivel as erro:
        print(f"Registro não conferido: {erro}")
        return 2
    igual = bool(velho) and DATA.sub("", velho) == DATA.sub("", novo)
    a_mao = BLOCO.sub("", atual).strip() not in ("", f"# Registro do projeto: {pbip.stem}")  # o título é deste script
    aviso = "O texto escrito à mão não foi conferido nem alterado: releia, ele pode ter envelhecido."
    if a.conferir:
        if igual:
            print("Registro em dia com os arquivos." + (" " + aviso if a_mao else ""))
            return 0
        print("Registro desatualizado." if velho else f"Projeto sem registro gerado ({NOME}).")
        antes, depois = set(velho.splitlines()), set(novo.splitlines())
        for linha in [f"  no registro: {x}" for x in velho.splitlines() if x.startswith("- ") and x not in depois] + \
                     [f"  nos arquivos: {x}" for x in novo.splitlines() if velho and x.startswith("- ") and x not in antes]:
            print(linha)
        return 1
    if igual:
        print("Registro já estava em dia: nada foi gravado.")
        return 0
    fim_de_linha = "\r\n" if "\r\n" in atual else "\n"
    novo = novo.replace("\n", fim_de_linha)
    if velho:
        texto = BLOCO.sub(lambda _: novo, atual)
    elif atual.strip():
        texto = atual.rstrip("\r\n") + fim_de_linha * 2 + novo + fim_de_linha
    else:
        texto = f"# Registro do projeto: {pbip.stem}{fim_de_linha * 2}{novo}{fim_de_linha}"
    registro.write_bytes((b"\xef\xbb\xbf" if bruto.startswith(b"\xef\xbb\xbf") else b"") + texto.encode("utf-8"))
    print(f"Registro {'atualizado' if bruto else 'criado'}: {pasta / NOME}")
    if a_mao:
        print(aviso)
    return 0


if __name__ == "__main__":
    sys.exit(main())
