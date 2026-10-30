# CLAUDE.md: as instruções do Claude para o repositório Lastrea

Este arquivo **não é documentação do TCC**: é o que o Claude Code lê sozinho ao abrir esta pasta (e o que o chat do
Claude segue ao trabalhar no repositório). Para o Daniel, o mapa é o `README.md`, e o passo a passo, o
`COMO_EXECUTAR.md`.

## O projeto

O TCC do Daniel Marton Barbosa (Engenharia de Computação, último semestre): **Lastrea: Base de Conhecimento com Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de Linguagem**. A documentação é entregue **até
17/11/2026**. O sistema se chama **Lastrea**: a base de conhecimento das regras de negócio de uma corretora
(fictícia), consultada por um LLM local, em que cada resposta entregue tem lastro numa fonte citada, com controles de
alucinação medidos contra um gabarito.

- O mapa das pastas e de como tudo se conecta: `README.md`. O que está pronto e o que falta: `docs\13_ONDE_ESTAMOS.md`.
- O diário e as decisões: `docs\11_PIVO_BASE_DE_CONHECIMENTO.md`.
- O Git: github.com/Martonidaz/Lastrea (privado, ramo `main`); a pasta oficial é `C:\Lastrea` (desde 30/10; antes,
  no OneDrive), com o ambiente Python em `C:\Lastrea\.venv`. O `executar\0_mudar_de_pasta\mudar_de_pasta.ps1` faz a
  mudança uma vez.

## Regras que não mudam

- **O protocolo está congelado** na tag `protocolo-congelado` (commit `d14863c` do repositório Faculdade, 15/10/2026).
  Nunca altere nada na pasta `experimento\` (código, instrução, modelo, busca, τ, dados), nem acrescente um arquivo
  nela, e não rode o experimento de novo (`base.py responder`, `avaliar.py avaliar`). O nível 0 do
  `testes\verificar.py` confere o SHA-256 de cada arquivo contra o `testes\congelamento.json`.
- Os números do texto vêm de `experimento\dados\laboratorio\resultados_teste.json` (o teste) e do doc 12 (o piloto).
- O texto tem **no máximo 25 páginas**, do título às referências (autorizado por dois professores em 23/10/2026; antes
  eram 15). O glossário vem depois das referências e não conta. Edite só o `tcc\fonte\conteudo.txt` (a marcação
  está na 1ª linha; os sinais matemáticos têm espaço não separável em volta) e regenere (`tcc\LEIA-ME.md`). Nunca
  edite o `.docx` nem o `.pdf` à mão.
- O sistema não pode decidir diferente do experimento: o `testes\test_sistema.py` confere, nas 106 perguntas.
- A organização é fictícia: nenhum dado de empresa. Nada vai para o Google Drive, **exceto o texto do TCC** (decisão do
  Daniel em 29/10: o `.docx` gerado, para ler e receber comentários; a fonte continua sendo o `conteudo.txt`, e os
  comentários voltam para ele à mão). Databricks, se um dia, só num workspace pessoal (Free Edition).
- Segredos ficam fora do Git: `.env`, `sistema\dados\` (perguntas e e-mails), `pacotes\`. Não crie contas nem digite
  senhas pelo Daniel: a primeira conta do chat, a do administrador, é ele quem cria.
- Explique em português e em detalhe, linha a linha: o Daniel quer aprender, e a base de matemática é fraca.
- Antes de dizer que terminou, rode `python testes\verificar.py`: tem de terminar em **"tudo ok"**.

## Comandos (em `C:\Lastrea`, com o ambiente `.venv\Scripts\Activate.ps1` ativo, Python 3.13)

```powershell
python -m pip install -r requirements.txt           # tudo o que o TCC usa (o chat tem um ambiente próprio)
python testes\verificar.py                          # o congelamento e os quatro níveis, 3 a 5 min, sem o Ollama
python executar\1_preparar\preparar.py              # subir a Lastrea: 5 passos, um por pasta (executar\LEIA-ME.md)
python executar\2_ollama\conferir_ollama.py         #   2. o Ollama e os modelos
python executar\3_api\subir_api.py                  #   3. a API (fica aberta; --reproducao: sem o Ollama)
python executar\4_chat\subir_chat.py                #   4. o chat (fica aberto)
python executar\5_abrir\abrir_navegador.py          #   5. o navegador no chat e no painel
python -m sistema.acesso.senha                      # "esqueci a senha" do chat
python ferramentas\linhagem\explorar.py pergunta p076
cd tcc\fonte; python build.py; python medir.py; python conferir_citacoes.py; cd ..\..   # o texto
```

## Onde mexer

| Pasta | Pode mudar? |
|---|---|
| `experimento\` | **nunca** (congelada) |
| `sistema\` | sim, com teste antes (como o `testes\test_papel.py`); o `test_sistema.py` não pode quebrar; **exceto os 17 do fecho do estudo 2 (abaixo)** |
| `executar\` | sim: os cinco passos de subir a Lastrea; só chamam o que existe em `sistema\` (`testes\test_executar.py`) |
| `ferramentas\` | sim; elas só leem o experimento e nunca gravam nele |
| `estudo\` | os cadernos (`.ipynb`) e o `EQUACOES.md`; cada caderno confere os números oficiais com `assert` |
| `testes\` | sim; um teste novo entra na lista do nível 4 do `verificar.py` |
| `tcc\fonte\` | só o `conteudo.txt` (e as figuras e equações, com os scripts de lá) |
| `docs\` | o chat do Claude cuida; o Claude Code só acrescenta o "Andamento" no doc 11 |
| `historico\` | não: é o registro do que veio antes |
| `experimento2\` | o estudo 2 (protocolo aprovado em 24/10): o `congelamento.json` e o `PROTOCOLO.md` não mudam; a seção 9 do protocolo registra desvios |
| `ferramentas\lakehouse\` | sim: o L1 (tabelas Delta + DuckDB); só lê o experimento |
| `ferramentas\recaptura\` e `ferramentas\selic\` | sim: o R1 e o R2; gravam só nelas e nas tabelas do lakehouse |
| `experimento2\avaliar2.py` | **não** (congelado em 26/10, antes da rodada única) |
| os 17 arquivos de `sistema\` do fecho do estudo 2 | **não, até a avaliação do estudo 2** (~05/11): os 5 de `experimento2\congelamento.json` e os 12 de `testes\congelamento_fecho_estudo2.json` (busca, camadas, configuração, modelos, os `__init__.py`); o `testes\test_fecho_estudo2.py` acusa qualquer mudança |

## Quem faz o quê

O Claude Code roda no computador do Daniel; o chat do Claude roda na nuvem e grava no repositório pelo GitHub (ou
na pasta, pela ponte com o app). Ficam com o **Claude Code** as tarefas que precisam do Windows, do Ollama, da GPU,
do Neo4j Desktop ou do Git local:

1. **A Lastrea no Windows, com o modelo de verdade** (pendência 21): os cinco passos de `executar\`, seguindo o
   `COMO_EXECUTAR.md`, seção 4; o Daniel cria a conta de administrador no chat. Se algo falhar, o log está em
   `sistema\dados\api.log`, `chat.log` e `ollama.log`.
2. **GPU** (pendência 16, opcional): `python ferramentas\gpu\comparar_processadores.py medir` (~35 a 50 min) e depois
   `... comparar ferramentas\gpu\medicoes\gpu_AAAAMMDD-HHMM.jsonl`. Só mede; o TCC continua com os números da CPU.
3. **Neo4j** (pendência 16, opcional): instância local no Neo4j Desktop, depois
   `python ferramentas\neo4j\carregar.py --senha SUA_SENHA` e as consultas de `ferramentas\neo4j\consultas.cypher`.
4. **O painel do administrador** (pendência 22): pronto em 22/10 (`sistema\painel\`, em `http://127.0.0.1:8000/admin`).
   O que pode vir depois da defesa (o grafo, o login por Google ou Microsoft, as fontes pelo painel) está no
   `sistema\LEIA-ME.md`, seção 6. Testes primeiro.
