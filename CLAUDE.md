# CLAUDE.md: as instruções do Claude para o repositório Lastrea

Este arquivo **não é documentação do TCC**: é o que o Claude Code lê sozinho ao abrir esta pasta (e o que o chat do
Claude segue ao trabalhar no repositório). Para o Daniel, o mapa é o `README.md`, e o passo a passo, o
`COMO_EXECUTAR.md`.

## O projeto

O TCC do Daniel Marton Barbosa (Engenharia de Computação, último semestre): **Lastrea: Plataforma de Qualidade de
Dados com Rastreabilidade da Fonte à Resposta de um Modelo de Linguagem** (TCC 18, 05/11/2026, doc 24; o texto **entregue à banca é o TCC 24**, de 06/11; docs/25). **Desde 06/11, 23h55, o foco é entender o TCC, organizar os diretórios e melhorar o painel; o estudo 2 é trabalho futuro**. A
documentação é entregue **até 17/11/2026**. A **Lastrea** é uma plataforma de qualidade de dados: registra a linhagem
de cada dado, da fonte à resposta de um LLM local, e o submete a portões de qualidade em cada camada, para o engenheiro
de dados localizar o que falhou, quando e onde. A corretora (fictícia) é o domínio de aplicação (`dominio/corretora/`).
Os conceitos e os nomes: `COMECE_AQUI.md`, seção 0, e `CONTEXT.md`, seção 1.1.

- O mapa das pastas e de como tudo se conecta: `README.md`. O que está pronto e o que falta: `docs\13_ONDE_ESTAMOS.md`.
- O diário e as decisões: `docs\11_PIVO_BASE_DE_CONHECIMENTO.md`.
- O Git: github.com/Martonidaz/Lastrea (privado, ramo `main`); a pasta oficial é `C:\Lastrea` (desde 30/10; antes,
  no OneDrive), com o ambiente Python em `C:\Lastrea\venv`.

## Regras que não mudam

