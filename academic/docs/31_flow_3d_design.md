# 31 · Desenho: o Fluxo da Lastrea em 3D

**Versão 5, de 18/11/2026 (chat do Claude), com a decisão de 18/11, 16h34.** É a cópia, no repositório, do
`claude/31_DESENHO_FLUXO_DA_LASTREA_3D.md` do Projeto. Ela substitui as versões 1 a 4 e o adendo 31b. Mudou em relação
à cópia do Projeto: a **seção 11** (o visual é o do painel, e não o design system de 18/11) e três correções conferidas
no código na etapa 0, marcadas com **[etapa 0]**. O plano de implementação é o `academic/docs/33_flow_3d_plan.md`, e cada
mudança em código que já existe vai para o `academic/docs/32_flow_3d_changes.md`.

O que mudou desde a versão 4 (pedidos do Daniel de 17 e 18/11):
- o caminho começa no chat (Open WebUI);
- a apresentação tem dois atos, o do experimento e o ao vivo, sempre identificados na tela;
- no ato ao vivo, a cena se monta enquanto o modelo responde;
- as cinco variantes, do LLM puro à RAG+C+V;
- a visão geral (o adendo 31b) entra no corpo;
- a coleta separada sai, porque o ato ao vivo coleta na própria consulta;
- a página segue a identidade do painel.

Marcação: **[Daniel]** é decisão sua; **[proposta]** é escolha minha, que você pode trocar.

## 1. Para que serve

Na apresentação de 30/11, mostrar à banca o funcionamento real da Lastrea por dentro, da mensagem digitada no chat
até o arquivo de origem. É uma cena 3D, com os dados de uma consulta de verdade, que mostra em cada peça a decisão
tomada ali e a conta que a produziu. **[Daniel]**

## 2. As decisões

| Decisão | Quem |
|---|---|
| Página própria, servida pela API da Lastrea | [Daniel] |
| O caminho começa na interface do chat (Open WebUI) e vai até a fonte | [Daniel] |
| **Dois atos**, sempre identificados na tela: primeiro com os dados do experimento (pela velocidade), depois ao vivo, com o modelo gerando respostas novas | [Daniel] |
| No ato ao vivo, a cena se monta durante a espera; quando a resposta chega, você assume e navega no seu ritmo | [Daniel] |
| As **cinco variantes**: LLM puro, RAG, RAG+V, RAG+C e RAG+C+V, mostradas numa pergunta em que o modelo acerta | [Daniel] |
| Acrescentar o LLM puro e a RAG+C ao chat, mudando o `lastrea/tests/test_system.py` | [Daniel], autorizado em 18/11 |
| A página sabe da consulta em andamento perguntando à API a cada meio segundo (`/admin/fluxo/andamento`) | [Daniel], opção A de 18/11 |
| **Três visões:** visão geral, da resposta à fonte, como o modelo responde | [Daniel] |
| A cena começa vazia e é construída um passo por vez, com um player de capítulos embaixo e o texto de apoio recolhível ao lado | [Daniel] |
| A visão detalhada mostra a busca, o embedding, o RAG, a temperatura, a entropia semântica, as validações, a consistência, a entrega e as equações do TCC 24 do caminho de uma consulta (as Equações 5 a 8 ficam de fora) | [Daniel] |
| Escalável: fontes, modelos, variantes e portões vêm da API | [Daniel] |
| Toda mudança em código que já existe vai para o `academic/docs/32_flow_3d_changes.md` | [Daniel] |
| O mínimo de código novo | [Daniel], pelo modo ponytail |
| O ato do experimento é escolhido na própria página (pergunta e variante), sem o chat; o chat fica sempre ao vivo (seção 3) | [proposta] |
| A pergunta das cinco variantes é a p032 (seção 5) | [proposta] |
| **A página usa a identidade do painel** (seção 11) | [Daniel], 18/11, 16h34 |

## 3. Os dois atos

