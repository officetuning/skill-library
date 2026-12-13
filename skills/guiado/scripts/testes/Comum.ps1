# Asserções e geradores de arquivos inventados usados pelos testes.
$script:Total = 0
$script:Falhas = New-Object System.Collections.Generic.List[string]

# Decimal exato a partir de texto. O PowerShell 7 converte [decimal]'1.234' e [decimal]1.234 passando por double
# (1.2339999...), o 5.1 arredonda; por isso os testes não usam esses moldes.
function D($Texto) { [decimal]::Parse(([string]$Texto), [Globalization.NumberStyles]::Float, [Globalization.CultureInfo]::InvariantCulture) }

function Add-Falha([string]$Nome, [string]$Detalhe) {
    $script:Total++
    $script:Falhas.Add("$Nome :: $Detalhe")
}

function Assert-Igual($Obtido, $Esperado, [string]$Nome) {
    $script:Total++
    $igual = if ($null -eq $Esperado) { $null -eq $Obtido }
             elseif ($null -eq $Obtido) { $false }
             elseif ($Esperado -is [string]) { $Obtido -is [string] -and [string]::Equals($Obtido, $Esperado, 'Ordinal') }
             else { $Obtido -eq $Esperado }
    if (-not $igual) { $script:Falhas.Add("$Nome :: obtido <$Obtido>, esperado <$Esperado>") }
}

function Assert-Contem($Texto, [string]$Trecho, [string]$Nome) {
    $script:Total++
    if (-not ([string]$Texto).Contains($Trecho)) { $script:Falhas.Add("$Nome :: não contém <$Trecho> em <$Texto>") }
}

function Get-Erro([scriptblock]$Bloco) {
    try { & $Bloco | Out-Null; return '' } catch { return $_.Exception.Message }
}

function Add-Parte($Zip, [string]$Nome, [string]$Xml) {
    $fluxo = $Zip.CreateEntry($Nome).Open()
    $bytes = (New-Object Text.UTF8Encoding $false).GetBytes('<?xml version="1.0" encoding="UTF-8"?>' + $Xml)
    $fluxo.Write($bytes, 0, $bytes.Length)
    $fluxo.Dispose()
}

# -Abas: @{ Nome; Dados (conteúdo de sheetData); Oculta; Mescladas = @('A2:A3'); Colunas (conteúdo de cols) }
# -Textos: itens <si> da tabela de textos. Estilos: 0 geral, 1 data (14), 2 formato próprio dd/mm/yyyy,
# 3 formato próprio de moeda com "m" entre aspas (não é data), 4 hora, 5 horas acumuladas, 6 data com hora.
function New-XlsxFalso {
    param([string]$Caminho, [object[]]$Abas, [string[]]$Textos = @(), [switch]$Data1904)
    Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
    $ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    $rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    if (Test-Path -LiteralPath $Caminho) { Remove-Item -LiteralPath $Caminho }
    $zip = [IO.Compression.ZipFile]::Open($Caminho, 'Create')
    try {
        $folhas = ''; $ligacoes = ''; $i = 0
        foreach ($aba in $Abas) {
            $i++
            $estado = if ($aba.ContainsKey('Oculta') -and $aba.Oculta) { ' state="hidden"' } else { '' }
            $folhas += "<sheet name=`"$($aba.Nome)`" sheetId=`"$i`"$estado r:id=`"rId$i`"/>"
            $ligacoes += "<Relationship Id=`"rId$i`" Type=`"$rel/worksheet`" Target=`"worksheets/sheet$i.xml`"/>"
            $cols = if ($aba.ContainsKey('Colunas')) { "<cols>$($aba.Colunas)</cols>" } else { '' }
            $mesc = ''
            if ($aba.ContainsKey('Mescladas')) {
                $mesc = '<mergeCells>' + (($aba.Mescladas | ForEach-Object { "<mergeCell ref=`"$_`"/>" }) -join '') + '</mergeCells>'
            }
            Add-Parte $zip "xl/worksheets/sheet$i.xml" "<worksheet xmlns=`"$ns`">$cols<sheetData>$($aba.Dados)</sheetData>$mesc</worksheet>"
        }
        $pr = if ($Data1904) { '<workbookPr date1904="1"/>' } else { '<workbookPr/>' }
        Add-Parte $zip 'xl/workbook.xml' "<workbook xmlns=`"$ns`" xmlns:r=`"$rel`">$pr<sheets>$folhas</sheets></workbook>"
        Add-Parte $zip 'xl/_rels/workbook.xml.rels' "<Relationships xmlns=`"http://schemas.openxmlformats.org/package/2006/relationships`">$ligacoes</Relationships>"
        Add-Parte $zip 'xl/styles.xml' ("<styleSheet xmlns=`"$ns`"><numFmts count=`"2`"><numFmt numFmtId=`"164`" formatCode=`"dd/mm/yyyy`"/>" +
            "<numFmt numFmtId=`"165`" formatCode=`"#,##0.00 &quot;mil&quot;`"/></numFmts><cellStyleXfs count=`"1`"><xf numFmtId=`"14`"/></cellStyleXfs>" +
            "<cellXfs count=`"7`"><xf numFmtId=`"0`"/><xf numFmtId=`"14`"/><xf numFmtId=`"164`"/><xf numFmtId=`"165`"/><xf numFmtId=`"20`"/><xf numFmtId=`"46`"/><xf numFmtId=`"22`"/></cellXfs></styleSheet>")
        if ($Textos.Count) { Add-Parte $zip 'xl/sharedStrings.xml' "<sst xmlns=`"$ns`">$($Textos -join '')</sst>" }
    }
    finally { $zip.Dispose() }
}

# Célula de texto embutido e de número, para montar linhas curtas nos testes.
function CT([string]$Ref, [string]$Texto) { "<c r=`"$Ref`" t=`"inlineStr`"><is><t>$([Security.SecurityElement]::Escape($Texto))</t></is></c>" }
function CN([string]$Ref, [string]$Valor, [int]$Estilo = 0) { "<c r=`"$Ref`" s=`"$Estilo`"><v>$Valor</v></c>" }
function LX([int]$N, [string]$Celulas) { "<row r=`"$N`">$Celulas</row>" }
