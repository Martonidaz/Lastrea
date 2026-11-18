# 33 · Plano de implementação: o Fluxo da Lastrea em 3D (do chat à fonte, nos dois atos)

> **Para quem executa:** SUB-HABILIDADE OBRIGATÓRIA: superpowers:executing-plans (o chat do Claude implementa cada
> etapa nesta sessão) ou superpowers:subagent-driven-development. Os passos usam caixas (`- [ ]`). **Uma etapa por
> vez, e o Daniel aprova cada uma antes da seguinte** (`docs/36` do Projeto, "Quem eu sou").

**Escrito em 18/11/2026 (etapa 0)** a partir do `docs/31_FLUXO_3D_DESENHO.md` (versão 5 com a seção 11 do painel). Do
plano antigo (`claude/33_PLANO_FLUXO_3D_PARTE1.md`, escrito para a versão 4) ficaram os contratos das tarefas 2 a 4: os
identificadores da tela, o modelo dos testes no navegador e o Three.js. A tarefa 1 antiga (a coleta separada,
`coletar_analitico.py`) **saiu**: o analítico agora vem da própria consulta ao vivo (etapa 3).

**Objetivo:** a página `/admin/fluxo`, servida pela API, mostra à banca, em 30/11, uma consulta de verdade da mensagem no
chat até o arquivo de origem, em três visões e dois atos, com as cinco variantes no chat.

**Arquitetura:** a API ganha duas variantes, a consulta em andamento na memória e um analítico gravado ao lado do
registro, sem mudar o `responder.py`. A página é estática (HTML, CSS e módulos JavaScript sem compilação), lê as rotas
`/admin/…` com a sessão do painel e separa três camadas: os dados (`fluxo-dados.js`, sem tela, que monta a consulta, os
nós, as paradas e os passos), a tela (`fluxo.js`: seletores, player, texto de apoio, teclas) e a cena (`fluxo-cena.js`,
o Three.js).

**Tecnologias:** Python 3.13 e FastAPI (o que a API já usa); JavaScript em módulos, sem compilação; Three.js 0.170.0
copiado (`build/three.module.min.js`, um arquivo só, sem importações e sem `eval` nem `new Function`, conferido na etapa
0); Playwright nos testes. **Nenhuma dependência Python nova**: o `requirements.txt` não muda.

**Especificação:** `docs/31_FLUXO_3D_DESENHO.md`. Leia antes de cada etapa.

## O que a etapa 0 achou no código (e que muda o plano)

| # | O que o prompt ou o doc 31 dizem | O que o código diz | O que o plano faz |
|---|---|---|---|
| 1 | O `painel.js` e o `test_painel_navegador.py` não mudam | O Fluxo da consulta do painel inventa as duas variantes que o chat não tinha: `fcCaminhos()` acrescenta `llm` (sempre) e `rag-c` (se nenhuma variante só com consistência existir) com "fora do chat" (`painel.js`, linhas 751 a 759). O teste clica em `button[data-fcv=rag-c]` e confere "fora do chat" (`test_painel_navegador.py`, linhas 613 a 631). **Conferido:** com a RAG+C em `VARIANTES`, o teste do navegador falha em `waiting for locator("#fc-variantes button[data-fcv=rag-c]")`. Com o LLM puro, o painel mostraria dois botões de modelo puro, um deles dizendo "fora do chat" | **Decisão 1** (abaixo) |
| 2 | Os 17 arquivos de `plataforma/` do fecho do estudo 2 não mudam | Os 17 estão congelados com os caminhos `sistema/...`, que só existem no ramo `tcc16-objetividade`. Neste ramo, 12 deles já mudaram desde 05/11 (a reorganização), o `test_fecho_estudo2.py` é **pulado** pelo `verificar.py` (linhas 76 a 80) e o `configuracao.py`, que a etapa 1 tem de mudar, é um dos 17 | A regra não se aplica a este ramo. Nada muda no `tcc16-objetividade` |
| 3 | O LLM puro passa pelo `consultar` | O `responder()` sempre busca (`responder.py`, linha 86) e não pode mudar | O LLM puro ganha um caminho próprio e curto, `servico/resposta/sem_base.py` (etapa 1) |
| 4 | Com a fila longa, "respondida só com a validação" | `leve()` (`app.py`, linhas 260 a 265) tira a consistência e procura a variante que sobra. Para a RAG+C, sobra a RAG (sem portão nenhum), e o aviso diria "só com a validação", o que é falso | A RAG+C não se degrada (**decisão 3**) |
| 5 | A frase da consistência começa por "Conferindo" | `AVISO_CONTROLE["consistencia"]` é "Comparando as tentativas com a resposta." (`responder.py`, linha 31) | A tabela de frases tem "Comparando" (doc 31, seção 6, corrigido) |
| 6 | A resposta do LLM puro é "sem lastro" | `formato.texto` diria "Fonte: o modelo não indicou um trecho válido." e, numa abstenção, "o modelo leu os trechos..." (`formato.py`, linhas 79 e 120) | O `formato.texto` ganha `sem_base` (etapa 1; doc 32) |
| 7 | CSP na linha 76 e rota dos estáticos na 271 do `rotas.py` | A CSP está nas linhas 73 a 75 (a 76 é o `SEGURANCA`); a rota, na 269 | Só a referência |
| 8 | O Daniel trabalha em `C:\Lastrea` | O `docs/16` (commit `072545c`, "a pasta e o ambiente do computador do Daniel") manda `cd C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea` e `C:\venvs\tcc\Scripts\Activate.ps1` | **Decisão 4**, para a etapa 8 |
| 9 | O Three.js tem SHA-256 começando por `08fd7545d13d2c7f` | Conferido no pacote `three@0.170.0` do npm: `08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7`, 691.648 bytes | O teste confere o SHA-256 inteiro |
| 10 | A RAG+C decide igual ao experimento | Já conferido: o `test_sistema.py` roda a combinação `A1` (`CONJUNTOS`, linha 109) nas 106. Falta o LLM puro (`B0`) | A etapa 1 acrescenta o `B0` |

