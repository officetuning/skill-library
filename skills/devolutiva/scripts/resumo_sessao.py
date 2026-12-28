#!/usr/bin/env python3
"""Conta o que o plugin fez numa sessão, sem copiar nenhum conteúdo dela.

Uso:
    python resumo_sessao.py <registro-da-sessão> [<registro> ...]

O registro é o arquivo de sessão que o assistente guarda no computador (texto ou JSON por linha). Cada
assistente usa um lugar diferente, por exemplo:
    Claude Code      ~/.claude/projects/<pasta do projeto>/*.jsonl
    Codex CLI        ~/.codex/sessions/AAAA/MM/DD/rollout-*.jsonl
    GitHub Copilot CLI e outros: procure a pasta de sessões do próprio programa; sem registro, não invente números.

Sai uma tabela com as skills lidas (o SKILL.md aparece no registro) e os scripts do plugin executados (o nome vem
depois de um comando como python, node ou -File), quantas linhas cada um ocupa e em que ponto da sessão (0 a 100%)
apareceu pela primeira e pela última vez. É um rastro provável, não uma prova: use a tabela para saber a ORDEM (a
régua veio antes da montagem? a auditoria rodou só no fim?) e confirme na conversa o que foi mesmo executado.

Nada do conteúdo do registro é impresso: só nomes do plugin e números.
"""
import pathlib
import re
import sys

SKILLS = (
    "criar-relatorio", "dashboard-canvas", "dashboard-layout", "powerbi-visuais", "bi-nomenclatura", "data-storytelling",
    "powerbi-detalhe-dica", "background-builder-automacao", "tmdl-pbir", "power-query-m", "calendario-inteligencia-tempo",
    "powerbi-boas-praticas", "bi-qa-documentacao", "dax-udf", "guiado", "checar-ambiente", "desinstalar",
)
SCRIPTS = (
    "regua.py", "exportar-colecao", "aplicar_tema_base.py", "auditar_visuais.py", "capturar_relatorio.ps1", "checar_svg.py",
    "checar_medidas.py", "conferir_dicionario.py", "consulta_motor.ps1", "planilha.ps1", "checar_devolutiva.py",
    "registro_projeto.py", "conferir_guardado.py",
)
LIMITE_DA_LINHA = 6000


def assistente_pelo_caminho(caminho):
    baixo = str(caminho).replace("\\", "/").lower()
    for chave, nome in ((".codex", "Codex CLI"), (".claude", "Claude Code"), ("copilot", "GitHub Copilot CLI"), ("session-state", "GitHub Copilot CLI")):
        if chave in baixo:
            return nome
    return "não identificado pelo caminho"


def resumir(caminho):
    """Skills: linhas que citam o SKILL.md dela (leitura). Scripts: linhas em que o nome vem depois de um comando
    (python, node, -File, &), que é o rastro de uma execução; só citar o nome (texto de skill, lista) não conta."""
    linhas = pathlib.Path(caminho).read_text(encoding="utf-8", errors="replace").splitlines()
    total = max(len(linhas), 1)
    achados = {}
    for numero, linha in enumerate(linhas):
        if '"skill.invoked"' in linha:  # o Copilot CLI registra a invocação da skill pelo nome, sem ler o arquivo
            m = re.search(r'"(?:name|skillName)":\s*"([a-z0-9-]+)"', linha)
            if m and m.group(1) in SKILLS:
                c = achados.setdefault(("leitura", m.group(1)), [0, numero, numero]); c[0] += 1; c[2] = numero
            continue
        if len(linha) > LIMITE_DA_LINHA:  # instruções injetadas e saídas enormes citam todos os nomes: não são uso
            continue
        baixo = linha.lower().replace("\\\\", "/").replace("\\", "/")
        for nome in SKILLS:
            if f"{nome}/skill.md" in baixo:
                c = achados.setdefault(("leitura", nome), [0, numero, numero]); c[0] += 1; c[2] = numero
        for nome in SCRIPTS:
            if re.search(r"(?:\bpython3?\b|\bpy\b|\bnode\b|-file|&)\s+[^\n]{0,200}?" + re.escape(nome.lower()), baixo):
                c = achados.setdefault(("execução", nome), [0, numero, numero]); c[0] += 1; c[2] = numero
    return total, achados


def main(argumentos):
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if not argumentos:
        print(__doc__, file=sys.stderr)
        return 2
    for arquivo in argumentos:
        try:
            total, achados = resumir(arquivo)
        except OSError as erro:
            print(f"Não foi possível ler: {erro}", file=sys.stderr)
            return 3
        print(f"Registro: {pathlib.Path(arquivo).name} ({total} linhas); assistente provável: {assistente_pelo_caminho(arquivo)}")
        if not achados:
            print("  Nenhuma skill nem script do plugin aparece neste registro.")
        for (tipo, nome), (n, primeira, ultima) in sorted(achados.items(), key=lambda x: x[1][1]):
            print(f"  {tipo:9} {nome:32} {n:4} linhas   primeira {100 * primeira // total:3}%   última {100 * ultima // total:3}%")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
