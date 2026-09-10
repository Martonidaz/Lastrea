# Revisão dos conceitos frágeis

Cinco conceitos que o seu texto usa e não consolida. Cada um segue o mesmo
percurso: **intuição → formalismo com cada símbolo definido → a armadilha → a
pergunta que a banca vai fazer**.

Ao final de cada bloco há perguntas de verificação. Responda antes de olhar a
resposta — o objetivo é você conseguir defender isto oralmente, e ler não é o
mesmo que conseguir explicar.

---

## 1. Entropia de token × entropia semântica

### 1.1 A intuição, antes de qualquer fórmula

Imagine que você pergunta dez vezes à mesma pessoa: *"em quantos dias úteis
liquida uma operação com ação na B3?"*

**Cenário A** — ela responde:
> "D+2" · "em dois dias úteis" · "dois dias" · "no segundo dia útil" · "D+2"…

Dez respostas, redações diferentes. Ela está **segura**? Está. Todas dizem a
mesma coisa.

**Cenário B** — ela responde:
> "D+2" · "D+1" · "D+3" · "no mesmo dia" · "D+2"…

Agora ela está **chutando**. As respostas se contradizem.

Entropia mede exatamente essa diferença — **quanto o sistema discorda de si
mesmo**. Cenário A: entropia baixa. Cenário B: entropia alta.

A pergunta seguinte é: **discorda em quê?**

- A **entropia de token** olha as *palavras*. No cenário A, ela vê dez sequências
  de texto diferentes e conclui "muita variação, muita incerteza". **Está
  errada.** A pessoa estava certa o tempo todo.
- A **entropia semântica** primeiro agrupa por *significado* e só depois mede.
  No cenário A ela vê **um único significado** e conclui incerteza zero. Correto.

**Essa é a contribuição inteira do artigo do Farquhar, e é a sua tese.** Se você
souber explicar isso com este exemplo na arguição, o conceito está dominado.

### 1.2 O formalismo, símbolo por símbolo

Shannon, primeiro:

```
H = − Σᵢ₌₁ⁿ  pᵢ · log(pᵢ)
```

| Símbolo | Lê-se | É |
|---|---|---|
| `H` | agá | a entropia — o número que sai no fim |
| `Σ` | somatório | "some tudo que vem a seguir" |
| `i = 1` até `n` | i indo de 1 a n | o contador da soma; percorre cada resultado possível |
| `pᵢ` | pê índice i | a probabilidade do resultado *i*. Sempre entre 0 e 1 |
| `log` | logaritmo | usamos base *e* (log natural, `ln`) |
| `−` na frente | menos | **existe por um motivo algébrico**, ver abaixo |

**Por que o sinal de menos.** Logaritmo de número entre 0 e 1 é sempre negativo.
Confira: `ln(0,5) = −0,693`. `ln(0,1) = −2,303`. Como todo `pᵢ` está entre 0 e 1,
cada termo `pᵢ · log(pᵢ)` sai negativo, e a soma toda sai negativa. O menos na
frente inverte o sinal e faz a entropia sair positiva — que é como queremos, já
que "quantidade de incerteza" não faz sentido negativa.

**Conta feita à mão, cenário B.** Suponha que das dez respostas: 5 dizem D+2,
3 dizem D+1, 2 dizem D+3. As probabilidades são as frequências:

```
p₁ = 5/10 = 0,5     p₂ = 3/10 = 0,3     p₃ = 2/10 = 0,2

H = − [ 0,5·ln(0,5) + 0,3·ln(0,3) + 0,2·ln(0,2) ]
  = − [ 0,5·(−0,6931) + 0,3·(−1,2040) + 0,2·(−1,6094) ]
  = − [ −0,3466 − 0,3612 − 0,3219 ]
  = − [ −1,0297 ]
  = 1,0297 nats
```

**Cenário A**, com um único significado: `p₁ = 1,0`, e `ln(1) = 0`, logo `H = 0`.

Refaça essa conta na calculadora. É a conta que sustenta o trabalho inteiro.

