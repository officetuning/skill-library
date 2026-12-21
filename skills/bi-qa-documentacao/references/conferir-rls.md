# Conferir um relatório com RLS (segurança por linha)

A captura de tela (`capturar_relatorio.ps1`) mostra a **visão do autor, sem RLS**: ela não prova o que cada
pessoa vê. Diga isso ao entregar.

1. **No Desktop: Modelagem › Exibir como.** Marque o papel e, em RLS dinâmico, também **Outro usuário** com o
   UPN (o e-mail de entrada) da pessoa. Teste um usuário conhecido e um **desconhecido**, que deve ver vazio.
   Não funciona em DirectQuery com logon único.
2. **Por DAX, só com o papel** (sem usuário): serve para ver que o filtro aplica. Personificar um usuário por
   consulta falhou com erro de autenticação em uma máquina [visto uma vez, causa não investigada].
3. **Para capturar a visão de uma pessoa**, simule numa **cópia** do projeto com um filtro de relatório igual
   ao que o papel aplicaria, e apague a cópia. É simulação: não testa a regra DAX nem o login.
4. **No Serviço: Segurança › Testar como função.** Em RLS dinâmico, a documentação diz que o teste usa a
   **sua** identidade; para confirmar o que outra pessoa vê (sobretudo convidado externo), ela precisa entrar
   com a própria conta. Administrador, Membro e Colaborador do workspace não têm RLS aplicada.

Para escrever ou revisar as regras e provar o que cada papel vê no motor, veja a skill `powerbi-seguranca-rls`.

Fontes: [RLS no Power BI](https://learn.microsoft.com/fabric/security/service-admin-row-level-security) e
[validar papéis no Desktop](https://learn.microsoft.com/power-bi/report-server/row-level-security-report-server).
