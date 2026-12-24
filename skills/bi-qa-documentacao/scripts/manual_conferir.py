"""Reprova o manual antes de gerar: seção vazia ou desconhecida, página sem imagem e termo técnico."""
import pathlib
import re

from manual_navegar import conferir_assuntos
from manual_texto import secoes

TERMOS = ("DAX", "TMDL", r"medidas? (?:DAX|calculada)", "tabela fato")


def capturas_de(nome_pagina, pasta):
    """PNG 'NN-<página>.png' do capturar_relatorio.ps1, que troca \\ / : * ? " < > | por _."""
    alvo = re.sub(r'[\\/:*?"<>|]', "_", nome_pagina)
    return [a for a in sorted(pathlib.Path(pasta).glob("*.png")) if re.sub(r"^\d+-", "", a.stem) == alvo]


def captura_de(nome_pagina, pasta):
    achadas = capturas_de(nome_pagina, pasta)
    return achadas[0] if achadas else None


def _textos(blocos):
    for tipo, conteudo in blocos:
        if tipo == "lista":
            yield from conteudo
        elif tipo == "tabela":
            for linha in conteudo:
                yield from linha
        else:
            yield conteudo


def conferir_manual(tipo, texto_lido, paginas, pasta_capturas, tabelas, assuntos=()):
    problemas = []
    lista = secoes(tipo, paginas, assuntos)
    for s in lista:
        if s["obrigatoria"] and not texto_lido.get(s["titulo"]):
            problemas.append(f"seção vazia: {s['titulo']}")
    conhecidas = {s["titulo"] for s in lista}
    problemas += [f"seção desconhecida no arquivo de texto: {t}" for t in texto_lido if t not in conhecidas]
    problemas += [f"página sem imagem: {p['nome']}" for p in paginas
                  if not (pasta_capturas and captura_de(p["nome"], pasta_capturas))]
    for p in paginas:
        repetidas = capturas_de(p["nome"], pasta_capturas) if pasta_capturas else []
        if len(repetidas) > 1:
            problemas.append(f"mais de uma captura de '{p['nome']}', apague a antiga: "
                             + ", ".join(a.name for a in repetidas))
    if tipo != "usuario":
        return problemas
    problemas += conferir_assuntos(texto_lido, assuntos)
    for titulo, blocos in texto_lido.items():
        texto = " ".join(_textos(blocos))
        for termo in TERMOS:
            achado = re.search(rf"\b{termo}\b", texto, re.I)
            if achado:
                problemas.append(f"termo técnico em '{titulo}': {achado[0]}")
        for tabela in tabelas:
            if re.search(rf"'{re.escape(tabela)}'|\b{re.escape(tabela)}\[", texto):
                problemas.append(f"nome de tabela do modelo em '{titulo}': {tabela}")
    return problemas
