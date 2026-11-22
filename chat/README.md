# O chat da Lastrea, para o usuário comum (Open WebUI)

O usuário comum (a pessoa das regras de negócio) pergunta num chat, no navegador, e recebe a resposta da base com
a fonte, ou "Não encontrei" com o motivo. O chat é o [Open WebUI](https://docs.openwebui.com), um projeto aberto:
ele cuida das contas (senha com hash bcrypt, login com Google ou Microsoft, aprovação pelo administrador) e conversa
com a API da Lastrea (`lastrea/api`) como se ela fosse um provedor de modelos. Cada variante da base aparece como
um "modelo" no seletor:

| No seletor | Configuração do TCC | O que faz | Tempo na CPU |
|---|---|---|---|
| Base com controles (RAG+C+V) | RAG+C+V, o artefato | busca híbrida, validação e consistência entre 5 amostras | ~2 min |
| Base só com validação (RAG+V) | RAG+V | validação, uma chamada ao modelo | ~20 s |
| Base sem controle (RAG) | RAG | nenhum controle, só para comparar | ~20 s |

O topo do chat mostra **Lastrea (Open WebUI)**: o nome vem da variável `WEBUI_NAME`, e o "(Open WebUI)" o próprio
Open WebUI acrescenta, como pede a licença dele. O administrador tem também o painel da Lastrea, em
`http://127.0.0.1:8000/admin`, que mostra o sistema por dentro (seção 7).

Testado em 17/10/2026 com o Open WebUI 0.12.3, de ponta a ponta (seção 9), e de novo em 22/10, com o comando único
de então e o "esqueci a senha". Desde 18/11 (ADR-0018), quem sobe o chat é o painel: **Operação › Serviços**, "Ligar o chat".

## O que tem nesta pasta

| Arquivo | O que é | Quem usa |
|---|---|---|
| `open_webui.py` | o ambiente do chat (onde fica, como se instala), a configuração com que ele sobe e a linha que o sobe na porta 3000 | o painel (`lastrea\operations\services.py`), o "esqueci a senha" e os testes |
| `.env.example` | o modelo da configuração do chat (vai para o Git) | o `start.py` (ou `python -m lastrea.governance.access`), que o copia para `.env` e preenche a chave |
| `.env` | a configuração de verdade, com a chave da API e o segredo das sessões (fora do Git) | o `open_webui.py` (pelo painel) e o Docker |
| `docker-compose.yml` | o outro jeito de subir o chat, com o Docker Desktop | você, se preferir o Docker (seção 3) |
| `telas/` | as telas da demonstração (a resposta com fonte e os lados a lados) | os slides e o texto |
| `__init__.py` | faz desta pasta um pacote Python (`lastrea.chat`) | o Python |

## 1. Subir o chat: pelo painel

Com a Lastrea no ar (`python start.py`, na raiz), no painel, **Operação › Serviços**, cartão do chat: **Ligar o chat**.
O botão vira "Desligar o chat" quando o Open WebUI responde em http://127.0.0.1:3000; o que ele escreve vai para
`lastrea\data\chat.log`. O Ctrl+C no terminal do `start.py` também o fecha. Na primeira vez, ele instala o Open WebUI
num ambiente próprio, o que leva alguns minutos e alguns GB:

- **Por que um ambiente próprio:** o Open WebUI 0.12.3 ainda não roda no Python 3.13 (o do ambiente do TCC) e traz
  centenas de dependências com versões fixas, que brigariam com as do TCC. Ambientes separados não brigam.
- **Quem cria esse ambiente:** o `uv`, que vem no `requirements.txt`. Ele baixa um Python 3.12 só para o chat, sem
  instalar nada no sistema, e instala nele o Open WebUI 0.12.3, a versão testada.
- **Onde fica:** em `%LOCALAPPDATA%\tcc-open-webui` (o ambiente em `venv`, as contas e as conversas em
  `dados\webui.db`), fora da pasta do repositório: o OneDrive não sincroniza gigabytes, e o banco com os hashes das
  senhas não vai para a nuvem nem para o Git.

## 2. A API antes

O chat só responde com a API no ar. Ligado pelo painel, isso já vale: é a API que serve o painel.

## 3. Ou com Docker

Com o Docker Desktop aberto, nesta pasta: `docker compose up -d` e abra http://localhost:3000. Para parar:
`docker compose down` (as contas e as conversas ficam no volume `open-webui`). O `docker-compose.yml` usa o mesmo
`.env`; só troca o endereço da API, porque dentro do contêiner a API do Windows é `host.docker.internal`. Antes,
na raiz: `python -m lastrea.governance.access` (cria o `.env`) e `python -m lastrea.api` (a API).

## 4. Contas

**Desde 21/11, o chat é sem login** (decisão do Daniel): `WEBUI_AUTH=False`, o padrão do `open_webui.py`. O chat abre
direto na conversa; o Open WebUI entra sozinho com uma conta automática (`admin@localhost`, com a senha `admin` escrita
no código dele), que:

- **nunca entra no painel** (a senha é pública): o painel entra pelo link que o `python start.py` abre ou pela chave
  da API;
- **não aparece no registro de consultas**: a consulta fica anônima (`api/app.py`, `email_do_cabecalho`).

O Open WebUI recusa o modo sem login se o banco já tem contas. Por isso, na primeira partida sem login, a pasta
`dados` inteira (contas, senhas em hash e conversas) é renomeada para `dados-com-login-AAAAMMDD-HHMMSS`, ao lado dela,
e o chat começa do zero (`open_webui.arquivar_contas`). Nada é apagado. **Para voltar às contas:** feche o chat,
renomeie a cópia de volta para `dados` e ponha `WEBUI_AUTH=true` no `lastrea/chat/.env`. Daí em diante, vale o que
está abaixo.

**Cuidado:** sem login, quem abre o chat é administrador do Open WebUI. Neste computador (127.0.0.1) isso não importa;
para abrir o chat na rede ou na internet, ponha `WEBUI_AUTH=true` antes.

Com o login ligado (`WEBUI_AUTH=true`):

- **A primeira conta criada é a do administrador.** Crie-a logo depois de subir o chat. É com ela que você entra
  também no painel da Lastrea (`http://127.0.0.1:8000/admin`).
- Depois dela, o Open WebUI **fecha o cadastro sozinho**. Para dar acesso a alguém: Painel do administrador ›
  Usuários › **+** (adicionar usuário, com uma senha provisória), ou deixe a pessoa entrar com Google ou Microsoft
  (seções 5 e 6).
- Quem entra pelo Google ou pela Microsoft chega como **pendente** e não vê nada até o administrador aprovar
  (Painel do administrador › Usuários › trocar o papel para "user").
- As senhas ficam no banco do chat só como hash bcrypt (`$2b$12$...`), conferido no teste da seção 9.

## 5. Esqueci a senha

O Open WebUI não manda e-mail de recuperação (não há servidor de e-mail neste computador, e o projeto dele não tem
essa função). Quem redefine é o administrador, de três jeitos:

| Quem esqueceu | Como | Onde |
|---|---|---|
| um usuário comum | Painel do administrador do chat › Usuários › editar a conta › Senha | no chat, com a conta de administrador |
| um usuário comum | painel da Lastrea › Usuários › **Gerar senha provisória** (mostrada uma vez) | `http://127.0.0.1:8000/admin` |
| **o próprio administrador** (os dois painéis ficam trancados) | `python -m lastrea.governance.access.password` | num terminal, na raiz do repositório |

O comando lista as contas, pergunta qual e pede a senha nova duas vezes, sem mostrá-la:

```powershell
python -m lastrea.governance.access.password                                   # escolhe a conta numa lista
python -m lastrea.governance.access.password --email voce@exemplo.com          # direto
python -m lastrea.governance.access.password --email ana@exemplo.com --provisoria   # gera uma senha e a mostra uma vez
```

Ele copia o banco antes (`webui.db.copia-AAAAMMDD-HHMMSS`, ao lado dele), grava o hash bcrypt da senha nova e
derruba as sessões abertas daquela conta, como o próprio Open WebUI faz quando a senha é trocada no painel dele.
Funciona com o chat aberto ou fechado. Testado em 22/10 contra o Open WebUI 0.12.3 de verdade: depois da troca, a
sessão antiga recebe 401, a senha antiga é recusada, a nova entra, e as outras contas não mudam. O passo a passo
está no começo do `lastrea/governance/access/password.py`.

**Com o Docker**, o banco fica dentro do volume. Pare o contêiner, copie o banco para fora, redefina e devolva:

```powershell
docker compose stop
docker cp open-webui-open-webui-1:/app/backend/data/webui.db .\webui.db
python -m lastrea.governance.access.password --banco .\webui.db --email voce@exemplo.com
docker cp .\webui.db open-webui-open-webui-1:/app/backend/data/webui.db
docker compose start
```

(O nome do contêiner aparece em `docker ps -a`.)

## 6. Login com Google ou Microsoft (opcional)

**Google.**

1. No [Google Cloud Console](https://console.cloud.google.com), crie um projeto (ex.: "tcc-chat").
2. Em APIs e serviços › Tela de consentimento OAuth (Google Auth Platform): público **Externo**, em modo de teste, e
   cadastre como usuários de teste os e-mails que vão entrar.
3. Em Clientes › Criar cliente: tipo **Aplicativo da Web**; em URIs de redirecionamento autorizados, exatamente
   `http://localhost:3000/oauth/google/login/callback`.
4. No `.env` desta pasta, tire o `#` e preencha `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` e `GOOGLE_REDIRECT_URI`
   (a mesma URI do passo 3). Reinicie: aparece o botão "Continuar com Google".

**Microsoft, contas pessoais.**

1. No [portal do Azure](https://portal.azure.com) (a conta gratuita serve: ela cria o diretório onde o aplicativo é
   registrado), abra Microsoft Entra ID › Registros de aplicativo › **Novo registro**.
2. Tipos de conta: **Somente contas pessoais da Microsoft**. URI de redirecionamento, tipo Web, exatamente
   `http://localhost:3000/oauth/microsoft/login/callback`.
3. Em Certificados e segredos › Novo segredo do cliente: copie o **Valor** (aparece uma vez só).
4. No `.env`, preencha `MICROSOFT_CLIENT_ID` (o "ID do aplicativo (cliente)" da Visão geral),
   `MICROSOFT_CLIENT_SECRET` (o Valor do passo 3), `MICROSOFT_CLIENT_TENANT_ID` (já vem com
   `9188040d-6c67-4c5b-b112-36a304b66dad`, o identificador fixo das contas pessoais) e `MICROSOFT_REDIRECT_URI`.
   Reinicie.

Nos dois casos, a recuperação de senha passa a ser a do Google ou a da Microsoft. `OAUTH_MERGE_ACCOUNTS_BY_EMAIL`
fica `false`: com `true`, quem criasse uma conta num provedor que não confere o e-mail poderia entrar na conta de
outra pessoa com o mesmo e-mail.

## 7. Na defesa

- **As sugestões da tela inicial** são os casos da demonstração (o chat mostra três por vez, sorteadas):

  | Sugestão | Pergunta | O que mostra |
  |---|---|---|
  | Taxa de custódia | p016 | resposta entregue (0,20%), com a fonte e a frase do trecho |
  | Juros semestrais | p074 | a validação aprova "2 dias úteis" (errado; o certo é 4), e a consistência barra (*s* = 0), mas por formato: as amostras escreveram "2", sem a unidade, que a normalização trata como outro valor (o modelo repetiu o mesmo erro) |
  | Extrato do Tesouro | p076 | sem controle, "9h30" (errado; o certo é 18h); a V3 barra, porque o trecho citado não tem esse valor |
  | Cooperativas de crédito | p007 | a base não cobre o FGCoop; sem controle, o modelo inventa "250.000" citando o regulamento do FGC; a V1 barra |

- **Lado a lado:** abra `http://127.0.0.1:3000/?models=base-so-validacao,base-com-controles` (ou
  `base-sem-controles,base-com-controles`) e faça a pergunta: as duas respostas aparecem juntas. As telas da pasta
  `telas/` foram tiradas assim. Ao vivo, as consultas rodam uma de cada vez: o lado a lado com o artefato leva uns
  2,5 min.
- **Plano B:** a API no modo demonstração (o padrão do `python start.py`; no painel, "Voltar para o modo demonstração"): as 106 perguntas do gabarito respondem na hora, com as
  respostas que o experimento gravou (os modelos aparecem com "· gravado"). Uma pergunta fora do gabarito recebe um
  aviso.
- Cada pergunta é independente: a base não lê o histórico da conversa, só a última mensagem.
- **O que a base está fazendo:** o painel da Lastrea, `http://127.0.0.1:8000/admin`, com a mesma conta de
  administrador do chat. Ele mostra a pergunta passo a passo (a busca, o contexto, a resposta, cada controle e a
  decisão), o valor que um controle barrou (o usuário comum nunca o vê), a linhagem dos dados e o experimento. É
  diferente do painel do administrador do Open WebUI, que cuida das contas.

## 8. Segurança e privacidade

| O quê | Como |
|---|---|
| Senhas | hash bcrypt no banco do Open WebUI; a API da base nunca vê senha |
| Quem entra | sem login desde 21/11 (só neste computador); com `WEBUI_AUTH=true`: cadastro fechado depois do administrador, OAuth chega pendente, `DEFAULT_USER_ROLE=pending` |
| A API da base | só aceita pedidos com a chave (a API guarda só o hash SHA-256); escuta só em 127.0.0.1 |
| O painel da Lastrea | o link do `start.py`, a chave da API ou, com o login ligado, a conta de **administrador** do chat (a conta automática do chat sem login nunca entra); 5 tentativas erradas seguidas travam o login por um minuto; a página só roda o script dela (CSP) |
| O chat | escuta só neste computador (127.0.0.1:3000); `CORS_ALLOW_ORIGIN` só para as próprias páginas. Com o antigo passo 4 em `--rede` (29/10 a 18/11; hoje em `academic/history/operations_steps/`), escuta também no endereço da rede local, que entra no `WEBUI_URL` e no `CORS_ALLOW_ORIGIN`; a porta 3000 só abre no firewall em rede privada, e a API e o painel continuam em 127.0.0.1 |
| Nada sai do computador | sem busca na web, sem compartilhar conversas com a comunidade, sem execução de código, `OFFLINE_MODE` (sem baixar modelos nem buscar atualizações) |
| Valor barrado | nunca chega ao usuário comum; fica só no registro de consultas, para o administrador |
| Registro de consultas | SQLite local (`lastrea/data/`), fora do Git; tem e-mails e perguntas (LGPD): apague ao fim da demonstração se não for usar |

Com `OFFLINE_MODE=true`, o Open WebUI tentaria carregar na partida um modelo de busca em documentos que a Lastrea
não usa, e escreveria uma linha `ERROR ... SentenceTransformer`. O `open_webui.py` e o Docker evitam isso com
`RAG_EMBEDDING_ENGINE=ollama`; se a linha aparecer, é inofensiva.

## 9. Conferir depois de trocar a versão do Open WebUI

O `lastrea/tests/test_system.py` cobre a API, não o Open WebUI. O roteiro seguido em 17/10, com a API em `--reproducao`:

1. A primeira conta vira administradora; um segundo cadastro é recusado (403).
2. Um usuário pendente recebe 401 ao listar os modelos e ao perguntar; aprovado, vê as quatro variantes.
3. A sugestão "Taxa de custódia" devolve **0,20%** com a fonte; a p074 lado a lado mostra RAG+V entregando e
   RAG+C+V barrando.
4. Com a API lenta, as linhas de sinal de vida do streaming passam pelo Open WebUI sem erro, e a resposta fica
   gravada na conversa.
5. O título da conversa não chama a base (`Title generation is disabled`), e o registro da API não tem nenhuma
   pergunta "### Task".
6. O registro de consultas da API tem o e-mail de quem perguntou, e as senhas no banco do chat começam por `$2b$`.
7. (22/10) O `python -m lastrea.governance.access.password` troca a senha com o chat aberto: a sessão antiga recebe 401, a senha
   antiga é recusada e a nova entra; o login do painel da Lastrea aceita a conta de administrador e recusa a comum.

## 10. Problemas comuns

- **"ERR_CONNECTION_REFUSED" em http://127.0.0.1:3000:** o chat ainda não subiu. Na primeira vez, depois das
  migrações do banco, ele leva um ou dois minutos; espere o botão "Desligar o chat" aparecer no painel. Use 127.0.0.1, não `localhost` (no Windows, `localhost` pode ir para o IPv6, onde o chat não escuta).
- **Erro "Cannot find an appropriate cached snapshot" ao subir:** inofensivo. É o modelo de busca em documentos do
  Open WebUI, que a Lastrea não usa; o `open_webui.py` define `RAG_EMBEDDING_ENGINE=ollama`, e o erro não aparece.
- **Nenhum modelo no seletor:** a API está no ar? Abra http://127.0.0.1:8000/saude. A chave do `.env` desta pasta é
  a mesma do hash em `lastrea/.env`? Rode `python -m lastrea.governance.access` de novo e feche e abra de novo a Lastrea (Ctrl+C e `python start.py`) e ligue o chat pelo painel.
- **"A base não conseguiu consultar o modelo":** o Ollama está fechado: no painel, "Ligar o Ollama" (ou "Voltar
  para o modo demonstração").
- **A resposta do artefato não chega:** o limite é `AIOHTTP_CLIENT_TIMEOUT=600` (10 min); confira se o Ollama não
  está carregando outro modelo ao mesmo tempo.
- **Porta 3000 ocupada:** o chat já está aberto (pelo painel ou à mão). Se for outro programa, troque `PORTA` no
  `open_webui.py` (ou a porta no `docker-compose.yml`), em `WEBUI_URL`, em `CORS_ALLOW_ORIGIN` e nas URIs do OAuth.
- **"não abriu: [WinError 4551] Uma política de Controle de Aplicativo bloqueou este arquivo":** o Controle Inteligente
  de Aplicativos do Windows 11 bloqueia executáveis sem assinatura digital. Até 21/11, o chat abria pelo atalho
  `Scripts\open-webui.exe` que o pip gera, e ele foi bloqueado; desde então abre pelo `python.exe` do ambiente do chat
  (`open_webui.py`, `ENTRADA`), que o Windows deixa abrir. Se o erro voltar, é o `python.exe`: veja no PowerShell com
  `& "$env:LOCALAPPDATA\tcc-open-webui\venv\Scripts\python.exe" --version`.
- **A instalação do Open WebUI falhou no meio:** clique em "Ligar o chat" de novo; ele refaz só o que falta (o erro fica no `lastrea\data\chat.log`). Se o `uv` não
  conseguir baixar o Python 3.12 (rede da empresa), instale o Python 3.12 do python.org: o `uv` o encontra sozinho.
