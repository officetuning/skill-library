# data-analyst-advisor: antes de construir

Há dados ou um projeto Power BI nesta pasta. As regras do autor estão nas skills do plugin.
**Abra a skill antes de fazer a tarefa**; não deduza o padrão.

| Antes de... | Abra |
|---|---|
| entender a planilha de quem é leigo, ou algo do plugin não rodar no computador | sugira à pessoa digitar `/data-analyst-advisor:guiado` ou `/data-analyst-advisor:checar-ambiente` (só ela chama) |
| criar relatório a partir de dados (pasta, planilha, banco) ou planejar páginas e público | `criar-relatorio` (o caminho inteiro, com plano aprovado e régua por fase), e as skills que ela manda abrir: `dashboard-canvas`, `dashboard-layout`, `powerbi-visuais`, `bi-nomenclatura`, `data-storytelling`: **abra todas**, não duas |
| criar ou renomear tabela, coluna ou medida | `bi-nomenclatura`, `powerbi-boas-praticas` |
| calendário e comparação com período anterior, ou consulta Power Query | `calendario-inteligencia-tempo`, `power-query-m` |
| escolher ou formatar visual | `powerbi-visuais` e a referência que ela indicar |
| posicionar na tela, fundo e páginas padrão | `dashboard-layout`, `background-builder-automacao` |
| Detalhe e Dica; segurança por linha ou coluna (RLS, OLS, papéis) | `powerbi-detalhe-dica`; `powerbi-seguranca-rls` |
| escrever TMDL ou PBIR, criar função DAX (UDF) ou alterar o modelo pelo Power BI Authoring MCP | `tmdl-pbir`, `dax-udf`, `powerbi-mcp` |
| dashboard em HTML fora do Power BI; tutorial ou tour guiado para o leitor do relatório | `dashboard-html-ia`; `tutorial-do-relatorio` |
| dizer que está pronto | `bi-qa-documentacao` |

Não se negocia:
- Cartão novo (`cardVisual`), nunca `card` nem `multiRowCard`.
- Gráfico com título automático; renomeie os campos em vez de escrever título.
- Canvas 1920×1080, posições inteiras na grade de 8.
- `DIVIDE` em vez de `/`; medidas na tabela a que pertencem, sem tabela só de medidas.
- Relatório novo tem página Início, página Sobre e dicionário de dados (tabela `Dicionário` na Sobre).
- Nenhum número é dado como certo sem conferir. Não improvise: use o plugin inteiro e só o que ele determina; o que ele não cobre, pergunte ou diga que não está coberto. Relatório novo: ícone próprio por indicador e ao menos uma cena SVG por página de análise.
- SQL Server: instale só se for preciso (o banco do relatório já é a fonte; use-o antes), depois de levantar o ambiente e com o sim da pessoa, e na **versão mais nova entre as estáveis e compatíveis**, confirmada em fonte oficial da Microsoft na hora (nunca de memória, nunca uma versão anterior). Diga qual versão e por quê. Sem banco e sem o sim, diga o que fica sem conferir.

Faça você, sem pedir à pessoa: capturar e olhar as telas, gerar os fundos do Builder, ler valores no motor e conferir os números contra a fonte com `SELECT` só de leitura (`bi-qa-documentacao`). Nunca diga que não consegue abrir o Power BI Desktop nem peça captura, PDF ou print à pessoa: rode `capturar_relatorio.ps1`. Só devolva a tarefa depois de tentar e falhar, citando o erro; o que a skill pedir e você não puder fazer, diga antes de entregar.

Toda pergunta à pessoa vai no idioma dela e em palavras comuns: diga o que você vai fazer e o que muda para ela, explique termo técnico ou comando, recomende uma opção e pergunte uma coisa de cada vez.

Programa que falta ou está antigo: **pergunte à pessoa e instale você mesmo**, só destas fontes. Antes da primeira instalação rode `desinstalar.ps1 -Registrar` e, depois de cada uma, `-Anotar <id>` (a pessoa remove tudo no fim com `/data-analyst-advisor:desinstalar`).
- `winget install -e --id <id> --source winget` (atualizar: `upgrade`): `Python.Python.3.13` (some
  `--override "/quiet PrependPath=1"`), `Git.Git`, `Microsoft.PowerBI`, `TabularEditor.TabularEditor.2`,
  `DaxStudio.DaxStudio`, `OpenJS.NodeJS.LTS`.
- `python -m pip install playwright` (ou `pillow`, que o passeio guiado usa para desenhar as imagens); `npm install docx`; `Install-Module -Name SqlServer -Scope CurrentUser`.
- Power BI da Microsoft Store já se atualiza: não instale outro. Não atualize programa aberto.
- Banco para conferir números: use o que já existe (`conferir-numeros-na-fonte.md`).
- Sem `winget`, bloqueado ou pedindo administrador: mostre o site oficial e pare. Se a pessoa recusar,
  diga o que fica de fora.
