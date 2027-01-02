#!/usr/bin/env python3
"""Autoteste dos scripts de QA em Python, com projetos mínimos inventados (só biblioteca padrão).

Uso:
    python autoteste_qa.py

Cria os projetos numa pasta temporária e a apaga no fim. Confere se cada script lê o que
deve, aprova o que está certo e reprova o que não leu. Os casos de caminho com 260
caracteres ou mais só provam algo no Windows. Não abre o Power BI Desktop: não prova que
o projeto gerado carrega. Roda com o Desktop aberto: os scripts que recusam gravar nesse caso
recebem uma lista de processos simulada, e a recusa tem caso próprio.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

SCRIPTS = pathlib.Path(__file__).resolve().parent
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
PREFIXO = "\\\\?\\"
falhas: list[str] = []
total = 0
TRAVADOS = ("posicionar_dicionario.py", "mover_medidas.py", "aplicar_tema_base.py")  # recusam gravar com o Desktop aberto
# troca só o `tasklist` pelo conteúdo de AUTOTESTE_TASKLIST: o resultado não depende do que está aberto
SEM_DESKTOP = """
import os, runpy, subprocess, sys
real = subprocess.run
falso = os.environ.get("AUTOTESTE_TASKLIST", "").encode()
subprocess.run = lambda a, *x, **k: subprocess.CompletedProcess(a, 0, falso, b"") if a == ["tasklist"] else real(a, *x, **k)
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(sys.argv[0]))
runpy.run_path(sys.argv[0], run_name="__main__")
"""
for fluxo in (sys.stdout, sys.stderr):  # console ou CI do Windows em cp1252 não imprime Δ
    fluxo.reconfigure(encoding="utf-8", errors="replace")


def real(p) -> str:
    """Caminho usado pelo próprio autoteste para gravar e ler acima de 260 caracteres."""
    texto = os.path.abspath(p)
    return PREFIXO + texto if os.name == "nt" else texto


def escrever(p, texto, encoding="utf-8"):
    os.makedirs(real(p.parent), exist_ok=True)
    with open(real(p), "w", encoding=encoding) as f:
        f.write(texto)


def ler(p):
    with open(real(p), encoding="utf-8-sig") as f:
        return f.read()


def rodar(script, *args, env=ENV):
    programa = ["-c", SEM_DESKTOP] if script in TRAVADOS else []
    r = subprocess.run([sys.executable, *programa, str(SCRIPTS / script), *map(str, args)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=env)
    return r.returncode, r.stdout + r.stderr


def conferir(nome, condicao, detalhe=""):
    global total
    total += 1
    print(("OK     " if condicao else "FALHA  ") + nome)
    if not condicao:
        falhas.append(nome)
        if detalhe:
            print("       " + detalhe.strip().replace("\n", "\n       ")[-600:])


def caso(nome, script, args, saida, tem=(), nao_tem=(), env=ENV):
    codigo, texto = rodar(script, *args, env=env)
    ok = (codigo == saida and "Traceback" not in texto and all(t in texto for t in tem)
          and not any(t in texto for t in nao_tem))
    conferir(nome, ok, f"saída {codigo}, esperada {saida}\n{texto}")


def lit(valor):
    return {"expr": {"Literal": {"Value": valor}}}


def campo(tabela, nome, tipo="Column"):
    return {"field": {tipo: {"Expression": {"SourceRef": {"Entity": tabela}}, "Property": nome}},
            "queryRef": f"{tabela}.{nome}"}


def visual(tipo="textbox", papeis=None, largura=400, alt=True, sem_consulta=False, extra=None):
    v = {"visualType": tipo, "objects": {},
         "visualContainerObjects": {"general": [{"properties": {"altText": lit("'texto'")}}]} if alt else {}}
    if tipo == "pageNavigator":
        v["visualContainerObjects"].update({k: [{"properties": {"show": lit("false")}}] for k in ("background", "border")})
        v["objects"]["pages"] = [{"properties": {"showHiddenPages": lit("false")}}]
    if tipo in ("tableEx", "pivotTable"):
        v["visualContainerObjects"].update({k: [{"properties": {"show": lit("false")}}] for k in ("actionButtonSection", "visualHeader")})
    if not sem_consulta:
        v["query"] = {"queryState": papeis or {}}
    return {"position": {"x": 0, "y": 0, "width": largura, "height": 168}, "visual": v, **(extra or {})}


def modelo(base, tabelas):
    for nome, texto in tabelas.items():
        escrever(base / "M/definition/tables" / f"{nome}.tmdl", texto)
    return base / "M/definition"


def relatorio(base, visuais, encoding="utf-8", pasta="R", pagina_json=None):
    pagina = base / pasta / "definition/pages" / ("p" * 20)
    escrever(pagina / "page.json", json.dumps(pagina_json or {"displayName": "Página 1"}, ensure_ascii=False), encoding)
    for i, v in enumerate(visuais):
        nome = f"{i:020d}"
        escrever(pagina / "visuals" / nome / "visual.json",
                 json.dumps(dict(v, name=nome), ensure_ascii=False), encoding)
    return base / pasta / "definition"


def foto(base):
    saida = {}
    for pasta, _, arquivos in os.walk(real(base)):
        for a in arquivos:
            with open(os.path.join(pasta, a), "rb") as f:
                saida[os.path.join(pasta, a)] = f.read()
    return saida


VENDAS = "table Vendas\n\n\tcolumn Data\n\t\tsourceColumn: Data\n\n\tmeasure Faturado = 1\n\t\tformatString: #,0\n"
MEDIDAS = "table Medidas\n\n\tmeasure Total = 1\n\t\tformatString: #,0\n"
SVG = ("table Arte\n\n\tmeasure Cena = \"data:image/svg+xml;utf8,<svg></svg>\"\n"
       "\t\tformatString: @\n\t\tdataCategory: ImageUrl\n")


def visual_com_medida():
    """Visual que usa Medidas[Total] na projeção e num filtro por apelido (`From`/`Source`)."""
    direto = campo("Medidas", "Total", "Measure")
    filtro = {"From": [{"Name": "m", "Entity": "Medidas", "Type": 0}],
              "Where": [{"Condition": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}},
                                                   "Property": "Total"}}}]}
    return visual("tableEx", {"Values": {"projections": [direto]}},
                  extra={"filterConfig": {"filters": [{"field": direto["field"], "filter": filtro}]}})


def projeto_para_mover(base, visuais=None):
    m = modelo(base, {"Medidas": MEDIDAS, "Vendas": VENDAS})
    r = relatorio(base, visuais or [visual_com_medida()])
    mapa = base / "mapa.json"
    escrever(mapa, json.dumps({"medidas": {"Total": "Vendas"}}))
    return m, r, mapa


def conferir_mudanca(nome, m, r, mapa):
    codigo, texto = rodar("mover_medidas.py", m, r, mapa, "--aplicar")
    v = json.loads(ler(r / "pages" / ("p" * 20) / "visuals" / f"{0:020d}" / "visual.json"))
    filtro = v["filterConfig"]["filters"][0]["filter"]
    apelido = filtro["Where"][0]["Condition"]["Measure"]["Expression"]["SourceRef"]["Source"]
    entidades = {f["Name"]: f["Entity"] for f in filtro["From"]}
    direto = v["visual"]["query"]["queryState"]["Values"]["projections"][0]
    conferir(nome, codigo == 0 and entidades.get(apelido) == "Vendas"
             and direto["field"]["Measure"]["Expression"]["SourceRef"]["Entity"] == "Vendas"
             and direto["queryRef"] == "Vendas.Total"
             and "measure Total" in ler(m / "tables/Vendas.tmdl")
             and not os.path.exists(real(m / "tables/Medidas.tmdl")), f"saída {codigo}\n{texto}")


def testar(T):
    inexistente = T / "nao-existe"

    # ---------- leitura básica ----------
    base = T / "basico"
    m = modelo(base, {"Vendas": VENDAS})
    bom_ = relatorio(base, [visual("tableEx", {"Values": {"projections": [campo("Vendas", "Data")]}})])
    caso("vínculos: campo existente passa", "check_visual_bindings.py", [m, bom_], 0, ["1 referência"])
    ruim = relatorio(base, [visual("tableEx", {"Values": {"projections": [campo("Vendas", "Sumiu")]}})], pasta="Q")
    caso("vínculos: campo quebrado reprova", "check_visual_bindings.py", [m, ruim], 1, ["Sumiu"])
    caso("vínculos: pasta inexistente reprova", "check_visual_bindings.py", [m, inexistente], 2)
    limpo = relatorio(base, [visual()], pasta="L")
    caso("auditoria: relatório limpo passa", "auditar_visuais.py", [limpo], 0, ["1 páginas", "0 pendência"])

    # ---------- não aprovar o que não leu ----------
    caso("auditoria: pasta inexistente reprova", "auditar_visuais.py", [inexistente], 2, nao_tem=["0 pendência"])
    colchetes = relatorio(T / "projeto [v2]", [visual()])
    caso("auditoria: caminho com colchetes é lido", "auditar_visuais.py", [colchetes], 0, ["1 páginas"])
    caso("extração: pasta de relatório inexistente reprova", "extrair_modelo.py", [m, inexistente], 2)
    orfa = relatorio(T / "orfa", [visual()])
    escrever(orfa / "pages" / ("p" * 20) / "visuals/sem-visual/mobile.json", "{}")
    for script, args in (("check_visual_bindings.py", [m, orfa]), ("auditar_visuais.py", [orfa]),
                         ("extrair_modelo.py", [m, orfa])):
        caso(f"{script}: pasta de visual sem visual.json reprova", script, args, 2, ["sem-visual"])

    # ---------- visual sem campo e BOM ----------
    casos = [
        ("segmentação sem campo vira pendência", visual("slicer", sem_consulta=True), 1, "segmentação sem campo"),
        ("cartão largo sem campo vira pendência", visual("cardVisual", largura=1600, sem_consulta=True), 1,
         "cartão largo sem campo"),
        ("cartão largo com papel vazio vira pendência", visual("cardVisual", {"Data": {}}, largura=1600), 1,
         "cartão largo sem campo"),
        ("papel sem projeções não derruba", visual("lineChart", {"Y": {}}), 0, "0 pendência"),
    ]
    for i, (nome, v, saida, texto) in enumerate(casos):
        caso(f"auditoria: {nome}", "auditar_visuais.py", [relatorio(T / f"campo{i}", [v])], saida, [texto])
    com_bom = relatorio(T / "bom", [visual()], encoding="utf-8-sig")
    caso("auditoria: JSON com BOM é acusado (o Desktop recusa)", "auditar_visuais.py", [com_bom], 1, ["JSON gravado com BOM"])

    # ---------- mover medidas ----------
    m, r, mapa = projeto_para_mover(T / "mover")
    conferir_mudanca("mover: projeção e filtro por apelido acompanham a medida", m, r, mapa)
    for nome, preparar in (("relatório inexistente", lambda b, r: inexistente),
                           ("pasta de visual sem visual.json",
                            lambda b, r: (escrever(r / "pages" / ("p" * 20) / "visuals/sem-visual/mobile.json", "{}"), r)[1])):
        base = T / f"mover {nome}"
        m, r, mapa = projeto_para_mover(base)
        alvo = preparar(base, r)
        antes = foto(base)
        codigo, texto = rodar("mover_medidas.py", m, alvo, mapa, "--aplicar")
        conferir(f"mover: {nome} aborta sem gravar", codigo != 0 and foto(base) == antes and "Traceback" not in texto,
                 f"saída {codigo}\n{texto}")

    # o Desktop não carrega medida com o nome de uma coluna da mesma tabela (sem diferenciar caixa)
    for modo, nome in (([], "no ensaio"), (["--aplicar"], "na aplicação")):
        base = T / f"colisao {nome}"
        m, r, mapa = projeto_para_mover(base)
        escrever(m / "tables/Vendas.tmdl", VENDAS + "\n\tcolumn total\n\t\tsourceColumn: total\n")
        antes = foto(base)
        codigo, texto = rodar("mover_medidas.py", m, r, mapa, *modo)
        conferir(f"mover: medida com nome de coluna do destino é recusada {nome}",
                 codigo == 1 and "Vendas[Total]" in texto and foto(base) == antes and "Traceback" not in texto,
                 f"saída {codigo}\n{texto}")

    # ---------- saída redirecionada no Windows (cp1252) ----------
    cp1252 = dict(ENV, PYTHONIOENCODING="cp1252")  # reproduz o console redirecionado em qualquer sistema
    base = T / "codificacao"
    m = modelo(base, {"Vendas": VENDAS + "\n\tmeasure 'Δ Faturado ✔️' = 0\n"})
    r = relatorio(base, [visual("tableEx", {"Values": {"projections": [campo("Vendas", "Data")]}})])
    ruim = relatorio(base, [visual("tableEx", {"Values": {"projections": [campo("Vendas", "Δ sumiu")]}})], pasta="Q")
    for nome, alvo, saida, texto in (("passa", r, 0, "1 referência"), ("reprova", ruim, 1, "Δ sumiu")):
        codigo, obtido = rodar("check_visual_bindings.py", m, alvo, env=cp1252)
        conferir(f"cp1252: vínculos {nome} sem erro de codificação",
                 codigo == saida and texto in obtido and "Traceback" not in obtido, f"saída {codigo}\n{obtido}")
    codigo, obtido = rodar("extrair_modelo.py", m, r, env=cp1252)
    conferir("cp1252: extração para a saída padrão grava UTF-8",
             codigo == 0 and "Δ Faturado ✔️" in obtido and "Traceback" not in obtido, f"saída {codigo}\n{obtido}")
    destino = base / "modelo.json"
    codigo, obtido = rodar("extrair_modelo.py", m, r, "--saida", destino, env=cp1252)
    medidas = ([x["nome"] for t in json.loads(ler(destino))["tabelas"] for x in t["medidas"]]
               if destino.is_file() and destino.read_bytes()[:1] == b"{" else [])
    conferir("extração: --saida grava o arquivo em UTF-8", codigo == 0 and "Δ Faturado ✔️" in medidas,
             f"saída {codigo}\n{obtido}")
    destino = base / "nao-criar.json"
    codigo, obtido = rodar("extrair_modelo.py", m, inexistente, "--saida", destino)
    conferir("extração: --saida não cria arquivo quando reprova", codigo == 2 and not destino.exists(),
             f"saída {codigo}\n{obtido}")

    # ---------- caminho com 260 caracteres ou mais ----------
    fundo = T / "fundo"
    while len(str(fundo)) < 270:
        fundo = fundo / ("d" * 40)
    m = modelo(fundo, {"Vendas": VENDAS, "Arte": SVG})
    r = relatorio(fundo, [visual("image", {"Data": {"projections": [campo("Arte", "Cena", "Measure")]}}, alt=False)])
    caso("caminho longo: vínculos lê o visual", "check_visual_bindings.py", [m, r], 0, ["1 referência"], ["?\\"])
    caso("caminho longo: auditoria lê o visual", "auditar_visuais.py", [r], 1, ["sem texto alternativo"])
    caso("caminho longo: SVG lê medida e visual", "checar_svg.py", [m, r], 1, ["sem-alt", "1 medida"])
    caso("caminho longo: medidas lê o TMDL", "checar_medidas.py", [m], 0, ["2 medidas"])
    caso("caminho longo: extração traz o visual", "extrair_modelo.py", [m, r], 0, ["'Arte'[Cena]"])
    m, r, mapa = projeto_para_mover(T / "mover fundo" / ("d" * 120) / ("e" * 120))
    conferir_mudanca("caminho longo: mover atualiza o visual", m, r, mapa)

    # só o visual.json passa de 260: o caso em que o relatório ficava para trás
    base = T / "meio"
    sufixo = len(str(pathlib.Path("R/definition/pages") / ("p" * 20) / "visuals" / ("0" * 20) / "visual.json")) + 1
    falta = 270 - sufixo - len(str(base))
    if falta > 1:
        base = base / ("m" * (falta - 1))
    m, r, mapa = projeto_para_mover(base)
    conferir_mudanca("caminho longo: mover com só o visual acima do limite", m, r, mapa)


def testar_padrao_visual(T):
    """Regras da casa que já escaparam da auditoria: um caso que reprova e um que passa para cada uma."""
    n = 0

    def auditar(nome, v, tem=(), nao_tem=(), saida=1, pagina_json=None):
        nonlocal n
        n += 1
        caso(f"padrão: {nome}", "auditar_visuais.py",
             [relatorio(T / f"padrao{n}", [v], pagina_json=pagina_json)], saida, tem, nao_tem)

    def com_titulos(v, **grupos):
        for grupo, props in grupos.items():
            v["visual"]["visualContainerObjects"][grupo] = [{"properties": props}]
        return v

    medidas = {"Data": {"projections": [campo("Vendas", f"M{i}", "Measure") for i in range(3)]}}

    # cartão largo: sem subtítulo
    msg = "cartão largo com subtítulo"
    auditar("cartão largo com subtítulo reprova",
            com_titulos(visual("cardVisual", medidas, largura=1528), subTitle={"show": lit("true"), "text": lit("'frase'")}),
            tem=[msg])
    auditar("subtítulo ligado e sem texto não é acusado",
            com_titulos(visual("cardVisual", medidas, largura=1528), subTitle={"show": lit("true")}), nao_tem=[msg])
    auditar("subtítulo desligado não é acusado",
            com_titulos(visual("cardVisual", medidas, largura=1528), subTitle={"show": lit("false"), "text": lit("'x'")}),
            nao_tem=[msg])

    # dicionário na página Sobre
    def dicionario(x, y, w, h):
        v = visual("tableEx", {"Values": {"projections": [campo("Dicionário", "Campo/Medida")]}})
        v["position"] = {"x": x, "y": y, "width": w, "height": h}
        v["visual"]["objects"]["columnHeaders"] = [{"properties": {"columnAdjustment": lit("'growToFit'"), "backColor": {}}}]
        v["visual"]["visualContainerObjects"].update({k: [{"properties": {"show": lit("false")}}] for k in ("background", "border")})
        v["visual"]["visualContainerObjects"]["padding"] = [{"properties": {k: lit("8D") for k in ("top", "bottom", "left", "right")}}]
        return com_titulos(v, stylePreset={"name": lit("'BoldHeader'")}, title={"show": lit("false")})

    sobre = {"displayName": "Sobre"}
    msg = "dicionário fora do nicho"
    auditar("dicionário fora do nicho reprova", dicionario(680, 672, 560, 256), tem=[msg], pagina_json=sobre)
    auditar("dicionário no nicho passa, sem perguntar pelo título", dicionario(656, 592, 608, 376),
            tem=["0 pendência"], nao_tem=[msg, "[decidir] tabela"], saida=0, pagina_json=sobre)
    # dicionário numa tabela de outro nome: continua reconhecido pela Sobre, e o nome é acusado
    def outro_nome(*caixa):
        v = dicionario(*caixa)
        v["visual"]["query"]["queryState"] = {"Values": {"projections": [campo("Glossario", "Campo")]}}
        return v

    fora_do_padrao = "tabela do dicionário fora do nome padrão"
    auditar("dicionário com outro nome e fora do nicho reprova", outro_nome(680, 672, 560, 256),
            tem=[msg, fora_do_padrao], nao_tem=["[decidir] tabela/matriz sem título"], pagina_json=sobre)
    auditar("dicionário com outro nome no nicho acusa só o nome", outro_nome(656, 592, 608, 376),
            tem=[fora_do_padrao], nao_tem=[msg], pagina_json=sobre)
    auditar("tabela de outro nome fora da Sobre não é dicionário", outro_nome(680, 672, 560, 256),
            nao_tem=[msg, fora_do_padrao], saida=0)
    topo = "[decidir] dicionário na posição do fundo antigo"
    auditar("posição do fundo antigo: passa e pergunta", dicionario(656, 656, 608, 312),
            tem=["0 pendência", topo], nao_tem=[msg], saida=0, pagina_json=sobre)
    auditar("posição padrão não é perguntada", dicionario(656, 592, 608, 376),
            nao_tem=[topo], saida=0, pagina_json=sobre)
    for nome, caixa in (("base errada", (656, 592, 608, 312)), ("largura errada", (656, 656, 560, 312)),
                        ("topo abaixo do padrão", (656, 700, 608, 268))):
        auditar(f"dicionário com {nome} reprova", dicionario(*caixa), tem=[msg], pagina_json=sobre)
    auditar("dicionário no nicho da Sobre com Feito com passa", dicionario(568, 592, 784, 376), nao_tem=[msg], saida=0, pagina_json=sobre)
    auditar("posição de um nicho com a largura do outro reprova", dicionario(568, 592, 608, 376), tem=[msg], pagina_json=sobre)
    # posicionar_dicionario.py: a mesma conta do auditor
    def larg(v, soma):
        v["visual"]["objects"]["columnWidth"] = [{"properties": {"value": lit(f"{soma}D")}, "selector": {"metadata": "Dicionário.Campo/Medida"}}]
        return v

    auditar("colunas do dicionário mais largas que a tabela reprovam", larg(dicionario(656, 592, 608, 376), 583),
            tem=["mais largas que a tabela"], pagina_json=sobre)
    auditar("colunas do dicionário que cabem passam", larg(dicionario(656, 592, 608, 376), 580),
            nao_tem=["mais largas que a tabela"], saida=0, pagina_json=sobre)
    for k, (nome, card, feito, caixa) in enumerate((
            ("sem layout, Sobre padrão", None, [], (656, 592, 608, 376)),
            ("sem layout, com Feito com", None, ["--feito-com"], (568, 592, 784, 376)),
            ("cartão do fundo padrão", (648, 512, 624, 464), [], (656, 592, 608, 376)),
            ("cartão do fundo com Feito com", (560, 512, 800, 464), [], (568, 592, 784, 376)),
            ("cartão do fundo antigo", (648, 576, 624, 400), [], (656, 656, 608, 312)))):
        base = T / f"posdic{k}"
        definicao = relatorio(base, [larg(dicionario(680, 672, 560, 256), 400)], pagina_json=sobre)
        escrever(base / "R/StaticResources/RegisteredResources/Sobre.png", "PNG")
        if card:
            escrever(base / "BB/X - Sobre.png", "PNG")
            escrever(base / "BB/X - layout.json", json.dumps({"pages": [{"type": "sobre", "png": "X - Sobre.png", "slots": [
                {"kind": "aboutCard", "role": "dicionario", **dict(zip("xywh", card))},
                {"kind": "dictionaryTable", "x": 680, "y": 672, "w": 560, "h": 256}]}]}))
        caso(f"posicionar: {nome}: só mostra", "posicionar_dicionario.py", [definicao, *feito], 1, [str(caixa), "Nada foi gravado"])
        caso(f"posicionar: {nome}: grava", "posicionar_dicionario.py", [definicao, "--aplicar", *feito], 0, [str(caixa), "Gravado"])
        caso(f"posicionar: {nome}: rodar de novo não muda", "posicionar_dicionario.py", [definicao, "--aplicar", *feito], 0, ["no lugar"])
        caso(f"posicionar: {nome}: o auditor aprova", "auditar_visuais.py", [definicao], 0, ["0 pendência"], [msg, "mais largas"])
    vazio_ = relatorio(T / "posdic_criar", [], pagina_json=sobre)
    caso("posicionar: Sobre sem a tabela avisa", "posicionar_dicionario.py", [vazio_], 1, ["--criar"])
    caso("posicionar: --criar monta a tabela", "posicionar_dicionario.py", [vazio_, "--criar"], 0, ["(656, 592, 608, 376)", "Gravado"])
    caso("posicionar: a tabela criada passa no auditor", "auditar_visuais.py", [vazio_], 0, ["0 pendência"], [msg])
    caso("posicionar: larguras que não cabem são recusadas", "posicionar_dicionario.py", [vazio_, "--aplicar", "--larguras",
         "Campo/Medida=300,Tipo de Dados=80,Tipo=66,Descrição=188,Tabela=68"], 2, ["rolagem lateral", "Nada mudou"])
    caso("posicionar: larguras escolhidas que cabem", "posicionar_dicionario.py", [vazio_, "--aplicar", "--larguras",
         "Campo/Medida=170,Tipo de Dados=80,Tipo=66,Descrição=168,Tabela=68"], 0, ["Gravado"])
    # largura já escolhida fica; só a que falta é completada
    sys.path.insert(0, str(SCRIPTS))
    import posicionar_dicionario as posdic
    parcial = json.loads(posdic.MOLDE.read_text(encoding="utf-8"))
    grupo = [e for e in parcial["visual"]["objects"]["columnWidth"] if e["selector"]["metadata"] != "Dicionário.Campo/Medida"]
    grupo[-1]["properties"]["value"] = lit("90D")
    parcial["visual"]["objects"]["columnWidth"] = grupo
    larguras = posdic.larguras_de(posdic.ajustar(parcial, posdic.PADRAO)["visual"])[1]
    conferir("posicionar: completa a largura que falta e mantém as escolhidas",
             larguras["Dicionário.Campo/Medida"] == 150 and larguras["Dicionário.Tabela"] == 90, str(larguras))
    # topo lido do layout.json da coleção cujo fundo da Sobre está registrado no relatório
    for nome, fundo, y, tem, nao_tem in (
            ("cartão do layout.json: topo certo não é perguntado", "PNG", 592, ["0 pendência"], [topo, msg]),
            ("cartão do layout.json: topo errado é perguntado com o número", "PNG", 656, [msg, "certo: (656, 592, 608, 376)"], [topo]),
            ("layout.json de outro fundo é ignorado", "outro", 592, ["0 pendência"], [msg]),
            ("layout.json de outro fundo não resolve o topo antigo", "outro", 656, [topo], [msg])):
        n += 1
        base = T / f"layout{n}"
        definicao = relatorio(base, [dicionario(656, y, 608, 968 - y)], pagina_json=sobre)
        escrever(base / "R/StaticResources/RegisteredResources/Sobre.png", "PNG")
        escrever(base / "Background Builder/v1/X - Sobre.png", fundo)
        escrever(base / "Background Builder/v1/X - layout.json", json.dumps({"pages": [{"type": "sobre", "png": "X - Sobre.png",
                 "slots": [{"role": "dicionario", "x": 648, "y": 512, "w": 624, "h": 464}]}]}))
        caso(f"padrão: {nome}", "auditar_visuais.py", [definicao], 1 if msg in tem else 0, tem, nao_tem)
    auditar("dicionário com título próprio reprova",
            com_titulos(dicionario(656, 656, 608, 312), title={"show": lit("true"), "text": lit("'Dicionário'")}),
            tem=["dicionário com título próprio"], pagina_json=sobre)

    # cartão da Dica com um bloco por medida
    def cartao_dica(layout):
        v = visual("cardVisual", medidas)
        v["visual"]["objects"]["layout"] = [{"properties": {k: lit(x) for k, x in layout.items()}}]
        return v

    dica = {"displayName": "Dica", "type": "Tooltip"}
    msg = "cartão de Dica sem um bloco por medida"
    auditar("Dica sem maxTiles e colunas reprova", cartao_dica({}), tem=[msg], pagina_json=dica)
    fora = "cartão de Dica fora da disposição em Grade"
    for nome, layout in (("em linha", {"maxTiles": "3L", "columnCount": "3L", "rowCount": "1L"}),
                         ("em coluna", {"maxTiles": "3L", "columnCount": "1L", "rowCount": "3L"})):
        auditar(f"Dica em Grade {nome} não é acusada", cartao_dica({"orientation": "0D", **layout}),
                nao_tem=[msg, fora], pagina_json=dica)
        auditar(f"Dica {nome} sem Grade reprova", cartao_dica(layout), tem=[fora], nao_tem=[msg], pagina_json=dica)

    # comparativo com o ano anterior no modelo
    def tabela_tmdl(formato, pasta_av, pasta):
        texto = "table Vendas\n\n\tcolumn Data\n\t\tsourceColumn: Data\n"
        for sufixo, destino in (("AV", pasta_av), ("AA", pasta), ("Δ%", pasta)):
            texto += f"\n\tmeasure 'Faturado ({sufixo})' = 1\n\t\tdisplayFolder: {destino}\n"
            texto += f"\t\tformatString: {formato if sufixo == 'Δ%' else '#,0'}\n"
        return texto

    certo = "#,0.00%;(#,0.00%);#,0.00%"
    for nome, args, saida, tem in (
        ("família certa passa", (certo, "Faturado Δ", "Faturado Δ"), 0, ["0 desvio"]),
        ("pasta aninhada passa", (certo, "Vendas\\Faturado Δ", "Vendas\\Faturado Δ"), 0, ["0 desvio"]),
        ("Δ% em outro formato reprova", ("+0.0%;-0.0%;0.0%", "Faturado Δ", "Faturado Δ"), 1, ["formato do (Δ%)"]),
        ("(AV) fora da pasta reprova", (certo, "Faturado", "Faturado Δ"), 1, ["fora da pasta", "Faturado (AV)"]),
    ):
        m = modelo(T / f"familia {nome}", {"Vendas": tabela_tmdl(*args)})
        caso(f"padrão: {nome}", "checar_medidas.py", [m], saida, tem)

    # casas decimais: uma casa só em percentual, pp e valor abreviado (mil, mi, bi)
    def casas(nome, medidas, saida, tem, coluna=""):
        texto = "table Vendas\n\n\tcolumn Data\n\t\tsourceColumn: Data\n" + coluna
        for i, (expressao, formato) in enumerate(medidas):
            texto += f"\n\tmeasure M{i} = {expressao}\n" + f"\t\tformatString: {formato or '@'}\n"
        m = modelo(T / f"casas {nome}", {"Vendas": texto})
        caso(f"casas: {nome}", "checar_medidas.py", [m], saida, tem)

    limpo = ["0 formato(s) com uma casa", "0 a conferir"]
    casas("moeda, dias e múltiplo com uma casa reprovam",
          [("1", '"US$" #,0.0'), ("1", "#,0.0"), ("1", '0.0"×"')], 1, ["3 formato(s) com uma casa"])
    casas("coluna com uma casa reprova", [], 1, ["1 formato(s) com uma casa", "Peso"],
          coluna="\n\tcolumn Peso\n\t\tformatString: 0.0\n\t\tsourceColumn: Peso\n")
    casas("percentual, pp, abreviado e outras casas passam",
          [("1", "0.0%;-0.0%;0.0%"), ("1", '+0.0" pp";-0.0" pp";0.0" pp"'), ("1", "#,0.00"), ("1", "#,0"),
           ("1", '#,0,.0" mil"'), ("1", '#,0,,.0" mi"'), ("1", '0.00"×"')], 0, limpo)
    casas("texto em moeda com uma casa reprova",
          [('"US$ " & FORMAT ( [x], "0.0", "pt-BR" )', "")], 1, ["1 formato(s) com uma casa", "M0"])
    casas("múltiplo em texto com uma casa reprova",
          [('FORMAT ( [x], "0.0", "pt-BR" ) & "× a margem"', "")], 1, ["1 formato(s) com uma casa"])
    casas("texto com unidade permitida e coordenada de SVG passam",
          [('FORMAT ( [x], "0.0", "pt-BR" ) & " pp."', ""), ('FORMAT ( [x] * 100, "0.0" ) & "%25"', ""),
           ('FORMAT ( [x] / 1000000, "0.0" ) & " mi"', ""), ('"x=" & FORMAT ( [x], "0.0", "en-US" )', ""),
           ('SUBSTITUTE ( FORMAT ( [x], "0.0" ), ",", "." )', ""),
           ('1 -- FORMAT ( [x], "0.0" )', "")], 0, limpo)
    casas("unidade desconhecida só pede conferência",
          [('FORMAT ( [x], "0.0", "pt-BR" ) & " min"', "")], 0, ["0 formato(s) com uma casa", "1 a conferir"])

    # toda medida com formato: texto leva @
    cabeca = "table Vendas\n\n\tcolumn Data\n\t\tsourceColumn: Data\n"
    for nome, medida, saida, tem in (
        ("texto sem formato reprova", "\n\tmeasure Rotulo = \"a\"\n", 1, ["1 medida(s) sem formatString", "Rotulo"]),
        ("oculta sem formato passa", "\n\tmeasure Apoio = 1\n\t\tisHidden\n", 0, ["0 medida(s) sem formatString"]),
        ("texto com @ passa", "\n\tmeasure Rotulo = \"a\"\n\t\tformatString: @\n", 0, ["0 medida(s) sem formatString"]),
        ("formato dinâmico passa", "\n\tmeasure Valor = 1\n\n\t\tformatStringDefinition = \"#,0\"\n", 0,
         ["0 medida(s) sem formatString"]),
        ("formato dinâmico em várias linhas passa",
         "\n\tmeasure Valor =\n\t\t\tSUM ( Vendas[Data] )\n\t\tformatStringDefinition =\n\t\t\t\t\"#,0\"\n", 0,
         ["0 medida(s) sem formatString"]),
    ):
        m = modelo(T / f"formato {nome}", {"Vendas": cabeca + medida})
        caso(f"formato: {nome}", "checar_medidas.py", [m], saida, tem)
    apoio = "table Apoio\n\tisHidden\n\n\tcolumn Data\n\t\tsourceColumn: Data\n\n\tmeasure Rotulo = \"a\"\n"
    m = modelo(T / "formato tabela oculta", {"Apoio": apoio})
    caso("formato: medida de tabela oculta passa", "checar_medidas.py", [m], 0, ["0 medida(s) sem formatString"])

    # até 6 campos por visual (regra 7.8)
    msg = "visual com mais de 6 campos"

    def com_campos(n, tipo="lineChart"):
        v = visual(tipo, {"Y": {"projections": [campo("Vendas", f"M{i}", "Measure") for i in range(n)]}})
        v["visual"]["objects"] = {"valueAxis": [{"properties": {"labelDisplayUnits": lit("1D")}}]}
        return v

    auditar("7 campos viram pergunta", com_campos(7), tem=["0 pendência", "[decidir] " + msg, "7 campos"], saida=0)
    auditar("6 campos passam", com_campos(6), tem=["0 pendência"], nao_tem=[msg], saida=0)
    dois_papeis = com_campos(5)
    dois_papeis["visual"]["query"]["queryState"]["Tooltips"] = {
        "projections": [campo("Vendas", "T1", "Measure"), campo("Vendas", "T2", "Measure")]}
    auditar("campos de dica de ferramenta contam", dois_papeis, tem=[msg, "7 campos"], saida=0)


def testar_cartao_cores_svg(T):
    """Cartão sem recuo, cores de série repetidas e SVG que sai preto."""
    def props(**p):
        return [{"properties": p}]

    medidas = {"Data": {"projections": [campo("Vendas", f"M{i}", "Measure") for i in range(2)]}}
    recuo = props(top=lit("14D"), bottom=lit("16D"), left=lit("16D"), right=lit("16D"))
    ligado = props(show=lit("true"))

    def cartao(completo=False, titulo=True, largura=600):
        v = visual("cardVisual", medidas, largura=largura)
        c = v["visual"]["visualContainerObjects"]
        if titulo:
            c["title"] = props(show=lit("true"), text=lit("'Resumo'"))
        if completo:
            c.update(padding=recuo, background=ligado, border=ligado)
            v["visual"]["objects"]["layout"] = props(cellPadding=lit("16L"))
        return v

    msg = "cartão com título sem"
    for i, (nome, v, tem, nao_tem) in enumerate((
            ("cartão com título só com o preenchimento interno reprova", cartao(), [msg + " recuo", msg + " tela de fundo", msg + " fronteira", "cellPadding"], []),
            ("cartão com título completo passa", cartao(completo=True), [], [msg]),
            ("cartão sem título não é acusado", cartao(titulo=False), [], [msg]),
            ("cartão estreito sobre a arte não é acusado", cartao(largura=300), [], [msg]))):
        caso(f"devolutiva: {nome}", "auditar_visuais.py", [relatorio(T / f"cartao{i}", [v])], 1 if tem else 0, tem, nao_tem)
    modelo_cartao = json.loads(ler(SCRIPTS.parents[1] / "powerbi-visuais/references/modelos/cartao-grandes-numeros.json"))
    caso("devolutiva: o modelo de Grandes Números passa na regra do cartão", "auditar_visuais.py",
         [relatorio(T / "cartao_modelo", [modelo_cartao])], 1, [], [msg])

    definicao = relatorio(T / "cartao_tema", [cartao()])
    escrever(definicao / "report.json", json.dumps({
        "settings": {"useStylableVisualContainerHeader": True},
        "themeCollection": {"customTheme": {"name": "tema.json"}}}))
    escrever(definicao.parent / "StaticResources/RegisteredResources/tema.json", json.dumps({"visualStyles": {"cardVisual": {"*": {
        "background": [{"show": True}], "border": [{"show": True}], "padding": [{"top": 14}]}}}}))
    caso("devolutiva: tema que estiliza o cardVisual dispensa gravar no visual", "auditar_visuais.py", [definicao], 1,
         ["cellPadding"], [msg + " recuo", msg + " tela de fundo", msg + " fronteira"])

    repetidas = "cores repetidas no tema"
    for i, (nome, cores, tem, nao_tem) in enumerate((
            ("tema com duas posições na mesma cor pergunta", ["#112233", "#445566", "#112233"], ["[decidir] " + repetidas], []),
            ("tema com cores distintas não pergunta", ["#112233", "#445566", "#778899"], [], [repetidas]))):
        definicao = relatorio(T / f"cores{i}", [visual()])
        escrever(definicao / "report.json", json.dumps({
            "settings": {"useStylableVisualContainerHeader": True},
            "themeCollection": {"customTheme": {"name": "tema.json"}}}))
        escrever(definicao.parent / "StaticResources/RegisteredResources/tema.json", json.dumps({"dataColors": cores}))
        caso(f"devolutiva: {nome}", "auditar_visuais.py", [definicao], 0, tem, nao_tem)

    preto = "medida SVG com % cru"
    for i, (nome, formato, tem, nao_tem) in enumerate((
            ("% cru no SVG reprova na auditoria", 'FORMAT ( 0.5, "0%" )', [preto], []),
            ("% escapado no SVG passa", 'SUBSTITUTE ( FORMAT ( 0.5, "0%" ), "%", "%25" )', [], [preto]),
            ("% de UNICHAR(37) no SVG reprova", 'UNICHAR ( 37 ) & " dos casos"', [preto], []),
            ("UNICHAR(37) trocado por UNICHAR(37) e 25 passa",
             'SUBSTITUTE ( UNICHAR ( 37 ) & " dos casos", UNICHAR ( 37 ), UNICHAR ( 37 ) & "25" )', [], [preto]),
            ("UNICHAR(37) seguido de 25 passa", 'UNICHAR ( 37 ) & "25" & " dos casos"', [], [preto]))):
        definicao = relatorio(T / f"svg{i}", [visual()])
        escrever(T / f"svg{i}" / "M.SemanticModel/definition/tables/T.tmdl",
                 "table T\n\n\tmeasure Cena = \"data:image/svg+xml;utf8,<svg><text>\" & " + formato
                 + " & \"</text></svg>\"\n\t\tdataCategory: ImageUrl\n")
        caso(f"devolutiva: {nome}", "auditar_visuais.py", [definicao], 1 if tem else 0, tem, nao_tem)


def testar_pares_e_cena(T):
    """Pares com o mesmo tamanho, linhas abaixo do cartão largo e cena no tamanho do espaço (revisão do 12, 23/12)."""
    def bloco(x, y, w, h, tipo="clusteredBarChart"):
        v = visual(tipo)
        v["position"] = {"x": x, "y": y, "width": w, "height": h}
        return v

    def cartao_largo(titulo):
        v = visual("cardVisual", {"Data": {"projections": [campo("Vendas", "Faturado", "Measure")]}}, largura=1888)
        v["position"].update(x=16, y=128, height=160)
        if titulo:
            v["visual"]["visualContainerObjects"]["title"] = [{"properties": {"show": lit("true"), "text": lit("'Indicadores'")}}]
        return v

    def com_icone(altura, posicao, area):
        v = cartao_largo(True)
        v["position"]["height"] = altura
        v["visual"]["objects"]["image"] = [{"properties": {"show": lit("true"), "position": lit("'%s'" % posicao), "imageAreaSize": lit("%dL" % area)},
                                            "selector": {"metadata": "Vendas.Faturado"}}]
        return v

    altura_errada, tamanho_errado = "cartão largo com altura fora do padrão", "ícone do cartão fora de"
    par = "visuais vizinhos com tamanho diferente"
    linhas = "linhas abaixo do cartão largo na ordem errada"
    sem_titulo = "cartão largo sem título"
    pagina = {"displayName": "Visão Geral"}
    casos = (
        ("par lado a lado com alturas diferentes pergunta", [bloco(376, 672, 752, 360), bloco(1144, 672, 760, 392)], [par], []),
        ("par com a folga da grade (456 e 464) passa", [bloco(376, 128, 752, 456), bloco(1144, 128, 760, 464)], [], [par]),
        ("par empilhado com larguras diferentes pergunta", [bloco(376, 128, 784, 328), bloco(376, 472, 728, 328)], [par], []),
        ("par empilhado com a mesma largura passa", [bloco(376, 128, 752, 328), bloco(376, 472, 752, 328)], [], [par]),
        ("cartões de KPI de alturas diferentes não contam", [bloco(376, 128, 368, 184, "kpi"), bloco(760, 128, 368, 160, "kpi")], [], [par]),
        ("linhas 376 em cima e 368 embaixo reprova",
         [cartao_largo(True), bloco(16, 304, 936, 376), bloco(968, 304, 936, 376), bloco(16, 696, 936, 368), bloco(968, 696, 936, 368)],
         [linhas], []),
        ("linhas 368 em cima e 376 embaixo passa",
         [cartao_largo(True), bloco(16, 304, 936, 368), bloco(968, 304, 936, 368), bloco(16, 688, 936, 376), bloco(968, 688, 936, 376)],
         [], [linhas, par]),
        ("cartão largo sem título reprova", [cartao_largo(False)], [sem_titulo], []),
        ("cartão largo com título passa", [cartao_largo(True)], [], [sem_titulo]),
        # um bloco de 1856 px: 3% = 56 px, 4% = 74 px, 5% = 93 px
        ("ícone acima do valor com 240 passa", [com_icone(240, "Top", 4)], [], [altura_errada, tamanho_errado]),
        ("ícone acima do valor com 160 reprova", [com_icone(160, "Top", 4)], [altura_errada], []),
        ("ícone acima do valor grande demais reprova", [com_icone(240, "Top", 5)], [tamanho_errado], []),
        ("ícone ao lado com 240 sem referência reprova", [com_icone(240, "Right", 3)], [altura_errada], [tamanho_errado]),
        ("ícone ao lado de 74 px reprova", [com_icone(160, "Right", 4)], [tamanho_errado], [altura_errada]),
    )
    for i, (nome, visuais, tem, nao_tem) in enumerate(casos):
        # cartão e KPI de teste trazem outras pendências fixas (ícone, unidade): o que se confere aqui é a mensagem
        fixas = any(v["visual"]["visualType"] in ("cardVisual", "kpi") for v in visuais) or linhas in tem
        caso(f"pares: {nome}", "auditar_visuais.py", [relatorio(T / f"par{i}", visuais, pagina_json=pagina)], 1 if fixas else 0,
             tem, nao_tem)

    desenho = ("table Arte\n\n\tmeasure Cena = \"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' "
               "width='752' height='392' viewBox='0 0 752 392'></svg>\"\n\t\tformatString: @\n\t\tdataCategory: ImageUrl\n")
    for i, (nome, l, a, codigo, tem) in enumerate((("cena do tamanho do visual passa", 752, 392, 0, []),
                                                    ("cena menor que o visual reprova", 728, 360, 1, ["tamanho-cena", "752x392"]))):
        base = T / f"cena{i}"
        m = modelo(base, {"Arte": desenho})
        v = visual("image", {"Data": {"projections": [campo("Arte", "Cena", "Measure")]}}, largura=l)
        v["position"]["height"] = a
        r = relatorio(base, [v])
        caso(f"cena: {nome}", "checar_svg.py", [m, r], codigo, tem, [] if tem else ["tamanho-cena"])


def testar_vaos(T):
    """Grade de 8 certa com vão errado entre visuais vizinhos (devolutiva do 01, 17/12)."""
    def bloco(x, y, w, h, tipo="clusteredBarChart"):
        v = visual(tipo)
        v["position"] = {"x": x, "y": y, "width": w, "height": h}
        return v

    msg = "vão entre visuais diferente de 16"
    pagina = {"displayName": "Visão Geral"}
    for i, (nome, visuais, tem, nao_tem) in enumerate((
            ("vão de 16 passa", [bloco(376, 128, 752, 328), bloco(1144, 128, 760, 328)], [], [msg]),
            ("vão de 8 pergunta", [bloco(376, 128, 752, 328), bloco(1136, 128, 768, 328)], [msg], []),
            ("vão de 24 na vertical pergunta", [bloco(376, 128, 752, 328), bloco(376, 480, 752, 328)], [msg], []),
            ("visual no meio: só os vizinhos contam",
             [bloco(376, 128, 480, 328), bloco(872, 128, 480, 328), bloco(1368, 128, 536, 328)], [], [msg]),
            ("blocos que não se enxergam não perguntam", [bloco(376, 128, 752, 200), bloco(1144, 400, 760, 328)], [], [msg]),
            ("cartão do cabeçalho não conta", [bloco(1728, 48, 160, 32, "cardVisual"), bloco(376, 128, 752, 328)], [], [msg]),
    )):
        caso(f"vãos: {nome}", "auditar_visuais.py",
             [relatorio(T / f"vao{i}", visuais, pagina_json=pagina)], 0, tem, nao_tem)


def testar_projeto_que_abre(T):
    """Metadados que o Desktop recusa, abertura explícita, tabela de datas e cena por página (devolutiva do 07, 17/12)."""
    pbip_ok = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0"}
    versao_ok = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
                 "version": "2.0.0"}
    importacao = {"visual": "2.15.0", "report": "3.4.0", "page": "2.3.1"}

    def projeto(nome, pbip=pbip_ok, versao=versao_ok, importacao=importacao, paginas=None, tabela=None, visuais=None, pagina=None):
        base = T / nome
        relatorio(base, visuais or [], pasta="P.Report", pagina_json=pagina or {"displayName": "Início"})
        definicao = base / "P.Report/definition"
        if pbip is not None:
            escrever(base / "P.pbip", json.dumps(pbip))
        if versao is not None:
            escrever(definicao / "version.json", json.dumps(versao))
        escrever(definicao / "report.json", json.dumps({"themeCollection": {"baseTheme": {"name": "Fluent2-CY26SU12",
                 "reportVersionAtImport": importacao, "type": "SharedResources"}}, "settings": {"useStylableVisualContainerHeader": True}}))
        escrever(definicao / "pages/pages.json", json.dumps(paginas or {"pageOrder": ["a"], "activePageName": "b", "landingPageName": "a"}))
        if tabela is not None:
            escrever(base / "P.SemanticModel/definition/tables/Calendário.tmdl", tabela)
            escrever(base / "P.SemanticModel/definition.pbism", "{}")
        return definicao

    msg_pbip, msg_versao = "arquivo .pbip com $schema fora do padrão", "version.json ausente ou com $schema"
    msg_import, msg_landing = "reportVersionAtImport sem visual, report e page", "pages.json sem landingPageName"
    for i, (nome, args, tem, nao_tem) in enumerate((
            ("projeto completo passa (aba ativa diferente da de abertura)", {}, [], [msg_pbip, msg_versao, msg_import, msg_landing]),
            (".pbip com $schema errado", {"pbip": {"$schema": "https://x/pbip/schema.json"}}, [msg_pbip], []),
            ("version.json ausente", {"versao": None}, [msg_versao], []),
            ("version.json com $schema errado", {"versao": {"$schema": "https://x/versionMetadata.json"}}, [msg_versao], []),
            ("importação sem a versão de page", {"importacao": {"visual": "2.15.0", "report": "3.4.0"}}, [msg_import], []),
            ("importação como texto antigo passa", {"importacao": "5.0.0"}, [], [msg_import]),
            ("sem landingPageName", {"paginas": {"pageOrder": ["a"], "activePageName": "a"}}, [msg_landing], []),
    )):
        caso(f"metadados: {nome}", "auditar_visuais.py", [projeto(f"meta{i}", **args)], 1 if tem else 0, tem, nao_tem)

    marca = "tabela de datas sem"
    tabela_ok = "table Calendário\n\tdataCategory: Time\n\n\tcolumn Data\n\t\tisKey\n\t\tsourceColumn: [Data]\n"
    for i, (nome, tabela, tem, nao_tem) in enumerate((
            ("categoria Time e chave passam", tabela_ok, [], [marca]),
            ("sem categoria Time", tabela_ok.replace("\tdataCategory: Time\n", ""), ["dataCategory: Time"], []),
            ("sem coluna-chave", tabela_ok.replace("\t\tisKey\n", ""), ["sem coluna-chave com isKey"], []),
            ("calendário do modelo novo não se aplica", "table Calendário\n\tcalendar Gregoriano\n\n\tcolumn Data\n", [], [marca]),
    )):
        caso(f"calendário: {nome}", "auditar_visuais.py", [projeto(f"cal{i}", tabela=tabela)], 1 if tem else 0, tem, nao_tem)

    cena = visual("image")
    cena["visual"]["objects"] = {"image": [{"properties": {"sourceField": {"expr": {"Measure": {
        "Expression": {"SourceRef": {"Entity": "T"}}, "Property": "Cena"}}}}}]}
    msg_cena = "página sem cena SVG por medida"
    for i, (nome, visuais, pagina, tem, nao_tem) in enumerate((
            ("página de análise sem cena pergunta", [visual("clusteredBarChart")], {"displayName": "Visão Geral"}, [msg_cena], []),
            ("página com imagem ligada a medida passa", [cena], {"displayName": "Visão Geral"}, [], [msg_cena]),
            ("imagem parada não é cena", [visual("image")], {"displayName": "Visão Geral"}, [msg_cena], []),
            ("Início e Sobre não precisam", [visual("textbox")], {"displayName": "Sobre"}, [], [msg_cena]),
            ("Dica não precisa", [visual("cardVisual")], {"displayName": "Dica X", "type": "Tooltip"}, [], [msg_cena]),
    )):
        caso(f"cena: {nome}", "auditar_visuais.py", [projeto(f"cena{i}", visuais=visuais, pagina=pagina)],
             1 if pagina.get("type") == "Tooltip" else 0, tem, nao_tem)


def testar_esqueleto(T):
    """criar_esqueleto.py e as checagens de modelo e Detalhe (devolutiva do Copilot CLI, 17/12)."""
    gerador = SCRIPTS.parents[1] / "criar-relatorio/scripts/criar_esqueleto.py"
    msgs = {"pbism": "modelo sem definition.pbism", "param": "parâmetro em expressions.tmdl sem meta",
            "cultura": "cultura TMDL com linguisticMetadata sem 'contentType: json'", "nome": "Detalhe com pageBinding sem name",
            "bound": "Detalhe com boundFilter que não é o name de um filtro", "expr": "Detalhe com propriedade 'expression'"}

    def gerar(nome):
        base = T / nome
        r = subprocess.run([sys.executable, str(gerador), "--pasta", str(base), "--nome", "Loja", "--detalhe", "Produto[Código]",
                            "--paginas", "Visão Geral", "--parametro", "Caminho=C:\\Dados"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
        return base, r

    base, r = gerar("esq0")
    conferir("esqueleto: gera o projeto e conta as páginas", r.returncode == 0 and '"ok": true' in r.stdout and "p04_detalhe" in r.stdout, r.stdout + r.stderr)
    definicao = base / "Loja.Report/definition"
    caso("esqueleto: nenhum metadado recusado pelo Desktop", "auditar_visuais.py", [definicao], 1,
         ["Dica sem cartão"], list(msgs.values()) + ["version.json ausente", "landingPageName", "arquivo .pbip", "reportVersionAtImport"])
    r2 = subprocess.run([sys.executable, str(gerador), "--pasta", str(base), "--nome", "Loja"], capture_output=True, text=True, encoding="utf-8")
    conferir("esqueleto: não sobrescreve projeto existente", r2.returncode == 2 and "já existe" in json.loads(r2.stdout)["erro"], r2.stdout)
    cultura = (base / "Loja.SemanticModel/definition/cultures/pt-BR.tmdl").read_bytes()
    conferir("esqueleto: TMDL com CRLF e cultura com contentType json", b"\r\n" in cultura and b"contentType: json" in cultura)

    def quebrar(nome, alterar):
        b, _ = gerar(nome)
        alterar(b)
        return b / "Loja.Report/definition"

    def sem_pbism(b): (b / "Loja.SemanticModel/definition.pbism").unlink()
    def sem_meta(b):
        a = b / "Loja.SemanticModel/definition/expressions.tmdl"
        a.write_text(a.read_text(encoding="utf-8").replace(' meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]', ""), encoding="utf-8")
    def sem_contenttype(b):
        a = b / "Loja.SemanticModel/definition/cultures/pt-BR.tmdl"
        a.write_bytes(a.read_bytes().replace(b"\t\tcontentType: json\r\n", b""))
    def editar_detalhe(fn):
        def f(b):
            a = b / "Loja.Report/definition/pages/p04_detalhe/page.json"
            d = json.loads(a.read_text(encoding="utf-8")); fn(d)
            a.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return f
    def tirar_name(d): del d["pageBinding"]["name"]
    def bound_errado(d): d["pageBinding"]["parameters"][0]["boundFilter"] = {"x": 1}
    def com_expression(d): d["filterConfig"]["filters"][0]["expression"] = {}
    for i, (nome, alterar, chave) in enumerate((
            ("sem definition.pbism", sem_pbism, "pbism"), ("parâmetro sem meta", sem_meta, "param"),
            ("cultura sem contentType", sem_contenttype, "cultura"), ("pageBinding sem name", editar_detalhe(tirar_name), "nome"),
            ("boundFilter de tipo errado", editar_detalhe(bound_errado), "bound"),
            ("propriedade expression no filtro", editar_detalhe(com_expression), "expr"))):
        caso(f"esqueleto quebrado: {nome}", "auditar_visuais.py", [quebrar(f"esq{i + 1}", alterar)], 1, [msgs[chave]])


def testar_licoes_2390(T):
    """Devolutivas de 22/12: cena com borda, Última Atualização, farol, DateSpan literal e rodapé da Dica."""
    def lig(v, pos=None, **extra):
        v["visual"]["visualContainerObjects"].update(extra)
        if pos:
            v["position"] = dict(v["position"], **pos)
        return v

    ARTE = {"Cena": {"projections": [campo("Arte", "Cena", "Measure")]}}

    def cena(**cont):
        v = visual("image", None, largura=728)
        v["position"]["height"] = 360
        v["visual"]["objects"]["image"] = [{"properties": {"sourceField": {"expr": {"Measure": {
            "Expression": {"SourceRef": {"Entity": "Arte"}}, "Property": "Cena"}}}}}]
        return lig(v, **cont)

    desl = [{"properties": {"show": lit("false")}}]
    caso("cena: borda desligada reprova", "auditar_visuais.py", [relatorio(T / "cena_sem", [cena(border=desl)])], 1,
         ["cena SVG sem a fronteira"])
    caso("cena: sem propriedade (tema liga) passa", "auditar_visuais.py", [relatorio(T / "cena_ok", [cena()])], 0,
         ["0 pendência"], ["cena SVG"])
    caso("cena: fundo desligado pergunta", "auditar_visuais.py", [relatorio(T / "cena_fundo", [cena(background=desl)])], 0,
         ["[decidir] cena SVG com o fundo"], ["sem a fronteira"])
    icone = visual("image", None, largura=64)
    icone["visual"]["objects"]["image"] = cena()["visual"]["objects"]["image"]
    lig(icone, border=desl)
    caso("cena: ícone pequeno sem borda não é cena", "auditar_visuais.py", [relatorio(T / "cena_icone", [icone])], 0,
         [], ["cena SVG"])

    atual = visual("cardVisual", {"Data": {"projections": [campo("Atualização", "Última Atualização", "Measure")]}})
    atual["visual"]["objects"] = {"label": [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}]}
    atual["visual"]["visualContainerObjects"]["padding"] = [{"properties": {**{k: lit("0D") for k in ("top", "left", "right")}, "bottom": lit("8D")}}]
    atual["visual"]["objects"].update(value=[{"properties": {"horizontalAlignment": lit("'center'")}, "selector": {"id": "default"}}],
                                       layout=[{"properties": {"alignment": lit("'middle'")}}])
    for nome, formula, saida, tem, nao_tem in (
            ("só formata a data", 'FORMAT ( [Data], "dd/mm/yyyy" )', 1, ["sem o status"], []),
            ("com status e UTCNOW", 'IF ( [Data] = TODAY (), "✔️", "⚠️" ) & UTCNOW ()', 0, ["0 pendência"], ["sem o status"])):
        base = T / ("atual_" + nome.split()[0])
        m = modelo(base, {"Atualização": f"table Atualização\n\n\tmeasure 'Última Atualização' = {formula}\n\t\tformatString: @\n"})
        r = relatorio(base, [atual], pasta="M.Report")
        # o modelo fica ao lado do relatório: <base>/M.SemanticModel/definition
        (base / "M.SemanticModel").mkdir(exist_ok=True)
        shutil.copytree(real(base / "M/definition"), real(base / "M.SemanticModel/definition"), dirs_exist_ok=True)
        caso(f"Última Atualização: {nome}", "auditar_visuais.py", [r], saida, tem, nao_tem)

    farol = visual("tableEx", {"Values": {"projections": [campo("Vendas", "Status", "Measure")]}})
    for nome, fmt, saida, tem in (
            ("sem centralizar reprova", [], 1, ["farol em emoji sem a coluna centralizada"]),
            ("centralizado passa", [{"selector": {"metadata": "Vendas.Status"}, "properties": {"alignment": lit("'Center'")}}], 1, [])):
        v = json.loads(json.dumps(farol))
        v["visual"]["objects"]["columnFormatting"] = fmt
        base = T / ("farol_" + nome.split()[0])
        escrever(base / "M.SemanticModel/definition/tables/Vendas.tmdl",
                 "table Vendas\n\n\tmeasure Status = IF ( 1 = 1, \"🟢\", \"🔴\" )\n\t\tformatString: @\n")
        r = relatorio(base, [v], pasta="M.Report")
        caso(f"farol em emoji: {nome}", "auditar_visuais.py", [r], saida, tem, ["farol em emoji sem a coluna centralizada"] if "centralizado" in nome else [])

    def segmentacao(filtro):
        v = visual("slicer", {"Values": {"projections": [campo("Calendário", "Data")]}})
        v["visual"]["objects"] = {"data": [{"properties": {"mode": lit("'RelativeDatePicker'")}}],
                                  "general": [{"properties": {"filter": filtro}}]}
        return v

    literal = {"Where": [{"Condition": {"Comparison": {"ComparisonKind": 0, "Right": {"DateSpan": {
        "Expression": {"Literal": {"Value": "datetime'2025-01-01T00:00:00'"}}, "TimeUnit": 3}}}}}]}
    fixo = {"Where": [{"Condition": {"And": {"Left": {"Comparison": {"ComparisonKind": 2, "Right": {"Literal": {
        "Value": "datetime'2026-01-01T00:00:00'"}}}}, "Right": {"Comparison": {"ComparisonKind": 3, "Right": {"Literal": {
        "Value": "datetime'2027-01-01T00:00:00'"}}}}}}}]}
    caso("DateSpan com data literal reprova", "auditar_visuais.py", [relatorio(T / "ds_literal", [segmentacao(literal)])], 1,
         ["DateSpan em data literal"])
    caso("intervalo fixo só pergunta", "auditar_visuais.py", [relatorio(T / "ds_fixo", [segmentacao(fixo)])], 1,
         ["[decidir] segmentação de data com período fixo"], ["sem o filtro (DateSpan)", "DateSpan em data literal"])

    def runs(*trechos):
        paras = [{"textRuns": [{"value": t, **({"textStyle": e} if e else {})} for t, e in trechos]}]
        v = visual("textbox")
        v["visual"]["objects"] = {"general": [{"properties": {"paragraphs": paras}}]}
        return v

    certo = runs(("🔍 ", None), ("Para explorar o detalhe", {"fontStyle": "italic"}), (": clique com o ", None),
                 ("botão direito", {"fontWeight": "bold"}), (" sobre o dado de interesse, selecione ", None),
                 ("Drillthrough/Detalhamento", {"fontWeight": "bold"}), (" e escolha a página de destino no menu.", None))
    errado = runs(("Para explorar o detalhe: clique com o botão direito e escolha Detalhamento", None))
    for nome, v, saida, tem in (("rodapé no padrão passa", certo, 1, []), ("rodapé fora do padrão reprova", errado, 1, ["rodapé da Dica fora do padrão"])):
        r = relatorio(T / ("rodape_" + nome.split()[1]), [v], pagina_json={"displayName": "Dica", "type": "Tooltip"})
        codigo, texto = rodar("auditar_visuais.py", r)
        conferir(f"Dica: {nome}", ("rodapé da Dica fora do padrão" in texto) == bool(tem) and "Traceback" not in texto, texto)


def testar_licoes_2400(T):
    """Devolutiva do Codex de 22/12 (16 Super RH): calendário do Builder, Última Atualização, margens do cartão, BOM."""
    atual = visual("cardVisual", {"Data": {"projections": [campo("Atualização", "Última Atualização", "Measure")]}})
    atual["visual"]["objects"] = {"label": [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}]}
    atual["visual"]["visualContainerObjects"]["padding"] = [{"properties": {**{k: lit("0D") for k in ("top", "left", "right")}, "bottom": lit("8D")}}]
    atual["visual"]["objects"].update(value=[{"properties": {"horizontalAlignment": lit("'center'")}, "selector": {"id": "default"}}],
                                       layout=[{"properties": {"alignment": lit("'middle'")}}])
    zerado = json.loads(json.dumps(atual))
    zerado["visual"]["objects"]["padding"] = [{"properties": {**{k: lit("0L") for k in (
        "topMargin", "leftMargin", "rightMargin", "bottomMargin")}, "paddingIndividual": lit("true")},
        "selector": {"metadata": "Atualização.Última Atualização"}}]

    def com_modelo(nome, visuais, tabelas):
        base = T / nome
        modelo(base, tabelas)
        r = relatorio(base, visuais, pasta="M.Report")
        (base / "M.SemanticModel").mkdir(exist_ok=True)
        shutil.copytree(real(base / "M/definition"), real(base / "M.SemanticModel/definition"), dirs_exist_ok=True)
        return r

    builder = ('VAR vHoje = DATEVALUE ( UTCNOW () - TIME ( 3, 0, 0 ) ) VAR vE = SWITCH ( TRUE (), [Data] = vHoje, "✔️", '
               '[Data] = vHoje - 1, "⚠️", "❗" ) RETURN vE & " " & FORMAT ( [Data], "ddd dd/mm/yyyy", "pt-BR" )')
    pouco = 'IF ( DATEDIFF ( [Data], UTCNOW (), DAY ) < 2, "✔️", "❗" ) & FORMAT ( UTCNOW (), "hh:mm" )'
    msg = "medida Última Atualização diferente da do Builder"
    oficial = ('VAR vData = [Data da Última Atualização] VAR vHoje = DATEVALUE ( UTCNOW () - TIME ( 3, 0, 0 ) ) VAR vOntem = vHoje - 1 '
               'VAR vEmoji = SWITCH ( TRUE (), vData = vHoje, "✔️", vData = vOntem, "⚠️", "❗" ) '
               'RETURN vEmoji & " " & FORMAT ( vData, [Formato de Data], [Idioma do Projeto] )')
    for nome, formula, tem, nao_tem in (
            ("igual à do Builder", builder, [], [msg]),
            ("oficial do Builder (dia da semana vem de Formato de Data)", oficial, [], [msg]),
            ("com UTCNOW mas sem os três estados", pouco, [msg, "a faixa de ontem", "o dia da semana"], [])):
        r = com_modelo("atu_" + nome.split()[0], [zerado],
                       {"Atualização": f"table Atualização\n\n\tmeasure 'Última Atualização' = {formula}\n\t\tformatString: @\n"})
        caso(f"Última Atualização: {nome}", "auditar_visuais.py", [r], 0, tem, nao_tem)
    fora = "cartão de atualização fora do modelo"
    for nome, mudar in (("embaixo 0 reprova", lambda v: v["visual"]["visualContainerObjects"]["padding"][0]["properties"].update(bottom=lit("0D"))),
                        ("sem centralizar na horizontal reprova", lambda v: v["visual"]["objects"].update(value=[])),
                        ("sem alinhar ao meio reprova", lambda v: v["visual"]["objects"].update(layout=[]))):
        v = json.loads(json.dumps(zerado))
        mudar(v)
        r = com_modelo("ce_" + nome.split()[0] + nome.split()[1], [v], {"Atualização": f"table Atualização\n\n\tmeasure 'Última Atualização' = {builder}\n\t\tformatString: @\n"})
        caso(f"cartão de atualização: {nome}", "auditar_visuais.py", [r], 1, [fora])
    r = com_modelo("ce_ok", [zerado], {"Atualização": f"table Atualização\n\n\tmeasure 'Última Atualização' = {builder}\n\t\tformatString: @\n"})
    caso("cartão de atualização: centralizado passa", "auditar_visuais.py", [r], 0, ["0 pendência"], [fora])
    margem = "cartão de atualização sem as margens internas da medida"
    tabela = f"table Atualização\n\n\tmeasure 'Última Atualização' = {builder}\n\t\tformatString: @\n"
    for nome, v, tem, nao_tem in (("sem margens da medida pergunta", atual, [margem], []),
                                  ("margens da medida em 0 passa", zerado, [], [margem])):
        r = com_modelo("mg_" + nome.split()[0], [v], {"Atualização": tabela})
        caso(f"cartão de atualização: {nome}", "auditar_visuais.py", [r], 0, tem, nao_tem)

    def calendario(colunas):
        return "table Calendário\n\n" + "".join(f"\tcolumn '{c}'\n\t\tdataType: string\n\n" for c in colunas)

    completas = ["Ano", "Ano/Trimestre", "Trimestre #", "Ano/Mês", "Mês #", "Ano/Semana", "Semana #", "Semana do Mês", "Data",
                 "Dia da Semana #", "Semestre #", "Localidade do Projeto"]
    aviso = "calendário sem as colunas do mapa do Builder"
    builder_tab = {"Atualização": "table Atualização\n\n\tcolumn 'Momento da Última Atualização'\n\t\tdataType: dateTime\n"}
    for nome, tabelas, tem, nao_tem in (
            ("reduzido com a tabela do Builder pergunta", {**builder_tab, "Calendário": calendario(["Data", "Ano", "Mês"])}, [aviso, "Ano/Trimestre"], []),
            ("completo passa", {**builder_tab, "Calendário": calendario(completas)}, [], [aviso]),
            ("sem a tabela do Builder não pergunta", {"Calendário": calendario(["Data", "Ano"])}, [], [aviso])):
        r = com_modelo("cal_" + nome.split()[0] + str(len(tem)), [visual()], tabelas)
        caso(f"calendário do Builder: {nome}", "auditar_visuais.py", [r], 1, tem, nao_tem)  # a tabela mínima não tem Time/isKey

    sem = relatorio(T / "bom_ok", [visual()])
    caso("BOM: sem a assinatura passa", "auditar_visuais.py", [sem], 0, ["0 pendência"], ["BOM"])
    com = relatorio(T / "bom_pbir", [visual()])
    (com.parent / "definition.pbir").write_bytes(b"\xef\xbb\xbf{}")
    caso("BOM: acusa o arquivo pelo nome (inclusive o .pbir)", "auditar_visuais.py", [com], 1,
         ["JSON gravado com BOM", "definition.pbir"])


def testar_licoes_2430(T):
    """Botão com chave de raiz dentro de visual, filtro da captura por tipo de coluna, tabela em dois arquivos."""
    import base64
    import zlib

    msg = "chave de raiz do visual.json dentro de `visual`"
    dentro = visual("actionButton", sem_consulta=True)
    dentro["visual"]["visualContainerObjects"]["visualLink"] = [{"properties": {"show": lit("true"), "type": lit("'Back'")}}]
    for grupo in ("background", "border"):
        dentro["visual"]["visualContainerObjects"][grupo] = [{"properties": {"show": lit("false")}}]
    dentro["visual"]["howCreated"] = "Drillthrough"
    caso("botão (2.43.0): howCreated dentro de visual reprova", "auditar_visuais.py", [relatorio(T / "hc_dentro", [dentro])], 1, [msg, "howCreated"])
    fora = json.loads(json.dumps(dentro))
    del fora["visual"]["howCreated"]
    fora["howCreated"] = "Drillthrough"
    caso("botão (2.43.0): howCreated na raiz passa", "auditar_visuais.py", [relatorio(T / "hc_raiz", [fora])], 0, [], [msg])

    modelos = SCRIPTS.parent.parent / "powerbi-visuais/references/modelos"
    for arq, tipo in (("botao-voltar.json", "'Back'"), ("botao-limpar-filtros.json", "'ClearAllSlicers'")):
        d = json.loads((modelos / arq).read_text(encoding="utf-8"))
        vc = d["visual"]["visualContainerObjects"]
        conferir(f"modelo {arq}: ação {tipo}, sem fundo nem borda, texto alternativo, nada de raiz em visual",
                 d["visual"]["visualType"] == "actionButton" and d["name"] == "NOME_UNICO"
                 and vc["visualLink"][0]["properties"]["type"]["expr"]["Literal"]["Value"] == tipo
                 and all(vc[g][0]["properties"]["show"]["expr"]["Literal"]["Value"] == "false" for g in ("background", "border"))
                 and "altText" in vc["general"][0]["properties"]
                 and not any(k in d["visual"] for k in ("howCreated", "name", "position", "filterConfig")))

    texto = (SCRIPTS / "capturar_relatorio.ps1").read_text(encoding="utf-8-sig")
    conferir("captura: o filtro usa o tipo da coluna (inteiro L, decimal D, lógico, data) e avisa sem tipo",
             all(t in texto for t in ("Get-LiteralDoFiltro", "'^int64$'", '"${valor}L"', "datetime'", "não encontrado no modelo")))

    # tabela dividida em dois arquivos .tmdl é uma tabela só
    vendas = ("/// Vendas do mês.\ntable Vendas\n\n\t/// Data da venda.\n\tcolumn Data\n\t\tsourceColumn: Data\n")
    cenas = ("table Vendas\n\n\t/// Cena do resumo.\n\tmeasure 'Cena Resumo' = \"x\"\n\t\tformatString: @\n")
    linhas = [["Vendas", "Vendas do mês.", "Campo", "Data", "", "Data da venda.", "Date"],
              ["Vendas", "Vendas do mês.", "Medida", "Cena Resumo", "\"x\"", "Cena do resumo.", "Text"]]
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    b64 = base64.b64encode(c.compress(json.dumps(linhas, ensure_ascii=False).encode()) + c.flush()).decode()
    dic = ("table Dicionário\n\n\tpartition Dicionário = m\n\t\tmode: import\n\t\tsource =\n"
           f"\t\t\t\tTable.FromRows(Json.Document(Binary.Decompress(Binary.FromText(\"{b64}\", BinaryEncoding.Base64), "
           "Compression.Deflate)))\n")
    m = modelo(T / "dic dividida", {"Vendas": vendas, "Vendas_cenas": cenas, "Dicionário": dic})
    caso("dicionário (2.43.0): tabela dividida em dois arquivos confere", "conferir_dicionario.py", [m], 0, ["confere"], ["Sobra", "Falta"])


def testar_licoes_2440(T):
    """Tabela calculada: limites sem COALESCE, dependência circular e segmentação de data sem efeito."""
    def cal(corpo):
        return f"table Cal\n\n\tcolumn Data\n\t\tsourceColumn: [Data]\n\n\tpartition Cal = calculated\n\t\tmode: import\n\t\tsource = {corpo}\n"

    ruim = cal("CALENDAR ( MIN ( Vendas[Data] ), MAX ( Vendas[Data] ) )")
    bom = cal("CALENDAR ( COALESCE ( MIN ( Vendas[Data] ), DATE ( 2020, 1, 1 ) ), COALESCE ( MAX ( Vendas[Data] ), TODAY () ) )")
    caso("tabela calculada (2.44.0): CALENDAR com MIN/MAX sem COALESCE reprova", "checar_medidas.py",
         [modelo(T / "cal_ruim", {"Vendas": VENDAS, "Cal": ruim})], 1, ["sem COALESCE", "Cal"])
    caso("tabela calculada (2.44.0): CALENDAR com COALESCE passa", "checar_medidas.py",
         [modelo(T / "cal_bom", {"Vendas": VENDAS, "Cal": bom})], 0, ["0 tabela(s) calculada(s) sem COALESCE"], ["## tabela calculada"])

    perfil = ("table Perfil\n\n\tcolumn Cliente\n\t\tsourceColumn: [Cliente]\n\n"
              "\tmeasure Gasto = SUM ( Perfil[Valor] )\n\t\tformatString: #,0\n\n"
              "\tpartition Perfil = calculated\n\t\tmode: import\n\t\tsource = ADDCOLUMNS ( VALUES ( Vendas[Data] ), \"Nota\", [Gasto] )\n")
    caso("tabela calculada (2.44.0): medida que lê a própria tabela é dependência circular", "checar_medidas.py",
         [modelo(T / "circ", {"Vendas": VENDAS, "Perfil": perfil})], 1, ["dependência circular", "Perfil <- [Gasto]"])
    sem_ciclo = perfil.replace("[Gasto] )\n", "SUM ( Vendas[Faturado] ) )\n").replace("\"Nota\", SUM ( Vendas[Faturado] ) )", "\"Nota\", 1 )")
    caso("tabela calculada (2.44.0): tabela só com colunas cruas passa", "checar_medidas.py",
         [modelo(T / "sem_circ", {"Vendas": VENDAS, "Perfil": sem_ciclo})], 0, ["0 dependência(s) circular(es)"])

    # segmentação de data x visual só com colunas de tabela calculada sem relação com o calendário
    def projeto(nome, relacao, interacao=None, com_medida=False):
        base = T / nome
        tabelas = {"Calendário": "table Calendário\n\n\tcolumn Data\n\t\tsourceColumn: [Data]\n",
                   "Perfil": "table Perfil\n\n\tcolumn Nota\n\t\tsourceColumn: [Nota]\n\n\tpartition Perfil = calculated\n\t\tmode: import\n\t\tsource = ROW ( \"Nota\", 1 )\n"}
        for n, txt in tabelas.items():
            escrever(base / "P.SemanticModel/definition/tables" / f"{n}.tmdl", txt)
        escrever(base / "P.SemanticModel/definition/relationships.tmdl", relacao)
        escrever(base / "P.SemanticModel/definition.pbism", "{}")
        seg = visual("slicer", {"Values": {"projections": [campo("Calendário", "Data")]}})
        seg["visual"]["objects"] = {}
        alvo_campos = {"Category": {"projections": [campo("Perfil", "Nota")]}}
        if com_medida:
            alvo_campos["Y"] = {"projections": [campo("Perfil", "Gasto", "Measure")]}
        alvo = visual("clusteredBarChart", alvo_campos)
        pj = {"displayName": "Página 1"}
        if interacao:
            pj["visualInteractions"] = [{"source": "00000000000000000000", "target": "00000000000000000001", "type": "NoFilter"}]
        return relatorio(base, [seg, alvo], pasta="P.Report", pagina_json=pj)

    msg = "segmentação de data sem efeito"
    sem_rel = "relationship r1\n\tfromColumn: Perfil.Nota\n\ttoColumn: Outra.Nota\n"
    com_rel = "relationship r1\n\tfromColumn: Perfil.Nota\n\ttoColumn: Calendário.Data\n"
    caso("auditoria (2.44.0): data x campo de tabela calculada sem relação com o calendário pergunta", "auditar_visuais.py",
         [projeto("seg_sem", sem_rel)], 1, [msg, "Perfil"])
    caso("auditoria (2.44.0): com relação ao calendário não pergunta", "auditar_visuais.py",
         [projeto("seg_com", com_rel)], 1, [], [msg])
    caso("auditoria (2.44.0): com NoFilter da segmentação, não pergunta", "auditar_visuais.py",
         [projeto("seg_nof", sem_rel, interacao=True)], 1, [], [msg])


def testar_dica_de_ajuda_2490(T):
    """2.49.0: eixo de tempo que ignora a segmentação de data pede dica de ajuda; nome técnico no título automático pergunta."""
    def projeto(nome, ajuda, ignora=True, campos_extra=None, tipo="lineChart"):
        base = T / nome
        escrever(base / "P.SemanticModel/definition/tables/Calendário.tmdl", "table Calendário\n\n\tcolumn Data\n\t\tsourceColumn: [Data]\n")
        escrever(base / "P.SemanticModel/definition.pbism", "{}")
        seg = visual("slicer", {"Values": {"projections": [campo("Calendário", "Data")]}})
        seg["visual"]["objects"] = {}
        papeis = {"Category": {"projections": [campo("Calendário", "Ano")]}}
        if campos_extra:
            papeis.update(campos_extra)
        alvo = visual(tipo, papeis)
        if ajuda:
            alvo["visual"].setdefault("visualContainerObjects", {}).update({
                "visualHeader": [{"properties": {"show": lit("true"), "showTooltipButton": lit("true")}}],
                "visualHeaderTooltip": [{"properties": {"text": lit("'Mostra todos os anos; não é filtrado pelo Período.'")}}]})
        pj = {"displayName": "Página 1"}
        if ignora:
            pj["visualInteractions"] = [{"source": "00000000000000000000", "target": "00000000000000000001", "type": "NoFilter"}]
        return relatorio(base, [seg, alvo], pasta="P.Report", pagina_json=pj)

    msg = "sem dica de ajuda no cabeçalho"
    caso("dica de ajuda (2.49.0): eixo que ignora a data sem dica reprova", "auditar_visuais.py", [projeto("dj_a", False)], 1, [msg])
    caso("dica de ajuda (2.49.0): com dica passa", "auditar_visuais.py", [projeto("dj_b", True)], 1, [], [msg])
    caso("dica de ajuda (2.49.0): eixo que respeita a data não exige", "auditar_visuais.py", [projeto("dj_c", False, ignora=False)], 1, [], [msg])
    tec = {"Y": {"projections": [{**campo("Calendário", "Data"), "displayName": "Cód. categoria"}]}}
    # interação editada vinda de outro visual (não de segmentação): pergunta, não reprova
    def projeto_visual(nome, ajuda):
        base = T / nome
        escrever(base / "P.SemanticModel/definition.pbism", "{}")
        a_ = visual("clusteredBarChart", {"Category": {"projections": [campo("Vendas", "Cor")]}})
        b_ = visual("lineChart", {"Category": {"projections": [campo("Vendas", "Ano")]}})
        if ajuda:
            b_["visual"]["visualContainerObjects"].update({
                "visualHeader": [{"properties": {"show": lit("true"), "showTooltipButton": lit("true")}}],
                "visualHeaderTooltip": [{"properties": {"text": lit("'Não é filtrado pelo gráfico de Cor.'")}}]})
        pj = {"displayName": "Página 1", "visualInteractions": [{"source": "00000000000000000000", "target": "00000000000000000001", "type": "NoFilter"}]}
        return relatorio(base, [a_, b_], pasta="P.Report", pagina_json=pj)
    caso("dica de ajuda (2.49.0): visual que ignora outro visual sem dica pergunta", "auditar_visuais.py", [projeto_visual("dj_e", False)], 0,
         ["visual que ignora outro visual (interação editada) sem dica de ajuda"], ["visual que ignora uma segmentação"])
    caso("dica de ajuda (2.49.0): visual que ignora outro visual com dica não pergunta", "auditar_visuais.py", [projeto_visual("dj_f", True)], 0,
         [], ["interação editada) sem dica de ajuda"])
    caso("nome técnico (2.49.0): campo 'Cód.' no título automático pergunta", "auditar_visuais.py",
         [projeto("dj_d", True, ignora=False, campos_extra=tec)], 1, ["título automático com nome técnico", "Cód. categoria"])


def testar_entrada_2530(T):
    """2.53.0: Detalhe que nenhum visual principal abre, Dica que ninguém usa e Dica desligada em tabela ou matriz."""
    def projeto(nome, principal, detalhe=None, dica=None, chave=("Vendas", "Código"), tabelas=None, ligacao=None):
        base = T / nome
        modelo(base, {"Vendas": VENDAS, **(tabelas or {})})
        (base / "M").rename(base / "P.SemanticModel")
        escrever(base / "P.SemanticModel/definition.pbism", "{}")
        ref = campo(*chave)["field"]
        paginas = {
            "a": ({"displayName": "Análise"}, principal),
            "b": ({"displayName": "Detalhe X", "visibility": "HiddenInViewMode",
                   "filterConfig": {"filters": [{"name": "f1", "field": ref, "howCreated": "Drillthrough"}]},
                   "pageBinding": {"name": "l1", "type": "Drillthrough", "parameters": [{"name": "p1", "boundFilter": "f1", "fieldExpr": ref}], **(ligacao or {})}}, detalhe or []),
            "c": ({"displayName": "Dica X", "type": "Tooltip", "visibility": "HiddenInViewMode", **(dica or {})}, [])}
        for letra, (pj, vs) in paginas.items():
            pasta = base / "P.Report/definition/pages" / (letra * 20)
            escrever(pasta / "page.json", json.dumps(pj, ensure_ascii=False))
            for i, v in enumerate(vs):
                escrever(pasta / "visuals" / f"{letra}{i:019d}" / "visual.json", json.dumps(dict(v, name=f"{letra}{i:019d}"), ensure_ascii=False))
        return base / "P.Report/definition"

    def quadro(tipo, coluna, show=None, liga=True, tabela="Vendas", campo_=None):
        v = visual(tipo, {"Category": {"projections": [campo_ or campo(tabela, coluna)]}})
        if liga:
            v["visual"]["visualContainerObjects"]["visualTooltip"] = [{"properties": {
                "section": lit("'" + "c" * 20 + "'"), **({"show": lit(show)} if show else {})}}]
        return v

    det, uso, off = "Detalhe sem entrada", "Dica que nenhum visual usa", "Dica escolhida e desligada"
    roda = lambda titulo, proj, tem=(), nao=(): caso(f"entrada (2.53.0): {titulo}", "auditar_visuais.py", [proj], 1, list(tem), list(nao))
    roda("gráfico com o campo e a Dica passa", projeto("en_a", [quadro("barChart", "Código")]), [], [det, uso, off])
    roda("matriz só com a imagem e Dica sem show reprova os três", projeto("en_b", [quadro("pivotTable", "Imagem")]),
         [det, "Detalhe X: Vendas[Código]", uso, off, "Análise / pivotTable"])
    roda("matriz com show true e Detalhe pela imagem passa", projeto("en_c", [quadro("pivotTable", "Imagem", "true")], chave=("Vendas", "Imagem")),
         [], [det, uso, off])
    roda("Dica desligada de propósito não é 'escolhida', mas fica sem uso", projeto("en_d", [quadro("tableEx", "Código", "false")]), [uso], [det, off])
    roda("campo só na segmentação não abre o Detalhe", projeto("en_e", [quadro("slicer", "Código", liga=False), quadro("barChart", "Cor")]), [det], [uso, off])
    roda("campo só no próprio Detalhe não conta", projeto("en_f", [quadro("barChart", "Cor")], [quadro("tableEx", "Código", liga=False)]), [det], [uso, off])
    roda("mesma coluna em outra tabela não conta", projeto("en_g", [quadro("barChart", "Código", tabela="Metas")]), [det], [uso, off])
    nivel = {"field": {"HierarchyLevel": {"Expression": {"Hierarchy": {"Expression": {"SourceRef": {"Entity": "Produto"}}, "Hierarchy": "H"}}, "Level": "Item"}}, "queryRef": "x"}
    hier = {"Produto": "table Produto\n\n\tcolumn 'Código do Item'\n\t\tsourceColumn: C\n\n\thierarchy H\n\n\t\tlevel Grupo\n\t\t\tlineageTag: a\n\t\t\tcolumn: Grupo\n\n\t\tlevel Item\n\t\t\tlineageTag: b\n\t\t\tcolumn: 'Código do Item'\n"}
    roda("nível de hierarquia com outro nome abre o Detalhe", projeto("en_h", [quadro("barChart", "", campo_=nivel)], chave=("Produto", "Código do Item"), tabelas=hier), [], [det])
    roda("nível de hierarquia não vale por outra coluna", projeto("en_i", [quadro("barChart", "", campo_=nivel)], chave=("Produto", "Grupo"), tabelas=hier), [det])
    par = {"Escolha": "table Escolha\n\n\tpartition Escolha = calculated\n\t\tsource = { (\"Cód\", NAMEOF('Vendas'[Código]), 0) }\n"}
    roda("parâmetro de campo que oferece a coluna abre o Detalhe", projeto("en_j", [quadro("barChart", "Escolha", tabela="Escolha")], tabelas=par), [], [det])
    roda("Detalhe aberto de outro relatório não é acusado", projeto("en_k", [quadro("barChart", "Cor")], ligacao={"referenceScope": "CrossReport"}), [], [det])
    roda("Dica com campo próprio (automática) não é acusada", projeto("en_l", [quadro("barChart", "Código", liga=False)],
         dica={"pageBinding": {"name": "z", "type": "Tooltip", "parameters": [{"name": "q"}]}}), [], [uso])


def testar_licoes_2560(T):
    """2.56.0: matriz com níveis sem cabeçalho, tipo empilhado que não existe e calendário só por ano."""
    def matriz(n, cabecalho, eixo="Rows"):
        v = visual("pivotTable", {eixo: {"projections": [campo("Vendas", c) for c in ("Setor", "Subsetor")[:n]]}})
        v["visual"]["visualContainerObjects"]["visualHeader"] = [{"properties": {"show": lit(cabecalho)}}]
        return v

    acusa = "matriz com níveis e cabeçalho desligado"
    for i, (nome, v, tem) in enumerate((("dois níveis sem cabeçalho reprova", matriz(2, "false"), True),
                                        ("dois níveis na coluna também", matriz(2, "false", "Columns"), True),
                                        ("com cabeçalho passa", matriz(2, "true"), False),
                                        ("um nível só passa", matriz(1, "false"), False))):
        caso(f"matriz (2.56.0): {nome}", "auditar_visuais.py", [relatorio(T / f"mz_{i}", [v])],
             1, [acusa] if tem else [], [] if tem else [acusa])
    tipo = "tipo de visual que não existe"
    eixo = {"Category": {"projections": [campo("Vendas", "Setor")]}}
    caso("tipo (2.56.0): stackedBarChart reprova e diz o certo", "auditar_visuais.py",
         [relatorio(T / "tp_a", [visual("stackedBarChart", eixo)])], 1, [tipo, "use barChart"], [])
    caso("tipo (2.56.0): barChart passa", "auditar_visuais.py", [relatorio(T / "tp_b", [visual("barChart", eixo)])], 0, [], [tipo])

    def cal(nome, tabela):
        base = T / nome
        escrever(base / "P.SemanticModel/definition.pbism", "{}")
        escrever(base / "P.SemanticModel/definition/database.tmdl", "database\n\tcompatibilityLevel: 1702\n")
        escrever(base / "P.SemanticModel/definition/tables/Atualização.tmdl",
                 "table Atualização\n\n\tcolumn 'Momento da Última Atualização'\n\t\tdataType: dateTime\n")
        escrever(base / "P.SemanticModel/definition/tables/Calendário.tmdl", tabela)
        return relatorio(base, [visual("barChart", eixo)], pasta="P.Report")

    anual, marca = "[decidir] calendário só por ano", "tabela de datas sem"
    outros = [marca, "calendário clássico num modelo", "calendário sem as colunas do mapa"]
    so_ano = "table Calendário\n\n\tcolumn Ano\n\t\tdataType: int64\n\t\tisKey\n\n\tcolumn Década\n\t\tdataType: string\n"
    caso("calendário (2.56.0): só por ano é uma pergunta, não pendência", "auditar_visuais.py", [cal("ca_a", so_ano)], 0, [anual], outros)
    caso("calendário (2.56.0): com mês segue a regra da data", "auditar_visuais.py",
         [cal("ca_b", so_ano + "\n\tcolumn Mês\n\t\tdataType: string\n")], 1, [marca], [anual])
    caso("calendário (2.56.0): com coluna dateTime segue a regra da data", "auditar_visuais.py",
         [cal("ca_c", so_ano + "\n\tcolumn Referência\n\t\tdataType: dateTime\n")], 1, [marca], [anual])


def testar_farol_2540(T):
    """2.54.0: o farol (Δi) não repete os sinais da Última Atualização."""
    def projeto(nome, dax, medida="Faturado (Δi)"):
        base = T / nome
        escrever(base / "M.SemanticModel/definition/tables/Vendas.tmdl",
                 f"table Vendas\n\n\tmeasure '{medida}' = {dax}\n\t\tformatString: @\n")
        return relatorio(base, [visual("barChart", {"Category": {"projections": [campo("Vendas", "Cor")]}})], pasta="M.Report")

    antigo = 'SWITCH ( TRUE (), [D] > 0, "✔️", [D] = 0, "⚠️", "❗" )'
    novo = 'SWITCH ( TRUE (), [D] > 0, "▲", [D] = 0, "⚊", "▼" )'
    acusa = "farol (Δi) com os sinais da Última Atualização"
    caso("farol (2.54.0): sinais da data perguntam", "auditar_visuais.py", [projeto("fa_a", antigo)], 0, ["[decidir] " + acusa, "Faturado (Δi)"], [])
    caso("farol (2.54.0): em relatório novo reprova", "auditar_visuais.py", [projeto("fa_b", antigo), "--novo"], 1, ["relatório novo: " + acusa], [])
    caso("farol (2.54.0): setas passam", "auditar_visuais.py", [projeto("fa_c", novo)], 0, [], [acusa])
    caso("farol (2.54.0): a data de atualização não é acusada", "auditar_visuais.py",
         [projeto("fa_d", antigo, "Última Atualização")], 0, [], [acusa])


def testar_licoes_2420(T):
    """Dicionário em zlib/gzip (o Power Query só lê deflate puro) e captura que diz quando ficou sem dados."""
    import base64
    import zlib

    vendas = ("/// Vendas do mês.\ntable Vendas\n\n\t/// Data da venda.\n\tcolumn Data\n\t\tsourceColumn: Data\n")
    linhas = [["Vendas", "Vendas do mês.", "Campo", "Data", "", "Data da venda.", "Date"]]

    def dicionario(janela):
        c = zlib.compressobj(9, zlib.DEFLATED, janela)
        b64 = base64.b64encode(c.compress(json.dumps(linhas, ensure_ascii=False).encode()) + c.flush()).decode()
        return ("table Dicionário\n\n\tpartition Dicionário = m\n\t\tmode: import\n\t\tsource =\n"
                f"\t\t\t\tTable.FromRows(Json.Document(Binary.Decompress(Binary.FromText(\"{b64}\", BinaryEncoding.Base64), "
                "Compression.Deflate)))\n")

    for nome, janela, saida, tem in (
        ("deflate puro passa", -15, 0, ["confere"]),
        ("zlib reprova", 15, 1, ["só lê deflate puro", "zlib"]),
        ("gzip reprova", 31, 1, ["só lê deflate puro", "gzip"]),
    ):
        m = modelo(T / f"dic2420 {nome}", {"Vendas": vendas, "Dicionário": dicionario(janela)})
        caso(f"dicionário (2.42.0): {nome}", "conferir_dicionario.py", [m], saida, tem)

    texto = (SCRIPTS / "capturar_relatorio.ps1").read_text(encoding="utf-8-sig")
    conferir("captura: o aviso traz o erro do motor, por tabela, e não só a frase fixa",
             all(t in texto for t in ("Resumir-ErroMotor", "TMSCHEMA_TABLES", "erro do modelo inteiro", "o módulo SqlServer do PowerShell não carregou"))
             and "fonte indisponível?" not in texto)
    conferir("captura: sem dados grava SEM-DADOS.txt e sai com código 3",
             all(t in texto for t in ("SEM-DADOS.txt", "exit 3", "NÃO conferidos")))


def testar_licoes_2410(T):
    """Aviso Legal da Sobre: Ficha com avisoLegal válido; projeto de dados fictícios pede aviso próprio (22/12)."""
    def projeto(nome, aviso=None, fictício=False, ficha=True):
        r = relatorio(T / nome, [visual()])
        raiz = T / nome
        if ficha:
            corpo = {"h1": "X", "_appVersion": "1.036"}
            if aviso is not None:
                corpo["avisoLegal"] = aviso
            escrever(raiz / "X - Background Builder.md", "# Ficha\n\n```json\n" + json.dumps(corpo, ensure_ascii=False) + "\n```\n")
        if fictício:
            escrever(raiz / "Registro do projeto.md", "Projeto de portfólio com dados fictícios.\n")
        return r

    tres = ("Este relatório é uma demonstração com dados fictícios.\n\n**Os valores são ilustrativos.** Não são informação oficial.\n\n"
            "Valide antes de decidir; o uso é de responsabilidade do usuário.")
    msg_f = "projeto com dados fictícios sem Aviso Legal próprio"
    caso("aviso legal: dados fictícios e Ficha sem avisoLegal pergunta", "auditar_visuais.py",
         [projeto("av_a", fictício=True)], 0, [msg_f])
    caso("aviso legal: texto próprio que diz fictício não pergunta", "auditar_visuais.py",
         [projeto("av_b", tres, True)], 0, ["0 pendência"], [msg_f])
    caso("aviso legal: sem dados fictícios não pergunta", "auditar_visuais.py", [projeto("av_c")], 0, [], [msg_f])
    caso("aviso legal: sem Ficha não pergunta", "auditar_visuais.py", [projeto("av_d", fictício=True, ficha=False)], 0, [], [msg_f])
    caso("aviso legal: ** sem par reprova", "auditar_visuais.py", [projeto("av_e", "**Atenção: dados fictícios.", True)], 1,
         ["avisoLegal da Ficha com ** sem par"])
    caso("aviso legal (2.49.0): um parágrafo só reprova", "auditar_visuais.py",
         [projeto("av_g", "Os dados deste relatório são fictícios.", True)], 1, ["X - Background Builder.md (1 parágrafo(s))"])
    caso("aviso legal (2.49.0): três parágrafos sem negrito no 2º reprova", "auditar_visuais.py",
         [projeto("av_h", tres.replace("**", ""), True)], 1, ["sem negrito na primeira frase do 2º parágrafo"])
    caso("aviso legal (2.49.0): três parágrafos com negrito passa", "auditar_visuais.py",
         [projeto("av_i", tres, True)], 0, [], ["fora dos três parágrafos", "sem negrito"])
    caso("aviso legal: acima de 1200 caracteres reprova", "auditar_visuais.py", [projeto("av_f", "fictício " * 140, True)], 1,
         ["mais de 1200 caracteres"])


def testar_rls_2380(T):
    """Verificador de papéis (RLS/OLS) e validador de TMDL (21/12)."""
    def modelo(nome, papeis, tabelas=None, relacionamentos=None):
        d = T / nome / "M.SemanticModel/definition"
        (d / "roles").mkdir(parents=True)
        for arq, texto in papeis.items():
            (d / "roles" / f"{arq}.tmdl").write_text(texto, encoding="utf-8")
        for arq, texto in (tabelas or {}).items():
            (d / "tables").mkdir(exist_ok=True)
            (d / "tables" / f"{arq}.tmdl").write_text(texto, encoding="utf-8")
        if relacionamentos:
            (d / "relationships.tmdl").write_text(relacionamentos, encoding="utf-8")
        return d

    tab = lambda n, extra="": f"table {n}\n{extra}\tpartition {n} = calculated\n\t\tmode: import\n\t\tsource = {{1}}\n"
    bom = modelo("rls_bom", {"Meu": "role Meu\n\tmodelPermission: read\n\n\ttablePermission Regiao = CONTAINS ( Seguranca, "
                 "Seguranca[Email], USERPRINCIPALNAME (), Seguranca[Regiao], Regiao[Regiao] )\n\n\ttablePermission Seguranca = FALSE ()\n"},
                 {"Regiao": tab("Regiao"), "Seguranca": tab("Seguranca")})
    caso("RLS: papel dinâmico bem feito não tem achado", "checar_rls.py", [bom], 0, ["0 achado"], ["## "])
    caso("RLS: pasta sem papéis passa", "checar_rls.py", [T], 0, ["sem papéis"])
    ruim = modelo("rls_ruim", {
        "Virgula": "role 'A,B'\n\tmodelPermission: read\n\ttablePermission T = [x] = 1\n",
        "Tudo": "role Tudo\n\tmodelPermission: administrator\n\ttablePermission T = TRUE ()\n",
        "Aberto": "role Aberto\n\tmodelPermission: read\n\ttablePermission T = IF ( USERNAME () = \"w\", [Tipo] = \"I\", TRUE () )\n",
        "Mapa": "role Mapa\n\tmodelPermission: read\n\ttablePermission T = CONTAINS ( Map, Map[E], USERPRINCIPALNAME (), Map[R], T[R] )\n",
        "Literal": "role Literal\n\tmodelPermission: read\n\ttablePermission T = [Gerente] = \"fulano@empresa.com\"\n",
        "DQ": "role DQ\n\tmodelPermission: read\n\ttablePermission Q = PATHCONTAINS ( Q[C], 1 )\n",
    }, {"T": tab("T"), "Map": tab("Map"), "Q": "table Q\n\tpartition Q = m\n\t\tmode: directQuery\n\t\tsource = x\n"})
    caso("RLS: acha cada problema de papel", "checar_rls.py", [ruim], 1,
         ["nome-com-virgula", "libera-tudo", "permissao-alta", "termina-em-true", "username", "mapeamento-aberto",
          "email-literal", "directquery"])
    var = modelo("rls_var", {"V": "role V\n\tmodelPermission: read\n\ttablePermission P =\n\t\t\tVAR minhas = SELECTCOLUMNS ( "
                 "FILTER ( PP, PP[E] = USERPRINCIPALNAME () ), \"p\", PP[I] )\n\t\t\tRETURN COUNTROWS ( FILTER ( minhas, "
                 "PATHCONTAINS ( P[C], [p] ) ) ) > 0\n\n\ttablePermission PP = FALSE ()\n"}, {"P": tab("P"), "PP": tab("PP")})
    caso("RLS: variável da regra não é tabela de mapeamento", "checar_rls.py", [var], 0, ["0 achado"], ["mapeamento-aberto"])
    ols = modelo("rls_ols", {"O": "role O\n\tmodelPermission: read\n\ttablePermission Func\n\t\tcolumnPermission Salario\n\t\t\t"
                 "metadataPermission: none\n"}, {"Func": tab("Func")})
    caso("RLS: papel só de OLS não dá falso alarme", "checar_rls.py", [ols], 0, ["0 achado"])
    bi = modelo("rls_bi", {"B": "role B\n\tmodelPermission: read\n\ttablePermission T = [x] = 1\n"}, {"T": tab("T")},
                "relationship a\n\tsecurityFilteringBehavior: bothDirections\n\tfromColumn: F.x\n\ttoColumn: T.x\n\n"
                "relationship b\n\tsecurityFilteringBehavior: bothDirections\n\tfromColumn: G.x\n\ttoColumn: T.y\n")
    caso("RLS: duas relações bidirecionais de segurança na mesma tabela", "checar_rls.py", [bi], 0, ["bidirecional"])

    validador = SCRIPTS / "validar_tmdl.ps1"
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if shell:
        def validar(pasta):
            r = subprocess.run([shell, "-NoProfile", "-File", str(validador), str(pasta)], capture_output=True,
                               text=True, encoding="utf-8", errors="replace")
            return r.returncode, r.stdout + r.stderr
        codigo, _ = validar(bom)
        if codigo == 3:
            conferir("TMDL: validador pede o módulo SqlServer quando falta", True)
        else:
            codigo, texto = validar(bom)
            conferir("TMDL: pasta válida passa e lista as tabelas", codigo == 0 and "Regiao" in texto and "Meu" in texto, texto)
            quebrado = modelo("rls_quebrado", {}, {"R": "table R\n\tcolumn C\n\t\texpression = 1\n"})
            codigo, texto = validar(quebrado)
            conferir("TMDL: propriedade desconhecida dá erro e código 1", codigo == 1 and "ERRO" in texto, texto)


def testar_licoes_2360(T):
    """Fundo não registrado, parâmetro x consulta M, atualização, cartões divididos, --novo e --aplicar-fundos (18/12)."""
    gerador = SCRIPTS.parents[1] / "criar-relatorio/scripts/criar_esqueleto.py"

    def rodar_gerador(*args):
        return subprocess.run([sys.executable, str(gerador), *map(str, args)], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=ENV)

    base, fundos = T / "f236", T / "png236"
    rodar_gerador("--pasta", base, "--nome", "Loja", "--paginas", "Visão Geral", "--parametro", "Caminho=C:\\x")
    for nome in ("Loja - Início", "Loja - Visão Geral", "Loja - Sobre", "Loja - Dica de Ferramenta - Mini relatório (600x456)"):
        escrever(fundos / f"{nome}.png", "png")
    definicao = base / "Loja.Report/definition"
    expr = base / "Loja.SemanticModel/definition/expressions.tmdl"
    with open(expr, "a", encoding="utf-8") as f:
        f.write('\r\nexpression Cns = Table.PromoteHeaders(Csv.Document(File.Contents(Caminho), [Delimiter=","]))\r\n')
    fundo_msg, param_msg = "fundo de página não registrado", "parâmetro em expressions.tmdl sem meta"
    r = rodar_gerador("--pasta", base, "--aplicar-fundos", "--fundos", fundos)
    conferir("fundos: aplica em projeto já criado", r.returncode == 0 and len(json.loads(r.stdout)["com_fundo"]) == 4, r.stdout + r.stderr)
    caso("fundos registrados passam; consulta M com aspas não é parâmetro", "auditar_visuais.py", [definicao], 1,
         nao_tem=[fundo_msg, param_msg])
    rj = definicao / "report.json"
    dados = json.loads(rj.read_text(encoding="utf-8"))
    dados["resourcePackages"] = dados["resourcePackages"][:1]
    rj.write_text(json.dumps(dados), encoding="utf-8")
    caso("fundos ligados à mão sem registro reprovam", "auditar_visuais.py", [definicao], 1, [fundo_msg])

    def png_de(w, h):
        return b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + w.to_bytes(4, "big") + h.to_bytes(4, "big")

    dica_msg = "fundo da Dica com tamanho diferente"

    def pagina_dica(base):
        return json.loads(next((base / "Loja.Report/definition/pages").glob("*dica/page.json")).read_text(encoding="utf-8"))

    for n_, (nome, arquivos, esperado) in enumerate((
            ("uma Dica só, sem tamanho no nome", {"Loja - Dica de Ferramenta": (400, 304)}, (400, 304)),
            ("várias Dicas, escolhe a do tamanho da página", {
                "Loja - Dica de Ferramenta - Visual único (320x240)": (320, 240),
                "Loja - Dica de Ferramenta - Mini relatório (600x456)": (600, 456)}, (600, 456)))):
        pasta = T / f"dica{n_}"
        pasta.mkdir()
        for arq, tam in arquivos.items():
            (pasta / f"{arq}.png").write_bytes(png_de(*tam))
        for modo in ("criar", "aplicar"):
            b = T / f"dica{n_}_{modo}"
            r = rodar_gerador("--pasta", b, "--nome", "Loja", *(["--fundos", pasta] if modo == "criar" else []))
            if modo == "aplicar":
                r = rodar_gerador("--pasta", b, "--aplicar-fundos", "--fundos", pasta)
            pg = pagina_dica(b)
            conferir(f"dica ({modo}): {nome}", (pg["width"], pg["height"]) == esperado and "background" in pg.get("objects", {}),
                     r.stdout + r.stderr)
    errada = T / "dica0_criar/Loja.Report/definition"
    pj = next((errada / "pages").glob("*dica/page.json"))
    d_ = json.loads(pj.read_text(encoding="utf-8"))
    d_["width"], d_["height"] = 600, 456
    pj.write_text(json.dumps(d_), encoding="utf-8")
    caso("fundo da Dica de outro tamanho reprova", "auditar_visuais.py", [errada], 1, [dica_msg])

    def cartao(x, y, w, h, medida):
        v = visual("cardVisual", {"Data": {"projections": [campo("T", medida, "Measure")]}})
        v["position"] = {"x": x, "y": y, "width": w, "height": h}
        return v

    nicho, dividido = "cartão no nicho de atualização sem a medida", "indicadores divididos em mais de um cartão largo"
    duplos = [cartao(400, 128, 1500, 160, "Frete"), cartao(400, 304, 1500, 160, "Entregas")]
    d = relatorio(T / "c236", [cartao(1728, 48, 160, 32, "Momento da Atualização"), *duplos], pasta="P.Report")
    escrever(T / "c236/P.pbip", "{}")
    fixo, vazio = "cartão de última atualização num fundo de dados fixos", "espaço da última atualização vazio"
    ultima = cartao(1728, 48, 160, 32, "Última Atualização")
    for k, (nome, slots, visuais, tem, nao) in enumerate((
            ("fundo sem espaço e sem cartão: nada", ["pageNavigator"], duplos[:1], [], [fixo, vazio]),
            ("fundo sem espaço e com cartão: acusa", ["pageNavigator"], [ultima], [fixo], [vazio]),
            ("fundo com espaço e sem cartão: pergunta", ["pageNavigator", "lastRefreshCard"], duplos[:1], [vazio], [fixo]),
            ("fundo com espaço e com cartão: nada", ["pageNavigator", "lastRefreshCard"], [ultima], [], [fixo, vazio]),
            ("sem layout.json não conclui", None, duplos[:1], [], [fixo, vazio]),
            ("layout de outro formato não conclui", ["outro"], [ultima], [], [fixo, vazio]))):
        b = T / f"carimbo{k}"
        dc = relatorio(b, visuais, pasta="P.Report")
        escrever(b / "P.pbip", "{}")
        pj_ = next((dc / "pages").glob("*/page.json"))
        nome_pg = json.loads(pj_.read_text(encoding="utf-8")).get("displayName")
        escrever(b / "P.Report/StaticResources/RegisteredResources/f.png", "PNG")
        if slots is not None:
            escrever(b / "BB/X - f.png", "PNG")
            escrever(b / "BB/X - layout.json", json.dumps({"pages": [{"type": "body", "name": nome_pg, "png": "X - f.png", "slots": [{"kind": s_} for s_ in slots]}]}))
        _, saida_ = rodar("auditar_visuais.py", dc)
        conferir(f"carimbo: {nome}", "auditada" in saida_ and all(x in saida_ for x in tem) and not any(x in saida_ for x in nao), saida_)
    caso("data alternativa no nicho e cartões divididos aparecem", "auditar_visuais.py", [d], 1, [nicho, dividido])
    caso("--novo: cartões divididos viram pendência", "auditar_visuais.py", [d, "--novo"], 1, ["relatório novo: indicadores divididos"],
         ["[decidir] indicadores divididos"])


def testar_telas_e_modelos(T):
    """Falhas vistas num relatório gerado por outro agente: passavam com zero pendências."""
    def tabela(marcas, nomes=("A", "B")):
        projecoes = [dict(campo("Vendas", n), **({} if m is None else {"active": m})) for n, m in zip(nomes, marcas)]
        return visual("tableEx", {"Values": {"projections": projecoes}})

    parcial, longa, detalhe = "em só parte das colunas", "texto longo sem largura", "sem página de Detalhe nem Dica"
    for i, (nome, v, tem, nao_tem) in enumerate((
            ("active em parte das colunas reprova", tabela((True, None)), [parcial], []),
            ("active em todas não é acusado", tabela((True, True)), [], [parcial]),
            ("tabela sem active não é acusada", tabela((None, None)), [], [parcial]),
            ("coluna de URL sem largura pergunta", tabela((None, None), ("A", "URL da Ficha")), [longa], []),
    )):
        caso(f"tela: {nome}", "auditar_visuais.py", [relatorio(T / f"tela{i}", [v])], 1, tem, nao_tem)

    cartao = visual("cardVisual", {"Data": {"projections": [campo("Atualização", "Última Atualização", "Measure")]}})
    msg = "cartão de atualização fora do modelo"
    caso("tela: cartão de atualização sem formato reprova", "auditar_visuais.py",
         [relatorio(T / "cartao", [cartao])], 1, [msg])
    cartao["visual"]["objects"] = {"label": [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}]}
    cartao["visual"]["visualContainerObjects"]["padding"] = [{"properties": {**{k: lit("0D") for k in ("top", "left", "right")}, "bottom": lit("8D")}}]
    cartao["visual"]["objects"].update(value=[{"properties": {"horizontalAlignment": lit("'center'")}, "selector": {"id": "default"}}],
                                       layout=[{"properties": {"alignment": lit("'middle'")}}])
    caso("tela: cartão de atualização no modelo passa", "auditar_visuais.py",
         [relatorio(T / "cartao_ok", [cartao])], 0, ["0 pendência"], [msg])
    for n, baixo, saida, tem, nao_tem in (("8 embaixo (texto centralizado) passa", "8D", 0, ["0 pendência"], [msg]),
                                          ("0 embaixo reprova (fica 3 px abaixo)", "0D", 1, [msg], []),
                                          ("6 embaixo reprova", "6D", 1, [msg], [])):
        cartao["visual"]["visualContainerObjects"]["padding"][0]["properties"]["bottom"] = lit(baixo)
        caso(f"tela: cartão de atualização com {n}", "auditar_visuais.py",
             [relatorio(T / f"cartao_{baixo}", [cartao])], saida, tem, nao_tem)

    r = relatorio(T / "paginas", [visual("clusteredBarChart")])
    segunda = r / "pages" / ("q" * 20)
    escrever(segunda / "page.json", json.dumps({"displayName": "Página 2"}, ensure_ascii=False))
    escrever(segunda / "visuals/a/visual.json", json.dumps(dict(visual("clusteredBarChart"), name="a")))
    caso("tela: duas páginas de dados sem Detalhe nem Dica perguntam", "auditar_visuais.py", [r], 0, [detalhe])
    escrever(r / "pages/dica/page.json", json.dumps({"displayName": "Dica", "type": "Tooltip"}))
    caso("tela: com Dica não pergunta", "auditar_visuais.py", [r], 1, ["Dica sem cartão"], [detalhe])

    r = relatorio(T / "foto", [visual()])
    env = dict(ENV, DAA_TELAS=str(T / "marcas"))

    def telas(nome, tem, nao_tem=()):
        caso(f"tela: {nome}", "auditar_visuais.py", [r], 0, tem, nao_tem, env=env)

    telas("sem captura avisa", ["Telas NÃO conferidas"])
    rodar("marca_telas.py", r, "--gravar", rodar("marca_telas.py", r, env=env)[1].strip(), env=env)
    telas("com captura não avisa", ["Telas capturadas"], ["NÃO conferidas"])
    os.utime(real(next((r / "pages").rglob("visual.json"))))
    telas("só a data do arquivo mudar não derruba a marca", ["Telas capturadas"])
    escrever(r / "pages" / ("p" * 20) / "page.json", json.dumps({"displayName": "Outra"}))
    telas("página mudada depois da captura avisa", ["Telas NÃO conferidas"])
    conferir("tela: a marca fica fora do projeto", not (r.parent / ".pbi").exists())


    sobre = {"displayName": "Sobre"}
    msg = "Versão ou Data da Sobre fora do centro"
    caixa = visual(largura=200)
    caixa["position"]["height"] = 40
    caso("nicho: Versão sem recuo no topo reprova", "auditar_visuais.py",
         [relatorio(T / "versao", [caixa], pagina_json=sobre)], 1, [msg])
    caixa["visual"]["visualContainerObjects"]["padding"] = [{"properties": {"top": lit("8D")}}]
    caso("nicho: Versão com recuo 8 passa", "auditar_visuais.py",
         [relatorio(T / "versao_ok", [caixa], pagina_json=sobre)], 0, ["0 pendência"], [msg])

    r = relatorio(T / "ajustes", [visual()])
    msg = "sem o bloco settings"
    escrever(r / "report.json", "{}")
    caso("nicho: report.json sem settings reprova", "auditar_visuais.py", [r], 1, [msg])
    escrever(r / "report.json", json.dumps({"settings": {"useStylableVisualContainerHeader": True}}))
    caso("nicho: report.json com settings passa", "auditar_visuais.py", [r], 0, ["0 pendência"], [msg])


    lista = visual("slicer")
    lista["position"]["height"] = 64
    lista["visual"]["objects"] = {"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                                  "header": [{"properties": {"show": lit("false")}}]}
    lista["visual"]["visualContainerObjects"]["title"] = [{"properties": {"show": lit("true")}}]
    msg = "segmentação baixa demais"
    caso("tela: segmentação baixa com título reprova", "auditar_visuais.py", [relatorio(T / "baixa", [lista])], 1, [msg])
    lista["visual"]["visualContainerObjects"]["title"] = [{"properties": {"show": lit("false")}}]
    caso("tela: segmentação baixa sem título passa", "auditar_visuais.py", [relatorio(T / "baixa_ok", [lista])], 1, [], [msg])

    menu = visual("pageNavigator")
    msg = "menu de páginas com fundo ou borda"
    del menu["visual"]["visualContainerObjects"]["border"]
    caso("tela: menu sem desligar a borda reprova", "auditar_visuais.py", [relatorio(T / "menu", [menu])], 1, [msg])
    menu["visual"]["visualContainerObjects"]["border"] = [{"properties": {"show": lit("false")}}]
    caso("tela: menu sem fundo e borda passa", "auditar_visuais.py", [relatorio(T / "menu_ok", [menu])], 0, [], [msg])

    texto = visual(largura=1496)
    texto["position"]["height"] = 64
    frase = {"textRuns": [{"value": "Consulte os líderes de cada lista.", "textStyle": {"fontSize": "16pt"}}]}
    texto["visual"]["objects"] = {"general": [{"properties": {"paragraphs": [frase, frase]}}]}
    msg = "caixa de texto menor que o texto"
    caso("tela: texto que não cabe reprova", "auditar_visuais.py", [relatorio(T / "rola", [texto])], 1, [msg])
    texto["position"]["height"] = 80
    caso("tela: texto que cabe passa", "auditar_visuais.py", [relatorio(T / "rola_ok", [texto])], 0, [], [msg])


    # Desktop dez/2026: botões de ação ligados em tabela e matriz de análise; só o dicionário os desliga
    tabela = visual("tableEx")
    del tabela["visual"]["visualContainerObjects"]["actionButtonSection"]
    msg = "botões de ação ligados"
    caso("botões: tabela de análise com botões passa", "auditar_visuais.py", [relatorio(T / "botoes", [tabela])], 1, [], [msg])
    dic = visual("tableEx", {"Values": {"projections": [campo("Dicionário", "Campo/Medida")]}})
    dic["position"] = {"x": 656, "y": 656, "width": 608, "height": 312}
    dic["visual"]["visualContainerObjects"].update({k: [{"properties": {"show": lit("false")}}] for k in ("background", "border")})
    dic["visual"]["visualContainerObjects"]["padding"] = [{"properties": {k: lit("8D") for k in ("top", "bottom", "left", "right")}}]
    dic["visual"]["objects"]["columnHeaders"] = [{"properties": {"columnAdjustment": lit("'growToFit'"), "backColor": {}}}]
    del dic["visual"]["visualContainerObjects"]["actionButtonSection"]
    caso("botões: dicionário com botões reprova", "auditar_visuais.py", [relatorio(T / "botoes_dic", [dic], pagina_json={"displayName": "Sobre"})], 1, ["dicionário com botões de ação ligados"])

    caixa = visual("textbox")
    caixa["visual"]["objects"]["general"] = [{"properties": {"paragraphs": [{"textRuns": [{"value": "1.001"}], "horizontalTextAlignment": "Center"}]}}]
    caso("texto: alinhamento com C maiúsculo reprova", "auditar_visuais.py", [relatorio(T / "alin", [caixa])], 1, ["alinhamento de texto com valor fora"])
    caixa["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["horizontalTextAlignment"] = "center"
    caso("texto: alinhamento center passa", "auditar_visuais.py", [relatorio(T / "alin_ok", [caixa])], 0, [], ["alinhamento de texto com valor fora"])

    msg = "botão de ação sem ação"
    sem_acao = visual("actionButton", sem_consulta=True)
    caso("botão: sem visualLink reprova", "auditar_visuais.py", [relatorio(T / "btn_sem", [sem_acao])], 1, [msg])
    com_acao = visual("actionButton", sem_consulta=True)
    com_acao["visual"]["visualContainerObjects"]["visualLink"] = [{"properties": {"show": lit("true"), "type": lit("'Back'")}}]
    for grupo in ("background", "border"):
        com_acao["visual"]["visualContainerObjects"][grupo] = [{"properties": {"show": lit("false")}}]
    caso("botão: Voltar com ação passa", "auditar_visuais.py", [relatorio(T / "btn_com", [com_acao])], 0, [], [msg])
    desligado = visual("actionButton", sem_consulta=True)
    desligado["visual"]["visualContainerObjects"]["visualLink"] = [{"properties": {"show": lit("false"), "type": lit("'Back'")}}]
    caso("botão: ação desligada reprova", "auditar_visuais.py", [relatorio(T / "btn_off", [desligado])], 1, [msg])

    # botão de favorito: o alvo precisa existir (o RESET de um exemplo apontava para um favorito apagado)
    msg = "aponta para favorito que não existe"
    fav = visual("actionButton", sem_consulta=True)
    fav["visual"]["visualContainerObjects"]["visualLink"] = [{"properties": {"show": lit("true"), "type": lit("'Bookmark'"), "bookmark": lit("'BookmarkAbc'")}}]
    for grupo in ("background", "border"):
        fav["visual"]["visualContainerObjects"][grupo] = [{"properties": {"show": lit("false")}}]
    pasta_fav = relatorio(T / "fav_sem", [fav])
    caso("favorito: botão para favorito inexistente reprova", "auditar_visuais.py", [pasta_fav], 1, [msg])
    pasta_ok = relatorio(T / "fav_ok", [fav])
    escrever(pasta_ok / "bookmarks" / "BookmarkAbc.bookmark.json", json.dumps({"name": "BookmarkAbc", "displayName": "Abc"}), "utf-8")
    caso("favorito: botão para favorito existente passa", "auditar_visuais.py", [pasta_ok], 0, [], [msg])

    # passeio guiado: relatório com barra de filtros e sem passeio gera pergunta; com as imagens do passeio, não
    msg = "sem passeio guiado"
    segs = [visual("slicer", sem_consulta=True), visual("slicer", sem_consulta=True)]
    caso("passeio: filtros sem passeio perguntam", "auditar_visuais.py", [relatorio(T / "ps_sem", segs)], 1, [msg])
    com_ps = relatorio(T / "ps_com", segs)
    escrever(com_ps.parent / "StaticResources/RegisteredResources/passeio_pppppppppppppppppppp_0.png", "x", "utf-8")
    caso("passeio: com as imagens do passeio não pergunta", "auditar_visuais.py", [com_ps], 1, [], [msg])
    outra = relatorio(T / "ps_outra", segs)
    escrever(outra.parent / "StaticResources/RegisteredResources/passeio_outra_0.png", "x", "utf-8")
    caso("passeio: o passeio de outra página não vale para esta", "auditar_visuais.py", [outra], 1, [msg])
    caso("passeio: um filtro só não pergunta", "auditar_visuais.py", [relatorio(T / "ps_um", segs[:1])], 1, [], [msg])

    # unidade de exibição ausente (automática) também reprova; 1D passa
    msg = "unidade de exibição automática"
    proj = {"Y": {"projections": [{"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "V"}}, "Property": "M"}}, "queryRef": "V.M"}]}}
    kpi = visual("kpi", {"Indicator": proj["Y"]})
    caso("unidade: KPI sem unidade reprova", "auditar_visuais.py", [relatorio(T / "u_kpi", [kpi])], 1, [msg])
    kpi_ok = visual("kpi", {"Indicator": proj["Y"]})
    kpi_ok["visual"]["objects"] = {"indicator": [{"properties": {"indicatorDisplayUnits": lit("1D")}}]}
    caso("unidade: KPI com Nenhum passa", "auditar_visuais.py", [relatorio(T / "u_kpi_ok", [kpi_ok])], 0, [], [msg])
    graf = visual("lineStackedColumnComboChart", proj)
    caso("unidade: gráfico sem unidade no eixo reprova", "auditar_visuais.py", [relatorio(T / "u_graf", [graf])], 1, [msg])
    graf_ok = visual("lineStackedColumnComboChart", proj)
    graf_ok["visual"]["objects"] = {"valueAxis": [{"properties": {"labelDisplayUnits": lit("1D")}}]}
    caso("unidade: gráfico com Nenhum no eixo passa", "auditar_visuais.py", [relatorio(T / "u_graf_ok", [graf_ok])], 0, [], [msg])
    graf_off = visual("lineStackedColumnComboChart", proj)
    graf_off["visual"]["objects"] = {"valueAxis": [{"properties": {"show": lit("false")}}]}
    caso("unidade: eixo de valores oculto não reprova", "auditar_visuais.py", [relatorio(T / "u_graf_off", [graf_off])], 0, [], [msg])

    # recurso (PNG de fundo) citado pela página e ausente da pasta reprova; presente passa
    msg = "recurso citado e ausente"
    fundo = {"displayName": "Dica", "objects": {"background": [{"properties": {"image": {"image": {"url": {"expr": {"ResourcePackageItem": {
        "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": "fundo.png"}}}}}}}]}}
    caso("recurso: PNG citado e ausente reprova", "auditar_visuais.py",
         [relatorio(T / "rec_falta", [], pagina_json=fundo)], 1, [msg])
    rel_ok = relatorio(T / "rec_ok", [], pagina_json=fundo)
    escrever(rel_ok.parent / "StaticResources/RegisteredResources/fundo.png", "png")
    caso("recurso: PNG presente passa", "auditar_visuais.py", [rel_ok], 0, [], [msg])

    cols = {"Values": {"projections": [{"field": {"Column": {"Expression": {"SourceRef": {"Entity": "V"}}, "Property": n}}, "queryRef": f"V.{n}"} for n in ("A", "B")]}}
    tabela = visual("tableEx", cols)
    tabela["visual"]["objects"] = {"columnHeaders": [{"properties": {"autoSizeColumnWidth": lit("false")}}],
        "columnWidth": [{"properties": {"value": lit("200D")}, "selector": {"metadata": f"V.{n}"}} for n in ("A", "B")]}
    msg = "soma das larguras das colunas sem folga"
    caso("devolutiva: colunas sem folga avisa", "auditar_visuais.py", [relatorio(T / "larg", [tabela])], 1, [msg])

    img = visual("image", sem_consulta=True)
    img["visual"]["objects"] = {"imageScaling": [{"properties": {"imageScalingType": lit("'Fit'")}}]}
    msg = "imagem esticada"
    caso("devolutiva: imageScaling sem fit reprova", "auditar_visuais.py", [relatorio(T / "img", [img])], 1, [msg])
    img["visual"]["objects"]["image"] = [{"properties": {"fit": lit("'Fit'")}}]
    caso("devolutiva: image.fit passa", "auditar_visuais.py", [relatorio(T / "img_ok", [img])], 0, [], [msg])

    tmdl = "table V\n\n\tcolumn Mes\n\t\tsortByColumn: Ordem\n\n\tcolumn Ordem\n\t\tisHidden\n\t\tisAvailableInMdx: false\n"
    m = modelo(T / "mdx", {"V": tmdl})
    r = relatorio(T / "mdx_r", [visual()])
    caso("devolutiva: ordenação sem MDX reprova", "check_visual_bindings.py", [m, r], 1, ["V[Ordem]"])


def testar_uso_real(T):
    """Tema base, moeda sem aspas, filtro de Detalhe salvo e objetos a mais em Início e Sobre."""
    for nome, formato, saida, tem in (("US$ sem aspas reprova", "US$ #,0", 1, ["1 formato(s) com letra solta"]),
                                      ("US$ entre aspas passa", '"US$" #,0', 0, ["0 formato(s) com letra solta"]),
                                      ("data passa", "dd/MM/yyyy", 0, ["0 formato(s) com letra solta"]),
                                      ("notação científica passa", "0.00E+00", 0, ["0 formato(s) com letra solta"])):
        texto = f"table Vendas\n\n\tcolumn Data\n\t\tsourceColumn: Data\n\n\tmeasure M = 1\n\t\tformatString: {formato}\n"
        caso(f"moeda: {nome}", "checar_medidas.py", [modelo(T / f"moeda {nome}", {"Vendas": texto})], saida, tem)

    msg = "filtro de Detalhe salvo"
    for nome, extra, tem, nao in (("com item avisa", {"filter": {"Where": [1]}}, [msg], []),
                                  ("sem condição passa", {}, [], [msg])):
        pagina = {"displayName": "Detalhe", "filterConfig": {"filters": [{"howCreated": "Drillthrough", **extra}]}}
        caso(f"detalhe: {nome}", "auditar_visuais.py", [relatorio(T / f"det {nome}", [visual()], pagina_json=pagina)],
             0, tem, nao)
    msg = "objeto além do padrão"
    for nome, vs, tem, nao in (("cartão extra avisa", [visual("cardVisual"), visual("cardVisual")], [msg], []),
                               ("navegador e atualização passam", [visual("pageNavigator"), visual("cardVisual")], [], [msg])):
        caso(f"início: {nome}", "auditar_visuais.py",
             [relatorio(T / f"ini {nome}", vs, pagina_json={"displayName": "Início"})], 0, tem, nao)

    msg = "caixa de texto por cima do texto do fundo da Sobre"
    for nome, caixa, saida, tem, nao in (("sobre a Fonte de Dados reprova", (56, 664, 568, 48), 1, [msg], []),
                                         ("na Versão não é acusada", (1672, 672, 200, 40), 1, ["Versão ou Data da Sobre fora"], [msg])):
        v = visual("textbox")
        v["position"] = dict(zip(("x", "y", "width", "height"), caixa))
        caso(f"sobre: caixa de texto {nome}", "auditar_visuais.py",
             [relatorio(T / f"sob {nome}", [v], pagina_json={"displayName": "Sobre"})], saida, tem, nao)

    fluent = T / "temas/Fluent2-CY26SU11.json"
    escrever(fluent, '{"name": "Fluent2-CY26SU11"}')
    meu = T / "temas/Tema.json"
    escrever(meu, '{"dataColors": ["#000000"], "textClasses": {"title": {"fontSize": 20}}}')
    env = dict(ENV, PBI_BASE_THEMES=str(fluent.parent))
    definicao = relatorio(T / "tema", [visual()])
    escrever(definicao / "report.json", json.dumps({"themeCollection": {"baseTheme": {"name": "CY24SU06"}},
                                                    "settings": {"useStylableVisualContainerHeader": True}}))
    navegador = definicao / "pages" / ("p" * 20) / "visuals" / ("n" * 20) / "visual.json"
    escrever(navegador, json.dumps(dict(visual("pageNavigator"), name="n" * 20)))
    caso("tema: base clássica reprova", "auditar_visuais.py", [definicao], 1, ["não é o Fluent 2"], env=env)
    caso("tema: sem tema personalizado reprova", "auditar_visuais.py", [definicao, "--tema", meu], 1,
         ["sem o Tema.json da Ficha"], env=env)
    antes = foto(T / "tema")
    codigo, texto = rodar("aplicar_tema_base.py", definicao.parent, "--tema", meu, env=env)
    conferir("tema: ensaio não grava", codigo == 0 and foto(T / "tema") == antes, texto)
    codigo, texto = rodar("aplicar_tema_base.py", definicao.parent, "--tema", meu, "--aplicar", env=env)
    conferir("tema: aplica Fluent 2 e o Tema.json (feche o Desktop)", codigo == 0, texto)
    caso("tema: aplicado passa", "auditar_visuais.py", [definicao, "--tema", meu], 0, ["0 pendência"],
         ["Fluent 2", "Tema.json"], env=env)
    estados = json.loads(ler(navegador))["visual"]["objects"].get("text", [])
    conferir("tema: navegador da base clássica sem margem em cima e embaixo, nos 4 estados",
             len(estados) == 4 and all(e["properties"].get("topMargin") == lit("0L")
                                       and e["properties"].get("bottomMargin") == lit("0L") for e in estados),
             str(estados))
    gravado = json.loads(ler(definicao / "report.json"))["themeCollection"]["baseTheme"]["reportVersionAtImport"]
    conferir("tema: versões casam com a edição", gravado == {"visual": "2.15.0", "report": "3.4.0", "page": "2.3.1"},
             str(gravado))
    escrever(meu, '{"dataColors": ["#000000"], "textClasses": {"title": {"fontSize": 12}}}')
    caso("tema: fonte diferente da Ficha reprova", "auditar_visuais.py", [definicao, "--tema", meu], 1, ["tamanhos de fonte"], env=env)

    # nome com acento em StaticResources quebra o Publicar e o Salvar como .pbix
    acentuado = T / "temas/Inventário de Emissões - Tema.json"
    escrever(acentuado, ler(meu))
    for nome, antigo, args in (("tema novo com acento", None, ["--tema", acentuado]),
                               ("tema já registrado com acento, sem --tema", "Emissões.json", []),
                               ("tema já registrado com acento, com --tema", "Emissões.json", ["--tema", acentuado])):
        d = relatorio(T / f"acento {nome}", [visual()])
        registrados = d.parent / "StaticResources/RegisteredResources"
        colecao = {"baseTheme": {"name": "CY24SU06"}}
        if antigo:
            colecao["customTheme"] = {"name": antigo, "type": "RegisteredResources"}
            escrever(registrados / antigo, ler(meu))
        escrever(d / "report.json", json.dumps({"themeCollection": colecao}))
        codigo, texto = rodar("aplicar_tema_base.py", d.parent, *args, "--aplicar", env=env)
        rel = json.loads(ler(d / "report.json"))
        final = rel["themeCollection"].get("customTheme", {}).get("name", "")
        arquivos = [a.name for a in registrados.glob("*")]
        itens = [i["name"] for p in rel["resourcePackages"] for i in p["items"] if i["type"] == "CustomTheme"]
        conferir(f"acento: {nome} vira nome sem acento, registrado e sem o arquivo antigo",
                 codigo == 0 and final.isascii() and final.endswith(".json") and arquivos == [final] and itens == [final],
                 f"{final} {arquivos} {itens} {texto}")

    msg = "nome de arquivo com acento em StaticResources"
    for nome, arquivo, saida in (("recurso com acento reprova", "Visão Geral.png", 1),
                                 ("recurso sem acento passa", "Visao_Geral.png", 0)):
        d = relatorio(T / f"rec {nome}", [visual()])
        escrever(d.parent / "StaticResources/RegisteredResources" / arquivo, "png")
        caso(f"acento: {nome}", "auditar_visuais.py", [d], saida, [msg] if saida else [], [] if saida else [msg])


def testar_licoes_da_devolutiva(T):
    """Dicionário que ficou para trás, cabeçalho com nome técnico e captura com cache velho."""
    import base64
    import zlib

    vendas = ("/// Vendas do mês.\ntable Vendas\n\n\t/// Data da venda.\n\tcolumn Data\n\t\tsourceColumn: Data\n\n"
              "\t/// Soma o faturado.\n\tmeasure Faturado = SUM ( Vendas[Valor] )\n\t\tformatString: #,0\n")
    certas = [["Vendas", "Vendas do mês.", "Campo", "Data", "", "Data da venda.", "Date"],
              ["Vendas", "Vendas do mês.", "Medida", "Faturado", "SUM ( Vendas[Valor] )", "Soma o faturado.", "Number"]]

    def dicionario(linhas):
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        b64 = base64.b64encode(c.compress(json.dumps(linhas, ensure_ascii=False).encode()) + c.flush()).decode()
        return ("table Dicionário\n\n\tpartition Dicionário = m\n\t\tmode: import\n\t\tsource =\n"
                f"\t\t\t\tTable.FromRows(Json.Document(Binary.Decompress(Binary.FromText(\"{b64}\", BinaryEncoding.Base64), "
                "Compression.Deflate)))\n")

    def variar(i, valor):
        linhas = [list(x) for x in certas]
        linhas[0 if i in (5,) else 1][i] = valor
        return linhas

    for nome, linhas, saida, tem in (
        ("dicionário que confere passa", certas, 0, ["confere"]),
        ("descrição diferente da /// reprova", variar(5, "Texto antigo."), 1, ["Descrição diferente em Vendas[Data]"]),
        ("fórmula velha reprova", variar(4, "SUM ( Vendas[Outra] )"), 1, ["Fórmula diferente em Vendas[Faturado]"]),
        ("linha que falta reprova", certas[:1], 1, ["Falta no dicionário: Vendas[Faturado]"]),
        ("linha que sobra reprova", certas + [["Vendas", "Vendas do mês.", "Campo", "Velha", "", "x", "Text"]], 1,
         ["Sobra no dicionário"]),
    ):
        m = modelo(T / f"dic {nome}", {"Vendas": vendas, "Dicionário": dicionario(linhas)})
        caso(f"dicionário: {nome}", "conferir_dicionario.py", [m], saida, tem)
    m = modelo(T / "dic sem tabela", {"Vendas": vendas})
    caso("dicionário: sem a tabela Dicionário sai 2", "conferir_dicionario.py", [m], 2, ["não encontrada"])

    # cabeçalho de tabela com o nome técnico da coluna
    def tabela(nome_coluna, display=None):
        pr = campo("Vendas", nome_coluna)
        if display:
            pr["displayName"] = display
        return visual("tableEx", {"Values": {"projections": [pr]}}, largura=800)

    n = 0

    def auditar(nome, visuais, tem=(), nao_tem=()):
        nonlocal n
        n += 1
        caso(f"cabeçalho: {nome}", "auditar_visuais.py", [relatorio(T / f"cab_tab{n}", visuais)], 1, tem, nao_tem)

    msg_p = "nome técnico da coluna entre parênteses"
    msg_o = "outra tabela a chama de outro nome"
    auditar("parênteses sem displayName avisa", [tabela("Categoria (Clássica)")], tem=[msg_p])
    auditar("parênteses com displayName não avisa", [tabela("Categoria (Clássica)", "Categoria")], nao_tem=[msg_p, msg_o])
    auditar("nome diferente em outra tabela avisa", [tabela("Categoria (Clássica)", "Categoria"), tabela("Categoria (Clássica)")],
            tem=[msg_o])
    auditar("nome simples sem displayName não avisa", [tabela("Região"), tabela("Região")], nao_tem=[msg_p, msg_o])

    # motor: o refresh avisa quando o Desktop espera a pessoa
    motor = (SCRIPTS / "consulta_motor.ps1").read_text(encoding="utf-8-sig")
    fonte = (SCRIPTS.parent / "references/conferir-numeros-na-fonte.md").read_text(encoding="utf-8")
    conferir("motor: avisa e limita a espera do refresh",
             all(t in motor for t in ("$AvisoApos", "$Limite", "Wait-Job", "Suporte a Criptografia")))
    conferir("fonte SQL: referência cita as duas janelas e a leitura só leitura",
             all(t in fonte for t in ("Suporte a Criptografia", "Usar minhas credenciais atuais", "ApplicationIntent ReadOnly")))

    # captura: o parâmetro que descarta o cache velho da cópia precisa existir
    texto = (SCRIPTS / "capturar_relatorio.ps1").read_text(encoding="utf-8-sig")
    conferir("captura: -Atualizar descarta o cache da cópia",
             "[switch]$Atualizar" in texto and "Remove-Item -LiteralPath $cacheCopia" in texto)


def testar_checagens_2310(T):
    """Caixa de texto sobre objeto na Sobre, título da Dica por medida de valor e Dica sem gráfico."""
    n = 0

    def posicionar(v, x, y, w, h):
        v["position"] = {"x": x, "y": y, "width": w, "height": h}
        return v

    def auditar(nome, visuais, pagina, tem=(), nao_tem=(), dax=None, saida=None):
        nonlocal n
        n += 1
        base = T / f"c2310_{n}"
        if dax is not None:
            escrever(base / "X.SemanticModel/definition/tables/Vendas.tmdl",
                     f"table Vendas\n\n\tmeasure Selecao = {dax}\n\t\tformatString: 0\n")
        caso(f"2.31.0: {nome}", "auditar_visuais.py", [relatorio(base, visuais, pasta="X.Report", pagina_json=pagina)],
             saida if saida is not None else 1 if any("caixa de texto" in t for t in tem) else 0, tem, nao_tem)

    sobre = {"displayName": "Sobre"}
    msg = "caixa de texto sobre outro objeto"
    caixa = lambda x, y: posicionar(visual("textbox"), x, y, 400, 168)
    auditar("duas caixas de texto sobrepostas na Sobre reprovam", [caixa(0, 0), caixa(200, 80)], sobre, tem=[msg])
    auditar("caixas lado a lado na Sobre não reprovam", [caixa(0, 0), caixa(400, 0)], sobre, nao_tem=[msg])
    auditar("sobreposição fora de Início e Sobre não é cobrada", [caixa(0, 0), caixa(200, 80)], {"displayName": "Vendas"}, nao_tem=[msg])

    dica = {"displayName": "Dica", "type": "Tooltip"}
    titulo = {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "Vendas"}}, "Property": "Selecao"}}}

    def cartao():
        v = visual("cardVisual", {"Data": {"projections": [campo("Vendas", "Selecao", "Measure")]}})
        v["visual"]["visualContainerObjects"]["title"] = [{"properties": {"show": lit("true"), "text": titulo}}]
        return v

    grafico = visual("clusteredBarChart", {"Category": {"projections": [campo("Vendas", "Selecao", "Measure")]}})
    valor, escolha = "SUM ( Vendas[Valor] )", 'SELECTEDVALUE ( Vendas[Nome], "Todos" )'
    t_valor = "título da Dica vem de medida de valor"
    t_grafico = "Dica sem gráfico"
    auditar("título de Dica por medida de valor pergunta", [cartao(), grafico], dica, tem=[t_valor], dax=valor)
    auditar("título de Dica por SELECTEDVALUE não pergunta", [cartao(), grafico], dica, nao_tem=[t_valor], dax=escolha)
    auditar("Dica só com cartão pergunta pelo gráfico", [cartao()], dica, tem=[t_grafico], dax=escolha)
    calculo = visual("pivotTable", {"Values": {"projections": [
        {"field": {"NativeVisualCalculation": {"Language": "dax", "Expression": "RUNNINGSUM([Valor])", "Name": "Acumulado"}},
         "queryRef": "Acumulado"}]}}, largura=800)
    auditar("cálculo visual (NativeVisualCalculation) não derruba a auditoria", [calculo], {"displayName": "Página 1"},
            nao_tem=["Traceback", "AttributeError"], saida=1)
    auditar("Dica com cartão e gráfico não pergunta", [cartao(), grafico], dica, nao_tem=[t_grafico], dax=escolha)


def mensagens_do_auditor():
    """Começo (parte fixa) de cada mensagem de achado de auditar_visuais.py, lido do código."""
    fonte = (SCRIPTS / "auditar_visuais.py").read_text(encoding="utf-8")
    achadas = []
    for m in re.finditer(r'(?:achados|decidir)\[(f?)"((?:[^"\\]|\\.)*)"(?:\]|\s*\+)', fonte):
        achadas.append(m[2].split("{")[0] if m[1] else m[2])
    achadas += re.findall(r'"(medida SVG[^"{]*)', fonte)
    return sorted(set(achadas))


def testar_licoes_2640(T):
    """Republicação de 22 relatórios (28/12): rosca, mês em período de dois anos e data cortada com medida de outro nome."""
    msg = "pizza ou rosca fora do padrão"
    for k, (nome, tipo, legenda, estilo, ruim) in enumerate((
            ("rosca no padrão", "donutChart", "false", "'Category, percent of total'", False),
            ("rosca com legenda", "donutChart", "true", "'Category, percent of total'", True),
            ("pizza só com percentual", "pieChart", "false", "'Percent of total'", True),
            ("rosca sem nada gravado", "donutChart", None, None, True))):
        v = visual(tipo, {"Category": {"projections": [campo("Loja", "Canal")]}, "Y": {"projections": [campo("Vendas", "Faturado", "Measure")]}})
        if legenda:
            v["visual"].setdefault("objects", {}).update(legend=[{"properties": {"show": lit(legenda)}}], labels=[{"properties": {"labelStyle": lit(estilo)}}])
        _, saida = rodar("auditar_visuais.py", relatorio(T / f"rosca{k}", [v]))
        conferir(f"2.64: {nome}", (msg in saida) == ruim and "Traceback" not in saida, saida)

    def periodo(anos):
        agora = {"Now": {}}
        amanha = {"DateAdd": {"Expression": agora, "Amount": 1, "TimeUnit": 0}}
        limite = {"LowerBound": {"DateSpan": {"Expression": {"DateAdd": {"Expression": amanha, "Amount": -1, "TimeUnit": 3}}, "TimeUnit": 0}},
                  "UpperBound": {"DateSpan": {"Expression": agora, "TimeUnit": 0}}}
        onde = {"Between": limite} if anos else {"Comparison": {"ComparisonKind": 0, "Right": {"DateSpan": {"Expression": agora, "TimeUnit": 3}}}}
        s = visual("slicer", {"Values": {"projections": [campo("Calendário", "Data")]}})
        s["visual"]["objects"] = {"data": [{"properties": {"mode": lit("'RelativeDatePicker'")}}],
                                  "general": [{"properties": {"filter": {"filter": {"Where": [{"Condition": onde}]}}}}]}
        return s

    msg = "eixo só com o mês num período que cruza dois anos"
    for k, (nome, anos, eixo, serie, ignora, ruim) in enumerate((
            ("mês no último ano", True, "Mês", None, False, True), ("mês abreviado", True, "Mês Abreviado", None, False, True),
            ("Ano/Mês", True, "Ano/Mês", None, False, False), ("Mês/Ano", True, "Mês/Ano", None, False, False),
            ("mês com o ano na legenda", True, "Mês", "Ano", False, False),
            ("mês em este ano", False, "Mês", None, False, False), ("gráfico que ignora a data", True, "Mês", None, True, False))):
        papeis = {"Category": {"projections": [campo("Calendário", eixo)]}, "Y": {"projections": [campo("Vendas", "Faturado", "Measure")]}}
        if serie:
            papeis["Series"] = {"projections": [campo("Calendário", serie)]}
        g = visual("columnChart", papeis)
        pagina = {"displayName": "Vendas"}
        if ignora:
            pagina["visualInteractions"] = [{"source": f"{0:020d}", "target": f"{1:020d}", "type": "NoFilter"}]
        _, saida = rodar("auditar_visuais.py", relatorio(T / f"mes{k}", [periodo(anos), g], pagina_json=pagina))
        conferir(f"2.64: {nome}", (msg in saida) == ruim and "[decidir] eixo de tempo" in saida and "Traceback" not in saida, saida)

    msg = "cartão de atualização sem as margens internas"
    for k, (nome, x, margem, ruim) in enumerate((("data com outro nome e margem padrão", 1728, None, True),
                                                 ("data com outro nome e margem zero", 1728, "0L", False),
                                                 ("cartão fora do nicho", 400, None, False))):
        v = visual("cardVisual", {"Data": {"projections": [campo("T", "Atualização", "Measure")]}})
        v["position"] = {"x": x, "y": 48, "width": 160, "height": 32}
        if margem:
            v["visual"]["objects"] = {"padding": [{"properties": {**{m: lit(margem) for m in ("topMargin", "leftMargin", "rightMargin", "bottomMargin")},
                                                                  "paddingIndividual": lit("true")}, "selector": {"metadata": "T.Atualização"}}]}
        _, saida = rodar("auditar_visuais.py", relatorio(T / f"data{k}", [v]))
        conferir(f"2.64: {nome}", (msg in saida) == ruim and "Traceback" not in saida, saida)
    for tam, ruim in (("10D", True), ("12D", False)):
        v = visual("cardVisual", {"Data": {"projections": [campo("T", "Atualização", "Measure")]}})
        v["position"] = {"x": 1728, "y": 48, "width": 160, "height": 32}
        v["visual"]["objects"] = {"value": [{"properties": {"fontSize": lit(tam)}, "selector": {"id": "default"}}]}
        _, saida = rodar("auditar_visuais.py", relatorio(T / f"tam{tam}", [v]))
        conferir(f"2.64: data em {tam}", ("letra fora do tamanho 12" in saida) == ruim and "Traceback" not in saida, saida)


def testar_licoes_2660(T):
    """Defeitos que só apareceram com o relatório no ar (29/12): menu e dica do Aplicar."""
    for k, (nome, objetos, trecho) in enumerate((
            ("menu certo", {"pages": {"showHiddenPages": "false"}}, None),
            ("menu em grade com número", {"pages": {"showHiddenPages": "false"}, "layout": {"orientation": "2D"}}, None),
            ("menu que conta as ocultas", {}, "sem showHiddenPages false"),
            ("menu com orientação em texto", {"pages": {"showHiddenPages": "false"}, "layout": {"orientation": "'Horizontal'"}}, "orientação inválida"))):
        v = visual("pageNavigator", sem_consulta=True)
        v["visual"]["objects"] = {o: [{"properties": {p: lit(x) for p, x in ps.items()}}] for o, ps in objetos.items()}
        _, saida = rodar("auditar_visuais.py", relatorio(T / f"menu266{k}", [v]))
        achou = [x for x in ("sem showHiddenPages false", "orientação inválida") if x in saida]
        conferir(f"2.66: {nome}", achou == ([trecho] if trecho else []) and "Traceback" not in saida, saida)
    for k, (acao, dica, ruim) in enumerate((("ApplyAllSlicers", "Aplicar os filtros", False), ("ApplyAllSlicers", "Limpar todos os filtros", True),
                                            ("ClearAllSlicers", "Limpar todos os filtros", False), ("ClearAllSlicers", "Aplicar os filtros", True))):
        v = visual("actionButton", sem_consulta=True)
        v["visual"]["visualContainerObjects"]["visualLink"] = [{"properties": {"show": lit("true"), "type": lit(f"'{acao}'"), "tooltip": lit(f"'{dica}'")}}]
        _, saida = rodar("auditar_visuais.py", relatorio(T / f"dica266{k}", [v]))
        conferir(f"2.66: {acao} com a dica '{dica}'", ("com a dica do outro" in saida) == ruim and "Traceback" not in saida, saida)


def testar_licoes_2680(T):
    """Vírgula decimal, nome repetido, título por medida de número e dia da semana em ordem alfabética (01/01/2027)."""
    def tabela(formato="#,0", nome="Faturado", dax="1", coluna="Valor"):
        return f"table Vendas\n\n\tcolumn {coluna}\n\t\tsourceColumn: Valor\n\n\tmeasure {nome} = {dax}\n\t\tformatString: {formato}\n"
    virgula, repetido = "## vírgula no lugar do ponto decimal", "## medida com o nome de uma coluna"
    for k, (nome, tmdl, saida, tem, nao) in enumerate((
            ("zero com vírgula reprova", tabela("+R$ #,0.00;-R$ #,0.00;R$ 0,00"), 1, [virgula], [repetido]),
            ("FORMAT com vírgula reprova", tabela("@", dax='FORMAT ( 1, "0,00" )'), 1, [virgula, "FORMAT"], []),
            ("milhar com ponto decimal passa", tabela("#,##0.00;(#,##0.00);0.00"), 0, [], [virgula]),
            ("vírgula dentro das aspas passa", tabela('#,0" de 10,00"'), 0, [], [virgula]),
            ("valor abreviado em milhões passa", tabela('#,0,,.0" mi"'), 0, [], [virgula]),
            ("medida com nome da coluna reprova", tabela(nome="valor"), 1, [repetido, "Vendas[valor]"], [virgula]),
            ("nomes diferentes passam", tabela(), 0, ["0 nome(s) repetido(s)"], [repetido]))):
        caso(f"2.68: {nome}", "checar_medidas.py", [modelo(T / f"m268{k}", {"Vendas": tmdl})], saida, tem, nao)
    outra = {"Vendas": tabela(), "Meta": "table Meta\n\n\tcolumn Faturado\n\t\tsourceColumn: F\n"}
    caso("2.68: coluna de mesmo nome em outra tabela passa", "checar_medidas.py", [modelo(T / "m268z", outra)], 0, [], [repetido])

    titulo, ordem = "título ligado a uma medida de número", "dia da semana ou mês em ordem alfabética"
    medidas = ("\tmeasure Faturado = 1\n\t\tformatString: #,0\n\n\tmeasure 'Loja Selecionada' = \"-\"\n\t\tformatString: @\n")
    coluna = lambda n, extra="": f"\tcolumn '{n}'\n\t\tdataType: string\n\t\tsourceColumn: {n}\n{extra}\n"
    def projeto(nome, v, colunas=""):
        base = T / nome
        escrever(base / "P.SemanticModel/definition/tables/Cal.tmdl", "table Cal\n\n" + colunas + medidas)
        escrever(base / "P.SemanticModel/definition.pbism", "{}")
        return relatorio(base, [v], pasta="P.Report")
    def cartao(medida, grupo="title"):
        v = visual("cardVisual", {"Data": {"projections": [campo("Cal", "Faturado", "Measure")]}})
        v["visual"]["visualContainerObjects"][grupo] = [{"properties": {"show": lit("true"), "text": {"expr": campo("Cal", medida, "Measure")["field"]}}}]
        return v
    def quadro(tipo="columnChart", papel="Category", nome="Dia da Semana", por=None):
        v = visual(tipo, {papel: {"projections": [campo("Cal", nome)]}})
        if por:
            v["visual"]["query"]["sortDefinition"] = {"sort": [{"field": campo("Cal", por, "Measure")["field"], "direction": "Descending"}]}
        return v
    solta, certa = coluna("Dia da Semana"), coluna("Dia da Semana", "\t\tsortByColumn: Ordem\n")
    chave = coluna("Mês") + coluna("Mês Abreviado", "\t\tsortByColumn: Mês\n")
    for k, (nome, v, colunas, msg, ruim) in enumerate((
            ("título por medida de número reprova", cartao("Faturado"), "", titulo, True),
            ("subtítulo por medida de número reprova", cartao("Faturado", "subTitle"), "", titulo, True),
            ("título por medida de seleção passa", cartao("Loja Selecionada"), "", titulo, False),
            ("dia da semana sem ordem reprova", quadro(), solta, ordem, True),
            ("segmentação de dia da semana sem ordem reprova", quadro("slicer", "Values"), solta, ordem, True),
            ("dia da semana com ordem passa", quadro(), certa, ordem, False),
            ("dia da semana ordenado pela medida passa", quadro(por="Faturado"), solta, ordem, False),
            ("mês que ordena outra coluna passa", quadro(nome="Mês"), chave, ordem, False))):
        _, saida = rodar("auditar_visuais.py", projeto(f"v268{k}", v, colunas))
        conferir(f"2.68: {nome}", (msg in saida) == ruim and "Traceback" not in saida and "auditada" in saida, saida)


def testar_licoes_2670(T):
    """Lugar sem bandeira (01/01/2027): a regra existia só no texto, e ninguém a cobrava."""
    msg = "sem a bandeira ao lado"
    tab = lambda *cs: [visual("tableEx", {"Values": {"projections": [campo("G", c) for c in cs]}})]
    titulo = visual("cardVisual")
    titulo["visual"]["visualContainerObjects"]["title"] = [{"properties": {"text": {"expr": {"Measure": {
        "Expression": {"SourceRef": {"Entity": "G"}}, "Property": "Estado Selecionado"}}}}}]
    foto = visual("image")
    foto["visual"]["objects"] = {"image": [{"properties": {"sourceField": {"expr": {"Measure": {
        "Expression": {"SourceRef": {"Entity": "G"}}, "Property": "Bandeira do Estado"}}}}}]}
    dica = {"displayName": "Dica X", "type": "Tooltip"}
    detalhe = {"displayName": "Detalhe", "visibility": "HiddenInViewMode", "pageBinding": {"name": "b", "type": "Drillthrough", "parameters": [
        {"name": "p", "boundFilter": "f", "fieldExpr": campo("G", "Município")["field"]}]}, "filterConfig": {"filters": [{"name": "f"}]}}
    for k, (nome, vs, pagina, ruim) in enumerate((
            ("tabela com UF", tab("Nome da UF", "Valor"), None, True), ("tabela com UF e bandeira", tab("Bandeira", "Nome da UF"), None, False),
            ("país da loja", tab("País da Loja"), None, True), ("situação do pedido não é lugar", tab("Estado do Pedido", "Estado Civil"), None, False),
            ("dicionário da Sobre", tab("Município"), {"displayName": "Sobre"}, False),
            ("Dica de estado", [titulo], dica, True), ("Dica de estado com bandeira", [titulo, foto], dica, False),
            ("Detalhe de município", [visual("cardVisual")], detalhe, True), ("Detalhe de município com bandeira", [foto], detalhe, False))):
        _, saida = rodar("auditar_visuais.py", relatorio(T / f"lugar267{k}", vs, pagina_json=pagina))
        conferir(f"2.67: {nome}", (msg in saida) == ruim and "Traceback" not in saida, saida)
    _, saida = rodar("auditar_visuais.py", relatorio(T / "lugar267n", tab("Nome da UF")), "--novo")
    conferir("2.67: no relatório novo, lugar sem bandeira é pendência", "relatório novo: país, estado ou município" in saida, saida)


def testar_catalogo(T):
    """O catálogo de regras por fase cobre toda mensagem do auditor, e só cita mensagem que existe."""
    arquivo = SCRIPTS.parent / "references/regras-por-fase.json"
    catalogo = json.loads(arquivo.read_text(encoding="utf-8"))
    regras, fases = catalogo["regras"], catalogo["fases"]
    ids = [r["id"] for r in regras]
    conferir("catálogo: ids únicos", len(ids) == len(set(ids)), str(sorted(i for i in ids if ids.count(i) > 1)))
    conferir("catálogo: toda regra tem fase conhecida, texto e como conferir",
             all(r["fase"] in fases and r["regra"].strip() and r["confere"].strip() for r in regras),
             str([r["id"] for r in regras if r["fase"] not in fases or not r["regra"].strip() or not r["confere"].strip()]))
    raiz = SCRIPTS.parents[1]
    conferir("catálogo: a skill citada em cada regra existe", all((raiz / r["skill"] / "SKILL.md").is_file() for r in regras),
             str([r["skill"] for r in regras if not (raiz / r["skill"] / "SKILL.md").is_file()]))
    conferir("catálogo: toda fase tem ao menos uma regra", all(any(r["fase"] == f for r in regras) for f in fases),
             str([f for f in fases if not any(r["fase"] == f for r in regras)]))
    prefixos = [a for r in regras for a in r["acusa"]]
    mensagens = mensagens_do_auditor()
    sem_regra = [m for m in mensagens if not any(m.startswith(a) for a in prefixos)]
    conferir("catálogo: toda mensagem do auditor tem regra (acrescente em regras-por-fase.json)", not sem_regra, "; ".join(sem_regra))
    regua = SCRIPTS.parents[1] / "criar-relatorio/scripts/regua.py"
    caso("régua: fase paginas lista o vão de 16", regua, ["paginas"], 0, ["PA2", "Vão de 16 px"])
    caso("régua: --plano junta as fases de construção", regua, ["--plano"], 0, ["## modelo", "## svg", "VI5"], ["## fechamento"])
    caso("régua: fase desconhecida reprova", regua, ["xx"], 2, ["Fase desconhecida"])
    recibo = T / "recibo.md"
    linhas_svg = [r["id"] for r in regras if r["fase"] == "svg"]
    escrever(recibo, "\n".join(f"- {i}: conferido: captura da página, com filtro" for i in linhas_svg))
    caso("régua: recibo completo passa", regua, ["--recibo", "svg", recibo], 0, ["completo"])
    escrever(recibo, f"- {linhas_svg[0]}: conferido: ok\n- {linhas_svg[1]}: conferido:\n- XX9: conferido: nada\n")
    caso("régua: recibo com linha sem o como, ou faltando regra, reprova", regua, ["--recibo", "svg", recibo], 1, ["Faltam", linhas_svg[1]])
    escrever(recibo, "\n".join(f"- {i}: não se aplica: relatório sem cena nesta página" for i in linhas_svg))
    caso("régua: não se aplica com motivo vale", regua, ["--recibo", "svg", recibo], 0, ["completo"])
    caso("régua: recibo inexistente sai 2", regua, ["--recibo", "svg", T / "nao-existe.md"], 2, ["não encontrado"])
    velhos = [a for a in prefixos if not any(m.startswith(a) for m in mensagens)]
    conferir("catálogo: nenhuma regra cita mensagem que não existe mais", not velhos, "; ".join(velhos))


def testar_cabecalhos(T):
    """Cabeçalho inválido faz o Claude Code carregar a skill sem nome nem descrição."""
    repositorio = SCRIPTS.parents[2]
    script = repositorio / ".github/scripts/checar_cabecalhos.py"
    if not script.is_file():  # pasta de skill copiada sozinha: nada a conferir
        print("PULADO cabeçalhos das skills (fora do repositório)")
        return
    caso("cabeçalhos: skills deste repositório", script, [repositorio], 0, ["skills"])
    modelos = [("dois pontos sem aspas reprova", "description: Contexto: audiência", 1),
               ("dois pontos entre aspas passa", 'description: "Contexto: audiência"', 0),
               ("sem descrição reprova", "extra: x", 1)]
    for i, (nome, linha, esperado) in enumerate(modelos):
        base = T / f"cab{i}"
        escrever(base / "skills/s/SKILL.md", "\n".join(["---", "name: s", linha, "---", "", "texto", ""]))
        caso("cabeçalhos: " + nome, script, [base], esperado)


def testar_console_sem_utf8(T):
    """Windows redireciona a saída em cp1252: nome de medida com Δ não pode derrubar o script."""
    resposta = T / "console" / "r.json"
    escrever(resposta, json.dumps({"q1": '<r xmlns="urn:x"><row><Nome>Faturado Δ</Nome></row></r>'}))
    caso("console cp1252: ler_xml imprime nome com Δ", "ler_xml.py", [resposta, "q1"], 0, ["Faturado Δ"],
         env=dict(ENV, PYTHONIOENCODING="cp1252"))


def testar_guardar_2600(T):
    """.gitignore do esqueleto, registro do projeto e conferência do Git (28/12)."""
    gerador = SCRIPTS.parents[1] / "criar-relatorio/scripts/criar_esqueleto.py"
    G, R = "conferir_guardado.py", "registro_projeto.py"

    def novo(nome, antes=None):
        base = T / "guardar" / nome
        if antes is not None:
            escrever(base / ".gitignore", antes)
        r = subprocess.run([sys.executable, str(gerador), "--pasta", str(base), "--nome", "Loja", "--paginas", "Simulador"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
        return base, r.stdout + r.stderr

    base, saida = novo("a")
    ignorar = ler(base / ".gitignore")
    conferir("esqueleto: cria o .gitignore com o cache e os pacotes",
             '"gitignore": "criado"' in saida and all(x in ignorar.splitlines() for x in ("**/.pbi/cache.abf", "**/.pbi/localSettings.json", "*.zip")), saida)
    outro, saida = novo("b", "meu.txt\n")
    conferir("esqueleto: .gitignore da pessoa fica como está",
             ler(outro / ".gitignore") == "meu.txt\n" and '"gitignore": "mantido"' in saida, saida)

    # registro
    pbip, registro = base / "Loja.pbip", base / "Registro do projeto.md"
    caso("registro: --conferir acusa projeto sem registro e não grava", R, [pbip, "--conferir"], 1, ["sem registro gerado"])
    conferir("registro: --conferir não criou o arquivo", not registro.exists())
    caso("registro: projeto sem tabelas é aceito", R, [pbip, "--link", "https://exemplo.test/r"], 0, ["criado"])
    texto = ler(registro)
    conferir("registro: traz páginas, ocultas e link", "- Dica de Ferramenta (oculta)" in texto and "- Simulador\n" in texto
             and "- Relatório publicado: https://exemplo.test/r" in texto and "- Modelo: 0 tabelas e 0 medidas" in texto, texto)
    escrever(registro, re.sub("Atualizado em .*", "Atualizado em 01/01/2020", texto))
    caso("registro: sem mudança não regrava", R, [pbip], 0, ["nada foi gravado"])
    caso("registro: só o título do script não conta como texto à mão", R, [pbip, "--conferir"], 0, ["em dia"], ["releia"])
    conferir("registro: a data antiga ficou", "01/01/2020" in ler(registro))
    tabela = base / "Loja.SemanticModel/definition/tables/Vendas.tmdl"
    escrever(tabela, "table Vendas\n\n\tmeasure Faturado = 1\n\n\tcolumn Valor\n\t\tdataType: int64\n")
    caso("registro: --conferir acusa tabela e medida novas", R, [pbip, "--conferir"], 1,
         ["desatualizado", "nos arquivos: - Modelo: 1 tabela e 1 medida", "nos arquivos: - Vendas (1 medida)"])
    a_mao = "\ufeff# Meu registro\r\n\r\nO relatório está em branco.\r\n"
    with open(real(registro), "wb") as f:
        f.write(a_mao.encode("utf-8"))
    caso("registro: texto à mão é mantido e a pessoa é avisada", R, [pbip], 0, ["escrito à mão", "releia"])
    with open(real(registro), "rb") as f:
        bruto = f.read()
    conferir("registro: preserva texto, BOM e fim de linha", bruto.startswith(a_mao.encode("utf-8")) and b"\n" not in bruto.replace(b"\r\n", b""))
    caso("registro: em dia com os arquivos", R, [pbip, "--conferir"], 0, ["em dia", "releia"])
    caso("registro: --link inválido não grava", R, [pbip, "--link", "javascript:x"], 2, ["https://"])
    escrever(registro, ler(registro).replace("<!-- registro:fim -->", ""))
    antes = ler(registro)
    caso("registro: marcador quebrado recusa", R, [pbip], 2, ["marcadores"])
    conferir("registro: marcador quebrado não muda o arquivo", ler(registro) == antes)
    escrever(registro, "")
    caso("registro: refeito", R, [pbip], 0, ["criado"])
    escrever(base / "X - Background Builder.md", '```json\n{"h1": "X", "_appVersion": "1.036"}\n```\n')
    caso("aviso legal: página chamada Simulador no bloco do registro não é dado fictício", "auditar_visuais.py",
         [base / "Loja.Report/definition"], 1, ["Guardado?"], ["projeto com dados fictícios"])

    # Git
    caso("guardado: pasta inexistente sai 2", G, [T / "nao-existe"], 2, ["não encontrada"])
    vazio = T / "guardar/sem-git-no-path"
    os.makedirs(vazio, exist_ok=True)
    caso("guardado: Git ausente sai 2, nunca guardado", G, [pbip], 2, ["não está instalado"], ["projeto guardado"],
         env=dict(ENV, PATH=str(vazio)))
    if not shutil.which("git"):
        print("PULADO casos com Git (Git não instalado)")
        return
    env = {k: v for k, v in ENV.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=str(T))

    def git(pasta, *args):
        r = subprocess.run(["git", "-c", "user.name=Teste", "-c", "user.email=teste@exemplo.test", "-c", "core.autocrlf=false",
                            "-C", str(pasta), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if r.returncode:
            conferir("git " + " ".join(args), False, r.stderr)

    caso("guardado: sem repositório", G, [pbip], 1, ["NÃO guardado", "repositório Git", "cópia"], env=env)
    git(base, "init", "-q")
    caso("guardado: repositório sem nenhum commit", G, [pbip], 1, ["nenhuma versão"], env=env)
    git(base, "add", "-A")
    git(base, "commit", "-q", "-m", "v1")
    escrever(T / "guardar/ruim.cfg", "[sem fim\n")
    caso("guardado: erro do Git sai 2, nunca guardado", G, [pbip], 2, ["o Git deu erro"], ["projeto guardado"],
         env=dict(env, GIT_CONFIG_GLOBAL=str(T / "guardar/ruim.cfg")))
    caso("guardado: tudo no commit", G, [pbip], 0, ["guardado no Git"], ["Ignorados"], env=env)
    escrever(base / "Loja.SemanticModel/.pbi/cache.abf", "x")
    escrever(base / "Base Ação.zip", "x")
    caso("guardado: .zip ignorado aparece, o cache não", G, [base], 0, ["Ignorados", "Base Ação.zip"], ["cache.abf"], env=env)
    escrever(tabela, "table Vendas\n")
    escrever(base / "novo.md", "x")
    os.remove(real(base / "X - Background Builder.md"))
    antes = foto(base)
    caso("guardado: alterado, novo e apagado", G, [pbip], 1,
         ["3 arquivo(s) sem commit", "alterado: Loja.SemanticModel", "novo: novo.md", "apagado: X - Background Builder.md"], env=env)
    conferir("guardado: a conferência não muda nenhum arquivo", foto(base) == antes)
    mae = T / "guardar/mae"
    filho, _ = novo("mae/01 Loja")
    escrever(mae / ".gitignore", "01 Loja/\n")
    escrever(mae / "solto.txt", "x")
    git(mae, "init", "-q")
    git(mae, "add", "-A")
    git(mae, "commit", "-q", "-m", "v1")
    caso("guardado: projeto ignorado pela pasta mãe não passa", G, [filho], 1, ["fora do Git", "Loja.pbip"], env=env)
    escrever(mae / ".gitignore", "")
    git(mae, "add", "-A")
    git(mae, "commit", "-q", "-m", "v2")
    escrever(mae / "solto.txt", "mudou")
    caso("guardado: mudança em outro projeto da pasta mãe não conta", G, [filho], 0, ["guardado no Git"], ["solto.txt"], env=env)
    with open(real(base / ".git/HEAD"), "w") as f:
        f.write("lixo")
    caso("guardado: repositório com defeito não passa por guardado", G, [base], 1, ["NÃO guardado"], env=env)


def testar_trava_do_desktop(T):
    """mover_medidas.py não grava com o Desktop aberto (a trava só existe no Windows)."""
    if os.name != "nt":
        print("PULADO trava do Desktop (só no Windows)")
        return
    mapa = T / "trava" / "mapa.json"
    escrever(mapa, "{}")
    caso("trava: Desktop aberto recusa gravar", "mover_medidas.py", [T, T, mapa, "--aplicar"], 1,
         ["Power BI Desktop aberto"], env=dict(ENV, AUTOTESTE_TASKLIST="PBIDesktop.exe"))


def main():
    T = pathlib.Path(tempfile.mkdtemp(prefix="qa-"))
    try:
        testar(T)
        testar_padrao_visual(T)
        testar_telas_e_modelos(T)
        testar_cartao_cores_svg(T)
        testar_vaos(T)
        testar_pares_e_cena(T)
        testar_projeto_que_abre(T)
        testar_esqueleto(T)
        testar_licoes_2360(T)
        testar_rls_2380(T)
        testar_licoes_2390(T)
        testar_licoes_2400(T)
        testar_licoes_2410(T)
        testar_licoes_2420(T)
        testar_dica_de_ajuda_2490(T)
        testar_entrada_2530(T)
        testar_farol_2540(T)
        testar_licoes_2560(T)
        testar_licoes_2430(T)
        testar_licoes_2440(T)
        testar_uso_real(T)
        testar_licoes_da_devolutiva(T)
        testar_checagens_2310(T)
        testar_licoes_2640(T)
        testar_licoes_2660(T)
        testar_licoes_2670(T)
        testar_licoes_2680(T)
        testar_catalogo(T)
        testar_cabecalhos(T)
        testar_console_sem_utf8(T)
        testar_guardar_2600(T)
        testar_trava_do_desktop(T)
    finally:
        for pasta, _, arquivos in os.walk(real(T)):  # o Git grava objetos só de leitura, que o Windows não apaga
            for nome in arquivos:
                if ".git" in pasta:
                    os.chmod(os.path.join(pasta, nome), 0o600)
        shutil.rmtree(real(T), ignore_errors=True)
    if falhas:
        print(f"\n{len(falhas)} falha(s) em {total} casos")
        sys.exit(1)
    print(f"\nAutoteste aprovado: {total} casos")


if __name__ == "__main__":
    main()
