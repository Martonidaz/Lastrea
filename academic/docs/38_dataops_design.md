# 38. A Lastrea que se opera sozinha: o desenho do DataOps (23/11/2026)

**Pedido do Daniel (23/11, 17h27 a 17h44).** "Tive que fazer manualmente muitas etapas; pensando em DataOps, deveriam
ser automatizadas." Automatizar tudo o que for possível, com o que for preciso (GitHub Actions, Terraform, Docker,
pytest, ruff), reescrevendo código e testes se isso der mais qualidade, portabilidade, organização, limpeza e
robustez. Começar agora. A apresentação é **segunda, 30/11, às 21h**.

## 1. Por quê

O TCC (seção 2.2) define o DataOps como a disciplina do DevOps aplicada aos dados: testes automáticos e entregas
pequenas e frequentes, num ciclo que termina em "verificar de novo" (Figura 2). Hoje esse "verificar de novo" depende
de alguém lembrar de rodar o `verify`, e cada rodada de estudo depende de quatro janelas e de nenhuma delas ser
fechada. Em 23/11 isso custou: o erro da DuckDB só apareceu no notebook (a nuvem tinha outra versão); a rodada do
Mistral caiu duas vezes porque o Ollama morreu junto com a janela do `start.py`; e o `estudo3.py` conta como
"conferida" uma chamada que falhou.

## 2. Objetivos, não objetivos, anti-objetivos

| | |
|---|---|
| **Objetivos** | (1) Nenhum passo manual repetido: atualizar, subir, rodar um estudo e verificar viram um comando ou um botão. (2) Cada push conferido numa máquina limpa, com o resultado no GitHub. (3) A Lastrea sobe igual em qualquer computador com o Docker. (4) Código e testes num padrão de mercado: `pyproject.toml`, ruff, pytest. |
| **Não objetivos** | Rodar os modelos no GitHub (sem GPU, e um 7B na CPU do Actions levaria horas); nuvem para a Lastrea (decisão do Daniel: nada vai para fora); mudar o texto do TCC nesta tarefa (é do chat, depois). |
| **Anti-objetivos** (falha, mesmo funcionando) | Tocar num arquivo congelado (o experimento, o estudo 2, o `estudo3.py` e o `avaliar3.py`, os do fecho): o nível 0 acusa. Mudar uma decisão da Lastrea nas 106 perguntas (`test_system`). A demonstração de 30/11 depender de algo que não foi ensaiado. Ferramenta só de enfeite: cada uma precisa responder "o que ela faz aqui?". |

## 3. Restrições

- Os congelados não mudam, nem por formatação: o ruff e a reescrita dos testes os excluem pela lista dos
  `congelamento*.json`.
- O experimento e os estudos procuram o Ollama em `localhost:11434` (`frozen_experiment/base.py`, congelado). No
  Docker, o que roda um estudo divide a rede do contêiner do Ollama (`network_mode: service:ollama`); assim o
  `localhost` de dentro é o Ollama, sem mudar o congelado.
- Nada da internet em tempo de execução: as imagens e os modelos baixam na instalação; as portas só em `127.0.0.1`; a
  CSP do painel não muda; texto da API só por `textContent`.
- Sem contas nem senhas pelo Daniel: o token do Terraform é ele quem cria e usa.
- Cada etapa termina com o `verify` em "tudo ok", commit pequeno e as linhas no doc 32.
- Código congelado a partir de **sexta, 27/11**: de 27 a 29 só ensaio.

## 4. As abordagens

| | Como | Troca | |
|---|---|---|---|
| A. Por etapas, no lugar | A estrutura de pastas fica; cada etapa termina verde | Sobram os 62 arquivos que ajustam `sys.path` ou contam pastas à mão (gambiarra) | descartada pelo Daniel |
| **B. Layout novo (src)** | O pacote vai para `src/lastrea/`, instalado com `pip install -e .`; os testes, o Docker, a infraestrutura e o Actions ganham pastas próprias; os caminhos, os docs e os cadernos são atualizados; a errata registra a mudança | Um dia de mudança antes do resto; depois, tudo mais simples (Docker, Actions, pytest) | **escolhida** (Daniel, 23/11, 17h52: "nenhuma gambiarra") |
| C. Só o Actions | O mínimo | O dia a dia continua manual | descartada |

**As duas travas do layout novo.** (1) O `estudo3.py` e o `avaliar3.py` congelados importam `lastrea.configuration`,
`lastrea.frozen`, `lastrea.layers`, `lastrea.serving.answer.respond`, `lastrea.serving.search`,
`lastrea.serving.models.ollama`/`roles` e `lastrea.gates.delivery.validation`/`value_role`, e acham a raiz com
`parents[3]`: os **nomes dos módulos não mudam** (só o lugar, `src/lastrea/`), e `frozen_experiment/` e `academic/`
**não se movem**. O `sys.path` que o `avaliar3.py` insere fica inofensivo: um pacote regular instalado vence uma pasta
sem `__init__.py`. (2) O estudo 2 congelado já só roda no ramo `tcc16-objetividade` (o `avaliar2.py` procura
`experimento/`); nada muda para ele.

