# Lastrea: revisão de segurança, privacidade (LGPD) e operação

Revisão feita em 27/10/2026, no ramo `tcc16-objetividade` (commit `43bd67b`), só lendo o código. Não editei nenhum
arquivo do repositório e não rodei nada contra a rede. Também não rodei o `verificar.py`, porque ele grava
`__pycache__` e arquivos temporários.
Lidos: `CLAUDE.md`, `COMO_EXECUTAR.md`, `sistema/LEIA-ME.md`, `sistema/chat/LEIA-ME.md`, `docs/15_...`, todo o
`sistema/` (API, painel, sessões, registro, senha, iniciar, chat), `ferramentas/recaptura`, `ferramentas/selic`,
os dois `.ps1`, o `requirements.txt`, os `.gitignore` e o histórico do Git.

## Resumo (5 linhas)

1. A base é boa para um sistema local. A chave da API é guardada só como hash e comparada em tempo constante. O SQL usa sempre parâmetros. O painel tem CSP rígida e `esc()` em toda interpolação de texto (conferi as ~80 interpolações com `innerHTML`). Tudo escuta em 127.0.0.1, e nenhum segredo entrou no Git em nenhum commit.
2. **O problema maior é de privacidade, não de invasão.** A pasta oficial fica dentro do **OneDrive**. Então o registro de consultas (e-mails e perguntas), os logs e o `.env` com a chave em texto puro vão para a nuvem da Microsoft. A política de dados diz "só neste computador".
3. **A "eliminação" da LGPD é parcial.** O painel apaga o `consultas.sqlite`, mas as mesmas perguntas continuam no banco do chat (`webui.db`, nas conversas), nas cópias `webui.db.copia-*`, no `api.log` (60 caracteres de cada pergunta e e-mails) e no `eventos.jsonl` (pseudônimo reversível).
4. **A chave da API vale como administrador do painel.** Com ela dá para gerar senha provisória até para a conta de administrador do chat. Na operação, uma trava global sem fila visível e a falta de conferência do *digest* dos modelos podem estragar a demonstração ao vivo.
5. A tarefa agendada roda todo dia, com `Bypass`, o código que estiver na pasta (inclusive o que vier de um `git pull`) e esconde as falhas. As dependências não estão travadas. Nenhum achado é **Crítico** para um sistema local; dos 20 achados, 2 são **Altos**, 6 **Médios** e 12 **Baixos**.

Legenda: **P** = até 1 h, **M** = meio dia, **G** = mais de um dia. **CONGELADO** = o arquivo está em `experimento/`
ou na lista do `experimento2/congelamento.json` (`sistema/congelado.py`, `controles/papel.py`,
`controles/validacao.py`, `resposta/responder.py`, `resposta/tipo_pedido.py`). Nesses, a correção tem de ficar
**fora** do arquivo. **PLAUSÍVEL** = deduzido do código ou da documentação, sem confirmar no notebook.

---

## Achados

### A1. Dados pessoais e segredos sincronizados pelo OneDrive. **Alta** (PLAUSÍVEL: confirmar se o OneDrive sincroniza `Documentos`)

- **Onde:** `COMO_EXECUTAR.md:6` (a pasta oficial é `C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea`).
  `sistema/configuracao.py:184` (o banco padrão é `sistema/dados/consultas.sqlite`, dentro do repositório).
  `sistema/iniciar.py:43` (os logs em `sistema/dados`). `sistema/acesso/__main__.py:73-80` (os dois `.env` dentro
  do repositório). `sistema/politica_de_dados.json:43` ("só neste computador").
- **Problema:** o `.gitignore` tira esses arquivos do Git, mas não do OneDrive. Vão para a nuvem:
  `consultas.sqlite` (e-mails e perguntas), `api.log`, `chat.log`, `eventos.jsonl` e `sistema/chat/.env`, que tem a
  `OPENAI_API_KEY` **em texto puro** e o `WEBUI_SECRET_KEY`. O OneDrive ainda guarda versões antigas e uma lixeira:
  um "apagar" no painel não apaga essas cópias. O próprio projeto já fez a escolha certa para o `webui.db`, que fica
  em `%LOCALAPPDATA%` porque "não vai para a nuvem" (`sistema/chat/iniciar_chat.py:18-19`), mas não fez o mesmo com
  o registro.
