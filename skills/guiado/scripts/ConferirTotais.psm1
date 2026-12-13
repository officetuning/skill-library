# Aplica as decisões registradas e confere totais informados pela pessoa.
# Decisões valem por tipo de achado e coluna, nunca por número de linha.
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'ExaminarPlanilha.psm1')

$script:Inv = [Globalization.CultureInfo]::InvariantCulture
$script:Br = [Globalization.CultureInfo]::GetCultureInfo('pt-BR')
# sem decisão, estes impedem a conferência: os primeiros em qualquer coluna, os outros na coluna usada
$script:BloqueiaTudo = 'linha-total', 'oculto', 'repetida', 'varias-tabelas', 'cabecalho'
$script:BloqueiaColuna = 'numero-texto', 'decimal-misto', 'data-texto', 'grafias', 'mesclada'

function Get-Campo($Objeto, [string]$Nome) {
    if ($null -eq $Objeto) { return $null }
    if ($Objeto -is [Collections.IDictionary]) { if ($Objeto.Contains($Nome)) { return $Objeto[$Nome] } else { return $null } }
    $p = $Objeto.PSObject.Properties[$Nome]
    if ($p) { $p.Value } else { $null }
}

function Get-Decisao($Registro, [string]$Tipo, [string]$Coluna) {
    foreach ($d in @(Get-Campo $Registro 'decisoes')) {
        if ($d -and (Get-Campo $d 'tipo') -eq $Tipo -and [string](Get-Campo $d 'coluna') -eq $Coluna) { return $d }
    }
}

function Get-Escolha($Registro, [string]$Tipo, [string]$Coluna) { [string](Get-Campo (Get-Decisao $Registro $Tipo $Coluna) 'escolha') }

function ConvertTo-Data([string]$Texto, [string]$Formato) {
    $s = $Texto.Trim()
    $d = [datetime]::MinValue
    if ($s -match '^([0-9]{4})-([0-9]{2})-([0-9]{2})') { $ano = [int]$Matches[1]; $mes = [int]$Matches[2]; $dia = [int]$Matches[3] }
    elseif ($s -match '^([0-9]{1,2})[/\-.]([0-9]{1,2})[/\-.]([0-9]{4}|[0-9]{2})') {
        $a = [int]$Matches[1]; $b = [int]$Matches[2]; $ano = [int]$Matches[3]
        # ano com dois dígitos, como o Excel: 00 a 29 é 20xx; 30 a 99 é 19xx
        if ($Matches[3].Length -eq 2) { $ano += if ($ano -lt 30) { 2000 } else { 1900 } }
        if ($Formato -eq 'mes-dia') { $mes = $a; $dia = $b } elseif ($Formato -eq 'dia-mes') { $dia = $a; $mes = $b } else { return $null }
    }
    else { return $null }
    if ([datetime]::TryParseExact(('{0:0000}-{1:00}-{2:00}' -f $ano, $mes, $dia), 'yyyy-MM-dd', $script:Inv, [Globalization.DateTimeStyles]::None, [ref]$d)) { return $d }
    $null
}

