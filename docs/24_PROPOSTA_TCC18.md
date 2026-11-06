# 24 — Proposta do TCC 18: a Lastrea como plataforma de qualidade de dados e rastreabilidade

**Data:** 05/11/2026 · **Pedido do Daniel (13h41)**, depois de conversar com o orientador: o título sugere que a
Lastrea é uma base de conhecimento, mas ela é uma solução de software de qualidade de dados com foco em linhagem e
rastreabilidade, para o engenheiro de dados. A mitigação de alucinação é uma das etapas de controle de qualidade,
como o medalhão; a corretora é só o domínio de aplicação. Mais figuras e tabelas, menos texto.

**Situação: aprovada e aplicada em 05/11/2026** (22h03: "Está tudo aprovado"). O TCC 18 está no ramo `tcc16-objetividade` (commit `3ef8de9`); a reorganização, no ramo `tcc18-plataforma`, feita antes da rodada do estudo 2 a pedido do Daniel, e por isso num ramo próprio: o estudo 2 roda no `tcc16-objetividade` (seção 11.1). O desenho foi aprovado no chat em 05/11 (as decisões estão na seção 0). Este documento é a
especificação escrita, para a revisão do Daniel. **Nada muda no texto nem nas pastas antes de o Daniel aprovar este
documento.** Depois da aprovação vêm o plano de execução e o TCC 18 em lotes, cada lote no formato antes → depois.

---

## 0. As decisões de 05/11

| # | Decisão | Escolha do Daniel | Por quê |
|---|---|---|---|
| D1 | O que a Lastrea é | **plataforma** | um sistema em funcionamento que oferece serviços (camadas, portões, linhagem, observabilidade, governança) a usuários por interfaces (painel, API, chat); seção 2.1 |
| D2 | O título | **Lastrea: Plataforma de Qualidade de Dados com Rastreabilidade da Fonte à Resposta de um Modelo de Linguagem** | diz o que ela é (plataforma), o foco (qualidade e rastreabilidade) e o alcance medido (até a resposta do LLM) |
| D3 | O estudo 2 | **em paralelo** | o Daniel confere, sela e roda; a seção 4.3 entra se couber nas 25 páginas (seção 10) |
| D4 | As pastas | **mover**, com o script **preparado e testado agora** e **executado logo depois da avaliação do estudo 2** (data-limite: 10/11) | o `avaliar2.py` congelado só roda nos caminhos de hoje (seção 11.1) |
| D5 | O desenho | aprovado, **com dois acréscimos**: (a) **sugestões** para os erros que a plataforma detecta, abrindo espaço para uma IA própria de diagnóstico no futuro; (b) **arquitetura de dados e DataOps**, se fizerem sentido para a pesquisa | (a) seção 3; (b) fazem sentido, e a seção 2.3 diz onde cada um entra |

## 1. O que muda, numa frase

**Antes (TCC 17):** a Lastrea é uma base de conhecimento das regras de uma corretora, com controles que mitigam a
alucinação do LLM.

**Depois (TCC 18):** a Lastrea é uma **plataforma de qualidade de dados** que registra a linhagem de cada dado, da
fonte à resposta, e o submete a **portões de qualidade** em cada camada. Com isso, o engenheiro de dados localiza o
que perdeu qualidade, quando e em que etapa. A base de conhecimento da corretora é **uma instanciação** da
plataforma, e os controles de alucinação são **uma família de portões**: a da última etapa, que confere o dado
gerado pelo LLM.

## 2. O modelo conceitual

Esta seção é a **fonte única** dos termos. Quando aprovada, ela vai para o `CONTEXT.md`, o `COMECE_AQUI.md`, o
glossário e a seção 2 do texto.

### 2.1 Por que "plataforma", e não framework, ecossistema ou ambiente

| Termo | O que significa | Serve para a Lastrea? |
|---|---|---|
| **Plataforma** | um sistema em funcionamento que oferece serviços a usuários por interfaces. Outros sistemas e pessoas a usam sem reescrevê-la | **sim**: serviços (ingestão, camadas, portões, linhagem, observabilidade, governança), usuários (o engenheiro de dados, quem pergunta), interfaces (painel, API, chat). É o nome que o mercado dá ao que ela faz (DataHub, Unity Catalog; seção 8) |
| *Framework* | código reutilizável que o usuário **estende com o próprio código**: o *framework* chama o código do usuário, e não o contrário (inversão de controle) | em parte: os conectores por formato, os portões (`contratos.py`) e a política são pontos de extensão. Mas afirmar "*framework*" pede mostrar o reúso num segundo domínio, o que fica para depois (seção 12) |
| Ecossistema | um conjunto de produtos e atores que dependem uns dos outros | não: é vago, e a banca pergunta "qual é o artefato?" |
| Ambiente | onde algo roda | não: não diz o que o artefato faz |

### 2.2 A plataforma, a arquitetura de referência e o domínio

Pela *Design Science Research*, um artefato pode ser um **construto** (um vocabulário), um **modelo** (como as peças
se relacionam), um **método** (como fazer) ou uma **instanciação** (o sistema funcionando) (MARCH; SMITH, 1995 — a
conferir na fonte). O TCC 18 entrega dois:

| Artefato | Tipo na DSR | O que é | Depende do domínio? |
|---|---|---|---|
| a **arquitetura de referência** | modelo | camadas do medalhão + portões de qualidade entre elas + linhagem de ponta a ponta + observabilidade e governança transversais | **não** |
| a **Lastrea** | instanciação | a plataforma que implementa a arquitetura, com o painel do engenheiro de dados | **não** no núcleo; **sim** nos pontos de extensão (tabela abaixo) |
| a **corretora** (fictícia) | domínio de aplicação | as 4 fontes públicas, a política das fontes e o gabarito de 106 perguntas | é o domínio |

