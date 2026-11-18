# Lastrea: revisão de arquitetura e do modelo de domínio

**Data:** 27/10/2026 · **Repositório:** `/home/claude/lastrea`, ramo `tcc16-objetividade`, HEAD `43bd67b` (árvore limpa; nada foi alterado).
**Lido:** `CLAUDE.md`, `README.md`, `sistema/LEIA-ME.md`, `ferramentas/LEIA-ME.md`, `docs/GUIA_DO_TCC_16.md`,
`experimento2/PROTOCOLO.md`, docs 11, 12, 13, 18 e 19 (as seções de decisão), `tcc/fonte/conteudo.txt` e
`tcc/fonte/glossario.txt` (o glossário do TCC 16, a referência de vocabulário), e o código de `sistema/`,
`ferramentas/`, `experimento2/`, `testes/` e os nomes públicos de `experimento/base.py`.
**Como:** grep em `import`/`sys.path` em todos os `.py` (menos `historico/`), leitura dos módulos centrais e um
rastreio real do fecho de importação do `experimento2/avaliar2.py` (com `-B`, sem gravar `__pycache__`).

Objetivo: insumos para três entregáveis futuros, (A) `CONTEXT.md`, (B) ADRs e (C) diagramas, e a lista de problemas
de arquitetura. Restrições respeitadas nas correções propostas: `experimento/`, `experimento2/congelamento.json` e
`experimento2/congelamento_avaliar2.json` não mudam; o `PROTOCOLO.md` só ganha linhas na seção 9.

---

## 0. O mapa de dependências (quem importa quem)

### 0.1 Importações de código (setas = "importa")

| De | Para | Como |
|---|---|---|
| `sistema/*` (busca, controles, resposta, modelos, camadas, governanca, api/formato, painel/rotas) | `experimento/base.py` | `from ..congelado import base` (a ponte `sistema/congelado.py` põe `experimento/` no `sys.path` e faz `import base`) |
| `sistema/modelos/gravado.py` | `experimento/avaliar.py` | `import avaliar` **sem** passar pela ponte: funciona só porque `congelado.py` já pôs o caminho (efeito colateral) |
| `sistema/api/app.py` | `sistema/painel/rotas.py` | `from ..painel import rotas` |
| `sistema/painel/rotas.py` | `sistema/api/formato.py` | `from ..api.formato import frase_com_valor` (o `sistema/LEIA-ME.md` diz "ninguém importa a API") |
| `sistema/observabilidade.py` | `sistema/governanca.py` | só para `pseudonimo` (puxa junto camadas → congelado → base → numpy) |
| `sistema/governanca.py` | `sistema/registro.py` | importação tardia, dentro de `main()` |
| `sistema/congelado.py` | `sistema/configuracao.py` | `carregar().codigo` decide **de onde** vem o `base.py` (`LASTREA_CODIGO` no `.env`) |
| `experimento2/avaliar2.py` (congelado) | `sistema.congelado`, `sistema.controles.{papel,validacao}`, `sistema.resposta.responder`, `sistema.busca`, `sistema.camadas`, `sistema.configuracao`, `sistema.modelos.ollama`; `experimento/avaliar.py` | `sys.path.insert` de `RAIZ` e `RAIZ/experimento` |
| `experimento2/estudo2.py` | `experimento/base.py`, `experimento/conferir.py` | `sys.path.insert(RAIZ/experimento)` |
| `ferramentas/recaptura/recapturar.py` | `experimento/base.py` | `sys.path.insert` |
| `ferramentas/linhagem/exportar_linhagem.py`, `ferramentas/gpu/comparar_processadores.py` | `experimento/base.py`, `avaliar.py` (e `tempos.py`) | função `importar_codigo()` duplicada nos dois |
| `ferramentas/linhagem/conferir_gabarito.py` | `ferramentas/linhagem/explorar.py` | mesmo diretório |
| `ferramentas/lakehouse`, `ferramentas/selic`, `ferramentas/neo4j`, `ferramentas/linhagem/explorar.py` | nada do repositório | só leem arquivos |
| `testes/*` | tudo acima | `sys.path.insert` em 10 arquivos |

**Fecho de importação real do `avaliar2.py`** (rastreado): 18 arquivos do repositório. Congelados: `avaliar2.py`
(pelo `congelamento_avaliar2.json`), 5 de `sistema/` (pelo `congelamento.json`) e `base.py`, `avaliar.py`,
`selecao.py` (pelo `testes/congelamento.json`). **Não congelados (12):** `sistema/__init__.py`,
`sistema/configuracao.py`, `sistema/camadas.py`, `sistema/busca/__init__.py`, `busca/bm25.py`, `busca/densa.py`,
`busca/hibrida_rrf.py`, `sistema/controles/__init__.py`, `controles/consistencia.py`, `sistema/modelos/__init__.py`,
`modelos/ollama.py`, `sistema/resposta/__init__.py`. Ver problema P01.

**`sys.path` manipulado:** 19 linhas em 18 arquivos (10 testes; `experimento2/estudo2.py`, `avaliar2.py` ×2;
`ferramentas/recaptura/recapturar.py`, `linhagem/exportar_linhagem.py`, `gpu/comparar_processadores.py`;
`sistema/iniciar.py`, `sistema/congelado.py`, `sistema/chat/iniciar_chat.py`). Os módulos congelados entram como
módulos de topo com nomes genéricos (`base`, `avaliar`, `conferir`, `selecao`, `tempos`), e as ferramentas também
(`carregar`, `explorar`, `selic`, `lakehouse`). Ver P07.

### 0.2 Dependências de dados (setas = "lê o arquivo de")

- `sistema/` lê `experimento/dados/{bronze,gold,laboratorio}` (só leitura, pela `ArmazenamentoLocal` e pelo `tau.json`),
  `ferramentas/linhagem/linhagem.json` (painel) e o `webui.db` do Open WebUI (contas, feedback, mensagens); grava
  `sistema/dados/` (SQLite, `eventos.jsonl`, logs) e **escreve** no `webui.db` (senha provisória).
- `ferramentas/linhagem/linhagem.json` é o **hub derivado**: lido pelo painel, `explorar.py`, `conferir_gabarito.py`,
  `neo4j/carregar.py`, as tabelas `lab_*` do lakehouse e os 7 cadernos de `estudo/`.
- `ferramentas/lakehouse/tabelas/` é escrita por três donos: `lakehouse.py` (tabelas derivadas, sobrescritas),
  `recaptura/recapturar.py` (`recaptura_fontes`, `recaptura_quarentena`, acréscimo) e `selic/selic.py` (`fonte_selic`).
- Ninguém em `sistema/` lê as tabelas do R1/R2 (os alertas de frescor e a quarentena da recaptura não chegam ao painel).

---

## A) Insumos para o `CONTEXT.md` (glossário do domínio)

Regra geral: **o texto do TCC 16 (`tcc/fonte/conteudo.txt` e `glossario.txt`) prevalece**. O código congelado não
muda; onde ele usa outro nome, o `CONTEXT.md` registra o mapeamento ("no código: ..."), sem pedir troca.

### A.1 Termos canônicos

**O projeto**

| Termo | Definição curta | No código / dados |
|---|---|---|
| **Lastrea** | O artefato da DSR: a base de conhecimento das regras de negócio de uma corretora fictícia, construída em cinco camadas e consultada por um LLM local, que só entrega resposta com lastro numa fonte citada. | `sistema.configuracao.NOME`; nome do repositório |
| **Estudo 1** | O experimento do TCC: 106 perguntas, 5 configurações, teste avaliado uma vez (15/10). | pasta `experimento/` (antes `codigo-base`) |
| **Estudo 2** | O experimento pré-registrado do controle do papel do valor fora da amostra (~120 perguntas novas). | pasta `experimento2/` |
| **Lastrea em uso** (o sistema) | A Lastrea servida a usuários: chat, API, painel, registro. Não muda números do TCC. | pasta `sistema/` (antes `plataforma/`) |
| **Organização fictícia** | Assessoria em transição para corretora; nenhum dado de empresa. | — |

**Os dados e as camadas**