### 1.3 A entropia semântica

```
SE(x) = − Σᵢ₌₁^|C|  P(Cᵢ | x) · log P(Cᵢ | x)
```

É a **mesma fórmula de Shannon**. Só mudou sobre o que se soma:

| Símbolo | Significa |
|---|---|
| `x` | a pergunta |
| `C` | o conjunto de *clusters* de significado |
| `|C|` | quantos *clusters* há (as barras significam "número de elementos de") |
| `Cᵢ` | o i-ésimo *cluster* |
| `P(Cᵢ \| x)` | probabilidade de a resposta cair no significado `Cᵢ`, **dado** que a pergunta foi `x`. A barra `\|` lê-se **"dado que"** |

E na variante discreta — a que você vai usar — essa probabilidade é só uma
contagem:

```
P(Cᵢ | x) ≈ (quantas das M amostras caíram em Cᵢ) / M
```

**Nada mais que isso.** Toda a sofisticação está em *como formar os clusters*,
não na fórmula.

### 1.4 A armadilha que está no seu texto

O documento 7 (e o 8, e o 9) imprime:

```
SE(x) = − Σ_c  P(x) log log P(x)          ← ERRADO
```

Três defeitos:
1. `P(x)` é a probabilidade da **pergunta**, não do cluster. Como não depende de
   `c`, somar sobre `c` daria apenas `|C| · P(x)·log P(x)` — não é entropia de
   coisa nenhuma.
2. `log log` duplicado.
3. Falta o índice do somatório.

E o mais grave: **o parágrafo logo abaixo da equação descreve corretamente
`P(c|x)`**. Texto e fórmula se contradizem na mesma página. Corrija.

### ✅ Verifique-se

1. Um modelo responde dez vezes "a alíquota é 15%", com dez redações diferentes.
   Entropia de token: alta ou baixa? Entropia semântica: alta ou baixa? Qual das
   duas está certa sobre a confiança do modelo?
2. Com M = 10 amostras, qual o **valor máximo** que `SE` pode assumir em nats?
   E por que dividir por esse valor torna o limiar comparável entre execuções com
   M diferentes?
3. Se `SE = 0`, o modelo está **correto** ou apenas **consistente**? *(Esta
   distinção é uma pergunta provável de banca.)*

<details><summary>Respostas</summary>

1. Token: **alta** (dez strings distintas). Semântica: **baixa** (um significado).
   A semântica está certa — o modelo estava seguro e correto.
2. `ln(10) ≈ 2,303`, atingido quando as dez amostras caem em dez clusters
   distintos. Dividir por `ln(M)` põe o resultado em [0,1] independentemente de
   M; sem isso, um limiar calibrado com M=10 significaria outra coisa com M=5.
3. Apenas **consistente**. Entropia mede autoconsistência, não verdade. Um modelo
   pode estar consistentemente errado — e essa é a **limitação central do
   método**, que você deve declarar no texto antes que a banca declare por você.
   É também exatamente por isso que o RAG existe no desenho: ancorar a geração no
   documento recuperado ataca a parte que a entropia não cobre.

</details>

---

## 2. O que o RAGAS realmente mede

### 2.1 As duas métricas, sem jargão

**Faithfulness (fidelidade)** responde: *"tudo o que o sistema afirmou está
sustentado pelo trecho que ele recuperou?"*

O procedimento: quebra a resposta em afirmações atômicas, e para cada uma
pergunta a um LLM juiz se ela é dedutível do contexto. A nota é uma fração:

```
Faithfulness = afirmações sustentadas pelo contexto / total de afirmações
```

Se a resposta tem 4 afirmações e 3 são sustentadas, a nota é 0,75.

**Answer relevancy (relevância)** responde: *"a resposta é sobre a pergunta, ou o
sistema enrolou?"* Penaliza resposta evasiva, tangencial ou redundante.

### 2.2 O que elas NÃO medem — e este é o ponto

**Faithfulness não mede verdade.** Ela mede **aderência ao contexto recuperado**.

