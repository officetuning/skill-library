---
name: dashboard-canvas
description: Método Dashboard Canvas (OfficeTuning) para planejar um relatório Power BI antes de abrir o Desktop — 12 blocos em 4 fases (Descoberta, Dados, Governança, Execução), taxonomia de tabela e campo, matrizes Tipo de Dado × Segmentação e Tipo de Dado × 5W2H, anatomia de página e revisão de modelo existente contra o Canvas. Use em briefing de BI, workshop com cliente, escopo de dashboard, cronograma de projeto BI, 5W2H ou "planejar dashboard". Para posição em pixel dos visuais use dashboard-layout.
---

# Dashboard Canvas

Método de planejamento usado **antes** do Power BI Desktop. O usuário preenche
o canvas no web app ([dashboardcanvas.officetuning.ai](https://dashboardcanvas.officetuning.ai/metodologia)),
que gera uma especificação técnica em Markdown. Essa especificação:

- alimenta o **Background Builder** (sistema visual, skill `dashboard-layout`);
- serve de handoff e documentação para quem constrói e mantém;
- alimenta o **Cronograma Consolidado** do projeto.

O Canvas não gera visual. Ele força decisões de escopo e modelagem antes, para
reduzir retrabalho.

Duas etapas, mais um cronograma calculado:

- **Canvas ETL & Modelagem:** os **12 blocos** abaixo, a Fundação do projeto.
- **Data Visualization:** feita **por página**, com 5 blocos (Nome da Página,
  Mensagem Principal, Painel Visual, Hierarquia Visual e Cronograma & Esforço),
  mais a **Seção Comum** do relatório (Filtros e Paleta).
- **Cronograma Consolidado:** calculado a partir das datas e das horas, na
  ordem fundação, páginas e encerramento.

## Os 12 blocos

### Fase 1 — Descoberta
1. **Problema** — qual pergunta de negócio o relatório responde? Se não cabe
   numa frase, o escopo está inflado (mesmo teste da Big Idea, skill `data-storytelling`).
2. **Nível de Decisão** — a vocação do **relatório inteiro**, não de cada
   página: Estratégico, Analítico ou Operacional, com o público que decide.
   Calibra o ritmo de atualização, a granularidade e o formato visual.
3. **Contexto de Uso** — em quais dispositivos o relatório será consultado
   (computador, celular, TV, tablet); cada um limita filtros e complexidade.

### Fase 2 — Dados
4. **Origem dos Dados** — sistema, planilha, API; taxonomia de tabela e campo (abaixo).
5. **Frequência de Atualização** — diário, semanal, tempo real ou **dados fixos** (históricos, ou
   trocados uma vez por ano: sem data de última atualização na tela); define refresh
   completo ou incremental (skill `power-query-m`).
6. **Horários de Atualização** — janela da fonte e fuso horário (ver o bug de
   "última atualização" na skill `dashboard-layout`).

### Fase 3 — Governança
7. **Regras de Usuários (RLS/OLS)** — quem vê o quê, por linha de dado; o campo-chave
   e a fonte da relação usuário e permissão. Toda página vale para todos os autorizados. Como escrever e testar: `powerbi-seguranca-rls`.
8. **Riscos** — qualidade de dado, atraso de fonte, mudança de escopo; mitigação.
9. **Premissas** — o que se assume sem validação (ex.: "vendas já líquidas de devolução").

### Fase 4 — Execução
10. **Cálculos** — dicionário único de métricas: nome, fórmula, granularidade e
    origem, com o nome de negócio mais curto e o comparativo entre parênteses:
    (AV), (AA), (Δ), (Δ%), (Δi) (skill `bi-nomenclatura`). Alimenta também
    os filtros e os visuais do Canvas 2.
11. **Cronograma & Esforço** — só da **Fundação** (ETL, modelagem e
    governança): início, entrega, horas, responsáveis e status. A construção
    visual tem o cronograma de cada página.
12. **Encerramento do Projeto** — o esforço de fechar o projeto inteiro, uma
    única vez: **QA/Testes** (números, filtros, performance e acessibilidade do
    relatório completo) e **Publicação** (workspace, app, permissões, refresh e
    comunicação aos usuários), com validador e status. Entra no Cronograma
    Consolidado depois da fundação e das páginas; não se repete por página.

## Taxonomia

| Tabela | Prefixo no SQL | Grupo no Power Query | Nome no modelo | Papel |
|---|---|---|---|---|
| Fato | `TabFat` | Fatos | Plural de negócio (`Vendas`) | Eventos e transações |
| Dimensão | `TabDim` | Dimensões | Singular de negócio (`Cliente`) | Entidades para filtrar e agrupar |
| Ponte | `TabPon` | Pontes | As duas entidades (`Cliente Produto`) | Resolve muitos-para-muitos |
| Monolítica | `TabFlt` | Monolíticas | Negócio + recorte (`Vendas Camisetas`) | Tudo numa estrutura; protótipo, legado ou escopo simples |
| Interna | — | Internas | Função (`Atualização`, `Dicionário`) | Apoio ao relatório; oculta |

O prefixo fica na camada física (SQL). No modelo semântico o papel é dado pelo
grupo de consultas, e o nome é de negócio (skill `bi-nomenclatura`).

| Campo | Papel |
|---|---|
| Chave Primária | Identifica a linha |
| Chave Estrangeira | Aponta para a PK de outra tabela |
| Descritor | Texto ou categoria; não se agrega |
| Georreferenciado | Candidato a Categoria de Dados para mapa |
| Agregável | Numérico com soma/média de negócio |

Prefixos nunca aparecem na camada semântica (skill `bi-nomenclatura`).

## Matrizes de apoio

- **Tipo de Dado × Tipo de Segmentação** — cada filtro recebe um tipo de dado
  que determina as segmentações compatíveis (ex.: Data/Hora aceita data
  relativa; Texto não aceita "Entre", "Antes de", "Depois de").
- **Tipo de Dado × 5W2H** — apoio do método: cruza o tipo de dado com
  What/Why/Where/When/Who/How/How much para justificar cada medida antes de
  criá-la. O app e a página de metodologia mostram só o 5W2H dos filtros e a
  matriz Tipo de Dado × Segmentação.
- **Filtros por 5W2H** — classifique cada filtro global pela pergunta que ele
  responde, e ordene o painel nessa sequência:

  | 5W2H | Filtros típicos |
  |---|---|
  | Quando | Período |
  | Onde | Região, UF, município |
  | Quem | Atributos da pessoa: tipo, atividade, categoria (do geral ao específico) |
  | O quê | Tipo de movimento, produto |

  Como o painel de filtros é o mesmo em todas as páginas, toda medida precisa
  funcionar com todos os filtros (ver `KEEPFILTERS` em `powerbi-boas-praticas`).

## Anatomia de página (Canvas 2)

Cada página tem 5 blocos:

1. **Nome da Página** — vira o nome literal da página no relatório.
2. **Mensagem principal** — a Big Idea.
3. **Painel Visual** — por visual: **Intenção**, **Cálculo** (medida) e
   **Posição** (Topo/Meio/Base).
4. **Hierarquia visual** — o elemento dominante e os secundários.
5. **Cronograma & Esforço** — esforço da página (o QA e a publicação ficam no
   Bloco 12, não aqui).

Os **filtros** e a **paleta** não são de página: ficam na Seção Comum.

A skill `dashboard-layout` transforma a Posição qualitativa em coordenadas.

## De-Para: Canvas → Power BI

| Origem no Canvas | Ação no Power BI |
|---|---|
| Canvas ETL & Modelagem (blocos 1–12) | Conexões, tabelas, relacionamentos, RLS, estratégia de refresh, medidas DAX (Bloco 10), QA e publicação (Bloco 12) |
| Data Visualization (cada página) | Nome da página, hierarquia, visuais por Intenção, cronograma da página |
| Seção Comum: Filtros | Segmentações com controle compatível |
| Seção Comum: Paleta | `Tema.json` importado em **Design → Importar tema** |

| Intenção no Canvas | Visual no Power BI |
|---|---|
| Valores | Cartão ou KPI |
| Comparação entre poucos itens | Barras horizontais ordenadas |
| Tendência temporal | Linhas |
| Composição de um total | Barras 100% empilhadas |
| Diagnóstico / causa raiz | Árvore de Decomposição |
| Inteligência Artificial | Principais Influenciadores, Decomposição, Narrativa Inteligente |

## Ponte com o Background Builder

Três campos opcionais do Canvas vão direto para o Background Builder:
**Idealização/Realização** (créditos), **Subtítulo** e **ícone de cabeçalho**.

A ponte também funciona no sentido contrário: a Ficha Técnica exportada pelo
Builder (`<Projeto> - Background Builder.md`, com JSON) entra no Canvas por
**Importar do Background Builder**, trazendo H1, H2, tagline, páginas de corpo,
filtros já classificados em 5W2H, fontes de dados e equipe.

O Canvas também exporta PDF, Markdown com os dados embutidos e um `Tema.json`
com a paleta. O `Tema.json` do Builder é mais completo (acrescenta fundo da
página, textos e estilos dos visuais): se você usa as duas ferramentas, importe
só um dos dois no Power BI.

## Revisar um modelo existente contra o Canvas

Ao inspecionar um modelo (TMDL, MCP do Power BI, print ou PDF), avalie:

1. Cada tabela se comporta como Fato, Dimensão, Ponte, Monolítica ou Interna,
   está no grupo de consultas correspondente e tem nome de negócio? Sinalize
   nomes genéricos (`Dados`, `Base`) e prefixo técnico no modelo (`TabFatVendas`).
2. Chaves e colunas técnicas ocultas?
3. Chave substituta inteira nos relacionamentos fato-dimensão?
4. Tabela monolítica usada em várias páginas com fan-out? Recomende estrela.
5. Campos geográficos com Categoria de Dados?
6. Descritores com sumarização numérica? Troque para "Não resumir".
7. Tipo de segmentação compatível com o tipo de dado (Matriz 1)?
8. Prefixo técnico exposto em objeto visível?
9. Medidas com o nome de negócio mais curto, sem "Total", contagem com `#`,
   comparativo no formato `Faturado (AV)`, `(AA)`, `(Δ)`, `(Δ%)`, `(Δi)`?
10. Sem especificação? Recomende montar um Canvas retroativo, ao menos para handoff.