| Termo | Definição curta | No código / dados |
|---|---|---|
| **Fonte** (documento original) | Um dos 4 documentos públicos (sistema de origem): RFB-IRPF, FGC, TD, B3-TD. | `manifesto.jsonl:fonte` |
| **Landing** | Os arquivos como foram salvos dos sites; controle: SHA-256. | `dados/landing/` |
| **Bronze** | Só acrescentada: manifesto de cada ingestão, texto bruto, e o registro de toda busca e toda resposta do LLM (dado não confiável). | `dados/bronze/{manifesto,paginas,buscas,respostas}.jsonl` |
| **Manifesto** | Uma linha por ingestão: fonte, URL, arquivo, conector, extrator, SHA-256, `capturado_em`, `vigencia_conferida_em`. | `bronze/manifesto.jsonl` |
| **Silver** | As 112 unidades de conhecimento, num esquema único. | `dados/silver/unidades.jsonl` |
| **Unidade de conhecimento** (unidade) | Registro da Silver (grão): uma pergunta oficial, um artigo ou uma seção, chave estável `fonte:local` (ex.: `RFB-IRPF:q734`); acima de 1.200 caracteres é dividida em **partes** (`...q736.2`). | `id, fonte, nome_fonte, ordem, vigencia, _fonte_sha256, secao, titulo, texto` |
| **Gold** | As 110 unidades publicadas e indexadas (BM25 + vetores) e as 2 em quarentena. | `dados/gold/{unidades,quarentena}.jsonl`, `embeddings.npy`, `indice.json` |
| **Quarentena (da Gold)** | Retenção, com motivo, das unidades reprovadas no controle da Gold (artigo revogado do FGC, seção curta da B3). | `gold/quarentena.jsonl`, `base.motivo_quarentena` |
| **Reconciliação** | Silver = Gold + quarentena (112 = 110 + 2). | governanca, lakehouse, linhagem |
| **Serving** | A camada que recebe a pergunta, faz a busca híbrida e monta o contexto. No estudo 1, `base.Indice`; no sistema em uso, `busca/` + `resposta/` + `api/`. | — |
| **Linhagem** (proveniência) | O caminho de cada dado, do arquivo da Landing à decisão. | `ferramentas/linhagem/linhagem.json` |
| **Captura × vigência** | Tempo de transação (quando o sistema registrou: `capturado_em`) × tempo de validade (quando a regra vale: vigência, revogação). | o campo `vigencia_conferida_em` mistura os dois nomes: é a data em que alguém conferiu a vigência |

**A pergunta e a resposta**

| Termo | Definição curta | No código / dados |
|---|---|---|
| **Gabarito** | 106 perguntas de resposta curta, com resposta correta e unidade(s) de evidência; conferido. | `laboratorio/perguntas.jsonl` (`id, estrato, pergunta, tipo, resposta, evidencias, conferida`) |
| **Com resposta na base / sem resposta na base** (grupos de perguntas) | 78 / 28 no gabarito (54 / 20 no teste); no segundo grupo, a resposta certa é a abstenção. | `estrato` = `"A"` / `"C"` |
| **Subconjunto de validação / de teste** | 32 / 74 perguntas; teste selado por SHA-256 e avaliado uma vez. | `laboratorio/divisao.json`; `conjunto` |
| **Piloto** | As 20 primeiras perguntas da validação, rodadas em 13/10. | `piloto` |
| **Tipo pedido** | O tipo de valor que a pergunta pede: percentual, valor (R$), prazo, horário, booleano, número. | `tipo`; no chat, `sistema/resposta/tipo_pedido.classificar` |
| **Contexto** | Os 5 trechos mais bem posicionados mais as vizinhas da mesma seção, até 6.000 caracteres. | `Indice.expandir`, `ORCAMENTO_CONTEXTO` |
| **Trecho** | Uma unidade **como o modelo a lê** no contexto, rotulada T1, T2… | rótulos `T1..Tk` |
| **Achada / vizinha** | Papel do trecho no contexto: veio da busca (top-k) ou foi acrescentado por vizinhança. | `linhagem.json`, Neo4j `RECUPEROU.papel` |
| **Resposta gulosa** | A resposta com temperatura 0 e semente 2026; é a que o usuário recebe, se aprovada. | `amostra = -1` |
| **Amostra** | Cada uma das M = 5 respostas com temperatura 0,7 (sementes 2027–2031), usadas só pela consistência. | `amostra = 0..4` |
| **Saída** | O JSON imposto ao modelo: `status` (RESPONDE / NAO_CONSTA), `resposta` (≤ 60 caracteres), `citacao` (rótulo). | `base.ESQUEMA`, `base.ler_saida` |
| **Citação × evidência** | Citação: o rótulo do trecho que o modelo citou. Evidência: a unidade que o gabarito diz conter a resposta. | `citacao` × `evidencias` |
| **Entrega** | A resposta gulosa aprovada por todos os controles ligados, com a citação. | `entregou`, `entrega[cfg]` |
| **Abstenção** ("Não encontrei") | Toda não entrega: o modelo declarou que não consta, um controle barrou, ou falha técnica. **Correta** no grupo sem resposta; **indevida** no grupo com resposta. | `motivo`: `nao_consta`, `falha_tecnica`, `validacao:formato`, `consistencia`, `papel:extremo`… |
| **Valor barrado** | O valor que um controle reprovou; só o administrador o vê. | painel |
| **Falha técnica** | Saída cortada ou fora do esquema. | `gulosa is None` |
| **Normalização / forma canônica** | Conversão de escritas diferentes ao mesmo valor ("17,5 %" → `pct:17.5`). | `base.valores`, `base.canonico` |
| **Alucinação** | Resposta entregue que a base não sustenta, inclusive a dada a pergunta sem resposta na base. | — |
| **Erro sistemático** | Erro que se repete em todas as amostras (s = 1); invisível à consistência. | — |
| **Resposta mal fundamentada** (*misgrounded*) | Cita um trecho real que não sustenta o que afirma; o tipo dominante é o **valor de outra pergunta** (14 dos 24 erros de RAG no teste). | tipologia `erro_g0 = valor_de_outra_pergunta` |

**Os controles**

| Termo | Definição curta | No código |
|---|---|---|
| **Controle** | Verificação da saída do modelo antes da entrega; aprova ou barra, com uma explicação sem o valor barrado. | contrato `sistema/contratos.Controle` |
| **Validação estrutural (V)** | Regras fixas sobre a gulosa, sem IA, reprovando pela primeira violada: **V1 formato**, **V2 integridade referencial**, **V3 ancoragem**. | `base.validar`; `sistema/controles/validacao.py` (lá chamado **C2**) |
| **Consistência (C)** | s(x) = fração das M amostras com o mesmo valor normalizado da gulosa; aprova se s ≥ τ. | `base.consistencia`; `controles/consistencia.py` (lá **C1**) |
| **Papel do valor (P)** | Confere se o valor responde ao que a pergunta pede, com três regras: **R1 extremo**, **R2 faixa de prazo**, **R3 assunto**. Experimental; objeto do estudo 2. | `controles/papel.py` (lá **C3**; os rótulos `"R1".."R3"` estão congelados) |
| **τ (limiar)** | 0,4, calibrado só na validação (maior F1 do RAG+C+V; empate → o maior). | `laboratorio/tau.json` |
| **Decisão** | Entrega ⇔ o modelo respondeu **e** todos os controles ligados aprovaram. | `base.decidir`; `responder` (passo 6) |
| **Curto-circuito** | No sistema, as amostras só são pedidas se a gulosa passou nos controles sem amostras; mesmas decisões, 396 chamadas em vez de 636. | `responder.py` |

**As configurações e a avaliação**

| Termo | Definição curta | No código |
|---|---|---|
| **Configuração** | Um conjunto de controles aplicado ao mesmo registro de respostas. Estudo 1: **LLM, RAG, RAG+V, RAG+C, RAG+C+V**. Estudo 2: **RAG, RAG+V, RAG+V+P**. | estudo 1: `B0, G0, G1, A1, A3`; estudo 2: as próprias siglas (`avaliar2.CONFIGS`) |
| **Variante** | Uma configuração oferecida como "modelo" no seletor do chat. | `sistema/configuracao.VARIANTES`: `base-com-controles` (RAG+C+V), `base-so-validacao` (RAG+V), `base-sem-controles` (RAG), `base-com-papel` (**RAG+C+V+P**, que não é o RAG+V+P do estudo 2) |
| **Juiz** | A comparação determinística do valor normalizado da gulosa com o gabarito (com a regra do R$); não é um LLM. | `avaliar.julgar`, `valor_julgado` |
| **Precisão, risco, revocação, cobertura, F1, AURC, G** | Como no glossário do TCC 16 (risco = 1 − precisão; G = ganho normalizado). | `avaliar.py`, `selecao.py` |
| **Hipóteses** | Estudo 1: **H₁** (risco do RAG+C+V < RAG) e **H₁′** (a consistência discrimina; G > acaso), com H₀ e H₀′. Estudo 2: **H2** do protocolo (risco RAG+V+P < RAG+V). | ver A.3, conflito 1 |
| **Congelamento** | Fixação do código, modelo, busca, fontes e τ antes do teste, por tag e SHA-256 de cada arquivo. | `testes/congelamento.json`, `experimento2/congelamento*.json` |
| **Selo** | O SHA-256 da lista final de perguntas do estudo 2, no Git antes de qualquer resposta. | `experimento2/selo.json` |
| **Rodada única** | A execução, uma só vez, das respostas gulosas do estudo 2. | `avaliar2.py responder` |
| **Conferência (do gabarito)** | Revisão de cada pergunta contra o documento original: **automática** (`experimento/conferir.py`), **humana** (Daniel; `ferramentas/linhagem/conferir_gabarito.py`, `estudo2.py conferir`) e pelo **segundo conferente** (LLM de outra família, `gemma2:9b`). | — |
| **Laboratório** | O código e os dados da avaliação do estudo 1 (`avaliar.py`, `dados/laboratorio/`); não confundir com `testes/`. | — |

