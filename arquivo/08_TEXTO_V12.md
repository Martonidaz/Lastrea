# 08 — Texto da versão 12, pronto para colar

**Data:** 09/10/2026 · **Base:** TCC_11 + decisões do doc 07.

**Como usar.** O texto fora das caixas `> Para você` vai direto para o `.docx`. As caixas são para a sua defesa oral e **não entram no TCC**. `[VALOR]` só se preenche depois da execução confirmatória; cada um sai de `resultados_teste.json` (ver §4).

**Equações no Word:** `Alt` + `=` → aba *Equação* → *LaTeX* → cole o código → *Converter* → *Profissional*. Numere à direita, entre parênteses (NBR 14724, item 5.7), e cite a fonte no parágrafo, não numa linha "Fonte:" (revisão de 04/10, G25 e G26). Se o modelo do curso exigir o formato antigo, mantenha-o, mas de forma uniforme.

**Formato (revisão de 04/10, G23 e G24):** seções sem ponto ("1 INTRODUÇÃO"), objetivos como alíneas a) a g), resumo com no máximo 250 palavras, palavras-chave em minúsculas, separadas por ponto e vírgula e terminadas em ponto.

---

## TÍTULO

> **MITIGAÇÃO DE ALUCINAÇÕES COMO CONTROLE DE QUALIDADE NA CONSTRUÇÃO DE GRAFOS DE CONHECIMENTO POR MODELOS DE LINGUAGEM: UM PIPELINE DE ENGENHARIA DE DADOS PARA A CONFORMIDADE REGULATÓRIA DE UMA NOVA CORRETORA DE VALORES**

Alternativa: *Grafos de conhecimento com controle de qualidade para a conformidade regulatória: mitigação de alucinações de LLMs na transição de uma assessoria de investimentos para corretora.*

---

## RESUMO *(≈ 230 palavras; a frase final entra com os resultados, e o total precisa ficar em até 250)*

Ao converter-se em corretora de valores, uma assessoria de investimentos assume obrigações regulatórias antes atribuídas ao intermediário, distribuídas em normativos cujos dispositivos remetem, alteram e revogam uns aos outros. Representar essa rede como grafo de conhecimento permite analisar o impacto de uma mudança regulatória por travessia, mas a construção do grafo por Modelos de Linguagem de Grande Escala (LLMs) está sujeita a alucinações: arestas plausíveis que o texto não sustenta e que se propagam, em silêncio, a toda consulta posterior. Este trabalho trata a mitigação de alucinações como problema de controle de qualidade de dados. Sob o paradigma da *Design Science Research*, desenvolveu-se um *pipeline* de engenharia de dados em arquitetura medalhão que extrai, com um LLM executado localmente, as remissões entre artigos dos normativos da Comissão de Valores Mobiliários sobre intermediação, adequação ao perfil do cliente e prevenção à lavagem de dinheiro, e submete cada aresta a duas camadas de controle: a consistência entre múltiplas extrações, derivada do princípio da entropia semântica, e a validação estrutural, que inclui a verificação de integridade referencial. Arestas reprovadas são retidas em quarentena, com o motivo registrado. A avaliação compara, contra gabarito manual, configurações que isolam cada controle, mensurando precisão, revocação e o poder discriminativo da consistência. O controle elevou a precisão de [VALOR] para [VALOR] (diferença de [VALOR] pontos percentuais; IC 95%: [VALOR] a [VALOR]), ao custo de [VALOR] pontos de revocação. [Frase de conclusão.]

**Palavras-chave:** grafos de conhecimento; engenharia de dados; qualidade de dados; fintech; alucinação em modelos de linguagem.

## ABSTRACT

When an investment advisory firm becomes a securities brokerage, it takes on regulatory obligations previously assigned to the intermediary, spread across regulations whose provisions cross-reference, amend and revoke one another. Representing this network as a knowledge graph makes it possible to assess the impact of a regulatory change through graph traversal, but building the graph with Large Language Models (LLMs) is exposed to hallucinations: plausible edges that the text does not support and that silently propagate to every subsequent query. This work frames hallucination mitigation as a data quality control problem. Following the Design Science Research paradigm, a data engineering pipeline based on the medallion architecture was developed. It uses a locally executed LLM to extract cross-references between articles of the Brazilian Securities Commission (CVM) regulations on intermediation, suitability and anti-money laundering, and it subjects each edge to two control layers: consistency across multiple extractions, derived from the principle of semantic entropy, and structural validation, which includes referential integrity checks. Rejected edges are kept in quarantine together with the reason for rejection. The evaluation compares configurations that isolate each control against a manual gold standard, measuring precision, recall and the discriminative power of consistency. The controls raised precision from [VALUE] to [VALUE] (a difference of [VALUE] percentage points; 95% CI: [VALUE] to [VALUE]), at a cost of [VALUE] points of recall. [Concluding sentence.]

**Keywords:** knowledge graphs; data engineering; data quality; fintech; language model hallucination.

---

## 1 INTRODUÇÃO

A adoção de Modelos de Linguagem de Grande Escala (LLMs) em fluxos de trabalho profissionais tem alterado a forma como a informação técnica é consultada, sintetizada e estruturada. Contudo, em aplicações nas quais a exatidão é condição de uso, a confiabilidade desses modelos é comprometida pela ocorrência de alucinações: saídas fluentes e aparentemente confiáveis que veiculam informações falsas ou não sustentadas pela fonte (JI et al., 2023; ALANSARI; LUQMAN, 2026).

O setor de investimentos brasileiro oferece caso particularmente sensível. A organização que contextualiza este trabalho, uma assessoria de investimentos de grande porte, obteve em 2026 autorização do Banco Central do Brasil para constituir corretora de valores própria e dispõe de prazo de até doze meses para estruturar a tecnologia, a conformidade, a governança e os processos exigidos de uma instituição intermediária. A transição altera a natureza de suas obrigações: deveres que antes recaíam sobre a corretora à qual a assessoria se vinculava, como os de intermediação, de verificação da adequação dos produtos ao perfil do cliente e de prevenção à lavagem de dinheiro, passam a incidir diretamente sobre a nova instituição. Movimentos dessa natureza, em que a tecnologia passa ao centro do modelo de operação de uma empresa do setor financeiro, caracterizam o fenômeno fintech, no qual a própria atividade de conformidade passou a demandar soluções tecnológicas, conjunto designado por RegTech (ARNER; BARBERIS; BUCKLEY, 2017). Os normativos que disciplinam essas obrigações não são textos isolados: seus dispositivos remetem, alteram e revogam uns aos outros. A Resolução CVM nº 50, de 2021, que disciplina a prevenção à lavagem de dinheiro no mercado de valores mobiliários, foi alterada em julho de 2026 (COMISSÃO DE VALORES MOBILIÁRIOS, 2021c, 2026). Identificar quais dispositivos dependem dos que foram alterados é pergunta cuja resposta exige conhecer a rede de remissões, e não apenas o texto de cada artigo.

> **Para você: o contexto e o anonimato.** O fato vem da Exame (20/08/2026): o Banco Central autorizou a Lifetime a constituir corretora própria, com até 12 meses para começar a operar. Enquanto o nome estiver anonimizado, **não cite a matéria** (ela identificaria a empresa); a descrição vale como informação do autor sobre a organização em que atua. Se o gestor autorizar o nome, troque "uma assessoria de investimentos de grande porte" por "a Lifetime Investimentos" e acrescente a referência da matéria (lista "Entram", item opcional).
>
> **Pergunta provável da banca:** "uma assessoria vira fintech?". Não por decreto. Fintech é um modelo de operação, não uma licença. O que a transição faz é colocar tecnologia, dados e conformidade automatizada no centro da operação, que é exatamente o que Arner, Barberis e Buckley (2017) descrevem. O TCC não afirma que a empresa é uma fintech; afirma que ela está construindo capacidades típicas de uma.

Grafos de conhecimento representam essa estrutura de forma natural: entidades tornam-se nós, relações tornam-se arestas tipadas, e consultas de impacto correspondem a travessias (HOGAN et al., 2021). A construção manual desses grafos é custosa, e a literatura recente tem investigado o emprego de LLMs para extrair entidades e relações diretamente do texto (PAN et al., 2024; ZHU et al., 2024). A abordagem herda o problema da alucinação em forma particularmente danosa: uma aresta inventada não se apresenta como erro, mas como dado, e propaga-se silenciosamente a toda consulta que a atravesse. Avaliações recentes de grafos construídos por LLMs distinguem, por isso, dois modos de falha: a alucinação, relação espúria inserida no grafo, e a omissão, relação existente que deixou de ser extraída (GHANEM; CRUZ, 2025).

Sob a ótica da engenharia de dados, uma aresta alucinada é um defeito de qualidade de dados que compromete a exatidão do produto entregue a seus consumidores (WANG; STRONG, 1996). *Pipelines* de dados maduros tratam defeitos dessa natureza com verificações automatizadas executadas antes da publicação (SCHELTER et al., 2018; BRECK et al., 2019) e com a retenção dos registros reprovados em quarentena, em lugar do descarte silencioso. A proposta deste trabalho é aplicar essa disciplina à saída de um LLM: cada aresta extraída é tratada como registro que só é publicado no grafo se aprovado por controles de qualidade.

Dois controles complementares são investigados. O primeiro explora a consistência entre amostras: o que o modelo de fato extrai do texto tende a reaparecer quando a extração é repetida com amostragem estocástica, ao passo que confabulações variam entre execuções. O princípio fundamenta a entropia semântica (KUHN; GAL; FARQUHAR, 2023; FARQUHAR et al., 2024), medida derivada da Teoria da Informação (SHANNON, 1948), e métodos de detecção de alucinação baseados em amostragem (MANAKUL; LIUSIE; GALES, 2023). O segundo é a validação estrutural, que verifica, entre outras regras, a integridade referencial: uma aresta que aponta para um artigo inexistente é inválida por construção, do mesmo modo que uma chave estrangeira sem correspondente em um banco de dados relacional (ELMASRI; NAVATHE, 2018). Em vez de recorrer à autoavaliação do próprio modelo, cuja fragilidade na ausência de retroalimentação externa foi demonstrada por Huang et al. (2024), ambos os controles fornecem sinais externos, quantificáveis e auditáveis.

