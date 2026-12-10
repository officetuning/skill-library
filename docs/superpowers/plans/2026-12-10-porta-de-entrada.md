# Porta de entrada: plano de implementação

> **Para quem executar:** use superpowers:executing-plans (nesta sessão) ou
> superpowers:subagent-driven-development, tarefa por tarefa.

**Goal:** num projeto novo, o agente lê as regras certas antes de construir e confere o resultado, sem o usuário pedir.

**Architecture:** um script `hooks/porta.py`, chamado por `hooks/hooks.json` em quatro eventos. O estado de cada sessão fica num JSON em `CLAUDE_PLUGIN_DATA`. A conferência reaproveita `auditar_visuais.py`.

**Tech Stack:** Python 3.9+, só biblioteca padrão; hooks do Claude Code (conferidos em code.claude.com/docs/en/hooks em 10/12/2026).

**Spec:** `docs/superpowers/specs/2026-12-10-porta-de-entrada-design.md`

## Global Constraints

- Um hook com defeito nunca prende a sessão: qualquer erro interno sai com código 0 e sem saída.
- Recusa e devolução acontecem **no máximo uma vez por sessão** cada.
- Fora de pasta de dados ou de Power BI, nenhum hook escreve nada.
- `hooks/regras.md` com no máximo 40 linhas.
- Windows (o Power BI Desktop é só Windows). Comando em forma de shell, `python "${CLAUDE_PLUGIN_ROOT}/hooks/porta.py" <evento>`, que vale em Git Bash e PowerShell.
- Versão 2.23.0 em `plugin.json`, `marketplace.json`, CHANGELOG e Novidades do README.
- Commits locais; push, PR e merge só com ok do autor.

## Review Focus

