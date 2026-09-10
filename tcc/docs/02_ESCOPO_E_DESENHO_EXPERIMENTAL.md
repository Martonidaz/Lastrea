# Escopo consolidado e desenho experimental

Este documento é o que falta no Capítulo 3. Escrito para ser transposto quase
direto para o texto do TCC, com as justificativas que a banca vai pedir.

---

## 1. Título proposto

> **ABSTENÇÃO POR ENTROPIA SEMÂNTICA EM ARQUITETURA RAG MULTIAGENTE LOCAL:
> AVALIAÇÃO DE RISCO E COBERTURA NA CONSULTA A NORMATIVOS DO MERCADO DE CAPITAIS
> BRASILEIRO**

Por que este título funciona melhor que os anteriores:

- **"Abstenção"** nomeia o mecanismo concreto. "Redução de alucinações" nomeia o
  desejo; abstenção nomeia o que o sistema faz.
- **"Risco e cobertura"** anuncia o desenho experimental já no título. A banca lê
  o título e sabe que existe metodologia por trás.
- **"Normativos do mercado de capitais brasileiro"** delimita o domínio, e
  domínio delimitado é o que separa uma pesquisa de uma demonstração.
- Some o hardware do título e coloque-o no método. Restrição de 2 GB de VRAM é
  um **achado**, não a tese.

---

## 2. Pergunta de pesquisa, objetivos e hipóteses

*(Esta seção não existe em nenhum dos três documentos. É o critério 1.3 do
formulário, valendo nota cheia e hoje zerado.)*

### 2.1 Problema

Modelos de linguagem de pesos abertos, executados sob severa restrição de
hardware e consultados em português sobre um domínio regulatório especializado,
produzem respostas fluentes e confiantes que podem ser factualmente falsas. Em
contextos de compliance, uma resposta errada entregue com confiança é pior que
nenhuma resposta — porque induz ação.

### 2.2 Pergunta de pesquisa

> Um mecanismo de abstenção baseado em entropia semântica reduz o **risco de
> resposta incorreta** de um sistema RAG local sobre corpus normativo em
> português, a um **custo de cobertura** aceitável, em hardware com 2 GB de VRAM?

Repare na estrutura: **duas variáveis em tensão** e um **contrafactual
explícito**. É isso que a torna respondível por um experimento em vez de por uma
opinião.

### 2.3 Objetivo geral

Projetar, implementar e avaliar um artefato de software — arquitetura RAG
multiagente com portão de abstenção por entropia semântica — capaz de operar em
infraestrutura local restrita e de recusar respostas sob alta incerteza, medindo
empiricamente o compromisso entre risco e cobertura.

### 2.4 Objetivos específicos

1. Construir corpus auditável de normativos do mercado de capitais brasileiro,
   com manifesto de proveniência (URL, data de captura, hash SHA-256).
2. Elaborar conjunto de avaliação estratificado, contendo perguntas
   **respondíveis** e **não respondíveis**, com fundamentação ancorada em
   dispositivo normativo.
3. Implementar o pipeline RAG e o estimador discreto de entropia semântica
   (Farquhar et al., 2024) sob restrição de 2 GB de VRAM.
4. Traduzir requisitos de usuários reais em parâmetros de engenharia via QFD.
5. Calibrar o limiar de abstenção em conjunto de validação disjunto do teste.
6. Avaliar o artefato por métrica primária independente de LLM juiz e por
   análise de risco × cobertura.
7. Validar o juiz automático (RAGAS) contra anotação humana em subamostra.

### 2.5 Hipóteses

Formuladas sobre a métrica primária, no braço com portão contra o braço sem
portão, **na mesma cobertura**:

- **H₀:** o portão de entropia não reduz o risco de resposta incorreta.
  Formalmente: `AURC_com_portão ≥ AURC_aleatório`.
- **H₁:** o portão reduz o risco. `AURC_com_portão < AURC_aleatório`.

E uma hipótese secundária, sobre a capacidade de reconhecer o desconhecido:

- **H₀':** a taxa de abstenção no estrato "fora do corpus" não difere da taxa no
  estrato "factual direta".
- **H₁':** a taxa de abstenção é maior no estrato "fora do corpus".

