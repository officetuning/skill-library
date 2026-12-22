# Dicionário de dados em todo projeto

Regra do autor: **todo projeto tem o dicionário de dados atualizado**. Em quatro
projetos, só dois tinham; os outros dois não tinham a tabela nem as descrições
(95 e 66 objetos sem `///`).

## Obrigatório
- **Toda tabela, coluna e medida com descrição (`///`).** O dicionário é gerado
  das descrições; sem elas, a linha sai vazia.
- **Tabela `Dicionário`** (grupo de consultas Internas, oculta) (estática) com 7 colunas: Tabela, Descrição da
  Tabela, Tipo (Campo, Campo Calculado ou Medida), Campo/Medida, Fórmula DAX (em
  uma linha), Descrição, Tipo de Dados (Text, Integer, Number, Currency, Date, Boolean).
  Na medida, o tipo sai do formato: `@` (ou sem formato) é **Text**, não Integer. Coluna em
  Decimal Fixo sai como Currency, mesmo que guarde dias ou percentual.
  Sem relacionamentos. Campo Calculado = coluna calculada em DAX; Campo = coluna
  que vem da origem ou do Power Query.
- **Visual Tabela no nicho "Dicionário de Dados" da página Sobre**, posicionado **a partir do
  cartão do fundo** (`layout.json` da coleção, slot de `role: "dicionario"`): x = cartão + 8,
  y = cartão + 80 (o título do cartão), largura = cartão − 16, altura = cartão − 88. Cartão em
  (648, 576) 624×400 dá x656, y656, 608×312; cartão em (648, 512) 624×464 dá x656, y592,
  608×376. **Não copie a coordenada de outro projeto:** o cartão muda de altura entre coleções.
  Para a tabela, esta conta vale no lugar do slot `dictionaryTable`, que começa mais abaixo.
  Confira na tela que não sobra vão entre o título do cartão e a tabela. Com texto alternativo e sem título próprio (o
  nicho já tem nome). Mostra 5 colunas, nesta ordem: **Campo/Medida, Tipo de
  Dados, Tipo, Tabela, Descrição**. Descrição da Tabela e Fórmula DAX ficam na
  tabela (para o `.docx` e para consulta), fora do visual. Ordem de tabulação: menu, atualização, tabela, textos.
- **Larguras que cabem no nicho de 608** (só `growToFit` deixa a Descrição fora, com barra
  horizontal): `columnHeaders` com `columnAdjustment 'growToFit'`, `autoSizeColumnWidth false`,
  `wordWrap true`; `columnWidth` por `metadata`: Campo/Medida 150, Tipo de Dados 80, Tipo 66,
  Tabela 68, Descrição 188. Depois de salvar no Desktop, rode a auditoria: em um caso o ajuste
  voltou como `fitToContent`.
- **Regenerar** sempre que tabela, coluna ou medida for criada, renomeada ou
  tiver a descrição alterada. Antes de publicar, rode
  `python scripts/conferir_dicionario.py "<Projeto>.SemanticModel/definition"`: ele decodifica a
  tabela `Dicionário` e acusa linha que falta ou sobra, descrição diferente da `///` e fórmula
  desatualizada. Sai 0 quando confere. [verificado: dez/2026] Num projeto real, campos novos entraram
  com um texto mais curto que a `///` e uma linha antiga guardava a fórmula de uma medida já alterada;
  só a comparação linha a linha mostrou.

## Como gerar
1. Leia o modelo com o parser TMDL (`scripts/tmdl_parser.py`): descrições,
   expressões, `dataType` e `formatString`.
2. Monte as linhas na ordem: fatos (com suas medidas), calendário e demais dimensões, pontes,
   monolíticas, internas e, por último, o próprio dicionário (ele descreve a si
   mesmo; gere em **duas passadas**: crie o arquivo, releia o modelo, grave as
   linhas).
3. Serialize como JSON, comprima em **deflate puro** (em Python, `zlib.compressobj(9, zlib.DEFLATED, -15)`; zlib e gzip
   o Python lê, mas o Power Query recusa com `DataFormat.Error`) e grave em base64 no M:
   `Table.FromRows(Json.Document(Binary.Decompress(Binary.FromText("…",
   BinaryEncoding.Base64), Compression.Deflate)), type table [...])`, com
   renomeação para os nomes em português.
4. Registre `ref table Dicionário` no `model.tmdl`, e a tabela em
   `PBI_QueryOrder` (grupo de consulta Internas).

## Armadilhas
- **Descrever sem olhar os dados.** No Vendas supus SKU, CNPJ e tamanhos PP/GG;
  a planilha tinha 179 códigos de produto, CPF e tamanhos EP a EG. Antes de
  escrever a descrição, **conte os valores distintos e leia alguns exemplos da
  fonte** (campanhas Contínua/Sazonal, categorias Padrão/Bronze/Prata/Ouro).
- **Regenerar o dicionário** (script `tmdl_parser.py` → linhas → JSON → deflate →
  base64 no M) **sempre que o modelo muda**, inclusive ao criar medida de
  storytelling. Num modelo de 4 tabelas foram 142, depois 146 linhas.
- **Ordem no visual:** sem coluna de ordem, a tabela do dicionário sai em ordem
  alfabética de Campo/Medida; para a ordem do modelo (fato, calendário, demais)
  acrescente uma coluna de ordem oculta.
- **Tipo de dado de coluna calculada sem `dataType`:** o parser devolve vazio e
  o tipo cai em Text. Infira: nome terminado em "#", Ano, Dia, Dia do Ano e
  Semana do Mês viram Integer; Data Referência vira Date.
- **Descrição de calendário e município:** reaproveite as de um projeto
  maduro (as colunas são as mesmas).
- **Aspas:** o parser TMDL e a DAX Query View escapam aspas de forma diferente;
  a diferença é só de formatação, não de conteúdo.
- **Dados pessoais (LGPD):** descreva a coluna como dado protegido e peça que
  só seja exibida a quem tiver autorização.

## Validação barata
- **Tabular Editor 2** em linha de comando carrega a pasta TMDL e salva um
  `.bim`: serve como validador de sintaxe sem abrir o Desktop
  (`TabularEditor.exe <definition> -B saida.bim`).
- `scripts/check_visual_bindings.py` confirma que a tabela da página Sobre
  referencia colunas que existem.
