Import-Module (Join-Path $PSScriptRoot '..\ExaminarPlanilha.psm1') -Force
. (Join-Path $PSScriptRoot 'Tabela.ps1')
function Assert-Achado($Achados, [string]$Tipo, [string]$Coluna, [int]$Quantidade, [string]$Linhas, [string]$Nome) {
    $a = Get-Achado $Achados $Tipo $Coluna
    $obtido = if ($a) { "$($a.Quantidade) / $($a.Linhas -join ',')" } else { 'sem achado' }
    Assert-Igual $obtido "$Quantidade / $Linhas" $Nome
}

# ---------- números em texto ----------
Assert-Igual (ConvertTo-Numero 'R$ 84.310,00' ',') ([decimal]84310) 'moeda'
Assert-Igual (ConvertTo-Numero '(1.234,56)' ',') ([decimal]-1234.56) 'negativo entre parênteses'
Assert-Igual (ConvertTo-Numero '-1,00' ',') ([decimal]-1) 'sinal'
Assert-Igual (ConvertTo-Numero '1,234.56' '.') ([decimal]1234.56) 'ponto decimal'
Assert-Igual (ConvertTo-Numero '12%' ',') $null 'percentual não vira número'
Assert-Igual (ConvertTo-Numero '-' ',') $null 'traço sozinho'
Assert-Igual (ConvertTo-Numero '1.23,4' ',') $null 'milhar fora do lugar'
Assert-Igual (ConvertTo-Numero '12 caixas' ',') $null 'texto com número'

# ---------- arquivo limpo e armadilhas ----------
$limpa = New-TabelaFalsa -Colunas 'Código', 'Nome', 'Setor', 'Admissão', 'Qtd', 'Salário' -Linhas @(
    @('007', 'Totalino', 'RH', ([datetime]'2026-01-02'), 1, 1000),
    @('008', 'Ana', 'TI', ([datetime]'2026-01-03'), 2, 2000),
    @('009', 'Ana', 'TI', ([datetime]'2026-01-03'), 3, 3000))
Assert-Igual @(Find-Achados -Tabela $limpa).Count 0 'arquivo limpo sem achado (007, Totalino, 1+2=3, linhas parecidas)'

# ---------- um problema de cada tipo ----------
$t = New-TabelaFalsa -Colunas 'Nome', 'Setor', 'Salário' -Linhas @(
    @('Ana', 'RH', 1000.1),
    @('Bia', 'rh ', '2.000,20'),
    @($null, $null, $null),
    @('Caio', 'TI', $null),
    @('Ana', 'RH', 1000.1),
    @('Total geral', $null, 6000.60),
    @('Davi', 'TI', @{ e = '#REF!' }),
    @('Eva', 'TI', @{ sv = 1 }),
    @('Fabio', 'TI', 5),
    @('Gil', 'TI', 7),
    @('Hugo', 'TI', 8)) -Ocultas 5
$a = @(Find-Achados -Tabela $t)
Assert-Achado $a 'vazio' '' 1 '4' 'linha vazia'
Assert-Achado $a 'oculto' '' 1 '5' 'linha oculta'
Assert-Achado $a 'linha-total' '' 1 '7' 'total pelo rótulo'
Assert-Achado $a 'numero-texto' 'Salário' 1 '3' 'número como texto'
Assert-Achado $a 'erro-formula' 'Salário' 1 '8' 'erro de fórmula'
Assert-Achado $a 'sem-valor' 'Salário' 1 '9' 'fórmula sem valor'
Assert-Achado $a 'repetida' '' 1 '6' 'linha repetida'
Assert-Achado $a 'grafias' 'Setor' 1 '3' 'grafias'
Assert-Achado $a 'vazio-somavel' 'Salário' 1 '5' 'vazio em coluna que se soma'
Assert-Igual ((Get-Achado $a 'grafias').Valores -join ';') 'RH | rh ' 'mostra as grafias'
Assert-Igual ((Get-Achado $a 'numero-texto').Valores -join ';') '2.000,20' 'exemplo do texto'
Assert-Igual ((Get-Achado $a 'linha-total').Escolhas -join ',') 'excluir,manter' 'escolhas'
Assert-Igual (Get-Achado $a 'linha-total').Aba 'Plan1' 'aba no achado'
Assert-Igual (($a | ConvertTo-Json -Depth 6) -match '6000|9000') $false 'achados não revelam somas nem o total'

