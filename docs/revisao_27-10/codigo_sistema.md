# Revisão do código de `sistema/` (Lastrea), 27/10/2026

Ramo `tcc16-objetividade`, commit `43bd67b`. Revisão só de leitura: nenhum arquivo do repositório foi alterado.
`python3 testes/test_sistema.py` termina em "tudo ok" (rodado com `PYTHONDONTWRITEBYTECODE=1`). Os defeitos marcados
**[confirmado]** foram reproduzidos com sondas numa cópia dos dados, no scratchpad, nunca na pasta `experimento/`.

## Resumo (a saúde geral)

1. O núcleo está bom. O caminho de resposta chama o código congelado, a equivalência com o experimento está provada
   (106 × 4) e a segurança do painel é cuidadosa: CSP, `esc`, hash da chave, bcrypt, `mode=ro`, SQL com parâmetros.
2. O defeito mais sério está na governança: as verificações de dados que deveriam *relatar* uma gold, silver ou vetor
   errado levantam exceção, e a Governança e o `/metrics` dão 500 justamente quando os dados estão errados (A1).
3. Há duas fontes de verdade que se contradizem em pontos visíveis na defesa: as perguntas de exemplo do chat (o
   código diz uma coisa, o `.env.exemplo` vence e mostra outra) e as frases dos bloqueios (validação × formato).
4. A organização é limpa nos módulos Python. O peso está no `painel.js` (1.701 linhas; uma função de ~680) e no
   vocabulário antigo (estrato A/C, G0/A3, C1/C2/C3), que aparece no painel e até no chat.
5. Os testes cobrem bem o caminho feliz e a equivalência. Faltam os caminhos de falha que importam: dados
   corrompidos além da landing, fila e desistência do cliente, textos iguais no 👍/👎 e o `.env.exemplo` real.

Legenda: gravidade **Crítica / Alta / Média / Baixa**; esforço **P** (até 1 h), **M** (meio dia), **G** (mais de um dia);
**CONGELADO** = toca arquivo listado em `experimento2/congelamento.json` (só depois do estudo 2).

## Índice

| # | Gravidade | Onde | Achado | Esforço | Congelado? |
|---|---|---|---|---|---|
| A1 | Alta | `camadas.py:39-41,48-50`; `governanca.py:134,143` | verificações que deveriam relatar a falha levantam exceção: Governança e `/metrics` dão 500 | M | não |
| A2 | Média | `chat/iniciar_chat.py:308-340`; `chat/.env.exemplo:48,51` | as perguntas de exemplo do código nunca chegam ao chat; o comentário da "primeira partida" contradiz o `.env` | P | não |
| A3 | Média | `api/app.py:167-174` | fila sem limite: a consulta de quem desistiu roda mesmo assim; o tempo na fila não é medido | M | não |
| A4 | Média | `registro.py:140-148`; `retorno.py:95` | 👍/👎 ligado à consulta errada quando dois textos lidos são iguais | M | não |
| A5 | Média | `painel/rotas.py:138-140` | o painel interpreta a citação diferente da V2 (`[[T1]]` vira T1; `T²` dá 500) | P | não |
| A6 | Média | `observabilidade.py:107-130` | "counters" do Prometheus diminuem depois da retenção ou da eliminação | P | não |
| A7 | Média | `governanca.py:217-223`; `painel/rotas.py:393-402` | a eliminação e o acesso (LGPD) cobrem só o registro; a conversa fica no Open WebUI | P | não |
| A8 | Média | `painel/rotas.py:186-187` | a chave de serviço do chat vale como administrador em toda rota `/admin` | P | não |
| A9 | Baixa | `painel/rotas.py:355-359,387,399-418` | rotas `async` fazem SQLite e JSON bloqueantes no laço de eventos | P | não |
| A10 | Baixa | `api/app.py:231,261` | `model` ou `variante` como lista dá 500 em vez de 400 | P | não |
| A11 | Baixa | `iniciar.py:100-125` | `parar` fecha o log enquanto a thread leitora ainda pode escrever | P | não |
| B1 | Média | `painel/estatico/painel.js` | 1.701 linhas, estado global, `montarExplorador` com ~680 linhas | G | não |
| B2 | Média | `painel.js`, `api/formato.py:83`, `controles/consistencia.py` etc. | vocabulário antigo visível (estrato A/C, G0…A3, C1/C2/C3) | M | em parte |
| B3 | Média | `api/formato.py:19,65-88`; `controles/validacao.py:6-14` | frases e `PEDIDO` duplicados: o painel e o chat mostram textos diferentes para o mesmo bloqueio | P | em parte |
| B4 | Média | `camadas.py:10-14`; `governanca.py:101-143`; `painel/rotas.py:73` | a abstração do armazenamento vaza: a governança abre arquivos direto | M | não |
| B5 | Baixa | `api/formato.py:49-62,84-87` | ramo do papel que tira e repõe o mesmo texto; aprovação detectada por prefixo de frase | P | não |
| B6 | Baixa | `camadas.py:66-74`; `governanca.py:56-82` | `catalogo` e `ficha_das_fontes` refazem as mesmas contas | P | não |
| B7 | Baixa | `painel/metricas.py:121`; `observabilidade.py:56` | `_percentil` copiado | P | não |
| B8 | Baixa | `api/app.py:225-252` | o `chat()` trata o streaming em dois lugares, com cinco lambdas | P | não |
| B9 | Baixa | `api/app.py:115`; `registro.py:63`; `painel/rotas.py:64` | nomes que se confundem: `eventos` (SSE) × `Eventos` (log); dois `COLUNAS` | P | não |
| B10 | Baixa | `iniciar.py:41,186`; `painel/rotas.py:66`; `iniciar_chat.py:253,354`; `acesso/senha.py:193,211`; `chat/.env.exemplo:9` | endereço e portas do chat e da API repetidos em 6 lugares | P | não |
| B11 | Baixa | `painel/rotas.py:151-155` | configuração lida fora da `Configuracao`; o painel muda o `Estado` da API | P | não |
| B12 | Baixa | `observabilidade.py:134,167`; `painel.js:581` | ids de variante fixos no código dos alertas | P | não |
| B13 | Baixa | `controles/__init__.py:12`; `configuracao.py:39`; `registro.py:41`; `contratos.py:5-6`; `api/app.py:2`; `LEIA-ME.md:7` | comentários desatualizados | P | não |
| B14 | Baixa | `iniciar.py:76-84,209`; `iniciar_chat.py:300-305` | `acesso/__main__` importado como biblioteca; "garantir a chave" em dobro | P | não |
| B15 | Baixa | `registro.py` (6 leituras); `governanca.py:151` | código repetido no `Registro`; `getattr` morto; `ultimas(100000)` | P | não |
| B16 | Baixa | `painel/rotas.py:153,389`; `governanca.py:208` | datas em dois formatos (UTC ISO × local `%z`) | P | não |
| B17 | Baixa | `observabilidade.py:29` | importa a `governanca` só pelo `pseudonimo`, e com ela o código congelado | P | não |
| B18 | Baixa | `acesso/senha.py:48,92-93` | bcrypt calculado na importação; conta argon2 recusada com mensagem enganosa | P | não |
| B19 | Baixa | `api/app.py:153`; `modelos/gravado.py:43` | `assert` usado como validação em tempo de execução | P | não |
| C1 | Baixa | `contratos.py`; `busca/bm25.py`, `busca/densa.py` | `Protocol` sem uso em anotação; duas buscas registradas que nenhuma variante usa | P | não |
| D1 | Média | `resposta/responder.py:34,62-67`; `controles/papel.py:266`; `painel/rotas.py:138` | quatro leituras da citação "T2" | P | **CONGELADO** (em parte) |
| D2 | Baixa | `resposta/responder.py:29-33`; `api/formato.py:49-88` | o caminho e o formato conhecem os controles pelo nome | M | **CONGELADO** (em parte) |
| D3 | Baixa | `controles/validacao.py:19`; `controles/papel.py:1,257` | `descricao` com "C2"/"C3" | P | **CONGELADO** |
| D4 | Baixa | `controles/papel.py:48-69` | usa funções privadas do `base` (`_g`, `_num`, `_MULT`, `_unidade`) e copia os padrões de `base.valores` | P | **CONGELADO** |
| D5 | Baixa | `congelado.py:15-25` | importar o módulo lê o `.env` e mexe no `sys.path`; o congelado entra como o módulo global `base` | P | **CONGELADO** |
| E1 | Média | `testes/test_sistema.py` | faltam os testes dos caminhos de falha acima | M | não |
| E2 | Baixa | `testes/test_sistema.py` | um script de 627 linhas: o primeiro `assert` que falha esconde o resto | M | não |