```
lastrea/                 (o repositório)
  src/lastrea/           o pacote: api, admin_panel, chat, serving, gates, layers, lineage, observability, ...
  tests/                 o pytest
  frozen_experiment/     não se move (congelado)
  academic/              não se move (research, docs, text)
  docker/                os Dockerfile; docker-compose.yml na raiz
  infra/github/          o Terraform
  .github/workflows/     o Actions
  pyproject.toml         o projeto, o ruff e o pytest
```

## 5. As etapas, na ordem

| # | Etapa | O que entrega | Pronto quando |
|---|---|---|---|
| E0 | **O layout novo** | `git mv` do pacote para `src/lastrea/`; `pyproject.toml` com o pacote e as dependências; `pip install -e .`; fim dos ajustes de `sys.path` e das contagens de pastas fora dos congelados (os caminhos de dados vêm de um módulo só, `lastrea.paths`); docs, README, cadernos e roteiro atualizados | `verify` em "tudo ok"; `grep` sem `sys.path` fora dos congelados |
| E1 | **ruff** | regras E, F, I, B, UP e SIM no `pyproject.toml`; as correções; o pre-commit | `ruff check` e `ruff format --check` limpos fora dos congelados |
| E2 | **GitHub Actions: a qualidade** | `qualidade.yml`: o ruff (Linux), o `verify` sem o Ollama (Windows, Python 3.13), a montagem do Docker (depois da E5); artefatos na falha | ✓ verde no GitHub |
| E3 | **As Rodadas** | o executor (`lastrea.operations.rounds`): lista fechada (o Mistral no estudo 1; gerar, paráfrases, 2º conferente e avaliar do estudo 3; a recaptura; a Selic); confere e liga o Ollama, baixa o modelo, roda em segundo plano, impede a suspensão, repete as chamadas que falharam até 100% (no máximo 3 passadas); Operação › Rodadas no painel, com auditoria. A conferência humana fica no terminal | uma rodada com dublê do Ollama: cai no meio, retoma, termina com 100% |
| E4 | **`start.py atualizar`** | `git pull --ff-only`, `pip install -e .` e o `verify`, parando no primeiro erro | teste com um repositório de mentira |
| E5 | **O pytest** | os 35 testes reescritos com *fixtures* e marcas (`navegador`, `lento`); o `verify` vira o nível 0, o teste congelado do experimento, os cadernos e `pytest`; a contagem de `assert` antes e depois no doc 32 | `pytest -q` verde, local e no Actions |
| E6 | **O Docker** | ollama, api, chat (Open WebUI 0.12.3, com a pasta `dados` do Daniel montada) e o executor (na rede do ollama, por causa do `localhost` congelado); um serviço baixa os modelos; saúde e `restart: unless-stopped`; portas só em `127.0.0.1`; `python start.py docker` | `docker compose up` no notebook: painel, chat e uma pergunta respondida |
| E7 | **GitHub Actions: o TCC** | a cada mudança no `content.txt`: gerar o .docx e o .pdf, conferir o limite de páginas, as citações e os números contra os resultados, o PDF como artefato; uma tag cria o *release* (o PDF, as imagens, o relatório do `verify`) | o PDF baixado do Actions igual ao gerado no notebook |
| E8 | **GitHub Actions: a operação e a segurança** | a recaptura diária agendada, que abre uma *issue* quando uma fonte muda; o Dependabot, o pip-audit, o gitleaks e o Trivy; o teste de fumaça semanal com o qwen2.5:3b na CPU (a p076 pela Lastrea inteira) | cada um rodou uma vez, verde |
| E9 | **O Terraform** | `infra/github/`: o `main` só aceita pull request com o Actions verde; o Daniel roda com um token dele | `terraform plan` sem diferença depois do `apply` |

**Calendário.** Seg 23: E0, E1, E2. Ter 24: E3, E4. Qua 25: E5. Qui 26: E6, E7, E8, E9; à noite, o ensaio técnico
decide por onde a demonstração sobe. Sex 27 a dom 29: código congelado, ensaios.

**Fora, de propósito:** um *runner* do Actions no notebook disparando os estudos (repete as Rodadas e daria ao GitHub
acesso à máquina).

## 6. Decidido pelo Daniel

- A automação mora no painel (opção 2 de 23/11, 17h40), com o GitHub Actions; Terraform, Docker, pytest e ruff onde
  fizerem sentido; reescrever se der mais qualidade.
