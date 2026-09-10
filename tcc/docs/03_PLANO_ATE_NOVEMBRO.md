# Plano de execução — 08/09/2026 a 30/11/2026

Doze semanas, com a última inteira de folga. Dimensionado para **10 a 15 horas
semanais**, porque você trabalha em tempo integral — um plano que exige 30 h/semana
não é ambicioso, é ficção, e falha na terceira semana.

---

## O princípio que organiza tudo: risco primeiro

A ordem natural — "primeiro escrevo a teoria, depois implemento, depois testo" —
é a que mata TCCs. Ela empurra as incertezas para o fim, quando não há mais tempo
de reagir.

A ordem aqui é a inversa: **as três coisas que podem inviabilizar o trabalho vêm
nas duas primeiras semanas.**

| Risco | Se falhar em setembro | Se falhar em novembro |
|---|---|---|
| A GPU não acelera | troca de modelo ou aceita CPU; custa 2 dias | fim |
| Uma execução leva 12 h em vez de 4 h | reduz para 5 amostras ou 100 perguntas; custa 1 dia | fim |
| O modelo 1,5 B não julga implicação | troca de estratégia de agrupamento; custa 1 semana | fim |

Cada semana termina com um **entregável verificável**. Não "estudei RAGAS" — mas
"o script X roda e produz o arquivo Y". Entregável verificável é o que distingue
progresso de sensação de progresso.

---

## Fase 1 — Destravar o risco técnico (semanas 1–2)

### Semana 1 · 08–14/set · **Validar hardware e medir o custo real**

| # | Tarefa | Entregável |
|---|---|---|
| 1.1 | `nvidia-smi` — confirmar driver **≥ 570** (obrigatório para CC 5.0) | print no diário de bordo |
| 1.2 | Subir Ollama via Docker, baixar `qwen2.5:1.5b-instruct-q4_K_M` | `docker logs` confirmando detecção da GPU |
| 1.3 | Cronometrar 20 gerações de ~200 *tokens*: registrar mediana e p95 | `experimentos/piloto_latencia.csv` |
| 1.4 | Cronometrar 20 checagens de implicação | mesma planilha |
| 1.5 | **Extrapolar:** tempo por pergunta × 150 perguntas × 2 braços | número no diário |
| 1.6 | Medir pico de VRAM com contexto de 4096 *tokens* | `nvidia-smi --query-gpu=memory.used --loop=1` |

> **🚦 PORTÃO 1 — sexta, 12/set.** Uma execução completa cabe em **menos de 6 h**?
>
> **Sim** → siga.
> **Não** → aplique nesta ordem, reavaliando a cada passo: (a) 10 → 6 amostras;
> (b) modelo menor (`qwen2.5:0.5b`); (c) 150 → 100 perguntas; (d) aceite CPU e
> reduza o escopo. Documente a decisão — **restrição de hardware virando escolha
> de projeto é literalmente a sua contribuição**, e um capítulo de método que
> mostra esse raciocínio vale mais que um que finge que tudo coube de primeira.

### Semana 2 · 15–21/set · **Corpus e o teste mais barato do projeto**

| # | Tarefa | Entregável |
|---|---|---|
| 2.1 | Definir e **congelar** o recorte temático do corpus | um parágrafo no diário |
| 2.2 | Baixar 6–9 documentos; gerar `MANIFESTO.jsonl` com SHA-256 | `dados/bronze/` populada |
| 2.3 | Extrair texto (`pypdf`), inspecionar 3 documentos **à mão** | relatório de qualidade da extração |
| 2.4 | *Chunking* com preservação de artigo/parágrafo nos metadados | `dados/silver/chunks.parquet` |
| 2.5 | Indexar no Chroma; 10 buscas manuais para sentir a qualidade | índice em `dados/gold/` |
| 2.6 | **Teste do verificador de implicação:** 20 pares que você mesmo rotula, medir a taxa de acerto do SLM | `experimentos/teste_implicacao.csv` |

