#!/usr/bin/env python3
"""Confere os papéis de segurança (RLS e OLS) de um modelo em TMDL, só com a biblioteca padrão.

Uso:
    python checar_rls.py "<Projeto>.SemanticModel/definition"

Lê `roles/*.tmdl`, `tables/*.tmdl` e `relationships.tmdl`. Não prova que a regra filtra certo (para isso,
`consulta_motor.ps1` com `-- roles:`); acha o que costuma dar errado. Achados:

  erro      nome-com-virgula   nome de papel com vírgula (o Desktop não aceita)
  erro      directquery        LOOKUPVALUE ou PATHCONTAINS na regra de tabela DirectQuery (sem suporte)
  conferir  libera-tudo        regra que devolve sempre verdadeiro (a pessoa vê todas as linhas da tabela)
  conferir  termina-em-true    IF cujo "senão" é TRUE(): qualquer valor inesperado vê tudo (falhe fechado)
  conferir  username           USERNAME() na regra: no Desktop devolve DOMÍNIO\\usuário, no Serviço o UPN
  conferir  mapeamento-aberto  tabela de mapeamento lida pela regra sem `FALSE ()` no mesmo papel
  conferir  email-literal      e-mail escrito na regra (use a tabela de mapeamento)
  conferir  permissao-alta     papel de RLS com modelPermission acima de read
  conferir  userelationship    medida com USERELATIONSHIP num modelo com RLS (pode dar erro)
  conferir  bidirecional       mais de uma relação com filtro de segurança nos dois sentidos na mesma tabela

Sai com código 1 se houver "erro"; "conferir" não reprova. Sem pasta `roles/`, diz que não há papéis e sai com 0.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from tmdl_parser import caminho_longo  # noqa: E402

for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def sem_texto(expressao):
    """Tira comentários e o conteúdo das cadeias, para as buscas não tropeçarem em texto."""
    t = re.sub(r"/\*.*?\*/", " ", expressao, flags=re.S)
    t = re.sub(r"(//|--)[^\n]*", " ", t)
    return re.sub(r'"(?:[^"]|"")*"', '""', t)


def nome_tmdl(texto):
    texto = texto.strip()
    return texto[1:-1].replace("''", "'") if texto.startswith("'") and texto.endswith("'") else texto


def ler_papel(arquivo):
    """Papel: nome, modelPermission e, por tabela, a expressão (várias linhas) do tablePermission."""
    linhas = arquivo.read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")
    papel = {"nome": arquivo.stem, "modelo": "", "tabelas": {}, "arquivo": arquivo.name}
    atual = None
    nivel_decl = None
    for linha in linhas:
        if not linha.strip() or linha.lstrip().startswith("///"):
            continue
        indent = len(linha) - len(linha.lstrip("\t"))
        m = re.match(r"\s*role\s+(.+?)\s*$", linha)
        if m and indent == 0:
            papel["nome"] = nome_tmdl(m.group(1))
            continue
        m = re.match(r"\t+tablePermission\s+('(?:[^']|'')+'|[^\s=]+)\s*(?:=\s*(.*))?$", linha)
        if m and indent == 1:
            atual = nome_tmdl(m.group(1))
            nivel_decl = indent
            papel["tabelas"][atual] = (m.group(2) or "").strip()
            continue
        m = re.match(r"\t+modelPermission:\s*(\S+)", linha)
        if m and indent == 1:
            papel["modelo"] = m.group(1)
            atual = None
            continue
        if atual is not None and indent > nivel_decl:
            if re.match(r"\t+(columnPermission|metadataPermission)\b", linha):
                continue
            papel["tabelas"][atual] += "\n" + linha.strip()
        elif indent <= 1:
            atual = None
    return papel


def tabelas_do_modelo(pasta):
    nomes = set()
    for f in (pasta / "tables").glob("*.tmdl") if (pasta / "tables").is_dir() else []:
        m = re.match(r"\s*table\s+('(?:[^']|'')+'|\S+)", f.read_text(encoding="utf-8-sig"))
        if m:
            nomes.add(nome_tmdl(m.group(1)))
    return nomes


def tabelas_directquery(pasta):
    achadas = set()
    for f in (pasta / "tables").glob("*.tmdl") if (pasta / "tables").is_dir() else []:
        t = f.read_text(encoding="utf-8-sig")
        m = re.match(r"\s*table\s+('(?:[^']|'')+'|\S+)", t)
        if m and re.search(r"mode:\s*directQuery", t, re.I):
            achadas.add(nome_tmdl(m.group(1)))
    return achadas


def checar(pasta):
    pasta = caminho_longo(pasta)
    roles = pasta / "roles"
    arquivos = sorted(roles.glob("*.tmdl")) if roles.is_dir() else []
    if not arquivos:
        return None
    achados = []

    def achar(tipo, rotulo, onde, texto):
        achados.append((tipo, rotulo, f"{onde}: {texto}"))

    dq = tabelas_directquery(pasta)
    modelo = tabelas_do_modelo(pasta)
    for arq in arquivos:
        p = ler_papel(arq)
        nome = p["nome"]
        if "," in nome:
            achar("erro", "nome-com-virgula", nome, "o nome do papel não pode ter vírgula")
        rls = [t for t, e in p["tabelas"].items() if e]
        if rls and p["modelo"] and p["modelo"] != "read":
            achar("conferir", "permissao-alta", nome, f"modelPermission: {p['modelo']} (leitor precisa só de read)")
        for tabela, expr in p["tabelas"].items():
            if not expr:
                continue
            limpa = sem_texto(expr)
            onde = f"{nome} › {tabela}"
            if re.fullmatch(r"\s*TRUE\s*\(\s*\)\s*", limpa, re.I):
                achar("conferir", "libera-tudo", onde, "a regra é TRUE (): todas as linhas, para todo membro do papel")
            if re.search(r"IF\s*\(", limpa, re.I) and re.search(r",\s*TRUE\s*\(\s*\)\s*\)\s*\)*\s*$", limpa, re.I):
                achar("conferir", "termina-em-true", onde, "IF com TRUE () no senão: valor inesperado vê tudo; termine em FALSE ()")
            if re.search(r"\bUSERNAME\s*\(", limpa, re.I):
                achar("conferir", "username", onde, "USERNAME () muda de formato entre Desktop e Serviço; prefira USERPRINCIPALNAME ()")
            if re.search(r'"[^"\s]+@[^"\s]+\.[^"\s]+"', expr):
                achar("conferir", "email-literal", onde, "e-mail escrito na regra; ele fica no arquivo publicado e na documentação")
            if tabela in dq and re.search(r"\b(LOOKUPVALUE|PATHCONTAINS|PATH)\s*\(", limpa, re.I):
                achar("erro", "directquery", onde, "LOOKUPVALUE e PATHCONTAINS não têm suporte em regra de tabela DirectQuery")
        lidas = set()
        if any(re.search(r"\bUSER(PRINCIPAL)?NAME\s*\(", sem_texto(e), re.I) for e in p["tabelas"].values()):
            for e in p["tabelas"].values():
                for m in re.finditer(r"\b(?:CONTAINS|FILTER|LOOKUPVALUE|CALCULATETABLE)\s*\(\s*('(?:[^']|'')+'|[A-Za-z_][\w ]*?)\s*[\[,]", sem_texto(e), re.I):
                    lidas.add(nome_tmdl(m.group(1)).strip())
        for tabela in sorted(lidas):
            if modelo and tabela not in modelo:
                continue  # variável da regra ou nome que não é tabela
            if tabela in p["tabelas"] and re.fullmatch(r"\s*FALSE\s*\(\s*\)\s*", sem_texto(p["tabelas"][tabela]), re.I):
                continue
            if tabela in p["tabelas"] and p["tabelas"][tabela]:
                continue  # a própria regra do papel já filtra essa tabela
            achar("conferir", "mapeamento-aberto", nome, f"a regra lê a tabela {tabela}, que o papel não bloqueia com FALSE ()")
    for f in (pasta / "tables").glob("*.tmdl") if (pasta / "tables").is_dir() else []:
        if re.search(r"USERELATIONSHIP\s*\(", sem_texto(f.read_text(encoding="utf-8-sig")), re.I):
            achar("conferir", "userelationship", f.stem, "USERELATIONSHIP com RLS pode dar erro; refaça com relação do modelo")
    rel = pasta / "relationships.tmdl"
    if rel.is_file():
        por_tabela = {}
        for bloco in re.split(r"(?m)^relationship\b", rel.read_text(encoding="utf-8-sig"))[1:]:
            if re.search(r"securityFilteringBehavior:\s*bothDirections", bloco, re.I):
                m = re.search(r"toColumn:\s*('(?:[^']|'')+'|[^.\s]+)\.", bloco)
                if m:
                    por_tabela.setdefault(nome_tmdl(m.group(1)), 0)
                    por_tabela[nome_tmdl(m.group(1))] += 1
        for t, n in por_tabela.items():
            if n > 1:
                achar("conferir", "bidirecional", t, f"{n} relações com filtro de segurança nos dois sentidos; o Desktop só permite uma")
    return achados


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    pasta = pathlib.Path(sys.argv[1])
    if not pasta.is_dir():
        print(f"pasta não encontrada: {pasta}", file=sys.stderr)
        return 2
    achados = checar(pasta)
    if achados is None:
        print("sem papéis (roles/*.tmdl): nada a conferir")
        return 0
    for tipo, rotulo, texto in achados:
        print(f"## {tipo} {rotulo}: {texto}")
    erros = sum(1 for a in achados if a[0] == "erro")
    print(f"\n{len(achados)} achado(s); {erros} erro(s)")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
