# Confere o que o computador tem para usar o plugin e mostra um semáforo. Só lê: não instala nem altera nada.
# Uso: checar_ambiente.ps1 [-Json]
# Funciona no Windows PowerShell 5.1 e no 7, e não depende de Python. Não chama o winget, que pode parar
# pedindo aceite em computador novo.
param([switch]$Json)

# no modo restrito do PowerShell quase nada roda: avisa antes de qualquer outra coisa
if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') {
    'Este computador restringe o PowerShell e a checagem não consegue rodar. Não contorne a proteção: fale com o suporte.'
    exit 2
}
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false } catch { }
Import-Module (Join-Path $PSScriptRoot 'Semaforo.psm1') -Force

# Roda um programa com prazo: nenhuma sondagem pode prender a aula. Devolve a saída só se sair com 0.
function Invoke-Sonda([string]$Comando, [string]$Argumentos, [int]$Segundos = 15) {
    $achado = Get-Command $Comando -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $achado) { return $null }
    try {
        $info = New-Object Diagnostics.ProcessStartInfo $achado.Source, $Argumentos
        $info.UseShellExecute = $false
        $info.CreateNoWindow = $true
        $info.RedirectStandardOutput = $true
        $info.RedirectStandardError = $true
        $p = [Diagnostics.Process]::Start($info)
        $saida = $p.StandardOutput.ReadToEndAsync()
        $null = $p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit($Segundos * 1000)) { $p.Kill(); return $null }
        if ($p.ExitCode -ne 0) { return $null }
        return $saida.Result.Trim()
    } catch { return $null }
}

function Test-Caminho([string[]]$Caminhos) {
    $Caminhos | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
}

# Versão registrada em "Aplicativos instalados", para quem não fica no PATH.
function Get-Instalado([string]$Nome, [string]$Versao = '') {
    $chaves = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
    $achado = Get-ItemProperty $chaves -ErrorAction SilentlyContinue |
        Where-Object { $_.PSObject.Properties['DisplayName'] -and $_.DisplayName -like $Nome -and
            (-not $Versao -or "$($_.DisplayVersion)" -like $Versao) } | Select-Object -First 1
    if ($achado) { "$($achado.DisplayVersion)" }
}

function Get-Desktop {
    try {
        # Store: listar WindowsApps pede permissão; o Get-AppxPackage informa a versão sem ela.
        $loja = Get-AppxPackage Microsoft.MicrosoftPowerBIDesktop -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($loja) { return "$($loja.Version) (Microsoft Store)" }
    } catch { }
    $exe = Test-Caminho (Join-Path $env:ProgramFiles 'Microsoft Power BI Desktop\bin\PBIDesktop.exe')
    if ($exe) { return (Get-Item -LiteralPath $exe).VersionInfo.ProductVersion -replace '\+.*$' }
}

function Get-Politica {
    foreach ($escopo in 'MachinePolicy', 'UserPolicy', 'CurrentUser', 'LocalMachine') {
        $valor = "$(Get-ExecutionPolicy -Scope $escopo)"
        if ($valor -ne 'Undefined') { return $valor }
    }
    'Restricted'  # sem nada definido, é o padrão do Windows de usuário
}

$versaoPython = '-c "import sys;print(sys.version.split()[0])"'
$python = Invoke-Sonda 'python' $versaoPython
$py = Invoke-Sonda 'py' "-3 $versaoPython"
$comPlaywright = if ($python) { $null -ne (Invoke-Sonda 'python' '-c "import playwright"') }
elseif ($py) { $null -ne (Invoke-Sonda 'py' '-3 -c "import playwright"') } else { $false }

$git = Invoke-Sonda 'git' '--version'
$gitNoPath = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
$bash = Test-Caminho @(
    $env:CLAUDE_CODE_GIT_BASH_PATH
    $(if ($gitNoPath) { Join-Path (Split-Path (Split-Path $gitNoPath.Source)) 'bin\bash.exe' })
    (Join-Path $env:ProgramFiles 'Git\bin\bash.exe')
    (Join-Path $env:LOCALAPPDATA 'Programs\Git\bin\bash.exe')
)