## Decisões pendentes (do Daniel)

1. **O painel e as variantes novas (bloqueia a etapa 1).**
   - **A (recomendada):** mudar o mínimo no `painel.js` (`fcCaminhos()`, cerca de 4 linhas: o modelo puro vem da API
     quando a variante não tem busca, e os botões falsos `llm` e `rag-c` só aparecem se a API não tiver as variantes)
     e, no `test_painel_navegador.py`, as linhas 613 a 631 (os ids passam a ser os reais, e as duas deixam de estar
     "fora do chat"). Duas linhas no doc 32. O painel continua dizendo a verdade e ganha os números das duas.
   - **B:** não mexer no painel: o `/admin/estado` esconde as duas variantes novas do painel. O teste passa, mas o
     painel diria "fora do chat" sobre variantes que estão no chat. Não recomendo: é informação falsa na tela.
   - **C:** desistir da P5: o LLM puro e a RAG+C ficam fora do chat e só aparecem no ato 1. O ato ao vivo mostra três
     variantes.
2. **Os *tokens* no `fluxo.css` (etapa 4).**
   - **A (recomendada):** o `fluxo.html` carrega o `painel.css` e, depois, o `fluxo.css`, que só usa `var(--…)` e
     classes com o prefixo `fx-`. O painel não muda, e as fontes e o `body` saem iguais aos do painel.
   - **B:** separar as linhas 14 a 33 do `painel.css` num `tokens.css`, que os dois importam. É uma mudança no painel
     (doc 32), e o `test_painel_navegador.py` confere o contraste depois dela.
3. **A RAG+C com a fila longa (etapa 1).** Recomendo que ela **não se degrade**: sem a consistência, ela vira a RAG,
   sem portão nenhum. A alternativa é degradar para a RAG com um aviso que diga isso ("respondida sem conferir").
4. **A pasta e o ambiente do `docs/16` (etapa 8).** O roteiro diz `C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea`
   com `C:\venvs\tcc`, e o prompt diz `C:\Lastrea`. Qual é o do computador da apresentação?

## Regras gerais (valem para todas as etapas)

- Ramo `tcc18-plataforma`. Um commit por passo que funciona, com a mensagem "Fluxo 3D: …" em português e as duas linhas
  de atribuição do fim. Antes de cada commit: `python testes/verificar.py` termina em "tudo ok" e `git status` não tem
  segredo. `git push` ao fim de cada etapa **aprovada**. Nenhum PR nem merge sem o Daniel pedir.
- **Não mudam:** `pesquisa/estudo1/` (o nível 0 confere o SHA-256); `plataforma/servico/resposta/responder.py`; o
  `painel.js` e o `test_painel_navegador.py`, salvo pela decisão 1. A CSP (`rotas.py`, linhas 73 a 75) não muda.
- Toda mudança num arquivo que já existia ganha uma linha no `docs/32_FLUXO_3D_MODIFICACOES.md` no mesmo commit.
- Testes antes do código. Os testes são scripts que terminam em "tudo ok" (não é pytest). O `testes/test_fluxo3d.py`
  segue o `test_painel_navegador.py`: sobe a API no modo reprodução numa porta livre, com o banco numa pasta temporária,
  entra pelo `POST /admin/entrar` com a chave e, no navegador, pelo formulário do `/admin`. Depois, `page.goto("/admin/fluxo")`
  na mesma aba: a sessão está em `sessionStorage['lastrea-sessao']` (`painel.js`, linha 78). Sem o Playwright, a parte
  do navegador é pulada com a palavra "pulada".
- No Playwright, só `expect`, seletores e `page.evaluate`; **nunca** `wait_for_function("...")`, que a CSP barra.
- Todo texto que vem da API entra por `textContent`, nunca por `innerHTML`. Nada da internet em tempo de execução;
  nenhum `eval`; os módulos se importam por caminho relativo (`./three.module.min.js`), sem mapa de importação.
- Nenhum número inventado. Todo número na tela leva a origem: "desta consulta", "no experimento" ou "calculado depois,
  \<data e hora\>". O que falta aparece como "não registrado nesta consulta", "não registrado no experimento: veja no
  ato ao vivo" ou "não calculado".
- A página pode citar o TCC 24 (Figura, Quadro, Equação). O `sem_referencia_ao_texto` do painel não se aplica a ela.
- A identidade do painel (doc 31, seção 11): só o escuro; estado sempre com ícone e palavra (✓ entregue, ! barrada,
  ✕ erro, – fora da variante); data sempre com hora ("sáb 07/11, 14h31"); a cena sem texturas, sem sombras e sem
  pós-processamento; com `prefers-reduced-motion`, só opacidade.
- Telas de 1366 × 768 e 1920 × 1080. Celular fora.
- Ao fim de cada etapa: a explicação linha a linha das partes novas, as capturas (quando houver tela), o commit, as
  linhas do doc 32 e uma entrada "Andamento de \<data\>" no começo do `docs/11`. **Parar para a aprovação.**

## Foco da revisão

O que a especificação implica, nenhum caso feliz exercita e mais provavelmente quebra na mão de quem usa. Cada linha
tem o teste na etapa que é dona do código.

1. **O Ollama cai no meio do ato ao vivo**, depois de a página já mostrar a consulta "em andamento": o andamento não
   pode ficar preso. A consulta vem da reserva, e a faixa vai para `--atencao` com o aviso. Etapa 2 (a rota) e etapa 7
   (a faixa).
2. **A sessão do painel vence no meio da apresentação** (401 numa rota): aparece `#aviso-sessao` com o link para
   `/admin`, e a tela não fica em branco. Etapa 4.
3. **Uma consulta com HTML na pergunta ou na resposta** (a de XSS que o `test_painel_navegador.py` insere): aparece como
   texto em todas as visões, e nenhum elemento nasce dela. Etapa 5.
4. **Apagar as consultas de uma pessoa (LGPD) deixa o analítico dela para trás**: as linhas do `analitico.jsonl` das
   consultas apagadas somem junto, e a retenção faz o mesmo. Etapa 3.
