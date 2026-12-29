# Lastrea

**Lastrea** é a plataforma de qualidade de dados construída no TCC **Lastrea: Plataforma de Qualidade de Dados com
Rastreabilidade da Fonte à Resposta de um Modelo de Linguagem** (Daniel Marton Barbosa, Engenharia de Computação,
2026; a versão entregue é o **TCC 24**). Ela registra a **linhagem** de cada dado, da fonte à resposta de um modelo de
linguagem (LLM) local, e o submete a **portões de qualidade** em cada camada da arquitetura medalhão. Com isso, o
engenheiro de dados vê no painel **o que** perdeu qualidade, **quando** e **em que etapa**. O nome vem de *lastrear*,
dar lastro: sem lastro numa fonte, a resposta vira "Não encontrei".

As regras de negócio de uma corretora **fictícia** são o **domínio de aplicação**, e não o objeto da pesquisa: só as
fontes, a política, os tipos de valor e o gabarito dependem dele. As fontes são públicas e reais (Receita Federal,
FGC, Tesouro Direto e B3); nenhum dado de empresa entra aqui.

## Onde o projeto está (22/11/2026)

| O quê | Situação |
|---|---|
| O texto e a documentação | **entregues** à banca em 06/11/2026, às 23h55: o TCC 24, `academic/text/tcc_24.pdf` (30 páginas, sem glossário), com a errata e a revisão ao lado |
| O foco agora | a defesa: a Lastrea rodando ao vivo, a Linhagem (o antigo Fluxo 3D) e o painel do administrador |
| A plataforma | o chat (com login), com a **Lastrea (automático)** como modelo padrão (as travas do TCC em toda pergunta; sem a resposta, as fontes ou a internet, se você ligar); a **Linhagem** (o caminho de cada consulta em 10 peças, que se abrem nas peças de dentro; o cartão de cada peça; aumentar, diminuir e mover; o Analytics; o ao vivo); o **PROV** de cada consulta; o site de 375 a 1920 px |
| O estudo 2 (o portão do papel do valor em perguntas novas) | **trabalho futuro** (decisão de 06/11): o protocolo está aprovado e as perguntas geradas, mas a rodada não acontece antes da defesa |
| Os ramos | `main`: o que foi entregue; `tcc18-plataforma`: o ramo de trabalho, que chega ao `main` por *pull request*; `tcc16-objetividade`: guardado, é onde o estudo 2 rodaria |

## Por onde começar

| Quero... | Vá para |
|---|---|
| ler o TCC | `academic/text/tcc_24.pdf`; a errata, a revisão e as notas estão ao lado, e o guia do texto, em `academic/text/README.md` |
| estudar para a defesa | o **Guia de estudo do TCC 24** (no Claude Docs) e as contas em `academic/research/notebooks/equations.md` |
| instalar e subir a Lastrea | a seção 3 deste arquivo: `python -m lastrea`, e o painel liga o resto |
| ver o sistema por dentro | o painel, em `http://127.0.0.1:8000/admin`, e a Linhagem, pelo botão "Linhagem" no topo dele |
| achar no código o que o texto diz | a seção 4 deste arquivo |
| saber o que está pronto e o que falta | `academic/docs/13_where_we_are.md` e o diário, `academic/docs/11_knowledge_base_pivot.md` (o "Andamento" mais novo no topo) |
| saber por que cada decisão foi tomada | as decisões de arquitetura, `academic/docs/adr/` |
| ver como o trabalho evoluiu | `academic/history/` e o histórico do Git (as versões antigas do texto saíram do ramo em 22/11, mas estão lá) |

## 1. A pasta: o repositório `lastrea`, com o pacote em `src\lastrea`

**Desde 23/11/2026** (pedido do Daniel, doc 38: "nenhuma gambiarra"), o repositório segue o layout padrão do Python: o
pacote `lastrea` mora em `src\lastrea` e é **instalado** no ambiente (`pip install -e .`, uma vez). Com isso, `import
lastrea` funciona de qualquer pasta, sem ajustar o caminho do Python à mão, e um módulo só, `lastrea.paths`, sabe onde
ficam a raiz, os dados, o experimento congelado e a pasta acadêmica. No Windows, o repositório é `C:\Lastrea\lastrea`,
com o `venv` dentro dele. Os nomes das pastas e dos arquivos estão em inglês, com snake_case; dentro do código, as
funções, as variáveis e o texto da tela continuam em português.

