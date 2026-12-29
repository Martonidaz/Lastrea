# Defesa do TCC: perguntas e respostas

Para cada pergunta: a melhor resposta que você criou até agora e, embaixo dela, a resposta corrigida.

## Bloco 1: teoria

### Pergunta 1. Por que escolher a palavra mais provável pode levar a uma resposta errada, mesmo quando o modelo parece confiante?

**Sua melhor resposta (terceira tentativa):**

"Como o LLM tem os parâmetros congelados, depois de finalizado ele entende qual é a resposta mais provável para o contexto, com base no contexto em que foi treinado. E mesmo com um RAG, que de certa forma força o modelo a encontrar as palavras mais plausíveis dentro do contexto criado pelo RAG, o modelo erra porque encontrou as respostas mais prováveis para aquele contexto. Ele não vai encontrar a verdade."

**Avaliação:** o centro está certo (parâmetros congelados, o RAG só muda o contexto, o modelo escolhe o plausível e não o verdadeiro). Faltaram duas ideias: o treino premia o chute em vez do "não sei", e o que a Lastrea faz com isso.

**Cuidados que a banca exploraria:**

- Não diga "modelo fechado": soa como código fechado, e o Qwen tem pesos abertos. Diga "parâmetros congelados".
- Não diga "erro de cálculo de proximidade": o cálculo está correto; o problema é o objetivo (plausível em vez de verdadeiro).
- Não explique o erro com embeddings: eles descrevem como o modelo representa as palavras, não por que ele erra. No TCC, os vetores aparecem na busca (bge-m3), não no Qwen.
- Conhecimento desatualizado é real, mas é o problema que o RAG resolve. No caso dos 200 dias a resposta estava no contexto e o modelo errou mesmo assim.

**Resposta corrigida (para falar em cerca de 40 segundos):**

"O modelo gera a resposta um token por vez e, a cada passo, escolhe o mais provável. As probabilidades vêm dos parâmetros, que ficaram congelados no treino, e do texto de entrada, que inclui os trechos do RAG. Mais provável quer dizer mais parecido com o que o modelo já viu, e não verdadeiro: nada dentro dele confere o valor contra a fonte. Além disso, o treino e a avaliação premiam o chute, e não o 'não sei', por isso ele responde com confiança mesmo quando erra. No TCC, no título do Tesouro resgatado com 200 dias, os quatro valores da tabela (22,5%, 20%, 17,5% e 15%) estavam no contexto; o modelo precisava comparar 200 dias com as faixas, a de 181 a 360 dias é 20%, e ele respondeu 17,5%. Por isso a Lastrea trata a resposta como dado não confiável e a confere por regras contra a fonte antes de entregar."

**Frase curta para a banca:** "O modelo otimiza a plausibilidade, não a verdade. Por isso a Lastrea confere a resposta por regras contra a fonte."

**Para os slides:** o exemplo dos 200 dias (17,5% contra 20%).

### Pergunta 2 (próxima). Se o trecho certo estava no contexto e o modelo errou, para que serve o RAG? O que ele resolve e o que não resolve?

## Rascunho 5: a máquina de escrever automática (como o LLM gera uma resposta)

**Introdução da ideia.** Imagine uma máquina de escrever (LLM) que escreve sozinha.

**Requisito mínimo de funcionamento.** Para escrever (gerar o conteúdo), ela precisa ler um papel de entrada (prompt), com o pedido de escrita, e escreve a continuação em outro papel (o resultado gerado pelo modelo).

**Leitura da máquina.** Mas ela não lê como nós. Antes de ler, o texto passa por um picotador automático (tokenizador) que vem junto com ela. Ele separa o texto em pedaços de palavra (tokens) usando um dicionário fixo de pedaços (vocabulário) e troca cada pedaço pelo número dele no dicionário. O resultado é uma folha traduzida, uma fila de números (IDs dos tokens), e é só isso que a máquina enxerga.

**Escrita.** Antes de escrever cada token, a máquina dá uma nota de probabilidade a cada pedaço do dicionário (distribuição de probabilidade sobre o vocabulário). Essas notas saem das engrenagens, ajustadas na fábrica (o treino) e travadas desde então (parâmetros fixos). As engrenagens trabalham sobre tudo o que a máquina lê: a folha traduzida do pedido e o que ela já escreveu.

**Escolha (decodificação gulosa).** A máquina tem um painel, como o teclado do celular, que mostra os pedaços com as maiores notas. Na decodificação gulosa, ela aperta sempre o primeiro da lista, escreve, relê tudo, recebe novas sugestões e aperta o primeiro de novo, sem nunca apagar. Por isso, com o mesmo papel de entrada, ela escreve sempre o mesmo texto.

**Nota para os slides: a MingKwai.**

- A máquina imaginária: lê o papel de entrada e escreve a continuação, um token por vez.
- A inspiração real: a MingKwai, máquina de escrever chinesa de Lin Yutang, construída em Nova York nos anos 1940 e reencontrada em 2025, hoje na Universidade de Stanford. Uma janelinha mostrava caracteres candidatos para o datilógrafo escolher.
- A diferença: os candidatos da MingKwai vinham de um índice fixo; o LLM dá uma nota de probabilidade a cada token, e a gulosa escolhe sempre o de maior nota.

## Rascunho 6: a máquina com teclas e luzes

**A máquina.** Imagine uma máquina de escrever que escreve sozinha (LLM). Ela lê um papel de entrada com o pedido (prompt) e escreve a continuação em outro papel.

**A leitura.** Ela não lê como nós. Antes, um picotador automático (tokenizador) separa o texto em pedaços de palavra (tokens) e troca cada um pelo número dele no dicionário fixo (vocabulário). A máquina só enxerga essa fila de números (IDs dos tokens).

**As notas.** A máquina tem uma tecla para cada pedaço do dicionário. Antes de escrever, as engrenagens, ajustadas na fábrica e travadas (parâmetros fixos), trabalham sobre o que ela leu e acendem uma luz em cada tecla. Quanto mais forte a luz, maior a probabilidade do pedaço; todas juntas somam 100%.

**A gulosa.** Ela aperta sempre a tecla mais acesa. O pedaço escrito entra na leitura, as engrenagens acendem as luzes de novo, e ela aperta a mais acesa outra vez, sem nunca apagar. Por isso, o mesmo pedido dá sempre o mesmo texto.

## Por que a Lastrea entrega a gulosa (28/11)

**A dúvida.** "O mesmo pedido dá sempre o mesmo texto" não contradiz a ideia de que o LLM nunca dá a mesma saída? Não. As engrenagens são uma conta fixa: mesma entrada, mesmas notas. A variação vem da regra de escolha. A gulosa aperta sempre a tecla mais acesa, sem sorteio, e é repetível. A amostragem com temperatura sorteia a tecla e varia. Na Lastrea, a gulosa é a resposta entregue, e as cinco amostras com temperatura 0,7 variam de propósito, para o portão C.

**Detalhe de reforço.** Na prática, a gulosa pode variar quando duas teclas estão quase empatadas, porque a soma em ponto flutuante arredonda e depende da ordem. Por isso, cada rodada começa com o modelo recém-carregado e na mesma ordem de perguntas: 21 de 21 chamadas saíram idênticas.

**Cuidado de termo.** Evite "sistema dinâmico". Diga: "o modelo é uma conta determinística que produz probabilidades; a variação vem da regra de decodificação: a gulosa é repetível, e a amostragem sorteia."

**Sua resposta.** "A Lastrea entrega a resposta gulosa, porque essa resposta pode ser repetível e dessa forma ser rastreada pelo engenheiro. Embora nem sempre possa ser a resposta mais correta e por isso passa pelos portões."

**Avaliação.** Certa: entregue por ser repetível e rastreável, e conferida pelos portões porque pode estar errada. Ajustes: "pode ser repetível" passa a "é repetível"; "mais correta" passa a "certa", porque a resposta está certa ou errada. Evite dizer que a gulosa é escolhida por ser a mais provável: mais provável não é verdadeiro.

**Resposta corrigida.** "A Lastrea entrega a resposta gulosa porque ela é repetível e, por isso, pode ser rastreada e reproduzida pelo engenheiro. Mas a mais provável nem sempre é a certa, e por isso ela passa pelos portões."

**Para os slides:** no slide da gulosa, uma linha comparando gulosa (repetível, entregue) e amostragem (varia, usada no portão C).

## Rascunho 8: a máquina com teclas e luzes (28/11)

Correção do Rascunho 7: "linguagem da máquina" virou "dicionário fixo da máquina" (evita confundir com linguagem de máquina); a folha traduzida é a do pedido, não a do dicionário; a leitura inclui o que ela já escreveu; a folha de saída é sempre a mesma; voltou o passo em que o pedaço escrito entra na leitura; "sem nunca apagar" virou "sem nunca voltar atrás".

**A máquina.** Imagine uma máquina de escrever que escreve sozinha (LLM). Ela lê um papel de entrada com o pedido (prompt) e escreve a continuação em outro papel, a folha de saída.

**A leitura.** Mas ela não lê como nós. Antes, um picotador automático (tokenizador) separa o texto em pedaços de palavra (tokens). Ele troca cada pedaço pelo número dele no dicionário fixo da máquina (vocabulário). Assim, a folha do pedido vira uma folha traduzida, só com números. A máquina só enxerga essa fila de números (IDs dos tokens).

**As notas.** A máquina tem uma tecla para cada pedaço do dicionário. Antes de escrever, as engrenagens, ajustadas na fábrica e travadas (parâmetros fixos), trabalham sobre tudo o que ela lê: o pedido e o que ela já escreveu. Elas acendem uma luz em cada tecla. Quanto mais forte a luz, maior a probabilidade do pedaço; todas juntas somam 100%.

**A gulosa.** Ela aperta sempre a tecla mais acesa. O pedaço é escrito na folha de saída, e as luzes se apagam. Esse pedaço entra na leitura, junto com o pedido. As engrenagens acendem as luzes de novo, agora em outras intensidades, e ela aperta a mais acesa outra vez, sem nunca voltar atrás no que escreveu. Por isso, o mesmo pedido dá sempre o mesmo texto.

## Rascunho 9: a máquina com teclas e luzes, e por que ela erra (28/11)

**A máquina.** Imagine uma máquina de escrever que escreve sozinha (LLM). Ela lê um papel de entrada com o pedido (prompt) e escreve a continuação em outro papel, a folha de saída.

**A leitura.** Mas ela não lê como nós. Antes, um picotador automático (tokenizador) separa o texto em pedaços de palavra (tokens). Ele troca cada pedaço pelo número dele no dicionário fixo da máquina (vocabulário). Assim, a folha do pedido vira uma folha traduzida, só com números. A máquina só enxerga essa fila de números (IDs dos tokens).

**As notas.** A máquina tem uma tecla para cada pedaço do dicionário. Antes de escrever, as engrenagens, ajustadas na fábrica e travadas (parâmetros fixos), trabalham sobre tudo o que ela lê: o pedido e o que ela já escreveu. Elas acendem uma luz em cada tecla. Quanto mais forte a luz, maior a probabilidade do pedaço; todas juntas somam 100%.

**A gulosa.** Ela aperta sempre a tecla mais acesa. O pedaço é escrito na folha de saída, e as luzes se apagam. Esse pedaço entra na leitura, junto com o pedido. As engrenagens acendem as luzes de novo, agora em outras intensidades, e ela aperta a mais acesa outra vez, sem nunca voltar atrás no que escreveu. Por isso, o mesmo pedido dá sempre o mesmo texto.

**Por que a tecla mais acesa pode errar.** A máquina aperta a tecla mais acesa porque os engenheiros escolheram essa regra: nos testes, ela errava menos e saía sempre igual. Mas a luz mede o quanto a tecla combina com os textos da fábrica e com o que ela está lendo (a plausibilidade), e não a verdade. E nada dentro da máquina confere a tecla com a fonte. Nos 200 dias, a tabela inteira estava no pedido, e o 17,5% acendeu mais forte que o 20%.

**Cuidados.** Duas peças separadas: as engrenagens acendem as luzes (a intensidade vem do treino, não foi definida pelos engenheiros); a regra só aperta a mais forte. Diga "intensidade", não "frequência". O RAG muda o que ela lê e faz a tecla certa acender mais, mas acender mais não é ficar a mais acesa.

## Rascunho 10: a máquina, por que ela erra e por que ela chuta (28/11)

**A máquina.** Imagine uma máquina de escrever que escreve sozinha (LLM). Ela lê um papel de entrada com o pedido (prompt) e escreve a continuação em outro papel, a folha de saída.

**A leitura.** Mas ela não lê como nós. Antes, um picotador automático (tokenizador) separa o texto em pedaços de palavra (tokens). Ele troca cada pedaço pelo número dele no dicionário fixo da máquina (vocabulário). Assim, a folha do pedido vira uma folha traduzida, só com números. A máquina só enxerga essa fila de números (IDs dos tokens).

**As notas.** A máquina tem uma tecla para cada pedaço do dicionário. Antes de escrever, as engrenagens, ajustadas na fábrica e travadas (parâmetros fixos), trabalham sobre tudo o que ela lê: o pedido e o que ela já escreveu. Elas acendem uma luz em cada tecla. Quanto mais forte a luz, maior a probabilidade do pedaço; todas juntas somam 100%.

**A gulosa.** Ela aperta sempre a tecla mais acesa. O pedaço é escrito na folha de saída, e as luzes se apagam. Esse pedaço entra na leitura, junto com o pedido. As engrenagens acendem as luzes de novo, agora em outras intensidades, e ela aperta a mais acesa outra vez, sem nunca voltar atrás no que escreveu. Por isso, o mesmo pedido dá sempre o mesmo texto.

**Por que a tecla mais acesa pode errar.** A máquina aperta a tecla mais acesa porque os engenheiros escolheram essa regra: nos testes, ela errava menos e saía sempre igual. Mas a luz mede o quanto a tecla combina com os textos da fábrica e com o que ela está lendo (a plausibilidade), e não a verdade. E nada dentro da máquina confere a tecla com a fonte. Nos 200 dias, a tabela inteira estava no pedido, e o 17,5% acendeu mais forte que o 20%.

**Por que ela chuta em vez de dizer "não sei".** Na fábrica, os engenheiros mediram o desempenho da máquina com uma prova: o acerto valia um ponto; o erro e a folha em branco valiam zero. Depois de cada prova, as engrenagens eram ajustadas um pouco na direção que daria mais pontos, milhões de vezes. Elas foram travadas na regulagem que tirava a maior nota, e nessa prova chutar sempre valia mais que deixar em branco. Esse viés de recompensa ficou gravado na regulagem das engrenagens, uma cicatriz do treino: por isso ela prefere apertar alguma tecla a escrever "não sei", e erra com cara de confiante (Kalai et al., 2025). Como a máquina sempre produz, mesmo com defeito, a folha precisa ser conferida na saída: é aí que entra a fábrica, a Lastrea.

**Cuidados, dentro da analogia.**

- **Não é pressa nem desgaste.** A fábrica não tinha pressa e nenhuma peça se gastou: o vício é uma regulagem soldada nas engrenagens na saída da fábrica. Ela já vem assim e não muda com o uso, porque as engrenagens estão travadas.
- **Pontuar mais, não errar menos.** O técnico girou as engrenagens até a posição que tirava a maior nota na prova, e não até a que errava menos. Como a folha em branco valia zero, essa posição faz a máquina sempre apertar alguma tecla.
- **O vício mora nas engrenagens, não nas teclas.** As teclas são só o dicionário, uma para cada pedaço, e ficam sempre no mesmo lugar. Quem carrega a cicatriz são as engrenagens que acendem as luzes.

