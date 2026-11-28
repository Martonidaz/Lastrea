"""A conferência rápida de porta (lastrea/rede.py), antes de perguntar ao Ollama ou ao chat por HTTP.

O motivo (24/11, medido no notebook do Daniel): no Windows, perguntar a um serviço desligado neste computador leva
2,04 s, porque o Windows tenta a conexão de novo antes de desistir; o painel faz duas perguntas dessas por clique, e o
botão "Passar para o modo execução" ficava mais de 5 s em "Pedindo…". Com a conferência de TCP com prazo de 0,5 s, um
serviço no ar atende na hora (quem aceita a conexão é o sistema, mesmo com o serviço ocupado), e um desligado é
descartado em 0,5 s, sem a pergunta HTTP.
"""

import socket
import threading
import time
import urllib.request

import pytest

from lastrea import rede


def _porta_que_segura() -> tuple[socket.socket, int]:
    """Um serviço que aceita a conexão e nunca responde (como um Ollama ocupado)."""
    servidor = socket.socket()
    servidor.bind(("127.0.0.1", 0))
    servidor.listen(5)
    return servidor, servidor.getsockname()[1]


def _porta_fechada() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]  # fechada ao sair do with: ninguém escuta


def test_atende_quem_escuta_mesmo_sem_responder():
    servidor, porta = _porta_que_segura()
    with servidor:
        inicio = time.perf_counter()
        assert rede.atende(f"http://127.0.0.1:{porta}/api/tags")
        assert time.perf_counter() - inicio < 0.5


def test_nao_atende_a_porta_fechada():
    assert not rede.atende(f"http://127.0.0.1:{_porta_fechada()}/health")


def test_o_prazo_curto_so_neste_computador(monkeypatch):
    prazos = []

    def conectar(endereco, timeout=None):
        prazos.append((endereco, timeout))
        raise OSError("recusada")

    monkeypatch.setattr(socket, "create_connection", conectar)
    for url in ("http://127.0.0.1:11434", "http://localhost:3000/health", "http://[::1]:8000/saude"):
        assert not rede.atende(url)
    assert [t for _, t in prazos] == [rede.ESPERA] * 3 and rede.ESPERA == 0.5
    assert rede.atende("http://ollama.exemplo:11434")  # outro computador: decide a pergunta HTTP, como antes
    assert len(prazos) == 3


@pytest.fixture
def sem_http(monkeypatch):
    """Nenhuma pergunta HTTP pode sair: a conferência rápida tem de bastar."""

    def proibido(*a, **k):
        raise AssertionError("perguntou por HTTP a um serviço que não atende")

    monkeypatch.setattr(urllib.request, "urlopen", proibido)


def test_os_que_perguntam_ao_ollama_e_ao_chat_conferem_antes(sem_http):
    from types import SimpleNamespace

    from lastrea.admin_panel import routes
    from lastrea.operations import common as comum
    from lastrea.operations import rounds
    from lastrea.serving.models import ollama

    fechada = f"http://127.0.0.1:{_porta_fechada()}"
    cfg = SimpleNamespace(ollama=fechada, modelo="qwen2.5:3b", embed="bge-m3")
    assert ollama.situacao(cfg)["ollama"] is False
    assert comum.responde(f"{fechada}/health") is False
    assert routes._responde(f"{fechada}/health") is False
    assert rounds.ollama_no_ar(fechada) is False


def test_um_servico_ocupado_continua_sendo_perguntado():
    """Quem atende passa para a pergunta HTTP de sempre (com o prazo dela): ocupado não é desligado."""
    servidor, porta = _porta_que_segura()
    with servidor:
        resultado = {}
        linha = threading.Thread(target=lambda: resultado.update(r=rede.atende(f"http://127.0.0.1:{porta}")))
        linha.start()
        linha.join(2)
        assert resultado == {"r": True}
