#!/usr/bin/env python3
"""Cria o esqueleto de um projeto Power BI (.pbip) que o Desktop abre de primeira.

Grava um .gitignore (se não houver) e o que o Desktop recusa quando está errado: .pbip, modelo (definition.pbism,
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


GITIGNORE = """\
# Cache com os dados e preferências deste computador
**/.pbi/localSettings.json
**/.pbi/cache.abf
*.abf
# Pacotes e temporários. Base de dados em .zip também fica de fora: guarde-a descompactada ou apague a linha *.zip
*.zip
*.log
*.err
~$*
__pycache__/
_tmp*/
"""


def sem_acento(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9_.-]", "_", s)


def registrar_pngs(pasta, recursos, itens):
    """Copia os PNGs do Builder para os recursos do relatório e devolve {nome sem extensão: (arquivo, original)}."""
    pngs = {}
    for f in sorted(Path(pasta).glob("*.png")):
        seguro = sem_acento(f.name)
        recursos.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, recursos / seguro)
        pngs[f.stem] = (seguro, f.name)
        if not any(i.get("name") == seguro for i in itens):
            itens.append({"name": seguro, "path": seguro, "type": "Image"})
    return pngs


def tamanho_png(caminho):
    """Largura e altura lidas do cabeçalho do PNG (o Builder grava a Dica no tamanho exato da página)."""
    cab = Path(caminho).read_bytes()[:24]
    return (int.from_bytes(cab[16:20], "big"), int.from_bytes(cab[20:24], "big")) if cab[12:16] == b"IHDR" else None


def png_da_dica(pngs, largura, altura):
    """Nome que o Builder dá: com uma Dica só, "<H1> - Dica de Ferramenta.png"; com duas ou mais, cada uma leva
    o nome do tamanho e "(LxA)". Devolve (png, (largura, altura) do PNG único ou None)."""
    exato = achar(pngs, "(%dx%d)" % (largura, altura))
    if exato:
        return exato, None
    unico = achar(pngs, "Dica de Ferramenta", "Dica")
    return unico, unico


def achar(pngs, *finais):
    for stem, v in pngs.items():
        if any(sem_acento(stem).lower().endswith(sem_acento(f).lower()) for f in finais):
            return v
    return None


def aplicar_fundos(raiz, fundos):
    """Projeto já criado (o Builder exporta depois): registra os PNGs e liga o fundo de cada página pelo título."""
    relatorios = sorted(Path(raiz).glob("*.Report"))
    if len(relatorios) != 1 or not (relatorios[0] / "definition/report.json").is_file():
        print(json.dumps({"ok": False, "erro": "preciso de uma pasta com exatamente um .Report"}))
        return 2
    rel = relatorios[0]
    rj = rel / "definition/report.json"
    dados = json.loads(rj.read_text(encoding="utf-8-sig"))
    pacotes = dados.setdefault("resourcePackages", [])
    pacote = next((p for p in pacotes if p.get("name") == "RegisteredResources"), None)
    if pacote is None:
        pacote = {"name": "RegisteredResources", "type": "RegisteredResources", "items": []}
        pacotes.append(pacote)
    pngs = registrar_pngs(fundos, rel / "StaticResources/RegisteredResources", pacote["items"])
    ligadas, sem, avisos = [], [], []
    for pj in sorted((rel / "definition/pages").glob("*/page.json")):
        pg = json.loads(pj.read_text(encoding="utf-8-sig"))
        titulo = pg.get("displayName", "")
        if pg.get("type") == "Tooltip":
            png, unico = png_da_dica(pngs, pg.get("width", 0), pg.get("height", 0))
            real = tamanho_png(rel / "StaticResources/RegisteredResources" / unico[0]) if unico else None
            if real and real != (pg.get("width"), pg.get("height")):
                if list(pj.parent.glob("visuals/*/visual.json")):  # mudar a página cortaria o que já está nela
                    avisos.append("%s: a página tem %sx%s e o fundo %dx%d; reposicione os visuais ou exporte esse tamanho"
                                  % (titulo, pg.get("width"), pg.get("height"), *real))
                else:
                    pg["width"], pg["height"] = real
        else:
            png = achar(pngs, "- " + titulo) or achar(pngs, titulo)
        if not png:
            sem.append(titulo)
            continue
        pg.setdefault("objects", {})["background"] = fundo(*png)
        gravar(pj, pg)
        ligadas.append(titulo)
    gravar(rj, dados)
    print(json.dumps({"ok": bool(ligadas), "com_fundo": ligadas, "sem_fundo": sem, "avisos": avisos}))
    return 0 if ligadas else 1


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
    ap.add_argument("--nome")
    ap.add_argument("--aplicar-fundos", action="store_true", help="em projeto já criado: registra os PNGs de --fundos e liga nas páginas")
    ap.add_argument("--detalhe", help="Tabela[Coluna] do drillthrough (chave do Detalhe)")
    ap.add_argument("--paginas", default="", help="páginas de corpo, separadas por vírgula")
    ap.add_argument("--fundos", help="pasta com os PNGs do Background Builder")
    ap.add_argument("--tema", help="Tema.json do Builder")
    ap.add_argument("--parametro", help='Nome=valor do parâmetro de pasta (texto)')
    ap.add_argument("--dica", default="600x456", choices=["320x240", "400x304", "600x456"])
    a = ap.parse_args()

    if a.aplicar_fundos:
        if not a.fundos:
            ap.error("--aplicar-fundos precisa de --fundos")
        return aplicar_fundos(a.pasta, a.fundos)
    if not a.nome:
        ap.error("--nome é obrigatório para criar o projeto")

    if not re.fullmatch(r"[^\\/:*?\"<>|]+", a.nome):
        print(json.dumps({"ok": False, "erro": "nome com caracteres que o Windows não aceita"}))
        return 2
    raiz = Path(a.pasta)
    if (raiz / (a.nome + ".pbip")).exists():
        print(json.dumps({"ok": False, "erro": "já existe um projeto com esse nome nesta pasta; não sobrescrevo"}))
        return 2
    detalhe = None
    if a.detalhe:
        m = re.fullmatch(r"\s*'?([^\[\]']+)'?\[([^\]]+)\]\s*", a.detalhe)
        if not m:
            print(json.dumps({"ok": False, "erro": "--detalhe precisa ser Tabela[Coluna]"}))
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

    # ---- .gitignore: o Desktop só cria o dele se não houver um; o da pessoa nunca é trocado
    ignorar = raiz / ".gitignore"
    gitignore = "mantido" if ignorar.exists() else "criado"
    if gitignore == "criado":
        gravar(ignorar, GITIGNORE)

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
        pngs = registrar_pngs(a.fundos, recursos, itens)
    tema_nome = None
    if a.tema:
        tema_nome = sem_acento(Path(a.tema).name)
        recursos.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(a.tema, recursos / tema_nome)
        itens.append({"name": tema_nome, "path": tema_nome, "type": "CustomTheme"})

    def achar_png(*finais):
        return achar(pngs, *finais)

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
    png_dica, unico = png_da_dica(pngs, larg, alt)
    if unico:  # uma Dica só na coleção: o tamanho é o do PNG, não o de --dica
        larg, alt = tamanho_png(recursos / unico[0]) or (larg, alt)
    paginas.append(("p%02d_dica" % (n + (2 if detalhe else 1)), "Dica de Ferramenta", dict(
        png=png_dica, largura=larg, altura=alt,
        extra={"visibility": "HiddenInViewMode", "type": "Tooltip"})))
    for nome_p, titulo, kw in paginas:
        gravar(defr / "pages" / nome_p / "page.json", pagina(nome_p, titulo, **kw))
    gravar(defr / "pages" / "pages.json", {
        "$schema": SCHEMA + "item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p[0] for p in paginas],
        "activePageName": "p01_inicio", "landingPageName": "p01_inicio"})

    print(json.dumps({"ok": True, "pbip": str(raiz / (a.nome + ".pbip")),
                      "gitignore": gitignore, "paginas": [p[0] for p in paginas],
                      "sem_fundo": [p[0] for p in paginas if not p[2].get("png")]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