5. **O Ollama ao vivo devolve as probabilidades num formato diferente, ou não devolve**: a consulta responde igual, o
   analítico grava `tokens: null` com o aviso, e os passos "palavra a palavra" e "temperatura" dizem "não registrado
   nesta consulta". Etapa 3 e etapa 6.

---

## Etapa 1 · As variantes novas (qui 19/11)

**Depende da decisão 1** (e da 3).

**Arquivos:**
- Modificar: `plataforma/configuracao.py` (o campo `recuperador` aceita `None`; duas linhas em `VARIANTES`)
- Criar: `plataforma/servico/resposta/sem_base.py`
- Modificar: `plataforma/api/app.py` (`criar_app`: a conferência das linhas 241 a 244; `leve`, `custo_de`,
  `pela_reserva` e `consultar`: o caminho sem busca; a chamada a `formato.texto`)
- Modificar: `plataforma/api/formato.py` (`texto` e `porque` com `sem_base`)
- Modificar: `plataforma/servico/modelos/gravado.py` (as respostas `sem_base`)
- Modificar, pela decisão 1 A: `plataforma/painel/estatico/painel.js` (`fcCaminhos`) e `testes/test_painel_navegador.py`
  (linhas 613 a 631)
- Teste: `testes/test_sistema.py`

**Interfaces:**
- Produz:
  - `Variante.recuperador: str | None = "hibrida"`; `None` quer dizer "sem busca" (o LLM puro).
  - Em `VARIANTES`, **acrescentadas no fim** (o `VARIANTES[0]` é o padrão do `/perguntar`, e o `test_fila.py` usa o
    `VARIANTES[1]`): `Variante("modelo-sozinho", "Modelo sozinho (LLM)", <descrição>, recuperador=None, controles=())`
    e `Variante("base-so-consistencia", "Base só com consistência (RAG+C)", <descrição>, controles=("consistencia",))`.
  - `sem_base.responder_sem_base(pergunta: str, chamar, aviso=None) -> Resultado` (o `Resultado` do `responder.py`):
    uma chamada com `base.PROMPT_SEM_BASE`, `base.mensagem(pergunta, [])`, T = 0 e semente 2026; entrega se a saída lida
    tem `status == "RESPONDE"` (a regra do B0 no `avaliar.julgar`, linha 96); `motivo` `"nao_consta"` ou
    `"falha_tecnica"`; `contexto = busca = []`; `citacao = None`; `etapas = {"gulosa": s}`; o tipo como no
    `responder` (`tipo_pedido.classificar`, senão `base.inferir_tipo`). Avisa uma frase só, que começa por
    **"Perguntando ao modelo sozinho"** (a etapa 2 a trava).
  - `formato.texto(resultado, fontes, com_controles, indice=None, sem_base=False) -> str`. Com `sem_base` e entregue:
    "Fonte: nenhuma. O modelo respondeu com o que sabe, sem a base: nada liga esta resposta a uma fonte." e a linha
    *Sem controle*. Com `sem_base` e não entregue por `nao_consta`: "o modelo, sem a base, disse que não sabe".
  - `Gravacao.chamar` responde também às chamadas `sem_base` (o `sistema` tem de ser o `PROMPT_SEM_BASE` delas).
- Consome: `base.PROMPT_SEM_BASE` (`base.py`, linha 662), `base.mensagem` (677), `responder.ler` e `responder.Resultado`.

- [ ] **Passo 1: o teste que falha** (`test_sistema.py`). Ao lado do laço de `CONJUNTOS` (linhas 109 a 128), o B0:
  ```python
  for q in perguntas:
      r = responder_sem_base(q["pergunta"], gravacao.chamar)
      sem = vigentes[(q["id"], "sem_base")][-1]
      assert r.entregou == julgadas[q["id"]]["entrega"]["B0"], q["id"]
      assert r.gulosa == base.ler_saida(sem) and r.contexto == [] and r.chamadas == 1, q["id"]
  ```
  Na API (seção 4): `/v1/models` lista 6 variantes; a p032 responde **2 dias úteis** nas cinco do doc 31; no
  `modelo-sozinho`, a p032 traz "Fonte: nenhuma" e não traz "Conferido"; na `base-so-consistencia`, a p074 é barrada
  pela regra C (como na RAG+C+V). Na fila: `leve(base-so-consistencia)` é `None` (decisão 3). A conferência da linha
  162 aceita `recuperador is None`.
- [ ] **Passo 2:** `python testes/test_sistema.py` falha em `ImportError` de `sem_base`.
- [ ] **Passo 3:** implementar o `sem_base.py`, o `gravado.py`, o `configuracao.py`, o `formato.py` e o `app.py`. No
  `consultar` e no `pela_reserva`: `r = responder_sem_base(...) if variante.recuperador is None else responder(...)`.
  `custo_de` do LLM puro: `custo_estimado(0, False)`. `leve()` só devolve uma variante que ainda tenha a validação.
- [ ] **Passo 4:** pela decisão 1 A, o `fcCaminhos()` e as linhas 613 a 631 do teste do navegador; nas 5 variantes do
  Fluxo da consulta, os caminhos apagados continuam os da linha 616 (o modelo puro apaga a busca, o contexto e os
  portões; a RAG+C apaga as validações), e nenhuma diz "fora do chat".
- [ ] **Passo 5:** `python testes/verificar.py` em "tudo ok". O `test_roteiro.py` continua passando (as linhas dele não
  mudam).
- [ ] **Passo 6:** as linhas do doc 32 e os commits: "Fluxo 3D: o LLM puro e a RAG+C no chat (P5)" (código e teste) e,
  se a decisão 1 for a A, "Painel: o Fluxo da consulta lê as variantes da API" (painel e teste do navegador).
- [ ] **Passo 7 (do Daniel):** no computador dele, `git pull`, subir a API sem `--reproducao` e perguntar a p032 no
  "Modelo sozinho (LLM)" pelo chat. É a primeira prova ao vivo da P5.

