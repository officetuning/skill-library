# Lê .xlsx/.xlsm (só os dados) sem Excel e sem instalação. Nunca abre o original para escrita.
# Erros para a pessoa começam com "NAOLE:".
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Import-Module (Join-Path $PSScriptRoot 'Motor.psm1')
Add-Motor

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

# 0 número comum, 1 data, 2 só hora ou duração
function Get-TipoFormato([int]$Id, $Proprios) {
    if (($Id -ge 14 -and $Id -le 17) -or $Id -eq 22) { return 1 }
    if (($Id -ge 18 -and $Id -le 21) -or ($Id -ge 45 -and $Id -le 47)) { return 2 }
    if (-not $Proprios.ContainsKey($Id)) { return 0 }
    # fora de aspas, colchetes e caracteres escapados; [h], [m] e [s] contam (duração)
    $limpo = $Proprios[$Id] -replace '"[^"]*"', '' -replace '\[(h+|m+|s+)\]', '$1' -replace '\[[^\]]*\]', '' -replace '[\\_*].', ''
    if ($limpo -match '[dy]') { 1 } elseif ($limpo -match '[hs]') { 2 } elseif ($limpo -match 'm') { 1 } else { 0 }
}

function Read-Livro($Zip) {
    $livro = @{ Abas = New-Object System.Collections.ArrayList; Data1904 = $false; Textos = [string[]]@(); Formatos = [int[]]@() }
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
    $entrada = $Zip.GetEntry('xl/sharedStrings.xml')
    if ($entrada) {
        $fluxo = $entrada.Open()
        try { $livro.Textos = [Guiado.Folha]::LerTextos($fluxo) } finally { $fluxo.Dispose() }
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
    $livro.Formatos = [int[]]@($estilos | ForEach-Object { Get-TipoFormato $_ $proprios })
    $livro
}

function Read-Folha($Zip, $Livro, $Aba) {
    $entrada = $Zip.GetEntry($Aba.Parte)
    if (-not $entrada) { return New-Object Guiado.Folha }
    $fluxo = $entrada.Open()
    try { [Guiado.Folha]::Ler($fluxo, $Livro.Textos, $Livro.Formatos, $Livro.Data1904) }
    finally { $fluxo.Dispose() }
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
            [pscustomobject]@{ Nome = $aba.Nome; Oculta = [bool]$aba.Oculta; Linhas = $folha.LinhasUsadas().Count; Colunas = $folha.ColunasUsadas().Count }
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
        $colunas = $folha.ColunasUsadas()
        $usadas = $folha.LinhasUsadas()
        if (-not $usadas.Count) { throw "NAOLE: a aba '$($aba.Nome)' está vazia." }
        $indices = @($colunas[0]..$colunas[-1])

        $cabecalho = $LinhaCabecalho
        if (-not $cabecalho) {
            $minimo = [math]::Max([math]::Min(2, $colunas.Count), [math]::Ceiling($colunas.Count / 2))
            $cabecalho = $usadas[0]
            foreach ($n in $usadas) {
                if ($folha.TextosNaLinha($n) -ge $minimo) { $cabecalho = $n; break }
            }
        }
        if ($cabecalho -lt 1 -or $cabecalho -gt $usadas[-1]) { throw "NAOLE: não existe a linha $cabecalho neste arquivo." }
        $originais = @(foreach ($i in $indices) { [string]$folha.Obter($cabecalho, $i).Valor })
        $nomes = @(Get-NomesColunas $originais $indices)
        $linhas = $folha.Montar($cabecalho + 1, $usadas[-1], [int[]]$indices)
        [pscustomobject]@{
            Arquivo = $Completo; Aba = $aba.Nome; AbaOculta = [bool]$aba.Oculta; LinhaCabecalho = [int]$cabecalho
            Colunas = [string[]]$nomes; NomesOriginais = [string[]]$originais
            ColunasOcultas = [string[]]@(for ($k = 0; $k -lt $indices.Count; $k++) { if ($folha.ColunaOculta($indices[$k])) { $nomes[$k] } })
            PrimeiraColuna = [int]$indices[0]
            Mescladas = [string[]]$folha.Mescladas.ToArray(); Csv = $null; Linhas = $linhas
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

function Split-Csv([string]$Texto, [char]$Separador, [int]$Maximo = 0) {
    $comAspa = 0
    $registros = [Guiado.Csv]::Dividir($Texto, $Separador, $Maximo, [ref]$comAspa)
    if ($comAspa) { throw "NAOLE: há aspas abertas e não fechadas perto da linha $comAspa." }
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
    $sobrando = 0
    $linhas = [Guiado.Csv]::Montar($registros, $cabecalho, $ultimo, $total, [ref]$sobrando)
    if ($sobrando) { throw "NAOLE: a linha $sobrando tem mais informações do que o cabeçalho tem colunas. Confira o separador ou as aspas dessa linha." }
    [pscustomobject]@{
        Arquivo = $Completo; Aba = [IO.Path]::GetFileNameWithoutExtension($Completo); AbaOculta = $false; LinhaCabecalho = [int]$cabecalho
        Colunas = [string[]]$nomes; NomesOriginais = $originais; ColunasOcultas = [string[]]@(); PrimeiraColuna = 1
        Mescladas = [string[]]@(); Csv = [pscustomobject]@{ Separador = [string]$sep; Codificacao = $lido.Codificacao }
        Linhas = $linhas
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
