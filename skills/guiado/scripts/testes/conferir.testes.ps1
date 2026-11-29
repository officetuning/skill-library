Import-Module (Join-Path $PSScriptRoot '..\ExaminarPlanilha.psm1') -Force
Import-Module (Join-Path $PSScriptRoot '..\ConferirTotais.psm1') -Force
. (Join-Path $PSScriptRoot 'Tabela.ps1')

function Nova-Decisao([string]$Tipo, [string]$Coluna, [string]$Escolha) { [pscustomobject]@{ tipo = $Tipo; coluna = $Coluna; escolha = $Escolha } }
function Novo-Registro($Decisoes) { [pscustomobject]@{ versao = 1; decisoes = @($Decisoes) } }
function Preparar($Tabela, $Registro) { Invoke-Decisoes -Tabela $Tabela -Achados @(Find-Achados -Tabela $Tabela) -Registro $Registro }

$t = New-TabelaFalsa -Colunas 'Nome', 'Salário' -Linhas @(@('a', 1000.10), @('b', 2000.20), @('c', 3000.30), @('Total', 6000.60), @('d', 'abc'))
$reg = Novo-Registro @((Nova-Decisao 'linha-total' '' 'excluir'), (Nova-Decisao 'numero-texto' 'Salário' 'converter'))
$dados = Preparar $t $reg
Assert-Igual $dados.Excluidas.Count 1 'uma linha excluída'
Assert-Igual $dados.Excluidas[0].Numero 5 'a do total'
Assert-Igual $dados.NaoLidas[0].Numero 6 'valor não lido listado'

$r = Compare-Total -Dados $dados -Tipo soma -Coluna 'Salário' -Esperado '6.000,60'
Assert-Igual $r.Situacao 'bateu' 'soma ao centavo com total excluído'
Assert-Igual $r.Calculado ([decimal]6000.60) 'sem resíduo'
Assert-Igual $r.NaoLidas 1 'bateu, mas avisa o que não foi lido'
Assert-Igual (Compare-Total -Dados $dados -Tipo soma -Coluna 'Salário' -Esperado '6000.60').Situacao 'bateu' 'aceita ponto decimal'

$e = Compare-Total -Dados $dados -Tipo soma -Coluna 'Salário' -Esperado '6000,61'
Assert-Igual $e.Situacao 'nao-bateu' 'um centavo reprova'
Assert-Igual $e.Diferenca ([decimal]-0.01) 'diferença = calculado - esperado'
Assert-Igual $e.Candidatas[0].Motivo 'valor não lido' 'candidata'
Assert-Igual $e.Candidatas[1].Numero 5 'depois, a linha excluída'
Assert-Igual (Compare-Total -Dados $dados -Tipo soma -Coluna 'Salário' -Esperado '6000,61' -Tolerancia 0.01).Situacao 'bateu' 'tolerância escolhida'
$dif = Compare-Total -Dados $dados -Tipo soma -Coluna 'Salário' -Esperado '5000,50'
Assert-Contem (($dif.Candidatas | ForEach-Object { "$($_.Numero) $($_.Motivo)" }) -join ';') '2 valor igual à diferença' 'linha com o valor da diferença'

$n = Compare-Total -Dados $dados -Tipo soma -Coluna 'Salário'
Assert-Igual $n.Situacao 'nao-conferido' 'sem total'
Assert-Igual $n.Calculado $null 'não conferido não mostra soma'
$p = Compare-Total -Dados (Preparar $t $null) -Tipo soma -Coluna 'Salário' -Esperado '6000,60'
Assert-Igual $p.Situacao 'nao-conferido' 'linha de total sem decisão'
Assert-Igual $p.Calculado $null 'pendência não mostra soma'
Assert-Contem $p.Motivo 'linha-total' 'diz o que falta decidir'
$mantem = Preparar $t (Novo-Registro @((Nova-Decisao 'linha-total' '' 'manter'), (Nova-Decisao 'numero-texto' 'Salário' 'manter')))
Assert-Igual (Compare-Total -Dados $mantem -Tipo soma -Coluna 'Salário' -Esperado '12001,20').Situacao 'bateu' 'total mantido por decisão entra na soma'

Assert-Contem (Get-Erro { Compare-Total -Dados $dados -Tipo soma -Coluna 'Salário' -Esperado 'uns seis mil' }) 'NAOLE:' 'esperado ilegível é erro'
Assert-Contem (Get-Erro { Compare-Total -Dados $dados -Tipo soma -Coluna 'Nome' -Esperado '1' }) 'NAOLE:' 'não soma coluna de texto'
Assert-Contem (Get-Erro { Compare-Total -Dados $dados -Tipo soma -Coluna 'Sumiu' -Esperado '1' }) 'NAOLE:' 'coluna inexistente'

$g = New-TabelaFalsa -Colunas 'Nome', 'Setor', 'Dia', 'Valor' -Linhas @(
    @('a', 'RH', '25/03/2026', 1), @('b', 'rh ', '05/04/2026', 2), @('c', 'TI', ([datetime]'2026-04-10'), 3), @('d', 'RH', ([datetime]'2026-05-01'), 4))