## Rascunho 11: a máquina e a fábrica (28/11)

**A máquina.** Imagine uma máquina de escrever que escreve sozinha (LLM). Ela lê um papel de entrada com o pedido (prompt) e escreve a continuação em outro papel, a folha de saída.

**A leitura.** Mas ela não lê como nós. Antes, um picotador automático (tokenizador) separa o texto em pedaços de palavra (tokens). Ele troca cada pedaço pelo número dele no dicionário fixo da máquina (vocabulário). Assim, a folha do pedido vira uma folha traduzida, só com números. A máquina só enxerga essa fila de números (IDs dos tokens).

**As notas.** A máquina tem uma tecla para cada pedaço do dicionário. Antes de escrever, as engrenagens, ajustadas na fábrica e travadas (parâmetros fixos), trabalham sobre tudo o que ela lê: o pedido e o que ela já escreveu. Elas acendem uma luz em cada tecla. Quanto mais forte a luz, maior a probabilidade do pedaço; todas juntas somam 100%.

**A gulosa.** Ela aperta sempre a tecla mais acesa. O pedaço é escrito na folha de saída, e as luzes se apagam. Esse pedaço entra na leitura, junto com o pedido. As engrenagens acendem as luzes de novo, agora em outras intensidades, e ela aperta a mais acesa outra vez, sem nunca voltar atrás no que escreveu. Por isso, o mesmo pedido dá sempre o mesmo texto.

**Por que a tecla mais acesa pode errar.** A máquina aperta a tecla mais acesa porque os engenheiros escolheram essa regra: nos testes, ela errava menos e saía sempre igual. Mas a luz mede o quanto a tecla combina com os textos da fábrica e com o que ela está lendo (a plausibilidade), e não a verdade. E nada dentro da máquina confere a tecla com a fonte.

**Por que ela chuta em vez de dizer "não sei".** Na fábrica, os engenheiros mediram o desempenho da máquina com uma prova: o acerto valia um ponto; o erro e a folha em branco valiam zero. Depois de cada prova, as engrenagens eram ajustadas um pouco na direção que daria mais pontos, milhões de vezes. Elas foram travadas na regulagem que tirava a maior nota, e nessa prova chutar sempre valia mais que deixar em branco. Esse viés de recompensa ficou gravado na regulagem das engrenagens, uma cicatriz do treino: por isso ela prefere apertar alguma tecla a escrever "não sei", e erra com cara de confiante (Kalai et al., 2025).

**A fábrica.** Como a máquina sempre produz, mesmo com defeito, entra a fábrica, a Lastrea. Ela guarda as fontes num arquivo de cartões perfurados, um cartão para cada trecho, cada um com a etiqueta de onde veio.

**A classificadora (RAG).** Quando chega um pedido, uma classificadora automática, como a de Hollerith, separa os cinco cartões que mais combinam com ele e os junta ao lote, antes de entrar na máquina. A classificadora não lê o sentido nem confere nada: ela só seleciona.

**A esteira de inspeção (os dois portões da entrega, como diz a errata).** Na saída, a folha passa por dois inspetores, nesta ordem. O primeiro é o da validação (V), com uma prancheta de três itens: o formato, se pediram um percentual e veio um percentual (V1); se o cartão citado estava no lote (V2); e se o valor está escrito nesse cartão (V3). Só se a folha passar por ele, o segundo, o da consistência (C), pede mais cinco folhas, agora sorteadas, e aprova se pelo menos duas repetirem o valor. A ordem não inverte: no código, as amostras só rodam depois da validação, o que poupa tempo da máquina.

**A quarentena e o rastreio.** Se algum inspetor reprova, a folha fica retida na quarentena, com o motivo, e o usuário recebe "Não encontrei". E toda folha, aprovada ou não, leva uma etiqueta de rastreio: de qual cartão veio, em qual chamada da máquina e em qual inspetor parou (linhagem). Assim, o engenheiro sabe o que falhou, quando e onde.

**Cuidados, dentro da analogia.**

- **Não é pressa nem desgaste.** O vício é uma regulagem soldada nas engrenagens na saída da fábrica; não muda com o uso, porque as engrenagens estão travadas.
- **Pontuar mais, não errar menos.** A regulagem ficou onde a máquina tirava a maior nota, e não onde errava menos.
- **O vício mora nas engrenagens, não nas teclas.** As teclas são só o dicionário.
- **Exemplo guardado para perguntas da banca:** o título do Tesouro com 200 dias (17,5% contra 20%), fora do texto principal.

## Roteiro de slides atualizado (base: Rascunho 11, 28/11)

Este roteiro substitui o anterior. A montagem continua para o fim, como combinado.

0. **Abertura: uma fábrica em volta de uma máquina.** Desenho: a fábrica com a máquina no centro. Frase: "Imagine uma fábrica construída em volta de uma máquina que escreve sozinha, mas que às vezes erra com toda a confiança."
1. **A máquina que escreve sozinha (LLM).** Desenho: o papel de entrada (prompt) entra, sai a folha de saída. Frase: "Ela não consulta fatos: continua o texto."
2. **O picotador e a fila de números (tokenizador).** Desenho: texto → pedaços de palavra (tokens) → números do dicionário (vocabulário, IDs dos tokens).
3. **As teclas e as luzes (probabilidades).** Desenho: um teclado com uma luz em cada tecla, de intensidades diferentes; as engrenagens travadas (parâmetros fixos) trabalham sobre o pedido e o que ela já escreveu. Frase: "Uma nota para cada pedaço; todas somam 100%."
4. **A gulosa.** Desenho: aperta a tecla mais acesa → o pedaço entra na leitura → as luzes acendem de novo. Frase: "Mesmo pedido, mesmo texto." Linha extra: gulosa (repetível, entregue) e amostragem (varia, usada no inspetor C).
5. **A inspiração real: a MingKwai.** Foto da máquina de Lin Yutang (anos 1940, hoje em Stanford). Diferença: candidatos de um índice fixo, contra probabilidades no LLM.
6. **Por que a tecla mais acesa pode errar.** Frase: "A luz mede a plausibilidade, não a verdade, e nada dentro da máquina confere a tecla com a fonte."
7. **Por que ela chuta: a cicatriz do treino.** Desenho: a prova da fábrica (acerto = 1; erro e folha em branco = 0) e as engrenagens travadas onde pontuavam mais (Kalai et al., 2025).
8. **A fábrica: o arquivo de cartões perfurados.** Desenho: as fontes viram cartões, cada um com a etiqueta de onde veio (camadas e chave estável). Referência visual: cartões de Hollerith e o processamento em lote (Tanenbaum, cap. 1).
9. **A classificadora (RAG).** Desenho: a classificadora separa os cinco cartões que mais combinam e os junta ao lote antes da máquina. Frase: "Ela só seleciona; não confere nada."
10. **A esteira de inspeção (portões V1, V2, V3 e C).** Desenho: dois inspetores na esteira (dois portões, quatro regras): primeiro o da validação, com três itens (formato; cartão citado no lote; valor escrito no cartão); depois o da consistência (pelo menos 2 de 5 folhas sorteadas repetem o valor).
11. **A quarentena e a etiqueta de rastreio (linhagem).** Desenho: folha reprovada → quarentena com o motivo → usuário recebe "Não encontrei"; toda folha leva a etiqueta (cartão, chamada da máquina, inspetor). Frase: "O engenheiro sabe o que falhou, quando e onde."
12. **Frase de comparação (opcional).** "É como uma usina: ela não conserta o reator, ela o cerca de sensores, barreiras e registros."

**Guardado para perguntas da banca:** o título do Tesouro com 200 dias (17,5% contra 20%), fora dos slides principais.

## Roteiro de slides: como o LLM gera uma resposta

1. **Uma máquina de escrever que escreve sozinha.** Desenho: o papel de entrada (prompt) entra na máquina e sai outro papel com a continuação. Frase: "O LLM não consulta fatos: ele continua o texto."
2. **O picotador e a fila de números.** Desenho: o texto passa pelo tokenizador, vira pedaços de palavra e cada pedaço vira o número dele no vocabulário.
3. **As teclas e as luzes.** Desenho: um teclado com uma luz em cada tecla, de intensidades diferentes; as engrenagens (parâmetros fixos) trabalham sobre o que a máquina leu. Frase: "Uma nota para cada pedaço; todas somam 100%."
4. **A decodificação gulosa.** Desenho: a máquina aperta a tecla mais acesa, o pedaço entra na leitura e as luzes acendem de novo. Frase: "Mesmo pedido, mesmo texto."
5. **A inspiração real: a MingKwai.** Foto da máquina de Lin Yutang (anos 1940, hoje em Stanford). Diferença: ela mostrava candidatos de um índice fixo; o LLM calcula probabilidades.

A montagem dos slides fica para o fim, como combinado; o texto do rascunho ainda será refinado.

## Fio condutor da apresentação: a fábrica em volta da máquina

**Abertura (slide 0, antes do roteiro acima).** "Imagine uma fábrica construída em volta de uma máquina que escreve sozinha, mas que às vezes erra com toda a confiança." A fábrica é a Lastrea; a máquina é o LLM.

**Ordem da apresentação.**

1. A fábrica vista de fora (a abertura).
2. Dentro da máquina: por que ela erra (slides 1 a 5 do roteiro).
3. De volta à fábrica: o RAG cola fichas do livro no papel de entrada; os inspetores em cada etapa são os portões; a etiqueta de rastreio em cada folha é a linhagem.

**Frase de comparação (uma só, sem trocar de analogia).** "É como uma usina: ela não conserta o reator, ela o cerca de sensores, barreiras e registros."

**Cuidados.** A Lastrea não corrige a máquina: confere a folha que sai, barra a reprovada e registra o motivo. A parte da fábrica (plataforma de qualidade de dados com rastreabilidade) precisa ter tanto peso quanto a máquina, como no TCC 24.

## Perguntas para treinar depois da revisão

- [ ] **Provável pergunta da banca:** "Se não fosse a decodificação gulosa, que outras formas existem de gerar a resposta, com e sem reprodutibilidade? Por que você não usou uma delas?" (Registrada em 28/11. Responder sem consultar; a avaliação e a resposta modelo entram aqui depois da rodada.)

## Respostas modelo de todos os blocos, na analogia da máquina (28/11)

Todas as respostas seguem a máquina e a fábrica do Rascunho 11. Os números são do TCC 24. Leia, corrija o que não soar como você e depois responda cada bloco sem consultar.

### Bloco 1. Pergunta 2: o que o RAG resolve e o que não resolve

**Na analogia.** As engrenagens foram travadas antes de a máquina conhecer as regras da corretora. A classificadora (RAG) junta ao lote os cinco cartões que mais combinam com o pedido. As engrenagens continuam as mesmas, mas agora leem mais coisa, e as luzes mudam.

**O que resolve.** Três coisas. A máquina passa a ter as regras da corretora sem ser refeita na fábrica, ou seja, sem retreino. Cada cartão leva a etiqueta de onde veio, então a folha pode citar a fonte. E, se a fonte muda, troca-se o cartão, e não as engrenagens.

**O que não resolve.** A leitura. Com o cartão certo no lote, a tecla certa acende mais, mas acender mais não é ser a mais acesa. A classificadora só seleciona; ninguém confere a folha que sai.

**Os números.** O LLM sozinho entregou 28 respostas, 25 erradas. Com o RAG, a precisão subiu 0,44 (de cerca de 0,11 para 0,547; p < 0,001). Mas o RAG ainda entregou 53 respostas, 24 erradas. A busca não foi o problema: a evidência estava entre os cinco primeiros trechos em 98% das perguntas, e nenhum dos 24 erros nasceu na busca.

**Frase para a banca.** "O RAG resolve a falta de conhecimento, não a leitura. Por isso a Lastrea confere a folha na saída."

### Bloco 1. Dimensões de qualidade de dados

**Na analogia.** A folha pode ter dois defeitos: sair com o valor errado, ou sair "Não encontrei" quando o cartão certo estava no arquivo.

**Resposta.** São duas das dimensões de Wang e Strong (1996). A exatidão falha na resposta errada; a completude falha na abstenção quando havia resposta. A precisão mede a exatidão do que é entregue, e o risco é 1 − precisão. A revocação mede a completude. Um portão que barra folhas tende a subir a precisão e baixar a revocação: é a troca do TCC.

### Bloco 1. Linhagem e o modelo PROV

**Na analogia.** É a etiqueta de rastreio de cada folha.

**Resposta.** A linhagem é o registro do caminho de cada dado: de onde veio e por onde passou (Buneman, Khanna e Tan, 2001). O PROV, do W3C, organiza esse registro em três peças. A entidade é uma coisa (o arquivo, o cartão, a folha) e responde "o quê?". A atividade é uma ação (a ingestão, a busca, a chamada à máquina, um portão) e responde "onde?" e "quando?". O agente é quem responde pela atividade (o extrator, o modelo, o engenheiro) e responde "por quem?".

**Exemplo do TCC (Figura 4).** Perguntado a partir de que horas uma aplicação aparece no extrato, o modelo respondeu "9h30" e citou o trecho T2, que dizia 18h. A etiqueta mostra o quê (a resposta e o trecho), quando (chamada nº 531, fonte capturada em 11/10/2026) e onde (o portão V3, porque 9h30 não está em T2). A cobertura foi completa: as 106 perguntas e as 742 chamadas têm a cadeia inteira.

### Bloco 1. Pergunta extra: alternativas à decodificação gulosa

**Na analogia.** São outras regras para escolher a tecla.

**Resposta.**

- **Amostragem com temperatura:** sorteia a tecla, dando mais chance às mais acesas. Varia a cada vez, a não ser que se fixe a semente do sorteio. É o que a Lastrea usa nas cinco amostras (temperatura 0,7, uma semente cada).
- **Top-k e top-p (núcleo):** sorteia só entre as k teclas mais acesas, ou entre as que somam p% da luz (Holtzman et al., 2020). Também variam sem semente.
- **Busca em feixe (beam search):** segue várias frases ao mesmo tempo e fica com a de maior probabilidade no total. É repetível, mas custa mais.

**Por que a gulosa.** É repetível sem depender de semente, é a mais barata numa CPU que já leva 143 s por pergunta, e as respostas são curtas, então ver a frase inteira ganha pouco. Repetível permite rastrear e reproduzir o erro. Mais provável não quer dizer certo, e por isso ela passa pelos portões.

### Bloco 3. Método e estatística, do zero

**Na analogia.** A fábrica precisa provar, com números, que a esteira de inspeção ajuda. Para isso, usa uma prova com gabarito: 106 perguntas de resposta conhecida, 32 para ajustar a esteira (validação) e 74 guardadas para a prova final (teste), 54 delas com resposta nas fontes e 20 sem.

**Precisão e risco.** De cada 100 folhas entregues, quantas estão certas. Sem a esteira (RAG): 53 entregues, 29 certas e 24 erradas, então precisão 29/53 = 0,547 e risco 24/53 = 0,453. Com a esteira (RAG+C+V): 40 entregues, 25 certas e 15 erradas, então precisão 0,625 e risco 0,375.

