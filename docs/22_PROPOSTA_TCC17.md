# 22 — Proposta para o TCC 17: figuras, quadros e conceitos explícitos

**Data:** 29/10/2026 · **Pedido do Daniel (13h24):** figuras para a busca híbrida (2.2), para a qualidade de dados
(2.4) e para a resposta gulosa (3.2); o Quadro 1 junto da 2.4, a Tabela 1 junto da 2.5, uma tabela na 3.3, o
Quadro 3 e as Figuras 1 e 2 no referencial teórico; de onde veio o tamanho de 106 perguntas; definir "IC" e outros
conceitos implícitos. **Situação: aplicada em 29/10** (o TCC 17), com as escolhas do Daniel: tudo aprovado; Quadro 1 dividido; as Figuras 1 e 2 de antes **mantidas** na 3.2 (agora 3 e 4) e a da gulosa **acrescentada** (Figura 5), e não trocada como o item 5 propunha; e, a pedido dele, a decodificação gulosa definida na 2.1 (o nome vem dos algoritmos gulosos; CORMEN et al., 2009). Para caber nas 25 páginas, as figuras foram comprimidas na altura e algumas mudaram de lugar; a numeração final está na seção 9. Texto original da proposta abaixo; nada foi aplicado antes da aprovação. As três figuras novas estão
desenhadas, como rascunho, em `tcc/fonte/fig/` (o script: `figura_conceitos.py`).

Cada item traz o que muda, o texto **antes → depois** e o porquê. Os números das figuras e quadros abaixo são os da
versão nova.

---

## 1. Seção 2.2: figura das duas buscas e da fusão (aceito como pedido)

![Figura 1 proposta](../tcc/fonte/fig/conceito_busca.png)

**O que mostra:** a pergunta p040 do gabarito, com os números que o experimento gravou
(`experimento/dados/bronze/buscas.jsonl`):
- o trecho com a resposta fica em **6º** na busca lexical, fora dos cinco que vão ao modelo;
- na busca densa, ele fica em **1º**;
- a fusão o põe em **3º**, e ele entra no contexto.

As contas da Equação 1 estão na própria figura. O script confere que a fusão refeita é a gravada.

**Antes:** "As notas dos dois métodos têm escalas diferentes. Por isso, a busca híbrida funde as listas pela posição
de cada trecho (Equação 1). Nela, *r*~ℓ~(*d*) é a posição do trecho *d* na lista ℓ ∈ ℒ, e *k* = 60 atenua o peso das
primeiras posições (CORMACK; CLARKE; BÜTTCHER, 2009)."

**Depois:** "As notas dos dois métodos têm escalas diferentes. Por isso, a busca híbrida funde as listas pela posição
de cada trecho, na fusão recíproca de posições (*reciprocal rank fusion*, RRF; Equação 1). Nela, *r*~ℓ~(*d*) é a
posição do trecho *d* na lista ℓ ∈ ℒ, e *k* = 60 atenua o peso das primeiras posições (CORMACK; CLARKE; BÜTTCHER,
2009). A Figura 1 aplica as duas buscas e a fusão a uma pergunta do gabarito: o trecho com a resposta, em 6º na busca
lexical e em 1º na densa, fica em 3º na fusão e entra no contexto."

**Legenda:** "Figura 1: As duas buscas e a fusão pela posição numa pergunta do gabarito; em cinza, o trecho que
contém a resposta. Fonte: Elaborada pelo autor (2026), com as buscas registradas no experimento."

**Por quê:**
- a sigla RRF aparece no Quadro 3 sem ter sido definida;
- o exemplo mostra o motivo de fundir as duas buscas.

## 2. Seção 2.4: o Quadro 1 e uma figura da qualidade de dados

### 2a. O Quadro 1 (recomendo dividir; a alternativa é mover inteiro)

O Quadro 1 de hoje descreve a **Lastrea**: 112 unidades, 110 publicadas, os 6.000 caracteres. No referencial teórico,
isso adiantaria o resultado do método. A proposta é dividi-lo:

- **na 2.4, um Quadro 1 com as camadas do medalhão segundo a literatura:**

  | Camada | Etapa do ciclo de vida | O que guarda | Controle de qualidade típico |
  |---|---|---|---|
  | *Landing* | ingestão | os arquivos como chegaram | o *hash* (SHA-256) de cada arquivo |
  | *Bronze* | armazenamento | os dados brutos, só acrescentados, com a origem | o registro da proveniência; nada se apaga |
  | *Silver* | transformação | os dados validados, num esquema único | esquema e chave únicos |
  | *Gold* | transformação | as visões refinadas para as aplicações | restrições, quarentena e reconciliação |
  | *Serving* | disponibilização | os índices para consulta | o controle do que sai (na Lastrea, o da resposta) |

  Legenda: "Quadro 1: Camadas da arquitetura medalhão, a etapa do ciclo de vida e o controle de qualidade típico de
  cada uma." Fonte: "Elaborado pelo autor (2026), a partir de Reis e Housley (2022), Databricks (2026), Giebler et
  al. (2020) e Marz e Warren (2015)."