# o documento é lido pela pessoa: sem o nome técnico do achado nem o código da escolha
$script:NomeAchado = @{
    'varias-abas' = 'Mais de uma aba com informações'; 'varias-tabelas' = 'Mais de uma tabela na mesma aba'
    'csv-formato' = 'Formato do arquivo de texto'; 'oculto' = 'Linhas, colunas ou abas escondidas'
    'cabecalho' = 'Linha com os nomes das colunas'; 'mesclada' = 'Células mescladas'; 'vazio' = 'Linhas ou colunas em branco'
    'linha-total' = 'Linha de total da própria planilha'; 'numero-texto' = 'Número gravado como texto'
    'decimal-misto' = 'Vírgula e ponto misturados'; 'data-texto' = 'Data gravada como texto'
    'erro-formula' = 'Erro de fórmula'; 'sem-valor' = 'Fórmula sem resultado gravado'; 'repetida' = 'Linhas repetidas'
    'grafias' = 'Mesmo nome escrito de jeitos diferentes'; 'vazio-somavel' = 'Célula vazia em coluna de números'
    'numero-longo' = 'Número com mais de 15 dígitos'; 'horas' = 'Horas ou durações'; 'coluna-mudou' = 'Colunas diferentes das do mês anterior'
}
$script:NomeEscolha = @{
    'usar-esta' = 'usar esta aba'; 'trocar' = 'ler de outro jeito'; 'seguir-assim' = 'é uma tabela só'; 'confirmar' = 'está certo'
    'incluir' = 'contar'; 'excluir' = 'deixar fora da conta'; 'manter' = 'deixar como está'; 'repetir-valor' = 'repetir o valor'
    'manter-vazio' = 'deixar vazio'; 'ignorar' = 'ignorar'; 'converter' = 'transformar em número'
    'virgula' = 'a vírgula separa os centavos'; 'ponto' = 'o ponto separa os centavos'
    'dia-mes' = 'o primeiro número é o dia'; 'mes-dia' = 'o primeiro número é o mês'; 'ciente' = 'ciente'
    'remover-copias' = 'deixar só a primeira'; 'unir' = 'juntar'; 'ajustar' = 'rever as decisões'
}

