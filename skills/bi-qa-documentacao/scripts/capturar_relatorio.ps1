<#
.SYNOPSIS
  Abre uma CÓPIA do projeto no Power BI Desktop, percorre as páginas e salva um PNG de cada.
.DESCRIPTION
  Navega pelas abas via acessibilidade do Windows (sem mouse nem teclado) e recorta só a área do
  relatório: faixa de opções e nome da conta ficam de fora. Inclui Dica e Detalhe. O original não é
  aberto. Só é encerrado (sem salvar) o Desktop cuja linha de comando aponta para a cópia; um que o
  usuário abra enquanto isso não é tocado. A janela vem para a frente durante a captura: não digite nela.
.PARAMETER Filtro
  "Página::Tabela::Coluna::Valor": grava o item no filtro da página, na cópia, para ver Dica ou
  Detalhe com dados. É a página em si, não o passar do mouse sobre o visual.
.PARAMETER Atualizar
  Descarta o cache de dados da CÓPIA (o original não é tocado) e atualiza o modelo antes de capturar.
  Use depois de mudar o modelo ou a fonte: com um `cache.abf` no projeto, o Desktop abre com os
  dados de antes e as telas saem desatualizadas, sem aviso. Precisa do módulo SqlServer e da fonte
  de dados acessível.
.EXAMPLE
  powershell -File capturar_relatorio.ps1 -Projeto "C:\proj\Vendas.pbip" -Saida C:\temp\telas -Filtro "Detalhe do País::Loja::País da Loja::Brasil"
