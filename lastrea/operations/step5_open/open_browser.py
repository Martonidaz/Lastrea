r"""Passo 5 de 5: abrir o navegador no chat (o usuário comum) e no painel (o administrador).

    python lastrea\operations\step5_open\open_browser.py

Termina na hora. Precisa da API no ar (passo 3); o chat (passo 4) é opcional: sem ele, abre só o painel.
  - o chat, em http://127.0.0.1:3000: a primeira conta criada nele vira a do administrador;
  - o painel, em http://127.0.0.1:8000/admin: abre já dentro, pelo link de uso único que o passo 3 criou (vale uma
    vez, por 10 minutos). Rodar este passo de novo abre o painel pedindo a conta de administrador do chat.
"""
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # a pasta operacao (o common.py)
import common as comum  # noqa: E402


def abas(api_no_ar: bool, chat_no_ar: bool, link: str | None, url_api: str) -> list[str]:
    """Os endereços a abrir, na ordem. Sem a API, nada: o painel e as respostas do chat dependem dela."""
    if not api_no_ar:
        raise SystemExit(f"  a API não responde em {url_api}. O passo 3 resolve: {comum.COMANDO[3]}")
    painel = f"{url_api}/admin" + (f"#entrada={link}" if link else "")
    return ([comum.URL_CHAT] if chat_no_ar else []) + [painel]


def main() -> None:
    comum.comecar(5, "abrir o navegador")
    url_api = comum.url_api()
    chat_no_ar = comum.responde(f"{comum.URL_CHAT}/health")
    lista = abas(comum.responde(f"{url_api}/saude"), chat_no_ar, comum.tirar_link(), url_api)
    for url in lista:
        webbrowser.open_new_tab(url)
    print(f"  Painel do administrador: {url_api}/admin")
    print("    (se pedir entrada: a conta de administrador do chat; esqueceu a senha? python -m lastrea.governance.access.password)")
    if chat_no_ar:
        print(f"  Chat do usuário comum:   {comum.URL_CHAT}   (a primeira conta criada vira a do administrador)")
    elif comum.porta_ocupada(comum.PORTA_CHAT):
        # a porta já está tomada, mas o chat ainda não responde: ele está subindo (na 1ª vez, perto de 2 minutos)
        print(f"  O chat ainda está subindo (a porta {comum.PORTA_CHAT} já está aberta, mas ele não respondeu): abri só o\n"
              f"  painel. Quando o terminal do passo 4 disser 'Chat no ar', abra {comum.URL_CHAT} ou rode este passo de novo.")
    else:
        print(f"  O chat não está no ar: abri só o painel (para o chat, o passo 4: {comum.COMANDO[4]})")
    print("\n  Para fechar: Ctrl+C no terminal da API e no do chat; o Ollama aberto pelo passo 2 fecha com\n"
          f"  {comum.COMANDO[2]} --parar")


if __name__ == "__main__":
    main()
