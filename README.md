# skill-library

**A IA constrói. Você pede, aprova e confere.**

O **Data Analyst Advisor** é um plugin gratuito e aberto que ensina o seu assistente de IA a montar relatórios do Power BI com
visuais nativos, que qualquer pessoa abre e edita. O que o diferencia não é a velocidade: é a conferência.

- **Nada é montado sem o seu ok.** Primeiro vem o plano: para quem é, quais páginas, quais contas.
- **Número só é certo depois de conferido** contra a fonte. O que não deu para conferir é dito com todas as letras.
- **A IA olha as telas** e passa por uma régua de regras a cada fase, antes de dizer que está pronto.
- **Você não fica preso à IA:** no fim, uma folha mostra como mudar cor, filtro e conta com as próprias mãos.

Quem responde pelo número publicado é você. O plugin existe para que essa resposta seja fácil de dar.

É gratuito, de código aberto (MIT) e **sem garantia**. Autoria: Paulo André Jesus, OfficeTuning.

**Vai usar?** Veja [o que muda no seu dia](docs/por-que-usar.md#para-quem-vai-usar). **Precisa aprovar?** Veja
[o que reduz o risco e o que ele não faz](docs/por-que-usar.md#para-quem-precisa-aprovar).

**Comece por aqui:** [instalar](#como-instalar) · [usar numa empresa e falar com a TI](skills/checar-ambiente/references/empresa-e-ti.md) · [aviso de uso](#aviso-de-uso)

## Skills

| Skill | Use quando | Origem | Versão |
|---|---|---|---|
| [`powerbi-visuais`](skills/powerbi-visuais/SKILL.md) | Qual visual usar, configurar ou criticar gráfico, formatação condicional, tooltip, SVG/HTML por DAX | 01 | 1.0.0 |
| [`powerbi-boas-praticas`](skills/powerbi-boas-praticas/SKILL.md) | Modelo lento, revisar DAX, auditar modelo, 90 regras (BPA, PBI-Inspector, Measure Killer e storytelling) e pontuação do Measure Killer | 02 | 1.0.0 |
| [`power-query-m`](skills/power-query-m/SKILL.md) | Query Folding, refresh lento no ETL, função M, Incremental Refresh | 03 | 1.0.0 |
| [`bi-nomenclatura`](skills/bi-nomenclatura/SKILL.md) | Nomear tabela, view, consulta, grupo, coluna ou medida; (AV)/(AA)/(Δ)/(Δ%)/(Δi) | 04 | 1.0.0 |
| [`data-storytelling`](skills/data-storytelling/SKILL.md) | Mensagem principal, Big Idea, poluição visual, apresentação executiva | 05 | 1.0.0 |
| [`criar-relatorio`](skills/criar-relatorio/SKILL.md) | Criar o relatório do zero a partir dos dados (pasta, banco, SharePoint): plano aprovado e régua do que a revisão cobra, lida antes de cada fase | — | 2.34.0 |
| [`dashboard-canvas`](skills/dashboard-canvas/SKILL.md) | Briefing, 12 blocos, 5W2H, escopo e cronograma antes do Desktop | 06 | 1.0.0 |
| [`dashboard-layout`](skills/dashboard-layout/SKILL.md) | Wireframe, grid 8px, Background Builder, fuso horário da "última atualização" | 07 | 1.0.0 |
| [`tmdl-pbir`](skills/tmdl-pbir/SKILL.md) | Script TMDL, `.pbip`, `visual.json`, rotina de Git, edição em lote na TMDL view | 08 | 1.0.0 |
| [`bi-qa-documentacao`](skills/bi-qa-documentacao/SKILL.md) | Descrição com `///`, BPA por CLI, binding de visuais, CI/CD, `.docx` do modelo | 09 | 1.0.0 |
| [`devolutiva`](skills/devolutiva/SKILL.md) | Retorno do que o plugin pode aprender, sem dados sensíveis, para o aluno enviar ao autor | — | 2.21.0 |
| [`dax-udf`](skills/dax-udf/SKILL.md) | Criar, documentar e testar UDF DAX; VAL × EXPR; formato dinâmico com UDF (`Formato.Escala`) | — | 1.1.0 |
| [`powerbi-detalhe-dica`](skills/powerbi-detalhe-dica/SKILL.md) | Página de Detalhe (drillthrough) e Dica de Ferramenta; medida de seleção; tamanhos de Dica do Builder | — | 1.3.0 |
| [`powerbi-seguranca-rls`](skills/powerbi-seguranca-rls/SKILL.md) | Segurança por linha e por coluna (RLS/OLS): quando usar, padrões de regra (dinâmica, hierarquia, vários cargos), papéis em TMDL e como provar o que cada pessoa vê | — | 1.0.0 |
| [`powerbi-mcp`](skills/powerbi-mcp/SKILL.md) | Agente alterando o modelo via Power BI Authoring MCP com segurança; convivência com `skills-for-fabric` | — | 1.1.0 |
| [`tutorial-do-relatorio`](skills/tutorial-do-relatorio/SKILL.md) | Passeio guiado dentro da página do relatório (botão Como usar, telas com o alvo em destaque, favoritos), no estilo do Background Builder | — | 2.45.0 |
| [`dashboard-html-ia`](skills/dashboard-html-ia/SKILL.md) | Dashboard HTML fora do Power BI com IA a partir de CSV, Excel no OneDrive/SharePoint ou Google Sheets; qual IA usar (Copilot, Gemini, Claude, ChatGPT) | — | 1.4.0 |
| [`background-builder-automacao`](skills/background-builder-automacao/SKILL.md) | Agente preenche o Background Builder a partir do PBIP e baixa o ZIP sozinho (ficha JSON + script Playwright) | — | 2.1.0 |
| [`calendario-inteligencia-tempo`](skills/calendario-inteligencia-tempo/SKILL.md) | Comparativo com ano anterior, YTD/MTD/WTD, 12M; calendário da prévia (TMDL) ou tabela de data clássica, escolhidos sozinhos | — | 2.2.0 |
| [`checar-ambiente`](skills/checar-ambiente/SKILL.md) | Só por comando: semáforo do que o computador tem para usar o plugin (Windows) | — | 2.33.0 |
| [`desinstalar`](skills/desinstalar/SKILL.md) | Só por comando: desinstalar o que o plugin instalou, item por item, sem mexer no que a pessoa já tinha (Windows) | — | 2.59.0 |
| [`guiado`](skills/guiado/SKILL.md) | Só por comando: examinar uma planilha Excel ou CSV e conferir os totais que a pessoa conhece (Windows) | — | 2.13.0 |

**Origem:** número do arquivo da base `conhecimento-01` a `09` de que a skill foi
convertida (— quando nasceu depois). **Versão:** versão do pacote em que a skill
entrou.

O arquivo `10-fora-de-cobertura` não virou skill: é uma trava de escopo (preço,
licença, Fabric fora de BI, tenant, roadmap) e continua nas instruções do projeto.

## Estrutura

```
skill-library/
├── .claude-plugin/
│   ├── plugin.json          # pacote "data-analyst-advisor"
│   └── marketplace.json     # permite instalar pelo Claude Code
├── .github/workflows/
│   └── versao.yml           # confere as versões e roda os autotestes
├── CHANGELOG.md             # histórico completo de versões
└── skills/
    └── <nome-da-skill>/
        ├── SKILL.md         # frontmatter (name, description) + instruções
        ├── references/      # conteúdo longo, lido só quando preciso
        ├── scripts/         # código testado (bi-qa-documentacao, background-builder-automacao, checar-ambiente, guiado)
        └── assets/          # modelos prontos (template HTML em dashboard-html-ia)
```

## Como instalar

Guia completo para Claude, ChatGPT, Gemini e Copilot: [docs/como-usar-skills.md](docs/como-usar-skills.md).

**Projeto Power BI já existente?** Prompt modelo para auditar (somente leitura) e evoluir em lotes, com o Background Builder: [docs/prompt-checkup-projeto-existente.md](docs/prompt-checkup-projeto-existente.md).

**Claude Code**

```
/plugin marketplace add officetuning/skill-library
/plugin install data-analyst-advisor@officetuning
```

**Claude (app web e desktop)**
Compacte a pasta de uma skill (ex.: `skills/power-query-m/`) em `.zip` e envie
em **Plugins → Adicionar → Fazer upload do plugin**.

**Outras IAs**
Cada `SKILL.md` é Markdown puro. Dá para usar como arquivo de conhecimento em
qualquer ferramenta que aceite documentos.

## Correções feitas na conversão

Conferidas na documentação oficial em 2026-09-23:

- **`Number.ToText` e `Table.Max` existem.** A base listava as duas como
  inexistentes. `Table.Max` devolve a **linha**, não o valor; ver
  `power-query-m/references/funcoes-m.md`.
- **Tabular Editor 2 não tem `--error-on-violation`.** O CLI falha com exit
  code 1 quando uma regra de severidade ≥ 3 é violada. `-B` salva o modelo
  como `.bim` (não é "modo build") e `-O` é opção de deploy (não arquivo de
  saída). Comandos corrigidos em `bi-qa-documentacao`.
- **Script de binding** reescrito em Python e testado: o PowerShell original
  lia o arquivo errado dentro do loop.
- **Regra 6.1:** o exemplo usava `FORMAT()` dentro da medida, que devolve texto.
  Agora mostra a propriedade `formatString`.
- **Incremental Refresh** é suportado em Pro, PPU, Premium e Embedded; a base
  dizia "Premium/Fabric" em um trecho.
- **Regra 2.7:** acrescentado o aviso de que `FILTER(ALL(Tabela), ...)` e o
  predicado direto não são equivalentes.

## Novidades

### 2.68.0 (01/01/2027)

Quando a pergunta é "onde está?", a IA pode desenhar o lugar em 3D: um armazém ou um hotel em que cada caixa é um endereço e leva a cor da situação dele, montado a partir de uma planilha simples. Ela também passa a avisar sozinha quando o zero aparece como "000", os dias da semana saem em ordem alfabética ou um número ocupa o lugar do título. E, ao publicar uma versão nova, lembra o que depende de você: a credencial da fonte nova e a atualização agendada, que o serviço desliga.

### 2.67.0 (01/01/2027)

O roteiro de montagem foi reordenado para acertar de primeira: cada etapa só começa quando a anterior está conferida, e mudanças são feitas juntas, numa passada só. O plano já sugere o que o assunto pede: bandeiras ao lado dos lugares, pirâmide etária e uma página de curiosidades. A IA confere dados públicos item por item, acha cidade fora do lugar no mapa e avisa, antes de publicar, quando a atualização agendada não vai funcionar. O teste do relatório no ar agora percorre o passeio de todas as páginas.

### 2.66.0 (30/12/2026)

Depois de publicado, o relatório passa por um teste de leitor: a IA clica no menu, nos filtros, no botão Limpar, no passeio e no Detalhe, e avisa o que não funciona. Antes de publicar, ela procura o "(Em branco)" que aparece na lista dos filtros e refaz por fora as contas de simuladores e calculadoras.

### 2.65.1 (29/12/2026)

Relatórios de esporte e do Rio de Janeiro ganham fundos próprios: futebol masculino e feminino, corridas de rua, vôlei, automobilismo e jogos com várias modalidades. São 121 temas para escolher, todos com desenho.

### 2.65.0 (29/12/2026)

Os ícones dos indicadores ficam coloridos, no mesmo desenho das cenas e nas cores do tema do relatório: cerca de 180 para escolher, um diferente para cada indicador. Número comprido ganha o ícone em cima, para nunca aparecer cortado.

## Aviso de uso

- **Sem garantia.** O plugin é distribuído como está (licença MIT). Quem o usa responde pelo ambiente em que o roda e
  pelos relatórios, modelos e números que publica: confira os números antes de usá-los.
- **O agente age na sua máquina.** Com o plugin, o assistente de IA pode instalar programas (sempre perguntando antes
  e só de fontes oficiais), rodar scripts do PowerShell e Python e consultar bancos com `SELECT` só de leitura. Em
  computador de empresa ou de cliente, confirme antes com a TI e com quem autoriza o acesso aos dados.
- **Seus dados passam pelo assistente de IA.** O conteúdo dos arquivos que o assistente (Claude Code, Codex etc.) lê vai
  ao provedor dele, nos termos dele. Não use dados que você não pode compartilhar com esse provedor; se há contrato de
  confidencialidade ou dado pessoal (LGPD), confirme que o uso é permitido.
- **O plugin não envia dados a servidor próprio.** A única exceção é a automação do Background Builder, que abre
  `backgroundbuilder.officetuning.ai` e carrega nele a Ficha Técnica (título, subtítulo, nomes de páginas e filtros e, se houver,
  aviso legal, sem os dados do modelo). Revise a Ficha se ela tiver nome de cliente.
- **A devolutiva é revisada por você.** Ela é um arquivo local, escrito para não ter dado sensível; confira o texto
  antes de enviá-lo a alguém.
- **Terceiros.** Regras adaptadas, obras citadas, ferramentas externas e marcas estão em [NOTICE](NOTICE).

## Licença

MIT — ver [LICENSE](LICENSE). Avisos de terceiros em [NOTICE](NOTICE).
