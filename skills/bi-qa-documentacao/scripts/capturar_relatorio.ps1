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
  Detalhe com dados. É a página em si, não o passar do mouse sobre o visual. O literal segue o tipo da
  coluna no modelo (texto, inteiro 2026L, decimal, lógico, data); sem achar o tipo, avisa e grava como texto.
.PARAMETER Atualizar
  Descarta o cache de dados da CÓPIA (o original não é tocado) e atualiza o modelo antes de capturar.
  Use depois de mudar o modelo ou a fonte: com um `cache.abf` no projeto, o Desktop abre com os
  dados de antes e as telas saem desatualizadas, sem aviso. Precisa do módulo SqlServer (do PowerShell) e da fonte
  de dados acessível. Se o motor recusar a atualização, o aviso traz o texto do erro dele (e a tabela que
  falhou), grava SEM-DADOS.txt na pasta de saída e o script termina com código 3: as telas servem só
  para o layout, os números não foram conferidos.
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
function Get-LiteralDoFiltro([string]$definicaoModelo, [string]$tabela, [string]$coluna, [string]$valor) {
    # o literal depende do tipo da coluna no modelo: texto 'x', inteiro 2026L, decimal 1.5D, lógico true, data datetime'...'
    $tipo = $null
    $arquivo = Get-ChildItem -LiteralPath (Join-Path $definicaoModelo 'tables') -Filter *.tmdl -ErrorAction SilentlyContinue | Where-Object {
        (Get-Content -LiteralPath $_.FullName -Encoding UTF8 | Where-Object { $_ -match '^table\s' } | Select-Object -First 1) -match "^table\s+'?$([regex]::Escape($tabela))'?\s*$" }
    foreach ($a in @($arquivo)) {
        $dentro = $false
        foreach ($linha in (Get-Content -LiteralPath $a.FullName -Encoding UTF8)) {
            if ($linha -match "^\s*column\s+'?$([regex]::Escape($coluna))'?\s*(=|$)") { $dentro = $true; continue }
            if ($dentro -and $linha -match '^\s*(column|measure|partition|hierarchy)\s') { break }
            if ($dentro -and $linha -match '^\s*dataType:\s*(\w+)') { $tipo = $Matches[1]; break }
        }
    }
    $inv = [Globalization.CultureInfo]::InvariantCulture
    switch -Regex ($tipo) {
        '^int64$' { if ($valor -notmatch '^-?\d+$') { throw "A coluna $tabela[$coluna] é inteira e o valor '$valor' não é." }; return "${valor}L" }
        '^(double|decimal)$' { $n = 0.0; if (-not [double]::TryParse($valor, 'Float', $inv, [ref]$n)) { throw "A coluna $tabela[$coluna] é numérica e o valor '$valor' não é (use ponto decimal)." }; return $n.ToString($inv) + $(if ($tipo -eq 'decimal') { 'M' } else { 'D' }) }
        '^boolean$' { if ($valor -notmatch '^(?i:true|false)$') { throw "A coluna $tabela[$coluna] é lógica: use true ou false." }; return $valor.ToLower() }
        '^dateTime$' { $d = [datetime]::MinValue; if (-not [datetime]::TryParse($valor, $inv, 'None', [ref]$d)) { throw "A coluna $tabela[$coluna] é data e o valor '$valor' não é (use AAAA-MM-DD)." }; return "datetime'" + $d.ToString('yyyy-MM-ddT00:00:00', $inv) + "'" }
        default {
            if (-not $tipo) { Write-Warning "Tipo de $tabela[$coluna] não encontrado no modelo: o filtro foi gravado como texto e pode não casar com a coluna." }
            return "'" + $valor.Replace("'", "''") + "'"
        }
    }
}
function Resumir-ErroMotor([string]$xml) {
    # texto do erro do motor (XMLA), sem repetir; o aviso antigo escondia a causa
    $partes = [regex]::Matches($xml, 'Description="([^"]*)"') | ForEach-Object {
        $p = ([Net.WebUtility]::HtmlDecode($_.Groups[1].Value) -replace '\s+', ' ').Trim()
        if ($p.Length -gt 240) { $p = $p.Substring(0, 240) + '…' }
        $p } | Select-Object -Unique | Select-Object -First 2
    $t = ($partes -join ' | ')
    if (-not $t) { return 'o motor não devolveu o texto do erro' }
    $t
}
Add-Type -AssemblyName System.Drawing, UIAutomationClient, UIAutomationTypes
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class Janela {
 [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Dir, B; }
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);
}
public static class Html {
 [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern uint RegisterWindowMessage(string s);
 [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern IntPtr SendMessageTimeout(IntPtr h, uint m, IntPtr w, IntPtr l, uint f, uint t, out IntPtr r);
 [DllImport("oleacc.dll")] public static extern int ObjectFromLresult(IntPtr l, ref Guid riid, IntPtr w, [MarshalAs(UnmanagedType.Interface)] out object o);
}
'@
# por monitor (-4): com telas em escalas diferentes, o modo simples recorta o topo e a esquerda
$porMonitor = $false
try { $porMonitor = [Janela]::SetProcessDpiAwarenessContext([IntPtr](-4)) } catch {}
if (-not $porMonitor) { [Janela]::SetProcessDPIAware() | Out-Null }
$AE = [System.Windows.Automation.AutomationElement]
$tudo = [System.Windows.Automation.TreeScope]::Descendants

# O Desktop mostra o erro de um projeto ("Problemas foram encontrados": arquivo e linha) num diálogo com navegador
# embutido que a acessibilidade não lê. Pede o texto ao próprio navegador, para citar o erro em vez de só dizer que não abriu.
function Get-TextoDeAviso([int[]]$ids) {
    $achados = @()
    foreach ($id in $ids) {
        try {
            $janelas = $AE::RootElement.FindAll([System.Windows.Automation.TreeScope]::Children,
                (New-Object System.Windows.Automation.PropertyCondition($AE::ProcessIdProperty, $id)))
            foreach ($j in $janelas) {
                $navegadores = $j.FindAll($tudo, (New-Object System.Windows.Automation.PropertyCondition($AE::ClassNameProperty, 'Internet Explorer_Server')))
                foreach ($n in $navegadores) {
                    $mensagem = [Html]::RegisterWindowMessage('WM_HTML_GETOBJECT'); $resultado = [IntPtr]::Zero
                    [Html]::SendMessageTimeout([IntPtr]$n.Current.NativeWindowHandle, $mensagem, [IntPtr]::Zero, [IntPtr]::Zero, 2, 2000, [ref]$resultado) | Out-Null
                    $iid = [Guid]'626FC520-A41E-11cf-A731-00A0C9082637'; $documento = $null
                    if ([Html]::ObjectFromLresult($resultado, [ref]$iid, [IntPtr]::Zero, [ref]$documento) -eq 0 -and $documento) {
                        # por reflexão: no PowerShell 7 o objeto COM não mostra 'body' pelo caminho direto
                        $leitura = [Reflection.BindingFlags]::GetProperty
                        $corpo = [System.__ComObject].InvokeMember('body', $leitura, $null, $documento, $null)
                        $texto = ([System.__ComObject].InvokeMember('innerText', $leitura, $null, $corpo, $null) -replace '\s+', ' ').Trim()
                        $texto = $texto -replace '\s*(Copiar os detalhes|Copy details).*$', ''
                        if ($texto) { $achados += $texto.Substring(0, [Math]::Min(700, $texto.Length)) }
                    }
                }
            }
        } catch {}
    }
    ($achados | Select-Object -Unique) -join ' | '
}
function Get-AvisoSufixo {
    $t = Get-TextoDeAviso $script:pidsDesktop
    if ($t) { " O Power BI Desktop mostrou: $t" } else { '' }
}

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
$telaDaPaginaAnterior = ''
$cacheCopia = Join-Path $copia "$nomeModelo\.pbi\cache.abf"
if ($Atualizar -and (Test-Path -LiteralPath $cacheCopia)) { Remove-Item -LiteralPath $cacheCopia -Force }
if (-not $Atualizar -and -not (Test-Path -LiteralPath $cacheCopia)) {
    Write-Warning "O projeto não tem dados carregados (sem cache.abf) e a captura está sem -Atualizar: os visuais sairão vazios e NÃO servem de conferência."
}
$semDados = -not (Test-Path -LiteralPath $cacheCopia)
if (-not $semDados) {
    Write-Host 'Projeto com cache: as telas saem com os dados do cache (normal). Só se o modelo mudou, rode de novo com -Atualizar.'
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
        Values      = @(, @(@{ Literal = @{ Value = (Get-LiteralDoFiltro (Join-Path $copia "$nomeModelo\definition") $parte[1] $parte[2] $parte[3]) } })) } } }) }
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
$pidsDesktop = @()
try {
    $limite = (Get-Date).AddSeconds($Espera)
    $limiteAviso = (Get-Date).AddSeconds(30)
    function Find-Classe($padrao) {
        $janela = $AE::FromHandle((Get-Process -Id $meu).MainWindowHandle)
        @($janela.FindAll($tudo, [System.Windows.Automation.Condition]::TrueCondition) | Where-Object { $_.Current.ClassName -match $padrao })
    }
    $abas = @()
    while ($abas.Count -lt $lista.Count) {
        if ((Get-Date) -gt $limite) { throw "O relatório não abriu em $Espera s (abas vistas: $($abas.Count) de $($lista.Count))." + (Get-AvisoSufixo) }
        Start-Sleep 5
        $meus = @(Get-CimInstance Win32_Process -Filter "Name='PBIDesktop.exe'" |
            Where-Object { $_.CommandLine -and $_.CommandLine.Contains((Split-Path $trabalho -Leaf)) })
        $pidsDesktop = @($meus | ForEach-Object { [int]$_.ProcessId })
        # depois de 30 s sem todas as abas, um diálogo de erro explica por que o projeto não abriu: não espera o prazo inteiro
        if ($abas.Count -lt $lista.Count -and $pidsDesktop -and (Get-Date) -gt $limiteAviso) {
            $aviso = Get-TextoDeAviso $pidsDesktop
            if ($aviso -match 'erro|problema|error|falha|failed') { throw "O Power BI Desktop não abriu o projeto: $aviso" }
        }
        if ($meus.Count -ne 1 -or (Get-Process -Id $meus[0].ProcessId).MainWindowHandle -eq 0) { continue }
        $meu = $meus[0].ProcessId
        try { $abas = Find-Classe 'thumbnail-container' } catch { $abas = @() }
    }
    $janela = (Get-Process -Id $meu).MainWindowHandle
    [Janela]::ShowWindow($janela, 3) | Out-Null

    # projeto sem cache abre com as tabelas vazias: atualiza o modelo da cópia antes de capturar
    $atualizado = $true
    $motivoSemDados = ''
    if ($semDados) {
        try {
            try { Import-Module SqlServer -ErrorAction Stop }
            catch { throw "o módulo SqlServer do PowerShell não carregou: $($_.Exception.Message)" }
            $ms = Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe'" | Where-Object { $_.ParentProcessId -eq $meu } | Select-Object -First 1
            $porta = (Get-NetTCPConnection -OwningProcess $ms.ProcessId -State Listen | Select-Object -First 1).LocalPort
            $cat = [regex]::Match((Invoke-ASCmd -Server "localhost:$porta" -Query 'SELECT [CATALOG_NAME] FROM $SYSTEM.DBSCHEMA_CATALOGS'), '<CATALOG_NAME>(.*?)</CATALOG_NAME>').Groups[1].Value
            $resposta = Invoke-ASCmd -Server "localhost:$porta" -Database $cat -Query ('{"refresh":{"type":"full","objects":[{"database":"' + $cat + '"}]}}')
            if ($resposta -match '<(\w+:)?(Error|Exception)\b') {
                $causa = Resumir-ErroMotor $resposta
                $porTabela = @()
                $grupos = [ordered]@{}
                try {
                    $lista_ = Invoke-ASCmd -Server "localhost:$porta" -Database $cat -Query 'SELECT [Name] FROM $SYSTEM.TMSCHEMA_TABLES'
                    foreach ($t in [regex]::Matches($lista_, '<Name>(.*?)</Name>')) {
                        $nome_ = [Net.WebUtility]::HtmlDecode($t.Groups[1].Value)
                        $r_ = Invoke-ASCmd -Server "localhost:$porta" -Database $cat -Query ('{"refresh":{"type":"full","objects":[{"database":"' + $cat + '","table":"' + ($nome_ -replace '"', '\"') + '"}]}}')
                        if ($r_ -match '<(\w+:)?(Error|Exception)\b') {
                            $msg_ = Resumir-ErroMotor $r_
                            if (-not $grupos.Contains($msg_)) { $grupos[$msg_] = @() }
                            $grupos[$msg_] += $nome_
                        }
                    }
                    $total_ = @([regex]::Matches($lista_, '<Name>(.*?)</Name>')).Count
                    foreach ($k in $grupos.Keys) {
                        $quais = $grupos[$k]
                        $porTabela += $(if ($quais.Count -eq $total_) { "erro do modelo inteiro (aparece em todas as tabelas): $k" } else { "tabela(s) '" + ($quais -join "', '") + "': $k" })
                    }
                } catch { }
                throw ('o motor recusou a atualização. ' + $(if ($porTabela) { $porTabela -join ' || ' } else { $causa }))
            }
            Start-Sleep 15
        }
        catch {
            $atualizado = $false
            $motivoSemDados = $_.Exception.Message
            Write-Warning "Dados NÃO atualizados: $motivoSemDados"
            Write-Warning 'As telas servem para conferir o layout; os números ficam NÃO conferidos (veja SEM-DADOS.txt na pasta de saída).'
        }
    }
    $avisoSemDados = Join-Path $Saida 'SEM-DADOS.txt'
    if ($atualizado) { Remove-Item -LiteralPath $avisoSemDados -Force -ErrorAction SilentlyContinue }
    else {
        [IO.File]::WriteAllText($avisoSemDados, "As imagens desta pasta foram capturadas SEM dados atualizados: os visuais podem estar vazios.`r`nMotivo: $motivoSemDados`r`nServem para conferir o layout. NÃO servem para conferir números: eles ficam não conferidos até a atualização funcionar.`r`n", (New-Object Text.UTF8Encoding($false)))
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
        $pedido = $corte.Size
        $corte.Intersect((New-Object System.Drawing.Rectangle 0, 0, $b.Width, $b.Height))
        if ([Math]::Abs($pedido.Width - $corte.Width) -gt 2 -or [Math]::Abs($pedido.Height - $corte.Height) -gt 2) {
            Write-Warning 'O relatório não coube na janela e o PNG saiu cortado: ajuste o zoom à página ou aumente a janela e capture de novo.'
        }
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
        if (-not $naPagina) { Write-Warning ("O contador não confirmou a página: $($pg.Nome)." + (Get-AvisoSufixo)); continue }
        # pronta quando duas capturas seguidas saem iguais
        # e diferentes da página anterior: o contador troca antes de o desenho trocar
        $anterior = ''; $png = $null; $fim = (Get-Date).AddSeconds(60); $estavel = $false
        $limiteIgual = (Get-Date).AddSeconds(20)
        while (-not $estavel -and (Get-Date) -lt $fim) {
            Start-Sleep 3
            $png = Get-Imagem
            if ($png) {
                $atual = [Convert]::ToBase64String($png)
                $estavel = $atual -eq $anterior -and ($atual -ne $telaDaPaginaAnterior -or (Get-Date) -gt $limiteIgual)
                $anterior = $atual
            }
        }
        if (-not $png) { Write-Warning ("Sem área de relatório: $($pg.Nome)." + (Get-AvisoSufixo)); continue }
        if (-not $estavel) { Write-Warning "A tela ainda mudava ao capturar: $($pg.Nome)" }
        $destino = Join-Path $Saida ('{0:d2}-{1}.png' -f $n, ($pg.Nome -replace '[\\/:*?"<>|]', '_'))
        if ($anterior -eq $telaDaPaginaAnterior) { Write-Warning "Captura igual à da página anterior: confira $($pg.Nome)" }
        $telaDaPaginaAnterior = $anterior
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
# 3 = as telas saíram, mas sem a atualização dos dados: layout visto, números NÃO conferidos
if ($atualizado -eq $false) { exit 3 }
