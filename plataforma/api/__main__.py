"""python -m plataforma.api                  (na raiz do repositório, com o Ollama aberto)
python -m plataforma.api --reproducao     (sem Ollama: as respostas gravadas pelo experimento)

Sobe a API (o passo 3, operacao\\3_api\\subir_api.py, chama este arquivo e guarda o que ele escreve em
plataforma\\dados\\api.log). Confere a chave e o Ollama
(com o qwen2.5:3b e o bge-m3 baixados), carrega o índice e sobe a API em http://127.0.0.1:8000 (LASTREA_HOST e
LASTREA_PORTA, no plataforma/.env, mudam isso). 127.0.0.1 quer dizer "só este computador": ninguém na rede
alcança a API. Para parar: Ctrl+C.

No modo reprodução, as 106 perguntas do gabarito passam pelo mesmo caminho de resposta e saem na hora, com as
respostas que o experimento gravou (modelos/gravado.py); é o plano B da demonstração se o Ollama falhar ou o
tempo for curto (ao vivo, na CPU, o artefato leva cerca de 2 minutos por pergunta)."""
import argparse
import logging

import uvicorn

from plataforma.configuracao import carregar
from plataforma.servico.modelos import ollama
from plataforma.api.app import criar_app, montar_estado


def conferir_antes_de_subir(cfg, reproducao: bool) -> None:
    """Para com uma mensagem clara se faltar a chave, o Ollama ou um dos dois modelos."""
    if not cfg.chave_api_sha256:
        raise SystemExit("a API está sem chave: rode `python -m plataforma.governanca.acesso` na raiz do repositório antes")
    if not reproducao:
        situacao = ollama.situacao(cfg)
        if not situacao["ollama"]:
            raise SystemExit(f"o Ollama não respondeu em {cfg.ollama}: abra o aplicativo do Ollama e tente de novo "
                             "(ou use --reproducao, que não precisa dele)")
        faltam = [nome for papel, nome in (("modelo", cfg.modelo), ("embed", cfg.embed)) if not situacao[papel]]
        if faltam:
            raise SystemExit("faltam modelos no Ollama: " + "; ".join(f"ollama pull {nome}" for nome in faltam))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--reproducao", action="store_true", help="sem Ollama: as respostas gravadas pelo experimento")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cfg = carregar()
    conferir_antes_de_subir(cfg, a.reproducao)
    uvicorn.run(criar_app(montar_estado(cfg, reproducao=a.reproducao)), host=cfg.host, port=cfg.porta)


if __name__ == "__main__":
    main()
