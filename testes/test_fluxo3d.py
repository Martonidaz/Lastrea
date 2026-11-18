"""O Fluxo da Lastrea em 3D (academico/docs/31 e 33): a API que a página usa e, depois, a página num navegador.

    python testes/test_fluxo3d.py          (na raiz do repositório; sem o Ollama e sem rede)

Escrito antes do código de cada etapa do plano (academico/docs/33). As seções:
  1. o andamento (etapa 2): as frases que o responder.py já manda ao chat caem cada uma numa etapa (se alguém mudar
     uma frase, este teste diz qual); a rota GET /admin/fluxo/andamento mostra a consulta que o modelo está
     respondendo e nada depois que ela termina; uma consulta que cai no meio (o Ollama fora do ar) não deixa o
     andamento preso; uma consulta recusada na fila não apaga o andamento da que está sendo respondida.
"""
import hashlib
import json
import logging
import os
import sys
import tempfile
import threading
import time
import warnings
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore", message=".*httpx2.*")
RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "pesquisa" / "estudo1" / "dados"
TMP = Path(tempfile.mkdtemp(prefix="fluxo3d-teste-"))
CHAVE = "tcc-chave-so-do-teste-do-fluxo3d"
os.environ.update({"LASTREA_CODIGO": str(RAIZ / "pesquisa" / "estudo1"), "LASTREA_DADOS": str(DADOS),
                   "LASTREA_BANCO": str(TMP / "consultas.sqlite"), "LASTREA_OLLAMA": "http://127.0.0.1:9",
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
                   "LASTREA_TAU": "0.4", "LASTREA_M": "5", "LASTREA_K": "5",
                   "LASTREA_EVENTOS": str(TMP / "eventos.jsonl"), "LASTREA_WEBUI_DB": str(TMP / "webui.db")})
sys.path.insert(0, str(RAIZ))
logging.getLogger("lastrea").addHandler(logging.NullHandler())        # os erros simulados não poluem a saída

from fastapi.testclient import TestClient  # noqa: E402

from plataforma.api import app as modulo_app  # noqa: E402
from plataforma.configuracao import VARIANTES, carregar  # noqa: E402
from plataforma.servico import andamento  # noqa: E402
from plataforma.servico.resposta import responder as modulo_responder  # noqa: E402
from plataforma.servico.resposta.sem_base import AVISO as AVISO_SEM_BASE, responder_sem_base  # noqa: E402

perguntas = {q["id"]: q["pergunta"] for q in map(json.loads, (DADOS / "laboratorio" / "perguntas.jsonl")
                                                 .read_text(encoding="utf-8").splitlines())}
variante = {v.id: v for v in VARIANTES}
estado = modulo_app.montar_estado(carregar(), reproducao=True)
app = modulo_app.criar_app(estado)
consultar = app.state.consultar
cliente = TestClient(app, base_url="http://127.0.0.1:8000")
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}


def rota() -> dict:
    r = cliente.get("/admin/fluxo/andamento", headers=S)
    assert r.status_code == 200, r.text
    assert r.headers.get("cache-control") == "no-store", r.headers
    return r.json()


# ---------------------------------------------------------------- 1. o andamento (etapa 2)
# 1a. as frases travadas: todas as frases que o caminho de resposta manda, em todas as variantes do chat, numa entregue
# (p016), numa barrada pelo C (p074), numa abstenção (p012) e no modelo sozinho (p032), caem numa etapa. Uma frase
# nova, ou mudada no começo, faz este teste falhar com a frase na mensagem.
frases = []
for pid in ("p016", "p074", "p012"):
    for v in VARIANTES:
        if v.recuperador is not None:
            modulo_responder.responder(perguntas[pid], estado.indice, estado.recuperadores[v.recuperador],
                                       [estado.controles[c] for c in v.controles], estado.chamar, estado.cfg.tau,
                                       m=estado.cfg.m, k=estado.cfg.k, aviso=frases.append)
responder_sem_base(perguntas["p032"], estado.chamar, aviso=frases.append)
frases += list(modulo_responder.AVISO_CONTROLE.values()) + [AVISO_SEM_BASE, andamento.FRASE_RESERVA]
for frase in frases:
    assert andamento.etapa_da_frase(frase) is not None, f"esta frase não cai em etapa nenhuma do andamento: {frase!r}"
etapas_vistas = {andamento.etapa_da_frase(f) for f in frases}
assert etapas_vistas == {"busca", "modelo", "amostra", "portoes", "amostras", "portao", "reserva"}, etapas_vistas
assert andamento.etapa_da_frase("Comparando as tentativas com a resposta.") == "portao"      # o C (doc 31, seção 6)
assert andamento.etapa_da_frase(AVISO_SEM_BASE) == "modelo" and andamento.etapa_da_frase("Outra coisa") is None
print(f"andamento: as {len(set(frases))} frases do caminho de resposta caem, cada uma, numa das 7 etapas")

