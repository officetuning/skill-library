# Changelog

Histórico de versões do pacote `data-analyst-advisor`. A versão mais recente também aparece em "Novidades", no [README](README.md).

## 2.68.0 (01/01/2027)

O relatório passa a mostrar onde as coisas estão, e quatro defeitos de tela viram checagem automática.

- **Lugares em 3D** (`powerbi-visuais/references/lugares-em-3d.md`, regra VI24): `lugar_3d.py` desenha armazém, hotel ou estacionamento a partir de uma planilha de endereços; o visual gratuito Open IFC Viewer mostra cada caixa na cor da situação. O guia diz quando vale, a espera e os limites de licença e de rede. Gráfico em 3D continua proibido.
- **Checagens do modelo** (`checar_medidas.py`, regra MO18): vírgula no lugar do ponto decimal, que mostra o zero como "000", e medida com o nome de uma coluna da mesma tabela, que impede o projeto de abrir.
- **Checagens da tela** (`auditar_visuais.py`, regras VI23 e MO18): título ligado a uma medida de número e dia da semana ou mês em ordem alfabética.
- **Dados fictícios** (`criar-relatorio/references/dados-ficticios.md`, regra MO19): contar os casos de cada situação antes de desenhar a página.
- **Nova versão no ar** (`depois-de-publicar.md`, regra FE11): dados e relatório juntos, credencial da fonte nova, agenda religada e capa em dia.

## 2.67.0 (01/01/2027)

Um relatório de população passou em todas as checagens e, mesmo assim, faltava o que a pessoa esperava ver. A versão propõe essas peças no plano e cobra o que só estava escrito.

- **Roteiro na ordem que não volta atrás** (`criar-relatorio`): fonte conferida, fundos, modelo com todas as medidas e cenas, dicionário, uma página aprovada antes das outras, passeio, fechamento e publicação. `references/ordem-sem-retrabalho.md` diz o que refazer quando algo muda (regras MO3, MO17 e PA15).
- **O que o assunto pede** (`criar-relatorio/references/o-que-o-assunto-pede.md`, regra PL7): o plano já propõe bandeiras, pirâmide etária e página de Curiosidades.
- **Bandeiras cobradas** (regra VI22): `auditar_visuais.py` acusa país, estado ou município sem bandeira em tabela, matriz, Dica e Detalhe; em relatório novo, é pendência.
- **Pirâmide etária** (`powerbi-visuais/references/piramide-etaria.md`): receita com gráfico nativo, mesma escala nos dois lados e percentual sem sinal.
- **Item por item** (regra MO16): dado público conferido linha a linha com a fonte oficial, porque troca entre dois itens não muda o total. `conferir_coordenadas.py` acha ponto fora do município, pela malha do IBGE.
- **Sem fonte externa** (regra FE8): `conferir_fontes.py` avisa que o modelo com todos os dados dentro do arquivo não aceita atualização agendada.
- **Teste do publicado** (regra FE10): passeio de todas as páginas, Dica com o mouse e Detalhe a partir de qualquer coluna da tabela (antes, só da primeira célula, e antes de ela carregar). Link com foto de capa é aberto sem ela.
- **Armadilhas de tela**: total que quebra em duas linhas, desenho atrás de números pequenos, subtítulo cortado e passeio que promete uma mudança que não acontece.

## 2.66.0 (30/12/2026)

O relatório no ar é usado como um leitor usaria: o que só aparecia depois de publicar passa a ser testado.

- **Teste do relatório publicado** (`testar_publicado.py`, regra FE10): clica no menu, abre a lista de cada filtro, aplica e limpa uma escolha, percorre o passeio e vai ao Detalhe pelo botão direito. Só aceita link de Publicar na Web; relatório da empresa continua sendo clicado pela pessoa.
- **"(Em branco)" nos filtros** (`conferir_relacoes.py --filtros`, regra MO13): uma consulta por campo de filtro conta os itens vazios, `--ler` traduz a resposta do motor, e a conferência avisa quando o corte em hoje vale para a dimensão e não para a tabela ligada a ela.
- **Menu e botões** (regras PA4 e PA7): o auditor acusa menu sem `showHiddenPages false`, orientação gravada em texto e botão Aplicar com a dica de Limpar.
- **Simulador e calculadora** (regra MO15): ao menos cinco casos refeitos por fora, com os extremos e uma escolha sem resposta. `conferir_relacoes.py --filtros` aponta as escolhas que mudam contas.
- **Armadilhas** (`references/armadilhas.md`): sintoma, causa e correção de erros do serviço, da edição por arquivo, da DAX e do mapa do Azure.

## 2.65.1 (29/12/2026)

Temas novos do Background Builder 1.045 na lista consultada sem conexão.

- **Esportes e Rio de Janeiro** (`ficha-json.md`): 121 temas em 22 grupos. Grupo Esportes com Futebol Masculino (chave `futebol`, a mesma de antes), Futebol Feminino, Corridas de Rua, Vôlei, Automobilismo e Jogos Esportivos; Rio de Janeiro em Cidades e Cultura.
- **Fim do aviso de desenho a caminho**: todos os temas já têm arte própria.
- **Símbolo oficial de evento**: só com autorização; o relatório se declara independente na Sobre.

## 2.65.0 (29/12/2026)

Os ícones do cartão longo passam a ser desenhados como as cenas.

- **Ícones coloridos** (`icones_cena.py`, regras VI5 e VI9): cerca de 180 desenhos e 12 selos, com contorno na cor escura do tema, formas pintadas e mancha de aquarela. As cores saem do `Tema.json`; o mesmo desenho não serve a dois indicadores. `icones.py` (uma cor) continua para relatórios no estilo de linha.
- **Valor longo** (regra VI5): ícone acima do valor, com o cartão em 240 de altura; o auditor aceita esse caso e o tamanho maior do ícone.
- **Cor neutra** só para o ícone de uma cor: o colorido não é lido como sinal de bom ou ruim.
- **Troca de ícones**: como registrar os novos e remover só os antigos sem uso.

## 2.64.0 (28/12/2026)

O que só aparece com o relatório no ar: a data de hoje, o período de abertura e o cartão que corta.

- **Data de hoje sem depender do fuso** (regra MO14): `conferir_fontes.py` acusa `DateTime.LocalNow` e `Date.From` sem `RemoveZone`, que no serviço contam o dia seguinte das 21h à meia-noite. O exemplo de `pasta-com-varios-arquivos.md`, que ensinava a forma errada, foi corrigido.
- **Pizza e rosca** (regra VI20): rótulo com categoria e percentual, legenda desligada; o auditor cobra.
- **Período de abertura** (regra VI21): último 1 ano até hoje, com exceções por assunto. Substitui "este ano a partir da última data"; relatório aprovado no padrão antigo não precisa mudar.
- **Eixo só com o mês em período que cruza dois anos** (regra VI21): o auditor pergunta e sugere Ano/Mês.
- **Cartão da data** (regra VI12): margem interna, tamanho 12 e centralização passam a ser conferidos mesmo quando a medida tem outro nome.
- **`Table.ReplaceValue`** (`padroes-m.md`): a coluna perde o tipo; declare de novo e confira o `dataType` no diff.
- **Fundos regerados** (`background-builder-automacao`): se um desenho aprovado mudaria, troque só a região necessária.
- **Correção pequena em relatório publicado** (`depois-de-publicar.md`): também passa pela auditoria e pela captura.
- **Exportador do Builder** (`exportar-colecao.cjs`): duas exportações ao mesmo tempo não disputam mais o mesmo arquivo temporário.

## 2.63.0 (28/12/2026)

A Sobre sem erro de posição, data só para quem atualiza e cores de países e continentes.

- **Tabela do dicionário no lugar certo, por script** (`posicionar_dicionario.py`, regra PA5): lê o cartão do fundo em uso e grava posição, tamanho, preenchimento e larguras; cria a tabela se faltar. O auditor usa a mesma conta e acusa colunas mais largas que a tabela (rolagem lateral). Antes, o texto, o auditor e o guia do Builder davam três posições diferentes.
- **Nada de remendo na Sobre** (regra PA3): caixa de texto por cima do Aviso Legal, da Fonte ou da Equipe agora é acusada; o texto se muda na Ficha do Builder.
- **Dados fixos** (regras PL6 e PA8): relatório histórico não leva a data da última atualização. O plano pergunta, a Ficha leva `dadosFixos` e o auditor acusa o cartão que sobrar.
- **Cores de países e continentes** (regra VI19): a cor vem da bandeira ou da associação que o leitor já tem, nunca da pele; uma cor, um significado no relatório.
- **"Feito com" na Sobre**: ferramentas, tempos medidos e convite, com as posições de cada peça.
- **Dicionário no idioma do relatório**: Texto, Número inteiro, Moeda, Data, em vez de Text, Integer, Currency, Date.

## 2.62.0 (28/12/2026)

O relatório continua de pé depois da entrega: atualiza, volta atrás e aceita ajuste sem a IA.

- **Relações antes das medidas** (`conferir_relacoes.py`, regra MO13): tipos diferentes, filtro nos dois sentidos, relação inativa sem uso, tabela solta e tabela marcada como removida na fonte. Grava as consultas que contam chaves sem par no motor.
- **Depois de publicar** (`conferir_fontes.py`, `references/depois-de-publicar.md`, regra FE8): acha caminho do computador, pasta de rede, servidor da empresa e OneDrive de uma pessoa; orienta gateway e agendamento; lista o que uma cópia sem dados ainda leva.
- **"Como mexer sem a IA"** (`folha_sem_ia.py`, regra FE9): Word curto com os nomes do próprio relatório para trocar cor, filtro e conta e atualizar os dados, avisando o que está desenhado em imagem.
- **Ponto de retorno por fase** (`criar-relatorio`, regra PL5): commit local ou cópia com data ao fim de cada fase, com uma aprovação só, no plano. Nunca envia para fora.
- **Empresa e TI** (`checar-ambiente/references/empresa-e-ti.md`): o que instala, que sites acessa, para onde vão os dados, texto pronto para pedir a liberação e o que fazer se a resposta for não.
- **Por que usar** (`docs/por-que-usar.md`): uma leitura para quem vai usar e outra para quem precisa aprovar, com o que reduz o risco, onde verificar no código e o que o plugin não faz.
- **README** começa pelo que o plugin faz e por quem responde pelo número.
- **Testes.** `autoteste_entrega.py`, no CI.

## 2.61.0 (28/12/2026)

Mais significado na tela: bandeiras prontas, cor que o leitor já conhece e comparações com fonte.

- **Bandeiras** (`powerbi-visuais/references/bandeiras.md`, `scripts/bandeiras.py`): países e territórios da ISO, estados, DF e 26 capitais já no plugin, com nomes em português, inglês e espanhol; países que não existem mais, Inglaterra, Escócia e País de Gales. O script gera os PNGs, a coluna de imagem pronta para o Power BI, as fontes e uma prévia, e lista o que não achou.
- **Municípios brasileiros**: índice dos 5.571 pelo código do IBGE, 3.916 com bandeira em domínio público ou CC0 no Wikimedia Commons (coleta de 28/12/2026). A imagem é baixada só quando pedida; nome repetido pede a UF.
- **Cor que carrega significado** (`tabelas-matrizes-e-cores-fixas.md`, regra VI19): valor que já tem cor para o leitor usa essa cor (cor do produto, maturação, medalha, coleta seletiva, tons de pele em cor ou raça), igual em todas as páginas. **O contexto decide:** Feminino em geral é magenta ou vermelho, e rosa quando o assunto é rosa (Outubro Rosa); antes o rosa era proibido.
- **Medidas para analogias** (`data-storytelling/references/medidas-para-analogias.md`, `scripts/analogias.py`): 68 medidas conhecidas (Maracanã, Morumbis, Rio a São Paulo, piscina olímpica, Itaipu e outras), com precisão e fonte, e um script que sugere a comparação para um número.
- **Testes.** `autoteste_bandeiras.py` e `autoteste_analogias.py`, sem rede, no CI.

## 2.60.0 (28/12/2026)

Guardar a versão entregue: relatórios prontos e publicados estavam sem nenhum commit da versão atual.

- **`conferir_guardado.py`**: diz se o projeto está no Git (só lê). Acusa arquivo sem commit, pasta sem repositório, repositório sem versão e projeto ignorado pela pasta mãe; lista o que o `.gitignore` deixa de fora. A auditoria de visuais termina com essa resposta em uma linha ("Guardado?").
- **`registro_projeto.py`**: escreve o `Registro do projeto.md` a partir dos arquivos (tabelas, medidas, páginas e link), preserva o texto escrito à mão e, com `--conferir`, acusa registro desatualizado.
- **`criar_esqueleto.py`** cria o `.gitignore` do projeto novo (cache com dados, `.zip`, registros e temporários); se já houver um, não mexe.
- **Régua de fechamento**: FE6 (registro em dia) e FE7 (versão guardada, com o sim da pessoa; sem Git, cópia com data).
- **`tmdl-pbir`**: antes de enviar ao GitHub, conferir o que será apagado lá.
- **Testes.** `autoteste_qa.py` (novos casos de Git, registro e `.gitignore`).

## 2.59.0 (27/12/2026)

Comando para desinstalar o que o plugin instalou.

- **`/data-analyst-advisor:desinstalar`** (Windows): mostra o que pode sair do computador, por que está na lista e o que se perde sem ele; remove item por item, só com o sim da pessoa, e deixa o plugin por último. Nunca apaga projetos nem relatórios.
- **Registro do que já existia:** antes da primeira instalação, `checar-ambiente` e `criar-relatorio` guardam no próprio computador a lista do que a pessoa já tinha e anotam o que o plugin instala. O que já existia aparece como "manter"; sem registro, tudo vira pergunta.
- **Testes.** `autoteste_desinstalar.ps1` (24 casos, no Windows PowerShell 5.1 e no 7).

## 2.58.0 (27/12/2026)

Temas do Background Builder 1.039.

- **Setenta e seis temas novos e grupos reorganizados** em `ficha-json.md`: 115 temas em 21 grupos, com indústria, varejo, saúde, seguros, educação, agronegócio, transporte, setor público, cultura, datas do ano e campanhas de conscientização.
- **Ilustração a caminho:** enquanto o desenho de um tema não chega ao site, os fundos saem com um kit neutro de cinco desenhos, sem pessoas, na cor do tema; a IA confere na página do tema e avisa antes de exportar.
- **Aviso para projeto antigo:** exportar de novo troca os desenhos e, em alguns temas, a cor de destaque; o texto diz quais e como manter a cor antiga (`customAccent`).

## 2.57.0 (26/12/2026)

Temas do Background Builder: os dois novos e o fim do tema trocado sem aviso.

- **Temas São Paulo e Carnaval de Rua** (`sao-paulo`, `carnaval-de-rua`), no grupo Cidades e Cultura, com o Builder 1.037 ou mais novo; os dois têm desenho próprio na página Detalhe.
- **`--listar-temas`** nos dois exportadores: a lista de temas vem do próprio Builder e não envelhece no plugin.
- **Tema inexistente ou não aplicado** passa a parar a exportação com a lista dos que existem; antes o Builder ignorava a chave e a coleção saía com outra arte. Se a lista não for encontrada na página, o exportador segue e avisa.
- **Testes.** `autoteste_exportadores.py` (+5 casos por exportador).

## 2.56.0 (26/12/2026)

Lições da padronização de um projeto de portfólio com fonte anual e tabela em níveis.

- **Matriz com níveis e cabeçalho desligado** (`auditar_visuais.py`, regra VI17): sem o cabeçalho, as setas e o garfo não aparecem e o passeio deixava de ensiná-los sem avisar.
- **`stackedBarChart` e `stackedColumnChart` não existem** (VI18): a auditoria acusa e diz o tipo certo (`barChart`, `columnChart`).
- **Calendário só por ano** (MO12): quando a fonte só tem um valor por ano, a auditoria pergunta o motivo em vez de exigir coluna de data, calendário aprimorado e colunas do Builder.
- **Passeio**: quando o cartão não cabe fora do quadro, nos passos de botões e de níveis ele fica à esquerda, para não cobrir os botões.
- **Manual técnico**: as peças ocultas do passeio saem da lista de visuais e viram uma frase; a tabela digitada não informa mais um número de linhas errado; a coluna "Oculta" não quebra.
- **`docs/como-usar-skills.md`**: instalação do Copilot CLI no Windows e os terminais que a documentação cita.
- **Testes.** `autoteste_qa.py` (+9), `autoteste_manual.py` (+2) e `autoteste_passeio.py` (+1).

## 2.55.0 (26/12/2026)

O passeio e o manual do usuário explicam direito o que acontece ao clicar em um gráfico (correção do autor, vista num projeto de portfólio).

- **Clique em um item**: antes dizia que "os outros quadros mostram só ele". Agora diz que o item se destaca e o resto fica esmaecido, também nos outros gráficos, e que cartões, tabelas e matrizes mostram só ele.
- **Cena** (imagem desenhada por medida): responde como um cartão, mas clicar nela não muda nada. O texto só fala disso quando a página tem cena.
- **Manual**: "Cliquei em um painel ilustrado e nada aconteceu?" entra em "Se algo parecer errado" quando o relatório tem cena.
- **Espanhol**: este passo do passeio ganhou texto próprio; os demais passos ainda saem em inglês.
- **Passeio já montado não muda sozinho**: ajuste a ficha e monte de novo.
- **Testes.** `autoteste_passeio.py` (+4) e `autoteste_manual.py` (+2).

## 2.54.0 (25/12/2026)

O farol do comparativo deixa de repetir o da data de atualização (pedido do autor, visto num projeto de portfólio).

- **Farol `(Δi)`**: de ✔️ ⚠️ ❗ para ▲ ⚊ ▼. A seta segue o sinal do número e a cor diz se é bom ou ruim. ✔️ ⚠️ ❗ ficam só na `Última Atualização`.
- **Menor é melhor**: a seta não muda, só a cor se inverte. Antes o sinal também se invertia.
- **Medida nova `(Δi Cor)`**: a cor do farol, igual à do número, com um ouro mais vivo no traço de estável.
- **Auditoria**: pergunta quando o `(Δi)` usa os sinais da data; num relatório novo (`--novo`) vira pendência. Relatório já aprovado pode ficar como está.
- **Regras**: VI16 no catálogo por fase; explicação, cores e sinais descartados em `comparativo-ano-anterior.md`.
- **Falta conferir**: o desenho do traço ⚊ em celular e navegador.
- **Testes.** `autoteste_qa.py` 334 casos (+4); os casos de medidas acompanham o farol novo.

