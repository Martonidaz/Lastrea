# ADR-0018: Um script só, e o painel liga o Ollama, o chat e o modo da API

**Status:** aceita · **Data:** 18/11/2026 · **Substitui:** a ADR-0017 (os cinco passos, um por pasta)

## Contexto

Desde 29/10 (ADR-0017), subir a Lastrea levava cinco passos e três terminais abertos, um para a API, um para o chat e um
para os comandos. Para a apresentação de 30/11, o Daniel pediu (18/11, 19h23) um comando só, que abre o painel do
administrador. Pelo painel, o engenheiro de dados liga o resto. O doc 27 (etapa 13) tinha deixado isso para depois da
banca justamente por um motivo: a API passa a abrir programas no computador, e isso pede regras escritas antes do código.

A API não pode ser ligada pelo painel, porque é ela quem serve o painel. Então o script sobe a API e abre o painel, e o
painel liga o Ollama e o chat e troca o modo da API: de **demonstração** (as respostas que o experimento gravou, sem o
modelo) para **execução** (o modelo de verdade), e de volta.

## Decisão

1. **`python start.py`**, na raiz, num terminal só:
   - confere as bibliotecas e cria as chaves na primeira vez (o que o passo 1 fazia);
   - sobe a API no modo demonstração, que não precisa do Ollama;
   - abre o painel no navegador, já dentro, pelo link de uso único.

   O Ctrl+C fecha a API, e a API, ao fechar, fecha o que ela mesma abriu. `python start.py --share` faz o que fazia o
   `6_compartilhar`: o painel só de leitura pela internet.
2. **A rota `POST /admin/servicos/{nome}/{acao}`**, com uma lista fechada de ações:
   - `ollama/ligar` e `ollama/desligar`;
   - `chat/ligar` e `chat/desligar`;
   - `modo/execucao` e `modo/demonstracao`.

   Nenhuma ação recebe um comando, um caminho ou um argumento de quem chama: os programas e os argumentos estão no
   código (`lastrea/operations/services.py`).
3. **As travas de segurança:**
   - só uma sessão de administrador; a sessão só de leitura (`exigir_escrita`) recebe 403, e o link público nem deixa
     passar um POST;
   - a rota só existe quando a API é subida pelo `start.py` (`python -m lastrea.api --servicos`), e o `python -m
     lastrea.api` sozinho, como nos testes, não a tem;
   - a API continua só em `127.0.0.1`: ninguém na rede alcança a rota;
   - cada ação vai para a trilha de auditoria, com quem pediu, o quê e o resultado;
   - **desligar só fecha o que a API abriu.** Um Ollama aberto como aplicativo, ou um chat aberto à mão, não são tocados.
4. **A troca de modo espera a consulta em andamento terminar** (a mesma trava da fila). Ela só passa para a execução se
   o Ollama responder e os dois modelos estiverem baixados; senão, diz o que falta e continua na demonstração.
5. **Os cinco passos vão para `academic/history/operations_steps/`.** O que eles dividiam fica em
   `lastrea/operations/common.py`, que o `start.py` e o compartilhamento usam.

## Consequências

- **A favor:**
  - um comando e um terminal, em vez de cinco passos e três terminais;
  - na apresentação, o painel mostra o estado de cada serviço e liga o que faltar, sem trocar de janela;
  - a API sobe sempre, mesmo sem o Ollama, e o modo demonstração é o ponto de partida seguro.
- **Contra:**
  - a API ganha o poder de abrir dois programas fixos no computador; as travas do item 3 limitam esse poder;
  - o chat aberto pelo painel escreve só no `lastrea/data/chat.log`, e não na tela;
  - as opções `--rede` e `--publico` do antigo passo 4 (o chat na rede local ou pela internet) saem com os passos. Se
    fizerem falta, voltam como opções do `start.py`.

## Alternativas consideradas

- **Manter os cinco passos (ADR-0017).** Cada passo diz onde parou, mas são três terminais na frente da banca.
- **Um script que sobe tudo de uma vez**, sem o painel ligar nada: o comando único de antes de 29/10, que misturava as
  saídas e escondia o que faltava. O pedido era o painel no controle.

## Fontes

- `start.py`, `lastrea/operations/services.py`, `lastrea/admin_panel/routes.py` (a rota)
- `lastrea/tests/test_operations.py` (as ações, as travas e o `start.py`) e `lastrea/tests/test_panel_browser.py` (os
  botões)
- `academic/docs/27_panel_final_product.md`, etapa 13; `academic/docs/11`, andamento de 18/11
