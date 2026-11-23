"""O lugar de cada coisa (23/11/2026, doc 38): `lastrea.paths` acha a raiz do repositório de qualquer pasta, e a
variável LASTREA_RAIZ vence."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from lastrea import paths

assert (paths.RAIZ / "pyproject.toml").is_file(), paths.RAIZ
assert (paths.EXPERIMENTO / "base.py").is_file(), paths.EXPERIMENTO
assert (paths.ACADEMICO / "research").is_dir(), paths.ACADEMICO
assert paths.PACOTE == paths.RAIZ / "src" / "lastrea", paths.PACOTE
assert paths.DADOS == paths.RAIZ / "data"
print("paths: a raiz, o experimento, a pasta acadêmica e o pacote")

# de outra pasta: o pacote instalado acha a mesma raiz (e não a pasta atual)
pergunta = "from lastrea import paths; print(paths.RAIZ)"
with tempfile.TemporaryDirectory() as outra:
    ambiente = {k: v for k, v in os.environ.items() if k != "LASTREA_RAIZ"}
    saida = subprocess.run(
        [sys.executable, "-c", pergunta], cwd=outra, env=ambiente, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert Path(saida) == paths.RAIZ, (saida, paths.RAIZ)
    saida = subprocess.run(
        [sys.executable, "-c", pergunta],
        cwd=outra,
        env={**ambiente, "LASTREA_RAIZ": outra},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert Path(saida) == Path(outra).resolve(), saida
print("paths: de outra pasta, a mesma raiz; com LASTREA_RAIZ, a da variável")
print("tudo ok")
