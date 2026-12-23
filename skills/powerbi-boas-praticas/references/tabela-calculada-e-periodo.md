# Tabela calculada, período e perfil por foto

## Pergunta central

> Quando a pessoa muda o período, os números do perfil (RFM, curva ABC, coorte) mudam junto, ou ficam
> presos ao dia da última atualização?

Tabela calculada é avaliada **quando o modelo é processado**, não quando alguém filtra o relatório. Segmentação de
data filtra o calendário, e o calendário filtra só o que tem relação com ele. Uma tabela calculada sem relação com o
calendário **ignora o período**, e nada na tela avisa. [verificado no Desktop e no motor, dez/2026]

## 1. O sintoma (e como saber)

Relatório de segmentação de clientes com notas calculadas numa tabela calculada e uma segmentação de data na
página:

- a matriz de notas fica com colunas vazias (quem comprou "este ano" só tem nota alta de recência);
- o indicador de prioridade fica em 0, e o gráfico por ano mostra um ponto só;
- os totais de cartão e de segmento mudam com o período, mas as notas e o segmento de cada cliente não.

A auditoria acusa o caso mais claro: `[decidir] segmentação de data sem efeito` (visual só com campos de tabela
calculada sem caminho até o calendário). Para confirmar, compare a mesma medida com dois períodos no motor
(`consulta_motor.ps1`).

## 2. Três saídas, da mais simples à mais completa

| Saída | Quando usar | Custo |
|---|---|---|
| **Aceitar e dizer** | O perfil é de propósito histórico ("o que os campeões de hoje compraram em 2024") | Rotular na tela: "perfil na data da última atualização" |
| **Medida em vez de tabela** | O perfil cabe em medida (nota por quintil entre os clientes do filtro) | Mais lento em modelo grande; reage a qualquer filtro |
| **Foto por período** | O cliente muda de segmento ao longo do tempo e a análise precisa mostrar isso | Tabela maior (clientes × anos); veja a seção 3 |

## 3. Foto por período (padrão RFM por ano) [verificado no motor, conferido com cálculo independente]

Uma linha por cliente e por **data de corte** (fim de cada ano, ou a última data da base no ano corrente), com tudo
acumulado até a data de corte e as notas por quintil **dentro de cada ano**:

```dax
VAR PrimeiroAno = COALESCE ( YEAR ( MIN ( Vendas[Data] ) ), YEAR ( TODAY () ) )
VAR UltimoDia   = COALESCE ( MAX ( Vendas[Data] ), TODAY () )
VAR Marcos =
    ADDCOLUMNS (
        SELECTCOLUMNS ( GENERATESERIES ( PrimeiroAno, YEAR ( UltimoDia ) ), "Ano", [Value] ),
        "Data de Corte", MIN ( DATE ( [Ano], 12, 31 ), UltimoDia )
    )
RETURN
    GENERATE (
        Marcos,
        VAR Corte = [Data de Corte]
        VAR Clientes =
            CALCULATETABLE (
                SUMMARIZE (
                    Vendas, Vendas[Cliente],
                    "Rec", DATEDIFF ( MAX ( Vendas[Data] ), Corte, DAY ),
                    "Fre", DISTINCTCOUNT ( Vendas[Nota] ),
                    "Mon", SUM ( Vendas[Valor] )
                ),
                Vendas[Data] <= Corte
            )
        VAR Rec20 = PERCENTILEX.INC ( Clientes, [Rec], 0.20 )
        -- demais cortes (40, 60, 80) e de Fre e Mon, e as notas com SWITCH ( TRUE (), ... )
        RETURN ADDCOLUMNS ( Clientes, "SRec", SWITCH ( TRUE (), [Rec] <= Rec20, 5, ... ) )
    )
```

Regras do padrão:

