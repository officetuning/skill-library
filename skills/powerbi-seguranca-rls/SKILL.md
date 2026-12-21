---
name: powerbi-seguranca-rls
description: Segurança por linha (RLS) e por objeto (OLS) em modelos Power BI — decidir se precisa de RLS, papéis estáticos e dinâmicos (USERPRINCIPALNAME, tabela de mapeamento, hierarquia de gerente com PATH), escrever os papéis em TMDL (roles/*.tmdl), testar quem vê o quê e quem não deveria ver nada, membros no Serviço e armadilhas (Admin e Membro não têm RLS, filtro bidirecional, DirectQuery, convidado externo). Use ao criar, revisar ou testar papel, "cada gerente vê só a sua região", RLS dinâmico, OLS, ou antes de compartilhar relatório com dados restritos.
---

# Segurança por linha (RLS) e por objeto (OLS)

## Pergunta central

> Quem pode ver quais linhas, e como vou provar que cada pessoa vê só o que deve, inclusive quem não está
> na lista?

RLS filtra **linhas de tabela**. Não esconde coluna nem medida (isso é OLS), não esconde o detalhe e deixa o
total, e não vale para quem edita o modelo. Quase todo erro de RLS é decidir isso tarde ou testar só o caso feliz.

## Primeiro: precisa mesmo de RLS?

| Situação | O que fazer |
|---|---|
| Poucas regras fixas (duas regiões, dois clientes) | **Um modelo por público**, cada um num espaço de trabalho, com parâmetro de consulta filtrando a fonte. Mais rápido e sem papéis |
| Cada pessoa vê o seu pedaço e a lista muda | RLS **dinâmico**: um papel só e uma tabela de mapeamento |
| Esconder coluna ou tabela (salário, CPF) | **OLS** (`metadataPermission: none`), não RLS |
| Ver o total geral mas só o detalhe do seu pedaço | RLS não faz sozinho: tabela de resumo fora do filtro (`references/padroes-de-regra.md`) |
| Compartilhar publicamente na web | Não use RLS: a publicação na web não funciona com ele |

## Regras

**Obrigatório**
- **Papel por perfil de acesso, e cada pessoa em um papel só.** Os papéis **somam** (a pessoa vê a união):
  um papel `FALSE()` e outro `TRUE()` liberam tudo. "Negado uma vez, negado sempre" não existe aqui.
- **Falhe fechado.** Regra que só trata o caso conhecido (`IF(usuário = "Gerente", ..., TRUE())`) libera tudo
  para qualquer valor inesperado. Teste cada valor esperado e termine em `FALSE()`. Quem não está na tabela de
  mapeamento deve ver **vazio**.
- **RLS dinâmico = tabela de mapeamento + um papel.** Coluna com o login e a chave do acesso; a regra compara
  com `USERPRINCIPALNAME()`. O papel da própria tabela de mapeamento é `FALSE()` (ninguém a consulta) e ela fica
  oculta. Guarde o **UPN** (o que `USERPRINCIPALNAME()` devolve), não o e-mail de outro campo: podem diferir.
- **`USERPRINCIPALNAME()`, não `USERNAME()`.** No Desktop `USERNAME()` devolve `DOMÍNIO\usuário`; no Serviço, o
  UPN. O mesmo papel se comporta diferente no teste e na produção.
- **Filtre a dimensão, não a fato**, e deixe o filtro andar por relacionamento ativo. O filtro de segurança
  segue um sentido só, mesmo com a relação bidirecional.
- **Nada sensível em literal no papel** (`[Gerente] = "Fulano"`): o papel é publicado e documentado. Use a tabela
  de mapeamento.
- **Nome de papel sem vírgula**; um nome claro por perfil (`Gerente Regional`).
- **Provar com quem não deveria ver:** pessoa fora da lista, pessoa com UPN diferente do e-mail, papel que não
  existe. `references/testar-rls.md`.
- **Dizer ao entregar:** a captura de tela mostra a visão do autor, sem RLS.

**Preferir**
- Hierarquia (gerente vê a equipe): coluna `PATH` na dimensão de pessoas e `PATHCONTAINS` na regra
  (`references/padroes-de-regra.md`).
- Mapear **grupos de segurança** do Microsoft Entra aos papéis, não pessoa a pessoa.
- Modelo em estrela: a regra numa dimensão pequena custa menos que numa fato.
- Medir o custo: Performance Analyzer sem RLS e depois com **Exibir como**.

**Evitar**
- **Apply security filter in both directions** (filtro de segurança nos dois sentidos): só com RLS dinâmico
  que precise dele, em **uma** relação por tabela, depois de medir o custo.
- `USERELATIONSHIP` em consulta com RLS: pode dar erro. Refaça com relacionamento do modelo.
- `LOOKUPVALUE` e `PATHCONTAINS` em regra de tabela **DirectQuery**: não têm suporte.
- Medida que tenta "furar" o RLS: o DAX não consegue nem saber que há RLS. Use tabela de resumo.

## Onde os papéis moram e quem é afetado

| Fato | Detalhe |
|---|---|
| Definir papéis | No Desktop (Modelagem › Gerenciar funções) ou em TMDL (`definition/roles/<Papel>.tmdl`). Papel criado só no Serviço precisa ser refeito no Desktop |
| Colocar pessoas | **No Serviço** (Segurança), depois de publicar. Não dá no Desktop |
| Quem sofre RLS | Só **Visualizador** do espaço de trabalho (mesmo com permissão de Build). Administrador, Membro e Colaborador **não** |
| Quem pode ser membro | Usuário, grupo de segurança do Entra, lista de distribuição, grupo com e-mail. **Grupo do Microsoft 365 não**. Entidade de serviço não |
| Pessoa sem papel | Com RLS definido e sem papel atribuído, vê **vazio**, não tudo |
| Convidado externo (B2B) | O UPN pode vir como `usuario_parceiro.com#EXT#@tenant`. Confirme com um cartão `USERPRINCIPALNAME()` visto pelo convidado; o teste do Serviço usa a **sua** identidade |
| DirectQuery | Com fonte que tem a própria segurança, vale a da fonte; no Import, os papéis do banco não são usados |

## Fluxo

1. **Levante o acesso**: quem são os públicos, o que cada um pode ver, de onde vem a lista (RH, ERP, planilha).
   Decida pela tabela do início: RLS, modelo por público ou OLS.
2. **Modele**: tabela de mapeamento limpa (uma linha por pessoa e chave de acesso), relações ativas até a fato,
   papel na dimensão. `references/padroes-de-regra.md`.
3. **Escreva os papéis** em TMDL: `references/papeis-em-tmdl.md`. Valide **antes** de abrir no Desktop, que abre
   o projeto vazio e não avisa quando o TMDL é inválido: `powershell -File validar_tmdl.ps1 "<Projeto>.SemanticModel/definition"`.
4. **Teste** com `consulta_motor.ps1` e a linha `-- roles:` em cada consulta (`references/testar-rls.md`),
   incluindo quem não está na lista, e no Desktop em Exibir como. Personificar outra pessoa por consulta não
   funciona no Desktop.
5. **Publique, atribua os membros** no Serviço e peça a uma pessoa real de cada papel que confirme o que vê.
6. **Documente** os papéis (o que cada um enxerga, de onde vem a lista, quem a atualiza) sem valores sensíveis;
   `bi-qa-documentacao` (`references/documentacao.md`).

Conferir os papéis: `python checar_rls.py "<Projeto>.SemanticModel/definition"`. Os dois scripts ficam em
`bi-qa-documentacao/scripts`.

## Checklist
1. A tabela do início foi seguida (RLS, modelo por público ou OLS)?
2. Cada pessoa cai em **um** papel? Algum papel é `TRUE()` ou termina liberando tudo?
3. A tabela de mapeamento tem papel `FALSE()` e está oculta? Guarda o UPN?
4. Testei a pessoa fora da lista, o papel inexistente e a pessoa com dois papéis?
5. Há filtro de segurança bidirecional, `USERELATIONSHIP` ou `LOOKUPVALUE` em DirectQuery?
6. Sei quem atualiza a tabela de mapeamento e com que frequência?
7. Avisei que a captura não mostra a visão de cada pessoa?

## Fontes
[RLS no Power BI](https://learn.microsoft.com/fabric/security/service-admin-row-level-security) ·
[Orientação de RLS](https://learn.microsoft.com/power-bi/guidance/rls-guidance) ·
[OLS](https://learn.microsoft.com/fabric/security/service-admin-object-level-security) ·
[Papéis em TMDL](https://learn.microsoft.com/analysis-services/tmdl/tmdl-reference)
