# Padrões de regra de RLS

Exemplos com `Regiao` (dimensão), `Vendas` (fato, relação `Regiao` 1 → * `Vendas`) e uma tabela de mapeamento.
Marcados **[testado no motor]** os que rodei no Power BI Desktop (dez/2026) com a conta do autor. A regra de cada
papel é a expressão do `tablePermission`.

Todo padrão segue o mesmo roteiro: **quem sou eu** (`USERPRINCIPALNAME()`) → **o que me cabe** (tabela de
mapeamento) → **filtro na dimensão**. E falha fechado: se nada casa, a regra devolve `FALSE()`.

## 1. Estático: uma regra fixa por papel
```dax
[Regiao] = "Norte"
```
Serve para poucos grupos que quase não mudam. Com mais de dois ou três, prefira o dinâmico, ou modelos separados
(`SKILL.md`). **[testado no motor]**: com o papel, `Total` e a lista de regiões só trazem o Norte.

## 2. Dinâmico: tabela de mapeamento
`Seguranca[Email]` (o UPN), `Seguranca[Regiao]`. Papel único, com **uma regra em cada tabela**:

| Tabela | Regra |
|---|---|
| `Regiao` | `CONTAINS ( Seguranca, Seguranca[Email], USERPRINCIPALNAME (), Seguranca[Regiao], Regiao[Regiao] )` |
| `Seguranca` | `FALSE ()` |

Sem relacionamento entre `Seguranca` e o resto e sem filtro nos dois sentidos. A segunda regra impede que alguém
consulte a lista de quem vê o quê. **[testado no motor]**: pessoa na tabela vê a sua região; pessoa que **não está**
na tabela vê **vazio** (medida em branco, nenhuma região); a tabela de mapeamento aparece com zero linhas.

Por que `CONTAINS` e não `LOOKUPVALUE`: `CONTAINS` aceita várias linhas por pessoa (várias regiões), e `LOOKUPVALUE`
erra quando há mais de uma. Nenhum dos dois funciona em tabela DirectQuery.

## 3. O gerente vê tudo, os demais só o seu
Acrescente `Papel` ao mapeamento (`Gerente` ou `Vendedor`):
```dax
VAR eu = USERPRINCIPALNAME ()
VAR ehGerente =
    COUNTROWS ( FILTER ( Acesso, Acesso[Email] = eu && Acesso[Papel] = "Gerente" ) ) > 0
RETURN
    IF (
        ehGerente,
        TRUE (),
        CONTAINS ( Acesso, Acesso[Email], eu, Acesso[Regiao], Regiao[Regiao] )
    )
```
O ramo `TRUE()` só vale para quem está **na tabela** como gerente; quem não está cai no `CONTAINS` e vê vazio.
Nunca escreva `IF ( papel = "Vendedor", filtro, TRUE () )`: qualquer valor inesperado vira "vê tudo".
**[testado no motor]**: gerente vê todas as regiões e o total; vendedor vê só a dele; quem não consta vê vazio.

## 4. Perfis e pessoas (uma pessoa em vários perfis)
Mapeamento com uma linha por pessoa e perfil (`Pessoa[Email]`, `Pessoa[Perfil]`), e a dimensão filtrada pelo
perfil. Duas saídas:
- **Pela regra DAX** (preferida): como o padrão 2, comparando `Perfil`. Uma pessoa com dois perfis aparece em duas
  linhas e vê a união.
- **Pelo relacionamento**: ligar o mapeamento à dimensão e marcar **Apply security filter in both directions**
  na relação. Funciona, mas pesa (cada consulta atravessa a tabela de mapeamento) e a opção só pode ser usada em
  **uma** relação por tabela. Só se a regra DAX não resolver.
Se a relação entre pessoa e perfil for muitos-para-muitos, o filtro de uma tabela só chega à outra com a
relação ativa e no sentido certo; sem isso o RLS "não filtra" e parece que a regra não funciona.