- O layout novo (B), com os caminhos, docs e cadernos atualizados e a mudança na errata; nenhuma gambiarra (17h52).
- Começar já (17h52).
- Baixar de novo os modelos para os contêineres é aceitável.

## 7. Chamadas minhas (para o Daniel conferir)

- Os nomes dos módulos ficam (só o lugar muda), por causa dos congelados do estudo 3.
- O que o Actions automatiza além da qualidade (E7, E8), e o que fica de fora (o *runner* no notebook).
- O Terraform só para o GitHub: é a única infraestrutura que a Lastrea tem fora do notebook.
- O chat no Docker usa a sua pasta `dados` atual (montada), e não uma nova: a conta continua.
- O executor de rodadas tem uma lista fechada; não roda comando livre vindo do painel.
- A GPU fica de fora do contêiner (no Windows, com a GPU Intel, o Ollama roda na CPU, como hoje).

## 8. O que fica para quem constrói

Os nomes internos, a forma da fila das rodadas (uma tabela SQLite em `data/`), as versões exatas das imagens (fixadas
pelo *digest*), o conjunto final de regras do ruff dentro de E, F, I, B, UP e SIM.

## 9. Situação em 23/11, 20h30, e o que fica para o Daniel

| Etapa | Situação | Commits |
|---|---|---|
| E0 a E2 | feitas | `e8b7d87`, `11982b4`, `35981c9`, `78c075c` |
| E3, as Rodadas | feita | `e4c5f3f` |
| E4, `python -m lastrea atualizar` | feita | `6a63e71` |
| E5, o pytest | feita | `69713ea` |
| E6, o Docker | feita; falta subir no notebook com os modelos | `39a2775` |
| E7, o texto no Actions | feita (runner fixo no Ubuntu 24.04: o LibreOffice 26.2 dá 31 páginas) | `8a16ecc`, `ee71201`, `108ba7d` |
| E8, a operação e a segurança | feita; a fumaça e a recaptura rodaram uma vez | `8a16ecc`, `ee71201` |
| E9, o Terraform | escrito e validado; a proteção do `main` precisa do plano Pro | `1b0ea6a` |

Duas chamadas minhas, além das da seção 7: o Ollama do Docker monta a pasta de modelos do Windows (os mesmos digests,
nada a baixar) em vez de baixar de novo; e o Terraform não cuida do repositório inteiro (`github_repository`), só do
que não arrisca apagar nada.

**Só o Daniel pode fazer** (na ordem):
1. No notebook: `python -m lastrea atualizar`; depois, uma vez, `python -m pip install -e ".[dev]"`,
   `python -m playwright install chromium` e `pre-commit install`.
2. O estudo 1 com o Mistral pela Operação › Rodadas (o painel liga o Ollama e retoma de onde parou).
3. A conferência humana do estudo 3 e o selo.
4. O Docker no notebook: `python -m lastrea docker` (na 1ª vez baixa as imagens, alguns GB) e uma pergunta pelo chat.
5. Decidir sobre o GitHub Pro (gratuito pelo Student Developer Pack) e rodar o Terraform com um token dele
   (`infra/github/README.md`).
6. Decidir se e quando abrir o pull request do `tcc18-plataforma` para o `main`: o agendamento da recaptura e da
   fumaça e o Dependabot só passam a valer no `main`.
7. Qui 26/11 à noite, o ensaio técnico: pelo Docker ou pelo `python -m lastrea`.

**24/11, 1h: a decisão do Daniel sobre o navegador no Windows do GitHub (opção 1).** Os dois testes que abrem o
Chromium (`test_panel_browser` e `test_flow_3d`) saíram do job do Windows e ganharam um job próprio em Linux
(`navegador`), onde passam sempre; o job do Windows roda o resto (`verify.py -m "not navegador"`). Juntos, os dois
jobs rodam tudo (75 + 2 testes, mais os 5 do estudo 2 pulados). O navegador no Windows passa a ser conferido pelo
verify do notebook, antes do ensaio. O Terraform exige os quatro jobs. As outras opções eram continuar corrigindo um
ponto por vez (cinco corrigidos em 23/11, e cada execução revelava outro) ou deixar o ✕; ficam para depois da defesa.
**24/11, 1h39: o Daniel decidiu ficar no GitHub gratuito** (antes tinha dito que pediria o Student Developer Pack).
A proteção do `main` fica escrita no Terraform e desligada (`proteger_main = false`); o `main` continua recebendo o
ramo de trabalho só por pull request, por combinação e não por regra do GitHub. O `terraform apply` com a proteção
desligada ainda vale para o resto (só as actions do GitHub e o rótulo da recaptura).
