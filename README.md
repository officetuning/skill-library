# skill-library

Biblioteca de skills para IAs, facilitando a importação de habilidades a partir do GitHub.

Primeiro pacote: **Data Analyst Advisor** — Power BI, DAX, UDF, Power Query M,
modelagem dimensional, storytelling, layout, TMDL/PBIR, Git, MCP, QA e dashboard HTML
com IA, convertido da base
de conhecimento `conhecimento-01` a `09` (v3.0, 2026-09-07).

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

### 2.53.0 (24/12/2026)

A auditoria do relatório acusa a página de Detalhe que nenhum visual consegue abrir, a página de Dica que nenhum visual usa e a Dica escolhida numa tabela ou matriz mas desligada.

### 2.52.0 (24/12/2026)

O passeio guiado ensina a um leigo todos os gestos de cada página (filtros, menu, dica, filtro cruzado, detalhe pelo botão direito, botões, níveis, árvore e mapa), diz se cada um vale em toda parte ou só ali, e usa ícones redesenhados para serem lidos no tamanho real; o manual do usuário acompanha.

### 2.51.0 (24/12/2026)

O manual do usuário ganha o capítulo "Como usar o relatório": um assunto por recurso que o relatório tem (filtro cruzado, níveis, botões, mapa, Dica e Detalhe), com figura numerada, passo a passo, exemplo e solução de problemas, mais uma folha de consulta rápida; o conferidor reprova botão sem explicação.

### 2.50.0 (24/12/2026)

O passeio guiado explica todos os botões do cabeçalho do visual (+ e −, setas, seta dupla, garfo, funil, foco e "…") com os ícones desenhados no cartão, e ganha passos para o filtro cruzado e para os botões do mapa do Azure; páginas além da de entrada podem ter passeio próprio, sem boas-vindas; o cartão não cobre mais o visual da altura da página.

### 2.49.0 (24/12/2026)

Visual que ignora um filtro avisa o leitor com a dica de ajuda do cabeçalho (reprovado quando ignora uma segmentação, pergunta quando ignora outro visual); o Aviso Legal próprio segue os três parágrafos do padrão, com método de escrita e modelo; o passeio guiado sugere passos para interação editada e para os botões de drill (com o seletor Linha/Coluna quando há níveis nos dois); título e subtítulo da cena seguem fonte, tamanho e cor do tema; a auditoria pergunta por nome técnico (Cód., Latitude, Longitude) no título automático.

### 2.48.0 (23/12/2026)

A cena SVG cabe em espaços menores (de 464 × 264), com título e subtítulo sempre em 20 e 16 px; entram por escrito as regras de título da cena, de mapa com latitude e longitude, de eixo abreviado e de ano corrente incompleto.

# Versionamento

Edite a skill, suba a `version` em `.claude-plugin/plugin.json` **e em**
`.claude-plugin/marketplace.json`, registre a versão nova no `CHANGELOG.md` e no
bloco "Novidades" acima, que guarda só as 5 versões mais recentes (ao incluir uma, tire a
mais antiga). O workflow `.github/workflows/versao.yml` confere se as quatro versões
coincidem, o limite do bloco e roda os autotestes. Registre no commit o que mudou. Datas de vigência (preview, descontinuações) ficam no
próprio texto da skill.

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
