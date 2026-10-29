"""python -m sistema.acesso      (na raiz do repositório; o passo 1, executar\\1_preparar, faz isto na primeira vez)

Gera uma chave nova para a API e a grava nos dois lugares que precisam dela:
  sistema/.env        LASTREA_CHAVE_API_SHA256 = o hash (a API só guarda o hash)
  sistema/chat/.env   OPENAI_API_KEY = a chave (o Open WebUI a manda em cada pedido)
                      WEBUI_SECRET_KEY = o segredo das sessões do Open WebUI (só se faltar)
Um .env que ainda não existe começa como cópia do .env.exemplo da mesma pasta (com os comentários e, no chat,
os campos do OAuth).
Rodar de novo troca a chave, e a antiga deixa de valer: feche e abra de novo a API (passo 3) e o chat (passo 4).
A lógica está em chave_api.py; este arquivo só a chama."""
from pathlib import Path

from ..configuracao import PASTA
from .chave_api import gravar_chave_nova


def main(pasta: Path = PASTA) -> None:
    api, chat = gravar_chave_nova(pasta)
    print(f"chave nova gravada: o hash em {api} e a chave em {chat} (não compartilhe esse arquivo).\n"
          "Se a API e o chat estavam abertos, feche-os (Ctrl+C) e abra de novo (executar\\3_api e executar\\4_chat).")


if __name__ == "__main__":
    main()