# 1b. a rota: sem a sessão, 401; com ela, a consulta que o modelo está respondendo (a gulosa presa num Event)
assert cliente.get("/admin/fluxo/andamento").status_code == 401
inicio = rota()
assert inicio["andamento"] is None and inicio["ultima"] is None and inicio["na_fila"] == 0, inicio
gravado = estado.chamar
chegou, liberar = threading.Event(), threading.Event()


def lento(*args):
    chegou.set()
    assert liberar.wait(20), "o teste não liberou o modelo"
    return gravado(*args)


estado.chamar = lento
fio = threading.Thread(target=consultar, args=(variante["base-com-controles"], perguntas["p016"], None))
fio.start()
assert chegou.wait(20), "a consulta não chegou ao modelo"
agora = rota()["andamento"]
assert agora is not None and agora["pergunta"] == perguntas["p016"] and agora["variante"] == "base-com-controles", agora
assert agora["pedida"] == "base-com-controles" and agora["fila_s"] >= 0 and datetime.fromisoformat(agora["desde"]).tzinfo
assert [e["etapa"] for e in agora["etapas"]] == ["busca", "modelo"], agora["etapas"]
assert all(datetime.fromisoformat(e["em"]).tzinfo for e in agora["etapas"]) and agora["etapas"][1]["frase"].startswith("Achei")
liberar.set()
fio.join(30)
estado.chamar = gravado
depois = rota()
ultima = estado.registro.ultimas(1)[0]
assert depois["andamento"] is None and depois["ultima"] == ultima["id"], (depois, ultima["id"])
assert ultima["pergunta"] == perguntas["p016"] and ultima["entregou"]
print("andamento: a rota mostra a consulta que o modelo está respondendo (a busca e o modelo, com a hora) e, quando "
      "ela entra no registro, nada, com o número dela em 'ultima'")

# 1c. o Ollama cai no meio (foco 1 da revisão): a consulta sai da gravação, e o andamento não fica preso
anotadas = []
original_anotar = estado.andamento.anotar
estado.andamento.anotar = lambda vez, frase: (anotadas.append(frase), original_anotar(vez, frase))[1]


def fora_do_ar(*_a):
    raise OSError("conexão recusada")


estado.chamar, estado.reserva = fora_do_ar, None
r, texto = consultar(variante["base-com-controles"], perguntas["p016"], None)
estado.chamar, estado.modelo_fora_ate = gravado, 0.0
estado.andamento.anotar = original_anotar
assert r is not None and "gravada" in texto, texto
assert andamento.FRASE_RESERVA in anotadas, anotadas
assert anotadas.index(andamento.FRASE_RESERVA) < len(anotadas) - 1          # e a reserva continua anotando
depois = rota()
assert depois["andamento"] is None and depois["ultima"] == estado.registro.ultimas(1)[0]["id"], depois
assert estado.registro.ultimas(1)[0]["detalhes"]["execucao"]["reserva"] is True
# uma consulta fora das 106, no modo demonstração: não entra no registro, e o andamento também não fica preso
r, texto = consultar(variante["base-com-controles"], "Qual a cor do logotipo do FGC?", None)
assert r is None and rota()["andamento"] is None and rota()["ultima"] == depois["ultima"]
print("andamento: com o Ollama caindo no meio, a consulta sai da gravação (a etapa 'reserva' fica anotada) e o "
      "andamento não fica preso; uma pergunta sem gravação também não")

# 1d. a vez de cada consulta: uma consulta recusada (ou outra que termina) não apaga o andamento da que está sendo
# respondida, e uma frase de outra vez não entra nele
a = andamento.Andamento()
vez = a.comecar("p", "base-com-controles", 0.5)
a.anotar(vez + 1, "Achei 7 trechos")                     # a frase de outra vez: ignorada
a.terminar(vez + 1, 99)                                   # o fim de outra vez: não mexe na atual
assert a.agora()["andamento"]["etapas"] == [] and a.agora()["ultima"] is None, a.agora()
a.anotar(vez, "Buscando a pergunta nas 110 unidades")
a.terminar(vez, 7)
a.terminar(vez)                                           # de novo, sem consulta (o finally de um erro): não apaga a 7
assert a.agora() == {"andamento": None, "ultima": 7}, a.agora()
nova = a.comecar("q", "modelo-sozinho", 0.0, pedida="modelo-sozinho")
assert nova != vez and a.agora()["andamento"]["pergunta"] == "q"
print("andamento: cada consulta tem a sua vez; o fim de uma não apaga o andamento da outra")
print("tudo ok")
