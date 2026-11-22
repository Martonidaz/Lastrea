# plataforma: a Lastrea (era sistema/)

**05/11/2026 (TCC 18).** Esta pasta era `sistema/`. Agora ela se organiza pelos conceitos da plataforma: `camadas/` (o medalhão, o lakehouse e a recaptura), `portoes/` (`data.py`, os portões das camadas; `entrega/`, os da resposta do LLM: V, C e P), `linhagem/` (o registro das consultas e a linhagem do experimento), `observabilidade/` (eventos, métricas, alertas e as avaliações 👍/👎), `diagnostico/` (o catálogo de falhas e sugestões), `governanca/` (a ficha das fontes, a LGPD, a retenção e o acesso), `servico/` (a busca, o modelo e a resposta) e as interfaces `api/`, `chat/` e `painel/`. As seções abaixo descrevem cada arquivo, com os caminhos novos.

É a base do TCC servida a quem vai usá-la. O usuário comum pergunta num chat (o Open WebUI, com login) e recebe a
resposta com a fonte, ou "Não encontrei" com o motivo. O administrador acompanha tudo no painel. O sistema **não
reimplementa nada do experimento**: chama as funções congeladas de `lastrea/frozen_experiment/base.py` (a busca, a mensagem, os
controles), e o `lastrea/tests/test_system.py` prova, pergunta por pergunta, que ele decide igual ao experimento. Não faz
parte das 25 páginas do texto: é a demonstração da defesa e o começo do que vem depois dela (seção 6).

Para subir: `python start.py`, na raiz; o painel liga o resto (o mapa: `lastrea\operations\README.md`). Esta pasta tem o
que ele sobe.

```
navegador ──► chat/ (Open WebUI, 127.0.0.1:3000): contas com senha bcrypt, Google ou Microsoft
                 │  a pergunta, no padrão da OpenAI, com a chave da API
                 ▼
              api/app.py (FastAPI, 127.0.0.1:8000): confere a chave (só o hash fica gravado)
                 │
                 ▼
              resposta/responder.py: busca ─► contexto ─► modelo ─► controles ─► decisão ──► registry.py (SQLite)
                 │                    │          │          │
              busca/            camadas.py   modelos/    controles/
                 └───── todos chamam o código congelado (frozen.py ─► lastrea/frozen_experiment/base.py)

navegador ──► painel/ (127.0.0.1:8000/admin): o administrador vê o sistema agora, a base e o experimento
                 │  e cuida dos dados: alertas, verificações, retenção, LGPD, auditoria (seção 7)
                 ▼
              governanca.py · observabilidade.py · feedback.py, com as regras em data_policy.json
```

## 1. Cada arquivo

