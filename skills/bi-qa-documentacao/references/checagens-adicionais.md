# Checagens baratas adicionais (acrescentar à camada 3 do QA)

Complementam as sete checagens de `tmdl-pbir/references/edicao-por-script-e-desktop.md`.
Todas pegaram problema real em quatro projetos e rodam em segundos contra a
pasta do relatório.

| # | Checagem | O que acusa |
|---|---|---|
| 8 | Cartão numérico sem `labelDisplayUnits 1D` por medida | "mil/mi" no cartão |
| 9 | Eixo de valor, rótulo, rosca (**objeto `value`**), medidor ou árvore sem a unidade Nenhum | "mil/mi" no centro da rosca, no eixo, nos rótulos |
| 10 | Segmentação sem `background.show = false` ou `border.show = false` | Fundo ou borda por herança, principalmente na de data |
| 11 | `pageNavigator` fora das células do PNG do menu (x e largura) | Cliques deslocados em relação aos rótulos |
| 12 | `pageOrder` diferente da ordem do menu da ficha | Menu e páginas em ordem diferente |
| 13 | Objeto do modelo sem `///`; tabela `Dicionário` (grupo Internas) ausente ou com menos linhas que o modelo | Dicionário vazio ou desatualizado |
| 14 | Dica sem cartão único, sem rodapé de drillthrough quando tem Detalhe irmão (ou com rodapé sem ter), ou com `tabOrder` fora de cartão → gráfico → rodapé | Dica fora do padrão |
| 15 | Texto alternativo ausente, em outro idioma, ou citando nome técnico de medida ou campo | Acessibilidade |
| 16 | Referência a campo do modelo antigo no `.Report`: `grep -r '"Entity": "<prefixo antigo>'` (ex.: `"Entity": "Tab` depois de migrar para nomes de negócio na 2.0.0) deve dar **0** | `filterConfig` de visual com campo que não existe mais (fica pendurado, sem erro) e regra de cor condicional apontando para medida inexistente (código morto) |
| 17 | Qualquer `labelDisplayUnits`, `valueDisplayUnits` ou `dataLabelDisplayUnits` com valor diferente de `1D`, **em qualquer visual** | Visual com "mil/mi" que escapou das checagens 8 e 9 |
| 18 | Visual R ou Python: `grep -rlE '"visualType": "(scriptVisual|pythonVisual)"' <pasta>.Report` deve dar **0** | Visual que para de renderizar com a aposentadoria dos visuais R e Python (maio de 2027) |
| 19 | Segmentação de data em `RelativeDatePicker` sem `general.filter` (`DateSpan`) ou sem `dateRangeText` e `relativeText` em 12 | Segmentação que abre sem recorte ou com fonte fora do padrão; costuma estar certa só na primeira página |
| 20 | Segmentação de texto sem `selfFilterEnabled true` (Pesquisar) ou sem `dropdown.accentBarShow false` | Barra de destaque e falta de busca em todas as páginas |
| 21 | Gráfico ou matriz com eixo de tempo (Calendário, **Tempo de Casa**) sem decisão registrada sobre a segmentação de data (`page.json › visualInteractions`) | Coluna por Ano com um ano só, matriz "ano a ano" com um ano, área por Tempo de Casa esvaziada; ver `powerbi-visuais/references/eixo-temporal-e-interacoes.md` |
| 22 | Cartão largo de Grandes Números com altura ≠ 160 (sem etiquetas de referência) ou 240 (com), sem ícones, com ícone fora de ~53 px, sem `paddingUniform 10L`, ou com `spaceAboveDivider` ≠ 4 quando há referência | Rótulo colado ou cortado, ícone batendo na margem, altura heterogênea entre páginas |
| 23 | Qualquer coordenada de visual fora da grade de 8 px (x, y, largura, altura; exceto Dica e cartão sobre balão de arte) | Redistribuição que deixou 1 ou 2 px de sobra |
| 24 | DAX com tabela sem aspas simples, **inclusive sem colchete** (`COUNTROWS(Tab)`, `ALL(Tab)`), e `VAR` com `Δ` ou símbolo no nome | "Token inválido" ao abrir; regra da casa descumprida |
| 25 | Tema **registrado** ausente ou diferente do `Tema.json` da Ficha (`dataColors`, fontes, `visualStyles`) | Cores e tamanhos que não combinam com os nichos do fundo |
| 26 | Gráfico com `title` ou `subTitle` próprio (exceto título por medida em Dica): perguntar ao autor | Títulos escritos por script que o autor teve de redefinir |
| 27 | Dica sem cartão com título por medida, com mais de um cartão, ou de até 320 px com eixo de tempo | Dica só com gráfico, com rolagem lateral |
| 28 | Botão Voltar sem `background.show` e `border.show` em `false` | Moldura sobre o botão desenhado no fundo |
| 28b | Qualquer `actionButton` sem `visualLink` ligado e com `type` (`'Back'`, `'PageNavigation'`, `'Bookmark'`…), inclusive o botão sobre o Voltar desenhado no fundo do Detalhe | Botão que parece certo e não faz nada |
| 28c | Dicionário da Sobre com botões de ação ligados, com fundo ou borda do contêiner, ou sem preenchimento 8 nos quatro lados; caixa de texto com `horizontalTextAlignment` fora de `left`, `center`, `right`, `justify` (o Desktop ignora `Center`) | Dicionário cola na borda do cartão; Versão e Data ficam à esquerda |
| 29 | Medidas concentradas em tabela só de medidas (`checar_medidas.py`) | Contraria a orientação de distribuir as medidas pelas tabelas |
| 30 | Cena em SVG por medida sem `ImageUrl`, com `#` ou `%` sem escape, vírgula decimal a conferir ou visual sem texto alternativo (`checar_svg.py`) | Imagem que quebra em silêncio, sobretudo em pt-BR, ou que o leitor de tela não descreve |
| 31 | Script `.tmdl` avulso (pasta de scripts do projeto) diferente do PBIP: compare medidas, partições e fontes | Reaplicar o script desfaz mudança feita no modelo |
| 32 | Planilha, PDF ou exportação com dado pessoal, remuneração ou valor interno versionada (na árvore: `git ls-files`; no histórico, inclusive o já apagado: `git log --all --name-only --format= -- ':(icase)*.xls*' ':(icase)*.csv' ':(icase)*.pdf'`) | Dado sensível no histórico do Git; apagar o arquivo não limpa o histórico |
| 33 | Período gravado em segmentação ou filtro (ex.: ano fiscal `AA-AA`: `grep -rnE "'[0-9]{2}-[0-9]{2}'" <pasta>.Report`) que vai sair da janela de dados | Relatório que abre no ano antigo e, depois, vazio |
| 34 | Cartão largo de Grandes Números com subtítulo escrito | Frase encaixada num espaço que o padrão não tem |
| 35 | Dicionário da Sobre fora do lugar que `posicionar_dicionario.py` calcula pelo fundo em uso, com colunas mais largas que a tabela ou com título próprio (`auditar_visuais.py`) | Vão entre o título e a tabela, tabela por cima do desenho ou rolagem lateral |
| 36 | Cartão de Dica sem `maxTiles` igual ao número de medidas ou sem colunas × linhas que as comportem, ou fora da disposição em Grade (`orientation 0D`) | Indicadores com rolagem ou desalinhados |
| 37 | `(Δ%)` com formato diferente de `#,0.00%;(#,0.00%);#,0.00%` (`checar_medidas.py`) | Variação fora do padrão da casa |
| 38 | Família `(AV)`/`(AA)`/`(Δ…)` fora da pasta `<base> Δ` (`checar_medidas.py`) | Comparativo espalhado no painel Dados |
| 39 | `formatString` ou `FORMAT` com **uma** casa decimal fora de percentual, pp e valor abreviado em mil, mi ou bi (`checar_medidas.py`) | "US$ 3,9" ou "4,4 dias" na tela |
| 40 | Medida visível sem `formatString` nem formato dinâmico; texto leva `@` (`checar_medidas.py`) | Erro de severidade 3 no BPA (6.1), que barra o pipeline |
| 41 | Visual com mais de 6 campos, como [decidir] (`auditar_visuais.py`, regra 7.8) | Leitura pesada e consulta mais cara |
| 42 | Tema base fora do Fluent 2; edição mais antiga que a do Desktop como [decidir] (`aplicar_tema_base.py` corrige) | Bolinha em Personalizar tema e tamanhos de fonte fora do padrão |
| 43 | Letra fora de aspas em formato numérico, como `US$ #,0` (`checar_medidas.py`) | O cartão mostra `U%s$ #,0` |
| 44 | Filtro de Detalhe salvo com item escolhido, como [decidir] | Quem abre a página direto vê esse item |
| 45 | Objeto além do padrão em Início ou Sobre, como [decidir] | O autor precisa pedir a retirada |
| 46 | Arquivo com acento no nome em `StaticResources` (`auditar_visuais.py`; o tema é renomeado por `aplicar_tema_base.py`) | O Publicar e o Salvar como .pbix falham |
| 47 | `cardVisual` com título sem recuo do contêiner, tela de fundo, fronteira ou `cellPadding 16` (`auditar_visuais.py`) | Título colado na borda e blocos apertados |
| 48 | Erros do `checar_svg.py` dentro da auditoria do relatório: `%` ou `#` cru e falta de `ImageUrl` | Desenho preto ou em branco, sem erro |
| 49 | Cores repetidas nas 8 primeiras posições do tema, como [decidir] | Duas séries com a mesma cor |
| 50 | Vão entre visuais vizinhos diferente de 16 (`auditar_visuais.py`, como [decidir]; ignora cabeçalho, segmentações, botões, caixas de texto, Dica e Início/Sobre) | Grade de 8 certa com blocos colados ou soltos |
| 51 | `%` montado com `UNICHAR(37)` no SVG sem `& "25"` (`checar_svg.py`) | Desenho quase todo preto no Desktop, sem erro na conferência |
| 52 | `.pbip` sem `$schema` pbipProperties, `version.json` sem `$schema` versionMetadata ou tema sem `visual`, `report` e `page` em `reportVersionAtImport` (`auditar_visuais.py`, só em projeto de verdade) | O Power BI Desktop recusa abrir o projeto |
| 53 | `pages.json` sem `landingPageName` (`auditar_visuais.py`; `activePageName` pode ser outra página) | O relatório abre na última aba e não no Início |
| 54 | Tabela de datas no modo clássico sem `dataCategory: Time` ou sem coluna com `isKey` (`auditar_visuais.py`; calendário do modelo novo não entra) | Inteligência de tempo sem tabela de datas marcada |
| 55 | Página de análise sem cena SVG por medida, como [decidir] (`auditar_visuais.py`; Início, Sobre e Dica ficam de fora) | Página só com gráficos nativos |
| 56 | Modelo sem `definition.pbism`, parâmetro em `expressions.tmdl` sem `meta [IsParameterQuery=true...]` ou cultura sem `contentType: json` (`auditar_visuais.py`, só em projeto de verdade) | O Desktop recusa abrir o projeto |
| 57 | `page.json` do Detalhe com `pageBinding` sem `name`, `boundFilter` que não é o `name` de um filtro ou `expression` em `filterConfig.filters` (`auditar_visuais.py`) | O Desktop recusa o `page.json` |
| 58 | Fundo de página apontando para imagem não registrada no `report.json` ou sem o arquivo (`auditar_visuais.py`) | A página abre sem fundo, sem erro nenhum |
| 59 | Cartão no nicho de atualização com medida de data que não é `Última Atualização` (`auditar_visuais.py`) | Data com hora, errada ou cortada |
| 60 | Mais de um cartão largo na página (`auditar_visuais.py`, [decidir]; pendência com `--novo`) | Indicadores fora do cartão de Grandes Números |
| 61 | Calendário clássico em modelo 1702+ sem calendário aprimorado (`auditar_visuais.py`, [decidir]) | Modo mais capaz não tentado |
| 62 | Tabela do dicionário da Sobre com nome diferente de `Dicionário`; o nicho é conferido mesmo assim (`auditar_visuais.py`) | O `conferir_dicionario.py` não a confere e o dicionário envelhece |
| 63 | Detalhe cujo campo não está em nenhum visual das páginas principais (`auditar_visuais.py`; segmentação não conta, nível de hierarquia e parâmetro de campo contam) | Matriz só com a imagem do item: o botão direito não oferecia o Detalhe |
| 64 | Página de Dica que nenhum visual usa, ou Dica escolhida em tabela ou matriz sem `show: true` (`auditar_visuais.py`) | Dica pronta que nunca aparecia ao parar o mouse |
| 65 | Pizza ou rosca sem rótulo de categoria e percentual, ou com legenda (`auditar_visuais.py`) | O leitor vai e volta entre a cor e a legenda |
| 66 | Eixo só com o mês numa página que abre no último 1 ano (`auditar_visuais.py`, [decidir]; ano no eixo, na legenda ou nas linhas passa) | Dezembro de dois anos somado na mesma coluna |
| 67 | Margem interna do cartão no nicho da data, com qualquer nome de medida (`auditar_visuais.py`, [decidir]) | A data publicada terminou em "…" |
| 69 | Tamanho da letra e centralização do cartão da data, com qualquer nome de medida (`auditar_visuais.py`) | A data mudava de tamanho de um relatório para o outro |
| 68 | "Hoje" por `DateTime.LocalNow` ou `Date.From` sem `RemoveZone` (`conferir_fontes.py`) | Dados de amanhã no relatório publicado à noite |
| 70 | Vírgula entre zeros no `formatString` ou no `FORMAT`, como `0,00` (`checar_medidas.py`) | O zero aparece como "000" |
| 71 | Medida com o nome de uma coluna da mesma tabela (`checar_medidas.py`) | O Desktop não abre o projeto |
| 72 | Título ou subtítulo ligado a uma medida de número (`auditar_visuais.py`; na Dica, a pergunta própria continua) | Um número solto no lugar do nome |
| 73 | Dia da semana ou mês em texto, sem `sortByColumn`, em eixo, matriz ou segmentação (`auditar_visuais.py`; passa se o visual é ordenado por outro campo) | Abril aparece antes de janeiro |

