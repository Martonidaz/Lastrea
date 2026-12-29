# historico: o que não se usa mais (e por que foi guardado)

Nada foi apagado: as versões anteriores do texto, o código das propostas antigas, os planos e o explorador de 16/10
ficam aqui, para quem quiser ver como o TCC chegou onde está. **Nada nesta pasta roda nem é importado** pelo sistema,
pelos testes ou pelos cadernos; se ela sumisse, tudo continuaria funcionando. Mas não apague: a banca pode perguntar
como o trabalho evoluiu, e a resposta está aqui (e no doc 11, que conta cada mudança).

```
historico/
├── raiz/              os guias e os scripts que ficavam na raiz até 07/11/2026 (CLAUDE, COMECE_AQUI, COMO_EXECUTAR, CONTEXT, _rodar_estudo2)
├── textos/            as versões 12 a 14 do TCC e as fontes da 12 e da 13 (saiu do ramo em 22/11; está no histórico do Git)
├── documentos/        os planos e as revisões de 04 a 11/10 (docs 07 a 10, o guia de execução, a revisão do TCC 11)
├── codigo/
│   ├── codigo-referencia/   o código da proposta do TCC 11 (RAG multiagente com LangGraph)
│   └── codigo-grafo/        o código do TCC 13 (o grafo de remissões normativas), o "plano B"
└── explorador-html/   o explorador da linhagem de 16/10, numa página só; hoje está dentro do painel
```

## 0. Os repositórios anteriores

A Lastrea começou em outros três repositórios. O histórico deles foi unido a este em 29/12/2026, sem mudar nenhum
arquivo da plataforma nem do experimento congelado. Cada um pode ser aberto pelo seu ramo:

| Ramo | Quando | O que era | O que virou |
|---|---|---|---|
| [`v0.1-multi-agent-rag-builder`](../../../../tree/v0.1-multi-agent-rag-builder) | 03/04 a 16/06/2026 | agentes gerador e revisor sobre manuais técnicos, com LangGraph | a ideia de conferir a resposta do modelo |
| [`v0.2-tcc-rag-multiagente`](../../../../tree/v0.2-tcc-rag-multiagente) | 08 a 10/08/2026 | extensão de navegador e API avaliadora, com entropia semântica e RAGAS | a execução local e a API |
| [`v0.3-tcc`](../../../../tree/v0.3-tcc) | 10/09 a 09/10/2026 | a entropia semântica como portão de abstenção, com 56 testes | o portão de consistência e a curva de risco e cobertura |

Da `v0.3-tcc` ficaram de fora os rascunhos do texto em .docx e .pdf, um PDF de terceiros e a configuração do Obsidian;
o nome da empresa foi trocado por `[corretora]`.

## 1. A linha do tempo, em uma tabela

| Quando | Versão | Tema | Onde está |
|---|---|---|---|
| até 04/10 | TCC 11 (27 páginas) | arquitetura RAG multiagente com controle de incerteza semântica, para normativos do mercado de capitais | o .docx está em `tcc/fonte/modelo/` (é o modelo de formatação do texto atual); o código, em `codigo/codigo-referencia/`; a revisão, em `documentos/revisao-artigo-tcc.md` |
| 09 e 10/10 | TCC 12 (32 páginas) | grafos de conhecimento construídos por LLM, para a conformidade regulatória de uma nova corretora | `textos/TCC_12_*` e `textos/fonte-v12/`; o plano, em `documentos/07` a `09` |
| 10 e 11/10 | TCC 13 (15 páginas) | o mesmo tema, com o código em cinco camadas e o texto em 15 páginas | `textos/TCC_13_*`, `textos/fonte-v13/` e `codigo/codigo-grafo/`; o registro, em `documentos/10` |
| 11/10 | a virada | a base de conhecimento no estilo da Cerebras: regras de negócio, quatro fontes públicas, dois controles | `docs/11_PIVO_BASE_DE_CONHECIMENTO.md` (por que mudou) |
| 15 a 19/10 | TCC 14 (15 páginas) | a base de conhecimento, com os resultados do teste | `textos/TCC_14_*`; a fonte é a `tcc/fonte` como estava no commit `b8271d0` |
| desde 22/10 | TCC 15 | o TCC 14 com o nome Lastrea | `tcc/` (não está aqui: é a versão atual) |

## 2. Cada pasta


| Arquivo | O que é |
|---|---|
| `TCC_12_artigo_completo.docx` e `.pdf` | a versão 12 (32 páginas): o grafo de remissões, antes do corte para 15 páginas |
| `TCC_13_artigo_completo.docx` e `.pdf` | a versão 13 (15 páginas): o grafo de remissões, com as cinco camadas |
| `TCC_14_artigo_completo.docx` e `.pdf` | a versão 14 (15 páginas): a base de conhecimento, como estava em 19/10 |
| `TCC_14_com_glossario.docx` e `.pdf` | a mesma versão 14, com o glossário depois das referências (20 páginas) |
| `fonte-v12/` e `fonte-v13/` | o `conteudo.txt`, o `build.py`, as equações e as figuras que geraram a 12 e a 13 |

