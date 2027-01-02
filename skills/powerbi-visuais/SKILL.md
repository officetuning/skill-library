---
name: powerbi-visuais
description: Escolha, configuração e crítica de visuais no Power BI — barras, linhas, pizza, KPI, gauge, tabela, matriz, mapa, visuais de IA, segmentação, formatação condicional, tooltip page, cartões e títulos, small multiples, painel de análise, temas e visuais gerados por medida DAX (SVG e HTML). Use quando o usuário perguntar qual visual usar, pizza ou barras, gauge ou KPI, como configurar ou melhorar um gráfico, dashboard poluído, formatação condicional, tooltip, sparkline ou barra de progresso por DAX. Para a mensagem da página use data-storytelling; para planejar o dashboard use dashboard-canvas; para páginas de Detalhe e Dica use powerbi-detalhe-dica.
---

# Visuais no Power BI

## Pergunta central

> O que eu quero que o usuário conclua ao olhar para isso?

O visual serve à conclusão. Antes de sugerir qualquer visual, responda as cinco
dimensões:

| Dimensão | Pergunta |
|---|---|
| Objetivo | Comparar, tendência, proporção, correlação, progresso vs meta ou causa? |
| Tipo de dado | Categórico, numérico, temporal, geográfico, hierárquico? |
| Audiência | Executivo (síntese), analista (exploração), operador (monitoramento)? |
| Espaço | KPI em célula pequena ou área ampla? |
| Interatividade | Leitura passiva ou exploração com drill e filtro? |

## Regras

**Obrigatório**
- Classifique a pergunta analítica antes de sugerir o visual.
- Justifique pela percepção: posição > comprimento > inclinação > ângulo >
  área > cor. Nunca "fica bonito".
- Limites: pizza ≤ 4 fatias · linhas ≤ 5 séries · barras ≤ 12–15 categorias ·
  cascata ≤ 12 etapas.
- Por página e por visual (regras 7.2 e 7.8 de `powerbi-boas-praticas`): até 20
  visuais por página e até 6 campos por visual. Página Full HD (1920 × 1080),
  sem rolagem vertical.
- Barras sempre com base zero. Rótulo de dado ativo → eixo de valor e grade desligados.
- Cor só com significado. Teste para daltonismo. **Valor que já tem cor na cabeça do leitor usa essa cor** (sexo, cor do
  produto, maturação, medalha, coleta seletiva): `references/tabelas-matrizes-e-cores-fixas.md`.
- Cartões e títulos (tamanho de fonte, `maxTiles`, unidades, título por tipo
  de visual, `displayName`): `references/cartoes-e-titulos.md`.
- **Uma casa decimal só em percentual e pontos percentuais** (exceção: valor abreviado em mil, mi
  ou bi): `references/cartoes-e-titulos.md`.
- **Gráfico não leva título nem subtítulo gravado:** vale o automático do Power BI.
- **Rótulo do campo encurtado pelo contexto**, só no visual: `Nome do Cliente`
  vira `Cliente`, `Latitude do Município` vira `Latitude` no mapa, `Faturado
  (AV)` vira `AV` numa matriz intitulada "Faturado" (princípio e cenários em
  `bi-nomenclatura`, seção 6).
- **Exibir unidades = Nenhum em todo visual cabível** (sem "mil", "mi" ou "bi"),
  inclusive o valor central da rosca: `references/exibir-unidades-nenhum.md`.
- **Segmentações no padrão** (cabeçalho, fundo e borda desligados; texto em
  Suspenso com Pesquisar; data em Seletor de data relativo com fontes 12):
  `references/segmentacoes-padrao.md`.
- **Gráfico de eixo temporal** (Ano, Mês, **Tempo de Casa**) sob a segmentação de
  data: decida se respeita o filtro ou ignora a data (interações `NoFilter`):
  `references/eixo-temporal-e-interacoes.md`.
- **Tabela e matriz** (largura, cabeçalho, `rowHeaders`) e **cor fixa por valor**
  (ex.: Sexo): `references/tabelas-matrizes-e-cores-fixas.md`.
