---
name: bi-qa-documentacao
description: Documentar e validar um modelo Power BI antes de publicar — descrição de medida com /// na DAX Query View, QA em três camadas (Best Practice Analyzer pelo Tabular Editor CLI, smoke test e teste de valores esperados de medidas via XMLA, binding visual.json × TMDL), pipeline de CI/CD e geração de documentação .docx a partir do TMDL/PBIR. Use para documentar medida no código, check-up do banco SQL Server que alimenta o modelo (views, índices, tempos, permissões), checklist de publicação automatizado, validar PBIP, CI/CD Power BI, testar medidas por script, visual quebrado, dicionário de dados, conferir relacionamentos, atualização agendada, gateway, cópia sem dados (.pbit), mexer no relatório sem IA, handoff ou "gerar Word do modelo". Regras de boas práticas em si ficam em powerbi-boas-praticas; sintaxe dos arquivos em tmdl-pbir.
---

# QA e documentação de modelos Power BI

Três frentes, na ordem em que aparecem no ciclo:

| Frente | Quando | Onde |
|---|---|---|
| Descrever a medida com `///` | Ao escrever a medida | Abaixo |
| QA em três camadas | Antes de cada merge ou publicação | `references/qa-pipeline.md` |
| Gerar documentação `.docx` | A cada publicação | `references/documentacao.md` |

## 1. Descrição de medida com `///` na DAX Query View

A descrição vai no próprio código, sem abrir o Model Explorer.

```dax
DEFINE
    /// Soma o valor líquido das vendas.
    /// Exclui pedidos cancelados e devoluções.
    /// Retorna BLANK() quando não há vendas no período filtrado.
    /// Usada nos KPIs comerciais e financeiros.
    MEASURE 'Vendas'[Faturado Líquido] =
        SUM ( 'Vendas'[Valor Líquido da Venda] )

EVALUATE
    ROW ( "Faturado Líquido", [Faturado Líquido] )
```

Depois, execute **Atualizar modelo com alterações** (CodeLens acima do
`MEASURE`). A descrição vai para a propriedade Description e aparece no Model
Explorer, no painel Dados, no tooltip do campo e no TMDL.

**Regras**
- `///` imediatamente acima do `MEASURE`; várias linhas viram uma descrição.
- Descreva o quê, a regra de negócio, as exceções, quando retorna `BLANK()` e
  onde é usada. Pense no próximo dev e no Copilot.
- Não repita a fórmula na descrição. Nada de "Calcula vendas" ou "Medida de teste".
- Fórmula mudou → descrição muda junto.
- A tabela no `MEASURE` é a tabela de negócio onde a medida mora (`Vendas`, sem
  prefixo e sem uma tabela única "Medidas"), e as colunas usam o nome semântico
  (`[Valor Líquido da Venda]`), nunca o físico (skill `bi-nomenclatura`).
- A descrição também é lida pelo Copilot e pelo *Prep data for AI*: escreva para
  quem não conhece o modelo, com o termo de negócio que o usuário vai perguntar.