---

## A. Defeitos

### A1. Alta: as verificações de dados quebram justamente quando os dados estão errados [confirmado]
- **Onde:** `camadas.py:39-41` (`raise SystemExit` se o hash dos ids da gold não bate), `camadas.py:48-50` (idem
  para os vetores), `governanca.py:134` (chama `unidades_publicadas()`) e `governanca.py:143` (`np.load` direto).
- **O que está errado:** a `verificacoes()` deveria *relatar* "Gold: reconciliação falhou" ou "vetores ausentes". Mas
  antes de conferir ela chama `unidades_publicadas()`, que levanta `SystemExit`, e o `np.load` levanta
  `FileNotFoundError`. Sonda 1: tirar uma linha da gold dá `SystemExit`; apagar `embeddings.npy` dá
  `FileNotFoundError`. Sonda 2, com o uvicorn de verdade: `GET /admin/saude` passa de 200 para **500** (a API
  continua de pé). O `/metrics` usa o mesmo `dados_verificados()`.
- **Por que importa:** a parte 5 do painel (Governança) e os alertas críticos ("uma verificação de dados falhou")
  somem exatamente no caso para o qual foram feitos. A verificação "silver = gold + quarentena" (`governanca.py:136`)
  nunca chega a falhar com relatório. O teste só cobre a landing (`test_sistema.py:597`), e por isso passa.
- **Correção:** em `camadas.py`, trocar `SystemExit` por uma exceção própria (`class DadosInconsistentes(RuntimeError)`).
  O `api/__main__.py` a converte em `SystemExit` na subida, o que mantém a mensagem de hoje. Em
  `governanca.verificacoes`, ler a gold sem a trava (`base.ler_jsonl(dados/"gold"/"unidades.jsonl")`) e acrescentar uma
  verificação "Gold: o hash dos ids bate com indice.json". Envolver cada bloco num `try/except Exception` que vira
  `conferir(camada, nome, False, f"não deu para conferir: {erro}")`. Com isso, a decisão das respostas não muda: a
  subida continua parando com a gold errada.
- **Esforço:** M. **Congelado:** não.

### A2. Média: as perguntas de exemplo do código nunca chegam ao chat [confirmado]
- **Onde:** `chat/iniciar_chat.py:308-317` (`SUGESTOES`), `:334-340` (`setdefault`); `chat/.env.exemplo:51`
  (`DEFAULT_PROMPT_SUGGESTIONS=...`) e `:48` (`ENABLE_PERSISTENT_CONFIG=false`).