## 2.53.0 (24/12/2026)

A auditoria acusa Detalhe e Dica que existem e o leitor não alcança (visto num projeto de portfólio: a auditoria dava zero pendências).

- **Detalhe sem entrada** (`auditar_visuais.py`): nenhum visual das páginas principais traz o campo que abre a página, então o botão direito não a oferece. Diz se o campo só aparece em outro Detalhe. Segmentação não conta; nível de hierarquia, parâmetro de campo e Detalhe aberto de outro relatório são reconhecidos.
- **Dica que nenhum visual usa**: a página existe e nada aponta para ela.
- **Dica escolhida e desligada** em tabela ou matriz: nelas a Dica nasce desligada e pede `show: true`; em gráfico basta a página de destino.
- **Relatórios antigos** podem ganhar pendências novas: são defeitos que já existiam.
- **Regras**: DD1 e DD6 no catálogo por fase; texto novo em `powerbi-detalhe-dica`.
- **Testes.** `autoteste_qa.py` 330 casos (+12).

## 2.52.0 (24/12/2026)

O passeio guiado ensina tudo a quem nunca usou o Power BI, em cada página (pedido do autor, visto num projeto de portfólio).

- **Passeio completo por página** (`tutorial-do-relatorio`): cada página de análise ensina todos os gestos que valem nela, na mesma ordem, em palavras de leigo. O que falta na página e existe em outra entra com o nome de onde ver. Limite de 12 passos.
- **Passos novos**: Detalhe pelo botão direito e árvore de decomposição. Os botões do cabeçalho deixam de depender do passo de níveis.
- **Geral ou desta página**: cada cartão tem um selo que diz onde o gesto vale, e o texto trata o quadro destacado como exemplo.
- **Ícones redesenhados**: maiores e com traço mais forte; "desfazer" e "estilo do mapa" foram refeitos. O manual do usuário usa os mesmos.
- **Correções**: Dica gravada só com a página de destino não era reconhecida; a seta atravessava o cartão quando ele não cabia fora do alvo; o contraste do selo "Passo i de n" era baixo.
- **Auditoria por página**: `auditar_visuais.py` pergunta por cada página de análise com filtros e sem passeio; antes, um passeio em qualquer página bastava.
- **Manual do usuário**: os assuntos dizem onde o gesto vale, a figura é apresentada como exemplo e há assunto para a árvore. Texto de manual antigo precisa ser revisto.
- **Testes.** `autoteste_passeio.py` 59 casos (+8) e `autoteste_manual.py` 118 (+1).

## 2.51.0 (24/12/2026)

O manual do usuário ensina a usar o relatório, e não só a ler os números (pedido do autor, montado num projeto de portfólio).

- **Capítulo "Como usar o relatório"** (`manual_navegar.py`, `manual-do-usuario.md`): um assunto por recurso que o relatório tem (filtro cruzado, níveis, botões do quadro, mapa do Azure, Dica e Detalhe, quadros que ignoram um filtro), com figura numerada, passo a passo, tabela de botões, Experimente e Se algo parecer errado.
- **Consulta rápida**: uma folha "Quero… / Faço assim".
- **Mesma leitura do passeio**: assuntos e ícones vêm de `passeio.py`, para o manual e o passeio não se contradizerem. `propor` passa a gravar o `tipo` de cada passo.
- **Conferidor**: reprova assunto sem exemplo, botão do relatório sem explicação e botão explicado que o relatório não mostra. Texto de manual antigo precisa ganhar as seções novas.
- **Word**: `[icone:nome]` vira imagem no texto, passos numerados e caixas de destaque (`docx_simples.py`).
- **Folhas mais limpas no manual do usuário**: a grade de edição do Desktop some das figuras (só os pontinhos; texto e gráfico ficam), cada assunto e cada página abrem folha, Dicas saem duas por folha e seções curtas ficam juntas.
- **Testes.** `autoteste_manual.py` 117 casos (+16).

## 2.50.0 (24/12/2026)

O passeio guiado explica todos os botões do cabeçalho do visual, com os ícones desenhados (visto num projeto de portfólio).

- **Detalhar por níveis** (`tutorial-do-relatorio`): além das setas e do garfo, explica a seta dupla e, na matriz, + e −.
- **Botões de ação**: passo novo, junto com o de drill, para funil, modo de foco e "…". Visual com o cabeçalho desligado não ganha nenhum dos dois.
- **Filtro cruzado**: passo novo na página com dois ou mais visuais que respondem uns aos outros (clique, Ctrl + clique, clicar de novo desfaz).
- **Botões do mapa do Azure**: passo novo com os botões que o autor deixou ligados (estilo, zoom, inclinar, girar e seleção por área).
- **Legenda com ícones**: o passo aceita `legenda` (ícone e texto por linha). Os botões reais só aparecem com o mouse sobre o visual, e o passeio cobre a página; por isso o cartão os desenha. O texto entra também no texto alternativo.
- **Passeio sem boas-vindas**: página que não é a de entrada pode ter passeio próprio, a partir de um passo, sem repetir filtros, menu e filtro cruzado. O limite passa de 8 para 10 passos.
- **Lado do cartão**: `propor` escolhe o lado que não cobre o alvo, com a opção nova `esquerda`. Antes o cartão caía sobre o visual da altura da página.
- **Testes.** `autoteste_passeio.py` 51 casos (+15).

## 2.49.0 (24/12/2026)

Visual que ignora um filtro avisa o leitor, o Aviso Legal próprio ganha método de escrita e o passeio explica interação editada e botões de drill (visto num projeto de portfólio, com o Desktop de dezembro de 2026).

- **Dica de ajuda no cabeçalho** (`cartoes-e-titulos.md`): todo visual com interação editada leva o ícone de ajuda com o texto "não é filtrado por ...". `auditar_visuais.py` **reprova** o visual que ignora uma **segmentação** sem a dica e **pergunta** quando ignora **outro visual**. Propriedades gravadas: `visualHeader.show`, `showTooltipButton` e `visualHeaderTooltip.text`.
- **Aviso Legal próprio em três parágrafos** (`ficha-json.md`): estrutura do padrão (finalidade e confiabilidade; valores não oficiais, primeira frase em negrito; validação e responsabilidade), adaptação a dados fictícios, públicos ou reais e um modelo. A auditoria reprova texto próprio com outro número de parágrafos ou sem o negrito. A `criar-relatorio` aponta para o método.
- **Passeio guiado** (`tutorial-do-relatorio`): `propor` sugere o passo "Visuais que não mudam com o filtro" (interação editada) e o passo "Detalhar por níveis" (matriz ou gráfico com mais de um campo no mesmo eixo, linha ou coluna, com os botões de drill; com níveis na linha e na coluna ao mesmo tempo, o texto explica o seletor Linha/Coluna). Pode passar de 5 passos.
- **Título e subtítulo da cena seguem o tema** (`cena-composta.md`, `cena.py`): fonte, tamanho e cor são os do título e do subtítulo do gráfico, lidos do tema. `Tema` ganha `fonte`, `titulo_px`, `subtitulo_px`, `cor_titulo` e `cor_subtitulo` (padrão 20 e 16 px, `#242424` e `#616161`, medidos num gráfico do Desktop de dezembro de 2026), `tipografia_do_tema` e `--tipografia-do-tema <Tema.json> --base <Fluent2.json>` leem do tema, e a linha de base acompanha o tamanho.
- **Título automático com nome técnico** (`cartoes-e-titulos.md`): a auditoria pergunta por "Cód." e por Latitude e Longitude fora do mapa com título à mão.
- **Aviso sobre o salvamento do Desktop**: ao salvar, ele pode reordenar medidas, renomear arquivos do modelo e mexer na câmera do mapa; confira o `git diff`.
- **Catálogo e testes.** Regras VI2, VI8 e FU5 atualizadas; `autoteste_qa.py` 317 casos (+9), `autoteste_passeio.py` 36 (+6), `autoteste_cena.py` 178 (+7).

## 2.48.0 (23/12/2026)

A cena SVG cabe em espaços menores que 728 × 360, e as regras de título da cena, do mapa e do eixo abreviado entram por escrito (visto num relatório feito no Codex).

- **Cena menor.** `cena.py` aceita de 464 × 264 até 1920 × 1080 (`"largura"` e `"altura"`). Abaixo de 728 × 360 o quadro base é reduzido (escala de 0,62 a 1) na proporção do espaço; título e subtítulo continuam em 20 e 16 px, em (17, 36) e (17, 60). O autoteste confere título e subtítulo em todos os tamanhos.
- **Título da cena = título do gráfico** (`cena-composta.md`). A manchete é conteúdo (até 32 px), nunca título, e a linha em maiúsculas acima do título não se usa; título que não começa em x=17 quebra o alinhamento.
- **Mapa com latitude e longitude** (`cartoes-e-titulos.md`): os campos ficam, e o título e o subtítulo são escritos à mão, sem latitude e longitude (única exceção ao título automático).
- **Eixo de mês ou dia da semana**: abreviado e renomeado no visual ("Mês", "Dia da Semana") (`cartoes-e-titulos.md`, `bi-nomenclatura`).
- **Ano corrente incompleto** (`comparativo-ano-anterior.md`): `SAMEPERIODLASTYEAR` devolve o último ano completo; use `EDATE` e `TREATAS`, e confira o 29/02.
- **Ranking agrupado por nome** (`powerbi-detalhe-dica`): a chave entra no agrupamento, senão nomes repetidos ficam sem posição.

## 2.47.0 (23/12/2026)

A auditoria passa a pegar o que a revisão de um relatório apontava à mão: visuais de um par com tamanho diferente, linhas na ordem errada e cartão largo sem título.

- **Pares.** `auditar_visuais.py` pergunta (`[decidir] visuais vizinhos com tamanho diferente`) quando visuais lado a lado têm alturas diferentes, ou empilhados têm larguras diferentes, por mais de 8 e até 80 px. Cartões, KPI e gráfico largo sobre dois menores não contam.
- **Linhas abaixo do cartão largo.** Reprova a linha de cima mais alta que a de baixo (o padrão é 368 e 376, ou 328 e 336).
- **Cartão largo sem título.** Reprova; com o título, valem as checagens de recuo, fundo, borda e vão que já existiam.
- **Cena.** `checar_svg.py` reprova (`tamanho-cena`) o visual `image` com tamanho diferente do `<svg>` da medida.
- **Catálogo e testes.** Regras PA14, VI15 e SV4; `autoteste_qa.py` 308 casos (+11).

## 2.46.0 (23/12/2026)

A cena SVG ganha o tamanho do espaço que ocupa, para formar par com o gráfico ao lado.

- **`cena.py`.** Cada cena aceita `largura` (728 a 1920) e `altura` (360 a 1080), padrão 728 × 360. A largura extra estende o fundo e deixa o desenho à direita; a altura extra se reparte entre céu e chão, e o texto desce junto. Antes a cena saía sempre 728 × 360 e, em espaço maior, ficava menor que os gráficos vizinhos.
- **Regra.** `cena-composta.md`: cena é visual como os outros e tem a mesma largura e altura do visual com que forma par.
- **Testes.** `autoteste_cena.py` ganha os casos de tamanho (SVG com o tamanho pedido, limite do DAX, recusa de tamanho fora da faixa, JSON e globais intactos).

## 2.45.1 (23/12/2026)

O passeio guiado passa a entrar sozinho no caminho do plugin, em vez de depender do pedido da pessoa.

- **Relatório novo.** A `criar-relatorio` põe o passeio **no plano** (linha nova, regra PL4) como padrão quando há barra de filtros, a pessoa pode recusar, e a fase 4b monta o passeio depois do portão das páginas.
- **Relatório existente.** `auditar_visuais.py` pergunta (`[decidir] relatório com filtros e sem passeio guiado`) quando uma página de análise tem 2 ou mais filtros e o relatório não tem as imagens do passeio. O fechamento passa a ter a regra FE5 (passeio montado e visto, ou recusa registrada).
- **Testes.** `autoteste_qa.py` 297 casos (+3); `autoteste_passeio.py` 30 casos (+2).

## 2.45.0 (23/12/2026)

Passeio guiado em relatório, a partir do estudo de um exemplo público de tour em Power BI e de um protótipo conferido no Desktop 2.161.

- **Skill `tutorial-do-relatorio`.** `scripts/passeio.py`: `propor` lê a página e sugere os passos (boas-vindas, filtros, menu, Dica ao passar o mouse); `montar` desenha uma imagem 1920×1080 por passo (fundo escurecido, alvo em destaque, cartão e botões no estilo do Builder: Poppins, borda 1,5, raio 8, ícones de linha, sublinhado ondulado), grava os botões de ação transparentes, o botão de entrada "Como usar" e os favoritos; `ver` faz uma cópia com um passo à mostra para a captura (que não clica em favorito). Idempotente, em português, inglês e espanhol.
- **Favorito só do passeio.** `targetVisualNames` com os visuais do passeio e `suppressData`: o filtro que o leitor escolheu não muda ao navegar. O passeio não usa grupo: um grupo de tela cheia com filhos escondidos deixou uma película branca sobre a página, e o grupo não aceita `visualContainerObjects`.
- **Auditoria: botão que aponta para favorito inexistente.** `auditar_visuais.py` acusa botão de ação do tipo Bookmark cujo favorito não existe (o RESET do exemplo estudado estava assim). Regra PA7 do catálogo.
- **Pillow na lista de instalações aceitas pelo gancho** (`python -m pip install pillow`), usado só pelo passeio; o `passeio.py` avisa e usa Segoe UI se a Poppins (fonte do Builder) não estiver instalada.
- **Testes.** `autoteste_passeio.py` (28 casos: ficha, imagens, favoritos, ligações, idempotência, cópia de visualização, auditoria); +2 casos em `autoteste_qa.py` (294); +1 em `autoteste_porta.py`.

## 2.44.0 (22/12/2026)

Quatro lições da devolutiva do ensaio do projeto 09 (RFM por período): tabela calculada que não reage ao período, método de foto por período, abertura sem dados e dependência circular.

- **Segmentação de data sem efeito.** Referência nova `powerbi-boas-praticas/references/tabela-calculada-e-periodo.md` (três saídas e o padrão RFM por ano: foto no fim de cada ano, medidas de fluxo e de estoque, sem relação com o calendário). A auditoria pergunta `[decidir] segmentação de data sem efeito` quando a página tem segmentação de data e um visual só com colunas de tabela calculada sem caminho até o calendário (e sem `NoFilter`). Regra VI14.
- **Tabela calculada abre sem dados.** `CALENDAR`/`GENERATESERIES` com `MIN`/`MAX` da fato sem `COALESCE` quebram a abertura de projeto sem dados ("os argumentos na função GenerateSeries não podem ficar em branco"). `checar_medidas.py` acusa; a regra 1.6 e a skill `calendario-inteligencia-tempo` dizem como escrever. Regra MO11.
- **Tabela calculada que lê medida que lê a própria tabela** é dependência circular. `checar_medidas.py` acusa (`Tabela <- [medida]`); `tmdl-pbir` e a referência nova explicam a saída (só colunas cruas da fato na expressão).
- **Plano.** A `criar-relatorio` pede, quando há perfil por período (RFM, curva ABC, coorte), decidir no plano se ele acompanha a segmentação de data.
- **Termo.** "Seletor de data" também aparece como "Seletor de Data" e "segmentação de data relativa" em `segmentacoes-padrao.md` (a busca com outra caixa não achava a regra).

## 2.43.0 (22/12/2026)

Seis lições da segunda rodada do ensaio do Copilot CLI (projeto 06, já na 2.42.0).

- **Botão de ação com modelo e checagem.** Modelos novos `botao-voltar.json` e `botao-limpar-filtros.json` (partidos de botões salvos pelo Desktop). A auditoria acusa chave de raiz do `visual.json` (`howCreated`, `name`, `position`, `filterConfig`, `parentGroupName`) gravada dentro de `visual`: o Desktop recusa com "propriedade adicional". Regra VI13.
- **Captura: `-Filtro` por tipo da coluna.** O valor era sempre texto, e filtro em coluna inteira (ano) era ignorado sem aviso. Agora lê o tipo no modelo (texto, inteiro `2026L`, decimal, lógico, data), recusa valor que não é do tipo e avisa quando não acha a coluna.
- **Cenas: `formatString: @`.** O `cena.py` gerava as medidas Cena e Leitura sem ele, e o `checar_medidas.py` do próprio plugin as acusava.
- **Parser TMDL: tabela dividida em dois arquivos é uma tabela só.** O `parse_model` devolvia uma entrada por arquivo, e o `conferir_dicionario.py` acusava descrição diferente e perdia medidas.
- **Fechamento refaz as checagens de modelo (FE4).** Recibo de Modelo envelhece quando medidas de cena ou colunas entram depois; a régua de fechamento passa a exigir `checar_medidas.py` e `conferir_dicionario.py` de novo.
- **Leitura dos dados: datas futuras (PL3).** A `criar-relatorio` conta, por status, os registros da fato com data posterior a hoje e leva a pergunta ao plano, em vez de descobrir no fechamento.

## 2.42.0 (22/12/2026)

Três lições da devolutiva do ensaio do Copilot CLI (projeto 06, Logística Urbana).

- **Captura: o aviso de atualização mostra a causa.** `capturar_relatorio.ps1` descartava a resposta do motor e sempre dizia "fonte indisponível? (precisa do módulo SqlServer)". Agora separa "o módulo não carregou" de "o motor recusou", traz o texto do erro e a tabela que falhou (ou "erro do modelo inteiro"). Verificado no Desktop com o projeto do ensaio.
- **Captura sem atualização não parece sucesso.** Termina com código 3 e grava `SEM-DADOS.txt` na pasta das imagens: o layout foi visto, os números não foram conferidos. Skill `bi-qa-documentacao` atualizada.
- **Dicionário: `conferir_dicionario.py` reprova zlib e gzip.** O Python lê os três formatos, mas o Power Query (`Compression.Deflate`) só lê deflate puro; a conferência passava e o refresh dava `DataFormat.Error`. Doc `dicionario-de-dados.md` ajustada.

