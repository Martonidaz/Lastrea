"""python -m lastrea.governance.access      (na raiz do repositório; o passo 1, lastrea\\operations\\step1_prepare, faz isto na primeira vez)

Gera uma chave nova para a API e a grava nos dois lugares que precisam dela:
  lastrea/.env        LASTREA_CHAVE_API_SHA256 = o hash (a API só guarda o hash)
  lastrea/chat/.env   OPENAI_API_KEY = a chave (o Open WebUI a manda em cada pedido)
                      WEBUI_SECRET_KEY = o segredo das sessões do Open WebUI (só se faltar)
Um .env que ainda não existe começa como cópia do .env.example da mesma pasta (com os comentários e, no chat,
os campos do OAuth).
Rodar de novo troca a chave, e a antiga deixa de valer: feche e abra de novo a API (passo 3) e o chat (passo 4).
A lógica está em api_key.py; este arquivo só a chama."""
from pathlib import Path

from lastrea.configuration import PASTA
from lastrea.governance.access.api_key import gravar_chave_nova


def main(pasta: Path = PASTA) -> None:
    api, chat = gravar_chave_nova(pasta)
    print(f"chave nova gravada: o hash em {api} e a chave em {chat} (não compartilhe esse arquivo).\n"
          "Se a API e o chat estavam abertos, feche-os (Ctrl+C) e abra de novo (lastrea\\operations\\step3_api e lastrea\\operations\\step4_chat).")


if __name__ == "__main__":
    main()
