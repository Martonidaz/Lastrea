# Auditoria técnica dos documentos TCC 7, 8 e 9

**Data:** 05/09/2026 · **Base:** os três PDFs no Project + formulário de avaliação da banca 2026.1

Cada achado traz: onde está, por que é problema, o que fazer, e a qual critério
do formulário da banca ele se liga.

---

## Sumário executivo

**Notícia boa:** o documento 7 tem um referencial teórico sólido, bem
encadeado e com fontes primárias reais (Shannon, Farquhar, Lewis, Vaswani,
Wooldridge). Isso é o que mais custa tempo, e você já tem. Aproveitamento
estimado: **~75% do texto do doc 7**.

**Notícia ruim:** os documentos 8 e 9 são uma regressão, não uma evolução. Eles
trocaram o resumo e a introdução por um artefato novo (extensão de navegador
monitorando ChatGPT/Gemini/Claude) e **mantiveram o Capítulo 3 — Método e
Materiais — literalmente igual ao do documento 7**, que descreve um servidor RAG
local air-gapped com Open WebUI. O documento promete uma coisa e o método
descreve outra. Não achei diferença substantiva entre o 8 e o 9.

Além da incoerência, o artefato dos docs 8/9 é **tecnicamente inviável** por três
motivos independentes, cada um suficiente para inviabilizá-lo (§ B abaixo).

**Contagem de achados:** 12 bloqueadores · 19 graves · 14 de forma.

---

## A. BLOQUEADORES — o trabalho não passa assim

### ~~A1. Incoerência total entre proposta e método nos docs 8/9~~

| Onde | O resumo e a introdução dizem | O Capítulo 3 descreve |
|---|---|---|
| §3.2 | extensão de navegador, LLMs comerciais na nuvem | "topologia cliente-servidor estritamente isolada… ambiente *air-gapped*" |
| §3.3 | *front-end* é a extensão no navegador | "Open WebUI (Interface de Consumo)… fornece o ambiente gráfico aos Nós Secundários" |
| §3.4 | não há RAG; o LLM é de terceiros | "implementação do pipeline RAG… fase de indexação e fase de recuperação" |
| §3.5 | padrão Gerador-Avaliador | "Agente de Recuperação: consulta na Base de Conhecimento" |
| §3.6/3.7 | avaliação sobre conversas capturadas | "logs do Nó Principal… avaliados pelo RAGAS" |

→ **Critério 1.2 (coesão e coerência) e 1.5 (metodologia).** Qualquer membro da
banca que leia o resumo e depois o Capítulo 3 encontra isto em cinco minutos.

**Ação:** decidido — voltar ao artefato do doc 7, com o corpus redirecionado
para normativos do mercado de capitais. Descartar os docs 8 e 9 como linha
principal; preservar deles apenas o que for reaproveitável (§ D).

### ~~A2. Autocontradição dentro do mesmo documento (8 e 9)~~

O *abstract* afirma: *"built upon the Generator-Evaluator pattern, **eschewing**
the training constraints of the **Actor-Critic** paradigm"*.

A seção 2.5 afirma: *"a arquitetura proposta **materializa o padrão
Ator-Crítico**"*.

O documento nega e afirma a mesma coisa. → **Critério 1.2.**

### ~~A3. Os *logprobs* prometidos não existem~~

Doc 9, §1: *"Ao calcular matematicamente os **logprobs capturados**, o sistema
extrai a capacidade de reconhecer os limites do conhecimento algorítmico"*.

Uma extensão de navegador lê o DOM — texto renderizado. As interfaces web do
ChatGPT, Gemini e Claude **não expõem probabilidades de token**. Não há como
capturar o que não é transmitido. A promessa central do artefato não é
executável. → **Critério 1.5.**

### ~~A4. O RAGAS não pode ser aplicado ao cenário dos docs 8/9~~

Verificado na documentação oficial do RAGAS: a métrica *Faithfulness* exige três
entradas — `user_input`, `response` e **`retrieved_contexts`**. Ela é definida
como "número de afirmações da resposta que são inferíveis do **contexto
recuperado**, dividido pelo total de afirmações".

Numa conversa comum com o ChatGPT **não existe contexto recuperado**. O
denominador da métrica não tem sentido. Doc 9, §1 afirma que a auditoria "é
garantida em tempo de inferência pelo framework RAGAS" — matematicamente
impossível no cenário descrito. → **Critérios 1.5 e 1.6.**

### A5. Entropia semântica exige amostragem múltipla

