# As equações e as contas do TCC, para lápis e papel

Este arquivo reúne **todas as contas do TCC**: as seis equações numeradas do texto e as contas que aparecem sem número
(o BM25, a Lei de Amdahl, o *bootstrap*, o tamanho da amostra...). Cada seção segue a mesma ordem:

1. **a fórmula**, como está no texto;
2. **cada símbolo**, um por um, em português;
3. **um exemplo pequeno**, resolvido passo a passo, que dá para fazer à mão;
4. **a mesma conta com os números de verdade** do TCC;
5. **por que a engenharia fez assim**;
6. **exercícios**, com as respostas no fim (seção 10).

**Como estudar.** Papel, lápis e uma calculadora simples (a do celular serve). Tente o exemplo antes de ler a
resolução. Quando terminar uma seção, abra o caderno correspondente (`academic/research/notebooks/0*.ipynb`): ele faz a mesma conta sobre
as 106 perguntas e confere com o número oficial.

**Convenções.** Vírgula decimal, como no texto (0,5 é meio). No meio das contas, 4 casas decimais; no resultado, 2 ou 3.
O sinal ≈ quer dizer "aproximadamente", porque houve arredondamento. Os nomes das configurações são os do texto (RAG,
RAG+V...); entre parênteses, quando ajuda, o código do experimento (G0, G1...).

| § | Assunto | Seção do TCC | Equação | Caderno |
|---|---|---|---|---|
| 0 | a caixa de ferramentas: somatório, porcentagem, logaritmo, indicadora, percentil, normal | — | — | — |
| 1 | a busca: BM25, cosseno e a fusão RRF | 2.2 e 3.2 | 1 | 02 |
| 2 | o modelo e a consistência: temperatura, entropia, entropia semântica, *s*(*x*) | 2.1 e 2.3 | 2, 3 e 4 | 02 e 03 |
| 3 | as métricas: VP, FP, FN, precisão, revocação, F1 e risco | 2.5 e 4 | 5 | 05 |
| 4 | a predição seletiva: cobertura, AURC e o ganho *G* | 2.5 e 4 | 6 | 05 |
| 5 | a incerteza: hipóteses, *bootstrap*, IC, teste unilateral e permutação | 2.5, 3.4 e 4.2 | — | 05 |
| 6 | o desempenho: o tempo, a Lei de Amdahl, o ponto flutuante e a fila | 3.3 | — | 07 |
| 7 | a engenharia de dados em números: reconciliação, hash, contexto, divisão | 2.4, 3.1 e 3.2 | — | 04 |
| 8 | o tamanho da amostra e o poder de um teste novo | 5 (continuidade) | — | 06 |
| 9 | a pesquisa operacional: Pareto e o custo esperado do τ | 4.2 | — | 07 |
| 10 | as respostas dos exercícios | — | — | — |

**Atenção: a mesma letra, significados diferentes.** A matemática tem poucas letras para muitas ideias, e o TCC
reaproveita algumas. Sempre leia a letra junto com a seção:

| Letra | Na seção 1 (busca) | Na seção 4 (AURC) | Na seção 6 (Amdahl) | Em outras |
|---|---|---|---|---|
| *k* | a constante da RRF (60) | a posição na fila (1, 2, 3...) | a aceleração da GPU | — |
| *f* | quantas vezes o termo aparece no trecho | — | a fração do trabalho na GPU | — |
| *P* | — | — | — | precisão (seção 3) ou probabilidade, como em $P(C_i \mid x)$ (seção 2) |
| *n* | em quantos trechos o termo aparece, *n*(*t*) | quantas respostas há | — | quantas perguntas (seção 8) |
| *b* | o peso do tamanho no BM25 (0,75) | — | — | — |

---

## 0. A caixa de ferramentas

Antes das equações do TCC, as oito ferramentas que elas usam. Se alguma já é familiar, pule.

### 0.1 O somatório Σ

O Σ (a letra grega sigma maiúscula) quer dizer "some". Os números embaixo e em cima dizem de onde a onde:

$$\sum_{j=1}^{4} j = 1 + 2 + 3 + 4 = 10$$

Lê-se: "a soma de *j*, para *j* de 1 até 4". O *j* é só um contador; poderia ser qualquer letra. Às vezes, embaixo,
vem um conjunto em vez de um intervalo: $\sum_{t \in q}$ quer dizer "some para cada termo *t* da pergunta *q*".

Uma regra útil: um número que multiplica todas as parcelas pode sair do somatório.
$\sum_{j=1}^{3} 2j = 2 + 4 + 6 = 12 = 2 \times (1 + 2 + 3)$.

### 0.2 Frações, porcentagens e pontos percentuais

- **Fração:** 15 erradas em 40 entregues é $15/40 = 0{,}375$. Multiplicar por 100 dá a porcentagem: 37,5%.
- **Ponto percentual (p.p.)** é a **diferença** entre duas porcentagens. O risco caiu de 45,3% para 37,5%: caiu
  **7,8 pontos percentuais**, que é diferente de "caiu 7,8%". Em porcentagem relativa, a queda foi de
  $7{,}8 / 45{,}3 = 17\%$ do risco original. O TCC fala em pontos ("ao custo de 7 pontos de revocação").

### 0.3 Potências, raízes e a exponencial

- $3^2 = 3 \times 3 = 9$; $\sqrt{9} = 3$, porque $3^2 = 9$. A raiz desfaz o quadrado.
- O número de Euler, $e \approx 2{,}718$, aparece sempre que algo cresce ou decai continuamente. A **exponencial**
  $e^x$ transforma qualquer número num número **positivo**, e um *x* maior dá um resultado maior:
  $e^0 = 1$, $e^1 = 2{,}718$, $e^2 = 7{,}389$, $e^{-1} = 0{,}368$.

### 0.4 O logaritmo natural (ln)

O **logaritmo natural** desfaz a exponencial: $\ln x$ é o número que, posto em cima do *e*, dá *x*. Como $e^0 = 1$,
$\ln 1 = 0$; como $e^1 = e$, $\ln e = 1$. Três propriedades bastam para o TCC:

1. $\ln(a \times b) = \ln a + \ln b$ (o logaritmo transforma multiplicação em soma);
2. $\ln(a / b) = \ln a - \ln b$;
3. para *x* entre 0 e 1, $\ln x$ é **negativo** (ex.: $\ln 0{,}5 = -0{,}6931$). É por isso que as entropias da seção 2
   têm um sinal de menos na frente.

**Tabela para as contas à mão** (4 casas):

| *x* | 0,1 | 0,2 | 0,25 | 0,3 | 0,4 | 0,5 | 0,6 | 0,7 | 0,75 | 0,8 | 0,9 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ln *x* | −2,3026 | −1,6094 | −1,3863 | −1,2040 | −0,9163 | −0,6931 | −0,5108 | −0,3567 | −0,2877 | −0,2231 | −0,1054 |

| *x* | 1 | 1,5 | 1,6 | 2 | 2,6667 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| ln *x* | 0 | 0,4055 | 0,4700 | 0,6931 | 0,9808 | 1,0986 | 1,3863 | 1,6094 | 2,3026 |

Repare que $\ln 0{,}5 = -\ln 2$ (propriedade 2: $\ln(1/2) = \ln 1 - \ln 2 = 0 - 0{,}6931$).

### 0.5 Média, fração e a função indicadora

- **Média:** some e divida pela quantidade. A média de 2, 4 e 9 é $(2 + 4 + 9)/3 = 5$.
- **Função indicadora** $\mathbb{I}[\text{condição}]$: vale **1** se a condição é verdadeira e **0** se é falsa.
  $\mathbb{I}[2 = 2] = 1$; $\mathbb{I}[2 = 3] = 0$. Somar indicadoras é **contar**; e a média de indicadoras é a
  **fração** de vezes em que a condição valeu. A Equação 4 do TCC é exatamente isso.

### 0.6 Conjuntos e probabilidade

- $t \in q$: "*t* pertence a *q*" (o termo *t* está na pergunta *q*).
- $|C|$: quantos elementos o conjunto *C* tem. Se $C = \{\text{A}, \text{B}\}$, $|C| = 2$.
- $P(A)$: a probabilidade de *A*, um número de 0 (impossível) a 1 (certo). Com resultados igualmente prováveis, é a
  fração dos casos favoráveis.
- $P(A \mid B)$: a probabilidade de *A* **dado** *B*, isto é, sabendo que *B* aconteceu. Na seção 2,
  $P(C_i \mid x)$ é a chance de a resposta cair no grupo $C_i$ quando a entrada é *x*.

### 0.7 O percentil

O **percentil *p*** de uma lista de números é o valor abaixo do qual fica *p*% da lista. Ponha os números em ordem:
em 10.000 valores, o percentil 2,5 fica perto do 250º valor, e o 97,5, perto do 9.750º. O TCC usa percentis para os
intervalos de confiança (seção 5).

### 0.8 A distribuição normal e a tabela z

A **normal** é a curva em forma de sino. A **normal padrão** (*Z*) tem média 0 e desvio 1. Duas funções resolvem
quase tudo:

- $\Phi(z)$: a área à esquerda de *z*, isto é, a chance de *Z* ser menor que *z*. $\Phi(0) = 0{,}5$, porque o sino é
  simétrico.
- $z_{p}$: o ponto que deixa a área *p* à esquerda. É o inverso de Φ: $\Phi(z_p) = p$.

| *p* | 0,80 | 0,90 | 0,95 | 0,975 | 0,99 |
|---|---|---|---|---|---|
| $z_p$ | 0,8416 | 1,2816 | 1,6449 | 1,9600 | 2,3263 |

E o caminho contrário, a área à esquerda de alguns *z*:

| *z* | −2 | −1 | −0,5 | −0,44 | −0,43 | 0 | 0,5 | 1 | 2 |
|---|---|---|---|---|---|---|---|---|---|
| $\Phi(z)$ | 0,0228 | 0,1587 | 0,3085 | 0,3300 | 0,3336 | 0,5 | 0,6915 | 0,8413 | 0,9772 |

Pela simetria, $\Phi(-z) = 1 - \Phi(z)$. Exemplo: $\Phi(-1{,}6449) = 1 - 0{,}95 = 0{,}05$.

### Exercícios 0

- **E0.1** Calcule $\sum_{j=1}^{4} j^2$ e $\sum_{j=2}^{4} \frac{1}{j}$.
- **E0.2** A revocação caiu de 0,537 para 0,463. Quantos pontos percentuais? E quanto por cento, em relação ao valor
  original?
- **E0.3** Usando só $\ln 2 = 0{,}6931$ e $\ln 10 = 2{,}3026$ e as propriedades, calcule $\ln 0{,}2$ e $\ln 20$.
- **E0.4** A gulosa respondeu 17,5%, e as amostras, 17,5%; 20%; 17,5%; 17,5%; 15%. Escreva a indicadora
  $\mathbb{I}[\text{amostra} = 17{,}5\%]$ de cada amostra e a fração delas que vale 1.

---

## 1. A busca: BM25, cosseno e RRF (seção 2.2 e Equação 1)

A busca escolhe, entre as 110 unidades publicadas, as que o modelo vai ler. São duas buscas e uma fusão:

```
pergunta ──► BM25 (por palavras) ──► lista 1 ─┐
        └──► densa (por sentido) ──► lista 2 ─┴─► RRF (pela posição) ──► as 5 primeiras + vizinhas = o contexto
```

### 1.1 O BM25: a busca por palavras

$$\text{BM25}(q, d) = \sum_{t \in q} \text{IDF}(t) \cdot \frac{f(t,d)\,(k_1 + 1)}{f(t,d) + k_1\left(1 - b + b\,\dfrac{|d|}{\text{med}}\right)}
\qquad
\text{IDF}(t) = \ln\left(1 + \frac{N - n(t) + 0{,}5}{n(t) + 0{,}5}\right)$$

Símbolo por símbolo:

