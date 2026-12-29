# Padrão das segmentações

Regra do autor para segmentações.

## Obrigatório
- **Cabeçalho da segmentação: desligado.**
- **Tela de fundo: desligada** e **fronteira visual: desligada** (no contêiner,
  `visualContainerObjects.background.show = false` e `border.show = false`).
  Na auditoria de três projetos, as segmentações de **data** eram as que
  faltavam.
- **Estilo:** texto em **Suspenso** (`data.mode = 'Dropdown'`); data em
  **Seletor de data** (também escrito "Seletor de Data", "segmentação de data relativa";
  nos projetos, `data.mode = 'RelativeDatePicker'`).
  [verificado]
- **Pesquisar: ligado** em segmentação de texto: `general.selfFilterEnabled =
  true`. **[verificado]** Mais `dropdown.accentBarShow = false` (sem barra de
  destaque).
- **Data:** `data.mode = 'RelativeDatePicker'` (Seletor de data), aberto no **último 1 ano até hoje**. **[verificado]**
  O filtro é um `Between` na coluna de data: de `DateSpan ( DateAdd ( DateAdd ( Now, +1, dia ), -1, ano ), dia )` a
  `DateSpan ( Now, dia )` (`TimeUnit 0` = dia, `3` = ano). O motivo: em janeiro, "este ano" abre quase vazio; o último
  ano está sempre cheio.
  - **Exceções, decididas pelo assunto e escritas no plano:** contabilidade abre no **ano fechado**; vencimentos e
    contratos olham para a frente (**próximo ano**); cronograma, admissões e histórico, cujo assunto é a trajetória, abrem no
    **período inteiro**. A exceção pode valer para uma página só.
  - Relatório aprovado que abre em "Este ano a partir da última data" (`DateSpan` sobre
    `ScopedEval ( Max ( Calendário[Data] ) )`, padrão até dez/2026) não está errado: mude só com o ok do autor.
  - Com o último 1 ano, o período cruza dois anos: eixo por mês usa **Ano/Mês** (`eixo-temporal-e-interacoes.md`).
  - O filtro fica em `objects.general[0].properties.filter` (`Version 2`, `From`
    com a tabela de datas, `Where › Condition › Between`, com `LowerBound` e `UpperBound`).
    **Copie de uma segmentação que o Desktop já gravou.** Sem esse bloco o
    `RelativeDatePicker` abre sem recorte nenhum.
  - **Âncora com datas futuras no calendário** [visto no Desktop, 08 Projetos, dez/2026]: se o calendário vai além
    dos dados realizados (datas planejadas), "ano da última data" abre no ano seguinte, quase vazio. Compare a última
    data da fato com hoje antes de escolher a âncora; com datas futuras, ancore em `Now`, com o ok do autor.
  - **Nunca troque `Now` por data literal dentro do `DateSpan`:** os gráficos filtram o ano do literal e o seletor
    continua mostrando "Este ano". A auditoria acusa. Para período **fixo** (o autor pediu), grave o intervalo
    (`And` de dois `Comparison`, `>=` início e `<` fim): o seletor passa a mostrar "Selecionado: início – fim", e a
    auditoria só pergunta [decidir].
  - **Fontes: 12 em `dateRangeText` (Intervalo de datas) e em `relativeText`
    (Resumo)**, as duas. (A regra antiga, `relativeText.fontSize 10.8`, foi
    substituída.) Confirmado no Desktop: `dateRangeText` e `relativeText` são os
    dois grupos de "Texto" da segmentação de data. **[verificado]**
  - `slider` e `calendarButton` seguem o tema (ícone na cor 0) e podem variar por
    projeto; o que não varia é o filtro e as fontes.
  - **Confira todas as páginas.** Em auditorias, a segmentação da primeira página
    costuma estar certa e as das outras sem o filtro ou sem as fontes.

## Preferir
- Segmentações do painel lateral em x40, largura 296; Período altura 120, as
  demais 40; mesma ordem em todas as páginas de corpo (a ordem vem da
  classificação 5W2H da ficha).
- Texto alternativo: "Segmentação por região, em lista suspensa: filtra todos
  os visuais da página." e, para data, "Segmentação de período: seleciona o
  intervalo de datas que filtra todos os visuais da página."
- Rótulo do campo limpo no visual (`displayName`): "Região", não "Nome da
  Região".

## Evitar
- Cabeçalho, fundo ou borda ligados por herança do tema: confira o contêiner de
  cada segmentação, não só a primeira.
- Segmentação de data em página cujos visuais usam **só campos de tabela calculada** sem relação com o calendário: o
  período não chega neles e nada na tela avisa (a auditoria pergunta `[decidir] segmentação de data sem efeito`).
  Opções: medida em vez de tabela, foto por período, ou deixar dito na tela
  (`powerbi-boas-praticas/references/tabela-calculada-e-periodo.md`).
- Segmentação de data em `RelativeDatePicker` sem o `filter` gravado.
- Barra de destaque ligada em segmentação suspensa (`dropdown.accentBarShow`
  precisa ser `false`; mudar só a cor da barra não desliga).
- Deixar um gráfico de **eixo temporal** obedecer à segmentação de data sem pensar:
  com o período de abertura ele pode perder o sentido. Ver `references/eixo-temporal-e-interacoes.md`.

## Depois de "Redefinir para o padrão" [verificado, nov/2026]
Aplicado a várias segmentações selecionadas no Desktop, o comando **apagou** a
pesquisa (`general.selfFilterEnabled`), a barra de destaque
(`dropdown.accentBarShow`) e o **texto alternativo**. A sincronização (`syncGroup`)
e as seleções gravadas se mantiveram. Se o autor redefinir:
1. compare os `visual.json` com a versão anterior;
2. religue a pesquisa e restaure o texto alternativo (não mudam a aparência);
3. **desligue de novo a barra de destaque** (`dropdown.accentBarShow = false`): é uma
   estética das versões recentes, que volta ligada ao padrão, e a regra do autor é
   desligada em todos os projetos;
4. nas demais escolhas, replique o que ele decidiu manter e pergunte quando divergir
   deste padrão, dizendo o que a pessoa vê na tela em cada opção.
