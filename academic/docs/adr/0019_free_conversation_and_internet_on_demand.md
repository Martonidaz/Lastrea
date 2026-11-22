# ADR-0019: A Lastrea (automático), com as travas do TCC em toda pergunta, e a internet sob demanda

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

**Revisão de 21/11, 23h33 (o primeiro teste do Daniel):** a primeira versão era uma variante à parte, "Conversa livre",
com a etapa da base em texto livre e sem portão. No teste, "Como está o clima em Lorena?" saiu como achada na base,
com uma fonte do Tesouro sem relação: o modelo escreveu que o clima não estava nos trechos, citou um trecho, e nada
conferiu. E escolher "Conversa livre" no seletor dava a entender que o modelo precisa ser adaptado para conversar. O
Daniel decidiu pelo modo automático com as travas:

1. **O modelo padrão do chat é a "Lastrea (automático)"** (`DEFAULT_MODELS` do Open WebUI), marcada `livre=True` em
   `lastrea/configuration.py`. Ela não é uma configuração do experimento: fica fora do Fluxo do ato 1, da equivalência
   com o experimento, da degradação da fila e das métricas do painel (o risco e a cobertura são da base do TCC). Fica
   no registro, como toda consulta (auditoria e LGPD), com a etapa e a nota do assunto em `execucao`. As 6 variantes
   do TCC continuam no seletor, como o modo manual, para comparar na banca.
2. **Três etapas, decididas pelo histórico** que o Open WebUI manda a cada mensagem (o servidor não guarda estado;
   `lastrea/serving/answer/conversation.py`):
   - **base:** o caminho completo do TCC (RAG+C+V), o mesmo da "Base com controles". Entregou: a resposta do TCC, com
     a fonte. Não entregou: "Não encontrei na fonte uma resposta para essa pergunta." Do assunto da base (a nota BM25
     mais alta ≥ 6; a calibração está no módulo), os links das fontes dos 3 trechos mais próximos, e a internet como
     segunda opção; fora do assunto, só "Quer que eu procure na internet?". Se um portão barrou, o porquê, em uma
     linha (sem o valor barrado);
   - **internet:** "sim" logo depois dessa pergunta busca no DuckDuckGo (`lastrea/serving/web_search.py`, a biblioteca
     `ddgs`, sem chave e sem conta) a pergunta de antes; os 5 primeiros resultados vão no prompt, e a resposta cita os
     links;
   - **modelo:** "só o modelo" responde com o que o modelo sabe, com a conversa até ali, marcado como sem fonte.
   A internet e o "só o modelo" precisam do modo execução; no modo demonstração, o chat explica o que falta.
3. **O prompt diz o dia e a hora** de hoje (`conversation.hoje`, o horário do computador).
4. **A internet começa desligada a cada partida da API** e só o painel a liga (Operação › Serviços, cartão do modelo;
   `internet/ligar` e `internet/desligar` na lista fechada do ADR-0018), com a sessão de administrador e a auditoria.
   Desligada, o "sim" recebe a explicação de onde ligar, e nada sai do computador.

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
- A fronteira do assunto é uma heurística (a nota BM25); a melhoria futura é um classificador que decide se o Qwen
  busca na base ou na internet (pedido do Daniel, 21/11; lastrea/README.md, seção 6).
- O Fluxo 3D mostra a etapa da base como a da RAG+C+V; a etapa de internet ou de "só o modelo" aparece sem a busca.
