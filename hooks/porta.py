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


def ler_estado(sessao):
    anotado = {}
    for campo in CAMPOS:
        try:
            anotado[campo] = json.loads(estado(sessao, campo).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return anotado


def guardar(sessao, **campos):
    for campo, valor in campos.items():
        arquivo = estado(sessao, campo)
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(json.dumps(valor), encoding="utf-8")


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


def inicio(dados):
    sessao, pasta = dados["session_id"], dados.get("cwd")
    if dados.get("source", "startup") == "startup" or "inicio" not in ler_estado(sessao):
        guardar(sessao, inicio=time.time())
    if not pasta or not tem_dados(pasta):
        return None
    regras = (PASTA / "regras.md").read_text(encoding="utf-8")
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


def encerrar(dados):
    sessao, pasta = dados["session_id"], dados.get("cwd")
    anotado = ler_estado(sessao)
    if dados.get("stop_hook_active") or anotado.get("conferiu") or "inicio" not in anotado or not pasta:
        return None
    relatorios, estrutura = [], []
    for definicao in mudados(pasta, anotado["inicio"]):
        if relatorio_novo(definicao, anotado["inicio"]) and (faltando := faltas(definicao)):
            estrutura.append("\n".join([definicao.parent.name, *faltando]))
        r = subprocess.run([sys.executable, str(AUDITORIA), str(definicao)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"})
        if r.returncode == 1 and r.stdout.strip():  # quebra também sai com 1, sem relatório
            relatorios.append(f"{definicao.parent.name}\n{r.stdout}")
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
    if not partes:
        return None
    guardar(sessao, conferiu=True)
    return {"decision": "block", "reason": "\n\n".join(partes)[:6000]}


EVENTOS = {"inicio": inicio, "leitura": leitura, "gravar": gravar, "encerrar": encerrar}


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
