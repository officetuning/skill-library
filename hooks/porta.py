#!/usr/bin/env python3
"""Porta de entrada do plugin: hooks que fazem as regras valerem sem o usuário pedir.

Uso (hooks/hooks.json): porta.py inicio|leitura|gravar|encerrar, com o JSON do hook na entrada.
Um defeito aqui nunca pode prender a sessão: qualquer erro sai com código 0 e sem saída.
"""
import json
import os
import pathlib
import sys
import tempfile
import time

PASTA = pathlib.Path(__file__).resolve().parent
EXTENSOES = {".pbip", ".pbix", ".pbit", ".xlsx", ".xlsm", ".csv"}
PULAR = {".git", "node_modules", "AppData"}


def estado(sessao):
    base = pathlib.Path(os.environ.get("CLAUDE_PLUGIN_DATA") or tempfile.gettempdir()) / "sessoes"
    return base / f"{''.join(c for c in sessao if c.isalnum() or c in '-_')}.json"


def ler_estado(sessao):
    try:
        return json.loads(estado(sessao).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def guardar(sessao, **campos):
    arquivo = estado(sessao)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(json.dumps({**ler_estado(sessao), **campos}), encoding="utf-8")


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
    alvo = f"{entrada.get('skill', '')} {entrada.get('file_path', '')}".replace("\\", "/")
    if any(f":{nome} " in alvo or f"/skills/{nome}/" in alvo for nome in REGRAS_DE_VISUAL):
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


EVENTOS = {"inicio": inicio, "leitura": leitura, "gravar": gravar}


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
