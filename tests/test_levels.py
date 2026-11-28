"""Os níveis 0 a 3 do verify (doc 38, E5), como testes nativos do pytest.

  0. o congelamento: o SHA-256 de cada arquivo do experimento contra o freeze.json (tests/check_freeze.py);
  1. o artefato, com dublês: o teste do próprio experimento congelado (frozen_experiment/test_base.py);
  3. as contas do texto: cada caderno roda inteiro e confere com assert os números oficiais.
(O nível 2, os dados reais, é o tests/test_tools.py; o 4, a plataforma, são os outros testes.)
"""

import subprocess
import sys

import pytest

from lastrea import paths

CADERNOS = sorted((paths.ACADEMICO / "research" / "notebooks").glob("0*.ipynb"))


def rodar(argumentos: list[str], pasta) -> str:
    r = subprocess.run(
        [sys.executable, *argumentos],
        cwd=pasta,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
    )
    saida = (r.stdout + r.stderr).strip()
    assert r.returncode == 0, "\n".join(saida.splitlines()[-30:])
    return saida


def test_congelamento():
    rodar([str(paths.RAIZ / "tests" / "check_freeze.py")], paths.RAIZ)


def test_experimento_com_dubles():
    rodar([str(paths.EXPERIMENTO / "test_base.py")], paths.EXPERIMENTO)


def test_ha_cadernos():
    assert len(CADERNOS) >= 7, CADERNOS


@pytest.mark.parametrize("caderno", CADERNOS, ids=[c.stem for c in CADERNOS])
def test_caderno(caderno, tmp_path):
    # na pasta temporária: os cadernos gravam os gráficos (fig_*.png) na pasta atual
    rodar([str(paths.RAIZ / "tests" / "run_notebook.py"), str(caderno)], tmp_path)