H₁' é a hipótese mais interessante do trabalho. Ela testa literalmente a frase
que está no seu resumo desde o documento 7: *"a capacidade de reconhecer os
limites de seu próprio conhecimento"*. Até agora essa frase era retórica. Agora
ela é falseável.

---

## 3. O corpus

### 3.1 Por que normativo do mercado de capitais

Quatro razões, e as quatro são defensáveis na arguição:

1. **Domínio com alucinação garantida.** Modelos de 1–3 bilhões de parâmetros
   praticamente não viram Resolução CVM no treinamento. É exatamente o cenário de
   "domínio corporativo específico não presente no corpus original" que sua
   introdução já descreve — agora com um caso concreto.
2. **Ancoragem verificável.** Normativo tem artigo, parágrafo e inciso. A
   resposta certa tem endereço. Isso viabiliza uma métrica objetiva que não
   depende de LLM juiz — a jogada mais importante do desenho.
3. **Público e citável.** Resoluções CVM, códigos ANBIMA e manuais B3 são
   públicos. Sem questão ética, sem NDA, sem dado da empresa.
4. **Relevância aplicada real.** É o problema que a [corretora] tem.
   O critério 1.7 do formulário é "conteúdo relevante para a área de estudo" —
   e relevância se demonstra com demanda, não com adjetivo.

### 3.2 Composição alvo

| Fonte | O que incluir | Volume estimado |
|---|---|---|
| CVM | 4–6 Resoluções do núcleo do seu escopo (escolha um recorte: distribuição, suitability, fundos, ou informações periódicas) | 150–250 pág. |
| ANBIMA | 1–2 códigos de autorregulação do mesmo recorte | 80–120 pág. |
| B3 | 1 manual de procedimentos operacionais correlato | 100–150 pág. |

**Total alvo: 350–500 páginas.** Grande o bastante para que a busca vetorial não
seja trivial; pequeno o bastante para indexar em um notebook em minutos.

**Escolha UM recorte temático e feche.** A tentação de "cobrir tudo" é o erro
mais comum. Um corpus coerente sobre um tema produz perguntas de qualidade; um
corpus disperso produz perguntas rasas.

### 3.3 Proveniência — a camada Bronze

Cada documento entra com registro imutável: `documento_id`, `url_origem`,
`data_download` com fuso, `sha256`, `n_paginas`, `vigencia_verificada_em`.

**Por que o hash não é preciosismo:** normativos são alterados. Sem hash, um
avaliador que baixe o mesmo documento em dezembro pode obter texto diferente do
seu e não conseguir reproduzir seus resultados — e você não terá como provar que
o problema não foi seu. Cinco minutos de disciplina hoje, meses de defesa
poupados depois.

É a mesma disciplina de uma tabela Bronze em Delta Lake: ingestão crua,
imutável, com procedência. Vale dizer isso no texto — conecta o TCC à prática de
engenharia de dados e mostra domínio que a banca não espera.

---

## 4. Os braços do experimento

Aqui está o que o documento 7 nunca definiu.

| Braço | Recuperação | Geração | Portão | O que isola |
|---|---|---|---|---|
| **B0** — LLM puro | ✗ | 1 amostra, T=0 | ✗ | quanto o modelo sabe sem ajuda |
| **B1** — RAG simples | ✓ | 1 amostra, T=0 | ✗ | **o ganho da recuperação** |
| **B2** — RAG + amostragem | ✓ | 10 amostras, T=0,7 → resposta modal | ✗ | **o ganho da amostragem em si** |
| **B3** — RAG + portão | ✓ | 10 amostras, T=0,7 → resposta modal | ✓ | **o ganho do portão de entropia** |

### Por que quatro braços e não dois

Este é o ponto que transforma o experimento de "meu sistema é bom" em ciência.

Comparar B3 contra B0 diretamente não prova nada sobre entropia semântica: você
teria juntado três intervenções (recuperação + amostragem + portão) e atribuído
todo o ganho à última. É confundimento clássico.

O par que testa a sua tese é **B3 contra B2**. Os dois geram dez amostras, os
dois recuperam contexto, os dois escolhem a resposta modal. A **única** diferença
é o portão. Qualquer diferença entre eles é atribuível ao portão e a mais nada.