A capacidade de avaliar o próprio estado de conhecimento antes de afirmar algo corresponde, em termos cognitivos, a uma função de monitoramento metacognitivo (FLAVELL, 1979; ALMEIDA, 2018). O controle por consistência implementa um análogo algorítmico dessa função: não um julgamento do modelo sobre si mesmo, mas uma medida externa da estabilidade de suas próprias afirmações.

Para endereçar o problema, a pesquisa adota a *Design Science Research* (DSR), paradigma voltado à construção e à avaliação rigorosa de artefatos destinados à resolução de problemas práticos (HEVNER et al., 2004; DRESCH; LACERDA; MIGUEL, 2015). O artefato é um *pipeline* organizado em arquitetura medalhão (ARMBRUST et al., 2021): a camada bronze preserva os documentos originais com registro de proveniência; a camada silver os converte em registros estruturados por artigo, com verificações de integridade; e a camada gold publica as arestas aprovadas em banco de dados de grafos, mantendo as reprovadas em quarentena. O modelo de linguagem é executado localmente, em equipamento de uso pessoal, o que impõe o uso de modelos de menor porte submetidos a quantização (MIAO et al., 2025) e dispensa a transmissão de documentos a provedores externos, requisito frequente em instituições reguladas.

A avaliação privilegia a objetividade da medida. Entre as relações possíveis em um grafo normativo, escolheu-se a remissão entre dispositivos por possuir verdade de referência inequívoca: a remissão está ou não está no texto, o que permite mensurar alucinações sem recorrer a julgamento automatizado. O artefato é comparado a configurações que isolam a contribuição de cada controle e a uma linha de base determinística por regras, mensurando-se a precisão, a revocação e, pelo arcabouço de predição seletiva (EL-YANIV; WIENER, 2010; GEIFMAN; UZIEL; EL-YANIV, 2019), a capacidade do sinal de consistência de separar arestas corretas de arestas alucinadas.

### 1.1 Problema de pesquisa

LLMs empregados na construção de grafos de conhecimento a partir de textos normativos produzem arestas plausíveis que podem não ter sustentação no texto de origem. Em contexto regulatório, uma aresta alucinada é mais danosa que uma aresta ausente: a ausência é recuperável pela consulta à fonte, ao passo que a aresta falsa induz conclusões erradas sobre o impacto de mudanças normativas e propaga-se a toda análise que a utilize. Coloca-se, portanto, o problema de dotar o processo de construção de controles de qualidade capazes de impedir a publicação de arestas não sustentadas, ao menor custo possível em arestas corretas descartadas.

### 1.2 Pergunta de pesquisa

Em que medida a mitigação de alucinações, por consistência entre múltiplas extrações e por validação estrutural, melhora a precisão de um grafo de conhecimento regulatório construído por um LLM, e a que custo de revocação?

### 1.3 Objetivo geral

Projetar, implementar e avaliar, sob o paradigma da *Design Science Research*, um *pipeline* de engenharia de dados que construa, com modelo de linguagem executado localmente, o grafo de remissões entre os normativos que disciplinam a atividade de intermediação de valores mobiliários, submetendo cada aresta extraída a controles de qualidade que mitiguem alucinações antes de sua publicação, no contexto de uma assessoria de investimentos em transição para corretora de valores.

### 1.4 Objetivos específicos

a) constituir corpus auditável dos normativos da Comissão de Valores Mobiliários que disciplinam a intermediação, a verificação da adequação ao perfil do cliente e a prevenção à lavagem de dinheiro, registrando, para cada documento, origem, data de captura, data de conferência da vigência e resumo criptográfico SHA-256;

b) estruturar o corpus em registros por artigo, com verificação automática da integridade da sequência de dispositivos e registro das alterações indicadas no texto consolidado;

c) elaborar gabarito das remissões entre dispositivos por anotação manual apoiada por pré-anotação baseada em regras;

d) implementar a extração de remissões por LLM e os controles de qualidade por consistência entre amostras e por validação estrutural, com quarentena das arestas reprovadas;

e) calibrar o limiar de consistência em subconjunto de validação disjunto do subconjunto de teste;

f) avaliar o artefato quanto à precisão, à revocação e à capacidade discriminativa do sinal de consistência, comparando-o a configurações que isolam cada controle e a uma linha de base por regras;

g) demonstrar o uso do grafo resultante em consultas de análise de impacto regulatório e discutir sua incorporação à plataforma de dados da organização estudada.

### 1.5 Hipóteses

Formula-se, como hipótese confirmatória, que os controles de qualidade elevam a precisão do grafo:

- **H₀:** a precisão do artefato com ambos os controles não é superior à precisão da extração única sem controle.
- **H₁:** a precisão do artefato com ambos os controles é superior à precisão da extração única sem controle.

Como hipótese secundária, avalia-se o mecanismo:

- **H₀′:** a consistência entre amostras não discrimina arestas corretas de arestas alucinadas, isto é, o ganho normalizado sobre a curva de risco e cobertura não é superior ao esperado sob ordenação aleatória.
- **H₁′:** a consistência entre amostras discrimina arestas corretas de arestas alucinadas.

A hipótese secundária é testada somente se a confirmatória for rejeitada (procedimento hierárquico de sequência fixa), o que mantém em 5% a taxa de erro do tipo I do conjunto de testes. As hipóteses e os critérios de decisão são declarados antes da execução sobre o subconjunto de teste.

### 1.6 Estrutura do trabalho

A seção 2 apresenta o referencial teórico em cinco eixos, correspondentes às palavras-chave: os modelos de linguagem e o fenômeno da alucinação, os grafos de conhecimento, a consistência entre amostras como medida de incerteza, a engenharia e a qualidade de dados, e as métricas de avaliação. A seção 3 detalha o método, abrangendo o delineamento da pesquisa, os requisitos do artefato, o corpus, o gabarito, a implementação e o desenho experimental. A seção 4 apresenta e discute os resultados e suas implicações para a organização estudada, e a seção 5 consolida as considerações finais, as limitações e a agenda de pesquisa futura.

---

## 2 REFERENCIAL TEÓRICO

A fundamentação a seguir organiza-se em cinco eixos. A subseção 2.1 caracteriza os modelos de linguagem e o fenômeno da alucinação. A subseção 2.2 apresenta os grafos de conhecimento e sua construção por LLMs. A subseção 2.3 fundamenta a consistência entre amostras como medida de incerteza, a partir da entropia semântica. A subseção 2.4 trata da engenharia e da qualidade de dados, que fornecem o enquadramento de controle. A subseção 2.5 apresenta as métricas que tornam possível avaliar o artefato.

### 2.1 Modelos de Linguagem e o Fenômeno da Alucinação

**Mantenha o texto da v11 (p. 7–8), com estas trocas:**

| Onde (v11) | Está | Troque por |
|---|---|---|
| p. 7 | "(MARKOV, 2006), servindo de base para a modelagem estocástica e, mais tarde, para a reorganização de matrizes tipográficas em agrupamentos associativos (MULLANEY, 2012)" | "(MARKOV, 2006), cujo trabalho original, de 1913, fundou a modelagem estocástica de sequências" (sai MULLANEY; revisão F3/F4) |
| p. 7 | "(BENGIO, 2003)", "(VASWANI, 2017)", "(BROWN, 2020)" | "(BENGIO et al., 2003)", "(VASWANI et al., 2017)", "(BROWN et al., 2020)" (D1) |
| p. 7 | "emergiram habilidades de raciocínio a partir de poucas amostras (*few-shot learning*)" | "emergiu a capacidade de aprendizado em contexto a partir de poucos exemplos (*few-shot learning*)" (F2) |
| p. 7 | "Touvron et al. (2023) demonstraram que otimizações arquiteturais permitem a um modelo de 13 bilhões de parâmetros superar, em tarefas de raciocínio de senso comum, modelos proprietários uma ordem de grandeza maiores." | "Touvron et al. (2023) demonstraram que o treinamento com volume maior de dados públicos permite a um modelo de 13 bilhões de parâmetros superar, na maioria dos *benchmarks* avaliados, o GPT-3, com 175 bilhões." (F1) |
| p. 7–8 | "A execução local é operacionalizada por motores de inferência [...] como o GGUF, sucessor padrão do GGML (GERGANOV, 2022)." | "A execução local é operacionalizada por motores de inferência, como o Ollama (OLLAMA, 2026), que aplicam técnicas de quantização de pesos e utilizam formatos otimizados de serialização, como o GGUF." (sai GERGANOV; F5) |
| p. 8 | "cujo mecanismo central visa calcular estatisticamente o *token* mais provável" | "que a cada passo estima a distribuição de probabilidade do próximo *token*, da qual o *token* seguinte é escolhido, seja o mais provável (decodificação gulosa), seja por amostragem controlada pela temperatura" (G16) |
| p. 8 | "(DANG, 2026)" e "(ALANSARI, 2026)" | "(DANG et al., 2026)" e "(ALANSARI; LUQMAN, 2026)" (D1) |

**Acrescente ao fim da subseção:**

A literatura distingue a alucinação intrínseca, que contradiz a fonte fornecida ao modelo, da extrínseca, que acrescenta conteúdo que a fonte não permite verificar (JI et al., 2023). Farquhar et al. (2024) delimitam ainda um subconjunto de especial interesse, as confabulações: erros arbitrários, que variam quando a mesma pergunta é repetida e que, por isso, podem ser detectados pela dispersão entre amostras. Na extração de relações, a alucinação manifesta-se como relação espúria, sem sustentação no texto de origem, e distingue-se da omissão, em que uma relação existente deixa de ser extraída (GHANEM; CRUZ, 2025). É sobre essa forma de alucinação, observável e mensurável contra um gabarito, que o presente trabalho atua.

### 2.2 Grafos de Conhecimento

Um grafo de conhecimento é um grafo destinado a acumular e a transmitir conhecimento sobre o mundo real, no qual os nós representam entidades de interesse e as arestas representam relações entre essas entidades (HOGAN et al., 2021). Diferentemente de uma tabela, que privilegia os atributos de cada registro, o grafo privilegia as conexões entre registros, e é essa ênfase que o torna adequado a domínios cuja informação relevante reside nas relações.