function Invoke-Decisoes {
    param([Parameter(Mandatory)]$Tabela, [object[]]$Achados = @(), $Registro)
    $pendentes = @(foreach ($a in $Achados) {
        if (-not $a -or ($script:BloqueiaTudo -notcontains $a.Tipo -and $script:BloqueiaColuna -notcontains $a.Tipo)) { continue }
        $escolha = Get-Escolha $Registro $a.Tipo $a.Coluna
        # "trocar" pede nova leitura: continua pendente
        if (-not $escolha -or $escolha -eq 'trocar' -or $a.Escolhas -notcontains $escolha) { $a }
    })

    $excluir = @{}
    $copias = @()
    foreach ($a in $Achados) {
        if (-not $a) { continue }
        $escolha = Get-Escolha $Registro $a.Tipo $a.Coluna
        if ($a.Tipo -eq 'linha-total' -and $escolha -eq 'excluir') { foreach ($n in $a.Linhas) { $excluir[$n] = 'linha de total' } }
        elseif ($a.Tipo -eq 'oculto' -and $escolha -eq 'excluir') { foreach ($n in $a.Linhas) { $excluir[$n] = 'linha oculta' } }
        elseif ($a.Tipo -eq 'repetida') {
            if ($escolha -eq 'remover-copias') { foreach ($n in $a.Linhas) { $excluir[$n] = 'cópia repetida' } } else { $copias = @($a.Linhas) }
        }
    }

    # cópia das linhas: a tabela lida nunca é alterada
    $linhas = New-Object System.Collections.ArrayList
    $excluidas = New-Object System.Collections.ArrayList
    foreach ($linha in $Tabela.Linhas) {
        if (Test-LinhaVazia $linha) { continue }
        if ($excluir.ContainsKey($linha.Numero)) { [void]$excluidas.Add([pscustomobject]@{ Numero = $linha.Numero; Motivo = $excluir[$linha.Numero] }); continue }
        # vetor genérico: a leitura traz um vetor tipado, que não aceitaria as células convertidas
        $celulas = New-Object object[] $linha.Celulas.Length
        [Array]::Copy($linha.Celulas, $celulas, $celulas.Length)
        [void]$linhas.Add([pscustomobject]@{ Numero = $linha.Numero; Celulas = $celulas })
    }

    $perfil = @(Get-PerfilColunas $Tabela)

    foreach ($ref in $Tabela.Mescladas) {
        if ($ref -notmatch '^([A-Z]+)([0-9]+):[A-Z]+([0-9]+)$') { continue }
        $de = [int]$Matches[2]; $ate = [int]$Matches[3]; $letras = $Matches[1]
        $n = 0; foreach ($l in $letras.ToCharArray()) { $n = $n * 26 + ([int]$l - 64) }
        $k = $n - $Tabela.PrimeiraColuna
        if ($k -lt 0 -or $k -ge $Tabela.Colunas.Count -or $de -le $Tabela.LinhaCabecalho) { continue }
        if ((Get-Escolha $Registro 'mesclada' $Tabela.Colunas[$k]) -ne 'repetir-valor') { continue }
        $origem = $Tabela.Linhas | Where-Object { $_.Numero -eq $de } | Select-Object -First 1
        if (-not $origem) { continue }
        foreach ($linha in $linhas) { if ($linha.Numero -gt $de -and $linha.Numero -le $ate) { $linha.Celulas[$k] = $origem.Celulas[$k] } }
    }

    $naoLidas = New-Object System.Collections.ArrayList
    foreach ($p in $perfil) {
        $k = $p.Indice; $nome = $p.Nome
        if ($p.Tipo -ne 'numero' -and $p.Tipo -ne 'data') {
            foreach ($linha in $linhas) {
                $c = $linha.Celulas[$k]
                if ($c.Tipo -ne 'erro' -and $c.Tipo -ne 'sem-valor') { continue }
                $texto = if ($c.Tipo -eq 'sem-valor') { 'fórmula sem valor' } else { [string]$c.Valor }
                [void]$naoLidas.Add([pscustomobject]@{ Numero = $linha.Numero; Coluna = $nome; Texto = $texto })
            }
        }
        if ($p.Tipo -eq 'numero') {
            $decimal = switch (Get-Escolha $Registro 'decimal-misto' $nome) { 'virgula' { ',' } 'ponto' { '.' } default { $p.Decimal } }
            $converte = [bool]$Tabela.Csv -or (Get-Escolha $Registro 'numero-texto' $nome) -eq 'converter'
            foreach ($linha in $linhas) {
                $c = $linha.Celulas[$k]
                if ($c.Tipo -eq 'numero' -or $c.Tipo -eq 'vazio') { continue }
                $v = $null
                if ($c.Tipo -eq 'texto' -and $converte -and $decimal) { $v = ConvertTo-Numero $c.Valor $decimal }
                if ($null -ne $v) { $linha.Celulas[$k] = [Guiado.Celula]::new('numero', $v, $c.Bruto) }
                else {
                    $texto = if ($c.Tipo -eq 'sem-valor') { 'fórmula sem valor' } else { [string]$c.Valor }
                    [void]$naoLidas.Add([pscustomobject]@{ Numero = $linha.Numero; Coluna = $nome; Texto = $texto })
                }
            }
        }
        elseif ($p.Tipo -eq 'data') {
            $escolha = Get-Escolha $Registro 'data-texto' $nome
            $formato = if ($escolha -eq 'dia-mes' -or $escolha -eq 'mes-dia') { $escolha } elseif ($escolha -eq 'manter') { $null } else { $p.FormatoData }
            foreach ($linha in $linhas) {
                $c = $linha.Celulas[$k]
                if ($c.Tipo -eq 'data' -or $c.Tipo -eq 'vazio') { continue }
                $v = $null
                if ($c.Tipo -eq 'texto' -and $escolha -ne 'manter') { $v = ConvertTo-Data $c.Valor $formato }
                if ($null -ne $v) { $linha.Celulas[$k] = [Guiado.Celula]::new('data', $v, $c.Bruto) }
                else { [void]$naoLidas.Add([pscustomobject]@{ Numero = $linha.Numero; Coluna = $nome; Texto = [string]$c.Valor }) }
            }
        }
        elseif ($p.Tipo -eq 'texto' -and (Get-Escolha $Registro 'grafias' $nome) -eq 'unir') {
            # destino de cada grupo: o que a pessoa escolheu; senão, a grafia mais frequente
            $destino = @{}
            $mapa = Get-Campo (Get-Decisao $Registro 'grafias' $nome) 'mapa'
            if ($mapa) {
                $pares = if ($mapa -is [Collections.IDictionary]) { $mapa.GetEnumerator() | ForEach-Object { , @($_.Key, $_.Value) } }
                         else { $mapa.PSObject.Properties | ForEach-Object { , @($_.Name, $_.Value) } }
                foreach ($par in $pares) { $destino[(Get-ChaveGrafia $par[0])] = [string]$par[1] }
            }
            foreach ($a in $Achados) {
                if ($a -and $a.Tipo -eq 'grafias' -and $a.Coluna -eq $nome) {
                    foreach ($grupo in $a.Valores) {
                        $preferida = ($grupo -split ' \| ')[0]
                        $chave = Get-ChaveGrafia $preferida
                        if (-not $destino.ContainsKey($chave)) { $destino[$chave] = $preferida }
                    }
                }
            }
            foreach ($linha in $linhas) {
                $c = $linha.Celulas[$k]
                if ($c.Tipo -ne 'texto') { continue }
                $chave = Get-ChaveGrafia $c.Valor
                if ($destino.ContainsKey($chave)) { $linha.Celulas[$k] = [Guiado.Celula]::new('texto', $destino[$chave], $c.Bruto) }
            }
        }
    }

    [pscustomobject]@{
        Colunas = $Tabela.Colunas; Tipos = [string[]]@($perfil | ForEach-Object { $_.Tipo })
        Linhas = $linhas.ToArray(); Excluidas = $excluidas.ToArray(); NaoLidas = $naoLidas.ToArray()
        Pendentes = $pendentes; CopiasMantidas = [int[]]@($copias | Where-Object { -not $excluir.ContainsKey($_) })
    }
}