- **na 3.2, o que é só da Lastrea vira texto.** Acrescentar, depois de "com chave estável no formato fonte:local,
  como RFB-IRPF:q734.": "A *Silver* converte as fontes em 112 unidades: a linha de tabela vira “rótulo: valor”, o
  dispositivo revogado vira uma marca, e a unidade com mais de 1.200 caracteres é dividida." E depois de "uma seção
  curta da B3.": "A *Serving* recupera os cinco trechos mais bem posicionados e acrescenta as vizinhas da mesma
  seção, até 6.000 caracteres."

  Na 3.2, "cada uma tem um controle de qualidade (Quadro 1)" passa a "cada uma com o controle de qualidade da sua
  camada (Quadro 1, seção 2.4)".

**Alternativa:** mover o Quadro 1 inteiro, como está, para a 2.4, com "como a Lastrea as implementa (seção 3.2)" na
chamada. É mais simples, mas a banca lê os números da Lastrea antes do método.

### 2b. Figura da qualidade de dados (aceito como pedido)

![Figura 2 proposta](../tcc/fonte/fig/conceito_qualidade.png)

**O texto fica.** Você pediu antes que a figura não substituísse texto necessário. A figura desenha o que ele diz:
- as restrições declarativas sobre o lote;
- o aprovado e o reprovado, este na quarentena, com o motivo;
- a reconciliação, n = p + q;
- embaixo, a citação como chave estrangeira apontando para o trecho T3.

**Antes:** "… A reconciliação confere se tudo o que entra sai publicado ou retido. As duas tornam visíveis as falhas
silenciosas."

**Depois:** "… A reconciliação confere se tudo o que entra sai publicado ou retido. As duas tornam visíveis as falhas
silenciosas (Figura 2)."

**Legenda:** "Figura 2: Restrições declarativas sobre um lote, quarentena e reconciliação; abaixo, a citação de uma
resposta como chave estrangeira. Fonte: Elaborada pelo autor (2026), a partir de Schelter et al. (2018) e Elmasri e
Navathe (2011)."

## 3. Seção 2.5: a Tabela 1 (recomendo não mover) e um quadro das métricas no lugar

A Tabela 1 é a **composição do gabarito**: quantas perguntas de cada tipo há na validação e no teste. São dados do
método (3.1), e o referencial teórico não deve trazer dados do próprio trabalho.

O que a 2.5 precisa é de um quadro que mostre como cada resposta vira VP, FP ou FN. Esse quadro também explica a
"abstenção correta" e a "abstenção indevida" da Tabela 2:

| Pergunta | Entrega o valor certo | Entrega um valor errado | Abstém-se ("Não encontrei") |
|---|---|---|---|
| com resposta na base | VP (acerto) | FP (alucinação) | FN (abstenção indevida, omissão) |
| sem resposta na base | — | FP (alucinação) | abstenção correta (não entra em *P* nem em *R*) |

Legenda: "Quadro 2: Como cada resposta é classificada contra o gabarito." Fonte: "Elaborado pelo autor (2026), a
partir de Manning, Raghavan e Schütze (2008)." Entra logo depois da Equação 5, com a chamada "(Quadro 2)" na frase
"Daí decorrem a precisão…".

**Se a sua ideia era outra:** diga qual, e eu ajusto.

## 4. Os conceitos implícitos: IC e os outros

Varri o corpo do texto em busca de siglas e termos usados antes de serem definidos.

**4a. IC, valor-p, percentil e *bootstrap* (seção 2.5, último parágrafo)**

**Antes:** "Os intervalos de confiança de 95% vêm do *bootstrap* (EFRON; TIBSHIRANI, 1993). Reamostram-se as perguntas
com reposição e tomam-se os percentis 2,5 e 97,5 da métrica."

