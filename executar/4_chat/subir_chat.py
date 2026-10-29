r"""Passo 4 de 5: subir o chat do usuário comum (o Open WebUI) em http://127.0.0.1:3000.

    python executar\4_chat\subir_chat.py

O CHAT FICA ABERTO neste terminal: abra outro para o passo 5. Para fechar: Ctrl+C aqui.
  1. confere a chave do chat (passo 1), a porta 3000 livre e se a API responde (passo 3; sem ela, o chat abre, mas
     não consegue responder);
  2. NA PRIMEIRA VEZ, instala o Open WebUI num ambiente próprio, com o Python 3.12, em %LOCALAPPDATA%\tcc-open-webui
     (alguns minutos e alguns GB, uma vez só; o porquê está em sistema\chat\open_webui.py);
  3. sobe o Open WebUI e avisa quando ele responde (na primeira vez, ele ainda prepara o banco: um ou dois minutos).
Na tela, só os avisos e os erros do chat; tudo o que ele escreve fica em sistema\dados\chat.log.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # a pasta executar (o comum.py)
import comum  # noqa: E402

from sistema.acesso.chave_api import chaves_existem  # noqa: E402
from sistema.chat import open_webui  # noqa: E402


def mostrar(linha: str) -> bool:
    """Do chat, só o que importa na tela: os erros, os avisos e a linha de quando ele fica pronto."""
    return any(marca in linha for marca in ("ERROR", "WARNING", "Uvicorn running", "Traceback"))


def conferir(pasta: Path = comum.PASTA, porta_ocupada=comum.porta_ocupada, responde=comum.responde) -> list[str]:
    """Para se faltar a chave ou a porta estiver ocupada; devolve os avisos (a API fora do ar não impede o chat)."""
    if not chaves_existem(pasta):
        raise SystemExit(f"  falta a chave do chat (sistema\\chat\\.env). O passo 1 resolve: {comum.COMANDO[1]}")
    if porta_ocupada(comum.PORTA_CHAT):
        raise SystemExit(f"  a porta {comum.PORTA_CHAT} já está ocupada: o chat já está aberto em outro terminal? "
                         "Feche-o lá (Ctrl+C) ou use o que já está aberto.")
    avisos = []
    if not responde(f"{comum.url_api()}/saude"):
        avisos.append(f"aviso: a API não responde em {comum.url_api()}. O chat abre, mas só responde depois do "
                      f"passo 3 ({comum.COMANDO[3]}, em outro terminal).")
    return avisos


def main() -> None:
    comum.comecar(4, "o chat")
    for aviso in conferir():
        print(" ", aviso)
    executavel = open_webui.preparar()             # na primeira vez, instala (alguns minutos); depois, só confere
    open_webui.caminhos()["dados"].mkdir(parents=True, exist_ok=True)
    print(f"  subindo o chat em {comum.URL_CHAT} ... Ctrl+C fecha.\n")
    codigo = comum.rodar("chat", open_webui.comando(executavel), open_webui.ambiente(), comum.LOGS / "chat.log",
                         mostrar=mostrar,
                         pronto=(f"{comum.URL_CHAT}/health", f"Chat no ar em {comum.URL_CHAT}. Deixe este terminal "
                                 f"aberto.\nPróximo, num terminal novo: {comum.COMANDO[5]}"))
    sys.exit(codigo)


if __name__ == "__main__":
    main()
