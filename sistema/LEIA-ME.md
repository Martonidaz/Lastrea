# sistema: a Lastrea em uso

É a base do TCC servida a quem vai usá-la. O usuário comum pergunta num chat (o Open WebUI, com login) e recebe a
resposta com a fonte, ou "Não encontrei" com o motivo. O administrador acompanha tudo no painel. O sistema **não
reimplementa nada do experimento**: chama as funções congeladas de `experimento/base.py` (a busca, a mensagem, os
controles), e o `testes/test_sistema.py` prova, pergunta por pergunta, que ele decide igual ao experimento. Não faz
parte das 15 páginas: é a demonstração da defesa e o começo do que vem depois dela (seção 6).

Para subir: `python -m sistema.iniciar`, na raiz do repositório (o passo a passo: `COMO_EXECUTAR.md`).

```
navegador ──► chat/ (Open WebUI, 127.0.0.1:3000): contas com senha bcrypt, Google ou Microsoft
                 │  a pergunta, no padrão da OpenAI, com a chave da API
                 ▼
              api/app.py (FastAPI, 127.0.0.1:8000): confere a chave (só o hash fica gravado)
                 │
                 ▼
              resposta/responder.py: busca ─► contexto ─► modelo ─► controles ─► decisão ──► registro.py (SQLite)
                 │                    │          │          │
              busca/            camadas.py   modelos/    controles/
                 └───── todos chamam o código congelado (congelado.py ─► experimento/base.py)

navegador ──► painel/ (127.0.0.1:8000/admin): o administrador vê o sistema agora, a base e o experimento
```

## 1. Cada arquivo

| Arquivo ou pasta | O que é | Quem chama | Rodar? |
|---|---|---|---|
| `iniciar.py` | sobe a API, o chat e o painel juntos, confere o Ollama e as chaves, abre o navegador; Ctrl+C fecha tudo | você | `python -m sistema.iniciar` (`--reproducao`, `--sem-chat`, `--sem-navegador`) |
| `configuracao.py` | os padrões (os do experimento), a leitura do `.env` e as três variantes do chat | todos | não |
| `congelado.py` | a ponte para `experimento/base.py`: importa as funções congeladas, sem copiar nada | busca, controles, modelos, resposta, camadas | não |
| `contratos.py` | o que uma busca e um controle precisam ter para entrar no sistema | quem escreve uma busca ou um controle novo | não |
| `camadas.py` | a leitura das camadas do medalhão (gold, quarentena, manifesto) e o catálogo das fontes | a API e o painel | não |
| `registro.py` | o registro das consultas, em `sistema/dados/consultas.sqlite` (fora do Git: tem e-mails e perguntas) | a API e o painel | não |
| `.env.exemplo` | o modelo do `.env` da API (o `.env` de verdade guarda o hash da chave e fica fora do Git) | o `python -m sistema.acesso` | não |
| `api/app.py` | as rotas: `/saude`, `/v1/models`, `/v1/chat/completions`, `/perguntar`, `/fontes` | o chat, os testes | pelo `iniciar` |
| `api/formato.py` | o texto que o usuário lê: o valor, a fonte com o link e a frase do trecho, ou "Não encontrei" | `api/app.py` | não |
| `api/__main__.py` | sobe só a API | você, se quiser | `python -m sistema.api` (ou `--reproducao`) |
| `resposta/responder.py` | o caminho de uma pergunta, em seis passos (seção 2) | `api/app.py` | não |
| `resposta/tipo_pedido.py` | que tipo de valor a pergunta pede (percentual, valor em reais, prazo...), para a regra V1 | `responder.py` | não |
| `busca/` | as buscas, uma por arquivo: `hibrida_rrf.py` (a do TCC), `bm25.py`, `densa.py`, e o `REGISTRO` | `api/app.py` | não |
| `controles/` | os controles, um por arquivo: `validacao.py` (C2), `consistencia.py` (C1), `papel.py` (C3, experimental) | `responder.py` | não |
| `modelos/ollama.py` | o modelo e os embeddings pelo Ollama, com as opções do experimento (só CPU) | `api/app.py` | não |
| `modelos/gravado.py` | o modo reprodução: as respostas que o experimento gravou, sem Ollama | `api/app.py`, os testes | não |
| `acesso/chave_api.py` | a chave da API: aleatória, guardada só como hash, comparada em tempo constante | `api/app.py`, o painel | não |
| `acesso/__main__.py` | gera a chave e a grava nos dois `.env` | o `iniciar` (na primeira vez) | `python -m sistema.acesso` troca a chave |
| `acesso/senha.py` | "esqueci a senha": redefine a senha de uma conta do chat no banco do Open WebUI | você; o painel (senha provisória) | `python -m sistema.acesso.senha` |
| `painel/rotas.py` | as rotas do painel: a página, a entrada e os dados (`/admin/...`) | `api/app.py` | não |
| `painel/sessoes.py` | quem entra no painel e por quanto tempo; 5 tentativas erradas travam 1 minuto | `rotas.py` | não |
| `painel/metricas.py` | as contas sobre o registro: o fluxo ao vivo, os motivos, os tempos, os dias, os usuários | `rotas.py` | não |
| `painel/estatico/` | a página do painel: `painel.html`, `painel.css` e `painel.js` (o explorador da linhagem mora dentro dele) | o navegador | não |
| `chat/` | o Open WebUI: `iniciar_chat.py`, o `.env.exemplo`, o `docker-compose.yml` e as telas da demonstração | o `iniciar` | `sistema/chat/LEIA-ME.md` |
| `dados/` | criada na primeira vez: o registro das consultas e os logs (`api.log`, `chat.log`, `ollama.log`); fora do Git | — | não |
| `__init__.py` (em cada pasta) | fazem de cada pasta um pacote Python; o de cima resume o sistema | o Python | não |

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
faz 396 chamadas em vez de 636 (o curto-circuito; a conta está no `estudo/07`).