$soma = New-TabelaFalsa -Colunas 'Nome', 'Valor' -Linhas @(@('a', 10), @('b', 20), @($null, 30), @('c', 4), @('d', 5), @($null, 9), @($null, 39))
Assert-Achado (Find-Achados -Tabela $soma) 'linha-total' '' 3 '4,7,8' 'total sem rótulo, subtotal e geral'

$dm = New-TabelaFalsa -Colunas 'Item', 'Valor' -Linhas @(@('a', '1,50'), @('b', '2.50'), @('c', 3))
Assert-Achado (Find-Achados -Tabela $dm) 'decimal-misto' 'Valor' 1 '3' 'vírgula e ponto'
$formato = [pscustomobject]@{ Separador = ';'; Codificacao = 'utf-8' }
$amb = New-TabelaFalsa -Colunas 'Item', 'Valor' -Linhas @(@('a', '1.234'), @('b', '2.500')) -Csv $formato
Assert-Achado (Find-Achados -Tabela $amb) 'decimal-misto' 'Valor' 2 '2,3' 'ponto ambíguo pergunta'
$milhar = New-TabelaFalsa -Colunas 'Item', 'Valor' -Linhas @(@('a', '1.234'), @('b', '2,50')) -Csv $formato
Assert-Igual (Get-Achado (Find-Achados -Tabela $milhar) 'decimal-misto') $null 'ponto de milhar quando há vírgula decimal'

$dt = New-TabelaFalsa -Colunas 'Item', 'Dia' -Linhas @(@('a', ([datetime]'2026-01-02')), @('b', '03/04/2026'), @('c', ([datetime]'2026-01-05')))
$ad = Get-Achado (Find-Achados -Tabela $dt) 'data-texto'
Assert-Igual "$($ad.Quantidade) / $($ad.Linhas)" '1 / 3' 'data como texto'
Assert-Igual $ad.Padrao $null 'data ambígua não tem padrão'
$dt2 = New-TabelaFalsa -Colunas 'Item', 'Dia' -Linhas @(@('a', '25/04/2026'), @('b', '03/04/2026'), @('c', ([datetime]'2026-01-05')))
Assert-Igual (Get-Achado (Find-Achados -Tabela $dt2) 'data-texto').Padrao 'dia-mes' 'dia maior que 12 indica o formato'
$dtc = New-TabelaFalsa -Colunas 'Item', 'Dia' -Csv $formato -Linhas @(@('a', '03/04/2026'), @('b', '05/06/2026'))
Assert-Achado (Find-Achados -Tabela $dtc) 'data-texto' 'Dia' 2 '2,3' 'CSV com data ambígua pergunta'

$cab = New-TabelaFalsa -Colunas 'Nome', 'Coluna B', 'Valor', 'Valor (2)' -Originais 'Nome', '', 'Valor', 'Valor' -Cabecalho 3 -Mescladas 'C2:D2', 'A5:A6' -Linhas @(
    @('x', 'y', 1, 2), @('z', 'w', 3, 4), @($null, 'k', 5, 6))
$ac = @(Find-Achados -Tabela $cab)
$c = Get-Achado $ac 'cabecalho'
Assert-Contem ($c.Valores -join ';') 'linha 3' 'cabeçalho fora da linha 1'
Assert-Contem ($c.Valores -join ';') 'duas linhas' 'duas linhas'
Assert-Contem ($c.Valores -join ';') 'sem nome: Coluna B' 'nome vazio'
Assert-Contem ($c.Valores -join ';') 'repetido: Valor' 'nome repetido'
Assert-Achado $ac 'mesclada' 'Nome' 1 '5,6' 'mesclada nos dados'