Farquhar et al. (2024) usam **dez gerações por pergunta** para estimar a
entropia. No artefato dos docs 8/9 isso significaria reenviar o mesmo *prompt*
dez vezes ao ChatGPT, de forma automatizada. Custo, latência e — não menos
importante — risco de violação dos Termos de Uso, num trabalho acadêmico
assinado. → **Critérios 1.5 e 1.7.**

### ~~A6. Fórmula da Entropia Semântica escrita errada (docs 7, 8 e 9)~~

Como está impresso na Equação 3 dos três documentos:

```
SE(x) = − Σ_c  P(x) log log P(x)
```

Três erros numa linha:

1. **`P(x)` deveria ser `P(C_i|x)`.** O texto logo abaixo da equação descreve
   corretamente `P(c|x)` como "a probabilidade condicional de a saída estar
   contida no conceito c" — ou seja, **a fórmula contradiz o próprio texto que a
   explica**. Como está, `P(x)` é a probabilidade da *pergunta*, o que não faz
   sentido nenhum: a soma sobre `c` de um termo que não depende de `c` daria
   `|C| · P(x) log P(x)`.
2. **`log log` duplicado.** É um único logaritmo.
3. **Falta o índice do somatório.** Deve ser `Σ_{i=1}^{|C|}`.

A forma correta, conforme a equação (5) do artigo:

```
SE(x) = − Σ_{i=1}^{|C|}  P(C_i | x) · log P(C_i | x)
```

Este é o erro mais perigoso do documento: é a **equação que define a
contribuição central do trabalho**. Um avaliador que conheça o artigo do
Farquhar vai reparar. → **Critérios 1.1, 1.5.**

### ~~A7. Fórmula da Similaridade de Cosseno sem as raízes quadradas~~

Como está impresso na Equação 1:

```
Cos(q,d) = Σ d_i q_i  /  ( Σ(d_i)² × Σ(q_i)² )
```

O denominador correto é o produto das **normas**, e norma tem raiz quadrada:

```
Cos(q,d) = Σ d_i q_i  /  ( √(Σ d_i²) · √(Σ q_i²) )
```

Sem a raiz, a expressão não é o cosseno de ângulo nenhum e não fica limitada a
[−1, 1]. **Verifique no .docx original** se as raízes existem e se perderam na
conversão para PDF — mas se perderam no PDF que foi para a banca, o efeito
prático é o mesmo. → **Critério 1.8.**

### ~~A8. Página inexistente na citação do Farquhar~~

Os três documentos trazem: *"Fonte: Farquhar (2024, p. 632)"*.

**Verificado:** o artigo ocupa as páginas **625–630** da Nature v. 630. A página
632 não pertence ao artigo. Corrija para `p. 627` (onde está a equação, na seção
de Métodos) após conferir no PDF. → **Critério 1.9.**

### ~~A9. Sete citações no texto que não existem na lista de referências~~

| Citada em | Citação                            | Situação                                                                               |
| --------- | ---------------------------------- | -------------------------------------------------------------------------------------- |
| §2.1      | VASWANI, 2017                      | **ausente** — e é o *Attention is all you need*, a referência mais central do capítulo |
| §1        | HERZWURM; SCHOCKERT; PIETSCH, 2003 | **ausente**                                                                            |
| §1        | WELLEK, 2010                       | **ausente**                                                                            |
| §1        | DEMŠAR, 2006                       | **ausente**                                                                            |
| §2.3      | ZHANG, 2025                        | **ausente**                                                                            |
| §2.1      | NYAMSUREN, 2025                    | **ausente**                                                                            |
| §2.6      | GAO et al., 2023                   | **ausente**                                                                            |

→ **Critério 1.9 (referências completas).** Sete falhas é o suficiente para
derrubar a nota do item sozinho.

### A10. O *baseline* nunca é definido

A expressão "modelo baseline" aparece no resumo e na introdução, e nunca é
especificada. Contra o que exatamente o sistema é comparado?

- LLM puro, sem RAG?
- RAG completo, mas sem o portão de entropia?
- Outro modelo?

São três experimentos diferentes com três conclusões diferentes. Sem essa
definição, o Capítulo 3 não descreve um experimento — descreve uma intenção.
→ **Critérios 1.5 e 1.6.**

### A11. O desenho estatístico está mal especificado

Quatro problemas encadeados:

1. **Fórmula errada para o propósito.** A Equação 4, `n = (Z·s/w)²`, dimensiona
   amostra para **estimar uma média**. Você não quer estimar uma média — quer
   **comparar dois sistemas**. São fórmulas diferentes; a de comparação envolve
   `(Z_{α/2} + Z_β)²` e o desvio-padrão **das diferenças**.
