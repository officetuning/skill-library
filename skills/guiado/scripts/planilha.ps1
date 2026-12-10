# Linha de comando do modo guiado. Responde com um JSON em UTF-8.
# Uso: planilha.ps1 -Acao abas|examinar|conferir -Arquivo <caminho> [-Aba <nome>] [-LinhaCabecalho <n>]
#      [-Separador <c>] [-Codificacao utf-8|windows-1252|utf-16] [-Registro <arquivo.json>]
#      [-Pedidos <arquivo.json> -Saida <pasta>]
# Saída: 0 = ok; 2 = não foi possível ler ou entrada inválida; 3 = algum total não bateu.
# O 1 fica de fora: é com ele que o PowerShell sai quando nem chega a rodar o script.
# Nunca grava no arquivo de origem. Não informa somas nem quantidade de linhas antes da conferência.
param(
    [string]$Acao, [string]$Arquivo, [string]$Aba, [int]$LinhaCabecalho,
    [string]$Separador, [string]$Codificacao, [string]$Registro, [string]$Pedidos, [string]$Saida
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
# no modo restrito do PowerShell quase nada roda: avisa antes de qualquer outra coisa (texto sem acento direto)
if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') {
    '{ "ok": false, "erro": "Este computador restringe o PowerShell e o programa n\u00e3o consegue rodar. N\u00e3o contorne a prote\u00e7\u00e3o: fale com o suporte." }'
    exit 2
}
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
$utf8 = New-Object Text.UTF8Encoding $false
$maximoDeLinhas = 20

function Write-Resposta($Objeto, [int]$Codigo) {
    [Console]::Out.WriteLine(($Objeto | ConvertTo-Json -Depth 8))
    exit $Codigo
}

function Read-Json([string]$Caminho, [string]$Nome) {
    if (-not (Test-Path -LiteralPath $Caminho -PathType Leaf)) { throw "NAOLE: não encontrei o arquivo de $Nome." }
    try { Get-Content -LiteralPath $Caminho -Raw -Encoding UTF8 | ConvertFrom-Json }
    catch { throw "NAOLE: o arquivo de $Nome não está em um formato que eu entenda." }
}

function Get-Campo($Objeto, [string]$Nome) {
    if ($null -eq $Objeto) { return $null }
    $p = $Objeto.PSObject.Properties[$Nome]
    if ($p) { $p.Value } else { $null }
}