A fonte da versão 14 não foi copiada para cá porque ela **virou** a `tcc/fonte` (o Git registrou a mudança de nome).
Para ver o `conteudo.txt` da versão 14 exatamente como estava:
`git show b8271d0:tcc14-fonte/conteudo.txt`.

**`documentos/`**

| Arquivo | O que é |
|---|---|
| `07_REORIENTACAO_E_PLANO.md` | 09/10: a reorientação do TCC 11 e o plano até 30/11 (o prazo depois mudou para 17/11) |
| `08_TEXTO_V12.md` | 09/10: o texto da versão 12, pronto para colar |
| `09_V12_DOCX_E_PASSO_A_PASSO.md` | 10/10: a versão 12 em .docx e o passo a passo da execução do grafo |
| `10_TCC13_CAMADAS_E_15_PAGINAS.md` | 10 e 11/10: o código em cinco camadas e o texto em 15 páginas |
| `guia-execucao-pratica.md` | o guia de execução da proposta do TCC 11 (RAG multiagente com 2 GB de memória de vídeo) |
| `revisao-artigo-tcc.md` | a revisão do TCC 11, de 04/10, que motivou a reorientação |

Os documentos 01 a 06 (a auditoria técnica, o escopo, o plano, a revisão socrática, o texto refatorado e o registro
de mudanças da versão 11) estão só no Projeto do Claude.

**`codigo/codigo-referencia/`**: o código da proposta do TCC 11: a orquestração em LangGraph (Coordenador,
Recuperação, Geração e Monitoramento de Incerteza), o juiz de implicação (NLI), a entropia semântica, o AHP, a
predição seletiva e a estatística. Várias ideias continuaram: a entropia semântica deu origem ao controle C1 (a
consistência), e o `selecao.py` (AURC, *G*, permutação) passou igual, byte a byte, para o experimento. Tem o seu autoteste (`test_referencia.py`).

**`codigo/codigo-grafo/`**: o código do TCC 13, o grafo de remissões normativas com controle de qualidade, já em
cinco camadas (landing → serving) e com a separação entre o artefato (`pipeline.py`) e o laboratório (`avaliar.py`),
que o experimento de hoje herdou. Tem o seu `README.md` e o seu autoteste (`test_grafo.py`). Ficou como plano B,
arquivado quando o piloto da base de conhecimento cumpriu o critério de 13/10 (doc 11).

**`explorador-html/`**: o explorador da linhagem de 16/10, numa página só.

| Arquivo | O que é |
|---|---|
| `explorador.html` | a página pronta, com a linhagem embutida: abre com dois cliques, sem nada instalado |
| `modelo.html` | a página sem os dados |
| `montar.py` | junta o `modelo.html` e a linhagem no `explorador.html` |

Hoje o explorador mora no painel do administrador (`python -m sistema.iniciar --reproducao --sem-chat`, partes 5 a
9), com as mesmas telas e a linhagem lida pela API. A página antiga continua abrindo, com os mesmos dados (o
experimento está congelado). Para montá-la de novo, na raiz:
`python historico\explorador-html\montar.py --linhagem ferramentas\linhagem\linhagem.json`.

**`raiz/`** (07/11/2026, depois da entrega do TCC 24): o que ficava na raiz do repositório, sem mudar uma linha. O
`README.md` da raiz passou a ser a porta de entrada e reúne o que ainda vale de cada um.

| Arquivo | O que é |
|---|---|
| `CLAUDE.md` | as instruções que o Claude Code lia ao abrir a pasta: as regras, os comandos, onde mexer e quem faz o quê |
| `COMECE_AQUI.md` | o mapa de uma página: onde o TCC e o código começam e terminam, o que é núcleo e o que é a mais |
| `COMO_EXECUTAR.md` | o passo a passo completo, do zero: instalar, subir, a rede local e a internet, o estudo 2, os problemas comuns e os nomes antigos das pastas (seção 10) |
| `CONTEXT.md` | os nomes e os números do TCC, cada um com a fonte |
| `_rodar_estudo2*.ps1` e `.log` | os cinco scripts e os cinco logs da preparação do estudo 2 (26/10): a geração das candidatas e o segundo conferente |


**22/11/2026 (decisão do Daniel):** a pasta `textos/` (os TCC 12 a 14 e as fontes das versões 12 e 13) saiu do ramo;
ela continua no histórico do Git.
