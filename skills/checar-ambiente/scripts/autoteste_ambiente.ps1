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
        Politica = 'RemoteSigned'; Assistente = 'claude'
    }
    foreach ($k in $Troca.Keys) { $f[$k] = $Troca[$k] }
    return $f
}

function Get-Item1($Lista, [string]$Id) { $Lista | Where-Object { $_.id -eq $Id } }

# Tudo presente
$r = @(Get-Semaforo (New-Fatos))
Test-Caso 'tudo presente: geral verde' ((Get-Resultado $r) -eq 'verde')
Test-Caso 'tudo presente: nada a resolver' (-not ($r | Where-Object { $_.resolver -and $_.cor -ne 'aviso' }))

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

# Playwright em Python: o plugin manda instalar num ambiente virtual, que o python do PATH não enxerga
$perfil = Join-Path ([IO.Path]::GetTempPath()) ("perfil-" + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path (Join-Path $perfil '.bb-automacao')
Test-Caso 'ambiente virtual sem o pacote: não encontrado' (-not (Test-PlaywrightVenv $perfil))
$null = New-Item -ItemType Directory -Path (Join-Path $perfil '.bb-automacao\venv\Lib\site-packages\playwright')
Test-Caso 'ambiente virtual com o pacote: encontrado' (Test-PlaywrightVenv $perfil)
$resolver = (Get-Item1 @(Get-Semaforo (New-Fatos @{ Node = $null; PlaywrightNpm = $false })) 'playwright').resolver
Test-Caso 'sem Node: manda instalar no ambiente virtual padrão' ($resolver -like '*-m venv*.bb-automacao\venv*pip install playwright*') $resolver
$porta = Join-Path (Split-Path (Split-Path (Split-Path $PSScriptRoot))) 'hooks'
if ((Test-Path -LiteralPath (Join-Path $porta 'porta.py')) -and (Get-Command python -ErrorAction SilentlyContinue)) {
    $env:COMANDO_TESTE = $resolver
    $veredito = & python -I -c "import sys,os; sys.path.insert(0, sys.argv[1]); import porta; r = porta.fonte(os.environ['COMANDO_TESTE']); print(r and r[0])" $porta
    Test-Caso 'o comando de instalação passa pela trava' ("$veredito" -eq 'True') "$veredito"
}
$antesPerfil = $env:USERPROFILE
try {
    $env:USERPROFILE = $perfil
    $saida = & (Get-Process -Id $PID).Path -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'checar_ambiente.ps1') -Json | Out-String
} finally { $env:USERPROFILE = $antesPerfil }
$item = ($saida | ConvertFrom-Json).itens | Where-Object { $_.id -eq 'playwright' }
Test-Caso 'script inteiro: acha o ambiente virtual' ($item.cor -eq 'verde') "$($item.achado)"
Remove-Item -LiteralPath $perfil -Recurse -Force

# Qual assistente: o Codex aberto de dentro do Claude herda as variáveis do Claude, e o Codex vence
Test-Caso 'assistente: só variáveis do Claude é claude' ((Get-Assistente @{ CLAUDECODE = '1' }) -eq 'claude')
Test-Caso 'assistente: variáveis do Codex é codex' ((Get-Assistente @{ CODEX_THREAD_ID = 'abc' }) -eq 'codex')
Test-Caso 'assistente: Codex dentro do Claude é codex' ((Get-Assistente @{ CLAUDECODE = '1'; CODEX_THREAD_ID = 'abc'; CODEX_VERSION = '0.1' }) -eq 'codex')
Test-Caso 'assistente: nenhuma variável é outro' ((Get-Assistente @{ CLAUDECODE = ''; CODEX_THREAD_ID = '' }) -eq 'outro')
foreach ($caso in @(@('codex', 'não tem a opção'), @('outro', 'não deu para saber'))) {
    $r = @(Get-Semaforo (New-Fatos @{ Assistente = $caso[0]; Privacidade = @{ ligada = $true; data = '25/11/2026' } }))
    $item = Get-Item1 $r 'privacidade'
    Test-Caso "privacidade no $($caso[0]): aviso sem afirmar o registro do Claude" ($item.cor -eq 'aviso' -and $item.achado -like "*$($caso[1])*" -and $item.achado -notlike '*registro local*') $item.achado
    Test-Caso "privacidade no $($caso[0]): não muda o resultado" ((Get-Resultado $r) -eq 'verde')
}
$r = @(Get-Semaforo (New-Fatos @{ Assistente = 'codex' }))
Test-Caso 'privacidade no codex: não manda usar o /privacy-settings como caminho' ((Get-Item1 $r 'privacidade').resolver -notlike 'Pro, Max*')

