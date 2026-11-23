"""O GitHub Actions (doc 38, E2) e o projeto concordam: o mesmo ruff, o mesmo Python e o verify inteiro.

Se alguém trocar a versão do ruff no pyproject.toml e esquecer o workflow (ou o contrário), o notebook e o GitHub
formatariam diferente, e o ✓ do GitHub deixaria de dizer o mesmo que o verify do notebook."""

import re
import tomllib

from lastrea import paths

PROJETO = tomllib.loads((paths.RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
WORKFLOW = (paths.RAIZ / ".github" / "workflows" / "qualidade.yml").read_text(encoding="utf-8")


def test_o_mesmo_ruff():
    ruff = next(d for d in PROJETO["project"]["optional-dependencies"]["dev"] if d.startswith("ruff=="))
    assert f"pip install {ruff}" in WORKFLOW, (ruff, re.findall(r"ruff==[\d.]+", WORKFLOW))
    assert "ruff check" in WORKFLOW and "ruff format --check" in WORKFLOW


def test_o_mesmo_python_e_o_verify_inteiro():
    python = PROJETO["project"]["requires-python"].removeprefix(">=")
    versoes = re.findall(r'python-version: "([\d.]+)"', WORKFLOW)
    assert len(versoes) >= 2 and set(versoes) == {python}, (versoes, python)  # todos os jobs, o mesmo Python
    assert "runs-on: windows-latest" in WORKFLOW and 'pip install -e ".[dev]"' in WORKFLOW
    assert "python tests/verify.py" in WORKFLOW and "playwright install chromium" in WORKFLOW


def test_os_gatilhos_e_so_leitura():
    assert re.search(r"push:\s*\n\s*branches: \[tcc18-plataforma, main\]", WORKFLOW)
    assert re.search(r"pull_request:\s*\n\s*branches: \[main\]", WORKFLOW)
    assert "permissions:\n  contents: read" in WORKFLOW  # o workflow não escreve no repositório


def test_o_docker_sobe_no_ci():
    """O job docker (doc 38, E6) constrói a imagem e sobe o Ollama, a API e o chat de verdade, sem baixar os modelos; o
    chat fala com a API pelo nome que ela aceita, e um Host estranho continua barrado."""
    job = WORKFLOW[WORKFLOW.index("  docker:") :]
    assert "runs-on: ubuntu-latest" in job
    subir = re.search(r"docker compose up (.+)", job).group(1).split()
    assert {"-d", "--build", "--wait"} <= set(subir) and subir[-3:] == ["ollama", "lastrea", "chat"], (
        subir
    )  # sem modelos
    assert "http://lastrea:8000/v1/models" in job and "evil.example" in job
    assert "docker compose logs" in job and "docker compose down -v" in job