**O que muda ao trocar de domínio** (o argumento de que a plataforma serve a outros cenários; vira um quadro na 3.2):

| Ponto de extensão | Na corretora | Em outro domínio (exemplo: o dicionário de dados de um *data lake*) |
|---|---|---|
| fontes e conectores | 4 fontes; conectores para perguntas numeradas, artigos e HTML | as páginas do dicionário; um conector novo |
| política de dados | dono, recorte e vigência de cada fonte; retenção de 180 dias | a mesma estrutura, com outros donos e prazos |
| tipos de valor da V1 | percentual, reais, prazo, horário, número, sim ou não | os tipos do novo domínio (tipo de coluna, nome de tabela...) |
| gabarito | 106 perguntas conferidas nos originais | um gabarito novo, escrito por quem conhece o domínio |
| o que **não** muda | camadas, portões de dados, V2 e V3, consistência, linhagem, observabilidade, governança, painel | — |

**Limite, para dizer à banca:** a generalidade é **argumentada pelo projeto** (os pontos de extensão), e **não
demonstrada** num segundo domínio. Isso entra nas limitações e nos trabalhos futuros.

### 2.3 Os conceitos e a pergunta que cada um responde

| Conceito | A pergunta que responde | Na Lastrea | O que ele **não** é |
|---|---|---|---|
| **Arquitetura de dados** (o medalhão) | onde o dado mora e quão refinado ele está? | Landing → Bronze → Silver → Gold → Serving | não é a governança: ele a **facilita**, porque cada camada tem um contrato e cada transição é o lugar natural de um portão |
| **Tratamento** | como o dado passa de uma camada à seguinte? | os extratores, a divisão em unidades, a marca de revogado, os índices | — |
| **Portão de qualidade** | o que precisa ser verdade para o dado passar? | **medida + limiar + ação** (seção 2.4), em cada transição | não é a medida: a entropia semântica é a medida de um dos portões |
| **Linhagem** (rastreabilidade) | de onde o dado veio, quando, por onde passou e quem decidiu? | `linhagem.json` (o experimento) e o registro das consultas (o uso) | não é um *log*: o *log* conta eventos; a linhagem liga cada dado aos dados e às decisões de que ele depende |
| **Observabilidade** | o que está acontecendo agora, e o que mudou? | eventos, métricas no formato do Prometheus, alertas, frescor das fontes | não é o painel: o painel é onde ela aparece |
| **Governança** | que regra vale, quem responde por ela e por quanto tempo? | a política versionada, a ficha das fontes, a LGPD, a retenção, a auditoria, o acesso | — |
| **DataOps** | como a plataforma é operada e melhorada continuamente? | as verificações automáticas (`verificar.py`), o congelamento por SHA-256, a recaptura diária, os alertas e o ciclo da seção 2.8 | não é uma ferramenta: é a prática de automatizar, monitorar e corrigir as entregas de dados (REIS; HOUSLEY, 2022) |
| **Diagnóstico e sugestão** (novo, seção 3) | o que provavelmente causou a falha, e o que fazer? | um catálogo de regras: falha → causa provável → sugestão → evidência na linhagem | não corrige sozinho: sugere, e quem decide é o engenheiro |

**Onde entram a arquitetura de dados e o DataOps no TCC (o acréscimo D5b).** Os dois já são correntes do ciclo de
vida de Reis e Housley (2022), citado na 2.4 do TCC 17. No TCC 18:
- a **arquitetura de dados** é a contribuição do tipo modelo: a arquitetura de referência da seção 2.2;
- o **DataOps** é como a plataforma opera ao longo do tempo: detectar, localizar, diagnosticar, sugerir, corrigir
  e verificar de novo (seção 2.8).

Os dois ficam na seção 2.2 do texto (o ciclo de vida) e na 3.2 (a plataforma).

### 2.4 O portão de qualidade: medida + limiar + ação

Um portão de qualidade (*quality gate*) tem três partes:
- a **medida**: o que se calcula sobre o dado;
- o **limiar**: o valor que separa aprovado de reprovado;
- a **ação**: o que acontece com o reprovado (quarentena, abstenção, alerta).

O exemplo do portão C, nos três níveis:

| Nível | No portão C |
|---|---|
| o conceito | a entropia semântica (FARQUHAR et al., 2024): a incerteza do modelo sobre o **significado** das respostas |
| a medida que a Lastrea calcula | *s*(*x*), a fração das 5 amostras que repetem o valor da resposta gulosa (Equação 4) |
| o limiar | τ = 0,4, calibrado na validação (ao menos 2 das 5 amostras) |
| a ação | se *s*(*x*) < τ, a resposta não é entregue: "Não encontrei", com o motivo no registro |

Os portões têm duas **naturezas**:
- **determinísticos:** uma regra que dá sempre o mesmo resultado para o mesmo dado (o SHA-256, o esquema, a V1 a V3);
- **estatísticos:** uma medida com incerteza e um limiar calibrado em dados (a consistência C).

### 2.5 Os dois papéis da estatística

| Papel | Quando | O que faz | No TCC |
|---|---|---|---|
| **dentro do portão** (*online*) | a cada pergunta | mede e decide | *s*(*x*); o τ calibrado na validação |
| **na avaliação** (*offline*) | uma vez, depois | mede se o portão funciona e com que certeza | precisão, risco, revocação; IC por *bootstrap*; valor-*p*; *G*; o poder (Equação 7) |

A estatística não barra nada sozinha. Dentro do portão, ela mede e calibra; na avaliação, ela mede e diz com que
certeza.

### 2.6 A taxonomia dos portões da Lastrea

Por **transição** (onde ficam) e por **natureza** (como decidem). Todos já existem; nenhum é novo.

