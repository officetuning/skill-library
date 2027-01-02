#!/usr/bin/env python3
"""Audita o relatório PBIR contra as regras da skill (só biblioteca padrão).

Uso:
    python auditar_visuais.py "<Projeto>.Report/definition" [--tema "<pasta do Builder>/<H1> - Tema.json"]
        [--coluna-data "Data Referência,Data"] [--entidade-calendario Calend]
        [--campo-tempo "Tempo de Casa"]

Pressupõe um relatório montado com o Background Builder (página 1920×1080, cartão de
Grandes Números com 1500 px ou mais de largura, segmentações em Suspenso e data
relativa na barra lateral). Os três parâmetros adaptam a auditoria do eixo de tempo
ao modelo: nome(s) da coluna de data das segmentações, trecho do nome da tabela de
datas e campos de "tempo decorrido" (ex.: Tempo de Casa) que também contam como eixo.

Lê todos os `visual.json` e `page.json` e imprime, por regra, o que está fora do
padrão. Sai com código 1 se houver pendência "fixa" (as marcadas com [decidir] são
perguntas ao autor, não erros) e com 2 se o relatório não puder ser lido (sem `pages`,
ou pasta de visual sem `visual.json`). Regras cobertas:

  alt text ausente · unidade de exibição ≠ Nenhum · rosca sem `value` · segmentação
  (cabeçalho, fundo, borda, Pesquisar, barra de destaque, data relativa com DateSpan
  e fontes 12) · tabela e matriz (título, subtítulo, BoldHeader, growToFit, projeção sem
  `active:false`, cabeçalho
  de coluna e de linha na cor do tema) · cartão largo (altura 160 sem / 240 com
  etiquetas de referência, ícones, tamanho do ícone ≈ 53 px, preenchimento 10,
  espaço acima do divisor 4) · gráfico com eixo de tempo (Calendário ou Tempo de Casa)
  sem decisão de interação [decidir] · grade de 8 px (fora de Dicas) · gauge e pizza
  [decidir] · visual R/Python · tema registrado ≠ tema da Ficha (com --tema) ·
  `active:true` em só parte das colunas de uma tabela · coluna de texto longo sem
  largura [decidir] · cartão de última atualização com rótulo ou preenchimento ·
  relatório sem Detalhe nem Dica [decidir] · telas capturadas ou não · Versão e Data da
  Sobre sem recuo de 8 no topo · `report.json` sem `settings` · segmentação suspensa esmagada por
  título ou cabeçalho · menu com fundo ou borda · caixa de texto menor que o texto · tabela com botões de ação
  ligados · colunas sem folga [decidir] · imagem com `imageScaling` e sem `fit` ·
  formatação com seletor órfão (`selector.metadata` que não é nenhum campo do visual) ·
  tabela/matriz sem título e/ou subtítulo [decidir], com sugestão de subtítulo ·
  cartão com título sem recuo, fundo, borda ou vão · vão entre visuais diferente de 16 [decidir] · medida SVG com % ou # cru ou sem ImageUrl ·
  cores repetidas no tema [decidir] · tema base fora do Fluent 2 · Fluent 2 mais antigo que o do Desktop [decidir] · filtro de
  Detalhe salvo com item escolhido [decidir] · objeto além do padrão em Início/Sobre [decidir] ·
  gráfico com título ou subtítulo próprio [decidir] (exceto título por medida em Dica) ·
  segmentação ou cartão largo sem campo · cartão largo com subtítulo escrito · cartão largo sem título ·
  visuais vizinhos de tamanho diferente [decidir] · linhas abaixo do cartão largo na ordem errada ·
  dicionário da página Sobre fora do lugar calculado por posicionar_dicionario.py (cartão do
  fundo em uso), com colunas mais largas que a tabela ou com título próprio ·
  cartão de Dica sem um bloco por medida (`maxTiles` e colunas × linhas) ou fora da
  disposição em Grade (`orientation 0D`) ·
  Dica sem cartão com título por medida, ou com mais de um cartão · Dica estreita com
  eixo de tempo [decidir] · botão Voltar com tela de fundo ou fronteira visual ·
  botão de ação sem `visualLink` ligado e com tipo (o Voltar que não volta) ·
  cabeçalho de tabela com o nome técnico da coluna: sem `displayName` e com parênteses no nome,
  ou com outro nome em outra tabela [decidir] · cena SVG (imagem por medida de 400 px ou mais) com a
  borda do contêiner desligada, ou o fundo desligado [decidir] · medida `Última Atualização` sem o
  status (`UTCNOW`) · medida de farol em emoji, em tabela ou matriz, sem coluna centralizada ·
  farol `(Δi)` com os sinais da `Última Atualização` (✔️ ⚠️ ❗) [decidir] ·
  segmentação de data com `DateSpan` em data literal (o seletor mostra um ano e filtra outro), ou
  com intervalo fixo [decidir] · rodapé da Dica sem o texto e as ênfases do padrão ·
  JSON gravado com BOM (o Desktop recusa abrir) · medida `Última Atualização` sem os três estados
  e o dia da semana do Builder [decidir] · cartão de atualização sem as margens internas da
  medida zeradas [decidir] · cartão de atualização não centralizado (8 embaixo, alinhamento ao centro e ao meio) ·
  avisoLegal da Ficha com mais de 1200 caracteres, com `**` sem par, fora dos três parágrafos do padrão ou sem negrito
  na primeira frase do 2º · eixo de tempo que ignora a segmentação de data sem dica de ajuda no cabeçalho ·
  título automático com nome técnico (Cód., Latitude, Longitude) [decidir] · projeto com dados fictícios
  sem Aviso Legal próprio [decidir] · calendário sem as colunas do mapa do Builder, num modelo
  com a tabela `Atualização` do Builder [decidir] · país, estado ou município em tabela, matriz, Dica ou Detalhe
  sem a bandeira ao lado [decidir] · título ou subtítulo ligado a uma medida de número · dia da semana ou mês em
  texto, sem `sortByColumn`, em eixo, matriz ou segmentação (sai em ordem alfabética).

Texto alternativo aceita texto fixo ou medida (formatação condicional).
"""
import argparse
import collections
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from tmdl_parser import caminho_longo, visuais_ilegiveis, parse_model  # noqa: E402
from aplicar_tema_base import edicao, fluent_mais_novo  # noqa: E402
from marca_telas import conferidas  # noqa: E402
from posicionar_dicionario import (ANTIGO as DIC_ANTIGO, FEITO_COM as DIC_FEITO_COM, FOLGA as DIC_FOLGA, PADRAO as DIC_PADRAO,  # noqa: E402
                                   paginas_do_builder, retangulo, soma_que_passa)
from conferir_guardado import situacao as situacao_do_git  # noqa: E402
from registro_projeto import BLOCO as BLOCO_DO_REGISTRO  # noqa: E402


# Saída em UTF-8 mesmo em console cp1252 (Windows) ou com `python -I`.
for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def L(x):
    try:
        return x["expr"]["Literal"]["Value"]
    except Exception:
        return None


def obj(o, k):
    return (o.get(k) or [{}])[0].get("properties", {})


# gráficos com eixo de valores numérico (unidade de exibição)
CARTESIANOS = {
    "barChart", "columnChart", "clusteredBarChart", "clusteredColumnChart", "hundredPercentStackedBarChart",
    "hundredPercentStackedColumnChart", "lineChart", "areaChart", "stackedAreaChart", "hundredPercentStackedAreaChart",
    "lineClusteredColumnComboChart", "lineStackedColumnComboChart", "ribbonChart", "waterfallChart",
}


# emoji (símbolos e pictogramas) numa medida de farol ou status
EMOJI = re.compile("[\u2600-\u27bf\u2b50\u2b55\U0001f300-\U0001faff]")
# rodapé padrão da Dica com Detalhe irmão: (trecho, estilo exigido)
RODAPE_DICA = (("🔍", None), ("Para explorar o detalhe", "italic"), ("botão direito", "bold"),
               ("Drillthrough/Detalhamento", "bold"), ("sobre o dado de interesse", None),
               ("escolha a página de destino no menu", None))


# nomes que parecem certos e o Desktop não desenha: barras e colunas empilhadas são barChart e columnChart
TIPO_INVALIDO = {"stackedBarChart": "barChart", "stackedColumnChart": "columnChart"}


def calendario_so_por_ano(texto_tabela):
    """Tabela de calendário com coluna de ano e nenhuma mais fina: a fonte só tem um valor por ano."""
    nomes = [(a or b).replace("''", "'") for a, b in re.findall(r"(?m)^\s*column\s+(?:'((?:[^']|'')+)'|([^\s=]+))", texto_tabela)]
    fina = re.compile(r"data|date|fecha|m[eê]s|month|dia\b|day|semana|week|trimestre|quarter|semestre|bimestre", re.I)
    return (any(re.fullmatch(r"ano|year|año", n, re.I) for n in nomes) and not any(fina.search(n) for n in nomes)
            and not re.search(r"(?m)^\s*dataType:\s*dateTime\b", texto_tabela))


# país, estado ou município pelo nome do campo ("Estado do Pedido" e "Estado Civil" não são lugar)
LUGAR = re.compile(r"(?i)^(?:(?:nome|sigla) d[oae] )?(?:(?:pa[ií]s|uf|munic[ií]pio|cidade)(?: d[oae] .+)?"
                   r"|estado(?: d[oae] (?:cliente|loja|filial|fornecedor|vendedor|im[oó]vel))?|country|state|city|ciudad)$")
BANDEIRA = re.compile(r"(?i)bandeira|bandera|\bflag")


def lugares_sem_bandeira(pagina, visuais):
    """[(visual ou "página", campo)]: tabela ou matriz com o nome de um lugar, e Dica ou Detalhe de um lugar, sem bandeira."""
    saida, visiveis = [], [v for v in visuais if v.get("visual") and not v.get("isHidden")]
    for v in visiveis:
        cs = campos(v["visual"]) if v["visual"].get("visualType") in ("tableEx", "pivotTable") else []
        achou = next((c[3] for c in cs if c[1] in ("Column", "HierarchyLevel") and LUGAR.search(str(c[3]))), None)
        if achou and not any(BANDEIRA.search(str(c[3])) for c in cs):
            saida.append((v.get("name", "?"), achou))
    # a entidade da página: a chave do Detalhe ou, na Dica, a medida de seleção que é o título do cartão
    nomes = [str(_campo(p["fieldExpr"])[2]) for p in (pagina.get("pageBinding") or {}).get("parameters") or [] if p.get("fieldExpr")]
    if pagina.get("type") == "Tooltip":
        titulos = [((obj(v["visual"].get("visualContainerObjects", {}), "title").get("text") or {}).get("expr") or {}).get("Measure") or {} for v in visiveis]
        nomes += [re.sub(r"(?i) selecionad[oa]$", "", str(m["Property"])) for m in titulos if m.get("Property")]
    achou = next((n for n in nomes if LUGAR.search(n)), None)
    if achou and not any(BANDEIRA.search(json.dumps(v["visual"].get("objects", {}).get("image", []), ensure_ascii=False))
                         or any(BANDEIRA.search(str(c[3])) for c in campos(v["visual"])) for v in visiveis):
        saida.append(("página", achou))
    return saida


# visuais em que vale o título automático do Power BI
GRAFICOS = {
    "barChart", "columnChart", "clusteredBarChart", "clusteredColumnChart", "hundredPercentStackedBarChart",
    "hundredPercentStackedColumnChart", "lineChart", "areaChart", "stackedAreaChart", "hundredPercentStackedAreaChart",
    "lineClusteredColumnComboChart", "lineStackedColumnComboChart", "ribbonChart", "waterfallChart", "funnel",
    "scatterChart", "donutChart", "pieChart", "treemap", "map", "filledMap", "azureMap", "shapeMap",
}


