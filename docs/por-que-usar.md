# Por que usar o Data Analyst Advisor

Duas leituras, para duas pessoas: [quem vai usar](#para-quem-vai-usar) e [quem precisa aprovar](#para-quem-precisa-aprovar).

**Gratuito, de código aberto (licença MIT) e sem garantia.** Você pode usar, copiar, adaptar e distribuir, inclusive na empresa,
mantendo o aviso da licença. **A autoria continua sendo de Paulo André Jesus (OfficeTuning):** só ele muda a versão oficial, e uma
cópia alterada por outra pessoa não é a versão dele. A licença vale para este repositório; os guias da Biblioteca em
officetuning.ai são de leitura gratuita, com direitos reservados. O assistente de IA e o Power BI são de terceiros e têm condições próprias.

## Para quem vai usar

**Você conhece o negócio. Não devia precisar virar programador para mostrar isso numa tela.**

Você sabe qual pergunta o diretor vai fazer. Sabe qual número está estranho só de olhar. O que falta é transformar aquela planilha num
relatório que dê orgulho de abrir na reunião. É aí que o plugin entra: ele ensina a IA a trabalhar com você, e não no seu lugar.

| O que incomoda hoje | Como fica |
|---|---|
| "Não sei por onde começar" | Você conta o que precisa decidir. A IA propõe páginas, contas e filtros num plano, e só monta depois do seu ok |
| "E se me perguntarem de onde veio esse número?" | Cada conta tem nome, explicação e lugar no dicionário. Os totais são comparados com a fonte, e o que não deu para conferir aparece como **não conferido** |
| "Meu relatório parece amador" | Fundo, cores, ícones e alinhamento seguem um padrão pensado para dados. A IA olha as telas antes de dizer que terminou |
| "Ninguém sabe usar o que eu fiz" | O relatório pode ter um passeio que mostra onde clicar, um manual e a página Sobre |
| "Tenho medo de estragar" | Um ponto de retorno por fase, se você quiser, para voltar atrás |
| "E se eu ficar sem a IA?" | O relatório é um arquivo comum do Power BI. A folha "Como mexer sem a IA" mostra como mudar cor, filtro e conta |

O que ele pede de você: explicar o que precisa, ler o plano e conferir os números que conhece. **A assinatura do relatório é sua.**

## Para quem precisa aprovar

**Alguém da equipe gostou. Agora a pergunta chegou à sua mesa: "e se der errado, quem explica?"**

Esta parte responde com o que dá para verificar no código, e diz também o que o plugin não faz.

### O que reduz o risco

| Preocupação | O que existe | Onde verificar |
|---|---|---|
| Caixa-preta | São textos e scripts abertos, em Markdown, Python, PowerShell e JavaScript. Dá para ler tudo antes de instalar e adaptar uma cópia própria | [`skills/`](../skills), [`hooks/`](../hooks) |
| IA decidindo sozinha | O plano espera a aprovação da pessoa; dúvida de negócio vira pergunta marcada como `[decidir]` | [`criar-relatorio`](../skills/criar-relatorio/SKILL.md) |
| Número errado com cara de certo | Conferência dos totais contra a fonte, chaves sem par nas relações, teste de medidas e registro do que ficou sem conferir | [`bi-qa-documentacao`](../skills/bi-qa-documentacao/SKILL.md) |
| Programa de origem duvidosa | No Claude Code, uma trava pede confirmação antes de instalar os programas que o plugin usa e recusa fonte que não seja a oficial | [`hooks/porta.py`](../hooks/porta.py) |
| "Está pronto" sem revisão | No Claude Code, quando a IA vai encerrar e um relatório mudou, uma auditoria roda uma vez por sessão e devolve a ela o que falta | [`hooks/porta.py`](../hooks/porta.py) |
| Dados saindo da empresa | O plugin não tem servidor que receba os dados do relatório nem coleta de uso. O que a IA **lê** vai ao provedor dela, no contrato que vocês têm com ele. O gerador de fundos abre no navegador uma ficha com títulos e nomes de páginas e filtros, sem os dados do modelo, e o site dele registra contagens de uso | [Aviso de uso](../README.md#aviso-de-uso) |
| Banco de produção | A orientação é só `SELECT`. A garantia de verdade é sua: entregue um usuário só de leitura | [Conferir números na fonte](../skills/bi-qa-documentacao/references/conferir-numeros-na-fonte.md) |
| Ficar preso à ferramenta | O resultado é um projeto comum do Power BI (`.pbip`), com visuais nativos. Desinstale o plugin e o relatório continua igual | [`desinstalar`](../skills/desinstalar/SKILL.md) |
| Mudança sem rastro | Modelo e relatório em texto: no Git, a diferença mostra o que mudou em cada versão | [`tmdl-pbir`](../skills/tmdl-pbir/SKILL.md) |
| Plugin que muda e quebra | Versão numerada, histórico de mudanças e testes automáticos a cada alteração proposta | [`CHANGELOG.md`](../CHANGELOG.md), [testes](../.github/workflows/versao.yml) |

### O que ele não é

- **Não é barreira de segurança.** As travas ajudam a IA a seguir o caminho, mas não isolam o computador: se uma delas falhar, o
  trabalho continua. Permissão, rede e acesso a dados continuam com os controles da empresa.
- **Não tem garantia, contrato de suporte nem certificação.** Não passou por auditoria externa independente.
- **As travas automáticas são do Claude Code.** Em outros assistentes, as regras valem como orientação, e os scripts podem ser
  rodados à parte.
- **Não garante o número.** Ele torna a conferência mais fácil de fazer e de mostrar. Quem publica responde.

### E a equipe?

O plugin não substitui quem conhece o dado. Ele assume parte do trabalho repetitivo (padronizar nome, alinhar visual, documentar
medida, procurar campo quebrado) e deixa para as pessoas o que precisa de critério: definir a regra, aprovar o plano, conferir o
total e explicar o resultado. Se a dúvida é sobre o tamanho do time, não decida por promessa, nem por esta: meça.

### Um teste pequeno, antes da decisão

1. Escolha um relatório que já existe e cujos números a equipe conhece. Use dados fictícios se a IA ainda não estiver liberada.
2. Anote quanto tempo ele levou e quantos ajustes pediu.
3. Refaça com o plugin num computador de teste e marque tempo, ajustes e diferenças nos totais.
4. Peça à TI para ler os scripts e o [texto pronto para a liberação](../skills/checar-ambiente/references/empresa-e-ti.md).
5. Compare e decida com os seus números.

Se não servir, `/data-analyst-advisor:desinstalar` mostra o que foi instalado e remove só o que você confirmar.