**Depois:** "Cada métrica vem com um intervalo de confiança (IC) de 95%: a faixa de valores compatíveis com os dados,
construída de modo que, repetido o procedimento em muitas amostras, 95% das faixas contenham o valor verdadeiro.
Quanto mais larga a faixa, menos precisa a estimativa. Os IC vêm do *bootstrap* (EFRON; TIBSHIRANI, 1993): sorteiam-se
as perguntas com reposição, *B* = 10.000 vezes, recalcula-se a métrica em cada sorteio, e os percentis 2,5 e 97,5,
abaixo dos quais ficam 2,5% e 97,5% dos valores, são os limites. O valor-*p* é a probabilidade de uma diferença ao
menos tão grande quanto a medida se a hipótese nula fosse verdadeira; abaixo de 0,05, a hipótese nula é rejeitada."

**4b. Os outros, um a um** (cada um com a definição mais curta possível, na primeira vez em que aparece)

| Termo | Onde aparece primeiro | Acrescentar |
|---|---|---|
| *token* | 2.1 | "(um pedaço de palavra)" |
| *pipeline* | Introdução, 3º parágrafo | "(a sequência automatizada que leva os dados da origem ao uso)" |
| FGC | Introdução: o nome aparece, mas a sigla só na 3.1 | "o regulamento do Fundo Garantidor de Créditos (FGC)" |
| IR | Tabela 1 (a pergunta do gabarito, que não muda) | na 3.1: "as 42 perguntas da Receita sobre o imposto de renda (IR) de aplicações financeiras…" |
| B3 | 3.1 | "de suas tarifas na B3, a bolsa brasileira" |
| caixa-preta | 2.3 | "para modelos de caixa-preta, dos quais só se vê o texto gerado" |
| DataOps | 2.4 | "DataOps (automação e monitoramento das entregas de dados)" |
| *lakehouse* | 2.4 | "plataformas *lakehouse*, que juntam o armazenamento em arquivos abertos às garantias de um banco de dados" |
| SHA-256 | 2.4 | "o SHA-256, um resumo de 64 caracteres que muda se um único *byte* do arquivo mudar" |
| JSON | 3.2 | "um esquema JSON, formato de texto em campos nomeados" |
| semente | 3.2 | "com sementes (o número que fixa o sorteio e permite repeti-lo)" |
| SQL / API | 3.2 | "consultável em SQL, a linguagem padrão de consulta a bancos de dados"; "da interface de programação (API) do Banco Central" |
| CPU / GPU | 3.3 | "no processador central (CPU)"; "a placa gráfica (GPU)" |
| teste unilateral | 3.4 | "num teste unilateral, que só conta como evidência a redução do risco" |
| *bootstrap* pareado | 3.4 | "pareado: cada sorteio compara as duas configurações nas mesmas perguntas" |
| teste de permutação | 3.4 | "um teste de permutação, que embaralha os escores entre as respostas para ver com que frequência o acaso dá um *G* tão alto" |
| *recall*@5 | 3.4 | "o *recall*@5 de cada busca (a fração das perguntas com a evidência entre os cinco primeiros trechos)" |

Já estão definidos e não mudam: LLM, RAG, DSR, BM25, VP, FP, FN, F1, AURC, *G*, Δ, *B*, erro do tipo I, τ, *s*(*x*)
e quarentena. O glossário, depois das referências, continua com os 87 termos.

## 5. Seção 3.2: a resposta gulosa numa figura, no lugar da Figura 2 de hoje

![Figura 4 proposta](../tcc/fonte/fig/conceito_resposta.png)

**O que muda:** o fluxograma de hoje não mostra o papel da gulosa nem o das amostras. A figura nova, com os valores
reais da p016 (`experimento/dados/bronze/respostas.jsonl`), mostra quatro passos:
1. a gulosa, com temperatura 0, é **a única candidata a ser entregue**;
2. a validação confere a gulosa;
3. as cinco amostras, com temperatura 0,7, **só votam**;
4. *s*(*x*) conta quantas amostras repetem a gulosa.

Cada "não" leva ao "Não encontrei". A proposta é **trocar** a Figura 2 de hoje por esta, e não somar as duas: elas
contam a mesma coisa, e a nova conta melhor.

**Antes:** "Cada pergunta recebe uma resposta com temperatura zero, a gulosa, e *M* = 5 amostras com temperatura 0,7,
com sementes, instrução e pesos registrados. A gulosa é entregue se for aprovada nos dois controles (Figura 2); senão,
a base responde que não encontrou."

**Depois:** "A resposta que pode ser entregue é uma só: a gulosa, gerada com temperatura zero, isto é, sempre com o
*token* mais provável. As *M* = 5 amostras, com temperatura 0,7 e uma semente cada, nunca são entregues: servem
apenas para conferir se o modelo repete o valor da gulosa. Sementes, instrução e pesos ficam registrados. A gulosa é
entregue se for aprovada nos dois controles (Figura 4); senão, a base responde que não encontrou."