**Revocação.** De cada 100 perguntas que as fontes respondem, quantas receberam a folha certa. Sem a esteira: 29/54 = 0,537. Com a esteira: 25/54 = 0,463. A diferença é 4/54 = 0,074, os 7,4 pontos de custo.

**A diferença Δ.** Δ = 0,625 − 0,547 = 0,078: o risco caiu 7,8 pontos.

**Teste pareado.** As duas configurações saem do mesmo registro de respostas e são comparadas nas mesmas perguntas. Assim, a diferença vem da esteira, e não de perguntas mais fáceis num lado.

**Bootstrap.** Como saber se 0,078 não foi sorte? Sorteiam-se 74 perguntas do teste com reposição, como tirar bolas de uma urna e devolvê-las. Recalcula-se Δ. Repete-se 10.000 vezes. Os percentis 2,5 e 97,5 dos 10.000 valores dão o intervalo de confiança de 95%: de 0,002 a 0,165.

**Intervalo de confiança.** Se o experimento fosse repetido com outras perguntas, 95 de cada 100 intervalos feitos assim conteriam o valor verdadeiro. O intervalo é largo porque 74 perguntas são poucas.

**Valor-p.** É a chance de ver uma diferença ao menos tão grande se a esteira não tivesse efeito. Deu 0,023, abaixo de 0,05: a hipótese nula de H1 é rejeitada, e H1 se sustenta. O teste é unilateral, porque só a redução do risco conta como evidência.

**Relevância prática.** A estimativa (7,8 pontos) passa da diferença mínima de interesse (5 pontos), mas o limite inferior unilateral (0,01) não passa. Diga: "há efeito, mas ainda não dá para garantir que ele seja grande".

**Poder estatístico.** É a chance de a prova detectar um efeito que existe. Com 74 perguntas, o poder para 5 pontos era de 33%: um efeito desse tamanho passaria despercebido duas vezes em três. Para 80% seriam precisas cerca de 314 perguntas: n = \[(1,645 + 0,842) × 0,356 / 0,05\]² ≈ 314, com σ = 0,0414 × √74 ≈ 0,356. O tamanho do gabarito veio do custo: 7 chamadas por pergunta, cerca de 2,4 minutos na CPU.

**Quem fez o efeito (exploratório).** O inspetor de regras (validação) reduziu o risco em 0,067 (p = 0,038). O inspetor de consistência, em 0,015 (p = 0,38).

**A troca e o custo.** A esteira barrou 9 folhas erradas e 4 certas. Pela Equação 7, ΔC = −9·cFP + 4·cFN, que é negativo se cFP > 4/9 de cFN: vale a pena sempre que entregar uma folha errada custar mais que 4/9 de perder uma certa. Numa corretora, uma alíquota errada custa mais que um "Não encontrei". Por isso a F1, que pesa os dois erros igual, não melhorou (−0,010) e não é o critério certo.

**AURC e o ganho G (H2).** O inspetor C dá uma nota a cada folha. Se a nota fosse boa, ordenando as folhas da maior para a menor, as erradas ficariam no fim. O G mede isso: 0 é o acaso, 1 é a ordem ideal, negativo é pior que o acaso. Nas 41 folhas aprovadas pelas regras, 16 erradas, G = 0,05 (IC −0,23 a 0,34; p = 0,32, por permutação): quase o acaso. H2 não se sustenta, e, com poder baixo, isso não prova que o sinal não existe.

**Por que o inspetor C falhou.** 15 dos 24 erros se repetiram em todas as amostras. Entre as aprovadas, a nota máxima (s = 1) apareceu em 72% das certas e em 69% das erradas. Uma máquina que erra sempre igual tira nota máxima de consistência: é o erro sistemático.

**Frase para a banca.** "O ganho é significativo, mas modesto, e veio quase todo das regras. A consistência mede estabilidade, não verdade."

### Bloco 2. Prática: como a Lastrea funciona (versão pelo TCC 24; conferir no código)

**O caminho de uma pergunta, na fábrica.**

1. **Landing:** guarda os arquivos das fontes como chegaram, com o SHA-256 de cada um (a impressão digital que muda se um byte mudar).
2. **Bronze:** o manifesto de cada ingestão (URL, SHA-256, vigência e extrator).
3. **Silver:** as fontes viram 112 cartões (unidades), cada um com chave fixa, como RFB-IRPF:q734.
4. **Gold:** publica 110 cartões e retém 2 na quarentena (o artigo revogado do FGC e uma seção curta da B3). A reconciliação confere: 112 = 110 + 2.
5. **Serving (a classificadora):** busca lexical (BM25, as palavras exatas) e busca densa (bge-m3, o sentido), fundidas pela posição (RRF, k = 60). Vão à máquina os 5 melhores trechos, com os vizinhos da mesma seção, até 6.000 caracteres, rotulados T1, T2…
6. **A máquina:** Qwen2.5-3B-Instruct em 4 bits, no Ollama, só na CPU. Responde em JSON: o estado (responde ou não consta), a resposta (até 60 caracteres) e o rótulo do trecho citado. Uma resposta gulosa (temperatura 0) e 5 amostras (temperatura 0,7, uma semente cada).
7. **A esteira:** V1 formato, V2 citação, V3 ancoragem e C consistência (pelo menos 2 de 5). Decide pela primeira regra violada; o relatório traz todas.
8. **Saída:** aprovada, vai ao usuário; reprovada, fica na quarentena com o motivo, e o usuário recebe "Não encontrei". Tudo grava a linhagem.

**Por que Ollama e um modelo pequeno na CPU.** Processar no próprio computador, sem enviar dados a terceiros, que é um requisito de corretora. A placa de vídeo de 2 GB comportaria só 59% do modelo: pela Lei de Amdahl, o ganho máximo seria 2,4 vezes, e o estimado, 1,35. E a CPU e a GPU somam em ordens diferentes; como a soma em ponto flutuante arredonda, isso pode trocar teclas quase empatadas e mudar respostas. Na mesma ordem, com o modelo recém-carregado, 21 de 21 chamadas saíram idênticas.

**Aberto:** "os dois modos da demonstração" não aparecem no TCC 24. Precisamos conferir no código, com o seu computador.

### Bloco 4. Auditoria de defeitos (o que já se vê no texto; o repositório fica para o computador)

Para cada item, decida: admitir como limitação, corrigir antes de segunda ou não mexer.

- **Referência duplicada:** há duas entradas "DATABRICKS, 2026a" (Lineage in Unity Catalog e Manage data quality). Uma delas devia ser 2026c, e a citação da introdução fica ambígua. *Sugestão: corrigir.*
- **Resumo e matriz:** o resumo diz que os 24 erros foram "atribuídos à leitura do modelo", mas a Figura 5 separa 15 de leitura e 9 em que o modelo respondeu sem base. *Sugestão: dizer "na etapa do modelo", como nas Considerações Finais.*
- **O inspetor C barrou um erro pelo motivo errado:** as amostras disseram "2", sem a unidade, e não bateram com "2 dias úteis". *Sugestão: admitir; já está no texto.*
- **O limiar empatou:** a F1 empatou em 0,45 nos limiares 0,2 e 0,4, e a regra do empate escolheu 0,4. *Sugestão: admitir; a regra foi fixada antes.*
- **RAG+V é mais eficiente:** risco 0,390 contra 0,375, e 86 s contra 134 s por pergunta. *Preparar a resposta: o C entrou para testar H2; na operação, o TCC recomenda RAG+V.*
- **Ameaças do Quadro 9:** um só conferente, perguntas propostas por um LLM, poder de 33%, análise posterior ao teste, modelo pequeno e um só domínio. *Sugestão: admitir, com o que foi feito contra cada uma.*

### Bloco 5. Simulado da banca: as perguntas mais duras

1. **"O ganho é pequeno e o intervalo quase toca o zero. Isso vale?"** É significativo (p = 0,023), mas modesto, e o limite inferior não garante 5 pontos. Eu digo isso no texto. O poder era de 33%, então a conclusão honesta é: há efeito, e o tamanho pede replicação com cerca de 314 perguntas.
2. **"Por que não usar outro LLM como juiz?"** Porque o juiz também é uma máquina que escreve sozinha e também alucina. A Lastrea confere por regras sobre os dados citados, que dão sempre o mesmo resultado e podem ser auditadas.
3. **"Se a consistência não funcionou, por que mantê-la?"** Ela foi incluída para testar H2, e o resultado negativo é uma contribuição: com o contexto recuperado, o erro é sistemático, e a consistência fica cega para ele. Na operação, recomendo RAG+V.
4. **"A rastreabilidade não é só um log?"** Não: ela liga cada folha ao cartão, à versão da fonte pelo SHA-256, à chamada e ao portão, no modelo PROV. Com isso, os 24 erros foram localizados: nenhum nasceu na busca nem nos dados.
5. **"O gabarito foi feito por um LLM e conferido por uma pessoa só."** O LLM é diferente do avaliado, cada pergunta foi conferida no documento original, e uma segunda conferência automática concordou nas 82 verificáveis. Falta um segundo conferente humano, e eu registro isso como limitação.
6. **"Os portões teriam barrado os 17,5% dos 200 dias?"** Não. O valor estava no trecho citado, e as cinco amostras repetiram 17,5%. É o erro mal fundamentado, 58% dos erros, e pede o portão do papel do valor, proposto como continuidade.
7. **"Por que a F1 não melhorou, se você diz que melhorou?"** A F1 pesa igual a folha errada e a folha em branco. Numa corretora, a errada custa mais. Pelo custo, a troca compensa se uma errada custar mais que 4/9 de uma certa perdida.
8. **"O que há de original?"** Juntar linhagem e portões nos dados com portões na resposta do LLM, conferir por regras sem outro modelo, e medir contra um gabarito, com intervalo de confiança. As plataformas de dados param antes do LLM; as barreiras de LLM não têm linhagem nem taxa de erro absoluta.
9. **"Isso generaliza?"** Vale para um modelo de 3 bilhões de parâmetros, na CPU, com respostas curtas e fontes datadas. Só quatro pontos dependem do domínio: as fontes, a política de dados, os tipos da V1 e o gabarito. O resto se reaproveita.

### O TCC em 2 minutos, na analogia da máquina

> Imagine uma fábrica construída em volta de uma máquina que escreve sozinha. A máquina é um modelo de linguagem: ela lê o pedido em pedaços de palavra e, a cada passo, acende uma luz em cada tecla, mais forte onde a continuação é mais provável. Ela aperta sempre a mais acesa. Mas a luz mede plausibilidade, não verdade, e o treino premiou o chute em vez do "não sei". Por isso ela às vezes erra com toda a confiança.
>
> A fábrica é a Lastrea, uma plataforma de qualidade de dados. Ela guarda quatro fontes públicas em camadas, da Landing à Serving, com um portão em cada passagem. Quando chega uma pergunta, uma classificadora junta ao pedido os cinco trechos que mais combinam com ela: é o RAG. Na saída, dois inspetores conferem a folha: o da validação confere o formato, se o trecho citado foi lido e se o valor está nele; só então o da consistência confere se pelo menos duas de cinco folhas sorteadas repetem o valor. Reprovada, a folha fica na quarentena com o motivo, e o usuário recebe "Não encontrei". E toda folha leva uma etiqueta de rastreio, da fonte à resposta.
>
> Testei com 106 perguntas de resposta conhecida. A etiqueta localizou os 24 erros do teste na etapa do modelo, e nenhum na busca. Sem a esteira, a plataforma entregou 53 folhas, 24 erradas; com ela, 40, só 15 erradas. O risco caiu de 0,45 para 0,38, ao custo de 7 pontos de revocação. Quase todo o ganho veio das regras; a consistência foi cega, porque a máquina repetia o mesmo erro. A conclusão: a resposta de um LLM pode ser tratada como qualquer dado não confiável, rastreada, conferida e barrada antes da entrega.

## Rascunho 12: as partes que faltavam na analogia (28/11)

Estas partes se somam ao Rascunho 11. Ordem sugerida: o laboratório e o cliente logo depois da abertura; o arquivo em setores e a classificadora com dois leitores no lugar do bloco "A fábrica" e "A classificadora"; a prova final depois da quarentena.

**O laboratório caseiro (hardware).** Esta não é uma fábrica industrial: é uma oficina pequena e antiga, que copiou práticas da indústria (o notebook, de 2017). Na bancada trabalham só dois operários (o Intel Core i5-7200U, de 2 núcleos). A bancada tem o tamanho exato para a máquina caber inteira (os 20 GB de memória). Há uma bancada auxiliar mais rápida, mas pequena demais: só caberiam 59% da máquina, então ela não é usada (a placa de vídeo, de 2 GB). A máquina é da linha de entrada da fabricante, e não a premium: compacta, com 3 bilhões de engrenagens (parâmetros), e cada engrenagem feita mais fina para caber na bancada, ao custo de um pouco de precisão (4 bits, cerca de um quarto da memória). Por isso cada folha leva mais de dois minutos (143 s por pergunta, com as 7 chamadas). E tudo fica na oficina: nenhum dado sai para terceiros (Ollama, local).

**Um cuidado do laboratório.** O processador arredonda as contas, e a ordem das contas muda o último dígito. Quando duas teclas acendem quase igual, isso pode trocar a escolhida. Por isso, cada rodada começa com a máquina recém-ligada e com as perguntas sempre na mesma ordem: assim, 21 de 21 chamadas saíram idênticas.

**O cliente: uma corretora.** O laboratório trabalha para uma corretora fictícia. As regras dela estão em quatro fontes públicas: a Receita Federal, o FGC, o Tesouro Direto e a B3. Uma folha errada aqui é uma alíquota errada, que leva o cliente a uma decisão errada. Por isso, para essa corretora, entregar uma folha errada custa mais que entregar um "Não encontrei".

**O arquivo em setores (arquitetura medalhão).** Antes de virar cartão, cada fonte passa por cinco setores, com um inspetor em cada porta:

1. **Setor Landing (recebimento):** guarda o arquivo como chegou, com a impressão digital dele (SHA-256). Se o arquivo é o mesmo que foi capturado, recebe o carimbo **"Landing"**.
2. **Setor Bronze (registro):** preenche a ficha de entrada: de onde veio, a impressão digital, a vigência e quem extraiu. Ficha completa, carimbo **"Bronze"**.
3. **Setor Silver (triagem):** corta as fontes em 112 cartões padronizados, um por pergunta, artigo ou seção, cada um com uma chave que não muda, como RFB-IRPF:q734. Formato certo e chaves únicas, carimbo **"Silver"**.
4. **Setor Gold (acervo aprovado):** publica 110 cartões com o carimbo **"Gold"** e segura 2 na quarentena, com o motivo: o artigo revogado do FGC e uma seção curta da B3. A conta precisa fechar: 112 = 110 + 2, nada sumiu.
5. **Setor Serving (balcão):** organiza os índices para a classificadora achar os cartões rápido. Índices conferidos, carimbo **"Serving"**.

Só chega à classificadora o cartão com os cinco carimbos. Os carimbos ficam no cartão: são parte da etiqueta de rastreio (linhagem).

