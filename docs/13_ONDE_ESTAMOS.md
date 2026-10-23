# 13 — Onde estamos

**Data:** 23/10/2026 (a primeira versão é de 19/10) · **Entrega da documentação:** até 17/11/2026 · **Para que
serve:** ler antes de revisar o TCC e de estudar para a defesa. Reúne, num lugar só, o que está pronto, o que falta (e
de quem), os números que você precisa saber e o roteiro de estudo. O histórico completo e as decisões continuam no
doc 11; as notas do texto, no doc 12; o mapa do repositório, no `README.md` da raiz.

---

## 1. O TCC em um parágrafo

**Mitigação de Alucinações como Controle de Qualidade em uma Base de Conhecimento Consultada por Modelo de
Linguagem.** Uma corretora (fictícia) precisa responder a regras de negócio espalhadas em fontes públicas: a Receita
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
| Gabarito | 106 perguntas: 78 do estrato A (com resposta na base) e 28 do C (sem); 32 na validação (as 20 do piloto e mais 12) e 74 no teste (54 do A, 20 do C), com a lista selada | 3.1, 3.4 |
| Limiar | τ = 0,4 (ao menos 2 das 5 amostras iguais à gulosa), calibrado na validação | 4.2 |
| Precisão, sem e com a base | 0,11 → 0,55 | 5 |
| Risco no teste | RAG 0,453 (24 erradas em 53) → artefato RAG+C+V 0,375 (15 em 40): Δ = 0,078 (IC 95%: 0,002 a 0,165; *p* unilateral = 0,023) | 4.2 |
| Custo | 7,4 pontos de revocação (IC 95%: 1,8 a 15,4) | 4.2 |
| De onde veio o efeito | validação: −0,067 sobre RAG+C (*p* = 0,038); consistência: −0,015 sobre RAG+V (*p* = 0,38) | 4.2 |
| Troca | 9 erradas barradas para 4 certas perdidas: 2,25 por certa | 4.3 |
| Poder da consistência | *G* = 0,05 no teste (−0,28 no piloto): quase o acaso | 4.1, 4.2, Figura 2 |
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

- **O texto (TCC 15), parado em revisão.** Impresso e entregue ao orientador e ao coorientador em 23/10 (commit `4a78c55`). Enquanto revisam, nada muda no texto: o que for achado entra na fila do `docs/14_FILA_DO_TEXTO.md` (com a troca do termo: "a Lastrea, base de conhecimento construída por um *pipeline* em cinco camadas") e é aplicado de uma vez, junto com as correções deles. O TCC 15 é o TCC 14 com o nome Lastrea (22/10): no resumo, no *abstract*, na introdução, na 3.2, na legenda da Figura 1 e nas considerações finais; o título não muda. São 15 páginas, a última com 92%, e 43 citações para 43 referências. A versão com glossário tem 20 páginas e 75 termos. Os arquivos estão em `tcc/`: `TCC_15.pdf`, `TCC_15.docx` e `TCC_15_com_glossario.*`; o que mudou, em `tcc/LEIA-ME.md`.
- **O experimento.** Congelado na tag `protocolo-congelado` (15/10, 23:15), e o teste rodou uma vez, depois dela. A pasta se chama `experimento` desde 22/10 (era `codigo-base`), com os mesmos bytes; o nível 0 do `testes/verificar.py` confere cada arquivo contra a tag.
- **As contas.** Os 7 cadernos de `estudo/` refazem os números do texto e param se algum divergir; o `estudo/EQUACOES.md` traz todas as equações e contas para fazer com lápis e papel, com exercícios e respostas.
- **As ferramentas.** A linhagem completa (`ferramentas/linhagem/linhagem.json`), o explorador no terminal, a conferência do gabarito, o grafo para o Neo4j com 16 consultas prontas, a medição da GPU e o fluxograma.
- **A Lastrea em uso.** Um comando sobe tudo (`python -m sistema.iniciar`): a API, o chat (Open WebUI) com login, o escopo e quatro exemplos na tela vazia e as quatro variantes no seletor (a quarta, a do papel do valor, experimental), e o painel do administrador em `/admin`, que junta o sistema agora (o que está de pé, o fluxo de cada pergunta com os números, as consultas ao vivo, os usuários) com a base e o experimento (o explorador e a linhagem). O "esqueci a senha": a senha provisória pelo painel e o `python -m sistema.acesso.senha` para o administrador. Rodou de ponta a ponta no Windows em 18/10 (antes da reorganização) e de ponta a ponta, na estrutura nova, na nuvem, com um Open WebUI 0.12.3 de verdade.
- **Observável e governada (23/10).** Os alertas, o tempo de cada etapa, um log sem dados pessoais e `/metrics`; a política de dados num arquivo, a ficha das fontes com a vigência, 9 verificações de dados por camada, exportar e apagar os dados de uma pessoa (LGPD), a retenção e a trilha de auditoria; os 👍/👎 do chat ligados à consulta. A avaliação pelas 10 heurísticas de Nielsen e o resumo para a defesa estão no `docs/15_USABILIDADE_GOVERNANCA_OBSERVABILIDADE.md`; o detalhe técnico, no `sistema/LEIA-ME.md`, seção 7.
- **O repositório.** github.com/Martonidaz/Lastrea, privado, com cada pasta explicada no seu `LEIA-ME.md`, o mapa no `README.md` e o passo a passo no `COMO_EXECUTAR.md`.
- **Os slides da defesa.** 18 slides, com notas do apresentador e o tempo de cada um (cerca de 18 minutos; para 15, pule o 13 e o 17). Em 23/10, o 4 passou a dizer que a Lastrea é a base que o *pipeline* constrói, e o 17 descreve a demonstração nova, com o roteiro completo no `docs/16_ROTEIRO_DA_DEMONSTRACAO.md` (as respostas conferidas no modo reprodução).