def altura_texto(visual):
    """Linhas e altura estimadas da caixa de texto (dashboard-layout, altura-de-texto-e-rolagem)."""
    paragrafos = obj(visual.get("objects", {}), "general").get("paragraphs", [])
    margens = obj(visual.get("visualContainerObjects", {}), "padding")
    recuo = {k: float((L(margens.get(k, {})) or "8D").rstrip("DL")) for k in ("top", "bottom")}

    def medir(largura):
        linhas, total = 0, 0.0
        for p in paragrafos:
            trechos = p.get("textRuns", [])
            texto = "".join(r["value"] for r in trechos if isinstance(r.get("value"), str))
            tamanhos = [float(str(r.get("textStyle", {}).get("fontSize", "10pt")).rstrip("pt")) for r in trechos]
            px = max(tamanhos or [10.0]) * 4 / 3
            n = max(1, -(-int(len(texto) * px * 0.55) // max(1, int(largura - 24))))
            linhas += n
            total += n * px * 1.35
        return linhas, total + recuo["top"] + recuo["bottom"]

    return medir


def ler_json(caminho):
    return json.loads(caminho.read_text(encoding="utf-8-sig"))


def texto_ligado(valor):
    """Verdadeiro para texto fixo não vazio ou para expressão (medida, formatação condicional)."""
    if not valor:
        return False
    literal = L(valor)
    if literal is not None:
        return literal != "''"
    return bool(valor.get("expr"))


def medidas_do_modelo(definicao_relatorio):
    """{(tabela, medida): DAX} do modelo ao lado do relatório; vazio se não achar."""
    for pasta in definicao_relatorio.parent.parent.glob("*.SemanticModel"):
        try:
            modelo = parse_model(pasta / "definition")
        except (SystemExit, OSError):
            continue
        return {(t["nome"], m["nome"]): m.get("expressao") or "" for t in modelo["tabelas"] for m in t["medidas"]}
    return {}


MEDIDA_DE_SELECAO = re.compile(r"SELECTEDVALUE|LOOKUPVALUE|SELECTEDMEASURE|HASONEVALUE|VALUES\s*\(|SELECTCOLUMNS|ISFILTERED", re.I)
NOME_DE_PERIODO = re.compile(r"(?i)^(?:nome d[oa] )?(?:dia da semana|m[eê]s)(?: do calend[aá]rio)?(?: \(?abreviad[oa]\)?)?$"
                             r"|^(?:week ?day|day of (?:the )?week|month)(?: name)?$|^(?:d[ií]a de la semana|mes)$")


def numericas_e_sem_ordem(definicao_relatorio):
    """(medidas com formato de número, colunas de dia da semana ou mês em texto e sem ordem) do modelo ao lado do relatório."""
    for pasta in definicao_relatorio.parent.parent.glob("*.SemanticModel"):
        try:
            modelo = parse_model(pasta / "definition")
        except (SystemExit, OSError):
            continue
        numericas, sem_ordem = set(), set()
        for t in modelo["tabelas"]:
            for m in t["medidas"]:
                if re.search(r"[#0]", re.sub(r'"[^"]*"|\\.', "", m["props"].get("formatString", ""))) and not MEDIDA_DE_SELECAO.search(m.get("expressao") or ""):
                    numericas.add((t["nome"], m["nome"]))
            # a coluna que ordena outra (2026-01) já está na ordem certa
            ordenam = {c["props"]["sortByColumn"].strip("'") for c in t["colunas"] if c["props"].get("sortByColumn")}
            sem_ordem |= {(t["nome"], c["nome"]) for c in t["colunas"] if c["props"].get("dataType") == "string"
                          and NOME_DE_PERIODO.search(c["nome"]) and not c["props"].get("sortByColumn") and c["nome"] not in ordenam}
        return numericas, sem_ordem
    return set(), set()


def periodo_fora_de_ordem(vv, sem_ordem):
    """Coluna de dia da semana ou mês que este visual mostra em ordem alfabética; None se outro campo o ordena."""
    papeis = ("Category", "Axis", "Rows", "Columns", "Series") + (("Values",) if vv.get("visualType") == "slicer" else ())
    ordem = [_campo(s["field"])[1:] for s in (vv.get("query", {}).get("sortDefinition") or {}).get("sort", []) if s.get("field")]
    for papel, tipo, ent, prop in campos(vv):
        if papel in papeis and tipo == "Column" and (ent, prop) in sem_ordem and (not ordem or ordem[0] == (ent, prop) or papel == "Series"):
            return prop
    return None


def svg_do_modelo(definicao_relatorio):
    """Erros do checar_svg nas medidas do modelo ao lado do relatório; vazio se não achar."""
    from checar_svg import analisar_modelo  # aqui dentro: o checar_svg importa deste módulo
    for pasta in definicao_relatorio.parent.parent.glob("*.SemanticModel"):
        try:
            return [(c, onde) for nivel, c, onde in analisar_modelo(pasta / "definition")[1] if nivel == "erro"]
        except (SystemExit, OSError):
            continue
    return []


def estilos_de_cartao_do_tema(definicao):
    """Grupos que o tema personalizado define para o `cardVisual` (o Fluent 2 os zera só nele)."""
    try:
        nome = ler_json(definicao / "report.json")["themeCollection"]["customTheme"]["name"]
        tema = ler_json(definicao.parent / "StaticResources/RegisteredResources" / nome)
        return set(tema["visualStyles"]["cardVisual"]["*"])
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def por_medida(valor):
    return bool(valor) and "Measure" in (valor.get("expr") or {})


def _campo(fl):
    """(tipo, entidade, propriedade) de um campo de projeção.

    Cobre coluna, medida, nível de hierarquia (`HierarchyLevel`, que não tem `Property`
    nem `Expression.SourceRef` direto) e agregação (que embrulha outro campo).
    """
    k = next(iter(fl))
    f = fl[k]
    if k == "Aggregation":
        return _campo(f["Expression"])
    if k == "NativeVisualCalculation":  # cálculo visual: a expressão é texto DAX, sem tabela de origem
        return k, None, f.get("Name")
    if k == "HierarchyLevel":
        h = (f.get("Expression") or {}).get("Hierarchy") or {}
        return k, (h.get("Expression") or {}).get("SourceRef", {}).get("Entity"), f.get("Level")
    return k, (f.get("Expression") or {}).get("SourceRef", {}).get("Entity"), f.get("Property")


def no_nicho_da_data(pos):
    """O cartão está no espaço da última atualização do cabeçalho do Builder (160×32 em 1728, 48)."""
    return abs(pos.get("x", 0) - 1728) <= 24 and abs(pos.get("y", 0) - 48) <= 16 and pos.get("height", 99) <= 40


NOME_DE_DATA = re.compile(r"(?i)atualiza|refresh|carga|\bdata\b|momento")


def um_ano_ate_hoje(vv):
    """A segmentação abre no último 1 ano até hoje: período que quase sempre cruza dois anos do calendário."""
    s = json.dumps(vv.get("objects", {}).get("general", []))
    return all(x in s for x in ('"Between"', '"DateSpan"', '"DateAdd"', '"Now"')) and bool(
        re.search(r'"Amount": -1, "TimeUnit": 3\b', s))


def campos(vv):
    out = []
    for papel, r in vv.get("query", {}).get("queryState", {}).items():
        for p in r.get("projections", []):
            k, ent, prop = _campo(p["field"])
            out.append((papel, k, ent, prop))
    return out


def seletores_orfaos(vv):
    """Entradas de formatação cujo `selector.metadata` não é nenhum campo do visual.

    A propriedade vale para um campo que não está mais ali (sobra de um campo trocado ou
    removido, ou de um visual copiado de outro modelo): não faz nada e confunde a leitura.
    """
    refs = {p.get("queryRef") for r in vv.get("query", {}).get("queryState", {}).values() for p in r.get("projections", [])}
    out = []
    for secao in ("objects", "visualContainerObjects"):
        for nome, itens in (vv.get(secao) or {}).items():
            for e in itens if isinstance(itens, list) else []:
                m = (e.get("selector") or {}).get("metadata")
                if m and m not in refs:
                    out.append((nome, m))
    return out


def calculadas_sem_caminho_do_calendario(definicao_relatorio, entidade_calendario):
    """Nomes das tabelas calculadas do modelo ao lado do relatório sem relação ativa (direta ou em cadeia) com o calendário.

    Segmentação de data filtra o calendário, e o calendário só filtra o que tem caminho até ele: um visual que usa só
    essas tabelas ignora o período (powerbi-boas-praticas/references/tabela-calculada-e-periodo.md)."""
    from tmdl_parser import _tabela_da_coluna
    for pasta in definicao_relatorio.parent.parent.glob("*.SemanticModel"):
        try:
            modelo = parse_model(pasta / "definition")
        except (SystemExit, OSError):
            continue
        nomes = [t["nome"] for t in modelo["tabelas"]]
        vizinhos = collections.defaultdict(set)
        for r in modelo["relacionamentos"]:
            if r.get("isActive", "true") == "false" or "fromColumn" not in r or "toColumn" not in r:
                continue
            de, para = _tabela_da_coluna(r["fromColumn"]), _tabela_da_coluna(r["toColumn"])
            vizinhos[de].add(para)
            vizinhos[para].add(de)
        alcancadas = [n for n in nomes if entidade_calendario.lower() in n.lower()]
        if not alcancadas:
            return set()
        fila = list(alcancadas)
        while fila:
            for v in vizinhos[fila.pop()]:
                if v not in alcancadas:
                    alcancadas.append(v)
                    fila.append(v)
        return {t["nome"] for t in modelo["tabelas"] if t["calculada"] and t["nome"] not in alcancadas
                and entidade_calendario.lower() not in t["nome"].lower()}
    return set()


def sugerir_subtitulo(vv):
    """Subtítulo no padrão "medidas por dimensões", montado com os campos do próprio visual."""
    cs = campos(vv)
    medidas = [c[3] for c in cs if c[1] == "Measure" and c[3]]
    dims = [c[3] for c in cs if c[1] != "Measure" and c[3]]

    def lista(xs, n=3):
        xs = list(dict.fromkeys(xs))
        return ", ".join(xs[:n]) + (f" e mais {len(xs) - n}" if len(xs) > n else "")

    if medidas and dims:
        return f"{lista(medidas)} por {lista(dims)}"
    return lista(medidas or dims)


# teto da regra 7.8 (powerbi-boas-praticas/references/regras-bpa.md): eixo, legenda, valores e dicas
MAX_CAMPOS = 6
COLUNA_LONGA = re.compile(r"url|sinopse|descri|observa|coment", re.I)

def fundo_tem_carimbo(definicao):
    """True/False: os fundos em uso reservam o espaço da última atualização? None = não dá para saber."""
    # sem o slot do menu, o layout é de outro formato e nada se conclui
    usados = [p for p in paginas_do_builder(definicao) if p.get("type") in ("inicio", "body", "sobre")]
    tipos = [{s.get("kind") for s in p.get("slots", []) if isinstance(s, dict)} for p in usados]
    if not tipos or not all("pageNavigator" in t for t in tipos):
        return None
    com = {"lastRefreshCard" in t for t in tipos}
    return com.pop() if len(com) == 1 else None


def situacao_das_telas(definicao):
    """Compara o conteúdo atual de `pages` com o da última captura completa (marca_telas.py)."""
    if conferidas(definicao):
        return "Telas capturadas depois da última mudança (abra cada PNG antes de dizer que está pronto)."
    return ("Telas NÃO conferidas: esta auditoria lê arquivos, não vê a página. Rode capturar_relatorio.ps1; "
            "sem captura, diga ao usuário que o relatório não foi visto.")


def entradas_de_detalhe_e_dica(definicao, paginas):
    """(Detalhes sem entrada, Dicas sem uso, tabelas com Dica escolhida e desligada): o que o leitor não alcança.

    Detalhe: o botão direito só o oferece num visual que traga o campo da página. Dica: em gráfico basta a página de
    destino (`section`); tabela e matriz nascem com a Dica desligada e só a mostram com `show: true` gravado.
    Na dúvida não acusa: visual oculto conta (um favorito pode mostrá-lo) e nível de hierarquia e parâmetro de campo
    são resolvidos pelo modelo.
    """
    niveis, parametros = {}, collections.defaultdict(set)
    base = next((m / "definition" for m in definicao.parent.parent.glob("*.SemanticModel")), None)
    for tf in (sorted((base / "tables").glob("*.tmdl")) if base else ()):
        texto = tf.read_text(encoding="utf-8-sig")
        achou = re.search(r"(?m)^table\s+(?:'((?:[^']|'')+)'|(\S+))", texto)
        if not achou:
            continue
        tabela = (achou[1] or achou[2]).replace("''", "'")
        for n1, n2, c1, c2 in re.findall(r"(?m)^\s*level\s+(?:'((?:[^']|'')+)'|(\S+))\s*\n(?:\s*(?!level\b)\S.*\n)*?\s*column:\s*(?:'((?:[^']|'')+)'|(\S+))", texto):
            niveis.setdefault((tabela, (n1 or n2).replace("''", "'")), set()).add((tabela, (c1 or c2).replace("''", "'")))
        for t1, t2, c in re.findall(r"(?i)NAMEOF\s*\(\s*(?:'((?:[^']|'')+)'|([^\W\d]\w*))\[([^\]]+)\]", texto):
            parametros[tabela].add(((t1 or t2).replace("''", "'"), c))

    def do_detalhe(pj):
        ligacao = pj.get("pageBinding") or {}
        filtros = [f for f in (pj.get("filterConfig") or {}).get("filters", []) if f.get("howCreated") == "Drillthrough"]
        if ligacao.get("type") != "Drillthrough" and not filtros:
            return None
        if ligacao.get("referenceScope") == "CrossReport":  # a entrada fica em outro relatório
            return set()
        exprs = [p.get("fieldExpr") for p in ligacao.get("parameters") or []] or [f.get("field") for f in filtros]
        return {_campo(e)[1:] for e in exprs if e}

    detalhes = {pid: chaves for pid, pj in paginas.items() if (chaves := do_detalhe(pj)) is not None}
    dicas = {pid for pid, pj in paginas.items() if pj.get("type") == "Tooltip"}
    principais = {pid for pid, pj in paginas.items()
                  if pid not in detalhes and pid not in dicas and pj.get("visibility") != "HiddenInViewMode"}
    alcance, usadas, desligadas, ha_dados = collections.defaultdict(set), set(), [], False
    for pid in paginas:
        for vf in sorted((definicao / "pages" / pid).glob("visuals/*/visual.json")):
            j = ler_json(vf)
            vv = j.get("visual") or {}
            tipo = vv.get("visualType", "")
            if tipo not in ("slicer", "listSlicer", "textSlicer", "advancedSlicerVisual"):
                for _, _, ent, prop in campos(vv):
                    alcance[pid] |= {(ent, prop)} | niveis.get((ent, prop), set())
                    ha_dados |= pid in principais
                for ent in re.findall(r'"Entity": "((?:[^"\\]|\\.)*)"', json.dumps(vv.get("query", {}), ensure_ascii=False)):
                    alcance[pid] |= parametros.get(ent, set())
            for grupo in ("visualTooltip", "visualHeaderTooltip"):
                for item in vv.get("visualContainerObjects", {}).get(grupo) or []:
                    p = item.get("properties", {})
                    destino, ligada = (L(p.get("section", {})) or "").strip("'"), L(p.get("show", {}))
                    if destino not in dicas or pid in dicas or ligada == "false":
                        continue
                    if grupo == "visualTooltip" and tipo in ("tableEx", "pivotTable") and ligada != "true":
                        desligadas.append(f"{paginas[pid].get('displayName', pid)} / {tipo} / {j['name'][:6]} -> {paginas[destino].get('displayName', destino)}")
                    else:
                        usadas.add(destino)
    if not ha_dados:  # sem página principal com dados não há de onde chegar: nada a dizer
        return [], [], desligadas
    nome = lambda pid: paginas[pid].get("displayName", pid)
    sem_entrada = []
    for pid, chaves in detalhes.items():
        if not chaves or any(chaves & alcance[x] for x in principais):
            continue
        outros = sorted(nome(x) for x in detalhes if x != pid and chaves & alcance[x])
        sem_entrada.append(f"{nome(pid)}: " + ", ".join(sorted(f"{e}[{c}]" for e, c in chaves))
                           + (f" (só em {', '.join(outros)})" if outros else ""))
    # Dica com campo próprio (pageBinding Tooltip com parâmetros) aparece sozinha nos visuais em modo automático
    sem_uso = [nome(pid) for pid in dicas if pid not in usadas and not (paginas[pid].get("pageBinding") or {}).get("parameters")]
    return sem_entrada, sorted(sem_uso), desligadas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("definicao")
    ap.add_argument("--tema")
    ap.add_argument("--coluna-data", default="Data Referência,Data", help="coluna(s) de data das segmentações, separadas por vírgula")
    ap.add_argument("--entidade-calendario", default="Calend", help="trecho do nome da tabela de datas")
    ap.add_argument("--novo", action="store_true", help="relatório novo: o que é padrão vira pendência, não pergunta")
    ap.add_argument("--campo-tempo", default="Tempo de Casa", help="campos de tempo decorrido, separados por vírgula")
    a = ap.parse_args()
    R = caminho_longo(a.definicao)
    pages = R / "pages"
    if not pages.is_dir():
        print(f"Pasta 'pages' não encontrada em {a.definicao}. Aponte para <Projeto>.Report/definition.", file=sys.stderr)
        sys.exit(2)
    if ilegiveis := visuais_ilegiveis(pages):
        print(f"Pasta de visual sem visual.json em {a.definicao}: {', '.join(ilegiveis)}", file=sys.stderr)
        sys.exit(2)
    col_data = {x.strip() for x in a.coluna_data.split(",")}
    campos_tempo = {x.strip() for x in a.campo_tempo.split(",")}
    paginas = {}
    for pf in sorted(pages.glob("*/page.json")):
        paginas[pf.parent.name] = ler_json(pf)
    achados = collections.defaultdict(list)
    decidir = collections.defaultdict(list)
    # favoritos que existem: botão com ação de favorito precisa apontar para um deles (o RESET de um exemplo apontava para um apagado)
    favoritos = set()
    for bf in (R / "bookmarks").glob("*.bookmark.json"):
        try:
            favoritos.add(ler_json(bf).get("name"))
        except Exception:
            pass
    medidas = medidas_do_modelo(R)
    sem_caminho = calculadas_sem_caminho_do_calendario(R, a.entidade_calendario)
    numericas, sem_ordem = numericas_e_sem_ordem(R)
    do_tema = estilos_de_cartao_do_tema(R)
    # nome de cabeçalho que outras tabelas ou matrizes dão a cada coluna do modelo
    nomes_nas_tabelas = collections.defaultdict(set)
    for pid in paginas:
        for vf in (pages / pid).glob("visuals/*/visual.json"):
            vv0 = ler_json(vf).get("visual") or {}
            if vv0.get("visualType") in ("tableEx", "pivotTable"):
                for r0 in vv0.get("query", {}).get("queryState", {}).values():
                    for pr0 in r0.get("projections", []):
                        k0, ent0, prop0 = _campo(pr0["field"])
                        if k0 == "Column" and pr0.get("displayName"):
                            nomes_nas_tabelas[(ent0, prop0)].add(pr0["displayName"])

    for pid, pj in paginas.items():
        pn = pj.get("displayName", pid)
        dica = pj.get("type") == "Tooltip"
        vs = [ler_json(vf) for vf in sorted((pages / pid).glob("visuals/*/visual.json"))]
        for onde_, campo_ in lugares_sem_bandeira(pj, vs) if pn != "Sobre" else ():
            decidir["[decidir] país, estado ou município sem a bandeira ao lado (powerbi-visuais, bandeiras.md; lugar sem bandeira livre fica em branco)"].append(
                f"{pn}: {campo_}" + ("" if onde_ == "página" else f" ({onde_})"))
        for j in vs:
            vv_ = j.get("visual") or {}
            for grupo_ in ("title", "subTitle"):
                texto_ = obj(vv_.get("visualContainerObjects", {}), grupo_).get("text")
                if not dica and por_medida(texto_) and _campo(texto_["expr"])[1:] in numericas:
                    achados["título ligado a uma medida de número (o leitor vê um número solto no lugar do nome)"].append(
                        f"{pn}: {_campo(texto_['expr'])[2]} ({j.get('name', '?')})")
            solta = periodo_fora_de_ordem(vv_, sem_ordem)
            if solta:
                achados["dia da semana ou mês em ordem alfabética (texto sem sortByColumn no modelo)"].append(f"{pn}: {solta} ({j.get('name', '?')})")
        slic_data = [j["name"] for j in vs if j.get("visual", {}).get("visualType") == "slicer"
                     and any(c[3] in col_data for c in campos(j["visual"]))]
        nofilter = {(i["source"], i["target"]) for i in pj.get("visualInteractions", []) if i.get("type") == "NoFilter"}
        cruza_anos = [j["name"] for j in vs if j["name"] in slic_data and um_ano_ate_hoje(j["visual"])]
        segs_todas = {j["name"] for j in vs if j.get("visual", {}).get("visualType") == "slicer"}
        # a Sobre tem uma tabela só, a do dicionário: com outro nome de tabela, ela continua sendo conferida
        tabelas_sobre = [j for j in vs if pn == "Sobre" and j.get("visual", {}).get("visualType") == "tableEx"]
        dicionarios = [j["name"] for j in tabelas_sobre if any(f[2] == "Dicionário" for f in campos(j["visual"]))]
        if not dicionarios and len(tabelas_sobre) == 1:
            dicionarios = [tabelas_sobre[0]["name"]]
            achados["tabela do dicionário fora do nome padrão `Dicionário` (o conferir_dicionario.py não a confere)"].append(
                f"{pn} / tableEx / {dicionarios[0][:6]}")
        for j in vs:
            vv = j.get("visual")
            if not vv:
                continue
            t = vv["visualType"]
            pos = j["position"]
            tag = f"{pn} / {t} / {j['name'][:6]}"
            o = vv.get("objects", {})
            c = vv.get("visualContainerObjects", {})
            s = json.dumps(j, ensure_ascii=False)
            # chave de raiz gravada dentro de `visual`: o Desktop abre com erro ("propriedade adicional")
            raiz_dentro = [k for k in ("howCreated", "name", "position", "filterConfig", "parentGroupName") if k in vv]
            if raiz_dentro:
                achados["chave de raiz do visual.json dentro de `visual` (o Desktop recusa; howCreated, name, position, filterConfig e parentGroupName ficam na raiz)"].append(f"{tag} {', '.join(raiz_dentro)}")
            if t in TIPO_INVALIDO:
                achados["tipo de visual que não existe (o Desktop não desenha): empilhado é barChart ou columnChart"].append(f"{tag}: use {TIPO_INVALIDO[t]}")
            # matriz com níveis e cabeçalho desligado: setas e garfo não aparecem, e o passeio deixa de ensiná-los
            papeis_ = (vv.get("query") or {}).get("queryState") or {}
            if (t == "pivotTable" and not dica and L(obj(c, "visualHeader").get("show", {})) == "false"
                    and any(len((papeis_.get(k) or {}).get("projections") or []) > 1 for k in ("Rows", "Columns"))):
                achados["matriz com níveis e cabeçalho desligado (visualHeader show false esconde as setas e o garfo de abrir níveis)"].append(tag)
            # cartão de uma medida sobre balão de arte (largura < 400) segue a arte, não a grade
            sobre_arte = t == "cardVisual" and pos["width"] < 400
            if not dica and not sobre_arte:
                for k in ("x", "y", "width", "height"):
                    if round(pos[k], 1) % 8:
                        achados["fora da grade de 8 px"].append(f"{tag} {k}={round(pos[k], 1)}")
                        break
            if t not in ("textbox", "shape") and not texto_ligado(obj(c, "general").get("altText")):
                achados["sem texto alternativo"].append(tag)
            # interação editada (NoFilter) pede dica de ajuda no cabeçalho: de segmentação é pendência, de outro visual é pergunta
            tem_ajuda = (L(obj(c, "visualHeader").get("showTooltipButton", {})) == "true"
                         and texto_ligado(obj(c, "visualHeaderTooltip").get("text")))
            if not tem_ajuda and t not in ("slicer", "textbox", "image", "pageNavigator", "actionButton") and not dica:
                de_seg = [s_ for (s_, d_) in nofilter if d_ == j["name"] and s_ in segs_todas]
                de_vis = [s_ for (s_, d_) in nofilter if d_ == j["name"] and s_ not in segs_todas]
                if de_seg:
                    achados["visual que ignora uma segmentação (interação editada) sem dica de ajuda no cabeçalho (visualHeader showTooltipButton e visualHeaderTooltip text: diga ao leitor que o visual não muda com o filtro; cartoes-e-titulos.md)"].append(tag)
                elif de_vis:
                    decidir["[decidir] visual que ignora outro visual (interação editada) sem dica de ajuda no cabeçalho: avise o leitor (cartoes-e-titulos.md)"].append(tag)
            # gráfico fica com o título automático
            if t in GRAFICOS:
                for grupo in ("title", "subTitle"):
                    txt = obj(c, grupo).get("text")
                    if texto_ligado(txt) and L(obj(c, grupo).get("show", {})) != "false" and not (dica and por_medida(txt)):
                        decidir["[decidir] gráfico com título ou subtítulo próprio (o padrão é o automático; manter só se o autor pediu)"].append(f"{tag} {grupo}")
            if t in GRAFICOS and not dica and not texto_ligado(obj(c, "title").get("text")):
                tecnicos = [p_.get("displayName") for r_ in vv.get("query", {}).get("queryState", {}).values() for p_ in r_.get("projections", [])
                            if re.match(r"(?i)^(cód\.|cod\.|(latitude|longitude)\b)", p_.get("displayName") or "")]
                if tecnicos:
                    decidir["[decidir] título automático com nome técnico (Cód., Latitude, Longitude): renomeie o campo no visual para o nome de negócio (\"Código\") ou, no mapa, escreva título e subtítulo à mão (cartoes-e-titulos.md)"].append(f"{tag} {', '.join(tecnicos)}")
            if dica and t in GRAFICOS and pos["width"] <= 320:
                eixo_dica = [f for f in campos(vv) if f[0] in ("Category", "Axis") and f[2] and a.entidade_calendario in f[2]]
                if eixo_dica:
                    decidir["[decidir] Dica estreita com eixo de tempo (conferir se rola de lado)"].append(f"{tag} largura {int(pos['width'])}")
            # botão Voltar é desenhado no fundo: o visual fica transparente
            if t == "actionButton" and L(obj(c, "visualLink").get("type", {})) == "'Back'":
                for grupo, nome_grupo in (("background", "tela de fundo"), ("border", "fronteira visual")):
                    if L(obj(c, grupo).get("show", {})) != "false":
                        achados["botão Voltar com tela de fundo ou fronteira visual"].append(f"{tag} {nome_grupo}")
            # botão de ação sem ação: o Voltar da página de Detalhe chegou a ficar sem `visualLink`
            if t == "actionButton":
                vl = obj(c, "visualLink")
                if not vl.get("type") or L(vl.get("show", {})) == "false":
                    achados["botão de ação sem ação (visualLink ligado e com tipo)"].append(tag)
                if L(vl.get("type", {})) == "'Bookmark'" and L(vl.get("show", {})) != "false":
                    alvo = (L(vl.get("bookmark", {})) or "").strip("'")
                    if not alvo or alvo not in favoritos:
                        achados["botão de ação aponta para favorito que não existe (apagado ou nome errado)"].append(f"{tag} {alvo[:24]}")
            for m in re.finditer(r'"(labelDisplayUnits|valueDisplayUnits|dataLabelDisplayUnits)": \{\s*"expr": \{\s*"Literal": \{\s*"Value": "([^"]+)"', s):
                if m.group(2) != "1D":
                    achados["unidade de exibição ≠ Nenhum"].append(f"{tag} {m.group(2)}")
            if t == "donutChart" and (not o.get("value") or L(obj(o, "value").get("labelDisplayUnits", {})) != "1D"):
                achados["rosca: valor central sem unidade Nenhum"].append(tag)
            # unidade AUSENTE = automática ("mil", "Mi"): a regra é 1D (Nenhum) escrita, não o padrão do Power BI
            if t == "kpi" and L(obj(o, "indicator").get("indicatorDisplayUnits", {})) is None:
                achados["unidade de exibição automática (ausente; deveria ser Nenhum)"].append(f"{tag} indicador")
            if t in CARTESIANOS and any(f[0] in ("Y", "Y2", "Values") for f in campos(vv)):
                eixo, rotulos = obj(o, "valueAxis"), obj(o, "labels")
                if L(eixo.get("show", {})) != "false" and L(eixo.get("labelDisplayUnits", {})) is None:
                    achados["unidade de exibição automática (ausente; deveria ser Nenhum)"].append(f"{tag} eixo de valores")
                if L(rotulos.get("show", {})) == "true" and L(rotulos.get("labelDisplayUnits", {})) is None:
                    achados["unidade de exibição automática (ausente; deveria ser Nenhum)"].append(f"{tag} rótulos de dados")
            if t in ("scriptVisual", "pythonVisual"):
                achados["visual R/Python (descontinuado)"].append(tag)
            if t in ("donutChart", "pieChart") and (
                    L(obj(o, "legend").get("show", {})) != "false" or L(obj(o, "labels").get("labelStyle", {})) != "'Category, percent of total'"):
                achados["pizza ou rosca fora do padrão (rótulo com categoria e percentual, legenda desligada)"].append(tag)
            if t in ("gauge", "pieChart"):
                decidir["[decidir] gauge ou pizza (repete um cartão? mais de 4 fatias?)"].append(tag)
            n_campos = len(campos(vv))
            if n_campos > MAX_CAMPOS:
                decidir[f"[decidir] visual com mais de {MAX_CAMPOS} campos (regra 7.8; os moldes da casa chegam a 7)"].append(
                    f"{tag} {n_campos} campos")
            for nome, m in seletores_orfaos(vv):
                achados["formatação com seletor órfão (campo que não está no visual)"].append(f"{tag} {nome} → {m}")
            # segmentações
            if t == "slicer" and not campos(vv):
                achados["segmentação sem campo"].append(tag)
            elif t == "slicer":
                prop = campos(vv)[0][3]
                modo = L(obj(o, "data").get("mode", {}))
                if L(obj(o, "header").get("show", {})) != "false":
                    achados["segmentação com cabeçalho"].append(tag)
                if L(obj(c, "background").get("show", {})) != "false":
                    achados["segmentação com fundo"].append(tag)
                if L(obj(c, "border").get("show", {})) != "false":
                    achados["segmentação com borda"].append(tag)
                if modo == "'Dropdown'":
                    if L(obj(o, "general").get("selfFilterEnabled", {})) != "true":
                        achados["segmentação de texto sem Pesquisar"].append(f"{tag} {prop}")
                    if L(obj(o, "dropdown").get("accentBarShow", {})) != "false":
                        achados["segmentação de texto com barra de destaque"].append(f"{tag} {prop}")
                elif modo == "'RelativeDatePicker'":
                    if "DateSpan" not in s:
                        if '"And"' in s and s.count('"Comparison"') >= 2 and "datetime" in s:
                            decidir["[decidir] segmentação de data com período fixo (intervalo `>=` e `<`): é o que o autor pediu?"].append(tag)
                        else:
                            achados["segmentação de data relativa sem o filtro (DateSpan)"].append(tag)
                    elif re.search(r'"DateSpan":\s*\{\s*"Expression":\s*\{\s*"Literal"', s):
                        achados["segmentação de data com DateSpan em data literal (o seletor mostra o período relativo e filtra outro: use o intervalo fixo)"].append(tag)
                    if L(obj(o, "relativeText").get("fontSize", {})) != "12D" or L(obj(o, "dateRangeText").get("fontSize", {})) != "12D":
                        achados["segmentação de data sem fontes 12 (Intervalo e Resumo)"].append(tag)
                else:
                    achados[f"segmentação em modo {modo}"].append(f"{tag} {prop}")
            eh_dicionario = j["name"] in dicionarios
            if eh_dicionario:
                atual = tuple(round(pos[k]) for k in ("x", "y", "width", "height"))
                certo = retangulo(R)
                if atual != certo and (certo or atual not in (DIC_PADRAO, DIC_FEITO_COM, DIC_ANTIGO)):
                    achados["dicionário fora do nicho (rode posicionar_dicionario.py --aplicar: ele calcula o lugar pelo fundo)"].append(
                        f"{tag} {atual}; certo: {certo or DIC_PADRAO}")
                elif not certo and atual == DIC_ANTIGO:
                    decidir["[decidir] dicionário na posição do fundo antigo (topo 656): confira na captura se não sobra vão sob o título do cartão"].append(tag)
                if soma := soma_que_passa(vv, atual[2]):
                    achados["colunas do dicionário mais largas que a tabela (abre rolagem lateral)"].append(f"{tag} somam {soma}, cabem {atual[2] - DIC_FOLGA}")
                titulo_proprio = obj(c, "title")
                if texto_ligado(titulo_proprio.get("text")) and L(titulo_proprio.get("show", {})) != "false":
                    achados["dicionário com título próprio (o nicho já nomeia)"].append(tag)
                if any(L(obj(c, k).get("show", {})) != "false" for k in ("actionButtonSection", "visualHeader")):
                    achados["dicionário com botões de ação ligados (actionButtonSection e visualHeader com show false)"].append(tag)
                margens_dic = obj(c, "padding")
                if (any(L(obj(c, k).get("show", {})) != "false" for k in ("background", "border"))
                        or any(L(margens_dic.get(k, {})) != "8D" for k in ("top", "bottom", "left", "right"))):
                    achados["dicionário com fundo ou borda do contêiner ou sem preenchimento 8 nos quatro lados"].append(tag)
            # cartão da Dica: um bloco por medida, em linha ou em coluna
            if dica and t == "cardVisual":
                n_blocos = len(vv.get("query", {}).get("queryState", {}).get("Data", {}).get("projections", []))
                if n_blocos > 1:
                    blocos = {}
                    for e in o.get("layout", []):
                        blocos.update({k: L(v) for k, v in e.get("properties", {}).items()})
                    try:
                        maximo, colunas, linhas = (int(blocos[k].rstrip("L")) for k in ("maxTiles", "columnCount", "rowCount"))
                    except (KeyError, AttributeError, ValueError):
                        maximo = colunas = linhas = 0
                    if maximo != n_blocos or colunas * linhas != n_blocos:
                        achados["cartão de Dica sem um bloco por medida (maxTiles e colunas × linhas)"].append(
                            f"{tag} {n_blocos} medidas")
                    if blocos.get("orientation") != "0D":
                        achados["cartão de Dica fora da disposição em Grade (orientation 0D)"].append(tag)
            # tabelas e matrizes
            if t in ("tableEx", "pivotTable"):
                tem_titulo = L(obj(c, "title").get("show", {})) == "true" and L(obj(c, "title").get("text", {})) not in (None, "''")
                tem_sub = L(obj(c, "subTitle").get("show", {})) != "false" and L(obj(c, "subTitle").get("text", {})) not in (None, "''")
                if not (tem_titulo and tem_sub) and not eh_dicionario:
                    falta = "título e subtítulo" if not tem_titulo and not tem_sub else "título" if not tem_titulo else "subtítulo"
                    sug = sugerir_subtitulo(vv) if not tem_sub else ""
                    decidir["[decidir] tabela/matriz sem título e/ou subtítulo (ok se o nicho já nomeia; padrão: título = o que é, subtítulo = \"medidas por dimensões\")"].append(
                        f"{tag} falta {falta}" + (f" · sugestão de subtítulo: «{sug}»" if sug else ""))
                sp = L(obj(c, "stylePreset").get("name", {})) if c.get("stylePreset") else None
                if sp != "'BoldHeader'":
                    achados["estilo da tabela ≠ BoldHeader"].append(f"{tag} {sp}")
                ch = obj(o, "columnHeaders")
                if L(ch.get("columnAdjustment", {})) != "'growToFit'":
                    achados["tabela sem growToFit"].append(tag)
                if "backColor" not in ch:
                    achados["cabeçalho de coluna sem cor do tema"].append(tag)
                projecoes = vv.get("query", {}).get("queryState", {}).get("Values", {}).get("projections", [])
                if any(pr.get("active") is False for pr in projecoes):
                    achados["projeção com active:false (Desktop mostra só a 1ª coluna)"].append(tag)
                # sem displayName o cabeçalho mostra o nome técnico da coluna (ex.: "Categoria (Clássica)")
                for pr in projecoes:
                    k_, ent_, prop_ = _campo(pr["field"])
                    if k_ != "Column" or pr.get("displayName"):
                        continue
                    outros = nomes_nas_tabelas.get((ent_, prop_), set()) - {prop_}  # igual ao nome da coluna não diverge
                    if outros:
                        decidir["[decidir] cabeçalho de tabela com o nome técnico da coluna, enquanto outra tabela a chama de outro nome (acrescente displayName)"].append(
                            f"{tag} {prop_} (em outra tabela: {', '.join(sorted(outros))})")
                    elif "(" in str(prop_):
                        decidir["[decidir] cabeçalho de tabela com o nome técnico da coluna entre parênteses (acrescente displayName)"].append(
                            f"{tag} {prop_}")
                marcadas = sum(pr.get("active") is True for pr in projecoes)
                if t == "tableEx" and 0 < marcadas < len(projecoes):
                    achados["tabela com active:true em só parte das colunas (Desktop esconde as outras)"].append(
                        f"{tag} {marcadas} de {len(projecoes)}")
                if t == "tableEx" and not eh_dicionario:
                    com_largura = {e.get("selector", {}).get("metadata") for e in o.get("columnWidth", [])}
                    longas = [str(_campo(pr["field"])[2]) for pr in projecoes
                              if _campo(pr["field"])[0] == "Column" and pr.get("queryRef") not in com_largura
                              and COLUNA_LONGA.search(str(_campo(pr["field"])[2]))]
                    if longas:
                        decidir["[decidir] coluna de texto longo sem largura definida (empurra as outras para fora da tela)"].append(
                            f"{tag} {', '.join(longas)}")
                # botões de ação (Filtrar, ordenar, foco): ligados nas tabelas e matrizes de análise (Desktop dez/2026);
                # só o dicionário, que é leitura fixa, os desliga (regra do dicionário mais abaixo)
                larguras = {e.get("selector", {}).get("metadata"): L(e["properties"].get("value", {})) for e in o.get("columnWidth", [])}
                nomes = [pr.get("queryRef") for pr in projecoes]
                if (t == "tableEx" and not eh_dicionario and L(ch.get("autoSizeColumnWidth", {})) == "false"
                        and nomes and all(larguras.get(n) for n in nomes)):
                    soma = sum(float(larguras[n].rstrip("DL")) for n in nomes)
                    if soma > pos["width"] - 60:
                        decidir["[decidir] soma das larguras das colunas sem folga (rola de lado e corta a última)"].append(
                            f"{tag} colunas {int(soma)} em {int(pos['width'])}")
                if t == "pivotTable" and "backColor" not in obj(o, "rowHeaders"):
                    achados["cabeçalho de linha da matriz sem cor do tema"].append(tag)
            # cartão da última atualização: sem rótulo e sem preenchimento, senão a data é cortada;
            # só embaixo cabe preenchimento: 8 centraliza o texto na vertical (medido no Desktop: 0 deixa ~3 px abaixo, 4 deixa 2 px)
            data_ = next((f[3] for f in campos(vv) if f[1] == "Measure" and (
                f[3] == "Última Atualização" or no_nicho_da_data(pos) and NOME_DE_DATA.search(str(f[3])))), None) if t == "cardVisual" else None
            if data_:
                tamanhos = {L(e["properties"]["fontSize"]) for e in o.get("value", []) if "fontSize" in e.get("properties", {})}
                if tamanhos and tamanhos != {"12D"}:
                    achados["cartão de atualização com letra fora do tamanho 12 (fica diferente das outras páginas e relatórios)"].append(
                        f"{tag} {', '.join(sorted(str(x) for x in tamanhos))}")
                sem_rotulo = any(e.get("selector", {}).get("id") == "default" and L(e["properties"].get("show", {})) == "false"
                                 for e in o.get("label", []))
                margens = obj(c, "padding")
                if (not sem_rotulo or any(L(margens.get(k, {})) != "0D" for k in ("top", "left", "right"))
                        or L(margens.get("bottom", {})) != "8D"
                        or not any((e.get("selector") or {}).get("id") == "default"
                                   and L(e["properties"].get("horizontalAlignment", {})) == "'center'" for e in o.get("value", []))
                        or L(obj(o, "layout").get("alignment", {})) != "'middle'"):
                    achados["cartão de atualização fora do modelo (rótulo desligado; preenchimento 0 e 8 embaixo; valor centralizado na horizontal e na vertical)"].append(tag)
                # a margem interna da própria medida também conta: com a padrão, o fim da data vira "…" em 160×32
            if data_:  # vale também para medida com outro nome: a data é cortada do mesmo jeito
                zerada_ = any(str((e.get("selector") or {}).get("metadata", "")).endswith(data_)
                              and all(L(e["properties"].get(k, {})) == "0L" for k in ("topMargin", "leftMargin", "rightMargin", "bottomMargin"))
                              and L(e["properties"].get("paddingIndividual", {})) == "true" for e in o.get("padding", []))
                if not zerada_:
                    decidir["[decidir] cartão de atualização sem as margens internas da medida em 0 (o fim da data pode virar …; confira na captura)"].append(tag)
            # a medida Última Atualização precisa do status (✔️ ⚠️ ❗), que compara com UTCNOW
            if t == "cardVisual" and any(f[1] == "Measure" and f[3] == "Última Atualização" for f in campos(vv)):
                expr_ = next((e for (_t, nm), e in medidas.items() if nm == "Última Atualização"), None)
                if expr_ is not None and "UTCNOW" not in expr_.upper():
                    achados["medida Última Atualização sem o status (falta a comparação com UTCNOW; veja dashboard-layout, background-builder.md)"].append(tag)
                elif expr_ is not None:  # ter UTCNOW não prova os três estados: hoje, ontem e mais antigo, com o dia da semana
                    falta_ = [n_ for n_, ok_ in (
                        ("os três símbolos ✔️ ⚠️ ❗", all(s_ in expr_ for s_ in ("✔", "⚠", "❗"))),
                        ("a faixa de ontem (data - 1)", bool(re.search(r"-\s*1\b", expr_))),
                        ("o dia da semana (ddd)", bool(re.search(r"(?i)ddd|weekday|\[Formato de Data\]", expr_)))) if not ok_]
                    if falta_:
                        decidir["[decidir] medida Última Atualização diferente da do Builder (falta " + ", ".join(falta_)
                                + "; hoje ✔️, ontem ⚠️, mais antigo ❗; veja dashboard-layout, background-builder.md)"].append(tag)
            # cena SVG (imagem ligada a uma medida, grande): a moldura é do contêiner
            if t == "image" and por_medida(obj(o, "image").get("sourceField", {})) and pos["width"] >= 400 and pos["height"] >= 200:
                if L(obj(c, "border").get("show", {})) == "false":
                    achados["cena SVG sem a fronteira do contêiner (ligue a borda; o SVG fica transparente e a moldura é do contêiner)"].append(tag)
                if L(obj(c, "background").get("show", {})) == "false":
                    decidir["[decidir] cena SVG com o fundo do contêiner desligado (só vale em cena escura, de propósito)"].append(tag)
            # medida de farol em emoji numa tabela ou matriz: coluna centralizada, inclusive no total
            if t in ("tableEx", "pivotTable"):
                for r_ in vv.get("query", {}).get("queryState", {}).values():
                    for pr_ in r_.get("projections", []):
                        k_, ent_, prop_ = _campo(pr_["field"])
                        if k_ == "Measure" and EMOJI.search(medidas.get((ent_, prop_), "")):
                            if not any(str(e.get("selector", {}).get("metadata", "")).endswith(f"{prop_}")
                                       and L(e.get("properties", {}).get("alignment", {})) == "'Center'"
                                       for e in o.get("columnFormatting", [])):
                                achados["medida de farol em emoji sem a coluna centralizada (columnFormatting alignment 'Center', styleHeader e styleTotal)"].append(
                                    f"{tag} {prop_}")
            # rodapé da Dica (quando há Detalhe): texto e ênfases do padrão
            if dica and t == "textbox":
                trechos_ = [tr for pa in obj(o, "general").get("paragraphs", []) for tr in pa.get("textRuns", [])]
                texto_ = "".join(tr.get("value", "") for tr in trechos_)
                if re.search(r"(?i)explorar|drillthrough|detalhamento", texto_):
                    faltam = []
                    for trecho, estilo in RODAPE_DICA:
                        if trecho not in texto_:
                            faltam.append(trecho)
                        elif estilo:
                            chave = "fontStyle" if estilo == "italic" else "fontWeight"
                            if not any(trecho in tr.get("value", "") and str(tr.get("textStyle", {}).get(chave, "")).lower() == estilo
                                       for tr in trechos_):
                                faltam.append(f"{trecho} ({'itálico' if estilo == 'italic' else 'negrito'})")
                    if faltam:
                        achados["rodapé da Dica fora do padrão (powerbi-detalhe-dica): " + "; ".join(faltam)].append(tag)
            # proporção da imagem mora em image.fit; imageScaling estica sem manter a proporção
            if t == "image" and "imageScaling" in o and "fit" not in obj(o, "image"):
                achados["imagem esticada: use objects.image fit 'Fit' (imageScaling não mantém a proporção)"].append(tag)
            # segmentação suspensa com título ou cabeçalho precisa de altura para a caixa de escolha
            if (t == "slicer" and L(obj(o, "data").get("mode", {})) == "'Dropdown'" and pos["height"] < 88
                    and (L(obj(c, "title").get("show", {})) == "true" or L(obj(o, "header").get("show", {})) == "true")):
                achados["segmentação baixa demais: título ou cabeçalho esmaga a caixa de escolha (desligue-os ou use 88 de altura)"].append(
                    f"{tag} altura {int(pos['height'])}")
            # o tema liga fundo e borda em tudo: no menu eles cobrem o cabeçalho desenhado
            if t == "pageNavigator" and any(L(obj(c, k).get("show", {})) != "false" for k in ("background", "border")):
                achados["menu de páginas com fundo ou borda (desligue os dois)"].append(tag)
            # sem isto o menu conta as páginas ocultas (Detalhe e Dica) e o clique cai na página errada
            if t == "pageNavigator" and L(obj(o, "pages").get("showHiddenPages", {})) != "false":
                achados["menu de páginas sem showHiddenPages false (conta as ocultas e abre a página errada)"].append(tag)
            # orientação é número (0D, 1D, 2D); texto como 'Horizontal' abre sem erro e deixa o menu sem botões
            orientacao = L(obj(o, "layout").get("orientation", {})) if t == "pageNavigator" else None
            if orientacao is not None and not re.fullmatch(r"[0-2]D", str(orientacao)):
                achados["menu de páginas com orientação inválida (não responde ao clique)"].append(f"{tag} {orientacao}")
            # a dica e o texto alternativo são o que o leitor de tela diz: Aplicar não pode se chamar Limpar
            acao = L(obj(c, "visualLink").get("type", {})) if t == "actionButton" else None
            if acao in ("'ApplyAllSlicers'", "'ClearAllSlicers'"):
                ditos = " ".join(str(L(x)) for x in (obj(c, "visualLink").get("tooltip", {}), obj(c, "general").get("altText", {})))
                if re.search(r"\b(limpar|clear|borrar)\b" if acao == "'ApplyAllSlicers'" else r"\b(aplicar|apply)\b", ditos, re.I):
                    achados["botão Aplicar ou Limpar com a dica do outro"].append(tag)
            # caixa menor que o texto ganha barra de rolagem; 12% de folga, e a Dica fica de fora (a estimativa acusa o rodapé padrão, que cabe)
            if t == "textbox" and not dica:
                linhas, altura = altura_texto(vv)(pos["width"])
                if linhas > 1 and altura > pos["height"] * 1.12:
                    achados["caixa de texto menor que o texto (ganha barra de rolagem)"].append(
                        f"{tag} altura {int(pos['height'])}, texto pede cerca de {int(altura)}")
            # o Desktop ignora "Center": o valor gravado é minúsculo (left, center, right ou justify)
            if t == "textbox":
                for valor in set(re.findall(r'"horizontalTextAlignment":\s*"([^"]*)"', json.dumps(vv))):
                    if valor not in ("left", "center", "right", "justify"):
                        achados["alinhamento de texto com valor fora de left, center, right (o Desktop ignora)"].append(f"{tag} {valor}")
            # Versão e Data da Sobre: a caixa de texto não centraliza na altura; o recuo de 8 no topo faz isso
            if t == "textbox" and pn == "Sobre" and (round(pos["width"]), round(pos["height"])) == (200, 40):
                if L(obj(c, "padding").get("top", {})) != "8D":
                    achados["Versão ou Data da Sobre fora do centro do nicho (preenchimento do topo 8)"].append(tag)
            # cartão com título: o Fluent 2 zera recuo, fundo e borda só no cardVisual
            if (t == "cardVisual" and not dica and not sobre_arte and texto_ligado(obj(c, "title").get("text"))
                    and L(obj(c, "title").get("show", {})) != "false"):
                falta = []
                # o que o tema próprio já dá ao cardVisual não precisa estar no visual
                if "padding" not in do_tema and any(not L(obj(c, "padding").get(k, {})) for k in ("top", "bottom", "left", "right")):
                    falta.append("recuo do contêiner (14/16/16/16)")
                falta += [nome for grupo, nome in (("background", "tela de fundo"), ("border", "fronteira visual"))
                          if grupo not in do_tema and L(obj(c, grupo).get("show", {})) != "true"]
                blocos = len(vv.get("query", {}).get("queryState", {}).get("Data", {}).get("projections", []))
                if blocos > 1 and not any(L(e.get("properties", {}).get("cellPadding", {})) == "16L" for e in o.get("layout", [])):
                    falta.append("vão entre blocos (cellPadding 16)")
                for nome in falta:
                    achados[f"cartão com título sem {nome}"].append(tag)
            # cartões largos
            if t == "cardVisual" and pos["width"] >= 1500 and not campos(vv):
                achados["cartão largo sem campo"].append(tag)
            elif t == "cardVisual" and pos["width"] >= 1500:
                if not (texto_ligado(obj(c, "title").get("text")) and L(obj(c, "title").get("show", {})) != "false"):
                    achados["cartão largo sem título (o molde de Grandes Números leva o título, com recuo, fundo e borda do contêiner)"].append(tag)
                subtitulo = obj(c, "subTitle")
                if texto_ligado(subtitulo.get("text")) and L(subtitulo.get("show", {})) != "false":
                    achados["cartão largo com subtítulo (padrão: só o título)"].append(tag)
                tem_ref = bool(o.get("referenceLabel"))
                # ícone acima do valor (valor longo demais para ficar ao lado) também pede os 240
                icone_em_cima = any(L(e.get("properties", {}).get("position", {})) == "'Top'" for e in o.get("image", []))
                esperado = 240 if tem_ref or icone_em_cima else 160
                if pos["height"] != esperado:
                    achados["cartão largo com altura fora do padrão (160 sem / 240 com referência ou ícone acima do valor)"].append(f"{tag} h={int(pos['height'])} esperado {esperado}")
                n = len(vv["query"]["queryState"].get("Data", {}).get("projections", [])) or 1
                bloco = (pos["width"] - 32) / n
                imgs = o.get("image", [])
                if not imgs:
                    achados["cartão largo sem ícones"].append(tag)
                else:
                    areas = [L(e["properties"].get("imageAreaSize", {})) for e in imgs]
                    areas = [int(x.rstrip("L")) for x in areas if x]
                    if areas:
                        px = bloco * areas[0] / 100
                        if not 45 <= px <= (90 if icone_em_cima else 62):
                            achados["ícone do cartão fora de ~53 px"].append(f"{tag} {px:.0f} px")
                pad = [e for e in o.get("layout", []) if e.get("selector", {}).get("id") == "default"]
                if not pad or L(pad[0]["properties"].get("paddingUniform", {})) not in ("10L",):
                    achados["cartão largo sem preenchimento interno 10"].append(tag)
                if tem_ref and L(obj(c, "spacing").get("spaceAboveDivider", {})) not in ("4D",):
                    achados["cartão com referência: espaço acima do divisor ≠ 4"].append(tag)
            # segmentação de data que não chega ao visual: só campos de tabela calculada sem caminho até o calendário
            if sem_caminho and slic_data and t not in ("slicer", "textbox", "image", "pageNavigator", "actionButton") and not dica:
                cs_ = campos(vv)  # com medida no visual, ela pode chegar ao calendário por outra tabela: fica de fora
                entidades = {f[2] for f in cs_ if f[2]}
                if entidades and entidades <= sem_caminho and not any(f[1] == "Measure" for f in cs_) and not any((sd, j["name"]) in nofilter for sd in slic_data):
                    decidir["[decidir] segmentação de data sem efeito (visual só com campos de tabela calculada sem caminho até o calendário)"].append(
                        f"{tag} [{', '.join(sorted(entidades))}]")
            # eixo de tempo
            if t not in ("slicer", "cardVisual", "textbox", "image", "pageNavigator", "actionButton") and not dica:
                eixo = [f for f in campos(vv) if f[0] in ("Category", "Series", "Rows", "Columns", "Axis", "Values") and
                        (f[2] and a.entidade_calendario in f[2] or f[3] in campos_tempo and f[0] in ("Category", "Axis", "Rows", "Columns"))]
                eixo = [f for f in eixo if f[0] != "Values" or f[3] == "Ano"]
                if eixo and slic_data:
                    ign = any((sd, j["name"]) in nofilter for sd in slic_data)
                    nomes = ",".join(sorted({f[3] for f in eixo}))
                    decidir["[decidir] eixo de tempo (" + ("ignora" if ign else "RESPEITA") + " a segmentação de data)"].append(f"{tag} [{nomes}]")
                    # "Mês" sozinho junta o mês de dois anos diferentes; com o ano no eixo, na legenda ou nas linhas não junta
                    papeis_ = [str(f[3]) for f in campos(vv) if f[0] in ("Category", "Axis", "Series", "Rows", "Columns")]
                    if (any(re.match(r"(?i)m[eê]s\b", p_) and not re.search(r"(?i)\bano\b", p_) for p_ in papeis_)
                            and not any(re.search(r"(?i)\bano\b|^data\b", p_) for p_ in papeis_)
                            and any((sd, j["name"]) not in nofilter for sd in cruza_anos)):
                        decidir["[decidir] eixo só com o mês num período que cruza dois anos (soma dezembro de um ano com o do outro: use Ano/Mês)"].append(f"{tag} [{nomes}]")

        if dica:
            cartoes = [j for j in vs if j.get("visual", {}).get("visualType") == "cardVisual"]
            com_titulo = [j for j in cartoes if por_medida(obj(j["visual"].get("visualContainerObjects", {}), "title").get("text"))]
            if not com_titulo:
                achados["Dica sem cartão com título por medida"].append(pn)
            if len(cartoes) > 1:
                achados["Dica com mais de um cartão"].append(f"{pn} ({len(cartoes)})")
            for j in com_titulo:
                m = obj(j["visual"].get("visualContainerObjects", {}), "title")["text"]["expr"]["Measure"]
                dax = medidas.get((m["Expression"]["SourceRef"]["Entity"], m["Property"]))
                if dax is not None and not MEDIDA_DE_SELECAO.search(dax):
                    decidir["[decidir] título da Dica vem de medida de valor, não de seleção (esperado SELECTEDVALUE ou LOOKUPVALUE)"].append(
                        f"{pn} [{m['Property']}]")
            if not any(j.get("visual", {}).get("visualType") in GRAFICOS for j in vs):
                decidir["[decidir] Dica sem gráfico (o padrão é cartão + gráfico)"].append(pn)

    # Início e Sobre: caixa de texto sobre outro objeto esconde um deles e a auditoria não via
    for pid, pj in paginas.items():
        pn = pj.get("displayName", pid)
        if pn not in ("Início", "Sobre"):
            continue
        itens = []
        for vf in sorted((pages / pid).glob("visuals/*/visual.json")):
            jj = ler_json(vf)
            if jj.get("visual") and jj["visual"].get("visualType") in ("textbox", "cardVisual", "tableEx", "pageNavigator"):
                itens.append((jj["visual"]["visualType"], jj["name"][:6], jj["position"]))
        for tipo, nome_caixa, p in itens:
            # Aviso Legal, Fonte e Equipe já vêm escritos no PNG; só Versão e Data (à direita) são caixas de texto
            if pn == "Sobre" and tipo == "textbox" and p["x"] < 1360 and p["y"] >= 128:
                achados["caixa de texto por cima do texto do fundo da Sobre (preencha na Ficha do Builder e exporte de novo)"].append(
                    f"{pn} / {nome_caixa} {tuple(round(p[k]) for k in ('x', 'y', 'width', 'height'))}")
        for i, (t1, n1, p1) in enumerate(itens):
            for t2, n2, p2 in itens[i + 1:]:
                if "textbox" not in (t1, t2):
                    continue
                dx = min(p1["x"] + p1["width"], p2["x"] + p2["width"]) - max(p1["x"], p2["x"])
                dy = min(p1["y"] + p1["height"], p2["y"] + p2["height"]) - max(p1["y"], p2["y"])
                if dx > 4 and dy > 4:
                    achados["caixa de texto sobre outro objeto na Início ou Sobre (um esconde o outro)"].append(
                        f"{pn} / {t1} {n1} × {t2} {n2} ({int(dx)}×{int(dy)})")

    # vão entre contêineres vizinhos: a grade de 8 passa com 8 ou 24 px onde o padrão é 16
    for pid, pj in paginas.items():
        pn = pj.get("displayName", pid)
        if pn in ("Início", "Sobre") or pj.get("type") == "Tooltip":
            continue
        blocos = []
        for vf in sorted((pages / pid).glob("visuals/*/visual.json")):
            jj = ler_json(vf)
            p = jj.get("position", {})
            tipo = jj.get("visual", {}).get("visualType")
            if (tipo and tipo not in ("slicer", "actionButton", "pageNavigator", "textbox", "shape", "bookmarkNavigator")
                    and p.get("y", 0) >= 128 and p.get("width", 0) >= 160 and p.get("height", 0) >= 96):
                blocos.append((tipo, jj["name"][:6], p["x"], p["y"], p["x"] + p["width"], p["y"] + p["height"]))
        for i, (t1, n1, ax, ay, ax2, ay2) in enumerate(blocos):
            for t2, n2, bx, by, bx2, by2 in blocos[i + 1:]:
                faixa_y = (max(ay, by), min(ay2, by2))
                faixa_x = (max(ax, bx), min(ax2, bx2))
                if faixa_y[1] > faixa_y[0] and (ax2 <= bx or bx2 <= ax):
                    vao, entre = (bx - ax2, lambda c: c[2] < bx and c[4] > ax2) if ax2 <= bx else (ax - bx2, lambda c: c[2] < ax and c[4] > bx2)
                    banda = faixa_y
                    cruza = lambda c: min(c[5], banda[1]) > max(c[3], banda[0])  # noqa: E731
                elif faixa_x[1] > faixa_x[0] and (ay2 <= by or by2 <= ay):
                    vao, entre = (by - ay2, lambda c: c[3] < by and c[5] > ay2) if ay2 <= by else (ay - by2, lambda c: c[3] < ay and c[5] > by2)
                    banda = faixa_x
                    cruza = lambda c: min(c[4], banda[1]) > max(c[2], banda[0])  # noqa: E731
                else:
                    continue
                if vao == 16 or vao > 64:
                    continue
                if any(c[:2] not in ((t1, n1), (t2, n2)) and entre(c) and cruza(c) for c in blocos):
                    continue
                decidir["[decidir] vão entre visuais diferente de 16 (a grade de 8 não mede o espaço entre contêineres)"].append(
                    f"{pn} / {t1} {n1} × {t2} {n2} ({int(vao)} px)")

        # pares: o que forma par tem a mesma altura lado a lado e a mesma largura empilhado (8 px é a folga da grade de 8);
        # diferença grande (gráfico largo sobre dois menores) é desenho, não par
        pares = [b for b in blocos if b[0] not in ("cardVisual", "kpi", "card", "multiRowCard", "gauge")]
        for i, (t1, n1, ax, ay, ax2, ay2) in enumerate(pares):
            for t2, n2, bx, by, bx2, by2 in pares[i + 1:]:
                lado = abs(ay - by) <= 8 and 8 <= max(bx - ax2, ax - bx2) <= 32
                pilha = abs(ax - bx) <= 8 and 8 <= max(by - ay2, ay - by2) <= 32
                if lado and 8 < abs((ay2 - ay) - (by2 - by)) <= 80:
                    decidir["[decidir] visuais vizinhos com tamanho diferente (lado a lado, a mesma altura; empilhados, a mesma largura)"].append(
                        f"{pn} / {t1} {n1} × {t2} {n2} (altura {int(ay2 - ay)} × {int(by2 - by)})")
                elif pilha and 8 < abs((ax2 - ax) - (bx2 - bx)) <= 80:
                    decidir["[decidir] visuais vizinhos com tamanho diferente (lado a lado, a mesma altura; empilhados, a mesma largura)"].append(
                        f"{pn} / {t1} {n1} × {t2} {n2} (largura {int(ax2 - ax)} × {int(bx2 - bx)})")
        # linhas abaixo do cartão largo: a de cima é a mais baixa (368 e 376, ou 328 e 336)
        for t0, n0, cx, cy, cx2, cy2 in blocos:
            if t0 == "cardVisual" and cx2 - cx >= 1500 and cy == 128:
                abaixo = [b for b in blocos if b[3] >= cy2 + 8 and b[0] != "cardVisual"]
                topos = sorted({b[3] for b in abaixo})
                if len(topos) == 2:
                    alt1 = max(b[5] - b[3] for b in abaixo if b[3] == topos[0] and b[5] <= topos[1])
                    alt2 = max(b[5] - b[3] for b in abaixo if b[3] == topos[1])
                    if alt1 > alt2:
                        achados["linhas abaixo do cartão largo na ordem errada (a de cima é a mais baixa: 368 e 376, ou 328 e 336)"].append(
                            f"{pn} / {n0} ({int(alt1)} em cima, {int(alt2)} embaixo)")

    # filtro de Detalhe salvo com um item escolhido, e objetos a mais em Início e Sobre
    permitidos = {"Início": {"pageNavigator": 1, "cardVisual": 1},
                  "Sobre": {"pageNavigator": 1, "cardVisual": 1, "tableEx": 1, "textbox": 2}}
    for arq in sorted(R.glob("pages/*/page.json")):
        pagina = ler_json(arq)
        nome_pagina = pagina.get("displayName", arq.parent.name)
        for f in pagina.get("filterConfig", {}).get("filters", []):
            if f.get("howCreated") == "Drillthrough" and f.get("filter", {}).get("Where"):
                decidir["[decidir] filtro de Detalhe salvo com um item escolhido (limpe antes de publicar)"].append(nome_pagina)
        if nome_pagina in permitidos:
            tipos = collections.Counter(ler_json(v).get("visual", {}).get("visualType")
                                        for v in arq.parent.glob("visuals/*/visual.json"))
            tipos.pop(None, None)  # grupos
            sobra = tipos - collections.Counter(permitidos[nome_pagina])
            if sobra:
                decidir["[decidir] objeto além do padrão em Início ou Sobre"].append(
                    f"{nome_pagina}: " + ", ".join(f"{n} {t}" for t, n in sorted(sobra.items())))

    # Detalhe e Dica: relatório com várias páginas de dados e nenhuma das duas
    com_dados = detalhe_ou_dica = 0
    for pid, pj in paginas.items():
        if pj.get("type") == "Tooltip" or (pj.get("pageBinding") or {}).get("type") in ("Drillthrough", "Tooltip") or any(
                f.get("howCreated") == "Drillthrough" for f in pj.get("filterConfig", {}).get("filters", [])):
            detalhe_ou_dica += 1
        elif any(ler_json(v).get("visual", {}).get("visualType") in GRAFICOS | {"tableEx", "pivotTable"}
                 for v in (pages / pid).glob("visuals/*/visual.json")) and pj.get("displayName") not in ("Início", "Sobre"):
            com_dados += 1
    if com_dados >= 2 and not detalhe_ou_dica:
        decidir["[decidir] relatório sem página de Detalhe nem Dica (veja powerbi-detalhe-dica)"].append(
            f"{com_dados} páginas de dados")

    # o farol do comparativo não repete os sinais da data de atualização (2.54.0)
    repetidos = sorted(nm for (_t, nm), e in medidas.items() if nm.endswith("(Δi)") and re.search("[\"'][✔⚠❗]", e))
    if repetidos:
        decidir["[decidir] farol (Δi) com os sinais da Última Atualização (✔️ ⚠️ ❗): o padrão é ▲ ⚊ ▼ com a cor em (Δi Cor); relatório já aprovado pode ficar (comparativo-ano-anterior.md)"].extend(repetidos)

    # Detalhe e Dica que existem e o leitor não alcança (2.53.0)
    sem_entrada, sem_uso, desligadas = entradas_de_detalhe_e_dica(R, paginas)
    if sem_entrada:
        achados["Detalhe sem entrada: nenhum visual das páginas principais traz o campo que o abre (o botão direito não o oferece; ponha o campo no visual ou abra o Detalhe por um campo que o visual já tem, com um valor por item)"].extend(sem_entrada)
    if sem_uso:
        achados["Dica que nenhum visual usa (ligue-a no visual: visualTooltip com show true e section; ou apague a página)"].extend(sem_uso)
    if desligadas:
        achados["Dica escolhida e desligada em tabela ou matriz (nelas a Dica nasce desligada: grave show true ao lado de section)"].extend(desligadas)

    # tema
    arq_report = R / "report.json"
    colecao = ler_json(arq_report).get("themeCollection", {}) if arq_report.is_file() else {}
    # sem este bloco o Desktop desenha os visuais deslocados dentro da própria caixa
    if arq_report.is_file() and "useStylableVisualContainerHeader" not in ler_json(arq_report).get("settings", {}):
        achados["report.json sem o bloco settings (visuais saem fora do nicho)"].append(
            'acrescente "settings": {"useStylableVisualContainerHeader": true, "defaultDrillFilterOtherVisuals": true, "useEnhancedTooltips": true}')
    base = colecao.get("baseTheme", {}).get("name")
    if base and not edicao(base):
        achados["tema base não é o Fluent 2 (rode aplicar_tema_base.py)"].append(base)
    elif base:
        novo = fluent_mais_novo()
        if novo and edicao(novo.stem) > edicao(base):
            decidir["[decidir] há Fluent 2 mais novo no Desktop (aplicar_tema_base.py atualiza)"].append(f"{base} < {novo.stem}")
    if a.tema:
        nome = colecao.get("customTheme", {}).get("name")
        reg = R.parent / "StaticResources/RegisteredResources" / (nome or "-")
        if not reg.is_file():
            achados["relatório sem o Tema.json da Ficha registrado"].append(nome or "sem tema personalizado")
        else:
            tr = ler_json(reg)
            tf = ler_json(caminho_longo(a.tema))
            fontes = lambda t: {k: v.get("fontSize") for k, v in t.get("textClasses", {}).items()}
            if tr.get("dataColors", [])[:8] != tf.get("dataColors", [])[:8]:
                achados["tema registrado no relatório ≠ Tema.json da Ficha"].append(f"{nome}: {tr.get('dataColors', [])[:3]} × {tf.get('dataColors', [])[:3]}")
            elif fontes(tr) != fontes(tf) or tr.get("visualStyles") != tf.get("visualStyles"):
                achados["tema registrado no relatório ≠ Tema.json da Ficha"].append(f"{nome}: tamanhos de fonte ou estilos de visual")

    # recurso (PNG de fundo) citado por página ou visual e ausente da pasta: o Desktop já apagou um ao salvar
    pasta_rec = R.parent / "StaticResources/RegisteredResources"
    citados = {}
    for arq in R.rglob("*.json"):
        for item in re.findall(r'"ItemName":\s*"([^"]+)"', arq.read_text(encoding="utf-8-sig")):
            citados.setdefault(item, arq.parent.name)
    ausentes = [f"{i} (citado em {onde})" for i, onde in sorted(citados.items()) if not (pasta_rec / i).is_file()]
    if ausentes:
        achados["recurso citado e ausente em StaticResources/RegisteredResources (restaure do Git ou copie o PNG)"].extend(ausentes)

    # SVG que sai preto ou em branco: o checar_svg roda junto, para não depender de alguém lembrar
    nomes_svg = {"porcento": "medida SVG com % cru (o data URI não é decodificado: cor em %23 sai preta; use %25)",
                 "cerquilha": "medida SVG com # cru (use %23)",
                 "sem-imageurl": "medida SVG sem dataCategory ImageUrl"}
    for codigo, onde in svg_do_modelo(R):
        achados[nomes_svg.get(codigo, f"medida SVG: {codigo}")].append(onde)

    # duas posições do tema com a mesma cor: séries saem iguais, sem erro
    nome_tema = colecao.get("customTheme", {}).get("name")
    arq_tema = R.parent / "StaticResources/RegisteredResources" / (nome_tema or "-")
    if arq_tema.is_file():
        posicoes = collections.defaultdict(list)
        for i, cor in enumerate(ler_json(arq_tema).get("dataColors", [])[:8]):
            posicoes[str(cor).upper()].append(i + 1)
        for cor, onde in posicoes.items():
            if len(onde) > 1:
                decidir["[decidir] cores repetidas no tema (séries podem sair iguais; compare accent e navy do Builder)"].append(
                    f"{cor} nas posições {', '.join(map(str, onde))}")

    # arquivos de metadados do projeto: o Desktop recusa abrir com $schema ou versão de importação fora do padrão
    raiz_projeto = R.parent.parent
    projeto_real = (R.parent / "definition.pbir").is_file() or any(raiz_projeto.glob("*.pbip"))
    for pbip in sorted(raiz_projeto.glob("*.pbip")):
        esquema = ler_json(pbip).get("$schema", "")
        if not re.search(r"/fabric/pbip/pbipProperties/\d+\.\d+\.\d+/schema\.json$", esquema):
            achados["arquivo .pbip com $schema fora do padrão pbipProperties (o Desktop recusa abrir)"].append(pbip.name)
    arq_versao = R / "version.json"
    esquema = ler_json(arq_versao).get("$schema", "") if arq_versao.is_file() else ""
    if projeto_real and not re.search(r"/report/definition/versionMetadata/\d+\.\d+\.\d+/schema\.json$", esquema):
        achados["version.json ausente ou com $schema fora do padrão versionMetadata (o Desktop recusa abrir)"].append("version.json")
    for papel, tema_ in (colecao.items() if projeto_real else ()):
        versao = tema_.get("reportVersionAtImport") if isinstance(tema_, dict) else None
        if not isinstance(versao, str) and not (isinstance(versao, dict) and {"visual", "report", "page"} <= set(versao)):
            achados["report.json: reportVersionAtImport sem visual, report e page em um tema (o Desktop recusa abrir)"].append(papel)
    # página de análise com filtros e sem passeio guiado: pergunta (o leitor leigo pode começar por qualquer uma)
    recursos_ = R.parent / "StaticResources" / "RegisteredResources"
    for pid_, pj_ in paginas.items():
        if pj_.get("visibility") == "HiddenInViewMode" or pj_.get("type") == "Tooltip" or pj_.get("displayName") in ("Início", "Sobre", "Inicio"):
            continue
        marca = "".join(c for c in pid_.lower() if c.isalnum())[:20]  # mesmo nome que passeio.py grava
        if any(recursos_.glob(f"passeio_{marca}_*.png")):
            continue
        filtros_ = [v_ for v_ in map(ler_json, (pages / pid_).glob("visuals/*/visual.json")) if v_.get("visual", {}).get("visualType") == "slicer" and not v_.get("isHidden")]
        if len(filtros_) >= 2:
            decidir["[decidir] relatório com filtros e sem passeio guiado na página (skill tutorial-do-relatorio; num relatório novo, monte em cada página de análise)"].append(pj_.get("displayName", pid_))
    arq_paginas = pages / "pages.json"
    if arq_paginas.is_file() and not ler_json(arq_paginas).get("landingPageName"):
        achados["pages.json sem landingPageName (a página de abertura é explícita; a aba ativa pode ser outra)"].append("pages.json")

    # modelo e Detalhe que o Desktop recusa (devolutiva do Copilot CLI, 17/12): artefato do modelo, parâmetro, cultura e drillthrough
    for modelo in (sorted(raiz_projeto.glob("*.SemanticModel")) if projeto_real else ()):
        if not (modelo / "definition.pbism").is_file():
            achados["modelo sem definition.pbism (o Desktop recusa abrir: 'Required artifact is missing')"].append(modelo.name)
        arq_expr = modelo / "definition/expressions.tmdl"
        if arq_expr.is_file():
            for linha in arq_expr.read_text(encoding="utf-8-sig").splitlines():
                if re.match(r"""expression\s+('[^']*'|\S+)\s*=\s*\"""", linha) and "meta [" not in linha:
                    achados["parâmetro em expressions.tmdl sem meta [IsParameterQuery=true, Type=..., IsParameterQueryRequired=true] (erro de sintaxe no Desktop)"].append(linha[:60])
        for cultura in sorted((modelo / "definition/cultures").glob("*.tmdl")):
            texto_c = cultura.read_text(encoding="utf-8-sig")
            if "linguisticMetadata" in texto_c and "contentType: json" not in texto_c:
                achados["cultura TMDL com linguisticMetadata sem 'contentType: json' (o Desktop recusa abrir)"].append(cultura.name)
    for pj in sorted(pages.glob("*/page.json")):
        pg = ler_json(pj)
        ligacao = pg.get("pageBinding")
        if not isinstance(ligacao, dict) or ligacao.get("type") != "Drillthrough":
            continue
        filtros = ((pg.get("filterConfig") or {}).get("filters") or [])
        nomes_f = {f.get("name") for f in filtros if isinstance(f, dict)}
        if not ligacao.get("name"):
            achados["Detalhe com pageBinding sem name (o Desktop recusa o page.json)"].append(pj.parent.name)
        for par in ligacao.get("parameters") or []:
            bf = par.get("boundFilter") if isinstance(par, dict) else None
            if not isinstance(bf, str) or bf not in nomes_f:
                achados["Detalhe com boundFilter que não é o name de um filtro de filterConfig (o Desktop recusa o page.json)"].append(pj.parent.name)
        if any(isinstance(f, dict) and "expression" in f for f in filtros):
            achados["Detalhe com propriedade 'expression' em filterConfig.filters (fora do esquema; o Desktop recusa)"].append(pj.parent.name)

    # tabela de datas no modo clássico: categoria Time e uma coluna de data com chave (a presença de datas não basta)
    for modelo in sorted(raiz_projeto.glob("*.SemanticModel")):
        for tf in sorted((modelo / "definition/tables").glob("*.tmdl")):
            if a.entidade_calendario.lower() not in tf.stem.lower():
                continue
            texto_tabela = tf.read_text(encoding="utf-8-sig")
            if re.search(r"(?m)^\s*calendar\b", texto_tabela):  # calendário do modelo novo: outra marcação
                continue
            if calendario_so_por_ano(texto_tabela):  # sem coluna de data não há o que marcar
                decidir["[decidir] calendário só por ano (sem coluna de data): se a fonte só tem valor anual, registre o motivo; senão, adote o Calendário do Builder"].append(tf.stem)
                continue
            if not re.search(r"(?m)^\s*dataCategory:\s*Time\b", texto_tabela):
                achados["tabela de datas sem dataCategory: Time (marque como tabela de data)"].append(tf.stem)
            blocos = re.split(r"(?m)^\s*column ", texto_tabela)[1:]
            if not any(re.search(r"(?m)^\s*isKey\s*$", b) for b in blocos):  # tabela calculada não escreve dataType
                achados["tabela de datas sem coluna-chave com isKey (uma data por linha)"].append(tf.stem)

    # JSON com BOM: o Desktop recusa ("Only text with UTF8 encoding without BOM"); a leitura tolerante daqui não acusaria
    com_bom = []
    for padrao in ("*.json", "*.pbir", ".platform"):
        for arq_ in R.parent.rglob(padrao):
            with open(arq_, "rb") as f_:
                if f_.read(3) == b"\xef\xbb\xbf":
                    com_bom.append(str(arq_.relative_to(R.parent)).replace("\\", "/"))
    if com_bom:
        achados["JSON gravado com BOM (assinatura UTF-8): o Desktop recusa abrir; regrave sem BOM (tmdl-pbir, edicao-por-script-e-desktop.md)"].extend(
            sorted(com_bom)[:8])

    # fundo apontando para imagem que o report.json não registra: a página abre sem fundo e nada avisa
    registrados = {i.get("name") for p_ in (ler_json(R / "report.json") if (R / "report.json").is_file() else {}).get("resourcePackages", []) if isinstance(p_, dict)
                   and p_.get("name") == "RegisteredResources" for i in p_.get("items", [])}
    carimbo = fundo_tem_carimbo(R)
    com_carimbo = {p.get("name") for p in paginas_do_builder(R) if p.get("type") in ("inicio", "body", "sobre")}
    for pj in (sorted(pages.glob("*/page.json")) if projeto_real else ()):
        pg = ler_json(pj)
        for fundo_ in ((pg.get("objects") or {}).get("background") or []):
            item = (((((fundo_.get("properties") or {}).get("image") or {}).get("image") or {}).get("url") or {})
                    .get("expr") or {}).get("ResourcePackageItem", {}).get("ItemName")
            if item and (item not in registrados or not (R.parent / "StaticResources/RegisteredResources" / item).is_file()):
                achados["fundo de página não registrado no report.json ou sem o arquivo (a página abre sem fundo)"].append(
                    f"{pg.get('displayName')}: {item}")
            elif item and pg.get("type") == "Tooltip":
                cab = (R.parent / "StaticResources/RegisteredResources" / item).read_bytes()[:24]
                if cab[12:16] == b"IHDR":
                    real = (int.from_bytes(cab[16:20], "big"), int.from_bytes(cab[20:24], "big"))
                    if real != (pg.get("width"), pg.get("height")):
                        achados["fundo da Dica com tamanho diferente da página (o Builder exporta o PNG no tamanho da página)"].append(
                            f"{pg.get('displayName')}: página {pg.get('width')}x{pg.get('height')}, PNG {real[0]}x{real[1]}")
        # no nicho de última atualização do Builder, só a medida oficial; e os indicadores em um cartão só
        cartoes = [ler_json(v) for v in sorted(pj.parent.glob("visuals/*/visual.json"))]
        cartoes = [v for v in cartoes if (v.get("visual") or {}).get("visualType") == "cardVisual"]
        largos = 0
        no_carimbo = False
        for v in cartoes:
            pos = v.get("position") or {}
            if no_nicho_da_data(pos):
                no_carimbo = True
                usados = list(campos(v["visual"]))
                if (any(NOME_DE_DATA.search(str(f[3])) for f in usados)
                        and not any(f[1] == "Measure" and f[3] == "Última Atualização" for f in usados)):
                    achados["cartão no nicho de atualização sem a medida Última Atualização (a data sai com hora ou errada)"].append(
                        str(pg.get("displayName")))
            largos += pos.get("width", 0) >= 700 and pos.get("height", 0) >= 120
        # o relatório é atualizável ou de dados fixos: quem diz é o fundo em uso; sem layout.json, não se conclui nada
        if carimbo is False and no_carimbo:
            achados["cartão de última atualização num fundo de dados fixos (o espaço dele não existe: retire o cartão e a tabela Atualização)"].append(
                str(pg.get("displayName")))
        nome_ = str(pg.get("displayName"))
        if carimbo and not no_carimbo and pg.get("type") != "Tooltip" and nome_ in com_carimbo:
            decidir["[decidir] espaço da última atualização vazio: ponha o cartão ou, se os dados são fixos, gere os fundos com dadosFixos (Builder 1.044)"].append(nome_)
        if largos > 1 and pg.get("type") != "Tooltip":
            decidir["[decidir] indicadores divididos em mais de um cartão largo (o padrão é um cartão de Grandes Números)"].append(
                str(pg.get("displayName")))

    # calendário clássico num modelo que já aceita o aprimorado: o aprimorado foi tentado?
    for modelo in sorted(raiz_projeto.glob("*.SemanticModel")):
        base_ = modelo / "definition"
        nivel = re.search(r"compatibilityLevel:\s*(\d+)", (base_ / "database.tmdl").read_text(encoding="utf-8-sig")) if (base_ / "database.tmdl").is_file() else None
        datas = [tf for tf in (base_ / "tables").glob("*.tmdl") if a.entidade_calendario.lower() in tf.stem.lower()
                 and not calendario_so_por_ano(tf.read_text(encoding="utf-8-sig"))]
        if nivel and int(nivel.group(1)) >= 1702 and datas and not any(
                re.search(r"(?m)^\s*calendar\b", tf.read_text(encoding="utf-8-sig")) for tf in datas):
            decidir["[decidir] calendário clássico num modelo 1702+: o calendário aprimorado foi tentado? Registre o teste e o erro, ou o motivo, na documentação (calendario-inteligencia-tempo)"].append(modelo.name)

    # calendário que não tem as colunas do mapa do Builder, num modelo que usa a tabela Atualização do Builder
    COLUNAS_BUILDER = ("Ano", "Ano/Trimestre", "Trimestre #", "Ano/Mês", "Mês #", "Ano/Semana", "Semana #", "Semana do Mês",
                       "Data", "Dia da Semana #", "Semestre #", "Localidade do Projeto")
    for modelo in sorted(raiz_projeto.glob("*.SemanticModel")):
        tabelas_ = modelo / "definition/tables"
        if not any(tf.stem == "Atualização" and "Momento da Última Atualização" in tf.read_text(encoding="utf-8-sig")
                   for tf in tabelas_.glob("*.tmdl")):
            continue
        for tf in tabelas_.glob("*.tmdl"):
            if a.entidade_calendario.lower() not in tf.stem.lower() or calendario_so_por_ano(tf.read_text(encoding="utf-8-sig")):
                continue
            nomes_ = {m_[0] or m_[1] for m_ in re.findall(r"(?m)^\s*column\s+(?:'((?:[^']|'')+)'|(\S+))", tf.read_text(encoding="utf-8-sig"))}
            nomes_ = {n_.replace("''", "'") for n_ in nomes_}
            faltam_ = [c_ for c_ in COLUNAS_BUILDER if c_ not in nomes_]
            if faltam_:
                decidir["[decidir] calendário sem as colunas do mapa do Builder (" + ", ".join(faltam_[:6])
                        + (" e outras" if len(faltam_) > 6 else "")
                        + "): adote o Calendário do Builder ou registre o motivo (calendario-inteligencia-tempo)"].append(tf.stem)

    # Aviso Legal da Sobre: Ficha do Builder com avisoLegal válido; dados fictícios pedem aviso próprio
    fichas_ = [f_ for pad_ in ("*Background Builder.md", "*/*Background Builder.md", "*/*/*Background Builder.md")
               for f_ in raiz_projeto.glob(pad_)]
    if fichas_:
        ficha_ = max(fichas_, key=lambda f_: f_.stat().st_mtime)
        bloco_ = re.search(r"```json\s*(.*?)```", ficha_.read_text(encoding="utf-8-sig"), re.S)
        try:
            aviso_ = (json.loads(bloco_.group(1)) if bloco_ else {}).get("avisoLegal") or ""
        except ValueError:
            aviso_ = ""
        if len(aviso_) > 1200:
            achados["avisoLegal da Ficha com mais de 1200 caracteres (o Builder corta o texto)"].append(ficha_.name)
        if aviso_.count("**") % 2:
            achados["avisoLegal da Ficha com ** sem par (a Sobre mostra os asteriscos)"].append(ficha_.name)
        if aviso_.strip():
            paragrafos_ = [x_ for x_ in re.split(r"\n\s*\n", aviso_.strip()) if x_.strip()]
            if len(paragrafos_) != 3:
                achados["avisoLegal da Ficha fora dos três parágrafos do padrão (1 finalidade e confiabilidade dos dados; 2 valores não oficiais; 3 validação e responsabilidade do usuário; ficha-json.md)"].append(f"{ficha_.name} ({len(paragrafos_)} parágrafo(s))")
            elif not paragrafos_[1].lstrip().startswith("**") or paragrafos_[1].count("**") < 2:
                achados["avisoLegal da Ficha sem negrito na primeira frase do 2º parágrafo (**frase.**; ficha-json.md)"].append(ficha_.name)
        fict_ = re.compile(r"(?i)fict[ií]ci|sint[eé]tic|inventad|simulad")
        # o bloco gerado do registro só tem nomes de tabelas e páginas ("Simulador" não é dado fictício)
        fala_fict_ = any(fict_.search(BLOCO_DO_REGISTRO.sub("", m_.read_text(encoding="utf-8-sig", errors="replace"))) for m_ in raiz_projeto.glob("*.md")
                         if "Background Builder" not in m_.name and "Conferência" not in m_.name and not m_.name.startswith("devolutiva"))
        if fala_fict_ and not fict_.search(aviso_):
            decidir["[decidir] projeto com dados fictícios sem Aviso Legal próprio que diga isso (o padrão fala de pagamentos e remunerações): proponha o texto e grave avisoLegal na Ficha (background-builder-automacao, ficha-json.md)"].append(ficha_.name)

    # ao menos uma cena SVG por página de análise (imagem ligada a uma medida)
    for pid, pj in paginas.items():
        pn = pj.get("displayName", pid)
        if pn in ("Início", "Sobre") or pj.get("type") == "Tooltip":
            continue
        cenas = 0
        for vf in (pages / pid).glob("visuals/*/visual.json"):
            jv = ler_json(vf).get("visual", {})
            campo_imagem = jv.get("objects", {}).get("image", [{}])[0].get("properties", {}).get("sourceField", {})
            cenas += jv.get("visualType") == "image" and por_medida(campo_imagem)
        if not cenas:
            decidir["[decidir] página sem cena SVG por medida (o padrão é ao menos uma cena por página de análise)"].append(pn)

    acentuados = sorted(f.name for f in (R.parent / "StaticResources").rglob("*") if f.is_file() and not f.name.isascii())
    if acentuados:
        achados["nome de arquivo com acento em StaticResources (o Publicar e o Salvar como .pbix falham)"].extend(acentuados)

    print(f"{len(paginas)} páginas auditadas\n")
    if a.novo:  # num relatório que o assistente está criando, o padrão do plugin não é pergunta
        for chave in [k for k in decidir if k.startswith(("[decidir] topo do dicionário", "[decidir] Dica sem gráfico",
                                                          "[decidir] página sem cena SVG", "[decidir] indicadores divididos",
                                                          "[decidir] farol (Δi)", "[decidir] país, estado ou município sem a bandeira"))]:
            achados[chave.replace("[decidir] ", "relatório novo: ")].extend(decidir.pop(chave))
    fixos = 0
    for k, v in achados.items():
        print(f"## {k} ({len(v)})")
        for x in v[:12]:
            print("   ", x)
        if len(v) > 12:
            print("    ...")
        fixos += len(v)
    for k, v in decidir.items():
        print(f"## {k} ({len(v)})")
        for x in v[:12]:
            print("   ", x)
    print(f"\n{fixos} pendência(s) fixa(s); itens [decidir] são perguntas ao autor.")
    print(situacao_das_telas(a.definicao))
    print("Guardado? " + situacao_do_git(raiz_projeto)[1])
    sys.exit(1 if fixos else 0)


if __name__ == "__main__":
    main()