try {
    foreach ($modulo in 'LerPlanilha', 'ExaminarPlanilha', 'ConferirTotais') { Import-Module (Join-Path $PSScriptRoot "$modulo.psm1") -Force }
    if (@('abas', 'examinar', 'conferir') -notcontains $Acao) { throw 'NAOLE: a ação deve ser abas, examinar ou conferir.' }
    if (-not $Arquivo) { throw 'NAOLE: diga qual arquivo.' }

    if ($Acao -eq 'abas') {
        $abas = @(Get-Abas -Caminho $Arquivo | ForEach-Object {
            [ordered]@{ nome = $_.Nome; oculta = $_.Oculta; temDados = $_.Linhas -gt 0; colunas = $_.Colunas }
        })
        Write-Resposta ([ordered]@{ ok = $true; abas = $abas }) 0
    }

    $anterior = if ($Registro) { Read-Json $Registro 'registro' } else { $null }
    $ehCsv = [IO.Path]::GetExtension($Arquivo) -eq '.csv'
    $csvAnterior = Get-Campo $anterior 'csv'
    if (-not $Aba -and -not $ehCsv) { $Aba = [string](Get-Campo $anterior 'aba') }
    if (-not $LinhaCabecalho) { $LinhaCabecalho = [int](Get-Campo $anterior 'linhaCabecalho') }
    if (-not $Separador) { $Separador = [string](Get-Campo $csvAnterior 'separador') }
    if (-not $Codificacao) { $Codificacao = [string](Get-Campo $csvAnterior 'codificacao') }
    $leitura = @{ Caminho = $Arquivo }
    if ($Aba) { $leitura.Aba = $Aba }
    if ($LinhaCabecalho) { $leitura.LinhaCabecalho = $LinhaCabecalho }
    if ($Separador) { $leitura.Separador = $Separador }
    if ($Codificacao) { $leitura.Codificacao = $Codificacao }

    $pedidosLidos = @()
    if ($Acao -eq 'conferir') {
        if (-not $Pedidos -or -not $Saida) { throw 'NAOLE: para conferir, informe os pedidos e a pasta de saída.' }
        $pedidosLidos = @(Read-Json $Pedidos 'pedidos' | ForEach-Object { $_ })
        if (-not $pedidosLidos.Count) { throw 'NAOLE: a lista de pedidos está vazia.' }
        $pasta = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Saida)
        if (Test-Path -LiteralPath $pasta -PathType Leaf) { throw 'NAOLE: a saída precisa ser uma pasta, não um arquivo.' }
    }

    $tabela = Read-Tabela @leitura
    $listaDeAbas = if ($ehCsv) { @() } else { @(Get-Abas -Caminho $Arquivo) }
    $achados = @(Find-Achados -Tabela $tabela -Abas $listaDeAbas -Registro $anterior)

    if ($Acao -eq 'examinar') {
        $resumo = @($achados | ForEach-Object {
            # o que o registro já decidiu; "trocar" pede nova leitura e continua em aberto
            $decisao = $null
            foreach ($d in @(Get-Campo $anterior 'decisoes')) {
                $escolha = [string](Get-Campo $d 'escolha')
                if ($d -and (Get-Campo $d 'tipo') -eq $_.Tipo -and [string](Get-Campo $d 'coluna') -eq $_.Coluna -and
                    $escolha -ne 'trocar' -and $_.Escolhas -contains $escolha) { $decisao = $escolha }
            }
            [ordered]@{
                tipo = $_.Tipo; coluna = $_.Coluna; quantidade = $_.Quantidade
                linhas = @($_.Linhas | Select-Object -First $maximoDeLinhas); valores = @($_.Valores)
                escolhas = @($_.Escolhas); padrao = $_.Padrao; decisao = $decisao
            }
        })
        Write-Resposta ([ordered]@{
            ok = $true; arquivo = [IO.Path]::GetFileName($tabela.Arquivo); aba = $tabela.Aba
            linhaCabecalho = $tabela.LinhaCabecalho; colunas = @($tabela.Colunas); achados = $resumo
        }) 0
    }

    $dados = Invoke-Decisoes -Tabela $tabela -Achados $achados -Registro $anterior
    $resultados = @(foreach ($p in $pedidosLidos) {
        $tipo = [string](Get-Campo $p 'tipo')
        if (@('soma', 'linhas', 'distintos') -notcontains $tipo) { throw "NAOLE: o tipo de conferência '$tipo' não existe. Use soma, linhas ou distintos." }
        $argumentos = @{ Dados = $dados; Tipo = $tipo; Coluna = [string](Get-Campo $p 'coluna'); Esperado = (Get-Campo $p 'esperado'); Filtro = (Get-Campo $p 'filtro'); Tolerancia = (Get-Campo $p 'tolerancia') }
        Compare-Total @argumentos
    })

    New-Item -ItemType Directory -Path $pasta -Force | Out-Null
    $documento = Join-Path $pasta 'conferencia.md'
    $registroNovo = Join-Path $pasta 'registro.json'
    foreach ($destino in $documento, $registroNovo) {
        if ($destino -eq $tabela.Arquivo) { throw 'NAOLE: a saída não pode gravar por cima do arquivo de origem.' }
    }
    $texto = New-DocumentoConferencia -Tabela $tabela -Achados $achados -Registro $anterior -Resultados $resultados -Dados $dados -DataArquivo (Get-Item -LiteralPath $tabela.Arquivo).LastWriteTime
    [IO.File]::WriteAllText($documento, $texto, $utf8)
    $guardar = [ordered]@{
        versao = 1; aba = $tabela.Aba; linhaCabecalho = $tabela.LinhaCabecalho; colunas = @($tabela.Colunas)
        csv = $(if ($tabela.Csv) { [ordered]@{ separador = $tabela.Csv.Separador; codificacao = $tabela.Csv.Codificacao } } else { $null })
        decisoes = @(Get-Campo $anterior 'decisoes' | Where-Object { $_ })
    }
    [IO.File]::WriteAllText($registroNovo, ($guardar | ConvertTo-Json -Depth 8), $utf8)

    $saidaResultados = @($resultados | ForEach-Object {
        [ordered]@{
            situacao = $_.Situacao; motivo = $_.Motivo; tipo = $_.Tipo; coluna = $_.Coluna
            esperado = $_.Esperado; calculado = $_.Calculado; diferenca = $_.Diferenca; tolerancia = $_.Tolerancia; naoLidas = $_.NaoLidas
            candidatas = @($_.Candidatas | Select-Object -First $maximoDeLinhas | ForEach-Object { [ordered]@{ linha = $_.Numero; motivo = $_.Motivo } })
        }
    })
    $faltam = @($dados.Pendentes | ForEach-Object { [ordered]@{ tipo = $_.Tipo; coluna = $_.Coluna } })
    $codigo = if (@($resultados | Where-Object { $_.Situacao -eq 'nao-bateu' }).Count) { 3 } else { 0 }
    Write-Resposta ([ordered]@{ ok = $true; resultados = $saidaResultados; pendentes = $faltam; documento = $documento; registro = $registroNovo }) $codigo
}
catch {
    $mensagem = $_.Exception.Message
    if ($mensagem.StartsWith('NAOLE:')) { $mensagem = $mensagem.Substring(6).Trim() }
    else { $mensagem = "Não consegui concluir: $mensagem" }
    Write-Resposta ([ordered]@{ ok = $false; erro = $mensagem }) 2
}
