# Gerador dos manuais do usuário e técnico

## Intenção
Hoje o manual do usuário é só um roteiro (o Claude monta o `.docx` do zero a cada vez) e o técnico é um
inventário. Alunos precisam sair com dois documentos de qualidade parecida entre si e com os manuais
que o autor já usa (projeto de Finanças do portfólio: só a estrutura serve de modelo).

## Objetivos
- Mesma estrutura em todo projeto; o que é fato sai do projeto, o que é explicação o Claude escreve.
- Sem Node nem pacote externo: só Python 3, que os scripts de QA já exigem.
- Imagens geradas por `capturar_relatorio.ps1`, sem pedir ao usuário.

## Não é objetivo
PDF obrigatório (conversão pelo Word é opcional), publicação do manual, tradução, editor visual,
imagem da Dica sobre o visual e do menu do botão direito.

## Peças
1. **`gerar_manual.py usuario|tecnico`**: lê o PBIP, o arquivo de texto e a pasta de capturas; grava
   o `.docx` (biblioteca padrão: `zipfile`), com capa, sumário até o nível 2, estilos de título
   nativos, tabelas com largura explícita e texto alternativo nas figuras.
2. **Arquivo de texto** (`manual-usuario.md`, `manual-tecnico.md`), na pasta do projeto: um título por
   seção fixa; o Claude escreve, o autor pode editar, e gerar de novo não apaga o texto.
   `--esqueleto` cria o arquivo com as seções vazias e a instrução de cada uma.
3. **Conferidor** (dentro do gerador): reprova seção obrigatória vazia, página sem imagem ou sem texto
   e, no manual do usuário, termo técnico (DAX, TMDL, medida, tabela fato, nome de tabela do modelo).
4. **Leitor do modelo**: `tmdl_parser.py` passa a guardar o código de cada partição e a ler as
   consultas de `expressions.tmdl` (hoje o código Power Query é descartado).

## Manual do usuário (primeiro)
| Seção | Quem fornece |
|---|---|
| Para que serve (pergunta → onde olhar; cinco minutos) | texto |
| Palavras e sinais do relatório | texto |
| De onde vêm os dados e como atualizar | texto |
| Navegar e filtrar (cada filtro e onde vale) | filtros do projeto + texto |
| Páginas: pergunta que responde, imagem, quadro → como ler, "que decisão apoia" | imagem e títulos do projeto + texto |
| Dica e Detalhe: o que mostram, como abrir e voltar | imagem do projeto + texto |
| Cuidados na leitura (inclui percentuais de bases diferentes) | texto |
| Perguntas frequentes, glossário, ficha (equipe, versão, data) | texto |

Marca "uso interno" no rodapé.

## Manual técnico (depois)
Visão geral (texto); arquitetura e relacionamentos; fontes e Power Query (do projeto + texto);
dicionário; medidas agrupadas por pasta, com índice e sem listar cada uma no sumário; páginas com
imagem de cada página e **todos os visuais com propriedades** (título, posição, tamanho, campos,
filtros, ordem e Dica), pedido do autor em 10/12 que substitui a lista só de títulos; operação e atualização (texto);
pendências e histórico (texto). Medida que só desenha SVG sai com a descrição e o código no apêndice.

## Código (acrescentado em 10/12, aprovado pelo autor)
DAX e M formatados e coloridos no próprio computador; nada é enviado a serviços externos. DAX segue
as regras da SQLBI; onde elas calam (VAR/RETURN, largura de 90) e no M, o padrão é do gerador. Só
espaços e quebras de linha podem mudar: se um símbolo mudar, sai o código original.

## Privacidade
O `.docx` e as imagens ficam na pasta do projeto. Valores literais em regra de segurança (RLS) e em
filtro salvo não entram no documento.

## Erros
Página sem captura, seção desconhecida no arquivo de texto ou modelo publicado (sem arquivos locais):
mensagem que diz o que falta; nada é inventado.

## Abordagens
- **Gerador com texto separado (escolhida):** resultado estável; mais trabalho para construir.
- **Modelo do Word preenchido:** aparência editável no Word; preenchimento frágil.
- **Roteiro e conferidor:** barato; o documento continua variando.

## Decisões minhas, a conferir
Texto em Markdown simples (títulos, parágrafos, listas, tabelas e negrito); capturas pelo número e
nome da página; versão 2.20.0, depois da `devolutiva`; entrega em duas etapas (usuário, depois técnico).

## Como validar
Autoteste com projeto inventado (cada reprovação e um caso que passa); gerar os dois manuais do Atlas
Sales, abrir no Word, exportar PDF e olhar todas as páginas.
