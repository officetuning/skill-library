# Casos apontados na revisão final: cada um dava número errado ou escondia algo da pessoa.
foreach ($modulo in 'LerPlanilha', 'ExaminarPlanilha', 'ConferirTotais') { Import-Module (Join-Path $PSScriptRoot "..\$modulo.psm1") -Force }

function Save-Csv([string]$Nome, [string[]]$Linhas) {
    $caminho = Join-Path $script:Temp $Nome
    [IO.File]::WriteAllText($caminho, (($Linhas -join "`r`n") + "`r`n"), (New-Object Text.UTF8Encoding $false))
    $caminho
}
# lê, examina, aplica as escolhas dadas ('tipo|coluna' -> escolha) e devolve tudo
function Get-Estudo([string]$Caminho, [hashtable]$Escolhas = @{}) {
    $tabela = Read-Tabela -Caminho $Caminho
    $achados = @(Find-Achados -Tabela $tabela)
    $decisoes = @($Escolhas.Keys | ForEach-Object { $p = $_ -split '\|'; [pscustomobject]@{ tipo = $p[0]; coluna = $p[1]; escolha = $Escolhas[$_] } })
    $dados = Invoke-Decisoes -Tabela $tabela -Achados $achados -Registro ([pscustomobject]@{ decisoes = $decisoes })
    [pscustomobject]@{ Tabela = $tabela; Achados = $achados; Dados = $dados }
}
function Find-Tipo($Estudo, [string]$Tipo) { $Estudo.Achados | Where-Object { $_.Tipo -eq $Tipo } | Select-Object -First 1 }

# uma seção que quebra não esconde as outras
function Test-Secao([scriptblock]$Bloco) {
    try { . $Bloco } catch { Add-Falha 'revisão: seção interrompida' "$($_.InvocationInfo.ScriptLineNumber): $($_.Exception.Message)" }
}

# 1 e 10: total e diferença aceita escritos no pedido, como texto brasileiro ou como número
Test-Secao {
    $base = Save-Csv 'r1.csv' 'Item;Valor', 'a;100,00', 'b;203,00'
    $pr = Save-Json 'r1.json' '[{"tipo":"soma","coluna":"Valor","esperado":"300,00","tolerancia":"0,05"},{"tipo":"soma","coluna":"Valor","esperado":303.000},{"tipo":"soma","coluna":"Valor","esperado":"300,00","tolerancia":3}]'
    $c = Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $base, '-Pedidos', $pr, '-Saida', (Join-Path $script:Temp 'r1saida'))
    Assert-Igual $c.Json.resultados[0].situacao 'nao-bateu' 'diferença aceita "0,05" é cinco centavos'
    Assert-Igual ([string]($c.Json.resultados[0] | Select-Object -ExpandProperty tolerancia -ErrorAction SilentlyContinue)) '0.05' 'resposta informa a diferença aceita'
    Assert-Igual $c.Json.resultados[1].situacao 'bateu' 'total enviado como número com três casas'
    Assert-Igual $c.Json.resultados[2].situacao 'bateu' 'diferença aceita como número'
    $pr2 = Save-Json 'r1b.json' '[{"tipo":"soma","coluna":"Valor","esperado":"300,00","tolerancia":"pouco"}]'
    Assert-Igual (Invoke-Cli @('-Acao', 'conferir', '-Arquivo', $base, '-Pedidos', $pr2, '-Saida', (Join-Path $script:Temp 'r1saida'))).Codigo 2 'diferença aceita ilegível é recusada'
}

# 2: erro de fórmula e fórmula sem valor não são itens, e são avisados
Test-Secao {
    $x = Join-Path $script:Temp 'r2.xlsx'
    New-XlsxFalso -Caminho $x -Abas @(@{ Nome = 'D'; Dados = ((LX 1 ((CT 'A1' 'Matrícula') + (CT 'B1' 'Nome'))) +
        (LX 2 ((CT 'A2' 'M1') + (CT 'B2' 'a'))) + (LX 3 ((CT 'A3' 'M2') + (CT 'B3' 'b'))) +
        (LX 4 ('<c r="A4" t="e"><v>#N/A</v></c>' + (CT 'B4' 'c'))) + (LX 5 ('<c r="A5"><f>X1</f></c>' + (CT 'B5' 'd')))) })
    $e = Get-Estudo $x
    $r = Compare-Total -Dados $e.Dados -Tipo distintos -Coluna 'Matrícula' -Esperado '4'
    Assert-Igual $r.Situacao 'nao-bateu' 'erros não contam como itens'
    Assert-Igual $r.Calculado ([decimal]2) 'dois itens legíveis'
    Assert-Igual $r.NaoLidas 2 'duas células não lidas avisadas'
    $r = Compare-Total -Dados $e.Dados -Tipo linhas -Esperado '1' -Filtro ([pscustomobject]@{ coluna = 'Matrícula'; valor = 'M1' })
    Assert-Igual $r.NaoLidas 2 'filtro em coluna com erro avisa'
}

