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


def test_o_mesmo_python_e_o_verify():
    python = PROJETO["project"]["requires-python"].removeprefix(">=")
    versoes = re.findall(r'python-version: "([\d.]+)"', WORKFLOW)
    assert len(versoes) >= 2 and set(versoes) == {python}, (versoes, python)  # todos os jobs, o mesmo Python
    assert "runs-on: windows-latest" in WORKFLOW and 'pip install -e ".[dev]"' in WORKFLOW
    assert "python tests/verify.py" in WORKFLOW and "playwright install --with-deps chromium" in WORKFLOW


def _job(nome: str) -> str:
    inicio = WORKFLOW.index(f"\n  {nome}:\n")
    fim = re.search(r"\n  [\w-]+:\n", WORKFLOW[inicio + 1 :])
    return WORKFLOW[inicio : inicio + 1 + fim.start()] if fim else WORKFLOW[inicio:]


def test_o_navegador_no_linux_e_o_resto_no_windows():
    """A opção 1 do Daniel (24/11): os dois testes que abrem o navegador rodam no Linux do GitHub, onde passam sempre; no
    Windows do GitHub falhavam a cada execução num ponto novo, por tempo. O resto continua no Windows (os caminhos, os
    processos, o SQLite e o Python de lá). Juntos, os dois jobs rodam tudo; o navegador no Windows é o verify do
    notebook antes do ensaio."""
    windows, linux = _job("verify"), _job("navegador")
    assert "runs-on: windows-latest" in windows and 'python tests/verify.py -m "not navegador"' in windows
    # quem usa o Chromium fora do job navegador (o test_sharing, que passava no Windows) precisa dele instalado ali; em
    # 24/11 eu tirei a instalação supondo que só os dois usavam, e o verify do Windows falhou três vezes por isso
    usam = {
        f.name for f in (paths.RAIZ / "tests").glob("test_*.py") if "sync_playwright" in f.read_text(encoding="utf-8")
    }
    if usam - {"test_panel_browser.py", "test_flow_3d.py"}:
        assert "python -m playwright install chromium" in windows, sorted(usam)
    assert "runs-on: ubuntu-latest" in linux and "python tests/verify.py -m navegador" in linux
    assert "playwright install --with-deps chromium" in linux
    import conftest  # o tests/conftest.py (o pytest põe a pasta tests no caminho)

    assert {"test_panel_browser.py", "test_flow_3d.py"} == conftest.NAVEGADOR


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
    assert job.index("df -h") < job.index("docker compose up")  # o espaço liberado antes (o disco encheu em 23/11)


TEXTO = (paths.RAIZ / ".github" / "workflows" / "texto.yml").read_text(encoding="utf-8")


def test_o_texto_do_tcc_no_ci():
    """O texto do TCC (doc 38, E7): a cada mudança em academic/text, o .docx e o PDF gerados numa máquina limpa, o limite
    de páginas e as citações conferidos, e o PDF guardado; uma tag tcc-v* cria o release. Só o release escreve."""
    assert re.search(r"paths:\s*\n\s*- \"academic/text/\*\*\"", TEXTO)
    assert 'tags: ["tcc-v*"]' in TEXTO
    for passo in ("python build.py", "python measure.py", "python check_citations.py"):
        assert passo in TEXTO, passo
    assert "libreoffice-writer" in TEXTO and "fonts-liberation" in TEXTO  # Times New Roman → Liberation Serif
    assert "actions/upload-artifact@v4" in TEXTO
    assert TEXTO.count("contents: write") == 1 and "startsWith(github.ref, 'refs/tags/tcc-v')" in TEXTO
    assert "permissions:\n  contents: read" in TEXTO  # o padrão do arquivo: só leitura
    # o LibreOffice muda a paginação entre versões: o 24.2 (Ubuntu 24.04) dá as 30 páginas conferidas; o 26.2 do
    # ubuntu-latest (26.04) deu 31 com o mesmo .docx (23/11). O runner fica fixo, e o PDF é guardado mesmo na falha
    texto = TEXTO[TEXTO.index("  texto:") : TEXTO.index("  release:")]
    assert re.findall(r"runs-on: (\S+)", texto) == ["ubuntu-24.04"], texto
    assert re.search(r"if: always\(\)\n\s+uses: actions/upload-artifact@v4", texto)