# cabeçalho escolhido numa linha de total: avisa que as linhas acima ficaram de fora
$tot = New-TabelaFalsa -Colunas 'Total', 'Valor' -Cabecalho 4 -Linhas @(@('x', 1), @('y', 2))
$ct = Get-Achado @(Find-Achados -Tabela $tot) 'cabecalho'
Assert-Contem ($ct.Valores -join ';') 'parece uma linha de total, não um nome: Total' 'cabeçalho em linha de total'

$ocu = New-TabelaFalsa -Colunas 'A', 'B', 'Coluna C' -Originais 'A', 'B', '' -ColunasOcultas 'B' -Linhas @(@('x', 1, $null), @('y', 2, $null))
$ao = @(Find-Achados -Tabela $ocu -Abas @([pscustomobject]@{ Nome = 'Plan1'; Oculta = $false; Linhas = 3; Colunas = 2 },
        [pscustomobject]@{ Nome = 'Outra'; Oculta = $true; Linhas = 4; Colunas = 2 }, [pscustomobject]@{ Nome = 'Nada'; Oculta = $false; Linhas = 0; Colunas = 0 }))
Assert-Achado $ao 'varias-abas' '' 2 '' 'várias abas com dados'
Assert-Achado $ao 'oculto' '' 2 '' 'coluna e aba ocultas'
Assert-Achado $ao 'vazio' '' 1 '' 'coluna vazia'
Assert-Igual (Get-Achado $ao 'cabecalho') $null 'coluna toda vazia não é problema de cabeçalho'

$duas = New-TabelaFalsa -Colunas 'Nome', 'Valor' -Linhas @(@('a', 1), @('b', 2), @($null, $null), @('Produto', 'Preço'), @('x', 10))
Assert-Achado (Find-Achados -Tabela $duas) 'varias-tabelas' '' 2 '5' 'segunda tabela abaixo'
$lado = New-TabelaFalsa -Colunas 'Nome', 'Valor', 'Coluna C', 'Nome (2)' -Originais 'Nome', 'Valor', '', 'Nome' -Linhas @(
    @('a', 1, $null, 'x'), @('b', 2, $null, $null))
Assert-Achado (Find-Achados -Tabela $lado) 'varias-tabelas' '' 2 '1' 'segunda tabela ao lado'

$longo = New-TabelaFalsa -Colunas 'Item', 'Chave' -Linhas @(@('a', 1234567890123456), @('b', 5))
Assert-Achado (Find-Achados -Tabela $longo) 'numero-longo' 'Chave' 1 '2' 'mais de 15 dígitos'

$csv = [pscustomobject]@{ Separador = ';'; Codificacao = 'windows-1252' }
$tc = New-TabelaFalsa -Colunas 'Item', 'Valor', 'Dia' -Csv $csv -Linhas @(@('a', '1.000,10', '25/03/2026'), @('b', '2,00', '02/03/2026'), @('c', 'abc', '03/03/2026'), @('d', '5', '04/03/2026'))
$av = @(Find-Achados -Tabela $tc)
Assert-Achado $av 'numero-texto' 'Valor' 1 '4' 'no CSV só o que não vira número'
Assert-Igual (Get-Achado $av 'data-texto') $null 'data de CSV sem dúvida não pergunta'
Assert-Contem ((Get-Achado $av 'csv-formato').Valores -join ';') 'windows-1252' 'formato do CSV'
Assert-Igual $av.Count 2 'CSV não gera outros achados'

$reg = [pscustomobject]@{ colunas = @('Nome', 'Setor', 'Salario') }
$mu = Get-Achado (Find-Achados -Tabela $t -Registro $reg) 'coluna-mudou'
Assert-Igual $mu.Quantidade 2 'coluna renomeada conta saída e entrada'
Assert-Igual ($mu.Valores -join ';') 'saiu: Salario;entrou: Salário' 'diz o que mudou'

$semColunas = [pscustomobject]@{ versao = 1; decisoes = @() }
Assert-Igual (Get-Erro { Find-Achados -Tabela $limpa -Registro $semColunas }) '' 'registro escrito sem a lista de colunas'