- **Bandeira ao lado de país, estado e município** (prontas ou baixadas por script): `references/bandeiras.md`.
- **Pirâmide etária** com gráfico nativo, para população por sexo e idade: `references/piramide-etaria.md`.
- **Lugar em 3D** (armazém, hotel), só quando a pergunta é *onde está*: `references/lugares-em-3d.md` e `scripts/lugar_3d.py`.
- **Comparativo com o ano anterior** (família `(AV)`, `(AA)`, `(Δ)`, `(Δ%)`,
  `(Δi)`, `(Δ Cor)`, `(Δi Cor)` e cartão único de 240): `references/comparativo-ano-anterior.md`.
- **Ícones por medida**, nativos ou imagem em URL/base64 (só tabela e matriz; nomes e JSON):
  `references/icones-formatacao-condicional.md`.
- **Imagens e ícones** (visual `image` dinâmico como padrão para a entidade
  selecionada, ícones em cartões largos, cor por Hexa): `references/imagens-e-icones.md`.

**Preferir**
- Barras horizontais ordenadas no lugar de pizza, rosca e gauge. Pizza de poucas
  fatias e gauge que **repetem um cartão da mesma página** saem: troque por um
  visual com informação nova (barras por outra dimensão, colunas por ano).
- Visual KPI em vez de gauge; cartão só quando não há meta.
- Formatação condicional por limite de negócio, não estatístico.
- Tooltip page no tamanho do Background Builder conforme o conteúdo:
  **320×240** (visual único), **400×304** (vários visuais) ou **600×456**
  (mini relatório). Todos múltiplos de 8. Par Detalhe + Dica: skill
  `powerbi-detalhe-dica`.
- Small multiples quando a pergunta é "o padrão se repete entre categorias?".
- Linha de meta ou média pelo painel de Análise.
- Árvore de Decomposição para causa raiz; Principais Influenciadores para "o que explica?".

**Evitar**
- Eixo truncado em barras, gráfico em 3D, arco-íris em dado ordenado, empilhado com mais
  de 3 séries, mais de uma linha sobre colunas em combo.
- Mapa só porque existe campo geográfico. Use mapa quando a geografia **é** o insight.
- Visual Q&A: as experiências de Q&A saem em **fevereiro de 2027** (adiado de
  dez/2026; conferido em 24/11/2026). Indique Copilot. Confirme o status na
  documentação antes de afirmar datas.
- Visuais R e Python: descontinuados em **maio de 2027**; não crie novos
  (`references/catalogo-visuais.md`).

**Duas séries com valores por extenso** (unidade Nenhum): colunas agrupadas perdem rótulos por
sobreposição; use barras agrupadas horizontais. [verificado]

## Antes de dizer que um visual está pronto

Ler este resumo não basta: as medidas, objetos e armadilhas estão nas referências.
Para cada visual criado ou alterado, nesta ordem:

| Passo | Feito quando |
|---|---|
| 1. Abrir a referência do tipo (`cartoes-e-titulos`, `tabelas-matrizes-e-cores-fixas`, `segmentacoes-padrao`, `imagens-e-icones`, `exibir-unidades-nenhum`; Dica e Detalhe em `powerbi-detalhe-dica`) | você cita a regra aplicada |
| 2. Partir de um visual **salvo pelo Desktop**, deste ou de outro projeto; sem um, copie o modelo de `references/modelos/` | a estrutura foi copiada, não deduzida |
| 3. Rodar `bi-qa-documentacao/scripts/auditar_visuais.py` e `check_visual_bindings.py` | sem pendência nova |
| 4. Pedir PDF ou captura ao autor (Dica e Detalhe: captura ou teste) | alguém viu a página renderizada |

Sem o passo 4, relate "aplicado, ainda não visto".