**Legenda:** "Figura 4: A resposta gulosa e as cinco amostras, da pergunta à entrega ou ao “Não encontrei”, com os
valores de uma pergunta do gabarito. Fonte: Elaborada pelo autor (2026), com as respostas registradas no
experimento."

## 6. Seção 3.3: o ambiente num quadro, e o parágrafo mais curto

**Quadro 4: Ambiente de execução e medições.** Fonte: "Elaborado pelo autor (2026)."

| Item | Valor |
|---|---|
| Processador (CPU) | Intel Core i5-7200U, 2 núcleos; 20 GB de memória |
| Placa gráfica (GPU) | GeForce 940MX, 2 GB; não usada: zero camadas, fixado em cada requisição |
| Motor e modelos | Ollama 0.40.3; Qwen2.5-3B-Instruct em 4 *bits*; bge-m3 |
| Tempo por pergunta | 143 s em média, 57% na leitura do contexto |
| Ganho estimado com a GPU | 1,35 vez (teto pela Lei de Amdahl: 2,4) |
| Chamadas do piloto refeitas fora da ordem | 3 e 4 de 6 com o texto gravado |
| Chamadas refeitas na ordem original | 21 de 21 idênticas |

**O parágrafo, depois** (sai o que o quadro já diz; ficam o argumento e o achado):