B2 é o *baseline* que o documento 7 deveria ter definido e não definiu.

**Custo:** B0 e B1 são baratos (1 inferência por pergunta). B2 e B3 compartilham
as mesmas dez gerações — **rode uma vez e derive os dois**. Isso corta o custo do
experimento quase pela metade.

---

## 5. As métricas

### 5.1 Primária — Acerto de Fundamentação (sem LLM juiz)

Para cada pergunta respondível, o item do *golden dataset* declara o dispositivo
correto (`CVM-RES-XXX, art. 12, § 2º`). A métrica pergunta: **o sistema citou o
dispositivo correto?** Comparação de strings normalizadas. Binária.

```
AF = (nº de respostas com fundamentação correta) / (nº de respostas entregues)
```

**Por que esta é a jogada central do desenho:** ela é objetiva, reprodutível por
qualquer avaliador, custa zero, e **não depende de nenhum modelo de linguagem
como juiz**. Quando a banca perguntar "como você sabe que sua métrica é
confiável?" — e vai perguntar —, a resposta é: a conclusão principal não depende
de julgamento automático nenhum.

Isso exige que o gerador seja instruído a **sempre citar o dispositivo**. É um
requisito de projeto, não um detalhe de *prompt* — registre-o como tal, e ele sai
naturalmente do QFD (rastreabilidade é uma demanda óbvia de qualquer área de
compliance).

### 5.2 Predição seletiva — risco × cobertura

| Métrica | Definição | Direção |
|---|---|---|
| Cobertura | fração das perguntas que o sistema aceitou responder | contexto |
| Risco | taxa de erro **entre as respondidas** | ↓ melhor |
| AURC | área sob a curva risco-cobertura | ↓ melhor |
| Ganho normalizado | posição entre o acaso (0) e o oráculo (1) | ↑ melhor |
| Risco @ 80% cobertura | o risco quando o sistema responde 80% das perguntas | ↓ melhor |

**O ganho normalizado é o número que responde à pergunta do trabalho.** Ele já
vem corrigido contra o acaso: 0 significa "sua entropia não carrega informação
sobre o erro", 1 significa "tão boa quanto um oráculo". Um único número,
interpretável, sem depender de valor-p.

Implementado e testado em `src/tcc_rag/avaliacao/risco_cobertura.py`.

### 5.3 Reconhecimento do desconhecido — a métrica do estrato C/D

```
Taxa de abstenção correta = abstenções nos estratos C e D / total de C e D
Taxa de abstenção indevida = abstenções nos estratos A e B / total de A e B
```

A primeira é o benefício; a segunda é o custo. Reporte as duas lado a lado. Um
sistema que se abstém em tudo tem 100% na primeira e 100% na segunda — e o par
denuncia imediatamente.

### 5.4 Secundárias — RAGAS, com o juiz validado

*Faithfulness* e *answer relevancy*, como no plano original, mas em papel de
**corroboração**. E com um passo que o documento 7 não tem:

**Validação do juiz.** Sorteie 50 pares (pergunta, resposta), anote-os
manualmente como fiel/infiel, e compare com o julgamento do RAGAS. Reporte:

- concordância percentual simples;
- **Kappa de Cohen (κ)** — a concordância corrigida pelo acaso.

Sobre o κ, já que a base matemática importa aqui: se dois avaliadores
concordarem em 85% dos casos, isso parece ótimo — mas se 80% dos itens forem
"fiel", dois avaliadores chutando "fiel" sempre também concordariam em 80%. O
Kappa desconta essa concordância acidental:

```
κ = (P_o − P_e) / (1 − P_e)
```

- `P_o` = proporção observada de concordância (os tais 85%);
- `P_e` = proporção esperada **por acaso**, dadas as frequências marginais de
  cada avaliador;
- o numerador é "quanto você concordou além do acaso"; o denominador é "quanto
  seria possível concordar além do acaso". A razão põe o resultado em escala.

`κ = 0` é acaso puro; `κ = 1` é concordância perfeita. Convenção usual: acima de
0,60 é substancial, acima de 0,80 é quase perfeita.

Esse parágrafo sozinho vale mais na arguição que meia dúzia de páginas de
referencial. Ele mostra que você sabe que **um instrumento de medida também
precisa ser medido**.

