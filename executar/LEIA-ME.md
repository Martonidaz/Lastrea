# executar: subir a Lastrea em cinco passos

Cada passo tem a sua pasta, com um script e um LEIA-ME curto. Rode na **raiz do repositório**, com o ambiente do
TCC ativo (`C:\Lastrea\.venv\Scripts\Activate.ps1`), na ordem. Cada passo confere o anterior e, se faltar algo, diz qual
passo resolve. Ao terminar, cada um mostra o próximo comando.

| # | Pasta | Comando | Termina sozinho? | O que deixa pronto |
|---|---|---|---|---|
| 1 | `1_preparar` | `python executar\1_preparar\preparar.py` | sim | as bibliotecas conferidas; as chaves criadas na primeira vez (`sistema\.env` e `sistema\chat\.env`, fora do Git) |
| 2 | `2_ollama` | `python executar\2_ollama\conferir_ollama.py` | sim (o Ollama continua aberto) | o Ollama respondendo, com o `qwen2.5:3b` e o `bge-m3` |
| 3 | `3_api` | `python executar\3_api\subir_api.py` | **não: fica aberto** (terminal 2) | a API em `http://127.0.0.1:8000`, com o índice carregado |
| 4 | `4_chat` | `python executar\4_chat\subir_chat.py` | **não: fica aberto** (terminal 3) | o chat em `http://127.0.0.1:3000` (na 1ª vez, instala o Open WebUI: alguns minutos) |
| 5 | `5_abrir` | `python executar\5_abrir\abrir_navegador.py` | sim | o navegador aberto no chat e no painel do administrador |

```
terminal 1:  passo 1  →  passo 2  →  (depois do 3 e do 4) passo 5
terminal 2:  passo 3  (a API; fica aberta)
terminal 3:  passo 4  (o chat; fica aberto)
```

## Três jeitos de usar

| Para... | Rode | Pule |
|---|---|---|
| a demonstração, com o modelo de verdade | 1, 2, 3, 4, 5 | nada |
| sem o Ollama (as 106 perguntas do gabarito, com as respostas gravadas pelo experimento; o plano B da defesa) | 1, `subir_api.py --reproducao`, 4, 5 | o 2 |
| só o painel, para estudar o experimento e a linhagem | 1, `subir_api.py --reproducao`, 5 | o 2 e o 4 |
| o chat também para outros aparelhos da mesma rede, sem internet | 1, 2, 3, `subir_chat.py --rede`, 5 | nada (o firewall, uma vez: `4_chat\LEIA-ME.md`) |
| o chat e o painel **pela internet**, para o orientador e os colegas (sem hospedar nada, sem custo) | 1, 2, 3, `subir_chat.py --publico` e, num 4º terminal, `6_compartilhar\compartilhar_painel.py` (só leitura) | o 5 (os links aparecem nos terminais); **nunca durante a rodada do estudo 2** (`6_compartilhar\LEIA-ME.md`) |

**Duas pastas fora dos cinco passos.** `0_mudar_de_pasta\mudar_de_pasta.ps1` muda a Lastrea do OneDrive para
`C:\Lastrea`, uma vez só (`COMO_EXECUTAR.md`, seção 1). `6_compartilhar\` mostra a Lastrea pela internet, com um
túnel gratuito da Cloudflare (o LEIA-ME de lá explica o túnel e as três travas do painel só de leitura).

## Fechar

- **Ctrl+C** no terminal da API (passo 3) e no do chat (passo 4).
- O Ollama: se o passo 2 o abriu, `python executar\2_ollama\conferir_ollama.py --parar`; se ele já estava aberto como
  aplicativo, feche pelo ícone dele (perto do relógio), ou deixe aberto.

## Onde fica o que eles escrevem

Em `sistema\dados\` (fora do Git, porque o registro das consultas tem perguntas e e-mails):

| Arquivo | Quem escreve |
|---|---|
| `api.log` | o passo 3: tudo o que a API escreveu |
| `chat.log` | o passo 4: tudo o que o Open WebUI escreveu (na tela, só os avisos e os erros) |
| `ollama.log` e `ollama.pid` | o passo 2, quando ele abre o Ollama |
| `painel_link.txt` | o passo 3 cria o link de uso único do painel; o passo 5 o lê e apaga |

## Quando algo dá errado

| Mensagem | O que fazer |
|---|---|
| `faltam bibliotecas` (passo 1) | `pip install -r requirements.txt`, com o ambiente do TCC ativo |
| `O passo 1 resolve` | rode o passo 1 (falta a chave) |
| `O passo 2 resolve` | rode o passo 2 (o Ollama está fechado ou falta um modelo), ou suba a API com `--reproducao` |
| `a porta 8000 (ou 3000) já está ocupada` | a API (ou o chat) já está aberta noutro terminal: use aquela, ou feche-a com Ctrl+C |
| `a API não responde` (passo 4 ou 5) | o passo 3 não está aberto, ou ainda carrega o índice: espere a linha "API no ar" |
| o chat para na primeira vez | veja o fim do `sistema\dados\chat.log`; o `sistema\chat\LEIA-ME.md` tem os problemas comuns |

## Para quem mexe no código

- O que os cinco dividem (endereços, pastas, o link do painel, o jeito de rodar um programa que fica aberto e
  registrar o que ele escreve) está em `comum.py`.
- Os passos só chamam o que já existe em `sistema\`:
  - o passo 1 usa `sistema\acesso\chave_api.py`;
  - o passo 3 usa `python -m sistema.api`;
  - o passo 4 usa `sistema\chat\open_webui.py`.
- Teste: `python testes\test_executar.py`, que roda no `verificar.py`, com dublês no lugar do Ollama e do
  navegador. De ponta a ponta, ele sobe a API de verdade em modo reprodução.
- Até 28/10 havia um comando único, o `python -m sistema.iniciar`, que fazia os cinco passos num terminal só. Ele
  saiu em 29/10: um passo por pasta deixa claro o que cada um faz e onde parou.