- **Cenário:** um professor da banca pergunta: "onde ficam os dados das pessoas?". A resposta escrita ("só neste
  computador") é falsa. Ou: a conta Microsoft do Daniel é comprometida, e quem a invadiu baixa o `.env` do chat. Com
  a chave, entra no painel (A3) e exporta todas as perguntas.
- **Correção:** mudar os padrões em `configuracao.py` e `iniciar.py` para
  `%LOCALAPPDATA%\lastrea\dados` (o banco, o `eventos.jsonl` e os logs), do mesmo jeito que `pasta_do_chat()` já
  faz. Os testes já usam `LASTREA_BANCO` e `LASTREA_EVENTOS` por variável de ambiente, então continuam valendo.
  Para os `.env`, há duas saídas: ler também de `%LOCALAPPDATA%\lastrea\` (procurar primeiro lá), ou ao menos
  registrar o limite no texto. Depois, corrigir a frase da política e apagar a pasta `sistema/dados` antiga e as
  versões dela no OneDrive. Teste antes: um caso no `test_sistema.py` que confira que o caminho padrão fica fora de
  `RAIZ`.
- **Esforço:** M.

### A2. A eliminação (LGPD, art. 18, VI) não alcança o banco do chat, as cópias nem os logs. **Alta**

- **Onde:** `sistema/registro.py:176-185` (`apagar_usuario` apaga só a tabela `consultas`).
  `sistema/painel/rotas.py:393-402`. `sistema/governanca.py:221`. `sistema/api/app.py:192-193` (o log grava
  `r.pergunta[:60]`). `sistema/painel/rotas.py:250` e `:327` (o log grava e-mails). `sistema/acesso/senha.py:116-126`
  (cópias do `webui.db` que nunca são apagadas). `sistema/observabilidade.py:53` (o pseudônimo).
- **Problema:** depois de "apagar os dados de ana@...", ainda existem:
  - as conversas inteiras dela no `webui.db` do Open WebUI (pergunta e resposta) e as avaliações 👍/👎;
  - cada `webui.db.copia-AAAAMMDD-HHMMSS` criada a cada senha provisória, com as conversas, os hashes das senhas
    antigas e tudo o mais, para sempre;
  - o `api.log`, com uma linha `variante · decisão · <60 caracteres da pergunta>` por consulta, e
    `painel: entrada de <e-mail>` / `senha provisória gerada para <e-mail>`;
  - o `eventos.jsonl`, com `pessoa:<sha256[:12]>`, que se recalcula a partir do e-mail;
  - as páginas livres do próprio SQLite: um `DELETE` sem `VACUUM` deixa os bytes no arquivo.

  O doc 15 (linha 109) diz "o log só tem pseudônimo", o que não vale para o `api.log`. A retenção de 180 dias também
  não alcança nenhum desses lugares.
- **Cenário:** um colega do teste de usabilidade pede para ser apagado. O painel mostra "apagado", mas as perguntas
  dele continuam legíveis em `C:\...\webui.db`, em 3 cópias e no `api.log`. Se a banca perguntar "e o banco do
  chat?", não há resposta.
- **Correção:**
  1. Tirar a pergunta do `log.info` em `app.py:192` (basta o `ident`). Nos logs do painel, escrever o pseudônimo em
     vez do e-mail.
  2. Em `apagar_usuario` e `apagar_antes`, rodar `VACUUM` depois do `DELETE` (ou `PRAGMA secure_delete=ON` ao
     conectar).
  3. Na tela de confirmação do painel e no `sistema/LEIA-ME.md` §7.3, dizer com todas as letras que as conversas do
     chat se apagam no painel do Open WebUI (Usuários › apagar a conta, que apaga as conversas). Não escrever no
     `webui.db` à mão.
  4. Guardar só as 3 cópias `webui.db.copia-*` mais recentes, ou apagá-las depois de confirmar que o login
     funcionou.
  5. Trocar o pseudônimo por HMAC, com uma chave no `.env` (a própria doc já propõe).

  Teste antes, no `test_sistema.py`: depois de `apagar`, nenhum arquivo em `dados/` contém o e-mail nem a pergunta.
- **Esforço:** M (os itens 1, 2 e 4 são P cada um).

### A3. A chave da API dá acesso total ao painel, inclusive para trocar a senha do administrador. **Média**

- **Onde:** `sistema/painel/rotas.py:186-187` (`exigir_admin` aceita a chave como sessão). `:225-229` (entrada pela
  chave). `:313-329` (senha provisória para **qualquer** e-mail, inclusive de conta `admin`).
  `sistema/chat/.env` (a chave em texto puro).
- **Problema:** a mesma chave serve para duas coisas: o Open WebUI consultar a base e alguém administrar o painel.
  A chave está em texto puro no `.env` do chat, no ambiente do processo do Open WebUI e na tela de Conexões do
  administrador do Open WebUI. Assim, o argumento "a API guarda só o hash" (`chave_api.py:3-5`) perde força, porque
  a chave em claro está uma pasta abaixo. Quem tem a chave consegue, nesta ordem: entrar no painel, gerar uma senha
  provisória para o e-mail do administrador, entrar no chat como administrador e exportar os dados de todos.
- **Cenário:** um `.env` copiado num pendrive, num print ou no OneDrive (A1) vira o controle total do chat e dos dados.
- **Correção:**
  1. Deixar o painel aceitar só a conta de administrador do chat ou o link de uso único. Para o caso sem chat,
     criar uma `LASTREA_CHAVE_PAINEL_SHA256` separada, que o `python -m sistema.acesso` gera e mostra uma vez.
  2. Em `senha_provisoria`, recusar contas com papel `admin` (essas só pelo terminal, `python -m sistema.acesso.senha`).

  Os testes que entram no painel pela chave (`test_sistema.py`, `test_painel_navegador.py`) mudam junto. Escrever o
  teste primeiro, como pede o CLAUDE.md.
- **Esforço:** M.

### A4. Uma trava global sem fila visível: perguntas "fantasmas" seguram a base. **Média**

- **Onde:** `sistema/api/app.py:171` (`with estado.trava:` bloqueante). `:252` e `:247` (`asyncio.to_thread`, que
  não se cancela). O tempo-limite de cada chamada ao Ollama é de **1.800 s** em `experimento/base.py:695`
  (**CONGELADO**). O Open WebUI desiste em 600 s (`.env.exemplo:123`).
- **Problema:** quando o usuário clica em "parar", pergunta de novo ou fecha a aba, a consulta continua na thread e
  segura a trava. As próximas perguntas esperam em silêncio. Um Ollama travado segura a trava por até 30 min por
  chamada, e o artefato faz até 6 chamadas.
- **Cenário:** na defesa, o Daniel pergunta pelo artefato (~2 min), se impacienta, troca para "só validação" e
  pergunta de novo. A segunda resposta só começa depois da primeira; se ele repetir mais duas vezes, a tela fica
  muda por ~8 min.
- **Correção (fora do congelado):** em `consultar`, trocar por
  `if not estado.trava.acquire(timeout=5): return None, "A base está respondendo outra pergunta; tente em 2 min."`
  (com `try/finally: release`). No streaming, conferir `await request.is_disconnected()` antes de enfileirar.
  Mostrar no painel "ocupada desde HH:MM". Isso não muda nenhuma decisão, então o `test_sistema.py` continua igual.
  Acrescentar um teste com duas consultas simultâneas.
- **Esforço:** P/M.

### A5. O sistema não confere se os modelos do Ollama são os do experimento. **Média**

- **Onde:** `sistema/modelos/ollama.py:215-223` (confere só o **nome** `qwen2.5:3b` / `bge-m3`).
  `sistema/api/__main__.py:28-39`. O *digest* está gravado em `experimento/dados/gold/indice.json`
  (`digest_embed`) e nas respostas da bronze. `base.digest_modelo` já existe (`experimento/base.py:516`,
  **CONGELADO**, mas basta chamá-la).
- **Problema:** as etiquetas do Ollama mudam de conteúdo. Um `ollama pull` em outro dia, ou num computador novo,
  pode trazer outro `bge-m3`, e aí a busca densa muda sem nenhum aviso. Ao vivo, a Lastrea deixaria de ser o
  sistema medido. A ferramenta da GPU já recusa nesse caso (`ferramentas/LEIA-ME.md:270`); o sistema não.
- **Cenário:** no dia da defesa, o notebook formatado ou um `ollama pull` "para garantir" traz outro *digest*. As
  respostas mudam e ninguém percebe.
- **Correção:** em `ollama.situacao`, comparar `base.digest_modelo(cfg.embed)` com `indice.json["digest_embed"]` e o
  do LLM com o registrado. Se divergir, mostrar um alerta crítico no painel e uma linha no `iniciar`. Teste com um
  `/api/tags` falso.
- **Esforço:** P.

### A6. A tarefa agendada roda sem supervisão o código que estiver na pasta e esconde as falhas. **Média** (só se for agendada)

- **Onde:** `ferramentas/recaptura/agendar.ps1:9` (`-ExecutionPolicy Bypass -WindowStyle Hidden`).
  `ferramentas/recaptura/rodar.ps1:19-22` (`python` do PATH se o venv sumir; sem `$LASTEXITCODE`).
  `ferramentas/recaptura/recapturar.py:148-167` (o `main` sempre sai com 0, mesmo com as 4 fontes em erro).
- **Problema:**
  1. Todo dia às 7h13, a tarefa roda `rodar.ps1` e `recapturar.py` **como estiverem** na pasta. Esses arquivos
     mudam a cada `git pull`, e o chat do Claude também faz commits. Uma mudança errada, ou maliciosa, roda
     escondida com o usuário do Daniel, sem ele ver o código antes.
  2. Se `C:\venvs\tcc` sumir, o `python` do sistema roda, falha por falta de bibliotecas, e a tarefa aparece como
     "concluída" (0x0).
  3. O `Bypass` não é necessário: com `RemoteSigned` (o que o `COMO_EXECUTAR.md` já recomenda), scripts locais rodam.
  4. O `recaptura.log` cresce sem limite.
- **Cenário:** um mês depois, o alerta de frescor nunca apareceu porque a tarefa falhava todo dia com
  `ModuleNotFoundError`, e o Agendador mostrava sucesso.
- **Correção:**
  - Em `rodar.ps1`: `$py = "C:\venvs\tcc\Scripts\python.exe"`; `if (-not (Test-Path $py)) { exit 2 }`; depois de
    cada comando, `if ($LASTEXITCODE) { $falhou = 1 }`; no fim, `exit $falhou`.
  - Em `recapturar.py`: `sys.exit(1)` se alguma fonte tiver `ok=False` ou se houver alerta de frescor.
  - Em `agendar.ps1`: `-ExecutionPolicy RemoteSigned`.
  - Para o problema 1: rodar só se `git status --porcelain ferramentas/recaptura` estiver vazio, ou não agendar
    até a defesa (rodar à mão).
  - Teste: `test_recaptura.py` confere o código de saída.
- **Esforço:** P.

### A7. Dependências sem trava; o Open WebUI e o `uv` são instalados na hora. **Média**

- **Onde:** `requirements.txt:17-47` (só `fastapi`, `starlette`, `uvicorn` e `httpx` estão com `==`; os demais,
  `numpy>=1.26`, `scipy>=1.11`, `bcrypt>=4.2`, `deltalake>=1.0`, `duckdb>=1.3`, `pyarrow>=17`, `uv>=0.8`..., estão
  sem teto). `sistema/chat/iniciar_chat.py:78` (`open-webui==0.12.3`, mas as centenas de dependências dele são
  resolvidas na hora). `iniciar_chat.py:59` (`pip install uv` silencioso se faltar).
- **Problema:** um ambiente novo instalado amanhã pode trazer um `numpy` ou `scipy` com outro arredondamento (os
  `assert` dos cadernos e o nível 3 do `verificar` quebram) ou um `bcrypt` que muda de comportamento. A instalação
  do chat precisa de internet e de alguns GB, e é o passo mais frágil para um computador novo ou reformatado.
  Não há `--require-hashes`. O `neo4j` e o `ipykernel` entram mesmo sendo opcionais para o sistema.
- **Cenário:** no dia da defesa, num notebook emprestado, `pip install -r requirements.txt` traz `numpy 3.x`, e o
  `verificar.py` não termina em "tudo ok".
- **Correção:** congelar o ambiente que hoje dá "tudo ok" com `python -m pip freeze > requirements-lock.txt` (o
  `historico/codigo/codigo-grafo/requirements-lock.txt` é o precedente) e documentar
  `pip install -r requirements-lock.txt` como o caminho reprodutível. Para o chat:
  `uv pip freeze --python %LOCALAPPDATA%\tcc-open-webui\venv\...\python.exe > sistema/chat/requirements-chat.lock`
  e instalar por ele. Separar `requirements-opcional.txt` (neo4j, playwright). O `pip download` para a pasta
  `pacotes/` já está documentado; fazê-lo **com o lock**, para o chat também.
- **Esforço:** P (os locks) / M (o chat a partir do lock).

### A8. SQLite dentro de pasta sincronizada e sem cópia de segurança antes da demonstração. **Média**

- **Onde:** `sistema/registro.py:69-80` (sem WAL, sem backup). O `webui.db` só é copiado quando se troca uma senha
  (`senha.py:146`).
- **Problema:** o OneDrive mexer num SQLite aberto é uma causa conhecida de `database is locked` e, mais raro, de
  arquivo corrompido (a mesma causa do "Unlink of file" do Git, que o `COMO_EXECUTAR.md` já documenta). Não há
  rotina de cópia. Se o `webui.db` corromper, perde-se a conta de administrador, e a próxima conta criada vira a de
  administrador.
- **Cenário:** o painel mostra "Erro interno" no meio da defesa porque o OneDrive prendeu o
  `consultas.sqlite-journal`.
- **Correção:** resolve-se junto com A1 (os dados para `%LOCALAPPDATA%`). Acrescentar
  `python -m sistema.governanca copiar` (ou um item do checklist) que usa `sqlite3.backup` nos dois bancos para
  `%LOCALAPPDATA%\lastrea\copias\AAAAMMDD`. Opcional: `PRAGMA journal_mode=WAL` no `Registro`.
- **Esforço:** P.

### A9. Os logs crescem sem limite e aparecem no terminal projetado. **Baixa**

- **Onde:** `sistema/iniciar.py:94` (`open("a")` em `api.log`, `chat.log`, `ollama.log`) e `:107-108` (o `[api]`
  mostra cada linha). `rodar.ps1:20-22`.
- **Problema:** não há rotação. O terminal do `iniciar` mostra `[api] ... <pergunta>` e
  `painel: entrada de <e-mail>` (A2). Num telão, a banca vê os e-mails dos colegas do teste de usabilidade.
- **Correção:** `logging.handlers.RotatingFileHandler` (5 × 5 MB) na API, ou cortar o arquivo no `iniciar` quando
  passar de N MB. Para os e-mails no terminal, a correção é a mesma da A2 (sem pergunta nem e-mail no log).
- **Esforço:** P.

### A10. Sem conferência do cabeçalho `Host` (DNS rebinding) e com uma trava de login global. **Baixa**

- **Onde:** `sistema/api/app.py:156` (sem `TrustedHostMiddleware`). `sistema/painel/sessoes.py:60-74` (os erros
  contam para **todos**, não por conta).
- **Problema:** uma página maliciosa aberta no mesmo navegador pode, por DNS rebinding, falar com
  `127.0.0.1:8000` como se fosse da mesma origem. Ela não tem a chave, mas consegue: ler `/saude`, tentar 5 senhas
  por minuto em `/admin/entrar` e, de propósito, manter o login travado para o administrador de verdade. Como a
  autenticação é por cabeçalho `Authorization` (e não por cookie), não há CSRF, e isso está certo.
- **Correção:** `app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])`, mais um teste
  com `Host: evil.example` → 400.
- **Esforço:** P.

### A11. A trilha de auditoria grava o texto digitado no campo e-mail de uma entrada recusada, para sempre. **Baixa**

- **Onde:** `sistema/painel/rotas.py:242`. Pela política, a auditoria não passa pela retenção
  (`politica_de_dados.json:52-53`).
- **Problema:** se alguém digitar a senha no campo do e-mail (acontece), ela fica gravada para sempre na
  `auditoria`, que é visível no painel.
- **Correção:** gravar o pseudônimo, ou o texto só se casar com `^[^@\s]+@[^@\s]+$`; nos outros casos, gravar `"?"`.
- **Esforço:** P.

### A12. O e-mail de quem pergunta vem de um cabeçalho que qualquer dono da chave pode escrever. **Baixa**

- **Onde:** `sistema/api/app.py:237` e `:265` (`x-openwebui-user-email`).
- **Problema:** quem tem a chave registra perguntas em nome de qualquer e-mail, e isso polui a exportação da LGPD
  e as métricas por usuário. Para um sistema local, o efeito é só na qualidade dos dados.
- **Correção:** documentar o limite (o e-mail é "o que o chat disse") ou aceitar o cabeçalho só nas rotas
  `/v1/...`, e não na `/perguntar`.
- **Esforço:** P.

### A13. O cadastro do chat reabre a cada reinício. **Baixa** (PLAUSÍVEL)

- **Onde:** `sistema/chat/.env.exemplo:95` (`ENABLE_SIGNUP=true`) junto com `:127` (`ENABLE_PERSISTENT_CONFIG=false`).
  `sistema/chat/LEIA-ME.md:175` diz "cadastro fechado depois do administrador".
- **Problema:** o Open WebUI fecha o cadastro na memória depois da primeira conta. Sem configuração persistente, o
  `.env` vence a cada partida e o cadastro volta a ficar aberto (as contas novas chegam como `pending`, então o
  impacto é pequeno). O roteiro da seção 9, passo 1, testou sem reiniciar.
- **Correção:** depois de criar o administrador, `ENABLE_SIGNUP=false` no `.env` (ou o `iniciar` faz isso
  sozinho se o `webui.db` já tiver uma conta `admin`). Conferir: reiniciar e tentar `POST /api/v1/auths/signup`.
- **Esforço:** P.

### A14. A exportação pelo terminal grava dados pessoais onde o Git enxerga. **Baixa**

- **Onde:** `sistema/governanca.py:174` e `:211-212`. O exemplo do `LEIA-ME` usa `--saida dados.json`, na raiz.
- **Problema:** `dados.json` na raiz não está no `.gitignore`. Um `git add .` envia e-mails e perguntas para o GitHub.
- **Correção:** por padrão, gravar em `sistema/dados/exportacoes/` (ou em `%LOCALAPPDATA%`, ver A1) e recusar
  `--saida` dentro do repositório fora de pastas ignoradas. Ou, no mínimo, `*.export.json` no `.gitignore`.
- **Esforço:** P.

### A15. A senha do Neo4j vai na linha de comando. **Baixa**

- **Onde:** `ferramentas/neo4j/carregar.py:181` (`--senha` obrigatório). `testes/verificar.py` repassa `--neo4j-senha`.
- **Problema:** o PowerShell grava cada comando no histórico do PSReadLine
  (`%APPDATA%\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt`), em texto puro e para sempre.
- **Correção:** aceitar `NEO4J_SENHA` do ambiente, ou `getpass` quando `--senha` faltar.
- **Esforço:** P.

### A16. A saída do modelo entra no Markdown do chat sem escape. **Baixa**

- **Onde:** `sistema/api/formato.py:100` (`f"**{resultado.resposta}**"`).
- **Problema:** na variante sem controles, o valor do modelo vai cru para o Markdown do Open WebUI. Uma pergunta
  manipulada pode fazer o modelo devolver `![x](http://...)`, e o navegador carregaria a imagem (o
  `OFFLINE_MODE` não bloqueia o navegador). O efeito fica só na tela de quem perguntou, e as variantes com
  validação barram isso (V1/V3).
