# Lastrea

**Lastrea** é a plataforma de qualidade de dados construída no TCC **Lastrea: Plataforma de Qualidade de Dados com
Rastreabilidade da Fonte à Resposta de um Modelo de Linguagem** (Daniel Marton Barbosa, Engenharia de Computação,
2026). Ela registra a **linhagem** de cada dado, da fonte à resposta de um modelo de linguagem (LLM) local, e o
submete a **portões de qualidade** em cada camada da arquitetura medalhão. Com isso, o engenheiro de dados vê no
painel **o que** perdeu qualidade, **quando** e **em que etapa**. O nome vem de *lastrear*, dar lastro: sem lastro numa
fonte, a resposta vira "Não encontrei".

As regras de negócio de uma corretora **fictícia** são o **domínio de aplicação**, e não o objeto da pesquisa: só as
fontes, a política, os tipos de valor e o gabarito dependem dele. As fontes são públicas e reais (Receita Federal,
FGC, Tesouro Direto e B3); nenhum dado de empresa entra aqui.

## Onde o projeto está (07/11/2026)

| O quê | Situação |
|---|---|
| O texto e a documentação | **entregues** à banca em 06/11/2026, às 23h55 (o TCC 24): `academic/text/tcc_24.pdf` (30 páginas, sem glossário) |
| O foco agora | entender o TCC para a defesa, organizar o repositório e melhorar o painel do administrador |
| O estudo 2 (o portão do papel do valor em perguntas novas) | **trabalho futuro** (decisão de 06/11): o protocolo está aprovado e as perguntas geradas, mas a rodada não acontece antes da defesa |
| Os ramos | `main`: o que foi entregue; `tcc18-plataforma`: o ramo de trabalho, que chega ao `main` por *pull request*; `tcc16-objetividade`: guardado, é onde o estudo 2 rodaria |

## Por onde começar

| Quero... | Vá para |
|---|---|
| ler o TCC | `academic/text/tcc_24.pdf`; as versões anteriores (15 a 23) estão em `academic/text/`, e o guia do texto, em `academic/text/README.md` |
| estudar para a defesa | o **Guia de estudo do TCC 24** (no Claude Docs: cada seção explicada, as contas à mão e as perguntas da banca) e as contas em `academic/research/notebooks/equations.md` |
| instalar tudo num computador novo | a seção 4 deste arquivo |
| pôr a Lastrea de pé (o chat, a API e o painel) | `python start.py`, na raiz; o painel liga o resto (`lastrea/operations/README.md`) |
| ver o sistema por dentro | o painel, em `http://127.0.0.1:8000/admin` (o `start.py` o abre) |
| achar no código o que o texto diz | a seção 3 deste arquivo |
| saber o que está pronto e o que falta | `academic/docs/13_where_we_are.md` |
| saber por que cada decisão foi tomada | o diário, `academic/docs/11_knowledge_base_pivot.md`, e as decisões de arquitetura, `academic/docs/adr/` |
| ver como o trabalho evoluiu | `academic/history/` (as versões antigas do texto, do código e dos guias) |

## 1. As pastas: `lastrea/` (o que a apresentação usa) e `academic/` (o resto)

**Desde 18/11/2026** (pedidos do Daniel, 17h38 e 19h23), a raiz tem duas pastas. Em `lastrea/` está tudo o que a
plataforma precisa para funcionar e ser conferida: o código, o experimento congelado que ela chama, a política do
domínio, o script que a sobe (`start.py`) e os testes. Em `academic/` está o resto: o texto do TCC, os documentos, os cadernos das
contas, o estudo 2, as ferramentas avulsas e o histórico. Os nomes das pastas e dos arquivos estão em inglês, com
snake_case; dentro do código, as funções, as variáveis e o texto da tela continuam em português. A tabela de todos os
nomes antigos e novos está em `academic/docs/37_en_us_reorganization.md` (e a seção 9 resume).