- **O que está errado:** o `.env` de verdade nasce como cópia do `.env.exemplo` (`acesso/__main__.py:328-330`), que já
  define `DEFAULT_PROMPT_SUGGESTIONS`. Assim, o `setdefault` nunca usa as `SUGESTOES` do código. A sonda com o exemplo
  real mostra o que o chat exibe: p016, **p074, p076** (dois erros conhecidos do artefato) e **p007** (sem resposta na
  base). O `sistema/LEIA-ME.md` §7.6 diz "uma por fonte, todas respondidas certo"; o `test_sistema.py:225-231` passa
  porque usa um `.env` mínimo. Além disso, o comentário "o Open WebUI só lê estas duas variáveis na PRIMEIRA partida"
  (`iniciar_chat.py:336-338`) contradiz o `ENABLE_PERSISTENT_CONFIG=false` do exemplo, que faz o `.env` valer a cada
  partida.
- **Por que importa:** é a primeira tela que a banca vê. O comportamento depende de qual das duas listas vence, e a
  documentação descreve a que perde.
- **Correção:** decidir uma fonte só. Se os "quatro casos da demonstração" do exemplo são o que se quer, apagar
  `SUGESTOES` do código e corrigir o LEIA-ME §7.6. Senão, apagar a linha 51 do `.env.exemplo` (e a do `.env` local).
  Corrigir o comentário das linhas 336-338. Teste: `iniciar_chat.ambiente(PASTA/"chat"/".env.exemplo")`.
- **Esforço:** P. **Congelado:** não.

### A3. Média: fila sem limite e trabalho órfão; o tempo de espera não é medido
- **Onde:** `api/app.py:167-174` (`with estado.trava:` sem tempo-limite), `:115-145` (o gerador SSE não avisa quando o
  cliente sai) e `resposta/responder.py:76` (o relógio começa depois da trava).
- **O que está errado:** com N pessoas perguntando ao artefato (~2 min cada), a N-ésima espera (N−1)×2 min. O Open
  WebUI desiste em 600 s (`AIOHTTP_CLIENT_TIMEOUT`), e uma aba fechada no streaming também desiste, mas a thread
  continua na fila. A consulta roda depois, ocupa a CPU de quem está esperando e grava um registro que ninguém leu.
  O `Resultado.segundos` e as `etapas` não incluem a espera na fila, que é o tempo que quem pergunta sente.
- **Por que importa:** os alertas de lentidão (`p90_artefato_s`) medem só o processamento, e a fila pode crescer sem
  que o painel mostre.
- **Correção (sem tocar o `responder.py`):** em `consultar`, medir a espera
  (`t0 = perf_counter(); estado.trava.acquire(timeout=LIMITE_FILA)`). Se não conseguir a trava, devolver "a base está
  ocupada; tente em alguns minutos". Depois, `r.etapas["fila"] = …`. Passar um `threading.Event` "desistiu", ligado
  num `try/finally` do gerador `eventos`, e conferir esse sinal logo antes de entrar na trava.
- **Esforço:** M. **Congelado:** não.

### A4. Média: 👍/👎 ligado à consulta errada quando dois textos são iguais [confirmado]
- **Onde:** `registro.py:140-148` (`textos()`: texto → id, o mais novo vence) e `retorno.py:95`.
- **O que está errado:** a sonda grava duas consultas de pessoas diferentes (ana, bia) com o mesmo texto lido;
  `textos()["**1**"]` devolve só a da bia. Acontece com a mesma pergunta repetida, que é o caso comum numa
  demonstração, e com "Não encontrei" de perguntas diferentes que têm o mesmo trecho mais próximo.
- **Por que importa:** o 👎 de uma pessoa leva o administrador à consulta de outra (painel › avaliações › passo a
  passo); a contagem de avaliações por variante continua certa.
- **Correção:** `Registro.textos()` devolve, para cada texto, a lista `[(id, usuario, em)]`. O `retorno.avaliacoes`
  escolhe o candidato com o mesmo e-mail (o `feedback.user_id` já vira e-mail na linha 82) e o `em` mais próximo antes
  do `created_at` da avaliação. Se ainda sobrar empate, `consulta=None` e `ambigua=True`.
- **Esforço:** M. **Congelado:** não.

### A5. Média: o painel lê a citação diferente da V2 [confirmado]
- **Onde:** `painel/rotas.py:138-140`: `strip().strip("[]").upper()` + `isdigit()` + `int()`.
- **O que está errado:** a V2 (`base.validar`) usa `re.fullmatch(r"\s*\[?T(\d+)\]?\s*", …)`. Com `"[[T1]]"`, a V2
  reprova (citação inexistente) e o painel mostra o T1 como citado. Com `"T²"`, `"²".isdigit()` é `True` e `int("²")`
  levanta `ValueError`: `GET /admin/consultas/{id}` dá **500**.
- **Por que importa:** o passo a passo mostra um "trecho citado" para uma resposta que a V2 barrou justamente por não
  citar. É a tela que explica o controle na defesa.
- **Correção:** usar a função do caminho de resposta: `from ..resposta.responder import citado` e
  `citado(gulosa, unidades_do_contexto)`, ou o mesmo `RE_ROTULO.fullmatch`. Importar do arquivo congelado não o altera.
- **Esforço:** P. **Congelado:** não.

