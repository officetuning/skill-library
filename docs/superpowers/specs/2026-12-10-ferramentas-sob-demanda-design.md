# Ferramentas sob demanda

**Estado:** implementado na versão simples (2.24.0).

## Pedido

O público não tem intimidade com os programas do trabalho: quando um falta ou está antigo, o Claude
instala. Perguntando antes, e das fontes corretas.

## Caminhos considerados

| | Ganha | Perde |
|---|---|---|
| Só mostrar o comando | não toca na máquina | o leigo não consegue |
| Script próprio de conferir e instalar | versão conferida por código | maior, e o agente ainda pode chamar o `winget` por fora |
| **Regra mais trava por hook (escolhido)** | pouco código; vale para qualquer caminho | a versão antiga só é notada quando atrapalha |

## Desenho

Lista fechada de fontes em `hooks/regras.md`; hook em `Bash` e `PowerShell` que pergunta (fonte oficial)
ou recusa (outra fonte); aviso no início da sessão se o Python faltar.

## Verificado

A pergunta do hook prevaleceu sobre comando já liberado, nos modos padrão e de edição automática.
Instalação real em máquina limpa não foi testada.