```
C:\Lastrea\lastrea\           O REPOSITÓRIO
├── pyproject.toml            o projeto: o pacote, as dependências (lidas do requirements.txt) e o pytest
├── README.md · requirements.txt · .gitignore · .gitattributes · .env.example · .env.chat.example
├── venv\                     o ambiente Python (fora do Git)
├── src\lastrea\              O PACOTE (python -m lastrea sobe a Lastrea)
│   ├── __main__.py · start.py   SOBE A LASTREA: a API e o painel; pelo painel, o Ollama, o chat, o modo execução e a internet
│   ├── paths.py              onde fica cada coisa (a raiz, data\, o experimento, academic\)
│   ├── layers\               a arquitetura medalhão: Landing → Bronze → Silver → Gold; lakehouse\ e recapture\
│   ├── gates\                os portões: data.py (as camadas) e delivery\ (a resposta do LLM: V, C e P)
│   ├── lineage\              o quê, quando e onde: o registro (registry.py), a linhagem, o PROV e as amostras
│   ├── observability\        eventos, métricas, alertas e as avaliações 👍/👎
│   ├── diagnostics\          o catálogo de falhas: causa provável, sugestão e a ordem de correção
│   ├── governance\           a ficha das fontes, a LGPD, a retenção, a auditoria e o acesso
│   ├── serving\              a busca, o modelo, o caminho de uma resposta, a Lastrea (automático), a fila e o analítico
│   ├── api\ · chat\ · admin_panel\   as interfaces: para outros sistemas, para quem pergunta e para o engenheiro de dados
│   ├── configuration.py · frozen.py (a ponte para o congelado) · contracts.py
│   ├── domain\brokerage\     o que muda ao trocar de domínio: a política de dados e a Selic
│   └── operations\           o que o start.py usa: common, prepare, services (o painel liga) e sharing\
├── frozen_experiment\        O EXPERIMENTO, CONGELADO (nunca muda nem sai do lugar): o código que a plataforma importa e os dados
├── tests\                    todas as conferências: python tests\verify.py
├── data\                     o que a Lastrea grava: as consultas, os logs, o analítico, o lakehouse e a recaptura (fora do Git)
└── academic\                 O QUE A PLATAFORMA NÃO USA PARA FUNCIONAR (academic\README.md)
    ├── text\                 o TCC 24 (.pdf), a errata, a revisão, as notas e a fonte do texto
    ├── docs\                 o diário, as propostas, as decisões (adr\), os diagramas e onde estamos
    ├── research\             notebooks\, study2\ e study3\ (os congelados não saem do lugar: acham a raiz pela posição)
    ├── tools\                avulsas: a simulação da fila, a GPU, o Neo4j e o fluxograma
    └── history\              o que não se usa mais
```

