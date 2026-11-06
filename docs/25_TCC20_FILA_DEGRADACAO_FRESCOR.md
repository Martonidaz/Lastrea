# 25 · TCC 20: todas as violações, a fila, a degradação graciosa e o frescor

**06/11/2026 (chat do Claude).** Os três pedidos do Daniel para o TCC 20 (06/11, 00h17, 00h28 e 00h40/00h48), o
estudo do que os clássicos e o estado da arte fazem em cada um, o que foi implementado (com teste antes) e o que
espera a análise do Daniel e o estudo 2. Ramo `tcc18-plataforma`.

## 1. Os pedidos

| # | O pedido (nas palavras do Daniel, resumidas) | O problema por trás |
|---|---|---|
| 1 | Num domínio de software, uma pergunta com dois problemas (o banco vazio e o proxy reverso): a plataforma barra pelo banco e só na pergunta seguinte mostra o proxy; seria mais útil mostrar os dois, com a sugestão de cada um, ou perguntar qual resolver primeiro | o portão da entrega para no primeiro erro (*fail-fast*) |
| 2 | As fontes são arquivos fixos; com a Lastrea na internet, a base deveria se atualizar sozinha, por API ou webhook, com as observações devidas | o frescor dos dados |
| 3 | A banca usa a Lastrea ao vivo na defesa; se demorar, uma fila em que as perguntas mais leves têm prioridade, pensando em alta disponibilidade (num computador só: degradação graciosa) | o escalonamento num servidor único e lento |

## 2. O que os clássicos e o estado da arte fazem

### 2.1 Todas as violações (pedido 1)

- **Os testes de dados já relatam tudo.** O Deequ (Schelter et al., 2018) e o Great Expectations calculam todas as
  restrições de um lote e devolvem o resultado de cada uma; a ação (descartar, falhar) é separada do relatório. As
  nove verificações das camadas da Lastrea já seguiam isso (`plataforma/portoes/dados.py`: cada uma em `tentar`, e as
  que dependem de outra que falhou viram "não pôde ser lida").
- **Só a validação da entrega parava no primeiro.** O `base.validar` congelado devolve a primeira regra violada
  (V1 → V2 → V3). É a decisão que o experimento mediu, e não pode mudar.
- **A dependência decide a ordem de correção**, como na análise de causa raiz pela linhagem: começa-se pela origem.

### 2.2 A fila (pedido 3)

| Ideia | Origem | O que diz | Na Lastrea |
|---|---|---|---|
| Lei de Little, *L* = λ*W* | Little (1961) | o número médio na fila é a taxa de chegada vezes a espera média; com a chegada acima da capacidade, a espera cresce sem limite | a recusa antecipada (o limite da fila) |
| A mais curta primeiro (SRPT/SJF) | Schrage (1968) | servir antes a de menor tempo restante minimiza o tempo médio no sistema | a chave da fila pelo custo estimado |
| Envelhecimento | Silberschatz, Galvin e Gagne (2018) | a prioridade por tamanho deixa a longa esperando para sempre (inanição); quem espera ganha prioridade | `chave = custo + ALFA × chegada` |
| Escalonamento por iteração | Yu et al. (2022), o Orca | em GPU, o servidor junta pedidos em lotes a cada *token*, e um pedido curto não espera o longo terminar | não se aplica: na CPU, o Ollama gera uma resposta por vez |
| Preempção e fila multinível | Wu et al. (2026), o FastServe | a fila inicial é escolhida pelo tamanho da entrada, e o pedido desce de fila a cada fatia de tempo | a estimativa pelo tamanho da entrada (o contexto) |
| Aprender a ordem | Fu et al. (2024) | não é preciso prever a duração, só a ordem; com a ordem prevista, a mais curta primeiro reduz a latência | o custo estimado só precisa ordenar bem |
| Descarte de carga e degradação | Beyer et al. (2016), o livro de SRE do Google | recusar cedo é melhor que deixar tudo lento; com sobrecarga, servir uma resposta pior e mais barata, dizendo isso | os três degraus (seção 3) |

