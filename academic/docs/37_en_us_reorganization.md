# 37 · A reorganização em en-us e snake_case: os nomes antigos e os novos (aprovada pelo Daniel em 18/11, 19h32)

**18/11/2026, 19h40.** Pedido do Daniel (19h23): só o que a apresentação usa na raiz, a pasta `dominio` dentro da
plataforma, um script só e os nomes de pastas e arquivos em inglês, com snake_case. São **440 arquivos** que mudam de
lugar ou de nome, com `git mv` (o Git guarda a história de cada um; o conteúdo só muda onde cita outro caminho).

## 1. A raiz depois da mudança

```
Lastrea/
├── README.md · requirements.txt · .gitignore · .gitattributes
├── start.py                 o único script (etapa seguinte: sobe a API e abre o painel; o painel liga o Ollama e o chat)
├── lastrea/                 a plataforma (era plataforma/); não pode se chamar platform/, o nome de um módulo do Python
│   ├── domain/brokerage/    era dominio/corretora/
│   ├── frozen_experiment/   era pesquisa/estudo1/ (o que está dentro não muda de nome: veja a seção 4)
│   ├── operations/          era operacao/ (até o start.py ficar pronto; depois, só o sharing/ fica)
│   └── tests/               era testes/
└── academic/                era academico/ (as capturas de visao/ e painel/ em academic/captures/, fora do Git)
```

## 2. As pastas

| Antes | Agora |
|---|---|
| `academico/` | `academic/` |
| `academico/docs/` | `academic/docs/` |
| `academico/docs/adr/` | `academic/docs/adr/` |
| `academico/docs/diagramas/` | `academic/docs/diagrams/` |
| `academico/docs/revisao_27-10/` | `academic/docs/review_2026_10_27/` |
| `academico/ferramentas/` | `academic/tools/` |
| `academico/ferramentas/fila/` | `academic/tools/queue/` |
| `academico/ferramentas/fluxograma/` | `academic/tools/flowchart/` |
| `academico/historico/` | `academic/history/` |
| `academico/pesquisa/contas/` | `academic/research/notebooks/` |
| `academico/pesquisa/estudo2/` | `academic/research/study2/` |
| `academico/texto/` | `academic/text/` |
| `academico/texto/fonte/` | `academic/text/source/` |
| `academico/texto/fonte/eq/` | `academic/text/source/equations/` |
| `academico/texto/fonte/fig/` | `academic/text/source/figures/` |
| `academico/texto/fonte/modelo/` | `academic/text/source/template/` |
| `dominio/` | `lastrea/domain/` |
| `dominio/corretora/` | `lastrea/domain/brokerage/` |
| `dominio/corretora/selic/` | `lastrea/domain/brokerage/selic/` |
| `operacao/` | `lastrea/operations/` |
| `operacao/1_preparar/` | `lastrea/operations/step1_prepare/` |
| `operacao/2_ollama/` | `lastrea/operations/step2_ollama/` |
| `operacao/3_api/` | `lastrea/operations/step3_api/` |
| `operacao/4_chat/` | `lastrea/operations/step4_chat/` |
| `operacao/5_abrir/` | `lastrea/operations/step5_open/` |
| `operacao/6_compartilhar/` | `lastrea/operations/sharing/` |
| `pesquisa/estudo1/` | `lastrea/frozen_experiment/` |
| `plataforma/` | `lastrea/` |
| `plataforma/api/` | `lastrea/api/` |
| `plataforma/camadas/` | `lastrea/layers/` |
| `plataforma/camadas/lakehouse/` | `lastrea/layers/lakehouse/` |
| `plataforma/camadas/recaptura/` | `lastrea/layers/recapture/` |
| `plataforma/chat/` | `lastrea/chat/` |
| `plataforma/chat/telas/` | `lastrea/chat/screens/` |
| `plataforma/diagnostico/` | `lastrea/diagnostics/` |
| `plataforma/governanca/` | `lastrea/governance/` |
| `plataforma/governanca/acesso/` | `lastrea/governance/access/` |
| `plataforma/linhagem/` | `lastrea/lineage/` |
| `plataforma/observabilidade/` | `lastrea/observability/` |
| `plataforma/painel/` | `lastrea/admin_panel/` |
| `plataforma/painel/estatico/` | `lastrea/admin_panel/static/` |
| `plataforma/portoes/` | `lastrea/gates/` |
| `plataforma/portoes/entrega/` | `lastrea/gates/delivery/` |
| `plataforma/servico/` | `lastrea/serving/` |
| `plataforma/servico/busca/` | `lastrea/serving/search/` |
| `plataforma/servico/modelos/` | `lastrea/serving/models/` |
| `plataforma/servico/resposta/` | `lastrea/serving/answer/` |
| `testes/` | `lastrea/tests/` |