## Ordem sugerida
Bindings (camada 3) → Tabular Editor 2 carregando a pasta TMDL → checagens 1 a 33
(as que se aplicam ao projeto) → BPA. As checagens 8 a 10 e 15 são idempotentes: o mesmo script que audita
também corrige.

## Como rodar as checagens 16, 17 e 18
- **16:** `grep -rn '"Entity": "Tab' <pasta>.Report` (troque `Tab` pelo prefixo das
  tabelas do modelo antigo). Qualquer linha é pendência. Confira também
  `filterConfig` e as regras de formatação condicional dos visuais.
- **17:** o Desktop grava o valor algumas linhas abaixo da chave; use
  `grep -rn -A6 'DisplayUnits' --include=visual.json <pasta>.Report` e procure o
  `Literal.Value` diferente de `'1D'`, ou percorra o JSON por script. Se o autor
  quis uma unidade de propósito (ex.: milhões num KPI), registre a exceção em vez
  de corrigir. Foi o que teria evitado o erro nos 6 visuais de uma página de
  Custos. [relato do autor]
- **18:** cada arquivo listado é um visual a refazer com visual nativo, visual
  por medida DAX (SVG) ou visual personalizado certificado (skill `powerbi-visuais`).

## Rodar as checagens de visuais de uma vez
`scripts/auditar_visuais.py "<Projeto>.Report/definition" --tema "<Builder>/<H1> - Tema.json"`
cobre as checagens 8, 9, 10, 15 (texto alternativo ausente), 17, 18, 19 a 23, 25 a 28, 34 a 36, e
lista as perguntas de design ("[decidir]": eixo de tempo, gauge, pizza, tabela sem
título). Cada `[decidir]` vira uma pergunta à pessoa: no idioma dela, com o termo técnico
explicado, o que ela vê na tela em cada opção e uma recomendação sua; uma por vez, nunca a lista crua.
Saída 1 se houver pendência fixa. A 24 (DAX) e as demais seguem pelo
`tmdl_parser.py`.

