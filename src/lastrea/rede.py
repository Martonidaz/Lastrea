"""A conferência rápida de porta: alguém atende neste endereço? (24/11)

No Windows, perguntar por HTTP a um serviço desligado NESTE computador leva cerca de 2 s (medido no notebook do
Daniel: 2,04 s), porque o Windows tenta a conexão de novo antes de desistir. Quem pergunta ao Ollama ou ao chat várias
vezes por clique (o painel, a /saude, as Rodadas) somava esses 2 s a cada pergunta. Uma conexão TCP com prazo curto
resolve: um serviço no ar atende na hora, mesmo ocupado, porque quem aceita a conexão é o sistema; um desligado é
descartado em ESPERA segundos, sem a pergunta HTTP. Para outro computador a conferência não vale (a rede pode
demorar de verdade): decide a pergunta HTTP, com o prazo dela, como antes.
"""

import ipaddress
import socket
import urllib.parse

ESPERA = 0.5  # segundos: neste computador, um serviço no ar aceita a conexão em milissegundos


def _neste_computador(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def atende(url: str, espera: float = ESPERA) -> bool:
    """Alguém aceita conexão na porta da `url`? Fora deste computador, devolve True (a pergunta HTTP decide)."""
    partes = urllib.parse.urlsplit(url)
    host = partes.hostname or ""
    if not _neste_computador(host):
        return True
    porta = partes.port or (443 if partes.scheme == "https" else 80)
    try:
        socket.create_connection((host, porta), timeout=espera).close()
        return True
    except OSError:
        return False
