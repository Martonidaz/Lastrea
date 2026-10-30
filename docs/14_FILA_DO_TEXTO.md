# 14 — A fila do texto: o que mudar no TCC depois da revisão do orientador

**Data:** 23/10/2026, atualizado em 24/10 · **Para que serve:** a lista de tudo o que muda no texto, com o motivo, o
custo e a prioridade. **Desde 24/10** a fila não espera mais a revisão dos orientadores: ela é aplicada no ramo
`tcc16-objetividade`, que virou o TCC 16 (24/10) e o TCC 17 (29/10: 25 páginas, o glossário fora delas; `tcc/LEIA-ME.md`). O `main` continua igual à versão
impressa, e as anotações dos orientadores, quando voltarem, entram aqui também. Nada é aplicado sem a sua aprovação,
frase a frase, no formato antes → depois.

## A versão entregue para revisão (23/10/2026)

| O quê | Valor |
|---|---|
| Versão | TCC 15, 15 páginas do título às referências (a última com 92% no LibreOffice) |
| Commit do repositório Lastrea | `4a78c55` ("TCC 15: o texto com o nome Lastrea, em 15 páginas") |
| SHA-256 do `tcc/TCC_15.pdf` | `40e60107f9beec7910a2630ffd4245b24d834fd0f4f7bd13193220d182333e28` |
| SHA-256 do `tcc/TCC_15.docx` | `10172fddd27f0f68764a6e6038651a5f85e675ef4135317ef651b5d28228c7f6` |
| SHA-256 do `tcc/fonte/conteudo.txt` | `b3c1dda7635b9fad7c973c6af573f009ef6cef15366f1e1b65540f684d0924ee` |

Para ver exatamente o que foi impresso: `git show 4a78c55:tcc/fonte/conteudo.txt`. Para conferir que um PDF é o
impresso: `Get-FileHash tcc\TCC_15.pdf` (PowerShell) tem de dar o hash acima.

## Como a fila funciona

- Cada item tem um número, a seção, a frase atual, a proposta, o motivo e o custo em linhas (as 15 páginas estão
  quase cheias: a última tem 92%, e um parágrafo que termina rente ao fim da linha ganha uma linha inteira com uma
  palavra a mais).
- **Prioridade:** A = corrige algo que a banca pode marcar como erro; B = melhora a leitura ou a argumentação; C =
  opcional, só se sobrar espaço.
- Quando a revisão voltar, as correções do orientador entram aqui também, e tudo é aplicado no
  `tcc/fonte/conteudo.txt` de uma vez, com o `medir.py` conferindo as 15 páginas.

## Os itens (revisão de 23/10, contra a ficha de avaliação da banca)

A ficha da banca avalia o texto em nove critérios (1.1 a 1.9: tema, coesão, objetivos, revisão bibliográfica,
metodologia, resultados e discussão, conclusões, normas e referências) e a apresentação em cinco (2.1 a 2.5).