---

## 6. Estatística — o conserto do desenho

### 6.1 Teste principal

O desenho é **pareado**: as mesmas perguntas passam por B2 e por B3.

- **Teste:** Wilcoxon dos postos sinalizados (*signed-rank*), pareado, unilateral.
- **Por que não o t pareado:** as notas vivem em [0,1] e se acumulam nas pontas.
  Assumir normalidade aqui é frágil, e o TLC sobre `n ≥ 30` não salva
  distribuições fortemente bimodais. O Wilcoxon não exige normalidade.
- **Se preferir manter o paramétrico:** rode os dois e reporte ambos. Coincidindo,
  o resultado é robusto; divergindo, você aprendeu algo sobre seus dados.
- **α = 0,05**, unilateral (a hipótese tem direção: você prevê melhora, não
  "diferença").

### 6.2 Tamanho de efeito — obrigatório, e hoje ausente

Valor-p diz se o efeito existe. **Tamanho de efeito diz se ele importa.** Reporte:

- **δ de Cliff** para o par de braços (não paramétrico, casa com o Wilcoxon);
- **Δ absoluto** na métrica primária, em pontos percentuais, com intervalo de
  confiança por *bootstrap* (10 000 reamostragens).

O intervalo por *bootstrap* é o mais honesto quando você não conhece a
distribuição: em vez de assumir uma forma, você reamostra os seus próprios dados
com reposição dez mil vezes e olha onde caem os percentis 2,5 e 97,5. Não custa
nada computacionalmente e dispensa a suposição de normalidade inteiramente.

### 6.3 Dimensionamento amostral — a fórmula certa

A Equação 4 do documento 7, `n = (Z·s/w)²`, dimensiona amostra para **estimar
uma média**. Você quer **comparar dois braços pareados**. A fórmula correta é:

```
n = ( (Z_{α/2} + Z_β) · s_d / δ )²
```

Onde:
- `Z_{α/2}` = escore normal do nível de significância (1,96 para α = 0,05
  bilateral; 1,645 para unilateral);
- `Z_β` = escore normal do poder desejado (0,84 para 80% de poder; 1,28 para 90%);
- `s_d` = desvio-padrão **das diferenças pareadas**, estimado no piloto — não o
  desvio-padrão das notas de um braço isolado;
