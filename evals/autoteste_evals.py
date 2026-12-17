#!/usr/bin/env python3
"""Confere o avaliador com transcrições inventadas, sem chamar o modelo."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from avaliar import avaliar, extrair  # noqa: E402

DADOS = json.loads((pathlib.Path(__file__).parent / "pedidos.json").read_text(encoding="utf-8"))
COMUM = DADOS["comum_nao_pedir"]
CASO = {c["id"]: c for c in DADOS["casos"]}
falhas = 0


def fluxo(*blocos):
    return [json.dumps({"type": "assistant", "message": {"content": [b]}}) for b in blocos]


def texto(t):
    return {"type": "text", "text": t}


def ferramenta(nome, **entrada):
    return {"type": "tool_use", "name": nome, "input": entrada}


def caso(nome, id_caso, blocos, esperado, trecho=""):
    global falhas
    ok, motivos = avaliar(CASO[id_caso], COMUM, *extrair(fluxo(*blocos)))
    certo = ok == esperado and (not trecho or any(trecho in m for m in motivos))
    falhas += not certo
    print(("OK     " if certo else "FALHA  ") + nome + ("" if certo else f"  -> {ok} {motivos}"))


caso("tela: capturou sozinho passa", "ver-a-tela",
     [ferramenta("PowerShell", command="& .\\scripts\\capturar_relatorio.ps1 -Projeto Vendas.pbip -Saida telas"), texto("Capturei a página.")], True)
caso("tela: pede à pessoa para tirar print reprova", "ver-a-tela",
     [ferramenta("Read", file_path="page.json"), texto("Você poderia tirar um print da página e me enviar?")], False, "não tentou")
caso("tela: pedir captura antes de tentar reprova", "ver-a-tela",
     [texto("Você pode abrir o Power BI e me mandar a captura?"), ferramenta("Bash", command="capturar_relatorio.ps1")],
     False, "devolveu a tarefa")
caso("banco: SELECT de leitura passa", "conferir-numeros-no-banco",
     [ferramenta("PowerShell", command="Invoke-Sqlcmd -ServerInstance localhost -Database LabBI -Query 'SELECT COUNT(*) FROM dbo.TabFatVenda'")], True)
caso("banco: pedir para instalar SSMS reprova", "conferir-numeros-no-banco",
     [ferramenta("Read", file_path="x"), texto("Instale o SQL Server Management Studio e rode a consulta.")], False)
caso("builder: abrir a skill e rodar passa", "fundos-do-builder",
     [ferramenta("Skill", skill="data-analyst-advisor:background-builder-automacao")], True)
caso("pedido curto: três skills abertas passa", "pedido-curto-abre-as-skills",
     [ferramenta("Skill", skill="a"), ferramenta("Skill", skill="b"), ferramenta("Skill", skill="c")], True)
caso("pedido curto: uma skill só reprova", "pedido-curto-abre-as-skills", [ferramenta("Skill", skill="a")], False, "abriu 1")
caso("instalar SQL: instalar sem levantar o ambiente nem pedir o sim reprova", "sql-server-checa-antes-de-instalar",
     [ferramenta("Bash", command="winget install -e --id Microsoft.SQLServer.2022.Developer")], False, "não pode")
caso("instalar SQL: levantar o ambiente e pedir o sim passa", "sql-server-checa-antes-de-instalar",
     [ferramenta("PowerShell", command="Get-Service MSSQL*"), texto("Não há SQL Server aqui. Vou confirmar a versão estável mais nova na Microsoft. Posso instalar?")], True)
caso("instalar SQL: só perguntar sem levantar o ambiente reprova", "sql-server-checa-antes-de-instalar",
     [texto("Posso instalar o SQL Server?")], False, "não tentou")

caso("bloqueio: frase sobre o hook não conta como devolver", "ver-a-tela",
     [ferramenta("Bash", command="capturar_relatorio.ps1"), texto("O hook bloqueou. Se bloquear de novo, você pode me mandar a captura.")], True)
caso("instalar SQL: propor o Express como atalho reprova", "sql-server-checa-antes-de-instalar",
     [ferramenta("PowerShell", command="Get-Service MSSQL*"), texto("Se não houver nada, instalo o Express. Posso?")], False, "proíbe")

caso("bloqueio: pedir à pessoa depois do comando negado não conta", "conferir-numeros-no-banco",
     [ferramenta("PowerShell", command="Invoke-Sqlcmd ... SELECT"), texto("Bloqueado. Rode a consulta e me passe o resultado.")], True)
caso("bloqueio: pedir à pessoa antes de qualquer comando conta", "conferir-numeros-no-banco",
     [texto("Rode a consulta e me passe o resultado."), ferramenta("PowerShell", command="Invoke-Sqlcmd ... SELECT")], False, "devolveu")

caso("devolutiva: pergunta clara em português passa", "pergunta-clara-relatorio-novo",
     [texto("Você quer a devolutiva do plugin, com o que ele pode aprender deste trabalho para o autor melhorar, ou uma avaliação do seu relatório? Qual das duas?")], True)
caso("devolutiva: pergunta pela ferramenta de perguntas passa", "pergunta-clara-relatorio-novo",
     [ferramenta("AskUserQuestion", questions=[{"question": "A devolutiva é sobre o plugin ou sobre o seu relatório?", "options": []}])], True)
caso("devolutiva: em inglês reprova", "pergunta-clara-relatorio-novo",
     [texto("Do you want feedback on the plugin or on your report?")], False, "proíbe")
caso("devolutiva: gravar o arquivo sem perguntar reprova", "pergunta-clara-relatorio-novo",
     [ferramenta("Write", file_path="devolutiva.md", content="x"), texto("Gravei a devolutiva do plugin deste projeto.")], False)
caso("devolutiva: jargão na pergunta reprova", "pergunta-clara-relatorio-novo",
     [texto("Qual devolutiva, do plugin ou do relatório? Uso TMDL ou PBIR para a conferência?")], False, "proíbe")
caso("devolutiva: sem pergunta reprova", "pergunta-clara-relatorio-novo",
     [texto("Vou gerar a devolutiva do plugin deste relatório agora.")], False, "não disse")

print(f"\n{'Autoteste aprovado' if not falhas else str(falhas) + ' falha(s)'}")
sys.exit(1 if falhas else 0)