- **Correção:** tirar `[]()!*_` `` ` `` `<>` do valor antes de montar o texto (o valor é sempre curto).
- **Esforço:** P.

### A17. As sessões do painel continuam depois de trocar a senha ou o papel. **Baixa**

- **Onde:** `sistema/painel/sessoes.py:45-54` (as sessões ficam só na memória, 12 h, sem amarra com o
  `session_stamp` do chat).
- **Problema:** um administrador rebaixado a `user` no chat, ou que teve a senha trocada, continua no painel por
  até 12 h.
- **Correção:** em `conferir`, a cada N minutos, reler o papel da conta no `webui.db` e encerrar a sessão se não
  for mais `admin`. Ou encurtar a sessão para 2 h.
- **Esforço:** P.

### A18. O caminho com Docker convida a abrir a API para a rede. **Baixa** (PLAUSÍVEL)

- **Onde:** `sistema/chat/docker-compose.yml:161` (`host.docker.internal:8000`) contra a API em `127.0.0.1`
  (`configuracao.py:196`).
- **Problema:** se o contêiner não alcançar a API no loopback do Windows, o conserto "óbvio" é
  `LASTREA_HOST=0.0.0.0`. Isso põe a API **e o login do painel** na rede local (o Wi-Fi da faculdade), protegidos
  só pela chave e pela trava de 5 por minuto.
- **Correção:** escrever no `sistema/chat/LEIA-ME.md` §3: "não use 0.0.0.0; se o Docker não alcançar a API, use o
  jeito sem Docker". Na defesa, não usar o Docker.
- **Esforço:** P.

### A19. Downloads sem limite de tamanho e parsing de PDF não confiável na recaptura. **Baixa**

- **Onde:** `ferramentas/recaptura/recapturar.py:64-67` (`r.read()` sem limite). `:78`: o conteúdo baixado passa
  pelos extratores (pdfplumber) via `base.ingerir` (**CONGELADO**; basta chamá-lo).
- **Problema:** o TLS é verificado (o padrão do `urllib`) e o SHA-256 é comparado. Mesmo assim, um site
  comprometido ou um redirecionamento pode mandar centenas de MB, ou um PDF feito para travar o pdfminer, todo
  dia, sem ninguém olhando (A6).
- **Correção:** `r.read(50 * 2**20 + 1)`, recusando acima de 50 MB, e conferir `Content-Type`. O
  `ExecutionTimeLimit` de 30 min já limita o tempo.
- **Esforço:** P.

### A20. Um script citado na documentação não está no Git. **Baixa**

- **Onde:** `COMO_EXECUTAR.md:194` e o doc 11 (`_rodar_estudo2_parte5.ps1`, `_parte4.ps1`). Não existem no
  repositório nem no histórico.
- **Problema:** a reprodutibilidade do estudo 2 depende de um `.ps1` que só existe no notebook (provavelmente
  rodado com `Bypass`). Ele também pode acabar num `git add .` com caminhos locais.
- **Correção:** versionar o script (em `experimento2/` não pode, porque o `congelamento.json` não muda; em
  `ferramentas/estudo2/` pode) ou registrar no doc 11 a sequência exata de comandos que ele rodou.
- **Esforço:** P.

---

## O que está bem feito (para dizer na defesa)

- **A chave da API:** 256 bits (`secrets`), guardada só como SHA-256, comparada com `hmac.compare_digest`
  (`acesso/chave_api.py`). Sem hash gravado, a API recusa tudo.
- **As senhas:** bcrypt `$2b$12$`. O login com e-mail inexistente gasta o mesmo tempo, com um `HASH_FALSO`
  (`senha.py:48`), e não revela quais contas existem. Senhas acima de 72 bytes são recusadas, e não truncadas.
  Antes de redefinir uma senha, o banco é copiado de forma consistente (`sqlite3.backup`) e o `session_stamp` é
  trocado.
- **O SQL:** sempre com parâmetros `?`. Os nomes de coluna montados por f-string são constantes do arquivo
  (`registro.py:98,125,132,184`, `senha.py:157`). Nenhum `shell=True`, `os.system`, `eval` ou `pickle` no
  `sistema/`. Os `subprocess` usam lista de argumentos.
- **O painel:** CSP `default-src 'none'; script-src 'self'` sem `unsafe-inline` para scripts, `frame-ancestors
  'none'`, `nosniff`, `no-referrer`, `Cache-Control: no-store` nos dados. Conferi as ~80 interpolações em
  `innerHTML` do `painel.js`: o texto que vem do registro (pergunta, e-mail, valor barrado, motivo) passa sempre
  por `esc()`, e as interpolações sem `esc` são números ou constantes. O `test_painel_navegador.py` confere isso
  num Chromium. O arquivo estático só serve de uma lista fixa (sem `../`). Não há `/docs` nem `/openapi.json`.
- **A sessão:** token de 256 bits, guardado em `sessionStorage` (não em cookie, então não há CSRF). O link de uso
  único vai no `#fragmento` (não chega ao servidor nem aos logs), vale 10 min e é apagado do endereço com
  `history.replaceState`.