- `δ` = a menor diferença que você considera relevante (é aqui que a sua "Margem
  de Superioridade" entra, agora com definição operacional).

A diferença conceitual em relação à Equação 4: a fórmula original ignora
**poder** (a probabilidade de detectar um efeito que existe de fato). Ela
dimensiona para não errar por acaso, mas não dimensiona para conseguir enxergar.
Um experimento subdimensionado que dá "não significativo" não prova ausência de
efeito — prova ausência de poder. Esta é uma das confusões mais comuns em
trabalhos aplicados, e corrigi-la explicitamente no texto é ponto na
Metodologia.

**Mantenha a Equação 4 no referencial** (ela ensina o conceito de
dimensionamento) e **acrescente esta** como a efetivamente aplicada. Fica um
encadeamento didático melhor do que trocar uma pela outra.

### 6.4 Múltiplas comparações

Você vai comparar vários braços em várias métricas. Cada teste adicional a
α = 0,05 acrescenta 5% de chance de um falso positivo; com dez testes, a chance
de pelo menos um falso positivo já passa de 40%.

Declare **antes de rodar** uma única comparação como confirmatória (B3 × B2 na
métrica primária) e trate todas as outras como **exploratórias**. É mais honesto
e mais simples que corrigir por Bonferroni, e evita a acusação de garimpar
valor-p.

---

## 7. Configuração de hardware — o que cabe em 2 GB

Verificado: a GeForce 940MX tem *compute capability* **5.0**. O Ollama exige
CC ≥ 5.0, então **a placa é suportada** — mas capacidades 5.0 a 6.2 exigem
**driver NVIDIA 570 ou superior**. Confirme antes de qualquer outra coisa; com
driver antigo o Ollama cai silenciosamente para CPU.

| Componente | Escolha | VRAM | Justificativa |
|---|---|---|---|
| Geração | Qwen2.5-1.5B-Instruct Q4_K_M | ~1,0 GB | deixa folga para o cache KV. Um 3B Q4 ocupa ~2,0 GB e transborda |
| Implicação | mesmo modelo | 0 (reuso) | evita recarregar pesos; com 2 GB, trocar de modelo é caro |
| *Embedding* | multilingual-e5-small (118 M) | ~0,25 GB | indexação é custo único; pode ir para CPU |

**Armadilha de VRAM que derruba projetos:** o modelo não é a única coisa na
memória. O **cache KV** cresce com o comprimento do contexto. Com contexto de
4096 *tokens*, ele pode consumir centenas de MB. Se você somar apenas o tamanho
do modelo e concluir "cabe", vai descobrir o problema já com o experimento
rodando. Reserve **30% da VRAM** e teste com o contexto mais longo do seu corpus
antes de confiar na configuração.

**Orçamento de tempo (medir no piloto, não confiar nesta estimativa):**

```
por pergunta, braços B2/B3:
  10 gerações × ~4 s            = 40 s
  ~25 checagens de implicação × ~2 s = 50 s
                                  ------
                                  ~90 s

150 perguntas × 90 s ≈ 3h45 por execução completa
```

Isso é confortável — dá para rodar de madrugada e repetir se der errado. Mas
**meça no piloto**: se der 300 s por pergunta, são 12 h por execução e o plano
muda. Medir cedo é o que evita descobrir isso em novembro.

---

## 8. A camada profissional — [corretora]

### 8.1 O QFD deixa de ser figurativo

Entreviste 3–5 pessoas (compliance, back-office, mesa) com um roteiro curto:

1. Quais consultas normativas você faz com mais frequência?
2. Quanto tempo leva hoje para encontrar a resposta?
3. Qual o custo de uma resposta errada nesse contexto?
4. O que faria você confiar numa resposta automática?
5. Você prefere uma resposta possivelmente errada ou um "não sei"?

A pergunta 5 é a mais importante: ela é a **voz do cliente que justifica o portão
de abstenção**. Se as pessoas responderem "prefiro o não sei", a existência do
mecanismo deixa de ser preferência sua e vira requisito levantado. É assim que se
fecha o ciclo DSR corretamente — o problema vem do campo, não do pesquisador.

Converse com seu gestor antes. O material é agregado e anônimo, sem dado da
empresa, sobre normativo público. Costuma ser tranquilo.

### 8.2 O paralelo que você já sabe fazer, escrito

| No TCC | No lakehouse da [corretora] |
|---|---|
| PDFs + manifesto com hash e URL | **Bronze**: ingestão crua e imutável com procedência |
| chunks limpos, tipados, com metadados | **Silver**: conformidade, tipagem, regras de negócio |
| índice vetorial de consumo | **Gold**: modelo de consumo |
| `_documento_id`, `_sha256`, `_data_ingestao` | colunas de auditoria (`_source_file`, `_ingested_at`, `_batch_id`) |
| quarentena por entropia alta | quarentena de registros que falham *expectations*, em vez de descarte silencioso |
| *golden dataset* estratificado | contrato de dados + suíte de testes de qualidade |
| log de decisão do portão | tabela de log de execução para rastreabilidade regulatória |

O paralelo mais forte é o da **quarentena**. Descartar silenciosamente um
registro ruim e entregar uma resposta alucinada com confiança são o mesmo erro
de projeto: o sistema esconde a própria falha. Em ambos os casos a solução é a
mesma — **falhar visivelmente e registrar**. Esse é um argumento de engenharia
que vale tanto na banca quanto numa entrevista.

### 8.3 Extensões possíveis (mencione como agenda, não faça agora)

- **Grafo de normativos** (Neo4j): revogações, alterações e remissões formam um
  grafo natural. "Quais dispositivos foram afetados pela Resolução X?" é uma
  travessia, não uma busca vetorial. É a ponte natural entre este TCC e o seu
  estudo de grafos — e é a agenda futura perfeita para a Conclusão.
- **Portão de entropia como expectation** numa pipeline de qualidade de dados.
- **Reconciliação entre camadas** como analogia da verificação cruzada
  Ator-Crítico.

Deixe isso na seção de trabalhos futuros. Escopo que cresce em setembro não
entrega em novembro.