## Medidas fora de lugar (checagem 29)
`scripts/checar_medidas.py "<Projeto>.SemanticModel/definition"` acusa a tabela só de medidas.
Para migrar, escreva um mapa `{ "medidas": {...}, "pastas": {...} }` e rode
`scripts/mover_medidas.py <modelo> <relatório> mapa.json` (ensaio) e depois com `--aplicar`:
move o bloco TMDL com o mesmo `lineageTag`, troca `Entity`, `queryRef`, seletores e filtros no
relatório e **exclui a tabela que ficar vazia** (arquivo, `ref table` e `PBI_QueryOrder`): sem
coluna e sem medida, o Desktop avisa "Esta consulta não tem nenhuma coluna com os tipos de dados
com suporte" e desabilita o carregamento. Se a tabela de destino tem uma **coluna com o nome da
medida**, o script lista os casos e não grava: o Desktop recusa abrir o projeto. Mude o destino ou
o nome. O script não confere conflito de nome entre medida e hierarquia. Backup antes; confira os bindings, abra, atualize e salve.
Descrições (`///`) que citem a tabela excluída não são reescritas: revise depois.
Migrar projeto existente só com aprovação do autor.

**Verificação**, sempre em cópia de projeto; o script mudou depois do primeiro teste:

- **2.5.0:** modelo carregado no Tabular Editor 2 e bindings conferidos; no Power BI Desktop, o
  projeto abriu, atualizou, mostrou os mesmos valores, foi salvo e reabriu sem erro.
