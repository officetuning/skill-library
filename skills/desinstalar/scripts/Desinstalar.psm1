# Decide o que pode sair do computador. Get-Plano não sonda nem remove nada: recebe os fatos prontos.
# A ordem é a da remoção: primeiro o que depende dos outros; o Git no fim, porque o plugin precisa dele.

$script:Catalogo = @(
    @{ id = 'pasta-builder'; nome = 'Pasta de apoio do Background Builder (Playwright)'; perda = 'exportar os fundos do Background Builder sem abrir o site'
        comando = 'Remove-Item -LiteralPath "$env:USERPROFILE\.bb-automacao" -Recurse' }
    @{ id = 'pillow'; nome = 'Pillow (complemento do Python)'; perda = 'desenhar o passeio guiado e as figuras dos manuais'
        comando = 'python -m pip uninstall -y pillow' }
    @{ id = 'sqlserver'; nome = 'Módulo SqlServer'; perda = 'a IA ler os totais direto do relatório aberto'
        comando = 'Uninstall-Module -Name SqlServer -AllVersions' }
    @{ id = 'tabulareditor'; nome = 'Tabular Editor 2'; perda = 'revisar o modelo com o Best Practice Analyzer'
        comando = 'winget uninstall -e --id TabularEditor.TabularEditor.2 --source winget' }
    @{ id = 'daxstudio'; nome = 'DAX Studio'; perda = 'medir a velocidade dos cálculos'
        comando = 'winget uninstall -e --id DaxStudio.DaxStudio --source winget' }
    @{ id = 'node'; nome = 'Node.js'; perda = 'gerar o manual técnico em Word; outros programas do computador podem usar o Node.js'
        comando = 'winget uninstall -e --id OpenJS.NodeJS.LTS --source winget' }
    @{ id = 'desktop'; nome = 'Power BI Desktop'; perda = 'abrir e editar os seus relatórios (os arquivos continuam na pasta)'
        comando = 'winget uninstall -e --id Microsoft.PowerBI --source winget' }
    @{ id = 'python'; nome = 'Python'; perda = 'as conferências do plugin; outros programas do computador podem usar o Python'
        comando = 'winget uninstall -e --id Python.Python.3.13 --source winget' }
    @{ id = 'git'; nome = 'Git'; perda = 'baixar e atualizar o plugin; outros programas do computador podem usar o Git'
        comando = 'winget uninstall -e --id Git.Git --source winget' }
)

function Get-Ids { $script:Catalogo | ForEach-Object { $_.id } }

# Presentes: ids que estão no computador agora. Registro: $null ou { data; antes = ids; instalados = ids }.
# 'remover' só com prova (anotado pelo plugin e ausente antes); o resto é 'perguntar' ou 'manter'.
function Get-Plano {
    param([string[]]$Presentes, $Registro)
    foreach ($c in $script:Catalogo) {
        if ($Presentes -notcontains $c.id) { continue }
        if (-not $Registro) {
            $s = 'perguntar'; $m = 'não há registro de antes: só você sabe se já tinha'
        } elseif (@($Registro.antes) -contains $c.id) {
            if ($c.id -eq 'git') { $s = 'perguntar'; $m = 'o plugin precisa dele para chegar, por isso já estava aqui: você o instalou só para isso?' }
            else { $s = 'manter'; $m = "já estava aqui em $($Registro.data)" }
        } elseif (@($Registro.instalados) -contains $c.id) {
            $s = 'remover'; $m = "instalado pelo plugin depois de $($Registro.data)"
        } else {
            $s = 'perguntar'; $m = "apareceu depois de $($Registro.data), mas não foi anotado: pode ter vindo de outro programa"
        }
        [pscustomobject]@{ id = $c.id; nome = $c.nome; sugestao = $s; motivo = $m; perda = $c.perda; comando = $c.comando }
    }
}

function New-Registro([string[]]$Presentes, [string]$Data) {
    [pscustomobject]@{ data = $Data; antes = @($Presentes | Where-Object { $_ }); instalados = @() }
}

function Read-Registro([string]$Arquivo) {
    if (-not (Test-Path -LiteralPath $Arquivo)) { return $null }
    try {
        $r = [IO.File]::ReadAllText($Arquivo) | ConvertFrom-Json
        if (-not $r.data -or $null -eq $r.antes) { return $null }
        [pscustomobject]@{ data = "$($r.data)"; antes = @($r.antes); instalados = @($r.instalados | Where-Object { $_ }) }
    } catch { $null }
}

function Save-Registro($Registro, [string]$Arquivo) {
    $null = New-Item -ItemType Directory -Force -Path (Split-Path $Arquivo)
    [IO.File]::WriteAllText($Arquivo, ($Registro | ConvertTo-Json -Depth 3), (New-Object Text.UTF8Encoding $false))
}

Export-ModuleMember -Function Get-Ids, Get-Plano, New-Registro, Read-Registro, Save-Registro
