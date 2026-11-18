# docs: o diário, as notas do texto e onde estamos

> **05/11/2026 (TCC 18, ramo `tcc18-plataforma`):** as pastas mudaram de nome e de lugar (`sistema/` → `plataforma/`, `experimento/` → `pesquisa/estudo1/`, `ferramentas/` → cada uma no seu conceito, `tcc/` → `academico/texto/`, `executar/` → `operacao/`). Os documentos numerados (`01` a `24`), os ADRs e o `GUIA_DO_TCC_16.md` guardam os caminhos de quando foram escritos: são o registro. A correspondência está no doc 24, seção 11.3.

> **07/11/2026:** o TCC 24 foi entregue à banca em 06/11, e o estudo 2 virou trabalho futuro. Os guias da raiz
> (`CLAUDE.md`, `COMECE_AQUI.md`, `COMO_EXECUTAR.md`, `CONTEXT.md`) foram para `academico/historico/raiz/`; o `README.md` da raiz
> é a porta de entrada.

**Por onde começar:** o `README.md`, na raiz (o que é a Lastrea, onde está cada coisa e como instalar), e o doc 13.

Os documentos de trabalho do TCC: o que foi decidido, por quê, e o que falta. Não são o TCC (ele está em `academico/texto/`) nem
a documentação do código (cada pasta tem o seu `LEIA-ME.md`). Os mesmos documentos estão no Projeto do Claude
("TCC de Engenharia de Computação"), em `claude/`; quando um muda aqui, a cópia de lá é atualizada também.

