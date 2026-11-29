# Carrega as partes em C# (Motor.cs), compiladas na hora com o que o Windows já traz: nada é instalado.
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'

function Add-Motor {
    param([string]$Fonte = (Join-Path $PSScriptRoot 'Motor.cs'), [string]$Tipo = 'Guiado.Texto')
    if ($Tipo -as [type]) { return }
    try {
        Add-Type -AssemblyName System.IO.Compression
        $codigo = [IO.File]::ReadAllText($Fonte)
        Add-Type -TypeDefinition $codigo -Language CSharp -ReferencedAssemblies System.Xml
    }
    catch {
        throw 'NAOLE: este computador não deixou o programa preparar a leitura (pode ser uma proteção da empresa ou do antivírus). Não contorne a proteção: fale com o suporte.'
    }
}

Export-ModuleMember -Function Add-Motor