```
Lastrea/
├── start.py                   SOBE A LASTREA: a API e o painel; pelo painel, o Ollama, o chat e o modo execução
├── README.md · requirements.txt · .gitignore · .gitattributes
├── lastrea/                   A LASTREA (o pacote Python)
│   ├── layers/                a arquitetura medalhão: Landing → Bronze → Silver → Gold; lakehouse/ e recapture/
│   ├── gates/                 os portões: data.py (as camadas) e delivery/ (a resposta do LLM: V, C e P)
│   ├── lineage/               o quê, quando e onde: o registro das consultas (registry.py), a linhagem do experimento
│   ├── observability/         eventos, métricas, alertas e as avaliações 👍/👎
│   ├── diagnostics/           o catálogo de falhas: causa provável, sugestão e a ordem de correção
│   ├── governance/            a ficha das fontes, a LGPD, a retenção, a auditoria e o acesso
│   ├── serving/               a Serving: a busca, o modelo, o caminho de uma resposta, a fila, o andamento e o analítico
│   ├── api/ · chat/ · admin_panel/   as interfaces: para outros sistemas, para quem pergunta e para o engenheiro de dados
│   ├── configuration.py · frozen.py · contracts.py
│   ├── domain/brokerage/      o que muda ao trocar de domínio: a política de dados e a Selic
│   ├── frozen_experiment/     O EXPERIMENTO, CONGELADO (nunca muda): o código que a plataforma importa e os dados
│   ├── operations/            o que o start.py usa: common, prepare, services (o painel liga) e o sharing/
│   └── tests/                 todas as conferências: python lastrea/tests/verify.py
└── academic/                  O QUE A PLATAFORMA NÃO USA PARA FUNCIONAR (academic/README.md)
    ├── text/                  o TCC 24 (e os anteriores), em .pdf e .docx, e a fonte que os gera
    ├── docs/                  o diário, as propostas, as decisões (adr/), os diagramas e onde estamos
    ├── research/              notebooks/ (os cadernos e as equações à mão) e study2/ (pré-registrado, trabalho futuro)
    ├── tools/                 avulsas: a simulação da fila, a GPU, o Neo4j e o fluxograma
    ├── history/               o que não se usa mais; nada foi apagado
    └── captures/              as capturas das conversas (visao/, painel/), só no computador: fora do Git
```

| Pasta | O que é | Você roda alguma coisa aqui? | Explicação de cada arquivo |
|---|---|---|---|
| `lastrea/` | a plataforma: camadas, portões, linhagem, observabilidade, diagnóstico, governança, Serving e as interfaces | nada direto: quem sobe é o `python start.py`, na raiz | `lastrea/README.md` |
| `lastrea/frozen_experiment/` | o código e os dados que produziram os resultados do TCC; a plataforma importa as funções dele e lê a Gold e a gravação | não: só se lê (o `verify` roda o autoteste dele) | a seção 6 deste arquivo |
| `lastrea/domain/brokerage/` | a política de dados (donos, recortes, vigências, retenção, limites dos alertas) e a Selic pela API do Banco Central | `python lastrea/domain/brokerage/selic/selic.py atualizar` | `lastrea/domain/brokerage/README.md` |
| `lastrea/operations/` | o que o `start.py` usa: a preparação, os serviços que o painel liga e o compartilhamento | não: `python start.py`, na raiz | `lastrea/operations/README.md` |
| `lastrea/tests/` | as conferências, do congelamento ao painel | `python lastrea/tests/verify.py` | `lastrea/tests/README.md` |
| `academic/text/` | o documento entregue e a fonte dele | `python build.py`, na `academic/text/source` | `academic/text/README.md` |
| `academic/docs/` | o diário (doc 11), as notas do texto (12), onde estamos (13), as propostas (22 e 24), a fila e o frescor (25), o Fluxo 3D (31 a 33), as decisões (`adr/`) | não | `academic/docs/README.md` |
| `academic/research/notebooks/` | 7 cadernos (`.ipynb`) e o `equations.md` | os cadernos, no VS Code | `academic/research/notebooks/README.md` |
| `academic/research/study2/` | o protocolo pré-registrado, as perguntas novas geradas e o script da rodada | não, por enquanto (trabalho futuro) | `academic/research/study2/README.md` |
| `academic/tools/` | a simulação da fila, a medição da GPU, o grafo no Neo4j e o fluxograma | cada uma diz como | `academic/tools/README.md` |
| `academic/history/` | as versões anteriores do texto, do código e dos guias da raiz | não | `academic/history/README.md` |

