"""Onde fica cada coisa (23/11/2026, doc 38): o único módulo que sabe a raiz do repositório.

O pacote mora em src/lastrea; a raiz do repositório (onde estão o pyproject.toml, o experimento congelado, a pasta
academic e os dados) fica dois níveis acima de src. No Docker e no GitHub Actions, a variável LASTREA_RAIZ diz onde
ela está, e vence. Todo o resto da Lastrea pergunta aqui, em vez de contar pastas a partir do próprio arquivo.
"""
import os
from pathlib import Path

PACOTE = Path(__file__).resolve().parent                    # src/lastrea


def _raiz() -> Path:
    if os.environ.get("LASTREA_RAIZ"):
        return Path(os.environ["LASTREA_RAIZ"]).resolve()
    raiz = PACOTE.parents[1]                                  # src/lastrea -> src -> a raiz
    if not (raiz / "pyproject.toml").is_file():
        raise RuntimeError(f"não achei o pyproject.toml em {raiz}: defina LASTREA_RAIZ com a pasta do repositório")
    return raiz


RAIZ = _raiz()
DADOS = RAIZ / "data"                                       # o que a Lastrea grava ao rodar (fora do Git)
EXPERIMENTO = RAIZ / "frozen_experiment"                    # o estudo 1, congelado
ACADEMICO = RAIZ / "academic"                               # a pesquisa, os docs e o texto do TCC
ENV = RAIZ / ".env"                                         # a configuração da API (fora do Git)
ENV_CHAT = RAIZ / ".env.chat"                               # a configuração do chat (fora do Git)
LAKEHOUSE = DADOS / "lakehouse"                             # as tabelas Delta: tables/ (regenerável) e history/ (não)
RECAPTURA = DADOS / "recapture"                             # a recaptura: capturas/, trabalho/ e validators.json
