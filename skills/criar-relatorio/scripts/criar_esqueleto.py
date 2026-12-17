#!/usr/bin/env python3
"""Cria o esqueleto de um projeto Power BI (.pbip) que o Desktop abre de primeira.

Grava só o que o Desktop recusa quando está errado: .pbip, modelo (definition.pbism,
database, model, parâmetro, cultura), relatório (definition.pbir, version.json,
report.json com tema e recursos, pages.json com abertura explícita) e as páginas
Início, Sobre, Detalhe e Dica. Os formatos foram copiados de um projeto salvo pelo
Power BI Desktop 2.161 (dez/2026); não escreva esses arquivos de memória.

Não cria tabelas, medidas nem visuais: isso é o resto da skill criar-relatorio.

Uso:
  python criar_esqueleto.py --pasta <pasta do projeto> --nome "Nome" \
      --detalhe "Tabela[Coluna]" [--paginas "Visão Geral,Setores"] \
      [--fundos <pasta dos PNGs do Builder>] [--tema <Tema.json do Builder>] \
      [--parametro "Caminho=C:\\pasta\\dados"] [--dica 600x456]

Os PNGs do Builder são reconhecidos pelo final do nome: "Início", "Sobre", "Detalhe",
"Dica de Ferramenta" e o nome de cada página de corpo. Saída: uma linha JSON.
"""
import argparse, json, re, shutil, sys, unicodedata, uuid
from pathlib import Path

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
VERSAO_IMPORT = {"visual": "2.15.0", "report": "3.4.0", "page": "2.3.1"}
BASE_TEMA = "Fluent2-CY26SU12"


def gravar(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    texto = dados if isinstance(dados, str) else json.dumps(dados, ensure_ascii=False, indent=2)
    if caminho.suffix == ".tmdl":
        texto = texto.replace("\r\n", "\n").replace("\n", "\r\n")  # o Desktop grava TMDL com CRLF
    caminho.write_bytes(texto.encode("utf-8"))


def sem_acento(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9_.-]", "_", s)


def idzinho():
    return uuid.uuid4().hex[:20]


def literal(valor):
    return {"expr": {"Literal": {"Value": valor}}}


def fundo(arquivo, nome_original):
    return [{"properties": {
        "image": {"image": {
            "name": literal("'" + nome_original.replace("'", "''") + "'"),
            "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources",
                                                     "PackageType": 1, "ItemName": arquivo}}},
            "scaling": literal("'Fit'")}},
        "transparency": literal("0D")}}]


def pagina(nome, titulo, largura=1920, altura=1080, png=None, extra=None):
    p = {"$schema": SCHEMA + "item/report/definition/page/2.1.0/schema.json",
         "name": nome, "displayName": titulo, "displayOption": "FitToPage",
         "height": altura, "width": largura}
    if png:
        p["objects"] = {"background": fundo(*png)}
    p.update(extra or {})
    return p


