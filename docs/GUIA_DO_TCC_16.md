# Guia do TCC 16

**26/10/2026 · para o Daniel revisar tudo antes da próxima etapa.** Substitui o "Guia do TCC" de 13/10, que fica
nesta pasta como retrato daquele dia. Os detalhes estão nos documentos citados; aqui está o essencial, em ordem.
O mapa curto (onde o TCC e o código começam e terminam) é o `COMECE_AQUI.md`, na raiz; a subida da Lastrea, desde
29/10, são os cinco passos de `executar\`.

---

## 1. Onde você está agora

- **Feito:** o experimento do estudo 1 (congelado em 15/10 e testado uma vez); o texto revisado (TCC 16, 23 páginas de
  25, na formatação do TCC 7); a Lastrea em uso (chat, API e painel); o lakehouse local (L1); a recaptura diária das fontes (R1); a Selic sem
  LLM (R2); no estudo 2, as 214 perguntas candidatas, o 2º conferente e o avaliador congelado.
- **Agora:** a sua conferência das 214 candidatas do estudo 2 (~3,5 a 4 h, em sessões), até 01/11.
- **Depois:** o selo, a rodada única do estudo 2, a seção 4.4 do texto, os slides (quando você pedir) e a entrega
  até 17/11.

## 2. O TCC em uma página

**Título:** *Lastrea: Base de Conhecimento com Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de
Linguagem.*

**O problema.** Uma corretora precisa responder a regras de negócio com exatidão e com fonte. Um LLM prevê a palavra
mais provável e, por isso, às vezes afirma o que a fonte não diz: alucina. A alucinação não pode ser eliminada, mas
pode ser barrada antes de chegar ao usuário.

**A tese.** A alucinação é um defeito de **exatidão**, uma dimensão da qualidade de dados. Então a resposta do modelo
pode ser tratada como um **registro** e controlada como a engenharia de dados controla um dado: validada antes da
entrega. O que não passa vira "Não encontrei".

**O artefato (Design Science Research).** A **Lastrea** (de *lastrear*: toda resposta entregue tem lastro numa fonte
citada) é uma base de conhecimento de quatro fontes públicas (Receita Federal, FGC, Tesouro Direto e B3), construída
em cinco camadas e consultada por um LLM pequeno (Qwen2.5-3B), só na CPU de um notebook.

**Os controles.**

| Controle | O que confere | Tipo |
|---|---|---|
| V1, formato | o valor é do tipo pedido (percentual, prazo, R$…) | regra sobre o dado |
| V2, integridade referencial | o trecho citado existe entre os que o modelo leu | regra sobre o dado |
| V3, ancoragem | o valor está no trecho citado | regra sobre o dado |
| C, consistência | ao menos 2 de 5 amostras repetem o valor (*s* ≥ τ = 0,4) | sinal do próprio modelo |

**O resultado (estudo 1, 74 perguntas de teste).** A base elevou a precisão do modelo de **0,11 para 0,55**; os
controles, para **0,63**, ao custo de **7 pontos de revocação**. O ganho é estatisticamente significativo, mas modesto
(Δ = 0,078; IC 95%: 0,002 a 0,165; *p* = 0,023), e veio quase todo da **validação**. A consistência não separou
acertos de erros (*G* = 0,05): com o contexto recuperado, o erro dominante é **ler errado um trecho certo**, e esse
erro se repete em todas as amostras.

**O estudo 2 (em andamento).** 14 dos 24 erros foram de um tipo só: o valor está no trecho, mas responde a **outra
pergunta** ("a partir de que horas?" respondida com o fim do intervalo). Um terceiro controle, o **papel do valor**
(regras R1 a R3), foi escrito para esse erro. Como as regras foram escritas olhando os erros, o efeito medido nas 106
perguntas é otimista; o estudo 2 mede o efeito num conjunto **novo**, com o controle congelado antes.

## 3. A arquitetura

**Figura 1 — a visão geral, como grafo.** Em cima, a construção da base; no meio, a resposta a uma pergunta; embaixo,
o laboratório que mediu tudo e devolveu à base um único valor, o τ.

![Figura 1](../tcc/fonte/fig/fig1.png)

| Camada | Etapa do ciclo de vida (Reis e Housley, 2022) | O que faz | Controle de qualidade |
|---|---|---|---|
| Landing | ingestão | guarda os arquivos como foram salvos | SHA-256 de cada arquivo |
| Bronze | armazenamento | manifesto, texto bruto, toda busca e resposta do LLM (só acrescenta) | a resposta do modelo é dado não confiável |
| Silver | transformação | 112 unidades de esquema único (chave `fonte:local`) | esquema único e chave estável |
| Gold | transformação | publica 110, retém 2 em quarentena, indexa | quarentena e reconciliação (112 = 110 + 2) |
| Serving | disponibilização | busca híbrida (BM25 + bge-m3, RRF) | na resposta: V1 a V3 e C |

## 4. Uma pergunta do começo ao fim

**Figura 2 — o fluxograma de uma pergunta.** Três decisões em sequência; qualquer "não" leva ao mesmo "Não
encontrei", e o motivo fica no registro.

![Figura 2](../tcc/fonte/fig/fig2.png)

1. **A busca.** A pergunta vai a duas buscas: por palavras (BM25) e por sentido (vetores do bge-m3). As duas listas
   são fundidas pela **posição** (RRF, *k* = 60), porque as notas delas estão em escalas diferentes.
2. **O contexto.** As 5 unidades mais bem posicionadas e as vizinhas da mesma seção, até 6.000 caracteres, rotuladas
   T1, T2…
3. **A resposta gulosa.** O modelo responde com temperatura 0 num formato JSON fixo: o estado (responde ou não
   consta), o valor curto e o rótulo do trecho citado.
4. **Os controles.** V1 a V3 sobre a resposta; C sobre 5 amostras com temperatura 0,7.
5. **A entrega.** Só se tudo aprovou: o valor com a citação. Senão, "Não encontrei".

## 5. Os resultados do estudo 1, numa tabela

Teste, 74 perguntas (54 com resposta na base e 20 sem), τ = 0,4. Risco = erradas ÷ entregues = 1 − precisão.

| Configuração | O que usa | Entregues | Precisão | Risco | Revocação |
|---|---|---|---|---|---|
| LLM | o modelo sozinho | 28 | 0,107 | 0,893 | 0,056 |
| RAG | a base, sem controle | 53 | 0,547 | 0,453 | 0,537 |
| RAG+V | a base e a validação | 41 | 0,610 | 0,390 | 0,463 |
| RAG+C | a base e a consistência | 52 | 0,558 | 0,442 | 0,537 |
| **RAG+C+V** | **o artefato** | **40** | **0,625** | **0,375** | **0,463** |

**Como ler:** a base sozinha já é o maior salto (0,11 → 0,55); a validação faz quase todo o resto; a consistência
quase não muda nada. Na operação, RAG+V é a configuração eficiente: risco próximo ao do artefato (0,390 contra 0,375)
em 86 s por pergunta, contra 134 s. A troca vale sempre que uma resposta errada custar mais que 4/9 de uma abstenção
indevida, o que, numa corretora, é o caso.

## 6. O estudo 2, passo a passo

Protocolo pré-registrado em 24/10 (`experimento2/PROTOCOLO.md`). Pergunta: **o controle do papel do valor reduz o
risco num conjunto novo?** (H2: risco(RAG+V+P) < risco(RAG+V)).

| Passo | Situação |
|---|---|
| 1–2. Aprovar e congelar o protocolo | ✅ 24/10 |
| 3. Gerar as candidatas (`llama3.1:8b`, outra família) | ✅ 26/10: 214 depois das paráfrases (155 com resposta na base, 59 sem) |
| 4. 2º conferente (`gemma2:9b`, cego ao gabarito) | ✅ 69% de concordância nas candidatas; 83% no gabarito do estudo 1 (65 de 78) |
| 4. A sua conferência, no original | **agora** (até 01/11) |
| 5. Selar (88 com resposta + 32 sem, SHA-256 no Git) | depois da conferência |
| 6. O avaliador (`avaliar2.py`) | ✅ congelado; decide igual ao estudo 1 nas 74 perguntas do teste |
| 7. A rodada única (~1 a 2 h, só CPU) | 02 a 05/11 |
| 8. Avaliar e escrever a 4.4 | 02 a 05/11 |

**Três desvios, registrados na seção 9 do protocolo, antes de qualquer conferência:** (1) o Ollama do notebook é a
versão 0.40.6, e não a 0.40.3 do estudo 1; (2) a 1ª geração caiu e o gerador ficou retomável, com limite de tamanho
nas respostas; (3) a pergunta de sim ou não não pode começar por palavra interrogativa, e as perguntas sem resposta
na base são pedidas sem mostrar a base ao gerador. **Se H2 não for rejeitada, o resultado entra do mesmo jeito.**

**Como conferir:** os critérios e os motivos curtos estão no `COMO_EXECUTAR.md`, seção 9.

## 7. A engenharia de dados ao redor

| O quê | O que é | Onde |
|---|---|---|
| **L1, o lakehouse local** | as camadas como tabelas Delta (formato aberto), SQL pelo DuckDB; a Tabela 2 refeita em SQL e igual à oficial; 8 restrições de qualidade, entre elas a V2 como integridade referencial; *time travel*; Parquet para o Power BI | `ferramentas/lakehouse` |
| **R1, a recaptura diária** | baixa as 4 fontes, compara o SHA-256, refaz a fonte que mudou com os mesmos extratores e põe em quarentena as unidades alteradas até nova conferência; alerta de frescor | `ferramentas/recaptura` |
| **R2, a Selic sem LLM** | a meta Selic (Banco Central, SGS 432) numa tabela Delta, incremental, respondida por SQL com a citação da série e da data | `ferramentas/selic` |
| **A Lastrea em uso** | chat com login, API, painel do administrador, registro de cada consulta; um teste prova que ela decide igual ao experimento nas 106 perguntas | `sistema/` |

**A ideia que une tudo:** onde dá para não depender do modelo, não se depende (a Selic vem de uma tabela); onde o
modelo é necessário (ler uma regra em texto), a saída dele passa por controles de qualidade antes de chegar ao
usuário.

## 8. O que mudou do TCC 15 (impresso em 23/10) para o TCC 16

| Lote (24/10) | O que mudou |
|---|---|
| 1 | Resumo e *Abstract* reescritos (293 → 206 palavras; 12 → 5 números); Introdução num só fio |
| 2 e 3 | 1.1 e seções 2 e 3 em frases curtas; o ciclo de vida de Reis e Housley; precisão ↔ exatidão, revocação ↔ completude; RAGAS e ALCE; captura × vigência; fronteira de confiança |
| 4 a 6 | Resultados, Discussão e Considerações finais; o ponto de equilíbrio (4/9); o erro *misgrounded* (58%); o Quadro de mercado (Cerebras, Morgan Stanley, DoorDash, Uber) |
| Glossário | 87 termos, fora das 25 páginas |
| Título | "Lastrea: Base de Conhecimento com Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de Linguagem" |
| 8 (26/10) | a formatação do TCC 7: "1. INTRODUÇÃO" com ponto, a seção 4 "ANÁLISE E DISCUSSÃO DOS RESULTADOS", palavras-chave separadas por ponto, parágrafos sem recuo; R1 e R2 na 3.2 e na 5 (uma referência nova: Banco Central, série 432) |
| 7 | "com/sem resposta na base" no lugar de "estrato A/C"; Figuras 1 (grafo) e 2 (fluxograma); Figura 3 (risco e cobertura); Tabelas 1 (gabarito) e 3 (tipologia dos erros); Quadros 1 (camadas) e 2 (configurações); letra de 12 pt em figuras e tabelas |

Medição de objetividade: de 37 a 57 palavras por frase nas seções (TCC 15) para 16,7 a 21,3 (TCC 16).

## 9. Como revisar (antes da próxima etapa)

Leia o `tcc/TCC_16_com_glossario.pdf` com a ficha da banca ao lado. Por seção:

1. **Introdução (1, 1.1):** a pergunta, os objetivos e as hipóteses dizem o mesmo que a seção 5 responde?
2. **Referencial (2):** cada conceito usado depois aparece aqui?
3. **Método (3):** (a 3.2 agora termina com a recaptura diária e a Selic por SQL) daria para repetir o experimento só com o texto? As configurações batem com o Quadro 2?
4. **Análise e discussão dos resultados (4.1, 4.2):** os números batem com a Tabela 2 e com a seção 5 deste guia?
5. **Discussão (4.3) e conclusão (5):** cada afirmação tem um número ou uma referência por trás?
6. **Figuras e tabelas:** dá para entender cada uma sem ler o texto?

**Como mandar as correções:** "seção, frase atual → frase nova", ou o PDF anotado. Nada é aplicado sem a sua
aprovação; o `.docx` nunca é editado à mão. **Antes de entregar:** exporte o PDF pelo Word e confira as 25 páginas.

**Decisões que esperam você:**
- se **agenda** a tarefa diária do R1 e do R2 no Windows.

## 10. O cronograma até 17/11

| Quando | O quê | Quem |
|---|---|---|
| até 01/11 | conferir as 214 candidatas e as 13 divergências do estudo 1 | Daniel |
| 02 a 05/11 | selar, a rodada única, avaliar; a 4.4, o H2 na 1.1, as limitações e os trabalhos futuros | Daniel no notebook + Claude |
| 05 a 08/11 | o texto final (itens pendentes da fila) | Claude propõe, Daniel aprova |
| quando você pedir | os slides (correções, título, figuras, estudo 2, L1, R1 e R2) | Claude |
| até 15/11 | revisar tudo, exportar pelo Word, ensaiar a defesa e a demonstração | Daniel |
| **17/11** | **a entrega** | Daniel |
| depois | o ensino (Cypher, revisão socrática, projeto de estudo em Python); L2, R3 | Claude e Daniel |

## 11. Onde está cada coisa

| Procura | Onde |
|---|---|
| O texto e o documento de entrega | `tcc/TCC_16_com_glossario.pdf` e `.docx` (fonte: `tcc/fonte/conteudo.txt`) |
| O que está pronto e o que falta | `docs/13_ONDE_ESTAMOS.md` |
| O diário e as decisões | `docs/11_PIVO_BASE_DE_CONHECIMENTO.md` |
| A fila do texto | `docs/14_FILA_DO_TEXTO.md` |
| A tese, as forças e as fraquezas | `docs/18_PROBLEMA_FORCAS_E_FRAQUEZAS.md` |
| Os comandos | `COMO_EXECUTAR.md` |
| O estudo 2 | `experimento2/PROTOCOLO.md` |
| As contas à mão, para a defesa | `estudo/EQUACOES.md` e os cadernos de `estudo/` |
| O mapa do repositório | `README.md` |