$rg = Novo-Registro @((Nova-Decisao 'grafias' 'Setor' 'unir'), (Nova-Decisao 'data-texto' 'Dia' 'dia-mes'))
$dg = Preparar $g $rg
$d = Compare-Total -Dados $dg -Tipo distintos -Coluna 'Setor' -Esperado '2'
Assert-Igual $d.Calculado ([decimal]2) 'distintos após unir grafias'
$f = Compare-Total -Dados $dg -Tipo linhas -Esperado '1' -Filtro @{ coluna = 'Dia'; de = '2026-03-01'; ate = '2026-03-31' }
Assert-Igual $f.Calculado ([decimal]1) 'filtro por período'
Assert-Igual $f.LinhasFora 3 'linhas fora do filtro'
$fv = Compare-Total -Dados $dg -Tipo soma -Coluna 'Valor' -Esperado '7' -Filtro ([pscustomobject]@{ coluna = 'Setor'; valor = 'RH' })
Assert-Igual $fv.Situacao 'bateu' 'filtro por valor, vindo de JSON'
$semData = Preparar $g (Novo-Registro @((Nova-Decisao 'grafias' 'Setor' 'unir')))
Assert-Igual (Compare-Total -Dados $semData -Tipo soma -Coluna 'Valor' -Esperado '10').Situacao 'bateu' 'pendência em coluna não usada não bloqueia'
Assert-Igual (Compare-Total -Dados $semData -Tipo linhas -Esperado '1' -Filtro @{ coluna = 'Dia'; de = '2026-03-01'; ate = '2026-03-31' }).Situacao 'nao-conferido' 'pendência na coluna do filtro bloqueia'

$rep = New-TabelaFalsa -Colunas 'Nome', 'Valor' -Linhas @(@('a', 5), @('a', 5), @($null, $null), @('b', 1)) -Ocultas 5
$dr = Preparar $rep (Novo-Registro @((Nova-Decisao 'repetida' '' 'remover-copias'), (Nova-Decisao 'oculto' '' 'excluir')))
Assert-Igual (Compare-Total -Dados $dr -Tipo linhas -Esperado '1').Situacao 'bateu' 'cópia, oculta e vazia fora'
$dm = Preparar $rep (Novo-Registro @((Nova-Decisao 'repetida' '' 'manter'), (Nova-Decisao 'oculto' '' 'incluir')))
$cm = Compare-Total -Dados $dm -Tipo soma -Coluna 'Valor' -Esperado '6'
Assert-Contem (($cm.Candidatas | ForEach-Object { "$($_.Numero) $($_.Motivo)" }) -join ';') '3 cópia mantida' 'cópia é candidata'

$mes = New-TabelaFalsa -Colunas 'Item', 'Valor' -Linhas @(@('a', '1.000,10'), @('b', '2.50'))
$dmes = Preparar $mes (Novo-Registro @((Nova-Decisao 'decimal-misto' 'Valor' 'virgula'), (Nova-Decisao 'numero-texto' 'Valor' 'converter')))
Assert-Igual $dmes.NaoLidas.Count 1 'com vírgula decidida, 2.50 fica como não lido, não vira 250'

$mg = New-TabelaFalsa -Colunas 'Setor', 'Valor' -Mescladas 'A2:A3' -Linhas @(@('RH', 1), @($null, 2))
$dmg = Preparar $mg (Novo-Registro @((Nova-Decisao 'mesclada' 'Setor' 'repetir-valor')))
Assert-Igual (Compare-Total -Dados $dmg -Tipo soma -Coluna 'Valor' -Esperado '3' -Filtro @{ coluna = 'Setor'; valor = 'RH' }).Situacao 'bateu' 'valor da célula mesclada repetido'

$t2 = New-TabelaFalsa -Colunas 'Nome', 'Salário' -Linhas @(@('a', 1), @('b', 2), @('c', 3), @('e', 4), @('f', 5), @('g', 6), @('h', 7), @('Total', 28))
$mes2 = Preparar $t2 $reg
Assert-Igual $mes2.Excluidas[0].Numero 9 'registro reaplicado com o total em outra linha'

$achados = @(Find-Achados -Tabela $t)
$doc = New-DocumentoConferencia -Tabela $t -Achados $achados -Registro $reg -Resultados @($r, $n) -Dados $dados -DataArquivo ([datetime]'2026-03-31 10:00')
Assert-Contem $doc 'conferido contra o total que você informou' 'redação'
Assert-Contem $doc 'não garante cada detalhamento' 'limite declarado'
Assert-Contem $doc 'Folha.xlsx' 'nome do arquivo'
Assert-Contem $doc '31/03/2026 10:00' 'data do arquivo'
Assert-Contem $doc 'Não conferido' 'resultado sem total'
Assert-Contem $doc 'linha 6' 'linha não lida listada'
$soSem = New-DocumentoConferencia -Tabela $t -Achados $achados -Registro $reg -Resultados @($n) -Dados $dados -DataArquivo ([datetime]'2026-03-31')
Assert-Igual ($soSem -match '6\.?000') $false 'documento sem total não mostra a soma'