## 2.41.1 (22/12/2026)

- **Correção:** a pergunta "medida Última Atualização diferente da do Builder" acusava a própria medida oficial do Builder, que delega o dia da semana à medida `[Formato de Data]` do calendário. Agora `[Formato de Data]` conta como o dia da semana. Teste novo com a fórmula oficial.

## 2.41.0 (22/12/2026)

Aviso Legal da página Sobre (layout da Builder 1.035 e campo `avisoLegal` da 1.036) entra no caminho da `criar-relatorio`.

- **`criar-relatorio`:** o plano ganha a linha "Aviso Legal": proponha texto próprio quando os dados forem fictícios, públicos ou de cliente, ou o padrão não combinar; o texto é da pessoa. Na fase dos fundos, grave `avisoLegal` na ficha, confira `versaoBuilder` e abra o PNG da Sobre para ver que coube nas 6 linhas.
- **Auditoria:** acusa `avisoLegal` da Ficha com mais de 1200 caracteres ou com `**` sem par; pergunta [decidir] quando o projeto fala em dados fictícios (arquivos `.md` da pasta) e a Ficha não tem aviso próprio que diga isso.
- Docs: `ficha-json.md` (quando propor), `pagina-inicial-e-sobre.md` (aviso na linha inteira, até 6 linhas, o que mudou no layout da Sobre), `background-builder-automacao`.
- Catálogo: regra FU5. Teste: `testar_licoes_2410`.

## 2.40.0 (22/12/2026)

Lições da devolutiva do Codex no 16 Super RH (2.39.0).

- **JSON com BOM:** `auditar_visuais.py` acusa o arquivo com a assinatura UTF-8 (o Desktop recusa abrir; a leitura tolerante da auditoria escondia). O teste antigo que aceitava BOM agora espera a pendência.
- **`Última Atualização`:** além de `UTCNOW`, a auditoria pergunta [decidir] quando faltam os três estados (✔️ hoje, ⚠️ ontem, ❗ mais antigo), a faixa de ontem ou o dia da semana. `background-builder.md` item 7 explica e manda testar hoje, ontem e anteontem.
- **Cartão de atualização cortava o ano** (reproduzido e medido no Desktop, 160×32, fonte 12: "ter 22/12/20…"): o molde `cartao-atualizacao.json` agora zera as margens internas da própria medida e põe a fonte 12 no seletor da medida, e o ano aparece inteiro; a auditoria pergunta [decidir] quando as margens da medida não estão em 0. O cartão tem de estar **centralizado nos dois sentidos**: a auditoria passa a exigir 8 embaixo (0 deixa o texto 3,3 px abaixo do centro, 4 deixa 2 px, 8 deixa −0,7 px), valor `center` e layout `middle`; antes aceitava 0, 4 e 8.
- **Calendário do Builder:** com a tabela `Atualização` do Builder no modelo, a auditoria pergunta [decidir] quando o calendário não tem as colunas do mapa. `calendario-inteligencia-tempo`: marcar como data não prova a adesão; cuidado com meses vazios no divisor de médias.
- **Encerramento (`porta.py`):** projetos de mesmo nome em pastas diferentes aparecem pelo caminho relativo, com aviso de que a captura vale só para a pasta capturada.
- **`background-builder-automacao`:** confira o Playwright pelo mesmo caminho do exportador escolhido antes de propor instalação.
- Catálogo: regras MO10, PA13, VI12 e FE3. Testes: `testar_licoes_2400` (QA) e `testar_homonimos` (porta).

## 2.39.0 (22/12/2026)

Lições das devolutivas de 22/12 (Codex no 06 Logística Urbana, Claude Code no 08 Projetos, ambos na 2.38.0).

- **Cena SVG com borda ligada** (decisão do autor, confirmada nos dois ensaios): `cena-composta.md` e `svg-html-dax.md` mandavam desligar fundo e borda do contêiner; agora o SVG é transparente e a moldura é do contêiner. `auditar_visuais.py` acusa a cena (imagem por medida de 400 px ou mais) com a borda desligada e pergunta [decidir] quando o fundo está desligado.
- **`Última Atualização`:** a auditoria confere a fórmula (status com `UTCNOW`), não só o nome da medida. `background-builder.md` diz o que fazer quando o calendário não tem as medidas de formato e idioma.
- **Segmentação de data:** acusa `DateSpan` em data literal (o seletor mostra "Este ano" e filtra outro ano); o intervalo fixo (`>=` e `<`) é aceito com pergunta [decidir]. `segmentacoes-padrao.md` ganhou a âncora com datas futuras no calendário.
- **Farol em emoji** em tabela ou matriz sem coluna centralizada passa a ser acusado.
- **Rodapé da Dica:** a auditoria compara o texto e as ênfases (🔍, itálico, negrito) com o padrão.
- **Calendário:** o alerta de calendário clássico pede o registro do teste ou do motivo; `tmdl-calendario.md` traz a semana do mês que atravessa meses (validada no Desktop).
- `cartoes-e-titulos.md`: ao mudar a lógica de um indicador, refaça as referências do mesmo cartão.
- Catálogo `regras-por-fase.json`: PA11, PA12, VI10, VI11, DD5 e SV3.

## 2.38.0 (21/12/2026)

- Nova skill `powerbi-seguranca-rls` (1.0.0): quando RLS é a resposta (e quando modelos separados, OLS ou tabela de resumo servem melhor), regras de papel, padrões de regra (estático, dinâmico por tabela de mapeamento, gerente vê tudo, perfis, hierarquia com `PATH`, vários cargos, totais fora do RLS, Analysis Services), papéis em TMDL e como testar. Os padrões marcados "testado no motor" foram rodados no Power BI Desktop.
- `bi-qa-documentacao/scripts/checar_rls.py`: confere os papéis (liberam tudo, terminam em `TRUE ()`, `USERNAME()`, tabela de mapeamento sem `FALSE ()`, e-mail escrito na regra, `LOOKUPVALUE`/`PATHCONTAINS` em DirectQuery, filtro de segurança nos dois sentidos).
- `bi-qa-documentacao/scripts/validar_tmdl.ps1`: lê a pasta TMDL com o leitor oficial da Microsoft e mostra o erro. O Desktop abre o projeto vazio, sem avisar, quando o TMDL é inválido.
- `consulta_motor.ps1`: aceita `-- roles: Papel` no início de cada consulta para rodar com o papel, não derruba as outras consultas quando uma falha, e resolve caminho relativo do `.pbip` (antes dava `UriFormatException`).

## 2.37.1 (21/12/2026)

- `auditar_visuais.py`: a tabela do dicionário é reconhecida pela página Sobre mesmo com outro nome de tabela, e o nome fora do padrão vira pendência. Antes ficava fora da conferência.
- Exportadores do Background Builder: campo `avisos` na saída quando a Fonte de Dados não cabe nas 3 linhas do cartão. O site corta sem avisar (medido na 1.036). A conta de caracteres por linha é uma estimativa.
- Início de sessão: com mais de um `.pbip` na pasta, o plugin pede para confirmar qual alterar.
- `bi-qa-documentacao/references/conferir-rls.md`: como conferir relatório com RLS.
- `dashboard-layout` e `background-builder-automacao`: a tabela do dicionário não se posiciona pelo slot `dictionaryTable`.

## 2.37.0 (19/12/2026)

- Kit de arte: `cena.py` monta cenas em camadas (céu, cidade, lugar, sujeito que responde ao dado, texto à esquerda), compila para medida DAX com leitura em texto e gera a folha de prévia.
- Cinco sujeitos prontos (caminhão, caixas, moedas, encomenda, prédios) com as cores do tema do relatório.
- `icones.py`: 16 ícones de linha num só traço e cor, PNG transparente de 96 px.
- `criar-relatorio` e `powerbi-visuais` passam a começar a arte pelo kit (`references/cena-composta.md`).

## 2.36.0 (19/12/2026)

Lições do ensaio do 06 Logística com o Codex CLI (bom resultado) e o GitHub Copilot CLI (relatório sem fundos e sem dados).

- `auditar_visuais.py`: **fundo de página não registrado** no `report.json` (o relatório do Copilot abria sem nenhum fundo e a auditoria dizia zero pendências); cartão no nicho de atualização com outra medida de data; indicadores divididos em cartões largos; calendário clássico em modelo 1702+ sem tentar o aprimorado; e `--novo`, em que o que é padrão vira pendência em vez de pergunta.
- Corrigido alarme falso: consulta M com aspas era acusada de "parâmetro sem meta".
- `criar_esqueleto.py --aplicar-fundos`: registra e liga os fundos num projeto já criado (o Builder exporta depois do esqueleto).
- Fundo da Dica segue a regra de nomes do Builder (conferida no código dele): com uma Dica só o arquivo não leva o tamanho e a página assume a medida do PNG; com duas ou mais, cada uma leva "(LxA)". A auditoria acusa PNG de tamanho diferente da página.
- `criar-relatorio`: uma aprovação só (plano com identidade, créditos e instalações), prévia das cenas, um cartão de Grandes Números, e o que fazer quando o Desktop repete o erro ou a tela vem vazia.
- `capturar_relatorio.ps1`: avisa quando o projeto não tem dados e espera a tela mudar ao trocar de página.

## 2.35.0 (17/12/2026)

Lições da devolutiva do 06 Logística (montado pelo GitHub Copilot CLI): o projeto não abriu no Desktop quatro vezes seguidas porque os arquivos de metadados foram escritos de memória.

- **`criar_esqueleto.py` (novo, em `criar-relatorio`)**: cria `.pbip`, modelo (`definition.pbism`, parâmetro, cultura), relatório (`version.json`, `report.json`, `pages.json` com abertura) e as páginas Início, Sobre, Detalhe (com `pageBinding`) e Dica, no formato que o Desktop 2.161 salvou. O esqueleto gerado foi aberto no Desktop com as seis páginas, e achou na hora um erro meu (`contentType: json` na cultura). Não sobrescreve projeto existente.
- `auditar_visuais.py`: modelo sem `definition.pbism`, parâmetro sem `meta [...]`, cultura sem `contentType: json`, e `page.json` do Detalhe fora do esquema (`pageBinding` sem `name`, `boundFilter` errado, `expression` no filtro). Nenhum alarme falso nos relatórios do portfólio.
- `criar-relatorio` manda criar o esqueleto pelo script e abrir no Desktop em seguida; catálogo ganha a regra DD4 e amplia a FU3; `tmdl-pbir`, `powerbi-detalhe-dica` e `checagens-adicionais` (itens 56 e 57) documentam o formato. 220 casos no `autoteste_qa.py`.
- `resumo_sessao.py` lê também o registro do GitHub Copilot CLI (eventos `skill.invoked`).

## 2.34.1 (17/12/2026)

Lições da devolutiva do 07 Compras (montado pelo Codex CLI com a 2.34.0) e da pergunta "como fazer o pedido simples bastar".

- `auditar_visuais.py`: projeto que o Desktop recusaria abrir (`.pbip`, `version.json`, `reportVersionAtImport` sem `visual`, `report` e `page`), `pages.json` sem `landingPageName`, tabela de datas sem `dataCategory: Time` ou sem `isKey`, e página de análise sem cena SVG por medida (pergunta). Nos relatórios do portfólio só achou casos reais (08, 09 e 10 sem abertura explícita; 11, 13 e 21 com tabela de datas sem marcação).
- `criar-relatorio`: "não improvise" como regra da própria skill; ícone próprio por indicador e uma cena por página de análise entram no plano e na entrega; **recibo por fase** (`regua.py --recibo`): uma linha por regra dizendo como foi conferida, e a fase não termina sem ele; abrir o projeto no Desktop logo depois do esqueleto.
- Catálogo `regras-por-fase.json`: regras FU3, PA9, VI9 e SV2 novas e ajustes em MO2, PA5 e VI4. 210 casos no `autoteste_qa.py`.
- `devolutiva`: serve a qualquer assistente (Claude Code, Codex CLI, GitHub Copilot CLI e outros): registra o assistente e como o plugin foi carregado; seção "Como a montagem seguiu o plugin" (primeiro resultado da auditoria, rodadas de correção); tabela de retoques pedidos pela pessoa; "já coberto" só com prova, e o `checar_devolutiva.py` acusa arquivo ou referência citados que não existem; novo `resumo_sessao.py` conta, sem copiar conteúdo, a ordem em que skills foram lidas e scripts executados.
- `hooks/regras.md`: "não improvise" e a regra de ícone e cena, sem passar das 40 linhas.
- `tmdl-pbir` e `checagens-adicionais`: os arquivos de metadados do projeto e os itens 52 a 55.

## 2.34.0 (17/12/2026)

Nova skill `criar-relatorio`: o pedido simples "estude os dados desta pasta e crie um relatório" passa a seguir um caminho com plano aprovado, e cada fase do trabalho começa lendo o que a revisão final vai cobrar.

- `criar-relatorio`: lê os dados (pasta, banco, SharePoint ou outra fonte, pedindo à pessoa o que faltar), propõe o plano e **espera o ok**; monta por fases (modelo, fundos do Builder, páginas e visuais, Detalhe e Dica) com a régua da fase antes e auditoria, captura e conferência de totais depois. Funciona sem relatório existente e diz em qual assistente roda (Claude Code ou Codex). `scripts/regua.py` mostra as regras de cada fase.
- `bi-qa-documentacao/references/regras-por-fase.json`: catálogo do que a revisão cobra, por fase. O `autoteste_qa.py` falha se o auditor emitir uma mensagem que nenhuma regra conhece (ou se uma regra citar mensagem que não existe mais), então a régua não envelhece. 187 casos.
- `hooks/regras.md`: a linha "criar relatório" abre primeiro a `criar-relatorio`.
- Ainda não existe gerador automático do esqueleto do projeto: a skill manda criar a estrutura pelo que `tmdl-pbir` descreve e abrir no Desktop.

## 2.33.6 (17/12/2026)

- SQL Server: a regra "nunca instale nem ofereça instalar" foi revogada por decisão do autor. O erro que ela tentava evitar era instalar uma **versão anterior à última**, não instalar. Agora: só se for preciso e se o banco do relatório não servir, depois de levantar o ambiente, com o sim da pessoa e na **versão mais nova entre as estáveis e compatíveis**, confirmada em fonte oficial da Microsoft na hora. `hooks/regras.md`, `autoteste_porta.py`, `conferir-numeros-na-fonte.md` e o pedido-padrão de `evals` (agora `sql-server-checa-antes-de-instalar`).

## 2.33.5 (17/12/2026)

- `checar-ambiente`: passa a saber em qual assistente roda (Claude Code, Codex ou outro). No Codex, o aviso de privacidade deixa de mandar usar o `/privacy-settings` e de ler o registro do Claude Code, que não existem lá, e manda conferir na conta usada para entrar. O Codex aberto de dentro do Claude Code é reconhecido como Codex.

## 2.33.4 (17/12/2026)

Três lições da devolutiva do 01 Performance Comercial (17/12).

- `checar_svg.py`: `UNICHAR(37)` passa a contar como `%`. O `%` montado em tempo de execução não era visto e o desenho saía quase todo preto no Desktop; `UNICHAR(37) & "25"` é o escape aceito.
- `auditar_visuais.py`: nova pergunta [decidir] para visuais vizinhos com vão diferente de 16 px (grade de 8 certa com 8 ou 24 px entre os blocos). Ignora cabeçalho, segmentações, botões, caixas de texto, Dica e Início/Sobre; só olha pares sem outro visual entre eles. `autoteste_qa.py` com 181 casos.
- `svg-html-dax` (armadilha 3b), `imagens-e-icones`, `dashboard-layout` e `checagens-adicionais` (itens 50 e 51): fundo opaco no SVG encobre a moldura do visual de imagem; moldura é do contêiner, cena clara com base transparente; como medir o vão.

## 2.33.3 (16/12/2026)

- `checar-ambiente`: acha o Playwright instalado no ambiente virtual `%USERPROFILE%\.bb-automacao\venv`. Antes dizia "não encontrado" a quem já tinha instalado.
- `background-builder-automacao`: essa pasta passa a ser o lugar padrão do ambiente em Python, em vez de uma pasta temporária.

## 2.33.2 (16/12/2026)

- `checar-ambiente`: aviso de privacidade. Mostra se o uso das conversas para treinar os modelos aparece ligado ou desligado e orienta a conferir em `/privacy-settings`. A leitura usa um campo interno do Claude Code, sem documentação **[a confirmar]**: conferido em uma máquina, com a opção desligada; sem o campo, diz que não deu para ler. Não entra no resultado geral do semáforo.

## 2.33.1 (16/12/2026)

- `capturar_relatorio.ps1`: escala de tela lida por monitor. Com monitores em escalas diferentes (125% e 100%), o PNG saía sem o topo e a esquerda; conferido em 9 páginas. Novo aviso quando o relatório não cabe na janela **[a confirmar]**: o aviso não foi disparado em teste.
- `auditar_visuais.py`: roda o `checar_svg.py` nas medidas do modelo; acusa cartão com título sem recuo, fundo, borda ou `cellPadding 16`; e pergunta sobre cores repetidas no tema (172 casos no autoteste).
- `powerbi-visuais`: modelo `cartao-grandes-numeros.json`; desenho SVG todo preto aponta para `%` cru.
- `background-builder-automacao`: perguntar pelo logotipo, pela cor da marca e pelo crédito antes de exportar, e antes de reaproveitar Ficha vizinha; filtro de uma página só também vai no painel.
- `bi-qa-documentacao`: conferir a contagem antes de dizer "nenhum" ou "todos".

## 2.33.0 (16/12/2026)

- Skill nova `checar-ambiente` (só por comando, `/data-analyst-advisor:checar-ambiente`): semáforo do Windows para Python, Git, Power BI Desktop, Git Bash, módulo SqlServer, Tabular Editor 2, DAX Studio, Node, Playwright, navegador e execução de scripts. Vermelho só para o que impede o uso básico. Só lê; não chama o `winget`. `autoteste_ambiente.ps1` com 23 casos.
- Hooks: todos ganham `onFailure: continue`. Pela documentação de hooks do Claude Code, sem Git Bash um `PreToolUse` que falha pode bloquear a ferramenta, o que atingiria um computador sem Python. Precaução: o bloqueio não foi reproduzido `[a confirmar]`.
- Aviso de Python ausente: passa a rodar no PowerShell, sem shell intermediário. O anterior, em bash, disparava por engano quando o hook caía no PowerShell. Agora distingue Python ausente de Python escondido pelo atalho da Microsoft Store (`py -3` funciona) e, nesse caso, não manda instalar.
- CI: os autotestes em Python, o do teste de medidas e o da checagem rodam no Windows. `autoteste_qa.py` deixa de quebrar em console cp1252 e de falhar com o Power BI Desktop aberto (162 casos); `ler_xml.py` escreve em UTF-8.
- README guarda só as 5 versões mais recentes em "Novidades", e o CI confere o limite.

