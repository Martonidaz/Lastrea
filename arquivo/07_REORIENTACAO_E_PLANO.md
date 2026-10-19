# 07 — Reorientação do TCC e plano até 30/11

**Data:** 09/10/2026 · **Base:** TCC_11 (27 p., exportado hoje), revisão de 04/10, guia de execução, código de referência, docs 01–06 deste projeto.
**Texto pronto para colar:** `08_TEXTO_V12.md` · **Código:** pasta `codigo-grafo/` (autoteste passando).
**Substitui** o plano do doc 03 e o desenho experimental do doc 02, que continuam valendo só como Plano B (§8).

---

## 1. Diagnóstico: por que simplificar é obrigatório

| | Situação em 09/10 |
|---|---|
| Texto | Maduro (v11, 27 p.), mas com ~80 apontamentos abertos da revisão de 04/10, dez deles críticos e todos no desenho estatístico |
| Execução | Nenhuma. Não há corpus baixado, gabarito nem rodada do modelo. O repositório tem 2 commits |
| Gargalo do desenho atual | 150+ perguntas em 4 estratos, com reanotação; juiz NLI validado; RAGAS validado; GPU de 2 GB com driver ≥ 570 |
| Tempo disponível | ~7 semanas × 10–15 h = **70 a 100 horas** |
| Custo estimado do desenho atual + correções | **150 a 200 horas** |

O desenho atual é bom, mas não cabe no tempo que resta. A questão deixou de ser *se* simplificar e passou a ser *como* simplificar sem perder o que já foi feito.

---

## 2. As três perguntas, avaliadas pelo formulário da banca

| | P1: alucinação → CQ em engenharia de dados de fintechs no Brasil | P2: alucinação → CQ na construção de grafos para fintech | P3: solução com grafos + engenharia de dados para fintech |
|---|---|---|---|
| Mensurável? | Não. "Fintechs no Brasil" pede pesquisa de campo, sem artefato definido | **Sim**: precisão e revocação contra um gabarito | Fraca. "Como desenvolver" não traz critério de sucesso |
| Cabe em 7 semanas? | Não | **Sim**, com o código pronto | Talvez, mas como TCC novo |
| Reaproveitamento | Só a teoria de alucinação | **~50% do texto, a maior parte do núcleo teórico e do código** | ~15% (DSR e o manifesto) |
| 1.1 Relevância/atualidade | genérica | alta: RegTech, PLD/FTP, Res. CVM 245/2026 | média |
| 1.5 Metodologia | indefinida | DSR + experimento com gabarito objetivo | só DSR |
| **Veredito** | ❌ | ✅ **escolhida** | ❌ |

---

## 3. A pergunta escolhida, reformulada

> **Em que medida a mitigação de alucinações — por consistência entre múltiplas extrações e por validação estrutural — melhora a precisão de um grafo de conhecimento regulatório construído por um LLM, e a que custo de revocação?**

- **Título:** *Mitigação de alucinações como controle de qualidade na construção de grafos de conhecimento por modelos de linguagem: um pipeline de engenharia de dados para a conformidade regulatória de uma nova corretora de valores* (atualizado em 09/10, ver §4)
- **Palavras-chave:** grafos de conhecimento; engenharia de dados; qualidade de dados; fintech; alucinação em modelos de linguagem. São as suas quatro, mais específicas, com "alucinação" acrescentada, porque é o mecanismo central e o que liga o texto novo ao antigo.

### O artefato em uma figura

```
 BRONZE                     SILVER                         GOLD                          CONSUMO
 PDFs consolidados   ──►   1 registro por artigo   ──►   LLM local extrai remissões ──►  Neo4j
 + manifesto SHA-256       CQ: sequência 1..N sem         (1 gulosa + M = 5 amostras)    (MERGE
                           lacuna; notas "Redação         │                              idempotente)
                           dada pela..." viram            ├─ CQ 1: consistência ≥ τ        ▲
                           ALTERADO_POR                   ├─ CQ 2: formato, autorremissão,  │
                                                          │        ancoragem, integridade ──┘ aprovadas
                                                          └─► quarentena.csv (com o motivo)
                                                          reconciliação: aprovadas + quarentena = candidatas
```

