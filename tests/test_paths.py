"""O lugar de cada coisa (23/11/2026, doc 38): `lastrea.paths` acha a raiz do repositório de qualquer pasta, e a
variável LASTREA_RAIZ vence."""

import os
import subprocess
import sys
from pathlib import Path

from lastrea import paths

PERGUNTA = "from lastrea import paths; print(paths.RAIZ)"


def test_os_lugares():
    assert (paths.RAIZ / "pyproject.toml").is_file(), paths.RAIZ
    assert (paths.EXPERIMENTO / "base.py").is_file(), paths.EXPERIMENTO
    assert (paths.ACADEMICO / "research").is_dir(), paths.ACADEMICO
    assert paths.PACOTE == paths.RAIZ / "src" / "lastrea", paths.PACOTE
    assert paths.DADOS == paths.RAIZ / "data"


def _raiz_vista_de(pasta: Path, **extra) -> Path:
    ambiente = {k: v for k, v in os.environ.items() if k != "LASTREA_RAIZ"} | extra
    saida = subprocess.run(
        [sys.executable, "-c", PERGUNTA], cwd=pasta, env=ambiente, capture_output=True, text=True, check=True
    )
    return Path(saida.stdout.strip())


def test_de_outra_pasta_a_mesma_raiz(tmp_path):
    assert _raiz_vista_de(tmp_path) == paths.RAIZ


def test_lastrea_raiz_vence(tmp_path):
    assert _raiz_vista_de(tmp_path, LASTREA_RAIZ=str(tmp_path)) == tmp_path.resolve()
