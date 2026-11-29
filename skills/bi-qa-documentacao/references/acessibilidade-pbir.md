# Acessibilidade em PBIR

Complementa a regra 7.11 `ENSURE_ALTTEXT` de `powerbi-boas-praticas`
(`powerbi-boas-praticas/references/regras-bpa.md`) com o caminho no PBIR e a ordem de tabulação.

## Texto alternativo
- **Em português, um por visual**, descrevendo o que o visual mostra, não só o
  tipo. Exemplos: "Segmentação por região, em lista suspensa: filtra todos os
  visuais da página."; "Gráfico de colunas: Entradas e saídas por mês."
- Ferramentas automáticas podem gerar em **outro idioma** (a de varredura
  testada gerou em italiano): conferir o idioma antes de aplicar; se não for o
  do relatório, escreva você.
- Caminho: `visual.visualContainerObjects.general[0].properties.altText`
  (literal). Vale também para cascata, área, mapa e árvore hierárquica
  (árvore de decomposição, `decompositionTreeVisual`). [verificado em
  projetos; anote a versão do Desktop ao registrar novos tipos de visual]
- Nunca sobrescrever um texto que o autor já escreveu.
- Cartão de cabeçalho de detalhe: "exibe o item em análise", sem citar valores
  que mudam.
- Visual decorativo (imagem): `altText` vazio e `tabOrder = -9999000`. O Desktop
  mantém o texto vazio depois de editar e salvar. [verificado no Desktop 2.160]
  Na mesma gravação ele trocou o `-9999000` por `-1`, e a imagem aparece sem
  número no painel de ordem de tabulação: ao conferir um relatório salvo pelo
  Desktop, aceite qualquer valor negativo. [verificado no Desktop 2.160; a
  navegação pelo teclado não foi testada]

## Texto em português e o `pbip_a11y.py`
**[relato do autor]**
- O `pbip_a11y.py` da skill `pbip-accessibility` só gera o texto alternativo em
  **italiano**. Para português, **não use o texto que ele gera**: escreva com regra
  própria, por tipo de visual (ver `tmdl-pbir/references/edicao-por-script-e-desktop.md`,
  "Texto alternativo por tipo de visual"). A ordem de tabulação dele pode ser
  aproveitada, depois de conferida.
- **Ordem de leitura:** cabeçalho → filtros → KPIs → corpo, em **múltiplos de
  1000** e **sem tocar em `z`**. O maior valor vem primeiro (ver abaixo).
- **Visual personalizado e mapa ficam para texto alternativo manual:** o script
  não sabe quais campos o visual mostra. Liste-os para o autor revisar.

## Ordem de tabulação
- Por página, de cima para baixo e da esquerda para a direita: menu →
  atualização → botão → indicadores → segmentações → gráficos.
- Múltiplos de 1000. **O maior valor recebe o número 1** em Exibição › Seleção ›
  Ordem de tabulação, qualquer que seja a posição na página. [verificado no
  Desktop 2.160]
- O Desktop pode renumerar ao salvar (um `500` virou `0`, com a ordem mantida):
  confira a ordem relativa, não o número exato.
- **Nunca alterar `z`** (empilhamento visual).
- Se o Desktop ignorar a ordem gravada, confira o `$schema` do `visual.json`:
  já houve versão (2.147.x) que descartou `tabOrder` com schema incompatível.
  Ver `tmdl-pbir/references/edicao-por-script-e-desktop.md`.

## Títulos e legibilidade
- Título e subtítulo seguem a regra de `powerbi-visuais` (cartões, tabelas,
  matrizes e árvores personalizados; gráficos padrão).
- Texto truncado ("…") em cartão é problema de acessibilidade: reduza a fonte
  a partir do padrão do tema até caber.
