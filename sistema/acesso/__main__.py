"""python -m sistema.acesso      (na raiz do repositório; o iniciar.py roda sozinho na primeira vez)

Gera uma chave nova para a API e a grava nos dois lugares que precisam dela:
  sistema/.env        LASTREA_CHAVE_API_SHA256 = o hash (a API só guarda o hash)
  sistema/chat/.env   OPENAI_API_KEY = a chave (o Open WebUI a manda em cada pedido)
                      WEBUI_SECRET_KEY = o segredo das sessões do Open WebUI (só se faltar)
Um .env que ainda não existe começa como cópia do .env.exemplo da mesma pasta (com os comentários e, no chat,
os campos do OAuth).
Rodar de novo troca a chave, e a antiga deixa de valer: reinicie a API e o chat depois (o iniciar.py faz os
dois)."""
import secrets
from pathlib import Path

from ..configuracao import PASTA
from .chave_api import gerar, resumo

NOMES_ANTIGOS = frozenset({"PLATAFORMA_CHAVE_API_SHA256"})      # o nome da variável até 22/10/2026


def atualizar_env(arquivo: Path, valores: dict, so_se_faltar: frozenset = frozenset(),
                  remover: frozenset = frozenset()) -> None:
    """Troca (ou acrescenta no fim) as linhas CHAVE=valor, mantendo as outras linhas e os comentários. As
    chaves em `so_se_faltar` só são escritas se ainda não tiverem valor; as em `remover` saem do arquivo."""
    linhas = arquivo.read_text(encoding="utf-8").splitlines() if arquivo.exists() else []
    vistas, mantidas = set(), []
    for linha in linhas:
        chave, igual, valor = linha.partition("=")
        chave = chave.strip()
        if igual and not linha.lstrip().startswith("#"):
            if chave in remover:
                continue
            if chave in valores:
                if chave not in so_se_faltar or not valor.strip():
                    linha = f"{chave}={valores[chave]}"
                vistas.add(chave)
        mantidas.append(linha)
    mantidas += [f"{chave}={valor}" for chave, valor in valores.items() if chave not in vistas]
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text("\n".join(mantidas) + "\n", encoding="utf-8")


def main(pasta: Path = PASTA) -> None:
    chave = gerar()
    api, chat = pasta / ".env", pasta / "chat" / ".env"
    for arquivo in (api, chat):
        exemplo = arquivo.with_name(".env.exemplo")
        if not arquivo.exists() and exemplo.exists():
            arquivo.write_text(exemplo.read_text(encoding="utf-8"), encoding="utf-8")
    atualizar_env(api, {"LASTREA_CHAVE_API_SHA256": resumo(chave)}, remover=NOMES_ANTIGOS)
    atualizar_env(chat, {"OPENAI_API_KEY": chave, "WEBUI_SECRET_KEY": secrets.token_urlsafe(32)},
                  so_se_faltar=frozenset({"WEBUI_SECRET_KEY"}))
    print(f"chave nova gravada: o hash em {api} e a chave em {chat} (não compartilhe esse arquivo).\n"
          "Reinicie a API e o chat para valer (python -m sistema.iniciar).")


if __name__ == "__main__":
    main()