Fora do repositório, em `C:\Lastrea\consultas`, ficam as capturas e os arquivos de consulta do Daniel (fora do Git).
Ficam **fora do Git**, e por isso não aparecem no GitHub: os segredos (`.env` e `.env.chat`), o registro das consultas
(`data\`), o `venv\`, a saída do build do texto e o ambiente do chat (em `%LOCALAPPDATA%\tcc-open-webui`).

| Pasta | O que é | Você roda alguma coisa aqui? | Explicação de cada arquivo |
|---|---|---|---|
| a raiz | a plataforma inteira | `python -m lastrea` | este arquivo |
| `frozen_experiment\` | o código e os dados que produziram os resultados do TCC; a plataforma importa as funções dele e lê a Gold e a gravação | não: só se lê (o `verify` roda o autoteste dele) | a seção 7 deste arquivo |
| `domain\brokerage\` | a política de dados (donos, recortes, vigências, retenção, limites dos alertas) e a Selic pela API do Banco Central | `python domain\brokerage\selic\selic.py atualizar` | `domain\brokerage\README.md` |
| `operations\` | o que o `start.py` usa: a preparação, os serviços que o painel liga e o compartilhamento | não: `python -m lastrea` | `operations\README.md` |
| `chat\` | o Open WebUI: o ambiente próprio, as contas e os casos da demonstração | não: o painel liga | `chat\README.md` |
| `tests\` | as conferências, do congelamento ao painel | `python tests\verify.py` | `tests\README.md` |
| `academic\text\` | o documento entregue, a errata, a revisão e a fonte | `python build.py`, na `academic\text\source` | `academic\text\README.md` |
| `academic\docs\` | o diário (doc 11), as notas do texto (12), onde estamos (13), o Fluxo 3D (31 a 33, e o 32 com cada mudança), as decisões (`adr\`) | não | `academic\docs\README.md` |
| `academic\research\notebooks\` | 7 cadernos (`.ipynb`) e o `equations.md` | os cadernos, no VS Code | `academic\research\notebooks\README.md` |
| `academic\research\study2\` | o protocolo pré-registrado, as perguntas novas geradas e o script da rodada | não, por enquanto (trabalho futuro) | `academic\research\study2\README.md` |
| `academic\tools\` | a simulação da fila, a medição da GPU, o grafo no Neo4j e o fluxograma | cada uma diz como | `academic\tools\README.md` |
| `academic\history\` | as versões anteriores do código e dos guias, e o README do pacote no TCC 18 | não | `academic\history\README.md` |

## 2. Como tudo se conecta

O dado anda num sentido só, de cima para baixo. Cada parte lê a de cima e nunca escreve nela:

```
 4 sites públicos (Receita, FGC, Tesouro Direto, B3), salvos em 11/10/2026
        │
        ▼
 frozen_experiment\  ── O EXPERIMENTO (congelado) ─────────────────────────────────────────────────────────────────
   base.py        a plataforma como foi medida: Landing → Bronze → Silver → Gold → Serving (busca, modelo, portões)
   avaliar.py     o laboratório: gabarito → divisão → τ na validação → resultado no teste
   dados\         o que cada etapa gravou: landing\ bronze\ silver\ gold\ laboratorio\
        │                                   │                                    │
        │ os números do teste               │ a Gold (só leitura)                │ tudo (só leitura)
        ▼                                   ▼                                    ▼
 academic\text\  O TEXTO           A LASTREA EM USO                         lineage\
   tcc_24.pdf                         chat (Open WebUI, porta 3000)            export_lineage.py → lineage.json
   os números vêm de                  → API (porta 8000) → fila                  │
   resultados_teste.json              → busca → modelo → portões                 ├──► academic\research\notebooks\
                                    painel (/admin) e Linhagem (/admin/fluxo) ◄──┼──► o painel e o Fluxo: o experimento
                                      grava só em data\                         └──► academic\tools\neo4j (o grafo)

 tests\  confere tudo isso, do congelamento ao painel: python tests\verify.py → "tudo ok"
```

**O caminho de uma pergunta**, do chat à resposta: o chat manda a pergunta à API; a consulta entra na fila (a mais
leve primeiro, com envelhecimento); a busca híbrida (BM25 + densa, fundidas pela RRF) devolve os trechos; os cinco
primeiros viram o contexto; o modelo responde (a gulosa, com temperatura 0); a validação confere o formato (V1), se o
trecho citado existe (V2) e se o valor está nele (V3); se ela aprovou, cinco amostras medem a consistência (C); se tudo
passou, o usuário recebe o valor com a fonte, e senão "Não encontrei" (com os links das fontes, se a pergunta é do
assunto da base, e a oferta da internet). Cada passo fica no registro, e o painel e a Linhagem o mostram.

## 3. Instalar e subir (Windows)

**O que precisa estar instalado:** Python 3.13 (marque "Add python.exe to PATH"), Git, Ollama (ollama.com/download) e
uns 12 GB livres. Opcionais: o VS Code com as extensões Python e Jupyter (os cadernos) e o Neo4j Desktop.

```powershell
git clone -b tcc18-plataforma https://github.com/Martonidaz/Lastrea.git C:\Lastrea\lastrea   # na primeira vez
cd C:\Lastrea\lastrea
python -m venv venv                               # o ambiente Python, dentro da pasta (fora do Git)
venv\Scripts\Activate.ps1                         # o terminal passa a mostrar (venv) no começo da linha
python -m pip install -e ".[dev]"                # o pacote lastrea e tudo o que o TCC usa, mais o ruff, o pytest e o pre-commit
python -m playwright install chromium             # o navegador dos testes do painel
pre-commit install                                # o ruff confere cada commit antes de ele entrar
ollama pull qwen2.5:3b                            # o modelo que responde (~1,9 GB)
ollama pull bge-m3                                # o modelo da busca densa (~1,2 GB)
python tests\verify.py                            # 3 a 5 min, sem o Ollama: tem de terminar em "tudo ok"
```

- **O `-e` do `pip install`:** instala o pacote "editável", apontando para `src\lastrea`: o que você muda no código vale na hora, sem reinstalar.
- **Por que `python -m pip`, e não só `pip`:** garante o pip do Python ativo (o do `venv`).
- **Se o Windows recusar o `Activate.ps1`:** rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **Por que esses dois modelos e nenhum outro:** são os do experimento congelado; outro modelo daria outras respostas.
- **Fora do Git, ao trocar de computador:** os dois `.env` (a chave da API e o segredo das sessões do chat) e a pasta
  `data\` (o registro das consultas). O `python -m lastrea` cria os dois (`.env` e `.env.chat`) na primeira vez.

**Para subir:** um comando, num terminal só (ADR-0018). Ele sobe a API no modo demonstração e abre o painel; em
**Operação › Serviços**, o painel liga o Ollama e o chat, passa a API para o modo execução e liga a internet (para a
Lastrea automático buscar no DuckDuckGo quando a pessoa pedir). O Ctrl+C fecha tudo.

```powershell
cd C:\Lastrea\lastrea; venv\Scripts\Activate.ps1
python -m lastrea atualizar                       # git pull, a instalação (se as dependências mudaram) e o verify
python -m lastrea                                 # a API e o painel (fica aberto; o Ctrl+C fecha tudo)
python -m lastrea --share                         # o mesmo, e o painel só de leitura pela internet
python -m lastrea.governance.access.password      # "esqueci a senha" (só com o login do chat ligado)
```

**Pelo Docker (doc 38, E6), o outro jeito de subir.** Com o Docker Desktop aberto, um comando sobe a mesma Lastrea em
quatro contêineres (o `compose.yaml` da raiz): o Ollama 0.40.6 (a versão do estudo 2), um que baixa só o modelo que
falta, a API e o painel, e o chat (Open WebUI 0.12.3). Ele usa os modelos que você já tem (a pasta do Ollama do
Windows: os mesmos *digests*) e a pasta do chat de hoje (a conta de administrador continua); tudo só neste computador
(127.0.0.1). Enquanto fica aberto, o notebook não suspende; o Ctrl+C para os contêineres, sem apagar nada.

```powershell
python -m lastrea docker                          # na 1ª vez, baixa as imagens do Ollama e do chat (alguns GB)
docker compose logs -f lastrea                    # num 2º terminal, se quiser ver a API
```

**A conferência automática (GitHub Actions, doc 38).** A cada push no `tcc18-plataforma` ou no `main`, e a cada pull
request para o `main`, o GitHub roda sozinho, numa máquina limpa, o `ruff` (o padrão do código) e o `verify` inteiro
num Windows com o Python 3.13 e exatamente o `requirements.txt` (sem o Ollama: os modelos rodam no notebook). O
resultado aparece como ✓ ou ✕ ao lado do commit, na aba **Actions** do repositório
(`.github/workflows/qualidade.yml`). É o "verificar de novo" do ciclo de DataOps (seção 2.2 do TCC), sem depender de
alguém lembrar de rodar.

O chat pede login: **a primeira conta criada é a do administrador**, e é você quem a cria (`chat\README.md`, seção 4).
O painel entra com essa conta, pelo link que o `start.py` abre ou pela chave da API (`OPENAI_API_KEY`, no `.env.chat`).

## 4. Cada seção do TCC 24 no repositório

| Seção do TCC 24 | O que ela diz | No código | Nos dados | Para estudar |
|---|---|---|---|---|
| Resumo, 1 e 1.1 | o problema, a pergunta, os objetivos e as hipóteses H1 e H2 | — | — | `academic/research/notebooks/01` |
| 2.1 Qualidade de Dados | dimensões, restrições declarativas, quarentena, reconciliação | `gates/data.py` | `frozen_experiment/dados/gold/` (a quarentena) | `academic/research/notebooks/04` |
| 2.2 Arquitetura de Dados e DataOps (Figura 2) | o medalhão, o lakehouse, o ciclo de DataOps | `layers/` | `landing/`, `bronze/`, `silver/`, `gold/` | `academic/research/notebooks/04` |
| 2.3 Linhagem, Observabilidade e Governança | o PROV (entidade, atividade, agente) | `lineage/` (o PROV de cada consulta: `lineage/prov.py`), `observability/`, `governance/` | `lineage/lineage.json` | o detalhe da consulta no painel |
| 2.4 O LLM como Fonte de Dados Não Confiável (Figura 3, Quadro 1, Equação 1) | gulosa e temperatura, alucinação, RAG, BM25, busca densa, RRF | `serving/search/` (`bm25.py`, `dense.py`, `hybrid_rrf.py`) | `bronze/buscas.jsonl` | `academic/research/notebooks/02`; `equations.md` §1 |
| 2.5 Consistência e Entropia Semântica (Quadro 2, Equações 2 a 4) | a entropia de Shannon, a semântica e o escore *s* | `gates/delivery/consistency.py`; as amostras de cada consulta, `lineage/samples.py` | `bronze/respostas.jsonl` | `academic/research/notebooks/03`; o cartão da Consistência no Fluxo 3D |
| 2.6 Métricas de Avaliação (Quadros 3 e 4, Equações 5 a 7) | P, R, F1, risco, AURC, *G*, custo, *bootstrap*, IC e *p* | `frozen_experiment/avaliar.py` e `selecao.py` | `laboratorio/resultados_teste.json` | `academic/research/notebooks/05`; "As medidas" no Fluxo 3D (tecla 4) |
| 2.7 Trabalhos Relacionados (Quadro 5) | plataformas de dados, barreiras de LLM e a Lastrea | — | — | `academic/docs/17_market_references.md` |
| 3.1 Delineamento e Requisitos | a DSR e os requisitos | — | — | `academic/docs/24_tcc18_proposal.md` |
| 3.2 A Plataforma Lastrea (Quadros 6 e 7, Figura 4) | os registros, os portões, a linhagem de uma resposta barrada | a pasta inteira; a fila em `serving/queue.py` | `data/` (o registro, fora do Git) | o Fluxo 3D |
| 3.3 A Instanciação no Domínio | as 4 fontes, as 112 unidades, as 106 perguntas | `domain/brokerage/`; `frozen_experiment/base.py` | `laboratorio/perguntas.jsonl`, `divisao.json` | `academic/research/notebooks/01` e `04` |
| 3.4 Ambiente de Execução e Reprodutibilidade | só CPU, o modelo quantizado, a semente e a ordem fixa | `frozen_experiment/tempos.py`; `academic/tools/gpu/` | os tempos em `bronze/respostas.jsonl` | `equations.md` §6 |
| 3.5 Desenho das Avaliações (Quadro 8, Equação 8) | as 5 configurações, o τ, H1 e H2, o tamanho da amostra | `avaliar.py` (`calibrar`, `avaliar`) | `laboratorio/tau.json` | `academic/research/notebooks/05` e `06` |
| 4.1 Rastreabilidade (Figura 5) | a cadeia completa e a origem dos 24 erros | `lineage/traceability.py` | `lineage/traceability.json` | `python lineage\explore.py pergunta p076` |
| 4.2 Portões da Entrega (Tabelas 1 e 2, Figura 6) | risco 0,453 → 0,375; H1 sustentada; *G* = 0,05 | `avaliar.py`, `selecao.py` | `laboratorio/resultados_teste.json`; o piloto, no doc 12 | `equations.md` §4 e §5 |
| 4.3 Discussão | o custo, o erro sistemático, o portão do papel do valor | `gates/delivery/value_role.py` (o protótipo) | `lineage/lineage.json` | `academic/research/notebooks/07` |
| 4.4 Limitações (Quadro 9) | as ameaças à validade | — | — | `academic/research/notebooks/06` |
| 5 Considerações Finais | as contribuições e a continuidade | a Lastrea em uso | — | a seção 6 deste arquivo |

**Os números do piloto têm três registros, e o texto usa um só.** O texto usa o doc 12, nota 4: o piloto julgado com
a regra do juiz de 14/10, com τ = 0,6, e Δ = −0,06. O `frozen_experiment/dados/laboratorio/resultados_piloto.json`
foi gravado antes dessa regra (dá Δ = 0,00) e fica como registro do que rodou em 13/10. O `lineage.json`
(`resumo.piloto`) recalcula o piloto pelas funções de hoje e pode diferir em uma resposta. Na dúvida, vale o doc 12.

**O TCC 24 entregue cita caminhos de antes:** `pesquisa/contas/EQUACOES.md` (hoje
`academic/research/notebooks/equations.md`), `operacao/ferramentas/fila/simulacao.json` (hoje
`academic/tools/queue/simulation.json`) e `plataforma/linhagem/linhagem.json` (hoje `lineage/lineage.json`). O texto
entregue não muda; esta frase é a ponte.

## 5. As regras do repositório

1. **O experimento está congelado.** Nada muda em `frozen_experiment/` (código, instrução, modelo, busca, τ, dados),
   nenhum arquivo é acrescentado ali, e o experimento não roda de novo (`base.py responder`, `avaliar.py avaliar`). O
   nível 0 do `tests/verify.py` confere o SHA-256 de cada arquivo contra o `tests/freeze.json`.
2. **Os números do texto** vêm de `frozen_experiment/dados/laboratorio/resultados_teste.json` (o teste) e do doc 12 (o
   piloto). Os cadernos e a visão "As medidas" refazem as contas e param se algum número divergir.
3. **O sistema decide igual ao experimento:** o `tests/test_system.py` confere, nas 106 perguntas. Mudar o código
   pede um teste antes, e esse não pode quebrar.
4. **O texto tem uma fonte só:** o `academic/text/source/content.txt`; o `.pdf` é gerado e nunca editado à mão.
5. **Um sentido só.** Cada parte lê a de cima e nunca escreve nela.
6. **Segredos fora do Git** (`.env`, `data/`), e a organização é fictícia: nenhum dado de empresa.
7. **Antes de cada push:** `python tests\verify.py` em "tudo ok" e `git status` sem segredo. Comece com `git pull`
   (o chat do Claude também faz commits) e termine com `git push`.

## 6. Depois da defesa: onde entra cada ideia

| Ideia | Onde entra |
|---|---|
| Um classificador que decide se o Qwen busca na base ou na internet (pedido do Daniel, 21/11) | hoje a Lastrea (automático) passa toda pergunta pelo caminho do TCC e decide "do assunto ou não" pela nota BM25 mais alta (`serving/answer/conversation.py`, `LIMIAR_ASSUNTO`; ADR-0019). O classificador entra antes da busca, em `conversation.responder_automatico`: um modelo pequeno (ou o embedding da pergunta contra o centroide da base) treinado com as perguntas do registro, que já guarda a `nota_assunto` de cada consulta; medido como os controles, com um gabarito de perguntas do assunto e de fora |
| Uma busca nova (um reranqueador, SPLADE, ColBERT) | um arquivo em `serving/search/` com uma classe que tenha `nome`, `descricao` e `buscar(pergunta, n)`, uma linha no registro de buscas e uma variante em `configuration.py`: ela aparece no seletor do chat |
| Um controle melhor | começado: `gates/delivery/value_role.py`, o papel do valor da conclusão do TCC, com três regras auditáveis e os testes escritos antes (`tests/test_value_role.py`); nas 106 perguntas, barra 16 dos 20 erros do tipo "valor de outra pergunta" sem barrar nenhuma das 34 respostas certas, mas o efeito de verdade só se mede num conjunto novo (o estudo 2). Um controle segue o contrato `Controle` (`contracts.py`) |
| Ver, incluir e retirar fontes pelo painel | chamar as etapas `bronze`, `silver` e `gold` a partir do painel, com uma cópia da base (o experimento continua congelado) |
| A linhagem em grafo no painel | o Neo4j (`academic/tools/neo4j`) atrás de uma rota do painel |
| Login do painel por Google ou Microsoft | o OIDC no lugar da chave da API |
| Databricks | `layers/`: uma classe com os mesmos métodos lendo tabelas Delta no Unity Catalog, num workspace pessoal (Free Edition), nunca no da empresa |

## 7. O experimento congelado (`frozen_experiment/`)

| Arquivo | O que é |
|---|---|
| `base.py` | a plataforma como foi medida, por camada: ingestão (Landing e Bronze), unidades (Silver), quarentena e índice (Gold), busca, resposta e portões; a plataforma importa as funções dele (`frozen.py`) |
| `avaliar.py` | o laboratório: julgar contra o gabarito, métricas, *bootstrap*, dividir, calibrar o τ, avaliar o teste |
| `selecao.py` | a predição seletiva: AURC, *G* e o teste de permutação |
| `conferir.py` | a conferência **automática** do gabarito, nos originais da Landing (a humana é a `lineage/check_answer_key.py`) |
| `grafico.py` · `tempos.py` | a figura de risco e cobertura de 15/10 e os tempos da rodada (o `tempos.py` pode rodar: só lê) |
| `test_base.py` | o autoteste, com um LLM falso que planta alucinações conhecidas (o nível 1 do `verify`) |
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

## 8. O repositório e os ramos

O Git é o **github.com/Martonidaz/Lastrea** (privado). Ele começa do estado da pasta TCC em 18/10/2026; a história
anterior, com o congelamento do protocolo, continua no repositório Faculdade, onde a tag `protocolo-congelado` aponta
para o commit `d14863c` (15/10, 23h15). **A tag fica só no disco:** o GitHub recusa o histórico dela (três `.zip` de
outra disciplina acima de 100 MB). Por isso a prova do congelamento mora também aqui: os SHA-256 dos 31 arquivos do
experimento estão em `tests/freeze.json`. Para refazer: `python tests\check_freeze.py --faculdade "<a pasta do
repositório Faculdade>"`.

| Ramo | O que tem |
|---|---|
| `main` | o TCC 24 entregue (PR #19, de 07/11); recebe o `tcc18-plataforma` por *pull request* a cada lote terminado com o `verify` em "tudo ok" |
| `tcc18-plataforma` | o ramo de trabalho |
| `tcc16-objetividade` | guardado: as pastas onde o protocolo do estudo 2 as congelou (`experimento/`, `experimento2/`, `sistema/`) |

O TCC 15 impresso fica na tag `tcc15-impresso` (commit `4a78c55`). O `.gitattributes` desliga a conversão de fim de
linha: cada arquivo vai para o Git byte a byte, porque o manifesto da Bronze guarda o SHA-256 de cada original.

## 9. As reorganizações

| Quando | O quê |
|---|---|
| 07/11/2026 | os guias e os scripts da raiz foram para `academic/history/raiz/` |
| 18/11/2026 | os nomes em inglês, com snake_case (`plataforma/` → `lastrea/`, `servico/` → `serving/`…; a tabela completa em `academic/docs/37_en_us_reorganization.md`), e os cinco passos de subir viraram o `start.py` (ADR-0018) |
| 22/11/2026 | **o repositório é a pasta `lastrea`** (`C:\Lastrea\lastrea`), com o `venv` dentro: o código saiu de `lastrea/` para a raiz, sem mudar nenhum import; o texto ficou só com o TCC 24, a errata, a revisão e as notas (as versões 12 a 23 continuam no histórico do Git); o README do pacote (TCC 18) foi para `academic/history/README_plataforma_tcc18.md` |
| 23/11/2026 | **o layout `src`** (doc 38, "nenhuma gambiarra"): o pacote em `src/lastrea`, instalado com `pip install -e .`; `lastrea.paths` sabe onde fica cada coisa; a Lastrea sobe com `python -m lastrea`, de qualquer pasta; o `chat/.env` vira `.env.chat` (a migração é automática, na primeira subida); o lakehouse e a recaptura gravam em `data/`; o congelado e `academic/` não saem do lugar |

Os documentos numerados de `academic/docs/` e o `academic/history/` guardam os caminhos de quando foram escritos: são
o registro. Num deles, `src/lastrea/api/app.py` quer dizer, hoje, `api/app.py` desta pasta (ou `C:\Lastrea\lastrea\api\app.py`).

## 10. Licença e como citar

Copyright © 2026 Daniel Marton Barbosa.

- **O código:** [AGPL-3.0 ou posterior](LICENSE). Pode usar e modificar, desde que mantenha a autoria e publique o
  código das suas mudanças sob a mesma licença, mesmo quando o sistema só é oferecido pela internet.
- **O texto do TCC, as figuras e os slides:** [CC BY-NC-ND 4.0](academic/LICENSE). Pode compartilhar com crédito, sem uso
  comercial e sem versões modificadas.
- **O que é de terceiros:** está no [NOTICE](NOTICE).

Para citar, use o botão "Cite this repository" do GitHub, que lê o [CITATION.cff](CITATION.cff).
