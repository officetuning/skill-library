# Examina uma tabela lida por LerPlanilha.psm1. Só aponta: não altera, não soma para mostrar.
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'Motor.psm1')
Add-Motor

$script:Inv = [Globalization.CultureInfo]::InvariantCulture
$script:RotuloTotal = '^\s*((sub[\s-]*)?(total|totais)|somas?)\b'
$script:Escolhas = [ordered]@{
    'varias-abas'    = 'usar-esta', 'trocar'
    'varias-tabelas' = 'seguir-assim', 'trocar'
    'csv-formato'    = 'confirmar', 'trocar'
    'oculto'         = 'incluir', 'excluir'
    'cabecalho'      = 'confirmar', 'trocar'
    'mesclada'       = 'repetir-valor', 'manter-vazio'
    'vazio'          = @('ignorar')
    'linha-total'    = 'excluir', 'manter'
    'numero-texto'   = 'converter', 'manter'
    'decimal-misto'  = 'virgula', 'ponto'
    'data-texto'     = 'dia-mes', 'mes-dia', 'manter'
    'erro-formula'   = @('ciente')
    'sem-valor'      = @('ciente')
    'repetida'       = 'manter', 'remover-copias'
    'grafias'        = 'unir', 'manter'
    'vazio-somavel'  = @('ciente')
    'numero-longo'   = @('ciente')
    'horas'          = @('ciente')
    'coluna-mudou'   = 'ciente', 'ajustar'
}

function Get-TiposDeAchado { $script:Escolhas }

# ---------- valores escritos como texto ----------

function ConvertTo-Numero {
    param([Parameter(Mandatory)][AllowEmptyString()][string]$Texto, [Parameter(Mandatory)][ValidateSet(',', '.')][string]$Decimal)
    $l = [Guiado.Texto]::Ler($Texto)
    if ($Decimal -eq ',') { $l.Virgula } else { $l.Ponto }
}

# Que separador decimal o texto indica: ',', '.', 'ambiguo-ponto', 'ambiguo-virgula', 'inteiro',
# 'codigo' (zero à esquerda) ou $null quando não é número.
function Get-Indicio([string]$Texto) { [Guiado.Texto]::Ler($Texto).Indicio }

# 'dia-mes', 'mes-dia', 'ambigua', 'iso' ou $null quando o texto não é data.
function Get-IndicioData([string]$Texto) { [Guiado.Texto]::Ler($Texto).IndicioData }

# ---------- perfil das colunas ----------

function Test-LinhaVazia($Linha) {
    foreach ($c in $Linha.Celulas) { if ($c.Tipo -ne 'vazio') { return $false } }
    $true
}

