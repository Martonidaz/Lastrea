# 38b. O plano da E0: o layout novo (src)

> Executado no próprio chat (nativo), tarefa por tarefa; cada tarefa termina com o teste dela verde e um commit.

**Objetivo.** O pacote `lastrea` passa a morar em `src/lastrea/`, instalado com `pip install -e .`; nenhum arquivo fora
dos congelados ajusta `sys.path` nem conta pastas para achar a raiz.

**Arquitetura.** Um módulo só, `lastrea.paths`, sabe onde ficam a raiz do repositório, os dados, o experimento
congelado e a pasta acadêmica; todo o resto pergunta a ele. Os nomes dos módulos não mudam (os congelados do estudo 3
importam `lastrea.configuration`, `lastrea.frozen`, `lastrea.serving...`, `lastrea.gates...`).

**Ferramentas.** setuptools (o `pyproject.toml`, com as dependências lidas do `requirements.txt`, que continua sendo a
lista exata), Python 3.13.

**Desenho:** `academic/docs/38_dataops_design.md`, seções 4 e 5.

## Restrições globais

- Não muda: `frozen_experiment/`, `academic/research/study2/` (congelados), `academic/research/study3/estudo3.py` e
  `avaliar3.py`, `academic/history/` (o registro do que veio antes).
- `frozen_experiment/` e `academic/` não se movem (o `estudo3.py` acha a raiz com `parents[3]`).
- O `test_system` continua conferindo as 106 decisões; o `verify` termina em "tudo ok".
- O que está fora do Git no notebook e dentro de uma pasta que muda: só o `chat/.env`. Ele vai para a raiz, como
  `.env.chat` (fora do Git), e a migração é feita pelo próprio comando de subir (uma vez, com uma linha no registro).

## Pontos de atenção

1. Rodar de outra pasta (`cd C:\` e `python -m lastrea.start`): os dados têm de ir para `C:\Lastrea\lastrea\data`, e
   não para a pasta atual.
2. O `chat/.env` antigo e o `.env.chat` novo existindo juntos: vale o novo; o antigo não é apagado sem aviso.
3. Os arquivos do painel (`static/*.html|js|css`) servidos de dentro do pacote instalado em modo editável.
4. Os cadernos rodados pelo `verify` a partir de `academic/research/notebooks/`: importam `lastrea` instalado.
5. O `LASTREA_RAIZ` (Docker, Actions) apontando para outro lugar: tudo segue a variável.

### Tarefa 1: `pyproject.toml` e `lastrea.paths`

**Arquivos:** criar `pyproject.toml`, `src/lastrea/paths.py`, `tests/test_paths.py`.

- `paths.RAIZ`: `Path(os.environ["LASTREA_RAIZ"])` quando a variável existe; senão, a raiz do repositório a partir de
  `paths.py` (`src/lastrea/paths.py` → dois níveis acima de `src/`), conferida pela presença de `pyproject.toml`.
- `paths.PACOTE` (`src/lastrea`), `paths.DADOS` (`RAIZ/data`), `paths.EXPERIMENTO` (`RAIZ/frozen_experiment`),
  `paths.ACADEMICO` (`RAIZ/academic`), `paths.ENV_CHAT` (`RAIZ/.env.chat`).
- O teste: de outra pasta (`cwd=/tmp`), `python -c "from lastrea import paths"` dá a raiz certa; com `LASTREA_RAIZ`,
  segue a variável; `paths.EXPERIMENTO / "base.py"` existe.

### Tarefa 2: mover o pacote

`git mv` de `__init__.py`, `configuration.py`, `contracts.py`, `frozen.py`, `start.py` e das pastas `admin_panel`,
`api`, `chat`, `diagnostics`, `domain`, `gates`, `governance`, `layers`, `lineage`, `observability`, `operations`,
`serving` para `src/lastrea/`. Cada `Path(__file__)` do pacote que apontava para a raiz passa a usar `paths`.
`[project.scripts] lastrea = "lastrea.start:main"`.

### Tarefa 3: os testes e as ferramentas sem `sys.path`

Os testes (`tests/`) e as ferramentas (`academic/tools`, `academic/text/source`, os cadernos) trocam
`RAIZ = Path(__file__).parents[n]` e `sys.path.insert` por `from lastrea import paths` e por imports pelo nome do
pacote. Conferência: `grep -rn "sys.path\|parents\[" --include=*.py` fora dos congelados e do histórico, vazio.

### Tarefa 4: o `chat/.env` e os documentos

O `.env.chat` na raiz (migração do `chat/.env` antigo, com teste), o `.gitignore`, o README, o `chat/README.md`, o
roteiro (doc 16), o `academic/text/README.md` e a nota para a errata.

### Tarefa 5: conferir

`pip install -e .` num ambiente novo; `python tests/verify.py` em "tudo ok"; o painel servido de fora da pasta;
commit e as linhas no doc 32.