## Etapa 2 · O andamento (sex 20/11)

**Arquivos:**
- Criar: `plataforma/servico/andamento.py`
- Modificar: `plataforma/api/app.py` (`Estado.andamento`; o `consultar` anota as frases)
- Modificar: `plataforma/painel/rotas.py` (`GET /admin/fluxo/andamento`)
- Modificar: `testes/verificar.py` (o `test_fluxo3d.py` no nível 4, **antes** do `test_painel_navegador.py`)
- Criar: `testes/test_fluxo3d.py` (seção 1)

**Interfaces:**
- Produz:
  - `andamento.FRASES: tuple[tuple[str, str], ...]`, nesta ordem de conferência: `("Buscando a pergunta", "busca")`,
    `("Achei", "modelo")`, `("Perguntando ao modelo sozinho", "modelo")`, `("Tentativa", "amostra")`,
    `("O modelo respondeu", "portoes")`, `("Perguntando de novo", "amostras")`, `("Conferindo", "portao")`,
    `("Comparando", "portao")`.
  - `andamento.etapa_da_frase(frase: str) -> str | None` (o começo da frase).
  - `class Andamento` (com uma trava): `comecar(pergunta: str, variante: str, fila_s: float) -> None`;
    `anotar(frase: str) -> None`; `terminar(consulta: int | None) -> None`; `agora() -> dict`, que devolve
    `{"andamento": {"pergunta", "variante", "desde", "fila_s", "etapas": [{"etapa", "frase", "em"}]} | None,
    "ultima": int | None, "na_fila": int}`. Os horários em ISO 8601 com o fuso (`em`), como o registro grava.
  - `Estado.andamento: Andamento`. No `consultar`, depois de ganhar o lugar na fila: `comecar(...)`; o `aviso` passa a
    anotar e depois repassar a frase ao chat; no `finally`: `terminar(ident ou None)`. Sem a pergunta no log (LGPD).
  - `GET /admin/fluxo/andamento` (com `exigir_admin` e `sem_cache`) → `estado.andamento.agora()`, mais `na_fila`.
- Consome: `responder.AVISO_CONTROLE` e as frases do `responder()` (linhas 85, 91, 100, 109 e 120).

- [ ] **Passo 1: o teste que falha** (seção 1, sem navegador):
  - **as frases travadas:** com a gravação, roda o `responder` com as variantes RAG+C+V, RAG+C e RAG+C+V+P na p074 e
    na p016, e o `responder_sem_base` na p032, juntando todas as frases do `aviso`; cada uma tem
    `etapa_da_frase(f) is not None`, e a mensagem do `assert` diz a frase que não caiu em etapa nenhuma. Cada frase de
    `AVISO_CONTROLE` também.
  - **a rota:** sem sessão, 401. Uma consulta pelo `TestClient` com um `chamar` que espera um `threading.Event`: durante
    a espera, `andamento.etapas[-1].etapa == "modelo"` e a pergunta é a mandada. Depois, `andamento is None` e
    `ultima` é o id do registro.
  - **o Ollama cai durante a consulta** (foco 1): um `chamar` que levanta `OSError`. A consulta sai pela reserva, e
    depois `andamento is None` e `ultima` é o id.
- [ ] **Passo 2:** falha em `ModuleNotFoundError: plataforma.servico.andamento`.
- [ ] **Passo 3:** implementar.
- [ ] **Passo 4:** `python testes/test_fluxo3d.py` e `python testes/verificar.py` em "tudo ok".
- [ ] **Passo 5:** doc 32 e commit "Fluxo 3D: a consulta em andamento (GET /admin/fluxo/andamento)".

## Etapa 3 · O analítico ao vivo (sex 20/11)

**Arquivos:**
- Criar: `plataforma/servico/analitico.py`
- Modificar: `plataforma/api/app.py` (`montar_estado` ao vivo usa a chamada com probabilidades; o `consultar` junta as
  chamadas e grava o analítico depois do registro)
- Modificar: `plataforma/painel/rotas.py` (`GET /admin/fluxo/analitico`)
- Modificar: `plataforma/linhagem/registro.py` (`apagar_usuario` e `apagar_antes` levam junto as linhas do analítico)
- Teste: `testes/test_fluxo3d.py` (seção 2)

**Interfaces:**
- Produz:
  - `analitico.montar_chamada(cfg, top: int = 20) -> chamar(sistema, usuario, temperatura, semente) -> dict`: o mesmo
    corpo do `base.montar_chamada` (`base.py`, linha 686), com o `SO_CPU`, mais `"logprobs": True` e
    `"top_logprobs": top` no nível de cima do pedido. Quem decide continua lendo só `message.content`.
  - `analitico.Gravador(chamar)`: um `chamar` que guarda, por chamada, `{"temperatura", "semente", "conteudo",
    "tokens", "tokens_lidos", "tokens_gerados", "leitura_s", "geracao_s"}`. `tokens` é a lista
    `[{"token", "logprob", "alternativas": [{"token", "logprob"}]}]` ou `None` se a resposta não trouxer `logprobs`.
    O `.chamadas` é a lista, e o `.limpar()` a esvazia.
  - `analitico.analisar(pergunta: str, indice, chamadas: list[dict], embedder=None) -> dict`: `{"termos",
    "bm25": [{"id", "nota", "parcelas"}] (as 20 primeiras), "cosseno": [{"id", "cos"}] (todas as publicadas, com o
    desempate do `Indice.densa`) | None, "rrf": [{"id", "pos_bm25", "pos_densa", "rrf"}] (as 20 primeiras),
    "chamadas", "aviso": str | None}`. O BM25 sai do `notas_bm25` (`exportar_linhagem.py`, linha 149); o RRF, do
    `base.rrf` sobre a BM25 e a densa; `cosseno` é `None` sem o `embedder` (o modo demonstração), e o `aviso` diz por quê.
  - `analitico.gravar(arquivo: Path, consulta: int, calculado_em: str, dados: dict) -> None` acrescenta uma linha
    inteira (o texto é montado antes de abrir o arquivo). `analitico.ler(arquivo, consulta: int) -> dict | None` devolve
    a linha mais nova daquela consulta. `analitico.apagar(arquivo, consultas: set[int]) -> int` reescreve o arquivo sem
    elas. `analitico.ARQUIVO(cfg) = cfg.banco.parent / "analitico.jsonl"`. **Sem a pergunta nem o e-mail na linha.**
  - `GET /admin/fluxo/analitico?consulta=<id>` → `{"analitico": dict | None}`. `GET /admin/fluxo/analitico?pergunta=pNNN`
    (o ato 1) → `analisar(texto da pergunta, indice, [], embedder do estado ou None)`, sem gravar.