Consequência direta e desconfortável: se o recuperador trouxer o artigo **errado**
e o gerador responder fielmente com base nele, a *faithfulness* é **1,0** e a
resposta está **factualmente errada**.

Repita isso até internalizar. É a pergunta mais provável de banca sobre o seu
capítulo de avaliação, e o texto atual não tem resposta para ela.

**Como o seu desenho responde:** com a métrica primária de **Acerto de
Fundamentação**, que checa se o dispositivo citado é o dispositivo correto — e
que é imune a esse problema, porque compara contra o gabarito do golden dataset,
não contra o contexto recuperado. Por isso a métrica primária vem primeiro no
texto e o RAGAS entra como corroboração.

### 2.3 Por que o RAGAS não cabia no artefato dos docs 8/9

Verificado na documentação oficial: *Faithfulness* exige **três** entradas —
`user_input`, `response` e **`retrieved_contexts`**.

Numa conversa comum com o ChatGPT não existe contexto recuperado. O denominador
da métrica não existe. Não é difícil de implementar: é **indefinido**.

Este é o argumento técnico que sustenta a mudança de escopo, e ele é
verificável — não é preferência.

### 2.4 O juiz também precisa ser julgado

O RAGAS usa um LLM como juiz (*LLM-as-a-judge*). Logo:

> **Se o juiz erra, a sua medida erra — e você não saberia.**

Nenhum dos três documentos trata disso. A correção custa meia página e uma tarde:
anote 50 pares à mão, compare com o RAGAS, reporte concordância e **κ de Cohen**.

Sobre o κ, já que é estatística e você quer a base: suponha 85% de concordância.
Parece ótimo — mas se 80% dos itens forem "fiel", dois avaliadores que
respondessem "fiel" sempre também concordariam em 80%. O κ desconta essa
concordância acidental:

```
κ = (P_o − P_e) / (1 − P_e)
```

- `P_o` = concordância **observada** (0,85 no exemplo);
- `P_e` = concordância **esperada por acaso**, calculada a partir das frequências
  marginais dos dois avaliadores;
- numerador: "quanto você concordou **além** do acaso";
- denominador: "quanto seria **possível** concordar além do acaso";
- a razão põe o resultado numa escala em que 0 = acaso puro e 1 = perfeito.

Convenção: > 0,60 substancial, > 0,80 quase perfeita.

### ✅ Verifique-se

1. O sistema recupera o artigo errado e responde fielmente com base nele.
   *Faithfulness*? Acerto de Fundamentação? O que isso ensina sobre depender de
   uma única métrica?
2. Por que *faithfulness* é indefinida numa conversa com o ChatGPT?
3. Dois avaliadores concordam em 90% dos itens, mas 95% dos itens são da mesma
   classe. O κ será alto ou baixo? Por quê?

<details><summary>Respostas</summary>

1. *Faithfulness* = **1,0** (a resposta é fiel ao que foi recuperado). Acerto de
   Fundamentação = **0** (o dispositivo citado não é o do gabarito). Ensina que
   *faithfulness* mede aderência, não verdade — e que uma métrica que depende do
   recuperador não pode auditar o recuperador.
2. Porque exige `retrieved_contexts`, e numa conversa direta não há recuperação.
   Sem contexto, não há afirmações "sustentadas pelo contexto" para contar.
3. **Baixo.** Com 95% numa classe, dois avaliadores chutando a classe majoritária
   já concordariam ~90% por acaso. `P_o ≈ P_e`, o numerador vai a zero, e κ ≈ 0.
   É exatamente o caso em que a concordância percentual engana e o κ não.

</details>

---

## 3. QFD, DSR e a "Margem de Superioridade"

### 3.1 O que o QFD é de verdade

QFD é um método para **traduzir o que o cliente quer no que o engenheiro
constrói**. A Casa da Qualidade tem quatro partes:

1. **A voz do cliente** — demandas na linguagem do cliente. *"Não quero receber
   uma resposta errada com cara de certa."*
