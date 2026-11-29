Import-Module (Join-Path $PSScriptRoot '..\LerPlanilha.psm1') -Force
function New-Csv([string]$Nome, [string]$Texto, [Text.Encoding]$Codificacao) {
    $caminho = Join-Path $Temp $Nome
    [IO.File]::WriteAllText($caminho, $Texto, $Codificacao)
    $caminho
}
$utf8 = New-Object Text.UTF8Encoding $false

$c = Read-Tabela -Caminho (New-Csv 'a;b [1].csv' "Nome;Endereço;Valor`r`nAna;`"Rua A; casa 2`nfundos`";1.234,56`r`nBia;`"diz `"`"oi`"`"`";2,00`r`n" $utf8)
Assert-Igual $c.Csv.Separador ';' 'separador detectado'
Assert-Igual $c.Csv.Codificacao 'utf-8' 'utf-8 sem BOM'
Assert-Igual $c.Linhas.Count 2 'quebra dentro de aspas não cria linha'
Assert-Igual $c.Linhas[0].Celulas[1].Valor "Rua A; casa 2`nfundos" 'separador e quebra dentro de aspas'
Assert-Igual $c.Linhas[1].Celulas[1].Valor 'diz "oi"' 'aspas duplicadas'
Assert-Igual $c.Linhas[0].Celulas[2].Valor '1.234,56' 'número ainda como texto'
Assert-Igual $c.Linhas[0].Celulas[2].Tipo 'texto' 'tipo texto'
Assert-Igual $c.Linhas[1].Numero 3 'número da linha como no Excel'

$a = Read-Tabela -Caminho (New-Csv 'ansi.csv' "Nome;Salário`r`nJoão;10`r`n" ([Text.Encoding]::GetEncoding(1252)))
Assert-Igual $a.Csv.Codificacao 'windows-1252' 'ANSI detectado'
Assert-Igual $a.Colunas[1] 'Salário' 'acento preservado'
Assert-Igual $a.Linhas[0].Celulas[0].Valor 'João' 'acento no dado'

$u = Read-Tabela -Caminho (New-Csv 'bom.csv' "Nome,Valor`r`nAna,`"1,5`"`r`n" ([Text.Encoding]::Unicode))
Assert-Igual $u.Csv.Codificacao 'utf-16' 'utf-16 pelo BOM'
Assert-Igual $u.Csv.Separador ',' 'vírgula'
Assert-Igual $u.Colunas[0] 'Nome' 'BOM não entra no nome'

$tab = Read-Tabela -Caminho (New-Csv 'tab.csv' "A`tB`n1,5`t2,5`n3,5`t4,5`n" $utf8)
Assert-Igual $tab.Csv.Separador "`t" 'tabulação, apesar das vírgulas'

$q = Read-Tabela -Caminho (New-Csv 'curta.csv' "A;B;C`n1;2;3`n4;5`n`n7;8;9`n;;`n" $utf8)
Assert-Igual $q.Linhas[1].Celulas.Count 3 'linha com campos a menos completada com vazio'
Assert-Igual $q.Linhas[1].Celulas[2].Tipo 'vazio' 'vazio no fim'
Assert-Igual $q.Linhas.Count 4 'linha em branco no meio é mantida; vazias no fim saem'

$erroSobra = Get-Erro { Read-Tabela -Caminho (New-Csv 'sobra.csv' "A;B`n1;2`n3;4;5`n" $utf8) }
Assert-Contem $erroSobra 'NAOLE:' 'linha com campos a mais não é cortada em silêncio'
Assert-Contem $erroSobra 'linha 3' 'diz qual linha'
Assert-Igual (Read-Tabela -Caminho (New-Csv 'sobravazia.csv' "A;B`n1;2;`n" $utf8)).Linhas.Count 1 'separador sobrando no fim é aceito'
Assert-Contem (Get-Erro { Read-Tabela -Caminho (New-Csv 'aspas.csv' "A;B`n1;`"aberta`n2;3`n" $utf8) }) 'NAOLE:' 'aspas sem fechar'
Assert-Contem (Get-Erro { Read-Tabela -Caminho (New-Csv 'vazio.csv' "" $utf8) }) 'NAOLE:' 'arquivo vazio'

$f = Read-Tabela -Caminho (New-Csv 'forcado.csv' "A|B;C`n1|2;3`n" $utf8) -Separador '|'
Assert-Igual $f.Colunas.Count 2 'separador escolhido pela pessoa'
$aba = @(Get-Abas -Caminho (Join-Path $Temp 'curta.csv'))
Assert-Igual $aba[0].Colunas 3 'abas de um csv'

$caminho = Join-Path $Temp 'curta.csv'
$aberto = [IO.File]::Open($caminho, 'Open', 'ReadWrite', 'ReadWrite')
try { Assert-Igual (Read-Tabela -Caminho $caminho).Colunas.Count 3 'lê csv aberto por outro processo' } finally { $aberto.Dispose() }
