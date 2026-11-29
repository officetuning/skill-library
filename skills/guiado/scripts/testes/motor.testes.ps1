# As partes em C#: se o computador não deixar carregar, a pessoa recebe uma frase clara.
Import-Module (Join-Path $PSScriptRoot '..\Motor.psm1') -Force
$quebrado = Join-Path $script:Temp 'quebrado.cs'
[IO.File]::WriteAllText($quebrado, 'isto não compila')
Assert-Contem (Get-Erro { Add-Motor -Fonte $quebrado -Tipo 'Guiado.Inexistente' }) 'NAOLE:' 'motor que não compila'
Assert-Igual (Get-Erro { Add-Motor }) '' 'motor carrega'
Assert-Igual ([bool]('Guiado.Texto' -as [type])) $true 'tipo disponível'