| Arquivo ou pasta | O que é | Quem chama | Rodar? |
|---|---|---|---|
| `configuration.py` | os padrões (os do experimento), a leitura do `.env` e as quatro variantes do chat | todos | não |
| `frozen.py` | a ponte para `lastrea/frozen_experiment/base.py`: importa as funções congeladas, sem copiar nada | busca, controles, modelos, resposta, camadas | não |
| `contracts.py` | o que uma busca e um controle precisam ter para entrar no sistema | quem escreve uma busca ou um controle novo | não |
| `camadas.py` | a leitura das camadas do medalhão (gold, quarentena, manifesto) e o catálogo das fontes | a API e o painel | não |
| `registry.py` | o registro das consultas e a trilha de auditoria, em `lastrea/data/queries.sqlite` (fora do Git: tem e-mails e perguntas); exportar e apagar os dados de uma pessoa | a API e o painel | não |
| `data_policy.json` | a política de dados **como dado**: o dono e o prazo de cada fonte, a retenção do registro, os limites dos alertas (seção 7) | `governanca.py`, `observabilidade.py`, o painel | não; muda-se editando |
| `governanca.py` | a ficha das fontes (dono, vigência, revisar até), as 10 verificações de dados por camada, a retenção e o pseudônimo | o painel; você | `python -m lastrea.governance ficha \| verificar \| retencao \| exportar EMAIL \| apagar EMAIL --confirmar` |
| `observabilidade.py` | o log estruturado (`events.jsonl`), o tempo por etapa, as métricas no formato do Prometheus e os alertas | a API e o painel | não |
| `feedback.py` | as avaliações 👍 e 👎 do chat, lidas do banco do Open WebUI (só leitura) e ligadas à consulta | o painel | não |
| `.env.example` | o modelo do `.env` da API (o `.env` de verdade guarda o hash da chave e fica fora do Git) | o `python -m lastrea.governance.access` | não |
| `api/app.py` | as rotas: `/saude`, `/v1/models`, `/v1/chat/completions`, `/perguntar`, `/fontes` | o chat, os testes | pelo `start.py` |
| `api/formato.py` | o texto que o usuário lê: o valor, a fonte com o link e a frase do trecho, ou "Não encontrei" | `api/app.py` | não |
| `api/__main__.py` | sobe a API (confere a chave e o Ollama antes) | o `start.py`, que guarda o que ela escreve no `api.log` | pelo `start.py` |
| `resposta/responder.py` | o caminho de uma pergunta, em seis passos (seção 2) | `api/app.py` | não |
| `resposta/tipo_pedido.py` | que tipo de valor a pergunta pede (percentual, valor em reais, prazo...), para a regra V1 | `respond.py` | não |
| `busca/` | as buscas, uma por arquivo: `hybrid_rrf.py` (a do TCC), `bm25.py`, `dense.py`, e o `REGISTRO` | `api/app.py` | não |
| `controles/` | os controles, um por arquivo: `validation.py` (V, a validação: V1 a V3), `consistency.py` (C), `value_role.py` (P, experimental). Até 29/10, a tela os chamava C2, C1 e C3; os nomes no código e nos dados não mudam | `respond.py` | não |
| `modelos/ollama.py` | o modelo e os embeddings pelo Ollama, com as opções do experimento (só CPU) | `api/app.py` | não |
| `modelos/gravado.py` | o modo reprodução: as respostas que o experimento gravou, sem Ollama | `api/app.py`, os testes | não |
| `acesso/chave_api.py` | a chave da API: aleatória, guardada só como hash, comparada em tempo constante; e a gravação dela nos dois `.env` | `api/app.py`, o painel, os passos 1 e 4 | não |
| `acesso/__main__.py` | troca a chave (gera uma nova e a grava nos dois `.env`) | você, se a chave vazar | `python -m lastrea.governance.access` |
| `acesso/senha.py` | "esqueci a senha": redefine a senha de uma conta do chat no banco do Open WebUI | você; o painel (senha provisória) | `python -m lastrea.governance.access.password` |
| `painel/rotas.py` | as rotas do painel: a página, a entrada e os dados (`/admin/...`) | `api/app.py` | não |
| `painel/sessoes.py` | quem entra no painel e por quanto tempo; 5 tentativas erradas na mesma conta travam 1 minuto | `routes.py` | não |
| `painel/leitura.py` | o painel **só de leitura** do link público: o código (só o hash, com prazo) e a máscara que troca e-mails por pseudônimos | `routes.py` | não |
| `painel/vitrine.py` | o repasse da porta 8010 que o túnel alcança: deixa passar só a página e as leituras; recusa a senha e a chave | `lastrea/operations/sharing` | não |
| `painel/metricas.py` | as contas sobre o registro: o fluxo ao vivo, os motivos, os tempos, os dias, os usuários | `routes.py` | não |
| `painel/estatico/` | a página do painel: `panel.html`, `panel.css` e `panel.js` (o explorador da linhagem mora dentro dele) | o navegador | não |
| `chat/` | o Open WebUI: `open_webui.py`, o `.env.example`, o `docker-compose.yml` e as telas da demonstração | o painel, que liga o chat (`lastrea\operations\services.py`) | `lastrea/chat/README.md` |
| `data/` | criada pelo `start.py`: o registro das consultas, o log estruturado (`events.jsonl`), os logs (`api.log`, `chat.log`, `ollama.log`) e o link de uso único do painel; fora do Git | — | não |
| `__init__.py` (em cada pasta) | fazem de cada pasta um pacote Python; o de cima resume o sistema (e ainda cita o comando único de antes de 29/10: ele está no fecho congelado do estudo 2 e só muda depois da avaliação) | o Python | não |