2. **Erro de referência cruzada.** A §3.6 manda usar "a Equação 5" duas vezes
   quando quer dizer Equação 4. E na última linha o símbolo `w` sumiu da frase
   ("*e a margem de erro máxima admitida*" — e o quê?).
3. **Pareamento ignorado.** As mesmas perguntas passam pelos dois braços do
   experimento. Isso é um **desenho pareado**, e desenho pareado exige teste
   pareado (t pareado ou Wilcoxon). Tratar como amostras independentes joga fora
   poder estatístico — e é justamente o poder que falta quando o *n* é pequeno.
4. **Normalidade mal justificada.** Notas do RAGAS vivem em [0,1] e se acumulam
   nas pontas (muitos 0 e muitos 1). Invocar o TLC com "n ≥ 30" é frágil aqui.
   Pré-registre um teste não paramétrico e um intervalo por *bootstrap*.

Bônus: **as citações usadas para sustentar o desenho não sustentam o desenho.**
WELLEK (2010) é *Testing Statistical Hypotheses of **Equivalence and
Noninferiority*** — um livro sobre provar que duas coisas são **equivalentes**,
que é o oposto do que você quer. DEMŠAR (2006) trata da comparação de **vários
classificadores sobre vários conjuntos de dados** (Friedman, Nemenyi), não de
dois braços sobre um conjunto. → **Critérios 1.4, 1.5.**

### A12. O portão de abstenção quebra a comparação de médias

Este é o erro mais sutil e o mais importante, e ele **não está no texto** — está
implícito no desenho.

Quando o sistema se abstém, **não existe resposta para pontuar**. Se você
descarta as abstenções e tira a média do resto, o número sobe artificialmente:
o sistema fica "melhor" justamente por responder menos. No limite, um sistema
que se abstém em 99% dos casos e acerta o 1% restante marcaria "100% de
precisão".

É uma pergunta de banca óbvia — *"seu sistema não está só respondendo menos?"* —
e o desenho atual não tem resposta.

**Solução:** medir **risco × cobertura**, não média. Já implementado em
`src/tcc_rag/avaliacao/risco_cobertura.py`. Detalhado no documento de desenho
experimental.

---

## B. GRAVES — comprometem nota, não reprovam

### ~~B1. Oito citações com ano divergente da referência~~

| No texto            | Na lista de referências           |
| ------------------- | --------------------------------- |
| DRESCH, 2012        | DRESCH; LACERDA; MIGUEL, **2015** |
| MARKOV, 1913        | MARKOV, **2006** (tradução)       |
| MIAO, 2023          | MIAO et al., **2025**             |
| CHEN, 2026          | CHEN et al., **2025**             |
| HEVNER et al., 2004 | HEVNER et al., **2008**           |
| YAO, 2023           | YAO et al., **2022**              |
| ES, 2023            | ES et al., **2024**               |
| WU, 2023            | WU et al., **2024**               |

Regra ABNT: **o ano da citação tem de ser o ano da referência.** Para o Markov,
o correto é `(MARKOV, 2006)` referenciando a tradução, ou incluir a fonte
original de 1913 na lista. Não existe meio-termo. → **Critérios 1.8 e 1.9.**

### ~~B2. Referência órfã~~

`MNIH, Volodymyr et al. Human-level control through deep reinforcement learning.
Nature, 2015.` — está na lista e **nunca é citada** em nenhum dos três
documentos. Ou cite (o vínculo natural seria Ator-Crítico, que vem de
aprendizado por reforço) ou remova. → **Critério 1.9.**

### ~~B3. Números de página suspeitos~~

| Citação | Problema |
|---|---|
| SALTON (1971, p. **163**) na Eq. 1 | a referência na lista diz `p. **182**`. Uma das duas está errada |
| SHANNON (1948, p. **11**) na Eq. 2 | o artigo original começa na p. 379 do *Bell System Technical Journal*. A "p. 11" é a paginação do PDF avulso, não da fonte. Cite a paginação do periódico |
| KNOLLMEYER, Fig. 2 | `"Fonte: KNOLLMEYER (adaptado de Knollmeyer, p. 11)"` — repete o sobrenome e omite o ano. Deve ser `Adaptado de Knollmeyer, Caymazer e Grossmann (2025, p. 11)` |

### ~~B4. GraphRAG é conteúdo órfão~~

