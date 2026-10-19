"""python -m plataforma.autenticacao      (rode na pasta TCC)

Gera uma chave nova para a API e a grava nos dois lugares que precisam dela:
  plataforma/.env                     PLATAFORMA_CHAVE_API_SHA256 = o hash (a API só guarda o hash)
  plataforma/interface_usuario/.env   OPENAI_API_KEY = a chave (o Open WebUI a manda em cada pedido)
                                      WEBUI_SECRET_KEY = o segredo das sessões do Open WebUI (só se faltar)
Um .env que ainda não existe começa como cópia do .env.exemplo da mesma pasta (com os comentários e, na
interface, os campos do OAuth).
Rodar de novo troca a chave, e a antiga deixa de valer: reinicie a API e o Open WebUI depois."""
import secrets
from pathlib import Path

from ..configuracao import PASTA
from .chave_api import gerar, resumo


def atualizar_env(arquivo: Path, valores: dict, so_se_faltar: frozenset = frozenset()) -> None:
    """Troca (ou acrescenta no fim) as linhas CHAVE=valor, mantendo as outras linhas e os comentários. As
    chaves em `so_se_faltar` só são escritas se ainda não tiverem valor."""
    linhas = arquivo.read_text(encoding="utf-8").splitlines() if arquivo.exists() else []
    vistas = set()
    for i, linha in enumerate(linhas):
        chave, igual, valor = linha.partition("=")
        chave = chave.strip()
        if igual and not linha.lstrip().startswith("#") and chave in valores:
            if chave not in so_se_faltar or not valor.strip():
                linhas[i] = f"{chave}={valores[chave]}"
            vistas.add(chave)
    linhas += [f"{chave}={valor}" for chave, valor in valores.items() if chave not in vistas]
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main(pasta: Path = PASTA) -> None:
    chave = gerar()
    api, webui = pasta / ".env", pasta / "interface_usuario" / ".env"
    for arquivo in (api, webui):
        exemplo = arquivo.with_name(".env.exemplo")
        if not arquivo.exists() and exemplo.exists():
            arquivo.write_text(exemplo.read_text(encoding="utf-8"), encoding="utf-8")
    atualizar_env(api, {"PLATAFORMA_CHAVE_API_SHA256": resumo(chave)})
    atualizar_env(webui, {"OPENAI_API_KEY": chave, "WEBUI_SECRET_KEY": secrets.token_urlsafe(32)},
                  so_se_faltar=frozenset({"WEBUI_SECRET_KEY"}))
    print(f"chave nova gravada: o hash em {pasta / '.env'} e a chave em {webui} (não compartilhe esse arquivo).\n"
          "Reinicie a API e o Open WebUI para valer.")


if __name__ == "__main__":
    main()