### A6. Média: os "counters" do Prometheus diminuem
- **Onde:** `observabilidade.py:107-130` (`# TYPE … counter`, recalculado do registro a cada leitura).
- **O que está errado:** a retenção (`/admin/retencao`) e a eliminação de um titular apagam linhas, e então
  `lastrea_consultas_total`, `…_chamadas_modelo_total` etc. *descem*. O Prometheus lê essa queda como reinício do
  contador, e `rate()` ou `increase()` mostram um pico falso.
- **Por que importa:** a seção 7.4 apresenta o `/metrics` como "no formato do Prometheus"; um counter que desce viola
  a semântica do tipo.
- **Correção:** declarar como `gauge`, sem o sufixo `_total` (ex.: `lastrea_consultas_no_registro`), com HELP "no
  registro agora". A outra opção, contadores em memória desde a subida, é mais trabalho e não vale aqui.
- **Esforço:** P. **Congelado:** não.

### A7. Média: a LGPD cobre só o registro da Lastrea
- **Onde:** `governanca.py:206-223`; `painel/rotas.py:382-402`; `registro.py:161-185`.
- **O que está errado:** "apagar os dados de uma pessoa" apaga as linhas de `consultas`. A mesma pergunta e a mesma
  resposta continuam no banco do Open WebUI (conversas e `feedback`), e as linhas do `eventos.jsonl` continuam com o
  pseudônimo. O "exportar" também não traz as conversas do chat.
- **Por que importa:** o LEIA-ME §7.3 apresenta o direito de eliminação como atendido; numa pergunta da banca, a
  resposta honesta é "só na parte da Lastrea".
- **Correção:** dizer isso no retorno da API e na tela (`"atenção": "as conversas ficam no chat: apague em Open WebUI ›
  Painel do administrador › Usuários"`) e no LEIA-ME §7.3. Opcional: contar, só leitura, as conversas da pessoa no
  `webui.db`.
- **Esforço:** P. **Congelado:** não.

### A8. Média: a chave de serviço do chat vale como administrador
- **Onde:** `painel/rotas.py:186-187` (`exigir_admin` aceita a chave da API como Bearer em toda rota `/admin`).
- **O que está errado:** a mesma credencial que o Open WebUI usa para pedir respostas permite, sem passar por
  `/admin/entrar`, gerar uma senha provisória para **qualquer** conta do chat (inclusive a do administrador:
  `rotas.py:313-329`), apagar dados e aplicar a retenção. Também não fica uma "entrada" na trilha.
- **Por que importa:** é o princípio do menor privilégio. O risco é local (127.0.0.1), mas a pergunta é previsível
  numa banca de engenharia.
- **Correção:** aceitar a chave só em `POST /admin/entrar` (que já cria uma sessão auditada) e tirar a linha 186-187.
  Os testes passam a entrar primeiro, como o navegador já faz.
- **Esforço:** P. **Congelado:** não.

### A9. Baixa: E/S bloqueante dentro de rotas `async`
- **Onde:** `painel/rotas.py:418` (`/metrics` chama `todas_com_etapas()`, que faz `json.loads` de todo `detalhes`),
  `:355-359` (`/admin/saude`: `todas_leves`, `contar_antes`, `contar`), `:387`, `:399-400` e `:409-410`
  (exportar, apagar, retenção, que ainda esperam a `registro.trava`).
- **Por que importa:** enquanto rodam, o laço de eventos para, e com ele os avisos e os sinais de vida do streaming do
  chat (`app.py:115-145`). Hoje dura milissegundos; cresce com o registro.
- **Correção:** declarar essas rotas com `def` (o FastAPI as roda numa thread) ou envolver as chamadas em
  `await asyncio.to_thread(...)`, como já se faz com `componentes`.
- **Esforço:** P. **Congelado:** não.

### A10. Baixa: corpo malformado dá 500 [confirmado]
- **Onde:** `api/app.py:231` (`variantes.get(corpo.get("model"))`) e `:261` (`variante`).
- **O que está errado:** `{"model": ["a"]}` levanta `TypeError: unhashable type`, e a resposta é 500 em vez de 400.
- **Correção:** `m = corpo.get("model"); variante = variantes.get(m) if isinstance(m, str) else None`, e o mesmo em
  `/perguntar`.
- **Esforço:** P. **Congelado:** não.

### A11. Baixa: a saída do `iniciar` pode dar traceback no Ctrl+C (plausível, não reproduzido)
- **Onde:** `iniciar.py:113-125` fecha `self.arquivo` logo depois do `wait`, e a thread de `_ler` (`:100-108`) pode
  ainda estar escrevendo as últimas linhas. O resultado seria um `ValueError: I/O operation on closed file`.
- **Correção:** guardar a thread (`self.leitor`) e fazer `self.leitor.join(timeout=2)` antes de fechar; trocar
  `self.ultimas = (self.ultimas + [linha])[-25:]` por `collections.deque(maxlen=25)`.
- **Esforço:** P. **Congelado:** não.

---

## B. Clareza e organização

### B1. Média: o `painel.js` é um bloco de 1.701 linhas
- **Onde:** `painel/estatico/painel.js`. Doze `let` globais mutáveis (`ESTADO`, `METRICAS`, `CONSULTAS`, `ULTIMA`…,
  `:221-230`). `montarExplorador` vai de `:901` a `:1583` (~680 linhas) com o corpo **sem recuo**, o que esconde que
  tudo aquilo é uma função só. `passosDaPergunta` tem ~180 linhas (`:1168-1348`).