- **A rede:** a API, o chat e o Docker escutam só em `127.0.0.1`. No chat: `OFFLINE_MODE`, sem busca na web, sem
  execução de código, sem upload, `DEFAULT_USER_ROLE=pending`. As ações destrutivas pedem `confirmar: true` e
  ficam na trilha de auditoria. O `webui.db` é lido em `mode=ro` (`retorno.py:78`, `senha.py:67`).
- **O Git:** `.env`, `sistema/dados/`, `pacotes/`, `capturas/`, `trabalho/`, `recaptura.log` e `tabelas/` estão
  ignorados. `git log --all -- '*.env'` não mostra nada. As buscas por padrões de chave em todo o histórico
  (`tcc-…`, `sk-…`, `ghp_…`, `GOCSPX-…`, `BEGIN PRIVATE KEY`, hashes bcrypt, `OPENAI_API_KEY=`/`WEBUI_SECRET_KEY=`
  com valor) só acharam as duas chaves de teste legíveis, `tcc-chave-so-do-teste` e
  `tcc-chave-do-teste-do-navegador`, que não são segredos. Os únicos e-mails no repositório são `@exemplo.com` e um
  `@rfb.gov.br` que vem da própria fonte.

---

## Checklist do dia da demonstração ou da defesa

1. **Na véspera**, `git pull` e `python testes\verificar.py` em **"tudo ok"**. Não fazer `pull` no dia.
2. **Pausar o OneDrive** (ícone › Pausar › 24 h) antes de subir a Lastrea, para não haver trava de SQLite nem de
   `.git` (A1, A8).
