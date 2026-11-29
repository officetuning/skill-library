# Lê .xlsx/.xlsm (só os dados) sem Excel e sem instalação. Nunca abre o original para escrita.
# Erros para a pessoa começam com "NAOLE:".
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression

$script:Inv = [Globalization.CultureInfo]::InvariantCulture

function Resolve-Arquivo([string]$Caminho) {
    if (-not (Test-Path -LiteralPath $Caminho -PathType Leaf)) { throw "NAOLE: não encontrei o arquivo '$Caminho'." }
    (Resolve-Path -LiteralPath $Caminho).ProviderPath
}

function Open-SomenteLeitura([string]$Completo) {
    try { [IO.File]::Open($Completo, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite) }
    catch { throw "NAOLE: não consegui abrir o arquivo. Feche o programa que o está usando e tente de novo." }
}

function Read-Parte($Zip, [string]$Nome, [scriptblock]$Acao) {
    $entrada = $Zip.GetEntry($Nome)
    if (-not $entrada) { return }
    $fluxo = $entrada.Open()
    try {
        $leitor = [Xml.XmlReader]::Create($fluxo)
        try { & $Acao $leitor } finally { $leitor.Dispose() }
    }
    finally { $fluxo.Dispose() }
}

function ConvertTo-IndiceColuna([string]$Referencia) {
    $n = 0
    foreach ($letra in $Referencia.ToUpperInvariant().ToCharArray()) {
        if ($letra -lt 'A' -or $letra -gt 'Z') { break }
        $n = $n * 26 + ([int]$letra - 64)
    }
    $n
}

function ConvertTo-LetraColuna([int]$Indice) {
    $letras = ''
    while ($Indice -gt 0) {
        $resto = ($Indice - 1) % 26
        $letras = [string][char](65 + $resto) + $letras
        $Indice = [int][math]::Floor(($Indice - 1) / 26)
    }
    $letras
}

function Test-FormatoData([int]$Id, $Proprios) {
    if (($Id -ge 14 -and $Id -le 22) -or ($Id -ge 45 -and $Id -le 47)) { return $true }
    if (-not $Proprios.ContainsKey($Id)) { return $false }
    # fora de aspas, colchetes e caracteres escapados
    $limpo = $Proprios[$Id] -replace '"[^"]*"', '' -replace '\[[^\]]*\]', '' -replace '[\\_*].', ''
    $limpo -match '[dmy]'
}