> **🚦 PORTÃO 2 — sexta, 19/set.** O SLM acerta **≥ 80%** dos pares de implicação?
>
> **Sim** → o método está de pé.
> **Não** → plano B, nesta ordem: (a) melhorar o *prompt* com 3 exemplos
> (*few-shot*); (b) trocar por agrupamento por **similaridade de cosseno entre
> embeddings** com limiar — mais fraco teoricamente, mas funciona e é defensável
> com honestidade; (c) modelo de NLI dedicado em português.

**Nota sobre 2.3:** extração de PDF é onde silenciosamente tudo desanda. Tabela
que vira sopa de letras, coluna dupla intercalada, cabeçalho repetido em toda
página virando ruído nos *chunks*. Ler três documentos com os próprios olhos é a
hora mais bem gasta do projeto inteiro. Não delegue e não pule.

---

## Fase 2 — Instrumento de medida (semanas 3–5)

### Semana 3 · 22–28/set · **QFD com voz do cliente real**

| # | Tarefa | Entregável |
|---|---|---|
| 3.1 | Alinhar com o gestor da [corretora] (material agregado, anônimo, sobre norma pública) | e-mail de anuência |
| 3.2 | Roteiro de 5 perguntas (§8.1 do desenho experimental) | roteiro |
| 3.3 | 3–5 entrevistas de 20 min | notas |
| 3.4 | Montar a Casa da Qualidade: demandas → pesos → requisitos técnicos | `docs/casa_da_qualidade.xlsx` |
| 3.5 | Derivar `δ_mín` (a "Margem de Superioridade") da matriz | número justificado |

Esta semana converte o QFD de figura de retórica em método aplicado, e dá origem
legítima ao requisito de abstenção. É a semana de maior retorno por hora do plano
inteiro — e é a que quase todo TCC pula.

### Semanas 4–5 · 29/set–12/out · **Golden dataset**

O trabalho mais pesado e mais determinante. Meta: **150 itens**, seguindo
`dados/golden_dataset/ESQUEMA.md`.

| Semana | Meta | Estratos |
|---|---|---|
| 4 | 90 itens | A (60) + B (30) |
| 5 | 60 itens + revisão | C (40) + D (20) |

**Ritmo:** 15 itens por sessão de 2 h. Não tente 40 numa sentada — a qualidade
despenca depois da primeira hora e você retrabalha tudo.

**Ainda na semana 5:**
- 5.1 Divisão estratificada validação (30%) / teste (70%), **semente fixa**
- 5.2 Revisão cruzada de 30 itens por terceiro; calcular concordância e κ
- 5.3 **Congelar o conjunto de teste** — não se toca mais nele

> **🚦 PORTÃO 3 — sexta, 10/out.** 150 itens anotados e conjunto de teste
> congelado? Se estiver abaixo de 120, **reduza a meta para 120 e siga** — não
> empurre o cronograma. Um conjunto menor bem feito vale mais que um maior mal
> feito, e o dimensionamento do piloto vai dizer se 120 basta.

---

## Fase 3 — Artefato (semanas 6–7)

### Semana 6 · 13–19/out · **Pipeline e grafo de agentes**

| # | Tarefa | Entregável |
|---|---|---|
| 6.1 | `recuperacao/`: busca vetorial devolvendo *chunks* com metadados de dispositivo | módulo + testes |
| 6.2 | `agentes/`: grafo LangGraph — coordenador → recuperador → gerador → auditor → decisão | grafo executável |
| 6.3 | *Prompt* do gerador **exigindo citação do dispositivo** (requisito da métrica primária) | *prompt* versionado |
| 6.4 | `VerificadorImplicacaoOllama` implementando o `Protocol` já definido | módulo + testes |
| 6.5 | Log estruturado JSONL: pergunta, 10 amostras, clusters, entropia, decisão, *chunks*, tempos | esquema de log |

