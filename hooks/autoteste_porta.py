#!/usr/bin/env python3
"""Autoteste dos hooks da porta de entrada (só biblioteca padrão)."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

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


def pausa_do_relogio():
    """No Windows o horário de gravação do arquivo atrasa até ~15 ms em relação a time.time().
    Sem esta pausa, um relatório gravado logo depois do início da sessão parecia anterior a ela."""
    time.sleep(0.1)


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
    conferir("início: diz a pasta de scripts da versão em uso", "bi-qa-documentacao" in contexto and "scripts" in contexto, repr(r)[-200:])
    conferir("início: um projeto só não pergunta qual", "qual alterar" not in contexto)
    for nome in ("Gerencial", "Individual"):
        arquivo(T / "dois" / f"{nome}.pbip", "{}")
    r2 = chamar("inicio", {"session_id": "s5", "cwd": str(T / "dois"), "source": "startup"}, E)[1]
    contexto2 = r2["hookSpecificOutput"]["additionalContext"] if isinstance(r2, dict) else ""
    conferir("início: dois projetos pedem para confirmar qual alterar",
             "qual alterar" in contexto2 and "Gerencial" in contexto2 and "Individual" in contexto2, contexto2[-300:])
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


def testar_conferencia(T, E):
    chamar("leitura", {"session_id": "t6", "tool_name": "Skill", "tool_input": {"skill": "dashboard-layout"}}, E)
    visual = {"session_id": "t6", "tool_input": {"file_path": "a/visual.json"}}
    conferir("trava: skill sem prefixo libera", chamar("gravar", visual, E) == (0, None))
    projeto = T / "relatório x"
    paginas = projeto / "Vendas.Report" / "definition" / "pages"
    arquivo(paginas / "pages.json", json.dumps({"pageOrder": ["p"]}))
    arquivo(paginas / "p" / "page.json", json.dumps({"name": "p", "displayName": "Visão", "width": 1920, "height": 1080}))
    visual_json = arquivo(paginas / "p" / "visuals" / "v" / "visual.json", json.dumps(
        {"name": "v", "position": {"x": 33, "y": 40, "width": 360, "height": 150}, "visual": {"visualType": "card"}}))
    antigo = os.path.getmtime(visual_json) - 100
    os.utime(visual_json, (antigo, antigo))
    parada = {"session_id": "e1", "cwd": str(projeto), "stop_hook_active": False}
    chamar("inicio", {"session_id": "e1", "cwd": str(projeto), "source": "startup"}, E)
    conferir("conferência: relatório que não mudou", chamar("encerrar", parada, E) == (0, None))
    depois = antigo + 3600
    os.utime(visual_json, (depois, depois))
    codigo, r = chamar("encerrar", parada, E)
    motivo = r.get("reason", "") if isinstance(r, dict) else ""
    conferir("conferência: devolve as pendências", codigo == 0 and r and r.get("decision") == "block"
             and "grade de 8" in motivo and "[decidir]" in motivo, repr(r)[:300])
    conferir("conferência: só uma vez", chamar("encerrar", parada, E) == (0, None))
    chamar("inicio", {"session_id": "e2", "cwd": str(projeto), "source": "startup"}, E)
    os.utime(visual_json, (depois + 3600, depois + 3600))
    conferir("conferência: não repete dentro do próprio Stop",
             chamar("encerrar", {**parada, "session_id": "e2", "stop_hook_active": True}, E) == (0, None))
    conferir("conferência: sessão sem início não age",
             chamar("encerrar", {**parada, "session_id": "e9"}, E) == (0, None))
    ilegivel = T / "ilegível"
    chamar("inicio", {"session_id": "e3", "cwd": str(ilegivel), "source": "startup"}, E)
    arquivo(ilegivel / "X.Report" / "definition" / "report.json", "{}")
    conferir("conferência: relatório ilegível deixa encerrar",
             chamar("encerrar", {**parada, "session_id": "e3", "cwd": str(ilegivel)}, E) == (0, None))


def testar_registro(T, E):
    h = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    conferir("registro: quatro eventos", set(h) == {"SessionStart", "PostToolUse", "PreToolUse", "Stop"}, str(set(h)))
    conferir("registro: o que cada um vigia", h["PostToolUse"][0]["matcher"] == "Read|Skill"
             and [g["matcher"] for g in h["PreToolUse"]] == ["Write|Edit", "Bash|PowerShell"])
    comandos = [g["hooks"][0]["command"] for grupos in h.values() for g in grupos
                if "porta.py" in g["hooks"][0]["command"]]
    conferir("registro: caminho do plugin entre aspas",
             all('"${CLAUDE_PLUGIN_ROOT}/hooks/porta.py"' in c for c in comandos), str(comandos))
    conferir("registro: eventos que o script conhece",
             sorted(c.split()[-1] for c in comandos) == ["encerrar", "gravar", "inicio", "instalar", "leitura"], str(comandos))


def testar_paralelo(T, E):
    import threading
    sys.path.insert(0, str(HOOKS))
    import porta
    os.environ["CLAUDE_PLUGIN_DATA"] = str(E)
    perdidas = 0
    for n in range(150):  # leituras em paralelo disparam vários hooks ao mesmo tempo
        porta.guardar(f"p{n}", inicio=1.0)
        juntas = [threading.Thread(target=porta.guardar, args=(f"p{n}",), kwargs={campo: True})
                  for campo in ("leu", "recusou", "conferiu")]
        for t in juntas:
            t.start()
        for t in juntas:
            t.join()
        anotado = porta.ler_estado(f"p{n}")
        perdidas += not all(anotado.get(c) for c in ("inicio", "leu", "recusou", "conferiu"))
    del os.environ["CLAUDE_PLUGIN_DATA"]
    conferir("paralelo: nenhum registro se perde", not perdidas, f"{perdidas} de 150")


def testar_mesmo_campo(T, E):
    """Dois hooks gravando o mesmo campo enquanto um terceiro lê: o valor nunca some."""
    import threading
    sys.path.insert(0, str(HOOKS))
    import porta
    os.environ["CLAUDE_PLUGIN_DATA"] = str(E)
    porta.guardar("mc", leu=True)
    parar = threading.Event()

    def escrever():
        while not parar.is_set():
            porta.guardar("mc", leu=True)

    escritores = [threading.Thread(target=escrever) for _ in range(2)]
    for t in escritores:
        t.start()
    perdidas = 0
    inicio = time.time()
    leituras = 0
    while time.time() - inicio < 2:
        leituras += 1
        perdidas += not porta.ler_estado("mc").get("leu")
    parar.set()
    for t in escritores:
        t.join()
    sobras = [p.name for p in (E / "sessoes").glob("mc.*.tmp")]
    del os.environ["CLAUDE_PLUGIN_DATA"]
    conferir("mesmo campo: nenhuma leitura perde o valor", not perdidas, f"{perdidas} de {leituras}")
    conferir("mesmo campo: não sobra rascunho", not sobras, str(sobras))


def testar_regras(T, E):
    texto = REGRAS.read_text(encoding="utf-8")
    for skill in (HOOKS.parent / "skills").glob("*/SKILL.md"):
        if "disable-model-invocation: true" in skill.read_text(encoding="utf-8"):
            nome = skill.parent.name
            conferir(f"regras: {nome} só a pessoa chama", f"`{nome}`" not in texto
                     and f"/data-analyst-advisor:{nome}" in texto)
    minusculo = texto.lower()
    conferir("regras: pergunta à pessoa no idioma dela e em palavras comuns",
             "toda pergunta à pessoa vai no idioma dela e em palavras comuns" in minusculo)


def testar_autonomia(T, E):
    """O agente sabe o que faz sozinho e não devolve a tarefa cedo demais."""
    texto = REGRAS.read_text(encoding="utf-8")
    conferir("regras: lista o que o agente faz sozinho",
             all(t in texto for t in ("Faça você", "capturar", "Builder", "SELECT", "conferir-numeros-na-fonte")))
    baixo = texto.lower()
    conferir("regras: SQL Server só com necessidade, ambiente levantado e sim da pessoa",
             all(t in baixo for t in ("instale só se for preciso", "levantar o ambiente", "com o sim da pessoa")))
    conferir("regras: SQL Server na versão estável compatível mais nova, vista em fonte oficial",
             all(t in baixo for t in ("versão mais nova entre as estáveis e compatíveis", "fonte oficial da microsoft", "nunca uma versão anterior")))
    conferir("regras: não proíbe mais instalar SQL Server", "nunca instale nem ofereça instalar sql server" not in baixo)
    conferir("regras: não pedir captura à pessoa, rodar capturar_relatorio", "nem peça captura, PDF ou print" in texto)
    conferir("regras: criar relatório abre todas as skills da lista", "**abra todas**" in texto)
    conferir("regras: não improvise, ícone próprio e cena por página", all(t in baixo for t in (
        "não improvise", "ícone próprio por indicador", "cena svg por página")))
    conferir("regras: criar relatório começa pela skill criar-relatorio", "`criar-relatorio` (o caminho inteiro" in texto)
    skill = (HOOKS.parent / "skills/background-builder-automacao/SKILL.md").read_text(encoding="utf-8")
    manual = skill.rindex("caminho manual") if "caminho manual" in skill else -1
    conferir("builder: caminho manual só depois de falhas", manual > skill.index("Faça você") >= 0)
    captura = (HOOKS.parent / "skills/bi-qa-documentacao/scripts/capturar_relatorio.ps1").read_text(encoding="utf-8-sig")
    conferir("captura: aviso de cache não manda pedir fonte", "(normal)" in captura)
    conferir("conferir números: referência existe",
             (HOOKS.parent / "skills/bi-qa-documentacao/references/conferir-numeros-na-fonte.md").is_file())


def relatorio(raiz, paginas, dicionario=False):
    """Projeto inventado; paginas = {nome: [tipos de visual]}. Devolve a pasta definition."""
    definicao = raiz / "Vendas.Report" / "definition"
    for i, (nome, tipos) in enumerate(paginas.items()):
        pasta = definicao / "pages" / f"p{i}"
        arquivo(pasta / "page.json", json.dumps({"name": f"p{i}", "displayName": nome}))
        for j, tipo in enumerate(tipos):
            consulta = {"Entity": "Dicionário" if tipo == "tableEx" else "Vendas"}
            arquivo(pasta / "visuals" / f"v{j}" / "visual.json",
                    json.dumps({"name": f"v{j}", "position": {"x": 33, "y": 40, "width": 360, "height": 160},
                                "visual": {"visualType": tipo, "query": consulta}}))
    if dicionario:
        arquivo(raiz / "Vendas.SemanticModel" / "definition" / "tables" / "Dicionário.tmdl",
                "/// dicionário\ntable Dicionário\n\tisHidden\n")
    return definicao


def testar_estrutura(T, E):
    sys.path.insert(0, str(HOOKS))
    import porta
    faltas = porta.faltas(relatorio(T / "nada", {"Visão Geral": ["slicer"]}))
    conferir("estrutura: cobra as três", len(faltas) == 3 and "Início" in faltas[0] and "Sobre" in faltas[1]
             and "Dicionário" in faltas[2], str(faltas))
    completo = relatorio(T / "tudo", {"Inicio": [], "Visão": ["slicer"], "SOBRE": ["tableEx"]}, dicionario=True)
    conferir("estrutura: completo não falta nada", porta.faltas(completo) == [], str(porta.faltas(completo)))
    sem_visual = relatorio(T / "meio", {"Início": [], "Sobre": ["textbox"]}, dicionario=True)
    conferir("estrutura: dicionário fora da Sobre", len(porta.faltas(sem_visual)) == 1)

    def encerrar(sessao, projeto):
        r = chamar("encerrar", {"session_id": sessao, "cwd": str(projeto), "stop_hook_active": False}, E)[1]
        return r.get("reason", "") if isinstance(r, dict) else ""

    chamar("inicio", {"session_id": "n1", "cwd": str(T / "novo"), "source": "startup"}, E)
    pausa_do_relogio()
    relatorio(T / "novo", {"Visão Geral": ["card"]})
    motivo = encerrar("n1", T / "novo")
    conferir("estrutura: relatório novo é cobrado antes da auditoria",
             "página Sobre" in motivo and "já existia" in motivo
             and motivo.index("página Início") < motivo.index("##"), motivo[:300])
    antigo = relatorio(T / "velho", {"Visão Geral": ["card", "slicer"]})
    primeiro, segundo = sorted(antigo.glob("pages/*/visuals/*/visual.json"))
    os.utime(primeiro, (1_000_000, 1_000_000))
    chamar("inicio", {"session_id": "n2", "cwd": str(T / "velho"), "source": "startup"}, E)
    depois = os.path.getmtime(segundo) + 3600
    os.utime(segundo, (depois, depois))
    motivo = encerrar("n2", T / "velho")
    conferir("estrutura: relatório antigo só leva a auditoria", motivo and "página Início" not in motivo, motivo[:300])


def testar_tela(T, E):
    """Relatório mudado e nunca capturado: o encerramento cobra a tela; com a marca, não."""
    projeto = T / "tela"
    projeto.mkdir(parents=True)
    chamar("inicio", {"session_id": "t1", "cwd": str(projeto), "source": "startup"}, E)
    chamar("inicio", {"session_id": "t2", "cwd": str(projeto), "source": "startup"}, E)
    pausa_do_relogio()
    definicao = projeto / "R.Report/definition"
    arquivo(definicao / "pages/p/page.json", '{"displayName": "Sobre"}')
    arquivo(definicao / "pages/p/visuals/v/visual.json",
            '{"name": "v", "position": {"x": 0, "y": 0, "width": 8, "height": 8}, '
            '"visual": {"visualType": "textbox"}}')
    r = chamar("encerrar", {"session_id": "t1", "cwd": str(projeto), "stop_hook_active": False}, E)[1]
    conferir("tela: sem captura o encerramento cobra", bool(r) and "Ninguém viu a tela" in r["reason"], str(r))
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skills/bi-qa-documentacao/scripts"))
    import marca_telas
    os.environ["DAA_TELAS"] = str(T / "marcas")
    marca_telas.gravar(definicao, marca_telas.resumo(definicao))
    r = chamar("encerrar", {"session_id": "t2", "cwd": str(projeto), "stop_hook_active": False}, E)[1]
    conferir("tela: com captura o encerramento não cobra", not r or "Ninguém viu a tela" not in r["reason"], str(r))


def testar_homonimos(T, E):
    """Cópias de mesmo nome em subpastas: a mensagem do encerramento mostra cada caminho."""
    projeto = T / "hom"
    projeto.mkdir(parents=True)
    chamar("inicio", {"session_id": "h1", "cwd": str(projeto), "source": "startup"}, E)
    pausa_do_relogio()
    for sub_ in ("principal", "copia"):
        definicao = projeto / sub_ / "R.Report/definition"
        arquivo(definicao / "pages/p/page.json", '{"displayName": "Sobre"}')
        arquivo(definicao / "pages/p/visuals/v/visual.json",
                '{"name": "v", "position": {"x": 0, "y": 0, "width": 8, "height": 8}, "visual": {"visualType": "textbox"}}')
    r = chamar("encerrar", {"session_id": "h1", "cwd": str(projeto), "stop_hook_active": False}, E)[1]
    motivo = (r or {}).get("reason", "")
    conferir("homônimos: cada caminho aparece", "principal/R.Report" in motivo and "copia/R.Report" in motivo, motivo)
    conferir("homônimos: avisa que a captura vale só para a pasta capturada", "mesmo nome em pastas diferentes" in motivo, motivo)


def testar_auditoria_quebrada(T, E):
    definicao = relatorio(T, {"Início": [], "Sobre": ["tableEx"]}, dicionario=True)
    sem_posicao = arquivo(definicao / "pages" / "p0" / "visuals" / "x" / "visual.json",
                          json.dumps({"visual": {"visualType": "card"}}))
    chamar("inicio", {"session_id": "q1", "cwd": str(T), "source": "startup"}, E)
    depois = os.path.getmtime(sem_posicao) + 3600
    os.utime(sem_posicao, (depois, depois))
    r = chamar("encerrar", {"session_id": "q1", "cwd": str(T), "stop_hook_active": False}, E)
    conferir("conferência: auditoria que quebra não bloqueia vazio", r == (0, None), repr(r)[:300])


def testar_instalacao(T, E):
    def decidir(comando, ferramenta="Bash"):
        r = chamar("instalar", {"session_id": "i1", "tool_name": ferramenta,
                                "tool_input": {"command": comando}}, E)[1]
        saida = r.get("hookSpecificOutput", {}) if isinstance(r, dict) else {}
        return saida.get("permissionDecision"), saida.get("permissionDecisionReason", "")

    oficiais = [
        "winget install -e --id DaxStudio.DaxStudio --source winget",
        "winget upgrade --id TabularEditor.TabularEditor.2 -e",
        'winget install -e --id Python.Python.3.13 --override "/quiet PrependPath=1"',
        "winget install --id=Git.Git -e",
        "winget.exe install -e --id Microsoft.PowerBI",
        "winget install -e --id OpenJS.NodeJS.LTS",
        "python -m pip install playwright",
        "python -m pip install pillow",
        'npm install --prefix "$env:USERPROFILE\\.bb-automacao" playwright',
        "npm i docx",
        "Install-Module -Name SqlServer -Scope CurrentUser",
        "cd x && pip install -U playwright",
        "winget install -e --id Python.Python.3.12",
        "winget install -e --id OpenJS.NodeJS",
    ]
    for comando in oficiais:
        decisao, motivo = decidir(comando)
        conferir("instalação: oficial pergunta", decisao == "ask" and "oficial" in motivo, f"{comando} -> {decisao}")
    erradas = [
        "winget install daxstudio",
        "winget install --id Someone.DaxStudio",
        "winget install -e --id DaxStudio.DaxStudio --source outra",
        "winget install --manifest python.yaml",
        "choco install daxstudio",
        "pip install playwright --index-url http://exemplo.invalid/simple",
        "pip install git+https://exemplo.invalid/playwright",
        "npm install docx --registry http://exemplo.invalid",
        "Install-Module SqlServer -Repository Outro",
        "curl -L https://exemplo.invalid/DaxStudio_setup.exe -o d.exe",
        "Invoke-WebRequest https://exemplo.invalid/python-3.13.exe -OutFile p.exe",
    ]
    for comando in erradas:
        decisao, motivo = decidir(comando, "PowerShell")
        conferir("instalação: fonte errada é recusada", decisao == "deny" and ("winget install" in motivo
                 or "install" in motivo.lower()), f"{comando} -> {decisao}")
    for comando in ("npm install", "pip install pandas", "winget install Mozilla.Firefox", "git status",
                    "winget list", "pip install python-docx", "curl https://exemplo.invalid/dados.csv -o d.csv", ""):
        conferir("instalação: o resto passa", decidir(comando) == (None, ""), comando)


def testar_hooks_sem_bloqueio(T, E):
    """Sem Git Bash, um PreToolUse que falha bloqueia a ferramenta: Python ausente não pode travar a sessão."""
    eventos = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    todos = [h for grupos in eventos.values() for g in grupos for h in g["hooks"]]
    presos = [h["command"] for h in todos if h.get("onFailure") != "continue"]
    conferir("bloqueio: todo hook segue em frente se falhar", not presos, repr(presos))
    conferir("bloqueio: nenhum hook exige bash", not [h for h in todos if h.get("shell") == "bash"])


def testar_aviso_python(T, E):
    grupos = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    aviso = [h for g in grupos for h in g["hooks"] if "porta.py" not in h["command"]]
    conferir("aviso: existe, sem shell e sem depender do Python",
             len(aviso) == 1 and aviso[0]["command"] == "powershell" and "-Command" in aviso[0].get("args", []))
    powershell = shutil.which("powershell") or shutil.which("pwsh")
    if len(aviso) != 1 or "args" not in aviso[0]:
        return  # o caso acima já reprovou
    if not powershell:
        print("PULADO aviso do Python (sem PowerShell)")
        return
    roteiro = aviso[0]["args"][-1]

    def rodar(python, py):
        """Troca `python` e `py` por funções que saem com o código dado; None imita comando inexistente."""
        falsos = "".join(f"function {nome} {{ {'throw 1' if c is None else f'$global:LASTEXITCODE = {c}'} }}\n"
                         for nome, c in (("python", python), ("py", py)))
        r = subprocess.run([powershell, "-NoProfile", "-NonInteractive", "-Command", falsos + roteiro],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        return r.returncode, r.stdout.strip()

    codigo, texto = rodar(None, None)
    conferir("aviso: sem Python manda instalar", codigo == 0 and "PrependPath=1" in texto and "não" in texto, texto)
    codigo, texto = rodar(49, None)
    conferir("aviso: só o atalho da Store manda instalar", codigo == 0 and "PrependPath=1" in texto, texto)
    codigo, texto = rodar(49, 0)
    conferir("aviso: com py -3 não manda instalar", codigo == 0 and "py -3" in texto and "winget" not in texto
             and "Aliases de execução" in texto, texto)
    conferir("aviso: com python fica quieto", rodar(0, 0) == (0, ""), repr(rodar(0, 0)))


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
