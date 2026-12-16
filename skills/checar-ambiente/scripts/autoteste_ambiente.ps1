# Autoteste da checagem de ambiente. Roda no Windows PowerShell 5.1 e no 7.
# O semáforo é testado com fatos inventados; o script inteiro roda uma vez de verdade e uma sem Python.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
Import-Module (Join-Path $PSScriptRoot 'Semaforo.psm1') -Force

$script:Total = 0
$script:Falhas = @()
function Test-Caso([string]$Nome, [bool]$Ok, [string]$Detalhe = '') {
    $script:Total++
    if (-not $Ok) { $script:Falhas += $Nome; Write-Host "FALHA  $Nome $Detalhe" }
}

function New-Fatos([hashtable]$Troca = @{}) {
    $f = @{
        Python = '3.13.1'; PyLauncher = '3.13.1'; Git = '2.50.0'; GitBash = $true
        Desktop = '2.150.0.0'; SqlServer = $true; TabularEditor = '2.27.0'; DaxStudio = '3.4.0'
        Node = 'v22.0.0'; PlaywrightNpm = $true; PlaywrightPython = $false; Navegador = $true
        Politica = 'RemoteSigned'
    }
    foreach ($k in $Troca.Keys) { $f[$k] = $Troca[$k] }
    return $f
}

function Get-Item1($Lista, [string]$Id) { $Lista | Where-Object { $_.id -eq $Id } }

# Tudo presente
$r = @(Get-Semaforo (New-Fatos))
Test-Caso 'tudo presente: geral verde' ((Get-Resultado $r) -eq 'verde')
Test-Caso 'tudo presente: nada a resolver' (-not ($r | Where-Object { $_.resolver }))

# Python ausente
$r = @(Get-Semaforo (New-Fatos @{ Python = $null; PyLauncher = $null }))
$p = Get-Item1 $r 'python'
Test-Caso 'sem Python: vermelho' ($p.cor -eq 'vermelho' -and (Get-Resultado $r) -eq 'vermelho')
Test-Caso 'sem Python: manda instalar pela fonte oficial' ($p.resolver -like '*winget install -e --id Python.Python.3.13 --source winget*')

# Python instalado, comando python não o encontra
$p = Get-Item1 @(Get-Semaforo (New-Fatos @{ Python = $null })) 'python'
Test-Caso 'py funciona: vermelho sem mandar instalar' ($p.cor -eq 'vermelho' -and $p.resolver -notlike '*winget*' -and $p.resolver -like '*Aliases*') $p.resolver

# Essenciais
foreach ($id in 'Git', 'Desktop') {
    $item = Get-Item1 @(Get-Semaforo (New-Fatos @{ $id = $null })) $id.ToLower()
    Test-Caso "sem $id`: vermelho com o comando" ($item.cor -eq 'vermelho' -and $item.resolver -like '*winget install*')
}

# Só opcionais faltando: nunca vermelho
$r = @(Get-Semaforo (New-Fatos @{ GitBash = $false; SqlServer = $false; TabularEditor = $null; DaxStudio = $null
            Node = $null; PlaywrightNpm = $false; Navegador = $false }))
Test-Caso 'opcionais faltando: geral amarelo' ((Get-Resultado $r) -eq 'amarelo')
Test-Caso 'opcionais faltando: nenhum vermelho' (-not ($r | Where-Object { $_.cor -eq 'vermelho' }))
Test-Caso 'opcionais faltando: cada um diz para que serve' (-not ($r | Where-Object { $_.cor -eq 'amarelo' -and -not $_.paraQue }))

# Exportar os fundos: basta um dos dois Playwright
foreach ($caso in @(@($true, $false), @($false, $true))) {
    $item = Get-Item1 @(Get-Semaforo (New-Fatos @{ PlaywrightNpm = $caso[0]; PlaywrightPython = $caso[1] })) 'playwright'
    Test-Caso "Playwright npm=$($caso[0]) python=$($caso[1]): verde" ($item.cor -eq 'verde')
}

