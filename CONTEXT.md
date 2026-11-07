# CONTEXT.md: os nomes e os números do TCC, num lugar só

**Para que serve.** O mesmo conceito aparecia com nomes diferentes no texto, no código, no painel e nos documentos
("estrato A", "C1", "A3", "o artefato"...). Este arquivo é a **fonte única**: o nome que se usa (o do texto do TCC),
o nome que o código e os dados guardam (que não muda, porque o experimento está congelado), e de onde vem cada número.
Quando um documento e este arquivo discordarem, vale este arquivo, e o documento se corrige (doc 21, achado A8).

**Regra geral:** o **texto do TCC 18 prevalece** (desde 05/11/2026; antes, o do TCC 17). As chaves dos dados (`estrato`, `B0`…`A3`, `validacao`,
`consistencia`, `papel`) ficam como estão; o painel, o explorador e as ferramentas **mostram** o nome do texto.

---

## 1. O projeto

| Termo | O que é |
|---|---|
| **Lastrea** | a **plataforma de qualidade de dados** (TCC 18): registra a linhagem de cada dado, da fonte à resposta de um LLM local, e o submete a portões de qualidade em cada camada; o engenheiro de dados vê no painel o que falhou, quando e onde. O nome vem de *lastrear*: sem lastro numa fonte, "Não encontrei". Até o TCC 17, "a base de conhecimento" |
| **arquitetura de referência** | o modelo que a Lastrea instancia (DSR; MARCH; SMITH, 1995): camadas + portões + linhagem, com observabilidade e governança transversais; não depende do domínio |
| **domínio de aplicação** | a corretora (fictícia): as 4 fontes, a política, os tipos de valor da V1 e o gabarito. É trocável (`dominio/corretora/LEIA-ME.md`) |
| **estudo 1** | o experimento do TCC: 106 perguntas, 5 configurações, congelado em 15/10 (tag `protocolo-congelado`); pasta `pesquisa/estudo1/` |
| **estudo 2** | o controle novo (o papel do valor, P) em perguntas novas, seladas antes da rodada; pasta `pesquisa/estudo2/`, protocolo de 24/10 |
| **a Lastrea em uso** | o chat, a API e o painel (`plataforma/`), que chamam as mesmas funções congeladas do estudo 1 e decidem igual (`testes/test_sistema.py`) |
| **organização fictícia** | a corretora é inventada; as fontes são públicas; nenhum dado de empresa |
| **TCC 15, 16, 17 e 18** | o texto impresso em 23/10 (15 páginas), a revisão de objetividade de 24/10 (23 páginas), a versão de 29/10 (25 páginas) e a de 05/11, com a Lastrea como plataforma (25 páginas, a atual; doc 24) |

## 1.1 Os conceitos do TCC 18 (doc 24, seção 2)

| Termo | O que é | O que **não** é |
|---|---|---|
| **portão de qualidade** | um ponto de controle entre duas etapas: **medida + limiar + ação** para o reprovado | não é a medida: a entropia semântica é a medida do portão C |
| **portão determinístico** | uma regra fixa: SHA-256, esquema, ids, reconciliação, V1 a V3 | — |
| **portão estatístico** | uma medida com incerteza e um limiar calibrado em dados: a consistência C (*s*(*x*) ≥ τ) | — |
| **portões da entrega** | V, C (e P, experimental): os que conferem a resposta do LLM; é a **mitigação de alucinação** | não são a plataforma inteira |
| **arquitetura medalhão** | a estrutura: onde o dado mora e quão refinado está (Landing → Serving) | não é a governança: ela a facilita |
| **linhagem** / **rastreabilidade** | o registro que liga cada dado à origem e às decisões; responde o quê (entidade), quando e onde (atividade) e por quem (agente), no modelo W3C PROV | não é um *log* |
| **observabilidade** | o estado ao longo do tempo: eventos, métricas, alertas, frescor | não é o painel (o painel a mostra) |
| **governança** | que regra vale, quem responde e até quando: política, donos, vigência, retenção, auditoria | — |
| **DataOps** | detectar → localizar → diagnosticar → sugerir → corrigir → verificar (Figura 3 do TCC 18) | não é uma ferramenta |
| **catálogo de diagnóstico** | `plataforma/diagnostico/catalogo.json`: para cada falha, a causa provável, a sugestão e a evidência | não corrige: quem corrige é o engenheiro |
| **os dois papéis da estatística** | dentro do portão (*online*: *s*(*x*), τ) e na avaliação (*offline*: IC, valor-*p*, *G*, poder) | não barra nada sozinha |
| **cobertura da linhagem**, **localização**, **detecção** | as três medidas da rastreabilidade (TCC 18, 3.5 e 4.1): 106 de 106; 24 erros localizados (15 leitura, 9 sem base, 0 busca); 9 barrados | descritivas, não confirmatórias |