A seção 2.2 dedica cerca de duas páginas ao GraphRAG e afirma que *"este
trabalho adota a abordagem de recuperação baseada em grafos"*. O Capítulo 3
**nunca menciona grafo de conhecimento**: a §3.4 descreve exclusivamente busca
vetorial por similaridade de cosseno.

Ou você implementa GraphRAG (custo alto: extração de entidades, Neo4j ou
similar, num notebook de 2 GB — **não recomendo** dentro do prazo), ou reescreve
a §2.2 como **trabalho correlato e agenda futura**, sem afirmar adoção. A
segunda opção preserva o texto e elimina a promessa não cumprida.
→ **Critério 1.2.**

### B5. A contradição *air-gapped* × RAGAS nunca é resolvida

§3.2 promete ambiente sem rota para a internet. §3.7 aplica RAGAS com
*LLM-as-a-judge*. Se o juiz é um modelo na nuvem, o ambiente não é isolado.
Se é local (1,5 B de parâmetros, quantizado), **a qualidade do julgamento é
questionável** e você precisa provar que não é.

O texto não escolhe. Precisa escolher, e explicitamente:

> A fronteira air-gapped aplica-se ao **artefato em operação**. O **laboratório
> de avaliação** é um ambiente distinto, executado offline após a coleta, e pode
> empregar modelos externos como instrumento de medida — assim como um
> laboratório de metrologia usa um padrão de referência que não faz parte do
> equipamento medido.

Essa distinção resolve o problema e **soa mais maduro** do que qualquer das duas
opções isoladas. → **Critérios 1.2, 1.5.**

### B6. Não há pergunta de pesquisa, objetivos nem hipóteses

O formulário da banca tem um critério dedicado — **1.3) Objetivos** — e o
documento não tem uma seção de objetivos. Não tem objetivo geral, não tem
objetivos específicos, não tem pergunta de pesquisa formulada, não tem hipótese
nula e alternativa escritas.

É nota perdida de graça, e é a coisa mais barata de consertar.

### B7. "Margem de Superioridade" é invocada e nunca definida

O termo aparece no resumo e na introdução como se fosse um construto
estabelecido do QFD, atribuído a Herzwurm, Schockert e Pietsch (2003) — que,
lembrando, **não está nas referências**.

Procurei na literatura de QFD para software e **não encontrei "margem de
superioridade" como construto canônico**. O que existe na Matriz da Qualidade é
a **taxa de melhoria** (*improvement ratio*) — a razão entre a meta e o
desempenho atual — e o **benchmarking competitivo**.

Duas saídas honestas:
1. Usar a terminologia canônica (taxa de melhoria / benchmarking competitivo) e
   citar a fonte que de fato a define;
2. Manter "Margem de Superioridade" como **definição operacional própria do
   trabalho**, defini-la matematicamente (ex.: `δ = desempenho_proposto −
   desempenho_baseline`, com `δ_mín` estipulado *a priori* via QFD) e dizer que
   é uma definição sua.

A opção 2 é inclusive mais forte academicamente — desde que você declare que a
definição é sua. O que não pode é usar como se fosse consagrada.
→ **Critérios 1.4, 1.5.**

### B8. O QFD é citado mas não é executado

A §3.1 afirma que a Matriz da Qualidade foi elaborada. **A matriz não aparece no
documento.** Não há Casa da Qualidade, não há lista de requisitos do cliente,
não há pesos, não há telhado de correlações.

E a pergunta que a banca vai fazer: **"quem é o cliente cuja voz você
capturou?"** O QFD começa na voz do cliente. Se não houve cliente, não houve
QFD — houve uma lista de requisitos com um nome bonito.

**Sugestão que resolve e agrega:** entreviste 3–5 pessoas da [corretora] (compliance, back-office, mesa) sobre o que elas precisariam de um
assistente de consulta normativa. Isso é **voz do cliente de verdade**, torna o
QFD legítimo, e transforma o trabalho de exercício acadêmico em pesquisa
aplicada com demanda real. É meio dia de trabalho e muda a natureza do TCC.
→ **Critérios 1.5, 1.7.**

### B9. O Capítulo 4 não tem resultados

"4. ANÁLISE E DISCUSSÃO DOS RESULTADOS" está escrito em tempo futuro e não
apresenta um único número, tabela ou gráfico. Em TCC I isso passa. **Em TCC II é
reprovação no critério 1.6**, que vale tanto quanto qualquer outro.

Além disso, o texto do capítulo tem frases quebradas:

- *"a implementação da arquitetura de software multiagente integrada ao RAG **uma
  eficácia substancial**"* — falta o verbo (*demonstrou*? *apresentou*?);