**A operação e a engenharia de dados ao redor**

| Termo | Definição curta | No código |
|---|---|---|
| **Consulta** | Uma pergunta feita ao sistema em uso, com variante, decisão, motivo e tempos. | tabela `consultas` |
| **Registro de consultas** | O SQLite das consultas e da trilha de auditoria (dados pessoais; fora do Git). | `sistema/registro.py` |
| **Modo ao vivo / modo reprodução** | Ollama de verdade × respostas gravadas na Bronze (só as 106 perguntas). | `modelos/ollama.py` × `modelos/gravado.py` |
| **Evento** | Uma linha JSON por consulta, sem e-mail nem pergunta. | `sistema/dados/eventos.jsonl` |
| **Verificação de dados** | Teste unitário de dados sobre os arquivos servidos (9 no sistema). | `governanca.verificacoes` |
| **Política de dados** | As regras como arquivo versionado: dono e prazo das fontes, retenção, limites dos alertas. | `sistema/politica_de_dados.json` |
| **Ficha da fonte / revisar até** | Catálogo da fonte e a data-limite da próxima conferência de vigência. | `governanca.ficha_das_fontes` |
| **Pseudônimo** | `pessoa:` + 12 caracteres do SHA-256 do e-mail; pseudonimização, não anonimização. | `governanca.pseudonimo` |
| **Lakehouse local (L1)** | As camadas como tabelas Delta, SQL pelo DuckDB, *time travel*; L2 = Databricks Free Edition (depois). | `ferramentas/lakehouse/` |
| **Recaptura diária** (hoje "R1") | Baixa as 4 fontes, compara o SHA-256 com o congelado, refaz Bronze/Silver da fonte que mudou numa pasta de trabalho e marca as unidades alteradas como pendentes de conferência. | `ferramentas/recaptura/` |
| **Selic por SQL** (hoje "R2") | A meta Selic (SGS 432) numa tabela Delta, respondida sem LLM, com série e data citadas. | `ferramentas/selic/` |

### A.2 Sinônimos e termos a unificar

| # | Conceito | Formas em uso (onde) | Prevalece | Ação |
|---|---|---|---|---|
| 1 | Grupos de perguntas | "estrato A/C" (`experimento/avaliar.py`, `conferir.py`, `test_base.py`, `README.md` de dentro, dados `perguntas.jsonl`, `resultados_*.json`; `experimento2/PROTOCOLO.md` §1 e §4, `estudo2.py`, `avaliar2.py`; `testes/test_papel.py`, `test_avaliar2.py`, `test_estudo2.py`, `test_ferramentas.py`; `ferramentas/lakehouse/lakehouse.py` (SQL `estrato = 'A'`); `ferramentas/linhagem/conferir_gabarito.py --estrato C`; Neo4j `Pergunta.estrato`; `estudo/01`) × "com/sem resposta na base" (texto do TCC 16, glossário, GUIA §5, docs 12–14, `avaliar2.py` na saída impressa) | **com resposta na base / sem resposta na base** (lote 7, GUIA §8) | `CONTEXT.md`: "no código e nos dados: `estrato` A/C". Não renomear o campo congelado. Atenção: "estrato C" colide com "controle C" (consistência) |
| 2 | Configurações do estudo 1 | B0/G0/G1/A1/A3 (código congelado, resultados, cadernos, `lakehouse.CONFIGS`, `explorar.py`, `comparar_processadores.py`, Neo4j `Configuracao`, `test_*`) × LLM/RAG/RAG+V/RAG+C/RAG+C+V (texto, `README` §4, `sistema/configuracao.py`, `lakehouse` nas tabelas) | **LLM, RAG, RAG+V, RAG+C, RAG+C+V** | Manter a tabela de correspondência num lugar só (hoje: `README` §4, `docs/11` 17/10, `lakehouse.CONFIGS`, glossário) e citá-la |
| 3 | Os controles | V1–V3 e C (texto, glossário, GUIA §2, Neo4j `Controle` V1–V3 e **C1**) × C1 consistência / C2 validação / C3 papel (`sistema/LEIA-ME.md` §1, `sistema/__init__.py`, `controles/*.py`, `configuracao.py`, `painel.js`, `docs/11` §4 de 11/10, `estudo/EQUACOES.md`, `fluxograma.html`, `explorar.py`) × P (protocolo do estudo 2: "RAG+V+P") | **V (V1, V2, V3), C e P** | `CONTEXT.md` registra "C1 = C, C2 = V, C3 = P (nomes de 11/10)". Nos arquivos mutáveis (`sistema/LEIA-ME.md`, `painel.js`, `fluxograma.html`, `explorar.py`), trocar o texto exibido para V/C/P; não tocar `validacao.py`/`papel.py` (congelados) nem `consistencia.py` até depois da rodada única |
| 4 | O artefato | "artefato" = a Lastrea (TCC, seção 1: "o artefato é a Lastrea") × "o artefato" = a configuração RAG+C+V (Quadro 2: "o artefato avaliado"; `sistema/configuracao.py`, GUIA §5, `test_sistema.py`) × "o artefato" = `base.py` (`README` §2 e §4: "base.py o artefato inteiro"; `testes/verificar.py` nível 1 "o artefato, com dublês") × "pipeline" (texto: *pipeline* de engenharia de dados = as camadas; `contratos.py` e `responder.py`: "o pipeline" = o caminho de resposta) × "plataforma" (nome até 22/10; `PLATAFORMA_*` em `configuracao.py`, `requirements.txt`, `COMO_EXECUTAR.md`) | **Lastrea** para o sistema; **RAG+C+V** para a configuração; **código congelado do estudo 1** para `base.py`; ***pipeline*** só para a construção das camadas; **caminho de resposta** para busca→decisão | `CONTEXT.md` proíbe "o artefato" sem qualificação fora do texto do TCC; "plataforma" só como nome histórico |
| 5 | Unidade × trecho × *chunk* | "unidade" (Silver, glossário), "trecho" (o que o modelo lê, T1…; o texto usa "trecho" 32 vezes), "chunk" (só em `api/app.py`, no sentido do *streaming* da OpenAI `chat.completion.chunk`) | **unidade** (o registro); **trecho** (a unidade no contexto) | Nunca usar "chunk" para unidade; registrar que "trecho citado" = unidade apontada pela citação |
| 6 | Gulosa | "resposta gulosa", "a gulosa", "decodificação gulosa", `amostra = -1` | **resposta gulosa** (o substantivo); **decodificação gulosa** (o método) | — |
| 7 | Abstenção | "abstenção", "Não encontrei" (o texto que o usuário lê), `nao_consta` (só o caso em que o **modelo** declarou), "barrada", "abstenção correta/indevida" (`lakehouse.SQL_METRICAS`, `avaliar2.resumo`) | **abstenção** = toda não entrega; **"não consta"** = a declaração do modelo; **barrada** = reprovada por controle | Hoje `nao_consta` às vezes é lido como sinônimo de abstenção (painel); explicitar a hierarquia |
| 8 | Quarentena | da Gold (2 unidades, permanente, com motivo; `base.py`, glossário) × da recaptura (`recaptura_quarentena`: unidades **alteradas na fonte** pendentes de reconferência, enquanto a versão conferida continua servida) | **quarentena da Gold**; para o R1, **pendência de reconferência** (ou sempre "quarentena da recaptura") | O texto do TCC 16 (3.2, último parágrafo) diz "as unidades alteradas vão para a quarentena": qualificar |
| 9 | Variante × configuração | "variante" (`sistema/`, `painel.js`), "configuração" (texto, experimento), o glossário define configurações como "as cinco variantes comparadas" | **configuração** (experimento); **variante** = configuração exposta no chat | Registrar que `base-com-papel` = RAG+C+V+P ≠ RAG+V+P |
| 10 | Conferência × verificação × restrição × teste | "conferência" (gabarito: `conferir.py`, `conferir_gabarito.py`, `estudo2.py conferir`, 2º conferente; e também "as sete conferências do exportador", `exportar_linhagem.py`; `lakehouse.py conferir`), "verificação de dados" (`governanca.verificacoes`, 9), "restrição" (`lakehouse.RESTRICOES`, 8), "teste" (`testes/`) | **conferência** só para o gabarito; **verificação de dados** para checagens sobre dados (as restrições SQL são uma forma de escrevê-las); **teste** para código | Renomear o subcomando `lakehouse.py conferir` → `verificar` e a expressão "conferências do exportador" → "verificações do exportador" (arquivos mutáveis) |
| 11 | Registro | "registro de consultas" (`sistema/registro.py`), "registro de respostas" (Bronze), `REGISTRO` (dicionário de buscas/controles em `busca/__init__.py`, `controles/__init__.py`), "registro" no sentido de linha de dados (tese: "a resposta como registro") | **registro de consultas**; **registro de respostas da Bronze**; o dicionário → **catálogo** | Renomear `REGISTRO` → `DISPONIVEIS` depois da rodada única (ambos estão no fecho do `avaliar2.py`) |
| 12 | Validação | "validação estrutural (V)" × "subconjunto de validação" (32 perguntas) × "governança: verificações" | **validação estrutural** sempre com o adjetivo; **subconjunto de validação** | — |
| 13 | Tipo | `tipo` da pergunta (tipo pedido) × `tipo` do manifesto (conector: `pdf_qa`, `pdf_artigos`, `html`) × "tipologia dos erros" | **tipo pedido**; **conector**; **tipologia** | Só no `CONTEXT.md` (campos congelados) |
| 14 | Papel | "papel do valor" (controle P) × `papel` achada/vizinha (`linhagem.json`, Neo4j `RECUPEROU.papel`) × papel de administrador (`painel/rotas.py`: "conta sem papel de administrador") | **papel do valor**; **origem no contexto** (achada/vizinha); **perfil** de administrador | Renomear a propriedade no `carregar.py` do Neo4j e no texto do painel (mutáveis) |
| 15 | Execução | `execucao` = "rag"/"sem base" nas respostas da Bronze × `execucao` = metadados da consulta (modo, modelo, τ) em `observabilidade.evento` e `registro` | **chamada** (com/sem base) × **parâmetros da execução** | Só documentar |
| 16 | k | k = 5 trechos achados × k = 60 da RRF × k da Lei de Amdahl × k do AURC | sempre com o índice: *k*_contexto, *k*_RRF | Só documentar |
| 17 | Base | "a base" (de conhecimento) × `base.py` × "Base com controles" (nomes das variantes) | **base de conhecimento**; **`base.py`** sempre com a extensão | — |
| 18 | Sistema de origem / fonte / original / documento | glossário usa "sistema de origem" e "fonte"; protocolo "documento original"; `governanca` "fonte" | **fonte**; **documento original** quando se fala do arquivo da Landing | — |