## 4. O que falta, de quem e quando

| O quê | Quem | Quando | Como |
|---|---|---|---|
| Puxar a estrutura nova na pasta oficial e rodar a Lastrea no Windows | Daniel | agora | os comandos da conversa de 22/10; depois, `COMO_EXECUTAR.md` |
| Corrigir o push do Faculdade, se ainda não fez | Daniel | quando puder | o script `corrigir_git_1_faculdade.ps1`, que você já recebeu (o script 2 não é mais preciso: a pasta oficial já é o Lastrea) |
| A revisão do orientador e do coorientador (o TCC 15 impresso, 23/10) | os orientadores | — | quando voltar: as correções mais a fila do `docs/14_FILA_DO_TEXTO.md`, aplicadas de uma vez |
| Levar as perguntas ao orientador: o glossário conta nas 15 páginas? apêndices contam? a frase da Lastrea em uso entra? | Daniel | na conversa da revisão | `docs/14_FILA_DO_TEXTO.md`, "Perguntas para levar ao orientador" |
| Ensaiar a demonstração | Daniel | antes de 09/11 | `docs/16_ROTEIRO_DA_DEMONSTRACAO.md` (5 min; a versão curta, 2 min) |
| O teste de usabilidade com 3 a 5 colegas e o SUS (opcional; dá um número para a banca) | Daniel | antes da defesa, se der | `docs/15_...`, seção 3 (o roteiro, as 10 frases e a conta) |
| Exportar o PDF pelo Word e conferir as 15 páginas | Daniel | antes de cada envio | `tcc/LEIA-ME.md`, seção 3 |
| A apresentação (19 e 24): a parte oral pesa cerca de metade da nota | 1ª versão pronta (19/10); Daniel revisa e ensaia | antes da revisão com o orientador (09/11) | os slides "Defesa da Lastrea", com as notas do apresentador; o painel para a demonstração |
| Medir a GPU e carregar o grafo no Neo4j (16, opcional) | Claude Code no seu PC | se sobrar tempo | `CLAUDE.md`, itens 2 e 3 |
| O login do Google e da Microsoft no chat (21, opcional) | Daniel com o Claude Code | opcional | `sistema/chat/LEIA-ME.md` |
| O grafo e o login externo no painel (22) e as ideias novas medidas num conjunto novo de ~314 perguntas (23) | depois da defesa | — | `sistema/LEIA-ME.md`, seção 6; doc 11, "Andamento de 17/10 (noite)" |
| A entrega da documentação | Daniel | até 17/11 | — |

O que **não** dá para fazer daqui: o que precisa do seu Windows (a GPU, o Neo4j Desktop, o Ollama ao vivo), das suas
contas (OAuth) ou do orientador.

## 5. Como revisar o texto

Leia o `tcc/TCC_15.pdf` com a ficha da banca ao lado; os critérios são relevância e atualidade do tema, coesão,
objetivos, revisão bibliográfica, metodologia, resultados e discussão, conclusões, normas e referências. Por seção, o
que conferir:

1. **Introdução (1, 1.1).** A pergunta de pesquisa, os objetivos e as hipóteses dizem a mesma coisa que a seção 5 responde?
2. **Referencial (2.1 a 2.5).** Cada conceito usado depois aparece aqui: alucinação, RAG, busca híbrida, BM25, RRF, entropia semântica, *s*, qualidade de dados, risco, cobertura, *G*.
3. **Método (3.1 a 3.4).** Daria para repetir o experimento só com o texto? Os nomes das configurações (LLM, RAG, RAG+V, RAG+C, RAG+C+V) batem com a Tabela 1?
4. **Resultados (4.1, 4.2).** Os números do texto batem com a Tabela 1 e com a seção 2 deste documento.
5. **Discussão (4.3) e conclusão (5).** Cada afirmação tem um número ou uma referência por trás?
6. **Referências.** Os nomes e anos batem com as citações (o `conferir_citacoes.py` já confere que nenhuma sobra).

**Como mandar as correções:** escreva "seção, frase atual → frase nova" (ou anote no PDF e mande). Eu aplico no
`tcc/fonte/conteudo.txt`, regenero e confiro as 15 páginas; o .docx nunca é editado à mão.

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
9. **O glossário** (75 termos), para as definições curtas.
10. **O painel** (`python -m sistema.iniciar --reproducao --sem-chat`), com as perguntas boas para mostrar no passo a passo: p076, p104, p025, p041, p074 e p068 (`ferramentas/LEIA-ME.md`, seção 3).
11. **A demonstração** (`docs/16_ROTEIRO_DA_DEMONSTRACAO.md`) e **a Lastrea em uso** (`docs/15_...`, seção 2): as perguntas sobre dados pessoais, vigência das fontes e monitoramento.

## 7. Perguntas prováveis da banca

| Pergunta | Onde está a resposta |
|---|---|
| Por que um modelo de 3B, e na CPU? | 3.3: equipamento comum é o cenário do trabalho; a GPU de 2 GB comportaria só ~60% do modelo, a divisão CPU+GPU ganharia ~1,35× (Amdahl; `EQUACOES.md`, seção 6.2), e CPU e GPU dão resultados numéricos diferentes, o que invalidaria o τ calibrado |
| 74 perguntas bastam? | `estudo/06` e `EQUACOES.md`, seção 8: o efeito apareceu, mas o poder para 5 pontos era de 33%; um teste conclusivo pede ~314 perguntas |
| Então a consistência não serve? | 4.3: com contexto, os erros são sistemáticos, e a consistência é cega a eles. No teste, a única resposta que ela barrou sozinha (p074) caiu por formato: as amostras omitiram a unidade do prazo (doc 12, nota 10.1) |
| Por que não um LLM como juiz? | 4.3: decidir se um enunciado decorre de premissas é indecidível em geral (Church, 1936; Turing, 1937), e a alucinação não pode ser eliminada (Xu et al., 2024); por isso as respostas curtas, de conferência decidível |
| Como você garante que não mexeu no experimento depois de ver o teste? | a tag `protocolo-congelado` (15/10, antes do teste), o teste rodado uma vez e a conferência do nível 0 do `testes/verificar.py`, arquivo por arquivo |
| O gabarito tem um conferente só | é uma limitação declarada (4.3); um segundo conferente está nos trabalhos futuros, e a ferramenta para ele já existe (`ferramentas/linhagem/conferir_gabarito.py`) |
| E a contradição da Receita (perguntas 734 e 736)? | 4.3: um defeito de qualidade de dados que nenhum controle de fidelidade à fonte enxerga |
| O que muda em relação à base da Cerebras? | Introdução e doc 11, seção 3: a mesma ideia (buscas fundidas, resposta com citação) em escala de notebook, com os controles medidos contra um gabarito |
| Por que fundir as buscas pela posição (RRF), e não pela nota? | as notas da BM25 e do cosseno estão em escalas diferentes; a posição não depende da escala (`EQUACOES.md`, seção 1.3) |
| Por que o nome Lastrea? | de *lastrear*, dar lastro: toda resposta entregue tem lastro numa fonte citada; sem lastro, "Não encontrei" (3.2) |
| O que vem depois? | 5: conferir o papel do valor na frase da fonte (já há um protótipo testado, no chat como variante experimental), seguir remissões entre unidades, modelos maiores e um segundo conferente |
| A Lastrea é um *pipeline*? | pela DSR, o *pipeline* em cinco camadas é o método; a Lastrea é a instanciação dele, a base de conhecimento que ele constrói e serve (doc 14, item 3) |
| E os dados pessoais de quem pergunta? A base está atualizada? Como saber se o sistema está bem? | `docs/15_...`, seção 2: a retenção, exportar e apagar (LGPD), a vigência de cada fonte, as 9 verificações, os alertas e os limites de cada um |
| A interface foi avaliada? | `docs/15_...`, seção 1: as 10 heurísticas de Nielsen, com severidade; o limite de um avaliador só (~31% dos problemas, Nielsen e Landauer, 1993) e o teste com usuários proposto |