2. **Os pesos** — importância relativa de cada demanda, dada pelo cliente.
3. **Os requisitos técnicos** — a tradução para engenharia. *"Limiar de abstenção
   por entropia semântica normalizada."*
4. **A matriz de relacionamento** — quanto cada requisito atende cada demanda.

**A pergunta que derruba o QFD do seu texto: quem é o cliente?**

Se não houve cliente, não houve voz do cliente, e o que existe é uma lista de
requisitos com nome de método. Cinco entrevistas na [corretora] resolvem isso em uma
tarde e transformam o QFD de figura de retórica em método aplicado — além de
darem origem legítima ao requisito de abstenção, que hoje é preferência sua.

### 3.2 "Margem de Superioridade"

Procurei o termo na literatura de QFD para software e **não o encontrei como
construto canônico**. O que existe na Matriz da Qualidade é a **taxa de melhoria**
(razão entre meta e desempenho atual) e o **benchmarking competitivo**.

Some-se a isso que HERZWURM, SCHOCKERT e PIETSCH (2003) — a fonte que você
atribui ao conceito — **não está na sua lista de referências**.

Duas saídas honestas:

**(a) Terminologia canônica.** Use "taxa de melhoria" e "benchmarking
competitivo", citando fonte que de fato os define.

**(b) Definição operacional própria** — e esta é a mais forte:

> Define-se **Margem de Superioridade** (`δ_mín`) como a menor diferença absoluta
> na métrica primária, entre a arquitetura proposta e o *baseline*, que os
> usuários entrevistados consideram relevante para adoção. O valor foi estipulado
> em `δ_mín = ___` p.p. a partir da priorização obtida na Casa da Qualidade.

A opção (b) é academicamente superior **desde que você declare que a definição é
sua**. Ela ainda amarra três coisas que hoje flutuam soltas: o QFD passa a
alimentar o desenho experimental, `δ_mín` vira a entrada do cálculo de tamanho de
amostra, e a decisão de sucesso deixa de ser "deu p < 0,05" para ser "o ganho
superou a margem que os usuários declararam relevante".

O que **não pode** é usar um termo como se fosse consagrado, atribuindo-o a uma
fonte ausente.

### 3.3 DSR — o que ela exige e o que falta

A Design Science Research exige **rigor** (fundamentação na literatura),
**relevância** (o problema vem do campo) e **avaliação** (o artefato é medido).

| Exigência | Estado atual |
|---|---|
| Rigor | ✅ o referencial é bom |
| Relevância | ⚠️ o problema é **postulado**, não levantado. As entrevistas resolvem |
| Avaliação | ❌ o Capítulo 4 não tem resultado nenhum |

DSR também pressupõe **ciclos**: construir, avaliar, aprender, refinar. O texto
descreve um ciclo único. Mesmo dois ciclos pequenos — piloto e definitivo — já
caracterizam a iteração, e você **já vai fazer isso** no plano (semana 7 pilota,
semana 8 executa). Basta nomear no texto como ciclos DSR e a exigência está
atendida sem trabalho extra.

### ✅ Verifique-se

1. Qual a diferença entre um requisito que **veio** do cliente e um requisito que
   **você** decidiu e escreveu numa matriz? Por que isso importa na DSR?
2. Por que definir `δ_mín` antes de rodar o experimento é diferente de olhar o
   resultado e declarar que foi bom?

<details><summary>Respostas</summary>

1. O primeiro é evidência empírica; o segundo é premissa do pesquisador. A DSR
   exige que o problema tenha origem no campo — sem isso, o ciclo "identificar o
   problema" fica vazio e o artefato resolve um problema que você presumiu
   existir.
2. Definir antes é **pré-registro**: você se compromete com o critério de sucesso
   sem conhecer o resultado. Definir depois é escolher o critério que o resultado
   satisfaz — o que sempre "funciona" e por isso não prova nada. É a mesma lógica
   de calibrar o limiar no conjunto de validação e não no de teste.

</details>

---

## 4. Por que o teste estatístico está mal especificado

