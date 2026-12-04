# O que o modelo faz com o texto importado

Descobertas ao montar exemplos com tabelas internas (Inserir Dados) e ler o resultado
direto no motor. **[verificado]** = confirmado no Desktop (versão 2.160, modelo em pt-BR) lendo o
valor pelo motor com `EVALUATE`. Se o seu Desktop se comportar diferente, vale o que o seu motor
devolver: veja `bi-qa-documentacao/references/ler-resultado-no-motor.md`.

## Espaços e quebras de linha
Teste com a mesma tabela e o mesmo texto `ab`, mais um caractere:

| Texto importado | `LEN` no modelo | Sobrevive? |
|---|---|---|
| `ab` + espaço no **fim** | 2 | **não**: apagado |
| `ab` + quebra de linha (LF) no fim | 2 | **não** |
| `ab` + CR LF no fim | 2 | **não** |
| `ab` + tabulação no fim | 2 | **não** |
| `ab` + espaço sem quebra (código 160) no fim | 3 | **sim** |
| `a` + LF + `b` | 3 | sim |
| LF + `ab` | 3 | sim |
| espaços só no começo ou no meio | contados | sim |
| texto feito só de espaços | vazio | **não** |

**[verificado]** Consequência para quem testa ou documenta: um "caractere invisível no fim do texto"
só chega ao modelo se for o espaço sem quebra (`UNICHAR ( 160 )`), que também é o que vem de
páginas da web e de planilhas copiadas. `TRIM` não o remove; `SUBSTITUTE ( texto, UNICHAR ( 160 ), "" )`
remove. Uma quebra de linha no fim de um valor de teste vai **sumir** sem aviso, e o `LEN` esperado
estará errado em uma unidade.

## Maiúsculas e minúsculas
**[verificado]** O armazenamento de uma coluna não diferencia maiúsculas de minúsculas e guarda a
**primeira grafia** que viu: `A` e `a` na mesma coluna viram um valor só (`Power BI` e `power bi` também).
Isso vale para coluna importada e para coluna calculada.

- Exemplo sobre caixa (`EXACT`, `UPPER`, `=`) precisa deixar as duas grafias em **colunas
  diferentes**, sem repetir a palavra em outra linha da mesma coluna.
- Ou use **literais** na fórmula (`EXACT ( "Power BI", "power bi" )`), que não passam pelo armazenamento.
- Ao comparar dados da fonte com o que o motor devolve, normalize a caixa antes de apontar divergência.

## Texto para número
**[verificado]** Em modelo pt-BR: `VALUE ( "1.234,56" )` = 1234,56; `VALUE ( "R$ 99,90" )` = 99,9;
`VALUE ( "  42" )` = 42; `VALUE ( "12,5%" )` **dá erro**; `VALUE ( "abc" )` e `VALUE ( "" )` dão erro.
Proteja com `IFERROR ( VALUE ( ... ), BLANK () )`. A cultura do modelo muda o resultado.

## Como conferir antes de afirmar
Antes de escrever "o texto tem N caracteres" ou "esta função devolve X" em documentação, rode a
consulta no motor. Uma tabela de teste com um caso por linha custa um minuto e evita o erro que
chega ao leitor.