function Get-PerfilColunas($Tabela) {
    for ($k = 0; $k -lt $Tabela.Colunas.Count; $k++) {
        $cheias = 0; $numeros = 0; $datas = 0; $codigos = 0
        $porIndicio = @{}; foreach ($nome in ',', '.', 'ambiguo-ponto', 'ambiguo-virgula') { $porIndicio[$nome] = New-Object System.Collections.Generic.List[int] }
        $porData = @{}; foreach ($nome in 'dia-mes', 'mes-dia', 'ambigua') { $porData[$nome] = New-Object System.Collections.Generic.List[int] }
        $textosData = New-Object System.Collections.ArrayList
        foreach ($linha in $Tabela.Linhas) {
            $c = $linha.Celulas[$k]
            if ($c.Tipo -eq 'vazio' -or $c.Tipo -eq 'erro' -or $c.Tipo -eq 'sem-valor') { continue }
            $cheias++
            if ($c.Tipo -eq 'numero') { $numeros++; continue }
            if ($c.Tipo -eq 'data') { $datas++; continue }
            if ($c.Tipo -ne 'texto') { continue }
            $lido = [Guiado.Texto]::Ler($c.Valor)
            $data = $lido.IndicioData
            if ($data) {
                $datas++
                [void]$textosData.Add(@{ Linha = $linha.Numero; Texto = $c.Valor; Indicio = $data })
                if ($porData.ContainsKey($data)) { $porData[$data].Add($linha.Numero) }
                continue
            }
            $indicio = $lido.Indicio
            if ($indicio -eq 'codigo') { $codigos++ }
            elseif ($indicio) {
                $numeros++
                if ($porIndicio.ContainsKey($indicio)) { $porIndicio[$indicio].Add($linha.Numero) }
            }
        }
        $tipo = 'texto'
        if (-not $cheias) { $tipo = 'vazia' }
        elseif (-not $codigos -and $numeros * 2 -gt $cheias) { $tipo = 'numero' }
        elseif ($datas * 2 -gt $cheias) { $tipo = 'data' }

        # separador decimal da coluna; $null quando é preciso perguntar
        $decimal = ','; $duvida = @()
        $v = $porIndicio[',']; $p = $porIndicio['.']
        if ($v.Count -and $p.Count) { $decimal = $null; $duvida = $p }
        elseif ($p.Count) { $decimal = '.' }
        elseif (-not $v.Count -and ($porIndicio['ambiguo-ponto'].Count -or $porIndicio['ambiguo-virgula'].Count)) {
            # "1.234" ou "1,234" sem outro valor que esclareça: pode ser milhar ou decimal
            $decimal = $null; $duvida = @(@($porIndicio['ambiguo-ponto']) + @($porIndicio['ambiguo-virgula']) | Sort-Object)
        }
        $formatoData = $null
        if ($porData['dia-mes'].Count -and -not $porData['mes-dia'].Count) { $formatoData = 'dia-mes' }
        elseif ($porData['mes-dia'].Count -and -not $porData['dia-mes'].Count) { $formatoData = 'mes-dia' }

        [pscustomobject]@{
            Indice = $k; Nome = $Tabela.Colunas[$k]; Tipo = $tipo; Decimal = $decimal; DuvidaDecimal = @($duvida)
            FormatoData = $formatoData; DataMisturada = [bool]($porData['dia-mes'].Count -and $porData['mes-dia'].Count)
            DataAmbigua = [bool]$porData['ambigua'].Count; TextosData = @($textosData)
        }
    }
}

# Número de uma célula, quando houver; texto usa o separador informado ou o que ele mesmo indicar.
function Get-NumeroCelula($Celula, [string]$Decimal) {
    if ($Celula.Tipo -eq 'numero') { return $Celula.Valor }
    if ($Celula.Tipo -ne 'texto') { return $null }
    $lido = [Guiado.Texto]::Ler($Celula.Valor)
    if (-not $Decimal) { $Decimal = if ($lido.Indicio -eq '.') { '.' } else { ',' } }
    if ($Decimal -eq ',') { $lido.Virgula } else { $lido.Ponto }
}

# ---------- achados ----------

function New-Achado($Tabela, [string]$Tipo, [string]$Coluna, [int]$Quantidade, $Linhas = @(), $Valores = @(), $Padrao = $null) {
    [pscustomobject]@{
        Tipo = $Tipo; Aba = $Tabela.Aba; Coluna = $Coluna; Quantidade = $Quantidade
        Linhas = [int[]]@($Linhas); Valores = [string[]]@($Valores); Escolhas = [string[]]@($script:Escolhas[$Tipo]); Padrao = $Padrao
    }
}

