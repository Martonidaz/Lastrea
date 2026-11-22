"""Roda as células de código de um caderno (.ipynb) como se fosse um script, sem precisar do Jupyter.

    python tests/run_notebook.py academic/research/notebooks/05_metrics.ipynb          (em C:\\Lastrea\\lastrea, a pasta do repositório)

Para que serve: os cadernos de academic/research/notebooks/ refazem as contas do TCC com os dados reais e conferem com `assert` os
números oficiais (se algum número divergir, param com AssertionError). O verify.py (nível 3) roda cada caderno
por este script, e o resultado é o mesmo do "Run All" do VS Code, com três diferenças pequenas:

  - os gráficos não abrem janela: cada caderno grava fig_*.png na pasta atual (o verificar usa uma pasta
    temporária, para não sujar o repositório);
  - as linhas "mágicas" do IPython (as que começam por % ou !) são puladas: não são Python;
  - __file__ aponta para o caderno, para ele achar lastrea/lineage/lineage.json a partir da própria pasta.

Por que não `jupyter nbconvert --execute`: ele exige o Jupyter instalado e reescreve o caderno com as saídas
novas; para conferir os números, basta o Python e o numpy.

Cada célula é compilada com o nome "caderno [célula N]": um erro aponta a célula, como no Jupyter.
"""
import json
import os
import sys
from pathlib import Path


def celulas_de_codigo(caderno: Path) -> list[tuple[int, str]]:
    """(número da célula, contando todas, como no Jupyter; o código dela sem as linhas mágicas)."""
    dados = json.loads(caderno.read_text(encoding="utf-8"))
    celulas = []
    for n, celula in enumerate(dados["cells"], 1):
        if celula["cell_type"] == "code":
            linhas = "".join(celula["source"]).splitlines()
            codigo = "\n".join(linha for linha in linhas if not linha.lstrip().startswith(("%", "!")))
            celulas.append((n, codigo))
    return celulas


def rodar(caderno: Path) -> None:
    os.environ.setdefault("MPLBACKEND", "Agg")                 # matplotlib sem janela (grava os PNG)
    caderno = caderno.resolve()
    globais = {"__name__": "__main__", "__file__": str(caderno)}
    for n, codigo in celulas_de_codigo(caderno):
        exec(compile(codigo, f"{caderno.name} [célula {n}]", "exec"), globais)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 2 or not sys.argv[1].endswith(".ipynb"):
        raise SystemExit("uso: python tests/run_notebook.py academic/research/notebooks/NN_nome.ipynb")
    rodar(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