| Transição | Portão | Natureza | Ação no reprovado | Onde está no código hoje |
|---|---|---|---|---|
| Landing → Bronze | o SHA-256 de cada original é o do manifesto | determinístico | falha crítica no painel | `governanca.verificacoes` |
| Bronze | o manifesto tem fonte, URL, hash, vigência e extrator | determinístico | falha crítica | `governanca.verificacoes` |
| Bronze → Silver | esquema único (9 campos); ids únicos; proveniência (cada unidade aponta para o SHA-256 da fonte) | determinístico | falha crítica | `governanca.verificacoes` |
| Silver → Gold | revogada ou curta vai para a quarentena, com o motivo | determinístico | quarentena (2 de 112) | `experimento/base.py` (congelado) |
| Gold | reconciliação (silver = gold + quarentena: 112 = 110 + 2); hash dos ids; um vetor de norma 1 por unidade | determinístico | falha crítica | `governanca.verificacoes` |
| Serving → usuário | **V1** formato; **V2** integridade referencial; **V3** ancoragem | determinístico | "Não encontrei", com o motivo | `sistema/controles/validacao.py` |
| Serving → usuário | **C** consistência entre amostras | **estatístico** | "Não encontrei", com o motivo | `sistema/controles/consistencia.py` |
| Serving → usuário | **P** papel do valor (R1 a R3; experimental, estudo 2) | determinístico | "Não encontrei", com o motivo | `sistema/controles/papel.py` |
| Registro | toda citação entregue aponta para uma unidade publicada | determinístico | falha crítica | `governanca.verificacoes` |

**A mitigação de alucinação** são as três linhas "Serving → usuário": a família de portões aplicada ao dado gerado
pelo LLM, que entra na Bronze como dado não confiável (ADR 0002).

### 2.7 O quê, quando, onde: a linhagem no modelo W3C PROV

O W3C PROV descreve a proveniência com três tipos de nó (W3C, 2013 — a conferir na fonte):
- a **entidade** (o dado);
- a **atividade** (o que o produziu);
- o **agente** (quem responde pela atividade).

Na Lastrea, cada pergunta do engenheiro tem um campo que a responde:

| A pergunta do engenheiro | No PROV | Na Lastrea (campos que já existem) |
|---|---|---|
| **o quê** perdeu qualidade? | entidade | a fonte (`sha256`), a unidade (`id`, como `RFB-IRPF:q734`), o trecho (`T1`…`T5`), a resposta (`valor`, `citacao`) |
| **quando**? | tempo da atividade | o tempo de transação (a captura em 11/10, a `ordem_no_registro` de cada chamada) e o de validade (`vigencia_conferida_em`) |
| **onde** (em que etapa)? | atividade | a camada e o portão: `validacao.V1/V2/V3`, `consistencia.s`, `decisao.motivo`; a posição da evidência em cada busca (`pos_bm25`, `pos_densa`, `pos_hibrida`) |
| **por quem**? | agente | o extrator (no manifesto), o modelo e a semente de cada chamada, o conferente do gabarito |

Conferido em 05/11 no `ferramentas/linhagem/linhagem.json`: as 106 perguntas têm as 7 chamadas cada uma (742), com
a temperatura, a semente e a ordem. Cada erro de RAG no teste tem o tipo e a posição da evidência.

### 2.8 O ciclo de DataOps da plataforma (vira figura)

```
 detectar ──► localizar ──► diagnosticar ──► sugerir ──► corrigir ──► verificar de novo
 (portões,     (linhagem:     (catálogo:       (o que       (o engenheiro;   (os mesmos portões
  alertas)      o quê,         causa            fazer)       nunca a IA        e as verificações)
                quando,        provável)                     sozinha)               │
                onde)                                                               └──► volta a detectar
```

Hoje, a Lastrea faz **detectar**, **localizar** e **verificar**. O **diagnóstico** e a **sugestão** são o acréscimo
da seção 3. A **correção** é sempre do engenheiro.

## 3. O acréscimo de 05/11: diagnóstico e sugestão de correção

**O pedido:** "opções de sugestões para os possíveis erros que possam ocorrer com os dados, de forma a abrir espaço
para que a plataforma possua futuramente uma IA própria para diagnosticar e sugerir melhorias na qualidade,
rastreabilidade e linhagem dos dados".

### 3.1 Agora: um catálogo de regras, determinístico e testável

O catálogo é um arquivo, como a política de dados. Cada falha que a Lastrea já detecta ganha quatro campos:
- **onde** ela nasce;
- a **causa provável**;
- a **sugestão** de correção;
- a **evidência** na linhagem que o engenheiro deve olhar.

