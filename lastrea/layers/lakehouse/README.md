# lastrea/layers/lakehouse: a Lastrea como lakehouse local (L1)

As camadas do experimento viram **tabelas Delta** (Parquet + registro de transações), gravadas pelo `deltalake`
(delta-rs) em `tables/` (fora do Git, regenerável; o histórico do R1 e do R2 fica em `history/`, que não se regenera: veja abaixo), e consultadas em **SQL pelo DuckDB**. Por que este caminho, e
não PostgreSQL, SQL Server ou o Databricks agora: `academic/docs/19_lakehouse_l1_l2.md`.

| Comando (na raiz) | O que faz |
|---|---|
| `python lastrea\layers\lakehouse\lakehouse.py exportar` | grava as 10 tabelas; cada execução é uma versão nova |
| `python lastrea\layers\lakehouse\lakehouse.py conferir` | as 8 restrições de qualidade em SQL; todas têm de voltar vazias |
| `python lastrea\layers\lakehouse\lakehouse.py sql "SELECT * FROM gold_metricas"` | uma consulta qualquer (`--versao N` lê uma versão antiga) |
| `python lastrea\layers\lakehouse\lakehouse.py versoes gold_unidades` | o histórico da tabela (*time travel*) |

**As tabelas.** `bronze_manifesto`, `bronze_respostas` (748 linhas: as 742 chamadas do gabarito e 6 de uma consulta avulsa de 12/10, que não entram em nenhuma métrica), `silver_unidades` (112),
`gold_unidades` (110), `gold_quarentena` (2), `lab_perguntas` (o gabarito, 106), `lab_gulosa` (a resposta gulosa e
V1 a V3 de cada pergunta), `lab_decisoes` (pergunta × configuração), `lab_oficial` (o `resultados_teste.json`) e
`gold_metricas` (a Tabela 2 do TCC 17, a dos resultados, calculada em SQL). Para o Power BI: `tabelas/powerbi/metricas.parquet` e
`decisoes.parquet` (Obter dados › Parquet).

**As restrições** (`RESTRICOES` no script): id único na Gold; reconciliação 112 = 110 + 2; chaves estrangeiras
(unidade → fonte, evidência do gabarito → unidade); proveniência (SHA-256 da unidade = da fonte); estratos coerentes;
métricas = resultados oficiais; e o **V2 escrito como integridade referencial em SQL**, que acha exatamente a
pergunta que o experimento reprovou em V2 (p068). O teste é o `lastrea/tests/test_lakehouse.py` (nível 4 do `verify.py`).

**Duas pastas, duas naturezas** (ambas fora do Git):

| Pasta | O que guarda | Se apagar |
|---|---|---|
| `tables/` | o experimento como tabelas (as 10 acima e o `powerbi/`) | nada se perde: `lakehouse.py exportar` refaz |
| `history/` | o que o R1 (`recaptura_fontes`, `recaptura_quarentena`) e o R2 (`fonte_selic`) acumulam dia a dia | **perde-se**: o site de ontem já mudou e não dá para baixar de novo |

O `history/` fica fora do Git porque muda todo dia (um commit diário de Parquet só incharia o repositório); a cópia
de segurança é a do OneDrive, que sincroniza a pasta do repositório. Para o SQL, é um lakehouse só: o `conectar`
registra as tabelas das duas pastas, e `lakehouse.py sql` e `versoes` enxergam todas.

**A leitura.** O R1, o R2 e o `conectar` leem as tabelas pelo `delta_table.py`: o deltalake diz quais Parquet formam
a versão pedida, e o pyarrow os lê. A leitura direta pelo deltalake (`to_pyarrow_table`) às vezes deixava o processo
parado no fim, depois de terminar o trabalho (uma trava entre as threads do Arrow e o Python desligando; o
`delta_table.py` explica). O resultado é o mesmo; a escrita continua com o `write_deltalake`.

Só lê `lastrea/frozen_experiment/` e o `lineage.json`; nunca grava neles.