- **Por que importa:** é o arquivo mais difícil de mudar e o que a banca mais vê.
- **Correção (depois da defesa):** separar em módulos ES servidos pela lista `ARQUIVOS` (`rotas.py:59`), o que a CSP
  `script-src 'self'` permite: `nucleo.js` (formatação, `pedir`, sessão), `visao.js`, `fluxo.js`, `governanca.js`,
  `explorador.js`. Recuar o corpo de `montarExplorador`. O `test_painel_navegador.py` confere que nada mudou.
- **Esforço:** G. **Congelado:** não.

### B2. Média: o vocabulário antigo aparece para o administrador e para o usuário
- **Onde:**
  - Chat: `api/formato.py:83` diz ao usuário "(regra **C1**)".
  - Painel:
    - "estrato A/C": `painel.js:1004-1005,1178,1183,1239,1329-1341,1403`;
    - códigos G0/G1/A1/A3/B0 como rótulos visíveis: `:910,1314-1316,1333-1335,1401`;
    - C1/C2/C3: `:234,242,354,504,537-538,560-562,676,758,764,1281-1305,1395`.
  - Python: `controles/consistencia.py:1,9`, `controles/__init__.py:3,12`, `sistema/__init__.py:24`,
    `configuracao.py:49,53`.
  - Documentação: `sistema/LEIA-ME.md:50,171`.
- **Por que importa:** o TCC 16 fala em "com/sem resposta na base", LLM, RAG, RAG+V, RAG+C, RAG+C+V, controles V1–V3,
  C e P (R1–R3). O painel é a demonstração da defesa.
- **Correção:**
  - No `painel.js`, um mapa só de exibição: `const ROTULO = {B0:'LLM', G0:'RAG', G1:'RAG+V', A1:'RAG+C', A3:'RAG+C+V'}`.
  - Também no `painel.js`: `p.estrato === 'A'` passa a ser mostrado como "com resposta na base" e o C como "sem
    resposta na base".
  - Os nomes dos controles no `painel.js`: `NOME_CONTROLE = {validacao:'validação (V)', consistencia:'consistência (C)',
    papel:'papel do valor (P)'}`.
  - As chaves dos dados (`estrato`, `A3` no `linhagem.json`) não mudam.
  - No Python: `formato.py:83` → "(regra C)"; `consistencia.py` → "C, a consistência".
  - `validacao.py` e `papel.py` são CONGELADOS (ver D3): a `descricao` deles vem pela `/admin/estado`, e o painel pode
    sobrescrevê-la na exibição.
- **Esforço:** M. **Congelado:** em parte (D3).

### B3. Média: as frases dos bloqueios existem duas vezes, com redação diferente
- **Onde:** `PEDIDO` idêntico em `api/formato.py:19-20` e `controles/validacao.py:6-7`. As frases de V1–V3 estão em
  `validacao.py:8-14` (gravadas no registro como `explicacao` e mostradas no painel) e em `formato.py:72-79` (o que o
  usuário lê). Exemplo da V2: "a resposta não cita nenhum dos trechos que o modelo leu" × "a resposta do modelo não
  indicou de qual trecho da fonte o valor veio".
- **Por que importa:** o administrador abre a consulta de um usuário e lê outra frase; ao mudar uma, a outra fica para
  trás.
- **Correção:** em `formato.py`, `from ..controles.validacao import PEDIDO` (apagar a cópia). Para as frases, escolher
  uma das duas: ou o `porque()` usa `resultado.explicacao` nos casos `validacao:*`, ou o painel mostra as duas,
  rotuladas "registro" e "chat". Mudar as frases de `validacao.py` é CONGELADO.
- **Esforço:** P. **Congelado:** em parte.

### B4. Média: a abstração do armazenamento vaza
- **Onde:** `camadas.py:10-14` promete que "o resto dele não abre arquivo nenhum" e que uma classe Databricks "com os
  mesmos cinco métodos" bastaria. Mas `governanca.verificacoes` usa `armazenamento.dados` e lê `landing/` (`:107`),
  `silver/unidades.jsonl` (`:120`) e `gold/embeddings.npy` (`:143`) direto, e `painel/rotas.py:73` cria o próprio
  `ArmazenamentoLocal`.
- **Por que importa:** a promessa está no LEIA-ME §6 ("Databricks: uma classe com os mesmos cinco métodos"); hoje ela
  não se cumpre, e a banca pode perguntar.
- **Correção:** acrescentar `silver()` e `sha256_do_original(arquivo)` ao `ArmazenamentoLocal`, trocar o `np.load` por
  `armazenamento.embeddings()` (com o cuidado de A1), e passar o armazenamento do `Estado` para o painel. Outra saída é
  corrigir a promessa para "sete métodos".
- **Esforço:** M. **Congelado:** não.

### B5. Baixa: código que não faz nada no `formato.py`
- **Onde:** `api/formato.py:84-87` tira "(regra Rn)" do fim e o põe de volta: o resultado é a própria `explicacao`.
  Em `:58`, a aprovação do papel é detectada por `explicacao.startswith("papel do valor conferido")`.
- **Correção:** `return controles.get("papel", {}).get("explicacao", resultado.explicacao)`, e
  `from ..controles.papel import APROVADO` com `r.get("explicacao") == APROVADO["explicacao"]`. Isso só importa o
  arquivo congelado, sem mudá-lo.
- **Esforço:** P. **Congelado:** não.

### B6. Baixa: o catálogo e a ficha das fontes fazem as mesmas contas
- **Onde:** `camadas.py:66-74` (`Counter` por fonte e última ingestão) e `governanca.py:56-82` (as mesmas contas com
  `dict.get`).
