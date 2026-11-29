Import-Module (Join-Path $PSScriptRoot '..\LerPlanilha.psm1') -Force
$p = Join-Path $script:Temp 'folha [teste] ção.xlsx'

# linha 2 sem a célula B; linha 3 sem nenhum atributo r; textos da tabela compartilhada
$folha = (LX 1 ((CT 'A1' 'Nome') + (CT 'B1' 'Setor') + (CT 'C1' 'Salário'))) +
         (LX 2 ((CT 'A2' 'Bia') + (CN 'C2' '1000.1000000000001'))) +
         '<row><c t="s"><v>0</v></c><c t="s"><v>1</v></c><c><v>84310.000000000004</v></c></row>'
$datas = (LX 1 ((CT 'A1' 'Dia') + (CT 'B1' 'Outro') + (CT 'C1' 'Valor'))) +
         (LX 2 ((CN 'A2' '46112' 1) + (CN 'B2' '46112' 2) + (CN 'C2' '46112' 3)))
$formulas = (LX 1 (CT 'A1' 'Conta')) +
            (LX 2 '<c r="A2"><f>1+1</f></c>') +
            (LX 3 '<c r="A3" t="e"><v>#REF!</v></c>') +
            (LX 4 '<c r="A4" t="str"><f>A1</f><v>Conta</v></c>') +
            (LX 5 '<c r="A5" t="b"><v>1</v></c>')
$ocultas = '<row r="1"><c r="A1" t="inlineStr"><is><t>X</t></is></c><c r="B1" t="inlineStr"><is><t>Y</t></is></c></row>' +
           '<row r="2" hidden="1"><c r="A2"><v>1</v></c><c r="B2"><v>2</v></c></row>' + (LX 4 (CN 'A4' '3'))
$titulo = (LX 1 (CT 'A1' 'Relatório de março')) + (LX 3 ((CT 'A3' 'Nome') + (CT 'B3' 'Valor'))) + (LX 4 ((CT 'A4' 'Ana') + (CN 'B4' '5')))
New-XlsxFalso -Caminho $p -Textos @('<si><r><t>Ana </t></r><r><rPr><b/></rPr><t>Paula</t></r><rPh sb="0" eb="1"><t>zzz</t></rPh></si>', '<si><t xml:space="preserve">RH</t></si>') -Abas @(
    @{ Nome = 'Folha'; Dados = $folha },
    @{ Nome = 'Escondida'; Dados = $datas; Oculta = $true },
    @{ Nome = 'Formulas'; Dados = $formulas },
    @{ Nome = 'Ocultas'; Dados = $ocultas; Colunas = '<col min="2" max="2" hidden="1"/>'; Mescladas = @('A2:A3') },
    @{ Nome = 'Titulo'; Dados = $titulo })

$t = Read-Tabela -Caminho $p -Aba 'Folha'
Assert-Igual $t.LinhaCabecalho 1 'cabeçalho na linha 1'
Assert-Igual ($t.Colunas -join '|') 'Nome|Setor|Salário' 'colunas'
Assert-Igual $t.Linhas.Count 2 'duas linhas'
Assert-Igual $t.Linhas[0].Celulas[1].Tipo 'vazio' 'célula omitida não desloca'
Assert-Igual $t.Linhas[0].Celulas[2].Valor ([decimal]1000.10) 'valor na coluna certa'
Assert-Igual $t.Linhas[1].Numero 3 'linha sem r conta a partir da anterior'
Assert-Igual $t.Linhas[1].Celulas[2].Valor ([decimal]84310) '84310.000000000004 com 15 dígitos'
Assert-Igual $t.Linhas[1].Celulas[2].Valor.GetType().Name 'Decimal' 'número em decimal'
Assert-Igual $t.Linhas[1].Celulas[0].Valor 'Ana Paula' 'texto com dois trechos, sem a leitura fonética'
Assert-Igual $t.Linhas[1].Celulas[1].Valor 'RH' 'texto compartilhado'

$d = Read-Tabela -Caminho $p -Aba 'Escondida'
Assert-Igual $d.Linhas[0].Celulas[0].Valor ([datetime]'2026-03-31') 'data no sistema 1900'
Assert-Igual $d.Linhas[0].Celulas[1].Tipo 'data' 'formato próprio de data'
Assert-Igual $d.Linhas[0].Celulas[2].Tipo 'numero' 'letra entre aspas não vira data'

$f = Read-Tabela -Caminho $p -Aba 'Formulas'
Assert-Igual $f.Linhas[0].Celulas[0].Tipo 'sem-valor' 'fórmula sem valor gravado'
Assert-Igual $f.Linhas[1].Celulas[0].Tipo 'erro' 'erro de fórmula'
Assert-Igual $f.Linhas[1].Celulas[0].Valor '#REF!' 'código do erro'
Assert-Igual $f.Linhas[2].Celulas[0].Valor 'Conta' 'fórmula de texto'
Assert-Igual $f.Linhas[3].Celulas[0].Valor $true 'booleano'

