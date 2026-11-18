# 15 — A Lastrea em uso: usabilidade (Nielsen), governança e observabilidade

**Data:** 23/10/2026 · **Situação:** feito no sistema, **fora do texto do TCC** (que hoje tem 25 páginas: o TCC 17; o
painel foi redesenhado em 29/10, doc 23). Serve para três coisas: a defesa (o que responder se a banca perguntar "e a experiência
de quem usa?" ou "e os dados das pessoas?"), um possível apêndice (pergunta 2 do doc 14) e o que fazer depois.

Nada aqui muda uma decisão do artefato nem um número do TCC: o `testes/test_sistema.py` continua provando, nas 106
perguntas, que a Lastrea decide igual ao experimento congelado.

---

## 1. A avaliação heurística

### 1.1 O método, passo a passo

A **avaliação heurística** (NIELSEN; MOLICH, 1990) é uma inspeção: um avaliador percorre a interface e anota cada
ponto que viola um princípio conhecido de usabilidade. Os princípios usados são as **10 heurísticas de Nielsen**, na
versão revisada (NIELSEN, 1994):

| # | Heurística | Em uma frase |
|---|---|---|
| H1 | Visibilidade do estado do sistema | o usuário sabe o que está acontecendo, a tempo |
| H2 | Correspondência com o mundo real | a linguagem é a de quem usa, não a de quem fez |
| H3 | Controle e liberdade | dá para desfazer, cancelar, sair |
| H4 | Consistência e padrões | a mesma coisa tem o mesmo nome e o mesmo jeito |
| H5 | Prevenção de erros | melhor que uma boa mensagem de erro é o erro não acontecer |
| H6 | Reconhecer em vez de lembrar | o que é preciso para decidir está à vista |
| H7 | Flexibilidade e eficiência | atalhos para quem já sabe, sem atrapalhar quem não sabe |
| H8 | Estética e design minimalista | nada de informação que não ajuda agora |
| H9 | Ajudar a reconhecer, diagnosticar e sair dos erros | a mensagem diz o problema e o caminho, em linguagem simples |
| H10 | Ajuda e documentação | quando precisa, a ajuda existe e é fácil de achar |

Cada problema recebe uma **severidade** de 0 a 4 (NIELSEN, 1995), que junta três coisas: quantos usuários ele atinge,
quanto atrapalha e se volta sempre:

| Nota | Significado |
|---|---|
| 0 | não é um problema de usabilidade |
| 1 | só cosmético: corrigir se sobrar tempo |
| 2 | menor: corrigir com prioridade baixa |
| 3 | maior: importante corrigir, prioridade alta |
| 4 | catástrofe: corrigir antes de pôr em uso |

### 1.2 O limite desta avaliação (dizer na defesa, antes que perguntem)

Um avaliador sozinho acha só parte dos problemas. Nielsen e Landauer (1993) modelaram isso assim:

```
achados(i) = N · (1 − (1 − L)^i)
```

Linha a linha:

- `N` é o número total de problemas que a interface tem (desconhecido);
- `L` é a fração dos problemas que **um** avaliador acha sozinho; nos estudos deles, em média `L ≈ 0,31`;
- `i` é o número de avaliadores independentes;
- `(1 − L)` é a chance de **um** avaliador **não** achar um problema dado: 1 − 0,31 = 0,69;
- `(1 − L)^i` é a chance de **nenhum** dos `i` achar: com `i` avaliadores independentes, multiplica-se 0,69 por ele
  mesmo `i` vezes;
- `1 − (1 − L)^i` é, então, a chance de **pelo menos um** achar: a fração de `N` que se espera encontrar.

Com `i = 1`: 1 − 0,69 = **31%**. Com `i = 3`: 1 − 0,69³ = 1 − 0,329 = **67%**. Com `i = 5`: 1 − 0,69⁵ = 1 − 0,156 =
**84%**. Esta avaliação teve **um** avaliador (o próprio sistema, revisto contra as heurísticas), e quem fez o sistema
é o avaliador mais enviesado possível. Por isso a seção 3 propõe um teste com usuários, que o Daniel pode fazer
sozinho antes da defesa.

### 1.3 O chat (o usuário comum: o assessor de investimentos)

(Os ids desta tabela eram C1 a C5 até 29/10; viraram U1 a U5, de usabilidade, para não colidir com o C da
consistência: `CONTEXT.md`.)

| Id | Heurística | O que se viu | Sev. | O que foi feito |
|---|---|---|---|---|
| U1 | H10, H6 | A tela vazia do chat não dizia do que a base trata: o assessor teria de adivinhar, e perguntas fora do escopo acabam em "Não encontrei" | **3** | ✅ 23/10: um aviso do escopo (as quatro fontes e o "Não encontrei" sem lastro) e quatro perguntas de exemplo (`sistema/chat/open_webui.py`; testado). Desde 27/10, são os quatro casos da demonstração: um acerto, dois barrados e um sem resposta |
| U2 | H1 | O artefato leva ~2 min na CPU; antes, a tela ficava parada esse tempo todo | **3** | ✅ 22/10: o andamento ao vivo ("Buscando nas 110 unidades...", "Achei 5 trechos (...)", "Tentativa 2 de 5", "Conferindo o formato do valor...") |
| U3 | H2 | A resposta usava os termos do TCC ("abstenção", "consistência s", "V3") | 2 | ✅ 22/10: "Não encontrei uma resposta confiável na base", com o porquê em português do dia a dia ("o valor que o modelo deu não aparece no trecho que ele citou") |
| U4 | H9 | O "Não encontrei" não dizia o que fazer | **3** | ✅ 22/10: o porquê, o trecho mais próximo da fonte (com o link) para o assessor conferir sozinho, e uma dica para perguntar de outro jeito |
| U5 | H5 | O risco central: um valor sem lastro levaria o assessor a orientar um cliente errado | 4 | ✅ é o próprio TCC: os controles barram o valor antes que ele chegue à tela. Na linguagem de Nielsen, a Lastrea troca uma mensagem de erro (que ninguém veria, porque a resposta errada parece certa) por prevenção |
| C6 | H8 | — | 0 | A resposta abre com o valor em negrito e depois a fonte e a frase citada; o que o controle conferiu vem numa linha em itálico, sem tabela nem jargão |
| C7 | H3, H7 | A base responde só à última mensagem: "e no Tesouro Selic?" não funciona sozinha | 2 | ⏳ depois da defesa. Hoje: a dica do "Não encontrei" sugere perguntar com o assunto completo; está nos limites (`sistema/LEIA-ME.md`, seção 5) |
| C8 | H4 | A mesma configuração tem três nomes: "Base com controles" (chat), "RAG+C+V" (painel, texto) e "A3" (experimento) | 1 | ⏳ mitigado: a tabela "Variantes no chat" do painel liga o nome do chat à sigla; o glossário do texto, se entrar (pergunta 1 do doc 14), resolve o resto |

### 1.4 O painel (o administrador)

| Id | Heurística | O que se viu | Sev. | O que foi feito |
|---|---|---|---|---|
| P1 | H1 | Não havia um lugar que dissesse "algo está errado": era preciso abrir parte por parte | **3** | ✅ 23/10: os **alertas** no alto da visão geral, os críticos primeiro, cada um com o que fazer e um botão para a parte onde se resolve |
| P2 | H5, H3 | Ações que não se desfazem (apagar os dados de uma pessoa, aplicar a retenção, trocar a senha) | **3** | ✅ 23/10: confirmação na própria linha, com a contagem antes ("Apagar as 3 consultas de...? Não se desfaz"), botão Cancelar e a sugestão de exportar antes; a API, sem `"confirmar": true`, só conta |
| P3 | H1 | O "ao vivo" não dizia quando foi a última atualização | 1 | ✅ 23/10: "atualizado às 16:51:20" ao lado (ou "pausado") |
| P4 | H6 | Para exportar ou apagar os dados de alguém seria preciso lembrar o e-mail | 2 | ✅ 23/10: o botão **Dados** em cada linha de Usuários leva à Governança com o e-mail preenchido |
| P5 | H9 | — | 0 | E-mail inválido ("Escreva um e-mail, como nome@exemplo.com"), sessão vencida, API fora do ar: cada erro diz o que houve e o que fazer |
| P6 | H2 | O nível do alerta só pela cor excluiria quem não distingue vermelho e laranja | 2 | ✅ o nível também vem escrito ("✗ crítico", "! atenção", "tudo certo"); os críticos são anunciados ao leitor de tela (`role="alert"`) |
| P7 | H7 | — | 0 | Atalhos de teclado nos tocadores (← → espaço Home End), `/metrics` para uma ferramenta de monitoramento e os mesmos comandos no terminal (`python -m sistema.governanca`) |
| P8 | H8 | A visão geral é longa: parâmetros congelados e algoritmos ficam no fim, raramente úteis no dia a dia | 1 | ⏳ cosmético: dá para recolhê-los num `<details>` depois da defesa |
| P9 | H10 | — | 0 | "Como usar" com as partes, os comandos e onde está cada coisa no repositório; atualizado com a governança |

**Resumo:** 17 pontos olhados, 4 deles sem problema (severidade 0: C6, P5, P7, P9) e 13 problemas. O único de
severidade 4, o U5, é justamente o que os controles do TCC tratam. Os cinco de severidade 3 estão corrigidos (U1, U2,
U4, P1, P2), e também os de severidade 1 e 2 que custavam pouco (U3, P3, P4, P6). Ficam três, de severidade 1 ou 2,
para depois da defesa (C7, C8, P8).

---

## 2. Governança e observabilidade: o que existe, em uma página

O detalhe técnico, campo a campo, está em `sistema/LEIA-ME.md`, seção 7. Aqui, o que dizer na defesa:

| Pergunta da banca | Resposta curta | Onde mostrar |
|---|---|---|
| "As fontes mudam. Como vocês sabem que a base está atual?" | Cada fonte tem dono, prazo de revisão e o porquê dele, num arquivo de política versionado; vencida, vira alerta | Painel › 5. Governança › a ficha das fontes |
| "Como garantem que a base servida é a que foi avaliada?" | Nove verificações de dados por camada, sobre os arquivos que a API serve: o SHA-256 de cada original, a reconciliação 112 = 110 + 2, a proveniência de cada unidade, a integridade das citações | Painel › 5 › as verificações; `python -m sistema.governanca verificar` |
| "E os dados pessoais de quem pergunta?" | Finalidade e retenção escritas (180 dias); exportar e apagar os dados de uma pessoa (LGPD, art. 18); trilha de auditoria (art. 37); o log só tem pseudônimo | Painel › 4. Usuários › Dados; › 5 › a trilha |
| "Como saber se o sistema está saudável?" | O tempo de cada etapa em cada consulta, um log estruturado, `/metrics` no formato do Prometheus e alertas com os limites escritos | Painel › 1. Visão geral (alertas e "Onde o tempo vai") |
| "Como saber se as respostas ajudam, fora do laboratório?" | Os 👍 e 👎 do chat, ligados à consulta: um 👎 conferido na fonte vira pergunta do próximo gabarito (o que a Cerebras mede pelo uso) | Painel › 1 › "O que os usuários acharam" |

**Os limites, ditos antes:**

1. O pseudônimo é um SHA-256 do e-mail sem chave: é pseudonimização (LGPD, art. 13, § 4º), não anonimização. Quem
   tem a lista de e-mails do chat recalcula. O próximo passo é um HMAC com uma chave guardada fora do registro.
2. As verificações conferem a **forma** dos dados (hash, esquema, contas), não se a regra da fonte ainda vale: isso
   continua sendo a revisão humana que a ficha agenda.
3. Os limites dos alertas são pontos de partida (o de "Não encontrei" vem dos 46% de abstenção do teste; o de tempo,
   dos 134 s médios do experimento), para ajustar com o uso.

---

## 3. O que o Daniel pode fazer sozinho antes da defesa: um teste com 3 a 5 colegas

A avaliação da seção 1 é de um avaliador só, e enviesado. Um teste de usabilidade pequeno, com colegas, cobre isso e
dá um número que a banca reconhece: o **SUS** (*System Usability Scale*; BROOKE, 1996).

### 3.1 O roteiro (~15 min por pessoa)

1. **Antes:** os cinco passos de `executar\` (com o Ollama, o modelo de verdade), ou a API com `--reproducao` (respostas gravadas,
   só para as perguntas do gabarito). Uma conta comum no chat para a pessoa (Painel do chat › Usuários › +).
2. **Diga só isto:** "Você é assessor numa corretora. Use este chat para responder às perguntas do cartão. Pense em
   voz alta. Eu não posso ajudar; o teste é do sistema, não seu."
3. **As tarefas** (no cartão, uma por vez; anote o tempo, se a pessoa conseguiu e onde travou):
   - T1: "Qual a taxa de custódia que a B3 cobra no Tesouro Direto?" (resposta entregue, com a fonte)
   - T2: "Descubra até quanto o FGC garante por pessoa em cada instituição." (observe se vem uma resposta com a
     fonte ou um "Não encontrei" e, nesse caso, se a dica ajuda a pessoa a perguntar de outro jeito)
   - T3: "Confira na fonte se a resposta da T1 está certa." (o link e a frase citada)
   - T4: "Compare a resposta da base com e sem os controles para a mesma pergunta." (o seletor de modelos)
4. **Depois:** o questionário SUS (3.2) e uma pergunta aberta: "o que mais atrapalhou?".

### 3.2 O SUS e a conta, linha a linha

Dez frases, cada uma com nota de 1 (discordo totalmente) a 5 (concordo totalmente). Tradução livre; para publicar,
use uma versão em português validada.

1. Eu usaria este sistema com frequência.
2. Achei o sistema complicado sem necessidade.
3. Achei o sistema fácil de usar.
4. Eu precisaria de ajuda de alguém técnico para usar este sistema.
5. As funções do sistema estão bem integradas.
6. Achei o sistema inconsistente demais.
7. A maioria das pessoas aprenderia a usar este sistema rapidamente.
8. Achei o sistema muito trabalhoso de usar.
9. Eu me senti confiante usando o sistema.
10. Precisei aprender muita coisa antes de conseguir usar o sistema.

A conta:

```
ímpares (1, 3, 5, 7, 9):   contribuição = nota − 1        (frases positivas: concordar é bom)
pares   (2, 4, 6, 8, 10):  contribuição = 5 − nota        (frases negativas: discordar é bom)
SUS = 2,5 × (soma das 10 contribuições)
```

Por quê: cada contribuição vai de 0 a 4, então a soma vai de 0 a 40, e multiplicar por 2,5 leva a escala para 0 a 100.
Inverter as pares faz "bom" valer sempre mais. **Não é uma porcentagem**: a média de centenas de estudos fica perto de
**68** (SAURO, 2011), e acima disso o sistema está acima da média. Bangor, Kortum e Miller (2009) associam ~71 a
"bom" e ~85 a "excelente".

Exemplo: notas 4, 2, 5, 1, 4, 2, 4, 2, 4, 1 → ímpares: 3 + 4 + 3 + 3 + 3 = 16; pares: 3 + 4 + 3 + 3 + 4 = 17;
SUS = 2,5 × 33 = **82,5**.

Com 3 a 5 pessoas, relate a média **e** cada nota (o intervalo de confiança de 5 notas é largo demais para afirmar
muito); os problemas observados nas tarefas valem mais que o número. Para registrar, crie
`estudo/08_teste_de_usabilidade.ipynb` com as notas, a conta acima num `assert` e a lista dos problemas, no padrão dos
outros cadernos.

---

## 4. Referências desta nota (conferir antes de citar no texto)

- BANGOR, A.; KORTUM, P.; MILLER, J. Determining what individual SUS scores mean: adding an adjective rating scale.
  *Journal of Usability Studies*, v. 4, n. 3, p. 114-123, 2009.
- BRASIL. Lei nº 13.709, de 14 de agosto de 2018. Lei Geral de Proteção de Dados Pessoais (LGPD).
- BROOKE, J. SUS: a "quick and dirty" usability scale. In: JORDAN, P. W. et al. (ed.). *Usability evaluation in
  industry*. London: Taylor & Francis, 1996. p. 189-194.
- NIELSEN, J. Enhancing the explanatory power of usability heuristics. In: CHI '94. *Proceedings...* New York: ACM,
  1994. p. 152-158.
- NIELSEN, J. Severity ratings for usability problems. Nielsen Norman Group, 1995.
- NIELSEN, J.; LANDAUER, T. K. A mathematical model of the finding of usability problems. In: INTERCHI '93.
  *Proceedings...* New York: ACM, 1993. p. 206-213.
- NIELSEN, J.; MOLICH, R. Heuristic evaluation of user interfaces. In: CHI '90. *Proceedings...* New York: ACM, 1990.
  p. 249-256.
- SAURO, J. *A practical guide to the System Usability Scale*. Denver: Measuring Usability LLC, 2011.
- SCHELTER, S. et al. Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, v. 11,
  n. 12, p. 1781-1794, 2018.
