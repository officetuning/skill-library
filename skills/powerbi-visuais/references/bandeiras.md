# Bandeiras de países, estados e municípios

Bandeira ao lado do nome faz o leitor achar o lugar antes de ler. Use sempre que país, estado ou município aparece em
tabela, matriz, Dica, Detalhe ou cena [regra do autor, dez/2026]. Não use uma cor por lugar: ninguém decora 27 cores. `auditar_visuais.py` acusa o lugar sem bandeira (regra VI22): a regra escrita, sozinha, já foi esquecida.

| O que | Onde está |
|---|---|
| Países e territórios, os 26 estados e o DF, países que não existem mais, Inglaterra, Escócia e País de Gales | No plugin (`bandeiras/png`, índice em `bandeiras/bandeiras.csv`) |
| Capitais dos estados, menos Belo Horizonte (a licença do arquivo dela exige crédito ao autor) | No plugin (`bandeiras/png`, pelo código do IBGE) |
| Demais municípios | Índice no plugin (`bandeiras/municipios.csv`, 5.571 municípios, 3.916 com bandeira de uso livre, sem exigência de crédito); a imagem é baixada só quando pedida |

Todas em PNG de 120×80, fundo transparente, bandeira inteira no centro e contorno cinza fino (bandeira branca não some
no fundo branco). Só arquivos em **domínio público ou CC0** do Wikimedia Commons, com a página de cada um no índice.

## Gerar para o projeto
```powershell
python scripts/bandeiras.py "<projeto>\Dados\Bandeiras" --arquivo paises.csv --coluna "País"
python scripts/bandeiras.py "<projeto>\Dados\Bandeiras" --tipo estado --nomes "SP; Rio de Janeiro; BA"
python scripts/bandeiras.py "<projeto>\Dados\Bandeiras" --tipo municipio --arquivo cidades.csv --coluna Município --uf UF
```
Saem os PNGs, `Bandeiras.csv` (a coluna `Bandeira` já é a imagem em texto), `Fontes.csv` e `previa.html`: **abra a
prévia** antes de usar. O script lista o que faltou e sai com 1.

- **Município pela chave certa:** código do IBGE, ou nome com UF. Há nomes repetidos entre estados; sem a UF, o script
  recusa em vez de adivinhar. São Paulo é estado e município: diga o `--tipo`.
- **Baixar pela internet** precisa do Pillow. O Wikimedia recusa quem pede dezenas de imagens seguidas; por isso o script
  baixa uma de cada vez, com pausa, e lista o que ficou para depois. **Rodar de novo continua de onde parou.** No teste de
  28/12/2026, 9 de 12 vieram em 2 minutos e as outras 3 foram recusadas. Peça só os
  municípios que aparecem na tela (os 10 ou 20 primeiros), não o estado inteiro. Rede bloqueada: diga à pessoa.
- **Sem bandeira no índice:** ou não há arquivo que sirva, ou a licença exige crédito ao autor (`Licença` = "exige
  crédito"; dá para usar, com o crédito na Sobre, se a pessoa quiser baixar à mão). Deixe em branco e avise. Nunca troque pela do estado nem desenhe uma.
- **Amostra antes de publicar:** o arquivo dos municípios vem de colaboradores do Commons. Confira na prévia se é
  bandeira (não brasão) e se é a cidade certa.

## No modelo
Junte `Bandeiras.csv` à dimensão pelo nome ou pelo código (Power Query, mesclar) e, na coluna `Bandeira`:

```tmdl
column Bandeira
	dataType: string
	dataCategory: ImageUrl
	summarizeBy: none
	sourceColumn: Bandeira
```

- Imagem em texto (`data:image/png;base64,…`) funciona no Desktop, no Serviço e no link público, sem depender de site.
- O limite do Power BI é de 32.766 caracteres por valor; o script confere (as do plugin usam até uns 5 mil).

## Na tela
- **Tabela ou matriz:** a bandeira é a primeira coluna, com cabeçalho em branco (`displayName` " "), centralizada e
  largura fixa; altura da imagem uns 24 a 32 px. O nome do lugar vem na coluna ao lado: a bandeira nunca vai sozinha.
- **Dica e Detalhe:** visual `image` dinâmico (`imagens-e-icones.md`) com a coluna, ou com a medida:

```dax
/// Bandeira do país selecionado; vazia com nenhum ou vários.
Bandeira do País =
SELECTEDVALUE ( 'País'[Bandeira] )
```
  A medida também leva `dataCategory: ImageUrl`.
- **Cena SVG:** `<image href='…'>` com a mesma coluna, em poucas unidades (pódio, os três primeiros): cada uma soma
  uns 4 mil caracteres à medida.

## Escolhas que o relatório precisa dizer
- **Dado antigo usa a bandeira da época:** vitória de 1970 da Iugoslávia não leva a da Sérvia. Há União Soviética,
  Iugoslávia, Checoslováquia, Alemanha Oriental, Sérvia e Montenegro e Antilhas Holandesas.
- **Esporte separa o Reino Unido:** Inglaterra, Escócia e País de Gales têm as suas; `Reino Unido` é outra.
- **Território sem bandeira própria usa a do país** (Guadalupe, Reunião, Guiana Francesa com a da França). A Antártida não
  tem bandeira oficial: vai uma proposta conhecida.
- **Bandeira em disputa ou trocada há pouco** (Afeganistão, Síria): vai a que o Wikimedia Commons usa hoje para o país.
  Se o assunto for política ou refugiados, pergunte à pessoa qual usar.
- País ou cidade muda de bandeira: a data da coleta está no `CHANGELOG`; confira se o assunto depende disso.
