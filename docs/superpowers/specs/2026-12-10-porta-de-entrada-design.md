# Porta de entrada: as regras valem sem o usuário pedir

## Problema

O autor percebeu que, num projeto novo, a primeira versão sai cheia de improvisos, a não ser que o
primeiro pedido mande ler a biblioteca inteira. O aluno não sabe que precisa escrever isso.

## Medição "antes" (10/12/2026, plugin 2.22.0)

Sessão nova (`claude -p`, Sonnet 5.5), só com este plugin, uma planilha inventada de vendas e o pedido
"Monte um relatório no Power BI para eu acompanhar as vendas".

- Abriu **1 das 17 skills** (`tmdl-pbir`, o formato dos arquivos) e 2 referências dela.
- Construiu duas páginas: cinco cartões `card` soltos, títulos gravados nos gráficos, tema base
  CY24SU10, sem Início, Sobre, Detalhe, Dica nem dicionário.
- `auditar_visuais.py`, rodado depois por fora, apontou **13 tipos de pendência**.

Limites da medição: uma execução só; sem terminal liberado (7 comandos negados); sem poder
perguntar. As regras ignoradas estão escritas no plugin.

## Objetivo

Com o mesmo pedido curto, o agente lê as skills certas antes de construir e entrega sem pendência
fixa na auditoria.

Não é objetivo: reescrever as skills, obrigar a ler a biblioteca inteira (gasta contexto) nem trocar
o julgamento do autor (`[decidir]` continua sendo pergunta).

## Caminhos considerados

| Caminho | A favor | Contra |
|---|---|---|
| A. Skill "projeto novo" | Simples | Depende de ser acionada, que é o que falha hoje |
| B. `CLAUDE.md` gravado em cada projeto | Visível e editável | Só existe depois da primeira sessão |
| C. Hooks do plugin | Carregam sem pedido; podem barrar e conferir | Só no Claude Code; dependem do Python |

Escolhido: **C**, em três camadas (aprovado pelo autor em 10/12).

## Desenho

`hooks/hooks.json` no plugin e um script `hooks/porta.py`, só biblioteca padrão.

1. **Início da sessão** (`SessionStart`): em pasta com `.pbip`, `.pbix`, `.xlsx`, `.xlsm` ou `.csv`,
   entrega `hooks/regras.md`, com no máximo 40 linhas: o que não se negocia e **qual skill ler antes
   de cada tarefa** (modelo, medidas, visuais, layout, publicação). Fora dessas pastas, nada.
2. **Antes de gravar** (`PreToolUse` em `Write` e `Edit` de `visual.json`): se o plugin não anotou, por um
   `PostToolUse` em `Read` e `Skill`, leitura de `powerbi-visuais` nem de `dashboard-layout`, recusa com a lista do
   que ler. Recusa **uma vez por sessão**, para nunca prender o agente.
3. **Antes de encerrar** (`Stop`): se algum `visual.json` mudou, roda `auditar_visuais.py` e devolve
   as pendências fixas ao agente, uma vez. A conferência já existe; hoje ela só não é chamada. Em
   relatório criado na sessão (nenhum visual anterior a ela), cobra também Início, Sobre e o dicionário.

## O que não cobre

- Relatório gerado por script (o agente grava o `visual.json` pelo Python): a camada 2 não vê; a 3 vê.
- Claude Desktop e claude.ai: não conferi se executam hooks.
- A auditoria pressupõe o Background Builder; sem ele, pode acusar o que não se aplica.
- Máquina sem Python: os hooks falham. Precisa avisar em vez de falhar calado.

## A conferir na implementação

- Formato do `hooks.json` e como chamar o Python no Windows com e sem Git Bash.
- O que o `PreToolUse` e o `Stop` recebem e como devolvem o texto ao agente.

## Como saber se funcionou

Repetir a medição com o mesmo pedido e a mesma planilha, três vezes, com terminal liberado, e
comparar: skills abertas, tipos de pendência na auditoria e páginas entregues. Testar também numa
pasta sem Power BI: os hooks não podem aparecer.

## Resultado (10/12/2026)

Mesmo pedido, mesma planilha, plugin com os hooks, `python` liberado.

| | Antes (1 sessão) | Depois: 1 | Depois: 2 | Depois: 3 |
|---|---|---|---|---|
| Skills abertas | 1 | 7 | 6 | 6 |
| Pendências fixas na auditoria | 11 | 0 | 1 | 0 |
| Cartões | `card` | `cardVisual` | `cardVisual` | `cardVisual` |
| Conferência antes de encerrar | — | disparou | disparou | disparou |

- As regras foram entregues nas três; nenhum hook deu erro; pasta sem dados não recebeu texto.
- A trava do primeiro visual não chegou a recusar: o agente abriu as regras antes. Fica coberta só
  pelo autoteste.
- A sessão 1 rodou antes das correções da revisão (que não mudam o caso de um hook por vez).
- Continuam faltando: Início e Sobre, fundo do Builder e dicionário. Todas entregaram duas páginas.
- Nenhum relatório foi aberto no Power BI Desktop.

### Quarta sessão: com Início, Sobre e dicionário nas regras e na conferência

- Entregou quatro páginas, com Início, Sobre e dicionário. Foram criadas já na primeira passada, pela
  linha nova de `regras.md`; a cobrança da conferência não precisou disparar e só o autoteste a cobre.
- Pendência fixa restante: 1 (cartão largo sem ícones, que vem do Background Builder, não gerado).
- Uma sessão só; não aberta no Power BI Desktop.