## 2. Dados e camadas

| Termo | O que é | Onde |
|---|---|---|
| **fonte** | um dos 4 documentos públicos: Perguntas e Respostas IRPF 2026 (Receita), Regulamento do FGC, Regras do Tesouro Direto, Tarifas do Tesouro Direto (B3) | `pesquisa/estudo1/dados/landing/` |
| **Landing** | os arquivos como vieram, salvos em 11/10 | `landing/` |
| **Bronze** | o texto de cada fonte e o **manifesto** (URL, SHA-256, vigência, extrator) | `bronze/manifesto.jsonl` |
| **Silver** | as **unidades** de conhecimento: 112, num esquema único (uma pergunta da Receita, um artigo do FGC, uma seção do Tesouro); unidade longa vira **partes** (`TD:s06.1`, `.2`) | `silver/unidades.jsonl` |
| **Gold** | as 110 unidades publicadas, com os índices (BM25 e vetores); as outras 2 vão para a **quarentena da Gold** (`B3-TD:s04`: curta; `FGC:art11`: revogada) | `gold/` |
| **reconciliação** | silver = gold + quarentena (112 = 110 + 2): nada some sem aviso | verificações de dados |
| **Serving** | a busca e a resposta, sobre a Gold | `base.py`, `plataforma/` |
| **linhagem** | de onde veio cada dado, do arquivo salvo à decisão sobre a resposta | `plataforma/linhagem/linhagem.json` |
| **captura × vigência** | quando o arquivo foi salvo (11/10) × até quando a regra vale (a ficha da fonte) | `dominio/corretora/politica_de_dados.json` |

## 3. Pergunta e resposta

| Termo | O que é | No código ou nos dados |
|---|---|---|
| **gabarito** | as 106 perguntas, cada uma com a resposta certa conferida no original | `laboratorio/perguntas.jsonl` |
| **com resposta na base** / **sem resposta na base** | os dois grupos de perguntas: a base tem a resposta (o certo é responder) ou não tem (o certo é abster-se) | `estrato` = `A` / `C` (não muda) |
| **validação**, **teste**, **piloto** | as 32 perguntas que calibram o τ (das quais as 20 do piloto) e as 74 do teste, sorteadas uma vez antes de qualquer resultado | `laboratorio/divisao.json` |
| **tipo pedido** | percentual, valor (R$), prazo, horário, número ou sim/não | `tipo` |
| **contexto** | os trechos que vão ao modelo: as 5 **achadas** pela busca e as **vizinhas** delas, até 6.000 caracteres, rotulados T1, T2… | `base.mensagem` |
| **resposta gulosa** | a resposta com temperatura 0 (o modelo escolhe sempre o *token* mais provável): a única que pode ser entregue | `amostra = -1` |
| **amostras** | 5 respostas com temperatura 0,7, que só conferem a gulosa (a consistência) e nunca são entregues | `amostra = 0..4` |
| **citação** × **evidência** | o trecho que o modelo cita (T3) × a unidade onde o gabarito diz que a resposta está | `citacao` × `evidencias` |
| **entrega** | a resposta passou nos controles e chega ao usuário, com a fonte | `entrega` |
| **abstenção** / "Não encontrei" | a base não entrega; é correta nas perguntas sem resposta na base e indevida nas com resposta | `NAO_CONSTA` ou barrada |
| **barrada** e **valor barrado** | um controle recusou a gulosa; o valor recusado fica só no registro, para o administrador | `motivo` |
| **falha técnica** | a saída cortada ou fora do formato JSON; contada à parte | `falha` |
| **alucinação** | uma resposta entregue com valor errado (um falso positivo), inclusive numa pergunta sem resposta na base | — |
| **erro sistemático** | o modelo erra sempre do mesmo jeito (as 5 amostras repetem o erro): a consistência não o percebe | 4.3 do texto |

## 4. Os portões da entrega (até o TCC 17, "controles"; no código, `controles` virou `plataforma/portoes/entrega`)

| Nome no texto (use este) | O que confere | No código (não muda) | Antes, na tela |
|---|---|---|---|
| **V**, a validação estrutural | **V1** o formato do valor é o do tipo pedido; **V2** o trecho citado existe (integridade referencial); **V3** o valor está no trecho citado (ancoragem; não se aplica a sim/não) | `validacao` (`plataforma/portoes/entrega/validacao.py`, congelado) | C2 |
| **C**, a consistência entre amostras | *s* = fração das 5 amostras que repetem o valor da gulosa; passa se *s* ≥ τ | `consistencia` | C1 |
| **P**, o papel do valor (experimental; estudo 2) | o valor responde ao que a pergunta pede? Regras **R1** (extremo), **R2** (faixa de prazo), **R3** (assunto) | `papel` (`papel.py`, congelado) | C3 |
| **τ** (tau) | o limiar da consistência: **0,4**, calibrado só na validação (empate da F1 em 0,45 entre τ = 0,2 e 0,4; vale o maior) | `laboratorio/tau.json` | — |
| **curto-circuito** | no sistema, as amostras só rodam se a validação aprovou | `plataforma/servico/resposta/responder.py` | — |

