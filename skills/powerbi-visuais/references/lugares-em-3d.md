# Lugares em 3D: armazém, hotel, estacionamento

Cada caixa do desenho é um endereço de verdade (posição, quarto, vaga) e leva a cor da situação dele. Clicar na caixa
filtra a página; clicar num gráfico destaca as caixas. [visto no Desktop e no link público, jan/2027]

**Gráfico em 3D continua proibido** (barra, pizza, coluna): a profundidade distorce o valor e não informa nada. Aqui o 3D é
um **mapa**: mostra *onde*, nunca *quanto*.

## Quando vale
Só com três respostas "sim"; faltando uma, fique na tabela ou na matriz com cor.

1. **O lugar é parte da resposta?** "Qual caixa está parada?", "qual quarto está livre?". Se a pergunta é "quantas", use barras.
2. **Os dados têm o endereço de cada item**, em fileira, posição e altura? Não invente endereço para justificar o desenho.
3. **A pessoa aceita a espera?** O desenho leva de 15 segundos a meio minuto para abrir, toda vez.

Proponha no plano, com essas três respostas e os limites do fim desta página. É outro sim: o visual vem de fora.

## Como é feito
`scripts/lugar_3d.py` lê a planilha de endereços, desenha o lugar no formato IFC (o dos projetos de construção) e o grava
como texto. O modelo guarda esse texto, e o visual gratuito **Open IFC Viewer** (loja da Microsoft, `ifcviewer`) o mostra.

### 1. A planilha
Uma linha por endereço, em CSV: `Endereço` (B-07-2), `Rua` (fileira), `Vão` (posição, de 1 em diante) e `Nível` (1 é o chão).
Hotel: ala, quarto e andar. Estacionamento: fila e vaga, sem altura. Se as colunas têm outro nome, passe `--rua "Ala"` e assim por diante.

```
python scripts/lugar_3d.py enderecos.csv --saida <pasta dos dados> --nome "Armazém"
```

Saem `Peças do Lugar.csv` (endereço e código da caixa), `Desenho do Lugar.csv` (o desenho, em uma célula) e `lugar.ifc`.
Cabem cerca de 200 endereços com a estrutura das prateleiras e cerca de 280 com `--sem-estrutura`; acima disso o script para e diz.

### 2. O modelo
Tabela dos endereços, com a peça e o desenho **repetido em todas as linhas** (numa linha só, a página que abre filtrada fica vazia):

```
let
    Pecas = Table.PromoteHeaders(Csv.Document(Web.Contents(Caminho & "/Peças do Lugar.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv])),
    Lugar = Table.PromoteHeaders(Csv.Document(Web.Contents(Caminho & "/Desenho do Lugar.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv])){0}[Desenho],
    ComDesenho = Table.AddColumn(Table.TransformColumnTypes(Pecas, {{"Endereço", type text}, {"Peça", type text}}), "Desenho", each Lugar, type text)
in
    ComDesenho
```

- Arquivo no computador: `File.Contents` no lugar de `Web.Contents`.
- Oculte `Peça` e `Desenho`. **Não converta `Peça` em número:** são 66 algarismos, e o modelo arredondaria.
- **Mais de um lugar com a mesma planta** (cinco centros): a tabela fica com uma linha por centro e endereço, e a mesma peça se
  repete. Aí a segmentação do centro é de **escolha única** (`strictSingleSelect`) e já abre com um escolhido.
- **Situação** numa tabela pequena e sem ligação (Código, Situação, com `sortByColumn`), para o gráfico de barras ao lado. As
  medidas leem a escolha:

```dax
/// Situação de um endereço: 1 em uso, 2 parado, 3 vazio. Em branco com mais de um endereço ou fora da situação escolhida.
Código da Situação do Endereço =
VAR vCodigo =
    IF (
        HASONEVALUE ( 'Endereço'[Endereço] ),
        SWITCH ( TRUE (), [Saldo] = 0, 3, [Dias sem Saída] >= 90, 2, 1 )
    )
RETURN
    IF ( vCodigo IN VALUES ( 'Situação'[Código da Situação] ), vCodigo )

/// Endereços na seleção.
Endereços =
SUMX ( VALUES ( 'Endereço'[Endereço] ), IF ( NOT ISBLANK ( [Código da Situação do Endereço] ), 1 ) )

/// Cor da caixa no desenho.
Cor do Endereço =
SWITCH ( [Código da Situação do Endereço], 1, "#1E88E5", 2, "#D64541", 3, "#FFFFFF" )
```

### 3. O visual
1. Copie `modelos/lugar-3d.json` e troque `NOME_UNICO`, `TABELA` (a dos endereços), `TABELA_DAS_MEDIDAS`, `MEDIDA_DA_COR`,
   `MEDIDA_DE_CONTAGEM`, o título, as cores do subtítulo e o texto alternativo.
2. Acrescente `"publicCustomVisuals": ["ifcviewer"]` na raiz do `report.json`.
3. Ao lado, **sempre**: barras por situação, nas mesmas cores, e a tabela com os mesmos endereços. Quem usa leitor de tela,
   celular ou tem pressa lê a tabela.

## O que já deu errado
| Sintoma | Causa | Correção |
|---|---|---|
| A fileira de trás não aparece | Corredor estreito: o visual olha do canto da frente, à direita | O script já abre o corredor pela altura; fique em três níveis quando houver mais de uma fileira |
| Página sem o desenho ao abrir filtrada | O desenho estava numa linha só | Repita em todas (`Table.AddColumn`) |
| Duas caixas acendem juntas | O código IFC diferencia maiúsculas, o Power BI não | Código em algarismos, como o script grava |
| Caixas vazias somem no chão | Cinza sobre cinza | Vazio em branco, base em cinza |
| Captura sem desenho | A foto saiu antes de ele carregar | Espere meio minuto na captura desta página |
| Tudo cinza depois de desfazer um clique | Comportamento do visual | Clicar numa barra devolve as cores; está na dica de ajuda do molde |
| Quase tudo da mesma cor | Os dados não têm casos bastantes | Confira as contagens antes de desenhar (`criar-relatorio/references/dados-ficticios.md`) |

## Limites a declarar
- O programa do visual é **baixado da internet a cada abertura** (viewer.flinker.app). Em rede fechada ele não abre: teste na
  rede de quem vai usar. Empresa pode proibir visual de fora: pergunte à TI antes.
- **Licença:** no Desktop e no link público abriu sem licença; no Power BI on-line, com a conta da empresa e sem licença, saiu
  cinza e com aviso [visto em 01/01/2027]. Confirme a condição na loja antes de prometer.
- Com filtro, as outras caixas ficam transparentes. No celular o desenho fica pequeno.
- O primeiro clique no desenho só o seleciona; o seguinte escolhe a caixa. Diga isso no passeio.
- Quem tem o arquivo do projeto de verdade (IFC da construtora) pode usá-lo, se couber na célula; o script só desenha fileiras.
