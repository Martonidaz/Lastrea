# operations: subir a Lastrea com um comando só

Desde 18/11/2026 ([ADR-0018](../../academic/docs/adr/0018_one_script_and_services_from_the_panel.md)), um comando
sobe a Lastrea, e o painel liga o resto. Rode na **raiz do repositório**, com o ambiente do TCC ativo
(`C:\Lastrea\lastrea\venv\Scripts\Activate.ps1`):

```powershell
python start.py             # a API no modo demonstração e o painel aberto no navegador, já dentro
python start.py --share     # o mesmo, e também o painel só de leitura pela internet (sharing\README.md)
```

O terminal fica aberto com a API. O **Ctrl+C** fecha a API, e a API, ao fechar, fecha o que o painel abriu.

## O que o start.py faz

1. confere as bibliotecas e, na primeira vez, cria as chaves (`lastrea\.env` e `lastrea\chat\.env`, fora do Git);
2. confere que a porta 8000 está livre;
3. sobe a API no **modo demonstração**: as respostas que o experimento gravou, sem o Ollama;
4. quando a API responde, abre o painel no navegador, já dentro (o link vale uma vez, por 10 minutos).

## O que o painel liga (Operação › Serviços)

| Cartão | Botão | O que acontece |
|---|---|---|
| A API | Passar para o modo execução | o modelo de verdade responde; só passa se o Ollama responder com o `qwen2.5:3b` e o `bge-m3` baixados. A troca espera a consulta em andamento terminar |
| A API | Voltar para o modo demonstração | as respostas gravadas de novo, sem o Ollama |
| O modelo | Ligar o Ollama / Desligar o Ollama | abre o `ollama serve` sem janela (até 3 min para responder); desligar só fecha o Ollama que o painel abriu |
| O chat | Ligar o chat / Desligar o chat | abre o Open WebUI em `http://127.0.0.1:3000` (na 1ª vez, instala: alguns minutos); desligar só fecha o chat que o painel abriu |
| O modelo | Ligar a internet / Desligar a internet | deixa a **conversa livre** buscar no DuckDuckGo quando a pessoa responde *sim* (ADR-0019); desligada a cada partida; as 6 variantes do TCC nunca buscam |

No chat, a variante **Conversa livre (qwen2.5:3b)** aceita qualquer pergunta: primeiro a base; se ela não tiver a
resposta, o modelo pergunta se pode procurar na internet (ADR-0019). Ela precisa do modo execução.

Para a demonstração com o modelo de verdade: **Ligar o Ollama**, esperar "no ar", **Passar para o modo execução**
e **Ligar o chat**. Um Ollama aberto como aplicativo (o ícone perto do relógio) é aproveitado e nunca é fechado
pelo painel.

As travas (ADR-0018, item 3): a lista de ações é fechada e está no código (`services.py`); só uma sessão de
administrador age (o link só de leitura recebe 403); a rota só existe com `--servicos`, que o `start.py` passa; a API
fica só em `127.0.0.1`; cada ação vai para a trilha de auditoria (Governança › Auditoria).

## Onde fica o que eles escrevem

Em `lastrea\data\` (fora do Git, porque o registro das consultas tem perguntas e e-mails):

| Arquivo | Quem escreve |
|---|---|
| `api.log` | o `start.py`: tudo o que a API escreveu (também na tela) |
| `ollama.log` e `chat.log` | o painel, quando liga o Ollama ou o chat |
| `panel_link.txt` | o `start.py` cria o link de uso único do painel e o apaga ao abrir o navegador |

## Quando algo dá errado

| Mensagem | O que fazer |
|---|---|
| `faltam bibliotecas` | `pip install -r requirements.txt`, com o ambiente do TCC ativo |
| `a porta 8000 já está ocupada` | a Lastrea já está aberta noutro terminal: use aquela, ou feche-a com Ctrl+C |
| no painel, `o Ollama não está instalado` | instale-o (https://ollama.com); a demonstração não precisa dele |
| no painel, `faltam modelos no Ollama` | num terminal: `ollama pull qwen2.5:3b` e `ollama pull bge-m3` (alguns GB, uma vez) |
| no painel, `não respondeu em ... min` | veja o fim do `lastrea\data\ollama.log` ou do `chat.log`; o `lastrea\chat\README.md` tem os problemas comuns |

## Para quem mexe no código

- `common.py`: o que o `start.py`, os serviços e o compartilhamento dividem (endereços, pastas, o link do painel, o
  jeito de rodar um programa que fica aberto e registrar o que ele escreve, o túnel).
- `prepare.py`: as bibliotecas, as chaves e a pasta antiga (o que era o passo 1).
- `services.py`: o Ollama, o chat e o modo; a rota fica em `lastrea\admin_panel\routes.py`.
- `sharing\`: o painel só de leitura pela internet.
- Testes: `lastrea\tests\test_operations.py` (as ações, as travas e o `start.py` de ponta a ponta, com dublês no lugar
  do Ollama e do chat) e `lastrea\tests\test_panel_browser.py` (os botões, clicados no navegador).
- Histórico: de 29/10 a 18/11, eram cinco passos, um por pasta, em três terminais (ADR-0017). Eles estão em
  `academic\history\operations_steps\`, com as opções `--rede` e `--publico` do chat, que saíram com eles.