- **Correção:** a `ficha_das_fontes` parte de `catalogo(armazenamento)` e acrescenta os campos da política.
- **Esforço:** P. **Congelado:** não.

### B7. Baixa: `_percentil` duplicado
- **Onde:** `painel/metricas.py:121-127` e `observabilidade.py:56-61`, idênticos.
- **Correção:** deixar um só, em `observabilidade.py`, e importar no `metricas.py`.
- **Esforço:** P. **Congelado:** não.

### B8. Baixa: o `chat()` trata o streaming em dois lugares
- **Onde:** `api/app.py:238-252`: o `elif corpo.get("stream")` retorna em `:247`, e outro `if corpo.get("stream")` em
  `:250` trata as tarefas e a pergunta longa. São cinco lambdas com `# noqa: E731`.
- **Correção:** primeiro escolher o `trabalho` (com funções nomeadas). Depois, um só
  `if corpo.get("stream"): return StreamingResponse(eventos(seguro(trabalho), variante.id, avisos))`, com
  `avisos = None` fora do caminho de resposta.
- **Esforço:** P. **Congelado:** não.

### B9. Baixa: nomes que se confundem
- **Onde:** `api/app.py:115` `eventos()` (o gerador SSE) convive com `observabilidade.Eventos`, `evento()` e
  `estado.eventos` (o log), no mesmo arquivo. `COLUNAS` tem conteúdos diferentes em `registro.py:63` e
  `painel/rotas.py:64`.
- **Correção:** `eventos` → `fluxo_sse`; `rotas.COLUNAS` → `COLUNAS_DA_LISTA`.
- **Esforço:** P. **Congelado:** não.

### B10. Baixa: endereços e portas repetidos
- **Onde:** `iniciar.py:41` (`URL_CHAT`) e `:186` (`3000`), `painel/rotas.py:66` (`CHAT`), `chat/iniciar_chat.py:253`
  (`HOST, PORTA`) e `:354` ("127.0.0.1:8000" fixo), `acesso/senha.py:193,211`, `chat/.env.exemplo:9`
  (`:8000/v1`, que ignora `LASTREA_PORTA`). Também `iniciar.py:185` usa `127.0.0.1` em vez de `cfg.host`.
- **Correção:** `URL_CHAT` num lugar só (`configuracao.py` ou `iniciar_chat.py`), importado pelos outros; a mensagem
  do `iniciar_chat` passa a usar `carregar().porta`.
- **Esforço:** P. **Congelado:** não.

### B11. Baixa: configuração espalhada; o painel muda o estado da API
- **Onde:** `painel/rotas.py:154-155` lê `os.environ["LASTREA_PAINEL_LINK"]` fora da `Configuracao`, e
  `:151-153` grava `estado.sessoes` e `estado.iniciado_em`, campos do `Estado` (`api/app.py:60-61`) tipados como
  `object` e `""`.
- **Correção:** `iniciado_em` definido em `montar_estado`; o link passado como parâmetro
  (`painel.registrar(app, estado, exigir_chave, link=…)`), lido no `api/__main__.py`.
- **Esforço:** P. **Congelado:** não.

### B12. Baixa: ids de variante fixos nos alertas
- **Onde:** `observabilidade.py:134` (`artefato="base-com-controles"`), `:167` (`!= "base-sem-controles"`) e
  `painel.js:581`.
- **Correção:** em `configuracao.py`, `ARTEFATO = VARIANTES[0].id`; "com controles" passa a ser
  `{v.id for v in VARIANTES if v.controles}`. Os alertas então valem também para a variante do papel.
- **Esforço:** P. **Congelado:** não.

### B13. Baixa: comentários desatualizados
- `controles/__init__.py:12`: "nenhuma variante do TCC o liga". Desde 23/10, `base-com-papel` liga
  (`configuracao.py:52`).
- `configuracao.py:39`: "As três configurações", mas são quatro variantes.
- `registro.py:41`: o comentário da coluna `variante` lista três.
- `api/app.py:2`: lista três variantes.
- `contratos.py:5-6`: "deixa o administrador escolher a busca e os controles de cada variante". Não há escolha em uso:
  as variantes são constantes no código.
- `sistema/LEIA-ME.md:7`: "15 páginas" (desde 23/10 são 25).
- **Esforço:** P. **Congelado:** não.

### B14. Baixa: `acesso/__main__` usado como biblioteca; "garantir a chave" em dobro
- **Onde:** `iniciar.py:82` e `chat/iniciar_chat.py:303` fazem `from sistema.acesso.__main__ import main`. A
  `conferir_chaves` (`iniciar.py:76-84`) e a `garantir_chave` (`iniciar_chat.py:300-305`) conferem quase a mesma coisa,
  com critérios diferentes, e o `iniciar` chama as duas (`:183` e `:209`).
- **Correção:** mover a lógica para `acesso/chave_api.py` (`chaves_existem(pasta)`, `gravar_chave_nova(pasta)`); o
  `__main__` só chama. O `iniciar` não chama mais a `garantir_chave`.
- **Esforço:** P. **Congelado:** não.

### B15. Baixa: repetição e código morto no `Registro`
- **Onde:** o mesmo bloco `with self._conectar() as con: con.row_factory = sqlite3.Row …` aparece seis vezes
  (`registro.py:105,112,123,130,164,196`). `getattr(resultado, "busca", [])` e `getattr(…, "etapas", {})`
  (`registro.py:92,94`; `observabilidade.py:53`) são mortos: o `Resultado` sempre tem esses campos. O
  `governanca.py:151` usa `registro.ultimas(100000)`, que interpreta o JSON de todos os `detalhes` e corta em silêncio.
