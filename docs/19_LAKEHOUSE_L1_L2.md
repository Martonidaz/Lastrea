# 19 — Lakehouse para a Lastrea: L1 (local) ou L2 (Databricks Free Edition), e por que DuckDB

**Data:** 24/10/2026 · **Para que serve:** decidir como a Lastrea passa de "arquivos em camadas" a *lakehouse*, com
as vantagens e desvantagens de cada caminho e a escolha do motor de consulta. Fontes conferidas em 24/10 (seção 6).

---

## 1. Antes de comparar: o que é cada peça

Um *lakehouse* (Armbrust et al., 2021, já nas referências do TCC) separa três coisas que um banco tradicional junta:

| Peça | O que faz | No Databricks | Na Lastrea hoje |
|---|---|---|---|
| **Armazenamento** | os dados, em arquivos abertos (Parquet) | Delta Lake no armazenamento da nuvem | JSONL e NumPy em pastas |
| **Formato de tabela** | um registro de transações sobre os arquivos: cada gravação entra inteira ou não entra (atomicidade), o esquema é imposto, cada versão fica guardada (*time travel*) | Delta Lake | **falta** |
| **Motor de consulta** | lê os arquivos e executa SQL; pode ser trocado sem mover os dados | Spark / Photon, SQL warehouse | Python (pandas, NumPy) |
| **Catálogo** | quem é dono de cada tabela, o esquema, a linhagem, as permissões | Unity Catalog | `ficha` das fontes e `linhagem.json` |
| **Banco transacional (OLTP)** | muitas gravações pequenas e simultâneas (o registro de cada consulta ao chat) | Lakebase (Postgres) | SQLite (`sistema/dados/consultas.sqlite`) |

A diferença que importa: num *lakehouse*, **os dados ficam em formato aberto, e o motor é trocável**. As mesmas
tabelas Delta podem ser lidas pelo DuckDB no notebook e pelo Spark no Databricks, sem conversão.

## 2. Por que DuckDB, e não PostgreSQL ou SQL Server

São ferramentas para trabalhos diferentes. A pergunta certa não é "qual banco é melhor", e sim "qual trabalho cada
um faz".

| | DuckDB | PostgreSQL | SQL Server |
|---|---|---|---|
| **Tipo** | analítico (OLAP), colunar, roda **dentro** do processo Python, sem servidor ("o SQLite das análises") | transacional (OLTP), por linhas, cliente-servidor | transacional, por linhas (com índice colunar opcional), cliente-servidor |
| **Onde ficam os dados** | lê e grava **Delta e Parquet abertos**, onde estiverem | no formato próprio do Postgres, dentro do servidor | no formato próprio, dentro do servidor |
| **É *lakehouse*?** | sim, como motor sobre tabelas abertas: o papel que o Spark faz no Databricks | não: é um banco, e os dados teriam de ser copiados para dentro dele | não, pela mesma razão |
| **Instalação** | `pip install duckdb` | instalar e manter um servidor (serviço do Windows, usuário, senha, porta) | idem; a edição gratuita (Express) é limitada |
| **Licença** | MIT | livre (PostgreSQL License) | proprietária (Express gratuita) |
| **Power BI** | conector da comunidade (ODBC + `.mez`, exige liberar extensões não validadas) ou, mais simples, Parquet | conector nativo | conector nativo, o mais integrado |
| **Na corretora (stack Microsoft e Databricks)** | aparece no trabalho local do engenheiro de dados | aparece como banco de aplicação (no Databricks, o Lakebase é Postgres) | comum como legado de aplicação e de BI |
| **Onde caberia na Lastrea** | **as camadas e as métricas** (analítico) | **o registro de consultas do chat**, quando houver vários usuários (hoje SQLite) | não acrescenta nada que o Postgres não faça, e é proprietário |

**Resumo:** o PostgreSQL é a resposta certa para a parte **transacional** (o registro de consultas, que hoje é
SQLite), e a troca já estava prevista no doc 11 (17/10) para quando houver vários usuários. Para a parte
**analítica e de camadas**, que é o *lakehouse*, o DuckDB é o equivalente local do motor do Databricks, e o SQL
Server só faria sentido se a corretora usasse SQL Server como destino (o seu perfil diz Databricks).

Um cuidado com o DuckDB: a extensão Delta dele **grava só com INSERT**. UPDATE, DELETE e MERGE ainda não existem
(post do DuckDB de 07/05/2026). A recaptura versionada (início e fim de validade de cada unidade) precisa de MERGE, então
a gravação fica com o pacote `deltalake` (delta-rs), e o DuckDB fica com a leitura e o SQL.

## 3. L1 e L2 lado a lado