function Get-IndiceColuna($Dados, [string]$Coluna) {
    for ($k = 0; $k -lt $Dados.Colunas.Count; $k++) { if ($Dados.Colunas[$k] -eq $Coluna) { return $k } }
    throw "NAOLE: não existe a coluna '$Coluna'. As colunas são: $($Dados.Colunas -join ', ')."
}

# Número escrito pela pessoa: primeiro no padrão brasileiro, depois com ponto decimal.
function ConvertTo-Informado($Valor, [string]$Nome = 'o total') {
    # número já escrito como número no pedido não passa pela leitura de texto
    if ($Valor -is [int] -or $Valor -is [long] -or $Valor -is [decimal]) { return [decimal]$Valor }
    if ($Valor -is [double]) {
        # via texto: a conversão direta de double para decimal difere entre o PowerShell 5.1 e o 7
        return [decimal]::Parse($Valor.ToString('R', $script:Inv), [Globalization.NumberStyles]::Float, $script:Inv)
    }
    $texto = [string]$Valor
    $v = ConvertTo-Numero $texto ','
    if ($null -eq $v) { $v = ConvertTo-Numero $texto '.' }
    if ($null -eq $v) { throw "NAOLE: não entendi $Nome '$texto'. Escreva só o número, por exemplo 84.310,00." }
    $v
}

