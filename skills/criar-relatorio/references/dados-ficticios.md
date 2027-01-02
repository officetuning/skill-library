# Dados fictícios que contam uma história

Só quando a **pessoa pede** dados fictícios (demonstração, aula, portfólio). Nunca para completar dado real que falta: aí entregue
o plano e a planilha vazia. Fictício se declara na Sobre (Aviso Legal próprio) e no registro do projeto.

Dado sorteado sem cuidado sai liso: tudo em torno da média, quase nada fora do comum. A página fica bonita e não diz nada. Num
armazém de demonstração, só 14 de 720 posições estavam paradas: o desenho que existia para mostrar as paradas sairia quase todo
de uma cor [jan/2027]. **Descubra isso numa contagem, antes de desenhar**, e não na tela pronta.

## 1. Escreva a história antes do gerador
Uma frase por página, com número: "um em cada cinco endereços está parado, e quase todos numa rua só". O gerador obedece à frase:
quem é o caso fora da curva, quando começou, onde se concentra. Sorteio com semente fixa, para sair igual toda vez.

## 2. Conte antes de desenhar
Uma consulta ou poucas linhas de Python sobre os arquivos gerados, para **cada valor que a página mostra com cor, barra ou
filtro**, e no recorte em que ela abre (período e seleção iniciais), não só no total:

| Pergunta | Sinal de problema |
|---|---|
| Quantos casos tem cada situação ou categoria? | Uma passa de 90%, ou alguma que a história cita tem menos de 5% |
| A situação que é o assunto aparece em cada filtro importante (loja, centro, mês)? | Um item do filtro abre a página vazia |
| O melhor e o pior se distinguem? | Barras quase iguais: diferença menor que 10% entre a primeira e a última |
| O tempo muda alguma coisa? | Linha reta, ou o mesmo desenho todo ano |
| Os números existem no mundo? | Ocupação acima de 100%, estoque negativo, entrega antes do pedido, pessoa de 130 anos |
| As contas entre tabelas fecham? | Saldo diferente de entradas menos saídas; total da fato diferente do cadastro |

Os limites são um ponto de partida, não uma lei: exceção rara pode ser a história, desde que a página a mostre de perto.
Nem exagere para o outro lado: metade do armazém parada ninguém acredita.

Não passou? **Mude a geração, não o desenho.** Escala truncada ou cor trocada para criar contraste engana o leitor.

## 3. Registre
No recibo da régua (MO19), a tabela de contagens com a data. Dados gerados de novo pedem a contagem de novo. Se o relatório
atualiza sozinho, gere até uma data futura, corte em hoje no Power Query e conte também no fim do período: daqui a seis meses a
história ainda precisa estar lá.