| Critério | **L1: *lakehouse* local** (Delta + DuckDB no notebook) | **L2: Databricks Free Edition** |
|---|---|---|
| O que se constrói | Bronze, Silver, Gold e as respostas gravadas como tabelas Delta; SQL pelo DuckDB; V1 a V3 como restrições SQL; versões por recaptura; métricas em Parquet para o Power BI | as mesmas tabelas no Unity Catalog; um *pipeline* declarativo (Lakeflow) com *expectations*; painel no Databricks SQL ou Power BI pelo conector nativo |
| O LLM | local, como hoje: a Lastrea inteira roda junta | **continua local**: o Free Edition não roda o Qwen pelo Ollama; o L2 mostra os dados e o registro das respostas, não o sistema ao vivo |
| Custo de tempo | 1 a 2 dias | 2 a 4 dias, com a sua conta (eu não crio contas) |
| Reprodutibilidade para a banca | qualquer um roda com `pip install`; sem conta, sem internet | depende de uma conta; a banca vê, mas não repete |
| Risco no dia da defesa | nenhum externo | **sem SLA**; quota de "uso justo": passou do limite, o processamento desliga até o dia seguinte (em casos extremos, até o fim do mês); conta inativa por muito tempo pode ser apagada |
| Limites técnicos | os do notebook | só *serverless*; **um** SQL warehouse 2X-Small; **um** *pipeline* ativo por tipo; 5 tarefas simultâneas; internet de saída restrita a domínios confiáveis (a recaptura das fontes não roda de lá: os arquivos sobem para um *volume*) |
| Uso | livre | não comercial (o TCC é acadêmico: ok) |
| Power BI | Parquet nativo (simples) ou DuckDB pelo conector da comunidade (exige afrouxar a segurança de extensões do Power BI) | conector nativo do Databricks, com *DirectQuery*, o mesmo da corretora (o Free Edition não é citado na documentação do conector: testar) |
| Valor para o texto do TCC | uma oração ou um quadro na 3.2: as camadas como tabelas Delta, com versões e restrições | o mesmo, mais "na plataforma alvo"; não muda nenhum resultado |
| Valor para a sua carreira | aprende os conceitos (registro de transações, *time travel*, restrições), que são os mesmos do Databricks | aprende a plataforma que a corretora está adotando (Unity Catalog, Lakeflow, SQL warehouse) |
| Caminho para o outro | **as tabelas Delta do L1 sobem para o L2 sem conversão**; o DuckDB lê até o Unity Catalog | voltar ao local exige exportar |

## 4. Recomendação

**L1 agora, desenhado para virar L2.** Para o TCC e a defesa, o L1 é reprodutível, roda sem internet e não corre o
risco de a quota acabar no meio da demonstração. Como o formato é o mesmo (Delta), passar para o Databricks é subir
as tabelas e escrever o *pipeline* declarativo, o que faz sentido **depois de 17/11**, ou antes, só se sobrar tempo
depois do estudo 2 e da revisão do texto.

No texto do TCC, nenhum dos dois vira seção: entra uma oração ou um quadro na 3.2 ("as camadas são tabelas Delta,
consultáveis em SQL, com versões e restrições; o mesmo formato do Databricks"). O centro continua sendo a tese do
doc 18.

## 5. O que o L1 entregaria (para decidir)

1. `ferramentas/lakehouse/exportar.py`: lê a Bronze, a Silver, a Gold e os resultados congelados do `experimento/`
   (só leitura) e grava tabelas Delta em `ferramentas/lakehouse/tabelas/` (fora do Git, regenerável).
2. As restrições V1 a V3 e as verificações da governança como consultas SQL que precisam voltar vazias; um teste no
   nível 4 do `verificar.py` confere que as contagens batem com o experimento (112 = 110 + 2; as respostas do teste).
3. A recaptura versionada no sistema, gravando nova versão da Bronze e a validade de cada unidade (MERGE pelo
   `deltalake`).
4. `metricas.parquet` para o Power BI (risco, revocação e abstenção por configuração, estrato e motivo de barragem). O
   painel no Power BI você monta: é material de estudo, para o fim.

## 6. Fontes (acessadas em 24/10/2026)

- Databricks Free Edition limitations (atualizada em 18/10/2026): https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
- DuckDB, "Delta Grows Up: Writes, Unity Catalog and Time Travel" (07/05/2026): https://duckdb.org/2026/05/07/delta-uc-updates.html
- Conector DuckDB para Power BI: https://github.com/motherduckdb/duckdb-power-query-connector
- Connect Power BI Desktop to Databricks: https://docs.databricks.com/aws/en/partners/bi/power-bi/desktop
- Lakebase: https://docs.databricks.com/aws/en/oltp/about
