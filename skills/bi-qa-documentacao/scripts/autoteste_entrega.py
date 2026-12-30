#!/usr/bin/env python3
"""Autoteste de conferir_relacoes.py, conferir_fontes.py e folha_sem_ia.py, com um projeto mínimo inventado."""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import zipfile

AQUI = pathlib.Path(__file__).resolve().parent
falhas, total = [], 0
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def gravar(p, texto):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(texto if isinstance(texto, str) else json.dumps(texto, ensure_ascii=False), encoding="utf-8")


def rodar(script, *args):
    r = subprocess.run([sys.executable, str(AQUI / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
    return r.returncode, r.stdout + r.stderr


def caso(nome, saida, codigo, tem=(), nao_tem=()):
    global total
    total += 1
    erros = [f"saiu {saida[0]}, esperado {codigo}"] if saida[0] != codigo else []
    erros += [f"faltou: {x}" for x in tem if x not in saida[1]] + [f"não devia ter: {x}" for x in nao_tem if x in saida[1]]
    if erros:
        falhas.append(f"{nome}: {'; '.join(erros)}\n{saida[1][:900]}")


def tabela(nome, colunas, fonte, grupo="Fatos", extra="", medidas=""):
    q = f"'{nome}'" if " " in nome else nome
    return (f"table {q}\n{extra}" + medidas + "".join(f"\n\tcolumn {c}\n\t\tdataType: {t}\n\t\tsourceColumn: {c}\n" for c, t in colunas)
            + f"\n\tpartition {q} = m\n\t\tmode: import\n\t\tqueryGroup: {grupo}\n\t\tsource = {fonte}\n")


NA_NUVEM = 'Excel.Workbook(Web.Contents("https://loja.sharepoint.com/sites/bi/base.xlsx"))'
MEDIDAS = ("\n\t/// Soma do valor das vendas.\n\tmeasure Faturado = SUM ( 'Vendas'[Valor] )\n"
           "\n\t/// Mesmo período do ano anterior.\n\tmeasure 'Faturado (AA)' = [Faturado] * 0\n"
           "\n\tmeasure Desenho = \"data:image/svg+xml;utf8,<svg fill='#FF0000'/>\"\n")


def projeto(base, relacao="relationship r1\n\tfromColumn: Vendas.Loja\n\ttoColumn: 'Minha Loja'.Loja\n", fonte=NA_NUVEM, loja="int64",
            expressoes="", medidas=MEDIDAS, extra="", tabelas=()):
    d = base / "P.SemanticModel/definition"
    gravar(d / "tables/Vendas.tmdl", tabela("Vendas", [("Loja", "int64"), ("Valor", "decimal")], fonte, extra=extra, medidas=medidas))
    gravar(d / "tables/Minha Loja.tmdl", tabela("Minha Loja", [("Loja", loja)], NA_NUVEM, "Dimensões"))
    for nome, texto in tabelas:
        gravar(d / f"tables/{nome}.tmdl", texto)
    gravar(d / "relationships.tmdl", relacao)
    if expressoes:
        gravar(d / "expressions.tmdl", expressoes)
    r = base / "P.Report"
    gravar(base / "P.pbip", {"artifacts": [{"report": {"path": "P.Report"}}]})
    gravar(r / "definition.pbir", {"datasetReference": {"byPath": {"path": "../P.SemanticModel"}}})
    gravar(r / "definition/report.json", {"themeCollection": {"customTheme": {"name": "Azul.json"}}})
    gravar(r / "definition/pages/pages.json", {"pageOrder": ["p1"]})
    gravar(r / "definition/pages/p1/page.json", {"displayName": "Visão Geral", "objects": {"background": [
        {"properties": {"image": {"image": {"url": {"expr": {"ResourcePackageItem": {"ItemName": "fundo.png"}}}}}}}]}})
    fonte_de = lambda t: {"SourceRef": {"Entity": t}}  # noqa: E731
    gravar(r / "definition/pages/p1/visuals/v1/visual.json", {"visual": {"visualType": "slicer", "syncGroup": {"groupName": "Loja"}, "query": {
        "queryState": {"Values": {"projections": [{"field": {"Column": {"Expression": fonte_de("Minha Loja"), "Property": "Loja"}}}]}}}}})
    gravar(r / "definition/pages/p1/visuals/v2/visual.json", {"visual": {"visualType": "cardVisual", "query": {"queryState": {"Data": {"projections": [
        {"field": {"Measure": {"Expression": fonte_de("Vendas"), "Property": m}}} for m in ("Faturado", "Faturado (AA)", "Desenho")]}}}}})
    return d


REMOVIDA = ('expression Lago = AzureStorage.DataLake("https://lago.dfs.fabric.microsoft.com/x")\n\tlineageTag: 1\n\n\tannotation PBI_RemovedChildren = '
            '[{"remoteItemId":{"analysisServicesObject":{"sourceName":null,"sourceLineageTag":"[dbo].[vendas]"}},"objectType":"Table"}]\n')


def entidade(etiqueta, fonte="Lago"):
    return ("Remota", f"table Remota\n\tsourceLineageTag: {etiqueta}\n\n\tcolumn Loja\n\t\tdataType: int64\n\t\tsourceLineageTag: Loja\n\n"
            f"\tpartition Remota = entity\n\t\tmode: directLake\n\t\tsource\n\t\t\tentityName: vendas\n\t\t\texpressionSource: {fonte}\n")


with tempfile.TemporaryDirectory() as tmp:
    raiz, n = pathlib.Path(tmp), 0

    def novo(**k):
        global n
        n += 1
        base = raiz / f"c{n}"
        return base, projeto(base, **k)

    R = "conferir_relacoes.py"
    base, d = novo()
    dax = raiz / "r.dax"
    caso("modelo certo", rodar(R, d, "--consultas", dax), 0, ["1 relação(ões)", "0 a corrigir, 0 a decidir"], ["[decidir]"])
    texto = dax.read_text(encoding="utf-8")
    caso("consulta usa os nomes certos", (0, texto), 0, ["DISTINCT ( 'Minha Loja'[Loja] )", "Chaves sem par", "'Vendas'[Loja]"], ["\n---\n"])
    caso("tipos diferentes", rodar(R, novo(loja="string")[1]), 1, ["[corrigir]", "tipos diferentes (int64 e string)"])
    caso("coluna que não existe", rodar(R, novo(relacao="relationship r1\n\tfromColumn: Vendas.Filial\n\ttoColumn: 'Minha Loja'.Loja\n")[1]), 1,
         ["não existe a coluna Vendas[Filial]"])
    r1 = "relationship r1\n\t{}\n\tfromColumn: Vendas.Loja\n\ttoColumn: 'Minha Loja'.Loja\n"
    caso("dois sentidos", rodar(R, novo(relacao=r1.format("crossFilteringBehavior: bothDirections"))[1]), 0, ["filtra nos dois sentidos"])
    caso("muitos para muitos", rodar(R, novo(relacao=r1.format("toCardinality: many"))[1]), 0, ["muitos para muitos"])
    caso("inativa sem uso", rodar(R, novo(relacao=r1.format("isActive: false"))[1]), 0, ["inativa e nenhuma medida a ativa"])
    ativa = "\n\tmeasure M = CALCULATE ( 1, USERELATIONSHIP ( 'Minha Loja'[Loja], Vendas[Loja] ) )\n"
    caso("inativa em uso, na ordem inversa", rodar(R, novo(relacao=r1.format("isActive: false"), medidas=ativa)[1]), 0, [], ["inativa"])
    caso("fato sem relação", rodar(R, novo(relacao="")[1]), 0, ["sem nenhuma relação: Vendas"], ["Minha Loja"])
    caso("marcada como removida e presente", rodar(R, novo(expressoes=REMOVIDA, tabelas=[entidade("[dbo].[vendas]")])[1]), 0, ["Remota: está no modelo", "fonte Lago"])
    caso("marca de outra tabela é normal", rodar(R, novo(expressoes=REMOVIDA, tabelas=[entidade("[dbo].[metas]")])[1]), 0, [], ["PBI_RemovedChildren"])
    caso("marca de outra fonte é normal", rodar(R, novo(expressoes=REMOVIDA, tabelas=[entidade("[dbo].[vendas]", "Outra")])[1]), 0, [], ["PBI_RemovedChildren"])
    caso("pasta errada", rodar(R, raiz), 2, ["não conferidas"])
    # corte em hoje: só na dimensão deixa "(Em branco)" no filtro; janela para a frente não é corte
    hoje = "expression Hoje = Date.From(DateTimeZone.RemoveZone(DateTimeZone.SwitchZone(DateTimeZone.FixedUtcNow(), -3)))\n"
    linhas = "Table.SelectRows(T, each [Data] {})"
    for nome, fato, avisa in (("dimensão cortada e fato não", 'Table.SelectColumns(T, {"Código da Minha Loja"})', True),
                              ("fato com janela para a frente", linhas.format("<= Date.AddDays(Hoje, 90)"), True),
                              ("os dois cortados", linhas.format("<= Hoje"), False),
                              ("fato que consulta a dimensão", '(Table.Join(T, "Loja", #"Minha Loja", "Loja"))', False)):
        _, d2 = novo(fonte=fato, expressoes=hoje)
        for arq in (d2 / "tables").glob("*.tmdl"):
            t2 = arq.read_text(encoding="utf-8")
            if t2.startswith("table 'Minha Loja'"):
                arq.write_text(re.sub(r"\n\tpartition .*", "", t2, flags=re.S) + "\n\tpartition L = m\n\t\tmode: import\n\t\tsource = " + linhas.format("<= Hoje") + "\n", encoding="utf-8")
        caso(f"corte em hoje: {nome}", rodar(R, d2), 0, ["Minha Loja descarta"] if avisa else [], [] if avisa else ["descarta"])
    # filtros do relatório: uma consulta por campo; segmentação solta que alimenta medida é simulador
    def segmentacao(tabela, coluna):
        c = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": tabela}}, "Property": coluna}}}
        return {"visual": {"visualType": "slicer", "query": {"queryState": {"Values": {"projections": [c]}}}}}
    rel = raiz / "rel/definition"
    gravar(rel / "pages/p/visuals/a/visual.json", segmentacao("Minha Loja", "Loja"))
    caso("filtro vira consulta", rodar(R, d, "--filtros", rel, "--consultas", dax), 0, ["2 consulta(s)"], ["simulador"])
    caso("consulta do filtro", (0, dax.read_text(encoding="utf-8")), 0, ['"Itens vazios"', "VALUES ( 'Minha Loja'[Loja] )"])
    solta = novo(relacao="", medidas="\n\tmeasure M = SELECTEDVALUE ( 'Minha Loja'[Loja] ) * 2\n")[1]
    caso("simulador", rodar(R, solta, "--filtros", rel), 0, ["Minha Loja: escolha solta"])
    def resposta(**linha):
        campos = "".join(f"<{k}>{v}</{k}>" for k, v in linha.items())
        gravar(raiz / "resposta.json", {"refresh": "ok", "q1": f'<root xmlns="urn:x"><row>{campos}</row></root>'})
        return rodar(R, "--ler", raiz / "resposta.json")
    caso("filtro com vazio", resposta(Filtro="L[Loja]", Itens=3, Itens_x0020_vazios=1), 1, ["filtro L[Loja]: a lista mostra (Em branco)"])
    caso("filtro limpo", resposta(Filtro="L[Loja]", Itens=3, Itens_x0020_vazios=0), 0, ["1 contagem", "0 a corrigir"])
    caso("chave sem par", resposta(Relação="V -> L", Chaves_x0020_sem_x0020_par=2, Linhas_x0020_sem_x0020_par=5), 0, ["2 chave(s) sem par em 5 linha(s)"])
    caso("resposta sem contagem não aprova", resposta(Outra=1), 2, ["nada foi conferido"])

    F = "conferir_fontes.py"
    caso("fonte na nuvem", rodar(F, base / "P.pbip"), 0, ["Nenhum caminho deste computador", "teste no serviço"])
    caso("arquivo do computador", rodar(F, novo(fonte='Excel.Workbook(File.Contents("C:\\Dados\\base.xlsx"))')[1]), 1, ["C:\\Dados\\base.xlsx", "só existe neste computador"])
    caso("parâmetro com a pasta", rodar(F, novo(fonte='File.Contents(Caminho & "\\base.xlsx")',
         expressoes='expression Caminho = "D:\\Dados" meta [IsParameterQuery=true, Type="Text"]\n')[1]), 1, ["D:\\Dados", "em: Caminho"])
    caso("rede e servidor da empresa", rodar(F, novo(fonte='Table.Combine({File.Contents("\\\\servidor\\pasta\\a.csv"), Sql.Database(Servidor, "Loja")})',
         expressoes='expression Servidor = "SRV01" meta [IsParameterQuery=true, Type="Text"]\n')[1]), 1, ["pasta da rede", "SRV01", "gateway"])
    caso("banco na nuvem não pede gateway", rodar(F, novo(fonte='Sql.Database("loja.database.windows.net", "Loja")')[1]), 0, [], ["gateway"])
    caso("OneDrive de uma pessoa", rodar(F, novo(fonte='Web.Contents("https://loja-my.sharepoint.com/personal/ana/base.xlsx")')[1]), 1, ["OneDrive de uma pessoa"])
    comentada = '\n\t\t\tlet\n\t\t\t\t// antes: "C:\\Velho\\a.xlsx"\n\t\t\t\tF = Web.Contents("https://loja.sharepoint.com/a//b.xlsx") /* "C:\\B" */\n\t\t\tin\n\t\t\t\tF'
    caso("comentário não conta", rodar(F, novo(fonte=comentada)[1]), 0, [], ["Velho", "C:\\B"])
    caso("tabela com dados dentro", rodar(F, novo(fonte='Table.FromRows({{1, 2}}, {"Loja", "Valor"})')[1]), 0, ["dentro do próprio arquivo: Vendas"])
    com_filtro, _ = novo()
    gravar(com_filtro / "P.Report/definition/pages/p1/visuals/v3/visual.json", {"visual": {}, "filterConfig": {"filters": [{"filter": {"Where": []}}]}})
    caso("valor escolhido em filtro", rodar(F, com_filtro / "P.pbip"), 0, ["valores escolhidos em filtros", "em 1 arquivo"])
    aviso = "A data de hoje depende de onde a consulta roda"
    zona = "DateTimeZone.SwitchZone(DateTimeZone.FixedUtcNow(), -3)"
    for nome, m, ruim in (("LocalNow", "Date.From(DateTime.LocalNow())", True), ("fuso sem RemoveZone", f"Date.From({zona})", True),
                          ("fórmula certa", f"Date.From(DateTimeZone.RemoveZone({zona}))", False),
                          ("LocalNow só em texto", '"DateTime.LocalNow()"', False),
                          ("tabela Atualização do Builder", '#table({"Momento"}, {{DateTimeZone.RemoveZone(DateTimeZone.SwitchZone(DateTimeZone.UtcNow(), -3, 0))}})', False)):
        caso(f"hoje: {nome}", rodar(F, novo(fonte=m)[1]), int(ruim), [aviso] if ruim else [], [] if ruim else [aviso])
    caso("projeto que não existe", rodar(F, raiz / "x.pbip"), 2, ["não conferidas"])

    base, _ = novo(fonte='File.Contents(Caminho & "\\base.xlsx")', expressoes='expression Caminho = "D:\\Dados" meta [IsParameterQuery=true, Type="Text"]\n')
    antes = {p: p.read_bytes() for p in base.rglob("*") if p.is_file()}
    folha = raiz / "folha.docx"
    saida = rodar("folha_sem_ia.py", base / "P.pbip", "--saida", folha)
    conteudo = re.sub(r"<[^>]+>", "", zipfile.ZipFile(folha).read("word/document.xml").decode("utf-8")) if folha.is_file() else ""
    caso("folha com os nomes do projeto", (saida[0], conteudo), 0,
         ["Azul.json", "1 página tem uma imagem de fundo", "Minha Loja", "Faturado", "Soma do valor das vendas.", "D:\\Dados",
          "Editar parâmetros", "Vendas com Minha Loja", "1 medida faz", "Não sincronizar", "só nesta, primeiro desligue"], ["Ctrl + Z", "Faturado (AA)", "passeio"])
    gravar(base / "P.Report/definition/pages/p1/visuals/v9/visual.json", {"visual": {"visualType": "image", "objects": {"general": "passeio_p1_0.png"}}})
    rodar("folha_sem_ia.py", base / "P.pbip", "--saida", folha)
    com_passeio = re.sub(r"<[^>]+>", "", zipfile.ZipFile(folha).read("word/document.xml").decode("utf-8"))
    os.remove(base / "P.Report/definition/pages/p1/visuals/v9/visual.json")
    caso("folha avisa do passeio", (0, com_passeio), 0, ["é feito de imagens"])
    caso("folha não mexe no projeto", (int(antes != {p: p.read_bytes() for p in base.rglob("*") if p.is_file()}), ""), 0)
    caso("folha sem projeto", rodar("folha_sem_ia.py", raiz / "nada.pbip"), 2, ["não gerada"])

for f in falhas:
    print("FALHOU", f)
print(f"{total - len(falhas)} de {total} casos passaram")
sys.exit(1 if falhas else 0)