# Privacidade: é aviso, sempre com a orientação, e não muda o resultado geral
foreach ($caso in @(@($true, 'ligado'), @($false, 'desligado'), @($null, 'não deu para ler'))) {
    $priv = if ($null -eq $caso[0]) { $null } else { @{ ligada = $caso[0]; data = '25/11/2026' } }
    $r = @(Get-Semaforo (New-Fatos @{ Privacidade = $priv }))
    $item = Get-Item1 $r 'privacidade'
    Test-Caso "privacidade $($caso[1]): aviso com o texto certo" ($item.cor -eq 'aviso' -and $item.achado -like "*$($caso[1])*") "$($item.cor) $($item.achado)"
    Test-Caso "privacidade $($caso[1]): orienta o /privacy-settings" ($item.resolver -like '*/privacy-settings*')
    Test-Caso "privacidade $($caso[1]): cobre Free e empresa" ($item.resolver -like '*Free*data-privacy-controls*' -and $item.resolver -like '*Team*administrador*') $item.resolver
    Test-Caso "privacidade $($caso[1]): não afirma como certo" ($null -eq $caso[0] -or $item.achado -like 'o registro local indica*') $item.achado
    Test-Caso "privacidade $($caso[1]): não muda o resultado" ((Get-Resultado $r) -eq 'verde')
}

# Leitura do registro local, com contas inventadas
$pasta = Join-Path ([IO.Path]::GetTempPath()) ("priv-" + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $pasta
$arquivo = Join-Path $pasta '.claude.json'
function Set-Registro([string]$Texto) { [IO.File]::WriteAllText($arquivo, $Texto) }
$conta = '"oauthAccount": {"emailAddress": "aluno@exemplo.com", "accountUuid": "aaaa-1111"}'
$chaves = '"projects": {"C:/x": {}, "c:/x": {}}'
foreach ($valor in 'true', 'false') {
    Set-Registro "{ $chaves, $conta, ""groveConfigCache"": {""bbbb-2222"": {""grove_enabled"": $(if ($valor -eq 'true') { 'false' } else { 'true' }), ""timestamp"": 1}, ""aaaa-1111"": {""grove_enabled"": $valor, ""timestamp"": 1795621162011}} }"
    $lido = Get-Privacidade $arquivo
    Test-Caso "registro $valor`: lê a conta em uso" ("$($lido.ligada)" -eq $valor -and $lido.data -like '??/??/2026') "$($lido.ligada) $($lido.data)"
}
Set-Registro "{ $conta, ""groveConfigCache"": {""bbbb-2222"": {""grove_enabled"": true, ""timestamp"": 1}} }"
Test-Caso 'registro só de outra conta: não afirma nada' ($null -eq (Get-Privacidade $arquivo))
Set-Registro "{ $conta }"
Test-Caso 'registro sem o campo: não afirma nada' ($null -eq (Get-Privacidade $arquivo))
Test-Caso 'registro ausente: não afirma nada' ($null -eq (Get-Privacidade (Join-Path $pasta 'nao-existe.json')))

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

Set-Registro "{ $conta, ""groveConfigCache"": {""aaaa-1111"": {""grove_enabled"": true, ""timestamp"": 1795621162011}} }"
# o script decide o assistente pelas variáveis de ambiente: aqui o teste se declara Claude Code (e não Codex)
$antesConfig = $env:CLAUDE_CONFIG_DIR; $antesClaude = $env:CLAUDECODE; $antesCodex = $env:CODEX_THREAD_ID
try {
    $env:CLAUDE_CONFIG_DIR = $pasta; $env:CLAUDECODE = '1'; $env:CODEX_THREAD_ID = $null
    $saida = & $shell -NoProfile -ExecutionPolicy Bypass -File $script -Json | Out-String
} finally { $env:CLAUDE_CONFIG_DIR = $antesConfig; $env:CLAUDECODE = $antesClaude; $env:CODEX_THREAD_ID = $antesCodex }
$item = ($saida | ConvertFrom-Json).itens | Where-Object { $_.id -eq 'privacidade' }
Test-Caso 'script inteiro: lê o registro da pasta de configuração' ($item.achado -like '*indica ligado*') "$($item.achado)"
Test-Caso 'script inteiro: não mostra e-mail nem id da conta' ($saida -notmatch 'exemplo\.com|aaaa-1111')
Remove-Item -LiteralPath $pasta -Recurse -Force

$texto = & $shell -NoProfile -ExecutionPolicy Bypass -File $script | Out-String
Test-Caso 'texto: tem o resultado geral' ($texto -match 'Resultado: (VERDE|AMARELO|VERMELHO)')

if ($script:Falhas) { Write-Host "`n$($script:Falhas.Count) falha(s) em $($script:Total) casos"; exit 1 }
Write-Host "`nAutoteste aprovado: $($script:Total) casos"
