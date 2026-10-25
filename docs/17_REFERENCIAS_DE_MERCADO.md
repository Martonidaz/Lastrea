# 17 — Referências de mercado: como as grandes bases de conhecimento são construídas e controladas

**Data:** 23/10/2026 · **Para que serve:** fazer, para as principais bases de conhecimento com LLM que publicaram
como foram construídas, o que o doc 11 fez para a Cerebras: o que cada uma faz em cada pilar da engenharia de dados
(Reis e Housley, 2022), o que publica sobre qualidade e alucinação, e o que isso significa para a Lastrea. **Regra:**
cada item foi lido na fonte original em 23/10/2026; relatos de terceiros só serviram para achar o original. O que não
pôde ser conferido está marcado **[conferir]**. Nada aqui muda o protocolo ou um número do TCC.

---

## 1. Os cinco achados, em uma frase cada

1. **O desenho converge**, e a Lastrea está dentro dele: conector por fonte e esquema único, normalização antes de
   indexar, busca lexical + densa fundida por posição (RRF), contexto ampliado com as vizinhas e resposta com citação.
2. **A normalização antes de indexar é o passo que todas destacam.** A Uber descobriu que os leitores de PDF
   quebravam as tabelas em células soltas e passou a convertê-las em *markdown*; a Cerebras destila cada conversa num
   JSON padronizado e diz que a precisão subiu bastante; a Dropbox converte tudo em *markdown*. É o mesmo problema que
   o "rótulo: valor" da Silver resolve, só que a Lastrea o resolve de forma determinística, sem LLM.
3. **O controle da resposta, na indústria, é feito por outro modelo** (o *guardrail* da DoorDash, o juiz por LLM da
   Uber e da Dropbox, o RAGAS na academia). A Lastrea controla com regras declarativas e decidíveis (V1 a V3), no molde
   da validação de dados de produção (Schelter et al., 2018; Breck et al., 2019).
4. **Nenhuma das empresas revisadas publica uma taxa absoluta de alucinação medida contra um gabarito.** DoorDash e
   Uber publicam reduções relativas (−90% e −60%); Morgan Stanley, Cerebras, Dropbox e Glean, nenhuma. A medição
   independente que existe (Stanford, em ferramentas jurídicas comerciais com citação) achou **17% a 33%** de
   alucinação. É esse vazio que dá valor ao gabarito, ao estrato sem resposta e ao risco com IC da Lastrea.
5. **O erro dominante da Lastrea tem nome na literatura.** Magesh et al. (2025) chamam de *misgrounded* a resposta
   que cita uma fonte real que não sustenta o que se afirma. É o "valor do trecho citado que responde a outra
   pergunta" (14 dos 24 erros de RAG), que passa por V2 e V3 justamente porque a fonte citada existe e contém o valor.

---

## 2. Quadro comparativo

Os pilares seguem o ciclo de vida de Reis e Housley (2022): geração, armazenamento, ingestão, transformação e
disponibilização, sob segurança, gestão de dados, DataOps, arquitetura, orquestração e engenharia de software.