### A.3 Colisões de siglas (as mais perigosas)

1. **H2 tem dois significados.** Estudo 1: no código congelado (`experimento/avaliar.py` linhas 154 e 316; `ferramentas/linhagem/explorar.py` linha 86; `docs/11` §5 e 15/10) H2 = "a consistência discrimina" (no texto, H₀′/H₁′). Estudo 2: H2 = "o papel reduz o risco" (`PROTOCOLO.md` §1, `avaliar2.py`, GUIA §6). E "**H1 rejeitada**" (`README.md` linha 98, `docs/11` linha 677) quer dizer "H₀ rejeitada", ao contrário do texto (rejeita-se H₀). **Prevalece:** H₁ e H₁′ para o estudo 1 (como no texto) e **"H2 do estudo 2"** sempre qualificado; corrigir "H1 rejeitada" → "H₀ rejeitada" no `README.md` e nos documentos (o doc 11 é diário: só uma nota). O `CONTEXT.md` registra "H2 no código do estudo 1 = H₁′ do texto".
2. **R1/R2/R3 têm dois significados.** Regras do papel do valor (`papel.py`, congelado; `PROTOCOLO.md`; `avaliar2.papel_por_regra`; `sistema/LEIA-ME.md` "a regra R2") × recaptura (R1) e Selic (R2) e "R3 = CVM/DOU" (`docs/18` §8.7, `docs/19` §7, GUIA §7, `CLAUDE.md` item 7, `ferramentas/recaptura` e `selic`, `testes/verificar.py`). Como os rótulos do `papel.py` estão congelados, **cedem as ferramentas**: chamá-las por nome ("recaptura diária", "Selic por SQL") ou com outra sigla (sugestão: **F1/F2/F3**, "fontes vivas"). O TCC 16 não usa R1/R2 (0 ocorrências), então a troca não toca o texto.
3. **"C"** = consistência (texto) × estrato C (dados) × C1/C2/C3 (sistema). Resolvido pelos itens 1 e 3 de A.2.
4. **L0/L1/L2** (níveis do lakehouse, `docs/18` §8.4) não colidem hoje, mas somam-se a W1…W6 (fraquezas, doc 18) e P0… se o `CONTEXT.md` numerar problemas: reservar prefixos.

### A.4 Relações do domínio (para o diagrama D6 e o `CONTEXT.md`)

Fonte 1─N Ingestão (manifesto) 1─N Unidade (Silver) → {publicada (Gold) | em quarentena (motivo)}.
Pergunta (grupo, tipo pedido, resposta, conjunto) N─N Unidade (evidência).
Pergunta 1─N Chamada (gulosa | amostra | sem base) → Saída (status, valor, citação) ─citação→ Trecho (rótulo, origem no contexto) → Unidade.
Configuração = conjunto de Controles; Controle(Saída, Amostras, tipo, Contexto, τ, pergunta) → Veredito (aprovou, motivo, explicação).
Decisão(Configuração, Pergunta) → entrega | abstenção(motivo); Juiz(Decisão, Gabarito) → acerto.
Sistema: Consulta (variante, usuário, decisão, etapas) 0─N Avaliação (👍/👎); Auditoria; Evento.

---

## B) ADRs: decisões já tomadas (confirmadas no repositório)

Formato sugerido para cada arquivo `docs/adr/NNNN-titulo.md`: Status, Data, Contexto, Decisão, Consequências, Fontes.

**ADR-01. Respostas curtas e verificáveis, julgadas contra gabarito, sem LLM-juiz** (11/10)
- Contexto: avaliar resposta livre exige juiz automático (RAGAS, NLI), que também alucina; foi o motivo de abandonar o desenho anterior.
- Decisão: o modelo responde num JSON fixo (status, valor ≤ 60 caracteres, rótulo do trecho); a avaliação compara valores normalizados com um gabarito conferido no original.
- Consequências: + juiz determinístico, V1–V3 e consistência por valor ficam possíveis; − perguntas abertas ("como funciona o come-cotas?") tendem a "Não encontrei"; o escopo de perguntas é estreito.
- Fontes: `docs/11` §5 e linhas 527, 768, 947; `docs/13` linha 150; `docs/17` linhas 19–20; `docs/18` §5; TCC 2.5 (RAGAS) e 4.3 (indecidibilidade); `experimento/base.py` (`ESQUEMA`), `avaliar.py` (`julgar`, `valor_julgado`).

**ADR-02. Pipeline medalhão em cinco camadas, com a saída do LLM na Bronze como dado não confiável** (11/10)
- Contexto: a tese trata a alucinação como defeito de exatidão (qualidade de dados).
- Decisão: Landing → Bronze → Silver → Gold → Serving, cada camada com seu controle (SHA-256; manifesto e registro só acrescentado; esquema único e chave `fonte:local`; quarentena e reconciliação; V1–V3 e C).
- Consequências: + linhagem completa e reprodutível; + toda resposta do modelo é auditável; − a Bronze recebe também os logs da Serving (buscas e respostas), o que fecha um laço Bronze→…→Serving→Bronze que os diagramas precisam mostrar.
- Fontes: `docs/11` §4 (diagrama de 11/10); TCC 3.2, Quadro 1; GUIA §3; `experimento/base.py` (`ingerir`, `construir_silver`, `publicar_gold`, `Indice`).

**ADR-03. LLM pequeno e local: Qwen2.5-3B-Instruct (Q4_K_M) no Ollama, saída presa ao esquema** (10–12/10)
- Contexto: equipamento comum (i5-7200U, 20 GB, sem GPU útil); dados de corretora não saem da máquina.
- Decisão: `qwen2.5:3b` (digest `357c53fb659c`), janela de 4.096 tokens, até 128 tokens de resposta; embeddings `bge-m3`.
- Consequências: + roda no notebook, reprodutível; − leitura do contexto é 57% do tempo (~143 s por pergunta com 6 chamadas); o 7B seria ~2× mais lento; resultados podem não valer para modelos maiores (limitação declarada).
- Fontes: `docs/12` tabela 1.1 (linha 34) e §6; `docs/18` §5 ("o 3B é o maior modelo viável nesta máquina"); `docs/11` §7; TCC 3.2 e 3.3; `base.montar_chamada`.

