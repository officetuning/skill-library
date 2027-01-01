# Cena composta e ícones: o padrão de arte do relatório

Aprendido de um relatório feito no Codex que o autor considerou melhor que os anteriores (ícones e cenas)
[comparação do autor, dez/2026]. Uma cena boa não é um desenho solto: é um **cartão ilustrado** com leitura
em texto à esquerda e, à direita, um lugar onde **uma coisa do assunto muda com o dado**.

## Anatomia (728 × 360, menores e maiores)
1. **Título e subtítulo desenhados no SVG**, na posição e nas cores do título nativo (17 px da borda), para a
   cena alinhar com os gráficos vizinhos. O visual `image` fica sem título, mas **com fundo e fronteira do contêiner ligados**, como os cartões e gráficos
   vizinhos (decisão do autor, dez/2026, confirmada em dois ensaios): o SVG é transparente e a moldura é do contêiner.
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
Os scripts ficam em `scripts/`, na pasta desta skill (a pasta acima deste arquivo). Chame pelo caminho completo;
não copie para o projeto da pessoa. Não é preciso escrever Python. **Faça todas de uma vez, com os números já conferidos e
antes de montar as páginas e o dicionário** (`criar-relatorio`, "A ordem"):

1. Grave um `cenas.json` no projeto:
   ```json
   {"tema": {"destaque": "#RRGGBB", "navy": "#RRGGBB"},
    "cenas": [{"titulo": "Pedidos atendidos", "subtitulo": "Parcela dos pedidos já atendida",
               "chamada": "Atendimento", "legenda": "dos pedidos recebidos",
               "valor": "DIVIDE ( [# Atendidos], [# Pedidos] )", "sujeito": "caixas", "cenario": "cidade",
               "nota": "FORMAT ( [# Pedidos], \"#,0\" ) & \" pedidos\"", "exemplo": 0.7, "exemplo_nota": "100 pedidos"}]}
   ```
   **As cores vêm do `Tema.json` do Builder** (ou de `resolvedPalette` na ficha); são obrigatórias. `valor` é uma
   proporção (1 = 100%), `nota` é expressão DAX de texto, `exemplo` e `exemplo_nota` são os números **reais**
   conferidos, só para a prévia. `cenario`: `galpao`, `cidade`, `campo` (com estrada) ou `praca` (sem estrada,
   para finanças, pessoas e comercial).
2. `python "<pasta da skill>/scripts/cena.py" --cenas cenas.json --saida Cenas` grava `previa.png`, um `.svg` por
   cena e `medidas.tmdl`, e devolve **os nomes exatos das medidas** (`Cena …` com `dataCategory: ImageUrl` e
   `Leitura …`).
3. **Abra a `previa.png` você mesmo** e corrija sobreposição, corte e texto ilegível. Depois mostre a folha à
   pessoa junto com o que cada cena mede.
4. Leve cada medida para a tabela de negócio a que pertence e ligue num visual `image` (`imagens-e-icones.md`) de
   **728 × 360**, na grade de 8, sem título, **com fundo e borda ligados** (o tema já liga; não desligue), `fit 'Fit'`, texto alternativo ligado à medida
   `Leitura …`. **O desenho precisa ter a proporção do espaço**, porque o visual usa `Fit`: caixa menor encolhe o título
   desenhado, e desenho 728 × 360 em espaço maior sai pequeno, com sobra nas bordas.
   **Cena é visual como os outros: forma par com o gráfico, a matriz ou a tabela ao lado e tem a mesma largura e a mesma altura
   dele.** Informe o tamanho do espaço em cada cena do JSON (`"largura"` de 464 a 1920 e `"altura"` de 264 a 1080, na grade de 8;
   o padrão é 728 × 360). **Abaixo de 728 × 360** (por exemplo 504 × 304 ou 536 × 344) o quadro é desenhado no tamanho base,
   com a proporção do espaço, e reduzido (escala de 0,62 a 1): o número grande e a legenda encolhem junto, mas **título e
   subtítulo seguem em 20 e 16 px**, no mesmo lugar dos gráficos vizinhos. A menor cena aceita é 464 × 264. A altura extra se reparte entre céu e chão, a largura extra estende o fundo e o desenho fica
   encostado à direita; o texto desce junto, centralizado. Mudou o espaço, rode o `cena.py` de novo e troque a medida.
   `checar_svg.py` reprova (`tamanho-cena`) o visual `image` cujo tamanho não é o do desenho da medida.
5. Rode `checar_svg.py` e **capture a página no Desktop**: a prévia do navegador não prova que o motor aceitou.
   O aviso "conferir virgula" de cada cena é o número visível no formato do usuário: é intencional, não troque
   para `en-US`.

Sujeito próprio (`desenho=`) só em Python, importando `cena` com essa pasta no `sys.path`.

O `cena.py` já cuida de: `%`, `#`, aspas e `<` do texto vindo do dado; ponto decimal no desenho e formato do
usuário no número; barra e desenho limitados a 100% com o número mostrando o valor real; estado "Sem dados"
quando a medida é vazia; limite de 32.000 caracteres; XML válido em 0, 1, 25, 50, 100, 136,4 e 220%.

## Ícones
`scripts/icones_cena.py <pasta> --tema <Tema.json> entregas=caminhao prazo=relogio` gera os ícones do cartão longo com a
mesma técnica das cenas: várias cores, contorno escuro e mancha de aquarela (`--lista` mostra desenhos e selos). Um
ícone por indicador, diferente entre si. Regras, posição e tamanho: `imagens-e-icones.md`.

[verificado no Desktop, dez/2026: as cinco cenas de exemplo, valor acima de 100%, caracteres especiais no texto
vindo do dado e o estado sem dados]

## Quando não usar
Indicador sem leitura de parte de um todo (um valor solto, sem meta nem total) não ganha barra cheia
inventada: mostre o número num cartão ou monte a cena sobre uma proporção que exista no dado.

## Título e subtítulo da cena são os do gráfico [regra do autor, dez/2026]
- O título e o subtítulo da cena são **regra geral, iguais aos do gráfico vizinho, e seguem o que o tema determina** (fonte,
  tamanho e cor): com o tema padrão do Builder, título em (17, 36), 20 px, `#242424`; subtítulo em (17, 60), 16 px, `#616161`.
  Antes de gerar, leia a tipografia do tema (`python cena.py --tipografia-do-tema <Tema.json> --base <Fluent2-....json>`) e
  ponha o resultado em `"tema"` do JSON de cenas (`fonte`, `titulo_px`, `subtitulo_px`, `cor_titulo`, `cor_subtitulo`); a
  linha de base acompanha o tamanho (16 + título px; subtítulo 1,5 × o seu px abaixo dela). Confira na captura, com a cena ao
  lado do gráfico: mesma altura de letra, mesma cor. Fundo escuro: branco e azul claro. A cor de fundo da cena pode ser outra
  (azul-marinho, por exemplo); o **tamanho e o lugar do título não mudam**. `cena.py` já faz isso; SVG escrito à mão deve copiar.
- A **manchete** (a frase com o resultado, "Pelo menos 90% dos itens chegaram em até 6 dias") não é título: é conteúdo da cena,
  no tamanho de um número de cartão (até 32 px), abaixo do subtítulo. Não use a manchete no lugar do título, nem texto em maiúsculas
  acima dele ("eyebrow") que repita o título e o subtítulo.
- Texto de título que não começa em x=17 (por exemplo 48) quebra o alinhamento com os gráficos da mesma linha.