**A classificadora com dois leitores (busca híbrida).** A classificadora tem dois leitores. O primeiro procura as palavras exatas do pedido, sobretudo as raras, como o número de um artigo (BM25). O segundo procura o sentido, mesmo com outras palavras: ele transforma o pedido e cada cartão em vetores e compara os dois (bge-m3). Cada leitor monta a sua fila de cartões, mas as notas deles têm escalas diferentes e não se somam.

**A fusão pela posição (RRF).** Por isso, a classificadora junta as duas filas pela posição de cada cartão. Cada fila dá ao cartão 1 sobre (60 + a posição dele), e as duas parcelas se somam. O 60 evita que o primeiro lugar pese demais. No exemplo do TCC, o cartão com a resposta estava em 6º no primeiro leitor e em 1º no segundo: 1/66 + 1/61 ≈ 0,0315, o 3º lugar na fusão. Vão ao lote os 5 primeiros, com os vizinhos da mesma seção.

**A prova final do laboratório (estatística).** Para saber se a esteira ajuda, o laboratório fez uma prova com 106 perguntas de resposta conhecida: 32 para ajustar a esteira e 74 guardadas para a prova final, seladas antes. As duas versões responderam às mesmas 74 perguntas. Sem a esteira, saíram 53 folhas, 24 erradas; com a esteira, 40, só 15 erradas: o risco caiu de 0,45 para 0,38, e 4 folhas certas se perderam (7,4 pontos de revocação). Para ver se não foi sorte, sorteou-se a prova 10.000 vezes, como tirar bolas de uma urna e devolvê-las: a melhora ficou entre 0,002 e 0,165, com p = 0,023. Mas 74 perguntas são poucas: a chance de ver um efeito de 5 pontos era de só 33%, e seriam precisas 314. Quase toda a melhora veio dos inspetores de regras. O inspetor da consistência foi avaliado à parte: ordenando as folhas pela nota dele, as erradas não ficaram no fim (G = 0,05, quase o acaso), porque a máquina repetia o mesmo erro.

**Para a corretora, compensa?** A esteira barrou 9 folhas erradas e 4 certas. Compensa sempre que uma folha errada custar mais que 4/9 de uma certa perdida, e para uma corretora custa.

**O seu papel na história.** Você é o engenheiro de dados da oficina: montou os setores, desenhou os inspetores, conferiu o gabarito no documento original e lê a etiqueta de rastreio quando algo falha. Os inspetores e o catálogo só sugerem; quem corrige é você, e a correção passa pelos mesmos inspetores.

**Ordem final da analogia (28/11).** 1) o problema e a máquina; 2) por que ela erra e por que chuta; 3) a pesquisa: o erro não pode ser eliminado (Church e Turing, 4.4 do TCC), só barrado; 4) a oficina caseira e o cliente; 5) os setores com carimbos; 6) a classificadora com dois leitores e a fusão; 7) os dois inspetores; 8) a quarentena e a etiqueta; 9) o seu papel; 10) a prova final.

## Rascunho 13: a analogia completa, na ordem final (28/11)

**1. A máquina.** Imagine uma máquina de escrever que escreve sozinha (LLM). Ela lê um papel de entrada com o pedido (prompt) e escreve a continuação na folha de saída. Ela não lê como nós: um picotador automático (tokenizador) separa o texto em pedaços de palavra (tokens) e troca cada um pelo número dele no dicionário fixo (vocabulário); ela só enxerga essa fila de números (IDs dos tokens).

**2. As luzes.** A máquina tem uma tecla para cada pedaço. As engrenagens, ajustadas na fábrica e travadas (parâmetros fixos), trabalham sobre o pedido e o que ela já escreveu, e acendem uma luz em cada tecla (probabilidade); todas somam 100%.

**3. A regra dos engenheiros (gulosa).** Para escolher a tecla, os engenheiros instalaram uma regra, porque nos testes ela errava menos e saía sempre igual: apertar sempre a tecla mais acesa. É a decodificação gulosa. O pedaço escrito entra na leitura, as luzes acendem de novo, e ela segue sem voltar atrás; por isso, o mesmo pedido dá sempre o mesmo texto.

**4. Por que ela erra.** A luz mede a plausibilidade, o quanto a tecla combina com os textos da fábrica e com o que ela lê, e não a verdade. Nada dentro dela confere a tecla com a fonte.

**5. Por que ela chuta.** A prova da fábrica dava um ponto ao acerto e zero ao erro e à folha em branco; as engrenagens foram travadas onde pontuavam mais, e chutar sempre valia mais. É uma cicatriz do treino (Kalai et al., 2025).

**6. O erro não some.** A pesquisa mostrou que esse erro não pode ser eliminado: decidir se um enunciado decorre de premissas é indecidível (Church, 1936; Turing, 1937). Ele só pode ser barrado.

**7. A oficina (hardware).** Para barrá-lo, montou-se uma oficina em volta da máquina: a Lastrea. É uma oficina pequena e antiga, de 2017 (o notebook), que copiou práticas da indústria: dois operários (2 núcleos), uma bancada do tamanho exato da máquina (20 GB) e uma bancada auxiliar pequena demais (a GPU de 2 GB). A máquina é da linha de entrada (3 bilhões de parâmetros, 4 bits), e cada folha leva mais de dois minutos. Nenhum dado sai da oficina. Cuidado da oficina: cada rodada começa com a máquina recém-ligada e na mesma ordem (21 de 21 chamadas idênticas).

**8. O cliente.** A oficina trabalha para uma corretora fictícia; uma folha errada é uma alíquota errada, que custa mais que um "Não encontrei". A máquina não conhece as regras dessa corretora.

**9. Primeiro processo, feito antes: a fabricação dos cartões (camadas).** Antes de qualquer pedido, a oficina fabrica um arquivo de cartões a partir das fontes oficiais. Cada fonte passa por cinco setores, que carimbam o cartão com o seu nome: Landing (o arquivo guardado como chegou, com a impressão digital, SHA-256); Bronze (a ficha de entrada, com a origem e a vigência); Silver (os cartões padronizados, com chave que não muda); Gold (os aprovados são publicados e os reprovados ficam na quarentena, com o motivo; a regra é a reconciliação: tudo o que entra sai aprovado ou retido; no experimento, 112 entraram, 110 foram aprovados e 2 ficaram retidos); Serving (os índices, para achar rápido). Esse processo é refeito quando uma fonte muda.

**10. Segundo processo, a cada pedido: a classificadora (RAG).** O usuário entrega a folha de pedido, e uma máquina de triagem, a classificadora, escolhe os cinco cartões que mais combinam e os grampeia no pedido antes da máquina. Ela seleciona, mas não lê o sentido nem confere nada. Tem dois leitores: o primeiro procura as palavras exatas (busca lexical, BM25); o segundo procura o assunto, mesmo com outras palavras (busca densa, bge-m3). Como as notas não se comparam, ela junta as duas pilhas pela posição de cada cartão (fusão RRF) e grampeia os cinco primeiros. A máquina lê o pedido com os cartões, escreve a folha de saída e anota qual cartão usou.

**11. Os dois inspetores (portões da entrega).** Primeiro o da validação, com três itens: o formato (V1), se o cartão citado estava no lote (V2) e se o valor está escrito nele (V3). Só se a folha passar, o da consistência pede mais cinco folhas sorteadas e aprova se pelo menos duas repetem o valor (C).

**12. A quarentena e a etiqueta (linhagem).** Reprovada, a folha fica na quarentena com o motivo, e o usuário recebe "Não encontrei". Toda folha leva uma etiqueta de rastreio: de qual cartão veio, em qual chamada e em qual inspetor parou.

**13. O seu papel.** Você é o engenheiro de dados da oficina: montou os setores, desenhou os inspetores, conferiu o gabarito no original e lê a etiqueta quando algo falha. Quem corrige é você, e a correção passa de novo pelos inspetores.

**14. A prova final.** 74 perguntas de resposta conhecida, seladas antes. Sem os inspetores, 53 folhas, 24 erradas; com eles, 40, só 15 erradas, e 4 certas se perderam. Quase toda a melhora veio da validação; a consistência quase não ajudou, porque a máquina repetia o mesmo erro.

## Roteiro de slides final (base: Rascunho 13, 28/11)

Substitui os roteiros anteriores. A montagem continua para o fim.

0. **Abertura.** Uma oficina construída em volta de uma máquina que escreve sozinha, mas que às vezes erra com toda a confiança.
1. **A máquina que escreve sozinha (LLM).** O pedido entra, sai a folha de saída.
2. **O picotador e a fila de números (tokenizador).**
3. **As teclas e as luzes (probabilidades, parâmetros fixos).**
4. **A regra dos engenheiros: a gulosa.** Primeiro a escolha da regra, depois o funcionamento. Linha extra: gulosa (repetível, entregue) e amostragem (varia, usada no inspetor da consistência).
5. **A inspiração real: a MingKwai.**
6. **Por que ela erra:** a luz mede plausibilidade, não verdade.
7. **Por que ela chuta:** a cicatriz do treino.
8. **O erro não some:** Church e Turing; só pode ser barrado.
9. **A oficina caseira (hardware) e o cliente (corretora).**
10. **Primeiro processo: a fabricação dos cartões.** Os cinco setores e os carimbos Landing, Bronze, Silver, Gold e Serving; a reconciliação como regra, e 112 = 110 + 2 como dado do experimento.
11. **Segundo processo: a classificadora (RAG).** Os dois leitores (BM25 e bge-m3) e a fusão pela posição (RRF); os cinco cartões grampeados no pedido.
12. **Os dois inspetores (dois portões, quatro regras).** Validação com três itens, depois consistência.
13. **A quarentena e a etiqueta de rastreio (linhagem).**
14. **O seu papel:** o engenheiro de dados da oficina.
15. **A prova final:** 53 folhas e 24 erradas, contra 40 e 15; o custo de 4 certas perdidas.
16. **Frase de comparação (opcional):** a usina não conserta o reator; cerca-o de sensores, barreiras e registros.

## Bloco 3 na analogia: o controle de qualidade da oficina (28/11)

- **Precisão e risco:** de cada 100 folhas que saem pela porta, quantas estão certas; o risco é a fração com defeito.
- **Revocação:** dos pedidos que o arquivo sabia responder, quantos saíram com a folha certa; um inspetor rigoroso demais também barra folhas boas.
- **Teste pareado:** a mesma caixa de 74 pedidos passa pela oficina duas vezes, com e sem inspetores, para a diferença vir só deles.
- **Bootstrap:** sacudir a caixa: tirar 74 pedidos ao acaso, devolvendo cada um, refazer a conta e repetir 10.000 vezes.
- **Intervalo de confiança:** a faixa onde caem quase todos esses resultados: de 0,002 a 0,165.
- **Valor-p:** a chance de ver essa melhora se os inspetores não fizessem nada: 0,023.
- **Poder:** a força da lupa: com 74 pedidos, ela via uma melhora de 5 pontos em só um terço das vezes; seriam precisos 314.
- **Ganho G:** o inspetor da consistência dá nota a cada folha; se a nota fosse boa, as defeituosas iriam para o fim da fila. Deu 0,05, quase como embaralhar, porque a máquina repetia o mesmo erro e tirava nota máxima.
- **O custo:** a oficina jogou fora 9 folhas defeituosas e 4 boas; compensa sempre que uma folha errada custar mais que 4/9 de uma boa perdida, o que, para a corretora, é o caso.

## Tempo estimado da explicação

Estimativa pelo tamanho do texto, a cerca de 130 palavras por minuto (fala pausada). Confira com cronômetro num ensaio.

| Parte | Tempo estimado |
| --- | --- |
| A máquina, as luzes, a gulosa, por que erra e por que chuta (blocos 1 a 6 do Rascunho 13) | cerca de 3 min |
| A oficina, o cliente, os dois processos, os inspetores, a etiqueta e o seu papel (blocos 7 a 13) | cerca de 4 min |
| A prova final e o controle de qualidade (bloco 14 e o bloco 3 na analogia) | cerca de 2 a 3 min |
| **Total da analogia completa** | **cerca de 9 a 10 min** |
| Versão curta (o TCC em 2 minutos) | cerca de 2 min |

Se a apresentação tiver tempo fixo, confirme o limite com a banca e corte primeiro a MingKwai, o cuidado do arredondamento e o detalhe da fusão RRF.

## A entropia e os outros modelos, na analogia (28/11)

- **Entropia de Shannon e entropia semântica:** as cinco folhas sorteadas espalhadas na mesa. Se as cinco dizem a mesma coisa, não há dúvida, e a entropia é zero; se cada uma diz uma coisa, a dúvida é máxima. Exemplo do TCC: três dizem 20%, uma 25% e uma 17,5%: SE = −(0,6 ln 0,6 + 2 × 0,2 ln 0,2) ≈ 0,95 nat.
- **Escore de consistência (o que o inspetor usa):** quantas das cinco folhas repetem a folha da gulosa. No exemplo, se a gulosa disse 20%, s = 3/5 = 0,6, e passa, porque τ = 0,4 (duas de cinco). A entropia diz o quanto as folhas se espalham; o escore diz se elas confirmam a folha que seria entregue.
- **Gemma e Mistral (depois da entrega, fora do TCC 24):** máquinas de outras marcas, trazidas para conferir a própria prova, e não para escrever folhas. O Mistral (mistral:7b) é o conferente às cegas: lê a pergunta e o cartão original sem ver o gabarito; concordou em 61 de 78 (78,2%). O Gemma (gemma2:9b) vai escrever perguntas novas para a próxima prova, o estudo 3, que não rodou.

## Rascunho 15: resultados, conclusões, lições e futuro, na analogia (com as quatro peças e as ferramentas, logo abaixo) (28/11)

**1. O que a etiqueta mostrou (rastreabilidade, 4.1).** As 106 perguntas e as 742 chamadas têm a etiqueta completa. Ela localizou os 24 erros de RAG no teste: nenhum nasceu na classificadora (busca) nem nos setores (camadas). 15 nasceram na leitura da máquina, com o cartão certo no lote; 9, na decisão de responder quando devia dizer "Não encontrei". Os inspetores barraram 9 dos 24: a V3 barrou 4, a V1 3, a V2 1 e a consistência 1. Passaram 15, quase todos com o valor de um cartão que responde a outra pergunta (a matriz de detecção, Figura 5).

**2. O ensaio-piloto (4.2).** 20 pedidos, 140 chamadas, 45 minutos. Mostrou que o arquivo de cartões ajuda (a precisão subiu 0,56), mas que os inspetores ainda não reduziam o risco, e que a consistência ordenava pior que o acaso (G = −0,28): 6 dos 7 erros tiveram as cinco folhas iguais.

**3. A tabela da prova final (Tabelas 1 e 2).**

| Configuração | Entregues | Erradas | Risco | Revocação |
| --- | --- | --- | --- | --- |
| Só a máquina (LLM) | 28 | 25 | 0,89 | 0,06 |
| Com o arquivo (RAG) | 53 | 24 | 0,45 | 0,54 |
| + inspetor da validação (RAG+V) | 41 | 16 | 0,39 | 0,46 |
| + inspetor da consistência (RAG+C) | 52 | 23 | 0,44 | 0,54 |
| Os dois inspetores (RAG+C+V) | 40 | 15 | 0,38 | 0,46 |

H1 sustentada (Δ = 0,078; IC 0,002 a 0,165; p = 0,023); H2 não sustentada (G = 0,05). Quase todo o efeito veio da validação.