**ADR-04. Só CPU, com trava na própria requisição e registro do processador** (14–15/10)
- Contexto: o driver da NVIDIA apareceu no meio do protocolo; a divisão CPU/GPU mudaria a ordem das somas em ponto flutuante (não associativa) e daria ganho estimado de só 1,35× (Amdahl).
- Decisão: `num_gpu = 0` em toda chamada; o `responder` grava o processador e para na primeira chamada fora da CPU; a GPU só se mede depois, à parte (`ferramentas/gpu`).
- Consequências: + 21/21 chamadas idênticas refeitas na mesma ordem; − ~2 min por pergunta; a ordem das chamadas passa a fazer parte do experimento (nenhuma outra chamada ao Ollama durante uma rodada).
- Fontes: `docs/12` §1 (1.3–1.8); `docs/11` Andamento de 14/10 e 15/10; TCC 3.3; `base.SO_CPU`, `registrar_processador`; `ferramentas/LEIA-ME.md` §6.

**ADR-05. Busca híbrida BM25 + densa (bge-m3), fundida por RRF (k = 60), com vizinhas até 6.000 caracteres** (11–12/10)
- Contexto: termos exatos ("come-cotas") e paráfrases; notas de escalas diferentes.
- Decisão: duas listas fundidas pela posição; 5 achadas + vizinhas da mesma seção; reranqueador fica para depois.
- Consequências: + evidência no top-5 em 98% (*recall*@5); o elo fraco passa a ser a leitura do modelo, não a busca; − contexto longo para a CPU.
- Fontes: `docs/11` §4; TCC 2.2 (Equação 1) e 3.2; GUIA §4; `docs/18` §5 (reranqueador); `base.Indice`, `base.rrf`, `ORCAMENTO_CONTEXTO`.

**ADR-06. Controles determinísticos (V1–V3) mais consistência (C), com τ calibrado só na validação; a base não lê o gabarito** (11–15/10)
- Contexto: sinal do próprio modelo (consistência) × regras sobre o dado (validação); evitar ajustar ao teste.
- Decisão: entrega só se o modelo respondeu e todos os controles ligados aprovam; τ ∈ {0,2…1,0} pela maior F1 do RAG+C+V na validação (τ = 0,4); o único valor que passa do laboratório para a base é o τ.
- Consequências: + 5 configurações derivadas do mesmo registro de respostas (diferenças atribuíveis aos controles); − a consistência não discriminou (G = 0,05) e custa 5 chamadas: RAG+V é a configuração eficiente na operação.
- Fontes: `README.md` §3 regra 4; `docs/11` §4–5; TCC 3.4 e 4.2; `experimento/avaliar.py` (`calibrar`), `laboratorio/tau.json`.

**ADR-07. Congelamento por tag e SHA-256 de cada arquivo, conferido a cada verificação; bytes preservados** (15/10, 19/10)
- Contexto: provar que o teste avaliou um sistema não ajustado a ele; o GitHub recusa o histórico da tag.
- Decisão: tag `protocolo-congelado` (commit `d14863c` do repositório Faculdade, só no disco); `testes/congelamento.json` com o SHA-256 dos 34 arquivos, conferido no nível 0 do `verificar.py`; nada acrescentado a `experimento/`; `.gitattributes` com `* -text` (sem conversão de fim de linha).
- Consequências: + prova reproduzível sem a tag; − tudo o que vem depois mora fora de `experimento/`, mesmo o que conceitualmente pertence a ele (LEIA-ME, novos testes); o `README.md` de dentro ainda diz `codigo-base`.
- Fontes: `README.md` §3 e §6; `CLAUDE.md` ("Regras que não mudam"); `docs/11` decisão "Repositório (18/10)" e Andamento de 19/10; `testes/conferir_congelamento.py`; `.gitattributes`.

**ADR-08. O sistema em uso reutiliza o código congelado pela ponte `sistema/congelado.py`, com teste de equivalência** (17/10, 22/10)
- Contexto: a demonstração precisa decidir exatamente como o experimento mediu.
- Decisão: `sistema/` não reimplementa busca, mensagem nem controles; importa `experimento/base.py`; `testes/test_sistema.py` prova, nas 106 perguntas e nas 4 combinações de controles, que o sistema decide igual ao `avaliar.julgar`; o caminho de resposta usa curto-circuito (396 chamadas em vez de 636, mesmas decisões); contratos `Recuperador`/`Controle` deixam trocar algoritmos.
- Consequências: + equivalência provada; − acoplamento direto a um módulo de 1.099 linhas, com uso de funções privadas (`base._g`, `base._num` em `papel.py`); a ponte depende do `.env` (`LASTREA_CODIGO`) para achar o código.
- Fontes: `sistema/LEIA-ME.md` §1, §2, §4; `sistema/congelado.py` (docstring); `docs/11` decisão "Plataforma (17/10)" e linhas 488, 494, 548; `sistema/resposta/responder.py` (docstring); `estudo/07`.

**ADR-09. Lakehouse local (L1): tabelas Delta gravadas pelo delta-rs e SQL pelo DuckDB; não PostgreSQL** (24/10)
- Contexto: "falta banco de dados, Power BI e lakehouse"; perfil da corretora (Databricks).
- Decisão: L1 já (10 tabelas Delta, 8 restrições SQL, Tabela 2 refeita em SQL, Parquet para o Power BI); o DuckDB só lê (a extensão Delta não faz MERGE); PostgreSQL fica para o OLTP do registro de consultas quando houver vários usuários (hoje SQLite); L2 (Databricks Free Edition) e dbt × Lakeflow depois da entrega.
- Consequências: + formato aberto, motor trocável, *time travel*; − mais uma cópia derivada dos dados (ao lado de `linhagem.json` e Neo4j); tabelas fora do Git.
- Fontes: `docs/19` §2, §4, §7, §8; `docs/18` §8.4; `docs/11` linhas 523 e 780; `ferramentas/lakehouse/lakehouse.py`.

**ADR-10. Estudo 2 pré-registrado** (24–26/10)
- Contexto: as regras do papel do valor foram escritas olhando os erros das 106 perguntas (efeito otimista).
- Decisão: protocolo aprovado e congelado antes (H2; 120 perguntas, 88 + 32); gerador de outra família (`llama3.1:8b`), filtro de paráfrases (cosseno > 0,90), 2º conferente LLM cego (`gemma2:9b`), conferência humana no original, selo SHA-256, `avaliar2.py` congelado antes da rodada única; só a gulosa (sem consistência); RAG, RAG+V e RAG+V+P sobre a mesma gulosa; *bootstrap* pareado, B = 10.000; desvios só na seção 9.
- Consequências: + mede o efeito fora da amostra; − 5 arquivos de `sistema/` passaram a ser congelados (o código do estudo 2 depende do pacote do sistema em uso); − três desvios já registrados.
- Fontes: `experimento2/PROTOCOLO.md` §1–6 e §9; `experimento2/congelamento.json` (commit `9b9e2d5`), `congelamento_avaliar2.json`; `docs/18` §6 e §8.5; `docs/11` decisões "Estudo 2" e "Segundo conferente" (24/10); `testes/test_estudo2.py`, `test_avaliar2.py`.

**ADR-11. Número do dia sem LLM (Selic por SQL) e recaptura diária das fontes com quarentena, sem trocar as fontes do experimento** (24–26/10)
- Contexto: "as fontes são estáticas"; APIs diárias trazem números, não regras.
- Decisão: a Selic (SGS 432) vai para uma tabela Delta incremental e é respondida por SQL com a citação da série e da data; as 4 fontes são baixadas todo dia, comparadas por SHA-256 com o congelado e, se mudaram, refeitas com os mesmos extratores numa pasta de trabalho, com as unidades alteradas marcadas para reconferência; agendar é decisão do Daniel; CVM/DOU depois.
- Consequências: + "onde dá para não depender do modelo, não se depende"; + o gabarito ganha data (*time travel*); − a recaptura não alimenta o sistema em uso (nem alertas no painel) e a quarentena dela não tem estado de saída (ver P05, P06).
- Fontes: `docs/18` §8.3 e §8.7; `docs/19` §7 (26/10); `docs/11` decisão "Fontes e APIs (24/10)"; `ferramentas/recaptura/recapturar.py`, `ferramentas/selic/selic.py` (docstrings); TCC 3.2, último parágrafo.

**ADR-12. Chat Open WebUI em ambiente próprio, falando com uma API compatível com a OpenAI; variantes como "modelos"; uma consulta por vez** (17–22/10)
- Contexto: login (bcrypt, Google, Microsoft) sem escrever um front-end; o Open WebUI não roda no Python 3.13 e traz centenas de dependências fixas.
- Decisão: `sistema/api` no padrão OpenAI (`/v1/models`, `/v1/chat/completions` com SSE), cada variante vira um "modelo"; o Open WebUI vive num venv Python 3.12 criado pelo `uv` em `%LOCALAPPDATA%\tcc-open-webui`, com versão fixada (`iniciar_chat.VERSAO`); trava de uma consulta por vez (o Ollama na CPU atende uma chamada por vez); painel servido pela mesma API.
- Consequências: + escolher duas variantes põe as respostas lado a lado; − o sistema lê e escreve tabelas internas do Open WebUI (`user`, `auth`, `feedback`, `chat_message`); sem histórico de conversa.
- Fontes: `docs/11` decisões "Plataforma (17/10)" e "Esqueci a senha e o painel (22/10)"; `requirements.txt` (comentário inicial); `sistema/chat/iniciar_chat.py` (docstring); `sistema/api/app.py`; `sistema/LEIA-ME.md` §5.

