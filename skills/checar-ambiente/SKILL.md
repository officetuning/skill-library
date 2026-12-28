---
name: checar-ambiente
description: "Semáforo do que o computador tem para usar o plugin: Python, Git, Power BI Desktop, módulo SqlServer, Tabular Editor 2, DAX Studio, Node, Playwright e execução de scripts, com o aviso de privacidade (/privacy-settings). Só lê, não instala. Só começa quando a pessoa chama este comando."
disable-model-invocation: true
---

# Checar o ambiente

Para antes de uma aula, de uma consultoria ou quando algo do plugin não roda. A checagem só lê o
computador. Só existe para Windows: em Mac ou Linux, diga isso e pare.

Fale no idioma da pessoa e em palavras comuns.

## 1. Rodar

```powershell
powershell -NoProfile -File "<pasta desta skill>\scripts\checar_ambiente.ps1"
```

Não precisa de Python. Leva de alguns segundos a um minuto.

**Se o Windows bloquear a execução de scripts:** explique que o computador está impedindo o programa
de rodar e peça permissão para liberar **só esta execução** com `-ExecutionPolicy RemoteSigned`. Só
use depois do sim. Se o bloqueio vier da empresa (`Get-ExecutionPolicy -List` mostra `MachinePolicy`
ou `UserPolicy` definidos), não contorne: avise que é preciso falar com o suporte e pare.

## 2. Mostrar

Repita o semáforo em lista curta, um item por linha, e o resultado geral:

- **Vermelho:** impede o uso básico. Resolver antes de começar.
- **Amarelo:** só faz falta para o recurso citado em "Serve para". Se a pessoa não vai usar o recurso,
  não precisa fazer nada.
- **Verde:** pronto.
- **Aviso:** o uso das conversas para treinar os modelos. Sempre mostre e peça para conferir pelo caminho
  do plano (`/privacy-settings` só existe no Claude Code, em Pro, Max e Ultra). **No Codex** (o script lê as
  variáveis `CODEX_*` e dá o Codex como assistente mesmo quando aberto de dentro do Claude Code) o aviso diz que a opção
  não existe lá e manda conferir na conta; não mande digitar `/privacy-settings`. Não muda o resultado geral. O valor vem de um registro local sem documentação,
  que pode estar desatualizado: não o apresente como certo, não mude a opção e não abra o
  `.claude.json` para olhar outra coisa. Com dados de cliente, lembre que o que o agente lê é enviado
  mesmo com o treino desligado.

A checagem diz o que foi encontrado, não se a versão é a mais nova.

## 3. Resolver, se a pessoa quiser

Ofereça primeiro os vermelhos, um de cada vez, e os amarelos apenas do que ela vai usar. Pergunte antes
de cada instalação e use somente o comando mostrado em "Resolver", que aponta para a fonte oficial.
**Antes da primeira instalação**, guarde o que a pessoa já tinha; **depois de cada uma**, anote. É o que permite ao
`/data-analyst-advisor:desinstalar` remover só o que veio do plugin. Diga à pessoa que esse comando existe.

```powershell
powershell -NoProfile -File "<pasta das skills>\desinstalar\scripts\desinstalar.ps1" -Registrar
powershell -NoProfile -File "<pasta das skills>\desinstalar\scripts\desinstalar.ps1" -Anotar <id>
```

Ids: `sqlserver`, `tabulareditor`, `daxstudio`, `node`, `python`, `git`, `desktop`, `pillow` e `pasta-builder` (o Playwright).

**Computador de empresa:** antes de instalar, ofereça o texto pronto para a TI e o que fazer se ela disser não:
`references/empresa-e-ti.md`.

Sem `winget`, bloqueado ou pedindo administrador: mostre o site oficial e pare. Depois de instalar,
peça para reabrir o Claude Code e rode a checagem de novo.