function Compare-Total {
    param(
        [Parameter(Mandatory)]$Dados,
        [Parameter(Mandatory)][ValidateSet('soma', 'linhas', 'distintos')][string]$Tipo,
        [string]$Coluna,
        $Esperado,
        $Filtro,
        $Tolerancia
    )
    $aceita = [decimal]0
    if ("$Tolerancia".Trim()) { $aceita = ConvertTo-Informado $Tolerancia 'a diferença aceita' }
    if ($aceita -lt 0) { throw 'NAOLE: a diferença aceita não pode ser negativa.' }
    $k = -1
    if ($Tipo -ne 'linhas') {
        if (-not $Coluna) { throw 'NAOLE: diga qual coluna conferir.' }
        $k = Get-IndiceColuna $Dados $Coluna
        if ($Tipo -eq 'soma' -and $Dados.Tipos[$k] -ne 'numero') {
            foreach ($l in $Dados.Linhas) {
                if ($l.Celulas[$k].Tipo -eq 'hora') { throw "NAOLE: a coluna '$Coluna' tem horas, e esta versão ainda não soma horas. Dá para conferir a quantidade de linhas ou de itens diferentes." }
            }
            throw "NAOLE: a coluna '$Coluna' não é de números, então não dá para somar."
        }
    }
    $colunaFiltro = [string](Get-Campo $Filtro 'coluna')
    $kf = if ($colunaFiltro) { Get-IndiceColuna $Dados $colunaFiltro } else { -1 }

    $resultado = [pscustomobject]@{
        Situacao = 'nao-conferido'; Motivo = ''; Tipo = $Tipo; Coluna = $Coluna; Filtro = $Filtro
        Esperado = $null; Calculado = $null; Diferenca = $null; Tolerancia = $aceita
        Candidatas = @(); LinhasFora = 0; NaoLidas = 0
    }
    if ("$Esperado".Trim()) { $resultado.Esperado = ConvertTo-Informado $Esperado }

    $usadas = @($Coluna, $colunaFiltro | Where-Object { $_ })
    $faltam = @($Dados.Pendentes | Where-Object { $script:BloqueiaTudo -contains $_.Tipo -or $usadas -contains $_.Coluna })
    if ($faltam.Count) {
        $resultado.Motivo = 'falta decidir: ' + (($faltam | ForEach-Object { if ($_.Coluna) { "$($_.Tipo) em $($_.Coluna)" } else { $_.Tipo } }) -join ', ')
        return $resultado
    }
    # sem total informado nada é calculado: a pessoa não pode só confirmar o que viu
    if ($null -eq $resultado.Esperado) { $resultado.Motivo = 'nenhum total informado'; return $resultado }

    $escolhidas = New-Object System.Collections.ArrayList
    if ($kf -lt 0) { foreach ($l in $Dados.Linhas) { [void]$escolhidas.Add($l) } }
    else {
        $valor = Get-Campo $Filtro 'valor'
        $de = [string](Get-Campo $Filtro 'de'); $ate = [string](Get-Campo $Filtro 'ate')
        if ($null -eq $valor) {
            if ($Dados.Tipos[$kf] -ne 'data') { throw "NAOLE: a coluna '$colunaFiltro' não é de datas, então não dá para filtrar por período." }
            $inicio = if ($de) { ConvertTo-Data $de 'dia-mes' } else { [datetime]::MinValue }
            $fim = if ($ate) { ConvertTo-Data $ate 'dia-mes' } else { [datetime]::MaxValue.Date }
            if ($null -eq $inicio -or $null -eq $fim) { throw 'NAOLE: não entendi as datas do período.' }
        }
        foreach ($l in $Dados.Linhas) {
            $c = $l.Celulas[$kf]
            $entra = if ($null -ne $valor) {
                if ($c.Tipo -eq 'numero') { $c.Valor -eq (ConvertTo-Informado $valor 'o valor do filtro') }
                else { [string]::Equals(([string]$c.Valor).Trim(), ([string]$valor).Trim(), [StringComparison]::Ordinal) }
            }
            else { $c.Tipo -eq 'data' -and $c.Valor.Date -ge $inicio -and $c.Valor.Date -le $fim }
            if ($entra) { [void]$escolhidas.Add($l) }
        }
        if ($null -ne $valor -and -not $escolhidas.Count) {
            # nada escrito exatamente assim, mas há escrita parecida: perguntar em vez de responder zero
            $procurado = Get-ChaveGrafia ([string]$valor)
            $parecidas = New-Object 'System.Collections.Generic.List[string]'
            foreach ($l in $Dados.Linhas) {
                $c = $l.Celulas[$kf]
                if ($c.Tipo -eq 'texto' -and (Get-ChaveGrafia $c.Valor) -eq $procurado -and -not $parecidas.Contains($c.Valor)) { $parecidas.Add($c.Valor) }
            }
            if ($parecidas.Count) {
                $resultado.Motivo = "nenhuma linha tem $colunaFiltro escrito exatamente '$valor'; no arquivo está: $($parecidas -join ', ')"
                return $resultado
            }
        }
        $resultado.LinhasFora = $Dados.Linhas.Count - $escolhidas.Count
    }

    $naoLidas = @($Dados.NaoLidas | Where-Object { $usadas -contains $_.Coluna })
    $resultado.NaoLidas = $naoLidas.Count
    switch ($Tipo) {
        'linhas' { $calculado = [decimal]$escolhidas.Count }
        'soma' {
            $calculado = [decimal]0
            foreach ($l in $escolhidas) { if ($l.Celulas[$k].Tipo -eq 'numero') { $calculado += $l.Celulas[$k].Valor } }
        }
        'distintos' {
            $vistos = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
            foreach ($l in $escolhidas) {
                $c = $l.Celulas[$k]
                if ($c.Tipo -eq 'vazio' -or $c.Tipo -eq 'erro' -or $c.Tipo -eq 'sem-valor') { continue }
                # 10,5 e 10,50 são o mesmo número
                $item = if ($c.Valor -is [decimal]) { $c.Valor.ToString('G29', $script:Inv) } else { [Convert]::ToString($c.Valor, $script:Inv) }
                [void]$vistos.Add($item.Trim())
            }
            $calculado = [decimal]$vistos.Count
        }
    }
    $resultado.Calculado = $calculado
    $resultado.Diferenca = $calculado - $resultado.Esperado
    if ([math]::Abs($resultado.Diferenca) -le $aceita) { $resultado.Situacao = 'bateu'; return $resultado }

    $resultado.Situacao = 'nao-bateu'
    $candidatas = New-Object System.Collections.ArrayList
    function Add-Candidata([int]$Numero, [string]$Motivo) { [void]$candidatas.Add([pscustomobject]@{ Numero = $Numero; Motivo = $Motivo }) }
    foreach ($n in $naoLidas) { Add-Candidata $n.Numero 'valor não lido' }
    foreach ($x in $Dados.Excluidas) { Add-Candidata $x.Numero "linha excluída ($($x.Motivo))" }
    foreach ($n in $Dados.CopiasMantidas) { Add-Candidata $n 'cópia mantida' }
    if ($Tipo -eq 'soma') {
        $alvo = [math]::Abs($resultado.Diferenca)
        foreach ($l in $Dados.Linhas) { if ($l.Celulas[$k].Tipo -eq 'numero' -and [math]::Abs($l.Celulas[$k].Valor) -eq $alvo) { Add-Candidata $l.Numero 'valor igual à diferença' } }
    }
    $resultado.Candidatas = $candidatas.ToArray()
    $resultado
}