**Candidatas a ADR curto, se couber:** os dois vocabulários de configuração, texto × código (`docs/11` "Nomes das configurações (17/10)", `README.md` §4); a política de dados como arquivo versionado, com governança e observabilidade que não mudam decisões (`sistema/LEIA-ME.md` §7, 23/10); o nome Lastrea (`docs/11` 18/10).

---

## C) Diagramas propostos (6)

**D1. Componentes e dependências entre pastas** (componentes; *mermaid flowchart* ou C4 nível 2)
- Nós: `experimento/` (base, avaliar, selecao, conferir, tempos; dados), `experimento2/` (estudo2, avaliar2), `sistema/` em subgrupos (ponte: congelado, configuracao; núcleo de resposta: busca, controles, resposta, modelos, camadas; borda: api, painel, chat, acesso; operação: registro, governanca, observabilidade, retorno), `ferramentas/` (linhagem, neo4j, gpu, lakehouse, recaptura, selic), `estudo/`, `testes/`, `tcc/`.
- Arestas: sólida = importa código; tracejada = lê dados; vermelha = grava. Destacar: (a) os 5 arquivos de `sistema/` congelados pelo estudo 2 e o fecho do `avaliar2.py`; (b) `experimento2 → sistema` (o sentido inverso ao "um sentido só" do `README` §2); (c) `painel → api.formato` e `api → painel`; (d) `linhagem.json` como hub; (e) três escritores em `lakehouse/tabelas`.
```mermaid
flowchart LR
  subgraph EXP[experimento/ congelado]
    base[base.py]; aval[avaliar.py]; sel[selecao.py]; dados[(dados/)]
  end
  subgraph E2[experimento2/]
    a2[avaliar2.py congelado]; e2[estudo2.py]
  end
  subgraph SIS[sistema/]
    ponte[congelado.py*]; cfg[configuracao.py]; resp[resposta/*]; ctl[controles/*]; bus[busca/]; api[api/]; pai[painel/]; gov[governanca]; obs[observabilidade]; reg[registro]
  end
  subgraph FER[ferramentas/]
    lin[linhagem]; lak[lakehouse]; rec[recaptura]; sel2[selic]; neo[neo4j]; gpu[gpu]
  end
  ponte-->base; ponte-->cfg; resp-->ponte; ctl-->ponte; api-->resp; api-->pai; pai-.->api; obs-->gov
  a2-->resp; a2-->ctl; a2-->bus; a2-->aval; e2-->base
  rec-->base; lin-->base; gpu-->base
  lin-. lê .->dados; lak-. lê .->lin; pai-. lê .->lin; rec== grava ==>lak; sel2== grava ==>lak
```

**D2. Sequência de uma pergunta no sistema em uso** (sequência)
- Participantes: Usuário, Open WebUI, API (`/v1/chat/completions`, chave), Trava, `responder`, Recuperador (`HibridaRRF` → `Indice.buscar`: BM25 + densa com `bge-m3` no Ollama → `rrf`), `Indice.expandir`/`base.mensagem`, Ollama (`qwen2.5:3b`), Controles sem amostras (Validação, Papel), Ollama ×5 (amostras), Consistência, `formato.texto`, Registro (SQLite), Eventos (JSONL).
- Mensagens: pergunta → validar chave → (tarefa de fundo `### Task:` responde sem LLM) → adquirir trava → buscar 20 → contexto T1…Tk → gulosa (T = 0, semente 2026) → `ler_saida` → [NAO_CONSTA | falha técnica → abstenção] → controles sem amostras → [barrou → abstenção] → 5 amostras (T = 0,7) → consistência → decisão → texto (valor + fonte, ou "Não encontrei" + motivo) → registrar → evento → SSE (`reasoning_content` com os avisos, *keep-alive* a cada 10 s) → chat.
- Caminhos alternativos: `OSError` (Ollama fora), `ForaDaGravacao` (modo reprodução), pergunta longa (> 2.000 caracteres).

**D3. Linhagem de dados das camadas, do estudo 1 ao texto** (fluxo de dados)
- Nós: 4 arquivos da Landing → `bronze/manifesto.jsonl` + `paginas.jsonl` → `silver/unidades.jsonl` (112) → `gold/unidades.jsonl` (110) + `quarentena.jsonl` (2) + `embeddings.npy` + `indice.json` → Serving (`Indice`) → `bronze/buscas.jsonl` + `respostas.jsonl` (laço de volta à Bronze) → laboratório (`perguntas.jsonl` → `divisao.json` → `tau.json` → `resultados_piloto/teste.json`) → τ de volta aos controles.
- Derivados: `linhagem.json` → painel, `explorar.py`, Neo4j, tabelas `lab_*` do lakehouse, cadernos; `resultados_teste.json` → texto do TCC (Tabelas e Figura 3).
- Rótulos nas arestas: o comando (`base.py bronze|silver|gold|responder`, `avaliar.py dividir|calibrar|avaliar`) e o controle de qualidade de cada passagem (SHA-256, esquema, reconciliação, V/C). Marcar a tag `protocolo-congelado` entre calibrar e avaliar o teste.

**D4. O estudo 2, do protocolo à seção 4.4** (fluxo / estados, com artefatos)
- Estados: protocolo aprovado (24/10) → congelamento (`congelamento.json`, `9b9e2d5`) → gerar candidatas (`llama3.1:8b`, diário retomável) → filtro de paráfrases (bge-m3, cos > 0,90) → 2º conferente (`gemma2:9b`, cego) → conferência humana no original (Daniel) → selo (`selo.json`) → `avaliar2.py` congelado (26/10) → rodada única (gulosa, Qwen, CPU) → avaliar (RAG, RAG+V, RAG+V+P; *bootstrap* B = 10.000; H2) → 4.4.
- Laterais: a seção 9 (desvios 1–3) ligada aos passos em que ocorreram; os arquivos gravados em cada passo (`candidatas`, `*.diario.jsonl`, `perguntas.jsonl`, `respostas.jsonl`, `resultados.json`, `linhas.jsonl`); os testes que guardam cada congelamento (`test_estudo2`, `test_avaliar2`).
- Situação em 27/10: parado na conferência humana (214 candidatas, até 01/11).

**D5. Implantação no notebook** (implantação)
- Nó físico: notebook Windows 11 (i5-7200U, 20 GB; GeForce 940MX não usada).
- Processos: `python -m sistema.iniciar` (supervisor) → API + painel (uvicorn, 127.0.0.1:8000) e Open WebUI (127.0.0.1:3000, venv Python 3.12 em `%LOCALAPPDATA%\tcc-open-webui`, `webui.db`); Ollama (11434; `qwen2.5:3b`, `bge-m3`, `num_gpu = 0`); Neo4j Desktop (7687, opcional); Agendador de Tarefas "Lastrea - recaptura diaria" (7h13) → `rodar.ps1` → `recapturar.py` e `selic.py`.
- Armazenamento: pasta do repositório no OneDrive (`experimento/dados` só leitura; `sistema/dados/` com `consultas.sqlite`, `eventos.jsonl`, `api.log`, `chat.log`, `ollama.log`; `ferramentas/lakehouse/tabelas/`); `%LOCALAPPDATA%` (chat).
- Externos: sites da Receita, FGC, Tesouro Direto e B3; `api.bcb.gov.br`; GitHub (`Martonidaz/Lastrea`); repositório Faculdade (a tag, no disco).
- Anotações: o que usa o Ollama (API ao vivo, `avaliar2 responder`, `estudo2`, `gpu`) não pode rodar junto durante uma rodada (ADR-04); a tarefa agendada não usa LLM.

**D6. Modelo de domínio** (classes / ER, para o `CONTEXT.md`)
- Entidades e relações da seção A.4: Fonte, Ingestão, Unidade, Quarentena, Pergunta, Chamada, Saída, Trecho, Controle (V1–V3, C, P com R1–R3), Configuração, Decisão, Julgamento; no sistema, Variante, Consulta, Avaliação, Evento, Auditoria.
- Mostrar os nomes do código entre parênteses (estrato, B0…A3, C1–C3) para servir de mapa.

---

## D) Problemas de arquitetura

Ordenados por gravidade. "Antes da rodada" = vale a pena resolver antes do `avaliar2.py responder` (02 a 05/11).

