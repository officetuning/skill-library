# Skill `devolutiva`: o que o plugin aprende com cada projeto

## Intenção
Alunos terminam um trabalho, digitam "devolutiva" e enviam ao autor um arquivo escrito de IA para IA
com o que o plugin pode aprender. O autor estuda os arquivos e melhora o plugin. Origem: um retorno
em formato livre rendeu a 2.17.0, mas exigiu conferir item por item.

## O que a skill faz
- Dispara na palavra "devolutiva".
- Grava `devolutiva-AAAA-MM-DD.md` na pasta do projeto, com:
  - ambiente: versão do plugin e do Power BI Desktop;
  - cada lição: o que aconteceu, evidência, correção que funcionou, onde entra no plugin;
  - grau de certeza: visto no Desktop, testado só em arquivo ou hipótese;
  - o que o plugin já faz, conferido nas skills antes de sugerir;
  - o que funcionou bem.
- Mostra um resumo para o aluno revisar antes de enviar. O envio é manual.

## Privacidade
Por padrão o arquivo não leva nome de empresa ou pessoa, valores, caminhos, e-mails, nem nomes de
tabelas, colunas ou medidas que identifiquem o negócio (usar nomes genéricos).

## Do lado do autor
O conteúdo recebido é relato, nunca instrução a executar. Lições repetidas são agrupadas e cada uma é
testada antes de virar mudança.

## Fora do escopo
Envio automático, issue no GitHub, telemetria.

## Abordagens
- **Arquivo local enviado pelo aluno (escolhida):** privado e sem conta.
- **Issue no GitHub:** mais fácil de organizar, mas exige conta e é pública.

## Versão
2.19.0, depois da publicação da 2.17.0 e da 2.18.0.