| Documento | O que é | Quando ler | Quem escreve |
|---|---|---|---|
| `13_ONDE_ESTAMOS.md` | **o ponto de partida**: o TCC em um parágrafo, os números que você precisa saber, o que está pronto, o que falta (e de quem), como revisar o texto, o roteiro de estudo e as perguntas prováveis da banca | antes de revisar o texto e de estudar para a defesa | o chat do Claude, a cada etapa |
| `11_PIVO_BASE_DE_CONHECIMENTO.md` | **o diário do projeto**: as decisões (no alto, com as pendências numeradas) e um "Andamento de \<data\>" para cada dia de trabalho, com o que mudou e os resultados; no fim, a proposta original de 11/10 (a base de conhecimento no estilo da Cerebras) | para saber por que algo é como é, ou o que aconteceu num dia | o chat do Claude e o Claude Code, ao terminar cada tarefa |
| `12_NOTAS_PARA_O_TEXTO_FINAL.md` | **as notas do texto**: cada nota diz em que seção do TCC entra, o que afirmar, a evidência (a medição ou o arquivo) e a referência; inclui os números do piloto (que o texto usa) e os achados da linhagem | ao mexer no texto: os números do piloto vêm daqui | o chat do Claude |
| `14_FILA_DO_TEXTO.md` | **o que muda no texto depois da revisão**: a versão impressa (commit e SHA-256), a fila de mudanças com prioridade e custo em linhas, e as perguntas para o orientador | ao receber a revisão do orientador; antes de mexer no texto | o chat do Claude |
| `15_USABILIDADE_GOVERNANCA_OBSERVABILIDADE.md` | **a Lastrea em uso, avaliada**: as 10 heurísticas de Nielsen no chat e no painel (com a severidade e o que foi corrigido), a governança e a observabilidade em uma página para a defesa, e um teste com colegas (o SUS, com a conta) | para a defesa; para um possível apêndice | o chat do Claude |
| `16_ROTEIRO_DA_DEMONSTRACAO.md` | **a demonstração da defesa**: o que preparar antes, os 9 passos (o que fazer, o que aparece, o que falar), a versão curta e o que fazer se algo der errado | para ensaiar e no dia | o chat do Claude |
| `17_REFERENCIAS_DE_MERCADO.md` | **o mercado**: como Cerebras, Morgan Stanley, DoorDash, Uber, LinkedIn, Dropbox e Glean construíram e controlam suas bases, e a medição independente de Stanford (17% a 33% de alucinação com citação), conferidos na fonte | para a Discussão e para a banca | o chat do Claude |
| `18_PROBLEMA_FORCAS_E_FRAQUEZAS.md` | **a tese e o plano**: o problema, a tese de trabalho, as forças e as fraquezas (o que zerar, reduzir ou declarar), as críticas de 24/10 (o LLM, as fontes estáticas, o lakehouse, as APIs) e o plano até 17/11 | antes de mexer no texto | o chat do Claude |
| `19_LAKEHOUSE_L1_L2.md` | **o lakehouse**: L1 (local) × L2 (Databricks Free Edition), DuckDB × PostgreSQL × SQL Server, o dbt e o L1 pronto | para decidir o L2 e para a banca | o chat do Claude |
| `23_SPARK_KAFKA_REDE_E_PAINEL.md` | **29/10**: Spark, Iceberg e Kafka no TCC (vantagens, desvantagens e recomendação), *streaming* com fontes estáticas, o chat na rede local sem internet e o redesenho do painel | antes de decidir o painel, a rede ou a seção 5 | doc 19 |
| `21_REVISAO_DO_PROJETO.md` e `revisao_27-10/` | **a revisão do projeto inteiro (27/10)**: código, testes, documentação, arquitetura, domínio, segurança e operação; achados por gravidade (3 críticos, 11 altos, 32 médios, 35 baixos) e o plano em 10 lotes até 17/11. A pasta guarda as cinco notas de origem de cada achado | antes de aprovar cada lote | doc 13 |
| `22_PROPOSTA_TCC17.md` e `24_PROPOSTA_TCC18.md` | **as propostas do TCC 17 e do TCC 18**: a virada para plataforma de qualidade de dados, os conceitos (seção 2) e a correspondência dos nomes antigos e novos das pastas (doc 24, seção 11.3) | para entender os conceitos e os nomes | o chat do Claude |
| `25_TCC20_FILA_DEGRADACAO_FRESCOR.md` | **06/11**: todas as violações no relatório, a fila com prioridade, a degradação graciosa e o frescor das fontes, com o que os clássicos e o estado da arte fazem e a simulação | para a banca, se perguntarem da fila ou da alta disponibilidade | o chat do Claude |
| `26_PROMPT_PAINEL_E_CONSOLE.md` | **07/11**: o prompt para uma conversa nova, com os pedidos do Daniel para o painel virar produto final (interface, identidade visual, preferências, acesso, console SQL e o controle dos serviços), em etapas da mais simples para a mais complexa | para colar numa conversa nova do Projeto | o chat do Claude |
| `27_PAINEL_PRODUTO_FINAL.md` | **07/11**: a etapa 0 do doc 26, aprovada: o inventário do painel (cada parte, as rotas e os testes), o mapa novo do menu, a ordem das 13 etapas (com a 2b) e os cuidados de cada uma | antes de cada etapa do painel | o chat do Claude |
| `28_PROMPT_CONTINUACAO_DO_PAINEL.md` | **08/11**: o prompt para continuar o painel em outra conversa até a apresentação de 17/11: o que ler antes (para não inventar), onde estamos, as decisões tomadas e as pendentes, a ordem proposta até 17/11, as regras, o mapa do código e as armadilhas | para colar numa conversa nova do Projeto | o chat do Claude |
| `adr/` e `diagramas/` | **a arquitetura (lote 5, 30/10)**: 17 ADRs (cada decisão: contexto, decisão, consequências, fontes) e seis diagramas Mermaid (componentes, uma pergunta, fluxo de dados, estudo 2, implantação, domínio), cada pasta com um índice | para explicar o sistema à banca; antes de mudar uma decisão | doc 21 |
| `GUIA_DO_TCC_16.md` e `Guia do TCC 16.pdf` | **o guia atual (26/10)**: onde você está, o TCC em uma página, a arquitetura (Figuras 1 e 2), uma pergunta do começo ao fim, os resultados, o estudo 2 passo a passo, o L1, o R1 e o R2, o que mudou do TCC 15 para o 16, como revisar, o cronograma e onde está cada coisa | **para revisar tudo antes de cada etapa**; o Markdown é a fonte (o GitHub o mostra com as figuras), e o PDF, para ler ou imprimir | doc 13 (o detalhe do que falta) |
| `Guia do TCC.pdf` | o guia de 13/10, de antes do experimento: o TCC em uma página, a arquitetura, uma pergunta do começo ao fim, por que cada ferramenta e as 8 etapas do plano | para uma explicação curta e visual do começo do projeto; o plano dele já foi cumprido | — (é um retrato de 13/10) |

**Os nomes antigos nos documentos.** O diário registra cada dia como ele foi, com os nomes daquele dia. Até 22/10/2026
a pasta do experimento se chamava `codigo-base`, a do sistema `plataforma`, a das ferramentas `extras`, a do texto
`tcc14-fonte`, e o histórico `arquivo`. A tabela de nomes antigos e novos, com os comandos, está no
`academico/historico/raiz/COMO_EXECUTAR.md`, seção 10.

**De onde vêm os números do texto:** os do teste, de `pesquisa/estudo1/dados/laboratorio/resultados_teste.json`; os do
piloto, do doc 12 (nota 4). Os cadernos de `academico/pesquisa/contas/` refazem as contas e conferem os dois.

O protocolo do estudo 2 fica em `academico/pesquisa/estudo2/PROTOCOLO.md` (no Projeto, `claude/20_PROTOCOLO_ESTUDO2.md`).

**Os documentos 01 a 10** (a auditoria, o escopo, os planos e as versões 11 a 13 do texto, de antes da base de
conhecimento) estão no Projeto do Claude; os de 07 a 10 têm cópia em `academico/historico/documentos/`.