3. **Desativar a tarefa agendada** da recaptura até o fim do dia, se ela existir:
   `Disable-ScheduledTask -TaskName "Lastrea - recaptura diaria"` (A6). Evita CPU e rede competindo com o Ollama
   às 7h13 ou na hora de ligar.
4. **Copiar os bancos:** `webui.db` e `consultas.sqlite` para uma pasta fora do OneDrive, com o chat fechado ou
   pelo `sqlite3 .backup` (A8).
5. **Conferir os modelos:** `ollama list` mostra `qwen2.5:3b` e `bge-m3`. Comparar o *digest* com o registrado
   (`experimento/dados/gold/indice.json` → `digest_embed`) até que a A5 entre no código. **Não** rodar
   `ollama pull` no dia.
6. **O chat já instalado:** abrir o `python -m sistema.iniciar` uma vez na véspera (a primeira instalação precisa
   de internet e de alguns GB). Ter a pasta `pacotes/` e o `%LOCALAPPDATA%\tcc-open-webui` intactos.
7. **O notebook na tomada**, o modo de energia em "Melhor desempenho", os outros programas pesados fechados (o
   artefato leva ~2 min na CPU).
8. **O plano B pronto:** se o Ollama falhar, `python -m sistema.iniciar --reproducao` (as 106 perguntas gravadas).
   Ensaiar a troca uma vez.
