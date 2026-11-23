"""python -m lastrea atualizar (doc 38, E4): o git pull, a instalação e o verify num comando só, parando no primeiro erro.

Com um repositório de mentira: um "GitHub" local (um repositório vazio) e um clone, como o do notebook. A instalação e
o verify são trocados por comandos que só anotam que rodaram.
"""

import subprocess
import sys
from pathlib import Path

from lastrea.operations import update as atualizacao


def git(pasta: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=teste", "-c", "user.email=teste@exemplo.com", "-c", "init.defaultBranch=main", *args],
        cwd=pasta,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def anotar(rodou: Path, nome: str) -> list[str]:
    return [sys.executable, "-c", f"open({str(rodou)!r}, 'a').write({nome!r} + '\\n')"]


def passos(rodou: Path) -> list[str]:
    return rodou.read_text(encoding="utf-8").split() if rodou.exists() else []


def test_atualizar_passo_a_passo(tmp_path):
    TMP = tmp_path
    github, notebook, outro = TMP / "github.git", TMP / "notebook", TMP / "outro"
    rodou = TMP / "rodou.txt"
    git(TMP, "init", "--bare", str(github))
    git(TMP, "clone", str(github), str(outro))
    (outro / "pyproject.toml").write_text("[project]\nname = 'x'\n", encoding="utf-8")
    (outro / "a.py").write_text("x = 1\n", encoding="utf-8")
    git(outro, "add", "-A")
    git(outro, "commit", "-m", "primeiro")
    git(outro, "push", "origin", "HEAD")
    git(TMP, "clone", str(github), str(notebook))

    def atualizar(**kw) -> dict:
        return atualizacao.atualizar(notebook, instalar=anotar(rodou, "instalar"), verify=anotar(rodou, "verify"), **kw)

    # ---------------------------------------------------------------- 1. nada novo: confere e para
    r = atualizar()
    assert r["ok"] and r["commits"] == [] and passos(rodou) == ["verify"], (r, passos(rodou))
    print("nada novo no GitHub: não instala de novo; roda o verify")

    # ---------------------------------------------------------------- 2. código novo, sem mudar dependências
    rodou.unlink()
    (outro / "a.py").write_text("x = 2\n", encoding="utf-8")
    git(outro, "commit", "-am", "muda o a.py")
    git(outro, "push", "origin", "HEAD")
    r = atualizar()
    assert r["ok"] and [c.split(" ", 1)[1] for c in r["commits"]] == ["muda o a.py"], r
    assert (notebook / "a.py").read_text(encoding="utf-8") == "x = 2\n" and passos(rodou) == ["verify"], passos(rodou)
    print("um commit novo: o git pull o traz, a instalação não roda (as dependências não mudaram), o verify roda")

    # ---------------------------------------------------------------- 3. as dependências mudaram: instala antes do verify
    rodou.unlink()
    (outro / "pyproject.toml").write_text("[project]\nname = 'x'\nversion = '2'\n", encoding="utf-8")
    git(outro, "commit", "-am", "muda o pyproject")
    git(outro, "push", "origin", "HEAD")
    r = atualizar()
    assert r["ok"] and passos(rodou) == ["instalar", "verify"], (r, passos(rodou))
    print("o pyproject.toml mudou: instala (pip install -e .[dev]) e depois o verify")

    # ---------------------------------------------------------------- 4. uma mudança local que não foi para o Git: para antes do pull
    rodou.unlink()
    (notebook / "a.py").write_text("x = 99  # mexido à mão\n", encoding="utf-8")
    r = atualizar()
    assert not r["ok"] and r["passo"] == "git" and "a.py" in r["mensagem"] and passos(rodou) == [], r
    assert (notebook / "a.py").read_text(encoding="utf-8") == "x = 99  # mexido à mão\n"  # nada foi apagado
    git(notebook, "checkout", "--", "a.py")
    print("uma mudança local não commitada: para antes do pull, diz qual arquivo e não apaga nada")

    # ---------------------------------------------------------------- 5. o verify falha: o resultado diz qual passo
    r = atualizacao.atualizar(
        notebook, instalar=anotar(rodou, "instalar"), verify=[sys.executable, "-c", "raise SystemExit(1)"]
    )
    assert not r["ok"] and r["passo"] == "verify", r
    print("o verify falhou: o resultado diz o passo")

    # ---------------------------------------------------------------- 6. o comando do pacote aceita atualizar
    ajuda = subprocess.run(
        [sys.executable, "-m", "lastrea", "--help"], capture_output=True, text=True, check=True
    ).stdout
    assert "atualizar" in ajuda, ajuda
    print("python -m lastrea atualizar: está na ajuda do comando")
