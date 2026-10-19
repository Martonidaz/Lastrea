# Revisão do artigo do TCC

**Documento revisado:** *Arquitetura RAG multiagente com controle de incerteza semântica em infraestrutura local restrita: um artefato DSR para consulta a normativos do mercado de capitais* (TCC_11_artigo_completo.pdf, 27 p.)
**Data da revisão:** 04/10/2026
**Escopo:** consistência interna, método, estatística, matemática, fundamentação, ABNT e redação.

As páginas citadas são as do PDF. Cada item traz: **onde** está, **o que** está errado, **por que** está errado (com a matemática aberta quando for o caso) e **como corrigir**, quase sempre com texto pronto para colar.

## Legenda de gravidade

| Marca | Significado |
|---|---|
| 🔴 **Crítico** | Compromete a validade da conclusão ou é o tipo de falha que a banca usa para reprovar. Corrija antes de rodar o experimento. |
| 🟠 **Importante** | Inconsistência técnica ou lacuna de especificação. A banca nota; o texto fica frágil. |
| 🟡 **Menor** | Fundamentação imprecisa, ABNT, redação. |

---

## Sumário executivo: os 8 pontos que mais importam

1. 🔴 **O teste da seção 3.5 não testa a hipótese da seção 1.5** (C1). A H₀ fala de *discriminação* (ganho normalizado contra ordenação aleatória); a seção 3.5 faz um Wilcoxon de B3 contra B2 na *exatidão*. São perguntas diferentes.
2. 🔴 **Na exatidão, a abstenção correta vale o mesmo que o erro** (C2). Comparar B3 com B2 pelo acerto 0/1 não premia exatamente o que o mecanismo faz, que é evitar a resposta errada. Isso contradiz a premissa central do próprio artigo.
3. 🔴 **A métrica primária é binária (0/1), mas o texto a trata como contínua em [0,1]** (C3). Wilcoxon, teste t e delta de Cliff não são as ferramentas certas para dados binários pareados.
4. 🔴 **A recusa feita pelo próprio gerador não é tratada** (C6), e a definição de eᵢ precisa ficar explícita para os estratos C e D e para o "corrigir" do estrato D (C5). Sem isso, risco, cobertura e AURC não podem ser calculados de forma inequívoca.
5. 🔴 **Falta declarar o critério de calibração do limiar** (C9); e a hipótese secundária é relatada como "significativa a 5%" sem procedimento que controle o erro tipo I (C7).
6. 🟠 **"2 GB de memória RAM" (p. 4 e 6) contra "2 GB de memória de vídeo" (p. 1, 18 e 24)** (I1).
7. 🟠 **O agrupamento por representante é o algoritmo original de Kuhn, Gal e Farquhar (2023), e não uma otimização do autor.** Esse artigo nem está nas referências (I2).
8. 🟠 **Faltam modelo, motor, versões, M, T, k, N e o recorte temático** (I9). Sem eles o experimento não é reprodutível, e reprodutibilidade é exatamente o que o artigo promete.

