#!/usr/bin/env python3
"""Põe o relatório PBIR no tema base Fluent 2 e, se pedido, grava o Tema.json do Builder por cima.

Uso:
    python aplicar_tema_base.py "<Projeto>.Report" [--tema "<H1> - Tema.json"] [--base Fluent2-....json] [--aplicar]

Sem --aplicar só mostra o que mudaria. Com ele, grava o que o Desktop grava ao atualizar o
tema base: `themeCollection.baseTheme` (nome e versões), o item em `resourcePackages` e o
arquivo em `StaticResources/SharedResources/BaseThemes`. O Fluent 2 vem de --base ou, sem
ele, da edição mais nova que veio com o Power BI Desktop instalado (a pasta da variável
PBI_BASE_THEMES tem prioridade). Recusa gravar com o Desktop aberto.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import unicodedata

for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def edicao(nome):
    """'Fluent2-CY26SU11' -> (26, 11); None se não for Fluent 2."""
    m = re.match(r"Fluent2-CY(\d+)SU(\d+)", nome or "")
    return (int(m[1]), int(m[2])) if m else None


# versão de visual que o Desktop grava junto de cada edição (report 3.4.0 e page 2.3.1 em todas),
# vista em relatórios salvos por ele
VISUAL_DA_EDICAO = {(26, 7): "2.11.0", (26, 8): "2.12.0", (26, 9): "2.13.0", (26, 10): "2.14.0", (26, 11): "2.15.0"}


def versoes_da_edicao(nome, anteriores):
    """reportVersionAtImport da edição; para edição ainda não vista, ficam as anteriores."""
    visual = VISUAL_DA_EDICAO.get(edicao(nome))
    return {"visual": visual, "report": "3.4.0", "page": "2.3.1"} if visual else dict(anteriores)


def _pastas_do_desktop():
    if os.environ.get("PBI_BASE_THEMES"):
        return [pathlib.Path(os.environ["PBI_BASE_THEMES"])]
    if sys.platform != "win32":
        return []
    programas = pathlib.Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    raizes = [programas / "Microsoft Power BI Desktop", programas / "Power BI Desktop"]
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "(Get-AppxPackage Microsoft.MicrosoftPowerBIDesktop).InstallLocation"],
                           capture_output=True, text=True, timeout=60)
        raizes += [pathlib.Path(x.strip()) for x in r.stdout.splitlines() if x.strip()]
    except Exception:
        pass
    return [x / "bin/WebView2Resources/minerva/sharedresources/BaseThemes" for x in raizes]


def fluent_mais_novo():
    """Arquivo Fluent 2 da edição mais nova instalada, ou None."""
    achados = []
    for pasta in _pastas_do_desktop():
        try:
            achados += [p for p in pasta.glob("Fluent2-*.json") if edicao(p.stem)]
        except OSError:
            pass
    return max(achados, key=lambda p: edicao(p.stem), default=None)


def nome_seguro(nome):
    """Nome de recurso sem acento nem espaço: com acento, o Publicar e o Salvar como .pbix falham."""
    sem_acento = "".join(c for c in unicodedata.normalize("NFKD", nome) if not unicodedata.combining(c))
    return re.sub(r"[^A-Za-z0-9_-]+", "_", sem_acento.removesuffix(".json")) + ".json"


def ler(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def pacote(relatorio, nome):
    lista = relatorio.setdefault("resourcePackages", [])
    achado = next((p for p in lista if p.get("name") == nome), None)
    if achado is None:
        achado = {"name": nome, "type": nome, "items": []}
        lista.append(achado)
    return achado


def registrar(relatorio, grupo, tipo, nome, caminho):
    p = pacote(relatorio, grupo)
    p["items"] = [i for i in p["items"] if i.get("type") != tipo] + [{"name": nome, "path": caminho, "type": tipo}]


def navegadores_sem_margem(raiz):
    """{arquivo: bytes} dos navegadores de página com as margens de cima e de baixo zeradas.

    O Fluent 2 põe 6 e 8 px em cada estado do botão e corta o texto de navegador desenhado na
    base clássica. Margem já escolhida no visual é mantida.
    """
    saida = {}
    for arq in sorted(raiz.glob("definition/pages/*/visuals/*/visual.json")):
        texto = arq.read_bytes().decode("utf-8-sig")
        dados = json.loads(texto)
        visual = dados.get("visual", {})
        if visual.get("visualType") != "pageNavigator":
            continue
        entradas = visual.setdefault("objects", {}).setdefault("text", [])
        mudou = False
        for estado in ("default", "selected", "hover", "press"):
            entrada = next((e for e in entradas if e.get("selector", {}).get("id") == estado), None)
            if entrada is None:
                entrada = {"properties": {}, "selector": {"id": estado}}
                entradas.append(entrada)
            for margem in ("topMargin", "bottomMargin"):
                if margem not in entrada["properties"]:
                    entrada["properties"][margem] = {"expr": {"Literal": {"Value": "0L"}}}
                    mudou = True
        if mudou:
            novo = json.dumps(dados, ensure_ascii=False, indent=2)
            if "\r\n" in texto:
                novo = novo.replace("\n", "\r\n")
            saida[arq] = novo.encode("utf-8")
    return saida


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("relatorio")
    ap.add_argument("--tema")
    ap.add_argument("--base")
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args()
    raiz = pathlib.Path(a.relatorio)
    if raiz.name == "definition":
        raiz = raiz.parent
    arquivo = raiz / "definition/report.json"
    if not arquivo.is_file():
        sys.exit(f"report.json não encontrado em {arquivo}")
    base = pathlib.Path(a.base) if a.base else fluent_mais_novo()
    if not base or not base.is_file() or not edicao(base.stem):
        sys.exit("Arquivo Fluent 2 não encontrado. Passe --base com um Fluent2-CY..SU...json "
                 "(de um relatório salvo no Desktop atual).")
    texto = arquivo.read_bytes().decode("utf-8-sig")
    rel = json.loads(texto)
    colecao = rel.setdefault("themeCollection", {})
    atual = colecao.get("baseTheme", {}).get("name")
    custom = colecao.get("customTheme")
    anteriores = (custom or colecao.get("baseTheme") or {}).get("reportVersionAtImport", {})
    versoes = versoes_da_edicao(base.stem, anteriores)
    nome = base.stem
    colecao["baseTheme"] = {"name": nome, "reportVersionAtImport": versoes, "type": "SharedResources"}
    registrar(rel, "SharedResources", "BaseTheme", nome, f"BaseThemes/{nome}.json")
    gravar = {raiz / "StaticResources/SharedResources/BaseThemes" / f"{nome}.json": base.read_bytes()}
    print(f"tema base: {atual or '(nenhum)'} -> {nome}")
    registrados = raiz / "StaticResources/RegisteredResources"
    antigo = (custom or {}).get("name")
    sobra = None  # arquivo de tema com acento, apagado depois de gravar o novo
    origem = pathlib.Path(a.tema) if a.tema else None
    if not origem and antigo and not antigo.isascii() and (registrados / antigo).is_file():
        origem = registrados / antigo  # só troca o nome do tema já registrado
    if origem:
        ler(origem)  # JSON inválido para aqui, antes de gravar qualquer coisa
        alvo = antigo if antigo and antigo.isascii() else nome_seguro(antigo or origem.name)
        if antigo and antigo != alvo:
            sobra = registrados / antigo
        colecao["customTheme"] = {"name": alvo, "reportVersionAtImport": versoes, "type": "RegisteredResources"}
        registrar(rel, "RegisteredResources", "CustomTheme", alvo, alvo)
        gravar[registrados / alvo] = origem.read_bytes()
        print(f"tema personalizado: {alvo} <- {origem.name}")
    elif custom:
        custom["reportVersionAtImport"] = versoes
    if atual and not edicao(atual):  # saindo da base clássica
        ajustes = navegadores_sem_margem(raiz)
        gravar.update(ajustes)
        print(f"{len(ajustes)} navegador(es) de página com margens zeradas")
        print("Revise (capturar_relatorio.ps1) o layout e a cor do texto sobre os botões: o Fluent 2 muda os dois.")
    if not a.aplicar:
        print("Nada gravado. Repita com --aplicar.")
        return
    if sys.platform == "win32" and b"PBIDesktop" in subprocess.run(["tasklist"], capture_output=True).stdout:
        sys.exit("Power BI Desktop aberto: feche sem salvar antes de aplicar")
    saida = json.dumps(rel, ensure_ascii=False, indent=2)
    if "\r\n" in texto:
        saida = saida.replace("\n", "\r\n")
    for destino, conteudo in gravar.items():
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(conteudo)
    arquivo.write_bytes(saida.encode("utf-8"))
    if sobra and sobra.is_file():
        sobra.unlink()
    print("Gravado. Veja as telas com capturar_relatorio.ps1; a bolinha em Personalizar tema só se vê no Desktop.")


if __name__ == "__main__":
    main()