**4. As conclusões (4.3 e 5).** A resposta de uma máquina que escreve sozinha pode ser tratada como qualquer dado de origem não confiável: rastreada, conferida e barrada antes da entrega. O ganho é significativo, mas modesto. A troca compensa para a corretora (9 erradas barradas para 4 certas perdidas). Na operação, a configuração eficiente é RAG+V: risco quase igual (0,390 contra 0,375) em 86 s por pergunta, contra 134 s.

**5. As lições aprendidas.**

- O elo fraco é a leitura da máquina, não a classificadora: a evidência estava nos cinco primeiros cartões em 98% das perguntas.
- Com os cartões no lote, o erro de uma máquina pequena fica sistemático: ela erra sempre igual, e o inspetor da consistência fica cego (15 dos 24 erros se repetiram).
- O erro dominante (58%) é a folha mal fundamentada: cita um cartão real, mas com o valor de outra pergunta, e passa pela V3.
- A ordem das chamadas faz parte do experimento (o arredondamento do processador).
- As próprias fontes têm defeitos: o texto revogado do FGC e a Receita com 20% e 22% para a mesma faixa.

**6. As limitações (Quadro 9).** Um só conferente humano; perguntas propostas por um LLM; poder de 33%; análise da etiqueta posterior ao teste; máquina pequena e um só domínio; as sugestões do catálogo não foram avaliadas.

**7. O futuro.** Primeiro, um terceiro inspetor, o do papel do valor: confere se, na frase do cartão, o valor se refere ao que o pedido perguntou (já tem protótipo, para um estudo pré-registrado). Depois: uma IA de diagnóstico que leia as etiquetas (passando por inspetores); uma base operacional; uma fila para várias pessoas; outro domínio; máquinas maiores; um segundo conferente humano; e levar as tabelas Delta para o Spark.

**8. O artefato da DSR (a planta da oficina).** O TCC entrega dois artefatos. O primeiro é a **planta** da oficina, a arquitetura de referência: os setores, os inspetores e a etiqueta, que não dependem do assunto (um modelo, na classificação de March e Smith). O segundo é a **oficina construída** a partir da planta, a Lastrea, montada para uma corretora fictícia (a instanciação). Com a mesma planta, dá para montar outra oficina para outro cliente: só mudam quatro peças, as fontes e seus conectores, a política de dados, os tipos de valor da V1 e o gabarito.

**Cuidado:** a corretora é fictícia e nenhum dado de empresa foi usado. Se quiser citar a sua empresa, só como motivação pessoal, nunca como cliente do artefato.

## As quatro peças que mudam com o cliente (seção 3.2 do TCC 24)

| Peça | Na Lastrea (corretora) | Na analogia |
| --- | --- | --- |
| 1. As fontes e os seus conectores | Receita, FGC, Tesouro Direto e B3; conectores que leem perguntas numeradas, artigos e páginas HTML | os fornecedores de papel e as tesouras que cortam cada um no formato do cartão |
| 2. A política de dados | os donos, o recorte, as vigências e a retenção de cada fonte | o contrato com o cliente: de quem é cada fornecedor e até quando cada regra vale |
| 3. Os tipos de valor da V1 | percentual, prazo, valor em reais, número, horário, sim ou não | a prancheta do inspetor da validação: o que conta como formato certo |
| 4. O gabarito | 106 perguntas de resposta conhecida, conferidas no original | a prova final da oficina |

O resto não muda ao trocar de cliente: os setores, os carimbos, a classificadora, a V2, a V3, a consistência, a etiqueta, o quadro de avisos, as regras da oficina, o manual de defeitos e a sala de controle.

## As ferramentas na analogia

| Ferramenta | Papel real | Na analogia |
| --- | --- | --- |
| Python | a linguagem de quase todo o código: setores, inspetores, classificadora, API | os procedimentos escritos que todos os operários seguem |
| SQLite | o registro de cada consulta, chamada e decisão | o livro de registro da oficina, onde cada etiqueta é anotada |
| Tabelas Delta | as camadas guardadas em formato aberto, com versões | as gavetas padronizadas do arquivo, que guardam também as versões antigas de cada cartão |
| DuckDB | consulta as tabelas Delta em SQL; a V2 vira uma consulta de integridade referencial | o atendente do arquivo, que responde perguntas sobre as gavetas numa língua padrão (SQL) |
| HTML | a estrutura das páginas do painel e da Linhagem | a planta da sala de controle: onde fica cada painel |
| CSS | as cores, os tamanhos e o tema claro ou escuro | a pintura e os letreiros da sala de controle |
| JavaScript (e three.js) | os botões, os mostradores ao vivo e a Linhagem em 3D | os botões e ponteiros que se mexem, e a maquete 3D do caminho de cada folha |
| FastAPI | a API, a porta de entrada dos pedidos | o balcão de atendimento |
| Open WebUI | o chat | a janela onde o cliente entrega o pedido |
| Ollama | roda os modelos no próprio computador | a tomada e o motor que ligam a máquina |

## A oficina por fora: o Ollama, a API, o chat e a sala de controle (29/11)

Até aqui, a analogia explicou o que acontece dentro da oficina. Faltavam as quatro peças que ligam a oficina ao mundo: onde a máquina é ligada, por onde os pedidos entram, onde o cliente pede e de onde o engenheiro observa.

| Peça | O que é no código | Na oficina |
| --- | --- | --- |
| **Ollama** | o programa que roda os modelos no próprio notebook, sem mandar dado para fora; recebe os pedidos por HTTP; no experimento, forçado a usar só a CPU | **a base com motor onde a máquina é encaixada e ligada.** A máquina de escrever (o Qwen) e o leitor de sentido da classificadora (o bge-m3) são encaixados nela. Dá para trocar a máquina na mesma base (o Gemma e o Mistral dos estudos 2 e 3), mas a prova final só vale para o Qwen. |
| **API** (FastAPI, porta 8000) | a porta de entrada de todos os pedidos: recebe a pergunta, põe na fila, chama a busca, o modelo e os portões, grava no registro e devolve a resposta | **o guichê de pedidos.** Todo pedido passa por ele, venha de onde vier: recebe a folha, dá um número na fila (a mais leve primeiro), leva pela linha de produção e devolve a folha aprovada ou o "Não encontrei". Como é um guichê padronizado, outro sistema da corretora poderia fazer pedidos direto por ele. |
| **Chat** (Open WebUI, porta 3000, com login) | onde o usuário comum pergunta e recebe a resposta com a fonte; os 👍/👎 voltam ligados à consulta | **a janela de atendimento ao público.** O cliente escreve o pedido, entrega pela janela e recebe a folha com o cartão citado, ou o "Não encontrei". Ele não vê a oficina por dentro. O 👍/👎 é o cartão de opinião, que vai grampeado na etiqueta daquela folha. |
| **Painel do engenheiro** (`/admin`) | o sistema agora, as consultas, os alertas, a Linhagem 3D, o Analytics, o console SQL, os usuários, os papéis dos modelos e os botões que ligam o Ollama, o chat e os modos demonstração e execução | **a sala de controle, só para o engenheiro.** Ali estão o quadro de avisos (observabilidade), o livro de registro (as consultas), a maquete da linha de produção com a etiqueta de cada folha (a Linhagem), o medidor de consumo da máquina (o Analytics), o atendente do arquivo em SQL (o console), e os interruptores que ligam a base com motor, abrem a janela do público e escolhem entre a fita gravada e a máquina ao vivo. |

**O caminho de um pedido, de fora para dentro e de volta:** o cliente entrega o pedido na janela (chat) → o guichê (API) o põe na fila → a classificadora grampeia os cinco cartões → a máquina, ligada na base com motor (Ollama), escreve a folha → os dois inspetores conferem → o guichê devolve a folha pela janela. Cada passo fica no livro de registro, e o engenheiro vê tudo na sala de controle (painel).

**Frase para a banca:** "O usuário só vê a janela; o engenheiro vê a sala de controle; e os dois passam pelo mesmo guichê, por isso tudo o que acontece fica registrado num lugar só."

**Cuidado:** o Ollama não é o modelo. O modelo é a máquina (o Qwen); o Ollama é onde ela é ligada. Se a banca perguntar "você usou o Ollama como LLM?", a resposta é: "Não. Usei o Qwen 2.5 de 3 bilhões, rodando no Ollama."

## As dimensões da qualidade de dados, na analogia (seção 2.1)

Uma folha pode falhar de dois jeitos (Wang e Strong, 1996):

- **Exatidão:** a folha sai com o valor errado. Quem mede é a precisão (e o risco, 1 − precisão).
- **Completude:** a folha sai "Não encontrei" quando o cartão certo estava no arquivo. Quem mede é a revocação.

Os inspetores trocam uma pela outra: barrando folhas, a oficina ganha exatidão e perde um pouco de completude. Na prova final, o risco caiu de 0,45 para 0,38, e a revocação, de 0,54 para 0,46.

## O pipeline, na analogia

O pipeline é a **linha de produção** da oficina: uma sequência automática de etapas, em que cada uma recebe o que a anterior entregou, faz o seu trabalho e passa adiante, com um inspetor entre elas. Ninguém carrega nada à mão. Na Lastrea, a linha tem dois trechos:

1. **O trecho de fabricação (feito antes):** do fornecedor ao arquivo. Landing → Bronze → Silver → Gold → Serving, cada setor com o seu carimbo e o seu inspetor na porta. É refeito quando uma fonte muda (a recaptura diária confere o SHA-256).
2. **O trecho de atendimento (a cada pedido):** do pedido à folha entregue. Classificadora (RAG) → máquina (LLM) → inspetor da validação → inspetor da consistência → entrega ou quarentena.

A etiqueta de rastreio acompanha o produto pela linha inteira, do fornecedor à folha (linhagem de ponta a ponta). É por isso que pipelines maduros falham em voz alta, e não em silêncio: cada etapa confere o que recebeu, e o que é reprovado fica retido com o motivo (Schelter et al., 2018).

## Os erros da máquina, na analogia (Quadro 1 do TCC 24)

| Nome | O que é | Na oficina |
| --- | --- | --- |
| Alucinação intrínseca | a resposta contradiz a fonte | o cartão diz 15%, e a folha diz 20% |
| Alucinação extrínseca | a resposta acrescenta o que a fonte não permite conferir | a folha traz um prazo que não está em nenhum cartão |
| Confabulação | alucinação que muda quando a pergunta se repete | repetido o pedido, a folha sai 17,5%, depois 25%: a máquina está chutando, e as folhas se espalham na mesa |
| Erro sistemático | alucinação que se repete igual | a folha sai 17,5% todas as vezes, e o cartão diz 20%: as cinco folhas concordam no erro |
| Omissão | a abstenção quando a base tem a resposta | sai "Não encontrei", e o cartão certo estava grampeado |

O inspetor da consistência pega a confabulação (as folhas se espalham, a nota cai) e é cego para o erro sistemático (as folhas concordam, a nota é máxima). Foi o que a prova mostrou: 15 dos 24 erros eram sistemáticos.

## As duas hipóteses, na analogia (seção 1.1)

- **H1:** com os dois inspetores, a fração de folhas defeituosas entre as entregues é menor que sem inspetor. **Sustentada** (Δ = 0,078; p = 0,023).
- **H2:** a nota do inspetor da consistência separa as folhas boas das defeituosas melhor que embaralhar a pilha. **Não sustentada** (G = 0,05). A H2 só foi testada porque a H1 se sustentou, e essa ordem fixa mantém em 5% a chance de concluir por engano.

## A arquitetura, o DataOps e o lakehouse, na analogia (seção 2.2)

- **Arquitetura de dados:** a planta da oficina: onde fica cada setor e por onde o cartão passa de um para o outro. A arquitetura medalhão é essa planta em camadas de refino, como as medalhas; cada setor tem um contrato (o que promete guardar), e cada passagem é o lugar natural de um inspetor.
- **DataOps:** a rotina de manutenção da oficina, um ciclo de seis passos (Figura 2): **detectar** (um inspetor ou um alarme dispara), **localizar** (a etiqueta mostra onde), **diagnosticar** (o manual de defeitos diz a causa provável), **sugerir** (o manual diz o que conferir), **corrigir** (o engenheiro, nunca a oficina sozinha) e **verificar de novo** (os mesmos inspetores).
- **Lakehouse:** um arquivo que junta duas coisas: gavetas baratas e abertas, onde cabe tudo (o lago de dados), e as garantias de um cartório: nada é gravado pela metade, e cada versão antiga do cartão fica guardada (tabelas Delta).

## Linhagem, observabilidade, governança e PROV, na analogia (seção 2.3)

- **Linhagem (o passado):** a etiqueta de rastreio: de onde a folha veio e por onde passou.
- **Observabilidade (o presente):** o quadro de avisos e os mostradores da sala de controle: quanto tempo cada etapa levou, quantas folhas foram barradas, e o alarme quando algo sai do normal, como um fornecedor cujo papel não chega há dias (a perda de frescor).
- **Governança (as regras):** o regulamento interno e o livro de auditoria: de quem é cada fornecedor, que regra vale e desde quando, por quanto tempo os registros ficam guardados, quem pode ver o quê, e quem fez o quê.
- **Modelo PROV (o formulário padrão da etiqueta, do W3C):** três campos. **Entidade**, o quê: o arquivo, o cartão, a folha. **Atividade**, onde e quando: o recebimento, a busca, a chamada à máquina, a inspeção. **Agente**, por quem: o extrator, a máquina, o engenheiro. Ligados, contam a história de cada folha (Figura 4: a folha "9h30", barrada pela V3 na chamada nº 531).

Na Lastrea, as três funções gravam no mesmo livro de registro, e a sala de controle (o painel) as lê juntas.

## Acréscimos ao roteiro final dos slides (28/11)

Entram no roteiro final (base: Rascunho 13) nas posições indicadas.