- **O protocolo está congelado** na tag `protocolo-congelado` (commit `d14863c` do repositório Faculdade, 15/10/2026).
  Nunca altere nada na pasta `pesquisa\estudo1\` (código, instrução, modelo, busca, τ, dados), nem acrescente um arquivo
  nela, e não rode o experimento de novo (`base.py responder`, `avaliar.py avaliar`). O nível 0 do
  `testes\verificar.py` confere o SHA-256 de cada arquivo contra o `testes\congelamento.json`.
- Os números do texto vêm de `pesquisa\estudo1\dados\laboratorio\resultados_teste.json` (o teste) e do doc 12 (o piloto).
- O texto tem **no máximo 30 páginas**, do título às referências (25 desde 23/10/2026; 30 desde 06/11/2026), e o
  documento entregue **não tem glossário** (decisão de 06/11): cada termo é definido no próprio texto. Edite só o `texto\fonte\conteudo.txt` (a marcação
  está na 1ª linha; os sinais matemáticos têm espaço não separável em volta) e regenere (`texto\LEIA-ME.md`). Nunca
  edite o `.docx` nem o `.pdf` à mão.
- O sistema não pode decidir diferente do experimento: o `testes\test_sistema.py` confere, nas 106 perguntas.
- A organização é fictícia: nenhum dado de empresa. Nada vai para o Google Drive, **exceto o texto do TCC** (decisão do
  Daniel em 29/10: o `.docx` gerado, para ler e receber comentários; a fonte continua sendo o `conteudo.txt`, e os
  comentários voltam para ele à mão). Databricks, se um dia, só num workspace pessoal (Free Edition).
- Segredos ficam fora do Git: `.env`, `plataforma\dados\` (perguntas e e-mails), `pacotes\`. Não crie contas nem digite
  senhas pelo Daniel: a primeira conta do chat, a do administrador, é ele quem cria.
- Explique em português e em detalhe, linha a linha: o Daniel quer aprender, e a base de matemática é fraca.
- Antes de dizer que terminou, rode `python testes\verificar.py`: tem de terminar em **"tudo ok"**.

## Comandos (em `C:\Lastrea`, com o ambiente `venv\Scripts\Activate.ps1` ativo, Python 3.13)

```powershell
python -m pip install -r requirements.txt           # tudo o que o TCC usa (o chat tem um ambiente próprio)
python testes\verificar.py                          # o congelamento e os quatro níveis, 3 a 5 min, sem o Ollama
python operacao\1_preparar\preparar.py              # subir a Lastrea: 5 passos, um por pasta (operacao\LEIA-ME.md)
python operacao\2_ollama\conferir_ollama.py         #   2. o Ollama e os modelos
python operacao\3_api\subir_api.py                  #   3. a API (fica aberta; --reproducao: sem o Ollama)
python operacao\4_chat\subir_chat.py                #   4. o chat (fica aberto)
python operacao\5_abrir\abrir_navegador.py          #   5. o navegador no chat e no painel
python -m plataforma.governanca.acesso.senha                      # "esqueci a senha" do chat
python plataforma\linhagem\explorar.py pergunta p076
cd texto\fonte; python build.py; python medir.py; python conferir_citacoes.py; cd ..\..   # o texto
```

## Onde mexer

| Pasta | Pode mudar? |
|---|---|
| `pesquisa\estudo1\` | **nunca** (congelada) |
| `plataforma\` | sim, com teste antes (como o `testes\test_papel.py`); o `test_sistema.py` não pode quebrar; **exceto os 17 do fecho do estudo 2 (abaixo)** |
| `operacao\` | sim: os cinco passos de subir a Lastrea; só chamam o que existe em `plataforma\` (`testes\test_executar.py`) |
| `operacao\ferramentas\` | sim; elas só leem o experimento e nunca gravam nele |
| `pesquisa\contas\` | os cadernos (`.ipynb`) e o `EQUACOES.md`; cada caderno confere os números oficiais com `assert` |
| `testes\` | sim; um teste novo entra na lista do nível 4 do `verificar.py` |
| `texto\fonte\` | só o `conteudo.txt` (e as figuras e equações, com os scripts de lá) |
| `docs\` | o chat do Claude cuida; o Claude Code só acrescenta o "Andamento" no doc 11 |
| `historico\` | não: é o registro do que veio antes |
| `pesquisa\estudo2\` | o estudo 2 (protocolo aprovado em 24/10): o `congelamento.json` e o `PROTOCOLO.md` não mudam; a seção 9 do protocolo registra desvios |
| `plataforma\camadas\lakehouse\` | sim: o L1 (tabelas Delta + DuckDB); só lê o experimento |
| `plataforma\camadas\recaptura\` e `dominio\corretora\selic\` | sim: o R1 e o R2; gravam só nelas e nas tabelas do lakehouse |
| `pesquisa\estudo2\avaliar2.py` | **não** (congelado em 26/10, antes da rodada única) |
| os 17 arquivos do fecho do estudo 2 | congelados **no ramo `tcc16-objetividade`**, em `sistema\` (os 5 de `experimento2\congelamento.json` e os 12 de `testes\congelamento_fecho_estudo2.json`), até a avaliação do estudo 2; neste ramo eles já mudaram de caminho e de importações, e o `verificar.py` pula os testes do estudo 2 |

## Quem faz o quê

O Claude Code roda no computador do Daniel; o chat do Claude roda na nuvem e grava no repositório pelo GitHub (ou
na pasta, pela ponte com o app). Ficam com o **Claude Code** as tarefas que precisam do Windows, do Ollama, da GPU,
do Neo4j Desktop ou do Git local:

1. **A Lastrea no Windows, com o modelo de verdade** (pendência 21): os cinco passos de `operacao\`, seguindo o
   `COMO_EXECUTAR.md`, seção 4; o Daniel cria a conta de administrador no chat. Se algo falhar, o log está em
   `plataforma\dados\api.log`, `chat.log` e `ollama.log`.
2. **GPU** (pendência 16, opcional): `python operacao\ferramentas\gpu\comparar_processadores.py medir` (~35 a 50 min) e depois
   `... comparar operacao\ferramentas\gpu\medicoes\gpu_AAAAMMDD-HHMM.jsonl`. Só mede; o TCC continua com os números da CPU.
3. **Neo4j** (pendência 16, opcional): instância local no Neo4j Desktop, depois
   `python operacao\ferramentas\neo4j\carregar.py --senha SUA_SENHA` e as consultas de `operacao\ferramentas\neo4j\consultas.cypher`.
4. **O painel do administrador** (pendência 22): pronto em 22/10 (`plataforma\painel\`, em `http://127.0.0.1:8000/admin`).
   O que pode vir depois da defesa (o grafo, o login por Google ou Microsoft, as fontes pelo painel) está no
   `plataforma\LEIA-ME.md`, seção 6. Testes primeiro.