A regra das dependências é a mesma do repositório: as setas só descem. A API conhece o caminho de resposta; o caminho
conhece os contratos, não os algoritmos; os algoritmos conhecem o código congelado; ninguém importa a API.

## 2. O caminho de uma pergunta

`resposta/responder.py`, em seis passos:

1. a busca da variante devolve até 20 unidades;
2. as 5 primeiras (as achadas) e as vizinhas da mesma seção formam o contexto, até 6.000 caracteres
   (`Indice.expandir`);
3. a resposta gulosa: temperatura 0, semente 2026;
4. os controles que só olham a gulosa (a validação); se um barrar, a decisão está tomada;
5. só se algum controle ligado precisar delas, as 5 amostras (temperatura 0,7, sementes 2027 a 2031);
6. entrega se a gulosa respondeu e todos os controles ligados aprovaram.

É a regra do `base.decidir`. A diferença é só de custo: o experimento fazia sempre as 6 chamadas, porque media tudo;
aqui, uma abstenção ou uma resposta já barrada pela validação não espera as amostras. Nas 106 perguntas, o artefato
faz 396 chamadas em vez de 636 (o curto-circuito; a conta está no `academic/research/notebooks/07`).

**O tipo pedido.** A V1 confere se a resposta é um valor do tipo que a pergunta pede ("1.000.000,00" sem "R$" não é um
valor em reais). No experimento, o tipo vinha do gabarito; no chat, vem das regras de `resposta/tipo_pedido.py` sobre a
pergunta (a palavra interrogativa e o substantivo depois dela: "qual a ALÍQUOTA", "quantos DIAS"). Sem elas, tirando o
tipo da própria resposta, a V1 ficaria quase vazia: o chat teria entregado 7 respostas que o experimento barrou, 2
delas inventadas para perguntas que a base não cobre.

**As quatro variantes do chat** (`configuration.py`): "Base com controles" (RAG+C+V, o artefato), "Base só com validação"
(RAG+V), "Base sem controle" (RAG) e, desde 23/10, "Base com controles e papel do valor (RAG+C+V+P)" (até 12/11, "(experimental)"), o artefato
mais o controle P, do papel do valor, da conclusão do TCC (`controles/papel.py`), **fora do protocolo**: não muda nenhum número do texto e
só se mede de verdade num conjunto novo de perguntas. Escolher duas no seletor do chat põe as respostas lado a lado
(a p104 mostra a diferença: o artefato entrega um valor errado; a variante do papel o barra pela regra R2).

## 3. O painel do administrador

`http://127.0.0.1:8000/admin`. O `start.py` abre o painel já dentro, pelo link de uso único que ele criou; depois, entra-se com a
conta de **administrador** do chat (a senha é conferida no banco do Open WebUI, com o mesmo bcrypt) ou, sem o chat,
com a chave da API (`OPENAI_API_KEY` de `lastrea/chat/.env`), digitada na tela de entrada. A chave **só serve para
entrar** (desde 30/10, lote 6, M1): mandada direto no cabeçalho de uma rota `/admin/...`, ela recebe 401, para que
quem a lesse no `.env` não agisse como administrador sem deixar a entrada na auditoria. Pelo painel, também não se
troca a senha de uma conta de administrador (essa, só no terminal: `python -m lastrea.governance.access.password`). As partes:

