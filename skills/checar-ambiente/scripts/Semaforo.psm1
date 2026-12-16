# Transforma o que foi encontrado no computador em semáforo. Get-Semaforo não sonda nada: recebe os fatos prontos.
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

# Opção de usar as conversas para treinar os modelos, pelo registro que o Claude Code guarda no computador.
# É um campo interno, sem documentação: se o formato mudar, devolve nada. Só sai daqui ligado/desligado e a data.
function Get-Privacidade([string]$Arquivo) {
    try {
        $texto = [IO.File]::ReadAllText($Arquivo)
        $conta = [regex]::Match($texto, '(?s)"oauthAccount"\s*:\s*\{.*?"accountUuid"\s*:\s*"([0-9a-zA-Z-]+)"').Groups[1].Value
        if (-not $conta) { return $null }
        $bloco = [regex]::Match($texto, '"groveConfigCache"\s*:\s*\{(?:\s*"[^"]*"\s*:\s*\{[^{}]*\}\s*,?)*?\s*"' +
            [regex]::Escape($conta) + '"\s*:\s*\{([^{}]*)\}').Groups[1].Value
        $valor = [regex]::Match($bloco, '"grove_enabled"\s*:\s*(true|false)').Groups[1].Value
        if (-not $valor) { return $null }
        $carimbo = [regex]::Match($bloco, '"timestamp"\s*:\s*(\d+)').Groups[1].Value
        $data = if ($carimbo) { [DateTimeOffset]::FromUnixTimeMilliseconds([long]$carimbo).ToLocalTime().ToString('dd/MM/yyyy', [Globalization.CultureInfo]::InvariantCulture) } else { '' }
        @{ ligada = ($valor -eq 'true'); data = $data }
    } catch { $null }
}

# Ambiente virtual padrão do exportador em Python, em <perfil>\.bb-automacao\venv: o python do PATH não o enxerga.
function Test-PlaywrightVenv([string]$Perfil) {
    [bool]($Perfil -and (Test-Path -LiteralPath (Join-Path $Perfil '.bb-automacao\venv\Lib\site-packages\playwright')))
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
    $comando = if ($Fatos.Node) { 'npm install --prefix "$env:USERPROFILE\.bb-automacao" playwright' } else { 'python -m venv "$env:USERPROFILE\.bb-automacao\venv"; & "$env:USERPROFILE\.bb-automacao\venv\Scripts\python.exe" -m pip install playwright' }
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

    # aviso: é escolha da pessoa, não falta de programa, por isso não entra no resultado geral
    $privacidade = $Fatos.Privacidade
    $estado = if (-not $privacidade) { 'não deu para ler neste computador' }
    else {
        'o registro local indica ' + $(if ($privacidade.ligada) { 'ligado' } else { 'desligado' }) + $(if ($privacidade.data) { " ($($privacidade.data))" })
    }
    New-Item1 'privacidade' 'Uso das conversas para treino' 'aviso' $estado 'saber o que acontece com os dados antes de usar os de um cliente' `
        'Pro, Max e Ultra: digite /privacy-settings no Claude Code. Free: claude.ai/settings/data-privacy-controls. Team, Enterprise e API: a regra é do administrador. Desligar o treino não impede o envio do que o agente lê.'
}

function Get-Resultado($Itens) {
    $cores = @($Itens | ForEach-Object { $_.cor })
    if ($cores -contains 'vermelho') { 'vermelho' } elseif ($cores -contains 'amarelo') { 'amarelo' } else { 'verde' }
}

Export-ModuleMember -Function Get-Semaforo, Get-Resultado, Get-Privacidade, Test-PlaywrightVenv
