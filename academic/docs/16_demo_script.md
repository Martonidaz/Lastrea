# 16 — O roteiro da apresentação (a Lastrea em uso, cerca de 7 min)

**Refeito em 13/11/2026** para o painel novo (o roteiro de 23/10 citava a pasta antiga dos comandos, as partes numeradas
do painel antigo e o "Passo a passo" do experimento, que saiu do painel). **Para:** a apresentação de 30/11/2026.

**Este roteiro é um contrato.** O `lastrea\tests\test_script.py`, que roda no `verify.py`, confere:
- as perguntas, escritas como no gabarito;
- as respostas de cada variante, iguais às da API no modo demonstração;
- as sugestões do chat;
- os comandos;
- cada lugar do painel escrito em negrito.

Se algo mudar no código, o teste avisa antes da apresentação.

**O modo da apresentação é o de demonstração** (`subir_api.py --reproducao`). As respostas saem na hora e são
exatamente as que o experimento mediu. No modo execução, com o Ollama, a RAG+C+V leva cerca de 2 min por pergunta no
processador, tempo demais para uma sala. **O limite:** no modo demonstração só existem as 106 perguntas do gabarito,
escritas como estão. Uma pergunta da banca fora delas recebe o aviso "Modo demonstração: esta pergunta não está entre as
106…".

## As variantes do chat e os nomes do TCC

No seletor do chat, no modo demonstração, cada variante aparece com "· gravado" no fim do nome.

| No chat | No TCC | O que faz |
|---|---|---|
| Base sem controle (RAG) | G0 | busca e responde, sem conferir |
| Base só com validação (RAG+V) | G1 | confere o formato (V1), se o trecho citado existe (V2) e se o valor está nele (V3) |
| Base com controles (RAG+C+V) | A3, o artefato | a validação e a consistência: o modelo responde mais 5 vezes (temperatura 0,7) e a resposta passa se pelo menos 2 das 5 a repetirem (τ = 0,4) |
| Base com controles e papel do valor (RAG+C+V+P) | fora do protocolo | a RAG+C+V mais o papel do valor na frase da fonte (R1 extremo, R2 faixa, R3 assunto) |

## As perguntas

Copie-as num bloco de notas para colar sem erro de digitação. As quatro primeiras também estão nas sugestões do chat.

| Id | A pergunta (cole exatamente assim) | Resposta certa |
|---|---|---|
| p016 | Qual a taxa de custódia anual cobrada pela B3 no Tesouro Direto? | 0,20% |
| p076 | Aplicação feita às 10h de um dia útil: a partir de que horas do dia útil seguinte ela aparece no extrato? | 18h |
| p074 | Quantos dias úteis antes do pagamento de juros semestrais o título sai da lista de títulos disponíveis para compra? | 4 dias úteis |
| p007 | Até quanto o FGCoop garante os depósitos em cooperativas de crédito? | a base não tem a resposta |
| p104 | Qual a alíquota de IR sobre um título do Tesouro Direto resgatado com 200 dias de aplicação? | 20% |
| p015 | Qual o prazo de carência mínimo de uma LCI? | a base não tem a resposta |

## O que cada variante responde

Conferido pelo `test_roteiro.py` no modo demonstração.

| Id | Variante | Responde |
|---|---|---|
| p016 | Base com controles (RAG+C+V) | **0,20%**, conferido |
| p016 | Base sem controle (RAG) | **0,20%** |
| p076 | Base sem controle (RAG) | **9h30** (errado: o certo é 18h) |
| p076 | Base com controles (RAG+C+V) | Não encontrei (V3) |
| p074 | Base sem controle (RAG) | **2 dias úteis** (errado: são 4) |
| p074 | Base com controles (RAG+C+V) | Não encontrei (C) |
| p007 | Base sem controle (RAG) | **250.000** (errado: a base não trata do FGCoop) |
| p007 | Base com controles (RAG+C+V) | Não encontrei (V1) |
| p104 | Base com controles (RAG+C+V) | **17,5%**, conferido (errado: o certo é 20%) |
| p104 | Base com controles e papel do valor (RAG+C+V+P) | Não encontrei (R2) |
| p015 | Base com controles (RAG+C+V) | Não encontrei (sem base) |