Entre os modelos de dados disponíveis para representar grafos, destaca-se o grafo de propriedades, adotado por sistemas gerenciadores como o Neo4j. Nesse modelo, nós e arestas possuem rótulos, que indicam seu tipo, e propriedades, pares de chave e valor que os descrevem; as arestas são direcionadas e tipadas (ROBINSON; WEBBER; EIFREM, 2015). Consultas são expressas por padrões: em vez de juntar tabelas por chaves, como em um banco relacional, descreve-se o caminho que se deseja encontrar, inclusive caminhos de comprimento variável, o que torna natural a pergunta "o que depende, direta ou indiretamente, deste elemento?".

Matematicamente, um grafo dirigido com *n* nós pode ser descrito por sua matriz de adjacência *A*, de dimensão *n* × *n*, cujo elemento *a*ᵢⱼ vale um quando existe aresta do nó *i* para o nó *j* e zero caso contrário. Duas propriedades dessa representação fundamentam as consultas empregadas neste trabalho. A primeira é que o elemento (*i*, *j*) da potência *A*ᵏ contabiliza os passeios de comprimento *k* entre *i* e *j*; logo, o nó *j* é alcançável a partir de *i* em até *k* passos quando o elemento correspondente de *A* + *A*² + … + *A*ᵏ é positivo. A segunda é que a soma da coluna *j* de *A* fornece o grau de entrada do nó *j*, isto é, quantos nós apontam para ele, medida elementar de centralidade.

> **Para você.** Três dispositivos: *a* remete a *b*, e *b* remete a *c*.
> *A* = [[0,1,0], [0,0,1], [0,0,0]] (linha = origem, coluna = destino).
> *A*² = *A*·*A* = [[0,0,1], [0,0,0], [0,0,0]]. O 1 na posição (*a*, *c*) diz que existe um caminho de 2 passos de *a* até *c*: se *c* mudar, *a* é afetado indiretamente.
> Grau de entrada de *c* = soma da coluna *c* de *A* = 0 + 1 + 0 = 1.
> No Cypher, `-[:REMETE_A*1..3]->` é exatamente "*A* + *A*² + *A*³ tem elemento positivo". O Neo4j faz a travessia sem montar a matriz, mas a matemática é a mesma.

O domínio normativo possui estrutura de grafo intrínseca. Dispositivos remetem a outros dispositivos, normas alteram e revogam normas anteriores, e o significado de um artigo frequentemente depende do artigo a que ele remete. A busca por similaridade textual, base dos sistemas de geração aumentada por recuperação (LEWIS et al., 2020), não representa essas dependências estruturais: dois dispositivos podem ser textualmente distintos e normativamente inseparáveis. Representar as remissões como arestas permite formular a análise do impacto de uma alteração normativa como travessia (os dispositivos afetados por uma mudança no artigo *j* são aqueles a partir dos quais *j* é alcançável) e estimar a importância relativa de um dispositivo por seu grau de entrada.

A construção de grafos de conhecimento a partir de texto decompõe-se, tradicionalmente, em reconhecimento de entidades e extração de relações, tarefas antes resolvidas por regras ou por modelos supervisionados treinados em corpora anotados. Para textos jurídicos em português, conjuntos anotados como o LeNER-Br (LUZ DE ARAUJO et al., 2018) evidenciam tanto a viabilidade quanto o custo dessa abordagem, que exige anotação extensa para cada novo tipo de entidade. Os LLMs alteraram esse cenário: instruídos em linguagem natural, extraem entidades e relações sem treinamento específico, o que reduz drasticamente o custo de construção (PAN et al., 2024; ZHU et al., 2024). A contrapartida é a alucinação: uma relação extraída por LLM pode não ter sustentação no texto de origem e, uma vez inserida no grafo, deixa de ser distinguível das relações corretas.

A avaliação de grafos construídos por LLMs consolidou, por isso, dois modos de falha complementares: a alucinação, relação espúria inserida no grafo, e a omissão, relação existente no texto que não foi extraída (GHANEM; CRUZ, 2025). Os dois modos estão em tensão: um extrator conservador omite mais e alucina menos, e um extrator permissivo faz o oposto. A mesma tensão se estabelece entre exatidão e completude na engenharia de dados (subseção 2.4) e entre risco e cobertura na predição seletiva (subseção 2.5), e é ela que este trabalho mensura.

A qualidade do grafo condiciona também as aplicações construídas sobre ele. Abordagens recentes de recuperação aumentada por grafos (EDGE et al., 2024) empregam LLMs para construir grafos a partir de documentos e, em seguida, utilizam esses grafos para fundamentar respostas. Arestas alucinadas na etapa de construção convertem-se, nessa arquitetura, em fundamentação falsa na etapa de resposta, razão adicional para que o controle de qualidade ocorra antes da publicação do grafo, e não depois.

### 2.3 Consistência entre Amostras e Entropia Semântica

**Mantenha da v11 (p. 9–12):** o parágrafo histórico (Clausius → Shannon), a Equação de Shannon, o parágrafo da entropia semântica com o exemplo do D+2, a Equação da entropia semântica e o parágrafo do estimador discreto. Faça estas trocas:

| Onde (v11) | Está | Troque por |
|---|---|---|
| p. 10 | "tendo Gibbs (1879) posteriormente formalizado a noção de energia livre e a tendência ao equilíbrio." | apague a oração (sai GIBBS e, com ele, o problema do ano; F10) |
| p. 10 | "seu logaritmo resulta em número negativo [...] grandeza estritamente não negativa" | "seu logaritmo é não positivo [...] grandeza não negativa" (F9) |
| p. 10 | "seguindo a convenção da fonte primária adotada na subseção seguinte" | "seguindo a convenção da fonte primária apresentada adiante nesta subseção (FARQUHAR et al., 2024)" (G21) |
| p. 10 | "*n* indica o número total de resultados possíveis" | "*J* indica o número total de resultados possíveis", com *J* também na equação (G20: *n* passa a ser o número de arestas) |
| p. 11 | "[...] atestando a robustez da saída." | "[...] o que indica baixa incerteza do modelo quanto ao significado da resposta, sem garantir sua correção." (I16) |
| p. 11 | "configurando forte indício de alucinação factual." | "configurando indício de confabulação, subconjunto das alucinações em que o erro varia entre amostras." (I16) |
| p. 11–12 | "Essa escolha é deliberada e decorre da restrição de hardware [...] no motor de inferência local adotado." | "Adota-se a variante discreta, proposta por Farquhar et al. (2024) para cenários de caixa-preta, por operar exclusivamente sobre o texto das amostras, o que torna o mecanismo independente do motor de inferência e das probabilidades internas do modelo." (I3) |
| p. 12 | Equação 4 (normalizada) e os dois parágrafos seguintes (normalização e *plug-in*) | **apague** e ponha no lugar os parágrafos abaixo |

Quando a saída do modelo é estruturada, a noção de equivalência semântica simplifica-se. Na extração de remissões, cada remissão é identificada pelo par formado pela norma e pelo artigo citados, após normalização. Duas remissões extraídas em amostras distintas são equivalentes se seus identificadores normalizados coincidem, verificação que dispensa o julgamento de implicação bidirecional exigido quando as saídas são texto livre (KUHN; GAL; FARQUHAR, 2023).

Sejam *M* o número de amostras geradas para um mesmo artigo *a* e *K*ⱼ(*a*) o conjunto de remissões normalizadas extraídas na *j*-ésima amostra. Para cada remissão candidata *k*, o escore de consistência é dado pela equação (3), na qual a função indicadora 𝟙[·] vale um quando a condição entre colchetes é verdadeira e zero caso contrário. O escore é a frequência relativa com que o modelo afirma a remissão, estimador discreto da probabilidade dessa afirmação.

```latex
s(k) = \frac{1}{M}\sum_{j=1}^{M} \mathbb{1}\left[\, k \in K_j(a) \,\right] \qquad (3)
```

Cada remissão candidata particiona as *M* amostras em dois agrupamentos, as que a afirmam e as que não a afirmam, e a entropia dessa partição, dada pela equação (4), é a entropia semântica de uma variável binária: nula quando todas as amostras concordam e máxima, igual a ln 2, quando se dividem igualmente. A entropia, contudo, é simétrica: uma remissão afirmada por todas as amostras e outra afirmada por nenhuma apresentam a mesma entropia nula, embora apenas a primeira deva ser publicada. Para a decisão de publicação adota-se, por isso, o próprio escore, que preserva o sentido da concordância: a aresta é publicada quando *s*(*k*) ≥ τ, sendo τ um limiar calibrado empiricamente. As equações (3) e (4) são adaptações elaboradas pelo autor a partir de Farquhar et al. (2024).

```latex
H\big(s(k)\big) = -\,s(k)\ln s(k) \;-\; \big(1 - s(k)\big)\ln\big(1 - s(k)\big) \qquad (4)
```

> **Para você: a conta.** *M* = 5. A remissão "art. 9º da Lei 9.613" aparece nas amostras 1, 2 e 4.
> *s* = 3/5 = 0,6.
> *H*(0,6) = −0,6 · ln 0,6 − 0,4 · ln 0,4 = −0,6 · (−0,5108) − 0,4 · (−0,9163) = 0,3065 + 0,3665 = **0,6730 nats**, perto do máximo ln 2 = 0,6931: o modelo está quase dividido.
> Com *s* = 1 (5 de 5), *H* = 0. Com *s* = 0,2 (1 de 5), *H* = 0,5004.
> **Por que não usar *H* para decidir:** *s* = 0,2 e *s* = 0,8 têm a mesma entropia (0,5004), mas uma remissão que aparece em 4 de 5 amostras merece ser publicada e uma que aparece em 1 de 5, não. A entropia mede *quanto* o modelo discorda; o escore diz *para que lado*.
> **Pergunta provável da banca:** "*s* = 1 garante que a aresta está certa?" Não. Garante só que o modelo é consistente. Erro sistemático passa com *s* = 1, e é por isso que existe a validação estrutural.

O princípio de que a concordância entre amostras indica o conhecimento efetivo do modelo, e a discordância indica confabulação, fundamenta também a autoconsistência no raciocínio (WANG et al., 2023) e a detecção de alucinações por amostragem sem acesso às probabilidades internas do modelo (MANAKUL; LIUSIE; GALES, 2023). Com ele herda-se a limitação central já discutida: a consistência mensura a estabilidade das afirmações, e não sua veracidade. Um modelo que erra sempre da mesma forma atribui escore máximo a uma remissão inexistente. É essa limitação que motiva a segunda camada de controle, a validação estrutural, que não depende do comportamento do modelo.