## 5. Configurações e avaliação

| Nome no texto | O que usa | Chave nos dados (não muda) |
|---|---|---|
| **LLM** | o modelo sozinho, sem a base | `B0` |
| **RAG** | a base, sem controle | `G0` |
| **RAG+V** | a base e a validação | `G1` |
| **RAG+C** | a base e a consistência | `A1` |
| **RAG+C+V** | a base e os dois controles: **o artefato** avaliado | `A3` |

| Termo | O que é |
|---|---|
| **variante** | uma configuração exposta no seletor do chat: `base-com-controles` (RAG+C+V), `base-so-validacao` (RAG+V), `base-sem-controles` (RAG) e `base-com-papel` (**RAG+C+V+P**, experimental). O estudo 2 mede **RAG+V+P** contra RAG+V, não a variante do chat |
| **juiz** | compara o valor entregue com o gabarito, com a mesma normalização da V3 |
| **risco** | erradas ÷ entregues (= 1 − precisão) |
| **revocação** | certas ÷ perguntas com resposta na base |
| **cobertura** | entregues ÷ perguntas |
| **H₀ / H₁** (estudo 1) | H₁: o RAG+C+V erra menos que o RAG (Δ da precisão > 0) |
| **H₀′ / H₁′** (estudo 1) | H₁′: a consistência separa as respostas certas das erradas (*G* > 0) |
| **H2 do estudo 2** | o risco de RAG+V+P é menor que o de RAG+V. Diga sempre "H2 do estudo 2": no código do estudo 1, `H2_consistencia` é a H₁′ |
| **congelamento**, **selo**, **rodada única** | o SHA-256 dos arquivos que não podem mudar; a lista selada das perguntas do estudo 2 (`selo.json`); a única execução do estudo 2 |
| **conferência** | só a do gabarito (a humana, do Daniel, e a automática, `pesquisa/estudo1/conferir.py`). As 7 do exportador da linhagem, as 9 da governança e as 8 do lakehouse são **verificações de dados** |

## 6. Operação

| Termo | O que é |
|---|---|
| **consulta** e **registro de consultas** | cada pergunta feita ao chat ou à API, gravada no `plataforma/dados/consultas.sqlite` (fora do Git: tem e-mails) |
| **evento** | uma linha JSON por consulta, sem e-mail nem pergunta (`eventos.jsonl`) |
| **modo ao vivo** × **modo reprodução** | o modelo de verdade, pelo Ollama × as respostas gravadas pelo experimento, sem o Ollama (o plano B da defesa) |
| **verificação de dados**, **política**, **ficha da fonte** | as 10 verificações por camada; `dominio/corretora/politica_de_dados.json`; dono, recorte e vigência de cada fonte |
| **pseudônimo** | o e-mail trocado por um código na trilha de auditoria e nos eventos |
| **L1** / **L2** | o *lakehouse* local (tabelas Delta + DuckDB, feito) / no Databricks Free Edition (depois da defesa) |
| **recaptura diária** | baixa as 4 fontes, compara o SHA-256 e põe em quarentena o que mudou (`operacao/ferramentas/recaptura`). A quarentena dela é "pendente de reconferência", não a quarentena da Gold |
| **Selic por SQL** | a meta Selic (série 432 do Banco Central) numa tabela Delta, respondida sem o LLM (`operacao/ferramentas/selic`) |

## 7. Nomes que não usar, e por quê

| Não use | Use | Por quê |
|---|---|---|
| "estrato A", "estrato C" | com / sem resposta na base | "C" também é a consistência |
| C1, C2, C3 (controles) | C, V, P | colidiam com C1–C5 da usabilidade (doc 15, hoje U1–U5) e com a ordem dos controles |
| B0, G0, G1, A1, A3 | LLM, RAG, RAG+V, RAG+C, RAG+C+V | as chaves ficam nos dados; na tela e no texto, o nome |
| "H2" sozinho | H₁′ (estudo 1) ou "H2 do estudo 2" | são hipóteses diferentes |
| R1 e R2 para a recaptura e a Selic | "recaptura diária" e "Selic por SQL" | R1 a R3 são as regras do papel do valor |
| "o artefato" fora do texto | a Lastrea (o sistema) ou RAG+C+V (a configuração) | três sentidos: o sistema, a configuração e o `base.py` |
| "Estudo 2" para o caderno 02 | "caderno 02" | o estudo 2 é o experimento novo |
| "papel" sozinho | papel do valor; origem no contexto (achada/vizinha); perfil (administrador) | três sentidos |
| "conferência" para verificações | verificação de dados | conferência é só a do gabarito |