$o = Read-Tabela -Caminho $p -Aba 'Ocultas'
Assert-Igual $o.Linhas[0].Oculta $true 'linha oculta'
Assert-Igual ($o.ColunasOcultas -join ',') 'Y' 'coluna oculta'
Assert-Igual ($o.Mescladas -join ',') 'A2:A3' 'mescladas'
Assert-Igual (($o.Linhas | ForEach-Object { $_.Numero }) -join ',') '2,3,4' 'linha em branco no meio é mantida'
Assert-Igual $o.Linhas[1].Celulas[0].Tipo 'vazio' 'linha em branco é vazia'

$c = Read-Tabela -Caminho $p -Aba 'Titulo'
Assert-Igual $c.LinhaCabecalho 3 'cabeçalho depois do título'
Assert-Igual $c.Linhas.Count 1 'só as linhas abaixo do cabeçalho'
$c1 = Read-Tabela -Caminho $p -Aba 'Titulo' -LinhaCabecalho 1
Assert-Igual $c1.LinhaCabecalho 1 'cabeçalho escolhido pela pessoa'

Assert-Igual (Read-Tabela -Caminho $p).Aba 'Folha' 'sem -Aba: primeira visível'
$abas = @(Get-Abas -Caminho $p)
Assert-Igual $abas.Count 5 'cinco abas'
Assert-Igual $abas[1].Oculta $true 'aba oculta'
Assert-Igual $abas[0].Linhas 3 'linhas da aba'
Assert-Igual $abas[0].Colunas 3 'colunas da aba'
Assert-Contem (Get-Erro { Read-Tabela -Caminho $p -Aba 'Nada' }) 'NAOLE:' 'aba inexistente'

$u = Join-Path $script:Temp 'data1904.xlsx'
New-XlsxFalso -Caminho $u -Data1904 -Abas @(@{ Nome = 'D'; Dados = ((LX 1 (CT 'A1' 'Dia')) + (LX 2 (CN 'A2' '44650' 1))) })
Assert-Igual (Read-Tabela -Caminho $u).Linhas[0].Celulas[0].Valor ([datetime]'2026-03-31') 'data no sistema 1904'

$s = Join-Path $script:Temp 'senha.xlsx'
[IO.File]::WriteAllBytes($s, [byte[]](0xD0, 0xCF, 0x11, 0xE0, 0xA1, 0xB1, 0x1A, 0xE1, 0, 0, 0, 0))
Assert-Contem (Get-Erro { Read-Tabela -Caminho $s }) 'NAOLE:' 'senha ou .xls antigo recusado'
$x = Join-Path $script:Temp 'quebrado.xlsx'
[IO.File]::WriteAllText($x, 'isto não é um zip')
Assert-Contem (Get-Erro { Read-Tabela -Caminho $x }) 'NAOLE:' 'arquivo danificado'
Assert-Contem (Get-Erro { Read-Tabela -Caminho (Join-Path $script:Temp 'nao-existe.xlsx') }) 'NAOLE:' 'inexistente'

$aberto = [IO.File]::Open($p, 'Open', 'ReadWrite', 'ReadWrite')
try { Assert-Igual (Read-Tabela -Caminho $p -Aba 'Folha').Linhas.Count 2 'lê arquivo aberto por outro processo' }
finally { $aberto.Dispose() }

# dois trechos fonéticos seguidos em texto embutido: nenhum entra no texto
$fon = Join-Path $script:Temp 'fonetica.xlsx'
New-XlsxFalso -Caminho $fon -Abas @(@{ Nome = 'D'; Dados = ((LX 1 (CT 'A1' 'Nome')) +
    (LX 2 '<c r="A2" t="inlineStr"><is><t>Ana</t><rPh sb="0" eb="1"><t>um</t></rPh><rPh sb="1" eb="2"><t>dois</t></rPh></is></c>')) })
Assert-Igual (Read-Tabela -Caminho $fon).Linhas[0].Celulas[0].Valor 'Ana' 'dois trechos fonéticos ignorados'

# referência a texto compartilhado vazia é célula vazia; referência que não existe é erro, nunca outro texto
$vazia = Join-Path $script:Temp 'referencia-vazia.xlsx'
New-XlsxFalso -Caminho $vazia -Textos @('<si><t>Zero</t></si>') -Abas @(@{ Nome = 'D'; Dados = ((LX 1 ((CT 'A1' 'X') + (CT 'B1' 'Y'))) +
    (LX 2 ('<c r="A2" t="s"><v></v></c>' + (CN 'B2' '1')))) })
Assert-Igual (Read-Tabela -Caminho $vazia).Linhas[0].Celulas[0].Tipo 'vazio' 'referência vazia não vira o primeiro texto'
$falta = Join-Path $script:Temp 'referencia-quebrada.xlsx'
New-XlsxFalso -Caminho $falta -Textos @('<si><t>Zero</t></si>') -Abas @(@{ Nome = 'D'; Dados = ((LX 1 (CT 'A1' 'X')) + (LX 2 '<c r="A2" t="s"><v>9</v></c>')) })
Assert-Contem (Get-Erro { Read-Tabela -Caminho $falta }) 'NAOLE:' 'referência inexistente é recusada'