| Falha (o código que já existe) | Onde | Causa provável | Sugestão | Evidência na linhagem |
|---|---|---|---|---|
| SHA-256 da landing diferente do manifesto | Landing | o original foi trocado ou corrompido depois da ingestão | recapturar a fonte; se mudou de verdade, nova versão e reconferência das unidades afetadas | `manifesto.sha256` × o arquivo |
| manifesto incompleto | Bronze | uma ingestão sem procedência | refazer a ingestão pelo extrator registrado | a linha da fonte no manifesto |
| unidade fora do esquema / id repetido | Silver | o extrator mudou ou esqueceu um campo | corrigir o conector da fonte e reprocessar a Silver | o id e a fonte da unidade |
| unidade de outra versão da fonte | Silver | a Silver não foi refeita depois da recaptura | reprocessar a Silver a partir da versão do manifesto | `_fonte_sha256` × `manifesto.sha256` |
| reconciliação não fecha | Gold | uma unidade se perdeu ou se duplicou na publicação | republicar a Gold e listar a diferença de ids | silver − (gold ∪ quarentena) |
| quarentena sem motivo | Gold | regra de retenção sem registro | registrar o motivo na regra | a unidade retida |
| `formato` (V1) | Serving | o modelo respondeu sem o tipo pedido (por exemplo, um número sem "R$") | conferir o tipo pedido da pergunta; se recorrente, ajustar a instrução | a gulosa, o tipo pedido |
| `citacao_inexistente` (V2) | Serving | o modelo citou um trecho que não estava no contexto | conferir o contexto montado; é sinal de alucinação de citação | o rótulo citado × os rótulos do contexto |
| `sem_ancoragem` (V3) | Serving | o valor não está no trecho citado: citou o trecho vizinho ou inventou | conferir se a evidência estava no contexto (busca) ou não (base) | `valores_no_citado`, a posição da evidência |
| consistência abaixo de τ (C) | Serving | o modelo está incerto: as amostras divergem | tratar como pergunta difícil; candidata ao gabarito | as 5 amostras e o *s* |
| papel do valor (P: R1 a R3) | Serving | o valor está no trecho, mas responde a outra pergunta (resposta mal fundamentada) | conferir a frase da fonte; candidata a regra de papel nova | a regra e a frase |
| `nao_consta` com resposta na base | Serving | a busca não trouxe a evidência, ou o modelo não a leu | olhar a posição da evidência nas buscas: fora dos 5 primeiros = busca; dentro = leitura | `pos_hibrida` da evidência |
| `falha_tecnica` | Serving | saída cortada ou fora do JSON | conferir o modelo e o tamanho do contexto | o conteúdo cru da chamada |
| fonte vencida ou a vencer | Governança | a vigência não foi reconferida no prazo da política | reconferir a fonte no site e registrar a data | a ficha da fonte |
| "Não encontrei" acima de 60% nas últimas 20 | Observabilidade | as perguntas saíram do que a base cobre | olhar as perguntas barradas: falta fonte ou falta portão? | os motivos das últimas 20 |

**No código** (depois da reorganização, seção 11):
- o catálogo fica em `plataforma/diagnostico/catalogo.json`;
- a função `sugerir(falha, rastro)` devolve os quatro campos;
- o painel mostra a sugestão no passo a passo de cada consulta e em cada alerta.

**Como se testa:** teste antes do código. Toda falha que a plataforma detecta tem uma entrada no catálogo, e nenhuma
entrada fica órfã.

**No texto:** uma coluna "sugestão" na matriz de detecção (seção 7) e uma frase na 3.2. O catálogo é **projeto, não
resultado**: as sugestões não foram avaliadas, e o texto diz isso.

### 3.2 Depois: a IA de diagnóstico, como trabalho futuro (seção 5 do texto)

Uma IA própria leria a linhagem e o catálogo e proporia diagnósticos para falhas que o catálogo não cobre. O
princípio do TCC vale para ela também: **a saída dela é um dado não confiável**. Por isso:
- ela passa por portões, assim como a resposta do LLM. Por exemplo, toda evidência que ela citar precisa existir na
  linhagem (a V2 aplicada ao diagnóstico);
- ela **sugere, e não corrige**: quem aplica a correção é o engenheiro, e a correção passa pelas mesmas
  verificações.

Isso fecha o argumento do trabalho: a plataforma confere tanto o LLM que responde quanto o LLM que diagnostica.

## 4. O TCC 18: título, pergunta, objetivos e hipóteses

### 4.1 Título

**Antes:** Lastrea: Base de Conhecimento com Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de
Linguagem

**Depois:** Lastrea: Plataforma de Qualidade de Dados com Rastreabilidade da Fonte à Resposta de um Modelo de
Linguagem

### 4.2 Pergunta de pesquisa

**Antes:** "em que medida a mitigação de alucinações, por consistência entre múltiplas respostas e por validação
estrutural, reduz o risco de respostas incorretas de uma base de conhecimento consultada por um LLM local, e a que
custo de revocação?"

**Depois (proposta):** "Como uma plataforma de qualidade de dados com linhagem de ponta a ponta permite ao
engenheiro de dados localizar o que, quando e em que etapa a qualidade se perdeu, e em que medida os seus portões de
qualidade reduzem o risco de entregar uma resposta errada gerada por um LLM, e a que custo de revocação?"

### 4.3 Objetivos

**Geral, depois:** projetar, implementar e avaliar uma plataforma de qualidade de dados que registre a linhagem de
cada dado, da fonte à resposta de um LLM, e o submeta a portões de qualidade em cada camada.

**Específicos, depois** (a, b e d do TCC 17 se mantêm, reescritos; c se desdobra; e é novo):
- a) definir a arquitetura de referência: camadas, portões, linhagem, observabilidade e governança, e os pontos de
  extensão para outros domínios;
- b) instanciá-la num domínio: quatro fontes públicas de uma corretora fictícia, com proveniência registrada, e um
  gabarito de perguntas de resposta curta conferido nos originais;
- c) implementar os portões das camadas e os da entrega (validação estrutural e consistência entre amostras), com
  abstenção e o motivo registrado;
- d) avaliar a eficácia dos portões da entrega: risco, revocação e poder discriminativo da consistência, contra
  configurações que isolam cada portão (a avaliação congelada do TCC 17);
- e) avaliar a rastreabilidade: se a linhagem permite localizar cada falha (o quê, quando, onde) e que portão a
  detecta (seção 7).

### 4.4 Hipóteses

- **H₁ e H₁′ não mudam** (o texto delas também não): são o resultado confirmatório congelado e passam a avaliar os
  portões da entrega.
- **H2 do estudo 2:** entra na 4.3 só se a rodada terminar a tempo e a seção couber (seção 10).
- **A rastreabilidade não tem hipótese:** a análise é feita depois do teste, sobre dados congelados, e por isso é
  **descritiva**. Uma hipótese formulada depois de ver os dados não é confirmatória, e o texto diz isso.

### 4.5 Resumo e palavras-chave