| # | Critério | Seção | Frase atual | Proposta | Motivo | Custo | Prior. |
|---|---|---|---|---|---|---|---|
| 1 | 1.6 Resultados | Resumo e *Abstract* | "(IC 95% da diferença: 0,00 a 0,16)" / "(95% CI of the difference: 0.00 to 0.16)" | "(IC 95% da diferença: 0,002 a 0,165)" / "(95% CI of the difference: 0.002 to 0.165)" | arredondado para 0,00, o intervalo **parece incluir o zero**, e o leitor do resumo conclui que o efeito não é significativo, o contrário do que a 4.2 diz (o limite inferior é 0,002 > 0) | ~0 | **A** |
| 2 | 1.2 Coesão | 3.2 e 3.4 | 3.2: "V1 [...] (número sem 'R$' não vale como reais)"; 3.4: "a regra [...] pela qual um número sem 'R$' conta como reais no avaliador" | na 3.4, acrescentar o porquê: "...conta como reais no avaliador, para que o formato seja julgado só pelo controle" | as duas frases parecem se contradizer: o controle barra o que o avaliador aceita. A diferença é de propósito (o avaliador mede o valor; a V1, o formato), mas o texto não diz | +1 linha | **A** |
| 3a | 1.2 / 1.7 | Resumo | "desenvolveu-se a Lastrea, um *pipeline* em cinco camadas que divide" | "desenvolveu-se a Lastrea, base de conhecimento construída por um *pipeline* em cinco camadas que divide" | pela DSR (HEVNER et al., 2004), o *pipeline* é o **método**, e a Lastrea, a **instanciação** dele: a base de conhecimento que ele constrói e serve. O subtítulo ("Um *Pipeline* de Engenharia de Dados") continua, porque a contribuição de engenharia de dados é o método. **Decidido pelo Daniel em 22/10** | nenhum | **A** |
| 3b | idem | *Abstract* | "Lastrea, a five-layer pipeline, was developed." | "Lastrea, a knowledge base built by a five-layer pipeline, was developed." | o mesmo | nenhum | **A** |
| 3c | idem | 5 Considerações finais | "As contribuições são a Lastrea, um *pipeline* reprodutível em cinco camadas, que trata" | "As contribuições são o *pipeline* reprodutível em cinco camadas e a sua instanciação, a Lastrea, que trata" | o mesmo | nenhum | **A** |
| 4 | 1.7 Conclusões | 5 | (não há) | uma frase: "A Lastrea também foi posta em uso, com consulta por chat com login, painel do administrador e o registro de cada consulta, e um teste confirma que ela decide como o artefato avaliado." | na DSR (Peffers et al., 2007, a etapa de demonstração), pôr o artefato em uso é parte do resultado; hoje o texto não diz que ele existe fora do experimento | +2 linhas | B |
| 5 | 1.4 Revisão bibliográfica | 2.2 ou 2.5 | (não há) | citar a avaliação de RAG por atribuição: GAO, T. et al. *Enabling large language models to generate text with citations* (EMNLP, 2023) e/ou ES, S. et al. *RAGAS* (EACL, 2024), dizendo por que o TCC preferiu respostas curtas com gabarito a métricas por LLM | a banca pode perguntar por que não usar as métricas de RAG conhecidas; a resposta já está no TCC (juiz exato, sem LLM), mas sem a literatura que ela contrapõe | +2 a 3 linhas | C |
| 6 | 1.1 / 1.4 | 1 ou 3.1 | "em ambientes regulados, a procedência precisa ser rastreável" | ancorar o "regulado" numa norma: a LGPD (Lei nº 13.709/2018) para o registro das consultas, ou a regulação da CVM sobre intermediação | o texto fala de ambiente regulado sem citar uma regra | +1 linha | C |
| 7 | 1.6 | 4.3 | (não há) | se couber, a tipologia dos erros em números relativos: "14 dos 24 erros (58%)" | facilita a leitura; hoje só há os números absolutos | ~0 | C |

Os itens 3a, 3b e 3c foram medidos juntos numa cópia do texto em 22/10: continuam 15 páginas, a última com
92%. Antes de citar qualquer referência nova (itens 5 e 6), conferir autor, ano, título e páginas na fonte original, como
foi feito em 19/10 com a WANG et al.

## Os itens da revisão de objetividade (23 e 24/10; docs 17 e 18)

**Lote 8, aplicado em 26/10 (pedido do Daniel, com o TCC 7 anexado):** a formatação do TCC 7 (títulos com ponto, a seção 4 "ANÁLISE E DISCUSSÃO DOS RESULTADOS", palavras-chave separadas por ponto, parágrafos sem recuo) e o item 27 (R1 e R2 no texto). 23 páginas.

