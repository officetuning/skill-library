# Ler o resultado real no motor do Desktop

Para saber o que uma coluna calculada, uma medida ou uma função **devolve de verdade**, rode `EVALUATE`
no motor local do Desktop. Serve para conferir valor esperado antes de escrever em documentação
ou em teste de medida (`testar_medidas.ps1` faz o mesmo contra um modelo
publicado; este roteiro é para o `.pbip` local, ainda sem publicar).

## Roteiro
1. Conferir que **nenhum Desktop está aberto** (regra de `tmdl-pbir/references/edicao-por-script-e-desktop.md`).
2. Escrever as consultas em um arquivo, uma `EVALUATE` por bloco, blocos separados por uma linha `---`.
3. (Se o módulo `SqlServer` existir só no PowerShell 7, o script se relança sozinho pelo `pwsh`.) `scripts/consulta_motor.ps1 -Pbip ... -Consultas ... -Saida resposta.json`. Ele abre o projeto, espera
   o modelo carregar, **atualiza** os dados, roda as consultas e fecha só o que abriu, sem salvar.
4. `scripts/ler_xml.py resposta.json q1` (ou `carregar()` em Python) transforma a resposta em linhas.

## O que deu errado e como evitar [verificado no Desktop 2.160]
- **Fonte nova (SQL Server):** o refresh espera janelas de credencial e de criptografia que só a pessoa
  responde. O script avisa depois de 60 s (`-AvisoApos`) e aborta em 10 min (`-Limite`). Veja
  `conferir-numeros-na-fonte.md`.
- **Tabelas vazias:** um `.pbip` recém-gerado não tem cache; sem `refresh` nada tem dado. O script faz o refresh.
- **Catálogo vazio logo após abrir:** o modelo ainda carrega. Consultar sem esperar dá "a propriedade
  CurrentCatalog não foi especificada". O script espera o catálogo aparecer.
- **`EVALUATE 'Tabela'` pode falhar** com "a coluna ... precisa ser recalculada" mesmo com refresh bem-sucedido, em
  tabelas com várias colunas calculadas. Selecionar as colunas uma a uma funcionou:
  `EVALUATE SELECTCOLUMNS ( 'Tabela', "col", [Coluna], ... )`.
- **Medida em `ROW`/`EVALUATE`:** qualifique com a tabela (`'Tabela'[Medida]`); sem a tabela o motor tenta
  resolver como coluna e erra.
- **Ordem das linhas:** o motor devolve em ordem própria. Para comparar com a fonte, alinhe por colunas-chave
  únicas, não por posição.
- **Moeda:** colunas do tipo Moeda guardam 4 casas decimais; conferir a diferença de 1 centavo contra um
  cálculo exato em Python é arredondamento, não erro.
- **Valores com caractere invisível:** a resposta vem crua. Se for exibir, escreva o invisível (`↵`, `␣`).
  Veja também `power-query-m/references/limites-do-armazenamento-de-texto.md`: espaço e quebra no fim
  do texto nem chegam ao modelo.
- **Limite:** o roteiro foi usado só em Windows com o Desktop da Microsoft Store e o módulo `SqlServer`;
  não foi coberto por autoteste.