- Consome: `base.rrf`, `notas_bm25`, `base.SO_CPU`, `estado.indice.embedder`.

- [ ] **Passo 1: o teste que falha** (seção 2, com dublês):
  - `montar_chamada`: com um servidor HTTP de mentira (`http.server`, numa thread), o corpo recebido tem
    `logprobs is True`, `top_logprobs == 20`, `format == base.ESQUEMA` e as `options` do experimento.
  - `analisar` com um `embedder` que devolve o vetor de `TD:s13.1` tirado do índice de verdade (os vetores da Gold):
    `cosseno[0] == {"id": "TD:s13.1", "cos": ≈1}`, `len(cosseno) == 110`; `bm25[0]` e as parcelas da p076 iguais às do
    `linhagem.json`; a ordem do `rrf` igual a `base.rrf([bm25 inteira, densa inteira])[:20]`.
  - `Gravador` com uma resposta que traz `logprobs` e outra sem: na primeira, `tokens[0]["alternativas"][1] ==
    {"token": "1", "logprob": -4.1}`; na segunda, `tokens is None`, e a consulta continua (foco 5).
  - pela API, com um `chamar` de mentira no lugar do Ollama: depois de uma consulta, `GET
    /admin/fluxo/analitico?consulta=<id>` traz as 6 chamadas da RAG+C+V e nenhuma linha do arquivo tem o e-mail nem a
    pergunta. `POST /admin/usuarios/apagar` com `confirmar` apaga a linha (foco 4).
  - no modo demonstração, `?pergunta=p032` traz `cosseno is None` e o `aviso`.
- [ ] **Passo 2:** falha em `ModuleNotFoundError: plataforma.servico.analitico`.
- [ ] **Passo 3:** implementar. O analítico é gravado **depois** do registro e dentro de um `try`: um erro nele vai para
  o log e nunca derruba a resposta.
- [ ] **Passo 4:** `python testes/verificar.py` em "tudo ok" (o `test_robustez.py` confere que nenhum arquivo de
  `plataforma/dados/` guarda o e-mail depois de apagar a pessoa).
- [ ] **Passo 5:** doc 32, commit "Fluxo 3D: o analítico de cada consulta ao vivo (probabilidades, cosseno, BM25, RRF)"
  e o `git push` depois da aprovação.
- [ ] **Passo 6 (do Daniel, no computador dele, com o Ollama):** uma consulta da p076 na RAG+C+V pelo chat e, depois,
  `Invoke-RestMethod` no `/admin/fluxo/analitico?consulta=<id>` (o comando exato vai na entrega da etapa). A saída
  responde às três perguntas da seção 7 do doc 31 e decide o capítulo Modelo da etapa 6.

## Etapa 4 · A página e a visão geral (sáb 21/11)

**Depende da decisão 2.**

**Arquivos:**
- Modificar: `plataforma/painel/rotas.py` (`ARQUIVOS`, linha 70; `GET /admin/fluxo`, depois da rota dos estáticos)
- Criar: `plataforma/painel/estatico/fluxo.html`, `fluxo.css`, `fluxo.js`, `fluxo-dados.js`, `fluxo-cena.js`
- Criar: `plataforma/painel/estatico/three.module.min.js` e `three-LICENSE.txt` (o `LICENSE` do pacote)
- Teste: `testes/test_fluxo3d.py` (seção 3, no navegador)

**Interfaces:**
- Produz:
  - `GET /admin/fluxo` → `fluxo.html`, com `SEGURANCA` e `Cache-Control: no-cache` (pública como a `/admin`; os dados
    pedem a sessão). `ARQUIVOS` ganha os cinco arquivos novos (os `.js` como `text/javascript; charset=utf-8`) e a
    licença.
  - **O contrato da tela** (os identificadores que os testes usam):
    - `#faixa-ato[data-ato="experimento|ao-vivo|reserva|degradada"]`, com o texto do doc 31, seção 3;
    - `#aviso-sessao` (escondido; com um link para `/admin`);
    - `#atos` (dois botões, `data-ato="experimento"` e `data-ato="ao-vivo"`);
    - no ato 1, `#pergunta-exp` (um `<select>` com as 106) e `#variante` (um `<select>` com as variantes de
      `/admin/estado`); no ato 2, `#consultas` (as consultas do registro, a mais nova primeiro) e `#consulta-nova`
      (escondido);
    - `#visoes` (três botões, `data-visao="geral|fonte|modelo"`, com `aria-pressed`), `#alternar-apoio`, `#palco`,
      `#sem-webgl` (escondido), `#resumo` (o lado da visão geral), `#apoio` (o texto de apoio das outras duas),
      `#capitulos` (`<ol>`), `#passos` (`<ol>`), `#voltar` e `#avancar`;
    - `body[data-visao]`, `body[data-passo]`, `body.sem-apoio`;
    - no `#palco`: `canvas`; `data-pecas`, `data-fontes`, `data-animando="0|1"`; um `.rotulo[data-no][data-estado]`
      por peça, posicionado pela projeção 3D, com `data-estado` em `aceso|entregue|barrada|erro|fora|nao-rodou` e o
      ícone e a palavra no texto.
  - Teclas: 1, 2 e 3 (as visões), → e ← (um passo), H (o texto de apoio).
  - `fluxo-dados.js` (sem tocar na página, para ser testável):
    - `deExperimento(linhagem, perguntaId, varianteId, estado) -> Consulta`;
    - `deRegistro(consulta, analitico, estado, linhagem) -> Consulta`;
    - `nosDaVisaoGeral(c: Consulta, estado) -> No[]`, com `No = {id, titulo, camada, estado, detalhe, origem}`. Os `id`
      do caminho: `chat`, `api`, `fila`, `busca`, `contexto`, `modelo`, um por portão da variante (`V1`, `V2`, `V3`,
      `C`, `P`; um portão desconhecido entra com o próprio nome), `resposta` e `registro`. Os da linhagem: `gold`,
      `silver`, `bronze`, `landing` e um `fonte:<id>` por fonte de `/admin/estado`.
    - `Consulta = {ato, pergunta, variante: {id, nome, busca, controles}, decisao: {entregou, valor, motivo,
      explicacao}, busca: {termos, bm25, densa, hibrida} | null, contexto: [{id, rotulo}], chamadas, portoes: [{nome,
      aprovou, medida, limiar}], citacao: {id, fonte} | null, execucao: {reserva, degradada, fila_s} | null}`.
  - `fluxo-cena.js`: `criarCena(palco, {estado, linhagem}) -> {mostrarGeral(nos), mostrarParadas(paradas, passo,
    animar), mostrarPassos(passos, passo, animar), redimensionar()}`. As cores vêm de `getComputedStyle` sobre os
    *tokens*; as cores das fontes, de uma paleta por posição (`--irpf`, `--fgc`, `--td`, `--b3` e, depois, as sete dos
    tipos de pergunta). Sem WebGL, `#sem-webgl` aparece, e o resumo, o player e o texto continuam funcionando.
