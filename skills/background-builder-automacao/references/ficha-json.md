# Ficha Técnica: contrato do JSON

Conferido no código do Background Builder 1.032 (nov/2026). O Builder lê o
**último** bloco ` ```json ` do `.md` que for JSON válido. Campo inválido é
descartado; texto longo demais é cortado. Crase dentro do JSON vai como
```.

## Exemplo mínimo

```json
{
  "h1": "Análise de Vendas",
  "h2": "onde crescer em 2027",
  "tagline": "Receita, margem e clientes em uma leitura",
  "theme": "vendas",
  "bodyPages": ["Visão Geral", "Clientes", "Produtos"],
  "filters": ["Data", "Região", "UF", "Vendedor", "Categoria", "Canal"],
  "filterCategoryOverrides": {
    "Data": "when", "Região": "where", "UF": "where",
    "Vendedor": "who", "Categoria": "what", "Canal": "how"
  },
  "filterWidthOverrides": { "Região": "half", "UF": "half", "Vendedor": "full", "Categoria": "full", "Canal": "full" },
  "use5W2HGrouping": true,
  "filterAutoApply": true,
  "dataSources": "ERP de vendas\nCadastro de clientes",
  "idealizacao": "Diretoria Comercial",
  "especificacaoNegocio": "Gerência de Vendas; Controladoria",
  "realizacao": "Time de Dados & BI"
}
```

Este exemplo foi carregado e exportado no Builder publicado: 7 páginas, todas
aprovadas na verificação de pixels.

## Campos

| Campo | Tipo | Limite / valores | Observação |
|---|---|---|---|
| `h1` | texto | 200 | Obrigatório para o script |
| `h2` | texto | 200 | `""` = sem H2 |
| `tagline` | texto | 300 | Hero da página Início |
| `theme` | chave | lista abaixo | Define accent e ilustrações |
| `bodyPages` | lista de textos | 24 itens × 120 | Ordem = menu |
| `filters` | lista de textos | 40 itens × 120 | Painel lateral |
| `filterCategoryOverrides` | `{ filtro: categoria }` | `when` `where` `who` `what` `how` `howMuch` `why` | Quando, Onde, Quem, O quê, Como, Quanto, Por quê |
| `filterWidthOverrides` | `{ filtro: encaixe }` | `full` `half` `third` | Ignorado em filtro de data/período (sempre `full`) |
| `use5W2HGrouping` | booleano | padrão `true` | Agrupa o painel por 5W2H |
| `filterAutoApply` | booleano | padrão `true` | `false` = botões Aplicar + Limpar |
| `dicaSizes` | lista | `single` `multi` `mini` (até 3) | Ausente = `multi` (400×304) |
| `dataSources` | texto | 4000 | Uma fonte por linha (`\n`). O cartão mostra **3 linhas** na tela (fonte com mais de uns 50 caracteres ocupa duas) e corta o resto com "…" [Builder 1.036]; o exportador avisa em `avisos` |
| `avisoLegal` | texto | 1200 | **Opcional, Builder 1.036 ou mais novo.** Aviso Legal da Sobre; ausente ou igual ao padrão = texto padrão do idioma. Ver "Aviso Legal" abaixo |
| `dadosFixos` | booleano | só `true` vale | **Opcional, Builder 1.044 ou mais novo.** Dados que não mudam depois de publicar (ou mudam uma vez por ano): fundos sem o ícone e o espaço da última atualização, script sem a tabela `Atualização`. Ausente = atualizável |
| `feitoCom`, `feitoComLink` | texto | 200 e 40 | **Opcionais, Builder 1.043 ou mais novo.** Bloco "Feito com" da Sobre (`**negrito**` no nome das ferramentas) e o convite sob ele. O bloco muda as posições da Sobre: leia o `layout.json` |
| `idealizacao`, `especificacaoNegocio`, `realizacao` | texto | 300 | Página Sobre, cartão Equipe Técnica: **nomes** dos idealizadores, dos especificadores de negócio e dos realizadores. Até o Builder 1.033, `especificacaoNegocio` aceitava 4000 caracteres de descrição; a partir da 1.034, nomes, cortados em 300 |
| `pageBackground` | chave | `paper` `white` `ice` `lightgray` `tint` `charcoal` `slate` `navy` `darktint` | Ausente = `paper` |
| `customAccent`, `customNavy` | `#RRGGBB` | | Marca do cliente. Use cores **diferentes**: iguais, a 1ª e a 3ª cor do tema coincidem e duas séries saem iguais |
| `customDataColors` | lista de 8 | `""` ou `#RRGGBB` | Posições 0 e 2 sempre `""` |
| `customGood`, `customNeutral`, `customBad`, `customMaximum`, `customCenter`, `customMinimum` | `#RRGGBB` | | Sentimento e escala divergente |
| `customSlot` | `#RRGGBB` | | Cor dos nichos, só nos PNGs |
| `headerIcon` | `data:image/...` | | Ícone quadrado do cabeçalho |