def _ler(nome: str) -> str:
    return (paths.RAIZ / ".github" / nome).read_text(encoding="utf-8")


def test_o_dependabot():
    """As bibliotecas, as actions e a imagem do Python conferidas toda semana; os pedidos vão para o ramo de trabalho
    (nunca direto para o main) e nada entra sozinho: cada um é um pull request para o Daniel decidir."""
    dependabot = _ler("dependabot.yml")
    for ecossistema in ("pip", "github-actions", "docker"):
        assert f'package-ecosystem: "{ecossistema}"' in dependabot, ecossistema
    assert dependabot.count("target-branch: tcc18-plataforma") == 3


def test_a_seguranca():
    seguranca = _ler("workflows/seguranca.yml")
    assert "pip-audit" in seguranca
    assert "gitleaks" in seguranca and "--config .gitleaks.toml" in seguranca and "fetch-depth: 0" in seguranca
    assert "trivy" in seguranca and " fs " in seguranca and " image " in seguranca
    assert "permissions:\n  contents: read" in seguranca and "write" not in seguranca


def test_a_recaptura_diaria():
    recaptura = _ler("workflows/recaptura.yml")
    assert re.search(r'cron: "\d+ \d+ \* \* \*"', recaptura)  # todo dia
    assert "python -m lastrea.layers.recapture.recapture" in recaptura
    assert recaptura.count("issues: write") == 1 and "permissions:\n  contents: read" in recaptura
    assert "gh issue create" in recaptura and "gh issue comment" in recaptura  # uma issue aberta por vez


def test_a_fumaca_semanal():
    fumaca = _ler("workflows/fumaca.yml")
    assert re.search(r'cron: "\d+ \d+ \* \* [0-6]"', fumaca)  # uma vez por semana
    compose = (paths.RAIZ / "compose.yaml").read_text(encoding="utf-8")
    versao = re.search(r"image: (ollama/ollama:[\d.]+)", compose).group(1)
    assert f"image: {versao}" in fumaca  # o mesmo Ollama do Docker e do estudo 2
    assert "qwen2.5:3b" in fumaca and "bge-m3" in fumaca
    assert "python -m lastrea.operations.smoke" in fumaca


def test_o_terraform_do_github():
    """O Terraform (doc 38, E9; infra/github): as verificações que o main exige são os nomes dos jobs da qualidade (um
    nome trocado num lado deixaria o main esperando para sempre um job que não existe); o rótulo é o da recaptura; o
    estado do Terraform fica fora do Git."""
    pasta = paths.RAIZ / "infra" / "github"
    hcl = "\n".join(f.read_text(encoding="utf-8") for f in sorted(pasta.glob("*.tf")))
    jobs = re.findall(r"^  \w[\w-]*:\n(?:    #.*\n)*    name: (.+)$", WORKFLOW, re.M)  # com os comentários do job
    exigidas = re.findall(r'^\s+"(.+)",\s*#\s*job', hcl, re.M)
    assert exigidas and set(exigidas) == set(jobs), (exigidas, jobs)
    assert (
        'name        = "recaptura"' in hcl and '"FBCA04"' in hcl and "--color FBCA04" in _ler("workflows/recaptura.yml")
    )
    assert re.search(r"proteger_main.*\n(.*\n)*?\s*default\s*=\s*false", hcl)  # o plano gratuito, privado: desligada
    ignorados = (paths.RAIZ / ".gitignore").read_text(encoding="utf-8")
    assert "*.tfstate" in ignorados and ".terraform/" in ignorados


def test_todos_os_workflows_sao_yaml_valido():
    """Um workflow com YAML inválido falha em 0 s no GitHub, sem rodar nada (o texto.yml em 23/11: um ": " no nome de
    um passo). Lidos como o GitHub lê, antes do push."""
    import yaml

    for arquivo in sorted((paths.RAIZ / ".github").rglob("*.yml")):
        documento = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
        assert isinstance(documento, dict), arquivo.name