Ficam **fora do Git**, e por isso não aparecem no GitHub: os segredos (`lastrea/.env` e `lastrea/chat/.env`), o
registro das consultas (`lastrea/data/`, com e-mails e perguntas), os pacotes baixados (`pacotes/`), o ambiente
Python (`venv/`), a saída do build do texto e o ambiente do chat (em `%LOCALAPPDATA%\tcc-open-webui`).

## 2. Como tudo se conecta

O dado anda num sentido só, de cima para baixo. Cada parte lê a de cima e nunca escreve nela:

```
 4 sites públicos (Receita, FGC, Tesouro Direto, B3), salvos em 11/10/2026
        │
        ▼
 lastrea/frozen_experiment/  ── O EXPERIMENTO (congelado) ──────────────────────────────────────────────────────────
   base.py        a plataforma como foi medida: Landing → Bronze → Silver → Gold → Serving (busca, modelo, portões)
   avaliar.py     o laboratório: gabarito → divisão → τ na validação → resultado no teste
   dados/         o que cada etapa gravou: landing/ bronze/ silver/ gold/ laboratorio/
        │                                   │                                    │
        │ os números do teste               │ a Gold (só leitura)                │ tudo (só leitura)
        ▼                                   ▼                                    ▼
 academic/text/  O TEXTO           lastrea/  A LASTREA EM USO              lastrea/lineage/
   content.txt → build.py →         chat (Open WebUI, porta 3000)            export_lineage.py → lineage.json
   TCC_24.docx e .pdf                  → API (porta 8000) → fila                  │
   os números vêm de                   → busca → modelo → portões                 ├──► academic/research/notebooks/ (os cadernos)
   resultados_teste.json             painel do administrador (/admin) ◄───────────┼──► o painel: a base e o experimento
                                       grava só em lastrea/data/              └──► academic/tools/neo4j (o grafo)

 lastrea/tests/  confere tudo isso, do congelamento ao painel: python lastrea/tests/verify.py → "tudo ok"
```

**O caminho de uma pergunta**, do chat à resposta: o chat manda a pergunta à API; a consulta entra na fila (a mais
leve primeiro, com envelhecimento); a busca híbrida (BM25 + densa, fundidas pela RRF) devolve os trechos; os cinco
primeiros viram o contexto; o modelo responde (a gulosa, com temperatura 0); a validação confere o formato (V1), se o
trecho citado existe (V2) e se o valor está nele (V3); se ela aprovou, cinco amostras medem a consistência (C); se tudo
passou, o usuário recebe o valor com a fonte, e senão "Não encontrei". Cada passo fica no registro, e o painel o
mostra.

## 3. Cada seção do TCC 24 no repositório

