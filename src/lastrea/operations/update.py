"""python -m lastrea atualizar (doc 38, E4): o que o Daniel fazia à mão a cada mudança, num comando só.

  1. git pull --ff-only: só avança (nunca mistura); se houver uma mudança local não commitada, para antes, diz qual
     arquivo e não apaga nada;
  2. se o pyproject.toml ou o requirements.txt mudaram no pull, instala de novo (pip install -e ".[dev]");
  3. o verify (python tests/verify.py), que tem de terminar em "tudo ok".
Para no primeiro passo que falhar e diz qual foi.
"""

import subprocess
import sys
from pathlib import Path

from lastrea import paths

DEPENDENCIAS = ("pyproject.toml", "requirements.txt")
INSTALAR = [sys.executable, "-m", "pip", "install", "-e", ".[dev]"]
VERIFY = [sys.executable, "tests/verify.py"]


def _git(raiz: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=raiz, capture_output=True, text=True, encoding="utf-8", errors="replace")


def atualizar(raiz: Path = paths.RAIZ, instalar=INSTALAR, verify=VERIFY, mostrar=lambda texto: None) -> dict:
    """Devolve {ok, passo, mensagem, commits}: `passo` é onde parou ("git", "instalar", "verify") ou "fim"."""
    raiz = Path(raiz)
    sujos = [linha[3:] for linha in _git(raiz, "status", "--porcelain", "--untracked-files=no").stdout.splitlines()]
    if sujos:
        return {
            "ok": False,
            "passo": "git",
            "commits": [],
            "mensagem": f"há mudanças locais que não foram para o Git: {', '.join(sujos)}. Faça o commit delas (ou "
            "desfaça com git checkout -- <arquivo>) e rode de novo; nada foi mexido.",
        }
    antes = _git(raiz, "rev-parse", "HEAD").stdout.strip()
    mostrar("git pull --ff-only ...")
    puxar = _git(raiz, "pull", "--ff-only")
    if puxar.returncode != 0:
        return {"ok": False, "passo": "git", "commits": [], "mensagem": (puxar.stderr or puxar.stdout).strip()}
    depois = _git(raiz, "rev-parse", "HEAD").stdout.strip()
    commits = (
        _git(raiz, "log", "--oneline", "--reverse", f"{antes}..{depois}").stdout.splitlines() if antes != depois else []
    )
    for commit in commits:
        mostrar(f"  {commit}")
    mudou = set(_git(raiz, "diff", "--name-only", antes, depois).stdout.split()) if commits else set()
    if mudou & set(DEPENDENCIAS):
        mostrar("as dependências mudaram: " + " ".join(instalar))
        if subprocess.run(instalar, cwd=raiz).returncode != 0:
            return {"ok": False, "passo": "instalar", "commits": commits, "mensagem": "a instalação falhou: veja acima"}
    mostrar("o verify (3 a 7 min) ...")
    if subprocess.run(verify, cwd=raiz).returncode != 0:
        return {
            "ok": False,
            "passo": "verify",
            "commits": commits,
            "mensagem": "o verify não terminou em tudo ok: veja acima",
        }
    return {"ok": True, "passo": "fim", "commits": commits, "mensagem": f"{len(commits)} commit(s) novo(s); tudo ok"}


def main() -> None:
    r = atualizar(mostrar=lambda texto: print(texto, flush=True))
    print(("\n" if r["ok"] else "\nParou no passo " + r["passo"] + ": ") + r["mensagem"])
    sys.exit(0 if r["ok"] else 1)