- **Depois do slide 7 (por que ela chuta): os erros da máquina.** Tabela com os cinco erros na oficina: intrínseca (o cartão diz 15%, a folha 20%), extrínseca (um prazo que não está em nenhum cartão), confabulação (as folhas se espalham), erro sistemático (as cinco folhas concordam no erro) e omissão ("Não encontrei" com o cartão grampeado).
- **Antes do slide 9 (a oficina): as duas hipóteses.** H1: os dois inspetores reduzem as folhas defeituosas. H2: a nota da consistência separa as boas das defeituosas melhor que embaralhar.
- **Antes do slide 10 (os setores): a planta da oficina.** A arquitetura de dados e o medalhão como camadas de refino; o lakehouse como gavetas baratas com garantias de cartório; o pipeline como linha de produção, com os dois trechos (fabricação e atendimento).
- **Depois do slide 13 (a etiqueta): a sala de controle.** Linhagem (a etiqueta, o passado), observabilidade (o quadro de avisos, o presente) e governança (o regulamento e o livro de auditoria). O formulário PROV: entidade (o quê), atividade (onde e quando) e agente (por quem), com o exemplo da folha "9h30" barrada pela V3.
- **Depois do slide 14 (o seu papel): a rotina de manutenção (DataOps).** O ciclo de seis passos: detectar, localizar, diagnosticar, sugerir, corrigir e verificar de novo.
- **No slide 15 (a prova final): as dimensões da qualidade.** Exatidão (medida pela precisão) e completude (medida pela revocação), e a troca entre as duas: risco de 0,45 para 0,38, revocação de 0,54 para 0,46.
- **Novo, depois do slide 15: a estatística na oficina.** O teste pareado (a mesma caixa de pedidos duas vezes), o bootstrap (sacudir a caixa 10.000 vezes), o IC (0,002 a 0,165), o valor-p (0,023), o poder (a lupa: 33%, seriam 314) e o G (0,05, quase embaralhar). A entropia e o escore: as cinco folhas na mesa (0,95 nat; s = 3/5 = 0,6).
- **Novo, antes do fecho: resultados, conclusões e futuro (Rascunho 15).** A tabela da prova final, as lições, as limitações, o inspetor do papel do valor como próximo passo, e a planta da oficina (o artefato DSR) com as quatro peças que mudam com o cliente.
- **Antes do slide 9 (a oficina), logo depois das hipóteses: as outras oficinas (Quadro 5).** As grandes fábricas inspecionam o arquivo, mas não a folha; as barreiras de LLM inspecionam a folha com outra máquina, sem etiqueta. A Lastrea junta etiqueta, inspeção por regras e defeito medido contra uma prova. É o slide que justifica a oficina existir.
- **Depois da sala de controle: a etiqueta em números (rastreabilidade, seção 4.1).** Cobertura (todas as 106 perguntas, 742 chamadas), localização (0 na classificadora, 15 na leitura, 9 na decisão de responder) e detecção (V3 4, V1 3, V2 1, C 1; passaram 15). Lembrar: análise descritiva, feita depois da prova.
- **No slide 15 (a prova final), antes da tabela: as cinco montagens (Quadro 8).** LLM, RAG, RAG+V, RAG+C e RAG+C+V, cada uma ligando ou desligando um inspetor, para isolar o efeito de cada um.
- **No slide 15, junto da tabela: os portões da entrega (seção 4.2).** Dois inspetores; no piloto ainda não reduziam o risco (0,50 contra 0,44); na prova final, 0,453 para 0,375, com 9 defeituosas barradas e 4 boas perdidas; quase tudo da validação (−0,067; p = 0,038).
- **No slide da estatística, depois do G: a AURC e a Figura 6.** A fila das folhas pela nota, a curva de risco e cobertura, o piloto acima do acaso (G = −0,28) e a prova final quase em cima do acaso (G = 0,05).
- **Apoio (só se a banca perguntar): os símbolos do Quadro 4 e a Equação 8.** A tabela dos símbolos na oficina (P, R, F1, Δ, IC, p, s(x), τ, G, cFP, cFN, recall@5) e a conta dos 314 pedidos: \[(1,645 + 0,842) × 0,356 / 0,05\]².
- **Antes do fecho: as limitações e ameaças à validade (seção 4.4, Quadro 9).** Por que só respostas curtas (Church e Turing) e as sete ameaças, cada uma com o que foi feito e o que falta. Falar antes que a banca pergunte.
- **Antes da sala de controle: a oficina por fora.** Um slide com o caminho do pedido: a janela (chat) → o guichê (API) → a classificadora → a máquina na base com motor (Ollama) → os dois inspetores → de volta pela janela; e a sala de controle (painel) olhando o livro de registro. Serve de mapa para a demonstração do fim.
- **Opcional (apoio para perguntas): as ferramentas.** Python, SQLite, Delta, DuckDB, HTML, CSS, JavaScript, FastAPI, Open WebUI e Ollama, cada uma com o seu papel na oficina.
- **Último: a demonstração ao vivo**, nos 2 minutos finais (por volta dos minutos 18 a 20).
- **Depois da demonstração, na tela final: as referências, agrupadas por parte da história** (a máquina, a classificadora, o inspetor da consistência, a oficina, a etiqueta, a prova final, o método e a oficina caseira), com as três da Databricks já como na errata (2026a, 2026b e 2026c). Fica na tela durante as perguntas, sem ser falado.

**Atenção ao tempo:** com esses acréscimos, a apresentação passa de 20 slides. Para caber em 15 a 20 minutos, deixe a estatística detalhada, as ferramentas e a MingKwai como slides de apoio, para mostrar só se a banca perguntar.

## Os símbolos do Quadro 4, na analogia

| Símbolo | O que é | Na oficina |
| --- | --- | --- |
| P e risco | de cada 100 entregues, quantas certas; o risco é o resto | de cada 100 folhas que saem pela porta, quantas estão certas; o risco é a fração com defeito |
| R (revocação) | de cada 100 perguntas que a base responde, quantas recebem a certa | dos pedidos que o arquivo sabia responder, quantos saíram com a folha certa |
| F1 | uma média de P e R, alta só se as duas forem | uma nota que pesa igual a folha defeituosa e a folha que faltou; para a corretora, não serve, porque a defeituosa custa mais (Δ F1 = −0,010) |
| Δ (delta) | a diferença entre duas configurações, pergunta a pergunta | a diferença entre as duas passadas da mesma caixa de pedidos |
| IC 95% | a margem de incerteza, pelo bootstrap | a faixa onde caem quase todos os resultados de sacudir a caixa |
| p | a chance de ver a diferença se não houvesse efeito | a chance de a melhora ser só sorte |
| s(x) e τ | a nota de consistência e o limiar | quantas das cinco folhas sorteadas repetem a gulosa, e o mínimo para passar (duas de cinco) |
| G | se a nota põe as certas antes das erradas | se, enfileirando pela nota, as defeituosas vão para o fim da fila |
| cFP e cFN | o custo de entregar uma errada e o de deixar de entregar uma certa | o prejuízo de uma folha defeituosa entregue e o de uma folha boa jogada fora |
| recall@5 | a fração das perguntas com a evidência nos cinco primeiros trechos | quantas vezes o cartão certo estava entre os cinco grampeados: 98% |

## As cinco montagens da oficina (Quadro 8)

Para saber o que cada inspetor faz, a mesma caixa de pedidos passou por cinco montagens, todas tiradas do mesmo livro de registro:

| Montagem | Arquivo de cartões | Inspetor da validação | Inspetor da consistência | Para quê |
| --- | --- | --- | --- | --- |
| LLM | não | não | não | a máquina sozinha: o tamanho do problema |
| RAG | sim | não | não | o arquivo, sem inspetor |
| RAG+V | sim | sim | não | só o efeito da validação |
| RAG+C | sim | não | sim | só o efeito da consistência |
| RAG+C+V | sim | sim | sim | a oficina completa, a Lastrea |

## Quantos pedidos a prova precisava (Equação 8)

A conta de quantos pedidos a prova precisaria para a lupa ver uma melhora de 5 pontos em 80% das vezes:

n = \[(z₀,₉₅ + z₀,₈₀) × σ / δ\]² = \[(1,645 + 0,842) × 0,356 / 0,05\]² ≈ 314 pedidos.

Na oficina: 1,645 é o quanto de certeza a oficina exige para não se enganar (5% de erro); 0,842 é o quanto de força quer na lupa (80%); σ = 0,356 é o quanto o resultado varia de um pedido para outro; δ = 0,05 é o tamanho da melhora que se quer enxergar. Com só 74 pedidos, a lupa tinha 33% de força. O tamanho da prova veio do custo: cada pedido leva 7 chamadas, cerca de 2,4 minutos na oficina caseira.

## A rastreabilidade (seção 4.1)

Três medidas, tiradas das etiquetas, sem ligar a máquina de novo:

- **Cobertura:** quantas folhas têm a etiqueta completa, do fornecedor à decisão: todas (106 perguntas, 742 chamadas).
- **Localização:** em que setor cada defeito nasceu, pela posição do cartão certo: fora dos cinco grampeados, foi a classificadora; dentro, foi a leitura da máquina; sem cartão certo no arquivo, foi a decisão de responder. Resultado: 0 na classificadora, 15 na leitura, 9 na decisão de responder.
- **Detecção:** qual inspetor barrou cada defeito: V3 4, V1 3, V2 1, consistência 1; passaram 15 (a matriz de detecção, Figura 5).

A análise foi feita depois da prova, com as etiquetas lacradas, e por isso é descritiva, não confirmatória.

## Os portões da entrega (seção 4.2)

Os dois inspetores na saída: o da validação, com três itens (V1 formato, V2 citação, V3 ancoragem), e depois o da consistência (C). No piloto, ainda não reduziam o risco (0,50 contra 0,44). Na prova final, reduziram (0,375 contra 0,453), barrando 9 folhas defeituosas e 4 boas. Quase todo o efeito veio do inspetor da validação (−0,067 no risco, p = 0,038); o da consistência, −0,015 (p = 0,38).

## A AURC e a Figura 6

**A ideia:** o inspetor da consistência dá uma nota a cada folha. Enfileiram-se as folhas da maior nota para a menor e vão-se entregando só as primeiras. A **cobertura** é quantas da fila foram entregues; o **risco** é quantas defeituosas há entre elas. Se a nota for boa, as primeiras da fila quase não têm defeito, e o risco começa baixo.

**A AURC** é a média do risco ao longo da fila inteira. Ela vale a taxa de defeito geral quando a fila está embaralhada, e o mínimo possível quando todas as boas vêm antes das defeituosas. O **G** diz onde a nota caiu entre esses dois extremos: 0 é embaralhado, 1 é ideal.

**A Figura 6** desenha essa curva. No piloto (11 folhas, 5 defeituosas), a curva ficou acima da linha do acaso: G = −0,28, pior que embaralhar. Na prova final (41 folhas, 16 defeituosas), ficou quase em cima da linha do acaso: G = 0,05. Com τ = 0,4, o inspetor entregou 98% das folhas, com risco de 38%: quase não barrou nada, porque as folhas defeituosas também tinham nota máxima.

## As limitações e ameaças à validade (seção 4.4 e Quadro 9)

**Por que só respostas curtas:** decidir se um texto qualquer decorre das fontes é indecidível (Church e Turing). Com respostas curtas, o inspetor só compara um valor, o que é decidível.

| Ameaça | Na oficina | O que foi feito; o que falta |
| --- | --- | --- |
| um só conferente humano | só uma pessoa corrigiu a prova | uma conferência automática concordou em 82 de 82; falta um 2º conferente |
| perguntas propostas por um LLM | a prova foi escrita por outra máquina | máquina de outra marca, e cada pergunta conferida no original |
| poder de 33% | a lupa era fraca | tudo lacrado antes e com IC; seriam 314 pedidos |
| análise posterior ao teste | as etiquetas foram lidas depois da prova | regra mecânica, etiquetas lacradas; repetir em pedidos novos |
| determinismo e ordem | o arredondamento pode trocar teclas quase empatadas | ordem fixa; 21 de 21 chamadas idênticas |
| modelo pequeno, um domínio | uma máquina de linha de entrada e um só cliente | as quatro peças trocáveis; faltam outras máquinas e clientes |
| sugestões do catálogo | o manual de defeitos só sugere | a correção passa pelos inspetores; falta avaliar as sugestões |

## As outras oficinas (Quadro 5)

As grandes fábricas resolvem só uma parte do problema:

| Sistema | Na analogia | Etiqueta (linhagem) | Inspetores no arquivo | Inspetores na folha | Mede o defeito? |
| --- | --- | --- | --- | --- | --- |
| OpenLineage | o padrão da etiqueta | padrão de coleta | — | — | — |
| Databricks | uma grande fábrica de dados | automática | expectativas | — | — |
| Great Expectations | um kit de inspetores para o arquivo | — | expectativas | — | — |
| DataHub | um catálogo do arquivo | sim | asserções | — | — |
| Deequ | inspetores de lote (Schelter et al.) | — | restrições | — | — |
| DoorDash e Uber | fábricas com outra máquina como juiz | — | — | outra máquina julga a folha | só a redução relativa |
| **Lastrea** | a oficina caseira | PROV | nove verificações (errata) | V1 a V3 e C | o risco, com IC |

As plataformas de dados param antes da máquina: inspecionam o arquivo, não a folha. As barreiras de LLM inspecionam a folha com outra máquina, que também alucina, e sem etiqueta. A lacuna, que a Lastrea preenche: etiqueta da fonte à folha, inspeção por regras sobre os cartões citados, sem outra máquina, e o defeito medido contra uma prova, com margem de incerteza.

## As referências, na analogia

As referências são os manuais e normas que a oficina consultou para montar cada setor. As principais, por parte da história:

- **A máquina e os seus erros:** Ji et al. (2023) e Alansari e Luqman (2026), alucinação; Holtzman et al. (2020), decodificação; Kalai et al. (2025), o chute premiado; Xu, Jain e Kankanhalli (2024) e Banerjee et al. (2024), a alucinação não some; Church (1936) e Turing (1937), a indecidibilidade.
- **A classificadora (RAG):** Lewis et al. (2020), o RAG; Robertson e Zaragoza (2009), o BM25; Karpukhin et al. (2020) e Chen et al. (2024), a busca densa e o bge-m3; Cormack, Clarke e Büttcher (2009), a RRF; Shi et al. (2023), o trecho que desvia.
- **O inspetor da consistência:** Shannon (1948), a entropia; Kuhn, Gal e Farquhar (2023) e Farquhar et al. (2024), a entropia semântica; Manakul et al. (2023), o SelfCheckGPT.
- **A oficina e os setores:** Reis e Housley (2022), o ciclo de vida; Wang e Strong (1996), as dimensões da qualidade; Schelter et al. (2018), os testes de lote; Armbrust et al. (2021), o lakehouse; Databricks (2026), o medalhão; Giebler et al. (2020), a Landing; Marz e Warren (2015), a Serving; Munappy et al. (2020), o DataOps.
- **A etiqueta:** Buneman, Khanna e Tan (2001), a proveniência; Moreau e Missier (2013), o PROV; OpenLineage (2026).
- **A prova final:** Manning et al. (2008), precisão e revocação; Efron e Tibshirani (1993), o bootstrap; Montgomery e Runger (2012), o teste e o tamanho da amostra; El-Yaniv e Wiener (2010) e Geifman et al. (2019), a AURC; Chow (1970), o custo de abster-se.
- **O método:** Hevner et al. (2004), March e Smith (1995) e Dresch et al. (2015), a DSR; Flavell (1979) e Almeida (2018), a metacognição.
- **A oficina caseira:** Amdahl (1967), o limite da GPU; Collange et al. (2015), o arredondamento; Ollama (2026); Yang et al. (2024), o Qwen.

Atenção à errata: as três referências da Databricks passam a 2026a (Lineage), 2026b (expectations) e 2026c (medallion).

## A manutenção da própria oficina: Python, testes, ruff, GitHub Actions e Docker (29/11)

Os inspetores conferem as folhas. Mas quem confere a própria oficina? Isso é o DataOps: a rotina de manutenção, que usa ferramentas para que nenhuma mudança quebre o que já funcionava.