1. **Só colunas cruas da fato** na expressão (veja a seção 5: medida que lê a tabela cria dependência circular).
2. **Sem relação da tabela de perfil com o calendário.** O cliente liga na dimensão (muitos para um, nos dois
   sentidos para o filtro do perfil chegar às vendas). Uma segunda via do calendário até a fato é ambígua, e um
   período que não contém um fim de ano deixaria tudo em branco.
3. **O ano da foto sai de uma medida**, do último ano do período selecionado, limitado ao último ano que existe na
   tabela:

   ```dax
   Ano da carteira =
   MIN ( MAX ( 'Calendário'[Ano] ), CALCULATE ( MAX ( Perfil[Ano] ), REMOVEFILTERS ( Perfil ) ) )
   ```
4. **Duas famílias de medidas, com nomes que dizem qual é qual:**

   | Família | O que conta | Como |
   |---|---|---|
   | Fluxo (vendas do período) | Faturamento, pedidos, compradores | `CALCULATE ( [soma], KEEPFILTERS ( Perfil[Ano] = vAno ) )`: só os clientes classificados naquela foto, sem misturar segmentos de anos diferentes |
   | Estoque (carteira na data de corte) | Clientes na carteira, recência média, prioritários | `CALCULATE ( ..., Perfil[Ano] = vAno, KEEPFILTERS ( TREATAS ( clientesAtivos, Perfil[Cliente] ) ) )`, onde `clientesAtivos` são os clientes com venda até a data de corte (sem o filtro do calendário), para que vendedor, produto e canal ainda restrinjam |

5. **Cartão e título dizem de que família é** ("# Compradores" x "# Clientes na carteira"): um segmento como
   *Em risco* tem clientes na carteira e nenhuma venda no período, e isso é a informação, não um erro.
6. **Gráfico por ano** com a segmentação de data em `NoFilter` (veja `powerbi-visuais/references/eixo-temporal-e-interacoes.md`):
   cada ano usa a sua própria foto.
7. **Confira no motor** antes de desenhar: carteira por ano contra uma conta independente (planilha ou Python), soma
   do faturamento por segmento igual ao total do ano, e um período que não contém fim de ano (não pode vir em
   branco).

## 4. Calendário e tabela de apoio calculados: `COALESCE` nos limites

O Desktop avalia as tabelas calculadas ao abrir, **mesmo sem dados** (projeto sem `cache.abf`, fato ainda vazia).
`MIN` e `MAX` da fato voltam em branco, e `CALENDAR` e `GENERATESERIES` recusam argumento em branco:

> Os argumentos na função GenerateSeries não podem ficar em branco.

A janela aparece na abertura e o modelo não processa. [visto no Desktop, dez/2026; o erro original não foi
reproduzido depois da correção, só a correção foi testada]

```dax
VAR DataInicial = COALESCE ( MIN ( Vendas[Data] ), DATE ( YEAR ( TODAY () ), 1, 1 ) )
VAR DataFinal   = COALESCE ( MAX ( Vendas[Data] ), TODAY () )
RETURN CALENDAR ( DataInicial, DataFinal )
```

`checar_medidas.py` acusa `CALENDAR` ou `GENERATESERIES` com `MIN`/`MAX` sem `COALESCE`. Calendário em Power Query
(a primeira escolha da regra 1.6) não tem esse problema.

## 5. Tabela calculada só lê colunas cruas

Se a expressão da tabela chama uma medida `[X]` e `[X]` (ou uma medida de que ela depende) lê a própria tabela
calculada, o modelo tem **dependência circular** e o Desktop recusa. Cai-se nisso quando a medida "data de corte" ou
"faturamento" é reaproveitada na tabela e depois passa a ler a tabela (foto do ano, por exemplo). Na expressão da
tabela, agregue direto da fato (`SUM ( Vendas[Valor] )`, `DATEDIFF ( MAX ( Vendas[Data] ), Corte, DAY )`).

`checar_medidas.py` acusa a tabela calculada cuja expressão chega, por medidas, a uma medida que lê a própria tabela.