**Alta disponibilidade, num computador só, não existe** no sentido estrito: ela pede redundância (outra máquina que
assuma). O que dá para garantir é a **degradação graciosa**: o serviço piora de forma controlada e transparente, em
vez de cair. No texto, o termo é esse.

### 2.3 O frescor (pedido 2)

- **Frescor e idade** de uma cópia local de uma fonte que muda são as medidas de Cho e Garcia-Molina (2003), feitas
  para *crawlers*: a cópia está fresca se é igual à fonte, e a idade é há quanto tempo deixou de ser.
- **Puxar ou ser avisado.** O webhook (a fonte avisa quando muda) é o ideal, mas as quatro fontes (Receita, FGC,
  Tesouro, B3) não oferecem. O padrão para fonte que não avisa é a consulta periódica com o **GET condicional** do
  HTTP (Fielding; Nottingham; Reschke, 2022, a RFC 9110, seção 13.1): manda-se o ETag e o Last-Modified da última
  resposta, e, se nada mudou, o site responde 304, sem o arquivo.
- **API onde houver**: a meta Selic vem da API do Banco Central (R2, `dominio/corretora/selic/`).
- **A base avaliada não muda.** A de 11/10 é a do experimento; uma base que se atualiza sozinha é outra, a
  operacional, e cada resposta precisa dizer de qual base veio.

## 3. O que foi implementado (06/11, com teste antes; `test_sistema.py` igual nas 106)

| O quê | Onde | Teste |
|---|---|---|
| Todas as violações no relatório; a decisão continua a do `base.validar` | `plataforma/portoes/entrega/validacao.py` (`violacoes`) | `testes/test_violacoes.py` |
| A V3 "não conferida" quando depende da V1 ou da V2 | idem; `catalogo.json` (`validacao:nao_conferida`) | idem |
| O diagnóstico na ordem de correção (as que bloqueiam primeiro; nas camadas, da Landing para a Gold) | `plataforma/diagnostico` (`sugerir_violacoes`, `priorizar_verificacoes`); painel: "Todas as violações" | idem |
| A fila com prioridade: custo estimado pelo contexto (26,1 s + 0,0119 s por caractere; + 25,2 s se usa amostras), `ALFA = 0,1` | `plataforma/servico/fila.py`; `api/app.py` | `testes/test_fila.py` |
| A recusa antecipada, com a espera estimada | idem | idem |
| Degrau 1: com a espera estimada acima de 120 s, a variante com os dois portões responde só com a validação, e diz | `api/app.py` (`ESPERA_DEGRADAR`) | idem |
| Degrau 2: com o modelo fora do ar, as 106 perguntas saem da gravação do experimento, com o aviso | `api/app.py` (`pela_reserva`) | `test_fila.py` e `test_sistema.py` |
| Degrau 3: o disjuntor, 60 s sem tentar o modelo depois de uma falha | `api/app.py` (`DISJUNTOR`) | `test_fila.py` |
| O GET condicional na recaptura (o 304 conta como captura) | `plataforma/camadas/recaptura/recapturar.py` | `testes/test_recaptura.py` |
| O frescor de cada fonte no painel (`/admin/frescor`) e o aviso de mudança (`POST /admin/fontes/{fonte}/avisar`, com a chave da API: o webhook) | `plataforma/painel/rotas.py` | `test_fila.py` |
| A simulação da fila com os tempos medidos | `operacao/ferramentas/fila/simular.py` → `simulacao.json` | `test_fila.py` refaz e confere |

## 4. Os resultados

**Violações.** Nas 106 perguntas, a primeira violação do relatório é o motivo do `base.validar` (20 barradas), e
**nenhuma teve duas violações independentes**: com respostas curtas, o defeito típico é um só. O relatório completo
vale para domínios com mais regras, como o exemplo do Daniel.

