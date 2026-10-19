# 13 — Onde estamos

**Data:** 19/10/2026 · **Para que serve:** ler antes de revisar o TCC e de estudar para a defesa. Reúne, num lugar só, o
que está pronto, o que falta (e de quem), os números que você precisa saber e o roteiro de estudo. O histórico
completo e as decisões continuam no doc 11; as notas do texto, no doc 12.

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

O caminho de uma pergunta, de cima a baixo, está no fluxograma: `docs/fluxograma_lastrea.html` (também publicado
como página).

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

**Fora do texto, mas bons para a banca** (cadernos `estudo/06` e `07`):

- **Tamanho da amostra.** Para detectar 5 pontos de redução de risco com 80% de poder: 314 perguntas, pareadas; 1.991 em cada grupo sem pareamento; 532 para testar seis ideias de uma vez (Bonferroni). O teste do TCC, com 74, tinha 33% de poder para 5 pontos. Por isso o resultado é significativo, mas o limite inferior fica perto de zero.
- **Pesquisa operacional.** Na fronteira de Pareto, RAG+V faz quase o mesmo risco (0,390) que o artefato (0,375) em 86 s por pergunta, contra 134 s; na plataforma, o artefato cai para 113 s porque as amostras só rodam depois da validação. Numa fila M/M/1, o atendimento máximo é de 42 perguntas por hora (RAG+V) contra 27 (RAG+C+V). O τ não muda com o custo atribuído à resposta errada (de 1 a 10 abstenções).
- **O papel do valor (controle experimental, TDD).** Nos 20 erros do tipo "valor de outra pergunta" das 106, o controle barra 16 sem barrar nenhuma das 34 certas. Isso é desenvolvimento, nos dados já usados: medir de verdade pede um conjunto novo de perguntas, selado antes.

## 3. O que está pronto

- **O texto (TCC 14).** Revisão 3 (18/10), com a referência WANG et al. (2025) corrigida em 19/10 (os prenomes dos autores estavam errados). São 15 páginas, a última com 92%, e 43 citações para 43 referências. A versão com glossário tem 20 páginas e 75 termos. Os arquivos estão na raiz: `TCC_14_artigo_completo.pdf` e `TCC_14_com_glossario.pdf`.
- **O experimento.** Congelado na tag `protocolo-congelado` (15/10, 23:15), e o teste rodou uma vez, depois dela. Desde 19/10, o `verificar.py` confere, em toda rodada, cada arquivo do `codigo-base` contra a tag (nível 0).
- **As contas.** Os 7 cadernos de `estudo/` refazem os números do texto e param se algum divergir.
- **Os extras.** A linhagem completa (`extras/linhagem.json`), o explorador, o grafo para o Neo4j com 16 consultas prontas e a ferramenta de medição da GPU.
- **A Lastrea em uso.** O chat (Open WebUI) com login, a API, as três variantes no seletor, o painel do administrador em `/admin` (só leitura) e os testes. Já rodou de ponta a ponta no seu Windows, no modo reprodução.
- **O repositório.** github.com/Martonidaz/Lastrea, privado.
- **O fluxograma.** Do chat à resposta, com a engenharia de dados por trás.
- **Os slides da defesa (1ª versão).** 18 slides, com notas do apresentador e o tempo de cada um (cerca de 18 minutos; para 15, pule o 13 e o 17).

## 4. O que falta, de quem e quando

| O quê | Quem | Quando | Como |
|---|---|---|---|
| Corrigir o push do Faculdade e ligar a pasta TCC ao Lastrea | Daniel | agora | os comandos da conversa de 19/10 e o README, seção 8 |
| Revisar o texto | Daniel | esta semana | o roteiro da seção 5; as correções vêm para mim (nunca no .docx) |
| Perguntar ao orientador se o glossário conta nas 15 páginas (pendência 17) | Daniel | junto com o envio | se contar, o glossário vira material de apoio |
| Enviar ao orientador (18) | Daniel | o cronograma previa 09 a 15/11; estamos adiantados | — |
| Exportar o PDF pelo Word e conferir as 15 páginas | Daniel | antes de cada envio | `tcc14-fonte/LEIA-ME.md` |
| A apresentação (19 e 24): a parte oral pesa cerca de metade da nota | 1ª versão pronta (19/10); Daniel revisa e ensaia | antes da revisão com o orientador (09/11) | os slides "Defesa da Lastrea", com as notas do apresentador |
| Medir a GPU e carregar o grafo no Neo4j (16, opcional) | Claude Code no seu PC | se sobrar tempo | `CLAUDE.md`, itens 1 e 2 |
| A API com o Ollama de verdade e o login do Google e da Microsoft (21, opcional) | Daniel com o Claude Code | opcional | `plataforma/interface_usuario/LEIA-ME.md` |
| O resto do painel do administrador (22) e as ideias novas medidas num conjunto novo de ~314 perguntas (23) | depois da defesa | — | doc 11, "Andamento de 17/10 (noite)" |
| A entrega | Daniel | 30/11 | — |