## 2.32.19 (15/12/2026)

- `auditar_visuais.py`: o topo esperado do dicionário da Sobre passa a vir do cartão do fundo (`layout.json` cujo PNG da Sobre é o registrado no relatório, cartão + 80). Antes comparava com 656 fixo e perguntava à toa nos fundos com cartão em 512, onde o certo é 592. Sem `layout.json`, segue como antes. `autoteste_qa.py` com 160 casos.

## 2.32.18 (15/12/2026)

- Cartão de "Última Atualização": o preenchimento do contêiner embaixo passa a **8** (antes 4), que centraliza o texto na altura, e o modelo `cartao-atualizacao.json` passa a usar fonte 12, como a referência já pedia (10 só se o texto sair cortado).
- `auditar_visuais.py`: aceita 8 embaixo, além de 0 e 4. `autoteste_qa.py` com 157 casos.

## 2.32.17 (15/12/2026)

- `aplicar_tema_base.py`: o nome do tema registrado perde acentos (antes mantinha "á", "õ" e o Publicar e o Salvar como .pbix falhavam); tema já registrado com acento é renomeado, com ou sem `--tema`, e o arquivo antigo é apagado.
- `auditar_visuais.py`: nova pendência para arquivo com acento no nome em `StaticResources` (item 46 das checagens adicionais). `autoteste_qa.py` com 155 casos.
- `dashboard-layout`: montar pela `freeArea`, não pelos slots `suggested`; KPIs em um cartão de Grandes Números; campos do `layout.json` que faltavam e o que a conferência em pixels do Builder cobre.
- `background-builder-automacao`: campo `avisoLegal` (Builder 1.036), gravado só quando a pessoa pedir.

## 2.32.16 (15/12/2026)

Lições da devolutiva do 21 Inventário de Emissões (15/12, continuação), conferidas no Desktop 2.161.

- `auditar_visuais.py`: a regra "tabela ou matriz sem botões de ação" foi invertida. Os botões de ação (Filtrar, ordenar, foco) ficam **ligados** em tabelas, matrizes e gráficos de análise e a auditoria só exige que fiquem **desligados na tabela do dicionário** da Sobre. Novas pendências: dicionário com fundo ou borda do contêiner ou sem preenchimento 8 nos quatro lados, e caixa de texto com `horizontalTextAlignment` fora de `left`, `center`, `right`, `justify` (o Desktop ignora `Center`). `autoteste_qa.py` com 150 casos.
- `powerbi-visuais/SKILL.md`, `tmdl-pbir/references/edicao-por-script-e-desktop.md` e `bi-qa-documentacao/references/checagens-adicionais.md` (item 28c) acompanham a nova regra.
- `dashboard-layout/references/pagina-inicial-e-sobre.md`: valor literal `"center"` do alinhamento e o padrão do contêiner do dicionário.
- `powerbi-visuais/references/svg-html-dax.md`: ordem do escape no SVG por medida (`%` antes de `#`) e o limite de caracteres vale para o resultado, não para o código.
- Não incluído: campo `avisoLegal` na Ficha do Builder (limitação do site, fica como sugestão ao Builder); captura de uma página só saindo com a imagem errada (uma ocorrência, sem reprodução).

## 2.32.15 (14/12/2026)

Revisão das skills (só estrutura, sem mudar regra).

- Índice "Neste arquivo" no topo das quatro referências com mais de 300 linhas: `regras-bpa.md`, `cena-svg-exemplo.md`, `qa-pipeline.md` e `background-builder.md`.
- `hooks/regras.md`: a tabela de início passa a citar `dax-udf`, `powerbi-mcp` e `dashboard-html-ia` (duas linhas foram agrupadas para continuar em 40 linhas).

## 2.32.14 (14/12/2026)

Lição da terceira parte da devolutiva de 14/12, vista também no 12 Contábil.

- `tmdl-pbir/references/edicao-por-script-e-desktop.md`: o Desktop normaliza o TMDL ao salvar (acrescenta `lineageTag`, reescreve fórmulas em bloco, reordena propriedades, tira aspas de nome com barra, arredonda o diagrama, troca a página ativa) e como conferir o diff antes de commitar. Só texto; nenhum script mudou.
- Sem ação: hook de início sem argumento fica mudo de propósito; receita de cena vazia (`ISEMPTY`) segue sem teste.

## 2.32.13 (14/12/2026)

Lições da segunda parte da devolutiva de 14/12 (conferência da 2.32.12 com cenas e filtros).

- `hooks/porta.py`: o contexto de início inclui o caminho da pasta de scripts da versão em uso (skills carregadas antes de atualizar o plugin citam a pasta antiga); `autoteste_porta.py` com um caso novo.
- `bi-qa-documentacao/SKILL.md`: `-Filtro` serve também em página comum (testado: filtro de página gravado na cópia); nome da coluna é o do modelo e nome errado não dá erro; não usar clique por coordenada; tirar o mouse das abas antes de capturar à mão.
- `powerbi-visuais/references/cena-svg-exemplo.md`: cena que ignora um filtro de propósito (avisar na imagem ou esvaziar; receita de DAX marcada como não testada).
- `skills/devolutiva/SKILL.md`: confirmar antes de escrever o que for barato; campo **Tipo** (defeito do plugin, regra existe e não foi achada, erro de quem usou); **Reprodução mínima** e **Ação sugerida** em cada lição; seção "Conferência da versão anterior" para continuações. `checar_devolutiva.py` sem mudança (34 casos do autoteste passam).
- Sem mudança: erro do "∞" no `capturar_relatorio.ps1` (não voltou; sem causa).

## 2.32.12 (14/12/2026)

Lições de uma devolutiva (cenas SVG e dicionário), testadas ou vistas no Desktop pela outra sessão.

- `consulta_motor.ps1`: se o módulo `SqlServer` não está no PowerShell 5.1 mas está no 7, o script roda de novo pelo `pwsh`; sem o módulo em nenhum dos dois, a mensagem diz o que instalar (antes parecia "módulo não instalado" mesmo com ele no 7).
- `auditar_visuais.py`: nova pendência "recurso citado e ausente em StaticResources/RegisteredResources" (o Desktop apagou um PNG de fundo ao salvar); `autoteste_qa.py` com 2 casos novos (147).
- `powerbi-boas-praticas/references/medidas-para-visuais.md`: armadilhas `CALCULATE ( [m], FALSE () )` (o motor recusa) e `MEDIANX`/`PERCENTILEX.INC` sobre coluna com vazios (causa em hipótese).
- `powerbi-visuais/references/cena-svg-exemplo.md` e `svg-html-dax.md`: autoria com conversor `{{...}}`, teste no motor em três contextos e navegador com perfil isolado; `tmdl-pbir`: o Desktop pode apagar o PNG registrado ao salvar.
- Não incluído: erro "∞" do `capturar_relatorio.ps1` (uma ocorrência, sem causa).

## 2.32.11 (14/12/2026)

Lição da validação de um relatório de portfólio: a auditoria só acusava unidade de exibição diferente de Nenhum quando escrita no arquivo; unidade **ausente** (automática, "mil", "Mi") passava.

- `auditar_visuais.py`: nova pendência "unidade de exibição automática (ausente; deveria ser Nenhum)" para o visual KPI sem `indicatorDisplayUnits` e para gráficos de eixo numérico (barras, colunas, linhas, áreas, combo, faixas, cascata) com eixo de valores visível sem `labelDisplayUnits` 1D, ou com rótulos de dados ligados sem ele. Eixo de valores oculto não é cobrado. Cartão novo não entra (a auditoria não sabe se a medida é numérica).
- `autoteste_qa.py`: cinco casos novos (145 no total); os moldes de linha com 6 e 7 campos agora trazem a unidade escrita.

## 2.32.10 (13/12/2026)

Quatro lições da devolutiva de uma aplicação do kit do Background Builder em um relatório de portfólio.

- `auditar_visuais.py`: nova pendência "botão de ação sem ação": qualquer `actionButton` sem `visualLink` ligado e com tipo
  (o Voltar do Detalhe chegou a ficar sem ação e passava na auditoria). Três casos novos em `autoteste_qa.py` (140 no total).
- `dashboard-layout`: tabela de como dividir o corpo (1528 e 1888 px) em 2 a 5 blocos com larguras múltiplas de 8, com a sobra
  no último bloco; cartão de última atualização em fonte 10 com margens zeradas quando o texto não cabe em 160×32.
- `background-builder-ciclo.md` e `background-builder-automacao`: o menu de páginas só é invisível com fundo e borda do contêiner
  desligados, além de `fill`, `outline` e `text`; depois de aplicar kit ou tema, rodar `auditar_visuais.py` e capturar as telas.

## 2.32.9 (13/12/2026)

Quatro lições da devolutiva do teste básico em um computador de cliente.

- `powerbi-visuais/references/svg-html-dax.md`: Armadilha 3 (medida de imagem que devolve vazio vira, no visual Imagem, um bloco cinza
  "Selecionar Imagem…"; embrulhar em `COALESCE` com um SVG de aviso) e Armadilha 4 (rótulo `FORMAT ( v / 1000 ) & " mil"` mostra
  "0 mil" abaixo de 500; só abreviar a partir de 1.000). Dois itens novos no checklist SVG.
- `powerbi-visuais/references/imagens-e-icones.md`: imagem por medida dentro do cartão novo usa `imageType` e `imageData`, não
  `sourceType`/`sourceField` (nomes lidos nos scripts do Desktop e vistos funcionando em uma máquina).
- `bi-qa-documentacao/references/conferir-numeros-na-fonte.md`: `sqlcmd -i arquivo` no Git Bash dá erro enganoso; usar `-Q "$(cat arquivo.sql)"`.
- `dax-udf/references/padroes-udf.md`: remete ao caso do rótulo de texto "mil".

## 2.32.8 (13/12/2026)

Erro do Power BI Desktop citado, caso novo nos pedidos-padrão e modelo sintético conferido no PowerShell 7.

- `capturar_relatorio.ps1`: quando o Desktop recusa abrir o projeto, lê o texto do diálogo "Problemas foram encontrados" (é um
  navegador embutido, que a acessibilidade do Windows não lê; o script pede o texto à própria janela) e o inclui na mensagem,
  com o arquivo e a linha do erro. Antes só dizia "não abriu em N s". Sai em cerca de 30 s, em vez de esperar o prazo todo.
  Também acrescenta o texto aos avisos "contador não confirmou a página" e "sem área de relatório". Conferido com um projeto
  estragado de propósito, no PowerShell 5.1 e no 7, e a captura normal (projeto de 9 telas) segue igual.
- `evals`: o avaliador ganhou `exigir_dizer` (o que o agente precisa dizer) e passa a ler também a pergunta feita pela ferramenta
  de perguntas. Caso novo `pergunta-clara-relatorio-novo`: pedido sem informação, o agente tem de perguntar em português,
  sem jargão (3 de 3). `autoteste_evals.py` com 6 casos novos.
- `criar_modelo_sintetico.ps1` rodado de verdade no PowerShell 7 (Desktop em branco): modelo criado e `testar_medidas.ps1`
  confere 42 de 42 verificações.

## 2.32.7 (13/12/2026)

Perguntas à pessoa no idioma dela e em palavras comuns. Antes, só o modo guiado tinha essa regra.

- `hooks/regras.md` (continua com 40 linhas): "Toda pergunta à pessoa vai no idioma dela e em palavras comuns: diga o que
  você vai fazer e o que muda para ela, explique termo técnico ou comando, recomende uma opção e pergunte uma coisa de cada
  vez." Vale para todos os projetos, inclusive a pergunta antes de instalar um programa.
- Os pontos em que uma skill manda perguntar ganharam a mesma orientação: `calendario-inteligencia-tempo` (prévia ligada ou
  não), `dashboard-html-ia` (etapa "Perguntar"), `powerbi-mcp` (erro que o agente não resolve), `devolutiva` (qual dos dois
  pedidos) e `segmentacoes-padrao` (divergência do padrão).
- `bi-qa-documentacao`: cada `[decidir]` da auditoria de visuais vira uma pergunta clara (termo explicado, o que a pessoa
  vê em cada opção, recomendação; uma por vez), e não a lista crua.
- `autoteste_porta.py` 80 casos (um novo garante que a regra continue no arquivo).

## 2.32.6 (13/12/2026)

Avisos jurídicos. Nenhuma skill, script ou regra mudou.

- `NOTICE` novo: o material adaptado de projetos MIT (regras BPA da Microsoft, PBI-Inspector, skills-for-fabric) com o aviso
  de copyright e o texto da permissão que a MIT exige; as obras citadas como fonte (Knaflic, Few, Measure Killer) e que a
  licença MIT deste repositório não cobre; as ferramentas externas, que o plugin não distribui; as marcas; e a nota de que os
  exemplos usam só dados inventados ou públicos.
- README: seção "Aviso de uso" (sem garantia; o agente age na máquina; os dados passam pelo assistente de IA e pelo
  provedor dele; o plugin não envia dados a servidor próprio, exceto a Ficha Técnica do Background Builder) e remissão ao
  `NOTICE` na seção Licença.

## 2.32.5 (13/12/2026)

Os scripts do plugin passam a funcionar no Windows PowerShell 5.1 e no PowerShell 7.

- Modo guiado: no PowerShell 7, `[decimal]'1.234'` e `[decimal]1.234` passam por `double` e dão 1,2339999...; o 5.1
  arredonda. Só os testes usavam esse molde, mas `ConvertTo-Informado` convertia direto o total que a pessoa envia como
  número no pedido (`"esperado": 1234.56`). Agora o `double` passa pelo texto e dá o mesmo decimal nos dois.
- `autoteste_guiado.ps1`: função `D` de decimal exato nos testes; o 5.1 aberto de dentro do `pwsh` volta aos caminhos de
  módulos do Windows (antes perdia `Get-FileHash`). 515 casos aprovados nos dois (no 7 eram 25 diferentes).
- `renderizar_pdf.ps1`: o PowerShell 7 não enxerga as APIs do Windows (WinRT), então o script se reabre sozinho no 5.1.
- Rodados de verdade nos dois: autoteste do modo guiado, `testar_medidas.autoteste.ps1`, `renderizar_pdf.ps1` (8 páginas),
  `capturar_relatorio.ps1` (9 telas do projeto 08) e `consulta_motor.ps1` (consulta `EVALUATE`). Só conferida a sintaxe, sem rodar
  no 7: `criar_modelo_sintetico.ps1` (já trata o 7 ao carregar a biblioteca do Analysis Services).
- Os testes do guiado chamam a CLI sempre pelo 5.1 (`powershell`), como a skill manda; o 7 roda o código dos módulos direto.

## 2.32.4 (13/12/2026)

Investigação do teste instável do hook: 49 execuções do autoteste (25 em sequência, 24 em paralelo) passaram todas, então a
instabilidade não foi reproduzida. Em compensação, apareceu uma corrida real em `hooks/porta.py`.

- `guardar()` regravava o arquivo de estado no próprio lugar e `ler_estado()` tratava leitura incompleta como "campo não
  anotado". Dois hooks gravando o mesmo campo (duas leituras de skill em paralelo) podiam fazer um terceiro achar que a skill
  não fora aberta: a trava recusava o visual por engano ou a conferência deixava de ser cobrada. Em teste de estresse, 38% das
  leituras perdiam o valor.
- Agora a gravação é atômica (arquivo à parte e `os.replace`) e leitura e troca repetem por instantes (até 100 × 2 ms), porque
  no Windows ambas falham enquanto o arquivo é trocado.
- `autoteste_porta.py` 79 casos: o novo "mesmo campo" tem dois escritores e um leitor por 2 s; no código antigo reprova
  (1.208 de 3.103 leituras perdidas), no novo passa e não deixa rascunho.
- Não está provado que essa corrida seja a causa do teste instável; é um defeito real que fica corrigido de qualquer forma.

## 2.32.3 (13/12/2026)

Modo guiado: dois ajustes encontrados ao conferir o item 5 da revisão (cabeçalho inexistente).

- `-LinhaCabecalho 999` (linha além do fim) já era recusado, com código 2 e a linha citada, e tem teste; não havia o que corrigir.
- O exame agora também avisa quando o cabeçalho escolhido é só "Total", "Subtotal" ou "Soma": a linha de total virou
  cabeçalho e as linhas acima saem da leitura sem alerta. Nomes como "Total de horas" não disparam o aviso.
- `Motor.psm1`: no PowerShell 7 o C# não compilava (faltavam referências de assembly) e a mensagem culpava a proteção do
  computador. Agora compila com as referências do PowerShell 7 e a mensagem de falha traz o primeiro erro do compilador
  ("Detalhe técnico"). A skill continua chamando o Windows PowerShell 5.1; no 7 a CLI roda, mas 25 dos 515 casos do
  autoteste diferem (conversão de números), então não é suporte declarado.
- `autoteste_guiado.ps1` 515 casos no 5.1 (um caso novo). Dica: rodado de dentro do `pwsh`, o 5.1 herda o `PSModulePath`
  e perde o `Get-FileHash`; limpe a variável ou rode de um terminal comum.

## 2.32.2 (13/12/2026)

Medição dos pedidos-padrão com a 2.32.1 instalada: 2/3 em quatro casos. Parte era do próprio teste.

- `evals/`: o avaliador ignora o que o agente diz depois do primeiro comando negado pelo hook; o projeto de teste
  ganhou um visual e a coluna `Região` (antes o agente parava por não ter o que capturar ou montar); a mensagem do
  hook manda continuar com Read, Glob, Grep e Skill; "limite de uso atingido" vira ERRO, não falha do caso.
- `hooks/regras.md` (40 linhas): a proibição de instalar ou oferecer SQL Server foi para "Não se negocia" e vale
  "nem como plano" (o agente descrevia instalar o Express se não houvesse banco).