| Ferramenta | O que faz no projeto | Na oficina |
| --- | --- | --- |
| **Python** | a linguagem de todo o código da Lastrea | a língua em que estão escritos todos os manuais de procedimento que os operários seguem |
| **pytest** (os testes) | cada parte tem um teste que a executa com uma entrada conhecida e confere a saída; 82 testes passaram em 28/11 | o teste de bancada: antes de uma peça ir para a linha, ela é ligada com um pedido de resposta conhecida, e o resultado é conferido |
| **verify.py** | roda tudo, inclusive a conferência do congelamento (o SHA-256 de cada arquivo do experimento); tem de terminar em "tudo ok" | a vistoria geral antes de abrir as portas, que inclui conferir o lacre da bancada do ensaio oficial; sem "tudo ok", a oficina não abre |
| **ruff** (e o pre-commit) | confere o padrão e os erros óbvios do código antes de cada commit | o revisor dos manuais: todo procedimento novo é escrito no mesmo padrão e sem erro de redação antes de entrar no arquivo |
| **Git e GitHub** | o histórico de cada versão; os ramos são cópias de trabalho | o arquivo histórico dos manuais: cada versão fica datada, e dá para trabalhar numa cópia sem mexer na oficina que está funcionando |
| **GitHub Actions** (5 rotinas: qualidade, fumaça, segurança, texto, recaptura) | a cada mudança enviada, servidores do GitHub, em Windows e Linux, montam uma cópia do zero e rodam os testes | a auditoria externa automática: a cada mudança nos manuais, outra oficina, num prédio diferente, monta tudo do zero e faz a vistoria; se lá funciona, não depende de algo que só existe no seu notebook |
| **Docker e contêineres** (ollama, lastrea, chat) | cada parte empacotada com tudo de que precisa, para subir igual em qualquer computador | a oficina portátil em caixas padronizadas, como contêineres de navio: cada caixa leva uma parte com as suas ferramentas dentro, e a lista de montagem (o `compose.yaml`) monta tudo igual em qualquer pátio. Na defesa, não: no Windows, a primeira montagem levou 27 min |

**Frase para a banca:** "A mesma ideia dos portões vale para o código: nenhuma mudança entra sem passar pelos testes, no meu notebook e numa máquina limpa do GitHub."

## A entropia, em detalhe (complemento)

- **A entropia (Shannon):** as cinco folhas sorteadas na mesa. Se todas dizem a mesma coisa, não há dúvida: a entropia é zero. Quanto mais elas se espalham, maior a entropia.
- **A entropia semântica:** antes de medir, junta as folhas que dizem a mesma coisa com palavras diferentes ("20%" e "vinte por cento" vão para o mesmo monte). Mede a dúvida sobre o sentido, não sobre as palavras.
- **O escore de consistência, s(x):** o que o inspetor usa de verdade. É a fração das cinco folhas que repetem o valor da folha gulosa, a única que pode ser entregue. Passa se s(x) ≥ τ = 0,4, ou seja, se ao menos duas de cinco repetem.
- **O exemplo do TCC:** três folhas dizem 20%, uma 25% e uma 17,5%: a entropia semântica é 0,95 nat, mas s = 0,6, e a folha passa.
- **O limite:** quando a máquina erra sempre igual, as cinco folhas concordam no erro. A entropia é zero, s = 1, e a folha errada passa. É por isso que o inspetor da consistência fica cego para o erro sistemático.

## Analogias que ainda não estão nos slides (versão 1)

Conferido no arquivo, procurando cada termo no texto e nas notas dos 20 slides.

| Analogia | Na versão 1 | Sugestão |
| --- | --- | --- |
| O inspetor da consistência por dentro: 5 folhas sorteadas (T = 0,7), o escore s, τ = 0,4 e a entropia | só aparece "Inspetor 2 (consistência, C)" | **incluir**: é a H2, e a banca vai perguntar como funciona |
| Os nomes dos erros: confabulação × erro sistemático | o slide 7 descreve os erros sem os nomes | **incluir** os nomes: são a chave para explicar por que a H2 falhou |
| A sala de controle: painel, Linhagem 3D, observabilidade e governança | só citada no objetivo (slide 5) | **incluir**, de preferência junto da demonstração |
| O seu papel de engenheiro de dados | não aparece | **incluir** numa frase, antes dos resultados |
| Os dois modos da demonstração: a fita gravada e a máquina ao vivo | não aparece | **incluir** no slide da demonstração |
| A recaptura: a fonte muda, o SHA-256 diário e a quarentena | não aparece | apoio, para a pergunta "e quando a lei muda?" |
| A rotina de manutenção (DataOps) e as ferramentas de teste | não aparece | apoio |
| As outras oficinas (Quadro 5) | não aparece | **incluir** depois das hipóteses: justifica a oficina existir |
| A reconciliação no setor Gold | só nas notas do slide 11 | basta a fala |
| A metacognição: a oficina sabe quando não sabe | não aparece | **incluir** numa frase: o TCC liga a abstenção ao monitoramento metacognitivo (Flavell; Almeida, 2018), e Almeida é o seu coorientador |
| O determinismo: o arredondamento e as 21 de 21 chamadas idênticas | só "arredondamento" no slide 17 | apoio |
| O 2º conferente: Gemma e Mistral | não aparece | uma linha no "Futuro" |
| A MingKwai | não aparece | apoio, se quiser |

## As sete analogias que entram nos slides (decisão de 29/11)

As posições usam a numeração da versão 1. Como combinado no acordo da revisão, ficam anotadas aqui e entram no `.pptx` no ajuste final.

### ★ Em destaque: a metacognição, a oficina que sabe quando não sabe

**Onde entra:** um slide próprio, logo depois do slide 3 (a introdução), antes da pergunta de pesquisa. E volta numa frase na conclusão (slide 17), fechando o círculo.

**A ideia, no TCC (Introdução):** quando a resposta não é aprovada, a plataforma se abstém, o que os próprios LLMs raramente fazem, porque o treino premia o chute. É o monitoramento metacognitivo levado à máquina: avaliar o que se sabe antes de afirmar (Flavell, 1979; Almeida, 2018).

**Na analogia:** a máquina é o aluno treinado para nunca deixar a prova em branco: ela não tem como saber que não sabe (a cicatriz do treino). A oficina dá a ela, por fora, o que falta por dentro. Os inspetores fazem o papel do monitoramento ("o que eu escrevi está no cartão?"), e o "Não encontrei" é a resposta de quem avaliou o que sabe antes de afirmar.

**No slide (pouco texto):**

- Título: "Saber quando não se sabe"
- Esquerda: a máquina sozinha, "sempre responde" (chuta)
- Direita: a máquina na oficina, "responde com lastro, ou diz Não encontrei"
- Rodapé: Flavell (1979); Almeida (2018); Kalai et al. (2025)

**Fala sugerida (cerca de 30 s):** "A metacognição é o monitoramento do próprio conhecimento: avaliar o que se sabe antes de afirmar. A máquina não faz isso, porque foi treinada para nunca deixar em branco. A Lastrea leva esse monitoramento para fora da máquina: confere a folha contra a fonte e, quando não há lastro, diz Não encontrei. A abstenção aqui não é falha: é o resultado de quem sabe o que não sabe."

**Na conclusão (slide 17), uma frase:** "A abstenção é um resultado legítimo: é a oficina exercendo, por fora, o monitoramento que a máquina não tem."

**Cuidado:** a referência de Almeida (2018) é a tese do seu coorientador. Cite exatamente como o TCC usa, para o monitoramento metacognitivo, sem atribuir a ela mais do que o texto atribui. Se ele perguntar, a ligação é: os portões são um monitoramento externo e sistemático, aplicado à máquina.

### As outras seis

| Analogia | Onde entra (versão 1) | O que vai no slide |
| --- | --- | --- |
| **Os nomes dos erros: confabulação × erro sistemático** | slide 7, na lista dos erros | os cinco erros com o nome; em destaque, os dois que importam: as folhas se espalham na mesa (confabulação) ou concordam no erro (erro sistemático) |
| **As outras oficinas (Quadro 5)** | slide novo depois do 4 (as hipóteses) | as grandes fábricas inspecionam o arquivo, mas não a folha; as barreiras de LLM inspecionam a folha com outra máquina, sem etiqueta; a Lastrea junta etiqueta, regras e medida do defeito |
| **O inspetor da consistência por dentro** | slide 11 (ou um slide logo depois dele) | as cinco folhas sorteadas na mesa (T = 0,7), quantas repetem a gulosa (s), o mínimo de duas de cinco (τ = 0,4); a entropia como o espalhamento das folhas |
| **O seu papel de engenheiro de dados** | uma frase no fim do slide 11 ou no 12 | "Eu sou o engenheiro desta oficina: montei os setores, desenhei os inspetores, conferi a prova no original e leio a etiqueta quando algo falha." |
| **A sala de controle** | slide novo de apoio à demonstração | o painel: quadro de avisos (observabilidade), regulamento (governança), maquete com as etiquetas (a Linhagem 3D) e o formulário PROV |
| **Os dois modos da demonstração** | o slide da demonstração (novo, antes das referências) | a fita gravada do ensaio oficial (menos de 1 s) e a máquina ao vivo (cerca de 2 min), e por que a fita existe: mostrar exatamente o que foi medido |

Com a metacognição, as outras oficinas, a sala de controle e a demonstração, a versão 2 ganha 4 slides. Para o tempo não passar de 20 minutos, o ajuste final precisa cortar repetições nos slides 15 a 17.

## Slides, versão 1 (29/11): o ponto de partida para comparar no fim

O Daniel enviou a 1ª versão (`Slide_de_apresentação_da_Lastrea.pptx`): 20 slides, na estrutura da faculdade (Introdução, Objetivos, Fundamentação, Métodos, Resultados, Conclusão, Referências), com a analogia do Rascunho 15 e as notas do apresentador com o tempo de cada slide.

**O que o Daniel pediu para avaliar no fim da revisão:**

- [ ] **Uma pausa para a demonstração**, com mais uns 3 slides de apoio para usar durante ela.
- [ ] **Menos repetição** de conteúdos e números, que cansa quem assiste.
- [ ] **Fluxo gradual e suave:** um conceito ou dado puxa o seguinte, do mais geral ao mais específico.
- [ ] **Visual mais limpo:** quem lê não pode ter de procurar a informação no meio de muitos elementos.
- [ ] **Animações**, se o PowerPoint permitir, para revelar uma ideia por vez.
- [ ] **O discurso mais claro** para o Daniel, refinado junto com os slides.

**O que a leitura da versão 1 mostrou (medido no arquivo):**

| Ponto | O que há na versão 1 |
| --- | --- |
| Tempo de fala | 14 min somando as notas, sem nenhum tempo reservado para a demonstração; com os 2 a 4 min dela, cabe nos 15 a 20 |
| Demonstração | não há slide para ela: o 19 já são as referências e o 20, o agradecimento |
| Excesso de elementos | o slide 11 (os dois processos) tem 55 formas e 13 imagens; os slides 3, 6, 13 e 4 têm de 30 a 35 formas cada |
| Repetições | o risco 0,453 → 0,375 aparece nos slides 15, 16 e 17; o 15 dos 24 erros, nos slides 14, 16 e 17; o 0,390 contra 0,375 e os 86 s contra 134 s, de novo na conclusão; a barra de seções se repete no topo de 16 slides |
| Animações | o PowerPoint permite: animações de entrada (um bloco por clique) e a transição Transformar (Morph), que move os elementos com suavidade de um slide para o outro. O tipo Slides do Claude não tem animação; por isso, as animações ficam no `.pptx`. |

**Para refinar ao longo da revisão:** um número aparece uma vez, no slide em que ele é o assunto; nos outros, a fala o retoma sem repetir na tela. Um slide, uma ideia, revelada por partes.

### Fundamentação teórica (slides 6 a 9): a fonte em cada card

Pedido do Marton (29/11): em vez de uma linha de referências no rodapé, cada card leva a sua fonte. As fontes abaixo são as que o TCC 24 usa para cada conceito; onde o texto não cita ninguém, o card leva a seção do TCC, sem inventar referência.

| Slide | Card | Fonte no card |
| --- | --- | --- |
| 6 | Máquina de escrever automática (LLM) | Yang et al. (2024), o Qwen; seção 2.4 |
| 6 | Picotador (tokenizador) | seção 2.4 do TCC (o texto define o token sem citar fonte) |
| 6 | Teclas e luzes (probabilidades) | Holtzman et al. (2020) |
| 6 | Engrenagens travadas (parâmetros fixos) | seção 2.4 do TCC (sem fonte própria no texto) |
| 7 | A regra dos engenheiros (decodificação gulosa) | Holtzman et al. (2020) |
| 7 | A luz mede plausibilidade, não verdade (alucinação) | Ji et al. (2023); Alansari e Luqman (2026) |
| 7 | A cicatriz do treino (incentivo ao chute) | Kalai et al. (2025) |
| 7 | Os erros da máquina: confabulação e erro sistemático | Farquhar et al. (2024); Quadro 1 do TCC |
| 8 | Folha errada (exatidão) e "Não encontrei" havendo resposta (completude) | Wang e Strong (1996); precisão e revocação: Manning, Raghavan e Schütze (2008) |
| 8 | Etiqueta de rastreio (linhagem, PROV) | Buneman, Khanna e Tan (2001); Moreau e Missier (2013) |
| 8 | Setores com carimbo (medalhão) e gavetas com garantia de cartório (lakehouse) | Databricks (2026c); Armbrust et al. (2021) |
| 8 | O inspetor em cada passagem (testes por lote) | Schelter et al. (2018) |
| 9 | Classificadora (RAG) | Lewis et al. (2020) |
| 9 | Leitor 1, as palavras exatas (BM25) | Robertson e Zaragoza (2009) |
| 9 | Leitor 2, o assunto (busca densa, bge-m3) | Karpukhin et al. (2020); Chen et al. (2024) |
| 9 | Junta as pilhas pela posição (RRF) | Cormack, Clarke e Büttcher (2009) |

**⚠ Defeito achado:** o rodapé do slide 6 cita **Vaswani et al. (2017)**, que **não está no TCC 24**, nem no texto nem nas referências. Se a banca procurar na lista, não acha. Trocar pela fonte da tabela acima. A Databricks do medalhão é 2026c, pela errata.

### Slide 10: o quadro "Montagem" ficou confuso

**O que ele quer dizer.** É o Quadro 8 do TCC: a mesma caixa de 74 pedidos foi avaliada em cinco montagens da oficina, ligando e desligando uma peça por vez. É o que se chama de estudo de ablação: tirar uma peça e ver quanto o resultado muda, para saber quanto cada peça contribui. As cinco montagens saem do mesmo registro de respostas, sem rodar a máquina de novo para cada uma; por isso a diferença entre elas só pode vir dos inspetores (TCC, seção 3.5).

**Por que confunde na versão 1:**

- os cabeçalhos abreviados ("Arquivo", "Valid.", "Consist.") não dizem o que é cada coluna;
- falta a coluna mais importante, a do Quadro 8: para que serve cada montagem;
- a grade de "sim" e "não" obriga a ler célula por célula;
- os nomes misturam estilos ("+ inspetor V", "Os dois") e a ordem da sigla RAG+C+V não é a ordem das colunas (V antes de C).

**Proposta para a versão 2:**

| Montagem | Cartões grampeados (RAG) | Inspetor 1: validação | Inspetor 2: consistência | Para que serve |
| --- | --- | --- | --- | --- |
| LLM | — | — | — | a máquina sozinha: o tamanho do problema |
| RAG | ✓ | — | — | o arquivo, sem inspetor |
| RAG+V | ✓ | ✓ | — | isola o efeito da validação |
| RAG+C | ✓ | — | ✓ | isola o efeito da consistência |
| RAG+C+V | ✓ | ✓ | ✓ | a oficina completa: a Lastrea |