O que **não** dá para fazer daqui: o que precisa do seu Windows (a GPU, o Neo4j Desktop, o Ollama ao vivo), das suas
contas (OAuth) ou do orientador.

## 5. Como revisar o texto

Leia o `TCC_14_artigo_completo.pdf` com a ficha da banca ao lado; os critérios são relevância e atualidade do tema,
coesão, objetivos, revisão bibliográfica, metodologia, resultados e discussão, conclusões, normas e referências.
Por seção, o que conferir:

1. **Introdução (1, 1.1).** A pergunta de pesquisa, os objetivos e as hipóteses dizem a mesma coisa que a seção 5 responde?
2. **Referencial (2.1 a 2.5).** Cada conceito usado depois aparece aqui: alucinação, RAG, busca híbrida, BM25, RRF, entropia semântica, *s*, qualidade de dados, risco, cobertura, *G*.
3. **Método (3.1 a 3.4).** Daria para repetir o experimento só com o texto? Os nomes das configurações (LLM, RAG, RAG+V, RAG+C, RAG+C+V) batem com a Tabela 1?
4. **Resultados (4.1, 4.2).** Os números do texto batem com a Tabela 1 e com a seção 2 deste documento.
5. **Discussão (4.3) e conclusão (5).** Cada afirmação tem um número ou uma referência por trás?
6. **Referências.** Os nomes e anos batem com as citações (o `conferir_citacoes.py` já confere que nenhuma sobra).

**Como mandar as correções:** escreva "seção, frase atual → frase nova" (ou anote no PDF e mande). Eu aplico no
`conteudo.txt`, regenero e confiro as 15 páginas; o .docx nunca é editado à mão.

## 6. Roteiro de estudo para a defesa

Na ordem, do geral para o detalhe:

1. **O fluxograma:** explique o sistema de cima para baixo, em voz alta, sem olhar.
2. **`estudo/01` e `02`:** o problema, o LLM e a busca (BM25, densa, RRF).
3. **`estudo/03`:** a consistência e a entropia semântica: por que *s* = 1 não quer dizer "certo".
4. **`estudo/04`:** a engenharia de dados: camadas, quarentena, linhagem.
5. **`estudo/05`:** as métricas: risco, revocação, cobertura, AURC, *G*, *bootstrap* e permutação.
6. **`estudo/06`:** o tamanho da amostra: por que 74 perguntas é pouco e quantas seriam o bastante.
7. **`estudo/07`:** Pareto, filas, TDD, cálculo lambda e Turing: as respostas para "e se...".
8. **O glossário** (75 termos), para as definições curtas.
9. **O explorador** (`extras`), com as perguntas boas para mostrar: p076, p025, p041, p074 e p068.

## 7. Perguntas prováveis da banca

| Pergunta | Onde está a resposta |
|---|---|
| Por que um modelo de 3B, e na CPU? | 3.3: equipamento comum é o cenário do trabalho; a GPU de 2 GB comportaria só ~60% do modelo, a divisão CPU+GPU ganharia ~1,4× (Amdahl), e CPU e GPU dão resultados numéricos diferentes, o que invalidaria o τ calibrado |
| 74 perguntas bastam? | `estudo/06`: o efeito apareceu, mas o poder para 5 pontos era de 33%; um teste conclusivo pede ~314 perguntas |
| Então a consistência não serve? | 4.3: com contexto, os erros são sistemáticos, e a consistência é cega a eles. No teste, a única resposta que ela barrou sozinha (p074) caiu por formato: as amostras omitiram a unidade do prazo (doc 12, nota 10.1) |
| Por que não um LLM como juiz? | 4.3: decidir se um enunciado decorre de premissas é indecidível em geral (Church, 1936; Turing, 1937), e a alucinação não pode ser eliminada (Xu et al., 2024); por isso as respostas curtas, de conferência decidível |
| Como você garante que não mexeu no experimento depois de ver o teste? | a tag `protocolo-congelado` (15/10, antes do teste), o teste rodado uma vez e a conferência do nível 0 do `verificar.py`, arquivo por arquivo |
| O gabarito tem um conferente só | é uma limitação declarada (4.3); um segundo conferente está nos trabalhos futuros |
| E a contradição da Receita (perguntas 734 e 736)? | 4.3: um defeito de qualidade de dados que nenhum controle de fidelidade à fonte enxerga |
| O que muda em relação à base da Cerebras? | Introdução e doc 11, seção 3: a mesma ideia (buscas fundidas, resposta com citação) em escala de notebook, com os controles medidos contra um gabarito |
| Por que fundir as buscas pela posição (RRF), e não pela nota? | as notas da BM25 e do cosseno estão em escalas diferentes; a posição não depende da escala |
| O que vem depois? | 5: conferir o papel do valor na frase da fonte (já há um protótipo testado), seguir remissões entre unidades, modelos maiores e um segundo conferente |