function Find-VariasTabelas($Tabela, $Perfil, $Vazias) {
    $inicios = @()
    $depoisDeVazia = $false; $comDados = $false
    foreach ($linha in $Tabela.Linhas) {
        if ($Vazias.ContainsKey($linha.Numero)) { $depoisDeVazia = $comDados; continue }
        $comDados = $true
        if (-not $depoisDeVazia) { continue }
        $depoisDeVazia = $false
        # novo cabeçalho: só textos, pelo menos dois, e algum onde deveria haver número ou data
        $textos = 0; $outros = 0; $foraDoLugar = $false
        foreach ($p in $Perfil) {
            $c = $linha.Celulas[$p.Indice]
            if ($c.Tipo -eq 'vazio') { continue }
            if ($c.Tipo -eq 'texto' -and $null -eq (Get-Indicio $c.Valor) -and -not (Get-IndicioData $c.Valor)) {
                $textos++
                if ($p.Tipo -eq 'numero' -or $p.Tipo -eq 'data') { $foraDoLugar = $true }
            }
            else { $outros++ }
        }
        if ($textos -ge 2 -and -not $outros -and $foraDoLugar) { $inicios += $linha.Numero }
    }
    if ($inicios.Count) { return New-Achado $Tabela 'varias-tabelas' '' ($inicios.Count + 1) $inicios }

    # lado a lado: coluna vazia separando dois blocos que repetem um nome de coluna
    foreach ($p in $Perfil) {
        if ($p.Tipo -ne 'vazia' -or $Tabela.NomesOriginais[$p.Indice].Trim() -or $p.Indice -eq 0 -or $p.Indice -eq $Perfil.Count - 1) { continue }
        $antes = @($Tabela.NomesOriginais[0..($p.Indice - 1)] | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        $depois = @($Tabela.NomesOriginais[($p.Indice + 1)..($Perfil.Count - 1)] | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        if (@($depois | Where-Object { $antes -contains $_ }).Count) {
            return New-Achado $Tabela 'varias-tabelas' '' 2 @($Tabela.LinhaCabecalho)
        }
    }
}

function Find-Cabecalho($Tabela, $Perfil) {
    $motivos = @()
    if ($Tabela.LinhaCabecalho -ne 1) { $motivos += "linha $($Tabela.LinhaCabecalho)" }
    foreach ($ref in $Tabela.Mescladas) {
        if ($ref -match '^[A-Z]+([0-9]+):[A-Z]+([0-9]+)$') {
            $de = [int]$Matches[1]; $ate = [int]$Matches[2]; $h = $Tabela.LinhaCabecalho
            if (($de -le $h -and $ate -ge $h) -or ($ate -eq $h - 1 -and $ref -notmatch '^A[0-9]+:')) { $motivos += 'cabeçalho em duas linhas'; break }
        }
    }
    $vistos = @{}
    for ($k = 0; $k -lt $Tabela.Colunas.Count; $k++) {
        $original = $Tabela.NomesOriginais[$k].Trim()
        if (-not $original) { if ($Perfil[$k].Tipo -ne 'vazia') { $motivos += "sem nome: $($Tabela.Colunas[$k])" } }
        elseif ($vistos.ContainsKey($original)) { $motivos += "repetido: $original" }
        else { $vistos[$original] = $true }
        if ($original) {
            $lido = [Guiado.Texto]::Ler($original)
            if ($lido.Indicio -or $lido.IndicioData) { $motivos += "parece um valor, não um nome: $original" }
            elseif ($original -match '^\s*((sub[\s-]*)?(total|totais)|somas?)\s*:?\s*$') { $motivos += "parece uma linha de total, não um nome: $original" }
        }
    }
    if ($motivos.Count) { New-Achado $Tabela 'cabecalho' '' 1 @() $motivos }
}

function Find-Mescladas($Tabela, $Perfil) {
    $porColuna = [ordered]@{}
    foreach ($ref in $Tabela.Mescladas) {
        if ($ref -notmatch '^([A-Z]+)([0-9]+):[A-Z]+([0-9]+)$') { continue }
        $de = [int]$Matches[2]; $ate = [int]$Matches[3]; $letras = $Matches[1]
        if ($de -le $Tabela.LinhaCabecalho) { continue }
        $n = 0; foreach ($l in $letras.ToCharArray()) { $n = $n * 26 + ([int]$l - 64) }
        $k = $n - $Tabela.PrimeiraColuna
        if ($k -lt 0 -or $k -ge $Tabela.Colunas.Count) { continue }
        $nome = $Tabela.Colunas[$k]
        if (-not $porColuna.Contains($nome)) { $porColuna[$nome] = @{ Quantidade = 0; Linhas = @() } }
        $porColuna[$nome].Quantidade++
        $porColuna[$nome].Linhas += @($de..$ate)
    }
    foreach ($nome in $porColuna.Keys) {
        $aviso = @(); $padrao = $null
        if (@($Perfil | Where-Object { $_.Nome -eq $nome -and $_.Tipo -eq 'numero' }).Count) {
            $aviso = @('coluna de números: repetir o valor multiplica a soma pelo número de linhas juntadas'); $padrao = 'manter-vazio'
        }
        New-Achado $Tabela 'mesclada' $nome $porColuna[$nome].Quantidade $porColuna[$nome].Linhas $aviso $padrao
    }
}

# Linhas de total: pelo rótulo, ou sem algum texto e com número igual à soma das linhas acima.
function Find-LinhasTotal($Tabela, $Perfil, $Vazias) {
    $numericas = @($Perfil | Where-Object { $_.Tipo -eq 'numero' })
    $textuais = @($Perfil | Where-Object { $_.Tipo -eq 'texto' })
    $bloco = @{}; $geral = @{}
    foreach ($p in $numericas) { $bloco[$p.Indice] = @{ Soma = [decimal]0; N = 0 }; $geral[$p.Indice] = @{ Soma = [decimal]0; N = 0 } }
    foreach ($linha in $Tabela.Linhas) {
        if ($Vazias.ContainsKey($linha.Numero)) { continue }
        $total = $false
        foreach ($c in $linha.Celulas) {
            if ($c.Tipo -eq 'texto' -and $c.Valor -match $script:RotuloTotal) { $total = $true; break }
        }
        $faltaTexto = $false
        if (-not $total) { foreach ($p in $textuais) { if ($linha.Celulas[$p.Indice].Tipo -eq 'vazio') { $faltaTexto = $true; break } } }
        if ($faltaTexto) {
            foreach ($p in $numericas) {
                $v = Get-NumeroCelula $linha.Celulas[$p.Indice] $p.Decimal
                if ($null -eq $v -or $v -eq 0) { continue }
                if (($bloco[$p.Indice].N -ge 2 -and $v -eq $bloco[$p.Indice].Soma) -or ($geral[$p.Indice].N -ge 2 -and $v -eq $geral[$p.Indice].Soma)) { $total = $true; break }
            }
        }
        foreach ($p in $numericas) {
            if ($total) { $bloco[$p.Indice].Soma = 0; $bloco[$p.Indice].N = 0; continue }
            $v = Get-NumeroCelula $linha.Celulas[$p.Indice] $p.Decimal
            if ($null -eq $v) { continue }
            foreach ($acumulado in $bloco[$p.Indice], $geral[$p.Indice]) { $acumulado.Soma += $v; $acumulado.N++ }
        }
        if ($total) { $linha.Numero }
    }
}

function Get-ChaveLinha($Linha) {
    $partes = foreach ($c in $Linha.Celulas) {
        $valor = if ($c.Tipo -eq 'data') { $c.Valor.ToString('o') } elseif ($null -eq $c.Valor) { '' } else { [Convert]::ToString($c.Valor, $script:Inv) }
        "$($c.Tipo)$([char]31)$valor"
    }
    $partes -join [char]30
}

# Chave que ignora maiúsculas, acentos e espaços sobrando.
function Get-ChaveGrafia([string]$Texto) {
    $decomposto = $Texto.Trim().ToLowerInvariant().Normalize([Text.NormalizationForm]::FormD)
    ($decomposto -replace '\p{Mn}', '' -replace '\s+', ' ')
}

function Find-Grafias($Tabela, $Perfil, $Ignorar) {
    foreach ($p in $Perfil) {
        if ($p.Tipo -ne 'texto') { continue }
        $grupos = [ordered]@{}
        foreach ($linha in $Tabela.Linhas) {
            $c = $linha.Celulas[$p.Indice]
            if ($c.Tipo -ne 'texto' -or $Ignorar.ContainsKey($linha.Numero)) { continue }
            $chave = Get-ChaveGrafia $c.Valor
            if (-not $grupos.Contains($chave)) { $grupos[$chave] = New-Object 'System.Collections.Generic.Dictionary[string,System.Collections.ArrayList]' ([StringComparer]::Ordinal) }
            if (-not $grupos[$chave].ContainsKey($c.Valor)) { $grupos[$chave][$c.Valor] = New-Object System.Collections.ArrayList }
            [void]$grupos[$chave][$c.Valor].Add($linha.Numero)
        }
        $valores = @(); $linhas = @()
        foreach ($grupo in $grupos.Values) {
            if ($grupo.Count -lt 2) { continue }
            # a grafia mais frequente primeiro; as outras são as linhas apontadas
            $ordem = @($grupo.Keys | Sort-Object @{ Expression = { $grupo[$_].Count }; Descending = $true }, @{ Expression = { $grupo[$_][0] } })
            $valores += $ordem -join ' | '
            foreach ($variante in $ordem[1..($ordem.Count - 1)]) { $linhas += @($grupo[$variante]) }
        }
        if ($valores.Count) { New-Achado $Tabela 'grafias' $p.Nome $valores.Count @($linhas | Sort-Object) $valores }
    }
}

function Find-Achados {
    param([Parameter(Mandatory)]$Tabela, [object[]]$Abas, $Registro)
    $perfil = @(Get-PerfilColunas $Tabela)
    $achados = New-Object System.Collections.ArrayList
    function Add-Achado($a) { foreach ($x in @($a)) { if ($x) { [void]$achados.Add($x) } } }
    $linhaVazia = @{}; foreach ($linha in $Tabela.Linhas) { if (Test-LinhaVazia $linha) { $linhaVazia[$linha.Numero] = $true } }

    $comDados = @($Abas | Where-Object { $_ -and $_.Linhas -gt 0 })
    if ($comDados.Count -gt 1) { Add-Achado (New-Achado $Tabela 'varias-abas' '' $comDados.Count @() @($comDados | ForEach-Object { $_.Nome })) }
    Add-Achado (Find-VariasTabelas $Tabela $perfil $linhaVazia)
    if ($Tabela.Csv) {
        $sep = if ($Tabela.Csv.Separador -eq "`t") { 'tabulação' } else { $Tabela.Csv.Separador }
        Add-Achado (New-Achado $Tabela 'csv-formato' '' 1 @() @("separador: $sep", "codificação: $($Tabela.Csv.Codificacao)"))
    }

    $linhasOcultas = @($Tabela.Linhas | Where-Object { $_.Oculta -and -not $linhaVazia.ContainsKey($_.Numero) } | ForEach-Object { $_.Numero })
    $abasOcultas = @($Abas | Where-Object { $_ -and $_.Oculta }).Count
    if (-not $abasOcultas -and $Tabela.PSObject.Properties['AbaOculta'] -and $Tabela.AbaOculta) { $abasOcultas = 1 }
    $ocultos = $linhasOcultas.Count + $Tabela.ColunasOcultas.Count + $abasOcultas
    if ($ocultos) { Add-Achado (New-Achado $Tabela 'oculto' '' $ocultos $linhasOcultas) }

    Add-Achado (Find-Cabecalho $Tabela $perfil)
    Add-Achado @(Find-Mescladas $Tabela $perfil)

    $vazias = @($linhaVazia.Keys | Sort-Object)
    $colunasVazias = @($perfil | Where-Object { $_.Tipo -eq 'vazia' }).Count
    if ($vazias.Count + $colunasVazias) { Add-Achado (New-Achado $Tabela 'vazio' '' ($vazias.Count + $colunasVazias) $vazias) }

    $totais = @(Find-LinhasTotal $Tabela $perfil $linhaVazia)
    if ($totais.Count) { Add-Achado (New-Achado $Tabela 'linha-total' '' $totais.Count $totais) }
    $ignorar = @{}; foreach ($n in $totais) { $ignorar[$n] = $true }

    # uma passada por coluna para os problemas de valor
    $porColuna = @{}
    foreach ($tipo in 'numero-texto', 'erro-formula', 'sem-valor', 'vazio-somavel', 'numero-longo', 'horas') { $porColuna[$tipo] = New-Object System.Collections.ArrayList }
    foreach ($p in $perfil) {
        $texto = New-Object System.Collections.Generic.List[int]; $erro = New-Object System.Collections.Generic.List[int]
        $semValor = New-Object System.Collections.Generic.List[int]; $vazio = New-Object System.Collections.Generic.List[int]
        $longo = New-Object System.Collections.Generic.List[int]; $comHora = New-Object System.Collections.Generic.List[int]; $exemplos = @()
        foreach ($linha in $Tabela.Linhas) {
            if ($linhaVazia.ContainsKey($linha.Numero)) { continue }
            $c = $linha.Celulas[$p.Indice]
            if ($c.Tipo -eq 'erro') { $erro.Add($linha.Numero) }
            elseif ($c.Tipo -eq 'sem-valor') { $semValor.Add($linha.Numero) }
            elseif ($c.Tipo -eq 'hora') { $comHora.Add($linha.Numero) }
            if ($p.Tipo -ne 'numero') { continue }
            # "Total" numa coluna de números é o rótulo da linha, já perguntado em linha-total
            if ($ignorar.ContainsKey($linha.Numero) -and $c.Tipo -eq 'texto' -and $c.Valor -match $script:RotuloTotal) { continue }
            if ($c.Tipo -eq 'vazio') { if (-not $ignorar.ContainsKey($linha.Numero)) { $vazio.Add($linha.Numero) } }
            elseif ($c.Tipo -eq 'numero') { if ([math]::Abs($c.Valor) -ge [decimal]1000000000000000) { $longo.Add($linha.Numero) } }
            elseif ($c.Tipo -eq 'texto') {
                $lido = [Guiado.Texto]::Ler($c.Valor)
                if ($lido.Digitos -and ($lido.Digitos -replace '[.,]', '').Length -gt 15) { $longo.Add($linha.Numero) }
                # no CSV todo número chega como texto: só interessa o que não vira número
                if (-not $Tabela.Csv -or $null -eq $lido.Indicio) {
                    $texto.Add($linha.Numero)
                    if ($exemplos.Count -lt 5) { $exemplos += $c.Valor }
                }
            }
        }
        if ($texto.Count) { [void]$porColuna['numero-texto'].Add((New-Achado $Tabela 'numero-texto' $p.Nome $texto.Count $texto $exemplos)) }
        if ($erro.Count) { [void]$porColuna['erro-formula'].Add((New-Achado $Tabela 'erro-formula' $p.Nome $erro.Count $erro)) }
        if ($semValor.Count) { [void]$porColuna['sem-valor'].Add((New-Achado $Tabela 'sem-valor' $p.Nome $semValor.Count $semValor)) }
        if ($vazio.Count) { [void]$porColuna['vazio-somavel'].Add((New-Achado $Tabela 'vazio-somavel' $p.Nome $vazio.Count $vazio)) }
        if ($longo.Count) { [void]$porColuna['numero-longo'].Add((New-Achado $Tabela 'numero-longo' $p.Nome $longo.Count $longo)) }
        if ($comHora.Count) { [void]$porColuna['horas'].Add((New-Achado $Tabela 'horas' $p.Nome $comHora.Count $comHora)) }
    }
    Add-Achado @($porColuna['numero-texto'])
    foreach ($p in $perfil) {
        if ($p.Tipo -eq 'numero' -and -not $p.Decimal) { Add-Achado (New-Achado $Tabela 'decimal-misto' $p.Nome $p.DuvidaDecimal.Count $p.DuvidaDecimal) }
    }
    foreach ($p in $perfil) {
        if ($p.Tipo -ne 'data' -or -not $p.TextosData.Count) { continue }
        # no CSV a data é sempre texto: pergunta só quando há dúvida
        if ($Tabela.Csv -and -not $p.DataMisturada -and ($p.FormatoData -or -not $p.DataAmbigua)) { continue }
        Add-Achado (New-Achado $Tabela 'data-texto' $p.Nome $p.TextosData.Count @($p.TextosData | ForEach-Object { $_.Linha }) @($p.TextosData | Select-Object -First 5 | ForEach-Object { $_.Texto }) $p.FormatoData)
    }
    Add-Achado @($porColuna['erro-formula'])
    Add-Achado @($porColuna['sem-valor'])

    $vistas = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
    $copias = New-Object System.Collections.Generic.List[int]
    foreach ($linha in $Tabela.Linhas) {
        if ($linhaVazia.ContainsKey($linha.Numero) -or $ignorar.ContainsKey($linha.Numero)) { continue }
        if (-not $vistas.Add((Get-ChaveLinha $linha))) { $copias.Add($linha.Numero) }
    }
    # tabela de uma coluna repete valores por natureza
    if ($copias.Count -and $Tabela.Colunas.Count -gt 1) { Add-Achado (New-Achado $Tabela 'repetida' '' $copias.Count $copias) }

    Add-Achado @(Find-Grafias $Tabela $perfil $ignorar)
    Add-Achado @($porColuna['vazio-somavel'])
    Add-Achado @($porColuna['numero-longo'])
    Add-Achado @($porColuna['horas'])

    if ($Registro -and $Registro.PSObject.Properties['colunas'] -and $Registro.colunas) {
        $antes = @($Registro.colunas)
        $mudou = @($antes | Where-Object { $Tabela.Colunas -cnotcontains $_ } | ForEach-Object { "saiu: $_" })
        $mudou += @($Tabela.Colunas | Where-Object { $antes -cnotcontains $_ } | ForEach-Object { "entrou: $_" })
        if ($mudou.Count) { Add-Achado (New-Achado $Tabela 'coluna-mudou' '' $mudou.Count @() $mudou) }
    }
    $achados.ToArray()
}

Export-ModuleMember -Function Find-Achados, ConvertTo-Numero, Get-Indicio, Get-IndicioData, Get-PerfilColunas, Get-NumeroCelula, Get-ChaveGrafia, Get-ChaveLinha, Test-LinhaVazia, Get-TiposDeAchado
