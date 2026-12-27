---
name: desinstalar
description: "Desinstala o que o plugin instalou no computador (Tabular Editor 2, DAX Studio, Node, Playwright, módulo SqlServer, Python, Git, Power BI Desktop e o próprio plugin). Mostra a lista, separa o que a pessoa já tinha e remove item por item, só com o sim dela. Só Windows. Só começa quando a pessoa chama este comando."
disable-model-invocation: true
---

# Desinstalar

Para depois de um curso ou de um projeto, quando a pessoa quer o computador como estava. O script **só mostra**; quem
remove é você, um item por vez, com o sim da pessoa. Só existe para Windows: em Mac ou Linux, diga isso e pare.

Fale no idioma da pessoa e em palavras comuns.

## 1. Mostrar a lista

```powershell
powershell -NoProfile -File "<pasta desta skill>\scripts\desinstalar.ps1"
```

Leva até um minuto e não remove nada. Se o Windows bloquear a execução de scripts, siga a regra de `checar-ambiente`:
peça permissão para liberar **só esta execução** com `-ExecutionPolicy RemoteSigned`; bloqueio da empresa não se contorna.

| Marca | O que quer dizer | O que fazer |
|---|---|---|
| **REMOVER** | não existia antes e o plugin anotou que instalou | ofereça |
| **PERGUNTAR** | falta prova de quem instalou, ou não há registro | pergunte se a pessoa já tinha ou usa em outro trabalho; na dúvida, fique |
| **MANTER** | já estava no computador antes | não ofereça; só remova se a pessoa pedir pelo nome |

Mostre a lista em palavras comuns: o nome, por que está nela e **o que a pessoa perde** sem ele.

## 2. Remover, um de cada vez

- Pergunte item por item e espere o sim. "Remova tudo" vale para os marcados REMOVER; os de PERGUNTAR continuam um a um.
- Siga a **ordem da lista** e use só o comando mostrado. Não acrescente nada para forçar.
- Antes de apagar a pasta `.bb-automacao`, olhe o que há nela. O plugin só guarda ali `node_modules`, `package.json`,
  `package-lock.json` e `venv`. Achou outra coisa? Mostre à pessoa e pergunte.
- Peça para fechar o programa antes (Power BI Desktop com trabalho aberto: salvar primeiro).
- Se o comando não achar o programa, ele veio por outro caminho (Microsoft Store, instalador do site): mostre
  **Configurações > Aplicativos > Aplicativos instalados** e pare. Se pedir administrador, a pessoa confirma na janela
  do Windows; em computador da empresa, é com o suporte.
- Rode a lista de novo no fim e diga o que saiu e o que ficou.

**Nunca apague** projetos, planilhas, relatórios, manuais nem a pasta de trabalho da pessoa. Eles não são instalação.

## 3. O plugin, por último

Só depois do resto, porque este comando faz parte dele. Dê à pessoa o comando do assistente em uso, para ela rodar:

- Claude Code: `claude plugin uninstall data-analyst-advisor@officetuning`
- Codex: `codex plugin remove data-analyst-advisor@officetuning`

Depois, se ela quiser, pode apagar a pasta `.data-analyst-advisor` do perfil, que só guarda o registro. O Claude Code e o
Codex são programas à parte: a remoção é pelas instruções oficiais de cada um, e a assinatura é cancelada na conta, não
aqui. **Desinstalar não cancela a assinatura**: diga isso.

## O registro que torna isto seguro

`checar-ambiente` e `criar-relatorio` mandam rodar, **antes da primeira instalação**, `desinstalar.ps1 -Registrar`, que
guarda o que a pessoa já tinha, e, depois de cada instalação, `desinstalar.ps1 -Anotar <id>`. O arquivo fica só no
computador, em `.data-analyst-advisor\ambiente.json`, com a data e os nomes dos programas. O primeiro registro nunca é
regravado. Sem registro, tudo vira pergunta.
