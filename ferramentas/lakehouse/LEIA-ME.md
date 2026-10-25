# ferramentas/lakehouse: a Lastrea como lakehouse local (L1)

As camadas do experimento viram **tabelas Delta** (Parquet + registro de transações), gravadas pelo `deltalake`
(delta-rs) em `tabelas/` (fora do Git, regenerável), e consultadas em **SQL pelo DuckDB**. Por que este caminho, e
não PostgreSQL, SQL Server ou o Databricks agora: `docs/19_LAKEHOUSE_L1_L2.md`.

| Comando (na raiz) | O que faz |
|---|---|
| `python ferramentas\lakehouse\lakehouse.py exportar` | grava as 10 tabelas; cada execução é uma versão nova |
| `python ferramentas\lakehouse\lakehouse.py conferir` | as 8 restrições de qualidade em SQL; todas têm de voltar vazias |
| `python ferramentas\lakehouse\lakehouse.py sql "SELECT * FROM gold_metricas"` | uma consulta qualquer (`--versao N` lê uma versão antiga) |
| `python ferramentas\lakehouse\lakehouse.py versoes gold_unidades` | o histórico da tabela (*time travel*) |

**As tabelas.** `bronze_manifesto`, `bronze_respostas` (as 748 chamadas ao modelo), `silver_unidades` (112),
`gold_unidades` (110), `gold_quarentena` (2), `lab_perguntas` (o gabarito, 106), `lab_gulosa` (a resposta gulosa e
V1 a V3 de cada pergunta), `lab_decisoes` (pergunta × configuração), `lab_oficial` (o `resultados_teste.json`) e
`gold_metricas` (a Tabela 1 do TCC, calculada em SQL). Para o Power BI: `tabelas/powerbi/metricas.parquet` e
`decisoes.parquet` (Obter dados › Parquet).

**As restrições** (`RESTRICOES` no script): id único na Gold; reconciliação 112 = 110 + 2; chaves estrangeiras
(unidade → fonte, evidência do gabarito → unidade); proveniência (SHA-256 da unidade = da fonte); estratos coerentes;
métricas = resultados oficiais; e o **V2 escrito como integridade referencial em SQL**, que acha exatamente a
pergunta que o experimento reprovou em V2 (p068). O teste é o `testes/test_lakehouse.py` (nível 4 do `verificar.py`).

Só lê `experimento/` e o `linhagem.json`; nunca grava neles.