def coluna(tabela, campo):
    return {"Column": {"Expression": {"SourceRef": {"Entity": tabela}}, "Property": campo}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pasta", required=True)
    ap.add_argument("--nome", required=True)
    ap.add_argument("--detalhe", help="Tabela[Coluna] do drillthrough (chave do Detalhe)")
    ap.add_argument("--paginas", default="", help="páginas de corpo, separadas por vírgula")
    ap.add_argument("--fundos", help="pasta com os PNGs do Background Builder")
    ap.add_argument("--tema", help="Tema.json do Builder")
    ap.add_argument("--parametro", help='Nome=valor do parâmetro de pasta (texto)')
    ap.add_argument("--dica", default="600x456", choices=["320x240", "400x304", "600x456"])
    a = ap.parse_args()

    if not re.fullmatch(r"[^\\/:*?\"<>|]+", a.nome):
        print(json.dumps({"ok": False, "erro": "nome com caracteres que o Windows não aceita"}, ensure_ascii=False))
        return 2
    raiz = Path(a.pasta)
    if (raiz / (a.nome + ".pbip")).exists():
        print(json.dumps({"ok": False, "erro": "já existe um projeto com esse nome nesta pasta; não sobrescrevo"}, ensure_ascii=False))
        return 2
    detalhe = None
    if a.detalhe:
        m = re.fullmatch(r"\s*'?([^\[\]']+)'?\[([^\]]+)\]\s*", a.detalhe)
        if not m:
            print(json.dumps({"ok": False, "erro": "--detalhe precisa ser Tabela[Coluna]"}, ensure_ascii=False))
            return 2
        detalhe = (m.group(1).strip(), m.group(2).strip())

    modelo = raiz / (a.nome + ".SemanticModel")
    rel = raiz / (a.nome + ".Report")
    defm = modelo / "definition"
    defr = rel / "definition"

    # ---- .pbip
    gravar(raiz / (a.nome + ".pbip"), {
        "$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": a.nome + ".Report"}}],
        "settings": {"enableAutoRecovery": True}})

    # ---- modelo
    plat = lambda tipo: {"$schema": SCHEMA + "gitIntegration/platformProperties/2.0.0/schema.json",
                         "metadata": {"type": tipo, "displayName": a.nome},
                         "config": {"version": "2.0", "logicalId": str(uuid.uuid4())}}
    gravar(modelo / ".platform", plat("SemanticModel"))
    gravar(modelo / "definition.pbism", {
        "$schema": SCHEMA + "item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {}})
    gravar(defm / "database.tmdl", "database\n\tcompatibilityLevel: 1702\n")
    gravar(defm / "model.tmdl", (
        "model Model\n\tculture: pt-BR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tsourceQueryCulture: pt-BR\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
        "queryGroup Dimensões\n\n\tannotation PBI_QueryGroupOrder = 2\n\n"
        "queryGroup Fatos\n\n\tannotation PBI_QueryGroupOrder = 3\n\n"
        "queryGroup Internas\n\n\tannotation PBI_QueryGroupOrder = 1\n\n"
        "queryGroup Parâmetros\n\n\tannotation PBI_QueryGroupOrder = 0\n\n"
        "annotation __PBI_TimeIntelligenceEnabled = 0\n"))
    gravar(defm / "cultures" / "pt-BR.tmdl", (
        "cultureInfo pt-BR\n\n\tlinguisticMetadata =\n\t\t\t{\n\t\t\t  \"Version\": \"4.1.0\",\n"
        "\t\t\t  \"Language\": \"en-US\",\n\t\t\t  \"Entities\": {}\n\t\t\t}\n\t\tcontentType: json\n\n"))
    if a.parametro:
        nome_p, _, valor = a.parametro.partition("=")
        valor = valor.replace('"', '""')
        gravar(defm / "expressions.tmdl", (
            "/// Pasta ou arquivo de dados. Troque aqui se a fonte mudar de lugar.\n"
            "expression %s = \"%s\" meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]\n"
            "\tlineageTag: %s\n\tqueryGroup: Parâmetros\n\n\tannotation PBI_NavigationStepName = Navegação\n\n"
            "\tannotation PBI_ResultType = Text\n" % (nome_p.strip(), valor, uuid.uuid4())))

    # ---- recursos (fundos e tema)
    recursos = rel / "StaticResources" / "RegisteredResources"
    itens, pngs = [], {}
    if a.fundos:
        pasta = Path(a.fundos)
        for f in sorted(pasta.glob("*.png")):
            seguro = sem_acento(f.name)
            recursos.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, recursos / seguro)
            pngs[f.stem] = (seguro, f.name)
            itens.append({"name": seguro, "path": seguro, "type": "Image"})
    tema_nome = None
    if a.tema:
        tema_nome = sem_acento(Path(a.tema).name)
        recursos.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(a.tema, recursos / tema_nome)
        itens.append({"name": tema_nome, "path": tema_nome, "type": "CustomTheme"})

    def achar_png(*finais):
        for stem, v in pngs.items():
            if any(stem.lower().endswith(f.lower()) for f in finais):
                return v
        return None

    # ---- relatório
    gravar(rel / ".platform", plat("Report"))
    gravar(rel / "definition.pbir", {
        "$schema": SCHEMA + "item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
        "datasetReference": {"byPath": {"path": "../" + a.nome + ".SemanticModel"}}})
    gravar(defr / "version.json", {
        "$schema": SCHEMA + "item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    colecao = {"baseTheme": {"name": BASE_TEMA, "reportVersionAtImport": dict(VERSAO_IMPORT), "type": "SharedResources"}}
    if tema_nome:
        colecao["customTheme"] = {"name": tema_nome, "reportVersionAtImport": dict(VERSAO_IMPORT), "type": "RegisteredResources"}
    pacotes = [{"name": "SharedResources", "type": "SharedResources",
                "items": [{"name": BASE_TEMA, "path": "BaseThemes/" + BASE_TEMA + ".json", "type": "BaseTheme"}]}]
    if itens:
        pacotes.append({"name": "RegisteredResources", "type": "RegisteredResources", "items": itens})
    gravar(defr / "report.json", {
        "$schema": SCHEMA + "item/report/definition/report/3.5.0/schema.json",
        "themeCollection": colecao,
        "objects": {"section": [{"properties": {"verticalAlignment": literal("'Top'")}}],
                    "outspacePane": [{"properties": {"expanded": literal("false")}}]},
        "resourcePackages": pacotes,
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
        "linguisticSchemaSyncVersion": 1})

    # ---- páginas
    paginas = [("p01_inicio", "Início", dict(png=achar_png("Início", "Inicio")))]
    for i, titulo in enumerate([t.strip() for t in a.paginas.split(",") if t.strip()], start=2):
        slug = re.sub(r"[^a-z0-9]+", "_", sem_acento(titulo).lower()).strip("_")
        paginas.append(("p%02d_%s" % (i, slug), titulo, dict(png=achar_png(titulo))))
    n = len(paginas) + 1
    paginas.append(("p%02d_sobre" % n, "Sobre", dict(png=achar_png("Sobre"))))
    if detalhe:
        f, p_, b = idzinho(), idzinho(), idzinho()
        paginas.append(("p%02d_detalhe" % (n + 1), "Detalhe", dict(
            png=achar_png("Detalhe"),
            extra={"visibility": "HiddenInViewMode",
                   "filterConfig": {"filters": [{"name": f, "field": coluna(*detalhe),
                                                 "type": "Categorical", "howCreated": "Drillthrough"}]},
                   "pageBinding": {"name": p_, "type": "Drillthrough", "acceptsFilterContext": "None",
                                   "parameters": [{"name": b, "boundFilter": f, "fieldExpr": coluna(*detalhe)}]}})))
    larg, alt = (int(x) for x in a.dica.split("x"))
    paginas.append(("p%02d_dica" % (n + (2 if detalhe else 1)), "Dica de Ferramenta", dict(
        png=achar_png("Dica de Ferramenta", "Dica " + a.dica, "Dica"), largura=larg, altura=alt,
        extra={"visibility": "HiddenInViewMode", "type": "Tooltip"})))
    for nome_p, titulo, kw in paginas:
        gravar(defr / "pages" / nome_p / "page.json", pagina(nome_p, titulo, **kw))
    gravar(defr / "pages" / "pages.json", {
        "$schema": SCHEMA + "item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p[0] for p in paginas],
        "activePageName": "p01_inicio", "landingPageName": "p01_inicio"})

    print(json.dumps({"ok": True, "pbip": str(raiz / (a.nome + ".pbip")),
                      "paginas": [p[0] for p in paginas],
                      "sem_fundo": [p[0] for p in paginas if not p[2].get("png")]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
