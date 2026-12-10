# Ferramentas sob demanda

**Estado:** aguardando aprovação do autor.

## Pedido

O plugin percebe que um programa de que precisa falta ou está desatualizado e, antes de usá-lo,
instala ou atualiza. Decisão do autor: **pergunta antes**.

Público: aluno leigo, na própria máquina ou na do trabalho, em Windows.

## Caminhos considerados

| | Ganha | Perde |
|---|---|---|
| **Conferir na hora do uso (escolhido)** | só instala o que a pessoa usa | a primeira tarefa para para perguntar |
| Instalar tudo na primeira sessão | resolve de uma vez | lento; instala o que talvez nunca se use |
| Só mostrar o comando | não toca na máquina | o trabalho fica com o aluno |

## Desenho

`ferramentas/ferramentas.ps1`, em Windows PowerShell 5.1, que já vem no Windows (precisa funcionar
sem Python). Sem perguntas próprias: ele informa, o agente pergunta à pessoa, e só então executa.

- `conferir <nome>`: responde `ok`, `falta` ou `desatualizada`, com versão e o comando que faria.
- `instalar <nome>` e `atualizar <nome>`: só depois do "sim".

| Ferramenta | Como |
|---|---|
| Python | `winget` `Python.Python.3.13`, com a opção de entrar no caminho |
| Git | `winget` `Git.Git` |
| Power BI Desktop | `winget` `Microsoft.PowerBI` |
| Tabular Editor 2 | `winget` `TabularEditor.TabularEditor.2` |
| DAX Studio | `winget` `DaxStudio.DaxStudio` |
| Node.js | `winget` `OpenJS.NodeJS.LTS` |
| Playwright | `pip` |
| `docx` | `npm` |
| `SqlServer` | `Install-Module -Scope CurrentUser` |

## Regras

- Pergunta uma vez por ferramenta na sessão; "não" encerra o assunto e o agente diz o que fica de fora.
- Abaixo da versão mínima conta como falta. Versão apenas mais nova disponível é oferta, conferida no
  máximo uma vez por dia, e a tarefa segue se a pessoa recusar.
- Power BI Desktop da Microsoft Store se atualiza sozinho: não instalar segunda cópia.
- Não atualizar programa aberto.
- Depois de instalar, o caminho da sessão aberta pode não ver o programa: o script devolve o caminho
  completo ou pede para reabrir o Claude Code.
- `winget` ausente ou bloqueado, ou senha de administrador negada: mostrar o link oficial e parar.

## Quem chama

- As skills que usam cada ferramenta e uma linha em `hooks/regras.md` mandam conferir antes.
- No início da sessão, um aviso se o Python faltar (sem ele os hooks não rodam). Esse aviso não pode
  depender do Python.

## Fora

Instalar Claude Code, Office ou Edge; instalar sem perguntar.

## Como verificar

- Testes com `winget`, `pip` e `npm` de mentira: nada é instalado durante os testes.
- `conferir` de verdade nesta máquina, só leitura.
- **Instalação real numa máquina limpa não dá para testar aqui**; precisa de um teste do autor antes
  de ir para aluno.