## 8. Números e de onde vêm

| Número | O que é | Fonte |
|---|---|---|
| 106 perguntas | 32 de validação (20 do piloto) + 74 de teste; no teste, 54 com e 20 sem resposta na base | `laboratorio/perguntas.jsonl`, `divisao.json` |
| 112 / 110 / 2 | unidades na Silver / publicadas na Gold / na quarentena | `silver/`, `gold/` |
| 742 chamadas | 106 perguntas × 7 chamadas (gulosa, 5 amostras, sem a base): 140 do piloto + 602 da rodada | `bronze/respostas.jsonl` |
| 748 linhas | as 742 + 6 de uma consulta avulsa de 12/10 (`consulta-4c3c16aae9e3`) | `bronze/respostas.jsonl` |
| **143 s** por pergunta | média das 7 chamadas, tempo de parede, nas 106 perguntas (Quadro 4): 57% na leitura do contexto, **18% (25,9 s) na conexão local** ao Ollama (no Windows, o `localhost` tenta o IPv6 antes) | `pesquisa/estudo1/tempos.py`; `pesquisa/contas/EQUACOES.md` 6.1 |
| **134 s** | o artefato (RAG+C+V) por pergunta, no experimento (gulosa + 5 amostras) | 4.3 do texto; Pareto (`EQUACOES.md` 9) |
| **86 s** | RAG+V por pergunta (só a gulosa e a validação) | 4.3 do texto |
| **113 s** | o artefato **no sistema**, com o curto-circuito (as amostras só depois da validação: 396 chamadas em vez de 636 nas 106) | doc 13, pesquisa operacional |
| "~2 min" | o que o chat avisa ao usuário: um arredondamento dos 113 a 134 s | `plataforma/` |
| risco 0,45 → 0,38 | RAG 0,453 (24 erradas em 53) → RAG+C+V 0,375 (15 em 40), no teste | `resultados_teste.json` |
| Δ = 0,078 | H₁: IC 95% de 0,002 a 0,165; *p* unilateral = 0,023: H₀ rejeitada | `resultados_teste.json`, `H1_A3_vs_G0` |
| *G* = 0,05 | H₁′: 0,046, IC 95% de −0,229 a 0,340; *p* (permutação) = 0,32: a consistência não separa | `H2_consistencia` |
| 24 erros de RAG | 14 valor de outra pergunta, 4 barrados pela V3, 3 pela V1, 2 sim/não invertidos, 1 pela V2 | `linhagem.json`, Tabela 4 |
| recall@5 = 0,98 | a evidência está entre as 5 primeiras da busca híbrida (BM25 0,98; densa 0,96) | `resultados_teste.json` |
| σ ≈ 0,36; ~314; 33% | desvio da diferença por pergunta; perguntas para poder de 80% com δ = 0,05; o poder com 74 | 3.4 do texto, Equação 7 |
| **o piloto** | o texto e a Tabela 2 usam o **doc 12, nota 4** (com a regra do juiz de 14/10: Δ = −0,06). O `resultados_piloto.json` é anterior a essa regra (Δ = 0,00) e o `linhagem.json` recalcula pelas funções de hoje: na dúvida, vale o doc 12 | doc 12, seção 4 |
| estudo 2 | 244 candidatas → 214 depois das paráfrases (155 com e 59 sem resposta na base) → o selo sorteia 88 + 32 = 120; o 2º conferente concordou em 107 de 155 (69%) nas candidatas e em 65 de 78 (83%) no gabarito do estudo 1 | `pesquisa/estudo2/` |

## 9. Relações do domínio

```
Fonte ─ingestão─► Bronze (manifesto, SHA-256) ─► Unidade (Silver) ─► Gold ou quarentena
Pergunta ─busca─► Unidades achadas (+ vizinhas) = contexto ─► Chamada ao modelo ─► Saída (gulosa ou amostra)
Saída ─cita─► Trecho do contexto        Pergunta ─evidência─► Unidade (só no gabarito)
Configuração ─liga─► Controles (V, C, P) ─► Decisão (entrega ou "Não encontrei") ─► Juiz (contra o gabarito)
```

## 10. Prefixos reservados

| Prefixo | Uso |
|---|---|
| V1–V3 | as regras da validação |
| R1–R3 | as regras do papel do valor |
| U1–U5 | os achados de usabilidade do chat (doc 15) |
| P1–P6 | os achados de usabilidade do painel (doc 15) |
| L0–L2 | os níveis do *lakehouse* (doc 19) |
| A1–A11, M1–M32, B1–B35 | os achados da revisão do projeto (doc 21), por gravidade. Não confundir com a chave `A1` (RAG+C) nos dados |
| ADR-NN | as decisões de arquitetura (lote 5) |
