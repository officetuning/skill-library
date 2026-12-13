# Carrega as partes em C# (Motor.cs), compiladas na hora com o que o Windows já traz: nada é instalado.
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'

function Add-Motor {
    param([string]$Fonte = (Join-Path $PSScriptRoot 'Motor.cs'), [string]$Tipo = 'Guiado.Texto')
    if ($Tipo -as [type]) { return }
    try {
        Add-Type -AssemblyName System.IO.Compression
        $codigo = [IO.File]::ReadAllText($Fonte)
        # o Windows PowerShell 5.1 traz Regex em System.dll; o PowerShell 7 pede o assembly à parte
        $referencias = @('System.Xml')
        if ($PSVersionTable.PSEdition -eq 'Core') {
            $referencias = @('System.Text.RegularExpressions', 'System.Collections', 'System.Linq', 'System.Runtime', 'System.Xml.ReaderWriter', 'System.IO.Compression', 'System.Console')
        }
        Add-Type -TypeDefinition $codigo -Language CSharp -ReferencedAssemblies $referencias
    }
    catch {
        $detalhe = (($_.Exception.Message -split '\r?\n' | Where-Object { $_.Trim() } | Select-Object -First 1) -replace '\s+', ' ')
        if ($detalhe.Length -gt 200) { $detalhe = $detalhe.Substring(0, 200) }
        throw "NAOLE: este computador não deixou o programa preparar a leitura (pode ser uma proteção da empresa ou do antivírus). Não contorne a proteção: fale com o suporte. Detalhe técnico: $detalhe"
    }
}

Export-ModuleMember -Function Add-Motor
