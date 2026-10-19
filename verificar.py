"""Roda as verificações do TCC em ordem, cada uma na sua pasta, e para na primeira falha.

  python verificar.py                        o congelamento e os quatro níveis (cerca de 1 minuto, sem Ollama)
  python verificar.py --neo4j-senha SENHA    o mesmo, conferindo as 16 consultas no Neo4j Desktop (instância iniciada)

  0. extras\\conferir_congelamento.py   o codigo-base igual ao da tag protocolo-congelado (SHA-256 de cada arquivo)
  1. codigo-base\\test_base.py   o artefato com dublês: LLM e embeddings falsos, com alucinações plantadas
  2. extras\\test_extras.py      os dados reais: as 7 conferências do exportador, os scripts, o Neo4j e a GPU simulada
  3. estudo\\0*.py               as contas do texto refeitas com numpy e comparadas com os números oficiais
  4. plataforma\\testes\\test_plataforma.py   a demonstração decide igual ao experimento; a chave e a API
     (a parte da API precisa de: pip install -r plataforma\\requirements.txt; sem isso, é pulada e avisada)
     plataforma\\testes\\test_papel.py         o controle experimental do papel do valor (escrito antes, TDD)

Os argumentos (como --neo4j-senha) vão para o test_extras.
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
AMBIENTE = {**os.environ, "PYTHONIOENCODING": "utf-8"}          # acentos certos na saída dos scripts filhos


def rodar(rotulo: str, script: Path, argumentos: list[str] = (), pasta: Path | None = None) -> None:
    """Roda um script com o mesmo Python deste; se falhar, mostra o fim da saída e para tudo."""
    inicio = time.time()
    r = subprocess.run([sys.executable, str(script), *argumentos], cwd=pasta or script.parent, env=AMBIENTE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    linhas = (r.stdout + r.stderr).strip().splitlines()
    if r.returncode != 0:
        print(f"FALHOU  {rotulo}  ({time.time() - inicio:.0f} s)")
        print("\n".join("        " + linha for linha in linhas[-15:]))
        sys.exit(1)
    print(f"ok      {rotulo}  ({time.time() - inicio:.0f} s)")
    for linha in linhas:                                         # o que o teste pulou não passa calado
        if "pulada" in linha:
            print(f"        {linha}")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rodar(f"{'0. o congelamento':30} extras/conferir_congelamento.py", RAIZ / "extras" / "conferir_congelamento.py")
    rodar(f"{'1. o artefato, com dublês':30} codigo-base/test_base.py", RAIZ / "codigo-base" / "test_base.py")
    rodar(f"{'2. os dados reais':30} extras/test_extras.py", RAIZ / "extras" / "test_extras.py", sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:                     # os cadernos salvam gráficos na pasta atual
        for caderno in sorted((RAIZ / "estudo").glob("0*.py")):
            rodar(f"{'3. as contas do texto':30} estudo/{caderno.name}", caderno, pasta=Path(tmp))
    for teste in ("test_plataforma.py", "test_papel.py"):
        caminho = RAIZ / "plataforma" / "testes" / teste
        if caminho.exists():
            rodar(f"{'4. a plataforma':30} plataforma/testes/{teste}", caminho)
    print("tudo ok")


if __name__ == "__main__":
    main()