- *q* é a pergunta e *d* um trecho (uma unidade de conhecimento), os dois já como **termos**: sem acento, em
  minúsculas e sem as palavras vazias ("de", "a", "que"...);
- $t \in q$: cada termo *t* da pergunta, **sem repetir** (se "dia" aparece duas vezes na pergunta, conta uma);
- $f(t, d)$: quantas vezes *t* aparece em *d* (a frequência);
- $|d|$: quantos termos *d* tem; **med**: a média de termos por trecho na base (82,4 no TCC);
- *N*: quantos trechos há na base (110); $n(t)$: em quantos deles *t* aparece;
- $k_1 = 1{,}2$ e $b = 0{,}75$: os dois parâmetros, os valores usuais (ROBERTSON; ZARAGOZA, 2009).

A fórmula junta **três ideias**, uma em cada pedaço:

1. **Raridade (o IDF).** Um termo que está em poucos trechos ("extrato") separa mais do que um que está em quase
   todos ("dia"). Quanto menor $n(t)$, maior o IDF.
2. **Frequência com saturação.** Repetir o termo ajuda, mas cada repetição ajuda menos. Num trecho de tamanho médio,
   o fator $f(k_1+1)/(f + k_1)$ vale 1,00 com *f* = 1; 1,38 com 2; 1,57 com 3; e nunca passa de $k_1 + 1 = 2{,}2$.
3. **Tamanho.** A mesma ocorrência vale mais num trecho curto. O pedaço $1 - b + b\,|d|/\text{med}$ vale 1 no trecho
   médio, menos de 1 no curto e mais de 1 no longo; como ele fica no denominador, o trecho longo perde nota.

**Exemplo à mão.** Uma base de 3 trechos, já em termos: d1 = [resgate, tesouro, dois, dias, uteis] (5 termos);
d2 = [imposto, renda, resgate] (3); d3 = [imposto, acoes, imposto, fundos] (4). Pergunta: "imposto de renda", que
vira [imposto, renda].

1. $N = 3$ e $\text{med} = (5 + 3 + 4)/3 = 4$.
2. "imposto" está em 2 trechos: $\text{IDF} = \ln\left(1 + \frac{3 - 2 + 0{,}5}{2 + 0{,}5}\right) = \ln(1 + 0{,}6) = \ln 1{,}6 = 0{,}4700$.
3. "renda" está em 1 trecho: $\text{IDF} = \ln\left(1 + \frac{3 - 1 + 0{,}5}{1 + 0{,}5}\right) = \ln(1 + 1{,}6667) = \ln 2{,}6667 = 0{,}9808$.
   Mais rara, vale o dobro.
4. **d2** ($|d| = 3$): o pedaço do tamanho é $1 - 0{,}75 + 0{,}75 \times 3/4 = 0{,}25 + 0{,}5625 = 0{,}8125$ (trecho
   curto). Cada termo aparece 1 vez, então o fator é $\frac{1 \times 2{,}2}{1 + 1{,}2 \times 0{,}8125} = \frac{2{,}2}{1{,}975} = 1{,}1139$.
   Nota: $0{,}4700 \times 1{,}1139 + 0{,}9808 \times 1{,}1139 = 0{,}5235 + 1{,}0925 = 1{,}6160$ (o caderno, sem
   arredondar no meio, dá 1,6161).
5. **d3** ($|d| = 4$, o tamanho médio): o pedaço do tamanho vale 1. "imposto" aparece 2 vezes:
   $\frac{2 \times 2{,}2}{2 + 1{,}2 \times 1} = \frac{4{,}4}{3{,}2} = 1{,}375$. "renda" não está. Nota: $0{,}4700 \times 1{,}375 = 0{,}6463$.
6. **d1**: nenhum termo da pergunta. Nota 0.

Ordem: d2 (1,62) > d3 (0,65) > d1 (0). O d3 repete "imposto", mas o d2 ganha porque tem também "renda", o termo raro.

