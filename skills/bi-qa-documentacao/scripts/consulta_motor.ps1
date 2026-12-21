<#
.SYNOPSIS
    Abre um .pbip no Power BI Desktop, atualiza os dados e roda consultas EVALUATE no motor local.
.DESCRIPTION
    Para ler o valor real que uma coluna calculada ou medida devolve, sem publicar nada.
    O arquivo de consultas tem uma consulta EVALUATE por bloco, separados por uma linha com ---.
    Segurança por linha (RLS): comece o bloco com `-- roles: Papel1,Papel2` para rodar a consulta COM esses papéis
    (o motor aplica os filtros deles; papel que não existe dá erro de acesso). Sem a linha, roda como o autor, sem RLS.
    Nas regras com USERPRINCIPALNAME(), o motor local usa a SUA conta (no Desktop com conta local, `MÁQUINA\usuário`).
    Personificar outra pessoa (EffectiveUserName) falha no motor do Desktop: não use.
    Uma consulta com erro não derruba as outras: o texto do erro fica na resposta daquele bloco.
    A saída é um JSON {refresh, q1, q2, ...} com a resposta XMLA de cada consulta; use ler_xml.py
    para transformar em linhas.

    Segurança: aborta se já houver um Power BI Desktop aberto (não fecha o trabalho de ninguém).
    Ao terminar, fecha SÓ o Desktop que ele abriu, sem salvar, e o msmdsrv filho dele.
    Primeira atualização de uma fonte nova (SQL Server, por exemplo): o Desktop abre janelas que SÓ A PESSOA
    responde (credenciais; "Suporte a Criptografia") e o refresh espera por elas. Depois de -AvisoApos segundos
    o script avisa e traz a janela do Desktop para a tela (ela pode abrir fora do monitor). Passado -Limite
    segundos sem terminar, aborta e fecha o que abriu.
    Não testado em outras máquinas além da do autor; sem autoteste.
.PARAMETER AvisoApos
    Segundos de espera pelo refresh antes de avisar quais janelas responder (padrão 60).
.PARAMETER Limite
    Segundos máximos de espera pelo refresh (padrão 600).
.EXAMPLE
    .\consulta_motor.ps1 -Pbip .\Projeto.pbip -Consultas .\consultas.dax -Saida .\resposta.json
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string]$Pbip,
    [Parameter(Mandatory = $true)] [string]$Consultas,
    [Parameter(Mandatory = $true)] [string]$Saida,
    [int]$AvisoApos = 60,
    [int]$Limite = 600
)
$ErrorActionPreference = 'Stop'
# Caminho relativo faz o Desktop abrir vazio ("URI inválido"): sempre o completo.
$Pbip = (Resolve-Path -LiteralPath $Pbip).Path
if (Get-Process PBIDesktop -ErrorAction SilentlyContinue) { throw 'Power BI Desktop aberto: feche sem salvar e rode de novo.' }
# O módulo SqlServer pode existir só no PowerShell 7 (pwsh); no 5.1 o Import-Module falha como se não estivesse instalado.
if (-not (Get-Module -ListAvailable SqlServer)) {
    $pw = Get-Command pwsh -ErrorAction SilentlyContinue
    if ($pw -and $PSVersionTable.PSEdition -eq 'Desktop' -and (& $pw.Source -NoProfile -Command 'if (Get-Module -ListAvailable SqlServer) { 1 }')) {
        Write-Host 'Módulo SqlServer só no PowerShell 7: rodando de novo pelo pwsh.'
        & $pw.Source -NoProfile -File $PSCommandPath -Pbip $Pbip -Consultas $Consultas -Saida $Saida -AvisoApos $AvisoApos -Limite $Limite
        exit $LASTEXITCODE
    }
    throw 'Módulo SqlServer não encontrado nem no PowerShell 5.1 nem no 7. Instale: Install-Module -Name SqlServer -Scope CurrentUser'
}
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
    # O refresh roda num job para o script poder avisar se o Desktop estiver esperando uma resposta da pessoa.
    $consultaRefresh = '{"refresh":{"type":"full","objects":[{"database":"' + $cat + '"}]}}'
    $job = Start-Job -ArgumentList $srv, $cat, $consultaRefresh -ScriptBlock {
        param($s, $c, $q)
        Import-Module SqlServer
        Invoke-ASCmd -Server $s -Database $c -Query $q
    }
    if (-not (Wait-Job $job -Timeout $AvisoApos)) {
        Write-Warning ("O refresh passou de $AvisoApos s. Provavelmente o Power BI Desktop espera uma resposta SUA: " +
            'janela "Banco de dados SQL Server" (aba Windows, "Usar minhas credenciais atuais", Conectar) ou ' +
            '"Suporte a Criptografia" (aceite). Só aparece na primeira atualização da fonte.')
        Add-Type -Namespace Win32 -Name Janela -MemberDefinition '[DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c); [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int a, bool r); [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);'
        $h = (Get-Process -Id $p.Id).MainWindowHandle
        if ($h -ne [IntPtr]::Zero) {
            [Win32.Janela]::ShowWindow($h, 9) | Out-Null
            [Win32.Janela]::MoveWindow($h, 100, 60, 1600, 900, $true) | Out-Null
            [Win32.Janela]::SetForegroundWindow($h) | Out-Null
        }
        if (-not (Wait-Job $job -Timeout ([Math]::Max(1, $Limite - $AvisoApos)))) { Stop-Job $job; throw "O refresh não terminou em $Limite s: responda as janelas do Desktop e rode de novo." }
    }
    $res['refresh'] = Receive-Job $job
    Remove-Job $job -Force
    $n = 0
    foreach ($q in ((Get-Content $Consultas -Raw -Encoding UTF8) -split '(?m)^---\s*$')) {
        if (-not $q.Trim()) { continue }
        $n++
        $papeis = [regex]::Match($q, '(?m)^\s*--\s*roles:\s*(.+?)\s*$').Groups[1].Value
        try {
            if ($papeis) { $res["q$n"] = Invoke-ASCmd -ConnectionString "Data Source=$srv;Initial Catalog=$cat;Roles=$papeis" -Query $q }
            else { $res["q$n"] = Invoke-ASCmd -Server $srv -Database $cat -Query $q }
        } catch { $res["q$n"] = '<Error Description="' + [System.Security.SecurityElement]::Escape($_.Exception.Message) + '" />' }
    }
    $res | ConvertTo-Json -Depth 4 | Set-Content $Saida -Encoding UTF8
    Write-Host "ok: $n consulta(s) em $Saida"
}
finally {
    # fecha só o que este script abriu, sem salvar
    Get-CimInstance Win32_Process -Filter 'Name = ''msmdsrv.exe''' | Where-Object { $_.ParentProcessId -eq $p.Id } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
}