| Sistema (fonte, data) | Fontes e ingestão (1, 3) | Transformação (4) | Armazenamento e índice (2) | Busca e contexto (5) | Controle da resposta (7) | O que publica de qualidade | Governança e segurança (6) |
|---|---|---|---|---|---|---|---|
| **Cerebras Knowledge** (Tai; Kim; Gao, 15/07/2026) | um conector por fonte, que declara o que é o dado, como conectar e com que frequência buscar; Slack em tempo real | LLM destila cada conversa em JSON (pergunta, resumo, resolução, sistemas); código dividido por fronteiras da linguagem | uma tabela Postgres; pgvector, 3.072 dimensões, índice HNSW (aproximado) | seis listas em paralelo (uma delas de grafo), RRF com k = 60, reranqueador LLM (nota 0–10, fica com 10), seções vizinhas; planejador com ferramentas em paralelo | síntese com citações | nenhuma taxa; >15 mil perguntas/dia | camada de autenticação e autorização com auditoria; projetos limitam o escopo da busca |
| **Morgan Stanley** (OpenAI, 3 dez. 2024) | corpus de 100 mil documentos | — | — | — | *evals* por caso de uso, notas de especialistas, regressão diária com perguntas-modelo | adoção (>98% das equipes); acesso a documentos de 20% a 80%, sem dizer como mediu; nenhuma taxa de erro | — |
| **DoorDash**, suporte aos entregadores (Jia et al., 17/09/2024) | artigos da base + casos antigos parecidos | resumo da conversa antes da busca | — | busca de casos semelhantes, cada um ligado a um artigo | ***guardrail* em dois níveis**: semelhança entre resposta e trechos do artigo; se falhar, um LLM avalia aterramento, coerência e conformidade; só passa o que passa em tudo. **Juiz LLM** em 5 dimensões + revisão humana por amostra; testes de regressão de *prompt* (Promptfoo) | **−90% de alucinações, −99% de problemas graves de conformidade, só relativos**; sem gabarito | — |
| **Uber Genie**, políticas internas (Chakraborty; Settles; Raghavendra, 29/05/2025) | migraram as políticas para Google Docs (controle de acesso) com leitor próprio | tabelas → *markdown* por LLM, sem partir a tabela; metadados (resumo, FAQ, palavras-chave) por LLM | — | otimizador de consulta, identificação da fonte, **BM25 + vetorial**, pós-processador que remove duplicatas e ordena pela posição no documento | juiz LLM (0–5) sobre um **gabarito de 100+ perguntas feito por especialistas** | +27% de respostas aceitáveis, −60% de conselhos errados, só relativos; nenhuma taxa de alucinação | acesso pelo Google Docs |
| **LinkedIn**, atendimento (Xu et al., SIGIR 2024) | histórico de chamados | cada chamado vira árvore; chamados ligados entre si: um **grafo de conhecimento** | grafo | consulta → subgrafo relevante | — | MRR +77,6%; resolução mediana −28,6% em ~6 meses de uso | — |
| **Dropbox Dash** (Clemm, 28/01/2026) | conectores próprios por aplicativo, cada um com seu limite de taxa e modelo de permissão; índice em vez de busca federada | tudo em *markdown*; metadados e links extraídos | BM25 ("muito eficaz sozinho") + vetores; o **grafo não fica em banco de grafos**: é resumido em "pacotes" que entram no mesmo índice | vários passes de ranqueamento, personalizados | juiz LLM de relevância (1–5) calibrado contra rótulos humanos: 8% de discordância no início | nenhuma taxa de alucinação | resultado filtrado pela permissão de cada usuário |
| **Glean** (Tran; Mohit; Jain, 09/07/2023) | 100+ conectores; índice central, não federado | — | grafo de conteúdo, pessoas e atividade | híbrida (clássica + semântica); reranqueamento com frescor e personalização | o usuário vê os documentos que o LLM leu | nenhuma métrica | o LLM nunca acessa o que o usuário não pode ver |
| **Anthropic, *Contextual Retrieval*** (19/09/2024), técnica citada pela Cerebras | — | LLM escreve um contexto curto para cada trecho antes de indexar | — | BM25 + *embeddings* com contexto, fusão, reranqueamento (150 → 20) | — | falha de recuperação (1 − recall@20): 5,7% → 2,9% sem reranqueamento e 1,9% com ele (−49% e −67%) | — |
| **Lastrea** | manifesto por fonte (endereço, vigência, SHA-256, filtro); captura datada | "rótulo: valor", marca de revogação, divisão em 1.200 caracteres, **sem LLM** | JSONL + NumPy; **busca exata** (110 unidades) | BM25 + bge-m3, RRF com k = 60, vizinhas da mesma seção até 6.000 caracteres | **V1 formato, V2 integridade referencial, V3 ancoragem**, consistência C; abstenção | **risco absoluto contra gabarito de 106 perguntas, com estrato sem resposta e IC: 0,45 → 0,38** | processamento local; saída do LLM tratada como dado não confiável |

**Leitura do quadro:** a Lastrea não tem reranqueador, planejador nem controle de acesso; nenhuma das outras
publica uma taxa de alucinação absoluta. A busca não é o elo fraco da Lastrea (recall@5 de 98%), então o
reranqueador, que é onde a Anthropic ganha mais, atacaria o problema errado.

---

## 3. O que cada uma ensina para a Lastrea, e onde entra

