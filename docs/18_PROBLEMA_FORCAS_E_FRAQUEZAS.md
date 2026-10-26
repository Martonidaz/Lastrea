# 18 — O problema que a Lastrea ataca, as forças e as fraquezas

**Data:** 23/10/2026 · **Ramo:** `tcc16-objetividade` · **Para que serve:** decidir a tese da revisão de objetividade
com os números na mesa. Para cada fraqueza, o que dá para **zerar**, o que só dá para **reduzir** e o que é
**escopo declarado**; para cada força, como **pôr no centro do texto**. Regra: o experimento está congelado. Nada
aqui roda de novo o experimento ou muda um número dele; o que pede dado novo está marcado e é decisão sua (e do
orientador).

Fontes dos números: `experimento/dados/laboratorio/resultados_teste.json`, `estudo/EQUACOES.md` (seção 9),
`estudo/07` (o papel do valor) e o doc 17 (o mercado).

---

## 1. O problema, em uma frase

> Numa corretora, a resposta **errada com citação** é pior que a abstenção, e numa base de conhecimento consultada
> por um LLM pequeno, em equipamento comum, o erro que domina não é inventar: é **ler errado um trecho certo**.

Os números que sustentam isso: a evidência estava nos cinco primeiros trechos em 98% das perguntas; 14 dos 24 erros
de RAG (58%) trouxeram um valor do trecho citado que responde a outra pergunta; 15 dos 24 repetiram-se nas cinco
amostras. Magesh et al. (2025) chamam esse erro de *misgrounded* e o medem em ferramentas comerciais (17% a 33% de
alucinação com citação).

## 2. A tese proposta (a opção A, afinada pelos dados)

> **Controles determinísticos de qualidade de dados, aplicados à resposta antes da entrega, reduzem o risco a custo
> computacional quase nulo; o sinal de consistência do próprio modelo, que custa cinco chamadas a mais, não.**

| Parte da tese | Evidência já medida |
|---|---|
| "reduzem o risco" | Δ = 0,078 (IC 95%: 0,002 a 0,165; *p* = 0,023); a validação, sozinha, −0,067 sobre RAG+C (*p* = 0,038) |
| "a custo quase nulo" | RAG e RAG+V levam o mesmo tempo, 86,3 s por pergunta: V é conferência de texto, sem chamar o modelo |
| "o sinal do próprio modelo, não" | *G* = 0,05 (*p* = 0,32); +0,015 de risco, não significativo, por 133,6 s em vez de 86,3 s (+55%) |
| "antes da entrega" | o portão tudo-ou-nada, com abstenção: o mesmo desenho do *guardrail* da DoorDash, mas sem LLM (doc 17) |

Ela põe a engenharia de dados no centro (pilar 7, gestão de dados: qualidade; pilar 5, disponibilização), cabe no
título e casa com a arquitetura: a validação é o que a Gold já faz com as unidades (restrições, quarentena,
reconciliação), aplicado ao registro da resposta.

---

## 3. As forças, e como pô-las no centro

| # | Força | Número | Como maximizar no texto (sem dado novo) |
|---|---|---|---|
| F1 | **Risco absoluto medido contra gabarito, com estrato sem resposta e IC** | 0,45 → 0,38 | dizer que **nenhuma das bases de mercado revisadas publica isso** (Morgan Stanley, Cerebras, DoorDash, Uber, Dropbox; doc 17) e que a medição independente de Stanford acha 17% a 33%: é a contribuição que distingue o trabalho |
| F2 | **O controle que funcionou é o barato e auditável** | V: +0 s; C: +47 s | uma frase na 4.3: na operação, a configuração eficiente é RAG+V (fronteira de Pareto, `EQUACOES.md` 9.1) |
| F3 | **A troca é favorável a qualquer custo razoável do erro** | 9 erradas barradas para 4 certas perdidas | explicitar o ponto de equilíbrio: a troca compensa sempre que uma resposta errada custar mais que **4/9 ≈ 0,44** de uma abstenção indevida. Hoje o texto diz "se a resposta errada custa mais que a abstenção", o que é mais fraco do que os dados permitem. Atenção: a F1 não melhora (Δ = −0,010, *p* = 0,62), porque pesa os dois erros igualmente, e a banca pode perguntar isso |
| F4 | **Diagnóstico de onde está o elo fraco** | recall@5 de 98%; tipologia dos 24 erros | é o que justifica **não** pôr reranqueador nem contexto escrito por LLM, as duas técnicas de ponta da busca (Anthropic, Cerebras): elas atacam a busca, que não é o problema |
| F5 | **Resultado negativo bem explicado** | *G* = 0,05; *s* = 1 em 72% das certas e 69% das erradas | não é fraqueza, é a metade da tese: a consistência mede estabilidade, e o erro induzido pelo contexto é estável |
| F6 | **Rigor de pré-registro** | tag `protocolo-congelado`, lista selada por SHA-256, teste rodado uma vez | já está; uma oração pode chamá-lo pelo nome técnico (avaliação confirmatória com protocolo pré-registrado) |
| F7 | **Proveniência e reconciliação** | 112 = 110 + 2; SHA-256 por fonte | já está; é a ponte entre "qualidade de dados" e "qualidade da resposta": a citação como chave estrangeira |
| F8 | **Roda em equipamento comum** | CPU de 2 núcleos, 143 s por pergunta | ver a seção 5: no limite do equipamento, só controles sem LLM são viáveis por pergunta, o que reforça F2 |