| | Ato 1: o experimento | Ato 2: ao vivo |
|---|---|---|
| A faixa no alto da página | **"Dados do experimento · respostas gravadas em 15/10/2026, mostradas na hora"** (cor neutra) | **"Ao vivo · o qwen2.5:3b está respondendo agora, neste computador"** (o `--acento`) |
| Onde a pergunta é feita | na própria página: você escolhe uma das 106 perguntas do gabarito e a variante | no Open WebUI, ao lado, como um usuário faria |
| De onde vêm os dados | `lineage.json` e a gravação do experimento | o registro da consulta, gravado agora, e o analítico desta consulta (seção 7) |
| O tempo | instantâneo; a cena mostra os tempos que o experimento mediu | real: a cena se monta enquanto o modelo trabalha (seção 6) |
| O nó do chat | "pergunta do gabarito, feita ao modelo em 15/10/2026" | a mensagem que acabou de chegar do Open WebUI |

**Por que o ato 1 não passa pelo chat [proposta]:** a API roda num modo por vez. Para o chat servir os dois atos,
seria preciso subir duas APIs ou trocar de modo no meio da apresentação. Com o experimento lido pela página, o chat
fica sempre ao vivo, e a banca nunca vê uma resposta gravada como se fosse nova.

**A reserva.** Se o modelo cair durante o ato 2, a API responde as 106 perguntas pela gravação (`lastrea/api/app.py`,
docstring, linhas 22 a 25 **[etapa 0]**; a função `pela_reserva`, linha 278). A faixa fica em `--atencao`: **"Ao vivo,
mas o modelo não respondeu: esta resposta veio da gravação do experimento"**. O mesmo vale para a fila longa, que tira
a consistência: **"Respondida só com a validação: a fila estava longa"**.

## 4. O caminho e as visões

### 4.1 O caminho, de cima para baixo

Chat (Open WebUI) → API da Lastrea (chave, e-mail virando pseudônimo, variante) → fila → a moldura "Busca": as buscas
lexical (BM25) e densa (vetores), lado a lado, com a Serving entre elas (cada busca procura no índice dela) → uma linha
só, a fusão → a busca híbrida (RRF) → contexto (20/11; nenhuma linha se cruza) →
a resposta gulosa (T = 0) → os portões que olham só a gulosa (V1, V2, V3, P) → as 5 amostras (T = 0,7), sorteadas
só se esses aprovaram → C (21/11: a ordem do `respond.py`; à esquerda, a chave do RAG: R nas buscas e na híbrida, A no
contexto, G na gulosa; os portões e as amostras ficam fora do RAG, como controles) → resposta (entregue ou quarentena da resposta) → registro. Descendo pela linhagem: Serving
(a única camada de consumo, feita da Gold uma vez, quando as fontes mudam: a consulta só lê o índice; incluída em
20/11) → Gold → Silver → Bronze → Landing → fonte. Cada peça acesa diz, num verbo, o que fez nesta consulta (o chat
recebeu, a API conferiu, as buscas buscaram, a híbrida fundiu, o contexto montou, a gulosa respondeu, as amostras
responderam, o portão aprovou
ou barrou, o registro gravou); as camadas, no particípio, porque já estavam prontas (consultada, consolidada,
padronizada, convertida, extraída). No rótulo, "fora"; "fora da variante" inteiro na dica e no resumo. A fila saiu do texto do TCC 24, mas está no caminho ao vivo (`app.py`, linhas 287
a 308). Na cena, ela mostra a espera estimada, a posição e se a consulta foi degradada.

### 4.2 Visão geral (abre por padrão)

A cena inteira de uma vez, sem player, como a Figura 1 do TCC 24:
- o caminho da consulta aceso até onde ela chegou;
- o portão que barrou, destacado;
- o que a variante não usa, apagado ("fora da variante").

Ao lado, o resumo da consulta: a pergunta, o valor, o motivo, o porquê, o trecho citado e a posição na busca, as
chamadas ao modelo e a lista dos nós, com o estado de cada um. Dois botões levam às outras visões. Clicar num nó abre a
visão "como o modelo responde" no capítulo daquele nó.

### 4.3 Da resposta à fonte

A cena abre só com a resposta. Cada avanço desenha mais um trecho da linha para baixo e constrói a peça de chegada:

| # | Parada | O que a peça mostra |
|---|---|---|
| 1 | Resposta | a decisão, o valor (ou o valor barrado), o motivo; se retida, a causa provável e a sugestão do catálogo |
| 2 | Portão que decidiu | medida, limiar e ação, com o resultado (numa entrega, o último portão que aprovou) |
| 3 | Chamada ao modelo | o modelo, a temperatura, a semente, o número da chamada, a saída lida |
| 4 | Trecho citado | o trecho com o texto e, marcado, o valor (ou a falta dele) |
| 5 | Busca | a posição do trecho na lista final e em cada uma das duas buscas |
| 6 a 9 | Gold, Silver, Bronze, Landing | a unidade publicada; como ela nasceu; a linha do manifesto; o arquivo, com o SHA-256 conferido; os portões de cada camada |
| 10 | Fonte | o nome, o endereço, o dono e a vigência |

Cada parada responde **o quê, quando, onde e por quem**, como a Figura 4 do TCC 24. **No LLM puro**, a linha para na
chamada ao modelo: não há trecho, busca nem fonte. A peça diz isso: **"resposta sem lastro: o modelo respondeu com o
que sabe, e nada a liga a uma fonte"**. Numa abstenção do modelo, a linha vai da chamada aos trechos lidos e para ali.

### 4.4 Como o modelo responde

Os capítulos e os passos das maquetes de 17/11 (29 passos na RAG+C+V, no ato ao vivo; 28 no ato 1, que não tem a fila
**[etapa 0]**). Cada passo é um clique, com a equação e os números da consulta no texto de apoio:

| Capítulo | Passos |
|---|---|
| Chat e API | a mensagem no Open WebUI · a chave e o pseudônimo · a variante pedida · a fila (só no ao vivo) |
| Pergunta | o texto · o tipo pedido · a variante e os portões que ela liga |
| Busca | os termos · BM25 · embedding · cosseno · RRF (Equação 1) · as k achadas |
| Contexto | as achadas até o limite · as vizinhas · os rótulos T1… · a mensagem |
| Modelo | as instruções e o formato · palavra a palavra, com as probabilidades · a temperatura · a resposta (T = 0) · a leitura |
| Portões da entrega | um passo por portão da variante, em medida, limiar e ação; o C com as amostras, os grupos, a entropia (Equações 2 e 3), o *s* (Equação 4) e o τ |
| Entrega | a decisão · o registro · o diagnóstico |

A variante decide os capítulos: o LLM puro não tem Busca, Contexto nem Portões; a RAG não tem Portões; a RAG+V não tem
o C; a RAG+C não tem V1 a V3.

## 5. As cinco variantes

| Variante | O que liga | No chat hoje |
|---|---|---|
| LLM puro | só o modelo, com o `PROMPT_SEM_BASE` do experimento (`lastrea/frozen_experiment/base.py`, linha 662) | **não**: entra nesta etapa |
| RAG | busca e contexto | sim |
| RAG+V | e a validação | sim |
| RAG+C | e a consistência | **não**: entra nesta etapa |
| RAG+C+V | e os dois | sim |

**A pergunta das cinco [proposta]:** a **p032**, "Uma aplicação feita no sábado é liquidada em quantos dias úteis?" (2
dias úteis). No experimento, só 4 das 106 perguntas foram respondidas certo nas cinco variantes (p031, p032, p038 e
p082; conferido na etapa 0 pelo `lastrea/lineage/lineage.json`). A p032 é um prazo, então passa de verdade por V1,
V2 e V3 (as de sim ou não pulam a V3). Do LLM puro à RAG+C+V, a mesma resposta certa ganha um caminho cada vez mais
longo, até o SHA-256 da fonte. Um dado para a banca: o LLM puro acerta 5 das 106 no experimento.

**No ato 2, nada garante o acerto:** a versão do Ollama (0.40.6) pode não ser a do experimento. O ensaio da véspera
roda as cinco e confere. Pelos tempos do experimento, as cinco em sequência levam perto de 7 minutos: o roteiro (doc 16)
decide quantas rodam ao vivo.

## 6. O ato ao vivo: a cena se monta durante a espera

O `respond.py` já anuncia cada etapa com uma frase fixa, que hoje vai só para o Open WebUI. A API passa a guardar, na
memória, as etapas da consulta em andamento:

| A frase começa com | Etapa |
|---|---|
| "Buscando a pergunta" | a busca começou |
| "Achei" | a busca e o contexto terminaram; o modelo começou a ler |
| "Tentativa" | uma nova tentativa da resposta |
| "O modelo respondeu" | a resposta chegou; os portões começam |
| "Perguntando de novo" | as amostras do C começaram |
| "Conferindo" | um portão está rodando (a validação e o papel do valor) |
| "Comparando" | o C está rodando **[etapa 0]**: a frase da consistência (`AVISO_CONTROLE`, `respond.py`, linha 31) começa assim, e não por "Conferindo" |

`GET /admin/fluxo/andamento` devolve a consulta em andamento (a pergunta, a variante, a etapa atual e as anteriores,
com o horário de cada uma) ou nada. A página pergunta a cada meio segundo. A cena constrói a peça de cada etapa que
começa e mostra, na peça do modelo, há quanto tempo ele está lendo. Quando a consulta entra no registro, a página
carrega o registro e o analítico, troca as peças provisórias pelas definitivas e passa o controle a você.

Um teste trava as frases: se alguém mudar uma no `respond.py`, o teste quebra e diz qual.

## 7. Os dados de cada número

Todo número leva a origem: **"desta consulta"** (o registro), **"no experimento"** (o `lineage.json`) ou **"calculado
depois"** (o analítico, com a hora).

**O analítico de uma consulta ao vivo** (grava em `lastrea/data/analytics.jsonl`, uma linha por consulta, ao lado
do registro):

| Dado | Como |
|---|---|
| as probabilidades de cada palavra, até 20 alternativas por posição, na resposta e nas amostras | a própria chamada ao vivo pede `logprobs` ao Ollama; a decisão não muda (ela só lê o texto) |
| o cosseno da pergunta com cada unidade publicada | depois da consulta: o vetor da pergunta (o mesmo modelo de embeddings) contra os vetores da Gold |
| a nota BM25, termo a termo, e a nota RRF | depois da consulta, sem modelo (`notas_bm25`, em `lastrea/lineage/export_lineage.py`, linha 149; `base.rrf`) |

**No ato 1** não há probabilidades (o experimento não as gravou): os passos "palavra a palavra" e "temperatura" mostram
"não registrado no experimento: veja no ato ao vivo". O BM25 e o RRF existem no `lineage.json`. O cosseno é calculado
na hora se a API estiver no modo execução (com o Ollama); se não estiver, aparece como "não calculado".

As três coisas que só a primeira consulta ao vivo confirma: se o Ollama 0.40.6 devolve as probabilidades na chamada com
formato fixo, se elas vêm antes ou depois da temperatura, e se pedir as probabilidades muda o tempo da chamada.

## 8. O que é construído e o que muda no que já existe

**Arquivos novos**

| Arquivo | O que é |
|---|---|
| `lastrea/admin_panel/static/fluxo.html`, `fluxo.css`, `fluxo.js` (e módulos `fluxo-*.js`) | a página |
| `lastrea/admin_panel/static/three.module.min.js` | o Three.js 0.170.0, copiado (licença MIT) |
| `lastrea/serving/analytics.py` | o analítico de uma consulta (seção 7) |
| `lastrea/tests/test_flow_3d.py` | os testes |

**Mudanças em arquivos que já existem** (cada uma vai para o doc 32)

| Arquivo | Mudança |
|---|---|
| `lastrea/configuration.py` | duas variantes novas: o LLM puro (sem busca) e a RAG+C (`controles=("consistencia",)`) |
| `lastrea/api/app.py` | o caminho do LLM puro no `consultar`; a consulta em andamento na memória; a chamada com `logprobs`; o analítico depois de cada consulta ao vivo |
| `lastrea/serving/models/recorded.py` | ler também as respostas "sem a base", para a reserva do LLM puro |
| `lastrea/admin_panel/routes.py` | os arquivos da página na lista `ARQUIVOS`; `GET /admin/fluxo`, `/admin/fluxo/andamento`, `/admin/fluxo/analitico` |
| `lastrea/tests/test_system.py` | as duas variantes novas nas listas e nos casos (autorizado em 18/11) |
| `lastrea/tests/verify.py` | o `test_flow_3d.py` no nível 4 |

