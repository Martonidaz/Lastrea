# Mostrar a Lastrea pela internet: o chat e o painel só de leitura

Para o orientador e os colegas experimentarem a Lastrea **sem instalar nada, sem hospedar um site e sem custo**:
você manda dois links, e eles abrem no navegador. A Lastrea continua rodando no seu notebook; o link só vale enquanto
o notebook estiver ligado e o terminal do link, aberto.

| Para quem | Comando | O que a pessoa vê |
|---|---|---|
| o **orientador** | `python start.py --share` (ou, com a Lastrea já no ar, `python lastrea\operations\sharing\share_panel.py`) | o painel inteiro, **só de leitura** e **sem e-mails** |
| quem vai **perguntar** | saiu em 18/11 com os cinco passos (ADR-0018; seção 3) | — |

Uma vez só, antes da primeira vez, instale o programa do túnel (num PowerShell; não precisa de conta):

```powershell
winget install --id Cloudflare.cloudflared
```

Feche e abra o terminal depois de instalar, para o Windows achar o comando novo.

## 1. Como funciona: o túnel

O seu notebook não tem um endereço na internet: o roteador de casa não deixa ninguém de fora chegar até ele (e é
bom que não deixe). Um **túnel** inverte o caminho. O programa `cloudflared`, rodando no notebook, abre uma conexão
**de saída** até a Cloudflare, como o navegador faz ao abrir um site. A Cloudflare dá a essa conexão um endereço
público, `https://<quatro palavras>.trycloudflare.com`. Quando alguém abre esse endereço, o pedido chega à
Cloudflare, desce pela conexão que o notebook abriu e é entregue ao programa local (o chat, na porta 3000, ou a
vitrine do painel, na 8010). A resposta volta pelo mesmo caminho.

```
navegador do orientador ──https──▶ Cloudflare ◀══ túnel (aberto pelo notebook, de dentro para fora) ══ cloudflared
                                                                                                          │
                                                                    127.0.0.1:8010 (a vitrine) ◀──────────┘
                                                                          │ só leitura
                                                                    127.0.0.1:8000 (a API)
```

Por isso **nenhuma porta do roteador ou do firewall se abre**, e o endereço já vem com HTTPS (o cadeado do
navegador). É o *Quick Tunnel* da Cloudflare (TryCloudflare): gratuito e sem conta, com três limites, que valem para
uma demonstração (a página da Cloudflare, nas fontes abaixo):

- o endereço **muda a cada vez** que você abre o túnel (mande o link novo a cada sessão);
- **não há garantia de disponibilidade** (para a defesa, tenha o plano B: a demonstração local, doc 16);
- até 200 pedidos ao mesmo tempo, e sem *Server-Sent Events*. O painel não usa esse recurso. O chat entrega as
  respostas ao navegador pelo WebSocket, que o túnel aceita.

## 2. O painel só de leitura: três travas

O painel completo pode gerar senhas, exportar e apagar dados de pessoas. Pela internet, ele só pode ser **lido**, e
isso não depende de uma trava só (defesa em profundidade):

1. **A vitrine** (`lastrea\admin_panel\showcase.py`, porta 8010): é o que o túnel alcança, e não a API. Ela deixa passar
   só a página e as rotas de leitura. A entrada só passa com o código de leitura: a senha do administrador e a
   chave da API são recusadas, **mesmo certas**. O chat da API (`/v1`), o `/metrics` e as ações não existem por ali.
2. **A sessão de leitura** (`lastrea\admin_panel\read_only.py`): a API dá ao código o papel "leitor" e responde 403 a
   qualquer ação que mude algo (senha provisória, exportar, apagar, retenção), venha de onde vier.
3. **A máscara**: em toda resposta para o leitor, cada e-mail vira o pseudônimo (`pessoa:` + 12 caracteres do
   SHA-256), o mesmo do log, e o nome das contas do chat some. As perguntas e o passo a passo continuam visíveis:
   são o que o orientador quer ver.

O código do link tem 128 bits (`secrets.token_urlsafe(16)`): não se adivinha. Só o hash dele fica gravado em
`lastrea\data\read_only.json`, e o arquivo é apagado quando você fecha o terminal com Ctrl+C. Daí em diante, o link
não entra mais, mesmo com a API aberta. Por padrão o código vence em 12 horas (`--horas 48` para mais tempo).

**O que o leitor ainda vê:** o texto das perguntas que as pessoas fizeram no chat. Se um colega escrever algo
pessoal numa pergunta, o orientador verá. Avise quem for usar o chat.

## 3. O chat pela internet (até 18/11)

Saiu com os cinco passos (ADR-0018); o script está em `academic\history\operations_steps\step4_chat\`, e volta como
opção do `start.py` se fizer falta. Como funcionava: o `start_chat.py --publico` abria o túnel primeiro, põe o endereço dele no `WEBUI_URL` e no `CORS_ALLOW_ORIGIN` do Open
WebUI (sem isso, o chat recusaria os pedidos vindos do endereço novo) e sobe o chat. O chat continua escutando só em
127.0.0.1: quem chega de fora chega pelo túnel.

- **As contas:** quem abre o link cria uma conta, que fica **pendente** (`DEFAULT_USER_ROLE=pending`, no
  `lastrea\chat\.env`) até você aprovar no chat (Painel de administração › Usuários › mude o papel para *user*).
  Ninguém pergunta à base sem a sua aprovação. Prefira criar você mesmo as contas dos convidados.
- **A CPU:** a base responde uma pergunta por vez (cerca de 2,5 min na CPU). Com várias pessoas, as outras esperam na
  fila até 5 minutos e, depois disso, recebem "a base está ocupada".
- **O modo demonstração** (o padrão do `python start.py`) responde na hora as 106 perguntas do gabarito: bom para mostrar
  sem fila, mas qualquer pergunta fora delas recebe o aviso de que não há resposta gravada.

## 4. Quando NÃO abrir

- **Nunca durante a rodada do estudo 2** (`avaliar2.py responder`): a rodada precisa da CPU só para ela, e uma
  pergunta no meio mudaria os tempos e a ordem das chamadas (docs 20 e 11).
- Não deixe aberto sem ninguém usando: feche com Ctrl+C. O link morre junto.
- Não mande os links em lugar público (grupo grande, rede social): mande a quem vai usar.

## 5. Os testes

`lastrea\tests\test_sharing.py` (no nível 4 do `verify.py`), sem internet e sem o cloudflared de verdade, confere:

- o código grava só o hash e vence;
- a sessão de leitura não vê nenhum e-mail e recebe 403 nas quatro ações;
- a vitrine recusa a senha e a chave, e não tem `/v1` nem `/metrics`;
- o túnel é lido de um dublê do cloudflared;
- o endereço público entra no CORS do chat;
- no navegador, o link `#leitura=` abre o painel com o aviso, sem os botões e sem e-mail.

## Fontes

- Cloudflare, *Quick Tunnels* (os limites e o comando `cloudflared tunnel --url`):
  https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/
- Open WebUI, *Connection errors* (o `WEBUI_URL` e o `CORS_ALLOW_ORIGIN` atrás de um *proxy*; o WebSocket):
  https://docs.openwebui.com/troubleshooting/connection-error