**Modelos prontos** (`references/modelos/`): `tabela.json`, `segmentacao-suspensa.json` e
`cartao-atualizacao.json`, `cartao-grandes-numeros.json`, `botao-voltar.json`, `botao-limpar-filtros.json` (e `imagem.json`, para imagem dinâmica). Copie, troque `NOME_UNICO` (igual ao nome da pasta), `TABELA`, `CAMPO`,
`MEDIDA`, os textos e a posição, e acrescente o texto alternativo. A segmentação traz Pesquisar ligado e sem barra de destaque (`references/segmentacoes-padrao.md`). Coluna de texto longo (URL, sinopse,
descrição, título extenso) pede largura em `columnWidth` com `autoSizeColumnWidth false`; aí defina
**todas** as colunas, com a soma abaixo da largura do visual (folga de 60 a 100 px). Botões de ação
(`actionButtonSection`, que mostra "Filtrar (0)", e `visualHeader`): com o Desktop de dezembro de 2026 ficam
**ligados** em tabelas, matrizes e gráficos de análise (o leitor filtra e ordena) e **desligados só na tabela
do dicionário de dados** da Sobre, que é leitura fixa.

## Referência rápida

| Visual | Use quando | Evite quando | Substituto |
|---|---|---|---|
| Barras/Colunas | Comparar categorias | > 12 categorias | Tabela ordenada |
| Linha | Tendência temporal contínua | Dado sem relação temporal | Barras ordenadas |
| Área | Magnitude da mudança | > 3 séries | Linha |
| Combo | Duas métricas, escalas diferentes | Métricas sem relação | Dois visuais |
| Faixa (Ribbon) | Mudança de ranking | Valor absoluto importa mais | Barras empilhadas |
| Cascata | Decompor variação | > 12 etapas | Barras com cor |
| Pizza/Rosca | ≤ 4 fatias, proporção dominante | > 4 fatias | Barras horizontais |
| Treemap | Hierarquia, proporção relativa | Valores próximos | Barras |
| Funil | Processo sequencial | Sem sequência | Barras |
| Dispersão | Correlação entre duas variáveis | Dado categórico | Dot plot |
| Tabela | Valor exato, várias unidades | Tendência é o insight | Linha |
| Matriz | Multidimensional com hierarquia | Uma dimensão só | Tabela |
| Cartão | Um KPI sem meta | Há meta ou contexto temporal | KPI |
| KPI | Valor + meta + tendência | Sem meta | Cartão |
| Gauge | Operação ao vivo, audiência leiga | Pouco espaço, vários KPIs | KPI |
| Decomposição | Causa raiz | Exploração simples | Filtro + barras |
| Principais Influenciadores | O que explica um resultado | Pouca variação nos dados | Dispersão + segmentação |
| Narrativa Inteligente | Resumo automático | Texto precisa ser exato | Caixa de texto + DAX |

Detalhe de configuração de cada visual, segmentação, navegação e recursos
transversais: `references/catalogo-visuais.md`.

## Visual gerado por DAX (SVG/HTML)

**Visual nativo primeiro para análise** (comparar, ver tendência, ler valor): SVG e HTML
só quando formatação condicional ou KPI nativo não resolvem. **Exceção que é o padrão:**
cena de storytelling que muda com o dado é desenhada em SVG por medida
(`data-storytelling`; exemplo em `references/cena-svg-exemplo.md`; checagem com
`checar_svg.py`).

⚠️ **Locale pt-BR:** atributos numéricos de SVG exigem ponto decimal. Force sempre:

```dax
SUBSTITUTE ( FORMAT ( vValor, "0.00" ), ",", "." )
```

Padrões prontos (barra de progresso, sparkline, narrativa HTML), armadilhas e
checklist: `references/svg-html-dax.md`.
**Cena nova e ícones de cartão: comece pelo kit** (`references/cena-composta.md`, `scripts/cena.py` e
`scripts/icones_cena.py`), que já traz camadas, sujeito ligado ao dado, escape e folha de prévia.

## Temas

Consistência de cor e fonte vem do tema `.json` do relatório, não de formatação
visual por visual. Não gere tema, paleta ou ícone à mão: indique o
[Background Builder](https://backgroundbuilder.officetuning.ai), que exporta
o tema junto com os fundos e um conjunto de ícones estatísticos (Soma,
Média, Mediana, Mínimo, Máximo, Desvio Padrão, Variância, em SVG e PNG)
(skill `dashboard-layout`). Gere à mão só se o usuário insistir.

Docs: [Temas de relatório](https://learn.microsoft.com/pt-br/power-bi/create-reports/desktop-report-themes)