**A fila** (`operacao/ferramentas/fila/simulacao.json`). O tempo de serviço com os dois portões tem média de 113 s e
desvio-padrão de 27 s (coeficiente de variação de 0,24); só com a validação, 88 s.

| Cenário | Medida | Chegada (FIFO) | Mais curta primeiro (estimada) | A da Lastrea (ALFA = 0,1) | Oráculo |
|---|---|---|---|---|---|
| A banca junta: 6 perguntas no mesmo minuto | espera média | 262 s | 253 s | 253 s | 236 s |
| | espera máxima | 735 s | 737 s | 717 s | 726 s |
| A banca junta, só com a validação | espera média | 198 s | 191 s | 191 s | 187 s |
| Sessão longa, ρ = 0,95 | espera média | 681 s | 621 s | 675 s | 533 s |
| | espera máxima | 4.391 s | 33.275 s | 4.473 s | 31.483 s |

Leitura: (1) a prioridade pela mais leve rende pouco (3% na banca junta; 10% com o oráculo), porque os tempos variam
pouco: o ganho da mais curta primeiro cresce com a variância do serviço; (2) sem envelhecimento, a sessão longa mostra
a inanição (uma consulta esperou 9 h); com ele, a espera máxima volta à da ordem de chegada; (3) o que mais reduz a
espera é servir mais barato: o degrau 1 (só a validação) corta a espera média da banca em 24%, com o risco medido de
0,390 contra 0,375. O valor da estimativa do custo está menos na ordem e mais em dizer a cada pessoa a espera e em
recusar cedo.

## 5. O que espera o Daniel e o estudo 2

- **A análise minuciosa do TCC 19 pelo Daniel** (06/11): as anotações entram no TCC 20, frase a frase.
- **O estudo 2** (o portão P em perguntas novas): os números entram quando a rodada única terminar (CLAUDE.md, item 8).
- **A defesa ao vivo:** expor a Lastrea na internet (HTTPS, um túnel, as contas da banca criadas pelo Daniel) e uma
  medida de verdade da fila com pessoas, que substitui a simulação; a refatoração do painel (o Daniel).
- **A base operacional:** publicar as unidades recapturadas depois da conferência (hoje elas só vão para a quarentena)
  e mostrar em cada resposta de qual base ela veio.

## 6. Referências novas (conferidas na fonte em 06/11)

- BEYER, B. et al. (ed.). *Site Reliability Engineering*: how Google runs production systems. Sebastopol: O'Reilly, 2016. Cap. 21 e 22.
- CHO, J.; GARCIA-MOLINA, H. Effective page refresh policies for Web crawlers. *ACM TODS*, v. 28, n. 4, p. 390-426, 2003. DOI 10.1145/958942.958945.
- FIELDING, R.; NOTTINGHAM, M.; RESCHKE, J. (ed.). *RFC 9110*: HTTP Semantics. IETF, 2022. DOI 10.17487/RFC9110.
- FU, Y. et al. Efficient LLM scheduling by learning to rank. *NeurIPS 37*, p. 59006-59029, 2024. DOI 10.52202/079017-1882.
- LITTLE, J. D. C. A proof for the queuing formula: L = λW. *Operations Research*, v. 9, n. 3, p. 383-387, 1961. DOI 10.1287/opre.9.3.383.
- SCHRAGE, L. A proof of the optimality of the shortest remaining processing time discipline. *Operations Research*, v. 16, n. 3, p. 687-690, 1968. DOI 10.1287/opre.16.3.687.
- SILBERSCHATZ, A.; GALVIN, P. B.; GAGNE, G. *Operating System Concepts*. 10. ed. Hoboken: Wiley, 2018.
- WU, B. et al. FastServe: iteration-level preemptive scheduling for large language model inference. *NSDI '26*, p. 57-74, 2026.
- YU, G.-I. et al. Orca: a distributed serving system for transformer-based generative models. *OSDI '22*, p. 521-538, 2022.
