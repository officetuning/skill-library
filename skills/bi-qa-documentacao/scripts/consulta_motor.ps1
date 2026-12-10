<#
.SYNOPSIS
    Abre um .pbip no Power BI Desktop, atualiza os dados e roda consultas EVALUATE no motor local.
.DESCRIPTION
    Para ler o valor real que uma coluna calculada ou medida devolve, sem publicar nada.
    O arquivo de consultas tem uma consulta EVALUATE por bloco, separados por uma linha com ---.
    A saída é um JSON {refresh, q1, q2, ...} com a resposta XMLA de cada consulta; use ler_xml.py
    para transformar em linhas.

    Segurança: aborta se já houver um Power BI Desktop aberto (não fecha o trabalho de ninguém).
    Ao terminar, fecha SÓ o Desktop que ele abriu, sem salvar, e o msmdsrv filho dele.
    Não testado em outras máquinas além da do autor; sem autoteste.
.EXAMPLE
    .\consulta_motor.ps1 -Pbip .\Projeto.pbip -Consultas .\consultas.dax -Saida .\resposta.json
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string]$Pbip,
    [Parameter(Mandatory = $true)] [string]$Consultas,
    [Parameter(Mandatory = $true)] [string]$Saida
)
$ErrorActionPreference = 'Stop'
if (Get-Process PBIDesktop -ErrorAction SilentlyContinue) { throw 'Power BI Desktop aberto: feche sem salvar e rode de novo.' }
Import-Module SqlServer

# Store: listar WindowsApps pede permissão; o Get-AppxPackage informa a pasta sem ela.
$loja = Get-AppxPackage Microsoft.MicrosoftPowerBIDesktop -ErrorAction SilentlyContinue | Select-Object -First 1
$exe = if ($loja) { Join-Path $loja.InstallLocation 'bin\PBIDesktop.exe' } else { Join-Path $env:ProgramFiles 'Microsoft Power BI Desktop\bin\PBIDesktop.exe' }
if (-not (Test-Path -LiteralPath $exe)) { $exe = (Get-Command PBIDesktop.exe -ErrorAction Stop).Source }
$p = Start-Process $exe -ArgumentList ('"{0}"' -f $Pbip) -PassThru
try {
    $porta = $null
    for ($i = 0; $i -lt 90 -and -not $porta; $i++) {
        Start-Sleep 2
        $ms = Get-CimInstance Win32_Process -Filter 'Name = ''msmdsrv.exe''' | Where-Object { $_.ParentProcessId -eq $p.Id } | Select-Object -First 1
        if ($ms) {
            $c = Get-NetTCPConnection -OwningProcess $ms.ProcessId -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($c) { $porta = $c.LocalPort }
        }
    }
    if (-not $porta) { throw 'msmdsrv não encontrado (o projeto abriu?).' }
    $srv = "localhost:$porta"

    # O catálogo só aparece depois que o modelo carrega: espere, não assuma.
    $cat = ''
    for ($k = 0; $k -lt 60 -and -not $cat; $k++) {
        try {
            $r0 = Invoke-ASCmd -Server $srv -Query 'SELECT [CATALOG_NAME] FROM $SYSTEM.DBSCHEMA_CATALOGS'
            $cat = [regex]::Match($r0, '<CATALOG_NAME>(.*?)</CATALOG_NAME>').Groups[1].Value
        } catch { }
        if (-not $cat) { Start-Sleep 3 }
    }
    if (-not $cat) { throw 'Catálogo do modelo não apareceu.' }

    # Um .pbip recém-gerado não tem cache: sem o refresh as tabelas vêm vazias.
    $res = [ordered]@{}
    $res['refresh'] = Invoke-ASCmd -Server $srv -Database $cat -Query ('{"refresh":{"type":"full","objects":[{"database":"' + $cat + '"}]}}')
    $n = 0
    foreach ($q in ((Get-Content $Consultas -Raw -Encoding UTF8) -split '(?m)^---\s*$')) {
        if ($q.Trim()) { $n++; $res["q$n"] = Invoke-ASCmd -Server $srv -Database $cat -Query $q }
    }
    $res | ConvertTo-Json -Depth 4 | Set-Content $Saida -Encoding UTF8
    Write-Host "ok: $n consulta(s) em $Saida"
}
finally {
    # fecha só o que este script abriu, sem salvar
    Get-CimInstance Win32_Process -Filter 'Name = ''msmdsrv.exe''' | Where-Object { $_.ParentProcessId -eq $p.Id } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
}