### 2.4 Engenharia de Dados e Qualidade de Dados

A engenharia de dados ocupa-se da construção de processos, denominados *pipelines*, que ingerem dados de fontes heterogêneas, transformam-nos e os disponibilizam para consumo. Em plataformas do tipo *lakehouse*, consolidou-se a organização desses processos em camadas sucessivas de refinamento, conhecida como arquitetura medalhão (ARMBRUST et al., 2021): a camada bronze armazena os dados como chegaram da fonte, de forma imutável; a camada silver contém dados limpos, tipados e conformados; e a camada gold disponibiliza modelos prontos para consumo. A separação tem propósito de controle: cada passagem de camada é um ponto em que a qualidade pode ser verificada e, se necessário, reprocessada a partir da camada anterior, sem retorno à fonte.

Em ambientes regulados, soma-se a esse propósito a exigência de rastreabilidade. A procedência de um dado, isto é, de onde ele veio e por quais transformações passou, é objeto de estudo próprio na área de bancos de dados (BUNEMAN; KHANNA; TAN, 2001), e sua preservação permite responder, a qualquer tempo, de qual versão da fonte derivou determinado resultado. Um mecanismo elementar de procedência é o resumo criptográfico: uma função como a SHA-256 associa a cada arquivo uma sequência de 256 bits que se altera completamente diante de qualquer modificação no conteúdo, de modo que o registro do resumo no momento da captura prova, posteriormente, qual versão do documento foi processada.

> **Para você: o que a banca pode perguntar sobre o SHA-256.** Três propriedades importam: (1) é determinístico (mesmo arquivo, mesmo resumo); (2) tem efeito avalanche (mudar uma vírgula muda cerca de metade dos 256 bits); (3) é resistente a colisão (achar dois arquivos com o mesmo resumo é computacionalmente inviável: são 2²⁵⁶ ≈ 10⁷⁷ resumos possíveis). Ele **não criptografa** nada, porque não há como voltar do resumo ao arquivo. Ele só prova a identidade da versão.

A qualidade de dados é tradicionalmente decomposta em dimensões. No estudo empírico de Wang e Strong (1996), conduzido a partir da perspectiva dos consumidores de dados, a exatidão (*accuracy*) e a completude (*completeness*) figuram entre as dimensões centrais, a primeira pertencente à categoria de qualidade intrínseca e a segunda à de qualidade contextual. Aplicadas a um grafo, as duas dimensões correspondem aos dois modos de falha descritos na subseção 2.2: uma aresta alucinada compromete a exatidão, e uma aresta omitida compromete a completude. A correspondência é operacional: a precisão mede a exatidão das arestas publicadas, e a revocação mede sua completude (subseção 2.5).

A verificação dessas dimensões em *pipelines* de produção é realizada por restrições declarativas avaliadas automaticamente sobre cada lote de dados antes de sua publicação, de modo análogo aos testes unitários do software, porém aplicados aos dados (SCHELTER et al., 2018; BRECK et al., 2019). Entre as restrições clássicas, provenientes dos bancos de dados relacionais, a integridade referencial exige que todo valor de chave estrangeira corresponda a uma chave primária existente na tabela referenciada (ELMASRI; NAVATHE, 2018). Em um grafo de remissões, cada aresta comporta-se como chave estrangeira: aponta para um dispositivo que deve existir. Uma aresta para um artigo inexistente é, portanto, inválida por construção, independentemente de qualquer julgamento sobre o conteúdo.

Duas práticas complementam a verificação. A primeira é a quarentena: registros reprovados não são descartados silenciosamente, mas retidos à parte com o motivo da reprovação, o que preserva a possibilidade de auditoria e de reprocessamento. A segunda é a reconciliação entre camadas, que confere se a contagem de registros é preservada ao longo do processo: todo registro que entra em uma etapa deve sair publicado ou retido, e nunca simplesmente desaparecer. Ambas convertem falhas silenciosas em falhas visíveis, princípio que este trabalho estende à saída de um modelo de linguagem, tratada como dado de origem não confiável e sujeita às mesmas verificações aplicadas a qualquer fonte externa.

### 2.5 Avaliação: Precisão, Revocação e Predição Seletiva

A avaliação de um extrator de relações compara o conjunto de arestas extraídas com um gabarito. Cada aresta extraída presente no gabarito é um verdadeiro positivo (VP); cada aresta extraída ausente do gabarito, um falso positivo (FP), que neste trabalho corresponde a uma alucinação; e cada aresta do gabarito não extraída, um falso negativo (FN), ou omissão. A partir dessas contagens definem-se a precisão, a revocação e a medida F1, dadas pelas equações (5) a (7) (MANNING; RAGHAVAN; SCHÜTZE, 2008). A precisão é a fração das arestas publicadas que estão corretas, e seu complemento, 1 − *P*, é a taxa de alucinação; a revocação é a fração das arestas do gabarito que foram recuperadas; e a F1, média harmônica de ambas, penaliza o desequilíbrio entre elas.

```latex
P = \frac{VP}{VP + FP} \qquad (5) \qquad\qquad R = \frac{VP}{VP + FN} \qquad (6) \qquad\qquad F_1 = \frac{2\,P\,R}{P + R} \qquad (7)
```

> **Para você: a conta.** O gabarito tem 10 arestas. O sistema publicou 9, das quais 8 corretas. Então VP = 8, FP = 1, FN = 10 − 8 = 2.
> *P* = 8/9 = 0,889 (11,1% de alucinação) · *R* = 8/10 = 0,800 · *F*₁ = 2 · 0,889 · 0,800 / 1,689 = **0,842**.
> Atalho que você pode mostrar na banca: *F*₁ = 2·VP / (2·VP + FP + FN) = 16 / 19 = 0,842. Sai da mesma fórmula substituindo *P* e *R*.
> Por que média **harmônica** e não aritmética: com *P* = 1 e *R* = 0,01 (publicou 1 aresta certa de 100), a aritmética dá 0,505, que parece razoável; a harmônica dá 0,0198, que denuncia o sistema inútil.

Controles que rejeitam arestas tendem a elevar a precisão e a reduzir a revocação. Avaliar um controle apenas pela precisão incorreria na mesma distorção que afeta a avaliação de sistemas dotados de abstenção pela exatidão média: no limite, um controle que rejeitasse quase todas as arestas e publicasse apenas as mais óbvias registraria precisão próxima de cem por cento, sem utilidade prática. Por essa razão, precisão e revocação são sempre reportadas conjuntamente.

Para avaliar o sinal de consistência independentemente de um limiar específico, emprega-se o arcabouço de predição seletiva (EL-YANIV; WIENER, 2010). Considera-se o conjunto das *n* arestas candidatas, isto é, das remissões extraídas em pelo menos uma amostra, cada qual com escore *s*ᵢ e indicador *e*ᵢ, que vale um quando a aresta é alucinada e zero quando consta do gabarito. A cobertura *c*(τ), equação (8), é a fração das candidatas aceitas sob o limiar τ, e o risco *r*(τ), equação (9), é a fração de alucinações entre as aceitas; *r*(τ) é indefinido quando nenhuma candidata é aceita.

```latex
c(\tau) = \frac{1}{n}\sum_{i=1}^{n}\mathbb{1}[\,s_i \ge \tau\,] \qquad (8) \qquad\qquad
r(\tau) = \frac{\sum_{i=1}^{n} e_i\,\mathbb{1}[\,s_i \ge \tau\,]}{\sum_{i=1}^{n}\mathbb{1}[\,s_i \ge \tau\,]} \qquad (9)
```

As duas grandezas estão em tensão: reduzir o limiar aumenta a cobertura, o que é desejável, mas tende a aumentar também o risco, pois passam a ser aceitas arestas sobre as quais o modelo foi menos consistente. Um sinal de incerteza é informativo se, para uma mesma cobertura, produzir risco inferior ao que se obteria aceitando as candidatas em ordem aleatória, isto é, se as rejeições recaírem preferencialmente sobre as arestas alucinadas.

Para resumir a curva em um único valor, adota-se a área sob a curva de risco e cobertura (AURC), equação (10) (GEIFMAN; UZIEL; EL-YANIV, 2019). Ordenadas as candidatas por consistência decrescente, *r*₍ₖ₎ denota o risco entre as *k* primeiras; como o escore discreto produz muitos empates, *r*₍ₖ₎ é tomado como o valor esperado sob desempate aleatório. Valores menores indicam melhor desempenho. Dois valores de referência permitem a interpretação: sob ordenação aleatória, o risco esperado é constante e igual à taxa global de alucinação ε, de modo que AURC_aleat = ε; sob ordenação ideal, que posicionasse as *n*_c arestas corretas antes de todas as alucinadas, obtém-se AURC\*. O ganho normalizado *G*, equação (11), situa o sinal entre esses extremos: *G* = 0 equivale ao acaso, *G* = 1 ao ordenador ideal, e valores negativos indicam ordenação pior que a aleatória.

```latex
\mathrm{AURC} = \frac{1}{n}\sum_{k=1}^{n} r_{(k)} \qquad (10) \qquad\qquad
G = \frac{\mathrm{AURC}_{\mathrm{aleat}} - \mathrm{AURC}}{\mathrm{AURC}_{\mathrm{aleat}} - \mathrm{AURC}^{*}},
\quad \mathrm{AURC}^{*} = \frac{1}{n}\sum_{k=n_c+1}^{n}\frac{k-n_c}{k} \qquad (11)
```

Por fim, a incerteza amostral das métricas é estimada por reamostragem *bootstrap* (EFRON; TIBSHIRANI, 1993): o conjunto avaliado é reamostrado com reposição um grande número de vezes, a métrica é recalculada em cada reamostra, e os percentis 2,5 e 97,5 da distribuição resultante delimitam o intervalo de confiança de 95%. O procedimento dispensa suposições sobre a forma da distribuição. A unidade reamostrada deve respeitar a estrutura de dependência dos dados: como as arestas de um mesmo artigo não são independentes entre si (um artigo de redação ambígua tende a induzir várias alucinações simultâneas), reamostram-se artigos inteiros, e não arestas isoladas.