Quatro problemas encadeados. Cada um sozinho já custaria nota em Metodologia.

### 4.1 A fórmula é de outro problema

A Equação 4, `n = (Z·s/w)²`, dimensiona amostra para **estimar uma média com
margem de erro `w`**. É a pergunta *"quantas medições preciso para saber a nota
média do meu sistema com ±0,05 de erro?"*

Só que a sua pergunta é outra: *"quantas perguntas preciso para detectar que o
sistema A é melhor que o B?"* São problemas diferentes, com fórmulas diferentes.

### 4.2 Falta o conceito de poder

A fórmula da Equação 4 controla apenas o **erro tipo I** — dizer que há efeito
quando não há (o `Z` do nível de confiança). Ela não controla o **erro tipo II** —
não enxergar um efeito que existe.

A probabilidade de enxergar um efeito real chama-se **poder** (`1 − β`), e por
convenção se busca 80%. A fórmula correta para comparação pareada:

```
n = ( (Z_{α/2} + Z_β) · s_d / δ )²
```

| Símbolo | É |
|---|---|
| `Z_{α/2}` | escore normal do nível de significância (1,96 para α=0,05 bilateral) |
| `Z_β` | escore normal do poder (0,84 para 80%; 1,28 para 90%) |
| `s_d` | desvio-padrão **das diferenças pareadas**, não das notas de um braço |
| `δ` | a menor diferença relevante — a sua `δ_mín` do QFD |

**Por que isso importa na prática:** um experimento subdimensionado que devolve
"não significativo" **não prova que não há efeito**. Prova que faltou poder. Se
você rodar com n insuficiente e der não significativo, não poderá concluir nada —
e terá gasto o experimento inteiro.

### 4.3 O desenho é pareado e o texto trata como independente

As **mesmas** perguntas passam por B2 e por B3. Isso é pareamento.

Por que importa: cada pergunta tem uma dificuldade própria. Perguntas difíceis
puxam a nota dos **dois** braços para baixo. Ao comparar as médias como se as
amostras fossem independentes, essa variação de dificuldade entra como ruído. Ao
comparar **par a par** (a diferença dentro de cada pergunta), ela se cancela.

Consequência: o teste pareado enxerga efeitos **menores** com o **mesmo** n. É
poder de graça, e o desenho atual está jogando fora.

### 4.4 A normalidade está mal justificada

O texto invoca o Teorema do Limite Central com `n ≥ 30`. O TLC de fato garante
que a distribuição das **médias** tende à normal conforme n cresce. Mas:

- as notas do RAGAS vivem em **[0,1]** e se acumulam nas pontas (muito 0 e muito
  1 — distribuição fortemente bimodal);
- para distribuições assim, a convergência exige n bem maior que 30;
- `n = 30` é regra de bolso para distribuições razoavelmente comportadas, não
  garantia universal.

**Solução simples:** use **Wilcoxon pareado**, que não exige normalidade. Ou rode
os dois e reporte ambos — coincidindo, o resultado é robusto; divergindo, você
aprendeu algo sobre seus dados e tem o que discutir no Capítulo 4.

### 4.5 As citações não sustentam o que se afirma

Duas verificadas:

- **WELLEK (2010)** é *Testing Statistical Hypotheses of **Equivalence and
  Noninferiority***. É um livro sobre provar que duas coisas são **equivalentes**
  ou **não inferiores** — o oposto de provar superioridade. Citá-lo para
  fundamentar um "Teste Estatístico de Superioridade" é, no mínimo, uma
  descrição imprecisa da fonte.
- **DEMŠAR (2006)** trata de comparar **vários classificadores sobre vários
  conjuntos de dados** (Friedman, Nemenyi). Você compara **dois braços sobre um
  conjunto**. Não é o método do artigo.

Nenhum dos dois está na sua lista de referências, aliás.

### ✅ Verifique-se

1. Seu experimento deu p = 0,08. Você conclui que o portão de entropia não
   funciona? O que mais precisa saber antes de concluir qualquer coisa?