if (-not $comPlaywright) { $comPlaywright = Test-PlaywrightVenv $env:USERPROFILE }

$sql = [bool](Get-Module -ListAvailable SqlServer)
if (-not $sql -and $PSVersionTable.PSEdition -eq 'Desktop') {
    $sql = [bool](Invoke-Sonda 'pwsh' '-NoProfile -NonInteractive -Command "if (Get-Module -ListAvailable SqlServer) { 1 }"' 30)
}

$tabular = Get-Instalado 'Tabular Editor*' '2.*'
if (-not $tabular) {
    $te = Test-Caminho (Join-Path ${env:ProgramFiles(x86)} 'Tabular Editor\TabularEditor.exe')
    if (-not $te) { $te = (Get-Command TabularEditor.exe -ErrorAction SilentlyContinue).Source }
    if ($te) { $tabular = (Get-Item -LiteralPath $te).VersionInfo.ProductVersion }
}
$daxStudio = Get-Instalado 'DAX Studio*'
if (-not $daxStudio -and (Test-Caminho (Join-Path $env:ProgramFiles 'DAX Studio\DaxStudio.exe'))) { $daxStudio = 'instalado' }

$node = Invoke-Sonda 'node' '--version'
$playwrightNpm = [bool](Test-Caminho (Join-Path $env:USERPROFILE '.bb-automacao\node_modules\playwright'))
if (-not $playwrightNpm -and $node) { $playwrightNpm = $null -ne (Invoke-Sonda 'node' '-e "require.resolve(''playwright'')"') }

$navegador = [bool](Test-Caminho @(
        (Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe')
        (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe')
        (Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe')
        (Join-Path ${env:ProgramFiles(x86)} 'Google\Chrome\Application\chrome.exe')
    ))

$pastaConfig = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { $env:USERPROFILE }
$privacidade = Get-Privacidade (Join-Path $pastaConfig '.claude.json')  # só vale no Claude Code; no Codex o arquivo nem existe

$itens = @(Get-Semaforo @{
        Python = $python; PyLauncher = $py; Git = ($git -replace '^git version ', ''); GitBash = [bool]$bash
        Desktop = (Get-Desktop); SqlServer = $sql; TabularEditor = $tabular; DaxStudio = $daxStudio; Node = $node
        PlaywrightNpm = $playwrightNpm; PlaywrightPython = $comPlaywright; Navegador = $navegador; Politica = (Get-Politica)
        Privacidade = $privacidade
        Assistente = (Get-Assistente @{
                CODEX_THREAD_ID = $env:CODEX_THREAD_ID; CODEX_SESSION_ID = $env:CODEX_SESSION_ID; CODEX_VERSION = $env:CODEX_VERSION
                CLAUDECODE = $env:CLAUDECODE; CLAUDE_CODE_ENTRYPOINT = $env:CLAUDE_CODE_ENTRYPOINT
            })
    })
$resultado = Get-Resultado $itens

if ($Json) {
    [pscustomobject]@{ resultado = $resultado; itens = $itens } | ConvertTo-Json -Depth 3
    exit 0
}
foreach ($i in $itens) {
    '{0,-11} {1}: {2}' -f "[$($i.cor.ToUpper())]", $i.nome, $i.achado
    if ($i.cor -ne 'verde') {
        "            Serve para: $($i.paraQue)"
        $rotulo = if ($i.cor -eq 'aviso') { 'Conferir' } else { 'Resolver' }
        "            ${rotulo}: $($i.resolver)"
    }
}
$frase = @{ verde = 'tudo pronto'; amarelo = 'dá para usar; falta o que só alguns recursos pedem'; vermelho = 'falta o que impede o uso básico' }
"`nResultado: $($resultado.ToUpper()) - $($frase[$resultado])"
exit 0