| Grupo no menu | Parte | O que mostra |
|---|---|---|
| O sistema agora | Visão geral | **os alertas** (o que pede atenção agora), quem está de pé (API, modelo, chat, registro, linhagem), os quatro indicadores do registro, os gráficos, **o tempo de cada etapa** e **as avaliações 👍 e 👎** |
| | Fluxo de uma pergunta | o fluxograma, de cima para baixo, com o número de consultas em cada caixa, por variante; clicando numa caixa, o que ela faz e onde está no código; escolhendo uma consulta, o caminho dela passo a passo: a busca, os trechos, a gulosa, cada controle, o valor barrado e o texto que o usuário leu |
| | Consultas | todas as consultas, com filtros, ao vivo (o painel pergunta a cada 8 s o que chegou) |
| | Usuários | as contas do chat, o que cada uma perguntou, a **senha provisória** para quem esqueceu a sua e o botão **Dados** (exportar ou apagar as consultas da pessoa) |
| | Governança | a ficha das fontes, as verificações de dados por camada, os dados de uma pessoa (LGPD), a retenção, a trilha de auditoria, a política e as métricas (seção 7) |
| | Configuração | as camadas da base, os parâmetros congelados, as variantes do chat e os algoritmos (até 29/10, no fim da visão geral) |
| A base de conhecimento | Linhagem dos arquivos | os arquivos do experimento e as etapas que os ligam, passo a passo |
| | Fontes e unidades | as 4 fontes, com o SHA-256, e as 112 unidades, com o texto de cada uma |
| O experimento do TCC | Passo a passo | as 106 perguntas do gabarito, como o experimento as respondeu, até o juiz |
| | Perguntas e resultado | os números do teste, recalculados pergunta a pergunta, e a tipologia dos erros |
| | Conferências | as sete conferências do exportador da linhagem, os parâmetros e os hashes |
| Ajuda | Como usar | os comandos e onde está cada coisa |

Os grupos "A base de conhecimento" e "O experimento do TCC" são o explorador da linhagem de 16/10
(`academic/history/explorador-html`), agora dentro do painel e lendo o `lastrea/lineage/lineage.json` pela API.

**O visual (redesenho de 29/10, `academic/docs/23`, seção 4).** Uma família de letra, a do sistema (Segoe UI no Windows); uma
cor de destaque (azul) e cores de estado só com sentido (verde, âmbar, vermelho, sempre com ícone ou palavra); o menu
lateral claro, com ícones e sem números; o topo e o menu fixos ao rolar; indicadores com o número grande, o rótulo
curto e uma nota menor; os textos de explicação mais curtos. O código continua o mesmo HTML, CSS e JavaScript (a
migração para Python fica para depois da defesa); o `lastrea/tests/test_panel_browser.py` confere as 12 partes.

**Segurança.** Só leitura, menos quatro ações, todas com confirmação na tela e anotadas na trilha de auditoria: a
senha provisória (que muda só o banco do chat), exportar e apagar os dados de uma pessoa e aplicar a retenção. A página só roda o `panel.js`
servido pela API (a CSP não deixa rodar script embutido nem `eval`) e escreve como texto tudo o que vem do registro:
uma pergunta com `<script>` aparece como texto (o `lastrea/tests/test_panel_browser.py` confere isso num Chromium). O valor
que um controle barrou aparece só aqui, nunca para o usuário comum.

## 4. O teste

`python lastrea/tests/test_system.py` (nível 4 do `verificar`, poucos segundos, sem Ollama):

1. **Equivalência.** As 106 perguntas passam pelo caminho de resposta do sistema com as respostas gravadas do modelo
   (`modelos/gravado.py`): o sistema tem de montar exatamente o contexto e a mensagem gravados e decidir igual ao
   `avaliar.julgar` do experimento, nas quatro combinações de controles. Sem o gabarito, com o tipo tirado da
   pergunta como no chat, o artefato decide igual em 105 de 106 (a exceção é a p084, "qual o CUSTO de aquisição", em
   que as regras pedem um valor em reais e o gabarito, o número 0). As regras foram escritas olhando estas mesmas
   perguntas: o número é otimista e serve para notar se uma mudança nelas piora algo.
2. **Contratos** das buscas e dos controles; uma busca nova entra sem mudar o caminho de resposta.
3. **Chave:** aleatória, guardada só como hash, comparada em tempo constante; os dois `.env` gravados e regravados;
   os nomes antigos das variáveis (`PLATAFORMA_...`) ainda valem.
