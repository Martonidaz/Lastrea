r"""Sobe a Lastrea e abre o painel do administrador; pelo painel, você liga o resto (academic/docs/adr/0018).

    python -m lastrea               a API no modo demonstração, e o painel aberto no navegador
    python -m lastrea --share       o mesmo, e também o painel só de leitura pela internet (operations/sharing)
    python -m lastrea atualizar     git pull, a instalação (se as dependências mudaram) e o verify (operations/update.py)
    python -m lastrea docker        a mesma Lastrea pelo Docker Desktop: o Ollama, a API e o chat (operations/docker.py)

De qualquer pasta, com o ambiente do TCC ativo (C:\Lastrea\lastrea\venv\Scripts\Activate.ps1; doc 38). FICA ABERTO neste
terminal; o Ctrl+C fecha tudo. O que faz:
  1. confere as bibliotecas e, na primeira vez, cria as chaves (operations/prepare.py);
  2. confere a porta da API (8000) livre;
  3. sobe a API no modo demonstração (as respostas que o experimento gravou: não precisa do Ollama), com os
     serviços ligados: pelo painel, aba Serviços, você liga o Ollama e o chat e passa para o modo execução;
  4. quando a API responde, abre o painel no navegador, já dentro (o link vale uma vez, por 10 minutos).
Tudo o que a API escreve fica também em data\api.log; o Ollama e o chat, em ollama.log e chat.log.
"""

import argparse
import os
import subprocess
import sys
import threading
import webbrowser

from lastrea.operations import common as comum
from lastrea.operations import prepare as preparar

COMPARTILHAR = [sys.executable, "-m", "lastrea.operations.sharing.share_panel"]
# a API no modo demonstração, com os serviços do painel: o mesmo comando do contêiner lastrea (compose.yaml; test_docker)
API = [sys.executable, "-m", "lastrea.api", "--reproducao", "--servicos"]


def preparar_tudo(cfg) -> None:
    """O que precisa estar pronto antes da API: as bibliotecas, as chaves e a porta livre."""
    faltam = preparar.faltando()
    if faltam:
        raise SystemExit(
            f"  faltam bibliotecas ({', '.join(faltam)}). Com o ambiente do TCC ativo, em C:\\Lastrea\\lastrea: "
            "pip install -e ."
        )
    if preparar.remover_pth_antigo():
        print("  saiu o atalho antigo do venv (lastrea_repositorio.pth): o pacote agora é instalado (pip install -e .)")
    for movido in preparar.migrar_da_pasta_antiga():
        print(f"  da pasta antiga: {movido}")
    if preparar.preparar_chaves():
        print("  chaves: criadas agora (.env e .env.chat; não compartilhe esses arquivos)")
    comum.LOGS.mkdir(parents=True, exist_ok=True)
    if comum.porta_ocupada(cfg.porta):
        raise SystemExit(
            f"  a porta {cfg.porta} já está ocupada: a Lastrea já está aberta em outro terminal? "
            "Feche-a lá (Ctrl+C) ou use a que já está aberta."
        )


def quando_no_ar(url: str, compartilhar: bool, abertos: list) -> None:
    """Numa thread: espera a API responder, abre o painel e, com --share, o link só de leitura."""
    if not comum.esperar(f"{url}/saude", 120):
        print("  a API não respondeu em 2 min: veja o fim do lastrea\\data\\api.log", flush=True)
        return
    link = comum.tirar_link()
    if not os.environ.get("LASTREA_SEM_NAVEGADOR"):
        webbrowser.open_new_tab(f"{url}/admin" + (f"#entrada={link}" if link else ""))
    print(
        f"\nAPI no ar em {url}, no modo demonstração; painel aberto em {url}/admin\n"
        "  (se ele pedir entrada: a conta de administrador do chat)\n"
        "Pela aba Serviços do painel: o Ollama, o chat e o modo execução. Ctrl+C aqui fecha tudo.\n",
        flush=True,
    )
    if compartilhar:
        abertos.append(subprocess.Popen(COMPARTILHAR, cwd=comum.RAIZ))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument(
        "acao",
        nargs="?",
        default="subir",
        choices=("subir", "atualizar", "docker"),
        help="subir (o padrão): a API e o painel; atualizar: git pull, a instalação e o verify, parando no primeiro "
        "erro; docker: o Ollama, a API e o chat em contêineres (Docker Desktop)",
    )
    p.add_argument("--share", action="store_true", help="também o painel só de leitura pela internet")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.acao == "atualizar":
        from lastrea.operations import update

        update.main()
        return
    if a.acao == "docker":
        from lastrea.operations import docker

        sys.exit(docker.subir())
    print("\nLastrea: subindo a API e abrindo o painel\n", flush=True)
    cfg = comum.carregar()
    preparar_tudo(cfg)
    url = comum.url_api(cfg)
    link = comum.gravar_link()
    abertos: list[subprocess.Popen] = []
    threading.Thread(target=quando_no_ar, args=(url, a.share, abertos), daemon=True).start()
    print(f"  subindo a API em {url}, no modo demonstração (carregando o índice) ... Ctrl+C fecha.\n", flush=True)
    try:
        codigo = comum.rodar(
            "api",
            API,
            {**os.environ, "LASTREA_PAINEL_LINK": link, "LASTREA_OLLAMA": cfg.ollama},
            comum.LOGS / "api.log",
        )
    finally:
        comum.LINK.unlink(missing_ok=True)  # com a API fechada, o link não vale mais
        for processo in abertos:
            comum.fechar(processo)
    sys.exit(codigo)


if __name__ == "__main__":
    main()
