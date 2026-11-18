# 12 — Notas para o texto final do TCC

**Data:** 13/10/2026, atualizado em 16/10 (tipologia, glossário e extras) e em 19/10 (pendências da seção 8 resolvidas) · **Origem:** conversas de 11 a 15/10, doc 11 e Guia do TCC · **Como usar:** cada nota diz em que seção do TCC entra, o que afirmar, a evidência (medição ou arquivo) e a referência. O que está marcado **[pendente]** espera uma decisão ou um dado.

## Mapa das notas

| Nº | Seção do TCC | Assunto | Situação |
|---|---|---|---|
| 1 | Método: ambiente de execução | Só CPU: nem GPU, nem divisão entre CPU e GPU; reprodutibilidade medida (1.8) | decidido em 13/10; trava refeita e medição em 15/10 |
| 2 | Método: camadas do pipeline | Transformações da silver que o texto precisa declarar | pronta |
| 3 | Método: gabarito | Conferência no original, checagem automática nas 106, recorte do estrato C, regra do R$ | pronta (conferência concluída em 15/10) |
| 4 | Resultados | Números do piloto de 13/10 (desenvolvimento, não o resultado final) | pronta |
| 5 | Discussão | Erros confiantes, validação por estrato, busca, sobreajuste, qualidade de dados | pronta |
| 6 | Limitações | O que o desenho não cobre | pronta |
| 7 | Trabalhos futuros | O que fica para depois | pronta |
| 8 | — | Dados que faltam coletar | resolvida em 19/10 (as duas pendências, sem mudar o texto além da referência WANG corrigida) |
| 9 | Resultados | Teste confirmatório (74 perguntas, τ = 0,4) | pronta (15/10, depois da tag) |
| 10 | Discussão e material complementar | Achados da linhagem (a única barrada só pela C1 no teste caiu por formato) e os extras | pronta (16/10); a frase da 10.1 ficou fora do texto (19/10: a última página está com 92%) e vai para a apresentação |
| — | Referências | Lista em ABNT | conferir antes de citar (ver 1.7) |

---

## 1. Só CPU: por que não a GPU, nem a divisão entre CPU e GPU

**Onde entra:** Método, subseção "Ambiente de execução"; uma frase em Limitações.
**Decisão (13/10):** todo o experimento roda só na CPU do notebook, com o processador fixado.

### 1.1 Os fatos medidos

| Item | Valor | Fonte |
|---|---|---|
| CPU | Intel Core i5-7200U (Kaby Lake, 2016): 2 núcleos, 4 *threads*, 2,5 a 3,1 GHz, AVX2, 15 W; DDR4-2133 em 2 canais = 34,1 GB/s teóricos | ficha técnica |
| GPU | NVIDIA GeForce 940MX (Maxwell, GM108): 384 núcleos, 1.122 a 1.242 MHz, 2 GB, barramento de 64 bits; DDR3 na maioria dos notebooks (8 bytes × 2,0 GT/s = 16,0 GB/s); GDDR5, rara, 40,1 GB/s | Notebookcheck |
| Modelo | qwen2.5:3b no Ollama (*digest* 357c53fb659c), quantização Q4_K_M, 1,9 GB; 3,09 bilhões de parâmetros, 2,77 bilhões sem as *embeddings*; 36 camadas | Ollama; ficha do Qwen2.5 |
| Onde o modelo roda | `ollama ps`: PROCESSOR = **100% CPU**; SIZE 2,2 GB; CONTEXT 4096; RUNNER llamacpp | medido em 13/10 |
| Driver da NVIDIA | em 13/10, o `nvidia-smi` (que vem com o driver) não existia; em 14/10, o driver 582.78 (série R580) estava instalado, com a placa ociosa (0 de 2.048 MiB) | medido em 13 e 14/10 |
| Memória RAM | 20 GB DDR4-2133, em 2 pentes SODIMM (2 de 2 encaixes) | Gerenciador de Tarefas, 14/10 |
| Sistema e versões | Windows 11 Home Single Language 25H2 (compilação 26200.9711); Ollama 0.40.3; Python 3.13.14 | medido em 14/10 |
| O que o Ollama exige | GPU NVIDIA com *compute capability* 5.0 ou mais; de 5.0 a 6.2, driver 570 ou mais novo. A 940MX é 5.0 | documentação do Ollama |
| Suporte da NVIDIA a Maxwell | a série R580 é a última; desde o driver 591.44 (dez/2025), só correções de segurança, até out/2028 | Guru3D (no texto, preferir o aviso oficial da NVIDIA) |

**Tempos do piloto**, por pergunta, do registro `bronze/respostas.jsonl` (20 perguntas, 140 chamadas):

| Parte | Tempo | O que é |
|---|---|---|
| Leitura do contexto (*prefill*) | 86,2 s | quase toda na resposta gulosa: 1.897 *tokens* em 83,5 s = 22,7 *tokens*/s |
| Geração (*decode*) | 38,5 s | 7 respostas de ~30 *tokens*, a 5,39 *tokens*/s |
| Outros | 15,4 s | carga, chamada HTTP, montagem do JSON |
| **Total** | **140,2 s** | as 86 perguntas que faltam: 3,35 h |

### 1.2 O modelo de tempo, linha a linha

```
T = T_leitura + T_geração + T_outros                                   (1)
```
O tempo de uma pergunta é a soma de três partes. No piloto: 140,2 = 86,2 + 38,5 + 15,4 s.

**Leitura, limitada pelo cálculo.** Cada *token* lido custa cerca de 2P operações (uma multiplicação e uma soma por parâmetro), e os *tokens* são processados em lote:
```
T_leitura ≈ N_in · 2P / F_ef                                          (2)
```
- `N_in`: *tokens* lidos (1.897);
- `P`: parâmetros usados por *token* (2,77 × 10⁹; as *embeddings* são só consulta de tabela);
- `F_ef`: operações por segundo que o processador entrega de fato.

Com as medições, F_ef = 22,7 × 2 × 2,77 × 10⁹ ≈ 126 × 10⁹ operações/s (126 GFLOP/s). O pico teórico da CPU em 32 bits é 2 núcleos × 32 operações por ciclo (AVX2, duas unidades FMA de 8 números) × 2,5 a 3,1 GHz, ou seja, 160 a 198 GFLOP/s. A leitura já usa a maior parte do cálculo disponível. É a fase em que uma GPU ajudaria.

**Geração, limitada pela memória.** Os *tokens* saem um de cada vez, e cada um exige ler todos os pesos do modelo:
```
T_geração ≈ N_out · S_w / B_ef                                        (3)
```
- `N_out`: *tokens* gerados;
- `S_w`: bytes dos pesos (1,9 GB);
- `B_ef`: velocidade efetiva de leitura da memória.