4. **API:** a chave é exigida; a resposta vem com a fonte; o "não encontrei" não mostra o valor barrado; o streaming
   manda sinais de vida enquanto o modelo pensa; as tarefas de fundo do Open WebUI não chamam o modelo; o Ollama fora
   do ar vira uma mensagem clara; tudo fica no registro.
5. **Painel:** a entrada (conta de administrador, chave, link de uso único, a trava depois de 5 erros, a sessão de 12
   horas, sair), os números do fluxo de cada variante, a consulta passo a passo, os usuários e a senha provisória.
6. **Observabilidade:** o tempo de cada etapa e a execução gravados em cada consulta; o log estruturado, uma linha por
   consulta, sem e-mail nem pergunta; `/metrics` no formato do Prometheus (e 401 sem a sessão); uma avaliação 👎 no
   banco do chat ligada à consulta certa.
7. **Governança:** a ficha das fontes (e as que vencem em 2027 viram alerta); as 10 verificações de dados (um byte
   trocado num original da landing é pego); exportar e apagar os dados de uma pessoa (sem `confirmar`, só conta); a
   retenção; a trilha de auditoria, em que quem teve os dados apagados aparece só pelo pseudônimo.

O "esqueci a senha" tem o seu teste (`lastrea/tests/test_password.py`), e o painel num navegador de verdade também
(`lastrea/tests/test_panel_browser.py`, opcional). Os caminhos de falha (lote 6 do doc 21) estão no
`lastrea/tests/test_robustness.py`: dados corrompidos viram ok=False (não erro 500); depois de apagar uma pessoa, nenhum
arquivo de `lastrea/data/` guarda o e-mail dela; a fila com limite ("a base está ocupada") e a desistência; um Host
estranho recebe 400 (DNS *rebinding*); a chave só serve para entrar; o `base.py` carregado é o congelado; o 👍/👎
com textos iguais; a saída do modelo escapada no Markdown; o `exportar --saida` não grava onde o Git vê.

## 5. Limites (o que dizer se perguntarem)

- **Tempo:** na CPU, o artefato leva ~2 min por pergunta (6 chamadas); a variante só com validação, ~20 s. Uma
  consulta roda por vez (uma trava na API), porque o Ollama na CPU atende uma chamada por vez.
- **Ao vivo ≠ gravado:** com a mesma mensagem, temperatura e semente, o Ollama pode devolver um texto diferente do
  gravado (o cache e a ordem das somas em ponto flutuante: doc 12, nota 1). A regra de decisão é a mesma; a resposta
  pode não ser.
- **Uma pergunta por vez, sem histórico:** a base responde à última mensagem; "e no Tesouro Selic?" não funciona
  sozinha.
- **Perguntas de resposta curta:** percentual, valor em reais, prazo, horário, número ou sim/não, sobre as quatro
  fontes. "Como funciona o come-cotas?" tende a acabar em "Não encontrei".
- **Os controles são os do TCC**, com as mesmas falhas: a V3 confere a presença do valor no trecho citado, não o papel
  dele (a p074 lado a lado mostra isso).

## 6. Depois da defesa: onde entra cada ideia