**O tipo pedido.** A V1 confere se a resposta é um valor do tipo que a pergunta pede ("1.000.000,00" sem "R$" não é um
valor em reais). No experimento, o tipo vinha do gabarito; no chat, vem das regras de `resposta/tipo_pedido.py` sobre a
pergunta (a palavra interrogativa e o substantivo depois dela: "qual a ALÍQUOTA", "quantos DIAS"). Sem elas, tirando o
tipo da própria resposta, a V1 ficaria quase vazia: o chat teria entregado 7 respostas que o experimento barrou, 2
delas inventadas para perguntas que a base não cobre.

**As três variantes do chat** (`configuracao.py`): "Base com controles" (RAG+C+V, o artefato), "Base só com validação"
(RAG+V) e "Base sem controle" (RAG). Escolher duas no seletor do chat põe as respostas lado a lado.

## 3. O painel do administrador

`http://127.0.0.1:8000/admin`. O `iniciar` abre o painel já dentro, por um link de uso único; depois, entra-se com a
conta de **administrador** do chat (a senha é conferida no banco do Open WebUI, com o mesmo bcrypt) ou, sem o chat,
com a chave da API (`OPENAI_API_KEY` de `sistema/chat/.env`). As partes:

| Parte | O que mostra |
|---|---|
| 1. Visão geral | quem está de pé (API, modelo, chat, registro, linhagem), os números do registro, os gráficos, as camadas, os parâmetros, as variantes e os algoritmos |
| 2. Fluxo de uma pergunta | o fluxograma, de cima para baixo, com o número de consultas em cada caixa, por variante; clicando numa caixa, o que ela faz e onde está no código; escolhendo uma consulta, o caminho dela passo a passo: a busca, os trechos, a gulosa, cada controle, o valor barrado e o texto que o usuário leu |
| 3. Consultas | todas as consultas, com filtros, ao vivo (o painel pergunta a cada 8 s o que chegou) |
| 4. Usuários | as contas do chat, o que cada uma perguntou e a **senha provisória** para quem esqueceu a sua |
| 5. Linhagem dos arquivos | os arquivos do experimento e as etapas que os ligam, passo a passo |
| 6. Fontes e unidades | as 4 fontes, com o SHA-256, e as 112 unidades, com o texto de cada uma |
| 7. Passo a passo | as 106 perguntas do gabarito, como o experimento as respondeu, até o juiz |
| 8. Perguntas e resultado | os números do teste, recalculados pergunta a pergunta, e a tipologia dos erros |
| 9. Conferências | as sete conferências do exportador da linhagem, os parâmetros e os hashes |
| ? Como usar | os comandos e onde está cada coisa |

As partes 5 a 9 são o explorador da linhagem de 16/10 (`historico/explorador-html`), agora dentro do painel e lendo o
`ferramentas/linhagem/linhagem.json` pela API.

**Segurança.** Só leitura, menos a senha provisória (que muda só o banco do chat). A página só roda o `painel.js`
servido pela API (a CSP não deixa rodar script embutido nem `eval`) e escreve como texto tudo o que vem do registro:
uma pergunta com `<script>` aparece como texto (o `testes/test_painel_navegador.py` confere isso num Chromium). O valor
que um controle barrou aparece só aqui, nunca para o usuário comum.

## 4. O teste

`python testes/test_sistema.py` (nível 4 do `verificar`, poucos segundos, sem Ollama):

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

O "esqueci a senha" tem o seu teste (`testes/test_senha.py`), e o painel num navegador de verdade também
(`testes/test_painel_navegador.py`, opcional).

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
| Uma busca nova (um reranqueador, SPLADE, ColBERT) | um arquivo em `busca/` com uma classe que tenha `nome`, `descricao` e `buscar(pergunta, n)`, uma linha no `REGISTRO` de `busca/__init__.py` e uma variante em `configuracao.py` (`Variante("base-reranqueada", "Base reranqueada", "...", recuperador="hibrida-reranqueada")`): ela aparece no seletor do chat |
| Um controle melhor | começado: `controles/papel.py`, o papel do valor da conclusão do TCC, com três regras auditáveis e os testes escritos antes (`testes/test_papel.py`); nas 106 perguntas, barra 16 dos 20 erros do tipo "valor de outra pergunta" sem barrar nenhuma das 34 respostas certas, mas o efeito de verdade só se mede num conjunto novo (`estudo/06`). Um controle segue o contrato `Controle` (`contratos.py`): `avaliar(gulosa, amostras, tipo, contexto, tau)` devolve `(aprovou, detalhes)`, e `detalhes["explicacao"]` é a frase que o usuário lê |
| Ver, incluir e retirar fontes pelo painel | chamar as etapas `bronze`, `silver` e `gold` do experimento a partir do painel, com uma cópia da base (o experimento continua congelado) |
| A linhagem em grafo no painel | o Neo4j (`ferramentas/neo4j`) atrás de uma rota do painel |
| Login do painel por Google ou Microsoft | o OIDC no lugar da senha do chat |
| Databricks | `camadas.py`: uma classe com os mesmos cinco métodos lendo tabelas Delta no Unity Catalog, num workspace pessoal (Free Edition), nunca no da empresa |