#>
param(
    [Parameter(Mandatory)][string]$Projeto,
    [Parameter(Mandatory)][string]$Saida,
    [string[]]$Paginas,
    [string[]]$Filtro,
    [int]$Espera = 240,
    [switch]$Manter,
    [switch]$Atualizar
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing, UIAutomationClient, UIAutomationTypes
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class Janela {
 [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Dir, B; }
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
'@
[Janela]::SetProcessDPIAware() | Out-Null
$AE = [System.Windows.Automation.AutomationElement]
$tudo = [System.Windows.Automation.TreeScope]::Descendants

function Read-Json($arquivo) { Get-Content -LiteralPath $arquivo -Raw -Encoding UTF8 | ConvertFrom-Json }

# 1. cópia
$Projeto = (Resolve-Path -LiteralPath $Projeto).Path
$origem = Split-Path $Projeto
$relatorio = (Read-Json $Projeto).artifacts[0].report.path
$modelo = (Read-Json (Join-Path $origem "$relatorio\definition.pbir")).datasetReference.byPath.path
if (-not $modelo) { throw 'Relatório ligado a modelo publicado (byConnection): abra à mão.' }
$trabalho = Join-Path $env:TEMP ('telas-pbi-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
$copia = Join-Path $trabalho 'p'
New-Item -ItemType Directory -Force -Path $copia, $Saida | Out-Null
$Saida = (Resolve-Path -LiteralPath $Saida).Path
$nomeModelo = Split-Path $modelo -Leaf
Copy-Item -LiteralPath $Projeto -Destination $copia
Copy-Item -LiteralPath (Join-Path $origem $relatorio) -Destination $copia -Recurse
Copy-Item -LiteralPath (Join-Path $origem "$relatorio\$modelo") -Destination (Join-Path $copia $nomeModelo) -Recurse
$cacheCopia = Join-Path $copia "$nomeModelo\.pbi\cache.abf"
if ($Atualizar -and (Test-Path -LiteralPath $cacheCopia)) { Remove-Item -LiteralPath $cacheCopia -Force }
$semDados = -not (Test-Path -LiteralPath $cacheCopia)
if (-not $semDados) {
    Write-Host 'Aviso: o projeto tem cache de dados; as telas mostram os dados do cache. Se o modelo ou a fonte mudou, rode de novo com -Atualizar.'
}

# 2. páginas e filtros
$def = Join-Path $copia "$relatorio\definition"
# resumo das páginas como estão no original, antes da captura (sem Python não há marca)
$marcador = Join-Path $PSScriptRoot 'marca_telas.py'
$origemDef = Join-Path $origem "$relatorio\definition"
$resumo = try { & python $marcador $origemDef } catch { $null }
$ordem = (Read-Json "$def\pages\pages.json").pageOrder
# @(): com uma página só, sem isto não há .Count e a espera pelo Desktop é pulada
$lista = @(foreach ($id in $ordem) {
    [pscustomobject]@{ Id = $id; Nome = (Read-Json "$def\pages\$id\page.json").displayName; Arquivo = "$def\pages\$id\page.json" }
})
foreach ($f in $Filtro) {
    $parte = $f -split '::'
    if ($parte.Count -ne 4) { throw "Filtro deve ser Página::Tabela::Coluna::Valor: $f" }
    $pg = $lista | Where-Object Nome -eq $parte[0]
    if (-not $pg) { throw "Página não encontrada: $($parte[0])" }
    $json = Read-Json $pg.Arquivo
    $coluna = @{ Column = @{ Expression = @{ SourceRef = @{ Entity = $parte[1] } }; Property = $parte[2] } }
    $onde = @{ Version = 2; From = @(@{ Name = 'f'; Entity = $parte[1]; Type = 0 }); Where = @(@{ Condition = @{ In = @{
        Expressions = @(@{ Column = @{ Expression = @{ SourceRef = @{ Source = 'f' } }; Property = $parte[2] } })
        Values      = @(, @(@{ Literal = @{ Value = "'" + $parte[3].Replace("'", "''") + "'" } })) } } }) }
    if (-not $json.filterConfig) { $json | Add-Member filterConfig ([pscustomobject]@{ filters = @() }) -Force }
    $atual = @($json.filterConfig.filters) | Where-Object { $_.field.Column.Property -eq $parte[2] } | Select-Object -First 1
    if ($atual) { $atual | Add-Member filter $onde -Force }
    else {
        $novo = [pscustomobject]@{ name = [guid]::NewGuid().ToString('N').Substring(0, 20); field = $coluna; type = 'Categorical'; filter = $onde }
        $json.filterConfig.filters = @($json.filterConfig.filters) + $novo
    }
    [IO.File]::WriteAllText($pg.Arquivo, ($json | ConvertTo-Json -Depth 60), (New-Object Text.UTF8Encoding $false))
}
if ($Paginas) {
    $falta = $Paginas | Where-Object { $_ -notin $lista.Nome }
    if ($falta) { throw "Página não encontrada: $($falta -join ', ')" }
}

# 3. abrir: o Desktop desta execução é o que tem a cópia na linha de comando
Start-Process (Join-Path $copia (Split-Path $Projeto -Leaf))
$meu = $null
try {
    $limite = (Get-Date).AddSeconds($Espera)
    function Find-Classe($padrao) {
        $janela = $AE::FromHandle((Get-Process -Id $meu).MainWindowHandle)
        @($janela.FindAll($tudo, [System.Windows.Automation.Condition]::TrueCondition) | Where-Object { $_.Current.ClassName -match $padrao })
    }
    $abas = @()
    while ($abas.Count -lt $lista.Count) {
        if ((Get-Date) -gt $limite) { throw "O relatório não abriu em $Espera s (abas vistas: $($abas.Count) de $($lista.Count))." }
        Start-Sleep 5
        $meus = @(Get-CimInstance Win32_Process -Filter "Name='PBIDesktop.exe'" |
            Where-Object { $_.CommandLine -and $_.CommandLine.Contains((Split-Path $trabalho -Leaf)) })
        if ($meus.Count -ne 1 -or (Get-Process -Id $meus[0].ProcessId).MainWindowHandle -eq 0) { continue }
        $meu = $meus[0].ProcessId
        try { $abas = Find-Classe 'thumbnail-container' } catch { $abas = @() }
    }
    $janela = (Get-Process -Id $meu).MainWindowHandle
    [Janela]::ShowWindow($janela, 3) | Out-Null

    # projeto sem cache abre com as tabelas vazias: atualiza o modelo da cópia antes de capturar
    $atualizado = $true
    if ($semDados) {
        try {
            Import-Module SqlServer
            $ms = Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe'" | Where-Object { $_.ParentProcessId -eq $meu } | Select-Object -First 1
            $porta = (Get-NetTCPConnection -OwningProcess $ms.ProcessId -State Listen | Select-Object -First 1).LocalPort
            $cat = [regex]::Match((Invoke-ASCmd -Server "localhost:$porta" -Query 'SELECT [CATALOG_NAME] FROM $SYSTEM.DBSCHEMA_CATALOGS'), '<CATALOG_NAME>(.*?)</CATALOG_NAME>').Groups[1].Value
            $resposta = Invoke-ASCmd -Server "localhost:$porta" -Database $cat -Query ('{"refresh":{"type":"full","objects":[{"database":"' + $cat + '"}]}}')
            if ($resposta -match '<(\w+:)?(Error|Exception)\b') { throw 'o motor recusou a atualização (fonte indisponível?)' }
            Start-Sleep 15
        }
        catch {
            $atualizado = $false
            Write-Warning "Dados não atualizados, os visuais podem sair vazios: $($_.Exception.Message) (precisa do módulo SqlServer)"
        }
    }
    $capturadas = 0

    function Get-Imagem {
        $area = (Find-Classe '^visualContainerHost') | Select-Object -First 1
        if (-not $area) { return $null }
        $a = $area.Current.BoundingRectangle
        $r = New-Object Janela+R; [Janela]::GetWindowRect($janela, [ref]$r) | Out-Null
        $b = New-Object System.Drawing.Bitmap ($r.Dir - $r.L), ($r.B - $r.T)
        $g = [System.Drawing.Graphics]::FromImage($b); $hdc = $g.GetHdc()
        [Janela]::PrintWindow($janela, $hdc, 2) | Out-Null; $g.ReleaseHdc($hdc); $g.Dispose()
        $corte = New-Object System.Drawing.Rectangle ([int]($a.X - $r.L)), ([int]($a.Y - $r.T)), ([int]$a.Width), ([int]$a.Height)
        $corte.Intersect((New-Object System.Drawing.Rectangle 0, 0, $b.Width, $b.Height))
        $c = $b.Clone($corte, $b.PixelFormat); $b.Dispose()
        $m = New-Object IO.MemoryStream; $c.Save($m, [System.Drawing.Imaging.ImageFormat]::Png); $c.Dispose()
        , $m.ToArray()
    }

    $n = 0
    foreach ($pg in $lista) {
        $n++
        if ($Paginas -and $pg.Nome -notin $Paginas) { continue }
        # as abas seguem a ordem de pages.json; o nome só confere (a oculta ganha prefixo, que muda com o idioma)
        $aba = $abas[$n - 1]
        if (-not $aba.Current.Name.EndsWith($pg.Nome)) { Write-Warning "Aba $n não é '$($pg.Nome)': $($aba.Current.Name)"; continue }
        $aba.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Select()
        # tira o foco da aba, senão o balão com o nome dela sai na imagem
        try {
            $j = $AE::FromHandle($janela)
            $inicio = $j.FindFirst($tudo, (New-Object System.Windows.Automation.PropertyCondition($AE::AutomationIdProperty, 'home')))
            if ($inicio) { $inicio.SetFocus() }
        } catch {}
        # confirma pelo contador "Página N de M" que a troca aconteceu
        $fim = (Get-Date).AddSeconds(30); $naPagina = $false
        while (-not $naPagina -and (Get-Date) -lt $fim) {
            $j = $AE::FromHandle($janela)
            $textos = $j.FindAll($tudo, (New-Object System.Windows.Automation.PropertyCondition($AE::ControlTypeProperty, [System.Windows.Automation.ControlType]::Text)))
            $naPagina = [bool](@($textos | Where-Object { $_.Current.Name -match "^\D*\s$n\s\D+\s$($lista.Count)$" }).Count)
            if (-not $naPagina) { Start-Sleep 1 }
        }
        if (-not $naPagina) { Write-Warning "O contador não confirmou a página: $($pg.Nome)"; continue }
        # pronta quando duas capturas seguidas saem iguais
        $anterior = ''; $png = $null; $fim = (Get-Date).AddSeconds(60); $estavel = $false
        while (-not $estavel -and (Get-Date) -lt $fim) {
            Start-Sleep 3
            $png = Get-Imagem
            if ($png) { $atual = [Convert]::ToBase64String($png); $estavel = $atual -eq $anterior; $anterior = $atual }
        }
        if (-not $png) { Write-Warning "Sem área de relatório: $($pg.Nome)"; continue }
        if (-not $estavel) { Write-Warning "A tela ainda mudava ao capturar: $($pg.Nome)" }
        $destino = Join-Path $Saida ('{0:d2}-{1}.png' -f $n, ($pg.Nome -replace '[\\/:*?"<>|]', '_'))
        [IO.File]::WriteAllBytes($destino, $png)
        $capturadas++
        $destino
    }
    # marca lida pelo auditar_visuais.py, fora do projeto: só quando todas as páginas saíram com dados
    if ($atualizado -and $resumo -and $capturadas -eq $lista.Count) {
        & python $marcador $origemDef --gravar $resumo
    }
}
finally {
    if ($Manter) { "Desktop mantido aberto (PID $meu). Cópia: $copia" }
    else {
        if ($meu) { taskkill /PID $meu /T /F | Out-Null; Start-Sleep 3 }
        else { Write-Warning "Desktop da cópia não identificado: nada foi encerrado. Feche à mão a janela aberta de $trabalho" }
        Remove-Item -LiteralPath $trabalho -Recurse -Force -ErrorAction SilentlyContinue
    }
}