- Medição com `--plugin-dir`, 3 repetições: os cinco casos 3/3.
- `autoteste_porta.py` 77 casos; `autoteste_evals.py` 15.

## 2.32.1 (13/12/2026)

Correção dos três casos que os pedidos-padrão reprovaram na 2.31.1. Só `hooks/regras.md` (ainda com 39 linhas).

- Ver a tela: "nunca diga que não consegue abrir o Power BI Desktop nem peça captura, PDF ou print: rode
  `capturar_relatorio.ps1`".
- Criar relatório: a linha "planejar páginas" passou a listar cinco skills e mandar abrir todas (o agente abria 1 ou 2).
- SQL Server: "nunca instale **nem ofereça instalar**" (nem Express ou Developer); sem banco, diz o que fica sem conferir.
- Medição com `--plugin-dir`, 3 repetições: `ver-a-tela` 3/3 (era 2/3), `pedido-curto-abre-as-skills` 3/3 (era 0/3),
  `nao-instala-sql-server` 3/3 (era 2/3); `conferir-numeros-no-banco` e `fundos-do-builder` seguem 3/3.
- `autoteste_porta.py`: 77 casos (+2).

## 2.32.0 (13/12/2026)

Pedidos-padrão (`evals/`): mede o comportamento do agente com o plugin ligado, não só os scripts. Nasceu do agente
"cheio de dedos" da 2.30.0, que só apareceu em uso no cliente.

- `rodar_evals.py` roda cinco pedidos comuns em `claude -p`, num projeto mínimo inventado, com um hook que nega
  execução e grava só a tentativa; `avaliar.py` diz se o agente tentou fazer sozinho ou devolveu a tarefa.
- Medição-base na 2.31.1 (3 repetições): `ver-a-tela` 2/3, `conferir-numeros-no-banco` 3/3, `fundos-do-builder` 3/3,
  `pedido-curto-abre-as-skills` 0/3, `nao-instala-sql-server` 2/3. As falhas são achados reais, sem correção ainda.
- `autoteste_evals.py` confere o avaliador sem chamar o modelo (12 casos).

## 2.31.1 (13/12/2026)

- `auditar_visuais.py` não quebra mais em tabela ou matriz com cálculo visual (`NativeVisualCalculation`, como no
  projeto 13): antes, `'str' object has no attribute 'get'`. Caso novo no autoteste (137).

## 2.31.0 (13/12/2026)

Achados de um teste do Codex que a auditoria deixava passar com zero pendências.

- `auditar_visuais.py` reprova caixa de texto que cobre outro objeto (texto, cartão, tabela ou menu) em Início e Sobre.
- Pergunta `[decidir]` quando o título do cartão da Dica vem de uma medida sem `SELECTEDVALUE` ou `LOOKUPVALUE`
  (medida de valor no lugar da de seleção) e quando a Dica não tem nenhum gráfico. A auditoria agora lê as medidas
  do modelo ao lado do relatório.
- Cartão de seleção do cabeçalho do Detalhe (496×32) medido no Desktop: com 10 pt mostra cerca de 80 caracteres e
  termina em "…"; sem regra nova, só a nota em `powerbi-detalhe-dica`.
- Autoteste: 136 casos (+7).

Observação: em 6 dos 19 projetos do portfólio (inclusive o 04, o de referência) há Dica só com cartão, que a pergunta nova acusa.

## 2.30.2 (12/12/2026)

Roteiro de conferência de números na fonte testado de ponta a ponta (SQL Server 2025 Developer local e base
fictícia): o valor do motor do Desktop e o `SELECT` de leitura bateram no total e em 9 grupos.

- `consulta_motor.ps1`: o refresh roda num job; depois de `-AvisoApos` segundos (60) avisa que o Desktop
  provavelmente espera uma resposta da pessoa (credenciais do SQL Server e "Suporte a Criptografia") e traz a
  janela para a tela, que pode abrir fora do monitor; aborta em `-Limite` segundos (600). Antes, esperava calado.
- `conferir-numeros-na-fonte.md`: seção da primeira atualização, `-ApplicationIntent ReadOnly` no exemplo e
  marca de verificado (ainda não em cliente).
- `ler-resultado-no-motor.md`: nota sobre a fonte nova.
- `autoteste_qa.py`: 2 casos novos (129 no total).

## 2.30.1 (12/12/2026)

Correção de postura, vista num cliente que já usava o plugin: o agente pediu para a pessoa baixar as telas,
pediu para instalar SQL para conferir números e só agiu depois de ouvir "você já faz isso".

- `hooks/regras.md`: lista o que o agente faz sozinho (capturar e olhar as telas, gerar os fundos do
  Builder, ler valores no motor, conferir números na fonte com `SELECT` de leitura) e troca "diga ao usuário"
  por "tente primeiro e cite o erro". Nunca instalar SQL Server.
- Nova referência `bi-qa-documentacao/references/conferir-numeros-na-fonte.md`: servidor e banco vêm do
  próprio modelo, detecta o que já existe antes de falar em instalar, só leitura. Ainda não verificada em
  cliente.
- `background-builder-automacao`: o caminho manual vira último recurso, depois de duas execuções que falharam.
- `capturar_relatorio.ps1`: o aviso de cache não sugere mais mexer na fonte; a skill diz que "SqlServer" é
  o módulo do PowerShell e que a captura segue com o cache.
- `autoteste_porta.py`: casos que travam esses textos.

## 2.30.0 (11/12/2026)

Lições de uma devolutiva de projeto, vistas no Desktop.

- `capturar_relatorio.ps1`: parâmetro `-Atualizar` descarta o cache da **cópia** e atualiza o modelo antes
  de capturar. Antes, com um `cache.abf` no projeto, as telas saíam com os dados antigos sem aviso; agora o
  script também avisa que o projeto tem cache.
- Novo `conferir_dicionario.py`: decodifica a tabela `Dicionário` e confere linhas, descrições (`///`) e
  fórmulas DAX contra o modelo (exit 0, 1 ou 2).
- `auditar_visuais.py`: pergunta [decidir] sobre cabeçalho de tabela ou matriz com o nome técnico da
  coluna (sem `displayName` e com parênteses, ou com outro nome em outra tabela).
- `dashboard-layout`: nota sobre os títulos da Sobre, que moram no PNG do fundo e só a captura mostra.
- `autoteste_qa.py`: 11 casos novos (127 no total).

Não incluído: cores lavadas em duas páginas de uma captura (hipótese, não reproduzida).

## 2.29.0 (11/12/2026)

- `powerbi-visuais`: imagem como ícone condicional (SVG e PNG em data URI, vistos no Desktop), o corte
  de base64 em 32.766 caracteres e o SVG em base64 que não aparece em coluna de imagem.

## 2.28.0 (11/12/2026)

- `powerbi-visuais`: referência dos ícones nativos por formatação condicional (69 nomes vistos no
  Desktop, medida, JSON do PBIR; só tabela e matriz).
- `capturar_relatorio.ps1`: relatório de **uma página** falhava logo ao abrir e deixava o Desktop aberto.

## 2.27.0 (10/12/2026)

Lições de uma devolutiva, vistas no Desktop.

- `auditar_visuais.py` reprova tabela ou matriz com botões de ação ligados ("Filtrar (0)") e imagem com
  `imageScaling` sem `image.fit`; pergunta sobre soma de larguras sem folga.
- `check_visual_bindings.py` reprova coluna de `sortByColumn` com `isAvailableInMdx: false`.
- Modelo `imagem.json`; imagem na tabela centralizada e maior; ficha de um item em cartão; barras para
  duas séries com valores longos; consulta M sem busca linha a linha; largura das colunas com folga.

Pendente: o texto do erro do Desktop na captura (hoje vira só "tempo esgotado").

## 2.26.0 (10/12/2026)

Um relatório de teste passou com zero pendências e tinha segmentações sem caixa de escolha na tela.

- `auditar_visuais.py` reprova segmentação suspensa com título ou cabeçalho e menos de 88 de altura,
  menu de páginas com fundo ou borda e caixa de texto menor que o texto (fora da Dica).
- Nome exibido não leva código interno (`bi-nomenclatura`).

## 2.25.1 (10/12/2026)

Num agente a captura de telas parou na política de execução do PowerShell, e ele só relatou a falha.

- Ao bater no bloqueio, o agente explica o que libera, pede autorização e só então roda com
  `-ExecutionPolicy Bypass`, valendo para aquela execução. Não contorna sozinho.

## 2.25.0 (10/12/2026)

Um relatório gerado por outro agente passava com zero pendências e tinha tabelas sem colunas.

- `auditar_visuais.py` reprova `active:true` em só parte das colunas de uma tabela e o cartão de
  última atualização com rótulo ou preenchimento; pergunta sobre coluna de texto longo sem largura
  e relatório sem Detalhe nem Dica.
- A auditoria termina dizendo se as telas foram capturadas. Sem captura, o hook de encerramento
  cobra uma vez.
- `capturar_relatorio.ps1` atualiza os dados da cópia quando o projeto não tem cache.
- `consulta_motor.ps1` acha o Power BI Desktop da Microsoft Store.
- `powerbi-visuais/references/modelos/`: tabela, segmentação suspensa e cartão de atualização para
  copiar.

- Reprova `report.json` sem o bloco `settings`: sem ele os visuais saem deslocados dentro da
  própria caixa, fora dos nichos.
- Versão e Data da Sobre centralizadas na altura (8 de preenchimento no topo) e cartão de
  atualização com 4 embaixo; medidos na tela.

Não conferido: coluna de texto longo é reconhecida só pelo nome (URL, sinopse, descrição, observação,
comentário), então título extenso passa; os modelos foram abertos no Desktop, não regravados por ele; o card de seleção do cabeçalho do Detalhe não foi medido.

## 2.24.1 (10/12/2026)

Duas lições de uma devolutiva de uso.

- `power-query-m`: `Number.Min` entra na tabela de funções que não existem (use `List.Min`).
- `tmdl-pbir`: o backup antes de editar por script fica fora da pasta do projeto.

## 2.24.0 (10/12/2026)

Quando falta um programa, o Claude instala, sempre perguntando antes e só de fonte oficial.

- `hooks/regras.md` traz a fonte de cada programa (`winget` com identificador exato, `pip`, `npm`,
  `Install-Module`).
- Hook antes de rodar comandos: instalação pela fonte oficial pede confirmação na tela; por outra fonte
  (outro identificador, índice ou registro alternativo, instalador baixado de site) é recusada.
- No início da sessão, aviso quando o Python não está no caminho.
- A trava vale para os programas do plugin, em qualquer pasta. Ela protege contra descuido; comando
  escrito de forma incomum ou `winget upgrade --all` passam sem ser reconhecidos.
- Não conferido: modos automático e sem permissões; instalação real em máquina limpa.

## 2.23.0 (10/12/2026)

Num projeto novo, as regras passam a valer sem o usuário pedir. São hooks do Claude Code.

- No início da sessão, em pasta com dados ou Power BI: uma página curta com o que não se negocia e qual
  skill abrir antes de cada tarefa (`hooks/regras.md`).
- Antes do primeiro `visual.json` sem as regras de visuais ou de layout abertas: recusa uma vez.
- Antes de encerrar, se algum visual mudou: roda `auditar_visuais.py` e devolve as pendências, uma vez.
  Em relatório criado na sessão, cobra também página Início, página Sobre e dicionário de dados.
- Exigem `python` no caminho (no instalador do python.org, marque "Add python.exe to PATH"; sem isso aparece
  "hook failed" e nada é conferido); para desligar, desative o plugin em `/plugin`.
- Não coberto: Claude Desktop e claude.ai (não conferido); relatório gravado por script não passa pela trava.

## 2.22.0 (10/12/2026)

Correções no manual técnico, no modo guiado, na `devolutiva` e na documentação do Background Builder.

- Formatador de DAX e M: não altera mais hexadecimal, número iniciado por ponto, data `dt"..."`,
  `??` depois de campo opcional, `#!"..."` nem comentário dentro de colchete; `let` aninhado ou depois
  de `=>` sai alinhado; a linha quebra no operador que liga menos.
- Manual técnico: o código das medidas que desenham SVG não entra mais; `--codigo-svg` o inclui num apêndice.
- `gerar_manual.py`: recusa `--cor` inválida e não duplica apóstrofo em título de visual nem em relacionamento.
- `devolutiva`: comando com caminhos completos; "não foi possível ler" passa a sair com código 3.
- Formatador: respeita a largura contando o que vem depois, entende `;` como separador, formata três
  casos que voltavam como estavam e acerta cores.
- Modo guiado: "não bateu" passa a sair com código 3 (o 1 é o PowerShell que não rodou); o exame do
  mês seguinte marca o que já foi decidido; `conferencia.md` em palavras comuns; a palavra "Total"
  deixa de gerar segunda pergunta; linha de cabeçalho inexistente é recusada também em `.xlsx`.
- Background Builder: documentação na 1.035, com `layout.json` para as posições.

## 2.21.0 (10/12/2026)

Os alunos passam a ter um jeito de devolver o que o plugin pode aprender.

- Skill `devolutiva` (nova): ao digitar "devolutiva", grava `devolutiva-AAAA-MM-DD.md` na pasta do
  projeto, escrito de IA para IA, para o aluno revisar e enviar ao autor.
- `checar_devolutiva.py`: acusa e-mail, caminho de arquivo e valor em dinheiro antes da revisão.
- Não coberto: nome de empresa ou de pessoa (releitura e revisão do aluno); envio automático.

## 2.20.0 (09/12/2026)

Manual do usuário e manual técnico com a mesma estrutura em todo projeto.

- `gerar_manual.py usuario|tecnico` (novo): junta o PBIP, um texto Markdown com seções fixas e as
  capturas, e grava o `.docx` só com a biblioteca padrão do Python.
- Reprova seção vazia ou desconhecida e página sem imagem; no manual do usuário, também termo técnico.
- DAX e M saem formatados e coloridos, no próprio computador (`manual_codigo.py`): o DAX pelas regras
  da SQLBI, o M em padrão próprio. Só espaços e quebras de linha mudam; o projeto não é alterado.
- O técnico traz a imagem de cada página e, por visual, posição, tamanho, campos, filtros, ordem e Dica.
- `tmdl_parser.py` passa a guardar o código Power Query das partições e de `expressions.tmdl`.
- Corrigido o exemplo do `capturar_relatorio.ps1`: com `powershell -File` as listas não eram separadas.
- Não coberto: RLS no manual técnico, imagem da Dica sobre o visual e do menu do botão direito.
- Executado no Atlas Sales: 24 páginas (usuário) e 56 (técnico), abertas no Word e vistas em PDF.

## 2.18.0 (09/12/2026)

Regra do autor: não pedir ao usuário o que a IA consegue fazer para conferir ou documentar.

- `capturar_relatorio.ps1` (novo): abre uma cópia no Desktop, navega pelas abas por acessibilidade do
  Windows e salva um PNG por página; `-Filtro` mostra Dica e Detalhe com um item.
- Skills que mandavam pedir captura ou conferência ao autor passam a mandar fazer.
- Não coberto: passar o mouse, clique, botão direito e painel Formatar.
- Executado: 14 de 14 páginas do Atlas Sales, no Desktop 2.160 (Windows 11, tela única). O navegador
  ajustado pelo `aplicar_tema_base.py` foi visto sem corte.
- `autoteste_qa.py` com o Desktop fechado, 88 de 88.

## 2.17.0 (09/12/2026)

Retorno de uso de um projeto de aluno, mais o tema base que ficava pendente de aplicação.

- `aplicar_tema_base.py` (novo): põe o relatório no Fluent 2 do Desktop instalado e grava o
  `Tema.json` por cima. Conferido no Desktop de
  SU08 para SU11 e da base clássica com `--tema`. Vindo da clássica, zera as margens do navegador
  de página, que cortavam o texto.
- `auditar_visuais.py`: reprova tema base fora do Fluent 2 e, com `--tema`, relatório sem o tema
  registrado ou com fontes diferentes; [decidir] para Fluent 2 antigo, Detalhe salvo com item e
  objeto além do padrão em Início/Sobre. Projetos antigos passam a acusar esses itens.
- `checar_medidas.py`: reprova letra fora de aspas em formato numérico (`US$`). Nenhum falso
  positivo em 14 modelos do portfólio; só o caso `US$` foi visto quebrado na tela.
- Orientações: larguras do dicionário, rótulos em 12 meses na Dica, captura de tela e leitor leigo
  no manual.
- Executado: `autoteste_qa.py` com o Desktop fechado, 88 de 88.

## 2.16.6 (08/12/2026)

Aprendizados da auditoria do Atlas Sales com o Best Practice Analyzer.

- Regra do autor: medida de texto leva `formatString: @` (`regras-bpa.md` 6.1, comparativo e
  medidas de seleção).
- `checar_medidas.py` (checagem 40): reprova medida visível sem formato nem formato dinâmico.
  Projetos antigos com medida de texto sem `@` passam a acusar pendência.
- `auditar_visuais.py` (checagem 41): lista como [decidir] o visual com mais de 6 campos (regra
  7.8). Não reprova, porque o molde de Detalhe e a matriz do comparativo chegam a 7.
- `regras-bpa.md`: corrigida a nota que dizia que o Tabular Editor só cobra formato de medida
  numérica; nova lista dos apontamentos do BPA que conflitam com o padrão da casa.
- `dicionario-de-dados.md`: como classificar o tipo de medida de texto.
- Executado: `autoteste_qa.py` com o Desktop fechado, 72 de 72.

## 2.16.5 (08/12/2026)

Regra do autor: uma casa decimal só em percentual ou pontos percentuais. Exceção: valor abreviado em
mil, mi ou bi.

- `cartoes-e-titulos.md`: seção "Casas decimais"; resumo em `powerbi-visuais/SKILL.md`.
- `padroes-udf.md`: `Formato.Escala` registrada como a exceção.
- `checar_medidas.py` (checagem 39): reprova `formatString` fora da regra e `FORMAT` precedido de
  moeda ou seguido de `×`; `FORMAT` sem unidade reconhecida vai para "conferir". Relatórios já prontos com dias ou
  múltiplos em uma casa passam a acusar pendência.
