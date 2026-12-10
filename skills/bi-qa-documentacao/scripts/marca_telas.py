#!/usr/bin/env python3
"""Marca de "telas capturadas": um resumo do conteúdo de `pages`, guardado fora do projeto.

Uso: python marca_telas.py "<Projeto>.Report/definition" [--gravar <resumo>]
Sem --gravar, imprime o resumo atual. O capturar_relatorio.ps1 tira o resumo antes de abrir a
cópia e o grava depois de capturar todas as páginas; o auditar_visuais.py compara. Resumo de
conteúdo, e não data de arquivo: clone ou checkout não faz uma captura antiga parecer nova.
A pasta da marca pode ser trocada pela variável DAA_TELAS.
"""
import hashlib
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from tmdl_parser import caminho_longo  # noqa: E402


def resumo(definicao):
    paginas = caminho_longo(definicao) / "pages"
    soma = hashlib.sha256()
    for arquivo in sorted(paginas.rglob("*.json"), key=lambda a: a.relative_to(paginas).as_posix()):
        soma.update(arquivo.relative_to(paginas).as_posix().encode() + b"\0" + arquivo.read_bytes() + b"\0")
    return soma.hexdigest()


def arquivo_da_marca(definicao):
    base = os.environ.get("DAA_TELAS") or os.path.join(
        os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache"), "data-analyst-advisor", "telas")
    chave = os.path.normcase(os.path.abspath(str(definicao))).removeprefix("\\\\?\\")
    return pathlib.Path(base) / (hashlib.sha256(chave.encode()).hexdigest() + ".txt")


def conferidas(definicao):
    try:
        return arquivo_da_marca(definicao).read_text(encoding="utf-8").strip() == resumo(definicao)
    except OSError:
        return False


def gravar(definicao, valor):
    marca = arquivo_da_marca(definicao)
    marca.parent.mkdir(parents=True, exist_ok=True)
    marca.write_text(valor, encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[2] == "--gravar":
        gravar(sys.argv[1], sys.argv[3])
    else:
        print(resumo(sys.argv[1]))