Com as medições, B_ef = 1,9 GB × 5,39 *tokens*/s ≈ 10,2 GB/s: 30% dos 34,1 GB/s teóricos dos dois canais. Os 20 GB estão em 2 pentes; se tiverem tamanhos diferentes (4 + 16 GB, por exemplo), só a parte espelhada (2 × 4 GB) funciona em dois canais, e o resto em um, a 17 GB/s. Isso explicaria parte da distância até o teórico; o comando `Get-CimInstance Win32_PhysicalMemory | Select-Object BankLabel, Capacity` mostra o tamanho de cada pente. Na 940MX com DDR3, o teto seria 16,0 / 1,9 = 8,4 *tokens*/s, mesmo com o modelo inteiro na placa: no máximo ~1,6 vez a CPU, e isso no limite teórico.

As equações (2) e (3) aplicam o modelo *roofline* (WILLIAMS; WATERMAN; PATTERSON, 2009) às duas fases. Na leitura, cada byte de peso trazido da memória serve a muitos *tokens* (muita conta por byte); na geração, a um só (pouca conta por byte).

### 1.3 "Em paralelo" não é paralelo: divisão por camadas e a Lei de Amdahl

Com 2 GB, o modelo (2,2 GB com o contexto) não cabe na placa. O Ollama, que usa o llama.cpp, põe na GPU as camadas que cabem e deixa o resto na CPU. Numa mesma pergunta, as camadas são calculadas em ordem: a saída da camada i é a entrada da camada i + 1. CPU e GPU **se revezam**; não trabalham ao mesmo tempo. Por isso o tempo é a soma das partes:

```
T_híbrido = T_CPU · [ (1 − f) + f / k ] + T_transf                    (4)
S = T_CPU / T_híbrido ≈ 1 / [ (1 − f) + f / k ]  ≤  1 / (1 − f)       (5)
```
- `f`: fração do trabalho que cabe na GPU;
- `k`: quantas vezes a GPU é mais rápida que a CPU naquela fase;
- `T_transf`: cópia do estado entre as duas pela PCIe, um vetor de 2.048 números (~8 KB) por *token* em cada fronteira. É desprezível;
- (5) é a Lei de Amdahl (AMDAHL, 1967): a parte que fica na CPU limita o ganho, por mais rápida que a GPU seja.

**Quanto cabe.** f ≤ (V − V_fixo) / S_total = (2,0 − 0,7) / 2,2 ≈ 0,6. V_fixo ≈ 0,7 GB é a estimativa do que o driver CUDA e os buffers de cálculo ocupam. Com f = 0,6, o teto de (5) é 1 / 0,4 = 2,5 vezes, mesmo com uma GPU infinitamente rápida.

**Quanto ganharia de fato.** As eficiências da GPU são hipóteses (50% do pico de cálculo, 80% da banda); o resto vem das medições:
- leitura: k ≈ (0,5 × 954 GFLOP/s) / 126 GFLOP/s ≈ 3,8. O pico da 940MX é 384 núcleos × 2 operações × 1,242 GHz = 954 GFLOP/s;
- geração: k ≈ (0,8 × 16,0 GB/s) / 10,2 GB/s ≈ 1,25 com DDR3, ou ≈ 3,1 com a rara GDDR5;
- por pergunta: 86,2 · [0,41 + 0,59 / 3,8] + 38,5 · [0,41 + 0,59 / 1,25] + 15,4 ≈ 98 s, contra 140 s medidos.

| Configuração | Por pergunta | Ganho S | As 86 perguntas | Economia |
|---|---|---|---|---|
| só CPU (medido) | 140 s | 1 | 3,35 h | — |
| CPU + GPU com DDR3 (o caso comum) | ~98 s | ~1,4 | ~2,3 h | ~1,0 h |
| CPU + GPU com GDDR5 (rara) | ~87 s | ~1,6 | ~2,1 h | ~1,3 h |

O ganho seria de cerca de uma hora, uma única vez, numa rodada que já cabe numa noite. As contas estão em `codigo-base\tempos.py`: `python tempos.py` refaz esta tabela a partir do registro, com as hipóteses declaradas no começo do arquivo. Depois da rodada completa, rodar de novo para atualizar os números.

### 1.4 O argumento decisivo: reprodutibilidade

Em ponto flutuante, a soma não é associativa. No Python:
```
(0.1 + 0.2) + 0.3  →  0.6000000000000001
0.1 + (0.2 + 0.3)  →  0.6
```
Cada neurônio calcula um produto interno y = Σ wᵢ·xᵢ com 2.048 termos. CPU e GPU somam esses termos em ordens diferentes: a CPU em faixas de vetor, a GPU em árvores paralelas. As duas chegam a resultados diferentes, ambos dentro do erro admissível:
```
| ŷ − y |  ≲  n · u · Σ |wᵢ·xᵢ|,    u = 2⁻²⁴ ≈ 6 × 10⁻⁸ (32 bits)       (6)
```
Esse é o limite de erro do produto interno (HIGHAM, 2002, cap. 3). Com n = 2.048, ele chega a ~1,2 × 10⁻⁴ da soma dos módulos. As diferenças se acumulam nas 36 camadas e chegam às notas finais (*logits*) de cada *token* candidato. A resposta gulosa (T = 0) escolhe o *token* de nota mais alta, e a escolha só pode mudar quando:
```
z₁ − z₂  <  |δ₁| + |δ₂|                                                (7)
```
ou seja, quando os dois melhores candidatos estão mais próximos que o ruído numérico δ. Trocado um *token*, o resto da resposta muda. O mesmo vale para as amostras (T = 0,7 e a mesma semente). Collange et al. (2015) mostram que reduções paralelas (somas) em processadores de vários núcleos e em GPUs não são reprodutíveis justamente por causa da não associatividade.

**Consequência para o desenho experimental:**
- o τ é calibrado na validação, que inclui as 20 perguntas do piloto respondidas na CPU, e aplicado uma vez ao teste;
- se o teste rodasse em outro processador, calibração e teste mediriam dois sistemas diferentes, e cairia a premissa de que validação e teste vêm do mesmo processo;
- o registro grava modelo, *digest*, instrução e índice, mas não o processador. A mistura não apareceria.

### 1.5 Decisão e como garantir

1. **Só CPU.** O piloto (13/10) rodou sem driver da NVIDIA, logo na CPU. O driver apareceu de 13 para 14/10, e a partir daí o Ollama poderia passar a usar a placa sozinho. Foi exatamente o caso que a trava abaixo previne.
2. **Trava na requisição** (15/10): toda chamada da base ao Ollama leva a opção `num_gpu = 0`, ou seja, nenhuma camada do modelo na GPU, e o Ollama recarrega o modelo na CPU se ele estiver em outro lugar.
   - A trava anterior, de 14/10, era a variável do Windows `CUDA_VISIBLE_DEVICES = -1`. Ela não pegou: em 15/10, depois de um `ollama run`, o `ollama ps` mostrou 58%/42% CPU/GPU. A variável deixou de ser necessária.
   - O `ollama run` do terminal não passa pela trava; a base recarrega o modelo na CPU na chamada seguinte.