| Ideia | Onde entra |
|---|---|
| Uma busca nova (um reranqueador, SPLADE, ColBERT) | um arquivo em `busca/` com uma classe que tenha `nome`, `descricao` e `buscar(pergunta, n)`, uma linha no `REGISTRO` de `busca/__init__.py` e uma variante em `configuration.py` (`Variante("base-reranqueada", "Base reranqueada", "...", recuperador="hibrida-reranqueada")`): ela aparece no seletor do chat |
| Um controle melhor | começado: `controles/papel.py`, o papel do valor da conclusão do TCC, com três regras auditáveis e os testes escritos antes (`lastrea/tests/test_value_role.py`); nas 106 perguntas, barra 16 dos 20 erros do tipo "valor de outra pergunta" sem barrar nenhuma das 34 respostas certas, mas o efeito de verdade só se mede num conjunto novo (`academic/research/notebooks/06`). Um controle segue o contrato `Controle` (`contracts.py`): `avaliar(gulosa, amostras, tipo, contexto, tau)` devolve `(aprovou, detalhes)`, e `detalhes["explicacao"]` é a frase que o usuário lê |
| Ver, incluir e retirar fontes pelo painel | chamar as etapas `bronze`, `silver` e `gold` do experimento a partir do painel, com uma cópia da base (o experimento continua congelado) |
| A linhagem em grafo no painel | o Neo4j (`academic/tools/neo4j`) atrás de uma rota do painel |
| Login do painel por Google ou Microsoft | o OIDC no lugar da senha do chat |
| Um classificador que decide se o Qwen busca na base ou na internet (pedido do Daniel, 21/11) | hoje a Lastrea (automático) passa toda pergunta pelo caminho do TCC e decide "do assunto ou não" pela nota BM25 mais alta (`serving/answer/conversation.py`, `LIMIAR_ASSUNTO`; ADR-0019). O classificador entra antes da busca, em `conversation.responder_automatico`: um modelo pequeno (ou o próprio embedding da pergunta contra o centroide da base) treinado com as perguntas do registro, que já guarda a `nota_assunto` de cada consulta; medido como os controles, com um gabarito de perguntas do assunto e de fora |
| Databricks | `camadas.py`: uma classe com os mesmos cinco métodos lendo tabelas Delta no Unity Catalog, num workspace pessoal (Free Edition), nunca no da empresa |

## 7. Governança e observabilidade (23/10)

Feitas depois da versão impressa do TCC, **não mudam nenhuma decisão nem número**: só leem o registro, os arquivos
da base e o banco do chat (o `test_system.py` continua provando a equivalência com o experimento). Respondem a duas
perguntas que um ambiente regulado faz a qualquer sistema em uso: *dá para confiar nos dados?* (governança) e *dá
para saber o que está acontecendo sem abrir o código?* (observabilidade).

### 7.1 A política de dados é um arquivo

`lastrea/domain/brokerage/data_policy.json`. Em vez de as regras ficarem na cabeça de alguém, ficam num arquivo que o código lê
e que o Git versiona (quem mudou, quando, por quê). Mudar uma regra é mudar o arquivo.

| Campo | O que diz | Quem lê |
|---|---|---|
| `curadoria` | quem decide que fontes entram e libera cada versão (o papel do *data steward*) | o painel |
| `fontes.<id>.dono`, `classificacao`, `recorte` | de quem é a fonte, se é pública, que parte dela entrou | a ficha das fontes |
| `fontes.<id>.dominio` (13/11) | o assunto da fonte: Imposto de renda, Garantia de depósitos ou Tesouro Direto | a estante do Início e as Fontes, que agrupam e filtram por ele |
| `fontes.<id>.revisar_a_cada_dias`, `por_que` | de quanto em quanto tempo conferir se a regra mudou (365 dias para o IRPF, que sai uma vez por ano; 90 para FGC, Tesouro e B3, que mudam sem data marcada) | a ficha e os alertas |
| `registro_de_consultas` | a finalidade, os dados pessoais guardados, onde, a **retenção (180 dias)** e os direitos do titular | a retenção e o painel |
| `eventos`, `auditoria` | onde ficam o log estruturado e a trilha, e o que cada um pode guardar | o painel |
| `alertas` | os limites de cada alerta (seção 7.4) | `observabilidade.alertas` |

**A conta da vigência**, para uma fonte: `revisar_ate = conferida_em + revisar_a_cada_dias` (a data em que a vigência
foi conferida está no manifesto da bronze). Faltando 15 dias ou menos, a situação vira "revisar em breve"; passou, vira
"vencida". Uma fonte vencida **não para** a Lastrea: vira um alerta, porque quem decide se a regra mudou é uma pessoa
olhando o site.

### 7.2 As verificações dos dados: testes unitários dos dados

O teste de código confere se o programa faz o que deve; a verificação de dados confere se **os arquivos que estão
sendo servidos** estão como deveriam, a ideia de "testes unitários para dados" (SCHELTER et al., *Automating
large-scale data quality verification*, PVLDB 11(12), 2018). `governanca.verificacoes` roda nove, uma camada por vez:

| Camada | O que confere | O que pegaria |
|---|---|---|
| Landing | o SHA-256 de cada original é o do manifesto | um original trocado ou corrompido depois da ingestão |
| Bronze | o manifesto tem fonte, URL, hash, vigência e extrator de cada ingestão | uma ingestão sem procedência |
| Silver | toda unidade tem os 9 campos do esquema | um extrator que esqueceu um campo |
| Silver | os ids são únicos | duas unidades com o mesmo id (a citação ficaria ambígua) |
| Silver | cada unidade aponta para o SHA-256 da fonte no manifesto (proveniência) | uma unidade que veio de outra versão da fonte |
| Gold | reconciliação: silver = gold + quarentena (112 = 110 + 2) | uma unidade perdida ou duplicada no caminho |
| Gold | toda unidade retida tem o motivo | uma quarentena sem explicação |
| Gold | um vetor de norma 1 por unidade publicada (110 × 1024) | embeddings desalinhados com as unidades |
| Registro | toda citação entregue aponta para uma unidade publicada (integridade referencial) | uma resposta citando o que não existe mais |

A reconciliação é a conta de sempre da engenharia de dados: o que entra numa etapa tem de sair dela, em algum lugar.
No terminal: `python -m lastrea.governance verificar` (termina com código 1 se alguma falhar, para um agendador
perceber). O `test_system.py` troca um byte de um original numa cópia da pasta e confere que a da landing falha.

### 7.3 Os dados das pessoas (LGPD)

O registro guarda dois dados pessoais: o e-mail de quem perguntou e o texto da pergunta. A Lei nº 13.709/2018 inspira
quatro coisas, todas no painel (parte 5) e no terminal:

- **Acesso** (art. 18, II): exportar, em JSON, todas as consultas de uma pessoa, com o texto que ela leu.
- **Eliminação** (art. 18, VI): apagar as consultas de uma pessoa. Sem `"confirmar": true`, a API **só conta** quantas
  seriam apagadas (o painel mostra a conta e pede a confirmação); com ele, apaga, e o e-mail dela na trilha de
  auditoria vira o pseudônimo. Desde 30/10 (lote 6, A10), o registro passa pelo `VACUUM` logo depois (sem ele, os
  bytes apagados continuavam no arquivo), o `api.log` não leva mais a pergunta nem o e-mail (só o pseudônimo) e só
  ficam as 3 cópias mais novas do banco do chat. **O que a Lastrea não apaga:** as conversas e os 👍/👎 da pessoa
  ficam no banco do Open WebUI, que a Lastrea só lê. O painel avisa, depois de apagar: elas se apagam no próprio
  chat (Painel do administrador › Usuários › a conta), e cada usuário pode apagar as conversas dele.
- **Retenção** (art. 15 e 16, o término do tratamento): o que passou de 180 dias pode ser apagado. Nada é apagado
  sozinho; o administrador aplica, e a trilha guarda quando e quantas.
- **Registro das operações** (art. 37): a trilha de auditoria (tabela `auditoria`): entradas no painel (e as
  recusadas), senhas provisórias, exportações, eliminações e retenções, com quem fez e quando.

**O pseudônimo** é `pessoa:` + os 12 primeiros caracteres do SHA-256 do e-mail em minúsculas. Ele permite contar
consultas por pessoa no log sem escrever o e-mail. A auditoria também guarda só o pseudônimo do que se digitou numa
entrada recusada (às vezes é a senha, escrita no campo do e-mail). **Limite, para dizer se perguntarem:** é uma pseudonimização
(art. 13, § 4º), não uma anonimização: quem já tem a lista de e-mails do chat recalcula o hash e acha a pessoa. Serve
para o e-mail não se espalhar por logs copiados; não esconde a pessoa de quem tem acesso ao banco do chat. O passo
seguinte seria um HMAC, com uma chave guardada fora do registro.

### 7.4 Observabilidade: eventos, métricas e alertas