| Referência | Lição para a Lastrea | Pilar | Destino proposto (opção A) |
|---|---|---|---|
| Magesh et al. (2025), Stanford | ferramentas comerciais com RAG e citação alucinam de 17% a 33% em 202 perguntas; a categoria *misgrounded* é o erro dominante da Lastrea | 7 | **Texto**: na introdução, junto com Morgan Stanley e Cerebras ("nenhum dos dois relatos publica sua taxa"), e na 4.3, para dar nome ao erro dominante |
| DoorDash (2024) | é o controle mais parecido com o da Lastrea (portão antes da entrega, tudo ou nada), mas feito por modelo e medido só em termos relativos | 5, 7 | **Texto** (quadro da Discussão) ou **defesa** |
| Uber (2025) | a tabela que se desfaz no leitor de PDF é o mesmo problema do "rótulo: valor"; gabarito feito por especialistas, mas julgado por LLM | 4, 7 | **Defesa**; pode entrar numa oração na 3.2 |
| Gao et al. (2023), ALCE | mesmo os melhores modelos deixam a citação sem sustentação completa em metade das respostas do ELI5 | 7 | **Texto**, na 2.5 (doc 14, item 5) |
| Es et al. (2024), RAGAS | mede a fidelidade com um LLM, sem gabarito: o contraponto do juiz exato da Lastrea | 7 | **Texto**, na 2.5, junto com Gao et al. |
| Breck et al. (2019), Google | validar dados como ativo de produção, em centenas de equipes: a mesma família de Schelter et al. (2018) | 7, 8 | **Defesa** (Schelter já cumpre o papel no texto) |
| Reis e Housley (2022) | o mapa dos 11 pilares; em 2026, Reis cogita FinOps e IA/ML como novas correntes | todos | **Texto**: a frase de ancoragem na 2.4 ou na 3.2 |
| LinkedIn (2024), Dropbox (2026), Edge et al. (2024, GraphRAG) | grafo serve quando há relações entre registros (chamados, reuniões) ou perguntas sobre o corpus inteiro; para perguntas factuais locais, a busca vetorial basta (Edge et al.); a Dropbox nem usa banco de grafos | 2, 4 | **Trabalhos futuros** (seguir remissões) e **defesa** (por que o Neo4j é camada de compatibilidade, e não o núcleo) |
| Anthropic (2024) | contexto escrito por LLM e reranqueamento melhoram a **busca**, que não é o elo fraco da Lastrea; para bases com menos de 200 mil *tokens*, recomenda pôr tudo no *prompt* | 5, 9 | **Defesa** (ver a seção 5) |
| Glean (2023), Slack (2025) | permissões no índice; o post do Slack não traz detalhe técnico | 6 | **Fora** (a Lastrea usa fontes públicas) |

---

## 4. Referências conferidas, no padrão ABNT (só para as que podem entrar no texto)

- MAGESH, Varun; SURANI, Faiz; DAHL, Matthew; SUZGUN, Mirac; MANNING, Christopher D.; HO, Daniel E.
  Hallucination-free? Assessing the reliability of leading AI legal research tools. **Journal of Empirical Legal
  Studies**, v. 22, n. 2, p. 216-242, 2025. DOI: 10.1111/jels.12413.
- GAO, Tianyu; YEN, Howard; YU, Jiatong; CHEN, Danqi. Enabling large language models to generate text with
  citations. *In*: CONFERENCE ON EMPIRICAL METHODS IN NATURAL LANGUAGE PROCESSING, 2023, Singapore. **Proceedings**
  [...]. Singapore: Association for Computational Linguistics, 2023. p. 6465-6488. DOI: 10.18653/v1/2023.emnlp-main.398.
- ES, Shahul; JAMES, Jithin; ESPINOSA-ANKE, Luis; SCHOCKAERT, Steven. RAGAs: automated evaluation of retrieval
  augmented generation. *In*: CONFERENCE OF THE EUROPEAN CHAPTER OF THE ASSOCIATION FOR COMPUTATIONAL LINGUISTICS,
  18., 2024, St. Julians. **Proceedings** [...]: system demonstrations. St. Julians: Association for Computational
  Linguistics, 2024. p. 150-158.
- REIS, Joe; HOUSLEY, Matt. **Fundamentals of data engineering**: plan and build robust data systems. [*S. l.*]:
  O'Reilly, 2022. ISBN 978-1-098-10830-4. **[conferir a cidade e o ISBN na ficha catalográfica; o ISBN veio de uma
  livraria]**
