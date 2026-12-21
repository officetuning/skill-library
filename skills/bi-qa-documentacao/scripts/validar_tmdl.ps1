<#
.SYNOPSIS
    Valida a pasta TMDL de um modelo (definition) com o leitor oficial da Microsoft, antes de abrir no Desktop.
.DESCRIPTION
    O Power BI Desktop NÃO avisa quando o TMDL está inválido: abre o projeto com o modelo vazio (sem tabelas).
    Este script usa o TmdlSerializer do módulo SqlServer e diz o erro de sintaxe (propriedade desconhecida,
    indentação, objeto que não existe) ou lista as tabelas e os papéis que leu. Não abre o Desktop nem altera arquivos.
    Sai com 0 se a pasta é válida, 1 se tem erro e 3 se faltar o módulo SqlServer (Install-Module -Name SqlServer -Scope CurrentUser).
.EXAMPLE
    .\validar_tmdl.ps1 ".\Projeto.SemanticModel\definition"
#>
[CmdletBinding()]
param([Parameter(Mandatory = $true)] [string]$Pasta)
$ErrorActionPreference = 'Stop'
$Pasta = (Resolve-Path -LiteralPath $Pasta).Path
$modulo = Get-Module -ListAvailable SqlServer | Sort-Object Version -Descending | Select-Object -First 1
if (-not $modulo) { Write-Host 'Módulo SqlServer não encontrado. Instale: Install-Module -Name SqlServer -Scope CurrentUser'; exit 3 }
# PowerShell 7 usa as bibliotecas da pasta coreclr; o 5.1, as da pasta do módulo.
$pastaDll = if ($PSVersionTable.PSEdition -eq 'Core' -and (Test-Path (Join-Path $modulo.ModuleBase 'coreclr'))) { Join-Path $modulo.ModuleBase 'coreclr' } else { $modulo.ModuleBase }
$tabular = Join-Path $pastaDll 'Microsoft.AnalysisServices.Tabular.dll'
if (-not (Test-Path -LiteralPath $tabular)) { Write-Host "Biblioteca não encontrada: $tabular"; exit 3 }
foreach ($n in 'Microsoft.AnalysisServices.Core.dll', 'Microsoft.AnalysisServices.Tabular.Json.dll', 'Microsoft.AnalysisServices.Tabular.dll') {
    $c = Join-Path $pastaDll $n
    if (Test-Path -LiteralPath $c) { try { Add-Type -Path $c } catch { } }
}
try {
    $m = [Microsoft.AnalysisServices.Tabular.TmdlSerializer]::DeserializeModelFromFolder($Pasta)
    Write-Host ('ok: {0} tabela(s): {1}' -f $m.Tables.Count, (($m.Tables | ForEach-Object Name) -join ', '))
    Write-Host ('    {0} papel(is): {1}' -f $m.Roles.Count, (($m.Roles | ForEach-Object Name) -join ', '))
    Write-Host ('    {0} relacionamento(s)' -f $m.Relationships.Count)
    exit 0
} catch {
    $e = $_.Exception
    while ($e.InnerException) { $e = $e.InnerException }
    Write-Host ('ERRO: ' + $e.Message)
    exit 1
}
