# Depois de publicar: atualizar sozinho, entregar cópia e deixar a folha de manutenção

Leia a seção 1 **antes de montar o modelo** (trocar a fonte depois refaz a conferência) e o resto no fechamento.
A ordem é: fonte na nuvem → publicar → atualizar uma vez no serviço → testar o link → agendar → divulgar. Um relatório que não se atualiza envelhece no dia seguinte.

## 1. Os dados chegam ao serviço?

```
python scripts/conferir_fontes.py "<Projeto>.pbip"
```

O serviço do Power BI roda na nuvem e não enxerga `C:\`. O script lista o que achou e o que fazer. É pergunta para a
pessoa, não erro: relatório de estudo ou atualizado à mão pode continuar com arquivo local, e isso fica escrito.

| Onde estão os dados | Para atualizar sozinho |
|---|---|
| Arquivo neste computador ou na rede | Gateway instalado e ligado, e o computador do arquivo ligado na hora ([fontes de dados](https://learn.microsoft.com/power-bi/connect-data/service-get-data#data-refresh)); ou levar o arquivo para a nuvem |
| OneDrive da empresa ou SharePoint | Endereço da web do arquivo, sem gateway; prefira o site da equipe ao OneDrive de uma pessoa |
| Banco dentro da empresa | Gateway, em geral com a TI |
| Tabela digitada no próprio modelo | Não atualiza: muda só quando alguém edita e publica de novo. **Sem nenhuma fonte de fora, a atualização agendada falha**: o script acusa "Não agende". Decida antes de publicar: levar os dados para a nuvem, ou não agendar |

Trocar o caminho local pelo da nuvem é mudança de fonte: faça num ponto de retorno guardado e confira os totais de novo.

O mesmo script acusa **"hoje" pelo relógio da máquina** (`DateTime.LocalNow()` ou `Date.From` sem `RemoveZone`): das 21h à
meia-noite de Brasília o serviço já está no dia seguinte, e o corte em hoje deixa entrar um dia a mais.

**Correção pequena também passa pela porta.** Relatório que já está no ar e recebe um ajuste (uma medida, um cartão) roda
`auditar_visuais.py` e tem a página mudada **olhada na captura** antes de publicar de novo. Trocar o texto de um cartão muda
a largura dele: uma data que ganhou um símbolo saiu cortada na versão publicada, com a fórmula certa.

## 2. Agendar e provar

No serviço: modelo semântico, **Atualizar**, **Agendar atualização** (credenciais, gateway e horários).

1. **Atualize uma vez pelo serviço e espere terminar.** Agendamento salvo não prova que funciona.
2. Confira a data da última atualização e um total **no relatório publicado**, não no Desktop.
3. Deixe ligado o aviso de falha por e-mail e acrescente quem cuida do relatório.

Limites [conferidos na Microsoft em 28/12/2026](https://learn.microsoft.com/power-bi/connect-data/refresh-scheduled-refresh#scheduled-refresh):
até 8 horários por dia no espaço comum e 48 em capacidade Premium, Fabric ou por usuário; a atualização pode começar com até uma
hora de atraso; **depois de dois meses sem ninguém abrir o relatório, o agendamento é pausado**. Confirme antes de prometer:
muda com o tempo. Preço e licença ficam fora do plugin.

Credencial é da pessoa: ela digita, você nunca pede nem guarda.

## 3. Usar o relatório no ar, como um leitor

O auditor lê arquivos e a captura não clica. Menu que não responde, "(Em branco)" na lista de um filtro e Limpar sem efeito
já passaram por todas as checagens e só apareceram no relatório publicado. **Depois de cada publicação**, com o sim da
pessoa para usar o link:

```
python scripts/testar_publicado.py "<link de Publicar na Web>" --saida <pasta das telas> --projeto "<Projeto>.pbip"
```

Clica em cada página do menu, abre a lista de cada filtro, aplica e limpa uma escolha, percorre o passeio de **cada página**,
para o mouse até a Dica aparecer e vai ao Detalhe pelo botão direito. Leva uns dois ou três minutos. Depois, **olhe as telas**: número errado e texto cortado ele não vê.

- Só serve para link de **Publicar na Web**, que é público: qualquer pessoa com o link vê os dados. Nunca publique um
  relatório assim só para testar. Relatório da empresa: a pessoa clica com a própria conta, no roteiro acima.
- Filtros, Dica e Detalhe são testados na **primeira página** em que aparecem, e a lista mostra só os primeiros itens.
  `[não testado]` não é aprovação.
- Acabou de publicar com coluna nova? Espere uns minutos: o serviço pode mostrar por um tempo campo não reconhecido.

## 4. Nova versão de um relatório que já está no ar

Cada passo abaixo já falhou numa publicação de verdade [jan/2027]. Combine antes com a pessoa: dois deles são dela.

1. **Dados e relatório sobem juntos.** Arquivo trocado na nuvem muda o relatório antigo na próxima atualização, e o leitor vê
   número novo em tela que não o explica. Troque os arquivos e publique em seguida, com tempo antes do horário agendado.
2. **Fonte nova entra sem credencial.** Um arquivo ou endereço a mais no modelo faz a primeira atualização falhar, e o serviço
   **desliga a atualização agendada**. Avise antes de publicar: a pessoa abre as configurações do modelo no serviço, entra com a
   credencial de cada fonte e **liga a agenda de novo**. Compare as fontes da versão no ar com as da nova (`conferir_fontes.py`).
3. **Atualize uma vez pelo serviço** e veja terminar. Depois confira que a agenda está ligada e qual é a próxima hora marcada.
4. Teste o link (seção 3) e, no dia seguinte, a data que o relatório mostra.
5. **Capa e imagens de divulgação.** Mudou o menu, o nome ou a página que aparece na foto? A capa ficou velha: refaça e troque em
   todo lugar onde ela está (link público, site, planilha). Não mudou? Não mexa.

## 5. Cópia sem dados

No Desktop: **Arquivo, Exportar, Modelo do Power BI** (`.pbit`). Serve para entregar o relatório sem as linhas carregadas.
**Não é uma cópia anônima.** Ela ainda leva:

- as consultas, com caminhos, servidores e endereços;
- tabelas com o conteúdo dentro do próprio arquivo (digitadas, ou como o `Dicionário`);
- valores escolhidos em filtros e segmentações ([documentado pela Microsoft](https://learn.microsoft.com/power-bi/create-reports/desktop-templates));
- imagens, textos e nomes de páginas.

O `conferir_fontes.py` lista esses pontos. Mostre à pessoa antes de ela enviar. A pasta do projeto (`.pbip`) sem o
`.pbi\cache.abf` tem o mesmo cuidado.

## 6. A folha "Como mexer sem a IA"

```
python scripts/folha_sem_ia.py "<Projeto>.pbip" --cor <cor do tema>
```

Um Word curto, com os nomes deste relatório, para quem vai cuidar dele sem o assistente: trocar cor, tirar ou acrescentar
filtro, mudar uma conta, atualizar os dados e o que não mexer. É diferente do manual do usuário, que ensina a ler o relatório.

- Avisa o que não muda com o tema: imagem de fundo do Background Builder, cor escrita em medida e telas do passeio.
- **Abra e leia inteira antes de entregar.** Ela mostra caminhos e fórmulas: em entrega para fora, confira se podem aparecer.
- Medida sem descrição sai como "Sem descrição": preencha o `///` e gere de novo.
- Mudou medida, filtro ou fonte? Gere de novo.