Três peças, cada uma para uma pergunta (`observabilidade.py`):

- **"O que aconteceu?"** O log estruturado `lastrea/data/events.jsonl`: uma linha JSON por consulta, com o número
  dela no registro, a variante, a decisão, o motivo, as chamadas, **o tempo de cada etapa** (busca, gulosa, amostras,
  controles) e a execução (modo, modelo, τ, M, k, controles). Sem e-mail nem pergunta: um log costuma ser copiado.
- **"Quanto?"** `GET /metrics`, no formato de texto do Prometheus, com a sessão do painel ou a chave da API (um
  coletor não entra no painel; ali só há contagens): consultas por variante e decisão, motivos, chamadas, segundos
  por etapa, componentes de pé, dias até cada fonte vencer e avaliações. Todas são *gauge*, sem `_total`: as contagens
  vêm do registro, que diminui com a retenção e a eliminação, e um *counter* do Prometheus só pode crescer.
- **"O que precisa de atenção agora?"** Os alertas, no alto da visão geral, os críticos primeiro:

| Alerta | Nível | Limite (na política) | Por que esse limite |
|---|---|---|---|
| o modelo não responde | crítico | — | as perguntas receberiam um erro |
| uma verificação de dados falhou | crítico | — | a base servida não é a conferida |
| falhas técnicas nas últimas 20 | atenção / crítico | 1 / 3 | uma é acaso; três é o modelo com problema |
| "Não encontrei" nas últimas 20 (com controles) | atenção | > 60% | no teste do TCC, o artefato se absteve em 46%; muito acima, as perguntas saíram do que a base cobre |
| artefato lento | atenção | p90 > 240 s | no experimento, a média foi de 134 s |
| fonte vencida ou a vencer | atenção | 15 dias antes | a vigência é a que a política diz |
| avaliações negativas | atenção | > 30% das últimas | os usuários estão vendo erro |
| o chat não responde | atenção | — | ninguém consegue perguntar |

Os limites são pontos de partida, para ajustar com o uso; o importante é estarem escritos.

### 7.5 O retorno de quem usa (o que a Cerebras mede)

A referência do TCC é a base de conhecimento interna da Cerebras, que se mede pelo uso. O gabarito só existe no
laboratório; em uso, o sinal de qualidade que sobra é o de quem pergunta. `feedback.py` lê, sem mudar nada, as
avaliações 👍 e 👎 que o Open WebUI grava (tabela `feedback`) e liga cada uma à consulta do registro pelo texto da
mensagem (o registro guarda o texto que o usuário leu). No painel, um 👎 leva à consulta passo a passo; conferido na
fonte, um erro de verdade vira pergunta do próximo gabarito, que é como o TCC propõe medir as melhorias.

### 7.6 A tela vazia do chat

Quem abre o chat vê um aviso do escopo (de que fontes a base trata e que ela diz "Não encontrei" sem lastro) e quatro
perguntas de exemplo: os casos da demonstração (`chat/README.md`, seção 7), um entregue certo (p016), dois barrados
por controles diferentes (p074 pela consistência, p076 pela V3) e um sem resposta na base (p007). A única fonte deles é
`SUGESTOES`, em `chat/open_webui.py`. Como o `.env` do chat tem `ENABLE_PERSISTENT_CONFIG=false`, o Open WebUI relê
essas configurações a cada partida: o que se muda no painel dele vale só até o próximo reinício. Um `.env` antigo que
ainda tenha a linha `DEFAULT_PROMPT_SUGGESTIONS` vence o código (os textos são os mesmos; pode apagar a linha).

### 7.7 Comandos

```powershell
python -m lastrea.governance ficha                         # a ficha das fontes e a vigência
python -m lastrea.governance verificar                     # as 10 verificações (código 1 se alguma falhar)
python -m lastrea.governance retencao                      # quantas passaram do prazo; --aplicar apaga
python -m lastrea.governance exportar pessoa@exemplo.com --saida dados.json
python -m lastrea.governance apagar pessoa@exemplo.com --confirmar
```
