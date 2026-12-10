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


def png(caminho, largura=40, altura=20):
    """PNG cinza mínimo e válido."""
    import struct
    import zlib

    def bloco(tipo, dado):
        return struct.pack(">I", len(dado)) + tipo + dado + struct.pack(">I", zlib.crc32(tipo + dado))

    linhas = b"".join(b"\x00" + b"\x88" * largura for _ in range(altura))
    pathlib.Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(caminho).write_bytes(b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", largura, altura, 8, 0, 0, 0, 0))
                                      + bloco(b"IDAT", zlib.compress(linhas)) + bloco(b"IEND", b""))


def cheio(tipo="usuario", paginas=P):
    """Texto com todas as seções preenchidas."""
    import manual_texto as mt
    return "".join(f"## {s['titulo']}\nTexto do cliente.\n\n" for s in mt.secoes(tipo, paginas))


def testar_conferir(T):
    import manual_conferir as mc
    import manual_texto as mt

    telas = T / "telas"
    png(telas / "01-Visão Geral.png")
    png(telas / "02-Detalhe.png")

    def problemas(texto, pasta=telas, paginas=P):
        return mc.conferir_manual("usuario", mt.ler(texto), paginas, pasta, ["Vendas", "Cliente"])

    conferir("conferir: completo passa", problemas(cheio()) == [], str(problemas(cheio())))
    for nome, texto, trecho in (
        ("seção vazia reprova", cheio().replace("## Glossário\nTexto do cliente.", "## Glossário"), "Glossário"),
        ("página sem texto reprova", cheio().replace("## Página: Detalhe\nTexto do cliente.", ""), "Página: Detalhe"),
        ("seção desconhecida reprova", cheio() + "## Inventada\nx\n", "Inventada"),
        ("DAX no manual do usuário reprova", cheio() + "A fórmula DAX soma.\n", "DAX"),
        ("tabela do modelo entre aspas reprova", cheio() + "Ver 'Vendas'[Valor].\n", "Vendas"),
    ):
        r = problemas(texto)
        conferir("conferir: " + nome, any(trecho in m for m in r), str(r))
    r = problemas(cheio() + "O cliente compra; a medida de segurança também.\n")
    conferir("conferir: nome de tabela como palavra comum passa", not any("Cliente" in m for m in r), str(r))
    r = problemas(cheio(), T / "vazia")
    conferir("conferir: página sem imagem reprova", any("sem imagem" in m for m in r), str(r))
    png(T / "especial" / "03-Vendas_ Real_Meta_.png")
    conferir("conferir: nome com : / ? acha a imagem",
             mc.captura_de("Vendas: Real/Meta?", T / "especial") is not None)
    conferir("conferir: técnico não cobra imagem nem termo",
             mc.conferir_manual("tecnico", mt.ler(cheio("tecnico") + "DAX\n"), P, None, []) == [])


def testar_docx(T):
    import re
    import xml.dom.minidom
    import zipfile
    import docx_simples as ds

    png(T / "f.png")
    d = ds.Documento("Relatório & <Teste>", "1FA8A0", "uso interno")
    d.capa("Manual do usuário")
    d.sumario()
    d.titulo("Capítulo", 1)
    d.paragrafo('a < b & "c" e **forte**\x0b')
    d.lista(["um", "dois"])
    d.tabela([["Pergunta", "Onde olhar"], ["x", "y"]])
    d.figura(T / "f.png", 'Tela "inicial" <1>')
    d.codigo("let\n  a = 1\nin a")
    saida = T / "d.docx"
    d.salvar(saida)
    with zipfile.ZipFile(saida) as z:
        partes = {n: z.read(n) for n in z.namelist()}
    ruins = []
    for nome, dado in partes.items():
        if nome.endswith((".xml", ".rels")):
            try:
                xml.dom.minidom.parseString(dado)
            except Exception as e:
                ruins.append(f"{nome}: {e}")
    conferir("docx: todo XML é válido", not ruins, str(ruins))
    corpo = partes["word/document.xml"].decode("utf-8")
    rels = partes["word/_rels/document.xml.rels"].decode("utf-8")
    conferir("docx: texto escapado e negrito", "a &lt; b &amp; " in corpo and "<w:b/>" in corpo and "**" not in corpo)
    conferir("docx: sumário até o nível 2", 'TOC \\o "1-2"' in corpo)
    alvo = re.search(r'r:embed="(\w+)"', corpo)
    conferir("docx: figura com descrição e relação", "descr=\"Tela &quot;inicial&quot; &lt;1&gt;\"" in corpo
             and bool(alvo) and f'Id="{alvo[1]}"' in rels and any(n.startswith("word/media/") for n in partes))
    conferir("docx: estilos de título nativos", b'w:styleId="Heading2"' in partes["word/styles.xml"]
             and 'w:val="Heading1"' in corpo)
    conferir("docx: rodapé", b"uso interno" in partes["word/footer1.xml"])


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
