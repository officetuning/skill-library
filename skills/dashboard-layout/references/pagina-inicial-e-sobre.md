# Página inicial e página Sobre

Padrão sugerido pelo autor (convenção, não regra universal).

## Página de abertura
- A página **Início** é a página de abertura do relatório: grave-a como
  `landingPageName`. Procure o nome da propriedade em um relatório já salvo pelo
  Desktop antes de editar, e confirme ao reabrir que o relatório abre nela.
- `activePageName` não deve apontar para página oculta (ver
  `tmdl-pbir/references/edicao-por-script-e-desktop.md`).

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
- Cartão Equipe Técnica com **nomes**: Idealização (idealizadores),
  Especificação de Negócio (especificadores de negócio) e Realização
  (realizadores).
