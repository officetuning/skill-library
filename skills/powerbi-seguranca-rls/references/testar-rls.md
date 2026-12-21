# Testar RLS

A captura de tela (`capturar_relatorio.ps1`) mostra a visão do **autor, sem RLS**. Para provar o que cada pessoa vê,
use as camadas abaixo, da mais barata para a mais confiável. Conferência do relatório na entrega:
`bi-qa-documentacao/references/conferir-rls.md`.

## 1. Validar o TMDL antes de abrir
`scripts/validar_tmdl.ps1` (em `bi-qa-documentacao`). Papel com erro de sintaxe faz o Desktop abrir **vazio**.

## 2. Por consulta, com o papel: `consulta_motor.ps1`
Abre uma cópia no Desktop, atualiza os dados e roda cada consulta DAX no motor. Comece o bloco com
`-- roles: Papel1,Papel2` para rodar **como aquele papel**:
```
-- roles: Minha Regiao
EVALUATE ROW ( "total", [Total], "regioes", COUNTROWS ( Regiao ), "mapeamento", COUNTROWS ( Seguranca ) )
---
EVALUATE ROW ( "total", [Total] )
```
Leia a resposta com `ler_xml.py`. O que verificar, para cada papel:
- **O que deve ver:** total e contagens batendo com a fonte para aquele grupo.
- **O que não deve ver:** a tabela de mapeamento com zero linhas; nenhuma região de fora.
- **Papéis juntos** (`-- roles: A,B`): a soma dos dois, nunca a interseção.
- **Papel que não existe:** erro de acesso, não "tudo". Escreva o nome exato.
- **Sem a linha `-- roles:`:** a consulta roda como o autor, sem RLS, e serve de referência do total.

Limites **[testado no Desktop, dez/2026]**:
- Nas regras com `USERPRINCIPALNAME()`, o motor local usa **a sua conta**. Com conta local do Windows ela volta
  como `MÁQUINA\usuário`, não como e-mail. Para provar a regra dinâmica, ponha **o seu valor** na tabela de
  mapeamento (o que `USERPRINCIPALNAME()` devolve para você: consulte `EVALUATE ROW ( "eu", USERPRINCIPALNAME () )`)
  ou teste a lógica com um papel de simulação que troque `USERPRINCIPALNAME ()` por um texto fixo.
- **Personificar outra pessoa por consulta (`EffectiveUserName`) falha no Desktop** com erro de identidade do
  Windows. Só funciona com conta real de domínio, contra servidor ingressado no domínio.

## 3. No Desktop: Modelagem › Exibir como
Marque o papel e, em RLS dinâmico, também **Outro usuário** com o UPN. É a prova visual da página inteira.
Não funciona em DirectQuery com logon único.

## 4. No Serviço: Segurança › Testar como função
Depois de publicar e atribuir membros. Em RLS dinâmico o teste usa **a sua identidade**: serve para ver o papel,
não o que um convidado externo vê. Não vale para painéis, perguntas e respostas e Copilot.

## 5. Uma pessoa real de cada papel
O teste final. Peça a quem está em cada papel (e a quem **não** está em nenhum) que abra o relatório como
**Visualizador** e diga o que vê. Para convidado externo, é o único jeito de confirmar o UPN que chega.
Cartão temporário com `USERPRINCIPALNAME ()` mostra o valor que a regra recebe; **remova** antes de publicar de vez.

## Casos mínimos (todo RLS)
| Caso | Esperado |
|---|---|
| Pessoa de cada papel | Só o que lhe cabe |
| Pessoa fora da tabela de mapeamento | Vazio |
| Pessoa com dois papéis | União dos dois |
| Tabela de mapeamento consultada pelo papel | Zero linhas |
| Valor inesperado na regra (nome com maiúscula, espaço sobrando, outro formato de UPN) | Vazio, nunca tudo |
| Medida de total ao lado do filtrado | Conforme a decisão de negócio (padrão 7 de `padroes-de-regra.md`) |
