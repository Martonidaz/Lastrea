# src/lastrea/domain/brokerage/selic: o R2, uma fonte estruturada consultada sem LLM

**A ideia.** "Qual a Selic hoje?" não é caso de RAG. A meta Selic é um número do dia, publicado pelo Banco Central
como dado estruturado. A resposta certa vem de uma consulta SQL a uma tabela Delta, citando a linha (a série e a
data de referência), sem um modelo lendo número em texto: onde dá para não depender do LLM, não se depende
(academic/docs/18, seção 8.7). É a mesma tese do TCC, a confiança vem do dado conferido, levada ao limite.

| O quê | Como |
|---|---|
| Fonte | Banco Central do Brasil, SGS, série **432** (Meta Selic definida pelo Copom), diária, % a.a., licença ODbL |
| API | `https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados?formato=json&dataInicial=dd/mm/aaaa&dataFinal=dd/mm/aaaa` (filtros obrigatórios desde 26/03/2025; até 10 anos por consulta) |
| Tabela | `src/lastrea/layers/lakehouse/historico/fonte_selic` (Delta; fora do Git e não regenerável): serie, data, valor, unidade, capturado_em, url |
| Ingestão | incremental: só da data seguinte à última gravada até hoje; nunca duplica uma data; uma versão Delta por atualização |
| Consulta | o valor de data mais recente que não passa da data pedida; "não encontrei" se não houver; aviso se a tabela estiver velha |

```powershell
python -m lastrea.domain.brokerage.selic.selic atualizar                  # roda também na tarefa diária do R1 (src\lastrea\layers\recapture\run.ps1)
python -m lastrea.domain.brokerage.selic.selic consultar
python -m lastrea.domain.brokerage.selic.selic consultar --em 2025-06-18  # "a resposta certa em D": o gabarito ganha data
python -m lastrea.layers.lakehouse.lakehouse sql "SELECT data, valor FROM fonte_selic ORDER BY data DESC LIMIT 5"
python -m lastrea.layers.lakehouse.lakehouse versoes fonte_selic
```

**Por que não entra no chat agora.** Levar isso ao chat pede um roteador entre "pergunta de regra" (RAG, com os
controles) e "pergunta de número do dia" (SQL): é o R3, depois da entrega. Teste: `python tests\test_selic.py`.