**Não mudam:** `lastrea/frozen_experiment/` (congelado), `lastrea/serving/answer/respond.py`, `panel.js` e
`test_panel_browser.py`. O `test_system.py` continua conferindo que o sistema decide igual ao experimento nas 106
perguntas, agora nas cinco variantes. **[etapa 0]** Acrescentar as duas variantes ao chat obriga a mexer no
`panel.js` e no `test_panel_browser.py` (o Fluxo da consulta inventava os botões delas "fora do chat"). O Daniel
autorizou a mudança mínima em 18/11, 17h34 (`academic/docs/33`, decisão 1).

**Fora, e quando acrescentar**

| Fora | Quando |
|---|---|
| a subida da fonte à resposta, passo a passo | depois da banca |
| perguntar pela própria página no ato 2 | se o Open WebUI atrapalhar no ensaio |
| as Equações 5 a 8 | num capítulo de avaliação, se você quiser |
| a variante RAG+C+V+P na cena | já existe no chat; entra na cena depois da banca |

## 9. A tela

```
┌ ● AO VIVO · o qwen2.5:3b está respondendo agora, neste computador ─────────────────────────────────────┐
├ Lastrea · Fluxo   consulta ▾   variante ▾   [Visão geral | Da resposta à fonte | Como o modelo responde] [texto ▸] ┤
│                                                                ┌ texto de apoio ────┐ │
│      a cena                                                    │ o que é este passo │ │
│                                                                │ a equação e a      │ │
│                                                                │ origem dos números │ │
│                                                                └────────────────────┘ │
│  ◀ ▶   Chat · Pergunta · Busca · Contexto · Modelo · Portões · Entrega      passo 7 de 29 │
└───────────────────────────────────────────────────────────────────────────────────────────┘
```

Teclas: 1, 2 e 3 (as visões), → e ← (um passo), H (o texto de apoio). Em 1366 × 768 e 1920 × 1080; celular fica de
fora. No projetor: o Open WebUI numa janela à esquerda e o Fluxo à direita.

## 10. A escalabilidade

| O que varia | De onde a página lê | Como a cena se adapta |
|---|---|---|
| fontes | `/admin/estado` | uma peça por fonte, distribuídas no espaço; cores por posição |
| unidades | `/admin/linhagem` | uma peça por unidade até 2.000; acima, uma por fonte, com a contagem |
| variantes e os portões de cada uma | `/admin/estado` | o seletor e os capítulos são montados da lista |
| modelo, embeddings, k, M, τ | `/admin/estado` | texto, inclusive dentro das equações |

As cinco camadas ficam fixas (são a arquitetura de referência). Um portão novo aparece com o nome, o resultado e o
motivo, e com "sem descrição" no texto de apoio até alguém escrevê-la.

## 11. O visual: a identidade do painel (decisão de 18/11, 16h34)

A página do Fluxo usa a **mesma identidade do painel** (`academic/docs/27_panel_final_product.md`, seção 6.1, aplicada desde
08/11), e não o design system de 18/11 que a versão 5 do Projeto propunha. Isso desfaz as três mudanças daquela
proposta: os títulos continuam com serifa, como nas maquetes; a cor da barrada é a do painel (o vermelho, `--erro`, desde 20/11; antes, a "atenção"); e as cores
vêm do `panel.css`. Com a mesma identidade, a banca vê o painel e o Fluxo como uma ferramenta só.

