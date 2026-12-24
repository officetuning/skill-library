"""Texto dos manuais: seções fixas e leitura do Markdown simples que o Claude escreve."""
import re

USUARIO_ANTES = [
    ("Para que serve", "Tabela pergunta | onde olhar e um passo a passo de cinco minutos."),
    ("Palavras e sinais do relatório", "Cada termo e sinal visual, a data de atualização e o que é vazio."),
    ("De onde vêm os dados", "Fontes, o que se lê de cada uma, tratamento em passos e como atualizar."),
    ("Navegar e filtrar", "Menu, cada filtro, quais não valem para algum número e como o período é escolhido."),
]
USUARIO_DEPOIS = [
    ("Cuidados na leitura", "O que pode enganar, inclusive percentuais parecidos com bases diferentes."),
    ("Perguntas frequentes", "Um '### pergunta' para cada uma, com a resposta."),
    ("Glossário", "Tabela termo | significado."),
    ("Ficha", "Equipe, versão e data."),
]
PAGINA = {
    "pagina": "Que pergunta responde; tabela quadro (título na tela) | como ler; '### Que decisão isso apoia'.",
    "dica": "Onde passar o mouse para abrir e o que a dica mostra.",
    "detalhe": "Como abrir (botão direito), o que contém, como voltar e por que o total pode diferir.",
}
TECNICO = [
    ("Visão geral", "Propósito, público, fontes, armazenamento e frequência de atualização."),
    ("Fontes e Power Query", "O que cada consulta faz com a fonte; o código sai do projeto."),
    ("Operação e atualização", "Ordem do refresh, credenciais, fuso e como trocar de ambiente."),
    ("Pendências e histórico", "O que falta, recomendações e mudanças por versão."),
]


def secoes(tipo, paginas, assuntos=()):
    if tipo == "tecnico":
        lista = TECNICO
    else:
        meio = [(f"Página: {p['nome']}", PAGINA[p.get("tipo", "pagina")]
                 + (f" Quadros: {'; '.join(p['quadros'])}." if p.get("quadros") else "")
                 + (f" Filtros: {'; '.join(p['filtros'])}." if p.get("filtros") else "")) for p in paginas]
        usar = [(a["secao"], a["instrucao"], a["texto"]) for a in assuntos]
        lista = USUARIO_ANTES + usar + meio + USUARIO_DEPOIS
    return [{"titulo": s[0], "instrucao": s[1], "texto": s[2] if len(s) > 2 else "", "obrigatoria": True} for s in lista]


def esqueleto(tipo, paginas, assuntos=()):
    return "".join(f"## {s['titulo']}\n<!-- {s['instrucao']} -->\n{s['texto']}\n" for s in secoes(tipo, paginas, assuntos))


def ler(texto):
    """{seção: [(tipo, conteúdo)]}, com tipos p, lista, tabela e h3."""
    texto = re.sub(r"<!--.*?-->", "", texto.lstrip("﻿").replace("\r\n", "\n"), flags=re.S)
    saida, atual, aberto = {}, None, None
    for linha in texto.split("\n"):
        linha = linha.strip()
        if linha.startswith("## "):
            atual, aberto = saida.setdefault(linha[3:].strip(), []), None
            continue
        if atual is None or not linha:
            aberto = None
        elif linha.startswith("### "):
            atual.append(("h3", linha[4:].strip()))
            aberto = None
        elif linha.startswith(("- ", "* ")):
            if aberto != "lista":
                atual.append(("lista", []))
                aberto = "lista"
            atual[-1][1].append(linha[2:].strip())
        elif linha.startswith("|"):
            celulas = [c.strip() for c in linha.strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", c) for c in celulas):
                continue
            if aberto != "tabela":
                atual.append(("tabela", []))
                aberto = "tabela"
            atual[-1][1].append(celulas)
        elif re.match(r"\d{1,2}[.)]\s", linha):
            atual.append(("p", linha))
            aberto = "p"
        elif aberto == "p":
            atual[-1] = ("p", atual[-1][1] + " " + linha)
        else:
            atual.append(("p", linha))
            aberto = "p"
    return saida
