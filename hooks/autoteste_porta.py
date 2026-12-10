#!/usr/bin/env python3
"""Autoteste dos hooks da porta de entrada (só biblioteca padrão)."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HOOKS = pathlib.Path(__file__).resolve().parent
REGRAS = HOOKS / "regras.md"
total, falhas = 0, []


def conferir(nome, ok, detalhe=""):
    global total
    total += 1
    if not ok:
        falhas.append(nome)
        print(f"FALHA  {nome} {detalhe}")


def chamar(evento, dados, estado):
    """(código de saída, JSON devolvido ou None)."""
    entrada = dados if isinstance(dados, str) else "" if dados is None else json.dumps(dados)
    r = subprocess.run([sys.executable, str(HOOKS / "porta.py"), evento], input=entrada, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=120,
                       env={**os.environ, "CLAUDE_PLUGIN_DATA": str(estado), "PYTHONIOENCODING": "utf-8"})
    try:
        return r.returncode, json.loads(r.stdout) if r.stdout.strip() else None
    except json.JSONDecodeError:
        return r.returncode, r.stdout


def arquivo(caminho, texto="x"):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def testar_inicio(T, E):
    arquivo(T / "pbip ção" / "Vendas.pbip", "{}")
    arquivo(T / "fundo" / "a" / "b" / "vendas.csv")
    arquivo(T / "so-codigo" / "main.py")
    arquivo(T / "oculto" / "node_modules" / "x.csv")
    codigo, r = chamar("inicio", {"session_id": "s1", "cwd": str(T / "pbip ção"), "source": "startup"}, E)
    contexto = r["hookSpecificOutput"]["additionalContext"] if isinstance(r, dict) else ""
    conferir("início: pasta com pbip entrega as regras", codigo == 0 and "powerbi-visuais" in contexto, repr(r))
    conferir("início: planilha dois níveis abaixo",
             chamar("inicio", {"session_id": "s2", "cwd": str(T / "fundo")}, E)[1] is not None)
    conferir("início: pasta de código fica quieta",
             chamar("inicio", {"session_id": "s3", "cwd": str(T / "so-codigo")}, E) == (0, None))
    conferir("início: node_modules não conta",
             chamar("inicio", {"session_id": "s4", "cwd": str(T / "oculto")}, E) == (0, None))
    for nome, entrada in (("vazia", None), ("não é JSON", "{{"), ("sem session_id", {"cwd": str(T / "pbip ção")})):
        conferir("início: entrada " + nome, chamar("inicio", entrada, E) == (0, None))
    conferir("início: regras em até 40 linhas", len(REGRAS.read_text(encoding="utf-8").splitlines()) <= 40)


def testar_trava(T, E):
    visual = {"session_id": "t1", "cwd": str(T), "tool_name": "Write",
              "tool_input": {"file_path": r"C:\x y\R.Report\definition\pages\p ção\visuals\v\visual.json"}}
    codigo, r = chamar("gravar", visual, E)
    saida = r.get("hookSpecificOutput", {}) if isinstance(r, dict) else {}
    conferir("trava: recusa o primeiro visual", codigo == 0 and saida.get("permissionDecision") == "deny"
             and "powerbi-visuais" in saida.get("permissionDecisionReason", ""), repr(r))
    conferir("trava: só uma vez", chamar("gravar", visual, E) == (0, None))
    chamar("leitura", {"session_id": "t2", "tool_name": "Skill",
                       "tool_input": {"skill": "data-analyst-advisor:powerbi-visuais"}}, E)
    conferir("trava: skill aberta libera", chamar("gravar", {**visual, "session_id": "t2"}, E) == (0, None))
    chamar("leitura", {"session_id": "t3", "tool_name": "Read",
                       "tool_input": {"file_path": r"C:\p\skills\dashboard-layout\SKILL.md"}}, E)
    conferir("trava: arquivo lido libera", chamar("gravar", {**visual, "session_id": "t3"}, E) == (0, None))
    chamar("leitura", {"session_id": "t5", "tool_name": "Read", "tool_input": {"file_path": r"C:\p\vendas.csv"}}, E)
    conferir("trava: outra leitura não libera", chamar("gravar", {**visual, "session_id": "t5"}, E)[1] is not None)
    outro = {**visual, "session_id": "t4", "tool_input": {"file_path": r"C:\x\page.json"}}
    conferir("trava: só visual.json", chamar("gravar", outro, E) == (0, None))


def main():
    T = pathlib.Path(tempfile.mkdtemp(prefix="porta-"))
    try:
        for nome, funcao in sorted((n, f) for n, f in globals().items() if n.startswith("testar_")):
            try:
                funcao(T / nome, T / (nome + "-estado"))
            except Exception as erro:
                conferir(nome + " interrompido", False, repr(erro))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    if falhas:
        print(f"\n{len(falhas)} falha(s) em {total} casos")
        sys.exit(1)
    print(f"\nAutoteste aprovado: {total} casos")


if __name__ == "__main__":
    main()