**Sobre 6.5:** registre **tudo**, desde a primeira execução. O custo é um arquivo
maior; o benefício é poder responder qualquer pergunta da banca sobre qualquer
caso específico sem reexecutar nada. É a mesma lógica de uma tabela de log de
execução numa pipeline auditável — e é o que permite responder "por que o sistema
recusou esta pergunta?" seis semanas depois.

### Semana 7 · 20–26/out · **Piloto e calibração**

| # | Tarefa | Entregável |
|---|---|---|
| 7.1 | Executar os 4 braços sobre o **conjunto de validação** | logs completos |
| 7.2 | Calcular `s_d` (desvio-padrão das diferenças pareadas B3−B2) | número |
| 7.3 | Dimensionar `n` com a fórmula pareada (§6.3 do desenho) | cálculo documentado |
| 7.4 | Varrer limiares de 0,0 a 1,0 em passos de 0,05; escolher pelo critério **declarado antes** (ex.: menor limiar com risco ≤ 15%) | curva + limiar escolhido |
| 7.5 | **Congelar o limiar** | valor no `.env`, com data |

> **🚦 PORTÃO 4 — sexta, 24/out.** O `n` calculado cabe no conjunto de teste?
>
> Se pedir mais itens do que você tem, **reporte honestamente**: "o poder
> observado foi de X%; um efeito menor que δ não seria detectável com este n".
> Reconhecer limitação de poder é sinal de maturidade metodológica — fingir que
> ela não existe é o que a banca pega.

---

## Fase 4 — Experimento e análise (semanas 8–9)

### Semana 8 · 27/out–02/nov · **Execução definitiva**

| # | Tarefa |
|---|---|
| 8.1 | Rodar os 4 braços sobre o **conjunto de teste**, uma vez, com tudo congelado |
| 8.2 | Backup imediato dos logs em dois lugares |
| 8.3 | Calcular Acerto de Fundamentação por braço e por estrato |
| 8.4 | Curvas risco-cobertura, AURC, ganho normalizado |
| 8.5 | Taxas de abstenção correta e indevida |

**Regra de ouro:** rode uma vez. Se der vontade de "ajustar uma coisinha e rodar
de novo", pare. Ajustar depois de ver o resultado do teste é vazamento de dados,
e transforma um experimento em uma busca por números bonitos. Se houver bug
genuíno, corrija, **documente que houve reexecução e por quê**, e siga.

### Semana 9 · 03–09/nov · **Estatística e validação do juiz**

| # | Tarefa |
|---|---|
| 9.1 | Wilcoxon pareado unilateral, B3 × B2 (confirmatório) |
| 9.2 | δ de Cliff + IC 95% por *bootstrap* (10 000 reamostragens) |
| 9.3 | Rodar RAGAS nos logs (métricas secundárias) |
| 9.4 | Anotar 50 pares à mão; concordância + κ de Cohen contra o RAGAS |
| 9.5 | Gerar as figuras finais |

**Figuras que valem a pena (uma boa figura vale três páginas):**
1. Curva risco-cobertura dos quatro braços sobrepostos — **a figura-síntese**
2. Barras de taxa de abstenção por estrato (A/B/C/D)
3. Histograma da entropia normalizada, separando acertos de erros — mostra
   visualmente se o sinal existe
4. Matriz de confusão do juiz automático × anotação humana

---

## Fase 5 — Escrita (semanas 10–11)

### Semana 10 · 10–16/nov · **Método e Resultados**

O Capítulo 3 é reescrito a partir de `docs/02_ESCOPO_E_DESENHO_EXPERIMENTAL.md`.
O Capítulo 4 é escrito a partir dos números da semana 9 — pela primeira vez com
resultados de verdade, não com verbos no futuro.

| # | Tarefa |
|---|---|
| 10.1 | Cap. 3 completo: braços, corpus, golden dataset, métricas, estatística, hardware |
| 10.2 | Cap. 4: resultados com tabelas e as 4 figuras |
| 10.3 | Discussão: o que o resultado significa, o que **não** significa |
| 10.4 | Limitações e ameaças à validade |