- JIA, Zhe; WANG, Shuai; BAMBA, Aditi; WANG, Martin. **Path to high-quality LLM-based Dasher support automation**.
  [*S. l.*]: DoorDash, 17 set. 2024. **[conferir o endereço definitivo: o achado foi careersatdoordash.com/?p=12568]**
- XU, Zhentao *et al.* Retrieval-augmented generation with knowledge graphs for customer service question answering.
  DOI: 10.1145/3626772.3661370. **[conferir o evento (o DOI indica SIGIR 2024) e as páginas]**

Os outros posts de empresa (Uber, Dropbox, Glean, Anthropic) e Edge et al. (2024) ficam para a defesa; se algum entrar
no texto, monta-se a referência a partir dos dados da seção 2.

---

## 5. Perguntas novas da banca que esta pesquisa levanta

| Pergunta | Pontos que a resposta precisa tocar (a resposta é sua) |
|---|---|
| A base tem ~74 mil caracteres (~20 a 25 mil *tokens*). Por que não pôr tudo no *prompt*, como a Anthropic recomenda abaixo de 200 mil? | o `num_ctx` de 4.096 *tokens* na CPU; 57% dos 143 s já vão para ler ~1.800 *tokens* de contexto; contextos longos pioram a leitura (Liu et al., 2023, citado pela Cerebras); o *pipeline* é o método para uma base que cresce, e a de uma corretora real seria muito maior |
| A indústria usa LLM como juiz. Por que você não usou? | decidibilidade (Church; Turing), o juiz também alucina, e Magesh et al. mostram 17% a 33% mesmo com citação; RAGAS mede fidelidade sem gabarito, e a Lastrea mede exatidão com gabarito |
| A DoorDash reduziu 90% das alucinações. A Lastrea reduziu só 0,078. Por quê? | redução relativa × diferença absoluta de risco; base de comparação; o que cada uma mede |
| Por que não usou um reranqueador, como a Cerebras e a Anthropic? | recall@5 de 98%: o elo fraco é a leitura, não a busca |
| Por que não um grafo, como LinkedIn e Dropbox? | o tipo de pergunta (factual e local, segundo Edge et al.); as remissões como trabalho futuro; o Neo4j como camada de compatibilidade |

---

## 6. O que ficou de fora e por quê

- **Slack AI** (Salesforce Engineering, 04/02/2025): o post não descreve recuperação, citação nem avaliação.
- **Corretoras e bancos brasileiros** (XP, BTG, Itaú): nesta busca, só notícias de lançamento, sem relato técnico.
  Isso é um achado em si: não há base de comparação nacional publicada. Vale procurar de novo antes da defesa.
- **Microsoft Copilot, Notion, Harvey, Thomson Reuters:** sem relato de engenharia público com o nível de detalhe
  dos acima; os produtos jurídicos aparecem pela avaliação independente de Stanford.

## Fontes (acessadas em 23/10/2026)

- Cerebras: https://www.cerebras.ai/blog/how-we-built-our-knowledge-base
- OpenAI / Morgan Stanley: https://openai.com/index/morgan-stanley/
- DoorDash: https://careersatdoordash.com/?p=12568
- Uber: https://www.uber.com/en-GB/blog/enhanced-agentic-rag/
- LinkedIn (Xu et al.): https://arxiv.org/abs/2404.17723v1
- Dropbox: https://dropbox.tech/machine-learning/vp-josh-clemm-knowledge-graphs-mcp-and-dspy-dash
- Glean: https://www.glean.com/blog/how-to-build-an-ai-assistant-for-the-enterprise
- Anthropic: https://anthropic.com/news/contextual-retrieval
- Slack AI: https://engineering.salesforce.com/how-slack-ai-processes-billions-of-messages/
- Magesh et al. (Stanford): https://nlp.stanford.edu/~manning/papers/Magesh-Hallucination%E2%80%90Free-2025.pdf
- Gao et al. (ALCE): https://preview.aclanthology.org/setup/2023.emnlp-main.398
- Es et al. (RAGAS): https://preview.aclanthology.org/moar-dois/2024.eacl-demo.16.bib
- Edge et al. (GraphRAG): https://arxiv.org/html/2404.16130v2
- Breck et al.: https://research.google/pubs/data-validation-for-machine-learning/
- Reis (atualização de 2026): https://joereis.substack.com/p/the-data-engineering-lifecycle-and