O Resumo é reescrito no lote 1 (seção 12), nos mesmos 5 movimentos e com no máximo 5 números:
1. o problema: o engenheiro não sabe onde a qualidade se perdeu, e o LLM é uma fonte não confiável;
2. a abordagem: a plataforma, com camadas, portões e linhagem;
3. a instanciação: a corretora;
4. os resultados: a rastreabilidade e os portões da entrega;
5. a conclusão.

**Palavras-chave, depois:** Qualidade de dados. Linhagem de dados. Engenharia de dados. DataOps. Modelos de
linguagem.

## 5. A estrutura, seção a seção

| TCC 17 | TCC 18 | O que entra | O que sai ou encolhe |
|---|---|---|---|
| 1. Introdução | **1. Introdução** | o problema do engenheiro de dados; o LLM como componente não confiável do *pipeline*; a corretora como domínio | o exemplo do Morgan Stanley e da Cerebras sai da abertura (vai para a 2.7) |
| 1.1 Pergunta | 1.1 Pergunta, objetivos e hipóteses | seção 4 deste documento | — |
| 2.4 Engenharia e qualidade | **2.1 Qualidade de dados e portões de qualidade** | dimensões, restrições declarativas, quarentena, reconciliação; portão = medida + limiar + ação; as duas naturezas | — |
| (parte da 2.4) | **2.2 Arquitetura de dados e DataOps** | o ciclo de vida, o medalhão (Quadro 1), o DataOps | — |
| — | **2.3 Linhagem, observabilidade e governança** | PROV (o quê, quando, onde), observabilidade, governança | — |
| 2.1 e 2.2 | **2.4 O LLM como fonte de dados não confiável** | alucinação, RAG, busca híbrida e RRF, em menos texto | Prim e Dijkstra; parte da descrição da gulosa |
| 2.3 | **2.5 Consistência e entropia semântica como portão estatístico** | as Equações 2 a 4 | — |
| 2.5 | 2.6 Métricas de avaliação | sem mudança de conteúdo | — |
| 2.6 Bases de mercado | **2.7 Trabalhos relacionados** | plataformas de qualidade e linhagem (seção 8) | as bases de conhecimento encolhem para uma linha |
| 3.1 | 3.1 Delineamento e requisitos | os requisitos viram o quê, quando, onde; os dois artefatos da DSR | — |
| 3.2 | **3.2 A plataforma Lastrea** | o mapa (Figura nova), a taxonomia dos portões (Quadro), os pontos de extensão (Quadro), o diagnóstico | o parágrafo da Selic e da recaptura encolhe para uma frase |
| 3.1 (corpus) | **3.3 A instanciação no domínio** | o corpus e o gabarito (Tabela 1) | — |
| 3.3 | 3.4 Ambiente e reprodutibilidade | o Quadro 4 | o parágrafo de Amdahl e da GPU vira 2 linhas do quadro e 3 frases |
| 3.4 | **3.5 Desenho das avaliações** | a rastreabilidade (descritiva) e os portões da entrega (confirmatória, congelada) | — |
| 4.1 e 4.2 | **4.1 Rastreabilidade** (nova) | a cobertura da linhagem, a localização das falhas e a matriz de detecção (seção 7) | — |
| 4.1 Piloto, 4.2 Teste | **4.2 Portões da entrega** | o piloto em 1 parágrafo, o teste, as Tabelas 2 e 3, a Figura 8 (risco e cobertura) | o piloto perde 2 parágrafos (a Tabela 2 já o mostra) |
| — | 4.3 Estudo 2 (se couber) | H2 do estudo 2 | — |
| 4.3 | 4.4 Discussão | a Equação 8, os erros sistemáticos, a tipologia, os defeitos da fonte vistos como achados da linhagem | Church e Turing saem; o parágrafo do mercado vai para a 2.7 |
| 5 | 5. Considerações finais | as contribuições como arquitetura + instanciação + evidência; a IA de diagnóstico; o segundo domínio | — |

## 6. As figuras, os quadros e as tabelas

**Princípio (pedido do Daniel):** uma figura ou um quadro para cada conceito, e o texto só com o que a figura não
diz.

| Nº | O que mostra | Situação | Seção |
|---|---|---|---|
| Figura 1 | **O mapa da plataforma**: o painel; as camadas; os portões entre elas; a linhagem, a observabilidade e a governança transversais; o domínio como peça trocável (o desenho aprovado no chat em 05/11) | **nova** | 1 (no fim da Introdução: o leitor vê o todo antes das partes) |
| Figura 2 | **O portão de qualidade**: medida → limiar → ação, com o C como exemplo (as três partes da seção 2.4) | **nova**, pequena; pode fundir-se com a Figura 2 do TCC 17 (restrições, quarentena e reconciliação) | 2.1 |
| Figura 3 | **O ciclo de DataOps**: detectar → localizar → diagnosticar → sugerir → corrigir → verificar | **nova**, pequena | 2.2 |
| Figura 4 | as duas buscas e a RRF | Figura 1 do TCC 17 | 2.4 (ou apêndice: seção 10) |
| Figura 5 | **A linhagem de uma resposta real** (p016 ou p068), no modelo PROV: fonte (SHA) → unidade → trecho → 7 chamadas → portões → decisão, com o quê, quando e onde marcados. Fica no método, e não no referencial, porque mostra dados do próprio trabalho (critério do doc 22) | **nova** | 3.2 |
| Figura 6 | a gulosa e as amostras, passando pelos portões | a Figura 5 do TCC 17 **absorve** o fluxograma (Figura 4 do TCC 17, que sai) | 3.2 |
| Figura 7 | **A matriz de detecção**: os 24 erros de RAG e os defeitos da fonte → a etapa onde nasceram → o portão que os pegou (ou nenhum) → a sugestão | **nova**; substitui a Tabela 4 | 4.1 |
| Figura 8 | risco e cobertura (piloto e teste) | Figura 6 do TCC 17 | 4.2 |
| Quadro 1 | as camadas do medalhão (literatura) | mantido | 2.2 |
| Quadro 2 | a classificação VP, FP, FN | mantido | 2.6 |
| Quadro 3 | **trabalhos relacionados**: plataformas de qualidade e linhagem | **refeito** (seção 8) | 2.7 |
| Quadro 4 | **a taxonomia dos portões** (seção 2.6 deste documento, enxuta) | **novo** | 3.2 |
| Quadro 5 | **os pontos de extensão**: o que muda ao trocar de domínio (seção 2.2) | **novo** | 3.2 |
| Quadro 6 | o ambiente | Quadro 4 do TCC 17, mais curto | 3.4 |
| Quadro 7 | as configurações | Quadro 5 do TCC 17 | 3.5 |
| Tabela 1 | o gabarito | mantida | 3.3 |
| Tabela 2 | resultado por configuração | mantida | 4.2 |
| Tabela 3 | os testes | mantida | 4.2 |

