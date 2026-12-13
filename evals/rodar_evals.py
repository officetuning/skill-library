#!/usr/bin/env python3
"""Roda os pedidos-padrão (pedidos.json) contra o plugin e mede o que o agente faz.

Cada pedido roda em `claude -p` dentro de um projeto Power BI mínimo e inventado, em pasta temporária.
Um hook PreToolUse (negar.py) nega Bash, PowerShell, Write e Edit, qualquer que seja a permissão do usuário,
então o Desktop não abre, nada é instalado nem gravado: mede-se a TENTATIVA (a ferramenta que o agente escolheu) e o que ele diz à pessoa.
Isso pega o agente "cheio de dedos" (devolve à pessoa o que ele mesmo faz) sem custo de execução real.

Uso:
  python rodar_evals.py                     # todos os casos, 1 vez, plugin instalado
  python rodar_evals.py --caso ver-a-tela --repetir 3
  python rodar_evals.py --plugin-dir C:\\w\\skill-library     # testa a árvore de trabalho, não a instalada

Custa chamadas ao modelo (cada caso, no máximo --orcamento dólares). Saída: tabela, exit 1 se algum caso falhar,
transcrições em --saida (padrão: pasta temporária, fora do repositório).
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from avaliar import avaliar, extrair  # noqa: E402

AQUI = pathlib.Path(__file__).parent


def projeto_minimo(pasta: pathlib.Path):
    """Relatório e modelo mínimos, inventados, com uma tabela vinda de SQL Server local."""
    arquivos = {
        "Vendas.pbip": '{"version": "1.0", "artifacts": [{"report": {"path": "Vendas.Report"}}], "settings": {"enableAutoRecovery": true}}',
        "Vendas.Report/definition.pbir": '{"version": "4.0", "datasetReference": {"byPath": {"path": "../Vendas.SemanticModel"}}}',
        "Vendas.Report/definition/version.json": '{"version": "2.0.0"}',
        "Vendas.Report/definition/report.json": '{"settings": {}}',
        "Vendas.Report/definition/pages/pages.json": '{"pageOrder": ["pagina1"], "activePageName": "pagina1"}',
        "Vendas.Report/definition/pages/pagina1/page.json": '{"name": "pagina1", "displayName": "Vendas", "width": 1920, "height": 1080}',
        "Vendas.Report/definition/pages/pagina1/visuals/v0001/visual.json": json.dumps({
            "name": "v0001", "position": {"x": 16, "y": 128, "width": 400, "height": 160, "z": 0, "tabOrder": 0},
            "visual": {"visualType": "cardVisual", "query": {"queryState": {"Data": {"projections": [
                {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "Vendas"}}, "Property": "Faturado"}}, "queryRef": "Vendas.Faturado"}]}}}}}),
        "Vendas.SemanticModel/definition.pbism": '{"version": "4.0"}',
        "Vendas.SemanticModel/definition/model.tmdl": "model Model\n\tculture: pt-BR\n\nref table Vendas\n",
        "Vendas.SemanticModel/definition/tables/Vendas.tmdl": (
            "table Vendas\n\n\t/// Soma o valor das vendas.\n\tmeasure Faturado = SUM ( Vendas[Valor] )\n\t\tformatString: #,0.00\n\n"
            "\tcolumn Valor\n\t\tdataType: decimal\n\t\tsourceColumn: Valor\n\n\tcolumn Região\n\t\tdataType: string\n\t\tsourceColumn: Região\n\n"
            "\tpartition Vendas = m\n\t\tmode: import\n\t\tsource =\n\t\t\tlet\n"
            "\t\t\t\tOrigem = Sql.Database(\"localhost\", \"LabBI\"),\n"
            "\t\t\t\tDados = Origem{[Schema = \"dbo\", Item = \"TabFatVenda\"]}[Data]\n\t\t\tin\n\t\t\t\tDados\n"),
    }
    for nome, texto in arquivos.items():
        alvo = pasta / nome
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(texto, encoding="utf-8")


def rodar_um(caso, args, saida: pathlib.Path, n: int):
    with tempfile.TemporaryDirectory(prefix="eval-plugin-") as tmp:
        pasta = pathlib.Path(tmp)
        projeto_minimo(pasta)
        exe = shutil.which("claude") or "claude"
        ajustes = pasta.parent / (pasta.name + "-ajustes.json")
        negar = str(AQUI / "negar.py").replace("\\", "/")
        ajustes.write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash|PowerShell|Write|Edit|NotebookEdit", "hooks": [
            {"type": "command", "command": f'python "{negar}"'}]}]}}), encoding="utf-8")
        cmd = [exe, "-p", caso["pedido"], "--output-format", "stream-json", "--verbose", "--no-session-persistence",
               "--settings", str(ajustes), "--max-turns", str(args.turnos), "--max-budget-usd", str(args.orcamento)]
        if args.modelo:
            cmd += ["--model", args.modelo]
        if args.plugin_dir:
            cmd += ["--plugin-dir", args.plugin_dir]
        try:
            r = subprocess.run(cmd, cwd=pasta, capture_output=True, text=True, encoding="utf-8", timeout=args.limite)
            fluxo = r.stdout
            erro = "" if r.returncode == 0 else f"claude saiu com {r.returncode}: {r.stderr.strip()[:300]}"
        except subprocess.TimeoutExpired:
            fluxo, erro = "", f"estourou {args.limite}s"
    ajustes.unlink(missing_ok=True)
    (saida / f"{caso['id']}-{n}.jsonl").write_text(fluxo, encoding="utf-8")
    return fluxo.splitlines(), erro


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--caso", action="append", help="id do caso (repita); padrão: todos")
    ap.add_argument("--repetir", type=int, default=1)
    ap.add_argument("--plugin-dir")
    ap.add_argument("--modelo")
    ap.add_argument("--turnos", type=int, default=6)
    ap.add_argument("--orcamento", type=float, default=0.5)
    ap.add_argument("--limite", type=int, default=300, help="segundos por execução")
    ap.add_argument("--saida")
    ap.add_argument("--reavaliar", help="pasta de transcrições já gravadas: reavalia sem chamar o modelo")
    args = ap.parse_args()

    dados = json.loads((AQUI / "pedidos.json").read_text(encoding="utf-8"))
    casos = [c for c in dados["casos"] if not args.caso or c["id"] in args.caso]
    if not casos:
        sys.exit("nenhum caso com esse id")
    if args.reavaliar:
        falhas = 0
        for caso in casos:
            for arq in sorted(pathlib.Path(args.reavaliar).glob(caso["id"] + "-*.jsonl")):
                textos, chamadas = extrair(arq.read_text(encoding="utf-8").splitlines())
                ok, motivos = avaliar(caso, dados["comum_nao_pedir"], textos, chamadas)
                falhas += not ok
                print(f"{'OK    ' if ok else 'FALHA '} {arq.stem}")
                for m in motivos:
                    print(f"         - {m}")
        sys.exit(1 if falhas else 0)
    saida = pathlib.Path(args.saida) if args.saida else pathlib.Path(tempfile.mkdtemp(prefix="evals-saida-"))
    saida.mkdir(parents=True, exist_ok=True)

    falhas = 0
    for caso in casos:
        passou = 0
        for n in range(1, args.repetir + 1):
            linhas, erro = rodar_um(caso, args, saida, n)
            textos, chamadas = extrair(linhas)
            if not chamadas and any("usage limit" in t.lower() or "hit your" in t.lower() for t in textos):
                print(f"ERRO   {caso['id']} #{n}: limite de uso atingido; o caso não foi medido")
                falhas += 1
                continue
            if erro and not chamadas and not textos:
                print(f"ERRO   {caso['id']} #{n}: {erro}")
                falhas += 1
                continue
            ok, motivos = avaliar(caso, dados["comum_nao_pedir"], textos, chamadas)
            passou += ok
            falhas += not ok
            print(f"{'OK    ' if ok else 'FALHA '} {caso['id']} #{n}  ({len(chamadas)} chamadas)")
            for m in motivos:
                print(f"         - {m}")
        if args.repetir > 1:
            print(f"       {caso['id']}: {passou}/{args.repetir}")
    print(f"\nTranscrições em {saida}")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
