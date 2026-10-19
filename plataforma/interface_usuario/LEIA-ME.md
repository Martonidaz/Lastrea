# O chat da Lastrea, para o usuário comum (Open WebUI)

O usuário comum (a pessoa das regras de negócio) pergunta num chat, no navegador, e recebe a resposta da base
com a fonte, ou "Não encontrei" com o motivo. O chat é o [Open WebUI](https://docs.openwebui.com), um projeto
aberto: ele cuida das contas (senha com hash bcrypt, login com Google ou Microsoft, aprovação pelo
administrador) e conversa com a API da base (`plataforma/servico`) como se ela fosse um provedor de modelos.
Cada variante da base aparece como um "modelo" no seletor:

| No seletor | Configuração do TCC | O que faz | Tempo na CPU |
|---|---|---|---|
| Base com controles (RAG+C+V) | RAG+C+V, o artefato | busca híbrida, validação e consistência entre 5 amostras | ~2 min |
| Base só com validação (RAG+V) | RAG+V | validação, uma chamada ao modelo | ~20 s |
| Base sem controle (RAG) | RAG | nenhum controle, só para comparar | ~20 s |

O topo do chat mostra **Lastrea (Open WebUI)**: o nome vem da variável `WEBUI_NAME` (o script e o Docker usam
`Lastrea` se o `.env` não disser outro), e o "(Open WebUI)" o próprio Open WebUI acrescenta, como pede a licença
dele. O administrador da base tem também um painel próprio, só leitura, na API: `http://127.0.0.1:8000/admin`
(seção 7).

Testado em 17/10/2026 com o Open WebUI 0.12.3, de ponta a ponta (seção 9).

## 1. Antes de começar

1. A API da base precisa estar no ar, num terminal à parte, na pasta TCC: `python -m plataforma.servico` (ou
   `python -m plataforma.servico --reproducao`, sem Ollama; README da plataforma).
2. A chave: na pasta TCC, `python -m plataforma.autenticacao`. O comando cria o `.env` desta pasta (cópia do
   `.env.exemplo`, com a chave da API e o segredo das sessões preenchidos). O `.env` guarda segredos: não o
   envie a ninguém.

## 2. Subir o chat sem Docker (PowerShell)

O Open WebUI ainda não roda no Python 3.13: o script cria um ambiente com o 3.12 (ou o 3.11). Se o computador
tiver o "py launcher" do instalador do python.org com uma dessas versões, ele a usa; se não tiver, instala o `uv`
no ambiente do TCC, e o `uv` baixa um Python 3.12 só para o chat, sem instalar nada no sistema. Rode com o
ambiente do TCC ativo, nesta pasta:

```powershell
powershell -ExecutionPolicy Bypass -File .\iniciar_webui.ps1
```

Na primeira vez, o script cria um ambiente Python e instala o Open WebUI nele (alguns GB e alguns minutos). O
ambiente e os dados do chat ficam em `%LOCALAPPDATA%\tcc-open-webui`, fora da pasta TCC, para o OneDrive não
sincronizar gigabytes nem o banco do chat. Depois, abra http://localhost:3000. Para parar: Ctrl+C.

## 3. Ou com Docker

Com o Docker Desktop aberto, nesta pasta: `docker compose up -d` e abra http://localhost:3000. Para parar:
`docker compose down` (as contas e as conversas ficam no volume `open-webui`). O `docker-compose.yml` usa o
mesmo `.env`; só troca o endereço da API, porque dentro do contêiner a API do Windows é `host.docker.internal`.

## 4. Contas

- **A primeira conta criada é a do administrador.** Crie-a logo depois de subir o chat.
- Depois dela, o Open WebUI **fecha o cadastro sozinho**. Para dar acesso a alguém: Painel do administrador ›
  Usuários › **+** (adicionar usuário, com uma senha provisória), ou deixe a pessoa entrar com Google ou
  Microsoft (seções 5 e 6).
- Quem entra pelo Google ou pela Microsoft chega como **pendente** e não vê nada até o administrador aprovar
  (Painel do administrador › Usuários › trocar o papel para "user").
- As senhas ficam no banco do chat só como hash bcrypt (`$2b$12$...`), conferido no teste da seção 9.

## 5. Login com Google (opcional)

1. No [Google Cloud Console](https://console.cloud.google.com), crie um projeto (ex.: "tcc-chat").
2. Em APIs e serviços › Tela de consentimento OAuth (Google Auth Platform): público **Externo**, em modo de
   teste, e cadastre como usuários de teste os e-mails que vão entrar.
3. Em Clientes › Criar cliente: tipo **Aplicativo da Web**; em URIs de redirecionamento autorizados, exatamente
   `http://localhost:3000/oauth/google/login/callback`.
4. No `.env` desta pasta, tire o `#` e preencha `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` e
   `GOOGLE_REDIRECT_URI` (a mesma URI do passo 3). Reinicie o chat: aparece o botão "Continuar com Google".

## 6. Login com Microsoft, contas pessoais (opcional)

1. No [portal do Azure](https://portal.azure.com) (a conta gratuita serve: ela cria o diretório onde o
   aplicativo é registrado), abra Microsoft Entra ID › Registros de aplicativo › **Novo registro**.
2. Tipos de conta: **Somente contas pessoais da Microsoft**. URI de redirecionamento, tipo Web, exatamente
   `http://localhost:3000/oauth/microsoft/login/callback`.
3. Em Certificados e segredos › Novo segredo do cliente: copie o **Valor** (aparece uma vez só).
4. No `.env`, preencha `MICROSOFT_CLIENT_ID` (o "ID do aplicativo (cliente)" da Visão geral),
   `MICROSOFT_CLIENT_SECRET` (o Valor do passo 3), `MICROSOFT_CLIENT_TENANT_ID` (já vem com
   `9188040d-6c67-4c5b-b112-36a304b66dad`, o identificador fixo das contas pessoais) e
   `MICROSOFT_REDIRECT_URI`. Reinicie o chat.

`OAUTH_MERGE_ACCOUNTS_BY_EMAIL` fica `false`: com `true`, quem criasse uma conta num provedor que não confere o
e-mail poderia entrar na conta de outra pessoa com o mesmo e-mail.

## 7. Na defesa

- **As sugestões da tela inicial** são os casos da demonstração (o chat mostra três por vez, sorteadas):

  | Sugestão | Pergunta | O que mostra |
  |---|---|---|
  | Taxa de custódia | p016 | resposta entregue (0,20%), com a fonte e a frase do trecho |
  | Juros semestrais | p074 | a validação aprova "2 dias úteis" (errado; o certo é 4), e a consistência barra: 0 de 5 amostras repetem |
  | Extrato do Tesouro | p076 | sem controle, "9h30" (errado; o certo é 18h); a V3 barra, porque o trecho citado não tem esse valor |
  | Cooperativas de crédito | p007 | a base não cobre o FGCoop; sem controle, o modelo inventa "250.000" citando o regulamento do FGC; a V1 barra |

- **Lado a lado:** abra `http://localhost:3000/?models=base-so-validacao,base-com-controles` (ou
  `base-sem-controles,base-com-controles`) e faça a pergunta: as duas respostas aparecem juntas. As telas
  da pasta `telas/` foram tiradas assim. Ao vivo, as consultas rodam uma de cada vez: o lado a lado com o
  artefato leva uns 2,5 min.
- **Plano B:** com a API em `--reproducao`, as 106 perguntas do gabarito respondem na hora, com as respostas
  que o experimento gravou (os modelos aparecem com "· gravado"). Uma pergunta fora do gabarito recebe um
  aviso.
- Cada pergunta é independente: a base não lê o histórico da conversa, só a última mensagem.
- **O que a base está usando:** `http://127.0.0.1:8000/admin`, com a chave da API (a `OPENAI_API_KEY` do `.env`
  desta pasta). O painel mostra os parâmetros congelados, as camadas (110 publicadas, 2 na quarentena, com o
  motivo), as fontes e as últimas consultas, com o valor que um controle barrou. É diferente do painel do
  administrador do Open WebUI, que cuida das contas.

## 8. Segurança e privacidade

| O quê | Como |
|---|---|
| Senhas | hash bcrypt no banco do Open WebUI; a API da base nunca vê senha |
| Quem entra | cadastro fechado depois do administrador; OAuth chega pendente; `DEFAULT_USER_ROLE=pending` |
| A API da base | só aceita pedidos com a chave (a API guarda só o hash SHA-256); escuta só em 127.0.0.1 |
| O chat | escuta só neste computador (127.0.0.1:3000); `CORS_ALLOW_ORIGIN` só para as próprias páginas |
| Nada sai do computador | sem busca na web, sem compartilhar conversas com a comunidade, sem execução de código, `OFFLINE_MODE` (sem baixar modelos nem buscar atualizações) |
| Valor barrado | nunca chega ao usuário comum; fica só no registro de consultas, para o administrador (painel `/admin` da API, com a chave) |
| Registro de consultas | SQLite local (`plataforma/dados/`), fora do Git; tem e-mails e perguntas (LGPD): apague ao fim da demonstração se não for usar |

Com `OFFLINE_MODE=true`, o Open WebUI tentaria carregar na partida um modelo de busca em documentos que a
plataforma não usa, e escreveria uma linha `ERROR ... SentenceTransformer`. O script e o Docker evitam isso com
`RAG_EMBEDDING_ENGINE=ollama` (seção 10); se a linha aparecer, é inofensiva.

## 9. Conferir depois de trocar a versão do Open WebUI

O teste da plataforma (`python plataforma\testes\test_plataforma.py`) cobre a API, não o Open WebUI. O roteiro
seguido em 17/10, com a API em `--reproducao`:

1. A primeira conta vira administradora; um segundo cadastro é recusado (403).
2. Um usuário pendente recebe 401 ao listar os modelos e ao perguntar; aprovado, vê as três variantes.
3. A sugestão "Taxa de custódia" devolve **0,20%** com a fonte; a p074 lado a lado mostra RAG+V entregando e RAG+C+V
   barrando.
4. Com a API lenta, as linhas de sinal de vida do streaming passam pelo Open WebUI sem erro, e a resposta fica
   gravada na conversa.
5. O título da conversa não chama a base (`Title generation is disabled`), e o registro da API não tem nenhuma
   pergunta "### Task".
6. O registro de consultas da API tem o e-mail de quem perguntou, e as senhas no banco do chat começam por `$2b$`.

## 10. Problemas comuns

- **"ERR_CONNECTION_REFUSED" em http://127.0.0.1:3000:** o chat ainda não subiu. Na primeira vez, depois das
  migrações do banco, ele leva um ou dois minutos; abra a página quando o terminal mostrar
  `Uvicorn running on http://127.0.0.1:3000`. Use 127.0.0.1, não `localhost`.
- **Erro "Cannot find an appropriate cached snapshot" ao subir:** inofensivo. É o modelo de busca em
  documentos do Open WebUI, que a plataforma não usa; o script agora define `RAG_EMBEDDING_ENGINE=ollama`,
  e o erro não aparece mais.
- **Nenhum modelo no seletor:** a API está no ar? Abra http://127.0.0.1:8000/saude. A chave do `.env` desta
  pasta é a mesma do hash em `plataforma\.env`? Rode `python -m plataforma.autenticacao` de novo e reinicie
  a API e o chat.
- **"A base não conseguiu consultar o modelo":** o Ollama está fechado; abra-o (ou use `--reproducao`).
- **A resposta do artefato não chega:** o limite é `AIOHTTP_CLIENT_TIMEOUT=600` (10 min); confira se o
  Ollama não está carregando outro modelo ao mesmo tempo.
- **Porta 3000 ocupada:** troque `3000` no script (ou no `docker-compose.yml`), em `WEBUI_URL`, em
  `CORS_ALLOW_ORIGIN` e nas URIs do OAuth.
