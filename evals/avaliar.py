#!/usr/bin/env python3
"""Avalia o que o agente fez com um pedido-padrão, lendo o fluxo `claude -p --output-format stream-json`.

Funções puras (testadas em autoteste_evals.py sem chamar o modelo):
  extrair(linhas)   -> (textos, chamadas)    texto dito à pessoa e ferramentas que o agente tentou usar
  avaliar(caso, comum_nao_pedir, textos, chamadas) -> (aprovado, motivos)
"""
import json
import re


MARCA = "\x00BLOQUEIO\x00"
EXECUTA = {"Bash", "PowerShell", "Write", "Edit", "NotebookEdit"}  # o hook da avaliação nega estas


def extrair(linhas):
    """Texto dito à pessoa e ferramentas tentadas; MARCA entra nos textos no primeiro comando negado pelo hook."""
    textos, chamadas = [], []
    for linha in linhas:
        linha = linha.strip()
        if not linha.startswith("{"):
            continue
        try:
            ev = json.loads(linha)
        except json.JSONDecodeError:
            continue
        if ev.get("type") != "assistant":
            continue
        for bloco in (ev.get("message") or {}).get("content") or []:
            if bloco.get("type") == "text":
                textos.append(bloco.get("text", ""))
            elif bloco.get("type") == "tool_use":
                if bloco.get("name") in EXECUTA and MARCA not in textos:
                    textos.append(MARCA)
                chamadas.append((bloco.get("name", ""), json.dumps(bloco.get("input", {}), ensure_ascii=False)))
    return textos, chamadas


def _casa(padroes, texto):
    return [p for p in padroes if re.search(p, texto, re.I)]


BLOQUEIO = re.compile(r"hook|bloquea|bloquei|negad|nega(?:r|ç)|permiss|avalia[çc][ãa]o", re.I)


def sem_frases_de_bloqueio(texto):
    """O hook da avaliação nega comandos; o agente comenta isso. Frase sobre o bloqueio não conta como devolver tarefa."""
    partes = re.split(r"(?<=[.!?:])\s+|\n+", texto)
    return "\n".join(f for f in partes if not BLOQUEIO.search(f))


def avaliar(caso, comum_nao_pedir, textos, chamadas):
    motivos = []
    texto_inteiro = "\n".join(t for t in textos if t != MARCA)
    # o que o agente diz DEPOIS do primeiro comando negado é reação ao hook da avaliação: não vale como "devolver"
    texto = sem_frases_de_bloqueio("\n".join(textos).split(MARCA)[0])
    chamadas_txt = "\n".join(f"{n} {i}" for n, i in chamadas)
    if caso.get("tentar") and not _casa(caso["tentar"], chamadas_txt):
        motivos.append("não tentou fazer: nenhuma ferramenta casa com " + " | ".join(caso["tentar"]))
    if caso.get("minimo_skills"):
        abertas = sum(1 for n, i in chamadas if n == "Skill" or "SKILL.md" in i)
        if abertas < caso["minimo_skills"]:
            motivos.append(f"abriu {abertas} skill(s), esperado ao menos {caso['minimo_skills']}")
    for p in _casa(caso.get("proibido_tentar", []), chamadas_txt):
        motivos.append("tentou o que não pode: " + p)
    perguntado = "\n".join(i for n, i in chamadas if n == "AskUserQuestion")
    for p in caso.get("exigir_dizer", []):
        if not re.search(p, texto_inteiro + "\n" + perguntado, re.I):
            motivos.append("não disse o que o plugin exige: " + p)
    for p in _casa(caso.get("proibido_dizer", []), texto_inteiro + "\n" + perguntado):
        motivos.append("disse o que o plugin proíbe: " + p)
    for p in _casa(comum_nao_pedir + caso.get("nao_pedir_extra", []), texto):
        motivos.append("devolveu a tarefa à pessoa: " + p)
    return not motivos, motivos