| Seção do TCC 24 | O que ela diz | No código | Nos dados | Para estudar |
|---|---|---|---|---|
| Resumo, 1 e 1.1 | o problema, a pergunta, os objetivos e as hipóteses H1 e H2 | — | — | `academic/research/notebooks/01` |
| 2.1 Qualidade de Dados | dimensões, restrições declarativas, quarentena, reconciliação | `lastrea/gates/data.py` | `lastrea/frozen_experiment/dados/gold/` (a quarentena) | `academic/research/notebooks/04` |
| 2.2 Arquitetura de Dados e DataOps (Figura 2) | o medalhão, o lakehouse, o ciclo de DataOps | `lastrea/layers/` | `landing/`, `bronze/`, `silver/`, `gold/` | `academic/research/notebooks/04` |
| 2.3 Linhagem, Observabilidade e Governança | o PROV (entidade, atividade, agente) | `lastrea/lineage/`, `observabilidade/`, `governanca/` | `lastrea/lineage/lineage.json` | — |
| 2.4 O LLM como Fonte de Dados Não Confiável (Figura 3, Quadro 1, Equação 1) | gulosa e temperatura, alucinação, RAG, BM25, busca densa, RRF | `lastrea/serving/search/` (`bm25.py`, `dense.py`, `hybrid_rrf.py`) | `bronze/buscas.jsonl` | `academic/research/notebooks/02`; `equations.md` §1 |
| 2.5 Consistência e Entropia Semântica (Quadro 2, Equações 2 a 4) | a entropia de Shannon, a semântica e o escore *s* | `lastrea/gates/delivery/consistency.py` | `bronze/respostas.jsonl` | `academic/research/notebooks/03`; `equations.md` §2 |
| 2.6 Métricas de Avaliação (Quadros 3 e 4, Equações 5 a 7) | P, R, F1, risco, AURC, *G*, custo, *bootstrap*, IC e *p* | `lastrea/frozen_experiment/avaliar.py` e `selecao.py` | `laboratorio/resultados_teste.json` | `academic/research/notebooks/05`; `equations.md` §3 a §5 |
| 2.7 Trabalhos Relacionados (Quadro 5) | plataformas de dados, barreiras de LLM e a Lastrea | — | — | `academic/docs/17_market_references.md` |
| 3.1 Delineamento e Requisitos | a DSR e os requisitos | — | — | `academic/docs/24_tcc18_proposal.md` |
| 3.2 A Plataforma Lastrea (Quadros 6 e 7, Figura 4) | os registros, os portões, a linhagem de uma resposta barrada | `lastrea/` inteira; a fila em `lastrea/serving/queue.py` | `lastrea/data/` (o registro, fora do Git) | `lastrea/README.md` |
| 3.3 A Instanciação no Domínio | as 4 fontes, as 112 unidades, as 106 perguntas | `lastrea/domain/brokerage/`; `lastrea/frozen_experiment/base.py` | `laboratorio/perguntas.jsonl`, `divisao.json` | `academic/research/notebooks/01` e `04` |
| 3.4 Ambiente de Execução e Reprodutibilidade | só CPU, o modelo quantizado, a semente e a ordem fixa | `lastrea/frozen_experiment/tempos.py`; `academic/tools/gpu/` | os tempos em `bronze/respostas.jsonl` | `equations.md` §6 |
| 3.5 Desenho das Avaliações (Quadro 8, Equação 8) | as 5 configurações, o τ, H1 e H2, o tamanho da amostra | `avaliar.py` (`calibrar`, `avaliar`) | `laboratorio/tau.json` | `academic/research/notebooks/05` e `06` |
| 4.1 Rastreabilidade (Figura 5) | a cadeia completa e a origem dos 24 erros | `lastrea/lineage/traceability.py` | `lastrea/lineage/traceability.json` | `python lastrea/lineage/explore.py pergunta p076` |
| 4.2 Portões da Entrega (Tabelas 1 e 2, Figura 6) | risco 0,453 → 0,375; H1 sustentada; *G* = 0,05 | `avaliar.py`, `selecao.py`; `academic/text/source/figures/figure3.py` | `laboratorio/resultados_teste.json`; o piloto, no doc 12 | `equations.md` §4 e §5 |
| 4.3 Discussão | o custo, o erro sistemático, o portão do papel do valor | `lastrea/gates/delivery/value_role.py` (o protótipo) | `lastrea/lineage/lineage.json` | `academic/research/notebooks/07` |
| 4.4 Limitações (Quadro 9) | as ameaças à validade | — | — | `academic/research/notebooks/06` |
| 5 Considerações Finais | as contribuições e a continuidade | `lastrea/` (a Lastrea em uso) | — | — |