- Consome: `/admin/estado`, `/admin/linhagem`, `/admin/consultas`, `/admin/consultas/{id}`, `/admin/fluxo/andamento`,
  `/admin/fluxo/analitico`.

- [ ] **Passo 1: o teste que falha** (seção 3):
  - pela API: `/admin/fluxo` com 200, `<title>Fluxo da Lastrea</title>` e a CSP; cada arquivo novo com 200;
    `/admin/estatico/../rotas.py` com 404; o SHA-256 do `three.module.min.js` igual a
    `08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7`.
  - no navegador (1366 × 768): entra pelo `/admin` e vai ao `/admin/fluxo`; `#faixa-ato[data-ato=experimento]` com
    "Dados do experimento"; `#visoes [data-visao=geral][aria-pressed=true]`. Com a p076 na RAG+C+V:
    `.rotulo[data-no=V3][data-estado=barrada]` com "!" e "barrada"; `C` com `nao-rodou`; `resposta` com o estado barrada.
    Com a p032 no `modelo-sozinho`: `busca`, `contexto` e `V1` com `fora`. Na RAG+C: `V1` a `V3` com `fora`. O `#resumo`
    tem a pergunta, o motivo e a origem "no experimento".
  - `#palco[data-fontes="4"]`; nada no console nem na CSP (`problemas == []`); a página não rola em 1366 × 768.
  - **a sessão vence** (foco 2): `POST /admin/sair` com o token da página e um clique em `#atos [data-ato=ao-vivo]`:
    `#aviso-sessao` visível, com o link para `/admin`.
- [ ] **Passo 2:** falha em 404 no `/admin/fluxo`.
- [ ] **Passo 3:** copiar o Three.js e a licença (do `npm pack three@0.170.0`, conferindo o SHA-256). Implementar as
  rotas, o esqueleto, o `fluxo-dados.js` da visão geral, a cena da visão geral e o resumo.
- [ ] **Passo 4:** `python testes/verificar.py` em "tudo ok" (o `test_painel_navegador.py` também lê a lista
  `ARQUIVOS`). As capturas da visão geral (p076, p074 e p032), olhadas uma a uma antes de mandar.
- [ ] **Passo 5:** doc 32 e commit "Fluxo 3D: a página e a visão geral".

## Etapa 5 · Da resposta à fonte (dom 22/11)

**Arquivos:** `fluxo-dados.js` (`paradasDaFonte`), `fluxo.js` (o player e o texto de apoio), `fluxo-cena.js`
(`mostrarParadas`), `fluxo.css`; teste na seção 4.