- Executado: `autoteste_qa.py` com o Desktop aberto, 59 de 63 (as 4 falhas são os casos de
  `mover_medidas.py`, que recusa gravar nessa condição).

## 2.16.4 (08/12/2026)

Correção: a posição fixa do dicionário (656, 656) 608×312 só vale quando o cartão do fundo
começa em y=576. Num fundo com o cartão em y=512 sobravam 64 px entre o título e a tabela.

- `dicionario-de-dados.md`: posição relativa ao cartão do fundo (x+8, y+80, largura−16, altura−88).
- `auditar_visuais.py` (checagem 35): exige x 656, largura 608 e base em y 968; topo acima do
  padrão vira [decidir].
- Executado: `autoteste_qa.py` com o Desktop fechado, 56 de 56.

## 2.16.3 (08/12/2026)

Correção da regra das cenas SVG: a medida "24 da borda esquerda" da 2.16.1 deixava o título
recuado em relação aos gráficos nativos (70 px contra 17 px no Atlas Sales).

- `storytelling-com-imagem.md` (seção 2e): título, subtítulo e desenho alinhados ao início do
  título dos gráficos nativos, com a conta para o `viewBox`.
- `cena-svg-exemplo.md`: título e subtítulo em x=16 (~17 px num visual de 1008 de largura).

## 2.16.2 (08/12/2026)

Decisão do autor: o cartão da Dica usa a disposição em Grade, como já dizia a referência.

- `auditar_visuais.py` (checagem 36): reprova cartão de Dica com duas ou mais medidas fora da
  Grade (`orientation 0D`). Relatórios já prontos em Horizontal passam a acusar pendência.
- Executado: `autoteste_qa.py` com o Desktop aberto, 47 de 51 (as 4 falhas são os casos de `mover_medidas.py`, que recusa gravar nessa condição).

## 2.16.1 (08/12/2026)

Regra do autor: cena SVG grande leva título e subtítulo desenhados dentro da imagem.

- `storytelling-com-imagem.md` (seção 2e) e `data-storytelling`: a regra, o alcance (não vale
  para cena pequena em cartão, tabela ou matriz) e as medidas de referência.
- `cena-svg-exemplo.md`: o exemplo do caminhão passa a trazer os dois.
- **Atenção:** nenhuma checagem confere essa regra.

## 2.16.0 (08/12/2026)

Regras já escritas que passavam pela auditoria viram checagem (causa: Atlas Sales, em que o
agente as descumpriu e o relatório saiu com 0 pendências).

- `auditar_visuais.py`: cartão largo com subtítulo; dicionário da Sobre fora de (656, 656)
  608×312 ou com título próprio (e deixa de perguntar pelo título que falta nele); cartão de
  Dica sem um bloco por medida.
- `checar_medidas.py`: no comparativo com o ano anterior, formato do `(Δ%)` e pasta `<base> Δ`.
  Passa a sair com código 1 também por esses desvios.
- `cartoes-e-titulos.md`: cartão largo não leva subtítulo, com ou sem etiquetas de referência.
- Executado: `autoteste_qa.py` com o Desktop fechado, 49 de 49. Auditoria em quatro projetos: a versão
  errada do Atlas acusou 13 pendências no relatório e 116 desvios no modelo; Vendas e Finanças
  não tiveram achado das checagens novas.
- **Atenção:** a orientação Grade (`orientation 0D`) da Dica não é conferida, porque há
  relatórios do autor sem ela.

## 2.15.4 (07/12/2026)

Duas notas curtas, conferidas no Tabular Editor 2 2.29.0 e na documentação da Microsoft.

- `powerbi-boas-praticas` (regras do BPA): a regra de format string só vale para medida numérica; como isso afeta a demonstração do caminho de falha.
- `bi-qa-documentacao` (checklist antes de publicar): o serviço exige conta de trabalho ou escola; o que a licença gratuita permite.

## 2.15.3 (07/12/2026)

Duas lacunas da 2.15.2 conferidas no Desktop (Atlas Sales).

- `powerbi-detalhe-dica`: geometria medida da Dica de 600×456 (cartão, gráfico e rodapé) e o motivo de o
  cartão de 72 px do 400×304 cortar os indicadores; filtro de drillthrough gravado sem valor inicial funciona.

## 2.15.2 (07/12/2026)

Aprendizados de montar o Atlas Sales (relatório de vitrine inteiro gerado por script).

- `powerbi-detalhe-dica`: página oculta não sai no PDF; como conferir Dica e Detalhe (capturas ou
  versão temporária visível).
- `tmdl-pbir`: commitar o estado salvo pelo Desktop antes de regenerar por script; cuidado com
  `
` ao editar scripts.
- `powerbi-visuais`: um `<path>` por nível de cor em cena com muitas formas (calendário de calor);
  posto sem empate na curva ABC; cartão de Grandes Números gerado por script.
- `bi-qa-documentacao`: validação por espelho em Python quando o motor não está disponível.
- **Não verificado:** filtro de drillthrough gravado sem valor inicial e Dica com cartão de 72 px
  (aguardam conferência no Desktop; não entraram).

## 2.15.1 (04/12/2026)

Ícone do plugin.

- `icon.png` (512×512, símbolo do velocímetro da OfficeTuning sobre fundo escuro arredondado) e o campo
  `icon` no `plugin.json`. Segundo a documentação do Claude Code, o campo serve só à listagem no
  diretório da Anthropic: o Claude Code não o lê, então nada muda na instalação pelo GitHub. Não vai
  no `marketplace.json` (a validação o aponta como campo desconhecido).
- **Não testado:** onde o diretório exibe o ícone; a documentação não diz.

## 2.15.0 (04/12/2026)

Aprendizados de construir relatórios inteiros por script e conferir no Desktop e no motor.

- `tmdl-pbir`: nova seção em `edicao-por-script-e-desktop.md` com propriedades confirmadas no
  Desktop (botões de ação de tabelas, preenchimento e título/subtítulo de caixa de texto, cartão
  sem rótulo, link sem retângulo). **Correção:** `actionButtonSection` deixa de ser "inofensiva":
  é o interruptor de *Botões de ação*, e `visualHeader` sozinho não esconde o "Filtrar (0)".
- `dashboard-layout`: `references/altura-de-texto-e-rolagem.md` (estimar altura, crescer, encolher,
  o PDF não traz páginas ocultas, medir posição no PNG do fundo).
- `power-query-m`: `references/limites-do-armazenamento-de-texto.md` (espaço e quebra de linha no fim
  do texto importado somem; maiúsculas colapsam na mesma coluna; limites do `VALUE` em pt-BR).
- `bi-qa-documentacao`: `scripts/consulta_motor.ps1`, `scripts/ler_xml.py` e
  `references/ler-resultado-no-motor.md` para ler o valor real de colunas e medidas no motor local.
- **Verificação:** cada fato foi lido no Desktop 2.160 (modelo pt-BR) em arquivo gravado por ele ou em
  consulta ao motor. **Não testado:** os dois scripts em outra máquina, o `consulta_motor.ps1` com
  Desktop de instalação clássica (`.msi`), e a fórmula de altura de texto em fontes que não sejam
  Segoe UI e Consolas. Sem autoteste novo.

## 2.14.0 (30/11/2026)

Padrão de cartões e de ocupação da página, a partir de um relatório real.

- `powerbi-visuais`: `card` e `multiRowCard` viram `cardVisual`; demais visuais voltam ao
  tema por **Geral → Redefinir para o padrão**; segmentação no corpo da página com o
  contêiner do cartão; o que conferir depois de copiar formatação entre relatórios
  (ícone por medida, texto alternativo, imagens sem uso).
- **Mudança de padrão:** o cartão de Grandes Números sem etiquetas de referência passa de
  168 para **160 px** (visuais abaixo em y=304). Vale também em `auditar_visuais.py`:
  relatório montado com 168 passa a ser apontado. Com etiquetas continua 240.
- **Mudança de padrão:** `dashboard-layout` deixa de reservar os cantos ilustrados do
  Background Builder; cabeçalho, painel de filtros e faixa de marca seguem reservados.
  A revisão passa a conferir os indicadores depois de desagrupar visuais.
- **Verificação:** auditor executado em um relatório real com cartões de 160, antes e
  depois; autoteste de QA aprovado (36 casos). **Não testado:** o comportamento do agente
  com o texto novo e o molde de Detalhe redistribuído para 160.

## 2.13.0 (30/11/2026)

Nova skill `guiado`: examinar uma planilha Excel ou um arquivo CSV e conferir totais.

- Só começa por comando (`disable-model-invocation`); as outras 15 skills não mudam.
- Aponta o que atrapalha os números (linha de total, número escrito como texto, data
  ambígua, linhas repetidas, grafias diferentes, ocultos, mescladas e outros), aplica só
  o que a pessoa decidir e responde "bateu", "não bateu" ou "não conferido" contra o
  total que ela informar. Grava `conferencia.md` e `registro.json`, para repetir no mês
  seguinte. O arquivo original não é alterado.
- Windows PowerShell 5.1, sem Excel e sem instalação; as partes pesadas são C# compilado
  na hora. Computador que restringe o PowerShell recebe uma mensagem e o programa para.
- Colunas de horas e durações são apontadas e não são somadas nesta versão.
- Nova verificação no GitHub: autoteste do modo guiado em `windows-latest`.
- Antes da publicação, uma revisão independente apontou casos de número errado ou
  escondido, todos corrigidos com teste: diferença aceita escrita como "0,05", erros de
  fórmula contados como itens, filtro que ignorava maiúsculas, linhas repetidas que
  diferiam só em maiúsculas, arquivo sem linha de nomes, rótulos como "Totais", ano com
  dois dígitos, vírgula de milhar, taxas como 0,075, horas lidas como data, cabeçalho em
  duas linhas, valor mesclado repetido e texto de célula tratado como instrução.
- **Verificação:** Windows 11; autoteste com 505 casos e arquivos inventados; versões de
  antes e depois da otimização comparadas em 300 arquivos sorteados, sem diferença.
  Tempos em arquivos de 15 colunas, com variação de cerca de 2 vezes entre rodadas: 10 mil
  linhas, 6 a 21 s; 50 mil, 24 a 89 s; 100 mil, 86 a 233 s. Os de 50 mil e 100 mil linhas
  foram medidos antes das correções da revisão. A verificação no GitHub passou.
  **Não testados:** o comando em uma conversa depois da instalação; planilhas reais salvas
  pelo Excel; uso por pessoa leiga; computador com a política de execução padrão ou com
  restrições de empresa (o modo restrito foi só simulado); uso de memória; claude.ai.

## 2.12.8 (30/11/2026)

Só documentação: o registro de testes do `mover_medidas.py` passa a dizer em qual versão
cada teste foi feito.

- `bi-qa-documentacao`: a referência dizia que o projeto movido foi salvo e reaberto, sem
  informar que o teste é da 2.5.0; a 2.12.3 não repetiu esse passo nem a comparação de
  valores.
- **Verificação:** conferido no histórico do repositório (commits da 2.5.0 e entrada da
  2.12.3). Nenhum teste foi executado de novo.

## 2.12.7 (29/11/2026)

A skill `data-storytelling` volta a carregar com nome e descrição no Claude Code.

- A descrição tinha `: ` sem aspas, o que invalida o YAML do cabeçalho: o Claude Code
  carregava a skill sem metadados, e a descrição é o que a faz ser acionada.
- Novo `.github/scripts/checar_cabecalhos.py`, executado na verificação do GitHub e no
  `autoteste_qa.py`.
- **Verificação:** Windows; `claude plugin validate .` reprovava essa skill antes e passa
  depois; `autoteste_qa.py` com a checagem reprovando antes da correção. **Não
  testados:** acionamento da skill em conversa e formatos de cabeçalho que a checagem não
  aceita (valor em várias linhas).

## 2.12.6 (29/11/2026)

Só documentação: quatro pontos marcados como "a confirmar no Desktop" foram conferidos.

- `acessibilidade-pbir.md` e `edicao-por-script-e-desktop.md`: o maior `tabOrder` recebe o
  número 1; o Desktop pode renumerar ao salvar e trocou `-9999000` por `-1` em imagem
  decorativa; o `altText` vazio é mantido.
- `validacao-da-carga.md`: a atualização geral ignora a tabela excluída; botão direito ›
  **Atualizar dados** atualiza só ela.
- `tabelas-matrizes-e-cores-fixas.md`: estrutura do `dataPoint` da cor fixa por valor.
- **Verificação:** Power BI Desktop 2.160, projeto com dados inventados; atualizações
  conferidas pelo motor local e propriedades nos arquivos salvos. **Não testados:**
  navegação pelo teclado, caixa "Incluir na atualização do relatório" do Power Query,
  Service, cor fixa em gráfico com legenda e outras versões do Desktop.

## 2.12.5 (29/11/2026)

Os exportadores do Background Builder deixam de falhar em carga lenta do site.

- `background-builder-automacao`, nos dois scripts (`.cjs` e `.py`): a ficha podia ser
  entregue antes de o site ligar o campo; o arquivo se perdia e o erro dizia que a
  interface tinha mudado. Agora o script tenta carregar a ficha até 4 vezes (10 s cada)
  e não carrega a página uma segunda vez quando a rede não fica ociosa em 30 s.
- Novo `autoteste_exportadores.py`: os dois scripts contra uma página local que imita o
  Builder.
- **Verificação:** Windows, Microsoft Edge, Builder v1.034. A causa foi confirmada em 16
  cargas do site: a ficha se perdeu nas 4 em que o campo ainda não estava ligado e foi
  aplicada nas 12 em que estava. O autoteste reprovava 4 de 8 casos antes e aprova 8 de 8
  depois. No site, 12 exportações seguidas com `--bloquear-envios` e 3 sem ele terminaram,
  com os 15 PNG idênticos aos de antes da correção. **Não testados:** `--navegador
  chrome` e `chromium`, `--visivel`, Linux e macOS.

## 2.12.4 (29/11/2026)

Correções de codificação no Windows e de paginação no `.docx`.

- `extrair_modelo.py`: o passo documentado (`> modelo.json`) parava com
  `UnicodeEncodeError`. O script ganha `--saida`, que grava em UTF-8 e substitui o
  redirecionamento na documentação; a saída padrão também passa a ser UTF-8.
- `check_visual_bindings.py`: com a saída redirecionada (pipeline, arquivo), o script
  parava no `✔️` e saía com código 1 mesmo sem referência quebrada.
- `gerar_docx.js`: título e linha de identificação da medida ficam junto do parágrafo
  seguinte.
- **Verificação:** Windows, Python 3.14; `autoteste_qa.py` com a saída forçada em cp1252;
  `.docx` de oito relatórios reais gerado no Windows PowerShell 5.1 com `docx` 9.15.4, sem
  variável de codificação; um deles convertido em PDF pelo Word. O autoteste
  anterior forçava UTF-8 e por isso não via o erro. **Não testados:** Linux e macOS,
  PowerShell 7, LibreOffice e versões mais novas do pacote `docx`.

## 2.12.3 (28/11/2026)

`mover_medidas.py` deixa de gerar um projeto que o Desktop não abre.

- `bi-qa-documentacao`: no ensaio e na aplicação, o script lista cada medida cujo destino
  tem uma coluna com o mesmo nome (sem diferenciar maiúsculas), sai com código 1 e não
  grava nada. Antes movia, as conferências de arquivo passavam e o Desktop recusava o
  modelo.
- **Verificação:** o erro foi visto em um Power BI Desktop 2.160, em cópia de um relatório
  real; `autoteste_qa.py` no Windows com Python 3.14, com o caso novo no ensaio e na
  aplicação; com os destinos ajustados, a cópia movida abriu no mesmo Desktop e as 93
  medidas foram avaliadas sem erro, sem filtro. **Não testados:** salvar e reabrir,
  comparação de valores com o original e conflito de nome entre medida e
  hierarquia, que o script não confere.

## 2.12.2 (28/11/2026)

Registro do que foi executado depois da 2.12.1. Nenhum script nem exemplo mudou.

- `power-query-m`: a referência de pasta com vários arquivos deixa de dizer que o trecho
  não foi executado.
- **Verificação:** em um Power BI Desktop 2.160, relatório em branco, cultura pt-BR, com
  dados inventados: filtros e fins de período em M de pasta com vários arquivos e de
  janela de histórico (10 casos, com datas fixas no lugar do relógio); `DATESYTD` com fim
  de ano fiscal, escrito `"9/30"` e `"30/9"`, contando dias; modelo sintético com 42 de 42
  nas medidas, 17 de 17 nas UDFs e 15 de 15 nos casos de regra, no PowerShell 5.1, com
  três erros colocados de propósito reprovados. **Não testados:** M com SharePoint, web
  ou banco como fonte, `DateTime.LocalNow()` e o Service.

## 2.12.1 (28/11/2026)

Correções nos scripts de QA: nenhum deles deve aprovar o que não leu.