## 3. Os arquivos (o nome vale em qualquer pasta)

| Antes | Agora |
|---|---|
| `.env.exemplo` | `.env.example` |
| `0001-respostas-curtas-sem-llm-juiz.md` | `0001_short_answers_without_llm_judge.md` |
| `0002-medalhao-com-a-saida-do-llm-na-bronze.md` | `0002_medallion_with_llm_output_in_bronze.md` |
| `0003-llm-pequeno-e-local.md` | `0003_small_local_llm.md` |
| `0004-so-cpu.md` | `0004_cpu_only.md` |
| `0005-busca-hibrida-rrf.md` | `0005_hybrid_search_rrf.md` |
| `0006-controles-e-tau-na-validacao.md` | `0006_controls_and_tau_on_validation.md` |
| `0007-congelamento-por-sha256.md` | `0007_freeze_by_sha256.md` |
| `0008-sistema-reusa-o-codigo-congelado.md` | `0008_system_reuses_frozen_code.md` |
| `0009-lakehouse-local.md` | `0009_local_lakehouse.md` |
| `0010-estudo-2-pre-registrado.md` | `0010_preregistered_study2.md` |
| `0011-selic-por-sql-e-recaptura.md` | `0011_selic_by_sql_and_recapture.md` |
| `0012-chat-open-webui-e-api-openai.md` | `0012_open_webui_chat_and_openai_api.md` |
| `0013-dois-vocabularios.md` | `0013_two_vocabularies.md` |
| `0014-politica-de-dados-versionada.md` | `0014_versioned_data_policy.md` |
| `0015-o-nome-lastrea.md` | `0015_the_name_lastrea.md` |
| `0016-fecho-do-estudo-2.md` | `0016_study2_closure.md` |
| `0017-cinco-passos-um-por-pasta.md` | `0017_five_steps_one_per_folder.md` |
| `01_resumo_e_introducao.ipynb` | `01_summary_and_introduction.ipynb` |
| `02_llm_e_busca.ipynb` | `02_llm_and_search.ipynb` |
| `03_consistencia_e_entropia.ipynb` | `03_consistency_and_entropy.ipynb` |
| `04_engenharia_de_dados.ipynb` | `04_data_engineering.ipynb` |
| `05_metricas.ipynb` | `05_metrics.ipynb` |
| `06_tamanho_da_amostra.ipynb` | `06_sample_size.ipynb` |
| `07_po_tdd_lambda_turing.ipynb` | `07_or_tdd_lambda_turing.ipynb` |
| `11_PIVO_BASE_DE_CONHECIMENTO.md` | `11_knowledge_base_pivot.md` |
| `12_NOTAS_PARA_O_TEXTO_FINAL.md` | `12_notes_for_the_final_text.md` |
| `13_ONDE_ESTAMOS.md` | `13_where_we_are.md` |
| `14_FILA_DO_TEXTO.md` | `14_text_queue.md` |
| `15_USABILIDADE_GOVERNANCA_OBSERVABILIDADE.md` | `15_usability_governance_observability.md` |
| `16_ROTEIRO_DA_DEMONSTRACAO.md` | `16_demo_script.md` |
| `17_REFERENCIAS_DE_MERCADO.md` | `17_market_references.md` |
| `18_PROBLEMA_FORCAS_E_FRAQUEZAS.md` | `18_problem_strengths_and_weaknesses.md` |
| `19_LAKEHOUSE_L1_L2.md` | `19_lakehouse_l1_l2.md` |
| `1_resposta_com_fonte.png` | `1_answer_with_source.png` |
| `21_REVISAO_DO_PROJETO.md` | `21_project_review.md` |
| `22_PROPOSTA_TCC17.md` | `22_tcc17_proposal.md` |
| `23_SPARK_KAFKA_REDE_E_PAINEL.md` | `23_spark_kafka_network_and_panel.md` |
| `24_PROPOSTA_TCC18.md` | `24_tcc18_proposal.md` |
| `25_TCC20_FILA_DEGRADACAO_FRESCOR.md` | `25_tcc20_queue_degradation_freshness.md` |
| `26_PROMPT_PAINEL_E_CONSOLE.md` | `26_prompt_panel_and_console.md` |
| `27_PAINEL_PRODUTO_FINAL.md` | `27_panel_final_product.md` |
| `28_PROMPT_CONTINUACAO_DO_PAINEL.md` | `28_prompt_panel_continuation.md` |
| `2_validacao_x_artefato.png` | `2_validation_vs_artifact.png` |
| `31_FLUXO_3D_DESENHO.md` | `31_flow_3d_design.md` |
| `32_FLUXO_3D_MODIFICACOES.md` | `32_flow_3d_changes.md` |
| `33_PLANO_FLUXO_3D.md` | `33_flow_3d_plan.md` |
| `3_sem_controle_x_artefato.png` | `3_no_control_vs_artifact.png` |
| `abrir_navegador.py` | `open_browser.py` |
| `agendar.ps1` | `schedule.ps1` |
| `analitico.py` | `analytics.py` |
| `andamento.py` | `progress.py` |
| `arquitetura_dominio.md` | `architecture_domain.md` |
| `carregar.py` | `load.py` |
| `catalogo.json` | `catalog.json` |
| `chave_api.py` | `api_key.py` |
| `codigo_ferramentas_testes.md` | `code_tools_tests.md` |
| `codigo_sistema.md` | `code_system.md` |
| `comparar_processadores.py` | `compare_processors.py` |
| `compartilhar_painel.py` | `share_panel.py` |
| `comum.py` | `common.py` |
| `conceito_busca.pdf` | `concept_search.pdf` |
| `conceito_busca.png` | `concept_search.png` |
| `conceito_qualidade.pdf` | `concept_quality.pdf` |
| `conceito_qualidade.png` | `concept_quality.png` |
| `conceito_resposta.pdf` | `concept_answer.pdf` |
| `conceito_resposta.png` | `concept_answer.png` |
| `conferir_citacoes.py` | `check_citations.py` |
| `conferir_congelamento.py` | `check_freeze.py` |
| `conferir_gabarito.py` | `check_answer_key.py` |
| `conferir_ollama.py` | `check_ollama.py` |
| `configuracao.py` | `configuration.py` |
| `congelado.py` | `frozen.py` |
| `congelamento.json` | `freeze.json` |
| `congelamento_fecho_estudo2.json` | `freeze_study2_closure.json` |
| `consistencia.py` | `consistency.py` |
| `consultas.cypher` | `queries.cypher` |
| `conteudo.txt` | `content.txt` |
| `contratos.py` | `contracts.py` |
| `D1_componentes.md` | `d1_components.md` |
| `D2_sequencia_de_uma_pergunta.md` | `d2_question_sequence.md` |
| `D3_fluxo_de_dados.md` | `d3_data_flow.md` |
| `D4_estudo2.md` | `d4_study2.md` |
| `D5_implantacao.md` | `d5_deployment.md` |
| `D6_modelo_de_dominio.md` | `d6_domain_model.md` |
| `dados.py` | `data.py` |
| `densa.py` | `dense.py` |
| `documentacao.md` | `documentation.md` |
| `EQUACOES.md` | `equations.md` |
| `equacoes.py` | `equations.py` |
| `equacoes.tex` | `equations.tex` |
| `explorar.py` | `explore.py` |
| `exportar_linhagem.py` | `export_lineage.py` |
| `figura3.py` | `figure3.py` |
| `figura_conceitos.py` | `figure_concepts.py` |
| `figura_grafos.py` | `figure_graphs.py` |
| `figura_plataforma.py` | `figure_platform.py` |
| `fila.py` | `queue.py` |
| `fluxograma.html` | `flowchart.html` |
| `fontes-OFL.txt` | `fonts_ofl.txt` |
| `formato.py` | `formatting.py` |
| `glossario.txt` | `glossary.txt` |
| `glossario_fonte.py` | `glossary_source.py` |
| `glossario_referencia.md` | `glossary_reference.md` |
| `gravado.py` | `recorded.py` |
| `Guia do TCC 16.pdf` | `tcc16_guide.pdf` |
| `Guia do TCC.pdf` | `tcc_guide_2026_10_13.pdf` |
| `GUIA_DO_TCC_16.md` | `tcc16_guide.md` |
| `hibrida_rrf.py` | `hybrid_rrf.py` |
| `LEIA-ME.md` | `README.md` |
| `leitura.py` | `read_only.py` |
| `linhagem.json` | `lineage.json` |
| `medir.py` | `measure.py` |
| `metricas.py` | `metrics.py` |
| `painel.css` | `panel.css` |
| `painel.html` | `panel.html` |
| `painel.js` | `panel.js` |
| `papel.py` | `value_role.py` |
| `plataforma_dataops.pdf` | `platform_dataops.pdf` |
| `plataforma_dataops.png` | `platform_dataops.png` |
| `plataforma_linhagem.pdf` | `platform_lineage.pdf` |
| `plataforma_linhagem.png` | `platform_lineage.png` |
| `plataforma_mapa.pdf` | `platform_map.pdf` |
| `plataforma_mapa.png` | `platform_map.png` |
| `plataforma_matriz.pdf` | `platform_matrix.pdf` |
| `plataforma_matriz.png` | `platform_matrix.png` |
| `politica_de_dados.json` | `data_policy.json` |
| `preparar.py` | `prepare.py` |
| `public-sans.woff2` | `public_sans.woff2` |
| `rastreabilidade.json` | `traceability.json` |
| `rastreabilidade.py` | `traceability.py` |
| `recapturar.py` | `recapture.py` |
| `registro.py` | `registry.py` |
| `responder.py` | `respond.py` |
| `retorno.py` | `feedback.py` |
| `rodar.ps1` | `run.ps1` |
| `rodar_caderno.py` | `run_notebook.py` |
| `rotas.py` | `routes.py` |
| `seguranca_operacao.md` | `security_operations.md` |
| `sem_base.py` | `without_base.py` |
| `senha.py` | `password.py` |
| `sessoes.py` | `sessions.py` |
| `simulacao.json` | `simulation.json` |
| `simular.py` | `simulate.py` |
| `subir_api.py` | `start_api.py` |
| `subir_chat.py` | `start_chat.py` |
| `tabela_delta.py` | `delta_table.py` |
| `TCC_11_artigo_completo.docx` | `tcc_11_full_article.docx` |
| `TCC_7.pdf` | `tcc_7.pdf` |
| `test_avaliar2.py` | `test_evaluate2.py` |
| `test_compartilhar.py` | `test_sharing.py` |
| `test_conferir_janela.py` | `test_review_window.py` |
| `test_diagnostico.py` | `test_diagnostics.py` |
| `test_estudo2.py` | `test_study2.py` |
| `test_executar.py` | `test_operations.py` |
| `test_fecho_estudo2.py` | `test_study2_closure.py` |
| `test_ferramentas.py` | `test_tools.py` |
| `test_fila.py` | `test_queue.py` |
| `test_fluxo3d.py` | `test_flow_3d.py` |
| `test_metricas.py` | `test_metrics.py` |
| `test_painel_citacao.py` | `test_panel_citation.py` |
| `test_painel_navegador.py` | `test_panel_browser.py` |
| `test_papel.py` | `test_value_role.py` |
| `test_preparar_rodada.py` | `test_prepare_run.py` |
| `test_rastreabilidade.py` | `test_traceability.py` |
| `test_recaptura.py` | `test_recapture.py` |
| `test_robustez.py` | `test_robustness.py` |
| `test_roteiro.py` | `test_script.py` |
| `test_senha.py` | `test_password.py` |
| `test_sistema.py` | `test_system.py` |
| `test_texto.py` | `test_text.py` |
| `test_violacoes.py` | `test_violations.py` |
| `tipo_pedido.py` | `requested_type.py` |
| `validacao.py` | `validation.py` |
| `verificar.py` | `verify.py` |
| `vitrine.py` | `showcase.py` |
| `TCC_NN.pdf`, `TCC_NN.docx`, `TCC_NN_com_glossario.*` | `tcc_NN.pdf`, `tcc_NN.docx`, `tcc_NN_with_glossary.*` |