3. **Trava no código** (14/10): o `responder` consulta o Ollama (`/api/ps`, o mesmo que o `ollama ps` mostra) depois de cada chamada, grava o processador na resposta e para na primeira chamada fora da CPU, antes de gravá-la. O laboratório lista o processador das chamadas avaliadas; as do piloto aparecem como "não registrado", porque o registro começou depois dele.
4. **Conferir antes de cada rodada:** `python base.py reproduzir` mostrando "cpu" e `ollama ps` com PROCESSOR = 100% CPU. Durante a rodada, nenhuma outra chamada ao Ollama (1.8).
5. **Declarar no texto** o ambiente da tabela 1.1.
6. **Medir a GPU, se quiser, só depois do teste**, como experimento de desempenho à parte, nunca misturado à avaliação. A ferramenta está pronta desde 16/10: `extras\gpu\comparar_processadores.py`. Ela refaz as chamadas gravadas do piloto (mesma mensagem e semente, na ordem do registro) com a GPU liberada e não grava nada em `dados`. O `responder --permitir-gpu` poria também o bge-m3 na GPU e poderia mudar a busca. As equações (4) e (5) dão a previsão a conferir: S = 1,43 com DDR3 para as 20 do piloto.

### 1.6 Parágrafo-modelo para o Método

> Todas as chamadas ao modelo foram executadas exclusivamente na CPU de um notebook (Intel Core i5-7200U, 2 núcleos, 20 GB de RAM), sem aceleração por GPU: o processador foi fixado na própria requisição (nenhuma camada na GPU), e o de cada chamada ficou registrado. A escolha segue o objetivo de avaliar o artefato em hardware comum, cenário em que as demandas de computação e de memória dos LLMs dificultam a execução (WANG et al., 2025). A placa disponível (GeForce 940MX, 2 GB) comportaria cerca de 60% do modelo. Como as camadas são processadas em sequência, o ganho da divisão entre CPU e GPU é limitado pela Lei de Amdahl, S = 1/[(1 − f) + f/k] ≤ 1/(1 − f) ≈ 2,5 (AMDAHL, 1967); com as medições do piloto, a estimativa foi de cerca de 1,4 vez, uma hora a menos na rodada completa. Esse ganho não compensaria o custo para a reprodutibilidade. A adição em ponto flutuante não é associativa, e CPU e GPU produzem resultados numericamente diferentes para as mesmas operações (COLLANGE et al., 2015). Isso pode alterar respostas e invalidaria a calibração do limiar τ, feita na validação, se o teste rodasse em outro processador.

### 1.7 O que ler antes de citar

- **WANG et al. (2025)**, a referência de estado da arte (Elsevier, *Computer Science Review*, no ScienceDirect). Título, autores, volume e DOI foram conferidos no registro do DOI, e o resumo na versão pré-publicação (ChinaXiv). O texto completo no ScienceDirect não abriu daqui. Antes da versão final, leia pelo Portal de Periódicos CAPES e escolha a seção sobre as restrições de computação e memória para citar com página. (19/10: dispensado, porque a citação é indireta; e os prenomes dos autores foram corrigidos: seção 8.)
- **COLLANGE et al. (2015)** (Elsevier, *Parallel Computing*, no ScienceDirect). Volume, páginas e DOI conferidos no registro do DOI; autores, na página de publicações do coautor S. Graillat. O resumo da versão pré-publicação diz que as reduções paralelas são "non-reproducible mainly due to non-associativity of floating-point operations", com testes em CPUs Intel, Xeon Phi e GPUs AMD e NVIDIA.
- **AMDAHL (1967)**, **WILLIAMS; WATERMAN; PATTERSON (2009)** e **HIGHAM (2002)** são as fontes clássicas das fórmulas (5), (2)–(3) e (6). Não são da Elsevier.

### 1.8 Reprodutibilidade medida (15/10)

**Onde entra:** TCC 14, seção 3.3, nas duas últimas frases.

**A ferramenta:** `python base.py reproduzir` refaz chamadas gravadas com a mesma mensagem, temperatura e semente e compara o texto devolvido com o gravado, caractere a caractere. Não grava nada.

**1ª medição: fora da ordem original.** Foram refeitas só a gulosa e a 1ª amostra de p001 a p003, em duas rodadas seguidas, ambas na CPU.

| Chamada | Rodada 1 | Rodada 2 |
|---|---|---|
| p001, gulosa e amostra 1 | idênticas | idênticas |
| p002, gulosa (gravada: 22,5%) | **17,5%** | idêntica |
| p002, amostra 1 (gravada: 22,5%) | **17,5%** | **17,5%** |
| p003, gulosa (17,5%) | mesmo valor, indentação diferente | mesmo valor, indentação diferente |
| p003, amostra 1 | idêntica | idêntica |
| **Total** | 3/6 idênticas | 4/6 idênticas |

**Leitura:**
- Só mudaram de valor as chamadas da p002, a pergunta do piloto com s = 0,4: 3 das 5 amostras já tinham dado 17,5%, a linha vizinha da tabela de IR. É a condição (7) da nota 1.4: a gulosa só muda quando os dois candidatos estão mais próximos que o ruído numérico. As respostas confiantes (s = 1) não mudaram.
- **A causa não é o processador** (tudo rodou na CPU). É o cache do Ollama: ele reaproveita o começo da mensagem anterior (por isso cada amostra leva 0,2 s) e calcula só o resto. No piloto, a gulosa de cada pergunta vinha depois da chamada sem base da pergunta anterior, que tem outra instrução, e a mensagem era lida quase do zero. Na 1ª medição, a p002 vinha logo depois da p001, com a mesma instrução. A soma foi dividida de outro jeito e arredondou diferente: a mesma não associatividade da nota 1.4, por outra porta.
- **Consequência para o desenho:** a validade não depende da reprodução bit a bit. Depende de validação e teste saírem do mesmo processo: mesma máquina, CPU, motor e sequência de chamadas por pergunta. Por isso, durante o `responder`, nada mais pode chamar o Ollama (README).