**Interfaces:**
- Produz: `paradasDaFonte(c: Consulta, linhagem, estado) -> Parada[]`, com `Parada = {id, titulo, campos: [[rotulo,
  valor, origem]], oque, quando, onde, quem, aviso: string | null}`. Os `id`, nesta ordem: `resposta`, `portao`,
  `chamada`, `trecho`, `busca`, `gold`, `silver`, `bronze`, `landing`, `fonte` (doc 31, seção 4.3). Sem portão ligado e
  entregue, `portao` não entra. **No LLM puro**, a lista termina em `chamada`, com o aviso "resposta sem lastro: o
  modelo respondeu com o que sabe, e nada a liga a uma fonte". **Numa abstenção**, termina em `trecho` com os trechos
  lidos e o aviso. `origem` em `"consulta"`, `"experimento"`, `"calculado"` ou `null` ("não registrado nesta
  consulta").
- O contrato da tela: `#passos li[data-parada]`, um por parada **já alcançada**, com `aria-current="step"` na atual;
  `#apoio h2` com o título; `#apoio [data-campo=oque|quando|onde|quem]`; `#apoio .origem` em cada número;
  `#apoio .aviso`. Clicar num item de `#passos` volta àquela parada. `#palco[data-pecas]` é igual ao passo.

- [ ] **Passo 1: o teste que falha** (seção 4), com as asserções da tarefa 3 do plano antigo adaptadas aos dados do
  experimento: a p076 na RAG+V (nasce com 1 peça e "9h30"; → "V3"; dez paradas; a fonte "Regras do Tesouro Direto"
  com o SHA-256 que começa por `cff110cc2564`; o trecho "T2" e `TD:s13.1`; a busca em "2ª"; a Bronze com
  `td-regras.htm`; ← volta à Silver; H recolhe e volta o apoio); a p016 com "0,20%"; a p032 no `modelo-sozinho`
  (termina em `chamada`, com "sem lastro"); a p012 na RAG+C+V (a abstenção: o modelo disse NAO_CONSTA; termina em
  `trecho`, com os trechos lidos). No ato 2, **a
  consulta com HTML** (foco 3): nenhum `img` nem `b[onmouseover]` em `#apoio`, `#resumo` ou `#palco`, e "não
  registrado nesta consulta" onde faltar dado. `problemas == []`.
- [ ] **Passo 2:** falha em `#passos li` com 0 itens.
- [ ] **Passo 3:** implementar.
- [ ] **Passo 4:** `python testes/verificar.py` em "tudo ok"; as capturas das dez paradas da p076, olhadas.
- [ ] **Passo 5:** commit "Fluxo 3D: da resposta à fonte, parada por parada".

## Etapa 6 · Como o modelo responde (qua 25/11)

**Arquivos:** `fluxo-dados.js` (`passosDoModelo` e as contas), `fluxo.js`, `fluxo-cena.js` (`mostrarPassos` e a
montagem durante a espera), `fluxo.css`; teste na seção 5.

**Interfaces:**
- Produz:
  - `passosDoModelo(c: Consulta, estado) -> Passo[]`, com `Passo = {capitulo, id, titulo, texto, equacao: {nome,
    formula, conta, resultado} | null, origem}`. Os capítulos e passos do doc 31, seção 4.4: **29 na RAG+C+V do ato
    ao vivo, 28 no ato 1** (sem a fila); 26 na RAG+C, 28 na RAG+V, 25 na RAG e 15 no LLM puro (ato ao vivo). Um
    portão sem texto escrito entra com o nome, o resultado, o motivo e "sem descrição".
  - As contas, cada uma com os números da consulta: `rrf(posicoes: number[], k = 60)` (Equação 1); `entropia(classes:
    {[valor]: n})` em bits (Equações 2 e 3); `s(gulosa, amostras)` (Equação 4), comparado com o τ de `/admin/estado`.
  - `#capitulos li[data-capitulo]`; `#passos li[data-passo]`; `#apoio .equacao[data-equacao="1|2|3|4"]` com a conta
    escrita ("1/(60 + 1) + 1/(60 + 2) = 0,03252").
  - Clicar num nó da visão geral abre esta visão no capítulo do nó (`modelo` → Modelo; `V3` → Portões).
  - **No ato ao vivo**, durante a espera: a cada resposta do `/admin/fluxo/andamento` (a cada 500 ms), a cena constrói a
    peça da etapa nova, e a peça do modelo mostra "lendo há N s". Quando `ultima` muda, a página carrega o registro e
    o analítico e troca as peças provisórias pelas definitivas.

- [ ] **Passo 1: o teste que falha** (seção 5): a quantidade de passos por variante e por ato (acima); na p074
  (RAG+C+V, ato 1), a entropia e o *s* refeitos em Python a partir do `linhagem.json` e iguais aos da tela: as 5
  amostras caem num grupo só (`?2`, o "2" sem "dias úteis"), então a entropia é 0 bit; nenhuma é igual à gulosa
  (`prazo:2:du`), então *s* = 0 < τ = 0,4 (o caso que ensina que entropia baixa não quer dizer resposta aprovada); na p032, o RRF da `TD:s13.1` (1ª no BM25 e 2ª na densa:
  `1/61 + 1/62 = 0,03252`) igual ao da tela; no ato 1, "palavra a palavra" diz "não registrado no experimento: veja no
  ato ao vivo"; **a montagem durante a espera**: o andamento trocado por `page.route` em três respostas seguidas
  (`busca`, `modelo`, nada com `ultima`), e o `#palco[data-pecas]` cresce a cada uma; numa consulta ao vivo sem
  probabilidades (foco 5), "não registrado nesta consulta".
- [ ] **Passo 2:** falha (nenhum `#capitulos li`).
- [ ] **Passo 3:** implementar. O texto de cada passo usa o vocabulário do TCC 24 e define cada termo na primeira vez.
- [ ] **Passo 4:** `python testes/verificar.py` em "tudo ok"; as capturas dos 29 passos da p074, olhadas.
- [ ] **Passo 5:** commit "Fluxo 3D: como o modelo responde, passo a passo, com as contas".

## Etapa 7 · Os dois atos, inteiros (qua 25/11)

**Arquivos:** `fluxo.js`, `fluxo-cena.js`, `fluxo.css`; teste na seção 6.

- [ ] **Passo 1: o teste que falha** (seção 6):
  - a faixa: o ato 1, "Dados do experimento"; o ato 2, "Ao vivo"; uma consulta com `execucao.reserva` (o `chamar` que
    levanta `OSError`), `data-ato="reserva"` com "veio da gravação do experimento", na cor `--atencao` (o
    `getComputedStyle` igual a `rgb(233, 180, 76)`); uma com `execucao.degradada`, `data-ato="degradada"` com "só com a
    validação".
  - **a escalabilidade:** `/admin/estado` e `/admin/linhagem` trocados por `page.route` com 1 e com 20 fontes:
    `#palco[data-fontes]` igual, nenhum rótulo fora do quadro (a caixa de cada `.rotulo` dentro da do `#palco`); com
    um portão a mais na variante (`"portao-novo"`), a visão geral mostra o nó com o nome, e o passo diz "sem descrição".
  - movimento reduzido (`reduced_motion="reduce"`): `data-animando="0"`. Sem WebGL (`--disable-3d-apis`): `#sem-webgl`
    visível, e → ainda avança o `#passos`.
  - nenhum erro no console em todo o teste.
  - com `LASTREA_TELAS=<pasta>`: as capturas das três visões, nos dois atos, com a p076, a p074 e a p032, em
    1366 × 768 e 1920 × 1080, com `device_scale_factor` 2.
- [ ] **Passo 2:** falha nos casos que ainda não existem.
- [ ] **Passo 3:** implementar o que faltar.
- [ ] **Passo 4:** `python testes/verificar.py` em "tudo ok"; **cada captura olhada** (rótulo sobre rótulo, peça fora
  do quadro, texto cortado) antes de mandar.
- [ ] **Passo 5:** commit "Fluxo 3D: os dois atos, a reserva e a escala".

## Etapa 8 · Congelar e o roteiro (qui 26/11)

**Depende da decisão 4.** Daqui em diante, só correções.

**Arquivos:** `docs/16_ROTEIRO_DA_DEMONSTRACAO.md`; `testes/test_roteiro.py`.

- [ ] **Passo 1: o teste que falha** (`test_roteiro.py`, item 6 novo): cada visão citada no roteiro como
  **Fluxo › \<visão\>** existe entre os botões `#visoes` do `fluxo.html`; as linhas da p032 nas cinco variantes, na
  tabela "O que cada variante responde", batem com a API no modo demonstração (o item 2 já confere, com os nomes
  novos).
- [ ] **Passo 2:** o trecho do Fluxo no roteiro: o projetor com o Open WebUI à esquerda e o Fluxo à direita; o ato 1
  (a p076 nas três visões); o ato 2 (quantas das cinco variantes ao vivo: as cinco em sequência levam perto de 7
  minutos; a proposta é a p032 no LLM puro e na RAG+C+V, cerca de 2 min 30 s, e as outras três no ato 1); o que fazer
  se o modelo cair (a faixa em `--atencao`; o ato 1). O que o Daniel fala em cada passo.
- [ ] **Passo 3:** `python testes/verificar.py` em "tudo ok"; commit "Docs: o Fluxo 3D no roteiro da apresentação".

## Etapa 9 · A documentação inteira (qui 26/11)

Um commit só de documentação ("Docs: o Fluxo 3D e as cinco variantes em toda a documentação"), item por item da lista
do prompt (`claude/36`, "Etapa 9"):

| Arquivo | O que muda |
|---|---|
| `README.md` | "Onde o projeto está" (o Fluxo 3D e as cinco variantes); "Por onde começar" (`/admin/fluxo`); a árvore da seção 1; a seção 3 (o Fluxo cita as Figuras 1 e 4 e as Equações 1 a 4) |
| `plataforma/LEIA-ME.md` | a página do Fluxo, as rotas novas, o `servico/analitico.py`, o `servico/andamento.py`, o `servico/resposta/sem_base.py`, as seis variantes |
| `testes/LEIA-ME.md` | o `test_fluxo3d.py` no nível 4 e o que ele confere; o `test_sistema.py` com o B0 |
| `operacao/LEIA-ME.md` | abrir o Fluxo na apresentação; o que fazer se o modelo cair (a reserva) |
| `docs/LEIA-ME.md` | o índice com os docs 31, 32 e 33 e as ADRs 0018 e 0019 |
| `docs/11_PIVO_BASE_DE_CONHECIMENTO.md` | as decisões de 18/11 no alto (a tabela "Decisões") |
| `docs/13_ONDE_ESTAMOS.md` | o que está pronto e o que falta até 30/11 (hoje ele está em 26/10) |
| `docs/16_ROTEIRO_DA_DEMONSTRACAO.md` | feito na etapa 8 |
| `docs/27_PAINEL_PRODUTO_FINAL.md` | a seção 6.5: a P5 feita; o Fluxo 3D como página irmã, com a mesma identidade |
| `docs/adr/0018-...md`, `0019-...md` e `docs/adr/LEIA-ME.md` | **0018**: o LLM puro e a RAG+C no sistema (por quê; o B0 no `test_sistema`). **0019**: a cena 3D com o Three.js copiado, sem rede, e a identidade do painel (alternativas: SVG 2D; o design system de 18/11). No formato Nygard dos existentes |
| `docs/diagramas/D2_sequencia_de_uma_pergunta.md` | o andamento e o analítico na sequência |
| `requirements.txt` | não muda (nenhuma dependência nova) |

**No Projeto** (`project_write`): `claude/31_DESENHO_FLUXO_DA_LASTREA_3D.md` (a seção 11 do painel e uma linha dizendo
que a versão do repositório é o `docs/31`), `claude/32_FLUXO_3D_MODIFICACOES.md`, `claude/33_PLANO_FLUXO_3D_PARTE1.md`
(um aviso no topo apontando para este plano) e `claude/13_ONDE_ESTAMOS.md`.

## Como conferimos no fim

- `python testes/verificar.py` em "tudo ok", com o `test_fluxo3d.py` no nível 4.
- As capturas das três visões, nos dois atos, nas duas resoluções, olhadas uma a uma.
- O doc 32 com todas as mudanças em código que já existia, cada uma com o "como desfazer".
- A lista da etapa 9, item por item.
- A lista curta, em PowerShell, do que o Daniel faz no computador antes do ensaio.

## O que cada etapa cobre da especificação

| Seção do doc 31 | Etapa |
|---|---|
| 2 e 5 (as cinco variantes; a P5) | 1 |
| 3 (os dois atos; a reserva; a fila) | 4 (a faixa) e 7 (inteiros) |
| 4.2 (visão geral) | 4 |
| 4.3 (da resposta à fonte) | 5 |
| 4.4 (como o modelo responde) | 6 |
| 6 (o andamento) | 2 (a API) e 6 (a cena se montando) |
| 7 (o analítico; a origem de cada número) | 3 (a API) e 4 a 6 (a tela) |
| 8 (arquivos e mudanças) | 1 a 4, com o doc 32 em cada uma |
| 9 (a tela, as teclas, as resoluções) | 4 e 7 |
| 10 (a escalabilidade) | 4 (as fontes por posição) e 7 (o teste com 1, 20 fontes e um portão a mais) |
| 11 (a identidade do painel) | 4 (decisão 2) |
| 12 e 13 (as regras e como conferimos) | regras gerais e o teste de cada etapa |
| 14 (prazo e risco) | as datas das etapas; o ensaio do Daniel de 27 a 29/11 |
