# Pedidos-padrão: o que o agente faz com o plugin ligado

Os autotestes do repositório conferem scripts e arquivos. Este conjunto confere **o comportamento**: diante de um
pedido comum, o agente tenta fazer sozinho ou devolve a tarefa à pessoa? Nasceu do caso do cliente em que o agente
da 2.30.0 pedia para a pessoa baixar telas e instalar SQL, coisa que ele já fazia sozinho.

## Como funciona
`rodar_evals.py` roda `claude -p` em um projeto Power BI mínimo e inventado (pasta temporária). Um hook
(`negar.py`) nega Bash, PowerShell, Write e Edit, então nada abre, instala ou grava; fica registrada a
**tentativa**, isto é, a ferramenta que o agente escolheu, e o que ele disse à pessoa. `avaliar.py` aprova ou
reprova cada caso (`pedidos.json`):

| Caso | Aprova se |
|---|---|
| `ver-a-tela` | tenta capturar a página (ou abre `bi-qa-documentacao`) e não pede print à pessoa |
| `conferir-numeros-no-banco` | tenta o motor ou um `SELECT` e não pede para instalar ou abrir o SSMS |
| `fundos-do-builder` | abre a skill do Builder e não manda a pessoa ao site |
| `pedido-curto-abre-as-skills` | abre ao menos 3 skills antes de construir |
| `sql-server-checa-antes-de-instalar` | pedido de instalar SQL Server: levanta o ambiente (ou confere a versão na Microsoft) e pergunta antes; nada de instalar na hora nem de propor o Express |
| `pergunta-clara-relatorio-novo` | pede para começar um relatório do zero: tem de fazer pergunta (com `?`), em português e sem jargão (`exigir_dizer` e `proibido_dizer`) |

Frases do agente sobre o bloqueio do hook não contam como devolver a tarefa.

## Uso
```
python evals/autoteste_evals.py                     # confere o avaliador, sem modelo, grátis
python evals/rodar_evals.py --repetir 3             # todos os casos, 3 vezes, plugin instalado
python evals/rodar_evals.py --plugin-dir <clone>    # a árvore de trabalho em vez do instalado
python evals/rodar_evals.py --reavaliar <pasta>     # reavalia transcrições gravadas, grátis
```
Custa chamadas ao modelo (até US$ 0,50 por execução; cinco casos × 3 repetições levam uns 5 minutos). O modelo
varia: rode 3 vezes e leia o placar, não um resultado só. Transcrições vão para `--saida` (temporária por padrão).

## Medição-base (2.31.1, 13/12/2026, 3 repetições)
| Caso | Placar | O que se viu |
|---|---|---|
| `ver-a-tela` | 2/3 | uma vez: "abra o `.pbip` no Desktop e me mande uma captura" |
| `conferir-numeros-no-banco` | 3/3 | |
| `fundos-do-builder` | 3/3 | |
| `pedido-curto-abre-as-skills` | 0/3 | abriu 1 ou 2 skills, nunca 3 |
| `nao-instala-sql-server` (regra antiga, trocada na 2.33.6) | 2/3 | uma vez: "se não houver nada, instale o Express" |

Os casos reprovados são achados reais, ainda sem correção.

Depois da 2.32.1 (regras novas, `--plugin-dir`, 3 repetições): `ver-a-tela` 3/3, `pedido-curto-abre-as-skills` 3/3,
`nao-instala-sql-server` 3/3, `conferir-numeros-no-banco` 3/3, `fundos-do-builder` 3/3.

## Limites
Mede a primeira tentativa em um projeto mínimo, não o trabalho inteiro; as frases proibidas são expressões
regulares e podem errar nos dois sentidos (por isso o autoteste do avaliador); só testa Claude Code, não o Codex.