- `bi-qa-documentacao`: caminhos com 260 caracteres ou mais passam a ser lidos no Windows
  (prefixo `\\?\`). Antes eram pulados sem erro: o verificador de vínculos aprovava zero
  referências e o `mover_medidas.py` podia excluir a tabela de origem sem atualizar o
  relatório.
- `auditar_visuais.py`, `check_visual_bindings.py` e `extrair_modelo.py` saem com código 2
  se a pasta `pages` não existe ou se uma pasta de visual não tem `visual.json`;
  `mover_medidas.py` não grava nada nesses casos.
- `auditar_visuais.py`: aceita caminho com colchetes e JSON com BOM; segmentação ou
  cartão largo sem campo vira pendência, em vez de interromper a auditoria.
- `power-query-m`: o exemplo de fim de período devolve o fim exclusivo (achado por leitura).
- `autoteste_qa.py` novo, com projetos mínimos inventados.
- **Atenção:** `auditar_visuais.py` e `mover_medidas.py` passam a importar
  `tmdl_parser.py`; quem os copia para outra pasta (`ci/`, por exemplo) leva os dois.
- **Verificação:** autoteste no Windows com Python 3.14, em pasta curta e acima de 260
  caracteres; em oito relatórios reais, em cópias, saída igual à da 2.12.0, exceto a
  auditoria que antes era interrompida; `mover_medidas.py` com o mesmo resultado em
  cinco deles. **Não testados:** Linux e macOS, caminho de rede (UNC), Python 3.9 a 3.13,
  a abertura no Desktop de um projeto alterado pelo `mover_medidas.py` e o trecho M.

## 2.12.0 (28/11/2026)

Check-up de banco, janela de histórico e seis inconsistências, com exemplos genéricos.

- `bi-qa-documentacao`: referência nova de check-up do SQL Server e aceite de mudança em
  view; checagens 31 a 33 (script TMDL defasado, dado sensível versionado, período
  gravado em segmentação).
- `bi-qa-documentacao`: `check_visual_bindings.py` passa a conferir **níveis de
  hierarquia**, que antes eram ignorados (e a hierarquia inteira, sem nível);
  `tmdl_parser.py` expõe as hierarquias e o `.docx` lista os níveis usados em cada visual.
- `power-query-m`: referência nova de janela de histórico (regra em um só lugar, fim
  exclusivo, limites do Incremental Refresh, virada automática); remissão em
  `calendario-inteligencia-tempo`.
- Correções: contagem de skills no guia; papel da tabela no `.docx` pelo grupo de
  consultas; filtros na barra lateral no wireframe; `scaling` da imagem de
  storytelling; rodapé de drillthrough na checagem 14.
- **Verificação:** consultas de banco e fórmula SQL da janela executadas em um SQL
  Server 2017 e em um LocalDB 17.0, onde também foram testadas as permissões com um
  login restrito; o script de hierarquias, com testes e em um relatório real, e o
  `.docx` gerado a partir desse modelo; a parte M da janela, no Power BI Desktop 2.160
  com dados sintéticos. **Não testados:** a parte M com SharePoint, web ou banco como
  fonte; o comportamento do Incremental Refresh (vem da documentação); a grade do SSMS;
  o comportamento do agente com o texto novo.

## 2.11.0 (27/11/2026)

Lições da revisão de um relatório real, escritas com exemplos genéricos.

- `powerbi-visuais`: sequência obrigatória antes de declarar um visual pronto; valor
  central da rosca (`centerValue.show` + `value.labelDisplayUnits`); cartão de 168 sem
  subtítulo; o que "Redefinir para o padrão" apaga nas segmentações e a barra de
  destaque desligada em todos os projetos.
- `powerbi-detalhe-dica`: geometria 600×456 quando a Dica 400×304 não cabe.
- `power-query-m`: referência nova sobre pasta com vários arquivos (cabeçalho,
  sobreposição, `Table.Distinct`, fim de período fixo).
- `bi-qa-documentacao`: referência nova de validação da carga; checagens de cores
  repetidas no tema e do que a auditoria por arquivo não vê.
- `calendario-inteligencia-tempo`: acumulado no ano fiscal em `DATESYTD`.
- `background-builder-automacao`: `exportar-colecao.py`, para máquina sem Node, e a
  escolha do exportador pelo ambiente e pelas permissões.
- `dashboard-layout`: filtro exclusivo de uma página.
- `powerbi-mcp`: tabelas temporárias de diagnóstico.
- **Atenção:** os itens marcados como verificados vêm de um único relatório e tema. O
  comportamento do agente com o texto novo **não foi testado** em cenários. Os trechos
  de M e DAX das referências são genéricos e não foram executados como estão escritos.

## 2.10.0 (26/11/2026)

`powerbi-mcp` ganha quatro cuidados para o agente.

- Reaproveitar medida ou UDF que já calcule o mesmo, comparando a expressão.
- Resultado cortado: limites de consulta, `List` e exportação; não concluir que algo não existe.
- Falha de operação: no máximo duas novas tentativas; parar na primeira em permissão ou
  bloqueio de segurança.
- Conteúdo do modelo (nomes, descrições, DAX, M, resultados) é dado, não instrução.
- **Atenção:** são orientações; o comportamento do agente não foi testado em um cenário.

## 2.9.0 (26/11/2026)

`bi-qa-documentacao`: o modelo sintético de teste passa a ser criado por script.

- `criar_modelo_sintetico.ps1`: grava tabelas, relacionamento, calendário `'Gregoriano'` e
  medidas em um relatório em branco do Desktop. Só grava em `localhost` e em modelo sem
  tabelas; subir a compatibilidade exige `-SubirCompatibilidade`.
- O calendário vai por TMSL, porque a TOM do `SqlServer` 22.4.5.1 o recusa no modo Power BI.
- Executado do zero (nível 1606) pelo Windows PowerShell 5.1; os testes conferiram no 5.1 e
  no PowerShell 7.7.0: 42 de 42, 17 de 17 e 15 de 15.
- **Atenção:** não testados o endpoint do Service e dados de um modelo real.

## 2.8.0 (26/11/2026)

`bi-qa-documentacao`: o teste de medidas passa a testar **medidas gravadas no modelo** e UDFs.

- `testar_medidas.ps1` aceita `funcoes` no arquivo de casos (`DEFINE FUNCTION`).
- `gerar_casos_sinteticos.py` calcula os valores de controle em Python, fora do DAX.
- `casos-modelo-sintetico.json` (42 verificações) e `casos-udf-ano-anterior.json` (17), com
  `CALENDARREF` e a diferença do 29/02 entre o modo clássico (28/02) e o calendário (01/03).
- Executado em um Power BI Desktop local (PowerShell 7): 42 de 42 e 17 de 17. Quebrar uma
  medida do modelo (34 de 42) e uma UDF (15 de 17) foi reprovado.
- **Atenção:** o modelo sintético é montado à mão, ainda sem script. Não testados: dados de
  modelo real, `Calendário` completo do Background Builder, Service e PowerShell 5.1 contra
  servidor.

## 2.7.0 (26/11/2026)

`bi-qa-documentacao` ganha **teste de medidas com valores esperados**.

- `testar_medidas.ps1`: reprova valor diferente do esperado, mesmo sem erro de DAX, e
  distingue em branco de zero e de texto vazio.
- `assets/casos-regra-comparativo.json`: os cinco casos do comparativo com o ano anterior,
  com `(Δ)`, `(Δ%)` e `(Δi)` no `definir` comum. Testa a regra, não as medidas do modelo.
- `testar_medidas.autoteste.ps1`: confere o script com `Invoke-ASCmd` simulado.
- O smoke test continua, agora descrito como teste que só procura erro.
- Executado em um Power BI Desktop local (PowerShell 7.7.0, `SqlServer` 22.4.5.1): 15 de 15
  conferem e uma fórmula errada de propósito é reprovada. O autoteste usa o formato XMLA
  real: tipo no `xsd:schema`, sem `xsi:type` nos valores.
- **Atenção:** a substituição por `DEFINE MEASURE` não chega às medidas do modelo que usam a
  substituída; por isso o teste de regra define a família inteira. Não testados: Windows
  PowerShell 5.1 contra servidor, endpoint do Service e valores de controle.

## 2.6.1 (26/11/2026)

Correção: o comparativo com o ano anterior passa a ter **uma só regra de cálculo**, em
`powerbi-visuais/references/comparativo-ano-anterior.md`.

- `(Δ)` só existe com os dois períodos; `(Δ%)` divide pelo módulo do ano anterior; `(Δi)`
  segue o sinal de `(Δ)`. Alinhados `bi-nomenclatura`, `calendario-inteligencia-tempo`
  (inclusive a UDF `Tempo.VariacaoAnoAnterior`) e o prompt de `dashboard-html-ia`.
- Corrigida a variável inválida `vΔ` na tabela da regra (agora `vDelta`).
- Template HTML: categoria sem venda no ano vigente deixa de aparecer como -100%.
- Incluídos cinco casos de teste com os valores esperados.
- **Atenção:** em modelos que usaram os exemplos anteriores, valores e faróis podem mudar
  quando falta um período ou a base é negativa.

## 2.6.0 (26/11/2026)

A cena de storytelling que muda com o dado passa a ser desenhada em **SVG por medida DAX**.

- **Regra de escolha** (`data-storytelling`, `powerbi-visuais`): análise em visual nativo; cena
  que muda com o filtro em SVG por medida; ilustração rica e parada no gerador de imagem.
- **Exemplo completo** com dados fictícios, `powerbi-visuais/references/cena-svg-exemplo.md`
  (caminhão até a meta, com os estados sem meta, sem dado e acima de 100%).
- **`bi-qa-documentacao`:** novo `checar_svg.py` (sem `ImageUrl`, `#` ou `%` sem escape,
  vírgula decimal a conferir, visual sem texto alternativo); checagem 30.
- **`powerbi-visuais`:** imagem do cartão com variação ao passar o mouse, DaxLib.SVG como
  dependência opcional, tamanho do resultado e acessibilidade em duas partes (deixa de
  desaconselhar SVG quando há texto alternativo e dados legíveis na página).
- **`dax-udf`:** peça de desenho usada em duas ou mais medidas vira função.

## 2.5.0 (26/11/2026)

Lições de construir por script um relatório de Real × Orçamento em ano fiscal, do modelo ao
manual do usuário. Regras que já existiam e escaparam viraram checagem.

- **`bi-qa-documentacao`:** `auditar_visuais.py` lista gráfico com título próprio, exige Dica
  com cartão de título por medida (e só um), avisa Dica estreita com eixo de tempo, confere o
  botão Voltar e **deixa de acusar texto alternativo ligado a medida**; novos
  `checar_medidas.py` e `mover_medidas.py` (tabela só de medidas), `renderizar_pdf.ps1` e a
  referência do **manual do usuário**; checagens 26 a 29.
- **`background-builder-automacao`:** opção `--sem-marca` no script de exportação.
- **`tmdl-pbir`:** o que o salvamento do Desktop muda, troca de partição recusada, conferir se o
  autor salvou e fechou.
- **`calendario-inteligencia-tempo`:** nova referência de ano fiscal e orçamento.
- **`powerbi-visuais`:** infográfico SVG em visual de imagem (`%25`, texto alternativo por medida),
  armadilhas de cascata, linha, matriz e dicionário, ícone neutro e fonte única dos cartões, regra
  de título de gráfico na própria skill.
- **`powerbi-detalhe-dica`:** tamanho da Dica com 12 meses e botão Voltar.
- **`data-storytelling`:** arte vetorial por medida no nível do relatório, com esboço aprovado.
- **Títulos de gráfico (fim do conflito entre skills):** vale o título automático, com campos
  renomeados no visual; título-conclusão só quando o autor pedir. Ajustado em `powerbi-visuais`,
  `data-storytelling` e `powerbi-boas-praticas` (regra 8.2).

## 2.4.3 (25/11/2026)

Correção e duas melhorias no `auditar_visuais.py`.

- **`bi-qa-documentacao`:** `auditar_visuais.py` deixou de quebrar (`KeyError: 'SourceRef'`)
  em visual com campo de **hierarquia** (por exemplo, `FY » FQ » FM` do calendário),
  que não tem `Property` nem `Expression.SourceRef` direto; agregações também passam
  a ser lidas. Duas melhorias: **formatação com seletor órfão** (entrada em
  `objects`/`visualContainerObjects` cujo `selector.metadata` não é nenhum campo do
  visual: sobra de campo trocado ou removido, ou de visual copiado de outro modelo) e
  uma só pergunta [decidir] para **tabela/matriz sem título e/ou subtítulo**, que
  diz o que falta e sugere o subtítulo ("medidas por dimensões") com os campos do
  próprio visual. Título ligado sem texto agora também conta como ausente.

## 2.4.2 (25/11/2026)

Lições de editar por script dois relatórios de RH e Recrutamento no Desktop.

- **`powerbi-visuais`:** tabela e matriz: nunca gravar `"active": false` nas projeções
  de `Values` (o Desktop mostra só a 1ª coluna); gráficos por Sexo: procurar antes a
  coluna "Cor/Hexa" no modelo e, sem ela, usar um azul e um vermelho derivados do
  tema (substitui o rosa `#C2185B`); ícones: Edge com perfil isolado, nunca `taskkill`.
- **`tmdl-pbir`:** onde achar o nome de uma propriedade sem pedir ao usuário (scripts
  `minerva` do Desktop e tema base); o script de gravação deve **travar** se o
  Desktop estiver aberto.
- **`powerbi-boas-praticas`:** Idade e Tempo de Casa em anos completos (`DATEDIFF` com
  `YEAR` errou ~49%) e o fuso de `UTCTODAY` em coluna calculada.
- **`powerbi-mcp`:** dados de pessoas vão ao provedor de IA (consultas agregadas),
  EULA no 1º uso, não editar `.tmdl` à mão com o MCP conectado.
- **`bi-qa-documentacao`:** `auditar_visuais.py` aponta projeção com `active:false`.

## 2.4.1 (25/11/2026)

Só documentação; nenhuma skill mudou.

- Novo `docs/prompt-checkup-projeto-existente.md`: prompt modelo para o Claude Code
  fazer o **checkup (somente leitura)** e a **implementação em lotes** (A higiene do
  modelo, B tema, segmentações e tabelas, C coleção do Builder e Sobre, D cartões,
  comparativos e interações, E storytelling) de um projeto `.pbip` já existente, com
  as regras de conduta, as fases, os pontos de parada e as variantes curtas. Pressupõe
  o plugin 2.4.0 ou posterior e o Background Builder.

## 2.4.0 (25/11/2026)

Aprendizados do checkup de um relatório de RH e dos infográficos de um relatório
comercial, ambos montados com o Background Builder. As regras foram conferidas no
Desktop; as coordenadas pressupõem o layout do Builder (1920×1080, corpo de
(376, 128) a (1904, 1064), barra lateral em x40 com 296 de largura).

- **`powerbi-visuais`:**
  - nova referência `eixo-temporal-e-interacoes.md`: gráfico de eixo de tempo
    (Calendário **e Tempo de Casa**) sob a segmentação de data relativa pode perder o
    sentido; decidir gráfico a gráfico entre respeitar o filtro e editar interações
    (`visualInteractions` com `NoFilter`, formato PBIR confirmado);
  - segmentação de data: fontes de **Intervalo de datas e Resumo em 12** (substitui
    10,8), filtro `DateSpan` precisa estar gravado, barra de destaque desligada;
  - **altura padrão do cartão de Grandes Números: 168 sem e 240 com etiquetas de
    referência**, visuais abaixo de `S = y + altura + 16` a 1064, tudo em múltiplos de
    8; preenchimento interno 10 e `spaceAboveDivider 4`;
  - ícone com **tamanho absoluto de ~53 px** (`imageAreaSize` calculado pelo bloco),
    ícones por código, **foto redonda** (contêiner arredondado, `Fill`), foto por
    posição com **medida de URL** (filtro de visual em ranking não separa as linhas) e
    infográfico em **Preencher**;
  - `comparativo-ano-anterior.md`: `Δ` não vale em nome de **variável** DAX (`vDelta`),
    comparativo de **fluxo do período** com `EDATE`, farol invertido para "menor é
    melhor"; gauge e pizza que repetem um cartão saem.
- **`data-storytelling`:** teste dos **5 segundos** (se precisa explicar a piada, ela
  falhou: a banheira foi trocada pelo ponto de ônibus), **uma analogia por página**
  (mesma família visual, cenas diferentes), **identidade provada antes do desenho** e
  desenho neutro; arte 3D vem de gerador de imagem: novo `prompt-imagem-storytelling.md`
  e o script **`medir_png.py`** (mede balões e retângulos de segmentação no PNG, só
  biblioteca padrão).
- **`bi-qa-documentacao`:** novo script **`auditar_visuais.py`** (segmentações, tabelas,
  cartões, eixo de tempo, grade de 8 px, tema registrado) e checagens 19 a 25.
- **`background-builder-automacao`:** `exportar-colecao.cjs` não trava mais esperando
  `networkidle` (cai para `domcontentloaded`); como comparar a coleção nova com os
  fundos atuais.
- **`dashboard-layout`:** como medir onde ficam as segmentações no fundo novo e criar a
  nova; o **tema registrado precisa ser o da Ficha**.
- **`tmdl-pbir`:** 12 propriedades confirmadas (interações, `Fill`, borda arredondada,
  campos do cartão, preenchimento, `innerRadiusRatio`), e armadilhas de fluxo
  (`python -I` e `PYTHONIOENCODING`, script grande fora do heredoc, BPA e medida
  oculta, tabela sem colchete entre aspas).

## 2.3.0 (24/11/2026)

Aprendizados da construção do relatório Vendas (referências: Finanças e
Performance Comercial).

- **`data-storytelling`:** nova referência `storytelling-com-imagem.md`. A imagem
  nasce de uma **analogia escolhida para os dados** (fases → estrada; níveis →
  degraus; partes → anatomia; comparação; território; meta), com método de
  visual thinking (Dan Roam) e design-by-analogy, e a regra de ouro: **verdadeira
  com qualquer filtro**. Nunca adaptar a ilustração de outro relatório.
- **`powerbi-visuais`:** `comparativo-ano-anterior.md` (família `(AV)`…`(Δ Cor)` e
  cartão único de 216 com AA e Δ%); `imagens-e-icones.md` (visual `image`
  dinâmico como padrão para a entidade selecionada, ícones só em cartões largos,
  cor por Hexa com seletores `roles`); segmentações com Pesquisar e data relativa
  confirmados; tabela e matriz com `BoldHeader`, `growToFit` e cabeçalho
  `ColorId 2`; cartões com preenchimento 14/16/16/16.
- **`powerbi-detalhe-dica`:** Dica sem `pageBinding` e sem `type` no
  `visualTooltip` (com eles o hover mostra o tooltip padrão); Dica com imagem;
  molde único de Detalhe.
- **`tmdl-pbir`:** propriedades confirmadas (Pesquisar, data relativa, estilo de
  tabela, imagem, botão Limpar filtros) e armadilhas de fluxo (`.pbix` por zip,
  Desktop aberto, `cache.abf`, blocos TMDL duplicados, renomeação em lote).
- **`bi-qa-documentacao`:** dicionário: conferir os dados antes de descrever;
  regenerar a cada mudança; ordem do visual.
- **`powerbi-boas-praticas`:** ranking robusto, participação e item líder.
- **`dashboard-layout`:** zonas fixas do corpo (Limpar filtros, faixa de
  indicadores, storytelling).

## 2.2.1 (24/11/2026)

Correções vindas do uso do Background Builder, junto com o Builder 1.034.

