"""Roda todas as verificações do repositório, em ordem, e para na primeira falha. Na raiz do repositório:

  python tests/verify.py                        o congelamento e os quatro níveis (3 a 5 minutos, sem Ollama)
  python tests/verify.py --neo4j-senha SENHA    o mesmo, conferindo as 16 consultas no Neo4j Desktop (iniciado)

  0. tests/check_freeze.py   a pasta experimento igual à da tag protocolo-congelado (SHA-256 de cada arquivo)
  1. lastrea/frozen_experiment/test_base.py          o artefato com dublês: LLM e embeddings falsos, com alucinações plantadas
  2. tests/test_tools.py        os dados reais: o exportador da linhagem, os scripts, o Neo4j e a GPU simulada
  3. academic/research/notebooks/0*.ipynb                   as contas do texto refeitas com numpy e comparadas com os números oficiais
                                       (cada caderno roda pelo tests/run_notebook.py, sem precisar do Jupyter)
  4. tests/test_system.py            o sistema decide igual ao experimento; a chave, a API e os dados do painel
     (a API precisa de: pip install -r requirements.txt; sem isso, é pulada e avisada)
     tests/test_value_role.py              o controle experimental do papel do valor (escrito antes, TDD)
     tests/test_lakehouse.py          o lakehouse local (L1): restrições em SQL, a Tabela 1 e o time travel
     tests/test_study2.py            o estudo 2 com um LLM falso: filtros, selo e nada gravado em lastrea/frozen_experiment/
     tests/test_evaluate2.py           a avaliação do estudo 2 (congelada): perguntas plantadas e igual ao estudo 1
     tests/test_study2_closure.py      o fecho da rodada do estudo 2: os 17 arquivos de lastrea/ congelados e intactos
     tests/test_prepare_run.py    a conferência antes da rodada (Ollama falso): recusa GPU, outro modelo, digest
     tests/test_review_window.py    a janela da conferência do estudo 2, sem a janela: o formato, as recusas e o selo
     tests/test_recapture.py          o R1, recaptura diária: fonte igual, fonte alterada, site fora do ar, frescor
     tests/test_selic.py              o R2, a Selic numa tabela Delta: carga incremental, consulta sem LLM, time travel
     tests/test_password.py              o "esqueci a senha": a redefinição no banco do chat, com bcrypt
     tests/test_operations.py           o start.py e os serviços do painel: dublês do Ollama e do chat, e a API de ponta a ponta
     tests/test_panel_citation.py     o painel e o experimento leem a citação do mesmo jeito (8 formas de "T2")
     tests/test_robustness.py           os caminhos de falha (lote 6): dados corrompidos, LGPD, fila, Host, chave, digest
     tests/test_sharing.py       o painel só de leitura e o chat pela internet: a vitrine, a máscara, o túnel
     tests/test_text.py              o texto do TCC: citações, seções, figuras até 16 cm, numeração, glossário e Figura 3
     tests/test_metrics.py           as contas do painel por dia, no fuso de quem olha (e UTC sem fuso)
     tests/test_script.py            o roteiro da apresentação (academic/docs/16) contra a API, o chat e o painel
     tests/test_conversation.py       a Lastrea (automático): as travas do TCC; sem a resposta, as fontes ou a internet
     tests/test_prov.py               o PROV de uma consulta: entidades, atividades e agentes, com as relações do W3C
     tests/test_samples.py            as 5 amostras de cada consulta e as contas do s e das entropias
     tests/test_analytics.py          o Analytics: a CPU e a memória de cada chamada, o tempo medido e o CSV/XLSX/PDF
     tests/test_sql_console.py        o console SQL: as tabelas Delta, só consultas, sem arquivos, 500 linhas e o tempo
     tests/test_model_roles.py        os modelos de cada papel: responder, gerar e conferir; a troca e a auditoria
     tests/test_estudo3.py            o estudo 3, com dublês: a exclusão, o selo, o 2º conferente, o avaliar3 e o congelamento
     tests/test_flow_3d.py            o Fluxo 3D (academic/docs/33): o andamento, o analítico e a página no navegador
     tests/test_panel_browser.py   o painel num Chromium de verdade (opcional: sem o Playwright, é pulado e avisado)

Os argumentos (como --neo4j-senha) vão para o test_ferramentas. Termina em "tudo ok".
"""

