---
name: tutorial-do-relatorio
description: Passeio guiado dentro de uma página de relatório Power BI (PBIP/PBIR) para quem abre o relatório pela primeira vez — botão "Como usar", telas escurecidas com o alvo destacado (filtros, menu, dica ao passar o mouse), cartão de texto e botões Voltar, Próximo, Pular e Concluir no estilo do Background Builder, ligados por favoritos. O script propõe os passos a partir da página e monta imagens, botões e favoritos. Use quando a pessoa pedir tutorial, walkthrough, tour guiado, onboarding ou "ensinar o leitor a usar o relatório". Não use para documentar o modelo (bi-qa-documentacao) nem para a página Sobre.
---

# Passeio guiado no relatório

## Pergunta central

> Quem abre este relatório pela primeira vez sabe onde clicar e o que cada área faz, sem perguntar a ninguém?

O passeio é um conjunto de favoritos: cada passo mostra, por cima da página, uma imagem com o fundo escurecido, o
alvo em destaque, um cartão com o texto e botões. Nada de código: imagens, botões de ação e favoritos. Ele **não
substitui** a documentação: ensina a usar, não explica as medidas.

## Como conversar

- Palavras comuns, no idioma da pessoa. Diga o que vai mudar na página e onde ficará o botão de entrada.
- **Uma parada:** mostre os passos propostos (título, texto, o que será destacado) e espere o ok. Aprovado, monte
  tudo sem novas perguntas.
- Aprovação de ação (gravar no projeto): termine a mensagem com a pergunta em parágrafo próprio, dizendo o alvo.
- Texto de passo é da pessoa: proponha, nunca imponha. Sem nome de empresa, medida ou valor real nos exemplos.

## Quando faz sentido (e quando roda sozinha)

- **Relatório novo:** a `criar-relatorio` coloca o passeio **no plano** (padrão quando há barra de filtros) e o monta na fase 4b, a menos
  que a pessoa recuse.
- **Relatório existente:** `auditar_visuais.py` pergunta ("relatório com filtros e sem passeio guiado"); leve a pergunta à pessoa e,
  se ela quiser, monte. Sem passeio e sem recusa registrada, o fechamento (FE5) não está completo.
- **Pedido direto:** tutorial, tour guiado, walkthrough, onboarding ou "ensinar o leitor a usar o relatório".
- Vale numa página de análise (a de entrada do relatório). **Início e Sobre ficam no padrão**, sem o botão do passeio.
- Um passeio por página, de **3 a 5 passos** (boas-vindas incluída). Mais que isso, ninguém lê. Dois passos **entram sempre** que a
  página tiver o caso, mesmo passando de 5 (corte os de menor valor): **interação editada** (algum visual ignora uma segmentação ou
  outro visual: o passo mostra esse visual e manda passar o mouse no ícone de ajuda do cabeçalho) e **drill** (matriz ou gráfico com
  mais de um campo no mesmo eixo, linha ou coluna: o passo explica + e −, as setas, a seta dupla e o garfo, e, quando há
  níveis na linha **e** na coluna, o seletor Linha/Coluna), seguido do passo dos **botões de ação** (funil, foco e "…"). `propor` já
  os sugere, com os ícones desenhados (`legenda`), porque os reais só aparecem com o mouse sobre o visual.
- **Filtro cruzado** e **botões do mapa do Azure** também entram por leitura da página: dois ou mais visuais de dados que respondem uns
  aos outros; mapa com algum botão ligado (estilo, zoom, inclinar, girar, seleção).
- **Outra página com um desses casos ganha passeio próprio**, sem boas-vindas e sem repetir filtros, menu e filtro cruzado, que a página de
  entrada já ensina: apague esses passos da ficha. Sem boas-vindas, um passo só já vale.
- Sem barra de filtros e sem Dica não há o que ensinar: uma frase na Sobre basta.

## Caminho

1. **Ler a página** (nada é gravado): `python scripts/passeio.py propor <projeto>.pbip --pagina "<página>" -o ficha.json`
   (acrescente `--idioma en-US` ou `es-ES` quando o relatório não for em português). O script lê o `visual.json`
   e sugere: boas-vindas; **filtros** (a barra lateral do Builder, ou o conjunto de segmentações); **menu**
   (`pageNavigator`); **Dica** (visuais com `visualTooltip` ligado). Canvas só 1920×1080.
