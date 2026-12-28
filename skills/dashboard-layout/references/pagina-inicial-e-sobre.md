# Página inicial e página Sobre

Padrão sugerido pelo autor (convenção, não regra universal).

## Página de abertura
- A página **Início** é a página de abertura do relatório: grave-a como
  `landingPageName`. Procure o nome da propriedade em um relatório já salvo pelo
  Desktop antes de editar, e confirme ao reabrir que o relatório abre nela.
- `activePageName` não deve apontar para página oculta (ver
  `tmdl-pbir/references/edicao-por-script-e-desktop.md`).

## Texto que mora na imagem do fundo
Os **títulos das seções da Sobre** (Aviso Legal, Fonte de Dados, Equipe Técnica, Dicionário, Versão)
são desenhados no PNG do fundo, não em caixa de texto: uma busca nos arquivos da página não os acha.
Ao acrescentar uma linha numa seção (por exemplo, uma observação sobre a fonte), a caixa vizinha precisa
caber **antes** do título seguinte, e só a captura de tela mostra a folga. Use a posição do `layout.json`
da coleção como limite, reduza o respiro de cima da caixa (preenchimento 0) e a fonte antes de aumentar
a altura, e capture a Sobre de novo. **[verificado: dez/2026]**

## Aviso Legal da Sobre (Builder 1.035 e 1.036)
O aviso ocupa a **linha inteira** da Sobre (até 6 linhas; o cartão Nota deixou de existir; Fonte de Dados e Equipe
Técnica dividem um cartão; a Versão fica alinhada). O texto é o padrão do idioma ou o `avisoLegal` da Ficha
(`background-builder-automacao`, `ficha-json.md`). Ele mora no PNG: depois de exportar, **abra a Sobre** e confira que
o texto coube. Dados fictícios, públicos ou de cliente pedem texto próprio, aprovado pela pessoa.

**Aviso Legal, Fonte de Dados e Equipe Técnica nunca viram caixa de texto por cima do fundo.** Texto que mudou se
muda na Ficha (`avisoLegal`, `dataSources`, `idealizacao`...), exporta e troca o PNG. A Fonte tem **três linhas** ao
todo: frase que quebra ocupa duas, e o que passa vira "…". Olhe o PNG.

## "Feito com" na Sobre (opcional, Builder 1.043)
`feitoCom` na Ficha credita as ferramentas e IAs que construíram o relatório; `feitoComLink` desenha um convite discreto.
Com ele, a Sobre muda de posições, lidas do `layout.json`, menos a tabela do dicionário, que
`posicionar_dicionario.py` coloca em (568, 592) 784×376 (`bi-qa-documentacao`, `dicionario-de-dados.md`); Versão em
(1672, 608) e Data em (1672, 656). Os três espaços de tempo recebem **só tempo medido**; sem medição, ficam vazios. O link
é um botão transparente com ação de URL. **[verificado no Desktop, dez/2026]**

## Versão e data na página Sobre
- A página **Sobre** informa a **versão** e a **data** da última atualização do
  relatório.
- **Atualize os dois a cada leva de edições** (feita por script ou à mão), no
  mesmo commit. Relatório com versão velha na página Sobre faz o leitor duvidar
  dos números.
- Se a versão vem de uma medida ou de um texto fixo, registre onde está no
  dicionário do modelo, para a próxima leva não esquecer.
- Formato: duas caixas de texto no cartão Versão, **Segoe UI Semibold 12,
  centralizadas** na largura e na altura. A caixa de texto não tem alinhamento vertical: use a
  posição do `layout.json` com preenchimento do contêiner **8 no topo** e 0 nos demais lados.
  **[verificado]** Versão com três casas depois do ponto (`1.001`, `1.002`...);
  data com dia da semana abreviado (`Ter 24/11/2026`).
- Ao gravar o alinhamento por arquivo, use o valor **minúsculo** que o próprio Desktop grava:
  `"horizontalTextAlignment": "center"` (também `left`, `right`, `justify`). `"Center"` com C
  maiúsculo é ignorado em silêncio e o texto fica colado à esquerda. **[visto no Desktop 2.161,
  dez/2026]** A auditoria acusa valor fora dessa lista.
- **Tabela do dicionário** no nicho Dicionário: `visualContainerObjects.background` e `.border` com
  `show = false` e `padding` **8 nos quatro lados** (sem isso a tabela cola na borda do cartão); sem
  título (o nicho já nomeia) e com os botões de ação desligados (`actionButtonSection` e `visualHeader`
  com `show = false`). **[visto no Desktop 2.161, dez/2026]** A auditoria confere os quatro itens.
- Cartão Equipe Técnica com **nomes**: Idealização (idealizadores),
  Especificação de Negócio (especificadores de negócio) e Realização
  (realizadores).