function Read-Livro($Zip) {
    $livro = @{ Abas = New-Object System.Collections.ArrayList; Data1904 = $false; Textos = New-Object System.Collections.ArrayList; EstiloData = @() }
    $alvos = @{}
    Read-Parte $Zip 'xl/_rels/workbook.xml.rels' {
        param($r)
        while ($r.Read()) {
            if ($r.NodeType -eq 'Element' -and $r.LocalName -eq 'Relationship') {
                $alvo = $r.GetAttribute('Target')
                $alvo = if ($alvo.StartsWith('/')) { $alvo.TrimStart('/') } else { "xl/$alvo" }
                $alvos[$r.GetAttribute('Id')] = $alvo
            }
        }
    }
    Read-Parte $Zip 'xl/workbook.xml' {
        param($r)
        while ($r.Read()) {
            if ($r.NodeType -ne 'Element') { continue }
            if ($r.LocalName -eq 'workbookPr') { $livro.Data1904 = @('1', 'true') -contains $r.GetAttribute('date1904') }
            elseif ($r.LocalName -eq 'sheet') {
                $id = $r.GetAttribute('id', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships')
                [void]$livro.Abas.Add(@{ Nome = $r.GetAttribute('name'); Parte = $alvos[$id]; Oculta = [bool]$r.GetAttribute('state') -and $r.GetAttribute('state') -ne 'visible' })
            }
        }
    }
    if (-not $livro.Abas.Count) { throw 'NAOLE: o arquivo não tem abas legíveis. Abra no Excel e salve como .xlsx.' }
    Read-Parte $Zip 'xl/sharedStrings.xml' {
        param($r)
        $texto = $null; $dentro = $false; $fonetica = 0
        while ($r.Read()) {
            switch ($r.NodeType.ToString()) {
                'Element' {
                    if ($r.LocalName -eq 'si') { $texto = New-Object Text.StringBuilder; if ($r.IsEmptyElement) { [void]$livro.Textos.Add('') } }
                    elseif ($r.LocalName -eq 'rPh' -and -not $r.IsEmptyElement) { $fonetica++ }
                    elseif ($r.LocalName -eq 't') { $dentro = -not $r.IsEmptyElement }
                }
                'EndElement' {
                    if ($r.LocalName -eq 'si') { [void]$livro.Textos.Add($texto.ToString()) }
                    elseif ($r.LocalName -eq 'rPh') { $fonetica-- }
                    elseif ($r.LocalName -eq 't') { $dentro = $false }
                }
                { @('Text', 'CDATA', 'Whitespace', 'SignificantWhitespace') -contains $_ } {
                    if ($dentro -and -not $fonetica) { [void]$texto.Append($r.Value) }
                }
            }
        }
    }
    $proprios = @{}
    $estilos = New-Object System.Collections.ArrayList
    Read-Parte $Zip 'xl/styles.xml' {
        param($r)
        $emCelulas = $false
        while ($r.Read()) {
            if ($r.NodeType -eq 'Element') {
                if ($r.LocalName -eq 'numFmt') { $proprios[[int]$r.GetAttribute('numFmtId')] = $r.GetAttribute('formatCode') }
                elseif ($r.LocalName -eq 'cellXfs') { $emCelulas = $true }
                elseif ($r.LocalName -eq 'xf' -and $emCelulas) { [void]$estilos.Add([int]('0' + $r.GetAttribute('numFmtId'))) }
            }
            elseif ($r.NodeType -eq 'EndElement' -and $r.LocalName -eq 'cellXfs') { $emCelulas = $false }
        }
    }
    $livro.EstiloData = @($estilos | ForEach-Object { Test-FormatoData $_ $proprios })
    $livro
}

function New-Celula([string]$Tipo, $Valor, [string]$Bruto) {
    [pscustomobject]@{ Tipo = $Tipo; Valor = $Valor; Bruto = $Bruto }
}

function ConvertTo-Celula($Livro, [string]$Tipo, [int]$Estilo, $Valor, [bool]$Formula, [string]$Embutido) {
    if ($Tipo -eq 'inlineStr') { $Valor = $Embutido }
    if ($null -eq $Valor) {
        if ($Formula) { return New-Celula 'sem-valor' $null '' }
        return New-Celula 'vazio' $null ''
    }
    switch ($Tipo) {
        'e' { return New-Celula 'erro' $Valor $Valor }
        'b' { return New-Celula 'booleano' ($Valor -eq '1') $Valor }
        's' { $Valor = [string]$Livro.Textos[[int]$Valor]; $Tipo = 'str' }
        'd' { return New-Celula 'data' ([datetime]::Parse($Valor, $script:Inv)) $Valor }
    }
    if ($Tipo -eq 'str' -or $Tipo -eq 'inlineStr') {
        if ($Valor.Trim() -eq '') { return New-Celula 'vazio' $null $Valor }
        return New-Celula 'texto' $Valor $Valor
    }
    if ($Valor -eq '') { return New-Celula 'vazio' $null '' }
    $real = [double]::Parse($Valor, [Globalization.NumberStyles]::Float, $script:Inv)
    if ($Estilo -lt $Livro.EstiloData.Count -and $Livro.EstiloData[$Estilo] -and $real -ge 0 -and $real -lt 2958466) {
        $base = if ($Livro.Data1904) { New-Object datetime 1904, 1, 1 } else { New-Object datetime 1899, 12, 30 }
        return New-Celula 'data' ($base.AddDays($real)) $Valor
    }
    # 15 dígitos significativos, como o Excel mostra: tira o resíduo do ponto flutuante
    $exato = [decimal]0
    if ([decimal]::TryParse($real.ToString('G15', $script:Inv), [Globalization.NumberStyles]::Float, $script:Inv, [ref]$exato)) {
        return New-Celula 'numero' $exato $Valor
    }
    New-Celula 'texto' $Valor $Valor
}

function Read-Folha($Zip, $Livro, $Aba) {
    $folha = @{ Linhas = @{}; Mescladas = New-Object System.Collections.ArrayList; ColunasOcultas = @{} }
    Read-Parte $Zip $Aba.Parte {
        param($r)
        $numero = 0; $coluna = 0; $linha = $null; $dentro = ''
        $tipo = ''; $estilo = 0; $valor = $null; $formula = $false; $embutido = $null
        while ($r.Read()) {
            switch ($r.NodeType.ToString()) {
                'Element' {
                    switch ($r.LocalName) {
                        'row' {
                            $ref = $r.GetAttribute('r')
                            $numero = if ($ref) { [int]$ref } else { $numero + 1 }
                            $coluna = 0
                            $linha = @{ Oculta = @('1', 'true') -contains $r.GetAttribute('hidden'); Celulas = @{} }
                            $folha.Linhas[$numero] = $linha
                        }
                        'c' {
                            $ref = $r.GetAttribute('r')
                            $coluna = if ($ref) { ConvertTo-IndiceColuna $ref } else { $coluna + 1 }
                            $tipo = [string]$r.GetAttribute('t')
                            $estilo = [int]('0' + $r.GetAttribute('s'))
                            $valor = $null; $formula = $false; $embutido = $null
                        }
                        'v' { if (-not $r.IsEmptyElement) { $dentro = 'v'; $valor = '' } }
                        'f' { $formula = $true }
                        'is' { $embutido = '' }
                        't' { if (-not $r.IsEmptyElement) { $dentro = 't' } }
                        'rPh' { if (-not $r.IsEmptyElement) { $r.Skip() } }
                        'mergeCell' { [void]$folha.Mescladas.Add($r.GetAttribute('ref')) }
                        'col' {
                            if (@('1', 'true') -contains $r.GetAttribute('hidden')) {
                                $ate = [math]::Min([int]$r.GetAttribute('max'), 16384)
                                for ($i = [int]$r.GetAttribute('min'); $i -le $ate; $i++) { $folha.ColunasOcultas[$i] = $true }
                            }
                        }
                    }
                }
                'EndElement' {
                    if ($r.LocalName -eq 'c') {
                        $celula = ConvertTo-Celula $Livro $tipo $estilo $valor $formula $embutido
                        if ($celula.Tipo -ne 'vazio') { $linha.Celulas[$coluna] = $celula }
                    }
                    elseif ($r.LocalName -eq 'v' -or $r.LocalName -eq 't') { $dentro = '' }
                }
                { @('Text', 'CDATA', 'Whitespace', 'SignificantWhitespace') -contains $_ } {
                    if ($dentro -eq 'v') { $valor += $r.Value }
                    elseif ($dentro -eq 't') { $embutido += $r.Value }
                }
            }
        }
    }
    $folha
}

function Open-Xlsx([string]$Completo, [scriptblock]$Acao) {
    $fluxo = Open-SomenteLeitura $Completo
    try {
        $inicio = New-Object byte[] 4
        [void]$fluxo.Read($inicio, 0, 4)
        if ($inicio[0] -eq 0xD0 -and $inicio[1] -eq 0xCF) {
            throw 'NAOLE: o arquivo tem senha ou está no formato antigo do Excel (.xls). Salve uma cópia sem senha, como .xlsx.'
        }
        $fluxo.Position = 0
        try { $zip = New-Object IO.Compression.ZipArchive($fluxo, [IO.Compression.ZipArchiveMode]::Read) }
        catch { throw 'NAOLE: o arquivo parece danificado ou não é uma planilha .xlsx.' }
        try { & $Acao $zip }
        catch {
            if ($_.Exception.Message.StartsWith('NAOLE:')) { throw }
            throw "NAOLE: não consegui entender o conteúdo da planilha ($($_.Exception.Message))."
        }
        finally { $zip.Dispose() }
    }
    finally { $fluxo.Dispose() }
}

function Get-ColunasUsadas($Folha) {
    $usadas = @{}
    foreach ($linha in $Folha.Linhas.Values) { foreach ($c in $linha.Celulas.Keys) { $usadas[$c] = $true } }
    , @($usadas.Keys | Sort-Object)
}

function Get-LinhasUsadas($Folha) {
    , @($Folha.Linhas.Keys | Where-Object { $Folha.Linhas[$_].Celulas.Count } | Sort-Object)
}

function Get-Abas {
    param([Parameter(Mandatory)][string]$Caminho)
    $completo = Resolve-Arquivo $Caminho
    if ([IO.Path]::GetExtension($completo) -eq '.csv') {
        $t = Read-Tabela -Caminho $completo
        return [pscustomobject]@{ Nome = $t.Aba; Oculta = $false; Linhas = $t.Linhas.Count + 1; Colunas = $t.Colunas.Count }
    }
    Open-Xlsx $completo {
        param($zip)
        $livro = Read-Livro $zip
        foreach ($aba in $livro.Abas) {
            $folha = Read-Folha $zip $livro $aba
            [pscustomobject]@{ Nome = $aba.Nome; Oculta = [bool]$aba.Oculta; Linhas = (Get-LinhasUsadas $folha).Count; Colunas = (Get-ColunasUsadas $folha).Count }
        }
    }
}

# Nomes de coluna sempre preenchidos e únicos; os originais ficam em NomesOriginais.
function Get-NomesColunas([string[]]$Originais, [int[]]$Indices) {
    $vistos = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    for ($i = 0; $i -lt $Originais.Count; $i++) {
        $base = $Originais[$i].Trim()
        if (-not $base) { $base = "Coluna $(ConvertTo-LetraColuna $Indices[$i])" }
        $nome = $base; $n = 2
        while (-not $vistos.Add($nome)) { $nome = "$base ($n)"; $n++ }
        $nome
    }
}

function ConvertTo-Texto($Celula) {
    if ($null -eq $Celula -or $null -eq $Celula.Valor) { return '' }
    [string]$Celula.Valor
}

function Read-TabelaXlsx([string]$Completo, [string]$NomeAba, [int]$LinhaCabecalho) {
    Open-Xlsx $Completo {
        param($zip)
        $livro = Read-Livro $zip
        if ($NomeAba) { $aba = $livro.Abas | Where-Object { $_.Nome -eq $NomeAba } | Select-Object -First 1 }
        else {
            $aba = $livro.Abas | Where-Object { -not $_.Oculta } | Select-Object -First 1
            if (-not $aba) { $aba = $livro.Abas[0] }
        }
        if (-not $aba) { throw "NAOLE: não existe a aba '$NomeAba' neste arquivo." }
        $folha = Read-Folha $zip $livro $aba
        $colunas = Get-ColunasUsadas $folha
        $usadas = Get-LinhasUsadas $folha
        if (-not $usadas.Count) { throw "NAOLE: a aba '$($aba.Nome)' está vazia." }
        $indices = @($colunas[0]..$colunas[-1])

        $cabecalho = $LinhaCabecalho
        if (-not $cabecalho) {
            $minimo = [math]::Max([math]::Min(2, $colunas.Count), [math]::Ceiling($colunas.Count / 2))
            $cabecalho = $usadas[0]
            foreach ($n in $usadas) {
                $textos = @($folha.Linhas[$n].Celulas.Values | Where-Object { $_.Tipo -eq 'texto' }).Count
                if ($textos -ge $minimo) { $cabecalho = $n; break }
            }
        }
        $linhaDeNomes = $folha.Linhas[$cabecalho]
        $originais = @(foreach ($i in $indices) {
            if ($linhaDeNomes -and $linhaDeNomes.Celulas.ContainsKey($i)) { ConvertTo-Texto $linhaDeNomes.Celulas[$i] } else { '' }
        })
        $nomes = @(Get-NomesColunas $originais $indices)
        $vazia = New-Celula 'vazio' $null ''
        $linhas = New-Object System.Collections.ArrayList
        for ($n = $cabecalho + 1; $n -le $usadas[-1]; $n++) {
            $linha = $folha.Linhas[$n]
            $celulas = New-Object object[] $indices.Count
            for ($k = 0; $k -lt $indices.Count; $k++) {
                $i = $indices[$k]
                $celulas[$k] = if ($linha -and $linha.Celulas.ContainsKey($i)) { $linha.Celulas[$i] } else { $vazia }
            }
            [void]$linhas.Add([pscustomobject]@{ Numero = $n; Oculta = [bool]($linha -and $linha.Oculta); Celulas = $celulas })
        }
        [pscustomobject]@{
            Arquivo = $Completo; Aba = $aba.Nome; AbaOculta = [bool]$aba.Oculta; LinhaCabecalho = [int]$cabecalho
            Colunas = [string[]]$nomes; NomesOriginais = [string[]]$originais
            ColunasOcultas = [string[]]@(for ($k = 0; $k -lt $indices.Count; $k++) { if ($folha.ColunasOcultas.ContainsKey($indices[$k])) { $nomes[$k] } })
            PrimeiraColuna = [int]$indices[0]
            Mescladas = [string[]]@($folha.Mescladas); Csv = $null; Linhas = $linhas.ToArray()
        }
    }
}

# ---------- CSV ----------

function Read-TextoCsv([string]$Completo, [string]$Codificacao) {
    $fluxo = Open-SomenteLeitura $Completo
    try {
        $memoria = New-Object IO.MemoryStream
        $fluxo.CopyTo($memoria)
        $bytes = $memoria.ToArray()
    }
    finally { $fluxo.Dispose() }
    $b0 = if ($bytes.Count -gt 0) { $bytes[0] } else { 0 }
    $b1 = if ($bytes.Count -gt 1) { $bytes[1] } else { 0 }
    $bom8 = $bytes.Count -ge 3 -and $b0 -eq 0xEF -and $b1 -eq 0xBB -and $bytes[2] -eq 0xBF
    $bom16 = ($b0 -eq 0xFF -and $b1 -eq 0xFE) -or ($b0 -eq 0xFE -and $b1 -eq 0xFF)
    if (-not $Codificacao) {
        if ($bom8) { $Codificacao = 'utf-8' }
        elseif ($bom16) { $Codificacao = 'utf-16' }
        else {
            try { [void](New-Object Text.UTF8Encoding($false, $true)).GetString($bytes); $Codificacao = 'utf-8' }
            catch { $Codificacao = 'windows-1252' }
        }
    }
    $pular = 0
    switch ($Codificacao) {
        'utf-8' { $leitor = New-Object Text.UTF8Encoding $false; if ($bom8) { $pular = 3 } }
        'utf-16' {
            $leitor = if ($b0 -eq 0xFE) { [Text.Encoding]::BigEndianUnicode } else { [Text.Encoding]::Unicode }
            if ($bom16) { $pular = 2 }
        }
        'windows-1252' { $leitor = [Text.Encoding]::GetEncoding(1252) }
    }
    @{ Texto = $leitor.GetString($bytes, $pular, $bytes.Count - $pular); Codificacao = $Codificacao }
}

# Uma passada (RFC 4180): aspas só abrem no começo do campo. -Maximo limita os registros lidos.
function Split-Csv([string]$Texto, [char]$Separador, [int]$Maximo = 0) {
    $registros = New-Object System.Collections.Generic.List[object]
    $campos = New-Object System.Collections.Generic.List[string]
    $parar = [char[]]@($Separador, [char]13, [char]10)
    $i = 0; $n = $Texto.Length
    while ($i -lt $n) {
        if ($Texto[$i] -eq [char]34) {
            $campo = New-Object Text.StringBuilder
            $i++
            while ($true) {
                $aspa = $Texto.IndexOf([char]34, $i)
                if ($aspa -lt 0) { throw "NAOLE: há aspas abertas e não fechadas perto da linha $($registros.Count + 1)." }
                [void]$campo.Append($Texto, $i, $aspa - $i)
                if ($aspa + 1 -lt $n -and $Texto[$aspa + 1] -eq [char]34) { [void]$campo.Append([char]34); $i = $aspa + 2; continue }
                $i = $aspa + 1
                break
            }
            $fim = $Texto.IndexOfAny($parar, $i)
            if ($fim -lt 0) { $fim = $n }
            [void]$campo.Append($Texto, $i, $fim - $i)
            $campos.Add($campo.ToString())
        }
        else {
            $fim = $Texto.IndexOfAny($parar, $i)
            if ($fim -lt 0) { $fim = $n }
            $campos.Add($Texto.Substring($i, $fim - $i))
        }
        $i = $fim
        if ($i -lt $n -and $Texto[$i] -eq $Separador) {
            $i++
            if ($i -lt $n) { continue }
            $campos.Add('')
        }
        if ($i -lt $n -and $Texto[$i] -eq [char]13) { $i++ }
        if ($i -lt $n -and $Texto[$i] -eq [char]10) { $i++ }
        $registros.Add($campos.ToArray())
        $campos.Clear()
        if ($Maximo -and $registros.Count -ge $Maximo) { break }
    }
    , $registros
}

# O separador que divide as primeiras linhas de forma mais constante, fora das aspas.
function Find-Separador([string]$Texto) {
    $melhor = [char]';'; $nota = 0.0
    foreach ($candidato in [char[]]@(';', [char]9, '|', ',')) {
        try { $amostra = Split-Csv $Texto $candidato 50 } catch { continue }
        $comDados = @($amostra | Where-Object { ($_ -join '').Trim() })
        if (-not $comDados.Count) { continue }
        $moda = $comDados | Group-Object { $_.Count } | Where-Object { [int]$_.Name -ge 2 } |
            Sort-Object Count -Descending | Select-Object -First 1
        if (-not $moda) { continue }
        $atual = $moda.Count / $comDados.Count
        if ($atual -gt $nota) { $melhor = $candidato; $nota = $atual }
    }
    $melhor
}

function Read-TabelaCsv([string]$Completo, [int]$LinhaCabecalho, [string]$Separador, [string]$Codificacao) {
    $lido = Read-TextoCsv $Completo $Codificacao
    if (-not $lido.Texto.Trim()) { throw 'NAOLE: o arquivo está vazio.' }
    $sep = if ($Separador) { [char]$Separador } else { Find-Separador $lido.Texto }
    $registros = Split-Csv $lido.Texto $sep
    $ultimo = $registros.Count
    while ($ultimo -gt 0 -and -not ($registros[$ultimo - 1] -join '').Trim()) { $ultimo-- }

    $cabecalho = $LinhaCabecalho
    if (-not $cabecalho) {
        $largura = 0
        for ($i = 0; $i -lt [math]::Min($ultimo, 50); $i++) {
            $cheios = @($registros[$i] | Where-Object { $_.Trim() }).Count
            if ($cheios -gt $largura) { $largura = $cheios }
        }
        $minimo = [math]::Max([math]::Min(2, $largura), [math]::Ceiling($largura / 2))
        for ($i = 0; $i -lt $ultimo; $i++) {
            if (@($registros[$i] | Where-Object { $_.Trim() }).Count -ge $minimo) { $cabecalho = $i + 1; break }
        }
    }
    if ($cabecalho -lt 1 -or $cabecalho -gt $ultimo) { throw "NAOLE: não existe a linha $cabecalho neste arquivo." }
    $originais = [string[]]$registros[$cabecalho - 1]
    $total = $originais.Count
    $nomes = @(Get-NomesColunas $originais @(1..$total))
    $vazia = New-Celula 'vazio' $null ''
    $linhas = New-Object System.Collections.ArrayList
    for ($r = $cabecalho; $r -lt $ultimo; $r++) {
        $campos = $registros[$r]
        for ($k = $total; $k -lt $campos.Count; $k++) {
            if ($campos[$k].Trim()) { throw "NAOLE: a linha $($r + 1) tem mais informações do que o cabeçalho tem colunas. Confira o separador ou as aspas dessa linha." }
        }
        $celulas = New-Object object[] $total
        for ($k = 0; $k -lt $total; $k++) {
            $celulas[$k] = if ($k -lt $campos.Count -and $campos[$k].Trim()) { New-Celula 'texto' $campos[$k] $campos[$k] } else { $vazia }
        }
        [void]$linhas.Add([pscustomobject]@{ Numero = $r + 1; Oculta = $false; Celulas = $celulas })
    }
    [pscustomobject]@{
        Arquivo = $Completo; Aba = [IO.Path]::GetFileNameWithoutExtension($Completo); AbaOculta = $false; LinhaCabecalho = [int]$cabecalho
        Colunas = [string[]]$nomes; NomesOriginais = $originais; ColunasOcultas = [string[]]@(); PrimeiraColuna = 1
        Mescladas = [string[]]@(); Csv = [pscustomobject]@{ Separador = [string]$sep; Codificacao = $lido.Codificacao }
        Linhas = $linhas.ToArray()
    }
}

function Read-Tabela {
    param(
        [Parameter(Mandatory)][string]$Caminho,
        [string]$Aba,
        [int]$LinhaCabecalho,
        [string]$Separador,
        [ValidateSet('', 'utf-8', 'windows-1252', 'utf-16')][string]$Codificacao
    )
    $completo = Resolve-Arquivo $Caminho
    switch ([IO.Path]::GetExtension($completo).ToLowerInvariant()) {
        { $_ -eq '.xlsx' -or $_ -eq '.xlsm' } { return Read-TabelaXlsx $completo $Aba $LinhaCabecalho }
        '.xls' { return Read-TabelaXlsx $completo $Aba $LinhaCabecalho }
        '.csv' { return Read-TabelaCsv $completo $LinhaCabecalho $Separador $Codificacao }
        default { throw "NAOLE: só leio arquivos .xlsx, .xlsm e .csv; este é '$_'." }
    }
}

Export-ModuleMember -Function Get-Abas, Read-Tabela, ConvertTo-IndiceColuna, ConvertTo-LetraColuna
