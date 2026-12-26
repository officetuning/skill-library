# Manual do usuário para quem não é de BI

Documento para quem **usa** o relatório. A documentação técnica (modelo, medidas)
é outra peça. Escreva em linguagem de negócio: "orçamento", "passar o mouse",
"botão direito"; sem DAX, sem nome de tabela. Os dados do manual costumam ser
reais: gere um arquivo local, marque "uso interno" e não publique fora.

## Roteiro
1. **Para que serve:** tabela "pergunta → onde olhar" e um passo a passo de cinco minutos.
2. **Palavras do relatório:** cada termo e sinal visual (▲ ⚊ ▼ e o que a cor diz, ✔️ ⚠️ ❗ da data de atualização, vazio).
3. **De onde vêm os dados:** fontes, o que é lido de cada uma, o tratamento em passos
   numerados, o que o preenchimento atual provoca (campos em branco, nomes diferentes
   entre fontes) e como atualizar. **Pergunte se o público pode ver as pendências da fonte.**
4. **Como usar o relatório:** menu, cada filtro (e quais não valem para algum número), como o período é
   escolhido e um assunto para cada recurso que o relatório tem (ver "O capítulo Como usar o relatório").
5. **Páginas:** para cada uma, a pergunta que responde, a imagem e uma tabela
   "quadro (com o título que aparece na tela) → como ler".
6. **Dica:** onde funciona e o que mostra.
7. **Detalhe:** como abrir, o que contém, como voltar e por que o total pode diferir da linha clicada.
8. **Dúvidas comuns** e ficha do relatório (equipe, versão, data).

## O capítulo "Como usar o relatório" [regra do autor, dez/2026]
O leitor não é obrigado a conhecer o Power BI: o manual ensina a clicar. O passeio guiado diz **o que o botão faz**, na hora;
o manual responde **"quero fazer tal coisa, como faço?"**, com calma, figura e exemplo.

O gerador lê as páginas à vista (a mesma leitura do `passeio.py propor`) e cria uma seção `## Como usar: ...` por assunto:

| Assunto | Entra quando |
|---|---|
| Filtrar clicando em um gráfico | há visuais que respondem uns aos outros |
| Abrir os níveis de um quadro | matriz ou gráfico com mais de um campo no mesmo eixo |
| Botões de cada quadro | algum quadro de dados tem o cabeçalho ligado |
| Abrir a árvore ramo a ramo | há árvore de decomposição |
| Usar o mapa | mapa do Azure com algum botão ligado |
| Ver mais sobre um item | há Dica ou Detalhe |
| Quadros que não mudam com o filtro | há interação editada |

O gesto quase sempre é **geral**: o texto diz onde vale ("Vale em todas as páginas") e apresenta a figura como exemplo.

Cada assunto tem a mesma forma: para que serve, **figura** (recorte da captura com pontos numerados), **Passo a passo** (o número do
passo é o do ponto da figura), tabela dos botões com o ícone, **Experimente** e **Se algo parecer errado**. No fim, a
**Consulta rápida** ("Quero… / Faço assim"), numa folha para imprimir.

- O esqueleto já traz o texto. Adapte-o aos nomes da tela e escreva o **Experimente**: uma pergunta do negócio que o leitor
  responde com aquele recurso, e a resposta **conferida nos dados** (`consulta_motor.ps1`), com o período dito.
- `[icone:nome]` no texto vira a figura do botão, a mesma do passeio. Os nomes estão em `tutorial-do-relatorio/references/passeio-guiado.md`.
- O conferidor reprova assunto sem exemplo, botão do relatório sem explicação e botão explicado que o relatório não mostra.
- **Mesmo período em tudo:** capture Dica e Detalhe com um item escolhido **e** com o período dos exemplos
  (`capturar_relatorio.ps1 -Filtro` aceita os dois), senão a figura mostra um valor e o texto cita outro.
- Os pontinhos da grade de edição do Desktop saem das figuras sozinhos.
- Precisa do Pillow. Nada de tela escurecida: o manual é claro e serve para imprimir.

## De onde tirar o conteúdo
Leia o projeto, não escreva de memória: passos do Power Query, medidas,
`page.json › visualInteractions` (o que ignora filtro), `visualTooltip` (onde há Dica),
`pageBinding` (por onde se abre o Detalhe).

Para o leitor leigo: uma tela com **pontos numerados** e a tabela explicando cada um; em cada
página, um quadro **"que decisão isso apoia"**; e um aviso quando dois percentuais parecidos têm
**bases diferentes** (margem sobre o faturado bruto × sobre o líquido).

## Imagens
**Gere as imagens você mesmo**, sem pedir ao autor: `scripts/capturar_relatorio.ps1` (ver "Ver a tela
você mesmo" na `SKILL.md`) salva um PNG por página, Dica e Detalhe inclusive; use `-Filtro` para que
apareçam com um item. Recorte os destaques (cabeçalho, filtros, cartão, infográfico), que na página
inteira ficam pequenos. Para mostrar a Dica **sobre o visual** ou o menu do botão direito, só com
mouse: se escrever um script para isso, capture só a janela do processo que ele abriu, confirme antes
de clicar que o ponto é dessa janela, confira o cursor antes de capturar e devolva a janela ao normal.
Sem o Desktop nesta máquina, peça o PDF exportado e converta com `scripts/renderizar_pdf.ps1`
(Detalhe e Dica não saem no PDF).

## Gerar, nesta ordem
1. Capture as telas (`scripts/capturar_relatorio.ps1`). Dica e Detalhe levam `-Filtro` com um item;
   sem ele o título sai "-".
2. `python scripts/gerar_manual.py usuario "<Projeto>.pbip" --texto manual-usuario.md --capturas <pasta>
   --saida manual.docx --esqueleto` cria o texto com uma seção por página e os quadros de cada uma.
3. Preencha o texto lendo o projeto e olhando as telas. Gerar de novo não altera o arquivo. O texto
   aceita parágrafo, `- ` item, `1. ` passo, `### ` subtítulo, tabela com `|` e `**negrito**`.
4. Rode sem `--esqueleto` (`--cor RRGGBB` do tema). Seção vazia, página sem imagem ou termo técnico
   reprovam e nada é gravado.
5. Com o Word instalado, atualize o sumário, exporte o PDF por automação
   (`TablesOfContents(1).Update()`, `ExportAsFixedFormat`) e **olhe todas as páginas**.
6. Liste ao autor o que ele precisa confirmar no ambiente dele (nomes de menu, permissões de
   exportação, Ctrl + clique no Desktop) e o que no texto você deduziu em vez de ler no projeto.