- **Correção:** um método `_linhas(sql, params) -> list[dict]`; `Registro.citacoes()` com
  `SELECT DISTINCT citacao FROM consultas WHERE citacao IS NOT NULL`.
- **Esforço:** P. **Congelado:** não.

### B16. Baixa: datas em dois formatos
- **Onde:** o registro e a auditoria usam `datetime.now(timezone.utc).isoformat()` (`+00:00`). Mas
  `painel/rotas.py:153` (`iniciado_em`) e `:389` (`exportado_em`) usam `time.strftime("%Y-%m-%dT%H:%M:%S%z")`, hora
  local no formato `-0300`. E o `governanca.py:208` (o mesmo "exportar", pelo terminal) usa UTC.
- **Correção:** uma função `agora_iso()` em `registro.py`, usada por todos.
- **Esforço:** P. **Congelado:** não.

### B17. Baixa: a observabilidade arrasta o código congelado
- **Onde:** `observabilidade.py:29` importa a `governanca` só pelo `pseudonimo`. Essa importação puxa `camadas` →
  `congelado` → `experimento/base.py` (com leitura do `.env`).
- **Correção:** mover `pseudonimo` para `registro.py` (que já trata da LGPD) e importar de lá na `governanca` e na
  `observabilidade`.
- **Esforço:** P. **Congelado:** não.

### B18. Baixa: o `senha.py` calcula bcrypt na importação e engana com contas argon2
- **Onde:** `acesso/senha.py:48` calcula um bcrypt de custo 12 (~0,2 s) a cada importação, e o painel o importa na
  subida da API. Em `:92-93`, uma conta com hash argon2 sempre recebe "e-mail ou senha errados".
- **Correção:** `@functools.cache def _hash_falso()`. Para o argon2, `raise ErroDeSenha("esta conta usa argon2; entre
  com a chave da API")`, depois de gastar o mesmo tempo do bcrypt, para não revelar a conta.
- **Esforço:** P. **Congelado:** não.

### B19. Baixa: `assert` como validação
- **Onde:** `api/app.py:153` (as variantes conferidas contra os registros) e `modelos/gravado.py:43` (duas gravações
  diferentes para a mesma chave). Com `python -O`, os `assert` somem.
- **Correção:** `if faltam: raise RuntimeError(...)`.
- **Esforço:** P. **Congelado:** não.

## C. Excesso de engenharia

### C1. Baixa: contratos sem uso e buscas sem variante
- **Onde:** `contratos.py` define `Recuperador` e `Controle`, mas nenhum arquivo os importa nem os usa em anotação
  (`grep`: zero usos). `busca/bm25.py` e `busca/densa.py` são instanciadas em `busca/__init__.py:16`, mas nenhuma
  variante as usa; só o painel as lista.
- **Recomendação:** manter, porque é o ponto de extensão documentado (LEIA-ME §6) e custa pouco. Para os `Protocol`
  servirem de algo: `Estado.recuperadores: dict[str, Recuperador]` e `controles: dict[str, Controle]` em
  `api/app.py:53-54`. Não criar novos registros nem fábricas antes de haver um segundo uso real.
- **Esforço:** P. **Congelado:** não.

## D. Arquivos congelados: anotar agora, mudar só depois do estudo 2

### D1. Média: quatro leituras da citação "T2" (CONGELADO: só depois do estudo 2, em parte)
- **Onde:** `base.validar` (congelado), `resposta/responder.py:34,62-67` (`RE_ROTULO`, `citado`),
  `controles/papel.py:266` (outra cópia da regex) e `painel/rotas.py:138-140` (a versão divergente, A5).
  `painel.js:1165` tem uma quinta, coerente.
- **Agora:** corrigir só o painel (A5), importando `responder.citado`.
- **Depois do estudo 2:** uma função `rotulo_citado(citacao, contexto)` num módulo do sistema, usada pelos três.
- **Esforço:** P. **Congelado:** `responder.py` e `papel.py` sim; o `rotas.py` não.

### D2. Baixa: o caminho e o formato conhecem os controles pelo nome (CONGELADO: só depois do estudo 2, em parte)
- **Onde:** `responder.py:29-33` (`AVISO_CONTROLE` por nome) e `formato.py:49-88` (`if nome == "validacao"…`).
- **Por que importa:** contradiz "o caminho conhece os contratos, não os algoritmos" (`LEIA-ME.md:64-65`). Um controle
  novo exige mexer no caminho e no formato.
- **Depois:** atributos opcionais no contrato (`aviso`, `conferido(detalhes) -> str`), lidos com `getattr(c, "aviso",
  …)`.
- **Esforço:** M. **Congelado:** `responder.py` sim.

### D3. Baixa: `descricao` com "C2" e "C3" (CONGELADO: só depois do estudo 2)
- **Onde:** `controles/validacao.py:1,19` e `controles/papel.py:1,257`.
- **Agora:** sobrescrever na exibição do painel (B2).
- **Depois:** "V: …" e "P (experimental): …".
- **Esforço:** P. **Congelado:** sim.

### D4. Baixa: o `papel.py` usa o lado privado do `base` (CONGELADO: só depois do estudo 2)
- **Onde:** `controles/papel.py:58-69` usa `base._g`, `base._num`, `base._MULT` e `base._unidade`, e `:48-55` copia
  os padrões de `base.valores` ("Os mesmos padrões…").