---

## 4. As fraquezas: o que zerar, o que reduzir, o que declarar

| # | Fraqueza | Evidência | Dá para zerar? | Como | Custo | Toca o experimento? |
|---|---|---|---|---|---|---|
| W1 | **O erro dominante passa pelos controles** | 14 dos 24 erros passaram por V | **só com dado novo** | o controle do papel do valor (`sistema/controles/papel.py`) barra 16 dos 20 desses erros sem barrar nenhuma das 34 certas, mas é **exploratório**: as regras foram escritas olhando esses erros. Zerar exige o **estudo 2** (seção 6) | alto | não (estudo novo, selado) |
| W2 | **Efeito pequeno, perto do zero** | limite inferior unilateral 0,013 < 0,05 (diferença mínima de interesse); poder de 33% para 5 pontos | **não** (o teste foi usado) | reduzir: relatar o poder e o tamanho necessário (~314 pareadas) como limitação quantificada; o estudo 2, se feito, soma evidência | — | — |
| W3 | **Gabarito de um só conferente** | declarado na 4.3 | **sim** | um 2º conferente (colega ou coorientador) confere as 106 respostas no original com a ferramenta que já existe (`ferramentas/linhagem/conferir_gabarito.py`); relata-se a concordância e, se houver divergência, o risco recalculado sem as perguntas em disputa, **a partir das respostas gravadas**, sem rodar nada | 3 a 4 h de outra pessoa | não |
| W4 | **A consistência dobra o tempo e não ajuda** | +55% de tempo, +0,015 de risco | já é achado (F5) | reenquadrar: vira a segunda metade da tese | 0 | não |
| W5 | **A F1 não melhora** | Δ = −0,010 | não é preciso | a F3 resolve: com custo assimétrico, a F1 é o critério errado | 0 | não |
| W6 | **Defeitos das fontes invisíveis aos controles** | o "22%" da pergunta 736 contradiz a lei que ela própria cita | **sim, para esse tipo de defeito** | uma verificação de consistência na Silver do **sistema**: mesma chave (produto, faixa de prazo), valores diferentes → alerta. É restrição declarativa, como as outras. No texto, fica uma oração em trabalhos futuros ou na 4.3; não entra como resultado, porque não foi pré-registrada | 1 a 2 h | não (só `sistema/`) |
| W7 | **Base pequena** (~74 mil caracteres, ~20 a 25 mil *tokens*) | a Anthropic recomenda pôr tudo no *prompt* abaixo de 200 mil | **não**, e não precisa | declarar: o *pipeline* é o método para uma base que cresce; no equipamento, o contexto é de 4.096 *tokens*, e ler ~1.800 já consome 57% dos 143 s (seção 5) | 0 | não |
| W8 | **Data de captura × vigência misturadas** | 3.1: "salvas em 11/10, data que fixa sua vigência" | **sim** | a frase da pendência 5.2: tempo de transação × tempo de validade | 0 | não |
| W9 | **Modelo único, pequeno, uma língua, respostas curtas, fontes datadas** | escopo | não | declarar como escopo, não como defeito: respostas curtas são o que torna a conferência decidível (4.3) | 0 | — |
| W10 | **Piloto com *G* negativo** | −0,28 | não é preciso | o teste confirma o piloto: a consistência não discrimina, nos dois | 0 | — |

**Resumo honesto:** dá para **zerar W3, W6 e W8** sem tocar no experimento; **W4, W5 e W10 deixam de ser fraquezas**
com a tese certa; **W2, W7 e W9 são limites declarados**; **W1**, a mais importante, só se zera com dado novo.

---

## 5. O limite do equipamento e o estado da arte