## 5. Hierarquia: o chefe vê a equipe
Dimensão `Funcionario` (`Id`, `ChefeId`, `Email`) com a coluna calculada do caminho:
```dax
Caminho = PATH ( Funcionario[Id], Funcionario[ChefeId] )
```
Regra na `Funcionario`:
```dax
PATHCONTAINS (
    Funcionario[Caminho],
    LOOKUPVALUE ( Funcionario[Id], Funcionario[Email], USERPRINCIPALNAME () )
)
```
Cada pessoa vê a si mesma e quem está abaixo dela. O filtro anda até a fato por relacionamento com `Funcionario`.
`PATH` guarda a cadeia de `Id` do topo até a pessoa (`1|2|3`); `PATHITEM` pega um nível; `PATHCONTAINS` pergunta se
um `Id` está na cadeia. **[testado no motor]**: gerente com `Id` 1 vê 1, 2 e 3; quem não está na tabela vê vazio.
No TMDL a coluna calculada é `column Caminho = PATH ( ... )`, com a fórmula na própria linha da coluna.
`LOOKUPVALUE` e `PATHCONTAINS` não funcionam em regra de tabela DirectQuery.

## 6. Hierarquia com mais de um cargo por pessoa
Quando a pessoa ocupa **vários cargos** (ou o mesmo cargo em áreas diferentes), o `LOOKUPVALUE` do padrão 5
quebra (várias respostas). Modele os cargos como tabela e a ligação pessoa-cargo como outra:
`Posicao` (`Id`, `PaiId`, `Caminho = PATH(...)`) e `PessoaPosicao` (`Email`, `PosicaoId`). Regra na `Posicao`:
```dax
VAR minhas =
    SELECTCOLUMNS (
        FILTER ( PessoaPosicao, PessoaPosicao[Email] = USERPRINCIPALNAME () ),
        "p", PessoaPosicao[PosicaoId]
    )
RETURN
    COUNTROWS ( FILTER ( minhas, PATHCONTAINS ( Posicao[Caminho], [p] ) ) ) > 0
```
E `FALSE ()` na `PessoaPosicao`. Quem ocupa dois cargos vê a **soma** das duas subárvores.
**[testado no motor]**: pessoa com os cargos 2 e 4 vê as duas ramificações e só elas.

## 7. Totais e percentuais que não dependem do RLS
Uma medida não consegue ignorar o RLS, e nem sabe que ele existe. Para "% da minha região sobre o total geral",
use uma **tabela de resumo** que o papel não filtra (calculada ou agregação), ligada só à data:
```dax
ResumoReceita = SUMMARIZECOLUMNS ( Vendas[Data], "ReceitaTotal", SUM ( Vendas[Valor] ) )
Receita % Total = DIVIDE ( SUM ( Vendas[Valor] ), SUM ( ResumoReceita[ReceitaTotal] ) )
```
Cuidado: com poucos grupos (duas regiões), a pessoa deduz o valor do outro. Só use onde o total geral pode ser
conhecido por todos. Se houver tabelas de agregação, as regras precisam filtrar agregação e detalhe do mesmo jeito.

## 8. Conexão ativa com Analysis Services (SSAS ou Azure AS)
Não há RLS para definir no Power BI: ele é definido **no modelo** do Analysis Services, e o Power BI só repassa a
pessoa que entrou.
- O e-mail de entrada vai ao servidor como `EffectiveUserName`, precisa ser um **UPN do Active Directory local**
  e a conta precisa estar num **papel** do servidor. Servidor fora do domínio não aceita `EffectiveUserName`.
- A conta do gateway para essa fonte precisa ser administradora do servidor.
- Se o e-mail de entrada não bate com o UPN local, **mapeie nomes** na fonte de dados do gateway (regra
  "substituir/por", ou consulta ao Active Directory). A regra vale só para aquela fonte.
- O gateway precisa estar numa máquina do mesmo domínio ou floresta, e o servidor e o banco devem ter o mesmo
  nome no Desktop e no gateway.
Fonte: [fontes do Analysis Services](https://learn.microsoft.com/power-bi/connect-data/service-gateway-enterprise-manage-ssas).

## Falhas de projeto que a regra não corrige
- Pessoa em dois papéis: soma. Se um papel libera tudo, ela vê tudo.
- Regra na fato, com milhões de linhas, em vez de na dimensão.
- Relação inativa no caminho do filtro: o filtro de segurança só anda por relação ativa.
- Valor sensível escrito na regra (`= "Fulano"`) em vez de vir da tabela de mapeamento.
