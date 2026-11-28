# ADRs: as decisões de arquitetura da Lastrea

Cada arquivo registra uma decisão já tomada: o contexto, a decisão, as consequências (+ e −) e as fontes no
repositório. Formato curto (Nygard). Nenhum ADR muda uma decisão: eles descrevem o que existe (doc 21, lote 5).
Os nomes seguem o `CONTEXT.md`.

| ADR | Decisão | Data |
|---|---|---|
| [0001](0001_short_answers_without_llm_judge.md) | Respostas curtas e verificáveis, julgadas contra um gabarito, sem LLM-juiz | 11/10/2026 |
| [0002](0002_medallion_with_llm_output_in_bronze.md) | Pipeline medalhão em cinco camadas, com a saída do LLM na Bronze como dado não confiável | 11/10/2026 |
| [0003](0003_small_local_llm.md) | LLM pequeno e local: Qwen2.5-3B no Ollama, com a saída presa ao esquema; embeddings bge-m3 | 10 a 12/10/2026 |
| [0004](0004_cpu_only.md) | Só CPU, com a trava na própria requisição e o registro do processador | 14 e 15/10/2026 |
| [0005](0005_hybrid_search_rrf.md) | Busca híbrida BM25 + densa (bge-m3), fundida por RRF (k = 60), com as vizinhas até 6.000 caracteres | 11 e 12/10/2026 |
| [0006](0006_controls_and_tau_on_validation.md) | Controles determinísticos (V) e consistência (C), com o τ calibrado só na validação; a base não lê o gabarito | 11 a 15/10/2026 |
| [0007](0007_freeze_by_sha256.md) | Congelamento por tag e pelo SHA-256 de cada arquivo, conferido a cada verificação; bytes preservados | 15/10/2026 (tag) e 19/10/2026 (repositório) |
| [0008](0008_system_reuses_frozen_code.md) | A Lastrea em uso reutiliza o código congelado pela ponte, com teste de equivalência | 17 e 22/10/2026 |
| [0009](0009_local_lakehouse.md) | Lakehouse local (L1): tabelas Delta gravadas pelo delta-rs e SQL pelo DuckDB; não PostgreSQL | 24/10/2026 |
| [0010](0010_preregistered_study2.md) | Estudo 2 pré-registrado | 24 a 26/10/2026 |
| [0011](0011_selic_by_sql_and_recapture.md) | O número do dia sem LLM (Selic por SQL) e a recaptura diária das fontes, sem trocar as fontes do experimento | 24 a 26/10/2026 |
| [0012](0012_open_webui_chat_and_openai_api.md) | Chat Open WebUI em ambiente próprio, falando com uma API compatível com a OpenAI; uma consulta por vez | 17 a 22/10/2026 |
| [0013](0013_two_vocabularies.md) | Dois vocabulários, texto × código, traduzidos só na exibição | 17/10/2026 (configurações) e 30/10/2026 (lote 4) |
| [0014](0014_versioned_data_policy.md) | A política de dados como arquivo versionado; governança e observabilidade que não mudam decisões | 23/10/2026 |
| [0015](0015_the_name_lastrea.md) | O nome Lastrea | 18 e 22/10/2026 |
| [0016](0016_study2_closure.md) | O congelamento do fecho do estudo 2 e o registro do ambiente da rodada | 27/10/2026 |
| [0017](0017_five_steps_one_per_folder.md) | Subir a Lastrea em cinco passos, um por pasta, no lugar do comando único (substituída pela 0018) | 29/10/2026 |
| [0018](0018_one_script_and_services_from_the_panel.md) | Um script só, e o painel liga o Ollama, o chat e o modo da API | 18/11/2026 |
| [0019](0019_free_conversation_and_internet_on_demand.md) | A Lastrea (automático), com as travas do TCC em toda pergunta, e a internet sob demanda | 21/11/2026 |