**Os números do piloto têm três registros, e o texto usa um só.** O texto usa o doc 12, nota 4: o piloto julgado com
a regra do juiz de 14/10, com τ = 0,6, e Δ = −0,06. O `lastrea/frozen_experiment/dados/laboratorio/resultados_piloto.json`
foi gravado antes dessa regra (dá Δ = 0,00) e fica como registro do que rodou em 13/10. O `lineage.json`
(`resumo.piloto`) recalcula o piloto pelas funções de hoje e pode diferir em uma resposta. Na dúvida, vale o doc 12.

## 4. Instalar, uma vez, num computador novo (Windows)

**O que precisa estar instalado:** Python 3.13 (marque "Add python.exe to PATH"), Git, Ollama (ollama.com/download) e
uns 12 GB livres. Opcionais: o VS Code com as extensões Python e Jupyter (os cadernos), o LibreOffice (contar as
páginas do texto) e o Neo4j Desktop (a linhagem em grafo).

```powershell
git clone https://github.com/Martonidaz/Lastrea.git C:\Lastrea      # na primeira vez; depois, só "git pull"
cd C:\Lastrea
python -m venv --prompt lastrea venv              # o ambiente Python, dentro do repositório (fora do Git)
venv\Scripts\Activate.ps1                         # o terminal passa a mostrar (lastrea) no começo da linha
python -m pip install -r requirements.txt         # tudo: a plataforma, o experimento, os cadernos e o texto
ollama pull qwen2.5:3b                            # o modelo que responde (~1,9 GB)
ollama pull bge-m3                                # o modelo da busca densa (~1,2 GB)
python lastrea\tests\verify.py                        # 3 a 5 min, sem o Ollama: tem de terminar em "tudo ok"
```

- **Por que `python -m pip`, e não só `pip`:** garante o pip do Python ativo (o do `venv`); um `pip` solto pode ser o
  de outro Python e instalar no lugar errado.
- **Se o Windows recusar o `Activate.ps1`:** rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (só
  para o seu usuário; não use `Unrestricted`).
- **Por que esses dois modelos e nenhum outro:** são os do experimento congelado; outro modelo daria outras respostas,
  e o sistema deixaria de ser o que o TCC mediu.
- **Fora do Git, ao trocar de computador:** os dois `.env` (a chave da API e o segredo das sessões do chat) e a pasta
  `lastrea/data/` (o registro das consultas). O `start.py` cria os `.env` na primeira vez.

**Depois, para subir:** um comando, num terminal só (desde 18/11; ADR-0018). Ele sobe a API no modo demonstração e
abre o painel; em **Operação › Serviços**, o painel liga o Ollama e o chat e passa a API para o modo execução. O
Ctrl+C fecha tudo. O guia completo de antes (a rede local, a internet, o estudo 2, os problemas comuns) ficou em
`academic/history/raiz/COMO_EXECUTAR.md`.

```powershell
python start.py                                   # a API e o painel (fica aberto; o Ctrl+C fecha tudo)
python start.py --share                           # o mesmo, e o painel só de leitura pela internet
python -m lastrea.governance.access.password      # "esqueci a senha" do chat
```

## 5. As regras do repositório

1. **O experimento está congelado.** Nada muda em `lastrea/frozen_experiment/` (código, instrução, modelo, busca, τ, dados),
   nenhum arquivo é acrescentado ali, e o experimento não roda de novo (`base.py responder`, `avaliar.py avaliar`). O
   nível 0 do `lastrea/tests/verify.py` confere o SHA-256 de cada arquivo contra o `lastrea/tests/freeze.json`.
2. **Os números do texto** vêm de `lastrea/frozen_experiment/dados/laboratorio/resultados_teste.json` (o teste) e do doc 12 (o
   piloto). Os cadernos de `academic/research/notebooks/` refazem as contas e param (`assert`) se algum número divergir.
3. **O sistema decide igual ao experimento:** o `lastrea/tests/test_system.py` confere, nas 106 perguntas. Mudar a
   `lastrea/` pede um teste antes, e esse não pode quebrar.
