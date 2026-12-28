# Dicionário de dados em todo projeto

Regra do autor: **todo projeto tem o dicionário de dados atualizado**. Em quatro
projetos, só dois tinham; os outros dois não tinham a tabela nem as descrições
(95 e 66 objetos sem `///`).

## Obrigatório
- **Toda tabela, coluna e medida com descrição (`///`).** O dicionário é gerado
  das descrições; sem elas, a linha sai vazia.
- **Tabela `Dicionário`** (grupo de consultas Internas, oculta) (estática) com 7 colunas: Tabela, Descrição da
  Tabela, Tipo (Campo, Campo Calculado ou Medida), Campo/Medida, Fórmula DAX (em
  uma linha), Descrição, Tipo de Dados no idioma do relatório (em português: Texto, Número inteiro,
  Número decimal, Moeda, Data, Sim/Não).
  Na medida, o tipo sai do formato: `@` (ou sem formato) é **Texto**, não Número inteiro. Coluna em
  Decimal Fixo sai como Moeda, mesmo que guarde dias ou percentual.
  Sem relacionamentos. Campo Calculado = coluna calculada em DAX; Campo = coluna
  que vem da origem ou do Power Query.
- **Posição e tamanho da tabela na Sobre: não calcule, não meça, não copie. Rode o script** (Desktop fechado):

  ```powershell
  python scripts/posicionar_dicionario.py "<Projeto>.Report/definition" --criar     # a Sobre ainda não tem a tabela
  python scripts/posicionar_dicionario.py "<Projeto>.Report/definition" --aplicar   # já tem: põe no lugar
  ```

  Ele acha o cartão do fundo em uso no `layout.json` da coleção e grava posição, tamanho, preenchimento 8, fundo, borda,
  título e botões desligados. O auditor usa a mesma conta, então o que o script grava ele aprova.

  | Sobre | Tabela (x, y, largura, altura) |
  |---|---|
  | Padrão | (656, 592) 608×376 |
  | Com "Feito com" (Builder 1.043) | (568, 592) 784×376 |

  Outro número está errado, venha de onde vier. O engano mais comum é o slot `dictionaryTable` do `layout.json` e o
  passo 11 do guia do ZIP, que até o Builder 1.042 trazem uma área menor e mais baixa, como (680, 672) 560×256.
- **Colunas do visual:** Campo/Medida, Tipo de Dados, Tipo, Descrição e Tabela (Tabela antes de Descrição também vale).
  Descrição da Tabela e Fórmula DAX ficam na tabela (para o `.docx` e para consulta), fora do visual. Com texto
  alternativo e sem título próprio (o cartão já nomeia). Ordem de tabulação: menu, atualização, tabela, textos.
- **Largura das colunas é caso a caso.** O script começa com 150, 80, 66, 188 e 68 (ou 200, 110, 66, 296 e 78 na Sobre
  com "Feito com") e respeita as que já existem e cabem. Para dar mais espaço a um nome longo, passe `--larguras`. A soma
  não passa de **largura da tabela − 28** (580 ou 756): acima disso aparece rolagem lateral, e o script recusa.
  Meça pelos nomes reais: a coluna precisa caber a **maior palavra** dela (uns 8 px por letra com fonte 12, 6 com fonte 9,
  mais 11 de margem). `Medidas` pede 75 e quebrava em 68; `Calculado` pede 80. Nome técnico longo, sem espaço
  (`TabDimMotivoDesligamento`), quebra em qualquer largura razoável: o certo é a tabela ter nome de negócio.
- **Olhe a captura da Sobre:** tabela logo abaixo do título do cartão, sem rolagem lateral, sem palavra cortada.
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
  o tipo cai em Texto. Infira: nome terminado em "#", Ano, Dia, Dia do Ano e
  Semana do Mês viram Número inteiro; Data Referência vira Data.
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
