# CLAUDE.md: as instruções do Claude Code para o repositório Lastrea

O Claude Code lê este arquivo sozinho ao abrir `C:\Lastrea\lastrea`. Para o Daniel, o mapa é o `README.md`. A versão
antiga deste arquivo (de antes da reorganização das pastas, doc 38, E0) está em `academic/history/raiz/CLAUDE.md` e
não vale mais: os caminhos de lá (`experimento\`, `sistema\`, `testes\verificar.py`) mudaram.

## O projeto

O TCC do Daniel Marton Barbosa (Engenharia de Computação, último semestre): **Lastrea: Base de Conhecimento com
Controle de Qualidade de Dados para Mitigar Alucinações de Modelos de Linguagem**. A apresentação é **segunda, 30/11,
às 21h**. Até lá, **só o necessário**: nada de funcionalidade nova; correção só de defeito, com teste antes.

- O Git: github.com/Martonidaz/Lastrea (privado), ramo de trabalho `tcc18-plataforma`. O `main` só recebe por pull
  request, e **só quando o Daniel pedir**: nunca abra um pull request nem faça merge no `main` por conta própria.
- O ambiente: `C:\Lastrea\lastrea\venv` (Python 3.13), ativado com `.\venv\Scripts\Activate.ps1`.

## Quem faz o quê

- **O Claude Code (aqui):** o código, os testes, o Git local, o que precisa do Windows, do Ollama ou do Docker.
- **O chat do Claude (o Projeto "TCC" no claude.ai):** o texto do TCC, a estatística, as análises e os documentos de
  `academic/docs/`. O Claude Code só acrescenta, ao terminar uma tarefa, uma entrada "Andamento de \<data\> (Claude
  Code)" no `academic/docs/11_knowledge_base_pivot.md`, com o que mudou e os resultados, para o outro lado saber.

## As pastas

| Pasta | O que é | Pode mudar? |
|---|---|---|
| `src/lastrea/` | o pacote: a API, o painel, a operação, a base, o chat | sim, com teste antes |
| `frozen_experiment/` | o experimento congelado (tag `protocolo-congelado`) | **nunca**: nem código, nem dados, nem arquivo novo; não rode de novo |
| `academic/research/study2/` | o estudo 2 | os arquivos congelados não (`congelamento.json` dele) |
| `academic/research/study3/` | o estudo 3 | `estudo3.py` e `avaliar3.py` **não** (SHA-256 em `congelamento.json`); um desvio vai na seção 9 do `PROTOCOLO.md` |
| `academic/text/source/` | o texto do TCC | só o `content.txt` (e as figuras e equações pelos scripts de lá); regenere, nunca edite o `.docx` nem o `.pdf` à mão |
| `academic/docs/` | os documentos | do chat do Claude; aqui, só a entrada de Andamento do doc 11 |
| `academic/history/` | o registro do que veio antes | não |
| `tests/` | os testes (pytest) | sim; o `tests/freeze.json` não |
| `infra/github/` | o Terraform do GitHub | sim; o `apply` é do Daniel, com o token dele |
| `.github/workflows/` | o GitHub Actions | sim, com o `tests/test_ci.py` |

## Regras que não mudam

- **Antes de cada commit:** `python tests\verify.py` tem de terminar em **"tudo ok"**. Commits pequenos, mensagem em
  português; confira o `git status` (nada de `.env`, `.env.chat`, `data\`, `pacotes\`). Comece com
  `python -m lastrea atualizar` e termine com `git push` no `tcc18-plataforma`: o chat do Claude também faz commits.
- **Nunca** mova nem reescreva a tag `protocolo-congelado`; nunca `git push --tags`.
- Os números do texto vêm de `frozen_experiment/dados/laboratorio/resultados_teste.json` e dos estudos; **nenhum número
  inventado**.
- O texto tem no máximo **30 páginas** (o `measure.py` confere).
- O painel: a CSP não muda; todo texto que vem da API entra por `textContent`, nunca por `innerHTML`; nada da
  internet em tempo de execução; nenhum `eval`. As palavras "artefato", "gulosa" e "gabarito" não aparecem no painel.
- Não crie contas, não digite senhas, não gere tokens pelo Daniel.
- No máximo três opções por decisão, e nunca implemente em silêncio algo diferente do que foi pedido.
- Explique em português e em detalhe, linha a linha: o Daniel quer aprender, e a base de matemática é fraca.

## Os comandos (em `C:\Lastrea\lastrea`, com o `venv` ativo)

```powershell
python -m lastrea                     # sobe a Lastrea: a API e o painel (o caminho da apresentação)
python -m lastrea atualizar           # git pull, a instalação (se as dependências mudaram) e o verify
python -m lastrea docker              # a mesma Lastrea pelo Docker Desktop (opcional; mais lento no Windows)
python tests\verify.py                # tudo; tem de terminar em "tudo ok" (3 a 7 min, sem o Ollama)
python -m pytest -m "not navegador"   # sem os dois testes que abrem o Chromium
ruff check . ; ruff format --check .  # o padrão do código (o pre-commit roda sozinho)
cd academic\text\source; python build.py; python measure.py; python check_citations.py; cd ..\..\..
```

Se a porta 8000 ou a 3000 estiver ocupada ao subir pelo `python -m lastrea`, os contêineres do Docker podem ter
voltado sozinhos com o Docker Desktop: `docker compose stop` na raiz do repositório os para, sem apagar nada.
