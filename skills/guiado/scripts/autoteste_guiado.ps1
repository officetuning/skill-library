# Autoteste do modo guiado (Windows PowerShell 5.1 e PowerShell 7, sem Pester, sem Excel).
# Uso:  powershell -NoProfile -File autoteste_guiado.ps1   (ou pwsh -NoProfile -File ...)
# Cria arquivos inventados numa pasta temporária e a apaga no fim.
Set-StrictMode -Version 2
# O 5.1 aberto de dentro do pwsh herda os caminhos de módulos do 7 e perde cmdlets como Get-FileHash: volta aos do Windows.
if ($PSVersionTable.PSEdition -eq 'Desktop') {
    $env:PSModulePath = (@([Environment]::GetEnvironmentVariable('PSModulePath', 'User'), [Environment]::GetEnvironmentVariable('PSModulePath', 'Machine')) | Where-Object { $_ }) -join ';'
}
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
. (Join-Path $PSScriptRoot 'testes\Comum.ps1')

$script:Temp = Join-Path ([IO.Path]::GetTempPath()) ('guiado-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $script:Temp | Out-Null
try {
    foreach ($arquivo in Get-ChildItem (Join-Path $PSScriptRoot 'testes') -Filter '*.testes.ps1' | Sort-Object Name) {
        try { . $arquivo.FullName }
        catch { Add-Falha "$($arquivo.Name) interrompido" $_.Exception.Message }
    }
}
finally { Remove-Item -LiteralPath $script:Temp -Recurse -Force -ErrorAction SilentlyContinue }

if ($script:Falhas.Count) {
    $script:Falhas | ForEach-Object { Write-Output "FALHA  $_" }
    Write-Output "`n$($script:Falhas.Count) falha(s) em $($script:Total) casos"
    exit 1
}
Write-Output "Autoteste aprovado: $($script:Total) casos"
exit 0
