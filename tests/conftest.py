"""O pytest como executor dos testes (doc 38, E5).

Dois tipos de arquivo em tests/:
  - os testes nativos do pytest (funções test_...): o pytest coleta como sempre;
  - os testes-script (a maioria, de antes de 23/11): cada um é uma sequência que monta o que precisa (uma API no ar, um
    navegador, um banco temporário) e confere tudo com assert, terminando em "tudo ok". Cada script vira UM item de
    teste, que roda num processo próprio (como no verify de antes), com o PYTHONPATH das pastas de scripts acadêmicos
    (o [tool.pytest.ini_options] pythonpath do pyproject.toml). Se falhar, o pytest mostra o fim da saída.
O hook usado é o documentado para isso (pytest_pycollect_makemodule). Os nativos estão listados em NATIVOS (explícito:
alguns scripts também têm funções chamadas test_); um teste novo nativo entra na lista.

As marcas: `navegador` (os testes com o Chromium: pytest -m "not navegador" pula) e `estudo2` (os do estudo 2, que só
rodam no ramo tcc16-objetividade e aparecem como pulados). A ordem é a do verify: o congelamento primeiro.
"""

import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

from lastrea import paths

TESTES = Path(__file__).resolve().parent
NAVEGADOR = {"test_panel_browser.py", "test_flow_3d.py"}
# O estudo 2 roda no ramo tcc16-objetividade, com as pastas onde o protocolo as congelou (academic/docs/24, 11.1): o
# avaliar2.py congelado procura experimento/ e importa sistema.*, que esta árvore renomeou.
ESTUDO2 = {
    "test_study2.py",
    "test_evaluate2.py",
    "test_study2_closure.py",
    "test_prepare_run.py",
    "test_review_window.py",
}
# a ordem do verify de antes: o congelamento, o artefato, os dados reais e os cadernos primeiro; o navegador por último
PRIMEIROS = ["test_levels.py", "test_tools.py"]
ULTIMOS = ["test_flow_3d.py", "test_panel_browser.py"]


NATIVOS = {
    "test_levels.py",
    "test_paths.py",
    "test_ci.py",
    "test_update.py",
    "test_docker.py",
    "test_smoke.py",
    "test_rede.py",
    "test_source_review.py",
}


def eh_script(caminho: Path) -> bool:
    return caminho.parent == TESTES and caminho.name.startswith("test_") and caminho.name not in NATIVOS


def ambiente(config) -> dict:
    pastas = [str(paths.RAIZ / p) for p in config.getini("pythonpath_scripts")]
    return {
        **os.environ,
        "PYTHONIOENCODING": "utf-8",
        "PYTHONPATH": os.pathsep.join([*pastas, *filter(None, [os.environ.get("PYTHONPATH")])]),
    }


def pytest_addoption(parser):
    parser.addini(
        "pythonpath_scripts", "as pastas de scripts acadêmicos que os testes-script importam", type="linelist"
    )


def pytest_configure(config):
    config.addinivalue_line("markers", "navegador: abre o Chromium (pytest -m 'not navegador' pula)")
    config.addinivalue_line("markers", "estudo2: só roda no ramo tcc16-objetividade (aparece como pulado)")


def pytest_pycollect_makemodule(module_path, parent):
    if eh_script(Path(module_path)):
        return Script.from_parent(parent, path=Path(module_path))
    return None


class ScriptFalhou(Exception):
    pass


class Script(pytest.File):
    def collect(self):
        yield ScriptItem.from_parent(self, name=self.path.name)


class ScriptItem(pytest.Item):
    def __init__(self, **kw):
        super().__init__(**kw)
        if self.name in NAVEGADOR:
            self.add_marker(pytest.mark.navegador)
        if self.name in ESTUDO2:
            self.add_marker(pytest.mark.estudo2)
            self.add_marker(pytest.mark.skip(reason="roda no ramo tcc16-objetividade até a rodada única do estudo 2"))

    def runtest(self):
        argumentos = shlex.split(os.environ.get("LASTREA_ARGS_TEST_TOOLS", "")) if self.name == "test_tools.py" else []
        r = subprocess.run(
            [sys.executable, str(self.path), *argumentos],
            cwd=paths.RAIZ,
            env=ambiente(self.config),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.saida = (r.stdout + r.stderr).strip()
        if r.returncode != 0 or not r.stdout.rstrip().endswith("tudo ok"):
            raise ScriptFalhou(r.stdout, r.stderr)
        for linha in self.saida.splitlines():  # o que o teste pulou não passa calado
            if "pulada" in linha:
                print(linha)

    def repr_failure(self, excinfo):
        if isinstance(excinfo.value, ScriptFalhou):
            # o stdout e o stderr separados, e o stderr inteiro (até 200 linhas): o erro de um servidor que fecha
            # depois do assert não pode empurrar a linha do AssertionError para fora do relatório (o CI de 23/11)
            saida, erros = (s.strip().splitlines() for s in excinfo.value.args)
            return (
                f"{self.name} não terminou em 'tudo ok'.\n--- o fim da saída (stdout):\n"
                + "\n".join(saida[-15:])
                + "\n--- os erros (stderr):\n"
                + "\n".join(erros[:200])
            )
        return super().repr_failure(excinfo)

    def reportinfo(self):
        return self.path, 0, f"script: {self.name}"


def pytest_collection_modifyitems(config, items):
    def chave(item):
        nome = Path(str(item.path)).name
        if nome in PRIMEIROS:
            return (0, PRIMEIROS.index(nome))
        if nome in ULTIMOS:
            return (2, ULTIMOS.index(nome))
        return (1, 0)

    items.sort(key=chave)  # estável: dentro de cada grupo, a ordem dos arquivos
