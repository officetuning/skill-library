# Mostra o que pode ser desinstalado e por quê. NÃO remove nada: quem remove é o assistente, item por item, com o sim da pessoa.
# Uso: desinstalar.ps1 [-Json]            lista o plano
#      desinstalar.ps1 -Registrar         guarda o que já existe, antes da primeira instalação (não regrava)
#      desinstalar.ps1 -Anotar <id>       anota que o plugin instalou este item
# Windows PowerShell 5.1 e 7; não depende de Python.
param([switch]$Registrar, [string]$Anotar, [switch]$Json)

if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') {
    'Este computador restringe o PowerShell e o comando não consegue rodar. Não contorne a proteção: fale com o suporte.'
    exit 2
}
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false } catch { }
Import-Module (Join-Path $PSScriptRoot 'Desinstalar.psm1') -Force
$arquivo = Join-Path $env:USERPROFILE '.data-analyst-advisor\ambiente.json'
$registro = Read-Registro $arquivo

# O primeiro registro vence: refazê-lo depois de instalar apagaria a prova do que a pessoa já tinha.
if ($Registrar -and (Test-Path -LiteralPath $arquivo)) {
    if (-not $registro) { "O registro existe, mas não dá para ler: $arquivo. Nada foi alterado."; exit 1 }
    "Já havia um registro, de $($registro.data). Nada foi alterado."
    exit 0
}
if ($Anotar) {
    if ((Get-Ids) -notcontains $Anotar) { "Item desconhecido: $Anotar. Use um destes: $((Get-Ids) -join ', ')"; exit 2 }
    if (-not $registro) { 'Não há registro de antes. Rode com -Registrar antes da primeira instalação.'; exit 1 }
    if (@($registro.antes) -contains $Anotar) { "$Anotar já estava no computador antes: não foi anotado."; exit 0 }
    $registro.instalados = @(@($registro.instalados) + $Anotar | Sort-Object -Unique)
    Save-Registro $registro $arquivo
    "Anotado: $Anotar foi instalado pelo plugin."
    exit 0
}

# a mesma sondagem da checagem de ambiente, para as duas nunca discordarem
$checagem = Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'checar-ambiente\scripts\checar_ambiente.ps1'
$itens = (& $checagem -Json | Out-String | ConvertFrom-Json).itens
if (-not $itens) { 'A checagem de ambiente não respondeu. Nada foi alterado.'; exit 1 }
$presentes = @($itens | Where-Object { $_.cor -eq 'verde' -or $_.achado -like 'instalado*' } | ForEach-Object { $_.id } |
        Where-Object { (Get-Ids) -contains $_ })
if (Test-Path -LiteralPath (Join-Path $env:USERPROFILE '.bb-automacao')) { $presentes += 'pasta-builder' }
if (Get-Command python -CommandType Application -ErrorAction SilentlyContinue) {
    $ErrorActionPreference = 'Continue'
    $null = & python -I -c 'import importlib.util as u,sys; sys.exit(0 if u.find_spec(chr(80)+chr(73)+chr(76)) else 1)' 2>$null  # PIL, sem aspas: o 5.1 as perde
    if ($LASTEXITCODE -eq 0) { $presentes += 'pillow' }
    $ErrorActionPreference = 'Stop'
}

if ($Registrar) {
    Save-Registro (New-Registro $presentes (Get-Date -Format 'dd/MM/yyyy')) $arquivo
    "Registro guardado em $arquivo. Já estavam no computador: $(if ($presentes) { $presentes -join ', ' } else { 'nenhum dos programas do plugin' })."
    exit 0
}

$plano = @(Get-Plano -Presentes $presentes -Registro $registro)
if ($Json) { [pscustomobject]@{ registro = $registro; itens = $plano } | ConvertTo-Json -Depth 4; exit 0 }
if (-not $registro) { "Sem registro de antes: o plugin não sabe o que você já tinha. Confirme cada item.`n" }
foreach ($p in $plano) {
    "[$($p.sugestao.ToUpper())] $($p.nome): $($p.motivo)"
    if ($p.sugestao -ne 'manter') { "            Sem ele, você perde: $($p.perda)"; "            Comando: $($p.comando)" }
}
"`nNada foi removido."
exit 0
