# O que dizer à pessoa em cada achado

Uma seção por tipo. Fale em linguagem comum, sem o nome do tipo nem o código da escolha:
eles servem só para gravar o registro. Diga o que é, quantas vezes, em quais linhas, o
efeito e as opções. Não mostre somas.

## `varias-abas`
- **O que é:** o arquivo tem mais de uma aba com informações.
- **Efeito:** só uma aba é examinada por vez.
- **Escolhas:** usar a aba atual (`usar-esta`) ou examinar outra (`trocar`, repetindo o
  exame com `-Aba`).

## `varias-tabelas`
- **O que é:** parece haver mais de uma tabela na mesma aba.
- **Efeito:** informações de tabelas diferentes podem entrar na mesma conta.
- **Escolhas:** é uma tabela só, seguir assim (`seguir-assim`); ou são mesmo tabelas
  diferentes: separar no Excel, numa cópia, e examinar de novo (`trocar`). Seguindo assim,
  **todas** as linhas entram nas contas.

## `csv-formato`
- **O que é:** como o arquivo de texto foi lido (o que separa as colunas e a codificação
  das letras com acento).
- **Efeito:** separador errado mistura colunas.
- **Escolhas:** está certo (`confirmar`) ou ler de outro jeito (`trocar`, com `-Separador`
  e `-Codificacao`).

## `oculto`
- **O que é:** há linhas, colunas ou abas escondidas.
- **Efeito:** linha escondida incluída entra na conta sem aparecer na tela do Excel.
- **Escolhas:** contar as linhas escondidas (`incluir`) ou deixá-las fora (`excluir`).
  Colunas escondidas continuam disponíveis nos dois casos.

## `cabecalho`
- **O que é:** a linha com os nomes das colunas não está na primeira linha, ocupa duas
  linhas, tem nome vazio ou repetido, ou um nome parece um valor (número ou data) ou é só
  "Total" ou "Soma" (linha de total escolhida como cabeçalho). Se for um valor, o arquivo pode não ter linha de nomes e a primeira informação ficaria de
  fora: peça que a pessoa confira e, se for isso, acrescente os nomes numa cópia.
- **Efeito:** uma coluna pode ser confundida com outra.
- **Escolhas:** os nomes estão certos (`confirmar`) ou indicar a linha certa (`trocar`,
  com `-LinhaCabecalho`) ou corrigir os nomes no Excel.

## `mesclada`
- **O que é:** células juntadas (mescladas) no meio das informações.
- **Efeito:** só a primeira linha do bloco guarda o valor; as outras ficam vazias.
- **Escolhas:** repetir o valor em todas as linhas do bloco (`repetir-valor`) ou deixar
  vazio (`manter-vazio`). Numa coluna de números, repetir **multiplica a soma** pelo número
  de linhas juntadas: avise e sugira deixar vazio, a não ser que cada linha tenha mesmo
  aquele valor.

## `vazio`
- **O que é:** linhas ou colunas totalmente em branco.
- **Efeito:** nenhum nas somas.
- **Escolhas:** ignorar (`ignorar`).

## `linha-total`
- **O que é:** linhas que parecem total ou subtotal da própria planilha.
- **Efeito:** o valor seria somado duas vezes.
- **Escolhas:** deixar fora da conta (`excluir`) ou contar como uma linha comum
  (`manter`). Mostre os números das linhas e peça que a pessoa as confira no Excel.

## `numero-texto`
- **O que é:** valores de uma coluna de números gravados como texto.
- **Efeito:** o Excel e o relatório podem deixá-los fora da soma.
- **Escolhas:** transformar em número os que derem (`converter`; os outros são listados
  como não lidos) ou deixar como estão, fora da soma (`manter`).

## `decimal-misto`
- **O que é:** na mesma coluna há vírgula e ponto, ou valores como `1.234` e `1,234`, em
  que o sinal pode separar o milhar ou os centavos.
- **Efeito:** um valor pode ficar mil vezes maior ou menor.
- **Escolhas:** a vírgula separa os centavos (`virgula`; o ponto é de milhar) ou o ponto
  separa os centavos (`ponto`; a vírgula é de milhar). Peça um exemplo do arquivo e não
  escolha pela pessoa.

## `data-texto`
- **O que é:** datas gravadas como texto, às vezes sem dar para saber se é dia/mês ou
  mês/dia.
- **Efeito:** um período pode pegar o mês errado.
- **Escolhas:** o primeiro número é o dia (`dia-mes`), o primeiro número é o mês
  (`mes-dia`) ou deixar como texto (`manter`). Se o exame não trouxer um padrão, pergunte.

## `erro-formula`
- **O que é:** células com erro de fórmula (como `#REF!`).
- **Efeito:** ficam fora da conta e são listadas.
- **Escolhas:** a pessoa fica ciente (`ciente`); o certo é corrigir no Excel.

## `sem-valor`
- **O que é:** fórmulas sem resultado gravado no arquivo.
- **Efeito:** ficam fora da conta e são listadas.
- **Escolhas:** ciente (`ciente`). Abrir no Excel e salvar costuma gravar os resultados.

## `repetida`
- **O que é:** linhas exatamente iguais.
- **Efeito:** podem estar contadas em dobro, ou serem lançamentos iguais de verdade.
- **Escolhas:** contar todas (`manter`) ou deixar só a primeira (`remover-copias`).

## `grafias`
- **O que é:** o mesmo nome escrito de jeitos diferentes (maiúsculas, acentos, espaços).
- **Efeito:** o relatório mostra dois grupos onde há um.
- **Escolhas:** juntar (`unir`; pergunte qual forma vale e grave em `mapa`) ou manter
  separados (`manter`).

## `vazio-somavel`
- **O que é:** células vazias em uma coluna de números.
- **Efeito:** contam como nada na soma.
- **Escolhas:** ciente (`ciente`).

## `numero-longo`
- **O que é:** números com mais de 15 dígitos.
- **Efeito:** o Excel pode já ter trocado os últimos dígitos por zero.
- **Escolhas:** ciente (`ciente`). Códigos longos devem ser gravados como texto na origem.

## `coluna-mudou`
- **O que é:** o arquivo novo tem colunas diferentes das do registro anterior.
- **Efeito:** uma decisão antiga pode não ser mais aplicada.
- **Escolhas:** ciente, a mudança é esperada (`ciente`) ou rever as decisões dessas
  colunas (`ajustar`).

## `horas`
- **O que é:** a coluna tem horas ou durações.
- **Efeito:** esta versão não soma horas; linhas e itens diferentes podem ser conferidos.
- **Escolhas:** ciente (`ciente`).
