# ADR-0019: A conversa livre, que passa pela base primeiro, e a internet sob demanda

**Status:** aceita · **Data:** 21/11/2026

## Contexto

Na apresentação, as 6 variantes do chat respondem no formato do experimento: um valor curto (até 60 caracteres) e a
citação de um trecho. Isso é o que o TCC mede, mas, para quem assiste, pode parecer um robô de respostas prontas para
as 106 perguntas do gabarito, e não um modelo de linguagem de verdade. O Daniel pediu (21/11, 21h49) que a banca possa
perguntar qualquer coisa ao qwen2.5:3b ("Quais as críticas ao GTA VI?", "Vale a pena investir no Ibovespa hoje?",
"Escreva uma poesia sobre este TCC"), que o modelo saiba que dia é "hoje", e que a conversa **passe pela Lastrea
inteira**: a base primeiro, e a internet só se a base não tiver a resposta e a pessoa autorizar. A regra do TCC é sem
internet em tempo de execução; ela vale para o experimento e para as 6 variantes, e continua valendo.

## Decisão

1. **Uma variante a mais no chat, "Conversa livre (qwen2.5:3b)"**, marcada `livre=True` em `lastrea/configuration.py`.
   Ela não é do experimento: fica fora do Fluxo do ato 1, da equivalência com o experimento, da degradação da fila e
   das métricas do painel (o risco e a cobertura são da base do TCC). Fica no registro, como toda consulta (auditoria
   e LGPD), com a etapa em `execucao.conversa`.
2. **Três etapas, decididas pelo histórico** que o Open WebUI manda a cada mensagem (o servidor não guarda estado;
   `lastrea/serving/answer/conversation.py`):
   - **base:** a busca híbrida, o contexto e o modelo, com o esquema do experimento, mas a resposta em texto livre (até
     1.500 caracteres, 384 *tokens*); se o modelo diz NAO_CONSTA, ou cita um trecho que não existe, ele não inventa: o
     chat diz o que buscou e pergunta "Quer que eu procure na internet?";
   - **internet:** "sim" logo depois dessa pergunta busca no DuckDuckGo (`lastrea/serving/web_search.py`, a biblioteca
     `ddgs`, sem chave e sem conta) a pergunta de antes; os 5 primeiros resultados vão no prompt, e a resposta cita os
     links;
   - **modelo:** "só o modelo" responde com o que o modelo sabe, com a conversa até ali, marcado como sem fonte.
3. **O prompt diz o dia e a hora** de hoje (`conversation.hoje`, o horário do computador).
4. **A internet começa desligada a cada partida da API** e só o painel a liga (Operação › Serviços, cartão do modelo;
   `internet/ligar` e `internet/desligar` na lista fechada do ADR-0018), com a sessão de administrador e a auditoria.
   Desligada, o "sim" recebe a explicação de onde ligar, e nada sai do computador.
5. **No modo demonstração**, a conversa livre não roda (não há modelo): o chat diz para passar ao modo execução.

## Consequências

- A banca vê o LLM de verdade e o caminho inteiro: no chat, o andamento mostra cada passo ("Buscando a pergunta na base
  da Lastrea", "Achei 7 trechos", "A base não tem a resposta").
- Com a internet ligada e o "sim", **a pergunta sai do computador** para o DuckDuckGo (o e-mail de quem perguntou não
  vai). É o preço de buscar na web, e é por isso que o padrão é desligada e cada ligar fica na auditoria.
- O texto dos resultados da web entra no prompt: uma página pode tentar instruir o modelo. O risco é baixo aqui (o
  modelo não tem ferramentas nem acesso a nada; a saída vai só para o chat), e o prompt manda usar os resultados só
  como fonte.
- O DuckDuckGo pode recusar pedidos em excesso; a falha vira uma mensagem no chat, sem derrubar a consulta.
- Em perguntas de investimento, o prompt pede informação e proíbe recomendação de compra ou venda.
- Não testado aqui: o modelo de verdade e a busca de verdade (os testes usam dublês; `lastrea/tests/test_conversation.py`).
  A primeira prova é no computador do Daniel.
- O Fluxo 3D ainda mostra uma consulta da conversa livre como uma da base; a etapa de internet ou de "só o modelo" no
  Fluxo fica para a etapa 7 (o ato ao vivo).
