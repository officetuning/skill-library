# Tabela montada direto, sem arquivo. Valor: $null vazio; número; data; texto; @{ e = '#REF!' }; @{ sv = 1 }.
function New-TabelaFalsa {
    param([string[]]$Colunas, [object[]]$Linhas, [int]$Cabecalho = 1, [string[]]$Originais, [string[]]$Mescladas = @(),
        [string[]]$ColunasOcultas = @(), [int[]]$Ocultas = @(), $Csv = $null, [string]$Aba = 'Plan1')
    if (-not $Originais) { $Originais = $Colunas }
    $n = $Cabecalho
    $prontas = foreach ($linha in $Linhas) {
        $n++
        $celulas = foreach ($v in $linha) {
            if ($null -eq $v) { $tipo = 'vazio'; $valor = $null }
            elseif ($v -is [hashtable] -and $v.ContainsKey('e')) { $tipo = 'erro'; $valor = $v.e }
            elseif ($v -is [hashtable]) { $tipo = 'sem-valor'; $valor = $null }
            elseif ($v -is [string]) { $tipo = 'texto'; $valor = $v }
            elseif ($v -is [datetime]) { $tipo = 'data'; $valor = $v }
            else { $tipo = 'numero'; $valor = [decimal]$v }
            [pscustomobject]@{ Tipo = $tipo; Valor = $valor; Bruto = [string]$valor }
        }
        [pscustomobject]@{ Numero = $n; Oculta = ($Ocultas -contains $n); Celulas = @($celulas) }
    }
    [pscustomobject]@{ Arquivo = 'C:\falso\Folha.xlsx'; Aba = $Aba; AbaOculta = $false; LinhaCabecalho = $Cabecalho
        Colunas = $Colunas; NomesOriginais = $Originais; ColunasOcultas = $ColunasOcultas; PrimeiraColuna = 1
        Mescladas = $Mescladas; Csv = $Csv; Linhas = @($prontas) }
}

# Achado de um tipo (e coluna), ou $null.
function Get-Achado($Achados, [string]$Tipo, [string]$Coluna) {
    $Achados | Where-Object { $_.Tipo -eq $Tipo -and (-not $Coluna -or $_.Coluna -eq $Coluna) } | Select-Object -First 1
}