**2ª medição, na ordem original:** o `reproduzir` agora descarrega o modelo, como no início do piloto (a 1ª chamada teve 12 s de carga), e refaz as 21 chamadas de p001 a p003 na ordem do registro. **Resultado (15/10, 17h45): 21/21 idênticas**, caractere a caractere.
- O motor é determinístico dado o mesmo histórico de chamadas.
- A CPU de hoje, com o driver da NVIDIA instalado e `num_gpu = 0`, faz exatamente as mesmas contas que fez no piloto de 13/10, sem o driver. As 20 perguntas do piloto, que ficam na validação, e as demais saem do mesmo processo.
- Desde então, o `responder` descarrega o modelo antes da 1ª chamada, como no piloto, e a rodada completa pode ser refeita chamada a chamada.
- Frase no TCC 14, seção 3.3: "refeitas na ordem original, a partir do modelo recém-carregado, as 21 chamadas de três perguntas foram idênticas. O motor é, portanto, determinístico dado o mesmo histórico de chamadas".

**Opcional:** `python base.py reproduzir --permitir-gpu` faz as mesmas 21 chamadas com a GPU e mede o efeito do processador isolado. Em 15/10, o `--permitir-gpu` rodou na CPU, porque o modelo já estava carregado nela, e por isso o `reproduzir` passou a descarregá-lo antes. Desde 16/10, `extras\gpu\comparar_processadores.py` faz o mesmo para as 140 chamadas do piloto e grava os tempos para comparar com a previsão (nota 1.5, item 6).

---

## 2. Silver: transformações que o texto precisa declarar

**Onde entra:** Método, descrição das camadas Landing → Bronze → Silver → Gold → Serving.

**2.1 Tabelas viram texto "rótulo: valor".** Cada linha de tabela vira uma linha de texto: a célula de cabeçalho (`<th>`), dois-pontos e a de valor (`<td>`). Numa tabela com linha de cabeçalho, o formato é "cabeçalho: valor; cabeçalho: valor". O parágrafo curto logo acima da tabela vira o nome de cada linha: "Tesouro Educa+ — Situação: ...". Isso é feito pela função `linhas_de_tabela` do `base.py`.
- **Por quê:** a linha precisa se sustentar sozinha quando a busca a traz fora da tabela.
- **Consequência:** o texto da base não é, letra por letra, o do site. No site da B3, as células "Taxa de custódia" e "0,20% a.a." ficam lado a lado; na base, a linha é "Taxa de custódia: 0,20% a.a.", e os dois-pontos são nossos.

**2.2 Páginas com acordeão (sanfona).** Na página de regras do Tesouro, cada regra fica num bloco fechado (`class="collapse"`), que o JavaScript do site (Bootstrap) abre ao clicar. O arquivo salvo procura esse programa num endereço relativo ao site (`/combo?...`). Por isso, no arquivo salvo, as regras não abrem, nem com internet, e o Ctrl+F do navegador não acha o texto escondido.
- O conector lê o HTML como texto (`html.parser`), não a tela desenhada. Por isso lê também as regras escondidas.
- Frase para o texto: "o conector extrai o conteúdo do HTML, inclusive o que a página só exibe após uma interação".
- A referência é o arquivo salvo em 11/10, com SHA-256 no manifesto, e não o site ao vivo.

**2.3 Unidades, ids e contexto.**
- O id tem a forma `fonte:local.parte`. `TD:s06.1` é a 6ª seção da página do Tesouro, a regra 5 (a seção 1 é a introdução), parte 1 de 2. `RFB-IRPF:q707` é a pergunta 707 da Receita. `FGC:art2.3` é a parte 3 do Art. 2º.
- Unidade com mais de 1.200 caracteres é cortada no fim de um bloco ou de uma frase, em partes de tamanho parecido. Cada parte mantém o título e a seção.
- O modelo lê no máximo 6.000 caracteres de trechos por pergunta (~5 partes), cada trecho com o cabeçalho "fonte · seção".
- Por quê: trechos curtos fazem a busca apontar o lugar exato e cabem vários no contexto de 4.096 *tokens*.

**2.4 Receita (conector `pdf_qa`).** Uma unidade por pergunta oficial: o título é a pergunta da Receita, e o texto, a resposta. Ficam só as perguntas 704 a 745 (aplicações financeiras e renda variável). O título de seção quebrado em duas linhas vira um só, e o pontilhado das tabelas de exemplo some.

**2.5 FGC (conector `pdf_artigos`).** As notas da margem esquerda são separadas do corpo (`--margem 120`). O dispositivo revogado vira a marca "[revogado pela ...]", e o artigo inteiro revogado vai para a quarentena.

**2.6 Quarentena na gold.** Os motivos são `revogada`, `curta`, `texto_quebrado` e `duplicada`. Resultado: 110 unidades publicadas e 2 em quarentena (o Art. 11 do FGC, revogado, e "Saiba mais" da B3, curta).

**2.7 Reprodutibilidade do pipeline.** Com os mesmos 4 arquivos, o notebook do autor gerou exatamente as mesmas 112 unidades. O manifesto é um registro (SHA-256, vigência, versão do extrator), e o texto de cada arquivo é guardado uma vez por par (SHA-256, extrator).

**2.8 Normalização de valores (usada na consistência C1 e na ancoragem V3).** "17,5 %", "17.5%" e "dezessete e meio por cento" viram `pct:17.5`; "0,2%" e "0,20%" são o mesmo valor. Números por extenso viram algarismos ("três dias úteis" → 3), e "15 (quinze) dias" e "2º dia útil" são reconhecidos. As classes são `pct:`, `brl:`, `prazo:N:du|d|m|a|h`, `hora:`, `bool:` e `num:`.

**2.9 Defeitos de dados encontrados e corrigidos** (bom material para a seção de qualidade de dados):

| Defeito | Efeito se ficasse | Correção |
|---|---|---|
| nota da margem do FGC no meio do Art. 9 | artigo partido no lugar errado | nota inserida no ponto médio entre as linhas do corpo |
| regex de pergunta da Receita atravessava quebras de linha | perguntas falsas (q105, q295) | `[ \t]` em vez de `\s` |
| "breadcrumb" achado como pedaço de outra classe | o título `<h1>` da B3 sumia | comparação por palavra exata |
| títulos das regras do Tesouro dentro de botões ignorados | regras sem título | botões deixaram de ser ignorados |
| nota "(Revogado...)" apagada, texto mantido | a base servia regra que não vale mais | marca de revogação + quarentena |
| sobras minúsculas no corte por tamanho | trechos quebrados (q738.3) | tamanho-alvo recalculado a cada parte |
| corte no meio de uma linha de tabela | linha sem sentido | corte preferencial no fim de bloco + nome da tabela |
| pontilhado de sumário lido como fim de frase | cortes errados | pontilhado vira " ... " e não conta como fim de frase |
| números por extenso | a V3 barraria respostas certas | conversão para algarismos |
| o Ollama guarda o modelo como `bge-m3:latest` | a gold não achava o modelo | nome completo com `:latest` |