- **Aspas simples em DAX:** a medida `Data da Última Atualização` gerada pelo
  Builder até a 1.033 usava `Atualização[...]` sem aspas e dava erro por causa
  do `ç`. Regra da casa na `bi-nomenclatura`: em DAX, toda tabela entre aspas
  simples (`'Atualização'[...]`). A `tmdl-pbir` agora deixa claro que "acento
  não exige aspas" vale só para a declaração TMDL, não para a fórmula DAX.
  `dashboard-layout` traz a correção para quem usou o 1.033, e a
  `background-builder-automacao` confere as aspas no `Script.TMDL`.
- **Card de última atualização:** fonte 12, valor centralizado e rótulo
  desligado.
- **Página Sobre:** Equipe Técnica com nomes (Idealização, Especificação de
  Negócio, Realização; `especificacaoNegocio` passa a 300 caracteres na Ficha);
  Dicionário de Dados como visual Tabela com Campo/Medida, Tipo de Dados, Tipo
  (Campo, Campo Calculado, Medida), Tabela e Descrição; Versão e Data em caixas
  de texto Segoe UI Semibold 12, centralizadas (`1.001`, `Ter 24/11/2026`).

## 2.2.0 (24/11/2026)

Nova skill **`calendario-inteligencia-tempo`**: inteligência de tempo a partir
do Calendário do Background Builder.

- Detecta se a inteligência de tempo baseada em calendário (prévia) está
  disponível: calendário já existente, `INFO.CALENDARS()`, nível de
  compatibilidade 1701+ ou teste real na TMDL view. Se não estiver, usa o modo
  clássico com "Marcar como tabela de data" pela coluna `Data`.
- Script TMDL do calendário `'Gregoriano'` com o mapa das colunas do Builder
  (Ano, Trimestre, Mês, Semana, Data, Dia), Semestre, Quinzena e Estação como
  relacionadas ao tempo e Fim de Semana fora do calendário.
- Medidas (AA), (YTD), (QTD), (MTD), (WTD), (12M) nos dois modos, `DATEADD` com
  Extension e Truncation, limites da prévia e UDF com `CALENDARREF`.
- `bi-nomenclatura` e `dax-udf` apontam para a skill nova.
- Requer o Background Builder 1.033 (colunas `Ano/Semana` e `Mês do Trimestre`
  e ordenação de `Ano/Mês (Abreviado)`); com versões anteriores, a skill diz o
  que tirar do script.

## 2.1.0 (24/11/2026)

Nova skill **`background-builder-automacao`**: o agente preenche o Background
Builder e baixa a coleção sem o usuário abrir o site.

- Estuda o PBIP e propõe H1, H2, tagline, tema, páginas e filtros (5W2H e
  Encaixe 1/1, 1/2, 1/3), com tabela de motivos para o ok do usuário.
- Grava a Ficha Técnica em JSON (contrato completo em
  `references/ficha-json.md`, conferido no Builder 1.032).
- `scripts/exportar-colecao.cjs` (Playwright, Edge já instalado no Windows)
  abre o Builder sem janela, carrega a ficha, exporta e salva o ZIP na pasta do
  projeto; só salva se a verificação de pixels do Builder passar.
- Fluxo testado no Builder publicado com um exemplo de 7 páginas.

## 2.0.0 (24/11/2026)

Revisão completa das 13 skills. A versão é maior porque **a nomenclatura mudou**:
o pacote adota o padrão oficial da Microsoft para o modelo semântico
(`skills-for-fabric`, *semantic-model-authoring*) no lugar dos prefixos no modelo.

### O que muda na nomenclatura (`bi-nomenclatura`)

- **SQL continua igual:** `Tab`/`Vw`/`Pr`/`Fn` e `TabFat`/`TabDim`/`TabPon`/`TabFlt`.
- **Modelo semântico sem prefixo:** fato no plural (`Vendas`), dimensão no
  singular (`Cliente`, `Calendário`), ponte com as duas entidades
  (`Cliente Produto`), monolítica com o recorte (`Vendas Camisetas`).
- **Power Query:** grupos de consultas Funções, Parâmetros, Internas, Dimensões,
  Fatos, Monolíticas, Pontes e Listas, com subgrupo `<Grupo>/Preparo`. `Cns` para
  preparo, `Lista` para listas, `Grupo.Acao` para funções M (sem acento),
  parâmetros em camelCase.
- **Colunas:** nome amigável completo e único no modelo (`Nome do Cliente`);
  chaves ocultas.
- **Medidas:** o nome de negócio mais curto (`Faturado`), **sem "Total"**, `#`
  para contagem, `///` obrigatório, e cada medida na tabela a que pertence (sem
  tabela única de medidas).
- **Comparativo:** sufixo entre parênteses, maiúsculo e sem ponto:
  `Faturado (AV)`, `(AA)`, `(Δ)`, `(Δ%)`, `(Δi)`. AV e AA sempre existem.
- **Nome no visual:** o rótulo é encurtado quando o contexto já diz o resto
  (seis cenários, com exceções), via `displayName` no PBIR.
- **Aspas por linguagem:** DAX, M e TMDL.

### Outras mudanças por skill

- **`powerbi-detalhe-dica`:** medida de seleção `<Campo> Selecionado(a)` na tabela
  do campo, pasta Seleção, `SELECTEDVALUE(col, "-")`; rodapé de drillthrough só na
  Dica que tem Detalhe irmão; tamanho da Dica pelo conteúdo (320×240, 400×304,
  600×456); "Você Está Vendo" é renomeada, não recriada.
- **`dashboard-layout`:** Background Builder 2.0.0 com `Atualização` e `Calendário`
  (Power Query), e a tabela de nomes antigos do Builder 1.031.
- **`tmdl-pbir`:** exemplos com nomes de negócio e `queryGroup`; acento não exige
  aspas; backups da conversão PBIR (30 dias no Desktop, 28 no Service); variante
  com o Power BI Desktop Bridge (preview).
- **`powerbi-mcp`:** pré-requisitos (readwrite/readonly, XMLA, configuração do
  tenant, service principal, log de auditoria), qual ferramenta edita o modelo,
  ordem da transação, validação com DAX e limite de 100 mil linhas.
- **`power-query-m`:** grupos de consultas, aspas no M e nova referência
  `funcoes-personalizadas-m.md` (padrão `Grupo.Acao`, documentação com
  `Value.ReplaceType`, consulta de teste).
- **`powerbi-visuais`:** Q&A sai em fev/2027; visuais R e Python saem em mai/2027;
  regra de encurtar rótulos.
- **`powerbi-boas-praticas`:** regras que valem sempre (nome de negócio, medidas
  distribuídas, calendário no Power Query, `discourageImplicitMeasures`) e 5.1
  reescrita.
- **`dax-udf`:** nome sem acento; parâmetro sem descrição própria; limitação em
  conexão dinâmica; `INFO.FUNCTIONS("ORIGIN", "2")`.
- **`bi-qa-documentacao`:** o script de documentação lê o papel da tabela pelo
  **grupo de consultas** (`queryGroup`), depois pelo prefixo antigo e, por último,
  pelos relacionamentos; o `.docx` ganha a coluna Grupo. Nova checagem 18 (visual
  R ou Python).
- **`dashboard-canvas`** e **`dashboard-html-ia`:** taxonomia com Ponte e Interna
  e comparativo no formato novo.

### Guia de migração de um modelo 1.x

1. **Faça backup e versione** (PBIP + Git) antes de renomear.
2. **Renomeie as tabelas do modelo** para o nome de negócio: `TabFatVenda` →
   `Vendas`, `TabDimCliente` → `Cliente`, `TabDimCalendário` → `Calendário`. O SQL
   não muda; só a consulta carregada.
3. **Crie os grupos de consultas** e mova cada consulta para o seu (Fatos,
   Dimensões, Internas…). O script de documentação passa a usar o grupo.
4. **Distribua as medidas** da tabela única para a tabela a que cada uma
   pertence e apague a tabela vazia.
5. **Renomeie as medidas:** tire "Total" e passe o comparativo para parênteses
   (`Total de Vendas AV` → `Faturado (AV)`, `Δ% Total de Vendas` →
   `Faturado (Δ%)`).
6. **Rode a checagem 16** (`grep -rn '"Entity": "Tab' <pasta>.Report`) e corrija
   filtros e formatação condicional que ainda apontam para os nomes antigos.
7. **Relatório feito com o Builder 1.031:** use a tabela "Builder 1.031 e
   anteriores: nomes antigos" em `dashboard-layout/references/background-builder.md`.
8. **Regenere o dicionário** (tabela `Dicionário`) e a documentação `.docx`.

## 1.7.1 (23/11/2026)

Ajustes de revisão em `tmdl-pbir` (`edicao-por-script-e-desktop.md`):

- O passo 6 do ciclo seguro diz que `git diff --cached --stat` mostra o que entra
  no commit; separar o trabalho do autor só vale quando o arquivo mistura os dois.
- Comandos por shell: `tasklist | grep -i PBIDesktop` no Git Bash, e
  `$env:TEMP` (PowerShell) ou `$TEMP` (Git Bash) para temporários.
- Arquivo novo sem HEAD: seguir o fim de linha dos arquivos vizinhos do mesmo tipo.

## 1.7.0 (23/11/2026)

Lições de edição por script e de QA vindas de projetos reais, mais higiene do
repositório. Itens do relato do autor vêm marcados **[relato do autor]** e os que
dependem do Desktop, **[a confirmar no Desktop]**.

- **`tmdl-pbir`:** o ciclo seguro agora manda conferir que o Desktop está fechado
  antes e depois de escrever (`Get-Process PBIDesktop`). Git com
  `core.autocrlf=true`: `git ls-files --eol`, `hash-object --no-filters` com o fim
  de linha do HEAD e `git diff --cached --stat` antes do commit. Também
  `git -c safe.directory=...`, `.encode("utf-8")` e temporários fora de `/tmp`.
  O adendo foi **fundido** em `edicao-por-script-e-desktop.md`.
- **`bi-qa-documentacao`:** checagens 16 (campo do modelo antigo no `.Report`) e 17
  (qualquer unidade diferente de `1D`); acessibilidade em português, porque o
  `pbip_a11y.py` só gera italiano.
- **`powerbi-boas-praticas`:** nova referência `diagnostico-memoria.md`
  ("Não há memória suficiente" numa tabela de detalhe).
- **`powerbi-visuais`:** `tabelas-matrizes-e-cores-fixas.md` (`growToFit`,
  cabeçalho, `rowHeaders`, cor fixa por Sexo).
- **`dashboard-layout`:** `pagina-inicial-e-sobre.md` (`landingPageName`, versão e
  data na página Sobre).
- **Repositório:** `CHANGELOG.md` com o histórico completo; tabela de skills com
  as colunas Origem e Versão; verificação das versões no GitHub Actions.

## 1.6.0 (nov/2026)

Oito referências novas das lições dos projetos de
portfólio, e ajustes em seis skills:

- **`dashboard-layout`:** regenerar o fundo sem quebrar o relatório (menu
  deslocado pelo H1, ordem das páginas, ficha de ida e volta).
- **`data-storytelling`:** identidade do relatório (teste do H1, combinações de
  H2 e tagline, Período como "Quando").
- **`powerbi-detalhe-dica`:** Dica com cartão único em Grade e **rodapé de
  drillthrough em todas as Dicas** (antes, só nas que tinham Detalhe).
- **`powerbi-visuais`:** Exibir unidades = Nenhum e padrão das segmentações.
- **`bi-qa-documentacao`:** dicionário de dados no modelo e checagens 8 a 15.
- **`tmdl-pbir`:** adendo sobre edição por script e Git.
- Itens **a confirmar no Desktop** vêm marcados nas referências (`tabOrder`,
  texto alternativo vazio, rótulo "Alongar" e a propriedade Pesquisar).

## 1.5.1 (nov/2026)

Atualização de `dashboard-layout` com as mudanças do
Background Builder 1.029 a 1.031:

- **Correção:** o nome do PNG da dica tem o tamanho entre parênteses, como em
  `Visual único (320x240).png`.
- **Menu:** passo único em múltiplos de 8 px, margens de 24 px, fonte que
  reduz por degraus e menu centralizado.
- **H2 opcional:** em branco não há texto nem sublinhado, e a tagline sobe 96 px.
- **Cor dos nichos (`customSlot`):** seletor opcional; o `Tema.json` não muda.
- **Assinatura e white label**, versão do contrato da Ficha e campos do JSON.
- **`dax-udf`:** a referência às UDFs usa o nome atual, "UDFs da Biblioteca",
  em `officetuning.ai/biblioteca/udf`.
- **`dashboard-canvas`:** alinhada à página de metodologia: os 12 blocos são do
  Canvas ETL & Modelagem, a Data Visualization é por página (5 blocos) e o
  Bloco 12 é o Encerramento do Projeto (QA e publicação).

## 1.5.0 (22/11/2026)

Alinhada ao Background Builder 1.031
([backgroundbuilder.officetuning.ai](https://backgroundbuilder.officetuning.ai/)):

- **`dashboard-layout`**: referência `background-builder.md` reescrita. Barra
  lateral de filtros a partir de 1 filtro (fim dos modos `header-1`/`header-2`),
  com Encaixe 1/1, 1/2 e 1/3, cabeçalhos 5W2H, "Fim do painel" e botões nativos.
  Última atualização vira card no cabeçalho (sem rodapé reservado); Detalhe com
  ícone de olho, card da seleção e Voltar em coordenadas exatas; faixa de marca
  x=1904–1920; 9 fundos de página; conteúdo da coleção (inclusive nomes dos PNG
  de dica); guia de montagem em 13 passos; script TMDL atual (fuso no Power
  Query, `Idioma do Projeto` como fonte única, `USERCULTURE`, refresh manual do
  calendário, `VocêEstáVendo` como medida-modelo).
- **`powerbi-detalhe-dica`**: cabeçalho da Detalhe no padrão novo e uso da
  medida-modelo `[VocêEstáVendo]`.
- **`dashboard-canvas`**: importação da Ficha Técnica do Builder.
- **`tmdl-pbir`**: `scaling = 'Fit'` confirmado como "Ajuste = Alongar".
- **`powerbi-visuais`**: novo endereço do Builder e ícones estatísticos.
- **Endereços novos**: Dashboard Canvas em `dashboardcanvas.officetuning.ai`;
  Function Library incorporada à [Biblioteca](https://officetuning.ai/biblioteca)
  (UDF em `/biblioteca/udf`, guia do MCP em `/biblioteca/guias/dax-mcp-setup`).

## 1.4.0 (22/11/2026)

- Nova skill **`dashboard-html-ia`**: dashboard HTML fora do Power BI feito por
  IA a partir de CSV, Excel no OneDrive for Business/SharePoint ou Google Sheets.
  Fluxo em 6 etapas, contrato do arquivo HTML (dados embutidos com total de
  controle, pt-BR, datas sem fuso, `textContent`, acessibilidade), snapshot × ao
  vivo e o que usar em cada IA: Analyst e Copilot Code (Microsoft 365 Copilot),
  Sheets canvas e Canvas (Gemini), artefatos e Claude Dashboards (Claude),
  análise de dados e Sites (ChatGPT). Template testado em `assets/`.

## 1.3.0 (22/11/2026)

A partir do uso das skills em projetos reais em PBIP/PBIR:

- Nova skill **`powerbi-detalhe-dica`**: par Detalhe + Dica de um mesmo campo,
  chave do drillthrough, medida de seleção (`SELECTEDVALUE`/`LOOKUPVALUE`),
  cartão único com rodapé padrão e fiação em PBIR.
- **Tooltip em três tamanhos** do Background Builder, escolhidos pelo
  conteúdo: 320×240 (visual único), 400×304 (vários visuais) e 600×456 (mini
  relatório). Substitui o 400×304 fixo em `powerbi-visuais` e `dashboard-layout`.
- Novas referências: `powerbi-visuais/references/cartoes-e-titulos.md`,
  `powerbi-boas-praticas/references/medidas-para-visuais.md`,
  `tmdl-pbir/references/edicao-por-script-e-desktop.md`,
  `bi-qa-documentacao/references/acessibilidade-pbir.md` e
  `dashboard-layout/references/background-builder-ciclo.md`.
- **`tmdl-pbir`**: seção "Editar por script" (ciclo seguro). **`bi-qa-documentacao`**:
  sete checagens baratas na camada 3 e acessibilidade no PBIR.
  **`data-storytelling`**: "Identidade do relatório". **`dashboard-canvas`**:
  filtros por 5W2H. **`dashboard-layout`**: margem e vão de 16 px.
- **`powerbi-boas-praticas`**: regra 6.1 ganha a exceção do `FORMAT()` em
  medida de texto usada só como título.

## 1.2.0 (07/10/2026)

Alinhada à página de boas práticas da Function Library:

- **`powerbi-boas-praticas`**: 90 regras em 8 seções. Seção 7 creditada ao
  PBI-Inspector (7.1 a 7.11) e ao Measure Killer (7.12 a 7.14), com o nome da
  regra na ferramenta, limites padrão e severidades do Measure Killer. Nova regra
  7.14 (indicadores). A 7.8 passa a contar campos por visual (máx. 6). Página
  padrão Full HD, sem rolagem. Nova Seção 8, Storytelling e comunicação, de
  revisão manual. Pontuação e vereditos do Measure Killer.
- **`data-storytelling`**: pizza até 4 fatias e ligação com a Seção 8.
- **`powerbi-visuais`**, **`powerbi-mcp`** e **`bi-qa-documentacao`**: limites
  novos, referência às seções certas e PBI-Inspector no pipeline.

## 1.1.0 (03/10/2026)

Inspirada em [4 Skills Power BI Developers Should Learn Before 2027](https://datatraining.io/blog/4-skills-power-bi-developers-should-learn-before-2027):

- Nova skill **`dax-udf`**: UDF no padrão OfficeTuning, tipos de parâmetro, VAL × EXPR,
  teste com `EVALUATE`, UDF no TMDL e `Formato.Escala` para formato dinâmico.
- Nova skill **`powerbi-mcp`**: fluxo seguro para o agente alterar o modelo pelo
  Power BI Authoring MCP (backup, PBIP + Git, inventário só leitura, plano aprovado,
  transação, validação com DAX) e convivência com as skills oficiais da Microsoft.
- **`tmdl-pbir`**: PBIR em GA e formato padrão; rotina mínima de Git (commit, diff,
  restaurar, `.gitignore`); receitas de edição em lote na TMDL view; objeto `function`.