**Só de saída** (o Builder ignora ao abrir; o script remove): `_appVersion`,
`resolvedPalette`, `filtrosForaDoPainel`.

## Aviso Legal

Conferido no Builder 1.036 (só este campo; o restante do contrato segue o conferido na 1.032, e a versão do
contrato continua 1.028).

- **Só grave `avisoLegal` quando a pessoa pedir um aviso diferente do padrão.** Se o padrão claramente não
  combinar com o relatório (ele fala em pagamentos e remunerações), **avise** e pergunte; não altere por conta
  própria. Texto legal é aprovado pela pessoa ou pelo jurídico do cliente.
- **Dados fictícios, públicos ou de cliente:** o padrão não diz isso. Proponha à pessoa um texto que declare a
  natureza dos dados (por exemplo, que são fictícios e sem relação com empresas reais) e deixe-a aprovar ou
  trocar; a auditoria pergunta quando o projeto fala em dados fictícios e a Ficha não tem `avisoLegal`.
- `**` sempre em par e dentro do mesmo parágrafo: sem par, a Sobre mostra os asteriscos (a auditoria acusa).
- Linha em branco separa parágrafos; `**texto**` fica em negrito. O texto vale como escrito, sem tradução.
- O cartão mostra até **6 linhas** e corta o resto com "…", mesmo dentro dos 1200 caracteres. O exportador não
  informa o corte: **abra o PNG da Sobre** depois de exportar.
- O mesmo vale para `feitoCom` (1.043) e `dadosFixos` (1.044): num Builder mais antigo o fundo sai com o espaço da data e nada
  avisa. Confira `versaoBuilder` e abra um PNG.
- Builder anterior à 1.036 descarta o campo sem avisar: confira `versaoBuilder` na saída do exportador.
- Ficha que já traz `avisoLegal` mantém o campo ao editar; não o apague sem a pessoa pedir.

### Como escrever o texto (três parágrafos, como o padrão)

O padrão tem **três parágrafos**, cada um com uma finalidade, e o texto próprio mantém a estrutura (`auditar_visuais.py`
reprova outra forma). Só muda a **natureza dos dados**.

| Parágrafo | Finalidade | Risco que evita |
|---|---|---|
| 1 | Finalidade do relatório e confiabilidade dos dados: caráter informativo e gerencial; pode haver erros, omissões e divergências, na origem e no tratamento; os resultados podem mudar | tomar os dados como absolutos e definitivos |
| 2 | Limitação financeira e oficial: **a primeira frase vai em negrito** (`**...**`); os valores são referência, não são informação oficial nem promessa de pagamento e não substituem registros oficiais | usar o relatório como base isolada de cobrança ou reivindicação |
| 3 | Validação e responsabilidade: confirmar com a área responsável e nas fontes oficiais antes de decidir; o uso fora do previsto ou sem validação é do usuário | responsabilizar quem fez e publicou o relatório pelo uso indevido |

Adapte conforme os dados (e proponha o texto à pessoa, que o aprova):

- **Fictícios ou públicos (portfólio):** diga no 1º parágrafo que são fictícios, sem relação com empresas, pessoas ou operações reais, e
  cite a fonte pública quando houver; no 2º, que os valores são **ilustrativos**; no 3º, que não se usa para decisões e que o uso
  fora de demonstração e estudo é do usuário.
