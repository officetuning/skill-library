# Transforma o que foi encontrado no computador em semáforo. Não sonda nada: recebe os fatos prontos.
# Vermelho só para o que impede o uso básico do plugin; o resto, quando falta, é amarelo e diz para que serve.

function New-Winget([string]$Id, [string]$Extra = '') {
    "winget install -e --id $Id --source winget$Extra"
}

function New-Item1([string]$Id, [string]$Nome, [string]$Cor, [string]$Achado, [string]$ParaQue, [string]$Resolver) {
    [pscustomobject]@{ id = $Id; nome = $Nome; cor = $Cor; achado = $Achado; paraQue = $ParaQue; resolver = $Resolver }
}

# Um programa: presente é verde; ausente leva a cor e o comando.
function Get-Programa($Id, $Nome, $Versao, $CorSeFalta, $ParaQue, $Resolver) {
    if ($Versao) { New-Item1 $Id $Nome 'verde' "$Versao" $ParaQue '' }
    else { New-Item1 $Id $Nome $CorSeFalta 'não encontrado' $ParaQue $Resolver }
}

function Get-Semaforo {
    param([Parameter(Mandatory)][hashtable]$Fatos)

    $paraPython = 'conferências automáticas do plugin e scripts de qualidade'
    if ($Fatos.Python) {
        New-Item1 'python' 'Python' 'verde' $Fatos.Python $paraPython ''
    } elseif ($Fatos.PyLauncher) {
        New-Item1 'python' 'Python' 'vermelho' "instalado ($($Fatos.PyLauncher)), mas o comando python não o encontra" $paraPython `
            'Não instale outro. Em Configurações, procure Aliases de execução do aplicativo e desligue python.exe e python3.exe; se continuar, ponha a pasta do Python no PATH.'
    } else {
        New-Item1 'python' 'Python' 'vermelho' 'não encontrado' $paraPython `
            (New-Winget 'Python.Python.3.13' ' --override "/quiet PrependPath=1"')
    }

    Get-Programa 'git' 'Git' $Fatos.Git 'vermelho' 'instalar e atualizar o plugin e guardar versões do projeto' (New-Winget 'Git.Git')
    Get-Programa 'desktop' 'Power BI Desktop' $Fatos.Desktop 'vermelho' 'abrir, conferir e capturar o relatório' (New-Winget 'Microsoft.PowerBI')

    $bash = if ($Fatos.GitBash) { 'presente' } else { $null }
    Get-Programa 'gitbash' 'Git Bash' $bash 'amarelo' 'comandos em bash; sem ele o Claude Code usa o PowerShell' (New-Winget 'Git.Git')

    $sql = if ($Fatos.SqlServer) { 'instalado' } else { $null }
    Get-Programa 'sqlserver' 'Módulo SqlServer' $sql 'amarelo' 'ler valores e testar medidas no motor' `
        'Install-Module -Name SqlServer -Scope CurrentUser'
    Get-Programa 'tabulareditor' 'Tabular Editor 2' $Fatos.TabularEditor 'amarelo' 'revisar o modelo com o Best Practice Analyzer' `
        (New-Winget 'TabularEditor.TabularEditor.2')
    Get-Programa 'daxstudio' 'DAX Studio' $Fatos.DaxStudio 'amarelo' 'medir desempenho de consultas' (New-Winget 'DaxStudio.DaxStudio')
    Get-Programa 'node' 'Node.js' $Fatos.Node 'amarelo' 'exportar fundos do Background Builder (há alternativa em Python)' `
        (New-Winget 'OpenJS.NodeJS.LTS')

    $playwright = if ($Fatos.PlaywrightNpm) { 'instalado (Node)' } elseif ($Fatos.PlaywrightPython) { 'instalado (Python)' } else { $null }
    $comando = if ($Fatos.Node) { 'npm install --prefix "$env:USERPROFILE\.bb-automacao" playwright' } else { 'python -m pip install playwright' }
    Get-Programa 'playwright' 'Playwright' $playwright 'amarelo' 'exportar fundos do Background Builder sem abrir o site' $comando

    $navegador = if ($Fatos.Navegador) { 'Edge ou Chrome presente' } else { $null }
    Get-Programa 'navegador' 'Navegador' $navegador 'amarelo' 'exportar fundos do Background Builder' 'Instalar o Microsoft Edge pelo site oficial da Microsoft.'

    $paraScripts = 'rodar os scripts do plugin (captura de tela, consultas, modo guiado)'
    if ($Fatos.Politica -in 'Restricted', 'AllSigned') {
        New-Item1 'politica' 'Execução de scripts' 'amarelo' "bloqueada ($($Fatos.Politica))" $paraScripts `
            'O Claude pede autorização para liberar só cada execução. Em computador de empresa, falar com o suporte.'
    } else {
        New-Item1 'politica' 'Execução de scripts' 'verde' "$($Fatos.Politica)" $paraScripts ''
    }
}

function Get-Resultado($Itens) {
    $cores = @($Itens | ForEach-Object { $_.cor })
    if ($cores -contains 'vermelho') { 'vermelho' } elseif ($cores -contains 'amarelo') { 'amarelo' } else { 'verde' }
}

Export-ModuleMember -Function Get-Semaforo, Get-Resultado