5. **Git**: commits pequenos, com mensagem em português, e `python testes\verificar.py` em "tudo ok" antes de cada
   push. Confira o `git status` antes do commit (nada de `.env`, `plataforma\dados\`, `pacotes\`). Comece cada sessão com
   `git pull` e termine com `git push`: o chat do Claude também faz commits. Nunca mova nem reescreva a tag
   `protocolo-congelado`, que fica só no repositório Faculdade do disco: o GitHub recusa o histórico dela (.zip de
   outra disciplina acima de 100 MB), então nunca rode `git push --tags` no Faculdade.
6. **O estudo 2: a geração está FEITA (26/10). Não rode `gerar`, `parafrases` nem `segundo` de novo** (o `gerar`
   regravaria as candidatas); a tag `estudo2-congelado` já existe. O que falta, em ordem, está no
   `pesquisa\estudo2\LEIA-ME.md`: o commit dos dados, a conferência (o Daniel), o selo, `preparar_rodada.py`, a rodada.
7. **R1 e R2 (prontos em 26/10, testados sem rede):** a primeira execução de verdade é no notebook:
   `python plataforma\camadas\recaptura\recapturar.py` e `python dominio\corretora\selic\selic.py atualizar`. Agendar a tarefa
   diária (`plataforma\camadas\recaptura\agendar.ps1`) é decisão do Daniel: cria uma tarefa permanente no Windows.
8. **O estudo 2, depois da conferência e do selo:** `python pesquisa\estudo2\ferramentas\preparar_rodada.py` (tem de dizer
   "Tudo conferido"), `python pesquisa\estudo2\avaliar2.py responder` (a rodada única, ~1 a 2 h) e `... avaliar`. O `avaliar2.py` está congelado (`pesquisa\estudo2\congelamento_avaliar2.json`).

**Os ramos (05/11/2026).** O `tcc18-plataforma` tem as pastas pelos conceitos do TCC 18 (esta árvore). O estudo 2
roda no `tcc16-objetividade`, com as pastas onde o protocolo as congelou (`experimento\`, `experimento2\`,
`sistema\`): o `avaliar2.py` congelado não roda nesta árvore, e o `verificar.py` daqui pula os cinco testes do estudo
2, dizendo por quê. Depois da rodada única, os resultados vêm para `pesquisa\estudo2\` e o `tcc18-plataforma` vai
para o `main`. Até 05/11, **o ramo de trabalho** era o `tcc16-objetividade`: a revisão do texto, o estudo 2 e o L1. O `main` recebe o ramo de
trabalho por um *pull request* a cada lote terminado com o `verificar.py` em "tudo ok" (decisão do Daniel em 30/10;
PRs #1 a #4). O TCC 15 impresso fica na tag `tcc15-impresso` (commit `4a78c55`, doc 14). Não crie outros ramos:
uma proposta vai num commit do ramo de trabalho ou numa seção de doc.

O texto do TCC, a estatística, as análises e os documentos (`docs\`) ficam com o chat do Claude. Ao terminar uma
tarefa, registre no doc 11 uma entrada "Andamento de \<data\> (Claude Code)", com o que mudou e os resultados, para o
outro lado saber.