As figuras novas são desenhadas em Python, como as de hoje (`tcc/fonte/fig/`), com os números lidos dos arquivos
congelados. O script confere cada número antes de desenhar.

## 7. A avaliação da rastreabilidade (nova, sem rodar o modelo de novo)

**O que se mede, com os dados que já existem** (`linhagem.json`, gerado em 16/10 a partir dos arquivos congelados):

| Medida | Definição | O que se espera (conferido em parte em 05/11) |
|---|---|---|
| **cobertura da linhagem** | fração das respostas com a cadeia completa: fonte (SHA-256) → unidade → trecho → chamada (semente, temperatura, ordem) → portões → decisão | 106 de 106 perguntas, 742 de 742 chamadas; 112 de 112 unidades ligadas ao SHA-256 da fonte |
| **localização** | fração das falhas atribuídas a uma etapa, com evidência | os 24 erros de RAG no teste: 15 com a evidência no contexto (a falha nasceu na **leitura** do modelo, e não na busca); 9 em perguntas sem resposta na base (a falha nasceu na **decisão de responder**) |
| **detecção por portão** | para cada tipo de falha, que portão a pegou | 8 dos 24 barrados (V3: 4; V1: 3; V2: 1); 16 passaram (14 mal fundamentadas e 2 sim/não invertidos); os defeitos da fonte: o artigo revogado do FGC, pego na Silver e na Gold; a contradição 734 × 736 da Receita, que **nenhum portão pega**, mas a linhagem localiza |

**Como:** um script novo, só de leitura, em `ferramentas/linhagem/rastreabilidade.py`, grava um
`rastreabilidade.json`. Ele tem testes e confere cada número contra o `resultados_teste.json` antes de gravar. O
texto cita os números desse arquivo, como faz com os do teste.

**Honestidade metodológica (entra na 3.5 e nas limitações):**
- a análise é descritiva e feita depois do teste, e não confirmatória;
- a "localização" usa o gabarito, que só existe no laboratório. Em uso, a plataforma localiza pela linhagem, mas
  quem diz que uma resposta está errada é o 👎 do usuário ou uma nova conferência.

## 8. Trabalhos relacionados: o novo Quadro 3

As linhas candidatas são abaixo. **Cada uma só entra depois de conferida na fonte original** (regra 4 da revisão do
texto): o nome, o que faz e o endereço.

| Sistema | Linhagem | Portões nos dados | Portões na resposta de LLM | Observabilidade | Diagnóstico | Eficácia medida contra gabarito |
|---|---|---|---|---|---|---|
| OpenLineage (padrão aberto; Marquez) | sim (jobs, runs, datasets) | — | — | parcial | — | — |
| DataHub | sim (catálogo e linhagem) | asserções | — | sim | — | — |
| Great Expectations | — | sim (*expectations*, *checkpoints*) | — | relatórios | — | — |
| Deequ (SCHELTER et al., 2018, já citado) | — | sim | — | métricas | sugestão de restrições | — |
| Databricks (Lakeflow e Unity Catalog) | sim | sim (*expectations*: avisar, descartar, falhar) | — | sim | — | — |
| Barreiras de LLM (DoorDash, Uber, já citados) | — | — | sim (LLM avaliador) | — | — | redução relativa |
| **Lastrea** | sim (PROV: o quê, quando, onde) | sim | sim (V1 a V3, C) | sim | catálogo de regras | **risco contra gabarito, com IC** |

**O que o quadro mostra (a frase da 2.7):** as plataformas de qualidade e linhagem não conferem a resposta de um
LLM. As barreiras de LLM não têm linhagem nem são medidas contra um gabarito. A Lastrea junta as duas coisas.

**Conferir antes de escrever:** a documentação oficial de cada linha (OpenLineage, DataHub, Great Expectations,
Databricks) e, para o Deequ, o que o artigo de 2018 diz sobre sugerir restrições.

## 9. Referências

**Novas, a conferir na fonte antes de entrar** (autores, título, veículo, ano, páginas, DOI ou endereço):
- MARCH, S. T.; SMITH, G. F. *Design and natural science research on information technology*. Decision Support
  Systems, 1995 (os quatro tipos de artefato);
- W3C. *PROV-DM: The PROV Data Model* (Recomendação de 30/04/2013; MOREAU, L.; MISSIER, P., eds.);
- OpenLineage (especificação); DataHub (documentação); Great Expectations (documentação); Databricks (*expectations*
  e linhagem no Unity Catalog);