function Format-Valor($Valor, [string]$Tipo) {
    if ($Tipo -eq 'soma') {
        $casas = [math]::Max(2, ([decimal]::GetBits($Valor)[3] -shr 16) -band 0xFF)
        $texto = $Valor.ToString("N$casas", $script:Br)
        while ($texto -match ',[0-9]{3,}$' -and $texto.EndsWith('0')) { $texto = $texto.Substring(0, $texto.Length - 1) }
        return $texto
    }
    $Valor.ToString('0.##', $script:Br)
}

function New-DocumentoConferencia {
    param([Parameter(Mandatory)]$Tabela, [object[]]$Achados = @(), $Registro, [object[]]$Resultados = @(), $Dados, [Parameter(Mandatory)][datetime]$DataArquivo)
    $d = New-Object System.Collections.Generic.List[string]
    $d.Add('# Conferência da planilha'); $d.Add('')
    $d.Add("- Arquivo: $([IO.Path]::GetFileName($Tabela.Arquivo))")
    $d.Add("- Última alteração do arquivo: $($DataArquivo.ToString('dd/MM/yyyy HH:mm', $script:Inv))")
    $d.Add("- Aba: $($Tabela.Aba); cabeçalho na linha $($Tabela.LinhaCabecalho)")
    $d.Add(''); $d.Add('## O que foi encontrado'); $d.Add('')
    if (-not @($Achados | Where-Object { $_ }).Count) { $d.Add('Nada a apontar.') }
    foreach ($a in $Achados) {
        if (-not $a) { continue }
        $onde = if ($a.Coluna) { " na coluna $($a.Coluna)" } else { '' }
        $linhas = if ($a.Linhas.Count) { " (linhas $(($a.Linhas | Select-Object -First 20) -join ', ')$(if ($a.Linhas.Count -gt 20) { ' e outras' }))" } else { '' }
        $escolha = Get-Escolha $Registro $a.Tipo $a.Coluna
        if (-not $escolha) { $escolha = 'sem decisão' }
        $nome = if ($script:NomeAchado.Contains($a.Tipo)) { $script:NomeAchado[$a.Tipo] } else { $a.Tipo }
        if ($script:NomeEscolha.Contains($escolha)) { $escolha = $script:NomeEscolha[$escolha] }
        $d.Add("- $nome$onde, $($a.Quantidade)$linhas. Decisão: $escolha")
    }
    if ($Dados) {
        $d.Add(''); $d.Add('## Linhas fora da conta'); $d.Add('')
        if (-not $Dados.Excluidas.Count -and -not $Dados.NaoLidas.Count) { $d.Add('Nenhuma.') }
        foreach ($x in $Dados.Excluidas) { $d.Add("- linha $($x.Numero): excluída por decisão ($($x.Motivo))") }
        foreach ($x in $Dados.NaoLidas) { $d.Add("- linha $($x.Numero), coluna $($x.Coluna): valor não lido") }
    }
    $d.Add(''); $d.Add('## Conferência dos totais')
    foreach ($r in $Resultados) {
        $nome = switch ($r.Tipo) { 'soma' { "Soma de $($r.Coluna)" } 'linhas' { 'Quantidade de linhas' } 'distintos' { "Quantidade de itens diferentes em $($r.Coluna)" } }
        $colunaFiltro = [string](Get-Campo $r.Filtro 'coluna')
        if ($colunaFiltro) {
            $valor = Get-Campo $r.Filtro 'valor'
            $nome += if ($null -ne $valor) { ", só $colunaFiltro = $valor" } else { ", $colunaFiltro de $(Get-Campo $r.Filtro 'de') a $(Get-Campo $r.Filtro 'ate')" }
        }
        $d.Add(''); $d.Add("### $nome"); $d.Add('')
        if ($r.Situacao -eq 'nao-conferido') { $d.Add("⚠️ Não conferido: $($r.Motivo)."); continue }
        if ($r.Situacao -eq 'bateu') { $d.Add('✅ Bateu: conferido contra o total que você informou.') }
        else { $d.Add('❌ Não bateu com o total que você informou.') }
        $d.Add("- Informado: $(Format-Valor $r.Esperado $r.Tipo)")
        $d.Add("- Calculado do arquivo: $(Format-Valor $r.Calculado $r.Tipo)")
        $d.Add("- Diferença: $(Format-Valor $r.Diferenca $r.Tipo)")
        if ($r.Tolerancia) { $d.Add("- Diferença aceita por você: $(Format-Valor $r.Tolerancia $r.Tipo)") }
        if ($r.NaoLidas) { $d.Add("- Atenção: $($r.NaoLidas) valor(es) não lido(s) ficaram fora desta conta.") }
        foreach ($c in @($r.Candidatas) | Select-Object -First 20) { $d.Add("- Ver linha $($c.Numero): $($c.Motivo)") }
    }
    $d.Add(''); $d.Add('Um total certo não garante cada detalhamento: confira também os recortes que importam.')
    $d -join "`r`n"
}

Export-ModuleMember -Function Invoke-Decisoes, Compare-Total, New-DocumentoConferencia