| Elemento | Valor (`lastrea/admin_panel/static/panel.css`, linhas 14 a 33) |
|---|---|
| Tema | **só o escuro**, sem botão de tema |
| Fundo e superfícies | `--fundo` `#0F141B`; `--superficie` `#131A23`; `--tela` `#151C25`; `--elevado` `#1B2430` |
| Texto | `--texto` `#E8EDF3`; `--texto-2` `#C3CCD8`; `--suave` `#8E9BAD` |
| Acento | `--acento` `#7AA7FF` (o caminho aceso, a peça em foco, o foco do teclado) |
| Estados | entregue/aprovado = `--certo` `#5BC08A` ✓; **barrada = `--erro` `#F07B6E` !** (até 20/11, `--atencao`; o Daniel pediu o vermelho, que é o do painel: `.veredito.nao`); erro de sistema = `--erro` `#F07B6E` ✕ (o ícone e a palavra separam os dois); não rodou / fora da variante = `--apagado` `#4A5A70` –. **Sempre com o ícone e a palavra**, nunca só a cor |
| Camadas | `--landing`, `--bronze`, `--silver`, `--gold`, `--serving` (as mesmas cores do painel) |
| Fontes de dados | `--irpf`, `--fgc`, `--td`, `--b3`; uma fonte nova recebe a cor de uma paleta por posição (a cena é escalável) |
| Letras | `--t-titulo` (Newsreader, com serifa) nos títulos e no texto de apoio; `--t-texto` (Public Sans, algarismos tabulares) nos controles, nas tabelas e nos números; `--t-dado` (Cascadia Mono) só nos identificadores (p076, T2, SHA-256). Os arquivos `newsreader.woff2` e `public_sans.woff2` já estão em `lastrea/admin_panel/static/` e são servidos sem internet |
| Os sete tipos de pergunta | as cores fixas da seção 6.1 do doc 27, sempre ao lado do nome |
| Princípios do painel | data sempre com hora ("sáb 07/11, 14h31"); termos técnicos no detalhe; a tela fala por extenso |
| A cena 3D | sem texturas, sem sombras e sem pós-processamento (a placa de vídeo do computador da apresentação tem 2 GB); movimento só para mostrar o que mudou, e só opacidade com `prefers-reduced-motion` |

O `fluxo.css` usa os mesmos *tokens* do `panel.css`: nenhum valor de cor é copiado solto. O `fluxo.html` carrega o
`panel.css` e, depois, o `fluxo.css`, que só usa `var(--…)` e classes `fx-`: o painel não muda (`academic/docs/33`, decisão 2).

## 12. As regras

- Nada da internet, nenhum `eval`, a CSP do painel sem mudança.
- Nenhum número inventado; todo número com a origem.
- O experimento não muda; o sistema decide igual ao experimento.
- A página usa a sessão do painel; sem sessão, aponta para o painel.
- Esta página **pode** citar o TCC 24 (Figura, Quadro, Equação).

## 13. Como conferimos

`lastrea/tests/test_flow_3d.py`, escrito antes do código de cada etapa:

- as variantes novas: o LLM puro e a RAG+C decidem igual ao experimento nas 106 perguntas (no `test_system.py`);
- o andamento: as frases do `respond.py` caem cada uma na sua etapa; a rota devolve a consulta em andamento e nada
  depois que ela termina;
- o analítico: com um modelo de mentira, as probabilidades, o cosseno, o BM25 e o RRF têm o formato esperado; uma
  resposta do Ollama sem probabilidades não quebra a consulta;
- a página, no navegador: as três visões com a p076, a p074 e a p032; a faixa certa em cada ato; a reserva em
  `--atencao`; o LLM puro "sem lastro"; nenhum erro no console;
- as equações: RRF, entropia e *s* refeitos no teste e comparados com a tela;
- a escalabilidade: a cena com 1 e com 20 fontes e com um portão a mais.

## 14. O prazo e o risco

| Entrega | Até |
|---|---|
| As variantes novas, o andamento e o analítico (a API) | sex 20/11 |
| Visão geral e da resposta à fonte, nos dois atos | dom 22/11 |
| Como o modelo responde, com o ato ao vivo se montando | qua 25/11 |
| Congelar: só correções | qui 26/11 |
| Ensaio: as cinco variantes ao vivo no seu computador | sex 27/11 |

O maior risco é o ato ao vivo no seu computador: só o ensaio mostra o tempo e o comportamento do Ollama 0.40.6. Se em
26/11 algo não estiver firme, a apresentação usa o ato 1 e o Fluxo da consulta do painel, que já está testado.

## 15. O que fica para quem implementa

A forma de cada peça, as posições da câmera, as animações, a divisão interna dos módulos e os nomes internos das duas
variantes novas. O nome na tela segue o padrão das que existem: "Modelo sozinho (LLM)" e "Base só com consistência
(RAG+C)". As maquetes de 16 e 17/11 são referência visual, não código.
