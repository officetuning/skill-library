# Conferir os números do relatório contra a fonte (SELECT)

"Nenhum número é dado como certo sem conferir." Quando a fonte é um banco SQL Server, a conferência é
**sua**: rode você o `SELECT`, compare com o valor que o Power BI mostra e relate a diferença. Não peça à
pessoa para conferir, e não peça para instalar SQL: quem usa o plugin num cliente quase sempre já tem acesso.

Com qualquer fonte (banco ou planilha): antes de dizer "nenhum" ou "todos", confira a **contagem**.
Um percentual arredondado para 0% ou 100% esconde poucos casos.

## Roteiro
1. **Valor do Power BI.** Leia no motor do modelo (`ler-resultado-no-motor.md`, `scripts/consulta_motor.ps1`)
   ou na captura da tela. Anote medida, filtro e período.
2. **Servidor e banco.** Estão no próprio modelo: procure `Sql.Database(` nas partições
   (`tables/*.tmdl`) ou nos parâmetros (`expressions.tmdl`). Use esses valores; não pergunte.
3. **O que já existe na máquina**, antes de falar em instalar:
   - módulo do PowerShell: `Get-Module -ListAvailable SqlServer` (é o mesmo que o plugin já usa; traz `Invoke-Sqlcmd`);
   - utilitário: `Get-Command sqlcmd -ErrorAction SilentlyContinue`;
   - instância local: `Get-Service 'MSSQL*'`; na rede, `sqlcmd -L`.
4. **Rode só leitura**, com a mesma conta do Power BI (autenticação do Windows):

   ```powershell
   Invoke-Sqlcmd -ServerInstance '<servidor>' -Database '<banco>' -TrustServerCertificate `
       -ApplicationIntent ReadOnly -Query "SELECT SUM(Valor) AS Total FROM dbo.VwFatVenda WHERE Data >= '2026-01-01' AND Data < '2027-01-01'"
   ```

   No Git Bash, `sqlcmd -i arquivo.sql` já devolveu um erro enganoso ("-E e -U/-P são mutuamente exclusivos")
   sem nenhuma opção `-U`/`-P` [visto em uma máquina, causa não investigada]; passe o texto:
   `sqlcmd -E -C -Q "$(cat arquivo.sql)"`. O módulo `Invoke-Sqlcmd` acima não tem esse problema.

   Só `SELECT`. Nada de `INSERT`, `UPDATE`, `DELETE`, `EXEC` de procedure que grave, nem `DROP`.
5. **Compare** com o valor do passo 1 e escreva as duas contas lado a lado. Se divergirem, procure antes
   de concluir erro: filtro de data (`<= hoje`), transformação do Power Query, relacionamento, moeda
   (4 casas) e linhas duplicadas.

## Dado público ou cadastro: item por item, não só o total
Total certo não prova as linhas certas. Numa planilha de população, o total do país, do estado e de cada coluna batia, e dois
municípios vizinhos estavam com milhares de moradores trocados entre si [jan/2027]. Obrigatório (regra MO16):
1. Compare **cada item** com a fonte oficial, pelo código (nunca pelo nome), e liste só as diferenças.
2. Achou diferença? Confirme em **outra tabela da mesma fonte** antes de dizer qual está errada.
3. Corrija no preparo dos dados, com a origem e a data no comentário, sem mudar o arquivo da pessoa. Mudar número
   de relatório publicado pede o sim dela.
4. Sem como baixar a fonte, compare o que puder: soma das partes de cada linha e variação fora do comum entre dois períodos.

**Latitude e longitude** de município: `scripts/conferir_coordenadas.py` diz quais pontos caem fora do município da linha
(nomes parecidos trocados, sinal invertido). Num arquivo com os 5.570 municípios levou 4 segundos, depois de baixar a malha do IBGE, e
achou 12 das 15 cidades trocadas; as outras 3 estavam a menos de 5 km da divisa, a folga padrão.

## Simulador e calculadora
Quando a escolha do leitor muda uma conta (tempo da prova, reajuste, número de contratações), não há total na fonte para
comparar: o relatório pode errar com dados certos. **Obrigatório antes de entregar** (regra MO15):
1. Escreva a regra em uma frase e de onde ela vem (fórmula publicada, política da empresa, a própria pessoa).
2. Monte **ao menos cinco casos**: um comum, os dois extremos, um no limite de uma faixa e uma escolha sem resposta.
3. Refaça cada caso **por outro caminho** (planilha, Python ou papel), sem copiar a DAX: copiar repete o mesmo erro.
4. Leia o valor do relatório com `scripts/consulta_motor.ps1` e compare com a mesma casa decimal que a tela mostra.
   Diferença entre dois valores arredondados: subtraia os **arredondados**, ou a conta não fecha para quem lê.

| Caso | Escolhas | Refeito por fora | No relatório | Igual? |
|---|---|---|---|---|
| comum | | | | |

Guarde a tabela com o projeto. `conferir_relacoes.py --filtros` aponta as escolhas soltas que alimentam medidas.

## Primeira atualização de uma fonte nova
Na primeira vez que o Desktop atualiza uma fonte SQL, ele abre duas janelas que **só a pessoa** responde,
e o `consulta_motor.ps1` fica esperando (depois de 60 s ele avisa e traz a janela para a tela):
1. **Banco de dados SQL Server**: aba **Windows**, **Usar minhas credenciais atuais**, **Conectar**.
2. **Suporte a Criptografia** (conexão sem criptografia, certificado próprio de servidor local): **OK**.
Peça isso à pessoa de forma objetiva, uma vez; nas próximas atualizações as janelas não voltam.
A janela do Desktop pode abrir fora do monitor; o script a traz para o centro.

## Quando instalar
Só se o passo 3 não achar nada. Primeiro o módulo (`Install-Module -Name SqlServer -Scope CurrentUser`,
a fonte aceita pelo plugin); explique à pessoa em uma frase e instale com o sim dela.

**Banco (SQL Server)**, só quando a conferência precisa dele e não há nenhum acessível. O banco do relatório já é
a fonte: use-o antes de pensar em instalar outro. Se for mesmo preciso:
1. **Levante o ambiente**: versão do Windows, o que já está instalado (`Get-Service MSSQL*`, `sqlcmd`, módulo
   `SqlServer`), espaço em disco, o que o relatório vai usar (só o mecanismo, base de teste).
2. **Descubra a versão em fonte oficial da Microsoft na hora** (página de downloads e de ciclo de vida do SQL
   Server no Microsoft Learn). Nunca de memória e **nunca uma versão anterior** à última estável: a pessoa
   perdeu tempo com uma versão antiga.
3. **Escolha a mais nova entre as estáveis e compatíveis** com o Windows e com o Power BI Desktop da máquina
   (edição Developer para teste, nunca produção). Diga à pessoa qual versão, de onde veio a informação e por que
   é a ideal.
4. **Só instale com o sim dela.** Se a instalação automática falhar (o `winget` falha com o instalador SSEI),
   use o instalador oficial baixado da Microsoft e relate o erro exato.
Se não houver acesso (rede, permissão) e a pessoa não aprovar a instalação, relate o erro exato e o que ficou
sem conferir.

**[verificado: 12/12/2026, SQL Server 2025 Developer local, base fictícia]** Do M do modelo ao `SELECT`:
total e soma por grupo bateram com o motor do Desktop, com `-ApplicationIntent ReadOnly`. **Ainda não
verificado em cliente** (rede, permissões, credenciais de outro domínio).
