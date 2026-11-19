r"""Passo 4 de 5: subir o chat do usuário comum (o Open WebUI) em http://127.0.0.1:3000.

    python lastrea\operations\step4_chat\start_chat.py           só neste computador (http://127.0.0.1:3000)
    python lastrea\operations\step4_chat\start_chat.py --rede    também para os aparelhos da mesma rede, sem internet
                                                  (http://<IP do notebook>:3000; o painel continua só aqui)
    python lastrea\operations\step4_chat\start_chat.py --publico também pela internet, num link https://...trycloudflare.com
                                                  (o túnel gratuito da Cloudflare, sem conta e sem site;
                                                  lastrea\operations\sharing\README.md)

O CHAT FICA ABERTO neste terminal: abra outro para o passo 5. Para fechar: Ctrl+C aqui.
  1. confere a chave do chat (passo 1), a porta 3000 livre e se a API responde (passo 3; sem ela, o chat abre, mas
     não consegue responder);
  2. NA PRIMEIRA VEZ, instala o Open WebUI num ambiente próprio, com o Python 3.12, em %LOCALAPPDATA%\tcc-open-webui
     (alguns minutos e alguns GB, uma vez só; o porquê está em lastrea\chat\open_webui.py);
  3. sobe o Open WebUI e avisa quando ele responde (na primeira vez, ele ainda prepara o banco: um ou dois minutos).
Na tela, só os avisos e os erros do chat; tudo o que ele escreve fica em lastrea\data\chat.log.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # a pasta operacao (o common.py)
import common as comum  # noqa: E402

from lastrea.governance.access.api_key import chaves_existem  # noqa: E402
from lastrea.chat import open_webui  # noqa: E402


def mostrar(linha: str) -> bool:
    """Do chat, só o que importa na tela: os erros, os avisos e a linha de quando ele fica pronto."""
    return any(marca in linha for marca in ("ERROR", "WARNING", "Uvicorn running", "Traceback"))


def conferir(pasta: Path = comum.PASTA, porta_ocupada=comum.porta_ocupada, responde=comum.responde) -> list[str]:
    """Para se faltar a chave ou a porta estiver ocupada; devolve os avisos (a API fora do ar não impede o chat)."""
    if not chaves_existem(pasta):
        raise SystemExit(f"  falta a chave do chat (lastrea\\chat\\.env). O passo 1 resolve: {comum.COMANDO[1]}")
    if porta_ocupada(comum.PORTA_CHAT):
        raise SystemExit(f"  a porta {comum.PORTA_CHAT} já está ocupada: o chat já está aberto em outro terminal? "
                         "Feche-o lá (Ctrl+C) ou use o que já está aberto.")
    avisos = []
    if not responde(f"{comum.url_api()}/saude"):
        avisos.append(f"aviso: a API não responde em {comum.url_api()}. O chat abre, mas só responde depois do "
                      f"passo 3 ({comum.COMANDO[3]}, em outro terminal).")
    return avisos


FIREWALL = ('New-NetFirewallRule -DisplayName "Lastrea chat" -Direction Inbound -Protocol TCP -LocalPort {porta} '
            '-Profile Private -Action Allow')


def na_rede(ip: str | None, porta: int = open_webui.PORTA) -> list[str]:
    """O que mostrar com --rede: o endereço para os outros aparelhos e o que só você pode fazer no Windows (o
    firewall, uma vez, como administrador). Para se o notebook não estiver em rede nenhuma."""
    if not ip:
        raise SystemExit("  --rede: este computador não está em nenhuma rede (Wi-Fi ou cabo). Conecte-o ao roteador "
                         "(não precisa de internet) e rode de novo.")
    return [f"na rede: os outros aparelhos abrem http://{ip}:{porta} (na mesma rede; não precisa de internet)",
            "  na 1ª vez, o Windows precisa deixar entrar na porta, só em rede privada. Num PowerShell de "
            "administrador, uma vez:",
            "    " + FIREWALL.format(porta=porta),
            "  e a rede do Wi-Fi tem de estar como 'privada' (Configurações > Rede e Internet > a rede > Perfil).",
            "  As contas: quem não tem conta pede a você, e você cria no chat (Painel de administração > Usuários > +).",
            "  O painel do administrador e a API continuam só neste computador (academic/docs/23, seção 3)."]


def na_internet(endereco: str) -> list[str]:
    """O que mostrar com --publico: o link para mandar e o que muda para quem o recebe."""
    return [f"na internet: mande este link a quem vai experimentar:  {endereco}",
            "  quem abre cria uma conta, que fica PENDENTE até você aprovar no chat (Painel de administração >",
            "  Usuários: mude o papel para 'user'). Ninguém usa a base sem a sua aprovação.",
            "  O link vale só enquanto este terminal estiver aberto, e muda a cada vez. Uma pergunta por vez: com",
            "  várias pessoas, as outras esperam na fila (até 5 min) ou recebem 'a base está ocupada'.",
            "  NUNCA durante a rodada do estudo 2: a rodada precisa da CPU só para ela.",
            "  O painel só de leitura, para o orientador: lastrea\\operations\\sharing\\share_panel.py"]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    modo = p.add_mutually_exclusive_group()
    modo.add_argument("--rede", action="store_true", help="abre o chat também para a rede local (sem internet)")
    modo.add_argument("--publico", action="store_true", help="abre o chat também pela internet (túnel da Cloudflare)")
    a = p.parse_args()
    comum.comecar(4, "o chat" + (" (também na rede local)" if a.rede else " (também pela internet)" if a.publico else ""))
    for aviso in conferir():
        print(" ", aviso)
    ip = open_webui.ip_na_rede() if a.rede else None
    if a.rede:
        for linha in na_rede(ip):
            print(" ", linha)
    executavel = open_webui.preparar()             # na primeira vez, instala (alguns minutos); depois, só confere
    open_webui.caminhos()["dados"].mkdir(parents=True, exist_ok=True)
    tunel, publico = None, None
    if a.publico:                                  # o túnel antes do chat: o endereço dele entra no CORS do chat
        print("  abrindo o túnel para a internet ...")
        tunel, publico = comum.abrir_tunel(open_webui.PORTA, comum.LOGS / "tunel_chat.log")
        for linha in na_internet(publico):
            print(" ", linha)
    onde = f"{comum.URL_CHAT}" + (f" e em http://{ip}:{open_webui.PORTA}" if ip else f" e em {publico}" if publico else "")
    print(f"  subindo o chat em {onde} ... Ctrl+C fecha.\n")
    try:
        codigo = comum.rodar("chat", open_webui.comando(executavel, open_webui.TODOS if ip else open_webui.HOST),
                             open_webui.ambiente(rede=ip, publico=publico), comum.LOGS / "chat.log", mostrar=mostrar,
                             pronto=(f"{comum.URL_CHAT}/health", f"Chat no ar em {onde}. Deixe este terminal "
                                     f"aberto.\nPróximo, num terminal novo: {comum.COMANDO[5]}"))
    finally:
        if tunel is not None:
            comum.fechar(tunel)                    # sem o chat, o link público para de valer
    sys.exit(codigo)


if __name__ == "__main__":
    main()