5. **Git**: commits pequenos, com mensagem em português, e `python testes\verificar.py` em "tudo ok" antes de cada
   push. Confira o `git status` antes do commit (nada de `.env`, `sistema\dados\`, `pacotes\`). Comece cada sessão com
   `git pull` e termine com `git push`: o chat do Claude também faz commits. Nunca mova nem reescreva a tag
   `protocolo-congelado`, que fica só no repositório Faculdade do disco: o GitHub recusa o histórico dela (.zip de
   outra disciplina acima de 100 MB), então nunca rode `git push --tags` no Faculdade.
6. **O estudo 2: a geração está FEITA (26/10). Não rode `gerar`, `parafrases` nem `segundo` de novo** (o `gerar`
   regravaria as candidatas); a tag `estudo2-congelado` já existe. O que falta, em ordem, está no
   `experimento2\LEIA-ME.md`: o commit dos dados, a conferência (o Daniel), o selo, `preparar_rodada.py`, a rodada.
7. **R1 e R2 (prontos em 26/10, testados sem rede):** a primeira execução de verdade é no notebook:
   `python ferramentas\recaptura\recapturar.py` e `python ferramentas\selic\selic.py atualizar`. Agendar a tarefa
   diária (`ferramentas\recaptura\agendar.ps1`) é decisão do Daniel: cria uma tarefa permanente no Windows.
8. **O estudo 2, depois da conferência e do selo:** `python ferramentas\estudo2\preparar_rodada.py` (tem de dizer
   "Tudo conferido"), `python experimento2\avaliar2.py responder` (a rodada única, ~1 a 2 h) e `... avaliar`. O `avaliar2.py` está congelado (`experimento2\congelamento_avaliar2.json`).

**O ramo de trabalho** é o `tcc16-objetividade`: a revisão do texto, o estudo 2 e o L1. O `main` recebe o ramo de
trabalho por um *pull request* a cada lote terminado com o `verificar.py` em "tudo ok" (decisão do Daniel em 30/10;
PRs #1 a #4). O TCC 15 impresso fica na tag `tcc15-impresso` (commit `4a78c55`, doc 14). Não crie outros ramos:
uma proposta vai num commit do ramo de trabalho ou numa seção de doc.

O texto do TCC, a estatística, as análises e os documentos (`docs\`) ficam com o chat do Claude. Ao terminar uma
tarefa, registre no doc 11 uma entrada "Andamento de \<data\> (Claude Code)", com o que mudou e os resultados, para o
outro lado saber.