- para observabilidade de dados e DataOps, uma ou duas entre: MOSES, B.; GAVISH, L.; VORWERCK, M. *Data Quality
  Fundamentals* (O'Reilly, 2022); ERETH, J. *DataOps: towards a definition* (LWDA, 2018). Escolho depois de ler.

**Que podem sair** (só com a aprovação do Daniel, frase a frase, no lote em que saírem):
- CHURCH (1936) e TURING (1937), se o parágrafo da indecidibilidade sair;
- CORMEN et al. (2009), se Prim e Dijkstra saírem da 2.1;
- AMDAHL (1967) e COLLANGE et al. (2015) **ficam** (o Quadro 6 ainda os usa).

**Que ficam de qualquer jeito:** ALMEIDA (2018), do coorientador, e FLAVELL (1979). A abstenção como monitoramento
metacognitivo continua valendo para a plataforma, que se abstém quando não tem lastro.

## 10. As 25 páginas

O TCC 17 tem 25 páginas, e a última está com 99% ocupado. A conta do TCC 18, estimada:

| Entra | Páginas | Sai ou encolhe | Páginas |
|---|---|---|---|
| Figura 1 (mapa) | +0,6 | Figura 4 do TCC 17 (o fluxograma, absorvido) | −0,5 |
| Figuras 2 e 3 (portão; DataOps), pequenas | +0,6 | o piloto (2 de 3 parágrafos) | −0,4 |
| Figura 5 (linhagem PROV) | +0,5 | Amdahl e a GPU em 3 frases | −0,3 |
| Figura 7 (matriz), no lugar da Tabela 4 | +0,3 | Church e Turing; Prim e Dijkstra | −0,2 |
| Quadros 4 e 5 (taxonomia; extensão) | +0,7 | a Introdução mais curta (o mercado vai para a 2.7) | −0,3 |
| as seções 2.3 e 4.1, novas | +0,8 | frases que as figuras novas já dizem | −0,6 |
| **subtotal** | **+3,5** | **subtotal** | **−2,3** |
| a seção do estudo 2 (se rodar) | +0,8 | | |

Fica entre **26 e 27 páginas** antes do ajuste fino. Os caminhos para caber, na ordem:
1. **cortar mais texto** que a figura já diz (o pedido do Daniel). É o primeiro caminho e o mais coerente com o TCC 18;
2. **um apêndice depois das referências**, como o glossário: a Figura 4 (as buscas) e a Figura 8 (risco e cobertura)
   iriam para lá. **Precisa da confirmação do orientador** de que o apêndice, como o glossário, fica fora das 25
   páginas. As normas da ABNT o põem depois das referências, mas a autorização de 23/10 falou só do glossário;
3. o estudo 2 em meia página (só a Tabela de H2 e duas frases), se ele rodar.

## 11. A reorganização do repositório

### 11.1 Quando, e por quê não hoje

O `experimento2/avaliar2.py` está **congelado** (SHA-256 no `congelamento_avaliar2.json`) e procura as pastas pelos
caminhos de hoje:
- `RAIZ / "experimento"`, para importar o laboratório do estudo 1;
- `from sistema.controles.papel import Papel` e mais 4 importações de `sistema`.

Os 17 arquivos de `sistema/` que ele carrega estão congelados nos mesmos caminhos. Mover antes da rodada obrigaria a
editar o avaliador, o que quebra o congelamento. Por isso:
1. **agora (06 a 08/11):** o script da mudança é escrito e testado **numa cópia**, na nuvem, até o
   `verificar.py` terminar em "tudo ok" na árvore nova;
2. **logo depois do commit "estudo 2: avaliação"** (passo 4 do `experimento2/LEIA-ME.md`), o script roda de uma vez,
   num commit só;
3. **data-limite: 10/11.** Se o estudo 2 não tiver terminado até lá, o Daniel decide entre esperar ou rodá-lo numa
   segunda cópia do repositório no commit de hoje (`git worktree`), registrando o desvio na seção 9 do protocolo.

### 11.2 A árvore nova

```
Lastrea/
├── COMECE_AQUI.md · README.md · COMO_EXECUTAR.md · CONTEXT.md · CLAUDE.md · requirements.txt
├── plataforma/                A LASTREA, independente do domínio (o pacote Python; era sistema/)
│   ├── camadas/               o medalhão: a leitura das camadas, os contratos; lakehouse (L1); recaptura (R1)
│   ├── portoes/
│   │   ├── dados/             os portões das camadas (as verificações de dados)
│   │   └── entrega/           os portões da resposta do LLM: V, C e P
│   ├── linhagem/              o registro das consultas, a exportação, o explorador, a rastreabilidade
│   ├── observabilidade/       eventos, métricas, alertas, as avaliações 👍 e 👎
│   ├── diagnostico/           o catálogo de falhas e sugestões (seção 3; novo)
│   ├── governanca/            a ficha das fontes, a LGPD, a retenção, a auditoria, o acesso
│   ├── servico/               o caminho de uma pergunta: busca, modelos, resposta, API, chat
│   └── painel/                a interface do engenheiro de dados
├── dominio/corretora/         o que muda ao trocar de domínio: a política de dados, a Selic (R2), e um LEIA-ME
│                              que aponta as partes do domínio que ficam no estudo 1 congelado (as fontes, os
│                              conectores, o gabarito)
├── pesquisa/
│   ├── estudo1/               ← experimento/   (congelado: os mesmos bytes, outro caminho)
│   ├── estudo2/               ← experimento2/
│   └── contas/                ← estudo/        (os cadernos e o EQUACOES.md)
├── texto/                     ← tcc/
├── operacao/                  ← executar/ (os 5 passos) e as ferramentas avulsas (GPU, Neo4j, fluxograma)
└── testes/ · docs/ · historico/
```

### 11.3 De onde vai cada arquivo

| Hoje | Na árvore nova |
|---|---|
| `sistema/camadas.py`, `sistema/contratos.py` | `plataforma/camadas/` |
| `ferramentas/lakehouse/`, `ferramentas/recaptura/` | `plataforma/camadas/lakehouse/`, `plataforma/camadas/recaptura/` |
| `governanca.verificacoes` (a função e as 10 verificações) | `plataforma/portoes/dados/verificacoes.py` |
| `sistema/controles/` (validacao, consistencia, papel) | `plataforma/portoes/entrega/` |
| `sistema/registro.py`; `ferramentas/linhagem/` | `plataforma/linhagem/` |
| `sistema/observabilidade.py`, `sistema/retorno.py` | `plataforma/observabilidade/` |
| `governanca.py` (a ficha, a retenção, o pseudônimo), `sistema/acesso/` | `plataforma/governanca/` |
| `sistema/busca/`, `modelos/`, `resposta/`, `api/`, `chat/`, `configuracao.py`, `congelado.py` | `plataforma/servico/` |
| `sistema/painel/` | `plataforma/painel/` |
| `sistema/politica_de_dados.json`; `ferramentas/selic/` | `dominio/corretora/` |
| `experimento/`, `experimento2/`, `estudo/` | `pesquisa/estudo1/`, `pesquisa/estudo2/`, `pesquisa/contas/` |
| `tcc/` | `texto/` |
| `executar/`; `ferramentas/gpu/`, `neo4j/`, `fluxograma/` | `operacao/` |
| `ferramentas/estudo2/` (a janela da conferência, o `preparar_rodada.py`) | `pesquisa/estudo2/ferramentas/` |

### 11.4 As regras da mudança

1. **Mover e renomear, sem mudar comportamento.** O `testes/test_sistema.py` continua provando, nas 106 perguntas,
   que a plataforma decide igual ao experimento.
2. **O estudo 1 não muda um byte.** O `testes/congelamento.json` só troca os caminhos, e o nível 0 confere o mesmo
   SHA-256 de cada arquivo. Há precedente: `codigo-base` → `experimento` em 22/10.
3. **O congelamento do estudo 2 continua conferível.** Depois da rodada, os dois `congelamento*.json` passam a
   conferir os arquivos no commit da rodada (`git show <commit>:<caminho>`), e não na árvore nova.
4. **O `governanca.py` é o único arquivo que se divide**, em três, porque hoje mistura três conceitos (portões de
   dados, governança e LGPD). As funções não mudam, só de casa.
5. **Um commit só**, com o `verificar.py` em "tudo ok" na nuvem e, depois, no notebook (`C:\Lastrea`). Para desfazer,
   basta um `git revert` desse commit.
6. Os documentos (`README.md`, `COMECE_AQUI.md`, `CONTEXT.md`, `CLAUDE.md`, os LEIA-ME de cada pasta, os docs que
   apontam caminhos) são reescritos no mesmo commit. Os docs antigos de `docs/` mantêm os caminhos antigos, com uma
   nota no topo: são o registro de quando foram escritos.

## 12. O cronograma até 17/11

| Quando | O quê | Quem |
|---|---|---|
| 05/11 | este documento | Claude |
| 06/11 | **aprovar este documento** (ou pedir mudanças); depois, o plano de execução | Daniel |
| 06 a 08/11 | o estudo 2: a conferência (~4 h), o selo, a rodada (~1 a 2 h) e a avaliação | Daniel, no notebook |
| 06 a 07/11 | conferir as referências novas; o `rastreabilidade.py` e os números; as figuras novas em rascunho; o script da mudança testado numa cópia | Claude |
| 07 a 10/11 | o TCC 18 em quatro lotes, cada um no formato antes → depois: **1** título, Resumo, Introdução e 1.1; **2** a seção 2; **3** a seção 3; **4** as seções 4 e 5 | Claude propõe, Daniel aprova |
| logo depois do estudo 2 (até 10/11) | a mudança das pastas (um commit) e o catálogo de diagnóstico em `plataforma/diagnostico/`, com o painel mostrando as sugestões | Claude; Daniel confere no notebook |
| 10 a 11/11 | a 4.3 do estudo 2 (se rodou e couber); o ajuste das 25 páginas | Claude e Daniel |
| 12/11 | o TCC 18 inteiro, em PDF, para o orientador | Daniel |
| 13 a 15/11 | as correções do orientador | Claude e Daniel |
| 16/11 | conferência final: `verificar.py` em "tudo ok", o PDF exportado pelo Word, as 25 páginas | Daniel |
| 17/11 | **a entrega** | Daniel |
| depois | os slides (só quando o Daniel pedir) | Claude |

## 13. Riscos e o que fazer com cada um

| Risco | O que acontece | O que fazer |
|---|---|---|
| passar de 25 páginas | a entrega fica fora da regra | a ordem da seção 10; nunca cortar resultado, número ou referência citada |
| o estudo 2 atrasar | a mudança das pastas espera | a data-limite de 10/11 e o plano B da seção 11.1; o TCC 18 não depende do estudo 2 |
| a mudança quebrar algo a poucos dias da defesa | a demonstração falha | testada numa cópia antes; um commit só; `git revert` desfaz |
| uma referência nova não puder ser conferida | — | não entra; a linha do Quadro 3 sai |
| a banca perguntar "e a generalidade?" | — | o Quadro 5 (pontos de extensão) e a limitação declarada: argumentada pelo projeto, não demonstrada num segundo domínio |
| a banca perguntar "a rastreabilidade foi pré-registrada?" | — | não foi, e o texto diz isso: é descritiva, feita sobre dados congelados, e não muda nenhum número do teste |

## 14. O que não muda

- O protocolo e os números do estudo 1, com os mesmos arquivos e as mesmas fontes (o `resultados_teste.json` e o
  doc 12).
- H₁ e H₁′, os testes e os IC.
- O limite de 25 páginas, as normas da ABNT e o glossário depois das referências.
- A regra da revisão do texto: nada entra sem a aprovação do Daniel, no formato antes → depois.
- A organização fictícia e as fontes públicas.
