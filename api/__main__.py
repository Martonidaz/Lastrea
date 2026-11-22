"""python -m lastrea.api                          (em C:\\Lastrea\\lastrea, com o Ollama aberto)
python -m lastrea.api --reproducao             (sem Ollama: as respostas gravadas pelo experimento)
python -m lastrea.api --reproducao --servicos  (o que o start.py roda: o painel liga o Ollama, o chat e o modo)

Sobe a API (o start.py, na raiz, chama este arquivo e guarda o que ele escreve em lastrea/data/api.log). Com
--servicos, a rota POST /admin/servicos/{nome}/{acao} existe, e, ao fechar, a API fecha o que o painel abriu
(lastrea/operations/services.py; academic/docs/adr/0018). Confere a chave e o Ollama
(com o qwen2.5:3b e o bge-m3 baixados), carrega o índice e sobe a API em http://127.0.0.1:8000 (LASTREA_HOST e
LASTREA_PORTA, no lastrea/.env, mudam isso). 127.0.0.1 quer dizer "só este computador": ninguém na rede
alcança a API. Para parar: Ctrl+C.

No modo reprodução, as 106 perguntas do gabarito passam pelo mesmo caminho de resposta e saem na hora, com as
respostas que o experimento gravou (modelos/gravado.py); é o plano B da demonstração se o Ollama falhar ou o
tempo for curto (ao vivo, na CPU, o artefato leva cerca de 2 minutos por pergunta)."""
import argparse
import logging
import sys
from pathlib import Path

import uvicorn

from lastrea.configuration import carregar
from lastrea.serving.models import ollama
from lastrea.api.app import criar_app, montar_estado


def conferir_antes_de_subir(cfg, reproducao: bool) -> None:
    """Para com uma mensagem clara se faltar a chave, o Ollama ou um dos dois modelos."""
    if not cfg.chave_api_sha256:
        raise SystemExit("a API está sem chave: rode `python -m lastrea.governance.access` em C:\\Lastrea\\lastrea antes")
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
    p.add_argument("--servicos", action="store_true", help="o painel liga o Ollama e o chat e troca o modo (start.py)")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cfg = carregar()
    conferir_antes_de_subir(cfg, a.reproducao)
    estado = montar_estado(cfg, reproducao=a.reproducao)
    if a.servicos:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "operations"))
        from services import Servicos                            # noqa: PLC0415 (só com --servicos)
        estado.servicos = Servicos(estado)
    try:
        uvicorn.run(criar_app(estado), host=cfg.host, port=cfg.porta)
    finally:
        if estado.servicos is not None:
            estado.servicos.desligar_tudo()                      # só o que o painel abriu


if __name__ == "__main__":
    main()