## 4. O que não muda de nome, e por quê

| O quê | Por quê |
|---|---|
| os arquivos dentro de `lastrea/frozen_experiment/` (`base.py`, `avaliar.py`, `dados/`…) | estão congelados por SHA-256 desde 15/10, e o código congelado se importa pelo nome (`from base import …`, `from selecao import …`); só a pasta muda |
| os arquivos de `academic/research/study2/` (salvo o `LEIA-ME.md`) | o estudo 2 é pré-registrado: o `avaliar2.py` está congelado e cita os nomes; ele roda no ramo `tcc16-objetividade` |
| o que está dentro de `academic/history/` (salvo o `LEIA-ME.md`) | é o registro do que veio antes, como era |
| `README.md`, `docker-compose.yml`, `__init__.py`, `app.py`, `bm25.py`… | já são nomes em inglês (o `README.md` e o `docker-compose.yml` seguem a convenção de cada ferramenta) |
| o conteúdo dos arquivos: funções, variáveis, rotas (`/admin/consultas`), campos dos dados e as variáveis `LASTREA_*` | traduzir os nomes de dentro do código levaria semanas; fica para depois de 30/11, se você quiser |
| o texto da tela, do chat e dos documentos | é o idioma de quem usa e de quem lê |

## 5. O que acompanha a mudança

- os `import plataforma.…` viram `import lastrea.…` (169 linhas), e cada caminho citado no código, nos testes, nos LEIA-ME e nos documentos vivos (README, docs 31 a 33);
- o `testes/congelamento.json` (que vira `lastrea/tests/freeze.json`) continua conferindo os mesmos 31 arquivos pelos mesmos SHA-256;
- o comando de conferir passa a ser `python lastrea/tests/verify.py`; a chave e o segredo do chat, `lastrea/.env` e `lastrea/chat/.env` (o passo 1 os recria);
- os documentos numerados citam os nomes de quando foram escritos (são o registro); a seção 9 do README ganha esta tabela, como ponte;
- o `docs/16` e o `test_roteiro` (que vira `test_script.py`) mudam junto: o roteiro cita os comandos.
