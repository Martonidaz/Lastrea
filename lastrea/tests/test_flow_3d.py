"""O Fluxo da Lastrea em 3D (academic/docs/31 e 33): a API que a página usa e, depois, a página num navegador.

    python lastrea/tests/test_flow_3d.py          (na raiz do repositório; sem o Ollama e sem rede)

Escrito antes do código de cada etapa do plano (academic/docs/33). As seções:
  1. o andamento (etapa 2): as frases que o respond.py já manda ao chat caem cada uma numa etapa (se alguém mudar
     uma frase, este teste diz qual); a rota GET /admin/fluxo/andamento mostra a consulta que o modelo está
     respondendo e nada depois que ela termina; uma consulta que cai no meio (o Ollama fora do ar) não deixa o
     andamento preso; uma consulta recusada na fila não apaga o andamento da que está sendo respondida.
  2. o analítico (etapa 3): a chamada ao vivo é a do experimento mais as probabilidades (`logprobs`); as
     probabilidades são guardadas quando o Ollama as devolve, e a consulta segue igual quando não devolve; o BM25, a
     densa e a RRF de uma pergunta do gabarito são iguais aos que o exportador da linhagem calculou para o
     experimento; o cosseno contra os vetores da Gold; o arquivo sem a pergunta nem o e-mail; apagar uma pessoa
     (LGPD) e a retenção levam junto o analítico das consultas dela.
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
RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "lastrea" / "frozen_experiment" / "dados"
TMP = Path(tempfile.mkdtemp(prefix="fluxo3d-teste-"))
CHAVE = "tcc-chave-so-do-teste-do-fluxo3d"
os.environ.update({"LASTREA_CODIGO": str(RAIZ / "lastrea" / "frozen_experiment"), "LASTREA_DADOS": str(DADOS),
                   "LASTREA_BANCO": str(TMP / "queries.sqlite"), "LASTREA_OLLAMA": "http://127.0.0.1:9",
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
                   "LASTREA_TAU": "0.4", "LASTREA_M": "5", "LASTREA_K": "5",
                   "LASTREA_EVENTOS": str(TMP / "events.jsonl"), "LASTREA_WEBUI_DB": str(TMP / "webui.db")})
sys.path.insert(0, str(RAIZ))
logging.getLogger("lastrea").addHandler(logging.NullHandler())        # os erros simulados não poluem a saída

from fastapi.testclient import TestClient  # noqa: E402

from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.configuration import VARIANTES, carregar  # noqa: E402
from lastrea.serving import progress as andamento  # noqa: E402
from lastrea.serving.answer import respond as modulo_responder  # noqa: E402
from lastrea.serving.answer.without_base import AVISO as AVISO_SEM_BASE, responder_sem_base  # noqa: E402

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

# ---------------------------------------------------------------- 2. o analítico (etapa 3)
import dataclasses  # noqa: E402
import http.server  # noqa: E402

import numpy as np  # noqa: E402

from lastrea.layers import ArmazenamentoLocal  # noqa: E402
from lastrea.frozen import base  # noqa: E402
from lastrea.serving import analytics as analitico  # noqa: E402

# 2a. a chamada: o mesmo pedido do experimento (base.montar_chamada), mais as probabilidades, num Ollama de mentira
pedidos = []


class OllamaDeMentira(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        pedidos.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        corpo = json.dumps({"message": {"content": '{"status":"NAO_CONSTA","resposta":"","citacao":""}'},
                            "done_reason": "stop"}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *_a):
        pass


servidor = http.server.HTTPServer(("127.0.0.1", 0), OllamaDeMentira)
threading.Thread(target=servidor.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{servidor.server_port}"
cfg = dataclasses.replace(estado.cfg, ollama=url)
base.montar_chamada(cfg.modelo, url, so_cpu=cfg.so_cpu)(base.PROMPT, "PERGUNTA: x", 0.7, 2027)
analitico.montar_chamada(cfg)(base.PROMPT, "PERGUNTA: x", 0.7, 2027)
servidor.shutdown()
assert pedidos[1] == {**pedidos[0], "logprobs": True, "top_logprobs": 20}, (pedidos[0], pedidos[1])
assert pedidos[1]["format"] == base.ESQUEMA and pedidos[1]["options"]["temperature"] == 0.7, pedidos[1]
print("analítico: a chamada ao vivo é a do experimento, com logprobs e top_logprobs = 20 a mais")

# 2b. o gravador: guarda as probabilidades quando vêm (no formato do Ollama) e None quando não vêm; o que a consulta
# recebe é a resposta sem mudança nenhuma (a decisão só lê o texto)
com = {"message": {"content": '{"status":"RESPONDE","resposta":"9h30","citacao":"T2"}'}, "done_reason": "stop",
       "logprobs": [{"token": "9", "logprob": -0.02, "bytes": [57],
                     "top_logprobs": [{"token": "9", "logprob": -0.02, "bytes": [57]}, {"token": "1", "logprob": -4.1}]}],
       "prompt_eval_count": 1914, "eval_count": 32, "prompt_eval_duration": 76_900_000_000, "eval_duration": 5_800_000_000}
sem = {"message": {"content": '{"status":"RESPONDE","resposta":"9h30","citacao":"T2"}'}, "done_reason": "stop"}
respostas = iter([com, sem])
g = analitico.Gravador(lambda *_a: next(respostas))
assert g(base.PROMPT, "PERGUNTA: x", 0.0, 2026) is com and g(base.PROMPT_SEM_BASE, "PERGUNTA: x", 0.7, 2027) is sem
c0, c1 = g.chamadas
assert (c0["instrucao"], c0["temperatura"], c0["semente"]) == ("rag", 0.0, 2026) and c1["instrucao"] == "sem_base", g.chamadas
assert c0["tokens"] == [{"token": "9", "logprob": -0.02,
                         "alternativas": [{"token": "9", "logprob": -0.02}, {"token": "1", "logprob": -4.1}]}], c0
assert (c0["tokens_lidos"], c0["tokens_gerados"], c0["leitura_s"], c0["geracao_s"]) == (1914, 32, 76.9, 5.8), c0
assert c0["conteudo"] == com["message"]["content"] and c1["tokens"] is None and c1["leitura_s"] is None, c1
print("analítico: as probabilidades de cada palavra quando o Ollama as devolve; None quando não, e a resposta segue igual")

# 2c. no modo demonstração (a densa vem da gravação, sem o modelo de embeddings): o BM25, a densa e a RRF de uma
# pergunta do gabarito são iguais aos que o exportador da linhagem calculou para o experimento; o cosseno não existe
linhagem = {q["id"]: q for q in json.loads(estado.cfg.linhagem.read_text(encoding="utf-8"))["perguntas"]}
for pid in ("p076", "p032"):
    a = analitico.analisar(perguntas[pid], estado.indice, [], embedder=None)
    for campo in ("termos", "bm25", "densa", "hibrida"):
        assert a[campo] == linhagem[pid]["busca"][campo], (pid, campo, a[campo][:2], linhagem[pid]["busca"][campo][:2])
    assert a["cosseno"] is None and "cosseno" in a["aviso"] and a["chamadas"] == [], a["aviso"]
sozinho = analitico.analisar(perguntas["p032"], estado.indice, [], embedder=None, busca=False)
assert all(sozinho[c] is None for c in ("termos", "bm25", "densa", "hibrida", "cosseno")) and "não busca" in sozinho["aviso"]
print("analítico: o BM25 termo a termo, a densa e a RRF da p076 e da p032 iguais aos do experimento (lineage.json)")

# 2d. o cosseno, com os vetores de verdade da Gold e um modelo de embeddings de mentira que devolve o vetor da TD:s13.1
armazenamento = ArmazenamentoLocal(DADOS)
unidades, vetores = armazenamento.unidades_publicadas(), armazenamento.embeddings()
alvo = vetores[[u["id"] for u in unidades].index("TD:s13.1")]
indice_real = base.Indice(unidades, vetores, embedder=lambda textos: np.array([alvo for _ in textos]))
a = analitico.analisar(perguntas["p076"], indice_real, [], embedder=indice_real.embedder)
assert len(a["cosseno"]) == len(unidades) == 110 and a["cosseno"][0]["id"] == "TD:s13.1", a["cosseno"][:2]
assert abs(a["cosseno"][0]["cos"] - 1) < 1e-4 and all(x["cos"] >= y["cos"] for x, y in zip(a["cosseno"], a["cosseno"][1:]))
assert a["densa"] == [x["id"] for x in a["cosseno"][:20]] and a["aviso"] is None, a["aviso"]
assert [h["id"] for h in a["hibrida"]] == base.rrf([[b["id"] for b in a["bm25"]], a["densa"]])[:20]
print("analítico: o cosseno da pergunta com as 110 unidades da Gold, em ordem; a densa e a RRF saem dele")

# 2e. o arquivo: uma linha inteira por consulta, a mais nova vale, sem a pergunta; apagar tira as linhas pedidas
arquivo = TMP / "teste_analytics.jsonl"
analitico.gravar(arquivo, 7, "2026-11-18T18:30:00-03:00", {"bm25": []})
analitico.gravar(arquivo, 7, "2026-11-18T18:31:00-03:00", {"bm25": [1]})
analitico.gravar(arquivo, 8, "2026-11-18T18:32:00-03:00", {"bm25": [2]})
assert analitico.ler(arquivo, 7)["calculado_em"] == "2026-11-18T18:31:00-03:00" and analitico.ler(arquivo, 9) is None
assert analitico.apagar(arquivo, {7}) == 2 and analitico.ler(arquivo, 7) is None and analitico.ler(arquivo, 8)["bm25"] == [2]
assert analitico.ler(TMP / "nao_existe.jsonl", 1) is None and analitico.apagar(TMP / "nao_existe.jsonl", {1}) == 0
print("analítico: uma linha por consulta (a mais nova vale); apagar tira só as pedidas")

# 2f. pela API, com um modelo de mentira que devolve as respostas gravadas mais as probabilidades: cada consulta grava
# o analítico; a rota o devolve; o arquivo não tem a pergunta nem o e-mail; apagar a pessoa leva o analítico junto
EMAIL = "pessoa.do.fluxo@exemplo.com"


def com_probabilidades(*args):
    r = dict(gravado(*args))
    r["logprobs"] = [{"token": "2", "logprob": -0.1, "top_logprobs": [{"token": "2", "logprob": -0.1}]}]
    return r


estado.chamar = com_probabilidades
r, _ = consultar(variante["base-com-controles"], perguntas["p016"], EMAIL)
estado.chamar = gravado
ident = estado.registro.ultimas(1)[0]["id"]
assert cliente.get(f"/admin/fluxo/analitico?consulta={ident}").status_code == 401
assert cliente.get("/admin/fluxo/analitico", headers=S).status_code == 400
dado = cliente.get(f"/admin/fluxo/analitico?consulta={ident}", headers=S).json()["analitico"]
assert dado["consulta"] == ident and len(dado["chamadas"]) == r.chamadas == 6, dado.get("chamadas")
assert [c["semente"] for c in dado["chamadas"]] == [2026, 2027, 2028, 2029, 2030, 2031]
assert dado["chamadas"][0]["tokens"][0]["token"] == "2" and dado["bm25"] == linhagem["p016"]["busca"]["bm25"]
assert datetime.fromisoformat(dado["calculado_em"]).tzinfo and dado["cosseno"] is None
texto_arquivo = analitico.ARQUIVO(estado.cfg).read_text(encoding="utf-8")
assert EMAIL not in texto_arquivo and perguntas["p016"] not in texto_arquivo
r, _ = consultar(variante["modelo-sozinho"], perguntas["p032"], EMAIL)                 # o modelo sozinho: sem busca
sozinho = cliente.get(f"/admin/fluxo/analitico?consulta={estado.registro.ultimas(1)[0]['id']}", headers=S).json()["analitico"]
assert sozinho["bm25"] is None and len(sozinho["chamadas"]) == 1 and sozinho["chamadas"][0]["instrucao"] == "sem_base"
exp = cliente.get("/admin/fluxo/analitico?pergunta=p032", headers=S).json()["analitico"]        # o ato 1
assert exp["hibrida"] == linhagem["p032"]["busca"]["hibrida"] and exp["cosseno"] is None and "consulta" not in exp
assert cliente.get("/admin/fluxo/analitico?pergunta=p999", headers=S).status_code == 404
apagou = cliente.post("/admin/usuarios/apagar", headers=S, json={"email": EMAIL, "confirmar": True})
assert apagou.status_code == 200, apagou.text
assert cliente.get(f"/admin/fluxo/analitico?consulta={ident}", headers=S).json()["analitico"] is None
print("analítico: cada consulta grava o seu (6 chamadas da RAG+C+V, com as probabilidades), sem a pergunta nem o "
      "e-mail; o modelo sozinho sem busca; o ato 1 pela pergunta do gabarito; apagar a pessoa leva o analítico junto")

# 2g. a retenção: apagar as consultas antigas leva junto o analítico delas
consultar(variante["base-sem-controles"], perguntas["p016"], None)
ident = estado.registro.ultimas(1)[0]["id"]
assert analitico.ler(analitico.ARQUIVO(estado.cfg), ident) is not None
estado.registro.apagar_antes("9999-12-31")
assert analitico.ler(analitico.ARQUIVO(estado.cfg), ident) is None
print("analítico: a retenção leva junto o analítico das consultas que passaram do prazo")
print("tudo ok")
