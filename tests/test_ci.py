"""O GitHub Actions (doc 38, E2) e o projeto concordam: o mesmo ruff, o mesmo Python e o verify inteiro.

Se alguém trocar a versão do ruff no pyproject.toml e esquecer o workflow (ou o contrário), o notebook e o GitHub
formatariam diferente, e o ✓ do GitHub deixaria de dizer o mesmo que o verify do notebook."""

import re
import tomllib

from lastrea import paths

projeto = tomllib.loads((paths.RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
workflow = (paths.RAIZ / ".github" / "workflows" / "qualidade.yml").read_text(encoding="utf-8")

ruff_do_projeto = next(d for d in projeto["project"]["optional-dependencies"]["dev"] if d.startswith("ruff=="))
assert f"pip install {ruff_do_projeto}" in workflow, (ruff_do_projeto, re.findall(r"ruff==[\d.]+", workflow))
assert "ruff check" in workflow and "ruff format --check" in workflow
print(f"ruff: o workflow instala o mesmo do pyproject ({ruff_do_projeto}) e confere o check e o format")

python = projeto["project"]["requires-python"].removeprefix(">=")
assert re.findall(r'python-version: "([\d.]+)"', workflow) == [python, python], python
assert "runs-on: windows-latest" in workflow and 'pip install -e ".[dev]"' in workflow
assert "python tests/verify.py" in workflow and "playwright install chromium" in workflow
print(f"verify: no Windows, com o Python {python}, o pacote instalado e o Chromium")

assert re.search(r"push:\s*\n\s*branches: \[tcc18-plataforma, main\]", workflow)
assert re.search(r"pull_request:\s*\n\s*branches: \[main\]", workflow)
assert "permissions:\n  contents: read" in workflow  # só leitura: o workflow não escreve no repositório
print("gatilhos: cada push no ramo de trabalho e no main, e cada pull request para o main; permissão só de leitura")
print("tudo ok")
