# Caixa de texto sem barra de rolagem

O PBIR não tem ajuste automático de altura: caixa pequena para o texto ganha **barra de rolagem** no
Desktop e corta o texto no PDF. Estas regras vieram de ajustar páginas por script e conferir
no Desktop. **[verificado]** = medido no Desktop (2.160); **[estimativa]** = fórmula que serve de
ponto de partida e erra por alguns pixels.

## Título e subtítulo no próprio visual
Em vez de um primeiro parágrafo em fonte grande, use o **título** (e o **subtítulo**) do visual
(`visualContainerObjects.title` e `.subTitle`). A caixa fica com o texto corrido e o cabeçalho deixa
de ser conteúdo que rola. **[verificado]**
- Título 20 pt + subtítulo 12 pt ocupam cerca de **94 px** antes do corpo; título de 16 pt, cerca de 70.
- Preenchimento da caixa: `visualContainerObjects.padding` com `top`, `bottom`, `left`, `right`.
  8 px em cada lado nas caixas de conteúdo; **0** na caixa que só rotula o desafio ou a página atual.

## Estimar a altura do texto [estimativa]
Para cada parágrafo, a fonte em pixels é `pt × 4/3`. Largura útil = largura da caixa − 16 (preenchimento)
− 8 (margem da borda). Caracteres por linha = largura útil ÷ (px × 0,55) em Segoe UI, ÷ (px × 0,58)
em Consolas. Altura do parágrafo = linhas × px × 1,35. Some os parágrafos e o preenchimento (16).

```python
def altura_texto(paragrafos, largura):
    util, total = largura - 16 - 8, 0
    for p in paragrafos:
        px = max(r["tam_pt"] for r in p) * 4 / 3
        cons = any(r["fonte"] == "Consolas" for r in p)
        n = sum(len(r["texto"]) for r in p)
        linhas = max(1, -(-int(n * px * (0.58 if cons else 0.55)) // util)) if n else 1
        total += linhas * px * 1.35
    return total + 16
```

## Ordem de decisão
1. **Crescer** a caixa (e empurrar o que está abaixo) enquanto houver espaço na página.
2. Se não houver, **encolher a fonte** até 70% do tamanho, nunca abaixo de 10 pt.
3. Se ainda não couber, **dividir** o conteúdo (outra caixa, outra página) ou cortar texto.
4. Depois de gerar, rode a estimativa em todas as caixas e liste as que passam da altura.

Uma caixa de uma linha (altura até 64 px) não precisa disso: o texto cabe.

## Conferir
- **O PDF exportado do Desktop não traz as páginas ocultas** (Detalhe, Dica e qualquer página de
  conteúdo escondida). São justamente as mais cheias de texto. Capture-as com
  `capturar_relatorio.ps1` (`bi-qa-documentacao`), que as inclui. **[verificado]**
- A estimativa de altura errou por poucos pixels em uma caixa com muito código; deixe folga de uns 8%.

## Posição relativa ao fundo do Builder
Para colocar um visual a uma distância fixa de algo desenhado no PNG (por exemplo, 16 px abaixo do
sublinhado do título de um nicho), **meça no PNG**: percorra as linhas de pixels da faixa do título e
ache a última linha escura. O PNG tem 1920×1080, as mesmas coordenadas da página, então a medida vale
direto. **[verificado]**