**Com os dados do TCC: a pergunta p076** ("Aplicação feita às 10h de um dia útil: a partir de que horas do dia útil
seguinte ela aparece no extrato?"). A unidade com a resposta, TD:s13.1, tem $|d| = 97$ termos, e $\text{med} = 82{,}4$:

- o pedaço do tamanho: $1 - 0{,}75 + 0{,}75 \times 97/82{,}4 = 0{,}25 + 0{,}8829 = 1{,}1329$ (um pouco mais longa que
  a média), e $k_1 \times 1{,}1329 = 1{,}3595$;
- os termos da pergunta que **não contribuem**: "10h", "horas" e "aparece" não estão em nenhuma unidade
  ($n(t) = 0$), e "feita" existe na base, mas não neste trecho ($f = 0$).

| Termo | *n*(*t*) | IDF | *f* | fator $\frac{f \times 2{,}2}{f + 1{,}3595}$ | parcela = IDF × fator |
|---|---|---|---|---|---|
| aplicacao | 19 | 1,7391 | 4 | 1,6420 | 2,856 |
| dia | 17 | 1,8473 | 2 | 1,3097 | 2,420 |
| util | 7 | 2,6946 | 2 | 1,3097 | 3,529 |
| partir | 10 | 2,3582 | 2 | 1,3097 | 3,089 |
| seguinte | 8 | 2,5695 | 1 | 0,9324 | 2,396 |
| extrato | 4 | 3,2055 | 3 | 1,5139 | 4,853 |

A soma das parcelas é **19,142**, a nota gravada pelo experimento, e ela foi a 1ª do BM25. (Com os números já
arredondados da tabela, a última casa pode sair diferente: $1{,}8473 \times 1{,}3097$ dá 2,419, e a soma, 19,142 ou
19,143. É o efeito do arredondamento, não um erro.) Confira uma linha à mão: para "extrato", $\frac{110 - 4 + 0{,}5}{4 + 0{,}5} = \frac{106{,}5}{4{,}5} = 23{,}6667$,
então $\text{IDF} = \ln 24{,}6667 = 3{,}2055$ (o ln, na calculadora); o fator é $\frac{3 \times 2{,}2}{3 + 1{,}3595} = \frac{6{,}6}{4{,}3595} = 1{,}5139$;
e a parcela, $3{,}2055 \times 1{,}5139 = 4{,}853$. O termo mais raro deu a maior parcela.

**Por que assim, na engenharia.** O BM25 não precisa de modelo nem de GPU, é rápido e acha o **termo exato** ("come-cotas",
"JCP", "D+1"), que é o forte de uma base de regras de negócio. O "1 +" dentro do logaritmo (a versão do Lucene, a
biblioteca de busca por trás do Elasticsearch e do Solr) impede IDF negativo para termo muito comum; na versão clássica, um termo que está em
mais da metade dos trechos tiraria nota.

### 1.2 A busca densa: vetores e cosseno

Um modelo de *embeddings* (o bge-m3) transforma cada texto num **vetor**, uma lista de 1.024 números, de modo que
textos de sentido parecido viram vetores que apontam para direções parecidas. Três contas:

$$a \cdot b = a_1 b_1 + a_2 b_2 + \dots \qquad \|a\| = \sqrt{a_1^2 + a_2^2 + \dots} \qquad \cos(a, b) = \frac{a \cdot b}{\|a\|\,\|b\|}$$

- $a \cdot b$, o **produto interno**: multiplica posição a posição e soma;
- $\|a\|$, a **norma**: o comprimento da seta (é o teorema de Pitágoras);
- o **cosseno** do ângulo entre as setas: 1 se apontam para o mesmo lado, 0 se são perpendiculares (sentidos sem
  relação), −1 se são opostas.

**Exemplo à mão:** $a = (3, 4)$ e $b = (4, 3)$.

1. $a \cdot b = 3 \times 4 + 4 \times 3 = 24$.
2. $\|a\| = \sqrt{9 + 16} = \sqrt{25} = 5$; $\|b\| = 5$.
3. $\cos(a, b) = 24/(5 \times 5) = 0{,}96$: quase a mesma direção.
4. Normalizando (dividindo cada vetor pela sua norma): $a' = (0{,}6;\ 0{,}8)$ e $b' = (0{,}8;\ 0{,}6)$, ambos de norma 1.
   Agora $a' \cdot b' = 0{,}48 + 0{,}48 = 0{,}96$: o **mesmo** cosseno, só com o produto interno.

É o que o texto diz com "com vetores de norma 1, [o cosseno] é o produto interno": o denominador vira $1 \times 1$.

**Por que assim, na engenharia.** Os vetores do bge-m3 já saem com norma 1, então a busca densa inteira é uma
multiplicação de matriz (as 110 unidades × o vetor da pergunta) e uma ordenação: barato, e acha o mesmo sentido em
outras palavras ("quanto pago de imposto" encontra "alíquota de IR"), que o BM25 não acharia.

### 1.3 A fusão recíproca de posições, RRF (Equação 1)

$$\text{RRF}(d) = \sum_{\ell \in \mathcal{L}} \frac{1}{k + r_{\ell}(d)}$$

- *d*: um trecho candidato;
- $\mathcal{L}$: o conjunto das listas a fundir; no TCC, duas (a do BM25 e a da densa); $\ell \in \mathcal{L}$: cada
  uma delas;
- $r_{\ell}(d)$: a **posição** de *d* na lista ℓ, contando de 1. Se *d* não está numa lista, ela não soma nada;
- $k = 60$: uma constante (CORMACK; CLARKE; BÜTTCHER, 2009).

**Por que pela posição, e não pela nota?** As notas não se comparam: o BM25 deu 19,142 à TD:s13.1, e o cosseno vai de
−1 a 1. Somar as duas daria peso quase total ao BM25. A posição tem a mesma escala nas duas listas.

**O papel do *k* = 60.** Com $k = 0$, as parcelas seriam 1, 1/2, 1/3...: ser 1º numa lista só valeria o dobro de ser
2º, e uma lista decidiria sozinha. Com $k = 60$, elas ficam quase iguais (1/61 = 0,016393; 1/62 = 0,016129;
1/63 = 0,015873...), e o que pesa é **aparecer bem nas duas listas**: a concordância entre os métodos.

**Exemplo à mão.** BM25 = [X, A, Y] e densa = [B, C, Y].

- Com $k = 0$: X = 1/1 = 1; B = 1/1 = 1; Y = 1/3 + 1/3 = 0,667. Vencem X e B, cada um 1º numa lista só.
- Com $k = 60$: X = 1/61 = 0,016393; B = 0,016393; Y = 1/63 + 1/63 = 0,031746. **Vence Y**, o 3º nas duas.

**Com os dados do TCC: a p076.** A TD:s13.1 (a da resposta) foi 1ª no BM25, mas só 5ª na densa; a TD:s13.2 foi 2ª e
3ª. Pela concordância, a TD:s13.2 ficou em 1º na híbrida e virou o T1 do contexto:

| Posição na híbrida | Unidade | BM25 | densa | conta | RRF |
|---|---|---|---|---|---|
| 1 | TD:s13.2 | 2º | 3º | 1/62 + 1/63 | 0,032002 |
| 2 | TD:s13.1 | 1º | 5º | 1/61 + 1/65 | 0,031778 |
| 3 | TD:s05 | 8º | 1º | 1/68 + 1/61 | 0,031099 |
| 4 | FGC:art2.8 | 3º | 9º | 1/63 + 1/69 | 0,030366 |
| 5 | TD:s14.1 | 4º | 8º | 1/64 + 1/68 | 0,030331 |

Confira a primeira: $1/62 = 0{,}016129$ e $1/63 = 0{,}015873$; a soma é 0,032002.

### 1.4 A revocação da busca (*recall*@5)

$$\text{recall@5} = \frac{\text{perguntas respondíveis com a evidência entre as 5 primeiras}}{\text{perguntas respondíveis}}$$

No teste, 53 das 54 perguntas do estrato A tinham a evidência entre as 5 primeiras da híbrida: $53/54 = 0{,}981$, os
"98%" da seção 4.3. É o número que mostra que **o elo fraco não é a busca**, e sim a leitura do modelo.

### Exercícios 1

- **E1.1** Na base do exemplo à mão, calcule a nota BM25 dos três trechos para a pergunta [imposto, acoes]. Qual
  fica em 1º?
- **E1.2** Por que, na p076, os termos "10h", "horas" e "aparece" não somam nada, se estão na pergunta? O que isso
  diz sobre perguntas escritas com palavras que a fonte não usa?
- **E1.3** Calcule o cosseno entre $a = (1, 2, 2)$ e $b = (2, 1, 2)$.
- **E1.4** Funda pela RRF, com $k = 60$, as listas BM25 = [A, B, C] e densa = [C, A, D]. Dê a ordem final (no
  empate, vale a ordem alfabética, como no código).

---

## 2. O modelo e a consistência (seções 2.1 e 2.3, Equações 2, 3 e 4)

### 2.1 Como o modelo escolhe a palavra: a temperatura

O LLM escreve um *token* por vez (uma palavra, parte de uma palavra, um número). A cada passo, ele dá uma **nota**
$z_i$ a cada *token* possível e transforma as notas em probabilidades com a função *softmax*:

$$p_i = \frac{e^{z_i / T}}{\sum_j e^{z_j / T}}$$

- $z_i$: a nota do *token* *i*; *T*: a **temperatura**;
- a exponencial deixa tudo positivo; dividir pela soma faz as probabilidades somarem 1.

Depois, o modelo **escolhe**: na **decodificação gulosa** (temperatura 0), pega sempre o de maior probabilidade, e a
mesma entrada dá sempre a mesma saída; na **amostragem**, sorteia de acordo com as probabilidades, e a temperatura
controla a dispersão: abaixo de 1, acentua o favorito; acima de 1, achata.

**Exemplo à mão:** dois *tokens*, com notas 2 e 1.

- $T = 1$: $e^2 = 7{,}389$ e $e^1 = 2{,}718$; soma 10,107; probabilidades $7{,}389/10{,}107 = 0{,}731$ e 0,269.
- $T = 0{,}5$: as notas viram $2/0{,}5 = 4$ e $1/0{,}5 = 2$; $e^4 = 54{,}598$ e $e^2 = 7{,}389$; probabilidades 0,881
  e 0,119: o favorito ficou mais forte.
- $T = 2$: as notas viram 1 e 0,5; $e^1 = 2{,}718$ e $e^{0{,}5} = 1{,}649$; probabilidades 0,622 e 0,378: mais
  equilíbrio.
- *T* perto de 0: a probabilidade do favorito vai a 1. É a gulosa.

**No TCC:** a resposta **entregue** é a gulosa (temperatura 0, semente 2026). As 5 amostras (temperatura 0,7,
sementes 2027 a 2031) servem só para o controle de consistência. A semente fixa torna o sorteio reproduzível.

### 2.2 A entropia de Shannon (Equação 2)

$$H = -K \sum_{j=1}^{J} p_j \log p_j$$

- a **variável discreta**: algo cujo resultado é um entre poucos valores que dá para listar (a alíquota que o modelo
  responde: 15%, 17,5%, 20% ou 22,5%);
- *J*: quantos resultados possíveis; $p_j$: a probabilidade do resultado *j* (todas somam 1);
- log: o logaritmo; para $p_j$ entre 0 e 1, ele é negativo, e o **sinal de menos** deixa $H \ge 0$;
- *K*: escolhe a unidade, como metro ou centímetro. Com $K = 1$ e o logaritmo natural, a unidade é o **nat**; com o
  logaritmo na base 2, é o *bit* (1 *bit* = 0,6931 nat);
- convenção: $0 \log 0 = 0$ (um resultado impossível não acrescenta incerteza).

**Intuição:** $-\ln p_j$ é a "surpresa" de ver o resultado *j* (raro, muita surpresa; certo, nenhuma). *H* é a
**surpresa média**: 0 quando um resultado é certo, e o máximo, $\ln J$, quando todos são igualmente prováveis.

**Exemplos à mão** (com ln e a tabela da seção 0.4):

1. Resultado certo, $p = (1)$: $H = -(1 \times \ln 1) = 0$.
2. Moeda honesta, $p = (0{,}5;\ 0{,}5)$: $H = -(0{,}5 \times (-0{,}6931) + 0{,}5 \times (-0{,}6931)) = 0{,}6931$ nat $= \ln 2$.
3. Moeda viciada, $p = (0{,}9;\ 0{,}1)$: $H = -(0{,}9 \times (-0{,}1054) + 0{,}1 \times (-2{,}3026)) = 0{,}0949 + 0{,}2303 \approx 0{,}325$
   nat: menos incerteza que a honesta.
4. Quatro resultados iguais, $p = (0{,}25;\ 0{,}25;\ 0{,}25;\ 0{,}25)$:
   $H = -4 \times 0{,}25 \times (-1{,}3863) = 1{,}3863$ nat $= \ln 4$.

### 2.3 A entropia semântica (Equação 3)

$$SE(x) = -\sum_{i=1}^{|C|} P(C_i \mid x) \log P(C_i \mid x)$$

É a fórmula de Shannon com **significados** no lugar das palavras:

- *x*: a entrada (a pergunta com os trechos do contexto), a mesma em todas as amostras;
- *M*: quantas respostas se sorteiam para a mesma *x* (no TCC, $M = 5$);
- $C_i$: o *i*-ésimo grupo de respostas **equivalentes** (que dizem a mesma coisa com palavras diferentes); $|C|$:
  quantos grupos;
- $P(C_i \mid x)$: a chance de a resposta cair no grupo $C_i$. Como o modelo é uma **caixa-preta** (só vemos o
  texto, não as probabilidades internas), ela é estimada pela fração das amostras no grupo: contagem ÷ *M*.

**Por que agrupar por significado:** "17,5%", "17.5 %" e "17,5 por cento" são a mesma resposta. Contando os textos,
pareceriam três diferentes, e a entropia acusaria uma incerteza que não existe.

**Exemplo à mão:** as amostras "17,5%", "17.5 %", "20%", "17,5%" e "17,5 por cento".

1. Por valor: {17,5: 4 amostras} e {20: 1}; $|C| = 2$.
2. $P(C_1 \mid x) = 4/5 = 0{,}8$ e $P(C_2 \mid x) = 1/5 = 0{,}2$.
3. $SE = -(0{,}8 \times \ln 0{,}8 + 0{,}2 \times \ln 0{,}2) = -(0{,}8 \times (-0{,}2231) + 0{,}2 \times (-1{,}6094)) = 0{,}1785 + 0{,}3219 = 0{,}5004$ nat.
4. Sem agrupar (texto puro): 4 textos diferentes, com frações 2/5, 1/5, 1/5 e 1/5:
   $H = -(0{,}4 \ln 0{,}4 + 3 \times 0{,}2 \ln 0{,}2) = 0{,}3665 + 0{,}9656 \approx 1{,}332$ nat, quase o triplo.

**Com os dados do TCC: a p076.** As 5 amostras deram 9h30 quatro vezes e 13h uma vez: as mesmas frações do exemplo, 0,8
e 0,2. A entropia gravada é 0,5004 nat.

### 2.4 O escore de consistência *s*(*x*) (Equação 4) e a regra *s* ≥ τ

$$s(x) = \frac{1}{M}\sum_{j=1}^{M} \mathbb{I}\left[\, v(y_j) = v(y_0) \,\right]$$

- $v(\cdot)$: o **valor normalizado**, uma forma única de escrever cada resposta. "2 dias úteis", "dois dias úteis"
  e "D+2" viram todos `prazo:2:du`; "NAO_CONSTA" vira `abstencao`. O "(·)" só indica que *v* recebe alguma coisa;
- $y_0$: a resposta **gulosa**, a que será entregue; $y_1, \dots, y_M$: as **amostras**;
- $\mathbb{I}[\cdot]$: a indicadora da seção 0.5; somada e dividida por *M*, dá a **fração** das amostras que repetem
  o valor da gulosa.

A resposta só passa no controle C, a consistência (C1 no código e nos cadernos), se $s(x) \ge \tau$, o **limiar**. Com $M = 5$, *s* só pode valer 0; 0,2; 0,4; 0,6;
0,8 ou 1, e τ = 0,4 exige **ao menos 2 das 5** amostras iguais à gulosa ($2/5 = 0{,}4$).

**Exemplo à mão (a p076):** $v(y_0)$ = 9h30; amostras 9h30, 9h30, 13h, 9h30, 9h30. As indicadoras são 1, 1, 0, 1, 1; a
soma é 4; $s = 4/5 = 0{,}8 \ge 0{,}4$: passa no C. (Quem barrou a p076 foi a validação: o 9h30 não está no trecho que
o modelo citou. O certo era 18h.)

### 2.5 Entropia não é consistência, e estabilidade não é verdade

A entropia olha **só as amostras** (elas concordam entre si?); o *s* compara as amostras **com a gulosa** (elas
confirmam o que vai ser entregue?). Três perguntas reais mostram a diferença:

| Pergunta | Gulosa | As 5 amostras | Entropia | *s* | C | O certo |
|---|---|---|---|---|---|---|
| p076 | 9h30 | 9h30 (4 vezes), 13h | 0,5004 | 0,8 | passa | 18h |
| p104 | 17,5% | 17,5% (5 vezes) | 0 | 1,0 | passa | 20% |
| p074 | 2 dias úteis | "2", sem a unidade (5 vezes) | 0 | 0 | barra | 4 dias úteis |

- Na p104, o modelo errou **sempre do mesmo jeito**: entropia 0, *s* = 1, e o C deixa passar. Uma testemunha que conta
  a mesma história errada cinco vezes é consistente, não verdadeira. É o **erro sistemático**: no teste, 15 dos 24
  erros de RAG tiveram *s* = 1.
- Na p074, as amostras concordam entre si (entropia 0: o modelo parece seguríssimo), mas nenhuma repete o valor da
  gulosa, porque "2" sem unidade não é o mesmo valor que "2 dias úteis". O *s* = 0 barrou por formato, não por dúvida.

**Por que assim, na engenharia.** A consistência mede a **dúvida** do modelo sem abrir a caixa-preta: só precisa
de 5 chamadas a mais. Ela pega a confabulação (o erro que varia), não o erro induzido pelo contexto (o que se
repete). O TCC mediu exatamente esse limite: o ganho *G* = 0,05 da seção 4.

### Exercícios 2

- **E2.1** Calcule as probabilidades do *softmax* para as notas (1, 0), com $T = 1$ e com $T = 0{,}5$.
- **E2.2** Calcule a entropia de $p = (0{,}6;\ 0{,}4)$ em nat.
- **E2.3** As amostras foram "20%", "20 %", "22,5%", "20%" e "15%". Agrupe por valor e calcule a entropia semântica.
- **E2.4** Com a gulosa "20%" e as amostras do E2.3, quanto vale *s*? A resposta passa com τ = 0,4? E com τ = 0,8?
- **E2.5** Explique, com as suas palavras, por que a p104 recebeu *s* = 1 e mesmo assim estava errada. Que tipo de
  controle a pegaria?

---

## 3. As métricas: precisão, revocação, F1 e risco (seção 2.5 e Equação 5)

### 3.1 Cada pergunta cai num caso

Contra o gabarito, cada pergunta de cada configuração vira um destes casos:

| Estrato | O sistema... | Conta como |
|---|---|---|
| A (a base tem a resposta) | entregou o valor certo | **VP**, verdadeiro positivo |
| A | entregou um valor errado | **FP** (errou) e também **FN** (não entregou o certo) |
| A | absteve-se ("Não encontrei") | **FN**, falso negativo: a abstenção indevida |
| C (a base não tem) | entregou qualquer valor | **FP**: a alucinação, porque não havia o que responder |
| C | absteve-se | acerto (a abstenção correta), que não entra em *P* nem em *R* |

### 3.2 As fórmulas (Equação 5)

$$P = \frac{VP}{VP + FP} \qquad R = \frac{VP}{VP + FN} \qquad F_1 = \frac{2PR}{P + R} \qquad \text{risco} = 1 - P = \frac{FP}{VP + FP}$$

- **Precisão *P***: das respostas **entregues** ($VP + FP$), a fração certa.
- **Risco**: das entregues, a fração errada. É o que o assessor sente: "quantas das respostas que recebo estão
  erradas?".
- **Revocação *R***: das perguntas **respondíveis**, a fração com o acerto entregue. Como cada pergunta do estrato A
  é VP ou FN, $VP + FN$ = o número de perguntas do estrato A.
- **F1**: a **média harmônica** de *P* e *R*. A média comum de $P = 1$ e $R = 0{,}01$ daria 0,505, como se o sistema
  fosse razoável; a harmônica dá $2 \times 1 \times 0{,}01 / 1{,}01 = 0{,}0198$. Ela só é alta se **as duas** forem.

**Exemplo à mão.** 10 perguntas, 7 do estrato A e 3 do C. No A: 4 certas entregues, 1 errada entregue e 2
abstenções. No C: 1 resposta inventada e 2 abstenções.

1. VP = 4; FP = 1 (a errada do A) + 1 (a inventada do C) = 2; FN = 1 (a errada do A) + 2 (as abstenções do A) = 3.
2. $P = 4/6 = 0{,}667$ e risco $= 2/6 = 0{,}333$.
3. $R = 4/(4 + 3) = 4/7 = 0{,}571$ (repare: $VP + FN = 7$, as perguntas do A).
4. $F_1 = \frac{2 \times 0{,}667 \times 0{,}571}{0{,}667 + 0{,}571} = \frac{0{,}762}{1{,}238} = 0{,}615$.

### 3.3 A Tabela 2 do teste, refeita à mão

O teste tem 74 perguntas: 54 do estrato A e 20 do C. Da Tabela 2 (Tabela 1 até o TCC 15), as entregues certas são o VP e as entregues
erradas, o FP; a revocação divide o VP por 54.

| Configuração | certas (VP) | erradas (FP) | entregues | *P* | risco | *R* = VP/54 | F1 |
|---|---|---|---|---|---|---|---|
| LLM (B0) | 3 | 25 | 28 | 0,107 | 0,893 | 0,056 | 0,073 |
| RAG (G0) | 29 | 24 | 53 | 0,547 | 0,453 | 0,537 | 0,542 |
| RAG+V (G1) | 25 | 16 | 41 | 0,610 | 0,390 | 0,463 | 0,526 |
| RAG+C (A1) | 29 | 23 | 52 | 0,558 | 0,442 | 0,537 | 0,547 |
| RAG+C+V (A3) | 25 | 15 | 40 | 0,625 | 0,375 | 0,463 | 0,532 |

A linha do artefato, passo a passo: $P = 25/40 = 0{,}625$; risco $= 15/40 = 0{,}375$; $R = 25/54 = 0{,}463$;
$F_1 = \frac{2 \times 0{,}625 \times 0{,}463}{0{,}625 + 0{,}463} = \frac{0{,}579}{1{,}088} = 0{,}532$.

Daí saem as frases do resumo: a base "elevou a precisão do LLM de 0,11 para 0,55" ($3/28 = 0{,}107$ e
$29/53 = 0{,}547$; a diferença, 0,44) e os controles "reduziram o risco de 0,45 para 0,38".

### 3.4 As trocas, e o que muda em cada estrato

- **Quanto os controles barraram.** De RAG para RAG+C+V, as erradas caíram de 24 para 15 (9 barradas) e as certas,
  de 29 para 25 (4 perdidas): $9/4 = 2{,}25$ erradas barradas por certa perdida (seção 4.3).
- **O custo em revocação.** $29/54 - 25/54 = 4/54 = 0{,}074$: os "7,4 pontos de revocação".
- **De onde veio o efeito.** A validação: RAG+C tem risco 0,442 e RAG+C+V, 0,375; ligar a validação reduziu 0,067. A
  consistência: RAG+V tem 0,390 e RAG+C+V, 0,375; ligar a consistência reduziu só 0,015.
- **Por estrato.** No estrato A de RAG, as erradas são $54 - 29 \text{ certas} - 10 \text{ abstenções indevidas} = 15$,
  e o risco no A é $15/(29 + 15) = 0{,}34$; no artefato, $54 - 25 - 20 = 9$ erradas e $9/(25 + 9) = 0{,}26$. No
  estrato C, RAG respondeu (alucinou) em $20 - 11 = 9$ das 20; o artefato, em $20 - 14 = 6$ (seção 4.2).

**Por que assim, na engenharia.** Abster-se de tudo zera o risco e a revocação; responder tudo maximiza os dois. Um
controle sempre troca um pelo outro, e só os dois juntos mostram o preço. O risco é a medida principal porque, numa
corretora, a resposta errada com citação custa mais que a abstenção, que devolve o assessor à fonte.

### Exercícios 3

- **E3.1** Refaça a linha do RAG+V da tabela: *P*, risco, *R* e F1.
- **E3.2** No piloto (15 perguntas do A e 5 do C), RAG entregou 9 certas e 7 erradas, e RAG+C+V, 5 certas e 5
  erradas. Calcule o risco e a revocação dos dois. Os controles ajudaram no piloto?
- **E3.3** Na Tabela 2 do teste, RAG+V tem 25 certas, 16 erradas, 14 abstenções corretas e 19 indevidas. Quantas das
  16 erradas são do estrato A e quantas do C? Qual o risco de RAG+V só no estrato A?
- **E3.4** Por que a F1 não serve, sozinha, para escolher entre RAG e RAG+C+V numa corretora? (Olhe as duas F1 da
  tabela.)

---

## 4. A predição seletiva: AURC e o ganho *G* (seção 2.5 e Equação 6)

A pergunta desta seção é: **o escore *s* separa as respostas certas das erradas?** Se separar, entregar só as de
escore alto deve dar menos risco. Ela é respondida sem fixar um τ, olhando todos os limiares de uma vez.

### 4.1 Cobertura e risco

Sobre *n* respostas, cada uma com o seu escore $s_i$ e o indicador de erro $e_i$ (1 se errada, 0 se certa):

- a **cobertura** $c(\tau)$: a fração das respostas com $s_i \ge \tau$, isto é, quanto ainda é entregue;
- o **risco** $r(\tau)$: a fração de erradas **entre** as entregues.

Cada τ dá um ponto (cobertura, risco), e os pontos formam a **curva de risco e cobertura** (a Figura 6 do TCC 17; a Figura 2 até o TCC 15).

### 4.2 A fila e os empates: $r_{(k)}$

Ponha as respostas numa fila, do maior escore para o menor. $r_{(k)}$ é o risco entre as *k* primeiras da fila. O
problema são os **empates**: com 29 respostas de escore 1, não há como saber quem vem antes. A saída é usar o valor
**esperado** sob desempate aleatório: num bloco de *t* respostas empatadas com *q* erradas, as *j* primeiras do bloco
carregam, em média, $j \cdot q/t$ erros. Com $k_0$ respostas e $E_0$ erros antes do bloco:

$$r_{(k_0 + j)} = \frac{E_0 + j \cdot q / t}{k_0 + j}$$

### 4.3 As três áreas e o ganho (Equação 6)

$$\text{AURC} = \frac{1}{n}\sum_{k=1}^{n} r_{(k)}
\qquad
\text{AURC}^{*} = \frac{1}{n}\sum_{k=n_c+1}^{n} \frac{k - n_c}{k}
\qquad
G = \frac{\text{AURC}_{\text{aleat}} - \text{AURC}}{\text{AURC}_{\text{aleat}} - \text{AURC}^{*}}$$

- **AURC** (*area under the risk-coverage curve*): a média dos $r_{(k)}$, que é a área sob a curva (cada passo de
  cobertura tem largura $1/n$). **Quanto menor, melhor.**
- $\text{AURC}_{\text{aleat}} = \varepsilon$: numa fila em ordem **aleatória**, qualquer posição tem a mesma chance de
  ser uma errada, então o risco esperado é a taxa de erro geral, $\varepsilon$ = erradas ÷ *n*, em toda a fila.
- $n_c$: quantas respostas estão certas. Na fila **ideal**, as $n_c$ certas vêm todas antes: $r_{(k)} = 0$ até
  $k = n_c$ e, depois, $r_{(k)} = (k - n_c)/k$. A média disso é o $\text{AURC}^{*}$, o melhor possível.
- ***G***, o **ganho normalizado**: que fração da melhora possível (do aleatório ao ideal) o escore conseguiu.
  $G = 0$: igual ao sorteio; $G = 1$: ideal; $G < 0$: pior que o sorteio.

### 4.4 Exemplos à mão

**Sem empate:** 4 respostas, $s = (1;\ 0{,}8;\ 0{,}6;\ 0{,}4)$ e $e = (0;\ 1;\ 0;\ 1)$.

1. A fila já está em ordem. $r_{(1)} = 0/1 = 0$; $r_{(2)} = 1/2 = 0{,}5$; $r_{(3)} = 1/3 = 0{,}333$; $r_{(4)} = 2/4 = 0{,}5$.
2. $\text{AURC} = (0 + 0{,}5 + 0{,}333 + 0{,}5)/4 = 1{,}333/4 = 0{,}333$.
3. $\varepsilon = 2/4 = 0{,}5$.
4. $n_c = 2$: $\text{AURC}^{*} = \frac{1}{4}\left(\frac{3 - 2}{3} + \frac{4 - 2}{4}\right) = \frac{0{,}333 + 0{,}5}{4} = 0{,}208$.
5. $G = \frac{0{,}5 - 0{,}333}{0{,}5 - 0{,}208} = \frac{0{,}167}{0{,}292} = 0{,}571$.

**Com empate:** $s = (1;\ 1;\ 1;\ 0{,}4)$, o mesmo *e*. As três primeiras formam um bloco com $t = 3$ e $q = 1$:
$r_{(1)} = (1 \times 1/3)/1 = 0{,}333$; $r_{(2)} = (2 \times 1/3)/2 = 0{,}333$; $r_{(3)} = 0{,}333$; e $r_{(4)} = 2/4 = 0{,}5$.
$\text{AURC} = (3 \times 0{,}333 + 0{,}5)/4 = 0{,}375$ e $G = (0{,}5 - 0{,}375)/0{,}292 = 0{,}429$. O empate esconde quem é
melhor, e o ganho cai.

### 4.5 O teste do TCC, bloco por bloco

O *G* do TCC é calculado entre as respostas que **passaram na validação** (as 41 que RAG+V entregou no teste, 16
erradas e 25 certas), porque a pergunta é se a consistência acrescenta algo **depois** da validação. Os escores formam
quatro blocos:

| Bloco | *s* | respostas (*t*) | erradas (*q*) | posições na fila |
|---|---|---|---|---|
| 1 | 1,0 | 29 | 11 | 1 a 29 |
| 2 | 0,8 | 10 | 3 | 30 a 39 |
| 3 | 0,6 | 1 | 1 | 40 |
| 4 | 0,0 | 1 | 1 | 41 |

1. **Bloco 1** ($k_0 = 0$, $E_0 = 0$): $r_{(j)} = (j \times 11/29)/j = 11/29 = 0{,}3793$ para todo *j*. A soma dos 29
   valores é $29 \times 11/29 = 11$.
2. **Bloco 2** ($k_0 = 29$, $E_0 = 11$, $q/t = 0{,}3$): $r_{(29+j)} = (11 + 0{,}3j)/(29 + j)$:

   | *j* | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
   |---|---|---|---|---|---|---|---|---|---|---|
   | conta | 11,3/30 | 11,6/31 | 11,9/32 | 12,2/33 | 12,5/34 | 12,8/35 | 13,1/36 | 13,4/37 | 13,7/38 | 14/39 |
   | $r$ | 0,3767 | 0,3742 | 0,3719 | 0,3697 | 0,3676 | 0,3657 | 0,3639 | 0,3622 | 0,3605 | 0,3590 |

   A soma é 3,6713.
3. **Bloco 3**: $r_{(40)} = 15/40 = 0{,}375$. **Bloco 4**: $r_{(41)} = 16/41 = 0{,}3902$.
4. $\text{AURC} = (11 + 3{,}6713 + 0{,}375 + 0{,}3902)/41 = 15{,}4366/41 = 0{,}3765$.
5. $\varepsilon = 16/41 = 0{,}3902$.
6. $n_c = 25$: $\text{AURC}^{*} = \frac{1}{41}\left(\frac{1}{26} + \frac{2}{27} + \dots + \frac{16}{41}\right) = \frac{3{,}8256}{41} = 0{,}0933$.
7. $G = \frac{0{,}3902 - 0{,}3765}{0{,}3902 - 0{,}0933} = \frac{0{,}0137}{0{,}2969} = 0{,}046$: os "*G* = 0,05" do texto.

A curva fica quase sobre a linha do acaso (0,39): 29 das 41 respostas têm $s = 1$, e, entre elas, 11 estão erradas.
O ponto de τ = 0,4 da Figura 6b tem cobertura $40/41 = 98\%$ (só a de $s = 0$ fica de fora) e risco $15/40 = 38\%$.

### 4.6 O piloto: um ganho negativo

No piloto, as 11 respostas validadas (5 erradas) formavam três blocos: $s = 1$ com 9 respostas, das quais 5 erradas;
$s = 0{,}8$ com 1 certa; e $s = 0{,}4$ com 1 certa.

1. $r_{(1)} = \dots = r_{(9)} = 5/9 = 0{,}5556$; $r_{(10)} = 5/10 = 0{,}5$; $r_{(11)} = 5/11 = 0{,}4545$.
2. $\text{AURC} = (9 \times 0{,}5556 + 0{,}5 + 0{,}4545)/11 = 5{,}9545/11 = 0{,}5413$.
3. $\varepsilon = 5/11 = 0{,}4545$ e, com $n_c = 6$, $\text{AURC}^{*} = 0{,}1437$ (é o exercício E4.2).
4. $G = \frac{0{,}4545 - 0{,}5413}{0{,}4545 - 0{,}1437} = \frac{-0{,}0868}{0{,}3108} = -0{,}28$.

As únicas respostas com $s < 1$ estavam **certas**: ordenar pela consistência pôs as erradas na frente, pior que o
acaso. É o erro sistemático da seção 2.5, medido.

**Por que assim, na engenharia.** O *G* avalia o escore **sem escolher um τ**: um τ ruim poderia esconder um escore
bom, ou o contrário. E a normalização (0 no acaso, 1 no ideal) permite comparar o piloto e o teste, que têm taxas de
erro diferentes.

### Exercícios 4

- **E4.1** Cinco respostas, $s = (1;\ 1;\ 0{,}8;\ 0{,}8;\ 0{,}2)$ e $e = (0;\ 1;\ 0;\ 0;\ 1)$. Calcule os $r_{(k)}$, o
  AURC, o ε, o $\text{AURC}^{*}$ e o *G*.
- **E4.2** Calcule o $\text{AURC}^{*}$ do piloto ($n = 11$ e $n_c = 6$).
- **E4.3** No piloto, o τ era 0,6. Qual a cobertura e o risco nesse ponto (Figura 6a)? Que resposta certa o C barrou?
- **E4.4** Explique, sem fórmula, por que o AURC de uma fila em ordem aleatória é a taxa de erro ε.

---

## 5. A incerteza: hipóteses, *bootstrap*, intervalos e testes (seções 2.5, 3.4 e 4.2)

### 5.1 As hipóteses e os dois erros

O TCC testa duas hipóteses, em sequência fixa:

- **H1** (o artefato tem menos risco). $H_0$: o risco de RAG+C+V **não** é menor que o de RAG; $H_1$: é menor.
  Em números, com $\Delta = P(\text{RAG+C+V}) - P(\text{RAG})$, que é igual à **redução do risco** (porque
  $P = 1 - \text{risco}$): $H_0$ diz $\Delta \le 0$; $H_1$ diz $\Delta > 0$.
- **H2** (a consistência discrimina). $H_0'$: o ganho *G* não supera o do acaso; $H_1'$: supera.

Um teste pode errar de dois jeitos:

| | o efeito **não existe** | o efeito **existe** |
|---|---|---|
| o teste **rejeita** $H_0$ | **erro tipo I** (falso alarme), chance **α** | acerto, chance $1 - \beta$: o **poder** |
| o teste **não rejeita** $H_0$ | acerto | **erro tipo II** (efeito perdido), chance **β** |

O TCC fixou **α = 5%**: aceita no máximo 5% de chance de anunciar um efeito que não existe.

### 5.2 O *bootstrap* e o intervalo de confiança de 95%

A métrica foi medida em 74 perguntas, uma **amostra** de todas as perguntas possíveis; com outras 74, daria outro
número. Quanto ela variaria? O *bootstrap* (EFRON; TIBSHIRANI, 1993) **simula** novas amostras com as próprias 74:

1. **Reamostrar com reposição:** sortear 74 perguntas entre as 74, podendo repetir (algumas saem 2 ou 3 vezes, outras
   nenhuma). É tirar bolinhas numeradas de um saco e devolvê-las antes do próximo sorteio.
2. Recalcular a métrica na amostra sorteada.
3. Repetir $B = 10.000$ vezes.
4. O **percentil 2,5** e o **97,5** dos 10.000 valores (seção 0.7) são os limites do IC de 95%: os 95% do meio.

**Exemplo à mão:** 5 perguntas, com (VP, FP) de cada uma em RAG e no artefato. No artefato, os controles barraram a
resposta errada da pergunta 1 (contando de 0):

| Pergunta | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| RAG (VP, FP) | (1, 0) | (0, 1) | (1, 0) | (0, 1) | (1, 0) |
| artefato (VP, FP) | (1, 0) | (0, 0) | (1, 0) | (0, 1) | (1, 0) |

- Original: $P(\text{RAG}) = 3/5 = 0{,}6$; $P(\text{artefato}) = 3/4 = 0{,}75$; $\Delta = 0{,}15$.
- Reamostra [4, 3, 3, 4, 2]: RAG tem VP = 3 e FP = 2, $P = 0{,}6$; o artefato também, $P = 0{,}6$: $\Delta = 0$.
- Reamostra [3, 4, 1, 0, 1]: RAG tem VP = 2 e FP = 3, $P = 0{,}4$; o artefato tem VP = 2 e FP = 1, $P = 0{,}667$:
  $\Delta = 0{,}267$.

Com 10.000 reamostras em vez de 2, os percentis 2,5 e 97,5 dos Δ dão o IC.

### 5.3 Pareado: as mesmas perguntas nas duas configurações

Cada reamostra usa **as mesmas perguntas** em RAG e no artefato, e a diferença é calculada ali mesmo. A dificuldade
de cada pergunta afeta as duas configurações igualmente e se cancela na diferença, e o intervalo fica mais estreito.
A seção 8 mede a economia: para detectar 5 pontos de redução, o teste pareado pede cerca de 314 perguntas; com
grupos independentes, cerca de 2.000 em cada grupo.

### 5.4 O teste unilateral de H1: o percentil 5 e o *p*

A hipótese é de um lado só (o risco **diminui**). Por isso:

- rejeita-se $H_0$ ao nível de 5% se o **percentil 5** dos Δ reamostrados for **positivo** (95% deles acima de zero);
- o ***p* unilateral** é a fração das reamostras com $\Delta \le 0$.

**Com os dados do TCC:** $\Delta = 0{,}625 - 0{,}547 = 0{,}078$; IC 95% de 0,0020 a 0,1650; percentil 5 = 0,0135 > 0;
$p = 0{,}0227$ (227 das 10.000 reamostras deram $\Delta \le 0$). Rejeita-se $H_0$.

### 5.5 O teste de permutação de H2

Se o escore *s* não tivesse relação nenhuma com o acerto, embaralhar os rótulos certo/errado entre as 41 respostas
daria um *G* parecido com o observado. O teste embaralha os rótulos $B = 10.000$ vezes, calcula o *G* de cada
embaralhamento e conta em que fração deles o *G* saiu **maior ou igual** ao observado:

$$p = \frac{1 + \#\{G_{\text{embaralhado}} \ge G_{\text{observado}}\}}{B + 1}$$

(o "1 +" conta o próprio observado como um dos embaralhamentos possíveis). **No TCC:** $G = 0{,}046$ e $p = 0{,}32$:
um *G* desse tamanho aparece em um terço dos embaralhamentos, por pura sorte. Não se rejeita $H_0'$. O IC do *G*
(−0,23 a 0,34) sai do *bootstrap* das 41 respostas, como na seção 5.2.

### 5.6 Por que testar em sequência mantém o erro em 5%

H2 só é testada se H1 for rejeitada. Dois casos:

1. Se $H_0$ (de H1) é **verdadeira**, o único jeito de errar é o primeiro teste rejeitá-la, o que acontece com chance
   de no máximo 5%; o segundo nem roda.
2. Se $H_0$ é **falsa**, rejeitá-la é acerto; o único erro possível é o segundo teste rejeitar $H_0'$ por engano, também
   com chance de no máximo 5%.

Nos dois casos, a chance de **algum** falso alarme fica em no máximo 5%. É o "mantém em 5% a taxa de erro do tipo I
do conjunto" da seção 1.1.

### 5.7 Lendo as frases do TCC

"uma redução de 0,078 (IC 95%: 0,002 a 0,165; *p* unilateral = 0,023), o que permite rejeitar $H_0$, [...] a estimativa
pontual supera a diferença mínima de interesse, mas o limite inferior unilateral, de 0,01, não":

- a melhor estimativa da redução do risco é 7,8 pontos;
- os valores compatíveis com os dados vão de quase zero a 16,5 pontos;
- só 2,3% das reamostras deram redução nula ou negativa: rejeita-se $H_0$;
- mas o percentil 5 (0,0135, os "0,01") fica abaixo dos 5 pontos da diferença mínima de interesse: o efeito é
  **estatisticamente significativo, porém modesto**.

**Rigor:** "95% de confiança" quer dizer que o **método** acerta 95% das vezes (intervalos feitos assim contêm o valor
verdadeiro em 95% das amostras possíveis), e não que haja 95% de chance de o valor estar neste intervalo.

### Exercícios 5

- **E5.1** No exemplo da seção 5.2, calcule Δ para a reamostra [0, 0, 1, 2, 3].
- **E5.2** Faça o teste de permutação **exato** do exemplo sem empate da seção 4.4 ($s = (1;\ 0{,}8;\ 0{,}6;\ 0{,}4)$,
  duas erradas em quatro): liste as 6 maneiras de pôr 2 erradas em 4 posições, calcule o *G* de cada uma e conte em
  quantas ele é maior ou igual ao observado (0,571). Qual o *p*?
- **E5.3** Num teste novo, 600 das 10.000 reamostras deram $\Delta \le 0$, e o percentil 5 foi −0,004. Rejeita-se
  $H_0$ a 5%? Qual o *p*?
- **E5.4** Por que o *bootstrap* do TCC é **pareado**? O que aconteceria com o intervalo se cada configuração fosse
  reamostrada com perguntas diferentes?

---

## 6. O desempenho: o tempo, a Lei de Amdahl, o ponto flutuante e a fila (seção 3.3)

### 6.1 Para onde vai o tempo de uma pergunta

$$T = T_{\text{leitura}} + T_{\text{geração}} + T_{\text{outros}}$$

Nas 106 perguntas, cada uma levou em média **142,6 s = 81,1 (leitura) + 35,0 (geração) + 26,5 (outros)**. A leitura
do contexto é $81{,}1/142{,}6 = 57\%$ do tempo: os "57% deles na leitura do contexto" da seção 3.3.

Os "outros" 26,5 s são quase todos **conexão**, e não trabalho do modelo: medido o tempo que o próprio Ollama gastou
(`total_duration`), sobram 116,6 s; a diferença, 25,9 s ($25{,}9/142{,}6 = 18\%$), é o Python esperando a conexão
local. No Windows, o endereço `localhost` tenta primeiro o IPv6, que o Ollama não escuta, e desiste depois de ~2 s;
cada chamada pagava isso duas vezes (a resposta e a consulta do processador), ~4 s por chamada. As respostas não
mudam com isso, só o tempo medido: é o "18% conexão local" do Quadro 4 (academic/docs/11, andamento de 29/10, 18h).

- **Leitura (*prefill*), limitada pelo cálculo.** O modelo lê cerca de 1.900 *tokens* do contexto de uma vez. Cada *token*
  custa cerca de $2P$ operações (uma multiplicação e uma soma por parâmetro), com $P = 2{,}77 \times 10^9$ parâmetros.
  Medido: 1.901 *tokens* em 78,4 s, ou 24,3 *tokens* por segundo. Então o processador entregou
  $24{,}3 \times 2 \times 2{,}77 \times 10^9 \approx 134 \times 10^9$ operações por segundo (134 GFLOP/s), perto do pico
  teórico da CPU (160 a 198). Quase todo o cálculo disponível já está em uso.
- **Geração (*decode*), limitada pela memória.** As respostas saem um *token* por vez, e cada *token* exige ler todos
  os pesos do modelo (1,9 GB). Medido: 5,92 *tokens* por segundo, ou $1{,}9 \times 5{,}92 \approx 11{,}3$ GB/s lidos da
  memória.

### 6.2 A Lei de Amdahl

$$S = \frac{T_{\text{antes}}}{T_{\text{depois}}} = \frac{1}{(1 - f) + f/k} \le \frac{1}{1 - f}$$

- *S*: o ganho (*speedup*), quantas vezes mais rápido;
- *f*: a fração do trabalho que vai para o processador mais rápido (a GPU);
- *k*: quantas vezes a GPU é mais rápida que a CPU nessa fração.

**De onde vem.** Antes, o tempo é *T*. Depois, a parte $1 - f$ continua na CPU e leva $T(1 - f)$; a parte *f* vai para a
GPU e leva $T f / k$. Então $T_{\text{depois}} = T\,[(1 - f) + f/k]$, e $S = T / T_{\text{depois}}$. Com uma GPU
infinitamente rápida ($k \to \infty$), $f/k \to 0$ e sobra o teto $1/(1 - f)$: **a parte que não melhora limita o
ganho**. As camadas do modelo são calculadas em sequência (a saída de uma é a entrada da próxima), então CPU e GPU se
revezam; não trabalham ao mesmo tempo, e a conta vale.

**Exemplo à mão:** metade do trabalho ($f = 0{,}5$) numa GPU 4 vezes mais rápida ($k = 4$):
$S = 1/(0{,}5 + 0{,}5/4) = 1/0{,}625 = 1{,}6$. Mesmo com $k$ infinito, $S \le 1/0{,}5 = 2$.

**Com os números do TCC.** A GPU tem 2 GB; o driver e os *buffers* ocupam cerca de 0,7 GB; o modelo com o contexto
ocupa 2,2 GB. Cabe a fração $f = (2{,}0 - 0{,}7)/2{,}2 = 0{,}59$, e o teto é $1/(1 - 0{,}59) = 2{,}44$ (os "≈ 2,4" do
texto). A aceleração é diferente em cada fase: na leitura, $k \approx 3{,}5$; na geração (a placa tem memória DDR3,
lenta), $k \approx 1{,}14$. Com $1 - f = 0{,}4091$:

1. leitura: $81{,}1 \times (0{,}4091 + 0{,}5909/3{,}5) = 81{,}1 \times (0{,}4091 + 0{,}1688) = 81{,}1 \times 0{,}5779 = 46{,}87$ s;
2. geração: $35{,}0 \times (0{,}4091 + 0{,}5909/1{,}14) = 35{,}0 \times (0{,}4091 + 0{,}5183) = 35{,}0 \times 0{,}9274 = 32{,}46$ s;
3. outros: 26,5 s (não mudam);
4. total: $46{,}87 + 32{,}46 + 26{,}5 = 105{,}83$ s, e $S = 142{,}6/105{,}83 = 1{,}35$: o "estimou-se 1,35 vez".

**Por que assim, na engenharia.** Um ganho de 1,35 vez pouparia cerca de uma hora, uma vez, numa rodada que cabe numa
noite. O preço seria a validade (seção 6.3). A decisão foi ficar só na CPU.

### 6.3 A soma em ponto flutuante não é associativa

Na matemática, $(a + b) + c = a + (b + c)$. No computador, nem sempre. No Python:

```
(0.1 + 0.2) + 0.3   →   0.6000000000000001
0.1 + (0.2 + 0.3)   →   0.6
```

**Por quê.** O computador guarda cada número com um número fixo de algarismos (em base 2). O 0,1, em base 2, é uma
dízima infinita (0,000110011001100...), então é guardado arredondado, e **cada soma arredonda de novo**. Mudar a ordem
muda quais arredondamentos acontecem.

**Exemplo à mão, em base 10:** imagine uma calculadora que guarda só 3 algarismos significativos.

- $(1{,}00 + 0{,}004) + 0{,}004$: a primeira soma dá 1,004, que vira **1,00**; somar 0,004 de novo dá 1,004, que vira
  **1,00**.
- $1{,}00 + (0{,}004 + 0{,}004)$: a soma de dentro dá 0,008; $1{,}00 + 0{,}008 = 1{,}008$, que vira **1,01**.

Mesmos números, ordens diferentes, resultados diferentes. No modelo, cada neurônio soma 2.048 produtos, a CPU e a GPU
somam em ordens diferentes, e a diferença minúscula pode trocar o *token* escolhido quando dois candidatos estão quase
empatados. Por isso o TCC rodou tudo na CPU, e cada rodada começou com o modelo recém-carregado, na mesma sequência de
chamadas: assim, as mesmas somas acontecem na mesma ordem.

### 6.4 Contar as chamadas ao modelo

- Por pergunta, no experimento: 7 chamadas (a gulosa, as 5 amostras e a resposta sem a base, do LLM).
- O piloto: $20 \times 7 = 140$. A rodada completa: $86 \times 7 = 602$ (as 12 restantes da validação e as 74 do
  teste). No total: $106 \times 7 = 742$.
- **O curto-circuito do sistema.** A decisão do artefato é um "e" lógico: entrega = V ∧ C (a validação **e** a
  consistência). O experimento calculava sempre os dois (6 chamadas por pergunta, sem contar a do LLM sozinho:
  $6 \times 106 = 636$). O sistema calcula V primeiro e só pede as 5 amostras se V aprovou, o que aconteceu em 58 das
  106: $106 + 5 \times 58 = 396$ chamadas, 240 a menos (38%).
- **As decisões não mudam**, porque o "e" não depende da ordem (V ∧ C = C ∧ V) e, se V é falso, o resultado é falso
  qualquer que seja C. O `lastrea/tests/test_system.py` confere isso nas 106 perguntas.

### 6.5 A fila M/M/1: quantas perguntas por hora?

Um notebook atende uma pergunta por vez. No modelo **M/M/1** (chegadas ao acaso, tempo de atendimento ao acaso, um
atendente):

$$\rho = \frac{\lambda}{\mu} \qquad W = \frac{1}{\mu - \lambda}$$

- λ (lambda): quantas perguntas **chegam** por hora; μ (mi): quantas o sistema **atende** por hora,
  $\mu = 3600 / \text{segundos por pergunta}$;
- ρ (rô): a **ocupação**, a fração do tempo em que o atendente está ocupado. Precisa ser menor que 1; senão, a fila
  cresce sem limite;
- *W*: o tempo médio de quem pergunta, esperando **e** sendo atendido, em horas (vezes 60, em minutos).

**Exemplo à mão:** 2 minutos por pergunta dá $\mu = 30$ por hora. Com $\lambda = 20$: $\rho = 20/30 = 0{,}67$ e
$W = 1/(30 - 20) = 0{,}1$ h = 6 min. Com $\lambda = 25$: $W = 1/5$ h = 12 min. Com $\lambda = 29$: $W = 1$ h. Perto de
$\rho = 1$, o tempo explode: a fila não é linear.

**Com os números do TCC** (os tempos do teste, estudo 07):

| Configuração | s por pergunta | μ (por hora) | com λ = 10 | com λ = 30 |
|---|---|---|---|---|
| RAG+V | 86,3 | 41,7 | ρ = 0,24; *W* = 1,9 min | ρ = 0,72; *W* = 5,1 min |
| RAG+C+V, no experimento | 133,6 | 27,0 | ρ = 0,37; *W* = 3,5 min | ρ = 1,11: a fila cresce sem limite |
| RAG+C+V, no sistema (curto-circuito) | 113,0 | 31,9 | ρ = 0,31; *W* = 2,7 min | ρ = 0,94; *W* ≈ 32 min |

Confira uma: $\mu = 3600/133{,}6 \approx 27$; com λ = 10, $W = 60/(27 - 10) = 60/17 = 3{,}5$ min.

**Por que importa.** A base da Cerebras recebe 15 mil perguntas por dia, cerca de $15000/24 = 625$ por hora; um
notebook com o artefato atende 27. O caminho é mais atendentes (vários processadores, o modelo M/M/c) ou menos
trabalho por pergunta (RAG+V, o curto-circuito, um contexto menor).

### Exercícios 6

- **E6.1** Com $f = 0{,}59$ e uma GPU só 2 vezes mais rápida ($k = 2$), qual o ganho *S*? E o teto?
- **E6.2** Se, das 106 perguntas, a validação tivesse aprovado só 40, quantas chamadas o sistema faria? E se tivesse
  aprovado todas?
- **E6.3** Com $\mu = 30$ por hora, calcule ρ e *W* para λ = 20, 25 e 29. Por que o *W* não cresce em linha reta?
- **E6.4** Na calculadora de 3 algarismos da seção 6.3, calcule $(0{,}004 + 0{,}004) + 1{,}00$ e
  $(0{,}004 + 1{,}00) + 0{,}004$.

---

## 7. A engenharia de dados em números (seções 2.4, 3.1 e 3.2)

### 7.1 A reconciliação: tudo o que entra sai publicado ou retido

$$\text{silver} = \text{gold} + \text{quarentena} \qquad 112 = 110 + 2$$

A conta parece boba, e é essa a ideia: um defeito que perdesse uma unidade em silêncio (um filtro errado, uma exceção
engolida) daria $110 + 1 = 111 \ne 112$, e a conferência acusaria. É o que torna visível a **falha silenciosa**: o
*pipeline* roda sem erro, mas entrega menos do que recebeu. As 2 retidas, com o motivo: `FGC:art11` (revogada) e
`B3-TD:s04` (curta demais).

### 7.2 O SHA-256: a impressão digital de um arquivo

Não é conta para fazer à mão, mas três números explicam por que ele prova qual versão foi processada:

- ele resume qualquer arquivo em **256 bits**; escritos em hexadecimal (cada dígito, de 0 a f, guarda 4 bits), são
  $256/4 = 64$ caracteres;
- há $2^{256} \approx 1{,}16 \times 10^{77}$ resumos possíveis: achar dois arquivos com o mesmo resumo é, na prática,
  impossível;
- mudar **um** byte do arquivo muda o resumo inteiro (o efeito avalanche).

No TCC, o manifesto da bronze guarda o SHA-256 de cada original, e a lista das 74 perguntas do teste foi **selada**:
o SHA-256 dela foi registrado antes de qualquer resposta. Trocar uma pergunta depois mudaria o resumo, e qualquer um
poderia ver.

### 7.3 O orçamento do contexto

O contexto leva as 5 unidades mais bem posicionadas e as vizinhas da mesma seção, **até 6.000 caracteres**, cerca de
1.800 *tokens* (em português, nesse modelo, um *token* tem em média uns 3,3 caracteres: $6000/1800 \approx 3{,}3$). O
limite existe por causa da seção 6.1: a leitura é 57% do tempo e cresce com o número de *tokens*. E uma unidade com
mais de 1.200 caracteres é dividida no fim de um bloco ou de uma frase, para caber sem cortar uma regra ao meio.

### 7.4 A divisão do gabarito

| | Estrato A | Estrato C | Total |
|---|---|---|---|
| validação (32, com as 20 do piloto) | 24 | 8 | 32 |
| teste (74) | 54 | 20 | 74 |
| gabarito | 78 | 28 | 106 |

A divisão é **estratificada**: cada conjunto mantém a mistura de A e C ($78/106 = 74\%$ de A no gabarito; $54/74 = 73\%$
no teste; $24/32 = 75\%$ na validação). Assim, o τ calibrado na validação vale para uma mistura parecida com a do
teste. As 78 do estrato A, por tipo: $24 + 17 + 15 + 10 + 7 + 5 = 78$ (sim ou não, percentuais, prazos, valores,
números e horários).

### Exercícios 7

- **E7.1** Se a gold tivesse publicado 109 unidades e retido 2, o que a reconciliação diria? E se tivesse publicado
  110 e retido 3?
- **E7.2** Um SHA-256 em hexadecimal tem 64 caracteres. Quantos caracteres teria um resumo de 512 bits (SHA-512)?
- **E7.3** Na leitura, o modelo processa 24,3 *tokens* por segundo. Quanto tempo leva para ler um contexto cheio, de
  1.800 *tokens*? E se o orçamento fosse de 3.000 caracteres?

---

## 8. O tamanho da amostra e o poder (continuidade; estudo 06)

Esta seção não está no texto do TCC: responde à pergunta "quantas perguntas um teste **novo** precisa?", para medir
as ideias de depois da defesa. A banca pode perguntar se 74 bastavam.

### 8.1 O erro padrão cai com a raiz de *n*

$$\text{EP} = \frac{\sigma}{\sqrt{n}}$$

- σ (sigma): o quanto o resultado varia de uma pergunta para outra;
- EP, o **erro padrão**: o quanto a estimativa varia de uma amostra de *n* perguntas para outra.

**Exemplo à mão:** uma moeda honesta tem $\sigma = 0{,}5$. A fração de caras em *n* lançamentos tem
$\text{EP} = 0{,}5/\sqrt{25} = 0{,}1$ com 25 lançamentos; $0{,}5/\sqrt{100} = 0{,}05$ com 100; $0{,}5/\sqrt{400} = 0{,}025$
com 400. **Quadruplicar** a amostra só **divide o erro por 2**. Por isso medir efeitos pequenos sai caro.

### 8.2 A fórmula do tamanho da amostra, passo a passo

1. **A regra de decisão** (teste unilateral): rejeita-se $H_0$ quando a diferença medida passa de um corte,
   $\hat{\Delta} > z_{1-\alpha}\,\text{EP}$. O chapéu marca o valor **medido**; $z_{0{,}95} = 1{,}645$ (seção 0.8).
2. **O poder:** se o efeito verdadeiro é δ (delta), a diferença medida varia em torno de δ com desvio EP. A chance de
   ela passar do corte é $\text{poder} = \Phi\left(\frac{\delta}{\text{EP}} - z_{1-\alpha}\right)$.
3. **Exigir poder $1 - \beta$:** $\Phi(x) = 1 - \beta$ exatamente quando $x = z_{1-\beta}$. Então
   $\frac{\delta}{\text{EP}} - z_{1-\alpha} = z_{1-\beta}$, e $\text{EP}_{\text{necessário}} = \frac{\delta}{z_{1-\alpha} + z_{1-\beta}}$.
4. **Trocar EP por $\sigma/\sqrt{n}$ e isolar *n*:**

$$\frac{\sigma}{\sqrt{n}} = \frac{\delta}{z_{1-\alpha} + z_{1-\beta}}
\quad\Rightarrow\quad
n = \left(\frac{(z_{1-\alpha} + z_{1-\beta})\,\sigma}{\delta}\right)^2$$

### 8.3 O σ do TCC, tirado do intervalo publicado

Um IC de 95% vai de cerca de $\hat{\Delta} - 1{,}96\,\text{EP}$ a $\hat{\Delta} + 1{,}96\,\text{EP}$: a largura é
$3{,}92\,\text{EP}$. O IC do TCC foi de 0,002 a 0,165, com 74 perguntas:

$$\text{EP}_{74} \approx \frac{0{,}165 - 0{,}002}{3{,}92} = \frac{0{,}163}{3{,}92} = 0{,}0416
\qquad
\sigma \approx 0{,}0416 \times \sqrt{74} = 0{,}0416 \times 8{,}602 = 0{,}358$$

### 8.4 A conta

Com α = 5% ($z_{0{,}95} = 1{,}645$), poder de 80% ($z_{0{,}80} = 0{,}842$) e a diferença mínima de interesse do TCC,
δ = 0,05 (5 pontos):

$$n = \left(\frac{(1{,}645 + 0{,}842) \times 0{,}358}{0{,}05}\right)^2 = \left(\frac{0{,}890}{0{,}05}\right)^2 = 17{,}8^2 \approx 317$$

Com o EP medido direto pelo *bootstrap* (0,0414, em vez do tirado da largura do IC), o caderno 06 dá **314**. Com
folga: **de 300 a 350 perguntas**, contra as 74 do teste.

### 8.5 O poder que o teste do TCC tinha

$$\text{poder} = \Phi\left(\frac{0{,}05}{0{,}0414} - 1{,}645\right) = \Phi(1{,}208 - 1{,}645) = \Phi(-0{,}437) \approx 0{,}33$$

Com 74 perguntas, o TCC tinha cerca de **1 chance em 3** de detectar uma redução verdadeira de 5 pontos. Ele rejeitou
$H_0$, mas o limite inferior ficou abaixo dos 5 pontos: o "significativo, porém modesto" da seção 4.2.

### 8.6 Pareado ou não, e várias ideias de uma vez

- **Pareado × independente.** Sem o pareamento (cada configuração com o seu grupo de perguntas), o EP da diferença
  sobe de 0,0414 para 0,1043, e a mesma conta pede **1.991 perguntas em cada grupo**, contra 314 pareadas.
- **Várias ideias.** Testar 6 ideias, cada uma a 5%, dá $1 - 0{,}95^6 = 0{,}26$ de chance de ao menos um falso alarme.
  A correção de **Bonferroni** testa cada uma a $5\%/6 = 0{,}83\%$, com $z_{1 - 0{,}05/6} = 2{,}394$: a conta dá cerca de
  530 perguntas (o caderno 06, sem arredondar o σ, dá 532).

### Exercícios 8

- **E8.1** Com $\sigma = 0{,}358$, qual o EP com 74 perguntas? E com 296 (o quádruplo)?
- **E8.2** Quantas perguntas seriam precisas para detectar uma redução de **10** pontos (δ = 0,10), com α = 5% e poder
  de 80%?
- **E8.3** Refaça o poder do TCC para 5 pontos com o EP tirado do IC (0,0416).
- **E8.4** Quanto dá $1 - 0{,}95^6$? O que esse número significa?

---

## 9. A pesquisa operacional: Pareto e o custo esperado (seção 4.2; estudo 07)

### 9.1 Dominância e a fronteira de Pareto

Com mais de um objetivo (aqui, **menos risco**, **mais revocação** e **menos tempo**), não existe uma única "melhor"
configuração. Uma configuração ***A* domina *B*** se é tão boa quanto *B* em todos os objetivos e estritamente melhor
em pelo menos um. As que ninguém domina formam a **fronteira de Pareto**: escolher entre elas é uma troca, não um erro.

| Configuração (teste) | risco | revocação | s por pergunta | dominada por |
|---|---|---|---|---|
| LLM | 0,893 | 0,056 | 9,1 | — |
| RAG | 0,453 | 0,537 | 86,3 | — |
| RAG+V | 0,390 | 0,463 | 86,3 | — |
| RAG+C | 0,442 | 0,537 | 133,6 | — |
| RAG+C+V, no experimento | 0,375 | 0,463 | 133,6 | RAG+C+V no sistema |
| RAG+C+V, no sistema | 0,375 | 0,463 | 113,0 | — |

**Exemplo à mão:** RAG+V domina RAG+C? Risco: $0{,}390 < 0{,}442$ (melhor). Revocação: $0{,}463 < 0{,}537$ (**pior**).
Já falhou num objetivo: não domina. O artefato do experimento é dominado pelo do sistema: mesmo risco, mesma
revocação, menos tempo (o curto-circuito da seção 6.4).

### 9.2 O custo esperado e a sensibilidade do τ

A F1 pesa igual a precisão e a revocação. Numa corretora, a resposta errada custa mais que a abstenção. A teoria da
decisão troca a F1 por um **custo**:

$$\text{custo}(\tau) = r \cdot FP(\tau) + \text{Abst}_A(\tau)$$

- $FP(\tau)$: as respostas erradas entregues com o limiar τ;
- $\text{Abst}_A(\tau)$: as abstenções em perguntas que tinham resposta (o estrato A);
- *r*: quantas abstenções valem uma resposta errada.

Escolhe-se o τ de menor custo (no empate, o maior, como na F1). A **análise de sensibilidade** pergunta: a escolha
muda quando *r* muda? Na validação (32 perguntas, nunca o teste):

| τ | 0,2 | 0,4 | 0,6 | 0,8 | 1,0 |
|---|---|---|---|---|---|
| FP | 7 | 7 | 7 | 7 | 7 |
| abstenções no A | 10 | 10 | 11 | 11 | 13 |
| custo com *r* = 1 | 17 | 17 | 18 | 18 | 20 |
| custo com *r* = 10 | 80 | 80 | 81 | 81 | 83 |

Com qualquer *r* de 1 a 10, o menor custo fica em τ = 0,2 e 0,4, e o empate escolhe **0,4**: "a escolha resiste ao
critério" (seção 4.2).

**A Equação 8 do TCC 17 (30/10), a mesma ideia escrita com FP e FN.** No texto, o custo é
$C(k,\tau) = c_{FP}\cdot FP(k,\tau) + c_{FN}\cdot FN(k,\tau)$, minimizado sobre a configuração *k* e o limiar τ
(o "arg min" quer dizer: o par (*k*, τ) que dá o menor *C*). O FN conta as perguntas com resposta na base que ficaram
sem a resposta certa: as abstenções no A **mais** as erradas no A. Por que o resultado da tabela acima não muda: na
validação, o FP é 7 em todos os τ, então as erradas no A também não mudam com τ, e o FN só difere das "abstenções no A"
por uma constante. Somar uma constante a todos os custos não muda qual é o menor.

**Exemplo à mão (o 4/9 da seção 4.3).** De RAG para RAG+C+V, no teste: FP de 24 para 15 (−9) e FN de 25 para 29 (+4,
as 4 certas que os controles barraram). A diferença de custo é $-9\,c_{FP} + 4\,c_{FN}$, que é negativa (o custo cai)
quando $9\,c_{FP} > 4\,c_{FN}$, isto é, $c_{FP}/c_{FN} > 4/9 \approx 0{,}44$: basta que a resposta errada custe
mais que 44% de uma resposta certa perdida. Com a forma da tabela acima (as abstenções no A em vez do FN), a conta daria
$-9r + 10 < 0$, ou $r > 10/9$: as 6 erradas no A que viraram abstenção contariam como perda, mas o usuário já não
tinha a resposta certa nelas. Por isso o texto usa o FN. O motivo é a linha do FP: na validação, **nenhum** limiar barrou resposta errada, então pesar
mais a errada não muda nada. O mesmo fato diz algo menos confortável: na validação, a consistência só barrou respostas
certas.

### Exercícios 9

- **E9.1** RAG domina RAG+C? E RAG+V domina RAG?
- **E9.2** Calcule o custo de cada τ com *r* = 3. Qual τ é escolhido?
- **E9.3** Suponha que, com τ = 1,0, o FP tivesse caído para 4 (e as abstenções no A continuassem 13). A partir de
  que valor de *r* o τ = 1,0 passaria a ser o de menor custo, contra o τ = 0,4 (FP = 7, 10 abstenções)?

---

## 10. As respostas dos exercícios

**Seção 0**

- **E0.1** $1 + 4 + 9 + 16 = 30$; $\frac{1}{2} + \frac{1}{3} + \frac{1}{4} = 0{,}5 + 0{,}3333 + 0{,}25 = 1{,}0833$.
- **E0.2** $0{,}537 - 0{,}463 = 0{,}074$: 7,4 pontos percentuais. Em relação ao original: $0{,}074/0{,}537 = 13{,}8\%$.
- **E0.3** $\ln 0{,}2 = \ln(2/10) = 0{,}6931 - 2{,}3026 = -1{,}6095$ (a tabela diz −1,6094: arredondamento);
  $\ln 20 = \ln(2 \times 10) = 0{,}6931 + 2{,}3026 = 2{,}9957$.
- **E0.4** Indicadoras 1, 0, 1, 1, 0; fração $3/5 = 0{,}6$.

**Seção 1**

- **E1.1** IDF(imposto) = 0,4700 e IDF(acoes) = $\ln(1 + 2{,}5/1{,}5) = 0{,}9808$. d1: 0. d2: só "imposto", uma vez,
  em trecho curto: $0{,}4700 \times 1{,}1139 = 0{,}5235$. d3 (tamanho médio): "imposto" duas vezes,
  $0{,}4700 \times 1{,}375 = 0{,}6463$, e "acoes" uma vez, $0{,}9808 \times 2{,}2/(1 + 1{,}2) = 0{,}9808 \times 1 = 0{,}9808$;
  total 1,6271. Ordem: d3 > d2 > d1.
- **E1.2** Porque nenhuma unidade da base contém esses termos ($n(t) = 0$): o BM25 só pontua termos em comum. Uma
  pergunta escrita com palavras que a fonte não usa depende da busca densa, que compara o sentido; é para isso que
  serve a busca híbrida.
- **E1.3** $a \cdot b = 2 + 2 + 4 = 8$; $\|a\| = \|b\| = \sqrt{1 + 4 + 4} = 3$; $\cos = 8/9 = 0{,}889$.
- **E1.4** A: $1/61 + 1/62 = 0{,}016393 + 0{,}016129 = 0{,}032522$; C: $1/63 + 1/61 = 0{,}032266$; B: $1/62 = 0{,}016129$;
  D: $1/63 = 0{,}015873$ (D é o 3º da densa). Ordem: A, C, B, D. A e C, que aparecem nas duas listas, ficam na frente.

**Seção 2**

- **E2.1** $T = 1$: $e^1 = 2{,}718$ e $e^0 = 1$; $2{,}718/3{,}718 = 0{,}731$ e 0,269. $T = 0{,}5$: notas 2 e 0;
  $7{,}389/8{,}389 = 0{,}881$ e 0,119.
- **E2.2** $H = -(0{,}6 \times (-0{,}5108) + 0{,}4 \times (-0{,}9163)) = 0{,}3065 + 0{,}3665 = 0{,}6730$ nat.
- **E2.3** Grupos {20: 3}, {22,5: 1}, {15: 1}; frações 0,6; 0,2; 0,2.
  $SE = -(0{,}6 \ln 0{,}6 + 2 \times 0{,}2 \ln 0{,}2) = 0{,}3065 + 0{,}6438 = 0{,}9503$ nat.
- **E2.4** Indicadoras 1, 1, 0, 1, 0; $s = 3/5 = 0{,}6$. Passa com τ = 0,4 ($0{,}6 \ge 0{,}4$); seria barrada com τ = 0,8.
- **E2.5** Porque as 5 amostras repetiram o mesmo valor errado (17,5%), que estava no contexto: o *s* mede se as
  amostras confirmam a gulosa, não se ela está certa. Só um controle que confira o **papel** do valor na frase da
  fonte (17,5% vale para outro prazo) a pegaria: é o controle experimental `lastrea/gates/delivery/value_role.py`, que barra a
  p104 pela regra R2 (a faixa).

**Seção 3**

- **E3.1** $P = 25/41 = 0{,}610$; risco $= 16/41 = 0{,}390$; $R = 25/54 = 0{,}463$;
  $F_1 = 2 \times 0{,}610 \times 0{,}463/(0{,}610 + 0{,}463) = 0{,}565/1{,}073 = 0{,}526$.
- **E3.2** RAG: risco $7/16 = 0{,}44$ e revocação $9/15 = 0{,}60$. RAG+C+V: risco $5/10 = 0{,}50$ e revocação
  $5/15 = 0{,}33$. Não ajudaram: o risco subiu e a revocação caiu (Δ = −0,06 no piloto).
- **E3.3** Estrato A: $54 = 25 \text{ certas} + x + 19 \text{ abstenções indevidas}$, então $x = 10$ erradas no A. Estrato C:
  $20 = 14 \text{ abstenções corretas} + y$, então $y = 6$ respostas inventadas. Conferindo: $10 + 6 = 16$. Risco no A:
  $10/(25 + 10) = 0{,}29$.
- **E3.4** As F1 são quase iguais (0,542 e 0,532): a F1 trata a resposta errada e a abstenção como igualmente ruins.
  Numa corretora, não são, e é o risco que mostra a diferença (0,453 contra 0,375).

**Seção 4**

- **E4.1** Bloco $s = 1$ ($t = 2$, $q = 1$): $r_{(1)} = r_{(2)} = 0{,}5$. Bloco $s = 0{,}8$ ($t = 2$, $q = 0$; antes, 1 erro):
  $r_{(3)} = 1/3 = 0{,}333$ e $r_{(4)} = 1/4 = 0{,}25$. Bloco $s = 0{,}2$: $r_{(5)} = 2/5 = 0{,}4$.
  $\text{AURC} = 1{,}983/5 = 0{,}397$; $\varepsilon = 2/5 = 0{,}4$; com $n_c = 3$,
  $\text{AURC}^{*} = (1/4 + 2/5)/5 = 0{,}13$; $G = (0{,}4 - 0{,}397)/(0{,}4 - 0{,}13) = 0{,}012$: quase o acaso, porque
  o empate no topo mistura uma certa e uma errada.
- **E4.2** $\frac{1}{11}\left(\frac{1}{7} + \frac{2}{8} + \frac{3}{9} + \frac{4}{10} + \frac{5}{11}\right) = \frac{0{,}1429 + 0{,}25 + 0{,}3333 + 0{,}4 + 0{,}4545}{11} = \frac{1{,}5807}{11} = 0{,}1437$.
- **E4.3** Com τ = 0,6, passam as de $s = 1$ e $s = 0{,}8$: 10 das 11, cobertura 91%; erradas entre elas: 5, risco 50%.
  O C barrou a de $s = 0{,}4$, que estava **certa**.
- **E4.4** Numa ordem aleatória, cada posição da fila tem a mesma chance de ter uma resposta errada, a taxa de erro ε.
  Então o risco esperado entre as *k* primeiras é ε para todo *k*, e a média deles também.

**Seção 5**

- **E5.1** Perguntas 0, 0, 1, 2, 3. RAG: VP = 3 e FP = 2, $P = 0{,}6$. Artefato: VP = 3 e FP = 1 (a pergunta 1 foi
  barrada), $P = 0{,}75$. $\Delta = 0{,}15$.
- **E5.2** (posições das erradas → *G*): (1, 2) → −1; (1, 3) → −0,571; (1, 4) → −0,286; (2, 3) → 0,286;
  (2, 4) → 0,571 (o observado); (3, 4) → 1. Dois dos seis têm $G \ge 0{,}571$: $p = 2/6 = 0{,}33$. Com 4 respostas, nem
  o melhor escore possível seria "significativo".
- **E5.3** $p = 600/10.000 = 0{,}06$, e o percentil 5 é negativo: **não** se rejeita $H_0$ a 5%.
- **E5.4** Para que a dificuldade de cada pergunta afete as duas configurações igualmente e se cancele na diferença.
  Com perguntas diferentes, a diferença carregaria também a variação entre perguntas, e o intervalo ficaria bem mais
  largo (o EP sobe de 0,041 para 0,104, seção 8.6).

**Seção 6**

- **E6.1** $S = 1/(0{,}41 + 0{,}59/2) = 1/0{,}705 = 1{,}42$; o teto continua $1/0{,}41 = 2{,}44$.
- **E6.2** $106 + 5 \times 40 = 306$; aprovando todas, $106 + 5 \times 106 = 636$, o mesmo do experimento.
- **E6.3** λ = 20: ρ = 0,67, *W* = 6 min; λ = 25: ρ = 0,83, *W* = 12 min; λ = 29: ρ = 0,97, *W* = 60 min. Porque
  $W = 1/(\mu - \lambda)$ tem a diferença no denominador: quando λ se aproxima de μ, ela vai a zero e *W* dispara.
- **E6.4** $(0{,}004 + 0{,}004) + 1{,}00 = 0{,}008 + 1{,}00 = 1{,}008 \to 1{,}01$; $(0{,}004 + 1{,}00) + 0{,}004 = 1{,}004 \to 1{,}00$,
  e $1{,}00 + 0{,}004 \to 1{,}00$. De novo, a ordem mudou o resultado.

**Seção 7**

- **E7.1** $109 + 2 = 111 \ne 112$: falta uma unidade, e a conferência falha. $110 + 3 = 113 \ne 112$: sobra uma
  (uma unidade contada duas vezes, por exemplo), e também falha.
- **E7.2** $512/4 = 128$ caracteres.
- **E7.3** $1800/24{,}3 = 74$ s. Com 3.000 caracteres, uns $3000/3{,}3 = 909$ *tokens*: $909/24{,}3 = 37$ s, metade do
  tempo de leitura, mas com metade do texto para achar a resposta.

**Seção 8**

- **E8.1** $0{,}358/8{,}602 = 0{,}0416$; com 296, $0{,}358/\sqrt{296} = 0{,}358/17{,}20 = 0{,}0208$: a metade.
- **E8.2** $n = ((1{,}645 + 0{,}842) \times 0{,}358/0{,}10)^2 = (0{,}890/0{,}10)^2 = 8{,}9^2 \approx 79$: cerca de 80
  perguntas. Um efeito duas vezes maior pede quatro vezes menos perguntas.
- **E8.3** $\Phi(0{,}05/0{,}0416 - 1{,}645) = \Phi(1{,}202 - 1{,}645) = \Phi(-0{,}443) \approx 0{,}33$.
- **E8.4** $0{,}95^6 = 0{,}735$, então $1 - 0{,}735 = 0{,}265$: testando 6 ideias que, na verdade, não funcionam, a
  chance de ao menos uma parecer funcionar por sorte é de 26%.

**Seção 9**

- **E9.1** RAG domina RAG+C? Não: o risco de RAG é maior ($0{,}453 > 0{,}442$), e basta ser pior num objetivo. RAG+V
  domina RAG? Também não: o risco é melhor (0,390) e o tempo é igual, mas a revocação é pior (0,463 < 0,537). As três
  estão na fronteira.
- **E9.2** τ = 0,2: $3 \times 7 + 10 = 31$; 0,4: 31; 0,6: 32; 0,8: 32; 1,0: 34. Empate em 0,2 e 0,4: fica **0,4**.
- **E9.3** $\text{custo}(0{,}4) = 7r + 10$ e $\text{custo}(1{,}0) = 4r + 13$. O 1,0 fica mais barato quando
  $4r + 13 < 7r + 10$, isto é, $3 < 3r$, ou $r > 1$. Bastaria a resposta errada valer mais que uma abstenção: um
  limiar mais alto só compensa se ele barrar respostas erradas, o que, na validação do TCC, não aconteceu.

