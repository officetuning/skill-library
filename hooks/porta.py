#!/usr/bin/env python3
"""Porta de entrada do plugin: hooks que fazem as regras valerem sem o usuário pedir.

Uso (hooks/hooks.json): porta.py inicio|leitura|gravar|encerrar, com o JSON do hook na entrada.
Um defeito aqui nunca pode prender a sessão: qualquer erro sai com código 0 e sem saída.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata

PASTA = pathlib.Path(__file__).resolve().parent
CAMPOS = ("inicio", "leu", "recusou", "conferiu")
EXTENSOES = {".pbip", ".pbix", ".pbit", ".xlsx", ".xlsm", ".csv"}
PULAR = {".git", "node_modules", "AppData"}
AUDITORIA = PASTA.parent / "skills/bi-qa-documentacao/scripts/auditar_visuais.py"


def estado(sessao, campo):
    """Um arquivo por campo: hooks em paralelo não apagam o que o outro anotou."""
    base = pathlib.Path(os.environ.get("CLAUDE_PLUGIN_DATA") or tempfile.gettempdir()) / "sessoes"
    return base / f"{''.join(c for c in sessao if c.isalnum() or c in '-_')}.{campo}"


TENTATIVAS = 100  # no Windows, ler ou trocar um arquivo que outro hook está trocando falha por instantes
ESPERA = 0.002


def ler_estado(sessao):
    anotado = {}
    for campo in CAMPOS:
        for _ in range(TENTATIVAS):
            try:
                anotado[campo] = json.loads(estado(sessao, campo).read_text(encoding="utf-8"))
                break
            except FileNotFoundError:
                break
            except (OSError, ValueError):
                time.sleep(ESPERA)
    return anotado


def guardar(sessao, **campos):
    """Grava num arquivo à parte e troca de uma vez: quem lê nunca vê o arquivo pela metade."""
    for campo, valor in campos.items():
        arquivo = estado(sessao, campo)
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        rascunho = arquivo.with_name(f"{arquivo.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        rascunho.write_text(json.dumps(valor), encoding="utf-8")
        for _ in range(TENTATIVAS):
            try:
                os.replace(rascunho, arquivo)
                break
            except OSError:
                time.sleep(ESPERA)
        else:
            rascunho.unlink(missing_ok=True)


def entradas(pasta, nivel=0):
    """Arquivos e pastas até dois níveis abaixo; para cedo quem consome com any()."""
    try:
        with os.scandir(pasta) as itens:
            for item in itens:
                yield item
                if nivel < 2 and item.is_dir(follow_symlinks=False) and item.name not in PULAR:
                    yield from entradas(item.path, nivel + 1)
    except OSError:
        return


def tem_dados(pasta):
    prazo = time.time() + 1.5  # pasta pessoal inteira como cwd não pode travar o início
    for item in entradas(pasta):
        nome = item.name.lower()
        if os.path.splitext(nome)[1] in EXTENSOES or (nome.endswith(".report") and item.is_dir()):
            return True
        if time.time() > prazo:
            return False
    return False


def projetos(pasta):
    """Nomes dos .pbip até dois níveis abaixo, com o mesmo teto de tempo da procura por dados."""
    prazo, achados = time.time() + 1.5, []
    for item in entradas(pasta):
        if item.name.lower().endswith(".pbip"):
            achados.append(item.name[:-5])
        if time.time() > prazo:
            break
    return sorted(achados)


def inicio(dados):
    sessao, pasta = dados["session_id"], dados.get("cwd")
    if dados.get("source", "startup") == "startup" or "inicio" not in ler_estado(sessao):
        guardar(sessao, inicio=time.time())
    if not pasta or not tem_dados(pasta):
        return None
    regras = (PASTA / "regras.md").read_text(encoding="utf-8")
    # depois de atualizar o plugin, skills já carregadas citam a pasta da versão antiga: diga a da versão em uso
    regras += "\nScripts da versão em uso (use este caminho, não o de skills carregadas antes de atualizar): " + str(PASTA.parent / "skills" / "bi-qa-documentacao" / "scripts") + "\n"
    nomes = projetos(pasta)
    if len(nomes) > 1:
        lista = ", ".join(nomes[:5]) + ("" if len(nomes) <= 5 else f" e mais {len(nomes) - 5}")
        regras += (f"\nHá {len(nomes)} projetos .pbip nesta pasta ({lista}). Antes de editar, confirme com a pessoa "
                   "qual alterar: o pedido para um não vale para os outros.\n")
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": regras}}


REGRAS_DE_VISUAL = ("powerbi-visuais", "dashboard-layout")
RECUSA = ("Antes do primeiro visual, abra as skills `powerbi-visuais` (e a referência de cartões e títulos) "
          "e `dashboard-layout`. Depois grave de novo.")


def leitura(dados):
    entrada = dados.get("tool_input", {})
    skill = entrada.get("skill", "").rsplit(":", 1)[-1]
    caminho = entrada.get("file_path", "").replace("\\", "/")
    if skill in REGRAS_DE_VISUAL or any(f"/skills/{nome}/" in caminho for nome in REGRAS_DE_VISUAL):
        guardar(dados["session_id"], leu=True)


def gravar(dados):
    sessao = dados["session_id"]
    caminho = dados.get("tool_input", {}).get("file_path", "").replace("\\", "/")
    anotado = ler_estado(sessao)
    if caminho.rsplit("/", 1)[-1] != "visual.json" or anotado.get("leu") or anotado.get("recusou"):
        return None
    guardar(sessao, recusou=True)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": RECUSA}}


def mudados(pasta, desde):
    """Definições de relatório com algum visual.json gravado depois do início da sessão."""
    for item in entradas(pasta):
        if item.name.lower().endswith(".report") and item.is_dir():
            definicao = pathlib.Path(item.path) / "definition"
            if any(v.stat().st_mtime > desde for v in definicao.glob("pages/*/visuals/*/visual.json")):
                yield definicao


def simples(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c)).strip().lower()


def ler_json(caminho):
    try:
        return json.loads(caminho.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def faltas(definicao):
    """O que um relatório novo precisa ter e não tem: Início, Sobre e dicionário de dados."""
    paginas = {simples(ler_json(p).get("displayName", "")): p.parent for p in definicao.glob("pages/*/page.json")}
    faltando = [f"- Falta a página {nome}." for nome in ("Início", "Sobre") if simples(nome) not in paginas]
    tabela = any(re.search(r"^table '?Dicionário'?\s*$", t.read_text(encoding="utf-8-sig", errors="replace"), re.M)
                 for t in definicao.parents[1].glob("*.SemanticModel/definition/tables/*.tmdl"))
    sobre = paginas.get("sobre")
    visuais = [ler_json(v).get("visual", {}) for v in sobre.glob("visuals/*/visual.json")] if sobre else []
    na_sobre = any(v.get("visualType") == "tableEx" and "Dicionário" in json.dumps(v, ensure_ascii=False)
                   for v in visuais)
    if not (tabela and na_sobre):
        faltando.append("- Falta o dicionário de dados: tabela `Dicionário` no modelo e visual de tabela na Sobre.")
    return faltando


def relatorio_novo(definicao, desde):
    """Novo na sessão: nenhum visual é anterior a ela. Ajuste em relatório antigo não conta."""
    return all(v.stat().st_mtime > desde for v in definicao.glob("pages/*/visuals/*/visual.json"))


def rotulo(definicao, pasta):
    """Nome do relatório com o caminho relativo à pasta da sessão: cópias de mesmo nome em subpastas não se confundem."""
    try:
        return definicao.parent.relative_to(pathlib.Path(pasta)).as_posix()
    except ValueError:
        return definicao.parent.name


def encerrar(dados):
    sessao, pasta = dados["session_id"], dados.get("cwd")
    anotado = ler_estado(sessao)
    if dados.get("stop_hook_active") or anotado.get("conferiu") or "inicio" not in anotado or not pasta:
        return None
    relatorios, estrutura, sem_tela = [], [], []
    definicoes = list(mudados(pasta, anotado["inicio"]))
    homonimos = len({d.parent.name for d in definicoes}) < len(definicoes)
    for definicao in definicoes:
        nome = rotulo(definicao, pasta)
        if relatorio_novo(definicao, anotado["inicio"]) and (faltando := faltas(definicao)):
            estrutura.append("\n".join([nome, *faltando]))
        r = subprocess.run([sys.executable, str(AUDITORIA), str(definicao)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"})
        if r.returncode == 1 and r.stdout.strip():  # quebra também sai com 1, sem relatório
            relatorios.append(f"{nome}\n{r.stdout}")
        if "Telas NÃO conferidas" in r.stdout:
            sem_tela.append(nome)
    partes = []
    if estrutura:  # vem primeiro: o corte por tamanho não pode escondê-las
        partes.append("Relatório novo precisa de Início, Sobre e dicionário de dados. Siga "
                      "`dashboard-layout/references/pagina-inicial-e-sobre.md` e "
                      "`bi-qa-documentacao/references/dicionario-de-dados.md`. Se o relatório já existia ou a "
                      "pessoa não quer essas páginas, pergunte ou diga isso a ela em vez de criar.\n\n"
                      + "\n".join(estrutura))
    if relatorios:
        partes.append("A conferência do relatório apontou o abaixo. Corrija o que não estiver marcado [decidir]; "
                      "o que estiver, pergunte ao usuário.\n\n" + "\n".join(relatorios))
    if sem_tela:  # antes da lista de pendências (longa, pode ser cortada) e depois da estrutura
        partes.insert(1 if estrutura else 0, "Ninguém viu a tela de " + ", ".join(sem_tela) + ". Antes de dizer que está pronto, rode "
                         "`bi-qa-documentacao/scripts/capturar_relatorio.ps1` (todas as páginas) e abra cada PNG. Se a política do PowerShell bloquear, explique e peça autorização para liberar só essa execução (não contorne sozinho). "
                         "Se não puder, diga ao usuário que o relatório não foi conferido na tela."
                         + (" Há projetos com o mesmo nome em pastas diferentes: a captura vale só para a pasta capturada, "
                            "então rode uma vez por caminho da lista." if homonimos else ""))
    if not partes:
        return None
    guardar(sessao, conferiu=True)
    return {"decision": "block", "reason": "\n\n".join(partes)[:6000]}


# Programas que o plugin usa e a única fonte aceita para cada um (repetido em regras.md).
WINGET = {  # nome no comando -> identificador exato
    r"dax[ ._-]?studio": "DaxStudio.DaxStudio",
    r"tabular[ ._-]?editor": "TabularEditor.TabularEditor.2",
    r"power[ ._-]?bi": "Microsoft.PowerBI",
    r"\bpython": "Python.Python.3.13",
    r"\bnode(js)?\b": "OpenJS.NodeJS.LTS",
    r"\bgit\b": "Git.Git",
}
OUTRAS_OFICIAIS = {"Python.Python.3.13": r"python\.python\.3\.\d+", "OpenJS.NodeJS.LTS": r"openjs\.nodejs(\.lts)?"}
PACOTES = {  # gerenciador -> (verbo, pacotes, opções que trocam a fonte, comando certo)
    "pip": (r"\bpip3?(\.exe)?\s+install\b", ("playwright", "pillow"), r"\s(--index-url|--extra-index-url|--find-links|-i|-f)\b",
            "python -m pip install playwright (ou pillow, para o passeio guiado)"),
    "npm": (r"\bnpm(\.cmd)?\s+(install|i|add|update)\b", ("docx", "playwright"), r"\s--registry\b",
            "npm install docx"),
    "módulo": (r"\b(install|update)-(module|psresource|package)\b", ("sqlserver",),
               r"\s-repository\s+(?!['\"]?psgallery)", "Install-Module -Name SqlServer -Scope CurrentUser"),
}


def fonte(trecho):
    """(é oficial, comando oficial) se o trecho instala um programa do plugin; senão None."""
    baixo = trecho.lower()
    m = re.search(r"\b(winget(\.exe)?|choco|scoop)\s+(install|upgrade|update|add)\b(.*)", baixo)
    if m:
        for nome, identificador in WINGET.items():
            if re.search(nome, m[4]):
                padrao = OUTRAS_OFICIAIS.get(identificador, re.escape(identificador.lower()))
                exato = re.search(rf"(?<![\w.]){padrao}(?![\w.])", m[4])
                outra = re.search(r"\s(--manifest|-m)\b|(\s--source|\s-s)[ =](?!winget\b)", m[4])
                return (m[1].startswith("winget") and bool(exato) and not outra,
                        f"winget install -e --id {identificador} --source winget")
        return None
    for verbo, pacotes, troca_fonte, certo in PACOTES.values():
        m = re.search(verbo + r"(.*)", baixo)
        if m:
            resto = m[m.lastindex]
            for pacote in pacotes:
                nome = rf"(?<![\w.-]){pacote}(?![\w.-])"
                if re.search(nome, resto):
                    pela_url = re.search(rf"(git\+|https?:)\S*{pacote}", resto)
                    return not (pela_url or re.search(troca_fonte, resto)), certo
            return None
    if re.search(r"\b(curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod|start-bitstransfer)\b", baixo):
        for nome, identificador in WINGET.items():
            if re.search(rf"https?://\S*({nome})\S*\.(exe|msi|zip)\b", baixo):
                return False, f"winget install -e --id {identificador} --source winget"
    return None


def instalar(dados):
    comando = dados.get("tool_input", {}).get("command", "")
    achados = [f for f in (fonte(t) for t in re.split(r"[;\n]|&&|\|\|?", comando)) if f]
    if not achados:
        return None
    erradas = [certo for oficial, certo in achados if not oficial]
    decisao = "deny" if erradas else "ask"
    motivo = ("Fonte não aceita pelo plugin. Instale só pela fonte oficial: " + "; ".join(erradas) if erradas
              else "Instalação ou atualização de programa pela fonte oficial. Confirme para continuar.")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decisao,
                                   "permissionDecisionReason": motivo}}


EVENTOS = {"instalar": instalar, "inicio": inicio, "leitura": leitura, "gravar": gravar, "encerrar": encerrar}


def main():
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8")
        resposta = EVENTOS[sys.argv[1]](json.load(sys.stdin))
        if resposta:
            print(json.dumps(resposta, ensure_ascii=False))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