import os
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
TESTES = paths.RAIZ / "tests"
ESTUDO2_NO_RAMO_DO_PROTOCOLO = (
    "test_study2.py",
    "test_evaluate2.py",
    "test_study2_closure.py",
    "test_prepare_run.py",
    "test_review_window.py",
)
# as pastas de scripts acadêmicos que os testes importam: a lista do pyproject.toml ([tool.pytest.ini_options]
# pythonpath), a mesma que o pytest usa (doc 38)
_PYPROJECT = tomllib.loads((paths.RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
SCRIPTS = [str(paths.RAIZ / p) for p in _PYPROJECT["tool"]["pytest"]["ini_options"]["pythonpath"]]
AMBIENTE = {
    **os.environ,
    "PYTHONIOENCODING": "utf-8",  # acentos certos na saída dos scripts filhos
    "PYTHONPATH": os.pathsep.join([*SCRIPTS, *filter(None, [os.environ.get("PYTHONPATH")])]),
}


def rodar(rotulo: str, script: Path, argumentos: list[str] = (), pasta: Path | None = None) -> None:
    """Roda um script com o mesmo Python deste; se falhar, mostra o fim da saída e para tudo."""
    inicio = time.time()
    r = subprocess.run(
        [sys.executable, str(script), *argumentos],
        cwd=pasta or script.parent,
        env=AMBIENTE,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    linhas = (r.stdout + r.stderr).strip().splitlines()
    if r.returncode != 0:
        print(f"FALHOU  {rotulo}  ({time.time() - inicio:.0f} s)")
        print("\n".join("        " + linha for linha in linhas[-15:]))
        sys.exit(1)
    print(f"ok      {rotulo}  ({time.time() - inicio:.0f} s)")
    for linha in linhas:  # o que o teste pulou não passa calado
        if "pulada" in linha:
            print(f"        {linha}")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rodar(f"{'0. o congelamento':30} tests/check_freeze.py", TESTES / "check_freeze.py")
    rodar(f"{'1. o artefato, com dublês':30} frozen_experiment/test_base.py", paths.EXPERIMENTO / "test_base.py")
    rodar(f"{'2. os dados reais':30} tests/test_tools.py", TESTES / "test_tools.py", sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:  # os cadernos salvam gráficos na pasta atual
        for caderno in sorted((paths.ACADEMICO / "research" / "notebooks").glob("0*.ipynb")):
            rodar(
                f"{'3. as contas do texto':30} academic/research/notebooks/{caderno.name}",
                TESTES / "run_notebook.py",
                [str(caderno)],
                pasta=Path(tmp),
            )
    for teste in (
        "test_paths.py",
        "test_ci.py",
        "test_rounds.py",
        "test_system.py",
        "test_value_role.py",
        "test_lakehouse.py",
        "test_recapture.py",
        "test_selic.py",
        "test_password.py",
        "test_operations.py",
        "test_panel_citation.py",
        "test_robustness.py",
        "test_sharing.py",
        "test_text.py",
        "test_traceability.py",
        "test_diagnostics.py",
        "test_violations.py",
        "test_queue.py",
        "test_metrics.py",
        "test_script.py",
        "test_conversation.py",
        "test_prov.py",
        "test_samples.py",
        "test_analytics.py",
        "test_sql_console.py",
        "test_model_roles.py",
        "test_estudo3.py",
        "test_flow_3d.py",
        "test_panel_browser.py",
    ):
        rodar(f"{'4. a plataforma':30} tests/{teste}", TESTES / teste, pasta=RAIZ)
    # O estudo 2 roda no ramo tcc16-objetividade, com as pastas onde o protocolo as congelou (academic/docs/24, seção 11.1):
    # o avaliar2.py congelado procura experimento/ e importa sistema.*, que esta árvore renomeou. Depois da rodada,
    # os resultados vêm para academic/research/study2 e estes testes passam a conferir o commit da rodada.
    for teste in ESTUDO2_NO_RAMO_DO_PROTOCOLO:
        print(f"pulado  {'4. o estudo 2':30} tests/{teste}  (roda no ramo tcc16-objetividade até a rodada única)")
    print("tudo ok")


if __name__ == "__main__":
    main()