[DAX Query View](https://learn.microsoft.com/pt-br/power-bi/transform-model/dax-query-view)

## 2. QA em três camadas

> Se eu publicar agora, o que quebra — e eu fico sabendo antes do usuário?

| Camada | Valida | Ferramenta |
|---|---|---|
| 3. Binding | Todo campo de `visual.json` existe no TMDL | `scripts/check_visual_bindings.py` |
| 1. BPA | Modelo segue as regras | Tabular Editor 2 CLI (`TabularEditor.exe`) |
| 2. Smoke test | Cada medida calcula sem erro | `Invoke-ASCmd` via XMLA, pós-deploy em staging |
| 2. Valores esperados | Casos de regra e valores de controle conferem | `scripts/testar_medidas.ps1`, no mesmo job |

Rode a camada 3 primeiro: é a mais barata e pega o erro mais comum (campo renomeado).

Na camada 3, acrescente as sete checagens baratas que já pegaram erro real
(título ligado sem texto, `visualTooltip.section` para página inexistente,
chave de drillthrough fora das páginas principais, posições não inteiras e
outras): lista em `tmdl-pbir/references/edicao-por-script-e-desktop.md`. As
checagens 8 a 18 (unidades, segmentações, navegador, ordem das páginas,
dicionário, Dica, texto alternativo, campo do modelo antigo no `.Report` e
qualquer unidade diferente de `1D`): `references/checagens-adicionais.md`.
Medida que desenha cena em SVG: `scripts/checar_svg.py` (checagem 30).
Texto alternativo e ordem de tabulação no PBIR (regra 7.11 `ENSURE_ALTTEXT`):
`references/acessibilidade-pbir.md`.

**Regras de relatório:** o BPA cobre só o modelo. Para as regras da Seção 7 de
`powerbi-boas-praticas` (visuais por página, campos por visual, rolagem, cores
do tema), use o [PBI-Inspector](https://github.com/NatVanG/PBI-Inspector)
(projeto da comunidade, MIT; para PBIR, o PBI-Inspector V2), que tem versão de
linha de comando para o pipeline, ou o Best Practices Analyser do Measure
Killer. Versione o arquivo de regras e ajuste `paramMaxAllowedPageHeight` para
1080 em relatórios Full HD. Confira os parâmetros do CLI no README do projeto.

**Obrigatório**
- As três camadas antes de publicar.
- Execução sem erro não prova valor certo: medida com regra de negócio (como o
  comparativo) leva teste de valor esperado.
- Cada `[decidir]` da auditoria de visuais vira uma pergunta clara à pessoa: no idioma dela, com o termo
  técnico explicado, o que ela vê na tela em cada opção e uma recomendação; uma por vez.
- Rodar contra a pasta TMDL/PBIR versionada no Git, nunca contra "o que deveria estar".
- Versionar o arquivo de regras do BPA no repositório.
- Falhar o pipeline em regra de severidade Alta.
- Regenerar o dicionário de dados (`.docx`) a cada mudança de modelo publicada.
- Incluir o dicionário no modelo (tabela `Dicionário`, grupo Internas) e a tabela na página
  Sobre no checklist de publicação: `references/dicionario-de-dados.md`.

**Como o Tabular Editor 2 falha o pipeline:** não existe opção
`--error-on-violation`. O CLI retorna **exit code 1** quando há saída de nível
Error, e o BPA emite Error para regra com **severidade ≥ 3**. Portanto, deixe as
regras Altas com severidade 3 no arquivo de regras. Severidade 2 vira Warning e
1 vira informação.

```powershell
# Camada 1 — BPA sobre a pasta TMDL; -G anota no GitHub Actions (-V no Azure DevOps)
$p = Start-Process -FilePath ".\te2\TabularEditor.exe" -Wait -NoNewWindow -PassThru `
       -ArgumentList "`"VendasAurora.SemanticModel\definition`" -A `"ci\BPARules.json`" -G"
exit $p.ExitCode
```

⚠️ `TabularEditor.exe` é aplicativo WinForms: sem `-Wait` (ou `start /wait` no
cmd), o prompt volta antes de terminar e o exit code se perde. `-B` não é
"modo build": ele **salva** o modelo como `Model.bim`. Confirme a leitura de
pasta TMDL na versão que o time usa.

Comandos completos das três camadas, workflow do GitHub Actions e
proveniência das ferramentas: `references/qa-pipeline.md`.

## 3. Documentação automática

> Alguém que nunca abriu este relatório entende o modelo só lendo o documento?

Gere a partir do repositório, a cada publicação. Nunca digite à mão.

```bash
python scripts/gerar_manual.py tecnico "VendasAurora.pbip" --texto manual-tecnico.md --capturas <pasta> --saida manual-tecnico.docx --esqueleto
# preencha as seções de manual-tecnico.md e rode de novo sem --esqueleto (--cor RRGGBB do tema; --codigo-svg inclui no apêndice o código das medidas que desenham)
```

Do texto saem a visão geral, a explicação das fontes, a operação e as pendências; do projeto, a
arquitetura, o código Power Query, o dicionário, as medidas por pasta e as páginas, cada uma com a
imagem (`scripts/capturar_relatorio.ps1`) e a tabela de visuais (posição, tamanho, campos). O roteiro antigo
(`extrair_modelo.py` + `gerar_docx.js`, com Node) continua valendo para o inventário sem texto, que
marca com ❗ medida sem formato ou sem `///`:
`python scripts/extrair_modelo.py VendasAurora.SemanticModel/definition VendasAurora.Report/definition --saida modelo.json` e `node scripts/gerar_docx.js modelo.json documentacao-modelo.docx "Vendas Aurora" 2B579A`. Ele traz capa, sumário, tabelas (papel pelo grupo de consultas; em modelo antigo, pelo prefixo ou pelos
relacionamentos), colunas,
relacionamentos (inativos marcados), medidas com DAX completo, formato, pasta e
descrição, e páginas com os campos de cada visual. Medida sem formato ou sem
`///` aparece marcada com ❗. Commit de origem no rodapé.

Estrutura, o que extrair de cada arquivo, cuidados (RLS com valores sensíveis,
explicação de DAX complexo) e checklist: `references/documentacao.md`.

## Ver a tela você mesmo
A auditoria lê arquivos e termina dizendo se as telas foram capturadas. "Zero pendências" com
**"Telas NÃO conferidas"** não é pronto. A captura de todas as páginas anota, fora do projeto
(`%LOCALAPPDATA%\data-analyst-advisor\telas`), um resumo do conteúdo de `pages`; qualquer mudança nele
invalida a marca. Precisa de `python` no caminho. Sem cache de
dados ela atualiza o modelo da cópia (módulo `SqlServer`). A marca prova a captura, não a leitura:
abra cada PNG.

**Antes de pedir ao autor que abra, confira ou capture algo, faça você.** Com o Windows e o Power BI
Desktop na máquina:

```
& .\scripts\capturar_relatorio.ps1 -Projeto "<Projeto>.pbip" -Saida <pasta> [-Paginas 'A','B'] [-Filtro 'Página::Tabela::Coluna::Valor']
```

Rode pelo PowerShell, como acima: com `powershell -File`, listas em `-Paginas` e `-Filtro` chegam como um texto só.

**Mudou o modelo ou a fonte? Acrescente `-Atualizar`.** Com um `.pbi\cache.abf` no projeto, o Desktop
abre com os dados de antes e as telas saem desatualizadas, sem erro: colunas novas não aparecem e os
números são os velhos. `-Atualizar` descarta o cache **da cópia** (o original não é tocado) e atualiza o
modelo antes de capturar, com o módulo `SqlServer` do PowerShell (não é o SQL Server; o plugin já o
usa). Sem o parâmetro, **capture com o cache e siga**: não peça fonte, SQL nem credencial à pessoa. **[verificado: dez/2026, Desktop da Store]**

**O motor recusou a atualização?** O aviso traz o **texto do erro do motor**, com a tabela que falhou (se o erro
se repete em todas, diz "erro do modelo inteiro"), e o script termina com **código 3** e grava `SEM-DADOS.txt` na
pasta das imagens. As telas valem só para o layout: os **números ficam não conferidos**. Corrija o que o motor
apontou e capture de novo; não declare números prontos enquanto esse arquivo existir. [verificado: dez/2026, ensaio 06]

**Política de execução bloqueou o script** ("a execução de scripts foi desabilitada",
`PSSecurityException`): não contorne por conta própria e não desista calado. Diga à pessoa que, sem
liberar, as telas não saem; mostre o comando; e **só rode depois do sim dela**:

```
powershell -NoProfile -ExecutionPolicy Bypass -Command "& '<pasta da skill>\scripts\capturar_relatorio.ps1' -Projeto '<Projeto>.pbip' -Saida '<pasta>'"
```

Explique em linguagem simples: vale só para essa execução, não muda a configuração do Windows e roda
o script do plugin sem a trava. Em computador de empresa a regra pode ser da TI: se ela não puder
autorizar, ou se o bloqueio continuar com o parâmetro, pare e relate que o relatório não foi
conferido na tela. O mesmo vale para os outros `.ps1` do plugin. Se o agente roda em ambiente
restrito, abrir o Desktop também pode exigir aprovação dela. **[verificado: o bloqueio e a captura
com o parâmetro, Windows 11, dez/2026]**

Se o Desktop recusar abrir o projeto (arquivo TMDL ou PBIR com erro), o script lê o texto da janela "Problemas foram encontrados" e o cita na mensagem, com o arquivo e a linha; em cerca de 30 s, sem esperar o prazo inteiro. Cite esse texto à pessoa, em palavras comuns.

Abre uma **cópia** (o original não é tocado), percorre as páginas sem mouse nem teclado, salva um PNG
da área do relatório por página (Dica e Detalhe inclusive) e encerra só o Desktop que abriu. **Abra
cada PNG e olhe**: arquivo gerado não é tela conferida. `-Filtro` mostra Dica e Detalhe com um item
e também **grava um filtro de página em qualquer página comum** [testado, dez/2026]: serve para ver o estado
de uma cena ou de um visual com um valor (`-Filtro 'Lucro por Canal::TabDimCentroDeCusto::Centro de Custo::E-commerce'`).
Use o nome da coluna **no modelo** (renomeada no Power Query vale o nome novo): nome errado não dá erro, o
filtro só não faz efeito. É filtro de página, não segmentação marcada: filtro de página some em
`REMOVEFILTERS` do mesmo jeito, mas o visual de segmentação não mostra o item. Não use clique por coordenada
para isso: depende de resolução, zoom e posição. Se for conferir à mão no Desktop, **tire o mouse de cima
das abas antes de capturar**: o balão da aba cobre o rodapé da página e parece defeito de layout. O passar
do mouse sobre o visual e o botão direito continuam fora. A grade de pontos aparece se o Desktop estiver
com ela ligada. Peça ao autor só o que exige julgamento dele, o que mexe no arquivo dele (fechar sem
salvar) ou o que o script não alcança (passar o mouse, clique, painel Formatar), dizendo por quê. Se
o script falhar, relate o erro antes de pedir.

## Guardar a versão entregue
A auditoria termina com **"Guardado?"**. Se a resposta não for "projeto guardado", diga à pessoa em palavras comuns
e proponha o commit (ou, sem Git, uma cópia da pasta com a data no nome); nunca faça nenhum dos dois sem o sim.
O sim dado no plano aos pontos de retorno (`criar-relatorio`) vale para os commits ou cópias daquele projeto.
`scripts/conferir_guardado.py` lista os arquivos; antes dele, `scripts/registro_projeto.py` atualiza o
`Registro do projeto.md`. O script preserva o texto escrito à mão: releia-o, porque é ele que envelhece.
Commit guarda neste computador; cópia fora dele (GitHub, OneDrive) é decisão da pessoa.

## Conferir as relações antes das medidas
Relação errada contamina todos os números em silêncio. `scripts/conferir_relacoes.py "<Modelo>/definition" --filtros "<Relatório>/definition" --consultas relacoes.dax`
lê os arquivos (tipos, sentido, inativas, tabelas soltas) e grava as consultas que contam **chaves sem par**, vazias e repetidas;
mais os **itens vazios na lista de cada filtro**; rode-as com `scripts/consulta_motor.ps1` e leia com `--ler resposta.json`. Chave sem par diferente de zero vai para a pessoa decidir: cadastro faltando ou erro de carga?
Tabela que aparece como "removida" na fonte (`PBI_RemovedChildren`): guarde uma cópia, abra no Desktop e veja se ela continua
lá; não apague a marca por conta própria. [há relatos na comunidade; aqui testado só em arquivo]

## Conferir os números na fonte
Número que o relatório mostra se confere contra o banco por `SELECT` de leitura, feito por você, sem pedir
instalação nem conferência à pessoa: `references/conferir-numeros-na-fonte.md`.
Dado público ou cadastro: item por item, não só o total, e coordenadas na malha (mesma referência).

Relatório com RLS: `references/conferir-rls.md` (a captura não mostra o que cada pessoa vê).

Simulador ou calculadora: cinco casos refeitos por fora, na mesma referência.
Erro que o Desktop, o motor ou o serviço devolve sem explicar: `references/armadilhas.md` (sintoma, causa e correção).

## Entregar: atualização, cópia sem dados e folha de manutenção
O relatório no ar foi usado como um leitor usaria (`scripts/testar_publicado.py`)? Ele vai se atualizar depois de publicado? O que uma cópia `.pbit` ainda revela? Quem mexe nele quando a IA não estiver?
`scripts/conferir_fontes.py`, `scripts/folha_sem_ia.py` e `references/depois-de-publicar.md`.

## Manual do usuário
Para quem usa o relatório e não é de BI (como clicar, filtrar e navegar; fontes, páginas, Dica e Detalhe), siga
`references/manual-do-usuario.md`; as imagens saem de `scripts/capturar_relatorio.ps1`.

## Scripts

| Script | Faz | Requer |
|---|---|---|
| `scripts/tmdl_parser.py` | Lê tabelas, colunas, medidas multilinha e relacionamentos do TMDL | Python 3.9+ |
| `scripts/check_visual_bindings.py` | Camada 3; exit 1 se houver campo quebrado, 2 se o relatório não puder ser lido | Python 3.9+ |
| `scripts/posicionar_dicionario.py` | Põe (ou cria) a tabela do dicionário no lugar certo da Sobre, pelo cartão do fundo em uso; a mesma conta que o auditor cobra. Sem `--aplicar` só mostra | Python 3.9+ |
| `scripts/conferir_dicionario.py` | Decodifica a tabela `Dicionário` e confere linhas, descrições (`///`) e fórmulas DAX contra o modelo; exit 1 se divergir, 2 se não achar ou não ler a tabela | Python 3.9+ |
| `scripts/auditar_visuais.py` | Audita segmentações, tabelas, cartões, eixo de tempo, grade de 8 px, tema registrado e formatação com seletor órfão; exit 1 se houver pendência fixa, 2 se o relatório não puder ser lido | Python 3.9+ |
| `scripts/conferir_relacoes.py` | Confere as relações nos arquivos, grava as consultas que contam chaves sem par e itens vazios nos filtros e lê a resposta (`--ler`); exit 1 se houver erro fixo | Python 3.9+ |
| `scripts/testar_publicado.py` | Clica no relatório publicado na Web: menu, filtros, Limpar, passeio de cada página, Dica e Detalhe; exit 1 se algo falhar, 2 se não deu para testar | Python 3.9+, `playwright`, Edge |
| `scripts/autoteste_publicado.py` | Confere o script acima com uma página falsa local | Python 3.9+, `playwright`, Edge |
| `scripts/conferir_fontes.py` | Acha caminho local, rede e servidor da empresa no código M, modelo sem nenhuma fonte externa (não aceita agendar), e o que uma cópia sem dados ainda leva; exit 1 se houver algo a resolver | Python 3.9+ |
| `scripts/conferir_coordenadas.py` | Diz quais latitudes e longitudes caem fora do município da linha, pela malha do IBGE (baixa um arquivo por estado); exit 1 se houver ponto fora | Python 3.9+, internet na primeira vez |
| `scripts/folha_sem_ia.py` | Gera "Como mexer sem a IA.docx" com os nomes do relatório | Python 3.9+ |
| `scripts/autoteste_entrega.py` | Confere relações, fontes, coordenadas e a folha com um projeto mínimo inventado | Python 3.9+ |
| `scripts/registro_projeto.py` | Escreve ou confere (`--conferir`) o `Registro do projeto.md` a partir dos arquivos: tabelas, medidas, páginas e link | Python 3.9+ |
| `scripts/conferir_guardado.py` | Diz se a versão atual está no Git; só lê; exit 1 se não estiver, 2 se não deu para conferir | Python 3.9+; Git |
| `scripts/gerar_manual.py` | Manual do usuário ou técnico `.docx` a partir do PBIP, de um texto Markdown e das capturas; reprova seção vazia, página sem imagem e, no do usuário, termo técnico, recurso sem exemplo e botão sem explicação | Python 3.9+; `pillow` no do usuário |
| `scripts/manual_navegar.py` | Capítulo "Como usar o relatório" do manual do usuário: assuntos, figuras numeradas e ícones conforme o que o relatório tem | Python 3.9+ e `pillow` |
| `scripts/extrair_modelo.py` | JSON intermediário para a documentação | Python 3.9+ |
| `scripts/gerar_docx.js` | `.docx` a partir do JSON | Node + `npm install docx` |
| `scripts/autoteste_qa.py` | Confere os scripts Python de leitura e de mudança do PBIP com projetos mínimos inventados | Python 3.9+, Power BI Desktop fechado |
| `scripts/manual_codigo.py` | Formata e colore DAX e M no manual técnico, sem enviar o código para fora | Python 3.9+ |
| `scripts/autoteste_manual.py` | Confere o gerador de manuais com um projeto mínimo inventado | Python 3.9+ |
| `scripts/testar_medidas.ps1` | Compara cada consulta DAX, via XMLA, com o valor esperado (casos em JSON) | PowerShell + módulo `SqlServer` |
| `scripts/testar_medidas.autoteste.ps1` | Confere o script acima com `Invoke-ASCmd` simulado, sem servidor | PowerShell |
| `scripts/consulta_motor.ps1` | Abre um `.pbip` local, atualiza e roda consultas `EVALUATE` no motor, para ler o valor real (veja `references/ler-resultado-no-motor.md`) | PowerShell + módulo `SqlServer`, Desktop fechado |
| `scripts/ler_xml.py` | Transforma a resposta XMLA do script acima em linhas | Python 3.9+ |
| `scripts/criar_modelo_sintetico.ps1` | **Grava** o modelo sintético de teste em um relatório em branco do Desktop local | PowerShell + módulo `SqlServer` |
| `scripts/gerar_casos_sinteticos.py` | Gera os casos do modelo sintético, com os esperados calculados fora do DAX | Python 3.9+ |

O leitor TMDL é mínimo: cobre QA e documentação, não substitui o `TmdlSerializer`.

## Check-up do banco

Auditoria do SQL Server que alimenta o modelo (ambiente, índices, tempos, permissões,
scripts destrutivos) e aceite de mudança em view: `references/checkup-banco-sql.md`.

## Validação da carga

Modelo alimentado por arquivos de uma pasta: regras, onde mostrar o resultado e teste
com erros de propósito em `references/validacao-da-carga.md`.