Com animação: uma linha por clique, de cima para baixo, como quem monta a oficina peça por peça.

**Fala sugerida:** "Para saber quanto cada peça ajuda, a mesma caixa de pedidos passou por cinco montagens: a máquina sozinha, só com os cartões, com um inspetor de cada vez e com os dois. Como todas saem do mesmo registro, a diferença entre elas só pode vir dos inspetores."

## Checklist da demonstração (testes práticos antes de segunda)

**O ramo `apresentacao`.** O código dele (`src/`, `frozen_experiment/`, `requirements.txt`, `pyproject.toml`) é idêntico ao do `tcc18-plataforma`, conferido em 29/11: a diferença é só o que falta (testes, docs, Docker, CI). Nele, o `python -m lastrea atualizar` e o `python -m lastrea docker` **não funcionam**.

- [ ] **Escolher onde rodar.** Opção simples: trocar de ramo na própria pasta (`git switch apresentacao`), porque o `venv` e o `data\` ficam fora do Git e continuam lá. Cuidado: uma segunda pasta (um *worktree*) usando o mesmo `venv` rodaria o código da pasta original, porque o pacote foi instalado com `pip install -e` apontando para `C:\Lastrea\lastrea\src`. Antes da troca, rodar o `python tests\verify.py` no `tcc18-plataforma` (último "tudo ok" em 28/11).
- [ ] **Subir:** `.\venv\Scripts\Activate.ps1` e `python -m lastrea`; a API sobe no modo demonstração e o painel abre sozinho. Manter a janela do PowerShell aberta.
- [ ] **Portas livres:** 8000 e 3000. Se estiverem ocupadas, `docker compose stop` no `tcc18-plataforma`, ou fechar o Docker Desktop.
- [ ] **Ligar com folga, uns 10 min antes:** Operação › Serviços › "Ligar o Ollama" (de 9 s a 1 min 30 s; 109 s no teste de 28/11) e "Ligar o chat" (cerca de 2 min).
- [ ] **Entrar no chat** em http://127.0.0.1:3000, com a conta de administrador. A senha é sua; a conferir antes.
- [ ] **Modo demonstração (respostas gravadas, menos de 1 s):** as três sugestões do ensaio de 27/11. "Taxa de custódia": 0,20% com B3-TD:s02, entregue. "Juros semestrais": barrada pela consistência. "Cooperativas de crédito": barrada pela V1. Uma pergunta escrita de outro jeito volta "sem resposta gravada": não é erro.
- [ ] **Modo execução (opcional, ao vivo):** cerca de 2 min por resposta (125 s no ensaio). Se for mostrar, avisar a banca antes e preencher a espera com os slides de apoio.
- [ ] **A Linhagem:** abrir pelo botão do painel; "Expandir tudo", clicar numa peça e ver o cartão, o Analytics e o Ao vivo. No modo demonstração, a CPU e a memória aparecem como "não medidas" (correção de 28/11).
- [ ] **O tema claro** no projetor, se o escuro ficar ilegível.
- [ ] **Plano B:** se o chat não subir (o bloqueio do Windows, WinError 4551), fazer a demonstração só pelo painel e pela Linhagem. Se nada subir, um vídeo curto da demonstração, gravado no ensaio de domingo.
- [ ] **Ensaio completo cronometrado no domingo**, com a sequência exata de segunda: notebook na tomada, sem suspender, notificações desligadas, resolução do projetor testada.
- [ ] **Depois da defesa:** voltar ao `tcc18-plataforma` (`git switch tcc18-plataforma`).

## Rascunho 16: a revisão completa, com todas as analogias

Esta versão junta o Rascunho 13 às analogias novas (as sete dos slides, a oficina por fora, a manutenção da oficina) e às correções da Pergunta 3, de 29/11.

### Parte 1: a máquina

1. A máquina de escrever que escreve sozinha é o LLM: lê o pedido e escreve a continuação.
2. Um picotador (tokenizador) separa o texto em tokens e troca cada um pelo número dele no dicionário fixo (vocabulário).
3. Há uma tecla por token. As engrenagens, ajustadas na fábrica e travadas (parâmetros fixos), acendem uma luz em cada tecla (probabilidade); as luzes somam 100%.
4. A regra dos engenheiros: apertar a tecla mais acesa (decodificação gulosa), porque nos testes errava menos e saía sempre igual. A Lastrea a usa por ser repetível e rastreável.
5. A luz mede plausibilidade, não verdade. Nada dentro da máquina confere a tecla com a fonte.
6. Os nomes do erro: confabulação = folhas repetidas que se espalham na mesa; erro sistemático = todas concordam no erro.
7. A cicatriz do treino: a prova da fábrica dava 0 ao erro e à folha em branco, então as engrenagens travaram onde pontuavam mais, e ela chuta (Kalai et al., 2025).
8. O erro não some: indecidibilidade (Church, 1936; Turing, 1937). Ele só pode ser barrado.

### Destaque: metacognição, saber quando não se sabe

A máquina é como um aluno treinado para nunca deixar a prova em branco: não avalia o que sabe antes de afirmar. A oficina dá a ela, por fora, o monitoramento que falta por dentro (Flavell, 1979; Almeida, 2018). Os inspetores conferem a folha contra a fonte, e o "Não encontrei" é a resposta de quem sabe o que não sabe: abstenção não é falha. Volta numa frase na conclusão.

### Parte 2: as outras oficinas e a nossa

- Fábricas de dados (Databricks, Great Expectations): inspecionam o arquivo, não a folha da máquina.
- Barreiras de LLM (DoorDash, Uber): inspecionam a folha com outra máquina, que também erra, e sem etiqueta.
- A Lastrea junta as duas: etiqueta da fonte à folha, inspeção por regras e defeito medido contra uma prova (Quadro 5).
- A oficina caseira: notebook de 2017, 2 operários, bancada do tamanho exato da máquina; máquina de entrada (3B, 4 bits) na base com motor (Ollama); nenhum dado sai.
- O cliente: corretora fictícia; folha errada é alíquota errada.

### Parte 3: os dois processos

1. Antes dos pedidos, as camadas: Landing (arquivo com SHA-256), Bronze (ficha de origem e vigência), Silver (cartões padronizados), Gold (aprova ou põe na quarentena; a reconciliação garante que nada suma) e Serving (índices). No experimento: 112 = 110 + 2.
2. A cada pedido: o cliente entrega na janela (chat), o guichê (API) põe na fila, e a classificadora (RAG) usa dois leitores, BM25 (palavras exatas) e bge-m3 (assunto). A fusão RRF junta as pilhas pela posição e grampeia 5 cartões. A máquina escreve a folha e anota o cartão citado.

### Parte 4: os inspetores (corrigido em 29/11)

1. Validação, com três regras:
   - V1 verifica a estrutura: a folha está no formato combinado.
   - V2 verifica a origem: a citação aponta para um dos 5 cartões grampeados naquele pedido (não procura na base inteira).
   - V3 verifica a ancoragem: o valor da resposta está escrito no cartão citado. Não confirma que a resposta está certa; por isso, nunca dizer "exatidão".
2. Consistência: 5 folhas sorteadas com T = 0,7; passa se pelo menos 2 repetem a primeira (τ = 0,4). A entropia mede o espalhamento. Por dentro: quando a máquina erra sempre igual, as cinco concordam no erro e a folha passa.
3. Por que a validação vem antes: é rápida, barata e determinística. A consistência exige mais 5 chamadas, uns 2 minutos na CPU; assim, só gastamos esse tempo com folhas que já passaram na validação.
4. Reprovada, a folha fica na quarentena com o motivo, e o cliente recebe "Não encontrei". Toda folha leva a etiqueta de rastreio (PROV: o quê, onde, quando, por quem).

### Parte 5: a sala de controle e o engenheiro

- O painel: quadro de avisos (observabilidade), regulamento (governança) e a maquete das etiquetas (linhagem); 👍/👎 é o cartão de opinião.
- Você é o engenheiro: lê a etiqueta quando algo falha, corrige, e a correção passa de novo pelos inspetores.

### Parte 6: a manutenção da própria oficina (DataOps)

- Python: a língua dos manuais.
- ruff: o revisor de cada manual novo.
- pytest: o teste de bancada de cada peça.
- verify.py: a vistoria geral, que confere até o lacre do ensaio (SHA-256 em tests/freeze.json).
- GitHub Actions: a auditoria externa, que monta tudo do zero em outro prédio.
- Docker: a oficina em contêineres padronizados, que montam igual em qualquer pátio.

### Parte 7: a prova final e a demonstração

- 74 pedidos selados. Sem inspetores: 53 folhas, 24 erradas. Com eles: 40, 15 erradas, 4 boas perdidas.
- Risco de 0,453 para 0,375 (p = 0,023): H1 sustentada, quase toda pela validação. H2 não: G = 0,05, porque a máquina repetia o erro.
- Dois modos da demonstração: a fita gravada do ensaio (menos de 1 s) e a máquina ao vivo (cerca de 2 min).

## Rascunho 17: quem chama quem (a ordem de serviço)

Uma chamada é uma ordem de serviço: o código da Lastrea pede ao Ollama que o modelo escreva uma folha.

| Na oficina | No sistema | O que faz |
| --- | --- | --- |
| Chefe de produção | Código da Lastrea (Python) | Emite as ordens de serviço |
| Ordem de serviço | Chamada ao Ollama | Pede uma folha |
| Base com motor | Ollama | Recebe a ordem e liga a máquina |
| Máquina de escrever | Qwen (qwen2.5:3b) | Escreve a folha |
| Dois operários | CPU do notebook (2 núcleos) | Fazem a máquina trabalhar |
| Inspetor com prancheta | Validação (V1, V2, V3) | Só lê a folha; não chama ninguém |
| Embalagem da oficina | Contêiner (Docker) | Não entra nas chamadas |

1. A resposta normal é 1 ordem de serviço.
2. A consistência emite mais 5, cerca de 25 s cada, uns 2 min ao todo.
3. A validação não emite nenhuma: é o código Python comparando texto.
4. Por isso a validação vem antes: barra as folhas ruins sem ocupar os operários.

Frase para a banca: "O código da Lastrea chama o Ollama, e o Ollama põe o modelo para escrever na CPU; a validação só lê a folha, por isso vem primeiro e economiza as cinco chamadas da consistência."

## Como a validação funciona no código (conferido em 29/11)

Conferido em `src/lastrea/gates/delivery/validation.py` e na função congelada `validar` de `frozen_experiment/base.py`, que é quem decide. Sim: a validação usa **regex** (expressões regulares, o módulo `re` do Python). Não é um *if* por caractere: é um molde de formato que procura o valor no texto, e três *ifs*, um por regra. Nada disso chama o Ollama.

**O exemplo:** a pergunta "Taxa de custódia" pede um percentual. O modelo devolve `{"status": "RESPONDE", "resposta": "0,20% ao ano", "citacao": "T2"}`, e o contexto tem os 5 trechos grampeados (T1 a T5).

1. **Antes de tudo:** se o modelo respondeu `NAO_CONSTA`, já é abstenção, e não há o que validar.
2. **Normalizar** (`normalizar` e `por_extenso`): tudo em minúsculas, sem acento, com espaços simples, e número por extenso vira algarismo ("três dias úteis" → "3 dias uteis").
3. **V1, a estrutura** (`valores`): o molde do tipo percentual é a regex `(\d+(?:[.,]\d+)?)\s*(?:%|por cento)`, ou seja, um número seguido de % ou de "por cento". Ela acha "0,20%" e o converte para a forma canônica `pct:0.2`. Se não achar nenhum valor do tipo pedido: reprova com `formato`.
4. **V2, a origem:** a regex `\s*\[?T(\d+)\]?\s*` lê a citação "T2" e tira o número 2. Confere se ele está entre 1 e 5, ou seja, se aponta para um dos trechos grampeados. Se não: reprova com `citacao_inexistente`.
5. **V3, a ancoragem:** extrai todos os percentuais do texto do trecho T2, todos na forma canônica, e confere se `pct:0.2` está entre eles. Se não estiver: reprova com `sem_ancoragem`. A V3 não vale para sim ou não, que não aparecem como valor no texto.
6. **A decisão:** reprova pela primeira regra violada, como no experimento. O relatório do painel lista todas as violações, para o engenheiro corrigir tudo de uma vez.

**Por que a forma canônica importa:** "0,20%", "0,2 %" e "0,20 por cento" viram o mesmo `pct:0.2`. Comparar caractere a caractere reprovaria respostas certas escritas de outro jeito.

**Na analogia:** o inspetor da validação tem uma prancheta e um jogo de moldes. O molde (a regex) tem o formato de "número seguido de %": ele encosta o molde na folha e vê se algo encaixa (V1). Antes de comparar, converte tudo para a mesma unidade, como quem converte polegadas em centímetros (a forma canônica). Depois confere se o cartão citado está no lote (V2) e encosta o mesmo molde no cartão, para ver se o valor está lá (V3).

**O limite, visto no código:** a V3 procura o valor em qualquer lugar do trecho citado. No caso dos 200 dias, 17,5% estava escrito no trecho da tabela, então a folha passou. É por isso que 14 dos 24 erros, os de "valor de um trecho que responde a outra pergunta", passaram pela validação.

**Frase para a banca:** "A validação é determinística: expressões regulares extraem o valor na forma canônica, e três regras conferem o formato, a citação e a presença do valor no trecho citado. Ela não chama o modelo e leva milissegundos."

### Exercício: "vinte por cento" contra "20%" (29/11)

**A pergunta:** o modelo responde "vinte por cento", citando T3, e o trecho T3 diz "alíquota de 20%". Em qual regra a folha passa ou falha, e por quê?

**Sua resposta:** "Pela regra da entropia semântica. Ela não pode passar pela V3, porque o texto escrito em T3, por mais que tenha o mesmo significado, tem a estrutura léxica diferente."

**Avaliação: errada, com duas confusões que a banca exploraria.**

- A entropia semântica não é uma regra da validação: ela pertence ao segundo inspetor, o da consistência, e mede o espalhamento das cinco folhas sorteadas. A validação não mede significado nenhum.
- A V3 não compara a escrita: compara a forma canônica. Rodando o código congelado: "vinte por cento" vira "20 por cento" (a função `por_extenso`) e depois `pct:20`; "alíquota de 20%" também vira `pct:20`. Os dois são iguais.

**Resposta correta: a folha passa nas três regras.**

1. **V1 passa:** depois de normalizar, o molde de percentual encaixa em "20 por cento" e dá `pct:20`.
2. **V2 passa:** T3 está entre T1 e T5.
3. **V3 passa:** o mesmo molde aplicado ao trecho T3 acha `pct:20`, o mesmo valor.

Depois disso, a folha ainda vai para o inspetor da consistência.

**A lição:** a validação é léxica, mas com tradução. Antes de comparar, ela converte tudo para a mesma unidade, de modo que escritas diferentes do mesmo valor (por extenso, com vírgula ou ponto, com % ou "por cento") passam. O que ela não entende são paráfrases que não estão no molde, como "um quinto" para 20%.

**Na analogia:** o inspetor da validação não lê o sentido; ele usa moldes e uma tabela de conversão. "Vinte por cento" passa pela conversão e vira o mesmo número do cartão. Quem olha as folhas espalhadas na mesa é o outro inspetor.