A seção [Proposta consolidada para a seção 3.5](#proposta-consolidada-para-a-seção-35) traz o desenho estatístico reescrito, que resolve C1 a C4, C7 e C9 de uma só vez.

---

## Pontos fortes (para calibrar o tamanho do problema)

O artigo é ambicioso e, em vários aspectos, mais rigoroso que a média de TCCs. Isto deve ser **mantido**:

- separação validação/teste com o teste congelado, declarada antes da execução;
- estratos C e D (perguntas não respondíveis), sem os quais o mecanismo de abstenção não teria o que detectar;
- manifesto com SHA-256 dos normativos;
- crítica correta à exatidão média em sistemas com abstenção e adoção da predição seletiva;
- ganho normalizado sobre a AURC, com as duas referências (aleatória e ideal);
- limitações honestas (plug-in, transitividade, autoconsistência ≠ veracidade);
- escolha de uma métrica primária que não depende de LLM-juiz.

Os problemas abaixo estão quase todos **na ligação entre essas boas ideias**, e não nas ideias em si.

---

## 🔴 A. Erros críticos de método e estatística

### C1. O teste confirmatório não corresponde à hipótese confirmatória

**Onde:** p. 6 (H₀/H₁) × p. 20–22 (seção 3.5).

**O que diz:**
- p. 6: *"H₀: a entropia semântica normalizada não discrimina respostas corretas de respostas incorretas, isto é, o ganho normalizado sobre a curva de risco e cobertura não supera o esperado sob ordenação aleatória."*
- p. 22: *"a comparação entre B3 e B2 na métrica primária constitui o único teste confirmatório"*, feita com Wilcoxon unilateral pareado.

**Por que está errado:** a H₀ é uma afirmação sobre a **ordenação** produzida por uₙ (a entropia): consultas com SE alta são mais propensas a erro? Ela não depende de limiar. O Wilcoxon B3 × B2 compara **uma decisão operacional** (com um θ específico) em exatidão. Rejeitar um não implica rejeitar o outro:

- SE pode discriminar bem (ganho alto) e mesmo assim B3 perder para B2 na exatidão, por causa de C2;
- B3 pode "ganhar" de B2 só porque o conjunto tem 40% de perguntas não respondíveis, mesmo que SE não discrimine nada dentro das respondíveis.

**Correção:** o teste confirmatório deve ser o que a H₀ descreve: um **teste de permutação sobre o ganho normalizado G**. A **AUROC**, com teste de Mann-Whitney, testa a mesma hipótese nula (u independente de e) com **outra estatística**, que pode levar a outra conclusão. Por isso ela entra só como **complemento**, para comparar com a literatura, e não substitui o teste declarado.

> Exemplo verificado: com u = 0; 0,1; …; 0,9, os vetores de erro e = (1,0,0,0,0,0,1,1,1,1) e e = (0,0,0,0,1,1,1,1,1,0) têm a **mesma** AUROC (0,80) e o mesmo p de Mann-Whitney (0,075). Mas G vale 0,29 (p de permutação = 0,28) no primeiro e 0,77 (p = 0,03) no segundo. A AURC pesa muito um erro entre as consultas de **menor** incerteza (o "confiantemente errado"), justamente o caso mais grave em conformidade; a AUROC só conta pares.

Texto pronto em [Proposta consolidada](#proposta-consolidada-para-a-seção-35).

---

### C2. Na exatidão, a abstenção correta vale o mesmo que o erro

**Onde:** p. 21–22 (métrica primária na comparação B3 × B2) e p. 22–23 (resultado *"diferença de [VALOR] pontos percentuais"*).

**Por que está errado:** se B3 for obtido aplicando o limiar **às mesmas M amostras de B2** (recomendado; ver a Proposta consolidada e o guia, fase 8.1), então, quando B3 responde, a resposta é idêntica à de B2: mesma resposta modal. Declare isso no artigo: hoje a p. 20 diz apenas que ambas *"geram o mesmo número de amostras"*, e a Tabela 2 não diz que as amostras são reutilizadas. Assim, B3 só difere de B2 nas consultas em que se abstém por entropia. Veja o que acontece em cada caso, com acerto ∈ {0, 1}:

| Consulta em que B3 se abstém | Acerto de B2 | Acerto de B3 | Diferença B3 − B2 |
|---|---|---|---|
| Respondível, B2 **acertava** | 1 | 0 (não citou nada) | **−1** (custo: perdeu uma resposta boa) |
| Respondível, B2 **errava** | 0 | 0 | **0** ← o mecanismo evitou um erro e **não ganhou nada** |
| Não respondível (C/D) | 0 | 1 (recusa era o esperado) | **+1** |

A linha do meio é o problema: o caso que justifica o artigo inteiro (*"uma resposta incorreta entregue com aparência de certeza é mais danosa que a ausência de resposta"*, p. 1 e 5) recebe **zero**. Na exatidão, errar e abster-se valem o mesmo (0). A métrica contradiz a premissa de assimetria do próprio trabalho.

**Correção (escolha uma e declare antes de rodar):**

1. **Recomendada:** tornar a comparação B3 × B2 **exploratória** e usar como confirmatório o teste de C1. A comparação operacional vira a curva risco–cobertura com o ponto de operação θ marcado.
2. Se quiser manter B3 × B2 como confirmatório, troque a exatidão por uma **utilidade com custo assimétrico**:

   $$U_i = \begin{cases} +1 & \text{resposta entregue e correta}\\ 0 & \text{abstenção}\\ -c & \text{resposta entregue e errada} \end{cases}\qquad c > 0$$

   Com isso, B3 − B2 vale −1 quando a abstenção custou uma resposta boa e **+c** quando evitou um erro. A utilidade de B3 supera a de B2 se e somente se, entre as consultas em que B3 se absteve **por entropia** (isto é, em que B2 entregou resposta), a fração que B2 teria errado supera 1/(1+c). As recusas do gerador são comuns a B2 e B3, valem 0 na diferença e não entram nessa conta. Isso é um **teste binomial exato** simples. Com c = 1, a abstenção "se paga" se acertar o alvo mais de 50% das vezes; com c = 3, basta mais de 25%. O valor de c precisa ser justificado (ver C10: o AHP pode fornecê-lo).

---

### C3. A métrica primária é binária, e os testes escolhidos são para dados contínuos

**Onde:** p. 22: *"considerando que as pontuações se distribuem no intervalo fechado entre zero e um com acumulação nos extremos, adota-se o teste de postos sinalizados de Wilcoxon"*; *"delta de Cliff"*; *"o teste paramétrico equivalente é executado em paralelo"*.

**Por que está errado:**
- O acerto de fundamentação de **uma** consulta é 0 ou 1. Não existe 0,37. "Acumulação nos extremos" descreve uma variável contínua; aqui só há os extremos.
- A diferença pareada de duas variáveis 0/1 só assume −1, 0 ou +1. O Wilcoxon descarta os zeros; como todos os |d| restantes valem 1, todos recebem o **mesmo posto médio**, (n′+1)/2, e a estatística passa a depender só do número de diferenças positivas. O Wilcoxon degenera no **teste do sinal**, que para dados binários pareados é o **teste de McNemar**. Use McNemar diretamente: é o nome correto e a banca reconhece.
- O **delta de Cliff** é tamanho de efeito para **amostras independentes**. Para dados pareados, o tamanho de efeito do Wilcoxon é a **correlação rank-biserial pareada**: r = (T₊ − T₋)/(T₊ + T₋). Para McNemar, use a **diferença de proporções pareada com IC** ou a razão de chances dos discordantes, b/c.
- Rodar o teste t "em paralelo" e tratar a divergência como "achado a ser discutido" abre um **jardim de caminhos bifurcados**: dois testes para uma mesma pergunta, com a interpretação decidida depois. Se mantiver, chame de **análise de sensibilidade** e diga que a decisão é tomada **somente** pelo teste declarado.

**Correção:** comparações pareadas binárias (B1 × B0, B2 × B1) → **McNemar exato unilateral**. Utilidade (se adotar C2, opção 2) → **Wilcoxon** com rank-biserial pareada, ou o binomial descrito em C2. O teste t sai, ou fica rotulado como sensibilidade.

---

### C4. A Equação 9 está inconsistente com o teste unilateral e não serve ao teste confirmatório

**Onde:** p. 21–22 (Equações 8 e 9).

**Problemas:**

1. **Unilateral × bilateral:** o teste é declarado **unilateral**, mas a fórmula usa z_{α/2}. Para teste unilateral, o termo é z_{1−α} (1,645 para α = 0,05), e não z_{1−α/2} (1,960). Exemplo com s_d = 0,6, δ = 0,15 e poder de 80%:
   - fórmula como está (bilateral): n = ((1,960 + 0,842) · 0,6 / 0,15)² = **126**;
   - fórmula correta (unilateral): n = ((1,645 + 0,842) · 0,6 / 0,15)² = **99**.
2. **Wilcoxon ≠ teste t:** a fórmula é a do teste t/z pareado. Para usá-la com Wilcoxon, divida pela eficiência relativa assintótica mínima, 0,864, o que é conservador: 99 / 0,864 → **115**.
3. **Não dimensiona o teste confirmatório correto (C1):** a permutação sobre G não é uma diferença de médias. O caminho rigoroso é **simulação de poder do próprio teste de permutação a partir do piloto**: reamostram-se os pares (uᵢ, eᵢ) do ciclo exploratório em tamanho n, aplica-se a permutação sobre G em cada repetição (500 repetições com 500 permutações bastam) e conta-se a fração de rejeições. **Não** use o Mann-Whitney como atalho: os dois testes têm poderes diferentes. Numa verificação com SE discreta, o Mann-Whitney indicou poder de 0,8 com n ≈ 40, enquanto a permutação sobre G só chegou a 0,8 perto de n ≈ 80; em outros cenários a diferença pode ir no sentido oposto. Atenção também à unidade: o n da simulação conta **candidatas** (consultas cuja resposta modal tem status RESPONDE, as únicas com eᵢ); o teste precisa de ⌈n / f⌉ itens, sendo f a fração de candidatas observada na validação.
4. **δ**, que a p. 17 diz ser fundamentada nos pesos do AHP (*"fundamentam a estipulação da diferença mínima de interesse prático empregada no dimensionamento amostral"*), enquanto a p. 21 diz só *"estipulada previamente à execução"*: ver C10.
5. **s em vez de s_d:** a Equação 8 calcula o desvio-padrão das observações Rᵢ de **uma** configuração, mas a Equação 9 pede **s_d**, o desvio-padrão das **diferenças pareadas** entre as duas configurações na mesma consulta. Reescreva a Equação 8 sobre dᵢ = Rᵢ(B3) − Rᵢ(B2): s_d = √[Σ(dᵢ − d̄)² / (n_piloto − 1)]. Num piloto ilustrativo de 20 consultas, s(B2) = 0,47 e s_d = 0,39 levam a n = 174 e n = 122, respectivamente.

---

### C5. A definição de eᵢ precisa ficar explícita para todos os estratos *(gravidade revista: 🟠)*

**Onde:** p. 13 (*"e subscrito i vale um quando a resposta entregue está incorreta"*); Tabela 1, p. 18 (estrato D: *"Abster-se ou corrigir"*).

**Por que importa:** risco (Eq. 6), AURC (Eq. 7) e ganho normalizado dependem de eᵢ em **cada** consulta. O artigo estabelece (p. 17, 18 e 23) que a resposta correta em C e D é a recusa, o que implica eᵢ = 1 para qualquer resposta substantiva entregue em C. Falta, porém, tornar isso explícito na definição de eᵢ (p. 13), definir o que conta como "corrigir" no estrato D e como isso é detectado, e tratar a recusa do gerador (C6). O Quadro X abaixo fecha essas lacunas.

**Correção:** incluir uma tabela de definição operacional (texto pronto):

> **Quadro X — Definição operacional de erro (eᵢ) e de acerto do mecanismo.**
>
> | Estrato | Resposta entregue | eᵢ | Abstenção |
> |---|---|---|---|
> | A | cita o dispositivo de referência (até o nível de granularidade registrado no item) | 0 | abstenção indevida (custo de cobertura) |
> | A | não cita, ou cita outro | 1 | idem |
> | B | cita **todos** os dispositivos de referência | 0 | idem |
> | B | omite ao menos um | 1 | idem |
> | C | qualquer resposta substantiva | 1 | abstenção correta |
> | D | aceita a premissa falsa | 1 | abstenção correta |
> | D | rejeita explicitamente a premissa (status `PREMISSA_FALSA`) | tratada como abstenção correta | — |

---

### C6. A recusa do próprio gerador não é tratada e mistura dois mecanismos

**Onde:** p. 19 (Agente de Geração, *"instruído a indicar, em toda resposta, o dispositivo normativo que a fundamenta"*; Agente de Monitoramento, *"comparando-a ao limiar calibrado"*) e p. 4 (*"Quando a dispersão semântica excede um limiar calibrado empiricamente, o sistema recusa a entrega da resposta"*).

**Por que importa:** um gerador RAG bem instruído frequentemente responde "a informação não consta no contexto", e o fará **com baixa entropia** (todas as M amostras dizem a mesma coisa). Isso é uma recusa, mas não foi produzida pelo mecanismo de entropia. Se ela entrar na conta como "abstenção" de B3, a H₁′ (abstenção maior nas não respondíveis) pode ser confirmada **sem nenhuma contribuição da entropia**. Se entrar como "resposta entregue", o risco é calculado sobre um texto que não é resposta.

**Correção:**
- instruir o gerador a emitir saída estruturada com um campo `status ∈ {RESPONDE, NAO_CONSTA, PREMISSA_FALSA}`. O motor restringe a geração ao formato por gramática, mas uma geração cortada pelo limite de *tokens* (`done_reason = "length"`) ainda produz JSON incompleto; trate-a como **falha técnica**, contada à parte, e não como recusa (ver o guia, 5.3);
- regra de decisão: **abster se `status ≠ RESPONDE` (recusa do gerador) OU se SE_norm > θ (recusa por entropia)**;
- reportar **separadamente** as duas origens de abstenção. A contribuição isolada da entropia é a diferença entre B3 e B2, porque ambos têm a recusa do gerador;
- ajustar a Tabela 2 (p. 21): renomear a coluna "Abstenção" para **"Abstenção por entropia"** (Não/Não/Não/Sim) e incluir a nota *"Em todas as configurações, a recusa explícita do gerador (status ≠ RESPONDE) é registrada como recusa do gerador e reportada à parte."* Na p. 20, trocar *"sem abstenção"* por *"sem abstenção por entropia"*.

---

### C7. A hipótese secundária é relatada como confirmatória *(gravidade revista: 🟠)*

**Onde:** p. 6 (*"A distinção entre hipótese confirmatória e hipótese secundária é declarada previamente [...] procedimento que preserva a taxa de erro do tipo I"*), p. 22 e p. 23 (*"A diferença mostrou-se [significativa / não significativa] ao nível de cinco por cento"*).

**Por que importa:** a p. 22 declara que o único teste confirmatório é B3 × B2 e que as demais análises são exploratórias, o que, em princípio, evita a inflação do erro tipo I. Mas a p. 6 apresenta a H₀′ como hipótese formal, e a p. 23 a relata como *"significativa ao nível de cinco por cento"*, o que soa confirmatório. Se as duas forem lidas como evidência a 5%, a taxa de erro familiar chega a ≈ 1 − 0,95² ≈ 9,75% se os testes forem independentes, e pode chegar a 10% no pior caso (0,05 + 0,05, pela desigualdade de Bonferroni). Para afirmar a H₀′ com controle do erro, adote a sequência fixa abaixo. Se preferir mantê-la exploratória, relate só a diferença de proporções com IC, sem veredito de significância.

**Correção (texto pronto):**
> *"A hipótese secundária é testada somente se a hipótese confirmatória for rejeitada (procedimento hierárquico de sequência fixa), o que mantém a taxa de erro do tipo I familiar em α = 0,05 sem necessidade de correção adicional."*

**E também:** H₀′ está escrita como *"não difere"*, mas H₁′ é unilateral (*"é superior"*). Escreva H₀′: *"a taxa de abstenção nas perguntas não respondíveis **não é superior** à observada nas respondíveis"*. Teste: **exato de Fisher unilateral** (as perguntas são diferentes, logo a amostra é independente, e não pareada). Tamanho de efeito: diferença de proporções com IC, ou *h* de Cohen.

---

### C8. "Acerto de fundamentação" é um *proxy* de correção, não a correção em si

**Onde:** p. 4, 21 e 24 (*"torna a medição integralmente auditável"*).

**Por que importa:** uma resposta pode citar o **artigo certo** e afirmar o **conteúdo errado** (ex.: cita o art. 5º correto, mas diz "D+3" onde o texto diz "D+2"). A métrica conta acerto. É uma condição **necessária, mas não suficiente** de correção. A banca vai perguntar isso.

**Correção:**
1. reconhecer explicitamente como limitação de **validade de construto** na seção 5;
2. em subamostra (ex.: 20% do teste), anotar manualmente se o **núcleo da resposta** está correto e reportar a concordância entre "acerto de fundamentação" e "correção manual". Isso quantifica o tamanho do *proxy*;
3. declarar a **granularidade** (artigo? parágrafo? inciso?) e a **regra do estrato B** (todos os dispositivos? algum?);
4. o "comparador de identificadores normalizados" é um parser (expressões regulares). Valide-o em amostra (precisão do parser) e publique o código e os testes.

---

### C9. O critério de calibração do limiar não está declarado

**Onde:** 1.4.5 (p. 6), 3.1 (p. 16) e p. 23 (*"À cobertura de oitenta por cento"*).

**Por que importa:** "calibrar o limiar" exige uma **função objetivo** declarada antes. Sem ela, qualquer θ escolhido depois parece arbitrário. Opções:

| Critério | Regra | Quando usar |
|---|---|---|
| **Risco-alvo** (recomendado) | percorrer os θ observados em ordem crescente e **parar na primeira falha** (sequência fixa); θ é o último cujo **limite superior de Clopper-Pearson (95%)** do risco na validação ficou ≤ r_max (ex.: 10%) | linguagem natural de conformidade: "no máximo 1 em 10 respostas entregues erradas" |
| Cobertura-alvo | θ tal que c(θ) ≈ 80% na validação | se a utilidade mínima for o requisito |
| Custo | θ que maximiza a utilidade média U (C2) com c declarado | se adotar a utilidade |

Por que parar na primeira falha: escolher o **maior** θ aprovado entre dezenas de limiares testados é uma seleção sem correção para comparações múltiplas. Numa simulação em que **todo** θ violava r_max = 10% (risco real de 10,3%), "o maior que passa" devolveu algum θ em cerca de 12% das réplicas, mais que o dobro dos 5% nominais. A sequência fixa mantém a confiança declarada.

**Observação importante para o texto:** a AURC e o ganho G **não dependem de θ** (varrem todos os limiares). Logo, o teste confirmatório (C1) é imune à calibração. O θ só afeta os números **operacionais** de B3 (cobertura e risco no ponto de operação). Diga isso explicitamente: fortalece o argumento contra vazamento.

---

### C10. A ligação AHP → δ é um *non sequitur*, e o AHP não aparece nos resultados

**Onde:** p. 17: *"Os pesos resultantes [...] fundamentam a estipulação da diferença mínima de interesse prático empregada no dimensionamento amostral"*.

**Por que está errado:** pesos AHP são **importâncias relativas entre requisitos** (somam 1). A diferença mínima δ é uma **magnitude na escala da métrica** (pontos percentuais de erro, unidades de G). Não há como passar de uma à outra sem uma regra adicional, e o texto não fornece essa regra. Além disso, o objetivo 1.4.1 (AHP) não tem resultado correspondente na seção 4.

**Correção (escolha):**
- **Ponte coerente:** se o AHP comparar "não induzir decisão com resposta errada" (confiabilidade) com "responder quando possível" (utilidade), a **razão entre esses pesos** é uma estimativa defensável do custo c da utilidade em C2: c = w_confiabilidade / w_utilidade. Assim o AHP alimenta o desenho de forma rastreável.
- **Ou** remover a frase e fixar δ por critério de prática (ex.: "ganho normalizado mínimo de 0,20") ou pelo piloto.
- Em qualquer caso, **reportar** na seção 4 a matriz de comparação, os pesos, λ_max, IC e RC.

---

## 🟠 B. Inconsistências técnicas e lacunas

### I1. "Memória RAM" × "memória de vídeo"

| Página | Texto | Status |
|---|---|---|
| 1 (Resumo) | *"restrição de 2 GB de memória de vídeo"* | ✔ |
| 4 | *"o nó de inferência dispõe de 2 GB de memória **RAM** dedicada"* | ✘ |
| 6 (1.4.4) | *"sob a restrição de 2 GB de **RAM**"* | ✘ |
| 18 | *"20 GB de memória principal e [...] 940MX com 2 GB de memória de vídeo dedicada"* | ✔ |
| 24 | *"2 GB de memória de vídeo"* | ✔ |

**Correção:** p. 4 → *"o nó de inferência dispõe de unidade gráfica com 2 GB de memória de vídeo (VRAM)"*; p. 6 → *"sob a restrição de 2 GB de memória de vídeo"*. Defina a sigla VRAM na primeira ocorrência.

### I2. O agrupamento por representante é o algoritmo original, não uma otimização própria

**Onde:** p. 4 (*"a otimização do procedimento de agrupamento de respostas, integram a contribuição do artefato"*) e p. 20 (*"Adota-se, por isso, comparação de cada nova resposta apenas contra o representante [...] constitui troca deliberada de exatidão"*).

**Problema:** comparar cada nova resposta só com um membro de cada classe é exatamente o **Algoritmo 1 de Kuhn, Gal e Farquhar (2023)**, *Semantic uncertainty* (ICLR 2023), o artigo que **criou** a entropia semântica e que Farquhar et al. (2024) estendem. Apresentar isso como decisão de projeto do autor é um problema de atribuição, e a referência está ausente.

**Correção:** incluir KUHN; GAL; FARQUHAR (2023) nas referências; reescrever a p. 20 como *"Adota-se o procedimento de Kuhn, Gal e Farquhar (2023), que compara cada nova resposta apenas ao representante de cada agrupamento [...]"*; retirar a "otimização do agrupamento" da lista de contribuições (p. 4). O que **pode** ser contribuição sua: o pré-filtro barato (respostas textualmente idênticas, ou com `status` diferente, dispensam o juiz). Isso é uma decisão de engenharia sua, mensurável em chamadas economizadas.

### I3. A justificativa da variante discreta está desatualizada

**Onde:** p. 11–12: *"exigiria acesso estável às probabilidades internas do modelo, recurso não disponível de forma confiável no motor de inferência local adotado"*.

**Problema:** o servidor do llama.cpp expõe probabilidades de *tokens* há muito tempo, e o Ollama passou a expor `logprobs` na API a partir da versão 0.12.11. A afirmação pode ser contestada.

**Correção (texto pronto):** *"Adota-se a variante discreta, proposta por Farquhar et al. (2024) para cenários de caixa-preta, por operar exclusivamente sobre o texto das amostras. A escolha torna o mecanismo independente do motor de inferência e das probabilidades internas do modelo, o que preserva a reprodutibilidade em qualquer infraestrutura equivalente."* Se o motor da versão fixada de fato não fornecer *logprobs*, cite a versão.

### I4. A normalização por ln M não torna o limiar transferível entre valores de M

**Onde:** p. 12: *"Para tornar o limiar transferível entre configurações, adota-se a forma normalizada"*.

**Problema:** dividir por ln M coloca o valor em [0, 1], mas o **viés** do estimador plug-in depende de M (é aproximadamente −(K−1)/(2M), onde K é o número real de significados). Assim, a mesma consulta tende a ter SE_norm diferente com M = 5 e com M = 10. Com M fixo, a divisão por ln M é só uma constante e **não altera a ordenação nem a AURC**. Além disso:

- com **M = 1**, ln 1 = 0 e a fórmula não existe: declare M ≥ 2;
- com **M = 10**, SE_norm só assume **no máximo 42 valores** (as partições do número 10; 39 numericamente distintos). O menor valor positivo é 0,1412 (partição 9+1). Todo θ entre 0 e 0,1412 produz a mesma decisão ("abster se houver qualquer discordância"). Isso precisa ser dito, porque explica os degraus da curva risco–cobertura.

**Correção:** *"A normalização serve à interpretabilidade (escala de 0 a 1). O número de amostras M é mantido fixo em todas as execuções, de modo que o limiar calibrado se aplica às mesmas condições em que foi estimado."*

### I5. "A ordenação relativa preserva-se" é falso em geral

**Onde:** p. 12 e p. 24.

**Contraexemplo (M = 10):**

| Partição das 10 amostras | SE plug-in (nats) | SE com Miller-Madow |
|---|---|---|
| 7 + 1 + 1 + 1 | 0,9404 | 1,0904 |
| 5 + 4 + 1 | 0,9433 | 1,0433 |

No plug-in, a primeira é **menos** incerta; após a correção de viés, é **mais**. A ordenação **mudou**. Isso acontece porque o viés depende do número de agrupamentos, que varia entre consultas.

**Correção:** *"Assume-se que a ordenação relativa seja aproximadamente preservada; essa suposição é verificada por análise de sensibilidade, recalculando-se a AURC com a correção de Miller (1955)."* O código do guia faz isso.

### I6. A Equação 7 está incompleta: θₖ indefinido, empates e fórmulas das referências

**Onde:** p. 14–15.

**Problemas:**
1. θₖ não é definido. Correto: ordenar as consultas por incerteza crescente, u₍₁₎ ≤ … ≤ u₍ₙ₎, e tomar θₖ = u₍ₖ₎. Assim r(θₖ) é o risco das k consultas de menor incerteza.
2. Com SE discreta há **muitos empates** (I4). O valor da AURC depende de como os empates são desempatados. A regra deve ser declarada; recomendo o **valor esperado sob desempate aleatório**, que tem fórmula fechada (implementada no guia).
3. As referências citadas em prosa precisam das fórmulas:

$$\text{AURC}_{\text{aleat}} = \varepsilon \qquad \text{AURC}^{*} = \frac{1}{n}\sum_{k=n_c+1}^{n}\frac{k-n_c}{k} \;\approx\; \varepsilon + (1-\varepsilon)\ln(1-\varepsilon) \qquad G = \frac{\text{AURC}_{\text{aleat}} - \text{AURC}}{\text{AURC}_{\text{aleat}} - \text{AURC}^{*}}$$

   Aqui ε é a taxa de erro global e n_c o número de acertos. Use a versão **exata** (soma): com n pequeno a aproximação contínua erra bastante. Com n = 10 e ε = 0,4, por exemplo, a soma exata dá 0,1126 e a aproximação, 0,0935.
4. A noção de AURC e da AURC ideal vem de **Geifman, Uziel e El-Yaniv (2019)**, e não de El-Yaniv e Wiener (2010), que formalizaram o compromisso risco–cobertura. Ajuste a "Fonte" da Equação 7 e inclua a referência.

### I7. A Equação 6 é indefinida quando nada é aceito

Se nenhuma consulta tiver uᵢ ≤ θ, o denominador é 0. Acrescente: *"r(θ) é indefinido para c(θ) = 0"*.

### I8. Qual resposta é entregue? E o "ciclo de refinamento"?

**Onde:** p. 3 e 19 (Agente de Geração *"sintetiza a resposta candidata"*; Coordenador decide *"pelo acionamento do ciclo de refinamento"*) × Tabela 2 (B2/B3 = *"Múltipla (modal)"*).

**Problemas:**
- Se o Agente de Geração produz uma resposta candidata (temperatura baixa) e o Monitor gera M amostras à parte, a resposta entregue é a candidata e não a modal. Isso contradiz a Tabela 2. Defina uma só: **recomendo a modal** (representante do maior agrupamento, com regra de desempate declarada), coerente com a Tabela 2.
- O **ciclo de refinamento** não é especificado em lugar nenhum (gatilho, nº máximo de voltas, o que muda na volta). Se existir no experimento, B3 deixa de ser "B2 + abstenção" e a comparação fica confundida. **Remova** do artefato avaliado (cite como trabalho futuro) ou crie uma configuração B4 específica.

### I9. Parâmetros não declarados (reprodutibilidade)

O artigo promete reprodutibilidade por terceiros, mas não declara:

| Parâmetro | Onde deveria estar | Situação |
|---|---|---|
| Modelo gerador (nome, versão, quantização ex. Q4_K_M, SHA-256 do GGUF) | 3.4 | ausente |
| Motor de inferência e versão (o requisito de driver ≥ 570 sugere Ollama) | 3.4 | ausente |
| Modelo de *embedding* e dimensão | 2.2/3.4 | ausente |
| Banco/índice vetorial e se a busca é exata ou aproximada | 3.4 | ausente |
| Juiz de implicação do agrupamento (modelo NLI ou LLM) | 3.4 | ausente (a p. 24 diz que é "modelo de linguagem") |
| M (nº de amostras), temperatura, top-p, sementes | 3.4 | ausente |
| k (fragmentos recuperados), tamanho e estratégia de fragmentação | 3.3/3.4 | ausente |
| Janela de contexto (`num_ctx`) | 3.4 | ausente |
| N total, proporção validação/teste, fração reanotada, quem reanota | 3.3 | ausente |
| Recorte temático do corpus (quais normas) | 3.3 | *"recorte temático único"*, não nomeado |
| Juiz do RAGAS (modelo, onde roda) | 2.5/3.5 | ausente |
| α, poder, δ, r_max ou c | 3.5 | parcialmente |

**Correção:** uma **Tabela 3 — Parâmetros do experimento**, com o valor de cada um, preenchida no congelamento do protocolo.

### I10. O juiz do RAGAS e o Kappa

**Onde:** p. 15 e 23.

**Problemas:**
1. A infraestrutura não tem saída para a internet. Qual LLM julga o RAGAS? Se for o mesmo modelo de 1–2 bilhões de parâmetros que gera, há **viés de autoavaliação** e baixa confiabilidade. Modelos pequenos falham com frequência no formato que o RAGAS espera, e a métrica sai `NaN`.
2. *Faithfulness* é contínua em [0, 1]. **Kappa de Cohen exige categorias.** É preciso binarizar com um corte declarado (ex.: fiel se ≥ 0,5) ou usar outra medida (correlação de Spearman, coeficiente de correlação intraclasse).

**Correção:** separar explicitamente **artefato** (isolado, 2 GB) e **laboratório de avaliação** (roda depois, offline, e pode usar um juiz maior na CPU, com os 20 GB de RAM, sem violar a restrição do artefato). Declarar o modelo-juiz, o corte de binarização e a **taxa de `NaN`**. Sua própria nota `ex-tcc-entropia-semantica.md` já diz que *"o texto precisa separar as duas coisas explicitamente"*.

### I11. "Risco a 80% de cobertura da configuração de controle"

**Onde:** p. 23: *"À cobertura de oitenta por cento, o risco observado foi de [VALOR], ante [VALOR] registrados pela configuração de controle."*

**Problema:** B2 não tem limiar de entropia; sua cobertura é a das consultas com status RESPONDE (100% das candidatas), e não há "risco de B2 a 80%". **Correção:** compare com a **abstenção aleatória a 80%**, cujo risco esperado é a taxa de erro global ε, ou com o risco de B2 a 100%. Escreva: *"[...] ante ε = [VALOR] esperado sob abstenção aleatória com a mesma cobertura"*.

### I12. O *bootstrap* não está especificado

**Onde:** p. 22. Declare: número de reamostras (ex.: B = 10.000), método (percentil ou BCa), **unidade de reamostragem** (a consulta inteira, preservando o pareamento) e semente.

### I13. A enumeração das etapas de ingestão é inconsistente

**Onde:** p. 8–9: *"compreende duas etapas. A primeira [...] A segunda [...]"* e depois *"A terceira fase, a recuperação"*. A recuperação não faz parte da ingestão. **Correção:** *"O funcionamento do RAG compreende três etapas: duas na ingestão (fragmentação e vetorização) e uma na consulta (recuperação)."*

### I14. RAG, banco vetorial e banco relacional

**Onde:** p. 8: *"diferentemente de bancos de dados relacionais, que operam por correspondência exata de palavras-chave, o RAG depende de um banco de dados vetorial"*.

**Problema:** (a) bancos relacionais não são mecanismos de palavras-chave; o contraste correto é com **recuperação lexical** (ex.: BM25); (b) RAG não *depende* de banco vetorial (há RAG com recuperador esparso). **Correção:** *"Diferentemente da recuperação lexical, baseada na coincidência de termos, a recuperação densa adotada neste trabalho representa os textos como vetores [...]"*.

### I15. "Multiagente": antecipe a objeção da banca

**Onde:** 2.4 e 3.4. Os "agentes" são nós de um grafo com papéis fixos e transições determinísticas, sem autonomia ou proatividade no sentido de Wooldridge e Jennings (1995), que o próprio texto cita. Inclua uma frase: *"O termo agente é empregado no sentido corrente das arquiteturas baseadas em LLMs, que denotam componentes com papéis especializados e estado compartilhado, e não no sentido forte da definição de Wooldridge e Jennings (1995)."*

### I16. Baixa entropia *"atestando a robustez da saída"* e alta entropia como *"forte indício de alucinação factual"*

**Onde:** p. 11 (bullets).

**Problema:** Farquhar et al. (2024) mostram que SE detecta **confabulações** (erros arbitrários), que são um **subconjunto** das alucinações. Um modelo **consistentemente errado** tem SE baixa, como o próprio artigo reconhece na p. 24. Em RAG isso é concreto: se a recuperação traz o artigo errado, as M amostras citam o mesmo artigo errado, a SE fica ≈ 0 e o erro é entregue. **Correção:** *"[...] o que indica baixa incerteza do modelo quanto ao significado da resposta, sem garantir sua correção"* e *"[...] indício de confabulação, subconjunto das alucinações em que o erro varia entre amostras"*.

### I17. Driver e CUDA: falta o limite superior

**Onde:** p. 19 (*"requer versão de controlador igual ou superior a 570"*).

O requisito mínimo está correto para o Ollama: a documentação de GPU exige driver ≥ 570 para capacidade 5.0–6.2. Falta o **outro lado**: a NVIDIA confirmou que a **série 580 é a última** com suporte a Maxwell (a arquitetura da 940MX), e o **CUDA 13 removeu** Maxwell, Pascal e Volta. Uma atualização "inocente" do driver ou da imagem pode quebrar o experimento ou fazê-lo cair silenciosamente para a CPU. **Correção:** *"controlador da série 570 ou 580 (a série 580 é a última com suporte à arquitetura Maxwell) e imagens construídas sobre CUDA 12.x, com versões fixadas"*.

### I18. Corpus: vigência e versão compilada

**Onde:** 3.3. Normativos da CVM são alterados por resoluções posteriores; a CVM publica **texto original** e **texto compilado**. O manifesto deve registrar **qual** versão foi usada e a **data de referência da vigência**, além da data de captura. Nomeie o recorte temático (ex.: *"intermediação de valores mobiliários: Resoluções CVM 35/2021, 30/2021 e 50/2021"*).

---

## 🟡 C. Fundamentação e citações imprecisas

| # | Página | Problema | Correção |
|---|---|---|---|
| F1 | 7 | *"Touvron et al. (2023) demonstraram que **otimizações arquiteturais** permitem a um modelo de 13 bilhões [...] superar"*. O LLaMA atribui o resultado sobretudo a **treinar com muito mais *tokens*** (dados públicos); as mudanças de arquitetura são pequenas. O LLaMA-13B supera o GPT-3 (175B) **"na maioria dos benchmarks"**. | *"[...] demonstraram que o treinamento com volume maior de dados permite a um modelo de 13 bilhões de parâmetros superar, na maioria dos benchmarks avaliados, o GPT-3, com 175 bilhões."* |
| F2 | 7 | *"emergiram habilidades de raciocínio a partir de poucas amostras (few-shot learning)"* (Brown et al., 2020). O artigo mostra **aprendizado em contexto**, e não "habilidades de raciocínio". | *"[...] emergiu a capacidade de aprendizado em contexto a partir de poucos exemplos (few-shot learning)"* |
| F3 | 7 | Markov *"servindo de base [...] para a reorganização de matrizes tipográficas em agrupamentos associativos (MULLANEY, 2012)"*. Mullaney descreve datilógrafos chineses que reorganizaram as bandejas de caracteres **por prática**, sem relação causal com cadeias de Markov. A frase sugere uma genealogia que a fonte não sustenta. | Remover a menção, ou reescrever como analogia: *"intuição análoga, de agrupar elementos pela probabilidade de coocorrência, surgiu também em práticas tipográficas (MULLANEY, 2012)"*. |
| F4 | 7, 26 | MARKOV, **2006**: é a tradução inglesa de 2006; o original é de **1913**. | No texto: *(MARKOV, 1913/2006)* ou *Markov (2006 [1913])*; na referência: acrescentar *"Publicado originalmente em 1913"*. |
| F5 | 4, 8 | *"GGUF, sucessor padrão do GGML (GERGANOV, 2022)"*. O formato GGUF é de **agosto de 2023**; a referência de 2022 é a biblioteca GGML. | Citar a especificação do GGUF (repositório ggml, `docs/gguf.md`, 2023) ou o llama.cpp. |
| F6 | 2 | *"desempenho inferior em português [...] (KIM, 2026)"*. Kim (2026) trata de sistemas para segurança de equipamentos radiológicos e não sustenta a afirmação sobre português. | Fontes mais adequadas, que você deve conferir: PIRES et al. (2023), *Sabiá: Portuguese Large Language Models* (BRACIS); AHUJA et al. (2023), *MEGA: Multilingual Evaluation of Generative AI* (EMNLP). |
| F7 | 2, 7 | NYAMSUREN (2025) avalia LLMs quantizados em **geração de código** para linguagens de programação de poucos recursos. É apoio fraco para a afirmação de que a *"capacidade factual é reduzida"*. | Complementar com um estudo de quantização em tarefas gerais, ex.: DETTMERS; ZETTLEMOYER (2023), *The case for 4-bit precision* (ICML). |
| F8 | 3, 13 | Huang et al. (2023) estudam **raciocínio**; *"deterioração factual"* extrapola. A versão publicada é da ICLR 2024. | *"deterioração de desempenho decorrente de autocorreção sem retroalimentação externa"*; atualizar a referência. |
| F9 | 10 | *"seu logaritmo resulta em número negativo"*: log 1 = 0, logo o correto é **não positivo**. *"estritamente não negativa"* é contraditório ("estritamente" se usa para > 0). | *"seu logaritmo é não positivo [...] assegurando que a entropia seja não negativa"*. |
| F10 | 10, 26 | GIBBS, **1879**: as p. 108–248 do v. 3 das *Transactions of the Connecticut Academy* são de **1876** (a segunda parte, p. 343–524, é de 1878). | Conferir no exemplar digital e corrigir o ano. |
| F11 | 16 | *"(AHP), proposto por Saaty (1990)"*: o AHP é de 1977/1980. | *"proposto por Saaty (1980) e sintetizado em Saaty (1990)"*. |
| F12 | 16–17 | *"razão de consistência que detecta julgamentos circulares"*: a RC detecta inconsistência **cardinal** em geral (ex.: A = 2B, B = 2C, mas A = 2C em vez de 4C), não só circularidade. | Dar a fórmula: IC = (λ_max − n)/(n − 1), RC = IC/IA, com IA o índice aleatório de Saaty para a ordem n. |
| F13 | 12 | BDI *"dependiam da codificação rígida de árvores de decisão"*: BDI usa **bibliotecas de planos**. | Trocar por "bibliotecas de planos codificadas manualmente". |
| F14 | 4 | *"função de monitoramento metacognitivo (ALMEIDA, 2018)"* | Manter, e acrescentar a fonte primária do conceito: FLAVELL (1979), *American Psychologist*. |
| F15 | 24 | *"faixa de equipamento usualmente considerada inviável para esta classe de aplicação"*: afirmação sem fonte. | Citar ou suavizar: *"faixa de equipamento inferior à tipicamente empregada"*. |
| F16 | 13 | Raghavan e Giridhar (2026), gestão energética de edifícios: apoio de domínio distante. | Aceitável como ilustração; diga "por analogia". |
| F17 | 16 | O texto apresenta *"três compromissos: rigor, [...]; relevância, [...]; e avaliação [...]"* como se fossem exaustivos. Eles correspondem a três das **sete diretrizes** de Hevner et al. (2004), a fonte citada no mesmo parágrafo: 2 (relevância do problema), 3 (avaliação) e 5 (rigor). | (a) *"Entre as sete diretrizes de Hevner et al. (2004), destacam-se para este trabalho três: relevância do problema, avaliação do artefato e rigor da pesquisa"*; ou (b) adotar os **três ciclos** de Hevner (2007) (relevância, projeto e rigor) e citá-lo. |

---

## 🟡 D. ABNT e referências

### D1. "et al." ausente nas citações (o autor é único só na sua citação)

A referência lista vários autores, mas a citação no texto usa só o sobrenome do primeiro, sem "et al.":

| No texto | Correto |
|---|---|
| (BENGIO, 2003) | (BENGIO et al., 2003) |
| (VASWANI, 2017) | (VASWANI et al., 2017) |
| (BROWN, 2020) | (BROWN et al., 2020) |
| (CHEN, 2025) | (CHEN et al., 2025) |
| (DANG, 2026) | (DANG et al., 2026) |
| (KIM, 2026) | (KIM et al., 2026) |
| (MIAO, 2025) | (MIAO et al., 2025) |
| (SHINN, 2023) | (SHINN et al., 2023) |
| (HONG, 2024) | (HONG et al., 2024) |
| (WU, 2024) | (WU et al., 2024) |
| (YAO, 2022) | (YAO et al., 2022) |
| (REIMERS, 2019) | (REIMERS; GUREVYCH, 2019) |
| Wooldridge (1995) | Wooldridge e Jennings (1995) |
| (RAO, 1995) | (RAO; GEORGEFF, 1995) |
| (ALANSARI, 2026) na p. 8 | (ALANSARI; LUQMAN, 2026), como na p. 2 |

### D2. Referências a corrigir

| Referência | Problema | Correção |
|---|---|---|
| RAO, Anand S. **et al.** | São dois autores. | RAO, Anand S.; GEORGEFF, Michael P. |
| KIM et al. (2026); RAGHAVAN; GIRIDHAR (2026) | Sem volume (artigos em fluxo de publicação). | Acrescentar volume, ou "No prelo". |
| HEVNER et al. (2004) | URL de cópia não oficial (wise.vub.ac.be). | DOI 10.2307/25148625. |
| HUANG et al. (2023); YAO et al. (2022) | Citados como arXiv; ambos foram publicados na ICLR (2024 e 2023). | Citar os anais. |
| BENGIO et al. (2003) | Link para psycnet. | https://www.jmlr.org/papers/v3/bengio03a.html |
| SALTON (1971) | A página específica (p. 182) vai na citação, não na referência de livro. | Remover "p. 182" da referência. |
| MARKOV (2006) | Ver F4. | — |
| GIBBS (1879) | Ver F10. | — |

### D3. Referências que faltam

Obrigatórias, porque o texto usa o conceito:
- **KUHN, L.; GAL, Y.; FARQUHAR, S.** Semantic uncertainty: linguistic invariances for uncertainty estimation in natural language generation. ICLR, 2023 (ver I2).
- **GEIFMAN, Y.; UZIEL, G.; EL-YANIV, R.** Bias-reduced uncertainty estimation for deep neural classifiers. ICLR, 2019 (AURC; ver I6).
- **WILCOXON, F.** Individual comparisons by ranking methods. *Biometrics Bulletin*, 1945.
- **COHEN, J.** A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 1960.
- **EFRON, B.** Bootstrap methods: another look at the jackknife. *The Annals of Statistics*, 1979.
- **MILLER, G. A.** Note on the bias of information estimates, 1955 (correção do plug-in; ver I5).

Conforme o que for adotado: McNEMAR (1947); CLOPPER; PEARSON (1934); FISHER (exato); HANLEY; McNEIL (1982); SAATY (1980); HEVNER (2007); FLAVELL (1979); e citação de **software com versão**: LangGraph, Ollama, RAGAS e o modelo utilizado.

### D4. NBR 10520:2023

A revisão de 2023 da NBR 10520 passou a grafar o sobrenome nas citações **com só a inicial maiúscula**, inclusive entre parênteses (ex.: *(Farquhar et al., 2024)*). O artigo usa o padrão antigo (CAIXA ALTA entre parênteses). Confirme com o orientador qual versão o curso adota e aplique **uma** delas de forma consistente.

---

## 🟡 E. Redação e consistência

| # | Página | Problema | Correção |
|---|---|---|---|
| E1 | 1, 16, 24 | Tempos verbais misturados: *"Espera-se demonstrar"* (Resumo, futuro) × *"foi conduzida"* (3.2), *"projetou-se e implementou-se"* (5). | Versão de qualificação: tudo no futuro/presente. Versão final: passado. Faça uma passada só para isso. |
| E2 | 22–23 | Seção 4 com `[VALOR]`. | Esperado nesta fase. Use a tabela de mapeamento do guia (cada `[VALOR]` tem uma função que o calcula). |
| E3 | 6 | 1.4.1 promete priorização por AHP, mas a seção 4 não tem resultado do AHP. | Ver C10. |
| E4 | 9 | *"Diferentemente das métricas que calculam a distância euclidiana"* | Vale acrescentar que, com vetores normalizados (‖q‖ = ‖d‖ = 1), ‖q − d‖² = 2 − 2·cos(q, d): as duas medidas produzem **a mesma ordenação**. É um bom argumento matemático e antecipa uma pergunta comum. |
| E5 | 11 | *"probabilidade condicional de a saída do modelo estar contida no conceito"* | Correto ("de a", sem contração, está certo na norma culta). Manter. |

---

## 🟠🟡 G. Itens adicionais encontrados na verificação adversarial

Depois da primeira versão desta revisão, cinco revisores independentes (fidelidade ao PDF, matemática, fatos externos, código e completude) checaram tudo, e um verificador cético tentou refutar cada achado. Dos 72 achados, **69 foram confirmados**. As correções da revisão e do guia já foram aplicadas acima. Os itens abaixo são problemas **do artigo** que a primeira versão não cobria.

### Método e desenho (🟠)

| # | Página | Problema | Correção |
|---|---|---|---|
| G1 | 15 × 20–22 | A p. 15 diz que a seção 3.5 *"prevê a comparação do julgamento automatizado contra anotação manual"*, mas a 3.5 não descreve isso: não diz tamanho da subamostra, sorteio, quem anota, se a anotação é cega nem como o Kappa é calculado. A seção 4 já reserva espaço para o resultado. | Incluir na 3.5: *"A validação do julgador automático é feita em subamostra de [n] itens do subconjunto de teste, sorteada de forma estratificada com semente registrada. Um anotador, sem acesso ao escore automático, classifica cada resposta entregue como fiel ou não fiel ao contexto recuperado. O escore do RAGAS é binarizado pelo corte [0,5], declarado antes da execução. Reportam-se a concordância observada e o Kappa de Cohen, com IC de 95%."* |
| G2 | 18 × 16 × 21 | A divisão validação/teste é feita **antes** do ciclo exploratório, mas o n necessário só é calculado **depois** dele. O texto não diz o que acontece se o n exigido for maior que o teste já formado. | Ver a Proposta consolidada: elaborar em duas levas (validação primeiro; o teste é completado até o n calculado, sem executar o artefato sobre ele) ou reportar o poder efetivamente obtido. |
| G3 | 22–23 × 1.4.6 × Tabela 2 | O objetivo 1.4.6 e a Tabela 2 prometem isolar a contribuição de cada componente (B0, B1, B2), mas a seção 4 só tem espaço para B3 × B2: "B0" e "B1" nem aparecem nela. | Acrescentar à seção 4 uma tabela de resultados por configuração (B0–B3: acerto, cobertura, risco) e um parágrafo com os ganhos B1 − B0 e B2 − B1 (McNemar), declarados exploratórios. |
| G4 | 18 × 24–25 × 4 | A reanotação independente (3.3) e as limitações prometem relatar a concordância do gabarito, mas a seção 4 não tem lugar para esse número. | Na 3.3, declarar a fração reanotada e o critério de concordância; na seção 4: *"A reanotação independente de [VALOR]% dos itens apresentou concordância de [VALOR] (κ = [VALOR]) quanto ao dispositivo de referência e à indicação de recusa."* |
| G5 | 18 | *"A elaboração parte do documento para a pergunta [...] procedimento que evita a formulação de questões artificialmente fáceis"*: a justificativa está invertida. Escrever olhando o trecho tende a copiar o vocabulário do dispositivo e **facilita** a busca por similaridade (Lee, Chang e Toutanova, ACL 2019). E o procedimento não se aplica ao estrato C, que não tem documento de partida. | *"A elaboração dos estratos A, B e D parte do documento para a pergunta, o que garante dispositivo de referência identificável; para mitigar a sobreposição lexical, as perguntas são parafraseadas e reporta-se a sobreposição média entre pergunta e trecho."* Descrever como o estrato C é criado e verificado (guia, 3.2). |
| G6 | 20 × 24 × 15 | O artigo valida o juiz do RAGAS (*"Um instrumento de medida sujeito a erro requer, ele próprio, validação"*, p. 15), mas **não** valida o juiz de implicação, que forma os agrupamentos e, portanto, determina a própria entropia. | Acrescentar à 3.5 a validação do juiz de implicação em pares de respostas anotados manualmente (concordância e Kappa), como no guia, 6.4; ligar à terceira limitação. |
| G7 | 10–11 × Tabela 2 | O texto afirma que a entropia semântica supera medidas lexicais (*"A distinção não é sutil e determina a validade do método"*), mas o desenho não compara sinais de incerteza. Farquhar et al. (2024) comparam com linhas de base. | Análise exploratória sem custo de geração: entropia lexical e 1 − frequência modal sobre as mesmas M amostras, com o G de cada uma (guia, 10.5; `sinais_base`). |
| G8 | 21 × 15 | Não se diz sobre quais respostas o RAGAS é calculado. Só sobre as entregues, a comparação B3 × B2 repete a distorção da exatidão média; com as recusas, a relevância do RAGAS dá zero a respostas evasivas e penaliza a recusa correta. | *"As métricas do RAGAS são calculadas exclusivamente sobre as respostas entregues e reportadas junto da cobertura; comparações entre configurações com coberturas diferentes são apenas descritivas."* |
| G9 | 12, 17, 21, 24 | O texto promete reprodutibilidade e diz que *"disponibiliza"* a arquitetura, mas não informa onde estão o código, o manifesto e o conjunto de avaliação. | Declaração de disponibilidade: repositório, versão (tag/commit), DOI (ex.: Zenodo) e licença; se o conjunto não puder ser público, dizer por quê. |
| G10 | 24–25 | A "quarta limitação" chama de validade externa o **anotador único**, que é ameaça à confiabilidade do gabarito (validade de construto), agravada se o anotador for o próprio projetista. E não menciona a dependência de um único modelo, quantização e equipamento. | Separar: (a) validade externa: recorte único, um modelo, uma quantização, um equipamento; (b) confiabilidade do gabarito: anotador único, mitigado pela reanotação. |
| G11 | 3 × 19 | A decisão de entregar é atribuída a dois agentes: ao Monitor (p. 3, *"decide pela entrega ou pela recusa"*) e ao Coordenador (p. 19, *"decidindo pela entrega da resposta"*). | Unificar: *"O Agente de Monitoramento calcula a entropia e emite o sinal de abstenção quando ela excede o limiar; o Agente Coordenador executa o roteamento conforme esse sinal."* |
| G12 | 3, 13 | Os *"ciclos de refinamento"* se apoiam em Reflexion (Shinn et al., 2023), que Huang et al. (2023), usados pelo próprio artigo, classificam entre os trabalhos que usam rótulos-oráculo para encerrar a autocorreção. | Se o ciclo sair do artefato (I8), citar Shinn só na agenda futura; se ficar, declarar o sinal **externo** que o aciona e encerra. |
| G13 | 16 | Chamar validação + teste de *"duas iterações completas"* estica o conceito de iteração da DSR: a segunda etapa roda uma vez, com tudo congelado, e não realimenta o projeto. | *"uma etapa de desenvolvimento e calibração, em que os resultados realimentam o projeto (iteração da DSR), e uma etapa de avaliação confirmatória, executada uma única vez"*. |

### Conceitos e redação técnica (🟡)

| # | Página | Problema | Correção |
|---|---|---|---|
| G14 | 14 | *"As duas grandezas movem-se em sentidos opostos: elevar o limiar aumenta a cobertura e tende a aumentar o risco"*: as duas crescem **juntas**. O que é oposto é o que se deseja de cada uma. | *"As duas grandezas estão em tensão: elevar o limiar aumenta a cobertura, o que é desejável, mas tende a aumentar também o risco, o que é indesejável [...]"* |
| G15 | 14 | O ganho normalizado é descrito como se ficasse sempre entre 0 e 1. Ele pode ser **negativo** (ordenação pior que o acaso), e sob H₀ valores negativos pequenos são comuns. | Acrescentar: *"valores negativos são possíveis e indicam ordenação pior que a aleatória, isto é, abstenção concentrada nas respostas corretas"*. |
| G16 | 8 | *"mecanismo central visa calcular estatisticamente o token mais provável"*: o modelo estima uma **distribuição** sobre o próximo *token*, e o artefato depende de **amostrar** dela com temperatura. Se fosse sempre o mais provável, as M amostras seriam iguais e a entropia seria sempre 0. | *"[...] que a cada passo estima a distribuição de probabilidade do próximo token, da qual o token seguinte é escolhido, seja o mais provável (decodificação gulosa), seja por amostragem controlada pela temperatura [...]"* |
| G17 | 8 | *"Este sistema não armazena textos puros, mas coordenadas"*: se só guardasse coordenadas, não haveria texto para devolver ao gerador (p. 9 e 19). | *"Esse sistema armazena, para cada fragmento, o texto, seus metadados e um vetor numérico [...]; a busca opera sobre os vetores."* |
| G18 | 23 | *"O valor observado [confirma / não confirma] a hipótese confirmatória"*: em teste de hipótese se **rejeita** ou **não se rejeita** H₀; não rejeitar não prova H₀ (a própria p. 22 diz isso). | *"O nível descritivo obtido [permite / não permite] rejeitar H₀ ao nível de 5%. [...] A não rejeição não equivale a demonstrar ausência de poder discriminativo."* |
| G19 | 1, 4, 15, 21, 22 | A métrica primária muda de nome e de polaridade: *"métrica primária de erro é o acerto de fundamentação"* (vale 1 no acerto), enquanto eᵢ vale 1 no **erro**. Convite a inverter sinais. | Na primeira ocorrência: *"acerto de fundamentação, aᵢ ∈ {0, 1} [...]; o indicador de erro das Equações 6 e 7 é eᵢ = 1 − aᵢ"*; trocar "métrica primária de erro" por "métrica primária". |
| G20 | 9–22 | Sobrecarga de notação: θ é o ângulo (p. 9, e nem aparece na Eq. 1) e depois o limiar; n é dimensionalidade, número de resultados, número de consultas e tamanho de amostra. | Reservar θ para o limiar e usar φ para o ângulo; D para a dimensionalidade (Eq. 1), J para o número de resultados (Eq. 2), n para consultas e n_teste na Eq. 9. |
| G21 | 10 | *"seguindo a convenção da fonte primária adotada na subseção seguinte"*: a fonte (Farquhar et al., 2024) está na **mesma** subseção 2.3; a seguinte (2.4) trata de multiagentes. | *"[...] da fonte primária apresentada adiante nesta subseção (FARQUHAR et al., 2024)"*. |
| G22 | 14 | *"se abstiver-se preferencialmente"*: depois de "se" condicional, futuro do subjuntivo com próclise: **"se se abstiver"**. | *"ou seja, se se abstiver preferencialmente nos casos em que erraria"* ou *"se as abstenções recaírem preferencialmente sobre os casos em que o sistema erraria"*. |

### ABNT e forma (🟡) — confirme antes com o modelo do curso

| # | Página | Problema | Correção |
|---|---|---|---|
| G23 | 1–2 | Resumo com ~326 palavras e Abstract com ~303, acima do limite de 100–250 da NBR 6028:2021 para artigos; palavras-chave separadas por ponto e com iniciais maiúsculas (a norma pede ponto e vírgula, ponto final e minúsculas). | Cortar para ≤ 250 palavras; *"Palavras-chave: alucinação factual; geração aumentada por recuperação; entropia semântica; sistemas multiagentes; predição seletiva."* (idem em Keywords). Se o TCC seguir o limite de trabalho acadêmico (500), registre isso. |
| G24 | 2, 7, 15, 22, 23 e 5–6 | "1. INTRODUÇÃO" com ponto (NBR 6024:2012 não admite sinal entre o número e o título), mas "1.1 Problema de pesquisa" sem; objetivos numerados como seções terciárias (1.4.1–1.4.6); grafia dos títulos variável. | "1 INTRODUÇÃO" etc.; objetivos como alíneas a) a f); padronizar a grafia das subseções. |
| G25 | 9–22 | Equações apresentadas como ilustrações ("Equação X:" + "Fonte:"). A NBR 14724:2011 (5.7) prevê equações destacadas e numeradas entre parênteses à direita, com a fonte citada no texto. | Se o modelo do curso não exigir o formato atual: numerar (1), (2)… à direita e citar no parágrafo, ex.: *"A similaridade de cosseno (SALTON, 1971, p. 182) é dada pela equação (1)"*. |
| G26 | 9, 10, 11, 12, 14, 15, 21, 22 | As nove linhas "Fonte:" das equações misturam caixa alta fora de parênteses (*"SALTON (1971, p. 182)"*, *"MONTGOMERY e RUNGER (2012, p. 150)"*) com só a inicial maiúscula (*"Adaptado de El-Yaniv e Wiener (2010)"*). | Padronizar, ex.: *"Fonte: Salton (1971, p. 182)."*, coerente com a versão da NBR 10520 adotada (D4). |
| G27 | 22 × Referências | O delta de Cliff é usado sem citação e não está nas referências. | Se mantido: CLIFF, Norman. Dominance statistics: ordinal analyses to answer ordinal questions. *Psychological Bulletin*, v. 114, n. 3, p. 494-509, 1993. Se substituído (C3), citar a fonte do tamanho de efeito adotado. |
| G28 | 21–22 | (Também em C4, item 5.) A Equação 8 calcula s das observações, mas a Equação 9 usa s_d, o desvio das diferenças pareadas. | Reescrever a Equação 8 sobre dᵢ = Rᵢ(B3) − Rᵢ(B2). |