2. Por que o teste pareado precisa de menos amostras que o não pareado para
   detectar o mesmo efeito?
3. Notas concentradas em 0 e 1 — por que `n ≥ 30` não basta para invocar o TLC?

<details><summary>Respostas</summary>

1. **Não.** Precisa saber o **poder** do teste e o **tamanho de efeito
   observado**. Se o poder era 30%, "não significativo" era o desfecho mais
   provável mesmo com efeito real. A conclusão correta é "não foi possível
   detectar", com o intervalo de confiança relatado — e não "não há efeito".
2. Porque a variação **entre perguntas** (umas são difíceis, outras fáceis) sai
   da conta. O teste pareado analisa a **diferença dentro de cada par**, onde a
   dificuldade da pergunta afeta os dois braços igualmente e se cancela. Sobra
   menos ruído, e o mesmo efeito fica detectável com menos observações.
3. Porque a velocidade de convergência do TLC depende da forma da distribuição.
   Distribuição bimodal com massa nos extremos é muito distante da normal, e a
   média amostral precisa de n bem maior para se aproximar dela. `n ≥ 30` é regra
   de bolso para distribuições unimodais e sem assimetria forte.

</details>

---

## 5. A pergunta que a banca vai fazer e o texto atual não responde

> *"Seu sistema não está simplesmente respondendo menos e por isso parecendo
> melhor?"*

Ela vai vir. E o desenho original não tem defesa.

**Por que é devastadora:** quando o portão se abstém, não há resposta para
pontuar. Se você descarta as abstenções e tira a média do resto, o número sobe —
não porque o sistema ficou melhor, mas porque ele parou de responder as perguntas
difíceis. No limite absurdo: abster-se em 99% dos casos e acertar o 1% restante
marcaria "100% de precisão".

**A resposta que você terá:**

> "Não, e o desenho controla exatamente isso. Reporto **risco e cobertura
> conjuntamente**, nunca a média isolada. A curva risco-cobertura mostra o risco
> em **cada** nível de cobertura, e o AURC resume a curva num número. Comparo
> contra dois pisos: o **acaso** — ordenar as respostas aleatoriamente — e o
> **oráculo**, que saberia de antemão quais estão erradas. O ganho normalizado
> diz onde meu detector caiu entre os dois. Se ele estivesse apenas respondendo
> menos, sem discriminar, ficaria colado no acaso."

Essa resposta transforma a pergunta mais perigosa da arguição no momento em que
você demonstra domínio metodológico. Vale ensaiá-la em voz alta.

---

## Referências para aprofundar

Curtas e específicas, na ordem em que valem a pena:

| Tema | Fonte | Onde exatamente |
|---|---|---|
| Entropia semântica | FARQUHAR et al. (2024), *Nature* 630:625-630 | seção **Methods**, equações (1) a (5) |
| Predição seletiva | EL-YANIV; WIENER (2010), *JMLR* 11:1605-1641 | seções 1–2, definição de risco-cobertura |
| Teoria da informação | COVER; THOMAS, *Elements of Information Theory*, 2. ed. | **cap. 2**, §2.1 a §2.4 |
| Poder e dimensionamento | MONTGOMERY; RUNGER, 5. ed. | **cap. 9**, §9.1 (erros I e II) e §9.3 |
| Não paramétricos | CONOVER, *Practical Nonparametric Statistics*, 3. ed. | **cap. 5** (Wilcoxon pareado) |
| Kappa de Cohen | COHEN (1960), *Educ. Psychol. Meas.* 20(1):37-46 | o artigo inteiro, 9 páginas |
| DSR | HEVNER et al. (2004), *MIS Quarterly* 28(1):75-105 | as **sete diretrizes**, p. 82-90 |
| QFD | AKAO, *Quality Function Deployment*, 1990 | cap. da Casa da Qualidade |

**Se você só ler duas:** a seção *Methods* do Farquhar (é curta e é a sua tese) e
o capítulo 9 do Montgomery (é o que conserta o seu Capítulo 3).
