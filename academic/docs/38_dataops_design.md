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
| **A. Por etapas, no lugar** | A estrutura de pastas fica; cada etapa (abaixo) termina com tudo verde e o `start.py` funcionando. Os testes passam para o pytest um a um, e o `verify` chama o pytest para os já convertidos | Mais lenta que reescrever do zero, mas a cada noite há uma Lastrea que funciona | **escolhida** (recomendada) |
| B. Reescrever de uma vez num layout novo (`src/lastrea/...`) | Um ramo novo, tudo movido e reescrito, uma troca só no fim | Mais "limpa" no papel; quebra os caminhos citados no texto do TCC, nos cadernos e nos docs, e deixa a Lastrea sem funcionar até o fim, a 7 dias da defesa | descartada |
| C. Só o Actions | O mínimo | O dia a dia continua manual: não atende o pedido | descartada |

## 5. As etapas (A), na ordem

| # | Etapa | O que entrega | Pronto quando |
|---|---|---|---|
| E1 | **A fundação** | `pyproject.toml` (o projeto, o ruff e o pytest num lugar só); o ruff com as regras E, F, I, B, UP e SIM; as correções automáticas; um gancho de pre-commit que roda o ruff antes de cada commit | `ruff check` e `ruff format --check` limpos fora dos congelados; `verify` em "tudo ok" |
| E2 | **O GitHub Actions** | `.github/workflows/qualidade.yml`: no push do ramo de trabalho e no pull request para o `main`, três trabalhos: o ruff (Linux); o `verify` sem o Ollama (Windows, Python 3.13, o `requirements.txt` exato, o Chromium do Playwright); e a montagem das imagens do Docker (Linux, a partir da E5). Em caso de falha, o registro e as telas ficam como artefato | o ✓ verde no commit, no GitHub |
| E3 | **As Rodadas** | Um executor de rodadas (`operations/rounds.py`): uma lista fechada do que pode rodar (o Mistral no estudo 1; gerar, paráfrases, 2º conferente e avaliar do estudo 3; a recaptura; a Selic). Antes: confere o Ollama (liga, se for o nativo) e baixa o modelo que faltar. Durante: em segundo plano (fechar a janela não derruba), impede o notebook de suspender, mostra o progresso pelo diário e o registro. Depois: repete as chamadas que falharam até o diário ter todas (no máximo 3 passadas), e só então dá a rodada por terminada; assim o defeito do `estudo3.py` não chega ao resultado. No painel, Operação › **Rodadas**: começar, acompanhar, cancelar; cada ação na auditoria. A conferência humana (`estudo3.py conferir`) continua no terminal: é você lendo | uma rodada de teste com dublê do Ollama: começa, cai no meio, retoma e termina com 100% |
| E4 | **Um comando para atualizar** | `python start.py atualizar`: `git pull --ff-only`, `pip install -r requirements.txt` e o `verify`, parando no primeiro erro, com o que fazer | o teste com um repositório de mentira |
| E5 | **O Docker** | `docker-compose.yml` com quatro serviços: o **ollama** (imagem oficial, versão fixa, os modelos num volume), a **api** (o painel e a API; `Dockerfile` com Python 3.13 e o `requirements.txt`), o **chat** (a imagem oficial do Open WebUI, a mesma 0.12.3, com a sua pasta `dados` montada, para a sua conta continuar) e o **executor** das rodadas (a mesma imagem da api, na rede do ollama). Um serviço de uma vez só baixa os cinco modelos (~18 GB). Cada serviço com verificação de saúde e `restart: unless-stopped`: fechar uma janela não derruba nada. `python start.py docker` sobe tudo e impede a suspensão enquanto houver rodada | `docker compose up` no seu notebook: o painel, o chat e uma pergunta respondida pelo qwen2.5:3b |
| E6 | **O pytest** | Os 35 testes reescritos como funções do pytest, com *fixtures* para o que hoje é preparação no topo do arquivo, e marcas (`navegador`, `lento`); o `verify` passa a ser: o nível 0 (o congelamento), o teste congelado do experimento como está, os cadernos e `pytest`. Nenhuma conferência some: a contagem de `assert` antes e depois vai no doc 32 | `pytest -q` verde, local e no Actions |
| E7 | **O Terraform** | `infra/github/`: o provedor do GitHub declara as regras do repositório (o `main` só aceita pull request com o Actions verde). Você roda `terraform apply` com um token seu | `terraform plan` sem diferença depois do `apply` |

**Calendário.** Seg 23 (noite): E1 e E2. Ter 24: E3 e E4. Qua 25: E6. Qui 26: E5 e E7; à noite, o ensaio técnico decide
por onde a demonstração sobe (o Docker, se passar no roteiro do doc 16 inteiro; senão, o `start.py`, com o Docker
mostrado como "rodar em outra máquina"). Sex 27 a dom 29: código congelado, ensaios.

**A ordem** põe primeiro o que protege o resto (E1, E2: tudo o que vier depois já é conferido a cada push) e o que
você usa todo dia (E3, E4); o pytest antes do Docker porque o Docker roda os mesmos testes.

## 6. Decidido pelo Daniel

- A automação mora no painel (opção 2 de 23/11, 17h40), com o GitHub Actions; Terraform, Docker, pytest e ruff onde
  fizerem sentido; reescrever se der mais qualidade.
- Baixar de novo os modelos para os contêineres é aceitável.

## 7. Chamadas minhas (para o Daniel conferir)

- A abordagem A, e não reescrever de uma vez (seção 4).
- O Terraform só para o GitHub: é a única infraestrutura que a Lastrea tem fora do notebook.
- O chat no Docker usa a sua pasta `dados` atual (montada), e não uma nova: a conta continua.
- O executor de rodadas tem uma lista fechada; não roda comando livre vindo do painel.
- A GPU fica de fora do contêiner (no Windows, com a GPU Intel, o Ollama roda na CPU, como hoje).

## 8. O que fica para quem constrói

Os nomes internos, a forma da fila das rodadas (uma tabela SQLite em `data/`), as versões exatas das imagens (fixadas
pelo *digest*), o conjunto final de regras do ruff dentro de E, F, I, B, UP e SIM.
