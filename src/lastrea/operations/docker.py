r"""python -m lastrea docker: a mesma Lastrea pelo Docker Desktop (doc 38, E6).

Sobe, com o compose.yaml da raiz, quatro contêineres:
  ollama    o Ollama, com os modelos de hoje (a pasta %USERPROFILE%\.ollama\models, se existir: os mesmos digests)
  modelos   baixa só o modelo que falta (qwen2.5:3b e bge-m3) e termina; nunca atualiza um que já existe
  lastrea   a API e o painel, com o mesmo comando do `python -m lastrea` (start.API), na rede do ollama: o código
            congelado chama o Ollama em localhost, e ali localhost é o Ollama
  chat      o Open WebUI na versão testada, com a pasta do chat de hoje (a conta de administrador continua)

O que este comando faz, nesta ordem: confere o Docker e as portas 8000 e 3000 livres; cria as chaves na primeira vez
(como o `python -m lastrea`); escreve o ambiente do chat em data\docker\chat.env (o .env.chat e os padrões do chat, de
lastrea/chat/open_webui.py: uma fonte só); `docker compose up -d --build`; espera a API e abre o painel, já dentro.
FICA ABERTO, e enquanto fica o notebook não suspende (as Rodadas longas rodam dentro do contêiner, onde o Windows não
alcança). O Ctrl+C para os contêineres (docker compose stop): nada é apagado, e o próximo `python -m lastrea docker`
volta de onde parou.
"""

import os
import subprocess
import sys
import time
import webbrowser
from collections.abc import Callable
from pathlib import Path

from lastrea import paths
from lastrea.chat import open_webui
from lastrea.configuration import pasta_do_chat
from lastrea.operations import common as comum

URL = "http://127.0.0.1:8000"  # a porta que o compose.yaml publica (só neste computador)
PORTAS = (8000, comum.PORTA_CHAT)
ENV_DO_CHAT = paths.DADOS / "docker" / "chat.env"  # fora do Git (data/), como o .env.chat: tem a chave da API
ESPERA = 600  # na primeira vez, a imagem é construída e as do Ollama e do chat são baixadas (alguns GB)


def pasta_dos_modelos() -> Path:
    """Onde o Ollama deste computador guarda os modelos: OLLAMA_MODELS, se foi definido; senão, o padrão dele."""
    definida = os.environ.get("OLLAMA_MODELS")
    return Path(definida) if definida else Path.home() / ".ollama" / "models"


def ambiente_do_compose(link: str, modelos: Path | None = None, chat: Path | None = None) -> dict:
    """As variáveis que o compose.yaml lê (as ${...} dele). Sem a pasta dos modelos, fica o volume (e o serviço modelos
    baixa); a pasta do chat é criada se faltar (um chat novo, que pede a primeira conta)."""
    modelos = pasta_dos_modelos() if modelos is None else modelos
    chat = pasta_do_chat() / "dados" if chat is None else chat
    chat.mkdir(parents=True, exist_ok=True)
    ambiente = {
        "LASTREA_REPOSITORIO": str(paths.RAIZ),
        "LASTREA_CHAT_DADOS": str(chat),
        "LASTREA_PAINEL_LINK": link,
    }
    if modelos.is_dir():
        ambiente["LASTREA_MODELOS_OLLAMA"] = str(modelos)
    return ambiente


def escrever_env_do_chat(destino: Path = ENV_DO_CHAT, arquivo: Path = open_webui.ENV) -> None:
    """O ambiente do contêiner do chat: o mesmo do chat sem Docker (o .env.chat e os padrões), sem nada do terminal.
    O lugar dos dados (DATA_DIR) é o do contêiner; o endereço da API, o compose.yaml define (environment vence)."""
    ambiente = open_webui.ambiente(arquivo, base={})
    ambiente.pop("DATA_DIR", None)
    destino.parent.mkdir(parents=True, exist_ok=True)
    # no arquivo do compose, $ começa uma variável: $$ é o $ literal (uma chave com $ chegaria cortada)
    linhas = [f"{chave}={valor.replace('$', '$$')}" for chave, valor in sorted(ambiente.items())]
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def _rodar(argumentos: list[str], env: dict | None = None, quieto: bool = False) -> int:
    saida = subprocess.DEVNULL if quieto else None
    return subprocess.run(argumentos, cwd=paths.RAIZ, env=env, stdout=saida, stderr=saida).returncode


def _preparar() -> None:
    from lastrea.operations import prepare

    if prepare.preparar_chaves():
        print("  chaves: criadas agora (.env e .env.chat; não compartilhe esses arquivos)")
    comum.LOGS.mkdir(parents=True, exist_ok=True)


def _ficar() -> None:
    while True:
        time.sleep(60)


def subir(
    rodar: Callable[..., int] = _rodar,
    esperar: Callable[[str, float], bool] = comum.esperar,
    porta_ocupada: Callable[[int], bool] = comum.porta_ocupada,
    preparar: Callable[[], None] = _preparar,
    ficar: Callable[[], None] = _ficar,
    env_do_chat: Path = ENV_DO_CHAT,
    arquivo_env_chat: Path = open_webui.ENV,
) -> int:
    """Sobe a Lastrea no Docker e fica aberto até o Ctrl+C. Os parâmetros existem para o teste trocar o Docker."""
    from lastrea.operations.rounds import acordado

    print("\nLastrea no Docker: o Ollama, a API e o chat\n", flush=True)
    if rodar(["docker", "compose", "version"], quieto=True) != 0:
        raise SystemExit("  o Docker não respondeu: abra o Docker Desktop, espere ele dizer que está pronto e repita.")
    for porta in PORTAS:
        if porta_ocupada(porta):
            raise SystemExit(
                f"  a porta {porta} já está ocupada: a Lastrea já está aberta (pelo `python -m lastrea` ou pelo "
                "Docker)? Feche-a antes."
            )
    preparar()
    escrever_env_do_chat(env_do_chat, arquivo_env_chat)
    link = comum.gravar_link()
    try:
        ambiente = {**os.environ, **ambiente_do_compose(link)}
        print("  docker compose up (na primeira vez, baixa as imagens e constrói a da Lastrea: alguns minutos) ...")
        if rodar(["docker", "compose", "up", "-d", "--build"], env=ambiente) != 0:
            raise SystemExit("  o docker compose up falhou: a mensagem está logo acima.")
        if not esperar(f"{URL}/saude", ESPERA):
            print("  a API não respondeu em 10 min: veja `docker compose logs lastrea`", flush=True)
        else:
            link_valido = comum.tirar_link()
            if not os.environ.get("LASTREA_SEM_NAVEGADOR"):
                webbrowser.open_new_tab(f"{URL}/admin" + (f"#entrada={link_valido}" if link_valido else ""))
            print(
                f"\nNo ar: o painel em {URL}/admin e o chat em http://127.0.0.1:{comum.PORTA_CHAT}\n"
                "  A API começa no modo demonstração; pela aba Serviços do painel, o modo execução (o Ollama já está\n"
                "  no ar, aberto pelo Docker). Enquanto este terminal fica aberto, o notebook não suspende.\n"
                "  Ctrl+C aqui para os contêineres (nada é apagado).\n",
                flush=True,
            )
        try:
            with acordado():
                ficar()
        except KeyboardInterrupt:
            print("\n  parando os contêineres (docker compose stop) ...", flush=True)
            rodar(["docker", "compose", "stop"], env=ambiente)
        return 0
    finally:
        comum.LINK.unlink(missing_ok=True)  # o link vale uma vez: não fica para trás


if __name__ == "__main__":
    sys.exit(subir())
