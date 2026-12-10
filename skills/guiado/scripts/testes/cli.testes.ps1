Import-Module (Join-Path $PSScriptRoot '..\ExaminarPlanilha.psm1') -Force
$cli = Join-Path $PSScriptRoot '..\planilha.ps1'
function Invoke-Cli([string[]]$Argumentos) {
    $anterior = [Console]::OutputEncoding
    [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
    try { $texto = (& powershell -NoProfile -File $cli @Argumentos) -join "`n" } finally { [Console]::OutputEncoding = $anterior }
    $codigo = $LASTEXITCODE
    $json = try { $texto | ConvertFrom-Json } catch { $null }
    [pscustomobject]@{ Codigo = $codigo; Texto = $texto; Json = $json }
}
function Save-Json([string]$Nome, [string]$Texto) {
    $caminho = Join-Path $Temp $Nome
    [IO.File]::WriteAllText($caminho, $Texto, (New-Object Text.UTF8Encoding $false))
    $caminho
}

$pasta = Join-Path $Temp 'pasta com espaço [e] ção'
New-Item -ItemType Directory -Path $pasta | Out-Null
$arq = Join-Path $pasta 'folha [março].xlsx'
$dados = (LX 1 ((CT 'A1' 'Nome') + (CT 'B1' 'Salário'))) + (LX 2 ((CT 'A2' 'Ana') + (CN 'B2' '1000.1'))) +
         (LX 3 ((CT 'A3' 'Bia') + (CN 'B3' '2000.2'))) + (LX 4 ((CT 'A4' 'Caio') + (CN 'B4' '3000.3'))) +
         (LX 5 ((CT 'A5' 'Total') + (CN 'B5' '6000.6')))
New-XlsxFalso -Caminho $arq -Abas @(@{ Nome = 'Folha de março'; Dados = $dados })
$antes = (Get-FileHash -LiteralPath $arq).Hash

$a = Invoke-Cli @('-Acao', 'abas', '-Arquivo', $arq)
Assert-Igual $a.Codigo 0 'abas'
Assert-Igual $a.Json.abas[0].nome 'Folha de março' 'nome da aba com acento'
Assert-Igual ($a.Texto -match '"linhas"') $false 'abas não revela quantidade de linhas'

$x = Invoke-Cli @('-Acao', 'examinar', '-Arquivo', $arq)
Assert-Igual $x.Codigo 0 'examinar'
Assert-Igual $x.Json.achados[0].tipo 'linha-total' 'achado'
Assert-Igual ($x.Texto -match '6000|6\.000') $false 'examinar não mostra somas'
Assert-Igual ($x.Texto -match 'totalLinhas|"quantidadeLinhas"') $false 'examinar não conta linhas'

$registro = Save-Json 'registro.json' '{"versao":1,"decisoes":[{"tipo":"linha-total","coluna":"","escolha":"excluir"}]}'
$certo = Save-Json 'certo.json' '[{"tipo":"soma","coluna":"Salário","esperado":"6.000,60"}]'
$errado = Save-Json 'errado.json' '[{"tipo":"soma","coluna":"Salário","esperado":"6.000,61"},{"tipo":"linhas","esperado":"3"}]'
$sem = Save-Json 'sem.json' '[{"tipo":"soma","coluna":"Salário"}]'
$saida = Join-Path $pasta 'saída'

$ok = Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $arq, '-Registro', $registro, '-Pedidos', $certo, '-Saida', $saida)
Assert-Igual $ok.Codigo 0 'bateu'
Assert-Igual $ok.Json.resultados[0].situacao 'bateu' 'situação'
Assert-Igual (Test-Path -LiteralPath (Join-Path $saida 'registro.json')) $true 'registro gravado'
Assert-Contem ([IO.File]::ReadAllText((Join-Path $saida 'conferencia.md'))) 'conferido contra o total que você informou' 'documento gravado'
$doc1 = [IO.File]::ReadAllText((Join-Path $saida 'conferencia.md'))
$segunda = Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $arq, '-Registro', (Join-Path $saida 'registro.json'), '-Pedidos', $certo, '-Saida', $saida)
Assert-Igual $segunda.Texto $ok.Texto 'duas execuções iguais, usando o registro gravado'
Assert-Igual ([IO.File]::ReadAllText((Join-Path $saida 'conferencia.md'))) $doc1 'mesmo documento'
$gravado = [IO.File]::ReadAllText((Join-Path $saida 'registro.json'), [Text.Encoding]::UTF8) | ConvertFrom-Json
Assert-Igual ($gravado.colunas -join '|') 'Nome|Salário' 'registro guarda as colunas'
Assert-Igual $gravado.aba 'Folha de março' 'registro guarda a aba'