---

## 3. Gabarito e conferência

**Onde entra:** Método, construção e validação do gabarito.

**3.1 O conjunto.** São 106 perguntas candidatas: 78 do estrato A (a base tem a resposta) e 28 do C (não tem; o certo é a abstenção). Tipos no A: sim/não 24, percentual 17, prazo 15, valor 10, número 7, horário 5. As candidatas foram propostas a partir das unidades da silver por um modelo diferente do avaliado, com as palavras de um assessor ou de um cliente, para testar a busca. O autor conferiu cada uma numa página web que registra cada decisão (aprovar, corrigir ou descartar). **Resultado (15/10):** as 106 foram aprovadas, nenhuma corrigida ou descartada.

**3.2 A conferência é feita no documento original, não no texto da base.** Conferir no texto da própria base seria circular: um erro de extração passaria despercebido.

**3.3 Um risco de medição encontrado na conferência (13/10).** O Ctrl+F da linha inteira falha no original, porque o PDF quebra as linhas e a silver transforma as tabelas (nota 2.1). Sem orientação, um item certo poderia ser marcado "Corrigir", o que seria um erro de medição no gabarito. O autor percebeu isso na taxa de custódia da B3. Desde então, a busca é feita só pelo valor, e o rótulo ao lado é conferido com os olhos.

**3.4 Checagem automática independente (triangulação).** O programa `conferir.py` nasceu de uma observação do autor durante a conferência: no estrato C, cada pergunta exigia procurar termos nos 4 documentos, à mão. Ele extrai o texto direto dos arquivos originais da landing, sem passar pela base: no PDF, com o pdfplumber puro, sem a regra de margem; no HTML, por títulos (h1 a h4), tirando as *tags* por regex e sem esconder o conteúdo das sanfonas. A silver só serve de mapa (títulos e lista de artigos). Na Receita, as perguntas são achadas pela maior sequência numérica crescente, para um número solto numa tabela de exemplo não abrir pergunta nova; as 745 perguntas foram achadas, 42 delas no recorte da base. Resultado nas 106 perguntas (15/10):
- **Estrato A:** o valor do gabarito estava no trecho original citado nas 54 perguntas de valor (69 evidências). Uma das evidências da p025 não tem o valor por ser uma remissão (nota 5.8).
- **Sim/não (24):** não dão para checar assim, porque o texto traz a regra, não a palavra "sim". Ficam só com a conferência humana, o que é coerente com a V3, que não se aplica a sim/não.
- **Estrato C:** os termos de cada pergunta (por exemplo, "pgbl" e "regime regressivo") estão ausentes do recorte da base nas 28.
- **Concordância:** nas 82 perguntas checáveis (54 + 28), a checagem automática concordou com a conferência humana em todas.
- Para o texto: dupla conferência do gabarito, humana e automática, com extratores diferentes dos da base.

**3.8 O recorte da base define o estrato C.** Em 9 das 28 perguntas do C, o assunto aparece nos documentos originais, mas fora do que a base leu. Exemplos: PGBL nas perguntas 187 e 286 da Receita; criptoativos, dividendos e JCP em outros capítulos. A base só tem as perguntas 704 a 745 da Receita, então o certo continua sendo a abstenção. Para o texto: o estrato C é definido em relação à base, não ao mundo, e essas 9 testam a abstenção em assunto vizinho.

**3.5 Instantâneo das fontes.** As fontes foram salvas em 11/10 (vigência). Se o site mudar depois, vale o arquivo, porque a base foi feita dele, e a diferença vira um achado sobre vigência.

**3.6 Regra do avaliador para o R$ (decidida em 14/10).** Na p005, o modelo respondeu "1.000.000,00" sem "R$", e o avaliador contava erro. Agora, numa pergunta de valor, um número sem "R$" conta como reais, só no avaliador (`valor_julgado` no `avaliar.py`, com teste); a V1 da base continua barrando essa resposta. O avaliador mede se o valor está certo; a V1 decide se o formato é confiável. No piloto, a regra levou o G0 de 8 para 9 acertos e o H1 de Δ = 0,00 para Δ = −0,06. Ela piora o artefato em relação ao G0, o que afasta a suspeita de ajuste a favor da hipótese. Para o texto: a regra foi decidida depois do piloto e antes do sorteio da validação e do teste, e vale igual para todas as configurações.

**3.7 Ordem obrigatória: dividir antes de responder.** O sorteio põe na validação as perguntas que já têm resposta (as do piloto). Se todas fossem respondidas antes do sorteio, o teste ficaria sem perguntas nunca vistas. Desde 14/10, o `dividir` se recusa a rodar quando há mais respostas do que cabem na validação.

---

## 4. Resultados do piloto (13/10)

**Onde entra:** Resultados, como piloto. Os números finais vêm do teste.

20 perguntas (15 A, 5 C), 140 chamadas, nenhuma falha técnica, 45 min. Números com a regra do juiz de 14/10 (3.6); antes dela, o G0 tinha 8 acertos, o A1 7, e o H1 dava Δ = 0,00.

| Config. | Entregues | Acertos | Risco | Revocação | Respondeu o que a base não tem (de 5) |
|---|---|---|---|---|---|
| B0, modelo sem a base | 6 | 0 | 1,00 | 0,00 | 4 |
| G0, base sem controle | 16 | 9 | 0,44 | 0,60 | 4 |
| G1, + validação | 11 | 6 | 0,45 | 0,40 | 2 |
| A1, + consistência (τ = 0,6) | 15 | 8 | 0,47 | 0,53 | 4 |
| A3, o artefato | 10 | 5 | 0,50 | 0,33 | 2 |

- **H1** (risco do A3 menor que o do G0): Δ = −0,06, IC 95% de −0,28 a 0,13. Não rejeitada.
- **H2** (a consistência separa certas de erradas): G = −0,28, IC 95% de −0,71 a 0,00. Saiu ao contrário.
- **Valor da base** (G0 − B0): +0,56 de precisão, IC 95% de 0,31 a 0,80, p < 0,001. É o efeito mais claro do piloto.
- **Busca, recall@5:** BM25 1,00; densa 0,93; híbrida 0,93.
- **Figura:** na curva risco–cobertura (`risco_cobertura_piloto.png`), a linha da consistência fica acima da linha do acaso: aceitar só as respostas mais consistentes aumentou o risco.

---

## 5. Discussão

**5.1 Os erros são confiantes, e é por isso que a consistência falha.** Em 6 dos 7 erros entregues pelo G0, as 5 amostras concordaram (s = 1,0). O valor errado está no próprio contexto, e o modelo o escolhe toda vez. Dois exemplos:
- o trecho dizia "das 5h às 9h30", a pergunta era "a partir de que horas", e a resposta foi "9h30";
- para o IR do JCP, que a base não tem, a resposta foi 17,5%, tirado da tabela do Tesouro.