- **2.12.3**, com a recusa de coluna de mesmo nome e os destinos ajustados: a cópia movida abriu
  em um Desktop 2.160 e as 93 medidas foram avaliadas sem erro, sem filtro. **Não testados**
  nessa versão: salvar e reabrir, e comparar os valores com o original.

## Cena em SVG por medida (checagem 30)
`scripts/checar_svg.py "<Projeto>.SemanticModel/definition" "<Projeto>.Report/definition"`

| Código | Nível | Quando |
|---|---|---|
| `sem-imageurl` | erro | a medida devolve `data:image/svg+xml` e não tem `dataCategory: ImageUrl` |
| `cerquilha` | erro | `#` de cor ou `url(#` sem virar `%23` |
| `porcento` | erro | `%` sem virar `%25` (`UNICHAR(37)` conta como `%`; `UNICHAR(37) & "25"` é o escape), inclusive o que vem de `FORMAT(x, "0%")` |
| `virgula` | conferir | `FORMAT` com casas decimais sem `SUBSTITUTE(..., ",", ".")` nem `"en-US"` |
| `sem-alt` | erro | visual que usa a medida sem texto alternativo |

Entram também as medidas que chamam função DAX que desenha SVG (`functions.tmdl`) ou a
`DaxLib.SVG.*`; o corpo das funções próprias é conferido, o das bibliotecas `DaxLib.*` não.
HTML com `<svg>` embutido, sem data URI, fica de fora. Um `SUBSTITUTE` só isenta o texto que
passa por ele.

