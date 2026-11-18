# 13 — Onde estamos

**Data:** 26/10/2026 (a primeira versão é de 19/10) · **Entrega da documentação:** feita em 06/11/2026, às 23h55 (o TCC 24) · **Para que
serve:** ler antes de revisar o TCC e de estudar para a defesa. Reúne, num lugar só, o que está pronto, o que falta (e
de quem), os números que você precisa saber e o roteiro de estudo. O histórico completo e as decisões continuam no
doc 11; as notas do texto, no doc 12; o mapa do repositório, no `README.md` da raiz; e o mapa curto, de começo a fim,
no `COMECE_AQUI.md`.

---

## 1. O TCC em um parágrafo

**Lastrea: Base de Conhecimento com Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de Linguagem.** (Título desde o TCC 16, decidido em 24/10; até o TCC 15 era "Mitigação de Alucinações como Controle de Qualidade em uma Base de Conhecimento Consultada por Modelo de Linguagem".) Uma corretora (fictícia) precisa responder a regras de negócio espalhadas em fontes públicas: a Receita
Federal, o FGC, o Tesouro Direto e a B3. O artefato, a **Lastrea**, é uma base de conhecimento em cinco camadas
(Landing → Bronze → Silver → Gold → Serving) consultada por um LLM pequeno (qwen2.5:3b, na CPU), com dois controles
de alucinação: a **validação estrutural** (C2: o valor tem o formato pedido, a citação existe e o valor está no trecho
citado) e a **consistência entre amostras** (C1: 5 amostras a T = 0,7 têm de repetir a resposta). O experimento
mede, num gabarito de 106 perguntas conferidas no original, se os controles reduzem o risco de entregar resposta
errada e quanto custam em revocação. O protocolo foi congelado antes do teste, e o teste rodou uma vez.

**A resposta, em uma frase:** os controles reduzem o risco de forma estatisticamente significativa, mas modesta,
quase toda pela validação, e a consistência pouco acrescenta, porque, com o contexto recuperado, os erros do modelo
deixam de variar entre amostras e passam a ser sistemáticos.

O caminho de uma pergunta, de cima a baixo: `ferramentas/fluxograma/fluxograma.html` (abre com dois cliques) ou, com
os números de verdade em cada caixa, o painel do administrador, parte 2.

## 2. Os números que você precisa saber

| O quê | Valor | Onde está |
|---|---|---|
| Fontes e unidades | 4 fontes → 112 unidades na silver → 110 publicadas + 2 na quarentena (curta, revogada) | 3.1, 3.2 |
| Gabarito | 106 perguntas: 78 com resposta na base e 28 sem; 32 na validação (as 20 do piloto e mais 12) e 74 no teste (54 com resposta na base e 20 sem), com a lista selada | 3.1, 3.4 |
| Limiar | τ = 0,4 (ao menos 2 das 5 amostras iguais à gulosa), calibrado na validação | 4.2 |
| Precisão, sem e com a base | 0,11 → 0,55 | 5 |
| Risco no teste | RAG 0,453 (24 erradas em 53) → artefato RAG+C+V 0,375 (15 em 40): Δ = 0,078 (IC 95%: 0,002 a 0,165; *p* unilateral = 0,023) | 4.2 |
| Custo | 7,4 pontos de revocação (IC 95%: 1,8 a 15,4) | 4.2 |
| De onde veio o efeito | validação: −0,067 sobre RAG+C (*p* = 0,038); consistência: −0,015 sobre RAG+V (*p* = 0,38) | 4.2 |
| Troca | 9 erradas barradas para 4 certas perdidas: 2,25 por certa | 4.3 |
| Poder da consistência | *G* = 0,05 no teste (−0,28 no piloto): quase o acaso | 4.1, 4.2, Figura 3 |
| Erros sistemáticos | 15 dos 24 erros de RAG repetiram-se em todas as amostras; *s* = 1 em 72% das certas e 69% das erradas | 4.3 |
| A busca não é o problema | a evidência estava nos 5 primeiros trechos em 98% das perguntas | 4.3 |
| Tipologia dos 24 erros | 14 com valor do trecho que responde a outra pergunta (passaram pela validação), 2 com sim e não invertidos, 8 barrados (V3: 4; V1: 3; V2: 1) | 4.3 |
| Custo de execução | 143 s por pergunta em média (57% lendo o contexto); a rodada completa: 602 chamadas em 3,4 h | 3.3, 4.2 |