> **Para você: o bootstrap em uma frase.** Você não tem 10.000 corpora diferentes para ver o quanto a precisão variaria, então finge que tem: sorteia artigos *do seu próprio* conjunto, com reposição (o mesmo artigo pode sair duas vezes, outro pode não sair), recalcula a precisão e repete 10.000 vezes. A largura da nuvem de resultados é a sua incerteza. "Pareado" quer dizer que A3 e G0 são recalculados **sobre os mesmos artigos sorteados**, de modo que a dificuldade de cada artigo se cancela na diferença.

---

## 3 MÉTODO E MATERIAIS

Metodologicamente, este trabalho enquadra-se como pesquisa aplicada e empírica em Engenharia de Computação, conduzida sob o paradigma da DSR. O propósito primário é a concepção e a avaliação de um artefato tecnológico: um *pipeline* de engenharia de dados que constrói, com modelo de linguagem, o grafo de remissões entre normativos e submete cada aresta a controles de qualidade antes de publicá-la. As subseções seguintes detalham o delineamento da pesquisa, os requisitos do artefato, o corpus, o gabarito, a implementação e o desenho experimental.

### 3.1 Delineamento da Pesquisa

*[Mantenha o primeiro parágrafo da v11 (p. 16), trocando a última frase por:]* Entre as sete diretrizes de Hevner et al. (2004), destacam-se para este trabalho três: a relevância do problema, a avaliação do artefato e o rigor da pesquisa. *(F17)*

O ciclo de vida do artefato organiza-se em duas etapas. A primeira, de desenvolvimento e calibração, é conduzida sobre o subconjunto de validação: nela se verificam a viabilidade da extração, a qualidade da estruturação do corpus e o limiar de consistência, e seus resultados realimentam o projeto, o que caracteriza a iteração própria da DSR. A segunda, de avaliação confirmatória, é executada uma única vez sobre o subconjunto de teste, com todos os parâmetros previamente congelados, o que protege a avaliação final contra vazamento de dados. *(G13)*

### 3.2 Requisitos do Artefato

Os requisitos do artefato derivam de duas fontes declaradas. A primeira são as dimensões de qualidade de dados (WANG; STRONG, 1996), das quais decorrem os requisitos de exatidão e de completude das arestas publicadas. A segunda é o dever de rastreabilidade próprio do ambiente regulado, do qual decorrem os requisitos de proveniência dos documentos, de auditabilidade de cada decisão de publicação e de retenção, e não de descarte, das arestas reprovadas. O Quadro 1 relaciona cada requisito à sua origem, à sua implementação e à forma de verificação.

**Quadro 1 — Requisitos do artefato**

| Requisito | Origem | Implementação | Verificação |
|---|---|---|---|
| R1 Exatidão das arestas | qualidade intrínseca (WANG; STRONG, 1996) | consistência entre amostras e validação estrutural | precisão contra o gabarito |
| R2 Completude das arestas | qualidade contextual (WANG; STRONG, 1996) | múltiplas amostras; limiar calibrado | revocação contra o gabarito |
| R3 Proveniência | rastreabilidade | manifesto com origem, data de captura, vigência e SHA-256 | resumo recalculado a cada execução |
| R4 Integridade da estruturação | qualidade da camada silver | divisão por artigo; conferência da sequência | relatório de lacunas e repetições |
| R5 Auditabilidade | rastreabilidade | registro de cada chamada ao modelo (modelo, *digest*, versão do *prompt*, semente, temperatura, saída bruta) | reprocessamento sem nova chamada |
| R6 Falha visível | práticas de *pipelines* de dados | quarentena com motivo; reconciliação entre camadas | publicadas + quarentena = candidatas |
| R7 Soberania dos dados | ambiente regulado | modelo executado localmente | ausência de chamadas a serviços externos |

Fonte: Elaborado pelo autor (2026).

### 3.3 Corpus

O corpus é constituído pelos normativos da Comissão de Valores Mobiliários que passam a incidir diretamente sobre uma assessoria de investimentos quando ela se converte em corretora de valores. O recorte, definido previamente à anotação, compreende três eixos de conformidade: o dever de verificação da adequação dos produtos ao perfil do cliente (COMISSÃO DE VALORES MOBILIÁRIOS, 2021a), a intermediação de operações (COMISSÃO DE VALORES MOBILIÁRIOS, 2021b) e a prevenção à lavagem de dinheiro e ao financiamento do terrorismo (COMISSÃO DE VALORES MOBILIÁRIOS, 2021c). A norma que disciplina a atividade dos assessores de investimento (COMISSÃO DE VALORES MOBILIÁRIOS, 2023), relevante para a nova instituição como contratante de assessores, fica fora do recorte e é indicada como extensão na seção 5. Empregam-se os textos consolidados publicados pela autarquia, que incorporam as alterações posteriores, no caso da norma de prevenção à lavagem de dinheiro inclusive as promovidas em julho de 2026 (COMISSÃO DE VALORES MOBILIÁRIOS, 2026). O corpus é integralmente público: o trabalho não utiliza dados de clientes nem informações internas da organização, que não é identificada.

Para cada documento registra-se, em manifesto versionado junto ao código-fonte, o identificador da norma, o endereço eletrônico de origem, a data e a hora da captura, a data de conferência da vigência e o resumo SHA-256 do arquivo (camada bronze). O resumo é recalculado a cada execução, e qualquer divergência interrompe o processamento: normativos são alterados ao longo do tempo, e o registro é o que permite demonstrar sobre qual versão os resultados foram obtidos.

A camada silver converte cada documento em registros por artigo. O texto extraído do PDF passa por três tratamentos: a remoção de cabeçalhos e rodapés, identificados como linhas que se repetem em ao menos metade das páginas após a substituição dos dígitos; a recomposição de palavras hifenizadas na quebra de linha; e a separação das notas editoriais do texto consolidado, como "Redação dada pela Resolução CVM nº 245", que são retiradas do texto do artigo, por não constituírem remissões normativas, e preservadas como metadado de alteração. Os anexos são excluídos. Uma verificação automática confere se a numeração dos artigos é contínua, sem lacunas nem repetições, condição que detecta tanto artigos perdidos na extração quanto textos citados indevidamente incorporados.

### 3.4 Gabarito

O gabarito registra, para cada artigo do corpus, o conjunto de remissões que o texto efetivamente contém. Cada remissão é identificada pelo par formado pela norma e pelo artigo citados, ou apenas pela norma, quando a remissão se dirige a ela como um todo. A regra de anotação, declarada antes da anotação, inclui as remissões explícitas a artigos da mesma norma e de outras normas numeradas, inclusive as expressas em intervalos ("arts. 7º a 9º"), desmembradas em um item por artigo; e exclui as remissões ao próprio artigo (*caput*, parágrafos, incisos e alíneas dele mesmo), as menções à própria norma como um todo e as menções genéricas sem dispositivo identificável, como "regulamentação específica". A granularidade é o artigo: remissões a parágrafos e incisos são registradas no nível do artigo que os contém.

A anotação é apoiada por pré-anotação automática: um extrator baseado em regras sugere as remissões de cada artigo, e o anotador lê o texto integral, corrige a sugestão e marca o artigo como conferido; somente artigos conferidos integram o gabarito. O procedimento reduz o esforço de anotação, mas introduz risco de ancoragem, a tendência de aceitar a sugestão recebida, mitigado pela exigência de leitura integral e mensurado pelo número de remissões acrescentadas ou removidas em relação à sugestão. *[Se houver segundo anotador:]* Uma amostra de [VALOR]% dos artigos é anotada de forma independente por um segundo anotador, reportando-se a concordância pela medida F1 entre os dois conjuntos.

O conjunto de artigos é dividido, de forma estratificada por norma, em subconjunto de validação (30%) e subconjunto de teste (70%), com semente aleatória registrada. A lista de artigos do teste é registrada com seu resumo SHA-256 antes de qualquer execução, e o subconjunto de teste é utilizado uma única vez, na avaliação confirmatória. O tamanho desse subconjunto é determinado pelo corpus, pois compreende todos os artigos do recorte não destinados à validação, e a precisão das estimativas é expressa pelos intervalos de confiança.

### 3.5 Implementação do Artefato

A extração de remissões emprega o modelo Qwen2.5 de 3 bilhões de parâmetros, em versão instruída e quantizada em quatro bits (YANG et al., 2024), executado localmente pelo motor de inferência Ollama (OLLAMA, 2026) em computador portátil com processador Intel Core i5 de sétima geração e 20 GB de memória principal. A identificação imutável dos pesos (*digest*) é registrada a cada chamada, juntamente com a versão do *prompt*, a temperatura e a semente.

O modelo recebe, para cada artigo, a instrução de extração e o texto do artigo, identificado por norma e número, e devolve uma lista estruturada de remissões, cada qual com a norma citada, o artigo citado e o trecho do texto que a contém. A estrutura é imposta por esquema JSON aplicado pelo motor durante a geração. Saídas inválidas ou interrompidas pelo limite de *tokens* são registradas como falhas técnicas, contadas à parte e nunca interpretadas como ausência de remissões. Para cada artigo realizam-se uma extração com temperatura zero, que reproduz o uso usual de um LLM como extrator, e *M* = 5 extrações com temperatura 0,7, que fornecem as amostras do controle por consistência. As saídas brutas são preservadas, de modo que qualquer etapa posterior pode ser refeita sem nova chamada ao modelo.

Cada remissão extraída é normalizada para o identificador canônico da norma e do artigo e submetida à validação estrutural, composta por quatro regras aplicadas em ordem (Quadro 2). A primeira regra violada determina o motivo da reprovação.

**Quadro 2 — Regras de validação estrutural**

| Regra | Reprova quando | Defeito que detecta |
|---|---|---|
| V1 Formato | a norma ou o artigo não pode ser convertido em identificador canônico | saída malformada |
| V2 Autorremissão | a aresta aponta para o próprio artigo ou para a própria norma como um todo | violação da regra de anotação |
| V3 Ancoragem | o número do artigo citado, ou o da norma citada, não figura no texto do artigo de origem | número inventado |
| V4 Integridade referencial | a norma citada pertence ao corpus, mas o artigo citado não existe na camada silver | aresta para nó inexistente |

Fonte: Elaborado pelo autor (2026).

As regras V1 a V4 verificam condições necessárias, e não suficientes, de correção: uma remissão a artigo existente, cujo número figure no texto por outro motivo, é aprovada ainda que o texto não a contenha. São essas as remissões que o controle por consistência pode interceptar.

