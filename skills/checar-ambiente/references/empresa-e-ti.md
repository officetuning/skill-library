# Usar numa empresa: o que pedir à TI

Para quem quer usar o plugin no computador do trabalho. **Quem decide é a empresa.** Se algo estiver bloqueado, não contorne:
peça.

## O que dizer, em resumo

| Pergunta da TI | Resposta |
|---|---|
| O que é? | Um conjunto de instruções e scripts abertos (licença MIT) que orienta um assistente de IA a montar e conferir relatórios do Power BI. O código pode ser lido antes no GitHub |
| O que roda no computador? | Scripts Python e PowerShell, com o usuário da pessoa. No Claude Code, também verificações curtas ao abrir a sessão e durante o trabalho |
| O que instala? | Nada sozinho. Com o sim da pessoa, e conforme o recurso: Python, Git, Power BI Desktop, Tabular Editor 2, DAX Studio, Node, módulo `SqlServer` do PowerShell, Playwright e Pillow |
| De onde? | `winget`, PyPI, npm e PowerShell Gallery. Alguns instaladores podem pedir administrador |
| Para onde vão os dados? | O que o assistente **lê** (planilhas, modelo, imagens das telas, resultados de consultas) vai ao provedor dele, nos termos do contrato da conta usada. O plugin não tem servidor que receba dados |
| Que outros sites acessa? | `backgroundbuilder.officetuning.ai`, para gerar os fundos (abre no navegador uma ficha com títulos e nomes de páginas e filtros, sem os dados do modelo; o site registra contagens de uso); `commons.wikimedia.org` e `upload.wikimedia.org`, só se pedirem bandeira de município; `github.com`, para instalar e atualizar |
| Mexe em banco de dados? | Conferência só com `SELECT`. Peça um usuário só de leitura |
| Como remover? | `/data-analyst-advisor:desinstalar` |

Os endereços do próprio assistente (Claude, Codex, Copilot) mudam: use a lista de rede da documentação dele.

## Texto para enviar

Adapte o que está entre colchetes. O envio é da pessoa.

> Olá. Quero usar um assistente de IA para montar e conferir relatórios do Power BI: [nome do assistente e tipo de conta].
> Ele trabalha com o plugin data-analyst-advisor, de código aberto: https://github.com/officetuning/skill-library
>
> Preciso saber:
> 1. O uso desse assistente é permitido? Em qual conta, a da empresa ou outra?
> 2. Que tipo de dado posso usar: só fictício, dados internos, dados pessoais?
> 3. Posso instalar [lista do que falta, segundo a checagem de ambiente]? Se não, vocês instalam?
> 4. Os scripts do PowerShell são permitidos neste computador?
> 5. Para ler [banco ou pasta], é possível um acesso só de leitura?
>
> O que o assistente lê é enviado ao provedor dele. Antes da resposta, vou usar só dados fictícios.

## Se a resposta for não

- **IA proibida:** o relatório continua sendo um arquivo comum do Power BI, que qualquer pessoa abre e edita. A folha "Como mexer
  sem a IA" (`bi-qa-documentacao/references/depois-de-publicar.md`) ajuda nas mudanças simples. As skills também são texto: dá
  para ler como apostila.
- **IA permitida, dados não:** monte com uma planilha fictícia de mesmas colunas. Depois, a pessoa troca a fonte no Desktop, sem
  o assistente aberto. Os números reais ficam para ela conferir.
- **Instalação proibida:** use o que já existe e diga o que fica sem conferir. Nada de versão portátil ou de liberar script por
  conta própria.
- **Só um assistente é permitido** (o Copilot, por exemplo): as skills funcionam como texto em outros assistentes; veja
  `docs/como-usar-skills.md`. As verificações automáticas são do Claude Code e podem não existir neles.