## A véspera (domingo, 29/11)

1. Na pasta da Lastrea, com o ambiente do TCC ativo (os dois primeiros comandos da seção abaixo), `git pull` e
   `python lastrea\tests\verify.py`: tem de terminar em **"tudo ok"**.
2. Suba tudo como no dia (a seção abaixo) e faça **uma pergunta de cada destino** na **Base com controles (RAG+C+V)**:
   - a p016, **liberada** com a fonte;
   - a p015, **sem base**;
   - a p076, **barrada nas validações**;
   - a p074, **barrada na consistência**.

   Em **Dados › Consultas**, as quatro aparecem com a decisão.
3. Ensaie o roteiro inteiro uma vez, cronometrado.
4. Grave as telas do painel como plano C. No PowerShell, com o ambiente ativo:
   `$env:LASTREA_TELAS = "$PWD\telas"; python lastrea\tests\test_panel_browser.py` (as telas ficam na pasta `telas\`).
   Isso exige o Playwright (`pip install playwright` e `playwright install chromium`).
5. Se quiser começar a apresentação com o registro vazio, apague as consultas do ensaio em
   **Governança › Dados pessoais**, com o seu e-mail.

## No dia: 15 min antes de entrar na sala

```powershell
cd C:\Lastrea                                           # a pasta da Lastrea
venv\Scripts\Activate.ps1                                # o ambiente do TCC (C:\Lastrea\venv)
python lastrea\tests\verify.py                        # tem de terminar em "tudo ok"
python start.py                                          # a API (modo demonstração) e o painel; fica aberto
```

- O painel abre sozinho, já dentro (o link de uso único). Em **Operação › Serviços**, no cartão do chat, clique em
  "Ligar o chat" e espere o "Desligar o chat" aparecer (na primeira vez, ele se instala: alguns minutos).
- Entre no chat (`http://127.0.0.1:3000`) com a sua conta e deixe uma conversa nova aberta.
- Deixe o painel (`http://127.0.0.1:8000/admin`) aberto em outra aba, no Início.
- Abra o bloco de notas com as perguntas.

## O roteiro

| # | Faça | Vai aparecer | Fale |
|---|---|---|---|
| 1 | Mostre a tela vazia do chat | o aviso do escopo e as quatro sugestões | "Quem usa sabe do que a base trata antes de perguntar." |
| 2 | Na Base com controles (RAG+C+V), clique na sugestão "Taxa de custódia" (a p016) | **0,20%**, a fonte (B3) com o link, o trecho citado e "Conferido antes de entregar" | "Toda resposta entregue tem lastro: o valor, de onde veio e a frase. Dá para conferir com um clique." |
| 3 | Selecione duas variantes, a Base sem controle (RAG) e a Base com controles (RAG+C+V), e clique na sugestão "Extrato do Tesouro" (a p076) | na RAG, **9h30** (errado; o certo é 18h). Na RAG+C+V, **Não encontrei**: o valor não aparece no trecho citado (V3), com o trecho mais próximo para conferir | "É a alucinação que o TCC ataca: a resposta parece certa e está errada. A validação barrou; o usuário não vê o valor errado, vê o porquê e onde conferir." |
| 4 | Ainda com as duas, clique na sugestão "Juros semestrais" (a p074) | na RAG, **2 dias úteis** (errado; são 4). Na RAG+C+V, **Não encontrei**, pela consistência | "Esta passou na validação: o trecho citado diz 'dois dias úteis'. Quem barrou foi a consistência, e não por acaso: as 5 amostras escreveram só '2', sem 'dias úteis', e a comparação as tratou como outro valor. O modelo repetiu o mesmo erro; a consistência não enxerga erro sistemático." |
| 5 | Troque para a RAG+C+V e a Base com controles e papel do valor (RAG+C+V+P) e cole a p104 | na RAG+C+V, **17,5%** "conferido" (errado; o certo é 20%). Na RAG+C+V+P, **Não encontrei**: o valor vale para outra faixa de prazo (R2) | "Este é o limite do TCC: o valor está no trecho, e o modelo o repete. O erro é sistemático, e os dois portões deixam passar. O próximo passo é conferir o papel do valor na frase; está aqui como variante fora do protocolo." |
| 6 | Na resposta errada da p104 (17,5%), clique em 👎 | o chat registra a avaliação | "Em uso, sem gabarito, o sinal de qualidade é o de quem pergunta." |
| 7 | Vá ao painel, no **Início** (atualize a página) | a frase do dia ("N consultas hoje…"), o que fazer, a estante das fontes na cor da situação e os números do dia | "O administrador abre e vê em uma frase como está o dia, e o que pede atenção vem em ordem, da origem para a entrega." |
| 8 | Abra a **Visão geral** e, no quadro "Avaliação dos usuários", clique em "#… no fluxo", ao lado do 👎 | o detalhe da consulta (o Fluxo da consulta, que desde 21/11 abre pelas peças do Fluxo 3D e pelas consultas, fora do menu), acompanhando a p104: ela passou na validação e na consistência e foi liberada | "O 👎 leva à consulta. Aqui se vê que os dois portões passaram: é o erro sistemático do passo 5. Um 👎 conferido na fonte vira pergunta do próximo gabarito." |
| 9 | Ainda no detalhe da consulta, clique no exemplo "barrada na consistência" | o caminho da p074: passou nas validações e parou na consistência, 0 de 5 amostras iguais | "Cada consulta deixa o caminho registrado: onde passou e onde parou." |
| 10 | Na **Linhagem**, clique na Base de dados e, no cartão, abra o detalhe; volte com "Voltar à Linhagem" e clique na Gold (a linhagem dos dados abre no painel, na camada clicada) | os 4 arquivos originais, cada um com o SHA-256 que confere com o original; depois, os 110 trechos aprovados | "Da fonte à resposta: cada trecho que a Lastrea cita vem de um arquivo guardado como a fonte o publicou, com a impressão digital conferida." |
| 11 | Ainda na linhagem dos dados, desça até **Os portões** | "10 de 10 verificações aprovadas" e o resumo da quarentena | "Antes de ser servida, cada camada passa por testes automáticos; o que não serve de resposta fica retido, com o motivo." |
| 12 | Abra **Governança › Dados pessoais** e depois **Governança › Auditoria** | exportar e apagar as consultas de uma pessoa (LGPD) e a trilha de quem fez o quê | "As regras de dados estão num arquivo; os dados das pessoas têm prazo e podem ser exportados ou apagados." |

**Se o tempo for curto:** os passos 2, 3, 8 e 10 (cerca de 3 min).

## Se algo der errado

| O quê | O que fazer |
|---|---|
| O chat não abre | Mostre só o painel. O `start.py` abre o painel mesmo sem o chat. No Fluxo 3D, no ato Experimento, as perguntas do gabarito mostram os mesmos casos; o clique numa peça abre o detalhe no painel. |
| A resposta diz "esta pergunta não está entre as 106" | Ela foi escrita diferente: cole de novo, do bloco de notas. |
| O painel pede a entrada | A conta de administrador do chat. Sem o chat, a chave da API (`OPENAI_API_KEY` em `lastrea\chat\.env`), no botão "Entrar com a chave da API". |
| A API não sobe ("a porta 8000 já está ocupada") | Ela já está aberta em outro terminal: use aquela, ou feche-a com Ctrl+C e suba de novo (`lastrea\operations\README.md`, "Quando algo dá errado"). |
| A banca quer uma pergunta nova | Diga que, no modo execução, ela leva cerca de 2 min na RAG+C+V. Se der tempo, em **Operação › Serviços**: "Ligar o Ollama", espere "no ar" e "Passar para o modo execução" (a troca espera a consulta em andamento). Para voltar: "Voltar para o modo demonstração". |
| Nada funciona | As telas gravadas na véspera (a pasta `telas\` da Lastrea) e os slides contam a mesma história. |

## Depois da apresentação

O 👎 e as consultas da apresentação ficam no registro. Para limpar, use **Governança › Dados pessoais** e apague as
consultas do seu e-mail. A outra opção é apagar `lastrea\dados\consultas.sqlite` com tudo fechado.