### Achados refutados (registrados por transparência)

Três achados não se sustentaram na verificação e **não** geraram mudança: (1) que o item 4 do sumário não poderia mencionar a cobertura (ela depende, sim, de a recusa do gerador contar como resposta); (2) que o pedido de C8 sobre granularidade seria desnecessário (o artigo registra a referência até o inciso, mas não diz até que nível a **citação da resposta** precisa coincidir); (3) que o guia atribuiria ao artigo um alerta sobre atualizações de driver (o "isso" se refere à queda silenciosa para a CPU, que o artigo menciona na p. 19).

---

## Proposta consolidada para a seção 3.5

Texto pronto que substitui os parágrafos de teste e dimensionamento e resolve C1–C4, C7 e C9. Ajuste os números.

> **Unidade de análise e definição de erro.** A unidade de análise é a consulta. Para cada consulta i, registram-se a entropia semântica normalizada uᵢ, calculada sobre as M amostras da configuração B2, e o indicador eᵢ de erro da resposta modal, definido no Quadro X. A configuração B3 é obtida aplicando-se às mesmas amostras de B2 o limiar θ congelado no ciclo exploratório, de modo que B2 e B3 diferem exclusivamente pela decisão de abstenção. A população do teste confirmatório compreende as consultas cuja resposta modal tem status RESPONDE, isto é, as candidatas à entrega; as recusas originadas no próprio gerador independem do limiar e são reportadas à parte. A cobertura reportada no ponto de operação é calculada sobre **todas** as consultas do subconjunto de teste (Equação 5, com n = total), contando como não respondidas tanto as recusas do gerador quanto as recusas por entropia; a curva de risco e cobertura usada no teste de G é condicional às candidatas e assim é rotulada. Gerações cortadas pelo limite de *tokens* são falhas técnicas, reportadas à parte e não contadas como recusa.
>
> **Teste confirmatório (H₀).** Calcula-se o ganho normalizado G sobre a curva de risco e cobertura (Equação 7 e seguintes), tratando-se os empates pelo valor esperado sob desempate aleatório. A distribuição de G sob H₀ é obtida por permutação: os rótulos eᵢ são embaralhados B = 10.000 vezes, preservando-se os valores uᵢ, e o nível descritivo unilateral é p = (1 + #{G* ≥ G})/(B + 1). Rejeita-se H₀ se p < 0,05. Reportam-se G e seu intervalo de confiança de 95% obtido por *bootstrap* percentil com 10.000 reamostras de consultas. A AUROC de uᵢ para a predição de eᵢ, com teste de Mann-Whitney, é reportada como complemento para comparação com a literatura; por ser outra estatística, não substitui o teste declarado.
>
> **Teste secundário (H₀′).** Somente se H₀ for rejeitada (procedimento hierárquico de sequência fixa), compara-se, entre as consultas em que B2 entregou resposta (status RESPONDE), a taxa de abstenção **por entropia** de B3 nas perguntas não respondíveis (C e D) e nas respondíveis (A e B), pelo teste exato de Fisher unilateral, reportando-se a diferença de proporções com IC de 95%. A abstenção total de B3 (gerador + entropia) e a recusa do gerador são reportadas por estrato apenas de forma descritiva, porque a recusa do gerador independe do mecanismo avaliado.
>
> **Calibração do limiar.** No subconjunto de validação, os valores observados de u são percorridos em ordem crescente, e cada um é aceito enquanto o limite superior de Clopper-Pearson (95%) para o risco não exceder r_max = [10%]; na primeira falha, o procedimento para (sequência fixa), e θ é o último valor aceito. O limiar é congelado antes do acesso ao subconjunto de teste. Como G e a AUROC independem de θ, o teste confirmatório não é afetado pela calibração.
>
> **Análises exploratórias.** Comparações pareadas de acerto entre configurações consecutivas (B1 × B0, B2 × B1) pelo teste exato de McNemar; utilidade com custo assimétrico c = [valor derivado do AHP] entre B3 e B2; métricas do RAGAS; resultados por estrato; análise de sensibilidade com a correção de Miller. Por serem exploratórias, essas análises não sustentam conclusões confirmatórias.
>
> **Dimensionamento amostral.** O número de candidatas n é o menor que atinge poder de 80% para o teste de permutação sobre G (unilateral, α = 0,05), estimado por simulação: reamostram-se com reposição os pares (uᵢ, eᵢ) do ciclo exploratório em tamanho n, aplica-se em cada repetição o teste de permutação (500 permutações) e computa-se a fração de rejeições em 500 repetições. O subconjunto de teste tem ⌈n / f⌉ itens, sendo f a fração de candidatas observada na validação, acrescida de margem de 20%. Se o subconjunto de teste já estiver formado e for menor que o necessário, novos itens são elaborados sem execução do artefato sobre eles ou, na impossibilidade, reporta-se o poder efetivamente obtido.

---

## Checklist de correção

- [ ] C1: trocar o teste confirmatório para permutação sobre G (AUROC só como complemento)
- [ ] C2: B3 × B2 na exatidão → exploratório, ou utilidade com custo c
- [ ] C3: McNemar para binários pareados; rank-biserial pareada; teste t só como sensibilidade
- [ ] C4: z_{1−α} unilateral; ARE do Wilcoxon; s_d (e não s) na Equação 8; poder por simulação da própria permutação; n de candidatas → ⌈n/f⌉ itens
- [ ] C5: Quadro de definição de eᵢ por estrato
- [ ] C6: `status` estruturado; abstenção do gerador separada da abstenção por entropia
- [ ] C7: sequência fixa; H₀′ como "não é superior"; Fisher unilateral sobre a abstenção por entropia entre as candidatas
- [ ] C8: limitação de construto; granularidade; regra do estrato B; validação do parser
- [ ] C9: critério do limiar declarado (risco-alvo com Clopper-Pearson, em sequência fixa)
- [ ] C10: ponte AHP → c, ou remover a frase; reportar o AHP
- [ ] I1–I18 (lista acima)
- [ ] F1–F17
- [ ] D1–D4
- [ ] E1
- [ ] G1–G13 (método e desenho)
- [ ] G14–G22 (conceitos e redação)
- [ ] G23–G28 (ABNT e forma)