**Lote 7, aplicado em 24/10 (pedidos do Daniel às 21h57, 22h09 e 22h13):** os grupos de perguntas com nomes intuitivos ("com resposta na base" e "sem resposta na base", no lugar de "estrato A" e "estrato C"); a figura da arquitetura em duas, a visão geral em grafo (Figura 1) e o fluxograma de uma pergunta (Figura 2); Tabela 1 (gabarito), Quadro 1 (camadas), Quadro 2 (configurações) e Tabela 3 (tipologia dos erros); letra de 12 pt em figuras e tabelas. Regra que fica: figura ou tabela onde ela facilita a leitura da banca, sem trocar texto necessário por imagem. 23 páginas.

**Aplicado em 24/10:** 26 (o título: "Lastrea: Base de Conhecimento com Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de Linguagem").

**Aplicados no TCC 16 (lotes 4 a 6, 24/10):** 3c, 4, 7, 9 (Discussão e Considerações finais), 12, 17, 18 (Discussão), 19, 20, 22 e 25. **Faltam:** 6 (a norma para "ambiente regulado"), 10 nas seções já revisadas (feito), 23 e 24 (dependem do estudo 2) e 26 (título, com o orientador).

**Aplicados no TCC 16 (lotes 2 e 3, 24/10):** 2, 5, 9 no objetivo geral, 11, 13, 14, 15, 16 na 2.4 e 21.

**Aplicados no TCC 16 (lote 1, 24/10):** 1 (o IC saiu do Resumo), 3a e 3b, 8 (Resumo e *Abstract*), 9 na Introdução, 16 e 18 na Introdução (Reis e Housley; Magesh et al.). Decisões do lote: "precisão" na narrativa e "risco" (1 − precisão) só na hipótese e no teste; onde os dois aparecem juntos, três casas decimais.

Destino decidido pelo Daniel em 24/10: as pendências são sanadas antes da entrega quando possível. Por isso o item 6
acima (a norma para "ambiente regulado") passa a **entrar**, depois de conferida na fonte, e o item 5 também.