| # | Gravidade | Onde | Problema | Correção concreta |
|---|---|---|---|---|
| P01 | **Alta** (antes da rodada) | `experimento2/avaliar2.py` e seu fecho; `experimento2/congelamento.json` | **O congelamento do estudo 2 não cobre tudo o que decide a rodada.** O fecho de importação tem 12 arquivos de `sistema/` não congelados (lista na seção 0.1), entre eles `configuracao.py` (escolhe modelo, embeddings, Ollama, `so_cpu` e de onde vem o `base.py`), `busca/hibrida_rrf.py` (o recuperador da rodada), `camadas.py` (lê a Gold) e `modelos/ollama.py`. Além disso, `configuracao.carregar()` lê o `sistema/.env`, fora do Git: um `LASTREA_MODELO`, `LASTREA_EMBED` ou `LASTREA_SO_CPU=false` deixado de um teste muda a rodada sem mudar nenhum arquivo congelado. | Sem tocar os dois JSON congelados: (1) criar agora, antes da rodada, `testes/congelamento_fecho_estudo2.json` com o SHA-256 dos 12 arquivos e um teste (em `testes/test_avaliar2.py` ou novo, na lista do nível 4) que recalcula o fecho (`modulefinder` ou um `import` rastreado como o desta revisão) e falha se aparecer arquivo de `sistema/` fora dos dois congelamentos; (2) um *pre-flight* (ver P03) que recusa a rodada se `carregar()` não devolver `qwen2.5:3b`, `bge-m3`, `so_cpu=True`, `codigo=experimento`, `dados=experimento/dados` ou se o `sistema/.env` tiver alguma `LASTREA_*`/`PLATAFORMA_*` além da chave; (3) uma linha na seção 9 do protocolo registrando o reforço (não é desvio de método) |
| P02 | **Alta** (antes da rodada) | `experimento2/avaliar2.py` (`responder_todas`, `meta`) × `PROTOCOLO.md` §2 | **O protocolo pede "a versão do Ollama registrada em cada arquivo gerado", e o `respostas.jsonl` da rodada não a registra** (o `meta` tem selo, modelo, digest, τ, `so_cpu`, SHA do `avaliar2.py` e início; o `estudo2.py` registra `versao_ollama()`, o `avaliar2.py` não). Também ficam de fora o modelo de embeddings e o seu digest, as versões do Python e do NumPy (o `default_rng().integers` do *bootstrap* não tem garantia de mesma sequência entre versões do NumPy) e o SHA-256 dos arquivos do fecho. O `avaliar2.py` está congelado: não dá para corrigir dentro dele. | Um script fora de `experimento2/` (por exemplo `ferramentas/estudo2/ambiente.py`, ou em `testes/`) rodado imediatamente antes do `responder`, que grava `experimento2/ambiente_rodada.json` com: `/api/version` do Ollama, digests de `qwen2.5:3b` e `bge-m3`, `python --version`, `pip freeze` (numpy, scipy), commit, SHA-256 do fecho, saída do `ollama ps` (nada carregado) e porta 8000 livre (API fechada); commitar junto com o `respostas.jsonl`; citar na seção 9 |
| P03 | Média | `CLAUDE.md` ("Onde mexer"), `sistema/LEIA-ME.md` §1 e §6 | **Arquivos congelados dentro de uma pasta declarada mutável.** `sistema/controles/papel.py`, `validacao.py`, `sistema/congelado.py`, `resposta/responder.py` e `tipo_pedido.py` estão congelados pelo estudo 2, mas o `CLAUDE.md` diz que `sistema\` muda "com teste antes", e o `sistema/LEIA-ME.md` §6 convida a evoluir o `papel.py`. O `test_estudo2.py` pega a mudança, mas só depois de feita. | Uma linha na tabela "Onde mexer" do `CLAUDE.md` com os 5 arquivos ("não: congelados pelo estudo 2 até a 4.4") e mais os 12 do fecho até a rodada; uma coluna "congelado?" na tabela do `sistema/LEIA-ME.md` §1. Não dá para pôr um aviso dentro dos arquivos (mudaria o SHA) |
| P04 | Média | `experimento2/` → `sistema/` | **Dependência invertida: o código de pesquisa depende do pacote da aplicação.** O estudo 2 importa o caminho de resposta e os controles de `sistema/`, o que congela partes do sistema em uso e mistura dois ciclos de vida (pesquisa congelada × produto que evolui). O `README.md` §2 ("um sentido só") não mostra essa seta. | Agora: só documentar (D1 e ADR-10). Depois da 4.4: extrair um pacote de núcleo versionado (por exemplo `nucleo/` com `responder`, `tipo_pedido` e os controles), que o `sistema/` e um eventual estudo 3 importem numa versão marcada (tag), em vez de o estudo importar a aplicação |
| P05 | Média | `ferramentas/recaptura/.gitignore`, `ferramentas/lakehouse/.gitignore`, `recapturar.py` | **A evidência da recaptura não é regenerável, mas está em pastas declaradas "regeneráveis".** `capturas/` (o arquivo baixado quando a fonte muda: uma Landing paralela) e as tabelas `recaptura_*` e `fonte_selic` ficam fora do Git, e os dois `.gitignore` dizem "regeneráveis"; uma versão antiga de um site não se baixa de novo. Contraria a regra "o original preservado" (`README.md` §3). | Separar as tabelas derivadas (`lakehouse.py exportar`, regeneráveis) das capturadas (R1/R2, não regeneráveis) em pastas diferentes, por exemplo `ferramentas/lakehouse/tabelas/` × `ferramentas/lakehouse/historico/`; corrigir o comentário dos `.gitignore`; definir a cópia de segurança (fora do OneDrive, ou commitar `capturas/` com SHA-256 em manifesto próprio, já que são poucos arquivos) |
| P06 | Média | `recapturar.py` (`executar`, `comparar`) | **A quarentena da recaptura não tem estado.** A comparação é sempre contra o manifesto congelado: depois que uma fonte muda, todo dia ela "muda" de novo, o arquivo é regravado em `capturas/<dia>/` e as mesmas unidades são acrescentadas outra vez em `recaptura_quarentena`; não há transição para "reconferida" nem início/fim de validade (o SCD tipo 2 do `docs/18` §8.3). | Comparar também com a última captura bem-sucedida (só grava quando o SHA-256 difere da anterior); tabela de estado `recaptura_pendencias` com `aberta_em`, `fechada_em`, `conferida_por` (MERGE pelo delta-rs, que o `docs/19` §2 já prevê); a "nova conferência" fecha a pendência |
| P07 | Média | 18 arquivos com `sys.path` (seção 0.1) | **Resolução de módulos frágil.** `sys.path` manipulado em 19 lugares; módulos de topo com nomes genéricos (`base`, `avaliar`, `conferir`, `carregar`, `explorar`); três cópias de `importar_codigo()` (`sistema/congelado.py`, `exportar_linhagem.py`, `comparar_processadores.py`) mais as inserções diretas; dependências implícitas de ordem: `sistema/modelos/gravado.py` faz `import avaliar` contando com o efeito colateral do `congelado.py`, e `testes/test_ferramentas.py` faz `import base` contando com o exportador ("já pôs o código no caminho"). | Um `pyproject.toml` na raiz (`pip install -e .`) declarando os pacotes `sistema` e `ferramentas` (cada subpasta com `__init__.py`), o que elimina os `sys.path` de `testes/` e de `iniciar.py`/`iniciar_chat.py`; para o código congelado, um único módulo de ponte novo e neutro (por exemplo `ponte_congelada.py` na raiz, que carrega `experimento/base.py`, `avaliar.py`, `selecao.py` por `importlib.util.spec_from_file_location` sob nomes qualificados como `congelado_base`) usado por ferramentas e testes. Não mexer em `sistema/congelado.py` nem em `experimento2/` até a 4.4 (congelados / fecho); `gravado.py` pode trocar o `import avaliar` por `from ..congelado import base` seguido de import explícito pela nova ponte |
| P08 | Média | `sistema/api/app.py` (`montar_estado`), `sistema/congelado.py` | **Nenhuma conferência, em tempo de execução, de que o `base.py` importado é o congelado.** `LASTREA_CODIGO` no `.env` pode apontar para outra pasta, e a API sobe em silêncio. O `test_sistema.py` prova a equivalência sobre a pasta do repositório, não sobre a que a API carregou. | Em `montar_estado` (mutável), comparar o SHA-256 de `cfg.codigo/"base.py"` com `testes/congelamento.json`; mostrar em `/saude` e no painel; virar alerta crítico em `observabilidade.alertas` |
| P09 | Média | `sistema/registro.py` (`apagar_usuario`), `retorno.py`, `sistema/LEIA-ME.md` §7.3 | **A eliminação (LGPD) é parcial.** "Apagar os dados de uma pessoa" apaga o `consultas.sqlite` e pseudonimiza a auditoria, mas a mesma pergunta continua no histórico de conversas e no `feedback` do Open WebUI (`webui.db`), e o pseudônimo continua no `eventos.jsonl`. O LEIA-ME não declara esse limite. | Declarar o limite no LEIA-ME §7.3 e no painel; oferecer, com confirmação, a eliminação das conversas daquela conta no `webui.db` (pelo mesmo módulo que já escreve no banco do chat) ou orientar a exclusão da conta no Open WebUI; registrar na trilha |
| P10 | Média | `sistema/governanca.py` (`main`) × `sistema/painel/rotas.py` (`exportar`, `apagar`, `retencao`) | **Casos de uso duplicados na borda.** "Exportar", "apagar com pseudônimo e auditar" e "aplicar retenção e auditar" estão escritos duas vezes, no CLI e nas rotas HTTP; uma correção em um lado (por exemplo P09) pode faltar no outro. | Funções de caso de uso em `governanca` (por exemplo `exportar_titular(registro, email, ator)`, `apagar_titular(registro, email, ator, confirmar)`, `aplicar_retencao(registro, politica, ator, aplicar)`) chamadas pelo CLI e pelas rotas; o teste de governança passa a cobrir as funções |
| P11 | Média | `tcc/fonte/conteudo.txt` (3.2, último parágrafo) × `ferramentas/recaptura`, `sistema/observabilidade.py` | **O texto descreve uma integração que a arquitetura não tem.** "Na operação, a Lastrea as recaptura todos os dias … as unidades alteradas vão para a quarentena até nova conferência, com um alerta." Hoje a recaptura é uma ferramenta separada, o agendamento não foi decidido, o alerta só aparece no terminal/log, e o sistema em uso não lê `recaptura_*` (nenhum alerta no painel). | Ou ligar por dados (não por código): `observabilidade.alertas` lê `recaptura_fontes` (frescor) e as pendências abertas, e o painel mostra "fonte X mudou em D; N unidades pendentes"; ou ajustar a frase no texto ("a ferramenta de recaptura, agendável, …"). Item para a fila do texto (doc 14), do lado do chat do Claude |
| P12 | Média | `sistema/configuracao.py` (`banco`, `eventos`), `ferramentas/*/TABELAS` | **SQLite e logs de transação Delta dentro da pasta sincronizada pelo OneDrive.** O chat foi posto fora do OneDrive de propósito (`pasta_do_chat`), mas `sistema/dados/consultas.sqlite` e `ferramentas/lakehouse/tabelas/_delta_log` não; sincronização no meio de uma escrita pode corromper o SQLite ou criar cópias "conflito" do log Delta. | Padrão de `LASTREA_BANCO`/`LASTREA_EVENTOS` em `%LOCALAPPDATA%\lastrea\`; um `LASTREA_TABELAS` comum às três ferramentas (resolve também P15), com o mesmo padrão |
| P13 | Baixa | `sistema/painel/rotas.py` ↔ `sistema/api/app.py`; `sistema/observabilidade.py` → `governanca.py` | **Ciclo entre pacotes e dependência pesada para uma função pequena.** O painel importa `api.formato.frase_com_valor` e a API importa o painel (contradiz "ninguém importa a API"); a observabilidade importa toda a governança (e com ela `camadas`, `congelado`, `base`, `numpy`) só pelo `pseudonimo`. | Mover a formatação do texto do usuário para `sistema/resposta/texto.py` (ou `sistema/apresentacao.py`) e o `pseudonimo` para `sistema/privacidade.py`; `api/formato.py` e `governanca.py` reexportam por compatibilidade |
| P14 | Baixa | `sistema/governanca.py` | **Três responsabilidades num módulo:** catálogo (ficha das fontes), qualidade (9 verificações) e privacidade (retenção, titular). | Subpacote `sistema/governanca/` com `ficha.py`, `verificacoes.py`, `titular.py`; o `__main__.py` mantém o CLI |
| P15 | Baixa | `lakehouse.py`, `recapturar.py`, `selic.py` | `TABELAS` definido três vezes e três escritores na mesma pasta; `lakehouse.conectar(versao=N)` aplica o **mesmo número de versão a todas as tabelas**, mas cada tabela Delta tem o seu histórico (as do R1 crescem por dia), então o *time travel* entre tabelas fica sem sentido. | Um módulo comum `ferramentas/lakehouse/armazenamento.py` (`TABELAS`, `acrescentar`, `conectar`); *time travel* por tabela ou por instante (`DeltaTable(...).load_as_version(datetime)`) em vez de número único |
| P16 | Baixa | `governanca.verificacoes` (9), `lakehouse.RESTRICOES` (8), `exportar_linhagem` (7), `experimento/test_base.py`, `estudo/04` | **As mesmas regras de dados escritas em quatro lugares** (reconciliação, proveniência, integridade referencial). Parte é redundância deliberada (recalcular por outro caminho), mas não há um catálogo comum, e os nomes divergem (verificação, restrição, conferência). | Um catálogo de verificações de dados (tabela no `CONTEXT.md` ou `docs/`, com id estável, camada, regra e as implementações que a cobrem); os ids aparecem nas saídas dos três programas |
| P17 | Baixa | `sistema/chat/iniciar_chat.py`, `acesso/senha.py`, `retorno.py`, `painel/rotas.py` | **Acoplamento ao esquema interno do Open WebUI** (`user`, `auth`, `feedback`, `chat_message`, `chat`) espalhado por três módulos; mitigado pela versão fixada. | Um adaptador único `sistema/chat/banco.py` com as consultas e uma conferência do esquema/versão na subida |
| P18 | Baixa | `sistema/controles/papel.py` | Reimplementa os padrões de `base.valores` ("os mesmos padrões … mas com a posição") e usa funções privadas (`base._g`, `base._num`). Divergência futura possível; congelado agora. | Depois da 4.4: expor na ponte uma função pública de valores com posição e fazer o `papel` usá-la; teste de igualdade das formas canônicas |
| P19 | Baixa | `testes/verificar.py`, `sistema/iniciar.py`, `sistema/congelado.py`, `ferramentas/linhagem`, `ferramentas/gpu` | **`__pycache__` criado dentro de `experimento/`** (existe hoje: `experimento/__pycache__/`): só parte do código usa `sys.dont_write_bytecode`. Ignorado pelo Git e pelo nível 0, mas contraria "nem acrescente um arquivo nela". | `PYTHONDONTWRITEBYTECODE=1` no `AMBIENTE` do `verificar.py` e do `iniciar.py`, e `sys.dont_write_bytecode = True` antes da importação nos dois `importar_codigo()` |
| P20 | Baixa | `experimento/base.py` (`DADOS = Path("dados")`) e consumidores | Os padrões do código congelado dependem da pasta atual (`d=DADOS` relativo); uma chamada sem `d=` grava em `./dados` de onde o processo estiver. Hoje todos os consumidores passam caminhos explícitos. | Um teste que proíbe chamadas de `base.*` sem `d=` fora de `experimento/` (por AST), e a ponte nova (P07) expondo só versões com `d` obrigatório |
| P21 | Baixa | `sistema/painel/rotas.py` (`estado_do_sistema`, `dados_verificados`) | `ArmazenamentoLocal(estado.cfg.dados)` criado de novo a cada chamada, em vez de vir do `Estado`. | Guardar o armazenamento no `Estado` (como o índice) |
| P22 | Baixa | documentação | Desvios entre documentos e código: `ferramentas/LEIA-ME.md` (árvore sem `lakehouse`, `recaptura`, `selic`); `sistema/__init__.py` diz que `camadas.py` lê "bronze, silver, gold" (lê manifesto da Bronze e a Gold; não a Silver); `README.md` ("ler o TCC: `tcc/TCC_15.pdf`") no ramo do TCC 16; `README.md` linha 98 ("H1 rejeitada"); `sistema/LEIA-ME.md` §1 nomeia C1/C2/C3. | Corrigir junto com o `CONTEXT.md` |

**Módulos que deveriam estar juntos ou separados (resumo):** juntar o acesso ao banco do Open WebUI (P17), o armazenamento do lakehouse (P15) e a ponte para o código congelado (P07); separar a formatação do texto da API (P13), a privacidade da governança (P13, P14) e, depois do estudo 2, o núcleo de resposta e controles da aplicação (P04).

---

## E) Limites desta revisão

- Não rodei o `verificar.py` nem os testes (pedido de não mexer; e o ambiente não tem o Ollama). O rastreio do fecho do `avaliar2.py` foi feito com `python3 -B` e não gravou nada (o `git status` continuou limpo).
- Os cadernos de `estudo/` e o `painel.js` foram lidos só por busca de termos; os documentos 14, 15, 16 e 17 só nas partes citadas.
- A afirmação sobre o NumPy (P02) é a política documentada do NumPy para `Generator` (sem garantia de mesma sequência entre versões para alguns métodos); não foi medida aqui.