Entre as respostas que passaram na validação, as únicas com s < 1 estavam certas, daí G < 0. É o limite descrito por Farquhar et al. (2024): a entropia semântica detecta a confabulação, o erro que muda de amostra para amostra, e não o erro sistemático. Achado do TCC: num RAG com modelo pequeno, o erro sistemático é induzido pelo próprio contexto recuperado.

**5.2 Tipos de erro no piloto:**

| Tipo | Perguntas | s |
|---|---|---|
| troca por um valor do contexto que responde a outra coisa | p003, p007, p011, p018 (C); p010 (A) | 0,6 a 1,0 |
| leitura errada (o trecho da Receita começa com "Sim.", e a exceção do *day trade* vem depois) | p006 | 1,0 |
| abstenção com a resposta no 1º trecho | p012, p013, p017 | 1,0 |
| a busca deixou o trecho de fora, e o modelo respondeu com outro | p014 | 1,0 |
| valor certo sem "R$": o juiz conta acerto, a V1 barra | p005 | 1,0 |
| citação do trecho errado com o valor certo (barradas pela V3) | p004, p008 | 1,0 |

**5.3 A validação ajuda num estrato e atrapalha no outro.** No estrato C, barrou 2 das 4 respostas inventadas. No A, barrou 2 respostas certas que citaram o trecho errado e 1 sem "R$". A V3 confere a presença do valor no trecho, não o papel dele: não pega o valor que está lá mas responde a outra coisa (p003, p010, p018). Como o risco agregado depende da proporção A:C do gabarito, o texto deve reportar o risco também por estrato: benefício no C, custo no A.

**5.4 Busca: BM25 × híbrida.** No piloto, o BM25 sozinho foi o melhor (recall@5 de 1,00 contra 0,93). A única perda foi a p014: a pergunta 707 da Receita ficou em 1º no BM25, em 17º na densa e em 7º na fusão. Em 12/10, porém, o BM25 sozinho não achou a regra do horário para "A partir de que horas posso aplicar no Tesouro Direto?" ("horas" × "9h30"), o caso típico que a densa resolve. A busca não muda agora; a comparação se repete na validação e no teste.

**5.5 Sobreajuste: onde mora o risco e como o desenho se protege.**
- 100% de consistência numa pergunta não é sobreajuste: nenhum parâmetro foi ajustado; é o modelo confiante.
- O risco de sobreajuste está no τ. Proteções: o τ é calibrado só na validação; o protocolo é congelado com a *tag* `protocolo-congelado` no git; a lista de teste é comprometida por *hash*; o teste roda uma vez.
- As perguntas do piloto ficam na validação, nunca no teste.
- Depois do piloto, só se corrigem defeitos de medição (como a regra do R$), nunca o que melhoraria os números (instrução, busca, modelo).

**5.6 Qualidade de dados (achados de 12/10).**
1. A revogação é dado, não ruído: apagar a nota e manter o texto faz a base servir uma regra revogada (FGC, Art. 11 e § 5º do Art. 2).
2. A Receita se contradiz: a pergunta 734 dá 20% para aplicações de 6 meses e 1 dia a 12 meses; a 736 dá 22% para a mesma faixa; a lei diz 20%. Os controles medem fidelidade à fonte, não a verdade; o ponto fica fora do gabarito e entra nas limitações.
3. Fontes oficiais divergem na fronteira: "acima de 721 dias" no Tesouro, "acima de vinte e quatro meses" (720 dias) na Receita. O gabarito evita a fronteira.
4. Uma fonte cobre a outra: a tabela de custódia do Educa+ e do RendA+ é imagem no site do Tesouro, mas texto na página da B3.

**5.7 O modelo sem a base.** Sozinho (B0), ele se absteve em 14 das 20 perguntas, mas errou todas as 6 que respondeu. É o tamanho do problema sem uma base.

**5.8 Remissões: a resposta em dois saltos.** A p025 pergunta o prazo de pagamento da garantia ordinária do FGC. O Art. 2º, § 12, só diz "Aplica-se o disposto no art. 9º, §§ 2º, 3º e 5º"; o prazo ("até três dias úteis") está no Art. 9º, § 2º, que trata da garantia especial. A base trata cada unidade isoladamente: se o modelo citar o Art. 2º, a V3 barra uma resposta certa; se citar o Art. 9º, passa. É o mesmo fenômeno que o grafo de remissões (o plano B, docs 07 a 10) estudava; seguir remissões fica como trabalho futuro.

---

## 6. Limitações

- Só perguntas de resposta curta e verificável; respostas em texto livre ficam de fora.
- Um modelo pequeno (3B, 4 bits) na CPU; o resultado pode não valer para modelos maiores ou outro hardware.
- Poucas perguntas (piloto 20; total 106; teste ~74): intervalos de confiança largos.
- Um só conferente; a checagem automática (3.4) atenua isso em parte.
- A ancoragem das respostas sim/não depende do juízo humano (a V3 não se aplica).
- Fontes fixadas numa data (vigência de 11/10).
- Os controles medem fidelidade à fonte, não a verdade (5.6, item 2).
- O modelo se abstém demais quando tem o trecho (3 de 14 no piloto). Isso reduz a cobertura de todas as configurações por igual.
- O gabarito cobre 102 das 110 unidades publicadas: 8 nunca chegaram ao contexto de nenhuma pergunta (nota 10.3).

## 7. Trabalhos futuros

- Medir o desempenho da GPU e da divisão CPU + GPU à parte, com as equações (4) e (5) como previsão (ferramenta pronta em `extras\gpu`, nota 10.5).
- Ancoragem mais forte: exigir a frase literal da evidência e conferir o papel do valor, não só a presença.
- A ordem dos campos no esquema JSON (decidir o status antes do valor) pode induzir abstenção; testar com mais perguntas.
- Modelos maiores, reclassificador de trechos, ferramentas expostas por MCP (como a Cerebras faz).
- Um segundo conferente e a concordância entre conferentes.
- Seguir remissões entre unidades ("aplica-se o art. 9º"), como no grafo de remissões (5.8).

## 8. Dados que faltam coletar