- **Por que importa:** o acoplamento a nomes privados é seguro só porque o `base.py` está congelado.
- **Depois:** um comentário curto explicando essa dependência, ou uma função pública `valores_com_posicao` num módulo
  do sistema.
- **Esforço:** P. **Congelado:** sim.

### D5. Baixa: o `congelado.py` tem efeitos colaterais na importação (CONGELADO: só depois do estudo 2)
- **Onde:** `congelado.py:15-25`. Importar o módulo chama `carregar()` (lê o `.env`) e põe `experimento/` no começo do
  `sys.path`. O código congelado entra como o módulo global `base`, e o `gravado.py:23` faz `import avaliar` contando
  com isso. Qualquer outro `base.py` no caminho colidiria.
- **Depois:** `importlib.util.spec_from_file_location("experimento_base", …)`. Mas o `avaliar` congelado faz
  `import base` por dentro, então isso exige cuidado; talvez não valha a pena. Fica registrado como limite conhecido.
- **Esforço:** P. **Congelado:** sim.

## E. Testes

### E1. Média: faltam os testes dos caminhos de falha
Cada um teria pegado um achado acima. Todos rodam sem Ollama e numa cópia dos dados, como o `test_sistema.py` já faz.
1. **Gold, silver e vetores corrompidos** (A1): tirar uma linha da gold e apagar `embeddings.npy`. Esperado: a
   verificação com `ok=False` e `/admin/saude` 200.
2. **O `.env.exemplo` real** (A2): `iniciar_chat.ambiente(PASTA/"chat"/".env.exemplo")` deve dar as sugestões que o
   LEIA-ME promete.
3. **Textos iguais** (A4): duas consultas com o mesmo texto, de e-mails diferentes, e um 👎 de cada no banco falso do
   chat. Cada avaliação deve ligar à consulta da própria pessoa.
4. **A citação do painel igual à da V2** (A5): para `["T1","[T1]"," t1 ","[[T1]]","T²","T0","T99","1"]`, o painel
   mostra um citado se, e só se, `base.validar` não devolve `citacao_inexistente`.
5. **Corpos malformados** (A10): `model` lista ou número, `messages` objeto. Esperado: 400.
6. **Prometheus depois da retenção** (A6): o `TYPE` coerente com valores que descem.
7. **Desistência na fila** (A3): um `chamar` falso que bloqueia num `threading.Event`, um segundo pedido com tempo
   curto, e conferir que ele não roda nem grava.
- **Esforço:** M. **Congelado:** não. Cada teste novo entra no nível 4 do `verificar.py` (CLAUDE.md).

### E2. Baixa: o `test_sistema.py` é um script corrido de 627 linhas
- O primeiro `assert` que falha esconde todas as seções seguintes, e não dá para rodar uma seção sozinha.
- **Correção (opcional):** cada seção vira uma função (`def teste_api(): …`), chamada por um `main()` que reúne as
  falhas e termina em "tudo ok". A convenção do repositório (scripts, sem pytest) continua a mesma.
- **Esforço:** M. **Congelado:** não.

---

## Não mexer: o que já está bom

- **O caminho de resposta** (`resposta/responder.py`) e o teste de equivalência: chamam o código congelado, o
  curto-circuito está correto (396 chamadas contra 636) e a prova é pergunta por pergunta. Congelado, e deve ficar.
- **A segurança do painel e da chave:**
  - a CSP sem script embutido, o `esc()` em toda saída e a lista fechada de estáticos (`rotas.py:59,199-204`);
  - o `no-store` nos dados;
  - a sessão de 256 bits só em memória, o link de uso único e a trava de 5 erros;
  - `hmac.compare_digest` e só o hash da chave gravado;
  - `HASH_FALSO` contra enumeração de e-mails, o limite de 72 bytes do bcrypt e o backup SQLite antes de redefinir a
    senha;
  - o banco do chat aberto com `mode=ro` (`retorno.py:78`, `senha.py:67`).
- **O SQL com parâmetros** em todo o `registro.py`, com nomes de coluna constantes, e o padrão
  `with closing(...) as con, con:` (commit ou rollback, uma conexão por operação, seguro com threads).
- **`formato.py` nunca mostra o valor barrado**; o "Não encontrei" devolve o usuário à fonte (o trecho mais próximo e a
  cobertura). É o comportamento central do TCC.
- **O streaming com `reasoning_content` e sinais de vida**, e as tarefas de fundo do Open WebUI respondidas sem LLM.
- **O log estruturado sem e-mail nem pergunta**, e a escrita do evento que não derruba a resposta (`app.py:187-191`).
- **A política de dados como JSON** (`politica_de_dados.json`), com limites de alerta justificados na documentação.
- **O modo reprodução** (`modelos/gravado.py`): a chave (sha da mensagem, temperatura, semente) e o erro claro
  `ForaDaGravacao`. É o plano B da defesa.
- **`configuracao.py`:** `Configuracao` imutável, padrões iguais aos do experimento, o τ lido do `tau.json` e a
  compatibilidade com `PLATAFORMA_`.
- **`tipo_pedido.py`** (congelado), com a ressalva honesta de que a taxa medida é otimista.
- **A orquestração do `iniciar.py`:** uma espera conjunta no Ctrl+C, mensagens que dizem o próximo passo e os logs em
  `sistema/dados/`.
- **As docstrings que explicam o porquê, em português:** atendem ao pedido do CLAUDE.md (o Daniel quer aprender).
  Corrigir as desatualizadas (B13), não encurtar.
- **Os adaptadores de busca, de 13 a 15 linhas:** são simples o bastante. Não transformar em hierarquia de classes.