| # | Critério da banca | Seção | O quê | Motivo | Prior. |
|---|---|---|---|---|---|
| 8 | 1.2 / 1.6 | Resumo e *Abstract* | reescrever em 5 movimentos (problema, objetivo, método, resultado, conclusão), no máximo 5 números, 150 a 250 palavras (conferir a NBR 6028 e a regra da faculdade), até 25 palavras por frase em média | a crítica do professor; hoje: 293 palavras, 12 números, média de 36,6 palavras por frase | **A** |
| 9 | 1.2 / 1.3 | 1, 1.1, 4.3, 5 | a tese (doc 18, seção 8.1) com as mesmas palavras-chave no fim da introdução, no objetivo, no início da discussão e nas considerações finais | objetividade: um fio condutor | **A** |
| 10 | 1.2 | todas | quebrar as frases de mais de 40 palavras (hoje 43 no corpo) e os pontos e vírgulas encadeados; a 1ª frase de cada parágrafo diz o ponto | a medição de 24/10 (doc 18) | **A** |
| 11 | 1.5 | 3.1 | separar a data de captura (tempo de transação) da vigência (tempo de validade) | "salvas em 11 de outubro, data que fixa sua vigência" mistura os dois | **A** |
| 12 | 1.6 | 4.3 | o "22%": a 734 trata de aplicações em geral e a 736 de fundos de longo prazo; as duas citam a Lei 11.033, art. 1º, cujo inciso II fixa 20% de 181 a 360 dias. Chamar de defeito do sistema de origem | conferido no original (p. 335) e na lei em 23/10 | **A** |
| 13 | 1.5 | 3.2 | declarar o grão da Silver: uma linha é uma unidade (pergunta oficial, artigo ou seção), com chave estável `fonte:local[.parte]` | pilar 4 (modelagem) | B |
| 14 | 1.5 | 3.3 | nomear o achado de orquestração: a ordem das chamadas faz parte do experimento | pilar 10 | B |
| 15 | 1.5 | 3.2 | a saída do LLM é entrada não confiável numa fronteira de confiança | pilar 6 (segurança) | B |
| 16 | 1.4 | 2.4 ou 3.2 | uma frase: as cinco camadas cobrem o ciclo de vida de Reis e Housley (2022), e o trabalho se concentra na qualidade aplicada à entrega | os 11 pilares; referência nova (conferir cidade e ISBN) | B |
| 17 | 1.4 / 1.6 | 4.3 | quadro comparativo: Cerebras, Morgan Stanley, DoorDash, Uber e Lastrea (ingestão, transformação, busca, controle da resposta, o que publicam de qualidade) | a "versão pequena e fiel" passa de afirmada a mostrada; só a Lastrea publica risco medido | **A** |
| 18 | 1.4 / 1.6 | 1 e 4.3 | Magesh et al. (2025): ferramentas comerciais com citação alucinam de 17% a 33%; o erro dominante da Lastrea é o *misgrounded* deles | referência nova, conferida em 23/10 | **A** |
| 19 | 1.6 | 4.3 | a troca compensa sempre que a errada custar mais que 4/9 de uma abstenção indevida; por que a F1 (Δ = −0,010) não é o critério | mais forte que "se a errada custa mais" | B |
| 20 | 1.6 / 1.7 | 4.3 ou 5 | na operação, RAG+V é a configuração eficiente (mesmo risco, 86 s em vez de 134 s) | fronteira de Pareto, `estudo/EQUACOES.md`, 9.1 | B |
| 21 | 1.5 | 3.2 | uma oração: as camadas são tabelas Delta, consultáveis em SQL, e o V2 é integridade referencial (o L1) | doc 19 | B |
| 22 | 1.7 | 3.2 e 5 | o grafo: a unidade pode ser exportada como grafo (o Neo4j já carrega); nos trabalhos futuros, seguir remissões como travessia de grafo | pendência 6.2 do pedido de 23/10 | C |
| 23 | 1.6 | **4.4 nova** | o estudo 2: entregues certas e erradas, risco e revocação com IC, o teste de H2 e o efeito por regra | depende da rodada (início de novembro) | **A** |
| 24 | 1.5 | 3.1 | o 2º conferente (LLM de outra família, cego) nas 106 do estudo 1, com a concordância | substitui a limitação "um só conferente" por "um conferente humano e um LLM" | B |
| 25 | 1.7 | 5 | trabalhos futuros atualizados: R1 e R2 (se não ficarem prontos), R3, L2, o reranqueador pela velocidade, um segundo conferente humano | doc 18 | B |
| 27 | 1.6 | 3.2 e 5 | **✅ aplicado em 26/10 (lote 8):** uma oração na 3.2 sobre a recaptura diária (R1: as fontes são recapturadas todo dia, e a unidade que muda vai para a quarentena até nova conferência) e, na 5, R1 e R2 saem dos trabalhos futuros e entram como feitos; R3 fica como futuro | R1 e R2 prontos em 26/10 | B |
| 26 | 1.1 | título | 3 propostas mais curtas que nomeiem o foco; **mudar o título pede o aval do orientador** | pedido de 23/10 | C |

## Perguntas para levar ao orientador

1. ~~O glossário conta nas 15 páginas?~~ **Resolvido em 24/10:** o limite passou a 25 páginas, e o glossário fica
   depois das referências, fora delas.
2. **Apêndices contam?** Se não contarem, cabem num apêndice: a avaliação de usabilidade (Nielsen), a governança e a
   observabilidade (doc 15).
3. **O estudo 2 entra como a 4.4?** É um resultado novo, com protocolo pré-registrado e congelado em 24/10.
4. **O título pode mudar?** (item 26)
5. A frase do item 4 (a Lastrea em uso) entra no texto ou fica só na apresentação?

## O que já está pronto para a defesa e não muda o texto

O que foi feito no sistema depois da versão impressa (observabilidade, governança, usabilidade, o retorno dos
usuários) não muda nenhum número do TCC: o `testes/test_sistema.py` confere, nas 106 perguntas, que a Lastrea decide
igual ao experimento. Isso entra na apresentação e no painel da demonstração.
