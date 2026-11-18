"""Roda todas as verificações do repositório, em ordem, e para na primeira falha. Na raiz do repositório:

  python testes/verificar.py                        o congelamento e os quatro níveis (3 a 5 minutos, sem Ollama)
  python testes/verificar.py --neo4j-senha SENHA    o mesmo, conferindo as 16 consultas no Neo4j Desktop (iniciado)

  0. testes/conferir_congelamento.py   a pasta experimento igual à da tag protocolo-congelado (SHA-256 de cada arquivo)
  1. pesquisa/estudo1/test_base.py          o artefato com dublês: LLM e embeddings falsos, com alucinações plantadas
  2. testes/test_ferramentas.py        os dados reais: o exportador da linhagem, os scripts, o Neo4j e a GPU simulada
  3. academico/pesquisa/contas/0*.ipynb                   as contas do texto refeitas com numpy e comparadas com os números oficiais
                                       (cada caderno roda pelo testes/rodar_caderno.py, sem precisar do Jupyter)
  4. testes/test_sistema.py            o sistema decide igual ao experimento; a chave, a API e os dados do painel
     (a API precisa de: pip install -r requirements.txt; sem isso, é pulada e avisada)
     testes/test_papel.py              o controle experimental do papel do valor (escrito antes, TDD)
     testes/test_lakehouse.py          o lakehouse local (L1): restrições em SQL, a Tabela 1 e o time travel
     testes/test_estudo2.py            o estudo 2 com um LLM falso: filtros, selo e nada gravado em pesquisa/estudo1/
     testes/test_avaliar2.py           a avaliação do estudo 2 (congelada): perguntas plantadas e igual ao estudo 1
     testes/test_fecho_estudo2.py      o fecho da rodada do estudo 2: os 17 arquivos de plataforma/ congelados e intactos
     testes/test_preparar_rodada.py    a conferência antes da rodada (Ollama falso): recusa GPU, outro modelo, digest
     testes/test_conferir_janela.py    a janela da conferência do estudo 2, sem a janela: o formato, as recusas e o selo
     testes/test_recaptura.py          o R1, recaptura diária: fonte igual, fonte alterada, site fora do ar, frescor
     testes/test_selic.py              o R2, a Selic numa tabela Delta: carga incremental, consulta sem LLM, time travel
     testes/test_senha.py              o "esqueci a senha": a redefinição no banco do chat, com bcrypt
     testes/test_executar.py           os cinco passos de operacao/: dublês do Ollama e do navegador, e a API de ponta a ponta
     testes/test_painel_citacao.py     o painel e o experimento leem a citação do mesmo jeito (8 formas de "T2")
     testes/test_robustez.py           os caminhos de falha (lote 6): dados corrompidos, LGPD, fila, Host, chave, digest
     testes/test_compartilhar.py       o painel só de leitura e o chat pela internet: a vitrine, a máscara, o túnel
     testes/test_texto.py              o texto do TCC: citações, seções, figuras até 16 cm, numeração, glossário e Figura 3
     testes/test_metricas.py           as contas do painel por dia, no fuso de quem olha (e UTC sem fuso)
     testes/test_roteiro.py            o roteiro da apresentação (academico/docs/16) contra a API, o chat e o painel
     testes/test_fluxo3d.py            o Fluxo 3D (academico/docs/33): o andamento, o analítico e a página no navegador
     testes/test_painel_navegador.py   o painel num Chromium de verdade (opcional: sem o Playwright, é pulado e avisado)

Os argumentos (como --neo4j-senha) vão para o test_ferramentas. Termina em "tudo ok".
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]                       # a raiz do repositório
TESTES = RAIZ / "testes"
ESTUDO2_NO_RAMO_DO_PROTOCOLO = ("test_estudo2.py", "test_avaliar2.py", "test_fecho_estudo2.py", "test_preparar_rodada.py",
                                "test_conferir_janela.py")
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
    rodar(f"{'0. o congelamento':30} testes/conferir_congelamento.py", TESTES / "conferir_congelamento.py")
    rodar(f"{'1. o artefato, com dublês':30} pesquisa/estudo1/test_base.py", RAIZ / "pesquisa" / "estudo1" / "test_base.py")
    rodar(f"{'2. os dados reais':30} testes/test_ferramentas.py", TESTES / "test_ferramentas.py", sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:                     # os cadernos salvam gráficos na pasta atual
        for caderno in sorted((RAIZ / "academico" / "pesquisa" / "contas").glob("0*.ipynb")):
            rodar(f"{'3. as contas do texto':30} academico/pesquisa/contas/{caderno.name}", TESTES / "rodar_caderno.py", [str(caderno)],
                  pasta=Path(tmp))
    for teste in ("test_sistema.py", "test_papel.py", "test_lakehouse.py", "test_recaptura.py", "test_selic.py", "test_senha.py", "test_executar.py", "test_painel_citacao.py", "test_robustez.py", "test_compartilhar.py", "test_texto.py", "test_rastreabilidade.py", "test_diagnostico.py", "test_violacoes.py", "test_fila.py", "test_metricas.py", "test_roteiro.py", "test_fluxo3d.py", "test_painel_navegador.py"):
        rodar(f"{'4. a plataforma':30} testes/{teste}", TESTES / teste, pasta=RAIZ)
    # O estudo 2 roda no ramo tcc16-objetividade, com as pastas onde o protocolo as congelou (academico/docs/24, seção 11.1):
    # o avaliar2.py congelado procura experimento/ e importa sistema.*, que esta árvore renomeou. Depois da rodada,
    # os resultados vêm para academico/pesquisa/estudo2 e estes testes passam a conferir o commit da rodada.
    for teste in ESTUDO2_NO_RAMO_DO_PROTOCOLO:
        print(f"pulado  {'4. o estudo 2':30} testes/{teste}  (roda no ramo tcc16-objetividade até a rodada única)")
    print("tudo ok")


if __name__ == "__main__":
    main()