- Pasta enorme ou a pasta pessoal do usuário como `cwd`: o início da sessão responde em menos de 2 s (busca até 2 níveis e para no primeiro achado).
- Entrada vazia, que não é JSON, ou sem `session_id`: sai 0, sem saída.
- Caminho com `\`, acento e espaço no `file_path` e no `cwd`: reconhecido.
- Relatório antigo aberto só para consulta: a conferência não roda se nenhum `visual.json` mudou na sessão.
- Auditoria que não consegue ler o relatório (código 2): o agente encerra normalmente.

---

### Task 1: início da sessão

**Files:** Create `hooks/porta.py`, `hooks/regras.md`, `hooks/autoteste_porta.py`.

**Interfaces — Produces:**
- `python porta.py inicio|leitura|gravar|encerrar`, JSON do hook na entrada padrão.
- `estado(session_id) -> pathlib.Path`: `<CLAUDE_PLUGIN_DATA ou temp>/sessoes/<session_id>.json`, com `inicio` (float), `leu` (bool), `recusou` (bool), `conferiu` (bool).
- No teste: `chamar(evento, dados, dir_estado) -> (codigo, saida_json_ou_None)`.

- [ ] **Step 1: testes que falham**

```python
codigo, r = chamar("inicio", {"session_id": "s1", "cwd": str(pasta_com_pbip), "source": "startup"}, E)
assert codigo == 0 and "powerbi-visuais" in r["hookSpecificOutput"]["additionalContext"]
assert chamar("inicio", {"session_id": "s2", "cwd": str(pasta_com_csv_2_niveis)}, E)[1] is not None
assert chamar("inicio", {"session_id": "s3", "cwd": str(pasta_so_com_py)}, E) == (0, None)
assert chamar("inicio", None, E) == (0, None)            # entrada vazia
assert len(REGRAS.read_text(encoding="utf-8").splitlines()) <= 40
```

- [ ] **Step 2:** `python hooks/autoteste_porta.py` → falha (script ausente).
- [ ] **Step 3: implementar.** Extensões `.pbip .pbix .pbit .xlsx .xlsm .csv` e pastas `*.Report`; pular `.git`, `node_modules`, `AppData`. `source` diferente de `startup` não zera o `inicio` já gravado. Saída: `{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": <regras.md>}}`.

`hooks/regras.md`, texto exato:

```markdown
# data-analyst-advisor: antes de construir

Há dados ou um projeto Power BI nesta pasta. As regras do autor estão nas skills do plugin.
**Abra a skill antes de fazer a tarefa**; não deduza o padrão.

| Antes de... | Abra |
|---|---|
| entender a planilha de quem é leigo | `guiado` |
| planejar páginas e público | `dashboard-canvas`, `data-storytelling` |
| criar ou renomear tabela, coluna ou medida | `bi-nomenclatura`, `powerbi-boas-praticas` |
| calendário e comparação com período anterior | `calendario-inteligencia-tempo` |
| consulta Power Query | `power-query-m` |
| escolher ou formatar visual | `powerbi-visuais` e a referência que ela indicar |
| posicionar na tela, fundo e páginas padrão | `dashboard-layout`, `background-builder-automacao` |
| Detalhe e Dica | `powerbi-detalhe-dica` |
| escrever TMDL ou PBIR | `tmdl-pbir` |
| dizer que está pronto | `bi-qa-documentacao` |

Não se negocia:

- Cartão novo (`cardVisual`), nunca `card` nem `multiRowCard`.
- Gráfico com título automático; renomeie os campos em vez de escrever título.
- Canvas 1920×1080, posições inteiras na grade de 8.
- `DIVIDE` em vez de `/`; medidas na tabela a que pertencem, sem tabela só de medidas.
- Nenhum número é dado como certo sem conferir.

O que a skill pedir e você não puder fazer, diga ao usuário antes de entregar.
```

- [ ] **Step 4:** `python hooks/autoteste_porta.py` → aprovado.
- [ ] **Step 5:** `git add hooks && git commit -m "porta de entrada: regras no início da sessão"`

### Task 2: trava antes do primeiro visual

**Files:** Modify `hooks/porta.py`, `hooks/autoteste_porta.py`.

**Interfaces — Consumes:** `estado`, `chamar`.

- [ ] **Step 1: testes que falham**

```python
visual = {"session_id": "t1", "cwd": c, "tool_name": "Write",
          "tool_input": {"file_path": r"C:\x y\R.Report\definition\pages\p\visuals\v\visual.json"}}
r = chamar("gravar", visual, E)[1]["hookSpecificOutput"]
assert r["permissionDecision"] == "deny" and "powerbi-visuais" in r["permissionDecisionReason"]
assert chamar("gravar", visual, E) == (0, None)                      # só uma vez
chamar("leitura", {"session_id": "t2", "tool_name": "Skill",
                   "tool_input": {"skill": "data-analyst-advisor:powerbi-visuais"}}, E)
assert chamar("gravar", {**visual, "session_id": "t2"}, E) == (0, None)
chamar("leitura", {"session_id": "t3", "tool_name": "Read",
                   "tool_input": {"file_path": r"C:\p\skills\dashboard-layout\SKILL.md"}}, E)
assert chamar("gravar", {**visual, "session_id": "t3"}, E) == (0, None)
outro = {**visual, "session_id": "t4", "tool_input": {"file_path": r"C:\x\page.json"}}
assert chamar("gravar", outro, E) == (0, None)
```

- [ ] **Step 2:** rodar → falha no primeiro `assert` novo.
- [ ] **Step 3: implementar** `leitura` (marca `leu` quando a skill ou o caminho é `powerbi-visuais` ou `dashboard-layout`) e `gravar` (alvo: nome `visual.json`). Motivo da recusa: "Antes do primeiro visual, abra as skills `powerbi-visuais` (e a referência de cartões e títulos) e `dashboard-layout`. Depois grave de novo."
- [ ] **Step 4:** rodar → aprovado.
- [ ] **Step 5:** `git commit -am "porta de entrada: trava antes do primeiro visual"`

### Task 3: conferência antes de encerrar

**Files:** Modify `hooks/porta.py`, `hooks/autoteste_porta.py`.

**Interfaces — Consumes:** `estado` (`inicio`); `skills/bi-qa-documentacao/scripts/auditar_visuais.py "<…>.Report/definition"` (saída 0 sem pendência fixa, 1 com, 2 ilegível).

- [ ] **Step 1: testes que falham** (o relatório inventado tem um `card` fora da grade)

```python
chamar("inicio", {"session_id": "e1", "cwd": c, "source": "startup"}, E)
assert chamar("encerrar", {"session_id": "e1", "cwd": c, "stop_hook_active": False}, E) == (0, None)  # nada mudou
tocar(visual_json)                                   # mtime depois do inicio
r = chamar("encerrar", {"session_id": "e1", "cwd": c, "stop_hook_active": False}, E)[1]
assert r["decision"] == "block" and "grade de 8" in r["reason"] and "[decidir]" in r["reason"]
assert chamar("encerrar", {"session_id": "e1", "cwd": c, "stop_hook_active": False}, E) == (0, None)
assert chamar("encerrar", {"session_id": "e2", "cwd": c, "stop_hook_active": True}, E) == (0, None)
```

Mais um caso: pasta `X.Report/definition` sem `pages` → `(0, None)`.

- [ ] **Step 2:** rodar → falha.
- [ ] **Step 3: implementar.** `*.Report/definition` até 2 níveis sob `cwd`; só os que têm `visual.json` mais novo que `inicio`; `timeout` de 60 s no subprocesso; `PYTHONIOENCODING=utf-8`. `reason`: "A conferência do relatório apontou o abaixo. Corrija o que não estiver marcado [decidir]; o que estiver, pergunte ao usuário." mais a saída, cortada em 6.000 caracteres.
- [ ] **Step 4:** rodar → aprovado.
- [ ] **Step 5:** `git commit -am "porta de entrada: conferência antes de encerrar"`

### Task 4: registrar os hooks e a versão

**Files:** Create `hooks/hooks.json`; Modify `.github/workflows/versao.yml`, `README.md`, `CHANGELOG.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, spec (a camada 2 usa o registro das leituras, não a transcrição, que pode atrasar).

- [ ] **Step 1: teste que falha**

```python
h = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]
assert set(h) == {"SessionStart", "PostToolUse", "PreToolUse", "Stop"}
assert h["PostToolUse"][0]["matcher"] == "Read|Skill" and h["PreToolUse"][0]["matcher"] == "Write|Edit"
assert all('"${CLAUDE_PLUGIN_ROOT}/hooks/porta.py"' in g["hooks"][0]["command"] for gs in h.values() for g in gs)
```

- [ ] **Step 2:** rodar → falha.
- [ ] **Step 3:** criar o `hooks.json` (`SessionStart` com matcher `startup|resume|clear|compact`; `timeout` 15, e 90 no `Stop`); no `versao.yml`, passo novo `python3 hooks/autoteste_porta.py`; README e CHANGELOG dizem o que os hooks fazem, que exigem Python e como desligar (`/plugin`).
- [ ] **Step 4:** `python hooks/autoteste_porta.py` e `python .github/scripts/checar_cabecalhos.py .` → aprovados.
- [ ] **Step 5:** `git commit -am "2.23.0: porta de entrada"` (com `git add hooks` antes).

### Task 5: medir o "depois"

**Files:** Modify o spec (seção "Resultado").

- [ ] **Step 1:** três sessões `claude -p` com `--setting-sources project --plugin-dir <clone> --strict-mcp-config --permission-mode acceptEdits`, mesma planilha e mesmo pedido do "antes", com `python` liberado em `--allowedTools`.
- [ ] **Step 2:** para cada uma, anotar skills abertas, tipos de pendência em `auditar_visuais.py` e páginas entregues; conferir no `stream-json` que os hooks rodaram, sem `hook failed`.
- [ ] **Step 3:** uma sessão numa pasta sem dados: nenhum texto dos hooks.
- [ ] **Step 4:** escrever o resultado no spec, mesmo que não melhore, e commitar.