4. **O texto tem uma fonte só:** o `academic/text/source/content.txt`. O `.docx` e o `.pdf` são gerados (`academic/text/README.md`) e
   nunca editados à mão. No máximo 30 páginas, do título às referências, sem glossário.
5. **Um sentido só.** Cada parte lê a de cima e nunca escreve nela. Dentro do experimento, a base (`base.py`) não lê o
   gabarito, e o laboratório (`avaliar.py`) não chama o modelo; o único valor que passa de um para o outro é o τ.
6. **Segredos fora do Git** (`.env`, `lastrea/data/`, `pacotes/`), e a organização é fictícia: nenhum dado de
   empresa.
7. **Antes de cada push:** `python lastrea/tests/verify.py` em "tudo ok" e `git status` sem segredo. Comece com `git pull`
   (o chat do Claude também faz commits) e termine com `git push`.

São as ideias da arquitetura medalhão aplicadas ao repositório inteiro: camadas lidas num sentido só, verificação em
cada passagem e o original preservado.

## 6. O experimento congelado (`lastrea/frozen_experiment/`)

| Arquivo | O que é |
|---|---|
| `base.py` | a plataforma como foi medida, por camada: ingestão (Landing e Bronze), unidades (Silver), quarentena e índice (Gold), busca, resposta e portões; a `lastrea/` importa as funções dele (`lastrea/frozen.py`) |
| `avaliar.py` | o laboratório: julgar contra o gabarito, métricas, *bootstrap*, dividir, calibrar o τ, avaliar o teste |
| `selecao.py` | a predição seletiva: AURC, *G* e o teste de permutação |
| `conferir.py` | a conferência **automática** do gabarito, nos originais da Landing (a humana é a `lastrea/lineage/check_answer_key.py`) |
| `grafico.py` · `tempos.py` | a figura de risco e cobertura de 15/10 e os tempos da rodada (o `tempos.py` pode rodar: só lê) |
| `test_base.py` | o autoteste, com um LLM falso que planta alucinações conhecidas (o nível 1 do `verificar`) |
| `dados/landing/` | os 4 arquivos como vieram dos sites |
| `dados/bronze/` | o manifesto (com o SHA-256), o texto bruto e toda busca e resposta do modelo |
| `dados/silver/` · `dados/gold/` | as 112 unidades; as 110 publicadas, as 2 da quarentena, os vetores e o índice |
| `dados/laboratorio/` | o gabarito (106 perguntas), a divisão (32 de validação, 74 de teste), o τ e os resultados |

**Nomes no texto e no código.** O texto chama cada configuração pelo que ela usa; o código congelado e os resultados
mantêm os códigos do experimento:

| No texto | No código | O que usa |
|---|---|---|
| LLM | B0 | o modelo sem a base |
| RAG | G0 | a base, com a resposta gulosa e sem portão |
| RAG+V | G1 | + validação (V1 formato, V2 o trecho citado existe, V3 o valor está no trecho) |
| RAG+C | A1 | + consistência: ao menos τ × 5 das 5 amostras repetem o valor da gulosa |
| RAG+C+V | A3 | os dois portões |

## 7. O repositório e os ramos

O Git é o **github.com/Martonidaz/Lastrea** (privado). Ele começa do estado da pasta TCC em 18/10/2026; a história
anterior, com o congelamento do protocolo, continua no repositório Faculdade, onde a tag `protocolo-congelado` aponta
para o commit `d14863c` (15/10, 23h15). **A tag fica só no disco:** o GitHub recusa o histórico dela (três `.zip` de
outra disciplina acima de 100 MB). Por isso a prova do congelamento mora também aqui: em 19/10, os 31 arquivos do
experimento na tag foram comparados com os deste repositório, e o SHA-256 de cada um está em `lastrea/tests/freeze.json`.
Para refazer: `python lastrea/tests/check_freeze.py --faculdade "<a pasta do repositório Faculdade>"`.