- **Reais (BI corporativo):** mantenha o texto padrão e ajuste só o que não combina com o assunto (por exemplo, "pagamentos e
  remunerações" por "vendas, comissões e metas"); o 1º parágrafo cita os sistemas de origem; o jurídico do cliente aprova.

Mantenha perto do tamanho do padrão (uns 750 caracteres cabem em 5 linhas) e **abra o PNG da Sobre** para ver que coube.
Modelo (dados fictícios):

```text
Este relatório destina-se exclusivamente a fins de demonstração e estudo. Os dados são fictícios, criados para portfólio e sem relação com empresas, pessoas ou operações reais. As informações de localidades vêm de fonte pública e estão sujeitas a atualizações e correções na origem e no tratamento.

**Os valores exibidos são apenas ilustrativos.** Não constituem informação oficial, confirmação ou previsão de vendas, receitas, comissões ou ganhos de qualquer natureza, nem substituem documentos e registros oficiais de qualquer empresa.

Não utilize estas informações para decisões financeiras, contratuais ou operacionais. O uso para finalidades diferentes das previstas, como demonstração e estudo, é de responsabilidade do usuário.
```

## Regras de lista

- Itens vazios e repetidos (sem diferenciar maiúsculas e acentos) são removidos.
- Nomes reservados não entram em `bodyPages` nem em `filters`: Início, Sobre,
  Detalhe, Dica (em qualquer idioma).
- As chaves de `filterCategoryOverrides` e `filterWidthOverrides` precisam ter o
  mesmo nome do filtro; overrides de filtro que não está na lista são
  descartados.
- Filtro de **data/período** = nome igual a "Data", "Datas", "Período" ou
  "Períodos" ou começando por um deles seguido de espaço, `-`, `/`, `:` ou `_`
  (também em inglês e espanhol). Sempre largura inteira e mais alto.
- Sem override, o Builder sugere a categoria por um dicionário (Ano e Mês →
  Quando; Região e UF → Onde; Cliente e Vendedor → Quem; Produto e Categoria →
  O quê; Canal → Como; Valor e Idade → Quanto; Campanha → Por quê) e o Encaixe
  (partes de data → 1/3; o resto → 1/1). Filtro fora do dicionário fica sem
  classificação: **sempre** informe a categoria.

## Temas (`theme`)

**A lista viva está no Builder.** Antes de propor o tema, leia-a: `node scripts/exportar-colecao.cjs --listar-temas`
(ou `exportar-colecao.py --listar-temas`) devolve grupos, chaves e nomes de hoje. A tabela abaixo é a da 1.039, para
quando não houver conexão. Tema que o Builder não conhece é ignorado por ele **sem aviso** (a coleção sai com outra
arte); o exportador para e lista os que existem.

| Família (accent) | Chaves |
|---|---|
| Comercial (#FF8C42) | `vendas`, `crm`, `rfm` |
| Finanças (#E8A13D) | `financeiro`, `controladoria`, `credito_cobranca`, `investimentos`, `contabil`, `fiscal-e-tributario`, `bancos` |
| Pessoas (#3FA34D) | `rs`, `dp`, `td`, `endomarketing`, `gestao-de-desempenho`, `remuneracao-e-beneficios`, `diversidade-e-inclusao` |
| Cadeia & Operações (#7B4FC9) | `operacoes`, `compras`, `logistica`, `comex`, `estoque-e-armazenagem` |
| Transporte e Mobilidade (#2A7FB0) | `transporte-de-passageiros`, `aviacao`, `setor-automotivo` |
| Indústria e Energia (#C4622D) | `producao-industrial`, `manutencao`, `energia`, `construcao-civil`, `petroleo-gas-mineracao` |
| Varejo e Serviços (#B8479E) | `varejo`, `e-commerce`, `restaurantes`, `hotelaria-turismo`, `mercado-imobiliario`, `academias-e-esporte`, `beleza-e-estetica` |
| Marketing & Mercado (#D64541) | `marketing_digital`, `nps`, `churn`, `customer-journey` |
| Projetos (#E2B93B) | `pmo`, `kpis`, `visao-executiva` |
| Qualidade (#1B9E8F) | `qa_garantia`, `qa_controle` |
| Governança & ESG (#4C63D2) | `esg` (#2E9E5B), `governanca`, `compliance`, `prevencao-a-fraudes`, `juridico` |
| TI (#1592B8) | `bi` (Governança de Dados), `tco`, `finops`, `service-desk`, `infra-ti`, `ciberseguranca`, `telecomunicacoes` |
| SSMA (#A6447A) | `hse`, `seguranca-trabalho`, `saude-ocupacional`, `meio-ambiente` (#4E9A3B) |
| Saúde (#E85D75) | `hospital` (Hospitais e Clínicas), `planos-de-saude`, `farmacias`, `odontologia` |
| Seguros (#9C45C4) | `sinistros`, `apolices-e-subscricao` |
| Educação (#3D6FE0) | `escolas`, `ensino-superior` |
| Agronegócio (#6B9E2E) | `agricultura`, `pecuaria` |
| Setor Público (#1F7A5C) | `orcamento-publico`, `servicos-ao-cidadao`, `seguranca-publica`, `saneamento` |
| Cidades e Cultura (cor por tema) | `sao-paulo` (São Paulo, #E02D3C), `rio-de-janeiro` (Rio de Janeiro, #1496A6), `carnaval-de-rua` (Carnaval de Rua, #E02585), `festa-junina` (#E8742C), `livros` (#A65A3A), `musica-e-cinema` (#7A52D6) |
| Esportes (cor por tema) | `futebol` (Futebol Masculino, #2E9E4F), `futebol-feminino` (Futebol Feminino, #E3A512), `corridas-de-rua` (Corridas de Rua, #EE6A2C), `volei` (Vôlei, de quadra e de praia, #2F7FD6), `automobilismo` (Automobilismo, #D8302F), `jogos-esportivos` (Jogos Esportivos, várias modalidades, #7A52D6) |
| Datas e Causas (cor por tema) | `volta-as-aulas` (Volta às Aulas, #2E9BD6), `mulheres-na-ciencia` (Mulheres na Ciência, #1FA2B8), `mulheres` (Mulheres, #E0568F), `consumidor` (Consumidor, #E07A2F), `povos-indigenas` (Povos Indígenas, #C4512D), `trabalho-e-emprego` (Trabalho e Emprego, #3B7DD8), `maes` (Mães, #E2647C), `cafe` (Café, #B06A3C), `imigrantes` (Imigrantes, #1F9E8F), `orgulho-lgbtqia` (Orgulho LGBTQIA+, #7B57D6), `homens` (Homens, #2F7FD6), `pais` (Pais, #2C8C99), `pessoas-com-deficiencia` (Pessoas com Deficiência, #4A78E0), `pessoas-idosas` (Pessoas Idosas, #8A63C9), `criancas` (Crianças, #F2A93B), `professores` (Professores, #2F9E62), `pets` (Animais de Estimação, #E38B3A), `consciencia-negra` (Consciência Negra, #C8871E) |
| Campanhas de Conscientização (cor por tema) | `saude-mental` (Saúde Mental (Janeiro Branco), #5FB0B7), `doacao-de-medula` (Leucemia e Doação de Medula (Fevereiro Laranja), #F07F2E), `autismo` (Autismo (Abril Azul), #2C86DD), `transito` (Trânsito (Maio Amarelo), #E8B51F), `doacao-de-sangue` (Doação de Sangue (Junho Vermelho), #D63A3A), `vacinacao` (Vacinação, #27A38B), `hepatites` (Hepatites (Julho Amarelo), #DDA91C), `violencia-contra-a-mulher` (Fim da Violência contra a Mulher (Agosto Lilás), #A77BD6), `amamentacao` (Amamentação (Agosto Dourado), #D4A02A), `valorizacao-da-vida` (Valorização da Vida (Setembro Amarelo), #F0BE2C), `doacao-de-orgaos` (Doação de Órgãos (Setembro Verde), #35A35A), `cancer-de-mama` (Câncer de Mama (Outubro Rosa), #EC6FA5), `cancer-de-prostata` (Câncer de Próstata (Novembro Azul), #2B6FD0), `diabetes` (Diabetes, #3E9BDC), `hiv-aids` (HIV e Aids (Dezembro Vermelho), #CE3540) |

**Datas e campanhas** (`datas`, `campanhas`) servem a relatório ligado ao assunto (saúde, RH, ONG, prefeitura, ação interna) ou à
comunicação do mês. Proponha-os só quando o assunto pedir; em relatório de área, use o tema da área. Campanha de saúde
trata de pessoas: texto respeitoso, sem alarme e sem orientação médica.

A tabela é a do Builder **1.045** (121 temas, 22 grupos). Cópia mais antiga não conhece todos: `--listar-temas` diz o que o
site tem. **Todos** os temas têm página própria na galeria, que tem busca por nome, data, campanha e profissão.

**Todos os temas têm desenho próprio** (cinco por tema, inclusive na página Detalhe). Depois de exportar, abra o PNG da
Início e confira se ele fala do assunto do relatório.

**Futebol:** até o Builder 1.044 `futebol` era um tema só, com o nome Futebol. A chave é a mesma, então a Ficha antiga continua
servindo, mas uma nova exportação troca o desenho da Início: avise a pessoa antes. Para futebol de mulheres use
`futebol-feminino`; academia e atividade física ficam em `academias-e-esporte`.

**Evento esportivo ou de cidade:** os desenhos não trazem escudo, mascote, troféu nem símbolo oficial. Não acrescente esses sinais
sem autorização de quem os detém, e diga na Sobre que o relatório é independente.

**Projeto antigo (1.037 ou anterior) exportado de novo muda de aparência:** os desenhos de todos os temas foram refeitos (menos
São Paulo e Carnaval de Rua) e a cor de destaque mudou em TI (era #5B7A99), Governança, Compliance e ESG (eram
#1B9E8F) e Meio Ambiente (era #A6447A). Avise a pessoa antes; para manter a cor antiga, use `customAccent`. Aplique
sempre os PNGs **e** o `Tema.json` da mesma exportação. Tema com o desenho pronto tem arte própria na página Detalhe.

Cor de destaque perto da cor de resultado ruim ou bom (vermelho, rosa, magenta, laranja, verde): ícones de uma cor em cinza neutro
(os coloridos de `icones_cena.py` não precisam), e o destaque só na identidade, nunca como sinal de bom ou ruim.

## O que vem no ZIP

`<H1> - Coleção.zip` traz um PNG por página (`<H1> - <Página>.png`),
`<H1> - Tema.json`, `<H1> - Script.TMDL`, `<H1> - Background Builder.md` (a
Ficha, com `filtrosForaDoPainel`), o LEIAME e a pasta `Icones-Estatisticos`
(SVG e PNG).