- *"A orquestração destes agentes autônomos não apenas otimiza o fluxo de
  validação da informação, **propor uma hipótese de que** a triangulação…"* —
  a construção não fecha.

### B10 a B19 — achados menores agrupados

| #   | Achado                                                                                                                                    | Critério |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| B10 | Título da §3.3 duplicado: "3.3 3.3 Arquitetura de Software"                                                                               | 1.8      |
| B11 | Doc 8/9 §1: "Relevância da Resposta **(i)**" — texto truncado                                                                             | 1.8      |
| B12 | Doc 8/9 §1: "…restrições de hardware**..**" — ponto duplicado                                                                             | 1.8      |
| B13 | "IndexedDB" e "WebSockets" no resumo dos docs 8/9, ausentes no método                                                                     | 1.2      |
| B14 | §2.4: "Energia Livre" (Gibbs) é introduzida e nunca reaparece — é analogia decorativa, não fundamento                                     | 1.1      |
| B15 | A Tabela 1 (Touvron) ocupa uma página e meia com definições de *benchmarks* de senso comum que não têm relação com a pergunta de pesquisa | 1.1      |
| B16 | Figura 1: "Elaborado pelo autor com o auxílio da IA Gemini" — confirme a política da instituição sobre declaração de uso de IA            | 1.8      |
| B17 | Não há seção de Limitações do estudo                                                                                                      | 1.7      |
| B18 | Não há Considerações Éticas nem declaração sobre origem e licença dos dados                                                               | 1.8      |
| B19 | Palavras-chave dos docs 8/9 não batem com as do doc 7, sem justificativa da mudança de rumo                                               | 1.2      |

---

## C. O que fica, o que sai

### Fica (reaproveitamento direto, com correções pontuais)

| Seção do doc 7 | Destino |
|---|---|
| 2.1 LLM (gênese probabilística → Transformer) | **Mantém.** Adicionar VASWANI 2017 às referências |
| 2.1 (parágrafo sobre quantização, GGUF, Ollama) | **Mantém e amplia** — é a justificativa do seu hardware |
| 2.2 RAG (chunking, embedding, recuperação, cosseno) | **Mantém.** Corrigir a Equação 1 |
| 2.2 GraphRAG | **Reclassifica** como trabalho correlato / agenda futura |
| 2.3 Alucinação factual | **Mantém.** Adicionar ZHANG 2025 às referências |
| 2.4 Entropia e Teoria da Informação | **Mantém.** Corrigir a Equação 3 e a página do Farquhar |
| 2.5 Sistemas Multiagentes | **Mantém** |
| 2.6 RAGAS | **Mantém e reposiciona** como métrica secundária |
| 2.7 QFD + DSR | **Mantém a moldura**, mas o QFD precisa ser de fato executado |
| Toda a lista de referências | **Mantém**, com as correções de A9, B1, B2, B3 |

### Sai

- Todo o Capítulo 1 e o resumo dos docs 8/9 (extensão de navegador).
- A tese de monitorar LLMs comerciais de terceiros.
- A afirmação de captura de *logprobs*.
- A Tabela 1 completa do Touvron, reduzida a duas linhas de texto corrido.

### Entra (não existe hoje em nenhum dos três)

1. Pergunta de pesquisa, objetivo geral, objetivos específicos, hipóteses.
2. Definição explícita do *baseline* e dos braços do experimento.
3. Estratificação do conjunto de avaliação, **com perguntas não respondíveis**.
4. Métrica primária sem LLM juiz (Acerto de Fundamentação).
5. Análise de risco × cobertura e AURC.
6. Validação do juiz automático contra anotação humana.
7. A Casa da Qualidade de fato, com voz do cliente coletada.
8. Limitações e ameaças à validade.
9. Considerações éticas e proveniência dos dados.

---

## D. Ordem de ataque

Se você só tiver um fim de semana, faça nesta ordem — cada item é maior que o
seguinte em retorno por hora investida:

1. **Corrigir a Equação 3.** Quinze minutos. É a equação que define seu trabalho.
2. **Adicionar as sete referências ausentes.** Uma hora. Recupera o critério 1.9.
3. **Escrever objetivos e hipóteses.** Duas horas. Recupera o critério 1.3.
4. **Definir o *baseline* em uma tabela.** Uma hora. Destrava o Capítulo 3.
5. **Corrigir os oito anos divergentes.** Uma hora. Critério 1.8.
6. **Escrever o parágrafo da fronteira air-gapped × laboratório.** Trinta
   minutos. Elimina a contradição de B5.
7. Depois disso, o texto está defensável e você pode focar no código.