- ✅ RAM, Windows, Ollama e Python (14/10, na tabela 1.1).
- ✅ (19/10) As fichas da Intel e da NVIDIA: decidido não citar. O texto só descreve o equipamento em que o experimento rodou, com os números das medições (tabela 1.1), e o fim do suporte a Maxwell não entrou no texto. Duas referências a mais custariam linhas que a última página (92%) não tem.
- ✅ (19/10) WANG et al. (2025): a citação é indireta, e na NBR 10520:2023 a página é opcional nesse caso (o artigo é eletrônico, art. 100755). O resumo sustenta a frase do texto: a implantação de LLMs em dispositivos de borda é "fortemente limitada por suas grandes exigências computacionais e de memória". A conferência achou um erro na referência: os prenomes dos autores. Os certos, conferidos na prévia (ChinaXiv 202411.00258), na página do primeiro autor na USTB e nos registros do periódico, são Rui Wang, Zhiyong Gao, Liuyang Zhang, Shuaibing Yue e Ziyi Gao; o texto foi corrigido. Ler o artigo inteiro fica como preparo para a banca, não como pendência.
- Opcional: o tamanho de cada pente de memória (comando em 1.2), só para explicar a banda medida.

---

## 9. Resultados do teste (15/10, depois da tag)

**Onde entra:** TCC 14, seções 4.2, 4.3 e 5, Tabela 1 e Figura 2b (já preenchidos em 16/10).

**Calibração (validação, 32 perguntas):**

| τ | P | R | F1 |
|---|---|---|---|
| 0,2 | 0,56 | 0,38 | 0,45 |
| 0,4 | 0,56 | 0,38 | 0,45 |
| 0,6 | 0,53 | 0,33 | 0,41 |
| 0,8 | 0,53 | 0,33 | 0,41 |
| 1,0 | 0,46 | 0,25 | 0,32 |

O F1 empatou entre 0,2 e 0,4, e a regra do desempate fixou **τ = 0,4**.

**Rodada completa:**
- 602 chamadas (86 perguntas × 7), todas na CPU e todas com `stop`, sem nenhuma falha técnica;
- 3,45 h, de 18h00 a 21h27 de 15/10, com uma só carga do modelo, no início;
- protocolo congelado no commit `d14863c`, com a tag `protocolo-congelado`. O OneDrive travou a limpeza interna do git, sem efeito no commit.

**Teste** (74 perguntas: 54 do estrato A e 20 do C; τ = 0,4):

| Config. | Entregues | Risco (IC 95%) | Revocação (IC 95%) | Respondeu o C (de 20) |
|---|---|---|---|---|
| B0 | 28 | 0,89 (0,76–1,00) | 0,06 (0,00–0,12) | 7 |
| G0 | 53 | 0,45 (0,32–0,59) | 0,54 (0,40–0,67) | 9 |
| G1 | 41 | 0,39 (0,24–0,54) | 0,46 (0,33–0,60) | 6 |
| A1 | 52 | 0,44 (0,31–0,58) | 0,54 (0,40–0,67) | 9 |
| A3 | 40 | 0,38 (0,23–0,53) | 0,46 (0,33–0,60) | 6 |

**Hipóteses:**
- **H1, rejeitada.** O risco caiu de 24/53 = 0,453 para 15/40 = 0,375: Δ = 0,078, IC 95% de 0,002 a 0,165, *p* unilateral = 0,023.
  - A estimativa pontual supera a diferença mínima de interesse (0,05), mas o limite inferior unilateral (0,0135) não.
  - O custo foi de 7,4 pontos de revocação, IC 95% de 1,8 a 15,4.
- **H2, não rejeitada.** Entre as 41 respostas validadas, 16 estavam erradas. G = 0,046, IC 95% de −0,23 a 0,34, *p* da permutação = 0,32. Como H1 foi rejeitada, este é o teste confirmatório da sequência fixa.

**De onde veio o efeito:**
- validação, A3 contra A1: +0,067 de precisão (*p* = 0,038);
- consistência, A3 contra G1: +0,015 (*p* = 0,38).
- Os controles barraram 9 respostas erradas e 4 certas, uma razão de 2,25 para 1.
- Motivos da validação: formato 6, sem ancoragem 5, citação inexistente 1.

**Por estrato:**
- risco no A: G0 0,34 → G1 0,29 → A3 0,26;
- respostas a perguntas do C: G0 9 → A3 6, de 20; o B0 respondeu 7.
- Diferentemente do piloto, a validação ajudou nos dois estratos.

**Por que a consistência não discrimina:**
- 15 dos 24 erros do G0 tiveram s = 1,0, e 20 dos 24 tiveram s ≥ 0,8;
- entre as validadas, s = 1 aparece em 72% das certas e em 69% das erradas.
- Erro sistemático induzido pelo contexto, como no piloto (nota 5.1).

**Tipologia dos 24 erros do G0** (exploratória, prometida na seção 3.4; no TCC 14, seção 4.3, desde 16/10):
- **Busca:** em todos os 15 erros das perguntas respondíveis, a evidência certa estava no contexto.
- **Passaram pela validação (16):**
  - 14 traziam um valor do trecho citado que responde a outra pergunta: 8 de perguntas com resposta na base e 6 de perguntas sem;
  - 2 inverteram sim e não.
- **Barrados pela validação (8):** V3 4, V1 3 e V2 1.

**Valor da base (G0 − B0):** +0,44 de precisão, IC 95% de 0,27 a 0,60, *p* < 0,001. Sozinho, o modelo se absteve em 46 perguntas e errou 25 das 28 que respondeu.

**Busca (recall@1, @3, @5 e @10):**
- BM25: 0,83, 0,94, 0,98 e 1,00;
- densa: 0,76, 0,87, 0,96 e 0,96;
- híbrida: 0,76, 0,96, 0,98 e 1,00.
- A evidência quase sempre está no contexto, então o elo fraco é a leitura do modelo.

**Tempos (`tempos.py`, 106 perguntas):**
- por pergunta, 142,6 s: leitura 81,1 + geração 35,0 + outros 26,5;
- leitura a 24,3 *tokens*/s, ou seja, 134 GFLOP/s, perto do pico de 160 a 198;
- geração a 5,92 *tokens*/s, ou seja, 11,3 GB/s, 33% da banda teórica;
- divisão CPU + GPU: f = 0,59 e teto de Amdahl de 2,44. A estimativa é S = 1,35 com DDR3 (2,52 h contra 3,41 h só na CPU) e S = 1,51 com GDDR5.

---

## 10. Achados da linhagem e material complementar (16/10)