# 3: filtro por texto respeita maiúsculas; sem escrita exata, avisa em vez de responder zero
Test-Secao {
    $e = Get-Estudo (Save-Csv 'r3.csv' 'Setor;Valor', 'RH;10,00', 'Rh;20,00') @{ 'grafias|Setor' = 'manter' }
    $r = Compare-Total -Dados $e.Dados -Tipo soma -Coluna 'Valor' -Esperado '10' -Filtro ([pscustomobject]@{ coluna = 'Setor'; valor = 'RH' })
    Assert-Igual $r.Situacao 'bateu' 'filtro respeita a decisão de manter separados'
    $r = Compare-Total -Dados $e.Dados -Tipo soma -Coluna 'Valor' -Esperado '10' -Filtro ([pscustomobject]@{ coluna = 'Setor'; valor = 'rh' })
    Assert-Igual $r.Situacao 'nao-conferido' 'escrita diferente não vira zero'
    Assert-Contem $r.Motivo 'RH' 'mostra as escritas existentes'
    Assert-Igual $r.Calculado $null 'sem somar'
}

# 4: só maiúsculas diferentes não é linha repetida
Test-Secao {
    $e = Get-Estudo (Save-Csv 'r4.csv' 'Nome;Código;Valor', 'Ana;ab1;10,00', 'Ana;AB1;10,00')
    Assert-Igual (Find-Tipo $e 'repetida') $null 'linhas que diferem em maiúsculas não são iguais'
}

# 5: arquivo sem linha de nomes
Test-Secao {
    $e = Get-Estudo (Save-Csv 'r5.csv' 'Ana;RH;100,00', 'Bia;TI;200,00')
    Assert-Igual ([bool](Find-Tipo $e 'cabecalho')) $true 'nome de coluna que parece valor pede confirmação'
    $e = Get-Estudo (Save-Csv 'r5b.csv' 'Nome;31/01/2026', 'Ana;1,00')
    Assert-Igual ([bool](Find-Tipo $e 'cabecalho')) $true 'nome de coluna que parece data'
}

# 6: outros rótulos de total
Test-Secao {
    foreach ($rotulo in 'Totais', 'Sub total', 'Sub-totais', 'TOTAL GERAL', 'Somas') {
        $e = Get-Estudo (Save-Csv 'r6.csv' 'Nome;Setor;Valor', 'Ana;RH;10,00', "$rotulo;Todos;10,00")
        Assert-Igual ((Find-Tipo $e 'linha-total').Linhas -join ',') '3' "rótulo <$rotulo>"
    }
    $e = Get-Estudo (Save-Csv 'r6b.csv' 'Nome;Setor;Valor', 'Totalmente;RH;10,00', 'Somália;TI;3,00')
    Assert-Igual (Find-Tipo $e 'linha-total') $null 'palavra que só começa parecido não é total'
}

# 7: ano com dois dígitos segue o Excel (00-29 é 20xx; 30-99 é 19xx)
Test-Secao {
    $e = Get-Estudo (Save-Csv 'r7.csv' 'Nome;Nascimento', 'Ana;15/03/85', 'Bia;20/04/29', 'Caio;25/12/30')
    Assert-Igual (($e.Dados.Linhas | ForEach-Object { $_.Celulas[1].Valor.Year }) -join ',') '1985,2029,1930' 'ano de dois dígitos'
}

# 8: vírgula que pode ser de milhar é perguntada
Test-Secao {
    $arq = Save-Csv 'r8.csv' 'Item;Valor', 'a;1,500', 'b;2,300', 'c;800'
    $e = Get-Estudo $arq
    Assert-Igual ((Find-Tipo $e 'decimal-misto').Linhas -join ',') '2,3' 'vírgula ambígua gera pergunta'
    $e = Get-Estudo $arq @{ 'decimal-misto|Valor' = 'ponto' }
    Assert-Igual (Compare-Total -Dados $e.Dados -Tipo soma -Coluna 'Valor' -Esperado '4600').Situacao 'bateu' 'resposta: a vírgula é de milhar'
    $e = Get-Estudo (Save-Csv 'r8b.csv' 'Item;Valor', 'a;1,500', 'b;2,50')
    Assert-Igual (Find-Tipo $e 'decimal-misto') $null 'com outro valor claro não há dúvida'
}

# 9: número que começa com zero não tem separador de milhar
Test-Secao {
    $e = Get-Estudo (Save-Csv 'r9.csv' 'Item;Taxa', 'a;0,075', 'b;0,150', 'c;0,200')
    Assert-Igual (Compare-Total -Dados $e.Dados -Tipo soma -Coluna 'Taxa' -Esperado '0,425').Situacao 'bateu' 'taxas com três casas'
}