**Sobre 10.3 e 10.4:** discutir o que o resultado *não* prova é o que separa nota
7 de nota 9 no critério 1.6 ("análise crítica e discussão aprofundada"). Se o
ganho for pequeno, diga que foi pequeno e investigue por quê. Um resultado nulo
bem analisado é ciência; um resultado positivo mal analisado é propaganda — e a
banca sabe distinguir.

### Semana 11 · 17–23/nov · **Correções da auditoria e fechamento**

| # | Tarefa |
|---|---|
| 11.1 | Aplicar TODAS as correções de `docs/01_AUDITORIA_TECNICA.md` |
| 11.2 | Conferir uma a uma: cada citação tem referência, cada referência é citada |
| 11.3 | Reescrever resumo e *abstract* refletindo o trabalho que de fato foi feito |
| 11.4 | Introdução: incluir pergunta de pesquisa, objetivos e hipóteses |
| 11.5 | Considerações finais + agenda futura (grafo de normativos) |
| 11.6 | Revisão de formatação ABNT ponta a ponta |
| 11.7 | Enviar ao orientador com **no mínimo 7 dias** de antecedência |

### Semana 12 · 24–30/nov · **Folga**

Reservada para o que der errado — e algo vai. Se nada der, use para ensaiar a
apresentação em voz alta, cronometrada, três vezes. O formulário da banca tem
dois critérios dedicados a isso (**2.3 postura e comunicação**, **2.4 tempo de
apresentação**), e são os mais baratos de conquistar.

---

## Caminho crítico

```
Hardware validado (S1)
   └─> Corpus indexado (S2)
          └─> Golden dataset (S4-S5)  ← ITEM MAIS LONGO E MENOS COMPRIMÍVEL
                 └─> Piloto e calibração (S7)
                        └─> Experimento (S8)
                               └─> Análise (S9)
                                      └─> Escrita (S10-S11)
```

**O golden dataset é o gargalo.** Ele não paraleliza, não acelera, e tudo depois
dele espera por ele. Se atrasar uma semana, tudo atrasa uma semana.

Duas coisas podem correr em paralelo com ele, e devem:
- a implementação do pipeline (semana 6 antecipada para as semanas 4–5, se sobrar
  energia);
- as correções textuais da auditoria (item por item, meia hora por vez, em
  qualquer buraco de agenda).

---

## Se o cronograma escorregar

Corte nesta ordem, do menos doloroso ao mais:

1. **Braço B0** (LLM puro). Interessante, não essencial. B1 já serve de piso.
2. **Métricas RAGAS**. A métrica primária não depende delas. Vira agenda futura.
3. **Estrato B** (multi-hop). Reduza de 30 para 15 itens.
4. **Reduza o corpus** de 9 para 6 documentos.

**Nunca corte:**
- os estratos **C e D** — sem eles não há o que o portão detecte, e o trabalho
  perde a tese;
- a **validação do juiz** — se as métricas RAGAS ficarem;
- a **separação validação/teste** — cortá-la invalida tudo que vem depois.

---

## Diário de bordo

Um arquivo, `docs/DIARIO.md`, uma entrada por sessão, quatro linhas:

```markdown
## 2026-09-12
- Fiz: cronometrei 20 gerações. Mediana 3,8 s, p95 6,2 s.
- Achei: com contexto de 4k, VRAM chega a 1,7 GB. Folga menor que a esperada.
- Decidi: manter 1,5B; NÃO tentar o 3B.
- Próximo: teste de implicação com 20 pares.
```

Custa três minutos por sessão e resolve dois problemas de uma vez: o critério
**3.2 (evolução do trabalho e qualidade das entregas)** do formulário do
orientador, e a pergunta "por que você decidiu isso?" na arguição — que você
responderá com data e número em vez de memória.