| O que o mercado faz (doc 17) | Custo no notebook (i5-7200U, só CPU) | Consequência para a Lastrea |
|---|---|---|
| juiz por LLM a cada resposta (DoorDash, Uber, Dropbox) | uma chamada a mais por pergunta, da ordem de 20 s (143 s ÷ 7 chamadas, em média) | inviável por pergunta e sujeito à mesma alucinação; **V faz a conferência em tempo desprezível** |
| contexto escrito por LLM para cada trecho (Anthropic) | uma chamada por unidade, uma vez por versão da fonte | viável na construção da base (110 chamadas), mas melhora a busca, que já acerta 98% |
| reranqueador (Cerebras, Anthropic) | de 10 a 20 chamadas curtas por pergunta | ataca o elo forte; fica em trabalhos futuros pela velocidade (encurtar o contexto), não pela precisão |
| destilação em fatos atômicos (Cerebras) | uma vez por versão da fonte | é o caminho para W1 e W6: o papel do valor fica explícito no dado, e duas regras com a mesma chave e valores diferentes denunciam a contradição |
| tudo no *prompt* (Anthropic, abaixo de 200 mil *tokens*) | contexto 10 a 14 vezes maior; a leitura já é 57% do tempo | inviável neste equipamento; e contextos longos pioram a leitura do modelo |
| modelo maior | 7B em 4 bits cabe nos 20 GB, mas seria ~2 vezes mais lento; a GPU de 2 GB comporta ~59% do 3B (Amdahl: ganho de ~1,35) | o 3B é o maior modelo viável nesta máquina; maior fica em trabalhos futuros |

**A frase que isso permite:** no limite do equipamento comum, o controle que funcionou é também o único que cabe em
cada pergunta. Isso amarra o problema real, o limite de hardware e o estado da arte num argumento só.

---

## 6. O estudo 2 (a única forma de zerar W1), para decidir

**O que seria:** um conjunto **novo** de perguntas, escrito sem olhar as regras do papel do valor, conferido no
original e selado por SHA-256 antes de rodar; compara RAG+V com RAG+V+papel, com o `papel.py` congelado por uma
tag nova antes. O estudo 1 não muda.

**Tamanho** (*bootstrap* pareado a partir da estrutura do teste, teste unilateral a 5%, poder de 80%; conta rápida, a
refazer no `estudo/06`):

| Efeito que se quer detectar | Perguntas novas |
|---|---|
| o efeito exploratório inteiro (0,39 → 0,14, −25 pontos) | ~31 |
| **metade dele (−12,6 pontos)**, a hipótese prudente, já que o exploratório é otimista | **~120** |
| −8 pontos | ~300 |

**Custo:** escrever e conferir ~120 perguntas novas no original (o gargalo é humano: vários dias); rodar, só a
gulosa, cerca de 1 h de CPU no seu notebook (Claude Code). **Riscos:** com 110 unidades, perguntas novas podem sair
quase iguais às antigas, o que contaminaria o teste; o orientador está revisando a versão impressa e teria de aprovar
um resultado novo; a entrega é 17/11.

**Recomendação:** **não fazer antes da entrega**. Ele vira o primeiro trabalho futuro, com o tamanho já calculado,
o protótipo testado e a regra de selagem. Fazer só se o orientador aprovar até 27/10 e o 2º conferente (W3) já
estiver feito.

---

## 7. Decisões tomadas em 23/10

| Decisão | Escolha |
|---|---|
| Onde gravar | ramo `tcc16-objetividade` no GitHub (o `main` continua igual ao TCC 15 impresso) |
| Limite de páginas | 25, do título às referências (dois professores, 23/10) |
| Glossário | elemento pós-textual depois das referências (NBR 14724), fora das 25 páginas, para o leitor que quiser se aprofundar. Pela norma, glossário não é anexo (anexo é texto de outro autor) nem apêndice: é um elemento próprio |

---

## 8. Decisões e críticas de 24/10

### 8.1 A tese, versão de trabalho (o Daniel ainda vai reescrever)

> Numa base de conhecimento de regras de negócio consultada por um LLM pequeno em equipamento comum, a resposta
> errada com citação nasce menos da invenção do que da leitura errada de um trecho recuperado corretamente. Por isso,
> controlá-la é um problema de qualidade de dados, e não de incerteza do modelo: o LLM é tratado como uma etapa de
> extração do *pipeline*, cuja saída é dado não confiável e passa por restrições declarativas (formato, integridade
> referencial e ancoragem) antes da entrega. Esses controles reduziram o risco de 0,45 para 0,38, quase todo o efeito
> vindo da validação, sem custo computacional adicional, enquanto a consistência entre amostras, que exige cinco
> chamadas a mais ao modelo, não separou acertos de erros (*G* = 0,05).