Calcula-se então, para cada remissão candidata, o escore de consistência sobre as amostras válidas (equação 3). A aresta é publicada se for aprovada na validação estrutural e se *s*(*k*) ≥ τ, sendo τ calibrado no subconjunto de validação. As arestas reprovadas são gravadas em quarentena com o motivo, e a reconciliação confere se o número de arestas publicadas, somado ao de arestas em quarentena, é igual ao número de candidatas.

As arestas publicadas são carregadas no banco de dados de grafos Neo4j (NEO4J, 2026), com nós para normas e para dispositivos e arestas dos tipos CONTÉM, REMETE_A e ALTERADO_POR, esta última derivada deterministicamente das notas editoriais do texto consolidado. A carga emprega a operação MERGE, que torna o processo idempotente: sua repetição não duplica nós nem arestas.

### 3.6 Desenho Experimental

A avaliação compara as sete configurações da Tabela 1. Todas, exceto a primeira, derivam do mesmo registro de extrações e diferem apenas quanto aos controles aplicados, o que elimina variação de geração entre as comparações e permite atribuir as diferenças observadas aos controles.

**Tabela 1 — Configurações comparadas**

| Config. | Extração | Consistência | Validação | Papel na análise |
|---|---|---|---|---|
| REGEX | regras | — | — | linha de base determinística |
| G0 | LLM, extração única (T = 0) | não | não | uso usual do LLM; referência da hipótese confirmatória |
| G1 | LLM, extração única (T = 0) | não | sim | validação sem amostragem |
| A0 | LLM, união das *M* amostras | não | não | conjunto de candidatas |
| A1 | LLM, *M* amostras | sim | não | contribuição isolada da consistência |
| A2 | LLM, *M* amostras | não | sim | contribuição isolada da validação |
| A3 | LLM, *M* amostras | sim | sim | artefato completo |

Fonte: Elaborada pelo autor (2026).