**Onde entra:** uma frase opcional na 4.3 (10.1), as limitações (10.3) e a apresentação. Origem: a pasta `TCC\extras\` (doc 11, andamento de 16/10, tarde). Todos os números saem do `linhagem.json`, conferido contra o registro.

**10.1 No teste, a única resposta barrada só pela consistência caiu por formato.**
- Das 53 respostas entregues pelo G0 no teste, a C1 (s < τ) barrou uma só, a da **p074**: a gulosa disse “2 dias úteis” (errado; o certo é 4), e as 5 amostras disseram só “2”. Sem unidade, a normalização não lê o “2” como prazo e o põe noutro grupo, daí s = 0.
- É também a única pergunta que separa A3 de G1 (40 contra 41 entregues): o +0,015 de precisão atribuído à consistência vem inteiro dela.
- Na validação, a única barrada só pela C1 foi a **p102** (estrato C): a gulosa entregou R$ 2.000.000,00 e as 5 amostras se abstiveram. Essa é uma discordância de verdade.
- **Frase sugerida para a 4.3** (decidir na revisão; cabe na sobra de ~0,35 página): “No teste, a consistência barrou uma única resposta, e por formato: as amostras omitiram a unidade do prazo que a resposta gulosa trazia; nenhuma foi barrada por discordância de valor.”
- Reforça a conclusão da seção 5: contra o erro sistemático, a consistência não discrimina, e no teste agiu como um controle de formato.

**10.2 O cache em números.** Nas 106 perguntas, a leitura da gulosa levou em média 78,4 s, e a das 530 amostras, 0,3 s. O motor reaproveita a leitura da mesma mensagem, e por isso a ordem das chamadas faz parte do protocolo (nota 1.8).

**10.3 Conteúdo que nenhuma pergunta usou.** 8 das 110 unidades publicadas nunca chegaram ao contexto:
- 6 da Receita: q719, q725.1, q727, q728, q740 e q744 (custo de ativos, opções, mercado futuro, ouro e leilões de desestatização);
- 2 do Tesouro: s17.1 e s18.
- O gabarito não pergunta sobre esses assuntos, então a busca não é a responsável. Para as limitações: o gabarito cobre 102 das 110 unidades (93%).

**10.4 O esquema JSON corta caracteres ao meio.** Na p068, uma amostra devolveu a citação “Tarifas” seguida de meio emoji: o `maxLength` de 8 do esquema cortou ao meio um caractere que ocupa duas posições. A V2 barra de qualquer forma (não é um rótulo T1…Tk), mas o registro guarda um caractere inválido em UTF-8, e o exportador o troca por U+FFFD. É um detalhe de qualidade de dados do LLM tratado como fonte não confiável. Na mesma pergunta, a gulosa citou “Tarifas,”.

**10.5 Os extras.** Nenhum é necessário ao texto; servem à banca e à apresentação.
- **`exportar_linhagem.py`:** refaz o caminho de cada pergunta com as funções do experimento e só grava se as 7 conferências passarem. Uma delas é o hash da mensagem remontada nas 106 perguntas.
- **Explorador da Linhagem:** a linhagem dos 14 arquivos e o passo a passo das 106 perguntas, no estilo do BoscoGraph. Perguntas boas para a apresentação: p076, p025, p041, p074 e p068 (`LEIA-ME`).
- **Neo4j:** o grafo de linhagem e 16 consultas. A consulta 4 é a análise de impacto (“se o regulamento do FGC mudar, quais respostas refazer?”). O verificador oficial do Neo4j aceitou os 40 comandos.
- **GPU:** `comparar_processadores.py medir` e `comparar`. Se medir, a frase vai para a 3.3 como medição posterior, fora do protocolo, comparada à previsão de 1,43 para essas 20 perguntas.
- **Menção possível no TCC** (só se couber, decidir na revisão): “O registro completo, do arquivo da fonte à decisão sobre cada pergunta, foi exportado como grafo de linhagem, conferido contra o registro, e pode ser percorrido pergunta a pergunta.”

---

## Referências (ABNT)

AMDAHL, G. M. Validity of the single processor approach to achieving large scale computing capabilities. In: AFIPS SPRING JOINT COMPUTER CONFERENCE, 1967, Atlantic City. **Proceedings** [...]. New York: ACM, 1967. p. 483-485. DOI: 10.1145/1465482.1465560.

COLLANGE, S.; DEFOUR, D.; GRAILLAT, S.; IAKYMCHUK, R. Numerical reproducibility for the parallel reduction on multi- and many-core architectures. **Parallel Computing**, v. 49, p. 83-97, 2015. DOI: 10.1016/j.parco.2015.09.001. Disponível em: https://doi.org/10.1016/j.parco.2015.09.001 (ScienceDirect).

CORMACK, G. V.; CLARKE, C. L. A.; BÜTTCHER, S. Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. In: SIGIR, 2009. **Proceedings** [...]. p. 758-759.

FARQUHAR, S.; KOSSEN, J.; KUHN, L.; GAL, Y. Detecting hallucinations in large language models using semantic entropy. **Nature**, v. 630, p. 625-630, 2024. DOI: 10.1038/s41586-024-07421-0.

HIGHAM, N. J. **Accuracy and stability of numerical algorithms**. 2. ed. Philadelphia: SIAM, 2002.

OLLAMA. **Hardware support**. Disponível em: https://docs.ollama.com/gpu. Acesso em: 13 out. 2026.

OLLAMA. **FAQ**. Disponível em: https://docs.ollama.com/faq. Acesso em: 13 out. 2026.

QWEN TEAM. **Qwen2.5: a party of foundation models**. 2024. Disponível em: https://qwenlm.github.io/blog/qwen2.5/. Acesso em: 13 out. 2026.

WANG, R.; GAO, Z.; ZHANG, L.; YUE, S.; GAO, Z. Empowering large language models to edge intelligence: a survey of edge efficient LLMs and techniques. **Computer Science Review**, v. 57, 100755, ago. 2025. DOI: 10.1016/j.cosrev.2025.100755. Disponível em: https://www.sciencedirect.com/science/article/pii/S1574013725000310.

WILLIAMS, S.; WATERMAN, A.; PATTERSON, D. Roofline: an insightful visual performance model for multicore architectures. **Communications of the ACM**, v. 52, n. 4, p. 65-76, 2009. DOI: 10.1145/1498765.1498785.

**Fontes de apoio (não acadêmicas, para conferência):** Notebookcheck, ficha da GeForce 940MX (https://www.notebookcheck.com/NVIDIA-GeForce-940MX.155889.0.html); Guru3D sobre o fim do suporte a Maxwell no Windows (https://www.guru3d.com/story/nvidia-has-ended-windows-support-for-maxwell-and-pascal-gpus-with-driver-59144/) e sobre o driver de segurança 582.66 (https://guru3d.com/story/nvidia-releases-geforce-58266-security-driver-for-maxwell-and-pascal-gpus/); fórum da NVIDIA sobre a *compute capability* da 940MX (https://forums.developer.nvidia.com/t/what-is-the-compute-capability-of-the-geforce-940mx/47769); ficha do i5-7200U (https://www.eatyourbytes.com/cpu-detail/intel-i5-7200u/); ficha do Qwen2.5-3B (https://huggingface.co/Qwen/Qwen2.5-3B-Instruct); página do qwen2.5:3b no Ollama (https://ollama.com/library/qwen2.5:3b).
