# Como cada texto é interpretado. Fixado antes de trocar a implementação: os resultados não podem mudar.
Import-Module (Join-Path $PSScriptRoot '..\ExaminarPlanilha.psm1') -Force

$nb = [string][char]0x00A0   # "~" na tabela = espaço que não quebra
# texto, indício de número, indício de data, número com vírgula decimal, número com ponto decimal
$casos = @(
    , @('', $null, $null, $null, $null)
    , @(' ', $null, $null, $null, $null)
    , @('12', 'inteiro', $null, ([decimal]'12'), ([decimal]'12'))
    , @('0012', 'codigo', $null, ([decimal]'12'), ([decimal]'12'))
    , @('0,5', ',', $null, ([decimal]'0.5'), $null)
    , @('0.5', '.', $null, $null, ([decimal]'0.5'))
    , @('1,5', ',', $null, ([decimal]'1.5'), $null)
    , @('1.5', '.', $null, $null, ([decimal]'1.5'))
    , @('1.234', 'ambiguo-ponto', $null, ([decimal]'1234'), ([decimal]'1.234'))
    , @('1,234', 'ambiguo-virgula', $null, ([decimal]'1.234'), ([decimal]'1234'))
    , @('1234', 'inteiro', $null, ([decimal]'1234'), ([decimal]'1234'))
    , @('1.234,56', ',', $null, ([decimal]'1234.56'), $null)
    , @('1,234.56', '.', $null, $null, ([decimal]'1234.56'))
    , @('R$ 1.234,56', ',', $null, ([decimal]'1234.56'), $null)
    , @('r$ 1.234,56', ',', $null, ([decimal]'1234.56'), $null)
    , @('1~234,56', ',', $null, ([decimal]'1234.56'), $null)
    , @('R$~10', 'inteiro', $null, ([decimal]'10'), ([decimal]'10'))
    , @('(1.234,56)', ',', $null, ([decimal]'-1234.56'), $null)
    , @('()', $null, $null, $null, $null)
    , @('12-', 'inteiro', $null, ([decimal]'-12'), ([decimal]'-12'))
    , @('-12', 'inteiro', $null, ([decimal]'-12'), ([decimal]'-12'))
    , @('+5', 'inteiro', $null, ([decimal]'5'), ([decimal]'5'))
    , @('-', $null, $null, $null, $null)
    , @('--5', $null, $null, $null, $null)
    , @('1.234.567', ',', $null, ([decimal]'1234567'), $null)
    , @('1.234.567,8', ',', $null, ([decimal]'1234567.8'), $null)
    , @('1,234,567.8', '.', $null, $null, ([decimal]'1234567.8'))
    , @('1,234,567', '.', $null, $null, ([decimal]'1234567'))
    , @('10%', $null, $null, $null, $null)
    , @('12a', $null, $null, $null, $null)
    , @('abc', $null, $null, $null, $null)
    , @('.5', $null, $null, $null, $null)
    , @('5.', $null, $null, $null, $null)
    , @('1..2', $null, $null, $null, $null)
    , @('1.23,4', $null, $null, $null, $null)
    , @('12.34', '.', $null, $null, ([decimal]'12.34'))
    , @('12,34', ',', $null, ([decimal]'12.34'), $null)
    , @('0.000', $null, $null, ([decimal]'0'), ([decimal]'0.000'))
    , @('10.000', 'ambiguo-ponto', $null, ([decimal]'10000'), ([decimal]'10.000'))
    , @('1234.567', '.', $null, $null, ([decimal]'1234.567'))
    , @(' 7 ', 'inteiro', $null, ([decimal]'7'), ([decimal]'7'))
    , @('1 000', 'inteiro', $null, ([decimal]'1000'), ([decimal]'1000'))
    , @('31/12/2026', $null, 'dia-mes', $null, $null)
    , @('12/31/2026', $null, 'mes-dia', $null, $null)
    , @('01/02/2026', $null, 'ambigua', $null, $null)
    , @('1/2/26', $null, 'ambigua', $null, $null)
    , @('31-12-2026', $null, 'dia-mes', $null, $null)
    , @('31.12.2026', $null, 'dia-mes', $null, $null)
    , @('2026-12-31', $null, 'iso', $null, $null)
    , @('2026-12-31 10:00', $null, 'iso', $null, $null)
    , @('2026-12-31T10:00:00.5', $null, 'iso', $null, $null)
    , @('32/01/2026', $null, $null, $null, $null)
    , @('13/13/2026', $null, $null, $null, $null)
    , @('00/01/2026', $null, $null, $null, $null)
    , @('1.234.56', $null, $null, $null, $null)
    , @('12.345.678', ',', $null, ([decimal]'12345678'), $null)
    , @('1.02.2026', $null, 'ambigua', $null, $null)
    , @('31/12/2026 23:59', $null, 'dia-mes', $null, $null)
    , @('99999999999999999999999999999999', 'inteiro', $null, $null, $null)
    , @('１２', $null, $null, $null, $null)
    , @('123456789012345678', 'inteiro', $null, ([decimal]'123456789012345678'), ([decimal]'123456789012345678'))
)

foreach ($caso in $casos) {
    $texto = $caso[0].Replace('~', $nb)
    Assert-Igual (Get-Indicio $texto) $caso[1] "texto <$($caso[0])> indício de número"
    Assert-Igual (Get-IndicioData $texto) $caso[2] "texto <$($caso[0])> indício de data"
    Assert-Igual (ConvertTo-Numero $texto ',') $caso[3] "texto <$($caso[0])> com vírgula"
    Assert-Igual (ConvertTo-Numero $texto '.') $caso[4] "texto <$($caso[0])> com ponto"
}
# a escala do decimal faz parte do resultado: 1,50 continua com duas casas
Assert-Igual ((ConvertTo-Numero '1,50' ',').ToString([Globalization.CultureInfo]::InvariantCulture)) '1.50' 'texto mantém as casas decimais'