### 8.2 "O LLM, num escopo tão limitado, é igual a um *chatbot* de WhatsApp?"

A percepção está certa num ponto e errada noutro. **Certa:** o LLM da Lastrea não cria conhecimento, e isso é de
propósito: numa corretora, conteúdo novo é exatamente o risco (a alucinação). **Errada:** o *chatbot* de árvore de
intenções só responde ao que alguém escreveu à mão, intenção por intenção; a Lastrea responde a perguntas com outras
palavras, que ninguém previu, a partir das fontes, e acrescentar uma fonte acrescenta respostas sem escrever diálogo.
O que o LLM faz é **ler e extrair** (pergunta livre → valor curto + rótulo do trecho), o que o torna uma
**transformação não determinística do *pipeline***, e é por isso que sua saída passa por controles de qualidade
como qualquer outro dado. A pergunta difícil que a banca pode fazer a partir daqui: "por que não devolver só o trecho
recuperado, sem LLM?" (risco zero de valor errado, mas o assessor lê o trecho inteiro). Fica para a defesa.

### 8.3 "As fontes são estáticas"

No experimento, o retrato fixo é **requisito**: medir contra um gabarito exige que a fonte não mude no meio. Na
operação, não pode ser assim (o próprio regulamento do FGC mudou em 2026). O que falta no **sistema** (não no
experimento) é a **recaptura versionada**: buscar a fonte de novo, comparar o SHA-256, gravar a nova versão na Bronze
(só acrescentada), refazer Silver e Gold, guardar a unidade com início e fim de validade (SCD tipo 2: o tempo de
transação e o tempo de validade da pendência 5.2) e pôr em quarentena as unidades que mudaram até revisão.

### 8.4 "Falta um banco de dados, um Power BI e um *lakehouse*"

Os dados já estão num banco: as camadas são arquivos JSONL (o armazenamento), e as consultas do sistema ficam num
SQLite. O que falta é o **formato de tabela com registro de transações** (Delta Lake, Iceberg), que dá atomicidade,
esquema imposto, versões (*time travel*) e SQL em cima dos arquivos. Isso é o que transforma "arquivos em camadas" em
*lakehouse* (Armbrust et al., 2021). Para 110 unidades e 106 perguntas, o *lakehouse* não muda nenhum resultado do
TCC; muda a demonstração, a resposta à banca e a sua carreira.

| Nível | O que é | Custo | Onde aparece |
|---|---|---|---|
| L0 | quadro "camada da Lastrea → equivalente no Databricks" (Auto Loader, Delta, expectativas do DLT, Unity Catalog) | ~0 | texto, 3.2 (uma oração ou quadro) |
| L1 | exportar Bronze, Silver, Gold e as respostas gravadas para tabelas **Delta** locais (delta-rs), consultadas por **DuckDB** em SQL; as recapturas viram versões; os controles V1 a V3 como restrições SQL; o **Power BI** lê a tabela de métricas | 1 a 2 dias | demonstração e defesa; uma oração no texto |
| L2 | as mesmas tabelas no **Databricks Free Edition**: Unity Catalog, *pipeline* declarativo com *expectations*, painel no Databricks SQL. O LLM continua local (as respostas vêm do registro congelado) | 2 a 4 dias, conta sua | depois da entrega |

### 8.5 Segundo conferente e estudo 2

- **O segundo conferente tem de ser um LLM de outra família.** As perguntas foram propostas pelo Claude (doc 11,
  12/10), então o Claude não é independente. Proposta: um modelo local de outra família no Ollama do notebook,
  **cego ao gabarito** (recebe a pergunta e o trecho do documento original, não da Silver, e responde); as
  divergências são decididas pelo Daniel no original. Relata-se a concordância. É triangulação, mais fraca que um
  conferente humano, e soma-se à checagem automática de 15/10 (82 de 82).
- **Estudo 2 (papel do valor fora da amostra) é viável no corpus atual:** há ~89 fatos numéricos (unidade, valor)
  que o gabarito não usa, além das perguntas de sim ou não e das sem resposta. As perguntas novas devem ser
  propostas por um modelo de outra família (o Claude já viu as regras do `papel.py`), só sobre fatos não usados, com
  o `papel.py` congelado por tag antes. ~120 perguntas para detectar metade do efeito exploratório.

### 8.6 Plano até 17/11 (pendências sanadas antes da entrega, quando possível)