Cada um desses números está refeito, à mão, no `estudo/EQUACOES.md`, e em Python, nos cadernos de `estudo/`.

**Fora do texto, mas bons para a banca** (cadernos `estudo/06` e `07`; `EQUACOES.md`, seções 6, 8 e 9):

- **Tamanho da amostra.** Para detectar 5 pontos de redução de risco com 80% de poder: 314 perguntas, pareadas; 1.991 em cada grupo sem pareamento; 532 para testar seis ideias de uma vez (Bonferroni). O teste do TCC, com 74, tinha 33% de poder para 5 pontos. Por isso o resultado é significativo, mas o limite inferior fica perto de zero.
- **Pesquisa operacional.** Na fronteira de Pareto, RAG+V faz quase o mesmo risco (0,390) que o artefato (0,375) em 86 s por pergunta, contra 134 s; no sistema, o artefato cai para 113 s porque as amostras só rodam depois da validação (396 chamadas em vez de 636 nas 106 perguntas). Numa fila M/M/1, o atendimento máximo é de 42 perguntas por hora (RAG+V) contra 27 (RAG+C+V). O τ não muda com o custo atribuído à resposta errada (de 1 a 10 abstenções).
- **O papel do valor (controle experimental, TDD).** Nos 20 erros do tipo "valor de outra pergunta" das 106, o controle barra 16 sem barrar nenhuma das 34 certas. Isso é desenvolvimento, nos dados já usados: medir de verdade pede um conjunto novo de perguntas, selado antes.

## 3. O que está pronto

