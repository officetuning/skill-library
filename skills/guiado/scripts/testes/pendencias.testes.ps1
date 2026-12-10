Import-Module (Join-Path $PSScriptRoot '..\ExaminarPlanilha.psm1') -Force
. (Join-Path $PSScriptRoot 'Tabela.ps1')
# Usa Invoke-Cli e Save-Json de cli.testes.ps1, que roda antes pela ordem dos nomes.

# a palavra "Total" numa coluna de números é o rótulo da linha, não um número gravado como texto
$t = New-TabelaFalsa -Colunas 'Pedido', 'Valor' -Linhas @(@(1, 1000), @(2, 2000), @(3, 500), @('Total', 3500))
Assert-Igual (@(Find-Achados -Tabela $t | ForEach-Object { $_.Tipo }) -join '|') 'linha-total' 'rótulo Total não vira segunda pergunta'
$t = New-TabelaFalsa -Colunas 'Pedido', 'Valor' -Linhas @(@(1, 1000), @('x9', 2000), @(3, 500), @(4, 100), @(5, 100), @(6, 100), @('Total', 3800))
$n = @(Find-Achados -Tabela $t | Where-Object { $_.Tipo -eq 'numero-texto' })
Assert-Igual ($n[0].Linhas -join '|') '3' 'texto fora da linha de total continua apontado'

$p = Join-Path $Temp 'pendencias.xlsx'
$d = (LX 1 ((CT 'A1' 'Nome') + (CT 'B1' 'Valor'))) + (LX 2 ((CT 'A2' 'Ana') + (CN 'B2' '10'))) +
     (LX 3 ((CT 'A3' 'Bia') + (CN 'B3' '20'))) + (LX 4 ((CT 'A4' 'Total') + (CN 'B4' '30')))
New-XlsxFalso -Caminho $p -Abas @(@{ Nome = 'A'; Dados = $d })

$longe = Invoke-Cli @('-Acao', 'examinar', '-Arquivo', $p, '-LinhaCabecalho', '999')
Assert-Igual $longe.Codigo 2 'linha de cabeçalho que não existe'
Assert-Contem $longe.Texto '999' 'diz qual linha'

$sem = Invoke-Cli @('-Acao', 'examinar', '-Arquivo', $p)
Assert-Igual $sem.Json.achados[0].decisao $null 'sem registro, nada decidido'
$reg = Save-Json 'pend-registro.json' '{"versao":1,"decisoes":[{"tipo":"linha-total","coluna":"","escolha":"excluir"}]}'
$com = Invoke-Cli @('-Acao', 'examinar', '-Arquivo', $p, '-Registro', $reg)
Assert-Igual $com.Json.achados[0].decisao 'excluir' 'o exame marca o que já foi decidido'

$ped = Save-Json 'pend-pedido.json' '[{"tipo":"linhas","esperado":"2"}]'
$saida = Join-Path $Temp 'pend-saida'
$null = Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $p, '-Registro', $reg, '-Pedidos', $ped, '-Saida', $saida)
$doc = [IO.File]::ReadAllText((Join-Path $saida 'conferencia.md'), [Text.Encoding]::UTF8)
Assert-Contem $doc 'Linha de total da própria planilha' 'achado em palavras comuns'
Assert-Contem $doc 'deixar fora da conta' 'decisão em palavras comuns'
Assert-Igual ($doc -match 'linha-total|numero-texto|csv-formato|Decisão: excluir') $false 'sem nome técnico no documento'