# Política que impede scripts
foreach ($politica in 'Restricted', 'AllSigned') {
    $item = Get-Item1 @(Get-Semaforo (New-Fatos @{ Politica = $politica })) 'politica'
    Test-Caso "política $politica`: amarelo" ($item.cor -eq 'amarelo')
}

# Os identificadores do winget são os mesmos da trava de instalação e das regras
$repositorio = Split-Path (Split-Path (Split-Path $PSScriptRoot))
$porta = Join-Path $repositorio 'hooks\porta.py'
if (Test-Path -LiteralPath $porta) {
    $bloco = [regex]::Match((Get-Content -LiteralPath $porta -Raw -Encoding UTF8), '(?s)WINGET = \{.*?\n\}').Value
    $oficiais = [regex]::Matches($bloco, ':\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
    $regras = Get-Content -LiteralPath (Join-Path $repositorio 'hooks\regras.md') -Raw -Encoding UTF8
    $vazio = New-Fatos @{ Python = $null; PyLauncher = $null; Git = $null; Desktop = $null; TabularEditor = $null
        DaxStudio = $null; Node = $null; GitBash = $false }
    $usados = @(Get-Semaforo $vazio) | ForEach-Object { [regex]::Matches([string]$_.resolver, '--id (\S+)') } |
        ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique
    Test-Caso 'fontes: a checagem usa identificadores' (@($usados).Count -ge 6) "$usados"
    Test-Caso 'fontes: todos estão na trava de instalação' (-not ($usados | Where-Object { $oficiais -notcontains $_ })) "$usados"
    Test-Caso 'fontes: a checagem cobre toda a trava' (-not ($oficiais | Where-Object { $usados -notcontains $_ })) "$oficiais"
    Test-Caso 'fontes: todos estão nas regras' (-not ($usados | Where-Object { -not $regras.Contains($_) }))
}

# O script inteiro, de verdade
$shell = (Get-Process -Id $PID).Path
$script = Join-Path $PSScriptRoot 'checar_ambiente.ps1'
function Invoke-Checagem([string]$Caminho) {
    $antes = $env:PATH
    try {
        if ($Caminho) { $env:PATH = $Caminho }
        $relogio = [Diagnostics.Stopwatch]::StartNew()
        $saida = & $shell -NoProfile -ExecutionPolicy Bypass -File $script -Json | Out-String
        return @{ codigo = $LASTEXITCODE; dados = ($saida | ConvertFrom-Json); segundos = $relogio.Elapsed.TotalSeconds }
    } finally { $env:PATH = $antes }
}

$real = Invoke-Checagem
$ids = @($real.dados.itens | ForEach-Object { $_.id })
Test-Caso 'real: sai com 0' ($real.codigo -eq 0)
Test-Caso 'real: todos os itens' ($ids.Count -eq @(Get-Semaforo (New-Fatos)).Count) "$ids"
Test-Caso 'real: termina em menos de 90 s' ($real.segundos -lt 90) "$($real.segundos)"

$semPython = ($env:PATH -split ';' | Where-Object { $_ -and -not (Test-Path (Join-Path $_ 'python.exe')) -and -not (Test-Path (Join-Path $_ 'py.exe')) }) -join ';'
$sem = Invoke-Checagem $semPython
$p = $sem.dados.itens | Where-Object { $_.id -eq 'python' }
Test-Caso 'sem Python no PATH: responde e marca vermelho' ($sem.codigo -eq 0 -and $p.cor -eq 'vermelho') "$($p.cor) $($p.achado)"

$texto = & $shell -NoProfile -ExecutionPolicy Bypass -File $script | Out-String
Test-Caso 'texto: tem o resultado geral' ($texto -match 'Resultado: (VERDE|AMARELO|VERMELHO)')

if ($script:Falhas) { Write-Host "`n$($script:Falhas.Count) falha(s) em $($script:Total) casos"; exit 1 }
Write-Host "`nAutoteste aprovado: $($script:Total) casos"
