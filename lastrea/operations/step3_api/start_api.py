r"""Passo 3 de 5: subir a API da Lastrea (a base, a busca, o modelo e os controles) em http://127.0.0.1:8000.

    python lastrea\operations\step3_api\start_api.py                  ao vivo: o modelo de verdade, pelo Ollama (passo 2 antes)
    python lastrea\operations\step3_api\start_api.py --reproducao     sem o Ollama: as 106 perguntas do gabarito, com as respostas
                                                        que o experimento gravou (o plano B da demonstração)

A API FICA ABERTA neste terminal: abra outro para os passos 4 e 5. Para fechar: Ctrl+C aqui.
  1. confere a chave (passo 1), a porta 8000 livre e, ao vivo, o Ollama com os dois modelos (passo 2);
  2. cria o link de uso único do painel (o passo 5 o abre: entra sem senha, uma vez, por 10 minutos);
  3. sobe a API (python -m lastrea.api), que carrega o índice (alguns segundos) e avisa quando está no ar.
Tudo o que a API escreve fica também em lastrea\data\api.log.
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # a pasta operacao (o common.py)
import common as comum  # noqa: E402

from lastrea.api.__main__ import conferir_antes_de_subir  # noqa: E402


def conferir(cfg, reproducao: bool, porta_ocupada=comum.porta_ocupada) -> None:
    """Para com uma mensagem que diz qual passo resolve: a chave (1), o Ollama (2) ou a porta ocupada."""
    if porta_ocupada(cfg.porta):
        raise SystemExit(f"  a porta {cfg.porta} já está ocupada: a API já está aberta em outro terminal? "
                         "Feche-a lá (Ctrl+C) ou use a que já está aberta.")
    try:
        conferir_antes_de_subir(cfg, reproducao)        # a mesma conferência do `python -m lastrea.api`
    except SystemExit as erro:
        passo = "1" if "chave" in str(erro) else "2"
        raise SystemExit(f"  {erro}\n  O passo {passo} resolve: {comum.COMANDO[int(passo)]}") from None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--reproducao", action="store_true", help="sem o Ollama: as respostas gravadas pelo experimento")
    a = p.parse_args()
    comum.comecar(3, "a API" + (" (modo reprodução, sem o Ollama)" if a.reproducao else ""))
    cfg = comum.carregar()
    conferir(cfg, a.reproducao)
    url = comum.url_api(cfg)
    link = comum.gravar_link()
    print(f"  subindo a API em {url} (carregando o índice) ... Ctrl+C fecha.\n")
    try:
        codigo = comum.rodar("api", [sys.executable, "-m", "lastrea.api", *(["--reproducao"] if a.reproducao else [])],
                             {**os.environ, "LASTREA_PAINEL_LINK": link, "LASTREA_OLLAMA": cfg.ollama},
                             comum.LOGS / "api.log",
                             pronto=(f"{url}/saude", f"API no ar em {url}. Deixe este terminal aberto.\n"
                                     f"Próximo, num terminal novo: {comum.COMANDO[4]}   (sem o chat: {comum.COMANDO[5]})"))
    finally:
        comum.LINK.unlink(missing_ok=True)              # com a API fechada, o link não vale mais
    sys.exit(codigo)


if __name__ == "__main__":
    main()