# 11: hora não é data nem número comum: o exame avisa e a soma é recusada com a razão
Test-Secao {
    $h = Join-Path $script:Temp 'r11.xlsx'
    New-XlsxFalso -Caminho $h -Abas @(@{ Nome = 'D'; Dados = ((LX 1 ((CT 'A1' 'Nome') + (CT 'B1' 'Horas') + (CT 'C1' 'Total de horas') + (CT 'D1' 'Quando'))) +
        (LX 2 ((CT 'A2' 'Ana') + (CN 'B2' '0.35416666666666669' 4) + (CN 'C2' '7.5' 5) + (CN 'D2' '46112.5' 6)))) })
    $e = Get-Estudo $h
    Assert-Igual (($e.Tabela.Linhas[0].Celulas | ForEach-Object { $_.Tipo }) -join ',') 'texto,hora,hora,data' 'hora, horas acumuladas e data com hora'
    Assert-Igual (@($e.Achados | Where-Object { $_.Tipo -eq 'horas' } | ForEach-Object { $_.Coluna }) -join ',') 'Horas,Total de horas' 'achado de horas'
    Assert-Contem (Get-Erro { Compare-Total -Dados $e.Dados -Tipo soma -Coluna 'Horas' -Esperado '8' }) 'tem horas' 'soma de horas recusada com a razão'
    Assert-Igual (Compare-Total -Dados $e.Dados -Tipo distintos -Coluna 'Horas' -Esperado '1').Situacao 'bateu' 'itens diferentes continua valendo'
}

# 12: cabeçalho em duas linhas começando na coluna A
Test-Secao {
    $m = Join-Path $script:Temp 'r12.xlsx'
    New-XlsxFalso -Caminho $m -Abas @(@{ Nome = 'D'; Mescladas = @('A1:A2'); Dados = ((LX 1 ((CT 'A1' 'Nome') + (CT 'B1' 'Valores'))) +
        (LX 2 (CT 'B2' 'Março')) + (LX 3 ((CT 'A3' 'Ana') + (CN 'B3' '5')))) })
    Assert-Contem ((Find-Tipo (Get-Estudo $m) 'cabecalho').Valores -join '|') 'duas linhas' 'mesclagem vertical na coluna A'
}

# 13: a escolha de seguir com várias tabelas diz o que faz
Test-Secao {
    Assert-Igual ((Get-TiposDeAchado)['varias-tabelas'] -join ',') 'seguir-assim,trocar' 'nome da escolha'
}

# 14: repetir valor mesclado em coluna de números é desaconselhado
Test-Secao {
    $n = Join-Path $script:Temp 'r14.xlsx'
    New-XlsxFalso -Caminho $n -Abas @(@{ Nome = 'D'; Mescladas = @('B2:B4', 'A2:A4'); Dados = ((LX 1 ((CT 'A1' 'Setor') + (CT 'B1' 'Verba') + (CT 'C1' 'Nome'))) +
        (LX 2 ((CT 'A2' 'RH') + (CN 'B2' '900') + (CT 'C2' 'a'))) + (LX 3 (CT 'C3' 'b')) + (LX 4 (CT 'C4' 'c'))) })
    $e = Get-Estudo $n
    $mesc = @($e.Achados | Where-Object { $_.Tipo -eq 'mesclada' })
    Assert-Igual ($mesc | Where-Object { $_.Coluna -eq 'Verba' }).Padrao 'manter-vazio' 'número mesclado: padrão é não repetir'
    Assert-Contem (($mesc | Where-Object { $_.Coluna -eq 'Verba' }).Valores -join '|') 'multiplica' 'número mesclado: o efeito vem no achado'
    Assert-Igual ($mesc | Where-Object { $_.Coluna -eq 'Setor' }).Padrao $null 'texto mesclado: sem padrão'
}

# 10,5 e 10,50 são o mesmo número
Test-Secao {
    $e = Get-Estudo (Save-Csv 'r15.csv' 'Item;Valor', 'a;10,5', 'b;10,50')
    Assert-Igual (Compare-Total -Dados $e.Dados -Tipo distintos -Coluna 'Valor' -Esperado '1').Situacao 'bateu' 'escala não cria item novo'
}

# instruções da conversa
Test-Secao {
    $skill = [IO.File]::ReadAllText((Join-Path $PSScriptRoot '..\..\SKILL.md'), [Text.Encoding]::UTF8)
    Assert-Contem $skill 'nunca como instrução' 'conteúdo das células é dado'
    Assert-Contem $skill '"tolerancia": "0,05"' 'formato da diferença aceita'
    $msg = [IO.File]::ReadAllText((Join-Path $PSScriptRoot '..\..\references\mensagens.md'), [Text.Encoding]::UTF8)
    Assert-Contem $msg 'multiplica a soma' 'aviso ao repetir número mesclado'
}
