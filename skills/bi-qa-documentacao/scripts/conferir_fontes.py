#!/usr/bin/env python3
"""Diz se os dados do relatório vão se atualizar depois de publicado, e o que uma cópia sem dados ainda leva junto.

Uso:
    python conferir_fontes.py <Projeto>.pbip | <Projeto>.SemanticModel/definition

Acusa o modelo sem nenhuma fonte externa (tudo digitado dentro do arquivo): o serviço não atualiza nem aceita agendar.
Também acusa "hoje" calculado pelo relógio da máquina: no serviço (UTC), das 21h à meia-noite de Brasília já é amanhã.
Só lê. Procura, no código M, texto entre aspas que seja caminho deste computador, pasta de rede, servidor local ou
da empresa e OneDrive de uma pessoa. Não segue caminho montado por partes nem prova que a atualização funciona.
Saída 0: nada encontrado. 1: há o que resolver antes de agendar a atualização. 2: não deu para ler.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tmdl_parser import caminho_longo, parse_model  # noqa: E402

PEDACO = re.compile(r'"((?:[^"]|"")*)"|//[^\n]*|/\*.*?\*/', re.S)
SERVIDOR = re.compile(r'\b(Sql|Oracle|MySQL|PostgreSQL|Teradata|DB2|Sybase|Informix|SapHana|AnalysisServices|Odbc|OleDb)\.\w+\s*\(\s*'
                      r'("(?:[^"]|"")*"|#"[^"]+"|[\w.]+)')
NUVEM = re.compile(r"\.(windows\.net|fabric\.microsoft\.com|azure\.com|amazonaws\.com|snowflakecomputing\.com)\b", re.I)
EMBUTIDA = re.compile(r"Binary\.Decompress|#table\s*\(|Table\.FromR(?:ows|ecords)\s*\(\s*\{")
# toda função M que lê de fora tem ponto no nome e termina assim: Web.Contents, Sql.Database, Lakehouse.Contents, OData.Feed...
LE_DE_FORA = re.compile(r"\b(?:Web\.\w+|Folder\.\w+|OData\.\w+|\w+\.(?:Contents|Databases?|Files|Feed|DataSource|Query|Tables|Catalogs?|Cubes?"
                        r"|Workspaces|Dataflows|Warehouses?|Data|Document))\s*\(")
LE_DE_DENTRO = re.compile(r"\b(?:Xml|Json|Csv|Html)\.(?:Document|Tables)\s*\(")
O_QUE_FAZER = {
    "computador": "só existe neste computador: leve o arquivo para o OneDrive da empresa ou SharePoint, ou use um gateway (este computador ligado)",
    "rede": "pasta da rede da empresa: precisa de gateway",
    "servidor": "servidor que parece ser da empresa ou local: precisa de gateway, a menos que aceite acesso pela internet",
    "pessoal": "OneDrive de uma pessoa: funciona, mas para se a conta dela sair; prefira um site do SharePoint da equipe",
}


def sem_comentario(codigo):
    return PEDACO.sub(lambda m: m[0] if m[0].startswith('"') else " ", codigo)


def textos(codigo):
    return [m[1].replace('""', '"') for m in PEDACO.finditer(codigo) if m[1] is not None]


def tipo_do_texto(texto):
    if re.match(r"[A-Za-z]:[\\/]", texto) or texto.lower().startswith("file:///"):
        return "computador"
    if re.match(r"\\\\[^\\]", texto):
        return "rede"
    if re.match(r"https?://[^/]*-my\.sharepoint\.", texto, re.I):
        return "pessoal"
    if re.match(r"https?://(localhost|127\.0\.0\.1)\b", texto, re.I):
        return "servidor"
    return None


def codigos(modelo):
    """(onde está, código M) de cada consulta, parâmetro e tabela importada."""
    for e in modelo["expressoes"]:
        yield e["nome"], e["codigo"]
    for t in modelo["tabelas"]:
        if not t.get("calculada") and t.get("modo") != "calculationGroup":
            for f in t["fontes"]:
                yield t["nome"], f


def achados(modelo):
    """{(tipo, texto): [onde]}, na ordem em que aparecem."""
    saida = {}
    parametros = {e["nome"]: textos(e["codigo"])[:1] for e in modelo["expressoes"]}
    for onde, bruto in codigos(modelo):
        codigo = sem_comentario(bruto)
        for texto in textos(codigo):
            tipo = tipo_do_texto(texto)
            if tipo:
                saida.setdefault((tipo, texto), []).append(onde)
        for m in SERVIDOR.finditer(codigo):
            alvo = m[2]
            servidor = alvo[1:-1] if alvo.startswith('"') else (parametros.get(alvo.strip('#"')) or [""])[0]
            if servidor and not NUVEM.search(servidor):
                saida.setdefault(("servidor", servidor), []).append(onde)
    return saida


HOJE_CERTO = "Date.From(DateTimeZone.RemoveZone(DateTimeZone.SwitchZone(DateTimeZone.FixedUtcNow(), -3)))"
RELOGIO = re.compile(r"\bDateTime\.(?:Fixed)?LocalNow\b")
FUSO = re.compile(r"\bDateTimeZone\.(?:Fixed)?(?:Local|Utc)Now\b")


def relogio_da_maquina(modelo):
    """{consulta: motivo} de quem tira "hoje" do relógio de onde roda, e não do fuso escolhido."""
    saida = {}
    for onde, bruto in codigos(modelo):
        codigo = PEDACO.sub(" ", bruto)  # sem comentários e sem textos entre aspas
        if RELOGIO.search(codigo):
            saida[onde] = "DateTime.LocalNow usa o relógio da máquina, que no serviço é UTC"
        elif FUSO.search(codigo) and re.search(r"\bDate(?:Time)?\.From\b", codigo) and "DateTimeZone.RemoveZone" not in codigo:
            saida[onde] = "Date.From sobre um valor com fuso converte de volta para o fuso da máquina: falta DateTimeZone.RemoveZone"
    return saida


def embutidas(modelo):
    """Tabelas cujo conteúdo mora no próprio arquivo, e por isso viaja numa cópia sem dados."""
    return sorted({t["nome"] for t in modelo["tabelas"] if not t.get("calculada") and any(EMBUTIDA.search(sem_comentario(f)) for f in t["fontes"])})


def sem_fonte_externa(modelo):
    """Há dados digitados no arquivo e nenhuma consulta lê de fora: no serviço, a atualização agendada falha ou nem aparece."""
    tudo = " ".join(PEDACO.sub(lambda m: '""' if m[1] is not None else " ", c) for _, c in codigos(modelo))
    return bool(embutidas(modelo)) and not LE_DE_FORA.search(LE_DE_DENTRO.sub(" ", tudo)) and all(t.get("modo") in (None, "import") for t in modelo["tabelas"])


def achar(alvo):
    """(pasta definition do modelo, pasta definition do relatório ou None)."""
    p = caminho_longo(alvo)
    if p.suffix.lower() == ".pbip":
        relatorio = p.parent / json.loads(p.read_text(encoding="utf-8-sig"))["artifacts"][0]["report"]["path"]
        caminho = (json.loads((relatorio / "definition.pbir").read_text(encoding="utf-8-sig"))["datasetReference"].get("byPath") or {}).get("path")
        if not caminho:
            raise ValueError("o modelo está publicado no serviço, fora desta pasta")
        return caminho_longo(pathlib.Path(str(relatorio)) / caminho) / "definition", relatorio / "definition"
    return p, None


def valores_salvos(relatorio):
    """Quantos filtros e segmentações do relatório guardam um valor escolhido."""
    n = 0

    def olhar(x):
        if isinstance(x, dict):
            return ("Where" in x) or any(map(olhar, x.values()))
        return isinstance(x, list) and any(map(olhar, x))
    for arquivo in relatorio.rglob("*.json"):
        if arquivo.name in ("visual.json", "page.json", "report.json") or arquivo.name.endswith(".bookmark.json"):
            n += olhar(json.loads(arquivo.read_text(encoding="utf-8-sig")))
    return n


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(sys.argv) == 2 else 2
    try:
        definicao, relatorio = achar(sys.argv[1])
        modelo = parse_model(definicao)
        salvos = valores_salvos(relatorio) if relatorio else 0
    except (SystemExit, OSError, ValueError, KeyError, IndexError) as erro:
        print(f"Fontes não conferidas: {erro}")
        return 2
    lista = achados(modelo)
    print("## Atualizar depois de publicado")
    for (tipo, texto), onde in lista.items():
        onde = sorted(set(onde))
        print(f"- {texto}\n  em: {', '.join(onde[:6])}{' e mais ' + str(len(onde) - 6) if len(onde) > 6 else ''}\n  {O_QUE_FAZER[tipo]}")
    if not lista:
        print("Nenhum caminho deste computador, da rede ou servidor local. Isso não prova que a atualização funciona: teste no serviço.")
    parado = sem_fonte_externa(modelo)
    if parado:
        print("\n## Não agende a atualização: nenhum dado vem de fora")
        print(f"- todos os dados estão dentro do próprio arquivo ({', '.join(embutidas(modelo))})")
        print("  O serviço não tem o que ler: a atualização agendada falha. Se os dados mudam, leve-os para o SharePoint ou OneDrive da")
        print("  empresa e troque a fonte ANTES de publicar. Se são fixos, não agende e escreva o período na Sobre (dadosFixos no Builder).")
    relogio = relogio_da_maquina(modelo)
    if relogio:
        print("\n## A data de hoje depende de onde a consulta roda")
        for onde, motivo in relogio.items():
            print(f"- {onde}: {motivo}")
        print(f"  Troque por (Brasília; ajuste o -3): {HOJE_CERTO}")
    dentro = embutidas(modelo)
    print("\n## O que uma cópia sem dados (.pbit) ainda leva")
    print("- os caminhos e endereços das consultas" + (", como os de cima" if lista else ""))
    if dentro:
        print(f"- tabelas com o conteúdo dentro do próprio arquivo: {', '.join(dentro)}")
    if salvos:
        print(f"- valores escolhidos em filtros ou segmentações, em {salvos} arquivo(s) do relatório")
    print("Leia antes de mandar a alguém de fora: nome de cliente, servidor ou pessoa pode estar aí.")
    return 1 if lista or relogio or parado else 0


if __name__ == "__main__":
    sys.exit(main())