Sem a pasta do relatório, o texto alternativo não é conferido. Número convertido em texto
sem `FORMAT` não é detectado: abra o relatório em pt-BR.

## Regra de manutenção
Toda checagem nova nasce de um erro que escapou: registre aqui a causa, o
arquivo e o objeto afetado, para que a próxima auditoria o encontre sozinha.

## Cores de série repetidas no tema
Causa que escapou: destaque (accent) igual ao navy no Builder deixa
`dataColors[0] == dataColors[2]`, e duas séries saem com a **mesma cor** sem
nenhum erro. Confira no tema registrado se há cores iguais entre as primeiras
posições usadas e, nos gráficos com legenda, na captura de tela. Correção sem mexer
no tema: `dataPoint` por valor, com `selector.data[0].scopeId` comparando a coluna
da série ao valor e `fill` em `ThemeDataColor`.

## Cabeçalho de tabela com o nome técnico da coluna
`auditar_visuais.py` pergunta ([decidir]) quando uma coluna entra numa tabela ou matriz **sem
`displayName`** e (a) o nome dela tem parênteses, ou (b) outra tabela ou matriz a chama por outro nome.
Sem `displayName` o cabeçalho mostra o nome técnico (ex.: "Categoria (Clássica)"), diferente das outras
telas. Correção: `displayName` e `nativeQueryRef` na projeção, como nos cartões (`powerbi-visuais`,
`references/cartoes-e-titulos.md`). **[verificado: dez/2026]**
| 58 | Menu de páginas sem `showHiddenPages false` ou com `layout.orientation` em texto (`auditar_visuais.py`) | O menu abre a página errada ou não responde ao clique |
| 59 | Botão Aplicar com a dica de Limpar, ou o contrário (`auditar_visuais.py`) | O leitor, e o leitor de tela, recebem a instrução trocada |

## O que a auditoria por arquivo não vê
Corte de texto, rolagem dentro do visual, nível escondido de uma árvore estreita e
sobreposição de cor passam com **0 pendências**. Capture as páginas com
`scripts/capturar_relatorio.ps1` (Dica e Detalhe inclusive) e olhe cada uma antes de dar por pronta.
Menu, filtros, Limpar, passeio, Dica e Detalhe só se provam com o mouse: `scripts/testar_publicado.py`, depois de publicar.