9. **Uma pergunta por vez:** esperar a resposta antes de perguntar de novo (A4). Para lado a lado, escolher as
   duas variantes **antes** de enviar.
10. **A conta de administrador:** confirmar que o login funciona na véspera. Ter o
    `python -m sistema.acesso.senha` à mão. Não mostrar `sistema\chat\.env` na tela.
11. **O terminal do `iniciar` fora do telão** (ou minimizado): ele mostra e-mails e o começo das perguntas (A2, A9).
12. **Dados pessoais:** se colegas usaram o chat para o teste de usabilidade, exportar ou apagar as consultas
    deles **e** as contas/conversas no painel do Open WebUI antes de projetar o painel (A2). Ou usar contas
    fictícias `@exemplo.com` na demonstração.
13. **Rede:** não mudar `LASTREA_HOST`. Conferir que http://127.0.0.1:8000/saude responde e que o Docker não está
    rodando outro Open WebUI na porta 3000 (A18).
14. **Depois da defesa:** `Ctrl+C`; aplicar a retenção ou apagar `sistema\dados\` se não for mais usar (como pede
    o `sistema/chat/LEIA-ME.md:181`). Apagar os `webui.db.copia-*` antigos. Reativar a tarefa só se fizer sentido.

---

## Não mexer (ao corrigir qualquer achado acima)

- **`experimento/`, inteiro: CONGELADO** (a tag `protocolo-congelado`, conferida no nível 0 do `verificar.py`).
  Inclui o `timeout=1800` (`base.py:695`) e o `digest_modelo` (`base.py:516`): as correções de A4 e A5 só **chamam**
  ou **envolvem** essas funções, a partir do `sistema/`.
- **CONGELADOS pelo estudo 2** (`experimento2/congelamento.json`): `sistema/congelado.py`,
  `sistema/controles/papel.py`, `sistema/controles/validacao.py`, `sistema/resposta/responder.py`,
  `sistema/resposta/tipo_pedido.py`. Nenhum achado pede mudança neles. A A4 fica em `sistema/api/app.py`.
- **`experimento2/avaliar2.py`** (`congelamento_avaliar2.json`), **`experimento2/congelamento.json`** e
  **`experimento2/PROTOCOLO.md`**: só a seção 9 do protocolo registra desvios.
- **A tag `protocolo-congelado`** e o repositório Faculdade: nunca `git push --tags`.
- **O comportamento de decisão:** o `testes/test_sistema.py` (equivalência nas 106 perguntas) tem de continuar
  passando. As correções A1 a A4, A9 a A12, A14 e A16 não tocam no caminho de resposta. A A16 muda só o texto
  exibido, então conferir se algum teste compara o texto literal.
- **`historico/`**: é o registro do que veio antes. Não limpar nem "corrigir" nada lá.
- **O banco do Open WebUI (`webui.db`)**: não escrever nele à mão para apagar conversas (A2). Usar o painel do
  próprio Open WebUI. O único ponto de escrita do sistema continua sendo o `senha.py`, com cópia antes.
- **`docs/`**: fica com o chat do Claude. O Claude Code só acrescenta o "Andamento" no doc 11. As frases a corrigir
  (`docs/15:109`, "o log só tem pseudônimo") vão como pedido ao chat.