O limiar τ é calibrado no subconjunto de validação, escolhendo-se, entre os *M* valores possíveis (1/*M*, 2/*M*, …, 1), o que maximiza a medida F1 da configuração A3; em caso de empate, adota-se o maior limiar, mais conservador. O critério é declarado antes da calibração, e o limiar é congelado antes do acesso ao subconjunto de teste.

A hipótese confirmatória compara a precisão de A3 à de G0 no subconjunto de teste. A diferença Δ = *P*(A3) − *P*(G0) é estimada com intervalo de confiança por *bootstrap* pareado: em cada uma de *B* = 10.000 reamostras, sorteiam-se com reposição artigos do subconjunto de teste, e as duas precisões são recalculadas sobre os mesmos artigos, preservando o pareamento. Rejeita-se H₀ ao nível de 5% se o percentil 5 da distribuição de Δ for positivo (teste unilateral). Com o mesmo procedimento, reporta-se a diferença de revocação, que quantifica o custo do controle. Além da significância estatística, a relevância prática é avaliada pela comparação do intervalo com a diferença mínima de interesse de cinco pontos percentuais, declarada antes da execução. Os conceitos de erro do tipo I, de teste unilateral e de nível descritivo seguem Montgomery e Runger (2012).

A hipótese secundária é testada somente se a confirmatória for rejeitada. Sobre as arestas candidatas do subconjunto de teste, calcula-se o ganho normalizado *G* (equação 11), com intervalo de confiança por *bootstrap* de artigos; rejeita-se H₀′ se o percentil 5 for positivo. Como complemento, reporta-se o nível descritivo do teste de permutação, no qual os indicadores *e*ᵢ são embaralhados 10.000 vezes, preservando-se os escores. Por pressupor permutabilidade entre arestas, que a dependência dentro de cada artigo viola parcialmente, o teste de permutação não substitui a decisão por *bootstrap*.

São exploratórias, e assim reportadas: as comparações de A3 com A1 e A2 (contribuição de cada controle), com G1 e com REGEX; o ganho normalizado calculado apenas sobre as candidatas aprovadas na validação, que indica se a consistência acrescenta informação à validação; e a taxonomia das alucinações, que classifica cada aresta alucinada segundo a regra que a reprovou ou, para as publicadas, segundo o tipo de erro (norma trocada, artigo vizinho ao correto ou remissão inventada). Os parâmetros do experimento são consolidados na Tabela 2.

**Tabela 2 — Parâmetros do experimento** *(preencher no congelamento; o código grava quase tudo em `extracoes.jsonl`, `tau.json` e `requirements-lock.txt`)*

| Parâmetro | Valor |
|---|---|
| Modelo / quantização / *digest* | Qwen2.5-3B-Instruct / Q4_K_M / [digest] |
| Motor de inferência / versão | Ollama [X.Y.Z] |
| Janela de contexto / limite de saída | 4.096 / 768 *tokens* |
| *M* / temperatura das amostras / temperatura da extração única | 5 / 0,7 / 0 |
| Semente base | 2026 |
| Versão do *prompt* (SHA-256, 12 caracteres) | [PROMPT_SHA] |
| Normas / artigos | Res. CVM 30, 35 e 50 / [N] |
| Validação / teste / semente da divisão | 30% / 70% / 2026 |
| Limiar τ | [VALOR] |
| Reamostras *bootstrap* / permutações | 10.000 / 10.000 |
| α / diferença mínima de interesse | 0,05 unilateral / 0,05 |
| Bibliotecas | Python [x], numpy [x], scipy [x], pypdf [x] |

Fonte: Elaborada pelo autor (2026).

---

## 4 RESULTADOS E DISCUSSÃO *(molde: escreva por cima)*

### 4.1 Corpus e gabarito

O corpus totalizou [VALOR] artigos ([VALOR] da Resolução CVM nº 30, [VALOR] da nº 35 e [VALOR] da nº 50). A verificação de sequência [não apontou lacunas nem repetições / apontou … corrigidas por …]. As notas editoriais identificaram [VALOR] artigos alterados, dos quais [VALOR] pela Resolução CVM nº 245, de 2026. O gabarito registrou [VALOR] remissões, das quais [VALOR]% dirigidas a outras normas. Em relação à pré-anotação, o anotador acrescentou [VALOR] remissões e removeu [VALOR]. O subconjunto de validação reuniu [VALOR] artigos e o de teste, [VALOR]. O limiar calibrado foi τ = [VALOR].

### 4.2 Precisão e revocação

*[Tabela 3 = `resultados_teste.md`, já formatada com vírgula decimal.]*

Sem controle, a extração única (G0) apresentou precisão de [VALOR]: [VALOR]% das arestas que ela publicaria eram alucinadas. O artefato completo (A3) elevou a precisão para [VALOR] (Δ = [VALOR]; IC 95%: [VALOR] a [VALOR]; *p* = [VALOR]), resultado que [permite / não permite] rejeitar H₀ ao nível de 5%. O custo foi de [VALOR] pontos de revocação (IC 95%: [VALOR] a [VALOR]). [Compare o intervalo com a diferença mínima de 0,05.] Quanto à origem do ganho, a consistência isolada (A1) [...], e a validação isolada (A2) [...]. A linha de base por regras alcançou precisão de [VALOR] e revocação de [VALOR], [discuta].

### 4.3 O sinal de consistência

*[Figura 1 = `risco_cobertura_teste.png`.]*

Entre as [VALOR] arestas candidatas, [VALOR]% eram alucinadas. O ganho normalizado foi *G* = [VALOR] (IC 95%: [VALOR] a [VALOR]; *p* da permutação = [VALOR]), o que [permite / não permite] rejeitar H₀′. Calculado apenas sobre as candidatas aprovadas na validação, *G* = [VALOR], o que indica que a consistência [acrescenta / não acrescenta] informação à validação estrutural.

### 4.4 Taxonomia das alucinações

*[Tabela 4: motivo · número · % das alucinações, a partir de `taxonomia` em `resultados_teste.json`.]* Discuta: qual regra barrou mais? O que passou mesmo errado, e por que nenhuma regra poderia barrar (consistência ≠ verdade)? Dê dois exemplos reais, com o trecho do artigo.

### 4.5 Demonstração: análise de impacto

*[As três consultas Cypher do `codigo-grafo/README.md`, com o resultado e um print do Neo4j Browser.]* O caso da Resolução CVM nº 245, de 2026: [VALOR] dispositivos alterados e [VALOR] dispositivos que remetem a eles, isto é, os que uma equipe de conformidade precisaria revisar.

### 4.6 Implicações para a organização

A transição de assessoria para corretora impõe à organização estudada a estruturação, em prazo curto, de capacidades que antes eram providas pelo intermediário. Os resultados deste trabalho informam essa estruturação em três frentes.

A primeira é a conformidade. O grafo de remissões converte a pergunta "o que muda para a instituição quando a CVM altera esta norma?" em consulta executável, como demonstrado na subseção 4.5 para a alteração de julho de 2026. Se as políticas e os procedimentos internos forem modelados como nós ligados aos dispositivos que implementam, o grafo passa a indicar também quais controles internos precisam ser revistos a cada mudança normativa.

A segunda é o uso de modelos de linguagem. Uma instituição em estruturação tende a recorrer a LLMs para resumir normas, classificar documentos e apoiar o atendimento. O resultado central do trabalho, em que [VALOR]% das arestas extraídas sem controle eram alucinadas e os controles reduziram essa taxa a [VALOR]%, indica que a saída de um LLM deve ser tratada como dado de origem não confiável, sujeita às mesmas verificações, à mesma quarentena e à mesma rastreabilidade aplicadas a qualquer fonte externa. O padrão implementado no artefato é transferível a essas aplicações.

A terceira é a plataforma de dados. A arquitetura medalhão adotada no artefato é a mesma empregada em plataformas do tipo *lakehouse* [confirme com o gestor se pode dizer que é a arquitetura em implantação na organização], e os controles estruturais correspondem a expectativas de qualidade declaráveis nessas plataformas. O Quadro 3 sintetiza aplicações de grafos e de engenharia de dados que decorrem dessa base, ordenadas pela dependência de dados internos; elas constituem proposta de continuidade, e não resultado avaliado neste trabalho.

**Quadro 3 — Aplicações de grafos e de engenharia de dados para a organização (proposta)**

| Aplicação | Pergunta de negócio | Dados necessários | Situação |
|---|---|---|---|
| Grafo de conformidade | quais dispositivos e controles internos uma alteração normativa afeta? | normativos públicos e políticas internas | avaliado neste trabalho (parte pública) |
| Linhagem de dados | se uma fonte falhar, quais relatórios e indicadores ficam comprometidos? | metadados da plataforma de dados | proposta |
| Visão consolidada do cliente | quais contas e pessoas formam um mesmo grupo familiar ou econômico? | cadastro de clientes, sujeito à Lei Geral de Proteção de Dados Pessoais (BRASIL, 2018) | proposta |
| Concentração por emissor | qual a exposição das carteiras a um mesmo emissor ou grupo econômico? | posições e dados públicos de emissores | proposta |
| PLD/FTP em rede | quais contas compartilham endereço, telefone ou beneficiário? | dados cadastrais e transacionais | proposta |

Fonte: Elaborado pelo autor (2026).

> **Para você.** Esta seção responde à sua pergunta sobre como grafos e engenharia de dados ajudam a empresa a ganhar capacidades de fintech, sem prometer o que o TCC não mede. A ordem do quadro é também uma ordem de implantação sensata no trabalho: a linhagem você já pode fazer com as tabelas de sistema do Unity Catalog, sem tocar em dado de cliente.

### 4.7 Discussão

Responda por escrito, com os números: (1) o ganho de precisão compensa a perda de revocação para o uso pretendido (análise de impacto, em que uma dependência falsa custa mais que uma dependência ausente)? (2) O que o resultado **não** permite afirmar: um único modelo, uma quantização, um recorte da CVM, e apenas remissões. (3) Se as regras venceram em precisão, por que o CQ estudado ainda importa (porque generaliza para relações sem forma regular)? (4) O que a taxonomia ensina para quem constrói grafos com LLM numa instituição financeira em estruturação, como a organização estudada?

---

## 5 CONSIDERAÇÕES FINAIS *(estrutura; complete com os resultados)*

Este trabalho investigou em que medida controles de qualidade, por consistência entre múltiplas extrações e por validação estrutural, mitigam alucinações na construção, por modelo de linguagem, de um grafo de remissões entre os normativos que regem a intermediação de valores mobiliários, no contexto de uma assessoria de investimentos em transição para corretora de valores. Para tanto, projetou-se e implementou-se, sob o paradigma da *Design Science Research*, um *pipeline* em arquitetura medalhão no qual cada aresta extraída é tratada como registro sujeito a verificação antes de sua publicação, e avaliou-se o artefato contra gabarito anotado manualmente. [Síntese dos resultados de H₁ e H₁′.]

A pesquisa oferece três contribuições. Do ponto de vista do **artefato**, disponibiliza *pipeline* reprodutível que constrói grafo de conhecimento regulatório com modelo executado localmente, com controle de qualidade, quarentena e rastreabilidade de cada decisão. Do ponto de vista **metodológico**, propõe protocolo de avaliação de grafos construídos por LLMs que não depende de julgamento automatizado, ancorado em relação de verdade objetiva e em configurações que isolam cada controle. Do ponto de vista **aplicado**, demonstra o uso do grafo na análise de impacto de alteração normativa real, a Resolução CVM nº 245, de 2026, e delineia sua incorporação à conformidade e à plataforma de dados de uma assessoria de investimentos em transição para corretora de valores.

O trabalho está sujeito a limitações que circunscrevem o alcance de suas conclusões. A primeira é conceitual: a consistência mensura a estabilidade das afirmações do modelo, e não sua veracidade, de modo que erros sistemáticos não são interceptados por esse controle. A segunda diz respeito ao escopo da relação: a remissão foi escolhida por possuir verdade de referência objetiva, e relações semânticas, como a atribuição de obrigações a sujeitos, envolvem ambiguidade que pode alterar o desempenho dos controles. A terceira refere-se à confiabilidade do gabarito, elaborado por anotador único com apoio de pré-anotação por regras, sujeita a viés de ancoragem [mitigado por …]. A quarta é de validade externa: os resultados referem-se a um modelo, a uma quantização, a um equipamento e a um recorte normativo da CVM, e sua generalização requer replicação. A quinta decorre da estruturação do corpus, dependente da qualidade da extração de texto dos PDFs, com exclusão dos anexos.

Cinco direções de pesquisa decorrem do trabalho. A primeira é a extensão a relações semânticas, como obrigações e definições, com ontologia de sujeitos regulados. A segunda é o emprego do grafo validado como base de recuperação aumentada por grafos, de modo a fundamentar respostas em relações verificadas. A terceira é a incorporação das normas modificadoras como documentos do corpus, o que exige tratar o texto citado em seu interior. A quarta é a implantação dos controles como expectativas de qualidade em plataforma *lakehouse* de produção, aproximando o artefato da operação de engenharia de dados de instituições financeiras. A quinta é a incorporação ao grafo das políticas e dos controles internos da instituição e da norma dos assessores de investimento (COMISSÃO DE VALORES MOBILIÁRIOS, 2023), o que converteria o grafo em instrumento de gestão das obrigações regulatórias da nova corretora.

---

## REFERÊNCIAS

### Mantêm-se da v11 (continuam citadas)

ALANSARI; LUQMAN (2026) · ALMEIDA (2018) · BENGIO et al. (2003) · BROWN et al. (2020) · CHEN et al. (2025)¹ · CLAUSIUS (1865) · DANG et al. (2026) · DRESCH; LACERDA; MIGUEL (2015) · EL-YANIV; WIENER (2010) · FARQUHAR et al. (2024) · HEVNER et al. (2004) · HUANG et al. (atualizar, ver abaixo) · LEWIS et al. (2020) · MARKOV (2006) · MIAO et al. (2025) · MONTGOMERY; RUNGER (2012) · NYAMSUREN (2025) · SHANNON (1948) · TOUVRON et al. (2023) · VASWANI et al. (2017).

¹ CHEN só fica se você mantiver, em 2.1 ou 2.2, a frase sobre o conhecimento estático dos LLMs. Se ela sair, CHEN sai também.

**Correções nessas referências (revisão de 04/10, D2 e F8):** HEVNER: troque a URL pelo DOI 10.2307/25148625 · BENGIO: URL https://www.jmlr.org/papers/v3/bengio03a.html · MARKOV: acrescente "Publicado originalmente em 1913." · HUANG: a versão publicada é da ICLR 2024, então use a referência abaixo e cite "(HUANG et al., 2024)".

### Saem (deixaram de ser citadas)

ES et al. (2024) · GAO et al. (2023) · GERGANOV (2022) · GIBBS (1879) · HONG et al. (2024) · KIM et al. (2026) · MULLANEY (2012) · RAGHAVAN; GIRIDHAR (2026) · RAO et al. (1995) · REIMERS; GUREVYCH (2019) · SAATY (1990) · SALTON (1971) · SHINN et al. (2023) · TAIPALUS (2024) · WOOLDRIDGE; JENNINGS (1995) · WU et al. (2024) · YAO et al. (2022).

### Entram (formato ABNT; ⚠️ = confira o detalhe indicado antes de fechar)

ARMBRUST, Michael; GHODSI, Ali; XIN, Reynold; ZAHARIA, Matei. Lakehouse: a new generation of open platforms that unify data warehousing and advanced analytics. *In*: CONFERENCE ON INNOVATIVE DATA SYSTEMS RESEARCH, 11., 2021. **Proceedings** [...]. [*S. l.*]: CIDR, 2021. Disponível em: https://vldb.org/cidrdb/2021/lakehouse-a-new-generation-of-open-platforms-that-unify-data-warehousing-and-advanced-analytics.html. Acesso em: __ out. 2026.

ARNER, Douglas W.; BARBERIS, Jànos; BUCKLEY, Ross P. FinTech, RegTech, and the reconceptualization of financial regulation. **Northwestern Journal of International Law & Business**, v. 37, n. 3, p. 371-413, 2017. Disponível em: https://scholarlycommons.law.northwestern.edu/njilb/vol37/iss3/2. Acesso em: __ out. 2026. ⚠️ página final

BRASIL. **Lei nº 13.709, de 14 de agosto de 2018**. Lei Geral de Proteção de Dados Pessoais (LGPD). Brasília, DF: Presidência da República, 2018. Disponível em: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm. Acesso em: __ out. 2026.

BRECK, Eric; POLYZOTIS, Neoklis; ROY, Sudip; WHANG, Steven Euijong; ZINKEVICH, Martin. Data validation for machine learning. *In*: CONFERENCE ON MACHINE LEARNING AND SYSTEMS, 2., 2019, Stanford. **Proceedings** [...]. [*S. l.*]: MLSys, 2019. Disponível em: https://research.google/pubs/data-validation-for-machine-learning/. Acesso em: __ out. 2026.

BUNEMAN, Peter; KHANNA, Sanjeev; TAN, Wang-Chiew. Why and where: a characterization of data provenance. *In*: INTERNATIONAL CONFERENCE ON DATABASE THEORY, 8., 2001, London. **Proceedings** [...]. Berlin: Springer, 2001. p. 316-330. (Lecture Notes in Computer Science, v. 1973). DOI: 10.1007/3-540-44503-X_20.

COMISSÃO DE VALORES MOBILIÁRIOS (Brasil). **Resolução CVM nº 30, de 11 de maio de 2021**. Dispõe sobre o dever de verificação da adequação dos produtos, serviços e operações ao perfil do cliente. Rio de Janeiro: CVM, 2021a. Disponível em: https://conteudo.cvm.gov.br/legislacao/resolucoes/resol030.html. Acesso em: __ out. 2026. ⚠️ copie a ementa oficial

COMISSÃO DE VALORES MOBILIÁRIOS (Brasil). **Resolução CVM nº 35, de 26 de maio de 2021**. Estabelece normas e procedimentos a serem observados na intermediação de operações realizadas com valores mobiliários em mercados regulamentados [...]. Rio de Janeiro: CVM, 2021b. Disponível em: https://conteudo.cvm.gov.br/legislacao/resolucoes/resol035.html. Acesso em: __ out. 2026. ⚠️ ementa oficial

COMISSÃO DE VALORES MOBILIÁRIOS (Brasil). **Resolução CVM nº 50, de 31 de agosto de 2021**. Dispõe sobre a prevenção à lavagem de dinheiro, ao financiamento do terrorismo e ao financiamento da proliferação de armas de destruição em massa – PLD/FTP no âmbito do mercado de valores mobiliários [...]. Texto consolidado. Rio de Janeiro: CVM, 2021c. Disponível em: https://conteudo.cvm.gov.br/legislacao/resolucoes/resol050.html. Acesso em: __ out. 2026. ⚠️ ementa oficial

COMISSÃO DE VALORES MOBILIÁRIOS (Brasil). **Resolução CVM nº 178, de 14 de fevereiro de 2023**. Dispõe sobre a atividade de assessor de investimento [...]. Rio de Janeiro: CVM, 2023. Disponível em: https://conteudo.cvm.gov.br/legislacao/resolucoes/resol178.html. Acesso em: __ out. 2026. ⚠️ ementa oficial

COMISSÃO DE VALORES MOBILIÁRIOS (Brasil). **Resolução CVM nº 245, de 1º de julho de 2026**. Altera a Resolução CVM nº 50, de 31 de agosto de 2021 [...]. Rio de Janeiro: CVM, 2026. Disponível em: https://conteudo.cvm.gov.br/legislacao/resolucoes/resol245.html. Acesso em: __ out. 2026. ⚠️ ementa oficial

EDGE, Darren *et al*. From local to global: a graph RAG approach to query-focused summarization. **arXiv**, 2404.16130, 2024. Disponível em: https://arxiv.org/abs/2404.16130. Acesso em: __ out. 2026.

EFRON, Bradley; TIBSHIRANI, Robert J. **An introduction to the bootstrap**. New York: Chapman & Hall, 1993.

ELMASRI, Ramez; NAVATHE, Shamkant B. **Sistemas de banco de dados**. 7. ed. São Paulo: Pearson, 2018. ⚠️ ano da edição brasileira que você consultar

*(Opcional: só se o nome da empresa for autorizado.)* GIL, Pedro. Lifetime chega a R$ 30 bilhões e vira corretora para fazer em quatro anos mais do que fez em 15. **Exame**, São Paulo, 20 ago. 2026. Disponível em: https://exame.com/insight/lifetime-chega-a-r-30-bilhoes-e-vira-corretora-para-fazer-em-quatro-anos-o-que-nao-fez-em-15/p. Acesso em: __ out. 2026. ⚠️ a seção "Insight" da Exame pode ser conteúdo de marca; se houver comunicado oficial da empresa ou do Banco Central, prefira-o

FLAVELL, John H. Metacognition and cognitive monitoring: a new area of cognitive-developmental inquiry. **American Psychologist**, v. 34, n. 10, p. 906-911, 1979. DOI: 10.1037/0003-066X.34.10.906.

GEIFMAN, Yonatan; UZIEL, Guy; EL-YANIV, Ran. Bias-reduced uncertainty estimation for deep neural classifiers. *In*: INTERNATIONAL CONFERENCE ON LEARNING REPRESENTATIONS, 7., 2019, New Orleans. **Proceedings** [...]. [*S. l.*]: ICLR, 2019. Disponível em: https://arxiv.org/abs/1805.08206. Acesso em: __ out. 2026.

GHANEM, Hussam; CRUZ, Christophe. Enhancing knowledge graph construction: evaluating with emphasis on hallucination, omission, and graph similarity metrics. **arXiv**, 2502.05239, 2025. Disponível em: https://arxiv.org/abs/2502.05239. Acesso em: __ out. 2026.

HOGAN, Aidan *et al*. Knowledge graphs. **ACM Computing Surveys**, v. 54, n. 4, art. 71, p. 1-37, 2021. DOI: 10.1145/3447772.

HUANG, Jie *et al*. Large language models cannot self-correct reasoning yet. *In*: INTERNATIONAL CONFERENCE ON LEARNING REPRESENTATIONS, 12., 2024, Vienna. **Proceedings** [...]. [*S. l.*]: ICLR, 2024. Disponível em: https://arxiv.org/abs/2310.01798. Acesso em: __ out. 2026.

JI, Ziwei *et al*. Survey of hallucination in natural language generation. **ACM Computing Surveys**, v. 55, n. 12, art. 248, p. 1-38, 2023. DOI: 10.1145/3571730.

KUHN, Lorenz; GAL, Yarin; FARQUHAR, Sebastian. Semantic uncertainty: linguistic invariances for uncertainty estimation in natural language generation. *In*: INTERNATIONAL CONFERENCE ON LEARNING REPRESENTATIONS, 11., 2023, Kigali. **Proceedings** [...]. [*S. l.*]: ICLR, 2023. Disponível em: https://arxiv.org/abs/2302.09664. Acesso em: __ out. 2026.

LUZ DE ARAUJO, Pedro Henrique *et al*. LeNER-Br: a dataset for named entity recognition in Brazilian legal text. *In*: INTERNATIONAL CONFERENCE ON COMPUTATIONAL PROCESSING OF THE PORTUGUESE LANGUAGE, 13., 2018, Canela. **Proceedings** [...]. Cham: Springer, 2018. p. 313-323. (Lecture Notes in Computer Science, v. 11122). DOI: 10.1007/978-3-319-99722-3_32.

MANAKUL, Potsawee; LIUSIE, Adian; GALES, Mark J. F. SelfCheckGPT: zero-resource black-box hallucination detection for generative large language models. *In*: CONFERENCE ON EMPIRICAL METHODS IN NATURAL LANGUAGE PROCESSING, 2023, Singapore. **Proceedings** [...]. [*S. l.*]: ACL, 2023. p. 9004-9017. Disponível em: https://aclanthology.org/2023.emnlp-main.557/. Acesso em: __ out. 2026.

MANNING, Christopher D.; RAGHAVAN, Prabhakar; SCHÜTZE, Hinrich. **Introduction to information retrieval**. Cambridge: Cambridge University Press, 2008.

NEO4J. **Neo4j graph database**. Versão [5.x]. [*S. l.*]: Neo4j, 2026. Disponível em: https://neo4j.com. Acesso em: __ out. 2026.

OLLAMA. **Ollama**. Versão [X.Y.Z]. [*S. l.*]: GitHub, 2026. Disponível em: https://github.com/ollama/ollama. Acesso em: __ out. 2026.

PAN, Shirui *et al*. Unifying large language models and knowledge graphs: a roadmap. **IEEE Transactions on Knowledge and Data Engineering**, v. 36, n. 7, p. 3580-3599, 2024. DOI: 10.1109/TKDE.2024.3352100.

ROBINSON, Ian; WEBBER, Jim; EIFREM, Emil. **Graph databases**: new opportunities for connected data. 2. ed. Sebastopol: O'Reilly, 2015.

SCHELTER, Sebastian *et al*. Automating large-scale data quality verification. **Proceedings of the VLDB Endowment**, v. 11, n. 12, p. 1781-1794, 2018. DOI: 10.14778/3229863.3229867.

WANG, Richard Y.; STRONG, Diane M. Beyond accuracy: what data quality means to data consumers. **Journal of Management Information Systems**, v. 12, n. 4, p. 5-33, 1996. DOI: 10.1080/07421222.1996.11518099.

WANG, Xuezhi *et al*. Self-consistency improves chain of thought reasoning in language models. *In*: INTERNATIONAL CONFERENCE ON LEARNING REPRESENTATIONS, 11., 2023, Kigali. **Proceedings** [...]. [*S. l.*]: ICLR, 2023. Disponível em: https://arxiv.org/abs/2203.11171. Acesso em: __ out. 2026.

YANG, An *et al*. Qwen2.5 technical report. **arXiv**, 2412.15115, 2024. Disponível em: https://arxiv.org/abs/2412.15115. Acesso em: __ out. 2026.

ZHU, Yuqi *et al*. LLMs for knowledge graph construction and reasoning: recent capabilities and future opportunities. **World Wide Web**, v. 27, art. 58, 2024. Disponível em: https://arxiv.org/abs/2305.13168. Acesso em: __ out. 2026. ⚠️ volume, número do artigo e DOI: se não confirmar, cite como preprint ("**arXiv**, 2305.13168, 2023")

**Antes de fechar:** confira cada citação contra a lista (cada citação tem referência, e cada referência é citada) e confirme com o orientador a versão da NBR 10520 adotada pelo curso (2023: só a inicial em maiúscula nas citações; revisão de 04/10, D4).

---

## Verifique-se (matemática da defesa)

1. Uma remissão aparece em 4 das 5 amostras e outra em 1 das 5. As duas têm a mesma entropia binária? Qual delas o artefato publica com τ = 0,6?
2. Prove que *F*₁ = 2·VP / (2·VP + FP + FN) a partir das equações (5) a (7).
3. No grafo *a* → *b* → *c* → *d*, qual potência de *A* tem 1 na posição (*a*, *d*)? O que isso significa para a análise de impacto de uma mudança em *d*?
4. Por que AURC_aleat = ε, sem depender da forma da curva?

<details><summary>Respostas</summary>

1. Sim. *H*(0,8) = *H*(0,2) = 0,5004 nats, porque a entropia é simétrica em torno de 0,5. Com τ = 0,6 o artefato publica a de *s* = 0,8 (se ela passar na validação) e manda a de *s* = 0,2 para a quarentena. É o exemplo que justifica decidir pelo escore e não pela entropia.
2. *F*₁ = 2*PR*/(*P*+*R*). Com *P* = VP/(VP+FP) e *R* = VP/(VP+FN): o numerador é 2·VP²/[(VP+FP)(VP+FN)] e o denominador, VP·[(VP+FN) + (VP+FP)]/[(VP+FP)(VP+FN)]. Dividindo, os produtos (VP+FP)(VP+FN) se cancelam e sobra 2·VP²/(VP·(2VP+FP+FN)) = 2·VP/(2VP+FP+FN). ∎
3. *A*³. Há um caminho de 3 passos de *a* até *d*, então *a* depende indiretamente de *d*: uma mudança em *d* precisa ser revisada também em *a*, embora *a* não cite *d*. É isso que `-[:REMETE_A*1..3]->` encontra.
4. Com ordenação aleatória, as *k* primeiras candidatas são uma amostra aleatória do conjunto, e a fração esperada de alucinadas em qualquer amostra aleatória é a fração global, ε. Se cada *r*₍ₖ₎ tem esperança ε, a média deles (a AURC) também tem.

</details>
