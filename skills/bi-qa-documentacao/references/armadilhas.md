# Armadilhas: sintoma, causa e correção

Abra quando o Desktop, o motor ou o serviço devolver um erro sem explicação, ou um número estranho sem erro nenhum.
Tudo aqui foi visto em relatórios de verdade em dez/2026, salvo quando a linha cita a documentação.

## No serviço, depois de publicar

| Sintoma | Causa | Correção |
|---|---|---|
| Atualizar no Desktop funciona; no serviço, pede gateway | Caminho deste computador ou `Web.BrowserContents` (abre um navegador, que o serviço não tem) | Fonte na nuvem; página da web lida antes e gravada em arquivo. `conferir_fontes.py` acusa o caminho local |
| A atualização agendada falha, e no Desktop tudo funciona | Nenhuma consulta lê de fora: os dados estão dentro do próprio arquivo | Dados no SharePoint ou OneDrive da empresa, ou não agendar; `conferir_fontes.py` acusa |
| Depois de publicar uma versão nova, a atualização falha e a agenda aparece desligada | O modelo ganhou uma fonte, que entra sem credencial | A pessoa entra com a credencial, religa a agenda e atualiza uma vez (`depois-de-publicar.md`, seção 4) |
| Serviço recusa a atualização por "fonte de dados dinâmica" | O endereço de `Web.Contents` é montado em tempo de execução (argumento de função, coluna) | Endereço base fixo no primeiro argumento e o resto em `RelativePath` e `Query` ([documentação](https://learn.microsoft.com/power-bi/connect-data/refresh-data#refresh-and-dynamic-data-sources)) |
| Filtro por `"TRUE"` para de achar linhas depois da atualização | Coluna de verdadeiro ou falso sem tipo: o serviço a converte em -1 e 0 ([documentação](https://learn.microsoft.com/power-bi/connect-data/refresh-troubleshooting-refresh-scenarios)) | Declare o tipo no Power Query (`type logical` ou texto) antes de usar |
| Logo após publicar, visual diz que não reconhece um campo novo | O serviço ainda usa o modelo anterior por alguns minutos | Espere e recarregue antes de mexer no arquivo |
| "(Em branco)" na lista de um filtro | A dimensão perdeu linhas (corte em hoje, filtro) e a tabela ligada a ela ainda as cita | Mesmo corte nas duas; `conferir_relacoes.py --filtros` |
| Relatório que lê uma página da web ao vivo quebra sozinho | O site mudou o desenho ou bloqueou a leitura | Grave a coleta em arquivo, com a data; leia antes os termos de uso do site |

## Ao abrir ou editar por arquivo

| Sintoma | Causa | Correção |
|---|---|---|
| Desktop recusa a medida com formato dinâmico | `formatStringDefinition` antes de outras propriedades | Deixe-o como a **última** propriedade da medida |
| O sufixo de pontos percentuais sai trocado ou some | Letras soltas no formato | Entre aspas: `0.00" p.p."` |
| O projeto não abre, e o TMDL parece certo | Medida e coluna da mesma tabela com o mesmo nome (maiúsculas não contam) | Renomeie a medida; `checar_medidas.py` acusa |
| O projeto não abre depois de uma edição em lote | Um erro de TMDL em qualquer arquivo derruba todos | Valide com `validar_tmdl.ps1` antes de abrir o Desktop |
| O menu de páginas aparece e não responde | `layout.orientation` gravada em texto (`'Horizontal'`) | Número (`0D`, `1D`, `2D`) ou nenhuma; a auditoria acusa |
| O menu abre a página errada | Falta `showHiddenPages false`: as ocultas contam | Grave em toda página; a auditoria acusa |

## Na tela

| Sintoma | Causa | Correção |
|---|---|---|
| A linha de total quebra em duas | A largura da coluna foi medida pelas linhas; o total é mais comprido e ainda sai em negrito | Meça `columnWidth` pelo **total**, com o sinal e os pontos ("+12.324.957"), e confira na captura |
| Números pequenos difíceis de ler, com um desenho por trás | Fundo do quadro transparente sobre a arte do Background Builder | Fundo branco com `transparency 0D` em gráfico ou tabela de muitos números |
| O zero aparece como "000" | Vírgula usada como decimal no formato (`0,00`): o motor a lê como separador de milhar | `0.00`; `checar_medidas.py` acusa |
| Um número solto no lugar do título | Título ligado a uma medida de número | Texto fixo ou medida de seleção; a auditoria acusa |
| Dias da semana em ordem alfabética | Texto sem coluna de ordem | `sortByColumn` com o número do dia; a auditoria acusa dia e mês. Faixa, porte e etapa: olhe na captura |
| O subtítulo termina em "…" | Os botões de ação do quadro ocupam o canto direito dele | Subtítulo curto; confira na largura real |
| O passeio diz que os cartões mudam com o clique, e eles não mudam | As medidas do cartão ignoram o campo clicado (`REMOVEFILTERS`, ano fixo) | Ajuste o texto daquele passo na ficha (`passeio-guiado.md`) |

## Números e DAX

| Sintoma | Causa | Correção |
|---|---|---|
| "Dias até" aparece como data | Data menos data continua com tipo de data | `INT ( [Data] - vHoje )` |
| Tabela cheia de linhas com zero | Medida terminada em `+ 0` cria linha para todo item | `+ 0` só em cartão e em cena; em tabela, deixe vazio |
| Filtro da fato não reduz a dimensão | `CALCULATETABLE ( VALUES ( 'Dimensão'[X] ), 'Fato'… )`: o filtro não sobe da fato para a dimensão | `SUMMARIZE ( 'Fato', 'Dimensão'[X] )` ou `CROSSFILTER` só naquela medida |
| A diferença não bate com os dois valores ao lado | Conta feita com valores não arredondados e mostrados arredondados | Subtraia os arredondados quando o leitor vê os dois |
| Cartão e gráfico vizinhos discordam | Um obedece ao período e o outro não | Mesmo recorte nos dois, ou diga a diferença no título |

## Mapa do Azure

| Sintoma | Causa | Correção |
|---|---|---|
| Pontos no lugar errado ou um só ponto | Latitude e longitude sem agregação | As duas como **medidas** em X e Y |
| A cor deixa de seguir a legenda | Coluna de agrupamento em Dicas de ferramenta toma o lugar da Série | Em Dicas, só medidas |