### O que fica mais simples

| Antes (v11) | Agora (v12) |
|---|---|
| 150+ perguntas em 4 estratos, escritas à mão | remissões de ~150 artigos, **pré-anotadas por regras**: você só confere |
| Juiz NLI para agrupar respostas, que também precisava ser validado | equivalência = identificador normalizado igual. **Não há juiz** |
| RAGAS + validação do juiz com κ | sai |
| GPU de 2 GB, driver ≥ 570, Docker, CUDA | Ollama nativo no Windows, na **CPU** |
| 4 braços de RAG, com custo de geração para cada um | 6 configurações derivadas do **mesmo** log de extração, mais a de regras |
| Wilcoxon/McNemar/Fisher, dimensionamento por simulação | **um** teste confirmatório (bootstrap pareado) + um secundário que reusa `selecao.py` |
| Multiagente (LangGraph) | sai. A banca questionaria o "multiagente" de qualquer jeito (revisão, item I15) |
| AHP | sai. Os requisitos vêm das dimensões de qualidade de dados e do dever de rastreabilidade |

### Por que remissões (e não obrigações ou definições)

Remissão tem **verdade objetiva**: ou o texto remete ao art. 9º da Lei 9.613, ou não remete. Isso permite medir alucinação sem LLM-juiz, que era a melhor ideia do desenho antigo e continua de pé. Relações semânticas (quem é obrigado a quê) ficam como trabalho futuro.

A objeção previsível da banca é: *"por que não usar só regex?"*. Ela vira resultado: a configuração REGEX é a linha de base determinística. Se as regras ganharem em precisão, isso é um achado honesto. O CQ estudado aqui vale para qualquer relação extraída por LLM, e a remissão foi escolhida justamente por permitir medir esse CQ sem ambiguidade.

---

## 4. Corpus e contexto de aplicação

