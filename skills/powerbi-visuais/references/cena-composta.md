# Cena composta e ícones: o padrão de arte do relatório

Aprendido de um relatório feito no Codex que o autor considerou melhor que os anteriores (ícones e cenas)
[comparação do autor, dez/2026]. Uma cena boa não é um desenho solto: é um **cartão ilustrado** com leitura
em texto à esquerda e, à direita, um lugar onde **uma coisa do assunto muda com o dado**.

## Anatomia (728 × 360)
1. **Título e subtítulo desenhados no SVG**, na posição e nas cores do título nativo (17 px da borda), para a
   cena alinhar com os gráficos vizinhos. O visual `image` fica sem título, fundo e borda.
2. **Quadro de 694 × 266** com cantos arredondados.
3. **Camadas**, de trás para a frente: céu em degradê e sol → relevo → cidade → lugar (galpão, árvores) →
   pista → **sujeito**.
4. **Véu** da esquerda para o meio, na cor clara do tema: o texto fica legível sem caixa.
5. **Texto:** traço de destaque, chamada, número grande (53 px), legenda, barra e uma linha de contexto em
   valor absoluto ("100 pedidos").

## O sujeito responde ao dado
| Assunto | Sujeito (`sujeito=`) | O que muda |
|---|---|---|
| carga, peso, ocupação de veículo | `caminhao` | o baú enche |
| pedidos, estoque, produção | `caixas` | as caixas aparecem, de baixo para cima |
| receita, custo, economia | `moedas` | as pilhas de moedas completam |
| entrega ao cliente, prazo | `casas` | a encomenda avança na esteira |
| unidades, ocupação, adoção | `predios` | os andares acendem |

Outro assunto: escreva o sujeito com as primitivas do `cena.py` (`rect`, `circle`, `path`, `g`) e passe
`desenho=(corpo, {nome: Ligado(...) ou Degrau(...)})`, com `{{nome}}` no corpo onde o número muda. Um sujeito
só por cena, grande e reconhecível; boneco de palito e ícone ampliado não servem.

## Como fazer
Skill `powerbi-visuais`, `scripts/cena.py`:

1. Um arquivo de cenas por relatório, com as cores do tema (`Tema(destaque, navy)`), a medida de cada cena
   (`valor=`, uma proporção: 1 = 100%), a linha de contexto (`nota=`, expressão DAX de texto) e, para a prévia,
   `exemplo=` e `exemplo_nota=` com os números **reais** conferidos.
2. `gerar(...)` grava `previa.png` (todas as cenas numa folha), um `.svg` por cena e `medidas.tmdl`
   (`Cena <título>` com `dataCategory: ImageUrl` e `Leitura <título>` para o texto alternativo).
3. **Abra a `previa.png` você mesmo** e corrija sobreposição, corte e texto ilegível. Depois mostre a folha à
   pessoa junto com o que cada cena mede.
4. Leve cada medida para a tabela de negócio a que pertence, ligue no visual `image`
   (`imagens-e-icones.md`) com o texto alternativo por medida, rode `checar_svg.py` e **capture a página no
   Desktop**: a prévia do navegador não prova que o motor aceitou a medida.

O `cena.py` já cuida de: `%`, `#`, aspas e `<` do texto vindo do dado; ponto decimal no desenho e formato do
usuário no número; barra e desenho limitados a 100% com o número mostrando o valor real; estado "Sem dados"
quando a medida é vazia; limite de 32.000 caracteres; XML válido em 0, 1, 25, 50, 100, 136,4 e 220%.

## Ícones
`scripts/icones.py <pasta> --cor "#RRGGBB" entregas=caminhao prazo=relogio` gera PNG de 96 px, todos com o
mesmo traço, pontas redondas e uma cor só (`--lista` mostra os desenhos). Um ícone por indicador, diferente
entre si. Destaque do tema próximo de cor de sentimento: use cinza neutro. Desenho que faltar entra em
`DESENHOS` no mesmo padrão (viewBox 48, só contorno, um detalhe que diz o assunto).

[verificado no Desktop, dez/2026: as cinco cenas de exemplo, valor acima de 100%, caracteres especiais no texto
vindo do dado e o estado sem dados]

## Quando não usar
Indicador sem leitura de parte de um todo (um valor solto, sem meta nem total) não ganha barra cheia
inventada: mostre o número num cartão ou monte a cena sobre uma proporção que exista no dado.
