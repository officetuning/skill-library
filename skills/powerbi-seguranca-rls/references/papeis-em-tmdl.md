# Papéis em TMDL (RLS e OLS)

No projeto `.pbip`, cada papel é um arquivo em `<Projeto>.SemanticModel/definition/roles/<Papel>.tmdl`.
**[testado no Desktop, dez/2026]**: o Desktop e a biblioteca de TMDL leem a pasta `roles/` **sem** `ref role` no
`model.tmdl` (o arquivo sem `ref` é anexado ao fim). Ao salvar, o Desktop reescreve o `model.tmdl` e põe os `ref`.

## Forma
```tmdl
/// Cada gerente enxerga só as regiões da sua linha na tabela Seguranca.
role 'Minha Regiao'
	modelPermission: read

	tablePermission Regiao = CONTAINS ( Seguranca, Seguranca[Email], USERPRINCIPALNAME (), Seguranca[Regiao], Regiao[Regiao] )

	tablePermission Seguranca = FALSE ()
```
- **`modelPermission: read`** é o normal para quem só consulta. Os valores aceitos são `none`, `read`,
  `readRefresh`, `refresh` e `administrator`; não dê mais que `read` a um papel de leitor.
- **`tablePermission Tabela = <DAX>`**: o filtro daquela tabela, uma expressão que devolve verdadeiro ou falso por
  linha. Tabela sem `tablePermission` no papel não recebe filtro **dele**.
- **Expressão longa** vai na linha seguinte, com um nível a mais de tabulação:
  ```tmdl
  	tablePermission Regiao =
  			VAR eu = USERPRINCIPALNAME ()
  			RETURN CONTAINS ( Seguranca, Seguranca[Email], eu, Seguranca[Regiao], Regiao[Regiao] )
  ```
- **Nome com espaço** entre aspas simples (`role 'Minha Regiao'`); o arquivo pode ter o nome com espaço.
  Sem vírgula no nome do papel.
- **Descrição** com `///` na linha acima do `role` (o plugin exige `///` em tudo o que cria).
- **Membros** não entram no arquivo para valer em produção: atribua no Serviço (Segurança).
  Se o arquivo tiver `member`, não conte com ele no Serviço.

## OLS (esconder tabela ou coluna)
```tmdl
role 'Sem Salario'
	modelPermission: read

	tablePermission Funcionario
		columnPermission Salario
			metadataPermission: none
```
`none` esconde (para o papel, a coluna não existe e o visual que a usa mostra "campo não encontrado"); `read` mostra.
Para esconder a tabela inteira, `metadataPermission: none` no `tablePermission`. OLS e RLS vivem no mesmo papel e
valem só para **Visualizador**. Não são compatíveis com Quick insights, narrativa inteligente e tipos de dados do
Excel.

## Armadilhas de escrita
- **Coluna calculada** é `column Caminho = PATH ( ... )`, com a fórmula na linha da coluna. `expression =` como
  propriedade é erro: "Property 'expression' is unknown".
- **Quebra de linha:** gravar o arquivo com `\r\r\n` (um script que troca `\n` por `\r\n` e grava em modo texto no
  Windows) deixa o projeto ilegível. Use `\n` ou grave em binário.
- **O Desktop não avisa quando o TMDL está inválido: abre vazio** (modelo sem tabelas), e uma consulta DAX responde
  "funcionam apenas em bancos de dados que tenham pelo menos uma tabela". Valide **antes** de abrir:
  `powershell -File scripts/validar_tmdl.ps1 "<Projeto>.SemanticModel/definition"` (`bi-qa-documentacao`). Ele lê a
  pasta com o `TmdlSerializer` da Microsoft e diz a linha e a propriedade com erro, ou lista tabelas e papéis.
- Papel que referencia tabela ou coluna que não existe não carrega o modelo.
