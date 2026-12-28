#!/usr/bin/env python3
"""Diz se a versão atual do projeto está guardada no Git. Só lê: não cria repositório, commit nem cópia.

Uso:
    python conferir_guardado.py <Projeto>.pbip | <pasta do projeto>

Aponte para a pasta quando o .pbip estiver numa subpasta. Olha só essa pasta, mesmo que o repositório seja a
pasta mãe. "Nada a gravar" não basta: confere também se o .pbip e as pastas `definition` estão de fato no Git
(um repositório pode ignorar o projeto inteiro) e lista o que ficou de fora pelo .gitignore, como uma base .zip.

Saída 0: guardado. 1: não guardado (falta commit, sem repositório, sem nenhuma versão, ignorado).
2: não deu para conferir (Git ausente ou com erro, pasta inválida); nunca leia 2 como guardado.
Prova o commit neste computador, não uma cópia fora dele.
"""
import os
import pathlib
import re
import subprocess
import sys

LIMITE = 15
COPIA = "sem Git, proponha à pessoa uma cópia da pasta com a data no nome, fora da pasta do projeto"
# ignorado que não faz falta: cache, preferências locais, registros de execução e temporários
SEM_FALTA = re.compile(r"(^|/)(\.pbi|__pycache__|node_modules|\.?venv|_tmp[^/]*)(/|$)|\.(abf|pyc|log|err|tmp)$|(^|/)~\$", re.I)


class SemResposta(Exception):
    """O Git não respondeu: o estado do projeto é desconhecido."""


def _git(pasta, *args):
    ambiente = dict(os.environ, LC_ALL="C", LANGUAGE="C", GIT_OPTIONAL_LOCKS="0")
    try:
        return subprocess.run(["git", "-c", "core.quotepath=off", "-c", "core.longpaths=true", "-C", str(pasta), *args],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=ambiente, timeout=60)
    except FileNotFoundError:
        raise SemResposta("o Git não está instalado; " + COPIA)
    except (OSError, subprocess.TimeoutExpired) as erro:
        raise SemResposta(f"o Git não respondeu ({type(erro).__name__})")


def _ler(pasta, *args):
    r = _git(pasta, *args)
    if r.returncode:
        raise SemResposta("o Git deu erro: " + ((r.stderr.strip().splitlines() or ["sem mensagem"])[0]))
    return [x for x in r.stdout.split("\0") if x]


def essenciais(pasta):
    """O .pbip e as pastas `definition` do projeto, relativos à pasta."""
    achados = [p.relative_to(pasta).as_posix() for p in sorted([*pasta.glob("*.pbip"), *pasta.glob("*/*.pbip")])]
    for fim in ("*.Report/definition", "*.SemanticModel/definition"):
        achados += [d.relative_to(pasta).as_posix() + "/" for d in sorted([*pasta.glob(fim), *pasta.glob("*/" + fim)]) if d.is_dir()]
    return achados


def situacao(pasta):
    """(código, resumo em uma linha, detalhes)."""
    texto = os.path.abspath(pasta)
    if texto.startswith("\\\\?\\") and not texto.startswith("\\\\?\\UNC"):  # o Git não aceita o prefixo de caminho longo
        texto = texto[4:]
    pasta = pathlib.Path(texto)
    try:
        if not pasta.is_dir():
            raise SemResposta(f"pasta não encontrada: {pasta}")
        principais = essenciais(pasta)
        if not any(p.endswith(".pbip") for p in principais):
            raise SemResposta("não há .pbip nesta pasta nem um nível abaixo")
        r = _git(pasta, "rev-parse", "--show-prefix")
        if r.returncode:
            if "not a git repository" in r.stderr:
                return 1, "NÃO guardado: a pasta não está num repositório Git; proponha criar um, ou, " + COPIA, []
            raise SemResposta("o Git deu erro: " + ((r.stderr.strip().splitlines() or ["sem mensagem"])[0]))
        prefixo = r.stdout.rstrip("\r\n")
        if _git(pasta, "rev-parse", "--verify", "--quiet", "HEAD").returncode:
            return 1, "NÃO guardado: o repositório ainda não tem nenhuma versão gravada (commit)", []
        versionados = _ler(pasta, "ls-files", "-z", "--", ".")
        fora = [p for p in principais if not any(v == p or (p.endswith("/") and v.startswith(p)) for v in versionados)]
        pendentes, ignorados = [], []
        for item in _ler(pasta, "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all",
                         "--ignored=matching", "--", "."):
            estado, nome = item[:2], item[3:]
            nome = nome[len(prefixo):] if nome.startswith(prefixo) else nome
            if estado == "!!":
                if not SEM_FALTA.search(nome):
                    ignorados.append(nome)
            else:
                pendentes.append((("novo" if estado == "??" else "apagado" if "D" in estado else "alterado"), nome))
    except SemResposta as erro:
        return 2, f"não foi possível conferir se o projeto está guardado: {erro}", []
    detalhes = []
    if fora:
        detalhes.append("Fora do Git (o relatório não está guardado sem isto):")
        detalhes += ["  " + p for p in fora]
    if pendentes:
        detalhes.append("Sem commit:")
        detalhes += [f"  {tipo}: {nome}" for tipo, nome in pendentes[:LIMITE]]
        if len(pendentes) > LIMITE:
            detalhes.append(f"  ... e mais {len(pendentes) - LIMITE}")
    if ignorados:
        detalhes.append("Ignorados pelo .gitignore (não entram em commit nenhum; confira se algum faz falta):")
        detalhes += ["  " + nome for nome in ignorados[:LIMITE]]
        if len(ignorados) > LIMITE:
            detalhes.append(f"  ... e mais {len(ignorados) - LIMITE}")
    if fora or pendentes:
        partes = ([f"{len(fora)} parte(s) essencial(is) fora do Git"] if fora else []) + \
                 ([f"{len(pendentes)} arquivo(s) sem commit"] if pendentes else [])
        return 1, "NÃO guardado: " + " e ".join(partes), detalhes
    resumo = "projeto guardado no Git deste computador"
    if ignorados:
        resumo += f"; {len(ignorados)} item(ns) ignorado(s) pelo .gitignore, confira se algum faz falta"
    return 0, resumo, detalhes


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(sys.argv) == 2 else 2
    alvo = pathlib.Path(sys.argv[1])
    codigo, resumo, detalhes = situacao(alvo.parent if alvo.suffix.lower() == ".pbip" else alvo)
    print(resumo[0].upper() + resumo[1:])
    if detalhes:
        print("\n".join(detalhes))
    return codigo


if __name__ == "__main__":
    sys.exit(main())