| Ramo | O que tem |
|---|---|
| `main` | o TCC 24 entregue e a árvore pelos conceitos (PR #19, de 07/11); recebe o `tcc18-plataforma` por *pull request* a cada lote terminado com o `verificar` em "tudo ok" |
| `tcc18-plataforma` | o ramo de trabalho |
| `tcc16-objetividade` | guardado: as pastas onde o protocolo do estudo 2 as congelou (`experimento/`, `experimento2/`, `sistema/`) |

O TCC 15 impresso fica na tag `tcc15-impresso` (commit `4a78c55`).

**Quem escreve:** o Daniel e o Claude Code, na pasta `C:\Lastrea`; o chat do Claude, pelo GitHub. O `.gitattributes`
desliga a conversão de fim de linha: cada arquivo vai para o Git byte a byte, porque o manifesto da Bronze guarda o
SHA-256 de cada original, e um fim de linha trocado mudaria o hash.

## 8. O que saiu da raiz em 07/11/2026

Os guias e os scripts que ficavam na raiz foram para `academic/history/raiz/`, sem mudar uma linha: o `CLAUDE.md` (as
instruções do Claude Code), o `COMECE_AQUI.md` (o mapa de uma página), o `COMO_EXECUTAR.md` (o passo a passo
completo), o `CONTEXT.md` (os nomes e os números, com a fonte de cada um) e os dez `_rodar_estudo2*` (os scripts e os
logs da preparação do estudo 2, de 26/10). O que ainda vale de cada um está neste README. Os documentos numerados de
`academic/docs/` guardam os caminhos de quando foram escritos: são o registro.

## 9. As reorganizações de 18/11/2026: os nomes antigos e os novos

Duas mudanças no mesmo dia, as duas com `git mv` (o Git guarda a história de cada arquivo; o conteúdo só mudou onde
citava outro caminho). **Às 17h50**, o que a plataforma não usa foi para `academico/`. **Às 19h40**, as pastas e os
arquivos ganharam nomes em inglês, com snake_case, e a raiz ficou só com `lastrea/` e `academic/`. **Às 21h**, os cinco passos deram lugar ao `start.py` (ADR-0018). A tabela completa,
arquivo por arquivo, com as exceções e o porquê de cada uma, está em `academic/docs/37_en_us_reorganization.md`.

| Antes de 18/11 | Agora |
|---|---|
| `plataforma/` | `lastrea/` (com subpastas em inglês: `servico/` → `serving/`, `portoes/` → `gates/`, `painel/` → `admin_panel/`…) |
| `pesquisa/estudo1/` | `lastrea/frozen_experiment/` (os arquivos de dentro não mudam de nome: estão congelados) |
| `dominio/corretora/` | `lastrea/domain/brokerage/` |
| `operacao/1_preparar` … `5_abrir`, `6_compartilhar` | `start.py` (os passos, em `academic/history/operations_steps/`) e `lastrea/operations/sharing` |
| `testes/` (`verificar.py`) | `lastrea/tests/` (`verify.py`) |
| `docs/` · `texto/` · `historico/` | `academic/docs/` · `academic/text/` · `academic/history/` |
| `pesquisa/contas/` · `pesquisa/estudo2/` | `academic/research/notebooks/` · `academic/research/study2/` |
| `operacao/ferramentas/` | `academic/tools/` |
| `README.md` (em cada pasta) | `README.md` |
| `plataforma/dados/` (fora do Git: `consultas.sqlite`, `eventos.jsonl`…) | `lastrea/data/` (`queries.sqlite`, `events.jsonl`, `analytics.jsonl`…) |

**O TCC 24 entregue cita caminhos de antes:** `pesquisa/contas/EQUACOES.md` (hoje
`academic/research/notebooks/equations.md`), `operacao/ferramentas/fila/simulacao.json` (hoje
`academic/tools/queue/simulation.json`) e `plataforma/linhagem/linhagem.json` (hoje `lastrea/lineage/lineage.json`). O
texto entregue não muda; esta tabela é a ponte. Os documentos numerados de `academic/docs/` e o `academic/history/`
também guardam os caminhos de quando foram escritos.