$ruim = Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $arq, '-Registro', $registro, '-Pedidos', $errado, '-Saida', $saida)
Assert-Igual $ruim.Codigo 3 'não bateu sai 3: 1 é o PowerShell que não rodou'
Assert-Igual $ruim.Json.resultados[1].situacao 'bateu' 'segundo pedido avaliado'
$n = Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $arq, '-Registro', $registro, '-Pedidos', $sem, '-Saida', $saida)
Assert-Igual $n.Codigo 0 'sem total não é erro'
Assert-Igual (($n.Texto + [IO.File]::ReadAllText((Join-Path $saida 'conferencia.md'))) -match '6000|6\.000') $false 'sem total não mostra soma'
$pend = Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $arq, '-Pedidos', $certo, '-Saida', $saida)
Assert-Igual $pend.Json.resultados[0].situacao 'nao-conferido' 'sem decisão'
Assert-Igual (@($pend.Json.pendentes).Count) 1 'lista o que falta'

Assert-Igual (Get-FileHash -LiteralPath $arq).Hash $antes 'original idêntico'

$inex = Invoke-Cli @('-Acao', 'examinar', '-Arquivo', (Join-Path $pasta 'nao.xlsx'))
Assert-Igual $inex.Codigo 2 'arquivo inexistente'
Assert-Igual $inex.Json.ok $false 'resposta de erro'
Assert-Igual ($inex.Json.erro -match 'NAOLE') $false 'frase para a pessoa, sem prefixo'
Assert-Igual (Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $arq, '-Pedidos', $certo, '-Saida', $arq)).Codigo 2 'saída não pode ser o original'
Assert-Igual (Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $arq, '-Saida', $saida)).Codigo 2 'conferir exige pedidos'
Assert-Igual (Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $arq, '-Pedidos', (Save-Json 'ruim.json' '{nao é json'), '-Saida', $saida)).Codigo 2 'pedido ilegível'
Assert-Igual (Get-FileHash -LiteralPath $arq).Hash $antes 'original continua idêntico'

# caminho inteiro com CSV brasileiro
$csv = Join-Path $pasta 'vendas.csv'
[IO.File]::WriteAllText($csv, "Item;Valor`r`nação;1.000,10`r`nb;2.000,20`r`n", [Text.Encoding]::GetEncoding(1252))
$cx = Invoke-Cli @('-Acao', 'examinar', '-Arquivo', $csv)
Assert-Igual (@($cx.Json.achados).Count) 1 'só o formato do CSV'
$pc = Save-Json 'pc.json' '[{"tipo":"soma","coluna":"Valor","esperado":"3.000,30"}]'
$cc = Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $csv, '-Pedidos', $pc, '-Saida', $saida)
Assert-Igual $cc.Json.resultados[0].situacao 'bateu' 'CSV com ; e vírgula decimal'
$g2 = [IO.File]::ReadAllText((Join-Path $saida 'registro.json'), [Text.Encoding]::UTF8) | ConvertFrom-Json
Assert-Igual "$($g2.csv.separador) $($g2.csv.codificacao)" '; windows-1252' 'registro guarda o formato do CSV'

# mensagens para a pessoa: uma seção por tipo, com cada escolha
$mensagens = Join-Path $PSScriptRoot '..\..\references\mensagens.md'
$texto = if (Test-Path -LiteralPath $mensagens) { [IO.File]::ReadAllText($mensagens, [Text.Encoding]::UTF8) } else { '' }
$tipos = Get-TiposDeAchado
foreach ($tipo in $tipos.Keys) {
    $secao = [regex]::Match($texto, "(?ms)^## ``$([regex]::Escape($tipo))``.*?(?=^## |\z)").Value
    $faltam = @($tipos[$tipo] | Where-Object { -not $secao.Contains("``$_``") })
    Assert-Igual "$([bool]$secao) $($faltam -join ',')" 'True ' "mensagem de $tipo"
}

# computador que restringe o PowerShell: frase clara, não um erro técnico
$comando = "`$ExecutionContext.SessionState.LanguageMode = 'ConstrainedLanguage'; & '$cli' -Acao abas -Arquivo '$csv'; exit `$LASTEXITCODE"
$restrito = (& powershell -NoProfile -Command $comando) -join "`n"
Assert-Igual $LASTEXITCODE 2 'modo restrito: código'
$r = try { $restrito | ConvertFrom-Json } catch { $null }
Assert-Igual ($null -ne $r -and $r.ok -eq $false -and $r.erro -match 'suporte') $true 'modo restrito: frase para a pessoa'