| Quando | O quê | Quem | Depende de |
|---|---|---|---|
| 24 a 27/10 | revisão de objetividade do texto (medir, propor, aprovar, aplicar) e as pendências do texto | Claude + Daniel | a tese |
| 25/10 | congelar o `papel.py` (tag `estudo2-congelado`) | Claude | aval do estudo 2 |
| 25 a 28/10 | 2º conferente LLM de outra família nas 106; perguntas candidatas do estudo 2 | Claude Code no notebook | o notebook ligado |
| 26/10 a 01/11 | conferência das perguntas novas no original (~5 a 6 h) | Daniel | candidatas |
| 02/11 | selar por SHA-256 e rodar (só a gulosa, ~1 a 2 h de CPU) | Claude Code | conferência |
| 03 a 05/11 | análise e a subseção do estudo 2; recaptura versionada no sistema | Claude | resultado |
| 05 a 09/11 | L1 (Delta + DuckDB) e o Power BI, se sobrar tempo | Claude + Daniel | — |
| 09/11 | revisão com o orientador | Daniel | — |
| até 17/11 | entrega | Daniel | PDF exportado pelo Word, 25 páginas |

### 8.7 "E se, em vez de HTML e PDF, usássemos uma API atualizada todo dia?" (24/10)

**O que existe hoje, conferido em 24/10:** as APIs públicas atualizadas todo dia trazem **números**, não regras:

| API | O que traz | Atualização | Licença |
|---|---|---|---|
| Banco Central, SGS (`api.bcb.gov.br/dados/serie/bcdata.sgs.{código}/dados?formato=json`) | séries como a Selic (1178), em JSON; no máximo 10 anos por consulta, e o "últimos N" vai até 20 valores | conforme a série | ODbL |
| CVM, Informe Diário de Fundos (`dados.cvm.gov.br/dados/FI/DOC/INF_DIARIO/DADOS/inf_diario_fi_AAAAMM.zip`) | cota, patrimônio, captação e resgate de cada fundo, em CSV | todo dia, de segunda a sábado, às 8h, com os dados até a véspera | ODbL |
| Imprensa Nacional, INLABS | o Diário Oficial da União inteiro, em XML e PDF | por edição | — |

**Por que não troca as fontes da Lastrea.** As regras de IR, do FGC e do Tesouro Direto mudam raramente, por ato
normativo, e a fonte oficial delas **é o documento**: nenhuma API publica "a alíquota de IR para 181 a 360 dias" como
dado estruturado. Trocar as fontes também muda o experimento, que está congelado.

**O que a API muda, se entrar ao lado das regras:**
1. **Número do dia não é caso de RAG.** "Qual a Selic hoje?" se responde com uma consulta determinística a uma
   tabela (SQL na tabela Delta), citando a linha (fonte e data de referência), sem o LLM ler número em texto. É a
   tese aplicada: onde dá para não depender do modelo, não se depende.
2. **O gabarito ganha data.** A resposta certa passa a ser "certa em D"; o *time travel* do Delta (L1) é o que deixa
   reavaliar uma resposta antiga com o dado daquele dia.
3. **O ganho real para as regras é detectar mudança:** recapturar todo dia os quatro documentos, comparar o SHA-256,
   gravar a nova versão na Bronze, refazer Silver e Gold e pôr em quarentena as unidades que mudaram até nova
   conferência (seção 8.3). Depois, vigiar o DOU (INLABS) atrás de atos sobre IR, FGC e Tesouro Direto, como alerta.

| Opção | O que é | Custo | Onde entra |
|---|---|---|---|
| **R1. Recaptura diária dos 4 documentos** | download diário + SHA-256 + nova versão Delta + quarentena das unidades alteradas + alerta de frescor; agendado no Agendador de Tarefas do Windows (o equivalente local de um *job* do Databricks) | ~1 dia | sistema e defesa; uma oração no texto (responde "as fontes são estáticas") |
| **R2. Uma fonte estruturada (Selic, SGS)** | ingestão incremental diária em tabela Delta, consulta determinística, sem LLM | ~1 dia | demonstração; trabalhos futuros no texto |
| **R3. Informe diário da CVM e vigilância do DOU** | volume maior (CSV mensal em ZIP) e um roteador entre pergunta de regra e pergunta de número | vários dias | depois da entrega |

O contêiner na nuvem não alcança esses endereços, e o Databricks Free Edition restringe a internet de saída: a
captura roda no notebook. Prioridade até 17/11: estudo 2, revisão do texto e, se sobrar tempo, R1.

**Atualização de 26/10:** R1 e R2 estão prontos e testados (`ferramentas/recaptura` e `ferramentas/selic`, cada um com o seu LEIA-ME); falta a primeira execução no notebook e a decisão de agendar a tarefa diária. R3 fica para depois da entrega.