**Atualização de 09/10, à noite: o caso é a Lifetime.** Segundo a [Exame (20/08/2026)](https://exame.com/insight/lifetime-chega-a-r-30-bilhoes-e-vira-corretora-para-fazer-em-quatro-anos-o-que-nao-fez-em-15/p), o Banco Central autorizou a Lifetime a constituir corretora de valores própria, com até 12 meses para começar a operar, período em que ela está montando tecnologia, compliance, governança e processos. As Res. CVM 35, 30 e 50 são exatamente as obrigações que deixam de ser do intermediário e passam a ser dela. **O corpus e o código não mudam; o que muda é a justificativa, que fica muito mais forte.** O doc 08 já está reescrito com esse contexto: título, resumo, introdução, objetivos, §3.3 e a nova §4.6, "Implicações para a organização", com o roteiro de grafos e engenharia de dados.

- A pergunta de pesquisa continua sendo sobre o grafo. "Como tornar o time de tecnologia uma fintech" fica na §4.6, como proposta, porque não é mensurável até 30/11 e dependeria de dados de clientes.
- A empresa fica **anonimizada** ("assessoria de investimentos de grande porte"), e o TCC não usa dado de cliente nem informação interna. Se o gestor autorizar o nome, troque e cite a matéria (referência opcional no doc 08).
- A Res. CVM 178/2023 (assessores) fica como extensão, não entra no corpus.
- Sobre o IPO: a matéria fala da autorização para a corretora, e não encontrei menção a IPO. Além disso, quem autoriza oferta de ações é a CVM, não o Banco Central.


**Corpus (o tripé de obrigações que a nova corretora precisa implementar):**

| Norma | Tema | Fonte |
|---|---|---|
| Res. CVM 50/2021, **texto consolidado** | PLD/FTP, alterada pelas Res. CVM 179/2023 e 245/2026 | [resol050consolid.pdf](https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol050consolid.pdf) |
| Res. CVM 35/2021 | intermediação (corretoras, inclusive digitais) | página da norma no site da CVM → "texto consolidado", se houver |
| Res. CVM 30/2021 | dever de adequação (*suitability*), que inclui consultoria automatizada | idem |

- **A Lei 9.613/1998 entra como nó externo**, não como documento. O texto compilado do Planalto traz redações revogadas embutidas, que quebrariam a divisão em artigos. O `conferir_sequencia` acusaria o problema, mas resolvê-lo custa horas.
- **Evite a Res. CVM 88/2022 (crowdfunding).** A CVM está revisando a norma em 2026: a consulta pública propõe revogá-la por inteiro e substituí-la. Ela pode deixar de valer no meio do seu TCC.
- **Bônus da Res. CVM 245/2026 (julho):** as notas "Redação dada pela…" do texto consolidado viram arestas `ALTERADO_POR`. Isso dá à seção de resultados uma análise de impacto real e de três meses atrás.

Confirme a vigência de cada norma no dia do download. Ela vai no manifesto.

---

## 5. Plano até 30/11

Ritmo: 10–15 h por semana. Feriados que dão fôlego: **12/10 (seg)**, **02/11 (seg)** e **20/11 (sex)**.

| Quando | Trilho técnico | Texto | Entregável verificável |
|---|---|---|---|
| **10–12/10** (feriado) | **Piloto**: Ollama, Res. CVM 50, `silver`, `regex`, `extrair --limite 15`, anotar 15 artigos, `avaliar --conjunto piloto` | — | tabela do piloto com G0 × A3 |
| 13–18/10 | e-mail/reunião com o orientador · perguntar ao gestor se o TCC pode citar a empresa e mencionar a migração para o lakehouse · 3 normas no bronze · silver com CQ ok | colar no .docx: título, 1.1–1.5 (doc 08) | aprovação + `dispositivos.jsonl` íntegro |
| 19–25/10 | **gabarito**: conferir todos os artigos (~150; se passar disso, amostra estratificada de 100) · `avaliar.py dividir` | 2.2 e 2.4 (doc 08) | gabarito `==` completo + `divisao.json` |
| 26/10–01/11 | `extrair` completo (à noite) · `calibrar` · congelar (commit + tag) | seção 3 inteira | `tau.json` + tag `protocolo-congelado` |
| 02–08/11 | `avaliar --conjunto teste` (**uma vez**) · `grafo` · Neo4j + 3 consultas · figura | 4.1 a 4.3 com números | `resultados_teste.md` + figura + prints do Neo4j |
| 09–15/11 | — | 4.4–4.7 (inclui a §4.6, Implicações para a organização), ajustes em 2.1/2.3/2.5, seção 5, resumo e *abstract* | texto completo |
| 16–22/11 | — | referências (ABNT), formatação · **enviar ao orientador até qua 18/11** | PDF enviado |
| 23–29/11 | correções do orientador | slides + 3 ensaios cronometrados | apresentação pronta |
| 30/11 | — | — | entrega |

### Portões

> **🚦 0 (12/10), piloto.** JSON válido em ≥ 95% das chamadas · ≤ 3 min por artigo · **G0 com precisão < 0,95** (o modelo precisa alucinar, senão não há o que medir; se não alucinar, troque para `qwen2.5:1.5b`) · silver sem lacuna.
>
> **🚦 1 (16/10), orientador.** Aprovou → siga. Não aprovou → Plano B (§8).
>
> **🚦 2 (25/10), gabarito.** ≥ 100 artigos conferidos. Se forem menos de 80, o escopo passa a ser o que foi conferido, e o plano segue sem esperar.
>
> **🚦 3 (01/11), congelamento.** Extração completa, falhas técnicas < 5%, τ gravado, tag criada. Nada de prompt, modelo, M ou τ muda depois disso.
>
> **🚦 4 (18/11), texto.** PDF completo com o orientador, com no mínimo 7 dias de antecedência.

---

## 6. Se o cronograma escorregar

**Corte nesta ordem:** (1) segundo anotador, que vira limitação declarada; (2) discussão aprofundada da REGEX (ela continua como pré-anotação); (3) grafo do corpus inteiro no Neo4j (fica só o dos artigos do gabarito); (4) a terceira norma; (5) M de 5 para 3.

**Nunca corte:** a separação validação/teste · o gabarito conferido · H1 e H2 · a quarentena com reconciliação.

---

## 7. Mapa de reaproveitamento v11 → v12

| v11 | v12 | Reaproveita |
|---|---|---|
| Título, resumo, *abstract* | novos (doc 08) | — |
| 1 Introdução | P1 e o parágrafo da metacognição ficam; os demais são reescritos (doc 08) | ~35% |
| 1.1–1.6 | reescritos (doc 08) | ~20% |
| 2.1 LLMs e alucinação | **fica**, com as correções F1–F5, F9, G16 e D1 | ~90% |
| 2.2 RAG | vira **2.2 Grafos de conhecimento** (novo; aproveita o parágrafo final sobre remissões e o GraphRAG dos TCC 7–9) | ~15% |
| 2.3 Entropia semântica | **fica** (Eq. 2 e 3) + especialização para extração estruturada; Eq. 4 sai | ~70% |
| 2.4 Multiagentes | sai → **2.4 Engenharia e qualidade de dados** (novo) | 0% |
| 2.5 Predição seletiva | **fica** (Eq. 5–7, agora com u = 1 − s) + P/R/F1 + bootstrap; RAGAS sai | ~60% |
| 3.1 DSR | fica, com as correções G13 e F17 | ~85% |
| 3.2 Elicitação + AHP | vira tabela de requisitos (qualidade de dados + rastreabilidade) | ~20% |
| 3.3 Corpus e avaliação | o corpus fica (manifesto, SHA-256); o conjunto de avaliação vira gabarito de remissões | ~50% |
| 3.4 Infraestrutura | encurta: Ollama local, CPU | ~30% |
| 3.5 Desenho experimental | novo | ~15% |
| 4 Resultados | molde novo com [VALOR] + §4.6, Implicações para a organização (texto pronto) | — |
| 5 Considerações | estrutura e duas limitações ficam; contribuições e trabalhos futuros mudam | ~50% |

**Da revisão de 04/10, continuam valendo** (o doc 08 já incorpora as correções): F1–F5, F8, F9, F14, F17 · I3, I6, I7, I12, I16, I18 · D1, D2 (parcial), D3 (Kuhn, Geifman, Efron), D4 · E1 · G13–G16, G18, G20–G26.

**Morrem com a reorientação:** C1–C10 · I1, I2, I4, I5, I8–I11, I13–I15, I17 · F6, F7, F10–F13, F15, F16 · E4 · G1–G12, G17, G19, G27, G28. São cerca de 45 itens que você não precisa mais corrigir.

---

## 8. Plano B: se o orientador não aprovar

Mantenha o tema e corte o desenho para o que cabe:

- **Braços:** só B2 e B3 (B0 e B1 saem, ou viram uma frase).
- **Conjunto:** 80 perguntas, nos estratos A (40), C (25) e D (15). B sai.
- **Agrupamento:** pelas respostas que citam o mesmo dispositivo normalizado (`dispositivo.py`), sem juiz NLI. É a mesma ideia de equivalência por identificador do v12.
- **Saem:** RAGAS, AHP, LangGraph (vira uma função Python) e GPU (CPU).
- **Teste:** permutação sobre G (já implementada em `selecao.py`), como na proposta consolidada da revisão de 04/10.

O código de `codigo-referencia/` cobre esse caminho, e boa parte das correções C1–C10 já tem texto pronto na revisão de 04/10.

---

## 9. Mensagem ao orientador (envie depois do piloto, com os números)

> **Assunto:** TCC — proposta de ajuste no tema, com piloto
>
> Prof. Bruno, boa noite.
>
> Revendo o cronograma até a entrega em novembro, concluí que o desenho experimental atual (RAG multiagente com quatro configurações, conjunto de mais de 150 perguntas, juiz automático e RAGAS) não cabe no prazo com a qualidade que eu gostaria. Proponho um ajuste que mantém o núcleo teórico do trabalho (alucinação em LLMs, consistência entre amostras derivada da entropia semântica e avaliação por predição seletiva) e troca o artefato:
>
> - antes: um sistema RAG que responde perguntas sobre normativos e se abstém quando há incerteza;
> - agora: um pipeline de engenharia de dados que constrói, com um LLM local, o grafo de remissões entre os normativos da CVM que uma nova corretora precisa implementar (intermediação, suitability e PLD/FTP), com controle de qualidade em duas camadas (consistência entre amostras e validação estrutural, incluindo integridade referencial) e quarentena das arestas reprovadas.
>
> Pergunta de pesquisa: "Em que medida a mitigação de alucinações, por consistência entre múltiplas extrações e por validação estrutural, melhora a precisão de um grafo de conhecimento regulatório construído por um LLM, e a que custo de revocação?"
>
> Acredito que o ajuste fortalece o trabalho por três motivos: o gabarito passa a ser objetivo (a remissão está ou não está no texto), sem depender de juiz automático; o "grafo de normativos", hoje citado como trabalho futuro, torna-se o objeto da pesquisa; e o tema se conecta diretamente ao momento da empresa em que trabalho, que está se estruturando como corretora e precisa organizar tecnologia, dados e conformidade.
>
> Fiz um piloto neste feriado com a Resolução CVM nº 50: em [N] artigos, a extração sem controle teve precisão de [X] e, com os dois controles, de [Y], com perda de revocação de [Z]. O código já está pronto e testado.
>
> O senhor aprova o ajuste? Há algum procedimento formal para alterar o título? Posso apresentar a proposta numa reunião curta nesta semana.
>
> Copio o Prof. Benedito, coorientador.
>
> Atenciosamente,
> Daniel Marton Barbosa

---

## 10. Perguntas de verificação (responda antes de abrir a resposta)

1. Por que a precisão de A3 contra G0 é a hipótese confirmatória, e não a de A3 contra A0?
2. Uma aresta aparece em 5 de 5 amostras e mesmo assim está errada. Qual camada de CQ ainda pode barrá-la, e qual nunca vai barrar?
3. Por que o bootstrap reamostra **artigos**, e não arestas?
4. Você ajustou o prompt depois de ver três artigos do conjunto de teste. O que aconteceu com o experimento?

<details><summary>Respostas</summary>

1. G0 é o que se faz na prática: uma extração, sem controle. A pergunta de pesquisa é se o CQ melhora o grafo em relação a esse ponto de partida. A0 é uma construção intermediária (a união das amostras) que ninguém publicaria; ela serve de conjunto de candidatas e para a ablação.
2. A consistência nunca vai barrá-la, porque o modelo é consistentemente errado (a limitação central herdada da entropia semântica). A validação estrutural pode barrá-la se o artigo citado não existir ou se o número não aparecer no texto. Se ela passar nas duas, vai para a taxonomia como "publicada mesmo errada". Esse é o material da Discussão.
3. Arestas do mesmo artigo não são independentes: um artigo difícil gera várias alucinações juntas. Reamostrar arestas soltas finge ter mais informação do que existe e produz intervalos estreitos demais. Reamostrar o artigo inteiro preserva essa dependência.
4. O conjunto de teste deixou de ser teste. O prompt passou a ser escolhido com informação dele, e o resultado fica otimista de forma que não se consegue medir. A saída honesta é declarar a reexecução e o motivo, ou separar novos artigos para teste.

</details>