"As chamadas aos modelos rodaram só no processador central (CPU) de um computador portátil (Quadro 4). O objetivo é
avaliar o artefato em equipamento comum, onde as demandas de computação e de memória dos LLMs pesam (WANG et al.,
2025). A placa gráfica (GPU) comportaria cerca de 59% do modelo. Como as camadas são processadas em sequência, o
ganho da divisão é limitado pela Lei de Amdahl, *S* = 1/[(1 − *f*) + *f*/*k*] ≤ 1/(1 − *f*) ≈ 2,4, com *f* a fração
levada à GPU e *k* sua aceleração (AMDAHL, 1967); com as medições da rodada, estimou-se 1,35 vez. Esse ganho não
compensa o custo para a validade. A soma em ponto flutuante não é associativa, e CPU e GPU somam em ordens diferentes
(COLLANGE et al., 2015). Isso pode mudar respostas e faria a calibração e o teste medirem processos diferentes. O
efeito existe também na CPU, porque o motor reaproveita o início da mensagem anterior e soma o restante em outra
ordem. Fora da ordem original, só mudaram de valor as chamadas da pergunta de menor consistência (*s* = 0,4), de
candidatos quase empatados; na ordem original, a partir do modelo recém-carregado, todas foram idênticas. O motor é,
portanto, determinístico dado o mesmo histórico de chamadas. Isso é um achado de orquestração: a ordem das chamadas
faz parte do experimento. Por isso, cada rodada começa com o modelo recém-carregado, e toda pergunta segue a mesma
sequência, sem outras chamadas no meio."

## 7. O tamanho do gabarito: como as 106 foram decididas, e o poder

**O que de fato aconteceu** (doc 11, seções 5 e 7, de 11 e 12/10):
- **Não houve cálculo de poder antes.** O plano previa "cerca de 100" perguntas, cerca de 70% com resposta na base e
  30% sem.
- **O limite foi o custo de execução.** Cada pergunta são 7 chamadas, cerca de 2,4 min na CPU, e a rodada tinha de
  caber em poucas horas.
- **De onde vieram as 106.** O LLM gerador propôs 106 perguntas, e todas foram aprovadas na conferência.
- **O poder foi calculado depois** (caderno `estudo/06`, `EQUACOES.md` §8). Com 74 perguntas, o teste tinha **33% de
  poder** para detectar 5 pontos. Detectá-los com 80% exigiria **cerca de 314** perguntas pareadas.

Isso precisa estar no texto, com a equação. Proposta:

**Na 3.1, depois de "A lista do teste foi selada por SHA-256 antes das respostas.":** "O tamanho do gabarito não veio
de um cálculo de poder. Foi fixado pelo custo de execução: cada pergunta exige sete chamadas, cerca de 2,4 min na CPU,
e a rodada precisava caber em poucas horas. Planejaram-se cerca de 100 perguntas, das quais o gerador propôs 106,
todas aprovadas na conferência. O poder que esse tamanho dá é calculado na seção 3.4."

**Na 3.4, depois de "A relevância prática é julgada contra uma diferença mínima de cinco pontos percentuais.":** "O
número de perguntas pareadas necessário para detectar uma diferença δ é dado pela Equação 7 (MONTGOMERY; RUNGER,
2012). Nela, *z*~1−α~ e *z*~1−β~ são quantis da distribuição normal: α = 5% é a chance aceita de rejeitar H~0~ por
engano, e 1 − β, o poder, é a chance de detectar δ quando ela existe. σ é o desvio-padrão da diferença por pergunta,
estimado pelo *bootstrap* do teste (0,36). Para δ = 0,05 e poder de 80%, a Equação 7 pede cerca de 314 perguntas; com
as 74 do teste, o poder era de cerca de 33%. Por isso, um efeito menor que o observado poderia passar despercebido, e
o resultado pede replicação com mais perguntas."

**Equação 7:** *n* = [(*z*~1−α~ + *z*~1−β~) σ / δ]². Legenda: "Tamanho da amostra para comparar duas configurações
nas mesmas perguntas." Fonte: "Adaptado de Montgomery e Runger (2012)."

> **Conferir antes de aplicar:** a página de Montgomery e Runger (2012) com a fórmula do tamanho da amostra para o
> teste *z*. A referência já está na lista; falta a página para a citação direta da equação.

## 8. O Quadro 3 (mercado) numa seção 2.6; as Figuras 1 e 2 ficam no método

**O Quadro 3: aceito, numa seção nova "2.6 Bases de Conhecimento de Mercado".** Comparar o próprio trabalho com o que
já existe é papel do referencial teórico (os "trabalhos relacionados").

O texto da 2.6: "Bases de conhecimento consultadas por LLMs já operam em empresas (Quadro 3). Elas combinam conectores
por fonte, buscas fundidas e algum controle da resposta, mas publicam, quando muito, reduções relativas, e não a taxa
de erro contra um gabarito. A última linha antecipa a Lastrea, descrita na seção 3." Depois vem o Quadro 3, sem
mudança.

Na 4.3, sai "A Lastrea reproduz, em escala de notebook, … (Quadro 3)." O parágrafo "Quatro diferenças se destacam"
continua, com "(Quadro 3, seção 2.6)".

**As Figuras 1 e 2 de hoje: recomendo não mover.** Elas desenham **a Lastrea**, ou seja, o artefato, e o artefato é o
método (3.2). No referencial teórico, a banca leria o desenho do sistema antes de ver por que ele é assim. Quem dá ao
leitor as figuras cedo são as figuras novas da 2.2 e da 2.4, que mostram os conceitos.

O que muda nelas:
- a Figura 1 de hoje (visão geral) fica na 3.2 e passa a ser a **Figura 3**;
- a Figura 2 de hoje (fluxograma) é **trocada** pela figura da gulosa, a **Figura 4** (item 5).

## 9. Numeração e páginas

**A ordem aplicada (29/10):** Figuras: 1 busca (2.2), 2 qualidade (2.4), 3 visão geral (3.2), 4 fluxograma (3.2), 5 gulosa (3.2), 6 risco e cobertura (4.1). Quadros como abaixo. **A ordem proposta:**
- **Figuras:**
  - Fig. 1, busca (2.2);
  - Fig. 2, qualidade (2.4);
  - Fig. 3, visão geral (3.2);
  - Fig. 4, gulosa (3.2);
  - Fig. 5, risco e cobertura (4.1).
- **Quadros:**
  - Quadro 1, medalhão (2.4);
  - Quadro 2, classificação (2.5);
  - Quadro 3, mercado (2.6);
  - Quadro 4, ambiente (3.3);
  - Quadro 5, configurações (3.4).
- **Tabelas:** sem mudança (Tabela 1, gabarito; 2, resultados; 3, tipologia).
- **Equações:** +1 (Equação 7).

**Páginas:** hoje são 23 de 25. Estimativa com tudo aprovado:
- **acrescenta** cerca de 2,2 páginas: duas figuras (≈ 1 página), o Quadro 2 (≈ 0,2), o Quadro 4 (≈ 0,3, menos o que
  sai do parágrafo), a Equação 7 com o texto (≈ 0,3) e as definições (≈ 0,4);
- **economiza** cerca de 0,4 página com a troca da Figura 2.

Fica entre 24,5 e 25,5 páginas: no limite. Se passar, a ordem do corte:
1. desenhar as figuras novas um pouco mais baixas (sem mudar a letra de 12 pt);
2. tirar frases redundantes já apontadas no doc 14;
3. deixar a Figura 2 (qualidade) de fora, porque o texto dela fica de qualquer jeito.