- **O TCC 17 (29/10, o que vale agora):**
  - seis figuras (três de conceito: as buscas e a RRF, a qualidade de dados, e a gulosa com as amostras);
  - os Quadros 1 a 5, com o mercado na 2.6 e o ambiente na 3.3;
  - a Tabela 3 dos testes na 4.2;
  - IC, valor-*p*, decodificação gulosa e 17 termos definidos;
  - o tamanho da amostra (Equação 7);
  - (29/10, 18h30) o tempo de conexão local no Quadro 4 e a frase do Spark e dos eventos na seção 5.

  São 25 páginas, a última com 91%; 53 citações para 53 referências; 88 termos no glossário. Os arquivos: `tcc/TCC_17.pdf` e `tcc/TCC_17_com_glossario.docx` (o de entrega); o guia, no `tcc/LEIA-ME.md`; as escolhas, no `docs/22_PROPOSTA_TCC17.md`.
  - **No Google Docs**, para ler e comentar (enviado pelo Daniel em 29/10): [TCC_17_com_glossario](https://docs.google.com/document/d/1wtjNcU2O3Sk7b1L9IeKIq8Ls38qi3OOHIdxG_GxCZlE/edit). É uma cópia: a fonte continua sendo o `conteudo.txt`, e os comentários voltam para ele.
- **O texto (TCC 15) e a revisão de objetividade.** O TCC 15 foi impresso e entregue ao orientador e ao coorientador
  em 23/10 (commit `4a78c55`, no `main`, que não muda até a revisão deles voltar). Um professor apontou falta de
  objetividade já no resumo, e dois professores autorizaram **até 25 páginas** (o glossário fica depois das
  referências, fora delas). A revisão acontece no ramo **`tcc16-objetividade`** (o TCC 16 em 24/10, o TCC 17 em 29/10). Feito no
  ramo: o diagnóstico com números (resumo de 293 palavras e 12 números; média de 37 a 57 palavras por frase nas seções;
  meta: até 25 e no máximo 5 números no resumo), a tese de trabalho e a análise de forças e fraquezas (doc 18), o
  mercado conferido na fonte (doc 17) e as decisões abaixo. **Em 24/10, à noite, o texto inteiro foi revisado** (TCC 16, glossário com 87 termos). No lote 7 (24/10, 22h50) entraram duas figuras simples (grafo e fluxograma), duas tabelas e dois quadros, a letra de 12 pt em figuras e tabelas e os nomes "com/sem resposta na base": **23 páginas** de 25. A formatação do TCC 7 entrou no lote 8 (26/10).
- **As decisões de 23 e 24/10** (doc 18, seção 8; doc 19): foco na opção A (qualidade de dados aplicada na entrega);
  o "22%" da pergunta 736 confirmado no original e na lei que ela própria cita; o post da Cerebras lido no original
  (seis listas, uma de grafo; reranqueador; vizinhas); o grafo do Neo4j já existe em `ferramentas/neo4j`; o segundo
  conferente do gabarito será um LLM de outra família; o **estudo 2** aprovado; o **L1** feito; R1 e R2 depois do
  estudo 2; dbt fora do TCC.
- **O estudo 2** (`experimento2/`). Protocolo pré-registrado e aprovado em 24/10: ~120 perguntas novas (88 com
  resposta na base e 32 sem), escritas por um LLM de outra família (`llama3.1:8b`), conferidas por você no original e
  por um LLM de terceira família (`gemma2:9b`), comparando RAG+V com RAG+V+papel numa única rodada. Feito até 26/10:
  as **214 candidatas** (155 com resposta, 59 sem), depois de três desvios registrados na seção 9 do protocolo (a
  versão do Ollama; a geração retomável; o filtro do "sim ou não" e as perguntas sem resposta pedidas sem a lista de
  seções); o 2º conferente concordou em **69%** das candidatas e em **83%** do gabarito do estudo 1 (65 de 78); o
  **`avaliar2.py`** escrito, testado (decide igual ao estudo 1 nas 74 do teste) e congelado. Falta: a sua conferência,
  o selo, a rodada única, a avaliação e a 4.4.
- **O lakehouse local (L1)** (`ferramentas/lakehouse/`): as camadas como tabelas Delta, com SQL pelo DuckDB; a tabela de
  resultados (Tabela 2 do TCC 16) refeita em SQL e igual à oficial; 8 restrições de qualidade, todas cumpridas, entre elas o V2 escrito como
  integridade referencial, que acha exatamente a p068; *time travel*; Parquet para o Power BI.
- **R1 e R2** (26/10, testados sem rede): a recaptura diária das quatro fontes (`ferramentas/recaptura`: SHA-256,
  nova versão Delta, quarentena das unidades que mudaram e alerta de frescor) e a meta Selic do Banco Central numa
  tabela Delta, consultada por SQL sem LLM (`ferramentas/selic`). Falta a 1ª execução no notebook e você decidir se
  agenda a tarefa diária.
- **O experimento.** Congelado na tag `protocolo-congelado` (15/10, 23:15), e o teste rodou uma vez, depois dela. A
  pasta se chama `experimento` desde 22/10 (era `codigo-base`), com os mesmos bytes; o nível 0 do
  `testes/verificar.py` confere cada arquivo contra a tag.
- **As contas.** Os 7 cadernos de `estudo/` refazem os números do texto e param se algum divergir; o `estudo/EQUACOES.md` traz todas as equações e contas para fazer com lápis e papel, com exercícios e respostas.
- **As ferramentas.** A linhagem completa (`ferramentas/linhagem/linhagem.json`), o explorador no terminal, a conferência do gabarito, o grafo para o Neo4j com 16 consultas prontas, a medição da GPU, o fluxograma e o lakehouse.
- **A Lastrea em uso.** Cinco passos, um por pasta em `executar\` (desde 29/10; antes, um comando só): a API, o chat com login, as variantes no seletor e o painel do administrador em `/admin`. Observável e governada desde 23/10 (doc 15).
- **O repositório.** github.com/Martonidaz/Lastrea, privado, com cada pasta explicada no seu `LEIA-ME.md`, o mapa no `README.md` e o passo a passo no `COMO_EXECUTAR.md`.
- **Os slides da defesa.** 20 slides (versão 12, com notas do apresentador) e o roteiro da demonstração no doc 16. **Congelados até você pedir**: têm erros de digitação a corrigir e vão receber o título novo, as figuras novas, o estudo 2, o L1, o R1 e o R2.
- **O texto do TCC 16** (24/10, substituído pelo TCC 17 acima; `tcc/TCC_16_com_glossario.pdf`): **23 páginas** de 25, mais o glossário fora do limite; a formatação do TCC 7 (lote 8, 26/10: títulos com ponto, a seção 4 "Análise e discussão dos resultados", parágrafos sem recuo); R1 e R2 na 3.2 e na 5; letra de 12 pt em figuras e tabelas; Figura 1 (visão geral em grafo), Figura 2 (fluxograma de uma pergunta), Figura 3 (risco e cobertura); Tabelas 1 a 3 e Quadros 1 a 3; 52 citações para 52 referências.

## 4. O que falta, de quem e quando

| O quê | Quem | Quando | Como |
|---|---|---|---|
| Estudo 2: conferir as **214 candidatas** no original (~3,5 a 4 h, em sessões; todas, para o sorteio ser justo) e decidir as 13 divergências do estudo 1 | Daniel | até 01/11 | numa janela: `python ferramentas\estudo2\conferir_janela.py` e, para as 13 do estudo 1, `... --estudo1` (29/10; o critério de cada botão está no botão "Como conferir" e no `COMO_EXECUTAR.md`, seção 9) |
| Estudo 2: selar, rodar uma vez (~1 a 2 h de CPU), avaliar, escrever a 4.4 | Daniel no notebook + chat do Claude | 02 a 05/11 | `estudo2.py selar`, commit do selo, `avaliar2.py responder` e `avaliar` |
| Revisão de objetividade do texto: medir, propor frase a frase, você aprovar, aplicar | chat do Claude + Daniel | 25/10 a 05/11 | doc 18 e doc 14 (a fila) |
| A tese nas suas palavras (até 3 frases) | Daniel | antes de fechar o resumo | doc 18, seção 8.1 |
| R1 (recaptura diária das fontes) e R2 (a Selic numa tabela Delta, sem LLM) | ✅ código e testes (26/10); falta a 1ª execução no notebook e você decidir se agenda a tarefa diária | Daniel | `ferramentas/recaptura` e `ferramentas/selic` |
| Estudo 2: o `avaliar2.py` (passo 6) | ✅ escrito, testado (igual ao estudo 1 nas 74 do teste) e congelado (26/10) | — | `experimento2/avaliar2.py` |
| Avisar o orientador do estudo 2 e das 25 páginas | Daniel | esta semana | — |
| ✅ **Decidido e aplicado (29/10, 18h30):** uma nota no Quadro 4 sobre o tempo por pergunta. No Windows, cada chamada do experimento ao Ollama por `localhost` perdeu ~2 s tentando o IPv6 antes (4 s com a consulta do processador): ~10% do tempo do piloto e ~20% do teste. Os acertos e erros não mudam; só o tempo medido | — | — | `tcc/LEIA-ME.md`, registro de 29/10, 18h30: "143 s em média (57% leitura; 18% conexão local)" |
| ✅ **Decidido e feito (29/10):** o painel redesenhado no código atual (Python depois da defesa), o chat na rede local (`subir_chat.py --rede`) e a frase da seção 5 sobre Spark e eventos | — | — | doc 23; `sistema/LEIA-ME.md`, seção 3; `executar/4_chat/LEIA-ME.md` |
| **Decidir:** tirar o repositório do OneDrive (para `C:\dev\Lastrea`), de preferência antes da rodada do estudo 2 | Daniel | antes de 02/11 | doc 11, andamento de 29/10, 18h |
| A revisão do orientador e do coorientador (o TCC 15 impresso) | os orientadores | — | quando voltar, aplicada sobre o TCC 16 |
| Os slides: corrigir erros de digitação e palavras repetidas que o Daniel achou na versão 12, e o estudo 2 | Claude | **só quando o Daniel pedir**, depois de todas as pendências (24/10) | o artifact "Defesa da Lastrea" |
| Ensaiar a demonstração | Daniel | antes de 09/11 | doc 16 |
| Exportar o PDF pelo Word e conferir as 25 páginas | Daniel | antes de cada envio | `tcc/LEIA-ME.md`, seção 3 |
| A entrega da documentação | Daniel | feita em 06/11 (o TCC 24) | ✓ |
| Depois da entrega: L2 (Databricks Free Edition), dbt × Lakeflow, R3 (CVM e DOU), GPU e OAuth | — | depois de 17/11 | docs 19 e 18 |
| O ensino (Cypher, revisão socrática, projeto de estudo em Python) | chat do Claude | **por último**, com o TCC fechado e validado | pedido do Daniel em 23/10 |

## 5. Como revisar o texto

Leia o `tcc/TCC_17_com_glossario.pdf` (ou a cópia no Google Docs) com a ficha da banca ao lado; os critérios são relevância e atualidade do tema, coesão,
objetivos, revisão bibliográfica, metodologia, resultados e discussão, conclusões, normas e referências. Por seção, o
que conferir:

1. **Introdução (1, 1.1).** A pergunta de pesquisa, os objetivos e as hipóteses dizem a mesma coisa que a seção 5 responde?
2. **Referencial (2.1 a 2.6).** Cada conceito usado depois aparece aqui: alucinação, decodificação gulosa, RAG, busca híbrida, BM25, RRF, entropia semântica, *s*, qualidade de dados, risco, cobertura, *G*, IC e valor-*p*; e o mercado (2.6).
3. **Método (3.1 a 3.4).** Daria para repetir o experimento só com o texto? Os nomes das configurações (LLM, RAG, RAG+V, RAG+C, RAG+C+V) batem com o Quadro 5?
4. **Resultados (4.1, 4.2).** Os números do texto batem com as Tabelas 2 e 3 e com a seção 2 deste documento.
5. **Discussão (4.3) e conclusão (5).** Cada afirmação tem um número ou uma referência por trás?
6. **Referências.** Os nomes e anos batem com as citações (o `conferir_citacoes.py` já confere que nenhuma sobra).

**Como mandar as correções:** escreva "seção, frase atual → frase nova" (ou anote no PDF e mande). Eu aplico no
`tcc/fonte/conteudo.txt`, no ramo `tcc16-objetividade`, regenero e confiro as 25 páginas; o .docx nunca é editado à mão.

## 6. Roteiro de estudo para a defesa

Na ordem, do geral para o detalhe:

1. **O fluxograma:** explique o sistema de cima para baixo, em voz alta, sem olhar.
2. **`estudo/EQUACOES.md`, seção 0:** a caixa de ferramentas (somatório, logaritmo, indicadora, percentil, normal).
3. **`estudo/01` e `02`, com o `EQUACOES.md`, seções 1 e 2.1:** o problema, o LLM e a busca (BM25, densa, RRF).
4. **`estudo/03`, com a seção 2:** a consistência e a entropia semântica: por que *s* = 1 não quer dizer "certo".
5. **`estudo/04`, com a seção 7:** a engenharia de dados: camadas, quarentena, reconciliação, linhagem.
6. **`estudo/05`, com as seções 3, 4 e 5:** as métricas: risco, revocação, cobertura, AURC, *G*, *bootstrap* e permutação.
7. **`estudo/06`, com a seção 8:** o tamanho da amostra: por que 74 perguntas é pouco e quantas seriam o bastante.
8. **`estudo/07`, com as seções 6 e 9:** Pareto, filas, TDD, cálculo lambda e Turing: as respostas para "e se...".
9. **O glossário** (88 termos), para as definições curtas.
10. **O painel** (o passo 1, a API com `python executar\3_api\subir_api.py --reproducao` e o passo 5), com as perguntas boas para mostrar no passo a passo: p076, p104, p025, p041, p074 e p068 (`ferramentas/LEIA-ME.md`, seção 3).
11. **A demonstração** (`docs/16_ROTEIRO_DA_DEMONSTRACAO.md`) e **a Lastrea em uso** (`docs/15_...`, seção 2): as perguntas sobre dados pessoais, vigência das fontes e monitoramento.

## 7. Perguntas prováveis da banca

| Pergunta | Onde está a resposta |
|---|---|
| Por que um modelo de 3B, e na CPU? | 3.3: equipamento comum é o cenário do trabalho; a GPU de 2 GB comportaria só ~60% do modelo, a divisão CPU+GPU ganharia ~1,35× (Amdahl; `EQUACOES.md`, seção 6.2), e CPU e GPU dão resultados numéricos diferentes, o que invalidaria o τ calibrado |
| 74 perguntas bastam? | `estudo/06` e `EQUACOES.md`, seção 8: o efeito apareceu, mas o poder para 5 pontos era de 33%; um teste conclusivo pede ~314 perguntas |
| Então a consistência não serve? | 4.3: com contexto, os erros são sistemáticos, e a consistência é cega a eles. No teste, a única resposta que ela barrou sozinha (p074) caiu por formato: as amostras omitiram a unidade do prazo (doc 12, nota 10.1) |
| Por que não um LLM como juiz? | 4.3: decidir se um enunciado decorre de premissas é indecidível em geral (Church, 1936; Turing, 1937), e a alucinação não pode ser eliminada (Xu et al., 2024); por isso as respostas curtas, de conferência decidível |
| Como você garante que não mexeu no experimento depois de ver o teste? | a tag `protocolo-congelado` (15/10, antes do teste), o teste rodado uma vez e a conferência do nível 0 do `testes/verificar.py`, arquivo por arquivo |
| O gabarito tem um conferente só | a conferência humana é de uma pessoa (4.3), mas um segundo conferente automático, de outra família de modelo (`gemma2:9b`), já releu o gabarito do estudo 1: concordou em 65 de 78 (83%), e as 13 divergências voltam ao original. No estudo 2, ele releu as 155 candidatas com resposta na base e concordou em 107 (69%). Um segundo conferente humano usaria o `ferramentas/linhagem/conferir_gabarito.py` |
| E a contradição da Receita (perguntas 734 e 736)? | 4.3: um defeito de qualidade de dados que nenhum controle de fidelidade à fonte enxerga |
| O que muda em relação à base da Cerebras? | Introdução e doc 11, seção 3: a mesma ideia (buscas fundidas, resposta com citação) em escala de notebook, com os controles medidos contra um gabarito |
| Por que fundir as buscas pela posição (RRF), e não pela nota? | as notas da BM25 e do cosseno estão em escalas diferentes; a posição não depende da escala (`EQUACOES.md`, seção 1.3) |
| Por que o nome Lastrea? | de *lastrear*, dar lastro: toda resposta entregue tem lastro numa fonte citada; sem lastro, "Não encontrei" (3.2) |
| O que vem depois? | 5: conferir o papel do valor na frase da fonte (já há um protótipo testado, no chat como variante experimental), seguir remissões entre unidades, modelos maiores e um segundo conferente humano (o automático já rodou: 83% no gabarito do estudo 1) |
| A Lastrea é um *pipeline*? | pela DSR, o *pipeline* em cinco camadas é o método; a Lastrea é a instanciação dele, a base de conhecimento que ele constrói e serve (doc 14, item 3) |
| E os dados pessoais de quem pergunta? A base está atualizada? Como saber se o sistema está bem? | `docs/15_...`, seção 2: a retenção, exportar e apagar (LGPD), a vigência de cada fonte, as 10 verificações, os alertas e os limites de cada um |
| A interface foi avaliada? | `docs/15_...`, seção 1: as 10 heurísticas de Nielsen, com severidade; o limite de um avaliador só (~31% dos problemas, Nielsen e Landauer, 1993) e o teste com usuários proposto |
| Por que não pôr a base inteira no *prompt*? (~74 mil caracteres, abaixo dos 200 mil *tokens* da recomendação da Anthropic) | doc 17, seção 5: o contexto de 4.096 *tokens* na CPU; a leitura já é 57% dos 143 s |
| O LLM, num escopo tão limitado, não é um *chatbot* comum? | doc 18, seção 8.2: ele é uma etapa de extração do *pipeline*, e por isso a saída passa por controles |
| As fontes são estáticas? | doc 18, seções 8.3 e 8.7: retrato fixo no experimento por exigência de medição; na operação, a recaptura diária versionada (R1, `ferramentas/recaptura`): SHA-256, nova versão Delta e quarentena das unidades que mudaram |
| Por que não PostgreSQL? E o Databricks? | doc 19: o lakehouse separa formato aberto e motor; o Postgres serve à parte transacional |