2. **Revisar a ficha com a pessoa.** Cada passo tem `titulo`, `corpo` (até 4 linhas de uns 55 caracteres), `alvo`
   `[x, y, largura, altura]` e `cartao` (`direita`, `esquerda`, `abaixo`, `acima` ou `centro`) e, se quiser, `legenda` (ícone e texto de uma linha). Tire passo que não ajuda; acrescente
   um para algo próprio do relatório (por exemplo, o botão Reset). A `entrada` é onde fica o botão "Como usar":
   o padrão é o pé da barra de filtros (x 40, y 1016).
3. **Fonte.** O Builder desenha com **Poppins**; o script a procura nas fontes do Windows e, sem ela, usa Segoe UI e
   avisa. Para ficar idêntico, baixe Poppins (Google Fonts, licença livre) e passe `--fontes <pasta>`. Peça o ok antes
   de baixar e de instalar o Pillow (`python -m pip install pillow`).
4. **Montar:** `python scripts/passeio.py montar <projeto>.pbip --ficha ficha.json [--fontes <pasta>]`. Idempotente:
   rodar de novo refaz o mesmo conjunto (e remove o que sobrou de um passeio com mais passos).
5. **Conferir:**
   - `auditar_visuais.py` na pasta `definition` do relatório (a checagem de botão com ação para favorito inexistente);
   - **ver cada passo:** a captura não clica em favorito, então `python scripts/passeio.py ver <projeto>.pbip --pagina
     "<página>" --passo N --copia <pasta nova>` faz uma **cópia com o passo à mostra** e você roda
     `capturar_relatorio.ps1` nela (o original não é tocado); olhe também o estado fechado (botão de entrada, sem véu);
   - peça à pessoa só o que depende do mouse: clicar nos botões e passar o mouse na Dica. Sem isso, diga
     "gerado, navegação ainda não testada".

## Como é montado (e por quê)

| Peça | O que é |
|---|---|
| Imagem de passo | PNG 1920×1080 transparente, um por passo, em um visual `image` escondido (`isHidden`), `fit` `Fit`, sem borda e sem fundo, com texto alternativo (título e texto do passo) |
| Botões | `actionButton` **transparentes** (ícone, texto e preenchimento desligados) sobre os botões desenhados na imagem, com `visualLink` do tipo Bookmark, dica e texto alternativo; é assim que o Builder faz Aplicar, Limpar e Voltar |
| Botão de entrada | imagem do botão (32 px, raio 8, borda 1,5, ícone de ajuda) com a ação de abrir o favorito do passo 0 |
| Favoritos | um por passo e um "fechado"; `targetVisualNames` com só os visuais do passeio e `suppressData`, então o filtro que o leitor escolheu **não muda** ao navegar |
| Ordem | o passeio fica acima de todos os visuais da página (z e ordem de tabulação) |

Os botões encadeiam: Começar/Próximo → favorito seguinte, Voltar → anterior, Pular e Concluir → fechado.
Detalhes, armadilhas e o estilo do Builder: `references/passeio-guiado.md`.

## Não improvise

- Estilo (Poppins, botões de 1,5 px com raio 8, ícones de linha, sublinhado ondulado, cantos de 24 no cartão) vem do
  script, que copia o Background Builder. Mude só pela ficha (texto, alvo, posição, cores do tema).
- Não agrupe o passeio: um grupo de tela cheia com filhos escondidos deixou uma **película branca** sobre a página
  inteira, e o grupo não aceita `visualContainerObjects`. O script grava os visuais soltos.
- Favorito de passeio nunca guarda dados (`suppressData`) e nunca mira visual da página.
- Botão que aponta para favorito apagado não faz nada: a auditoria acusa.

## Limites a declarar

- A auditoria e a captura não clicam: a navegação entre passos só se prova no Desktop com o mouse.
- O texto vive dentro da imagem (como no Builder): mudar texto, posição ou tema pede **montar de novo**.
- Só página 1920×1080. Em página de Dica ou de Detalhe, não use.
- Leitores de tela leem o texto alternativo das imagens e dos botões, não o desenho.
