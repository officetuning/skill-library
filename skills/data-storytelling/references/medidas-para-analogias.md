# Medidas para analogias: "quantos Maracanãs cabem aqui?"

Número grande não diz nada sozinho. "9,8 milhões de litros" vira "quase quatro piscinas olímpicas", e o leitor
enxerga. O banco `medidas-para-analogias.csv` guarda medidas conhecidas do público brasileiro (estádios, distâncias,
alturas, áreas, volumes, pesos e tempo), cada uma com **precisão, fonte e data da conferência**.

```powershell
python scripts/analogias.py 250000 pessoas
python scripts/analogias.py 5000 m --medida altura
python scripts/analogias.py --lista
```

## Como escolher
1. **O leitor já viu?** Prefira o que o público do relatório conhece: Rio a São Paulo antes de Terra à Lua.
2. **Vezes fáceis de imaginar:** de 1 a 20. "0,03 Itaipu" ou "48.000 ônibus" não ajudam: troque a referência.
3. **Mesma natureza:** pessoas com lotação, comprimento com distância, altura com altura. Não compare a altura de um
   prédio com a distância entre cidades só porque as duas são em metros.
4. **Uma por cena.** Duas referências na mesma cena competem.
5. **Assunto delicado** (mortes, doença, acidentes, demissões): não use estádio lotado nem comparação festiva.

## Como escrever sem errar
| Precisão no banco | No texto |
|---|---|
| `exato` | "equivale a 3 vezes" |
| `aproximado`, `calculado`, `convenção` | "cerca de", "quase" |
| `varia` (lotação, extensão de metrô) | "cerca de", e **reconfira a fonte** antes de publicar |

- Lotação do estádio é diferente do recorde de público: o recorde do Maracanã é de 1950, antes das reformas.
- Dê o número real junto da comparação e diga a referência: "250 mil pessoas, cerca de 3 Maracanãs lotados
  (78.838 lugares)".
- **Nunca de memória.** O que não está no banco precisa de fonte aberta na hora, e entra no projeto com o endereço.

## Na cena SVG
A comparação reage ao filtro como qualquer cena: a referência é uma constante na medida, com a fonte no comentário.

```dax
/// Quantas lotações do Maracanã cabem no público do período (78.838 lugares; fonte no registro do projeto).
Maracanãs Lotados =
VAR vLotacao = 78838
RETURN
    DIVIDE ( [Público], vLotacao )
```

- Desenhe os itens inteiros e o pedaço que falta (3 estádios cheios e um pela metade), até uns 10; acima disso,
  troque a referência.
- Estados difíceis: sem dado, menos de 1 vez ("metade de um Maracanã") e filtro que passa do limite do desenho.
- Desenhe a ideia do lugar, sem logotipo nem escudo. Regras da cena: `storytelling-com-imagem.md`, seção 2e.

## Manter o banco
Linha nova só com valor lido na fonte, precisão e data. Sem fonte que confirme, não entra.
