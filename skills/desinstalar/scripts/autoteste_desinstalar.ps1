# Autoteste do comando de desinstalação. Windows PowerShell 5.1 e 7.
# Usa um perfil temporário: não remove nem registra nada no perfil de verdade. Não troca a política de execução.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
Import-Module (Join-Path $PSScriptRoot 'Desinstalar.psm1') -Force
$script:Total = 0; $script:Falhas = @()
function Test-Caso([string]$Nome, [bool]$Ok, [string]$Detalhe = '') {
    $script:Total++
    if (-not $Ok) { $script:Falhas += $Nome; Write-Host "FALHA  $Nome $Detalhe" }
}
function Get-S($Plano, [string]$Id) { ($Plano | Where-Object { $_.id -eq $Id }).sugestao }

$todos = @(Get-Ids)
$p = @(Get-Plano -Presentes $todos -Registro $null)
Test-Caso 'sem registro: lista tudo o que está presente' ($p.Count -eq $todos.Count)
Test-Caso 'sem registro: só pergunta, nunca sugere remover' (-not ($p | Where-Object { $_.sugestao -ne 'perguntar' }))
Test-Caso 'todo item diz o que se perde e o comando' (-not ($p | Where-Object { -not $_.perda -or -not $_.comando }))
Test-Caso 'nenhum comando força' (-not ($p | Where-Object { $_.comando -match '-Force|--force' }))
$apaga = @($p | Where-Object { $_.comando -like 'Remove-Item*' })
Test-Caso 'só uma pasta é apagada, e é a do plugin' ($apaga.Count -eq 1 -and $apaga[0].comando -like '*\.bb-automacao" -Recurse')

$r = [pscustomobject]@{ data = '18/01/2027'; antes = @('python', 'git', 'desktop'); instalados = @('node', 'python') }
$q = @(Get-Plano -Presentes @('python', 'git', 'desktop', 'node', 'daxstudio') -Registro $r)
Test-Caso 'já tinha: manter' ((Get-S $q 'desktop') -eq 'manter')
Test-Caso 'já tinha vence a anotação' ((Get-S $q 'python') -eq 'manter')
Test-Caso 'instalado pelo plugin: remover' ((Get-S $q 'node') -eq 'remover')
Test-Caso 'apareceu sem anotação: perguntar' ((Get-S $q 'daxstudio') -eq 'perguntar')
Test-Caso 'Git que já estava: perguntar' ((Get-S $q 'git') -eq 'perguntar')
Test-Caso 'ausente não aparece' ($null -eq (Get-S $q 'tabulareditor'))
Test-Caso 'nada presente: plano vazio' (@(Get-Plano -Presentes @() -Registro $r).Count -eq 0)
Test-Caso 'ordem: Pillow antes do Python' ([array]::IndexOf($todos, 'pillow') -lt [array]::IndexOf($todos, 'python'))
Test-Caso 'ordem: Git por último' ($todos[-1] -eq 'git')

$semaforo = Get-Content -LiteralPath (Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'checar-ambiente\scripts\Semaforo.psm1') -Raw -Encoding UTF8
$ids = @($p | ForEach-Object { [regex]::Match($_.comando, '--id (\S+)').Groups[1].Value } | Where-Object { $_ } | Sort-Object -Unique)
$instala = @([regex]::Matches($semaforo, "New-Winget '([^']+)'") | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
Test-Caso 'winget: mesmos identificadores da instalação' (-not (Compare-Object $ids $instala)) "$ids | $instala"

# o script inteiro, num perfil temporário
$perfil = Join-Path ([IO.Path]::GetTempPath()) ('desinst-' + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path (Join-Path $perfil '.bb-automacao')
$antes = $env:USERPROFILE; $shell = (Get-Process -Id $PID).Path; $script = Join-Path $PSScriptRoot 'desinstalar.ps1'
$arquivo = Join-Path $perfil '.data-analyst-advisor\ambiente.json'
function Invoke-Script([string[]]$Opcoes) {
    $s = & $shell -NoProfile -File $script @Opcoes | Out-String
    @{ texto = $s; codigo = $LASTEXITCODE }
}
try {
    $env:USERPROFILE = $perfil
    $x = Invoke-Script '-Anotar', 'node'
    Test-Caso 'anotar sem registro: recusa' ($x.codigo -eq 1 -and -not (Test-Path $arquivo)) $x.texto
    $x = Invoke-Script '-Registrar'; $reg = Read-Registro $arquivo
    Test-Caso 'registrar: guarda o que já existe' ($x.codigo -eq 0 -and $reg.antes -contains 'pasta-builder') $x.texto
    $reg.antes = @('git'); Save-Registro $reg $arquivo
    $x = Invoke-Script '-Registrar'
    Test-Caso 'registrar de novo: não regrava' (@((Read-Registro $arquivo).antes).Count -eq 1) $x.texto
    $x = Invoke-Script '-Anotar', 'pasta-builder'
    Test-Caso 'anotar: guarda' ((Read-Registro $arquivo).instalados -contains 'pasta-builder') $x.texto
    $null = Invoke-Script '-Anotar', 'git'
    Test-Caso 'anotar o que já existia: não anota' ((Read-Registro $arquivo).instalados -notcontains 'git')
    Test-Caso 'anotar item desconhecido: erro' ((Invoke-Script '-Anotar', 'word').codigo -eq 2)
    $x = Invoke-Script '-Json'
    Test-Caso 'listar: a pasta anotada é para remover' ((Get-S ($x.texto | ConvertFrom-Json).itens 'pasta-builder') -eq 'remover') $x.texto
    Test-Caso 'listar: não removeu nada' (Test-Path (Join-Path $perfil '.bb-automacao'))
    [IO.File]::WriteAllText($arquivo, 'estragado')
    $x = Invoke-Script '-Registrar'
    Test-Caso 'registro ilegível: avisa e não regrava' ($x.codigo -eq 1 -and [IO.File]::ReadAllText($arquivo) -eq 'estragado') $x.texto
} finally {
    $env:USERPROFILE = $antes
    Remove-Item -LiteralPath $perfil -Recurse
}

if ($script:Falhas) { Write-Host "`n$($script:Falhas.Count) falha(s) em $($script:Total) casos"; exit 1 }
Write-Host "`nAutoteste aprovado: $($script:Total) casos"
