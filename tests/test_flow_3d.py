"""O Fluxo da Lastrea em 3D (academic/docs/31 e 33): a API que a página usa e, depois, a página num navegador.

    python tests/test_flow_3d.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; sem o Ollama e sem rede)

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
  3. a página e a visão geral (etapa 4): /admin/fluxo e os arquivos dela, só os da lista, com a CSP do painel; o
     Three.js com o SHA-256 do pacote; no navegador (1366 × 768), a faixa do ato, a visão geral da p076, da p074 e
     da p032 em cada variante, com o estado de cada peça em ícone e palavra; a decisão que a página monta a partir
     dos portões é a do experimento nas 106 perguntas e nas cinco variantes; as teclas; o ato ao vivo com as
     consultas do registro; a sessão que vence mostra o aviso com o link para o painel.
"""

import hashlib
import json
import logging
import os
import re
import sys
import tempfile
import threading
import time
import warnings
from datetime import date, datetime
from itertools import pairwise
from pathlib import Path

from lastrea import paths

warnings.filterwarnings("ignore", message=".*httpx2.*")
RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
DADOS = paths.EXPERIMENTO / "dados"
TMP = Path(tempfile.mkdtemp(prefix="fluxo3d-teste-"))
CHAVE = "tcc-chave-so-do-teste-do-fluxo3d"
os.environ.update(
    {
        "LASTREA_CODIGO": str(paths.EXPERIMENTO),
        "LASTREA_DADOS": str(DADOS),
        "LASTREA_BANCO": str(TMP / "queries.sqlite"),
        "LASTREA_OLLAMA": "http://127.0.0.1:9",
        "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
        "LASTREA_TAU": "0.4",
        "LASTREA_M": "5",
        "LASTREA_K": "5",
        "LASTREA_EVENTOS": str(TMP / "events.jsonl"),
        "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
    }
)
logging.getLogger("lastrea").addHandler(logging.NullHandler())  # os erros simulados não poluem a saída

from fastapi.testclient import TestClient  # noqa: E402

from lastrea import governance as governanca  # noqa: E402
from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.configuration import VARIANTES, carregar  # noqa: E402

# 29/12: as fontes entram aqui já vencidas (o caso mais longo: o alerta traz o endereço da fonte), em qualquer dia em que
# o teste rode. Foi assim que apareceu a página rolando de lado a 375 px, o que só aconteceria a partir de 10/01/2027.
_ficha_de_verdade = governanca.ficha_das_fontes
governanca.ficha_das_fontes = lambda armazenamento, pol: _ficha_de_verdade(armazenamento, pol, date(2027, 2, 1))
from lastrea.serving import progress as andamento  # noqa: E402
from lastrea.serving.answer import respond as modulo_responder  # noqa: E402
from lastrea.serving.answer.without_base import AVISO as AVISO_SEM_BASE  # noqa: E402
from lastrea.serving.answer.without_base import responder_sem_base

perguntas = {
    q["id"]: q["pergunta"]
    for q in map(json.loads, (DADOS / "laboratorio" / "perguntas.jsonl").read_text(encoding="utf-8").splitlines())
}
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
            modulo_responder.responder(
                perguntas[pid],
                estado.indice,
                estado.recuperadores[v.recuperador],
                [estado.controles[c] for c in v.controles],
                estado.chamar,
                estado.cfg.tau,
                m=estado.cfg.m,
                k=estado.cfg.k,
                aviso=frases.append,
            )
responder_sem_base(perguntas["p032"], estado.chamar, aviso=frases.append)
frases += list(modulo_responder.AVISO_CONTROLE.values()) + [AVISO_SEM_BASE, andamento.FRASE_RESERVA]
for frase in frases:
    assert andamento.etapa_da_frase(frase) is not None, f"esta frase não cai em etapa nenhuma do andamento: {frase!r}"
etapas_vistas = {andamento.etapa_da_frase(f) for f in frases}
assert etapas_vistas == {"busca", "modelo", "amostra", "portoes", "amostras", "portao", "reserva"}, etapas_vistas
assert andamento.etapa_da_frase("Comparando as tentativas com a resposta.") == "portao"  # o C (doc 31, seção 6)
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
assert (
    agora["pedida"] == "base-com-controles" and agora["fila_s"] >= 0 and datetime.fromisoformat(agora["desde"]).tzinfo
)
assert [e["etapa"] for e in agora["etapas"]] == ["busca", "modelo"], agora["etapas"]
assert all(datetime.fromisoformat(e["em"]).tzinfo for e in agora["etapas"]) and agora["etapas"][1]["frase"].startswith(
    "Achei"
)
liberar.set()
fio.join(30)
estado.chamar = gravado
depois = rota()
ultima = estado.registro.ultimas(1)[0]
assert depois["andamento"] is None and depois["ultima"] == ultima["id"], (depois, ultima["id"])
assert ultima["pergunta"] == perguntas["p016"] and ultima["entregou"]
print(
    "andamento: a rota mostra a consulta que o modelo está respondendo (a busca e o modelo, com a hora) e, quando "
    "ela entra no registro, nada, com o número dela em 'ultima'"
)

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
assert anotadas.index(andamento.FRASE_RESERVA) < len(anotadas) - 1  # e a reserva continua anotando
depois = rota()
assert depois["andamento"] is None and depois["ultima"] == estado.registro.ultimas(1)[0]["id"], depois
assert estado.registro.ultimas(1)[0]["detalhes"]["execucao"]["reserva"] is True
# uma consulta fora das 106, no modo demonstração: não entra no registro, e o andamento também não fica preso
r, texto = consultar(variante["base-com-controles"], "Qual a cor do logotipo do FGC?", None)
assert r is None and rota()["andamento"] is None and rota()["ultima"] == depois["ultima"]
print(
    "andamento: com o Ollama caindo no meio, a consulta sai da gravação (a etapa 'reserva' fica anotada) e o "
    "andamento não fica preso; uma pergunta sem gravação também não"
)

# 1d. a vez de cada consulta: uma consulta recusada (ou outra que termina) não apaga o andamento da que está sendo
# respondida, e uma frase de outra vez não entra nele
a = andamento.Andamento()
vez = a.comecar("p", "base-com-controles", 0.5)
a.anotar(vez + 1, "Achei 7 trechos")  # a frase de outra vez: ignorada
a.terminar(vez + 1, 99)  # o fim de outra vez: não mexe na atual
assert a.agora()["andamento"]["etapas"] == [] and a.agora()["ultima"] is None, a.agora()
a.anotar(vez, "Buscando a pergunta nas 110 unidades")
a.terminar(vez, 7)
a.terminar(vez)  # de novo, sem consulta (o finally de um erro): não apaga a 7
assert a.agora() == {"andamento": None, "ultima": 7}, a.agora()
nova = a.comecar("q", "modelo-sozinho", 0.0, pedida="modelo-sozinho")
assert nova != vez and a.agora()["andamento"]["pergunta"] == "q"
print("andamento: cada consulta tem a sua vez; o fim de uma não apaga o andamento da outra")

# ---------------------------------------------------------------- 2. o analítico (etapa 3)
import dataclasses  # noqa: E402
import http.server  # noqa: E402

import numpy as np  # noqa: E402

from lastrea.frozen import base  # noqa: E402
from lastrea.layers import ArmazenamentoLocal  # noqa: E402
from lastrea.serving import analytics as analitico  # noqa: E402

# 2a. a chamada: o mesmo pedido do experimento (base.montar_chamada), mais as probabilidades, num Ollama de mentira
pedidos = []


class OllamaDeMentira(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        pedidos.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        corpo = json.dumps(
            {"message": {"content": '{"status":"NAO_CONSTA","resposta":"","citacao":""}'}, "done_reason": "stop"}
        ).encode()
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
com = {
    "message": {"content": '{"status":"RESPONDE","resposta":"9h30","citacao":"T2"}'},
    "done_reason": "stop",
    "logprobs": [
        {
            "token": "9",
            "logprob": -0.02,
            "bytes": [57],
            "top_logprobs": [{"token": "9", "logprob": -0.02, "bytes": [57]}, {"token": "1", "logprob": -4.1}],
        }
    ],
    "prompt_eval_count": 1914,
    "eval_count": 32,
    "prompt_eval_duration": 76_900_000_000,
    "eval_duration": 5_800_000_000,
}
sem = {"message": {"content": '{"status":"RESPONDE","resposta":"9h30","citacao":"T2"}'}, "done_reason": "stop"}
respostas = iter([com, sem])
g = analitico.Gravador(lambda *_a: next(respostas))
assert g(base.PROMPT, "PERGUNTA: x", 0.0, 2026) is com and g(base.PROMPT_SEM_BASE, "PERGUNTA: x", 0.7, 2027) is sem
c0, c1 = g.chamadas
assert (c0["instrucao"], c0["temperatura"], c0["semente"]) == ("rag", 0.0, 2026) and c1["instrucao"] == "sem_base", (
    g.chamadas
)
assert c0["tokens"] == [
    {
        "token": "9",
        "logprob": -0.02,
        "alternativas": [{"token": "9", "logprob": -0.02}, {"token": "1", "logprob": -4.1}],
    }
], c0
assert (c0["tokens_lidos"], c0["tokens_gerados"], c0["leitura_s"], c0["geracao_s"]) == (1914, 32, 76.9, 5.8), c0
assert c0["conteudo"] == com["message"]["content"] and c1["tokens"] is None and c1["leitura_s"] is None, c1
print(
    "analítico: as probabilidades de cada palavra quando o Ollama as devolve; None quando não, e a resposta segue igual"
)

# 2c. no modo demonstração (a densa vem da gravação, sem o modelo de embeddings): o BM25, a densa e a RRF de uma
# pergunta do gabarito são iguais aos que o exportador da linhagem calculou para o experimento; o cosseno não existe
linhagem = {q["id"]: q for q in json.loads(estado.cfg.linhagem.read_text(encoding="utf-8"))["perguntas"]}
for pid in ("p076", "p032"):
    a = analitico.analisar(perguntas[pid], estado.indice, [], embedder=None)
    for campo in ("termos", "bm25", "densa", "hibrida"):
        assert a[campo] == linhagem[pid]["busca"][campo], (pid, campo, a[campo][:2], linhagem[pid]["busca"][campo][:2])
    assert a["cosseno"] is None and "cosseno" in a["aviso"] and a["chamadas"] == [], a["aviso"]
sozinho = analitico.analisar(perguntas["p032"], estado.indice, [], embedder=None, busca=False)
assert (
    all(sozinho[c] is None for c in ("termos", "bm25", "densa", "hibrida", "cosseno"))
    and "não busca" in sozinho["aviso"]
)
print("analítico: o BM25 termo a termo, a densa e a RRF da p076 e da p032 iguais aos do experimento (lineage.json)")

# 2d. o cosseno, com os vetores de verdade da Gold e um modelo de embeddings de mentira que devolve o vetor da TD:s13.1
armazenamento = ArmazenamentoLocal(DADOS)
unidades, vetores = armazenamento.unidades_publicadas(), armazenamento.embeddings()
alvo = vetores[[u["id"] for u in unidades].index("TD:s13.1")]
indice_real = base.Indice(unidades, vetores, embedder=lambda textos: np.array([alvo for _ in textos]))
a = analitico.analisar(perguntas["p076"], indice_real, [], embedder=indice_real.embedder)
assert len(a["cosseno"]) == len(unidades) == 110 and a["cosseno"][0]["id"] == "TD:s13.1", a["cosseno"][:2]
assert abs(a["cosseno"][0]["cos"] - 1) < 1e-4 and all(x["cos"] >= y["cos"] for x, y in pairwise(a["cosseno"]))
assert a["densa"] == [x["id"] for x in a["cosseno"][:20]] and a["aviso"] is None, a["aviso"]
assert [h["id"] for h in a["hibrida"]] == base.rrf([[b["id"] for b in a["bm25"]], a["densa"]])[:20]
print("analítico: o cosseno da pergunta com as 110 unidades da Gold, em ordem; a densa e a RRF saem dele")

# 2e. o arquivo: uma linha inteira por consulta, a mais nova vale, sem a pergunta; apagar tira as linhas pedidas
arquivo = TMP / "teste_analytics.jsonl"
analitico.gravar(arquivo, 7, "2026-11-18T18:30:00-03:00", {"bm25": []})
analitico.gravar(arquivo, 7, "2026-11-18T18:31:00-03:00", {"bm25": [1]})
analitico.gravar(arquivo, 8, "2026-11-18T18:32:00-03:00", {"bm25": [2]})
assert analitico.ler(arquivo, 7)["calculado_em"] == "2026-11-18T18:31:00-03:00" and analitico.ler(arquivo, 9) is None
assert (
    analitico.apagar(arquivo, {7}) == 2
    and analitico.ler(arquivo, 7) is None
    and analitico.ler(arquivo, 8)["bm25"] == [2]
)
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
r, _ = consultar(variante["modelo-sozinho"], perguntas["p032"], EMAIL)  # o modelo sozinho: sem busca
sozinho = cliente.get(f"/admin/fluxo/analitico?consulta={estado.registro.ultimas(1)[0]['id']}", headers=S).json()[
    "analitico"
]
assert sozinho["bm25"] is None and len(sozinho["chamadas"]) == 1 and sozinho["chamadas"][0]["instrucao"] == "sem_base"
exp = cliente.get("/admin/fluxo/analitico?pergunta=p032", headers=S).json()["analitico"]  # o ato 1
assert exp["hibrida"] == linhagem["p032"]["busca"]["hibrida"] and exp["cosseno"] is None and "consulta" not in exp
assert cliente.get("/admin/fluxo/analitico?pergunta=p999", headers=S).status_code == 404
apagou = cliente.post("/admin/usuarios/apagar", headers=S, json={"email": EMAIL, "confirmar": True})
assert apagou.status_code == 200, apagou.text
assert cliente.get(f"/admin/fluxo/analitico?consulta={ident}", headers=S).json()["analitico"] is None
print(
    "analítico: cada consulta grava o seu (6 chamadas da RAG+C+V, com as probabilidades), sem a pergunta nem o "
    "e-mail; o modelo sozinho sem busca; o ato 1 pela pergunta do gabarito; apagar a pessoa leva o analítico junto"
)

# 2g. a retenção: apagar as consultas antigas leva junto o analítico delas
consultar(variante["base-sem-controles"], perguntas["p016"], None)
ident = estado.registro.ultimas(1)[0]["id"]
assert analitico.ler(analitico.ARQUIVO(estado.cfg), ident) is not None
estado.registro.apagar_antes("9999-12-31")
assert analitico.ler(analitico.ARQUIVO(estado.cfg), ident) is None
print("analítico: a retenção leva junto o analítico das consultas que passaram do prazo")

# ---------------------------------------------------------------- 3. a página e a visão geral (etapa 4)
from lastrea.admin_panel import routes as rotas  # noqa: E402

TRES_SHA256 = "08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7"  # npm pack three@0.170.0
NOSSOS = (
    "flow_3d.js",
    "flow_3d_data.js",
    "flow_3d_scene.js",
    "flow_3d_measures.js",
    "flow_3d_card.js",
    "flow_3d_base.js",
)
r = cliente.get("/admin/fluxo")
assert r.status_code == 200 and "<title>Linhagem da Lastrea</title>" in r.text, r.status_code
assert r.headers["content-security-policy"] == rotas.CSP and r.headers["cache-control"] == "no-cache"
for nome, tipo in (
    ("flow_3d.css", "text/css"),
    *((n, "text/javascript") for n in NOSSOS),
    ("three.module.min.js", "text/javascript"),
    ("three_license.txt", "text/plain"),
):
    r = cliente.get(f"/admin/estatico/{nome}")
    assert r.status_code == 200 and r.headers["content-type"].startswith(tipo), (nome, r.status_code, r.headers)
    assert r.headers["content-security-policy"] == rotas.CSP
    if nome.endswith(".js"):
        assert "eval(" not in r.text and "new Function" not in r.text, f"{nome}: nada de eval (a CSP o barraria)"
    if nome in NOSSOS:
        assert "innerHTML" not in r.text, f"{nome}: o que vem da API entra por textContent"
assert hashlib.sha256(cliente.get("/admin/estatico/three.module.min.js").content).hexdigest() == TRES_SHA256
assert "MIT License" in cliente.get("/admin/estatico/three_license.txt").text
from lastrea.serving.answer import respond  # noqa: E402

assert (
    cliente.get("/admin/estado", headers=S).json()["parametros"]["temperatura_amostras"] == respond.TEMPERATURA == 0.7
)
for ruim in ("../routes.py", "..%2Froutes.py", "panel.html", "flow_3d.html"):
    assert cliente.get(f"/admin/estatico/{ruim}").status_code == 404, ruim
print(
    "página: /admin/fluxo e os 9 arquivos dela, só os da lista, com a CSP do painel; o Three.js com o SHA-256 do "
    "pacote; nenhum eval; o que vem da API entra por textContent"
)

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    print("navegador: pulada (sem o Playwright: pip install playwright e python -m playwright install chromium)")
    print("tudo ok")
    sys.exit(0)
import socket  # noqa: E402

import uvicorn  # noqa: E402

for pid, vid in (("p076", "base-com-controles"), ("p032", "modelo-sozinho")):  # o registro do ato ao vivo
    consultar(variante[vid], perguntas[pid], "admin@exemplo.com")
rotas._responde = lambda url: True  # o chat (Open WebUI) "no ar": o teste não sobe o Open WebUI de verdade
NO_REGISTRO = len(estado.registro.ultimas(50))
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PORTA, log_level="warning"))
linha_do_servidor = threading.Thread(target=servidor.run, daemon=True)
linha_do_servidor.start()
while not servidor.started:
    time.sleep(0.05)
BASE = f"http://127.0.0.1:{PORTA}"
TELAS = Path(os.environ["LASTREA_TELAS"]) if os.environ.get("LASTREA_TELAS") else None
problemas = []


def mostrar(p, pid, vid):
    p.select_option("#pergunta-exp", pid)
    p.select_option("#variante", vid)
    expect(p.locator("#resumo")).to_contain_text(perguntas[pid])


def no(p, ident, estado_esperado, *textos):
    """O estado de uma peça no resumo: as 10 da cena e, dentro delas, cada busca, portão e camada (22/11)."""
    peca = p.locator(f'#resumo li[data-no="{ident}"]')
    expect(peca).to_have_attribute("data-estado", estado_esperado)
    for texto in textos:
        expect(peca).to_contain_text(texto)


def cena(p, ident, estado_esperado):
    """O estado de uma das 10 peças da cena (o rótulo só tem o ícone e o nome; o estado vai no aria-label)."""
    expect(p.locator(f'#palco .rotulo[data-no="{ident}"]')).to_have_attribute("data-estado", estado_esperado)


GRUPOS = ["chat", "api", "busca", "contexto", "modelo", "validacao", "consistencia", "resposta", "registro", "base"]


with sync_playwright() as pw:
    navegador = pw.chromium.launch()
    # 23/11: o fuso fixo de São Paulo, o do TCC; sem ele, as datas do cartão mudam com o computador (o GitHub Actions
    # roda em UTC: a captura de dom 11/10, 22h24, aparecia como seg 12/10, 01h24)
    contexto = navegador.new_context(
        viewport={"width": 1366, "height": 768}, device_scale_factor=2 if TELAS else 1, timezone_id="America/Sao_Paulo"
    )
    p = contexto.new_page()
    p.on("console", lambda m: problemas.append(f"console: {m.text}") if m.type in ("error", "warning") else None)
    p.on("pageerror", lambda e: problemas.append(f"erro: {e}"))
    # entra pelo formulário do painel (com a chave) e vai ao Fluxo na mesma aba: a sessão está no sessionStorage
    p.goto(f"{BASE}/admin")
    p.click("#alternar-entrada")  # a conta do chat abre primeiro (22/11): a chave é a alternativa
    p.fill("#chave", CHAVE)
    p.click("#form-chave button")
    p.wait_for_selector("#app:not([hidden])")
    # o botão do cabeçalho do painel leva ao Fluxo na mesma aba (21/11): a sessão vale por aba e vai junto
    expect(p.locator("#ir-fluxo")).to_have_attribute("href", "/admin/fluxo")
    expect(p.locator("#ir-fluxo")).to_have_text("Linhagem")  # 22/11 (Daniel): o Fluxo 3D virou Linhagem
    p.click("#ir-fluxo")
    expect(p).to_have_url(f"{BASE}/admin/fluxo")
    expect(p).to_have_title("Linhagem da Lastrea")
    expect(p.locator(".fx-marca")).to_have_text("Lastrea · Linhagem")
    # 22/11 (Daniel): só duas visões, a geral e o Analytics; o botão Texto saiu: a coluna da direita é a Observabilidade,
    # que recolhe e expande pelo botão do título dela
    assert p.locator("#visoes [data-visao]").evaluate_all(
        "bs => bs.map(b => [b.dataset.visao, b.textContent.trim()])"
    ) == [["geral", "Visão geral"], ["medidas", "Analytics"]]
    assert p.locator("#alternar-apoio").count() == 0
    expect(p.locator(".fx-lado h2").first).to_have_text("Observabilidade")
    expect(p.locator("#alternar-lado")).to_have_attribute("aria-expanded", "true")
    expect(p.locator("#faixa-ato")).to_have_attribute("data-ato", "experimento")
    expect(p.locator("#faixa-ato")).to_contain_text(
        "Dados do experimento · respostas gravadas em 15/10/2026, mostradas na hora"
    )
    expect(p.locator('#visoes [data-visao="geral"]')).to_have_attribute("aria-pressed", "true")
    assert p.locator("#atos [data-ato]").count() == 2 and p.locator("#pergunta-exp option").count() == 106
    assert p.locator("#variante option").count() == len(VARIANTES)
    expect(p.locator('#variante option[value="base-com-papel"]')).to_be_disabled()  # o experimento não tem a P
    expect(
        p.locator('#variante option[value="lastrea-automatico"]')
    ).to_be_disabled()  # a automática não é do experimento

    # a p076 na RAG+C+V: a V3 barrou (o valor não está no trecho citado), o C não chegou a rodar
    mostrar(p, "p076", "base-com-controles")
    # um verbo para cada peça (decisão do Daniel, 20/11): o que ela fez nesta consulta; as camadas, no particípio,
    # porque já estavam prontas (o índice da Serving é feito uma vez, quando as fontes mudam; a consulta só o lê)
    no(p, "V3", "barrada", "!", "barrou")
    no(p, "V1", "entregue", "✓", "aprovou")
    no(p, "C", "nao-rodou", "–", "não rodou")
    no(p, "resposta", "barrada", "!", "barrada")
    for ident, verbo in (
        ("chat", "recebeu"),
        ("api", "conferiu"),
        ("bm25", "buscou"),
        ("densa", "buscou"),
        ("rrf", "fundiu"),
        ("contexto", "montou"),
        ("gulosa", "respondeu"),
        ("registro", "gravou"),
        ("serving", "consultada"),
        ("gold", "consolidada"),
        ("silver", "padronizada"),
        ("bronze", "convertida"),
        ("landing", "extraída"),
    ):
        no(p, ident, "aceso", verbo)
    expect(p.locator('#resumo li[data-no="serving"]')).to_have_attribute("title", re.compile("feita antes, uma vez"))
    no(p, "bm25", "aceso", "Busca lexical (BM25)")
    no(p, "densa", "aceso", "Busca densa (vetores)")
    no(p, "rrf", "aceso", "Busca híbrida (RRF)")
    expect(p.locator('#resumo li[data-no="rrf"]')).to_have_attribute("title", re.compile("1/\\(60 \\+ posição\\)"))
    no(p, "gulosa", "aceso", "Gulosa (T = 0)", "respondeu")
    expect(p.locator('#resumo li[data-no="gulosa"]')).to_have_attribute(
        "title", re.compile("a resposta gulosa: 9h30, semente 2026")
    )
    no(p, "amostras", "nao-rodou", "5 amostras (T = 0,7)", "não rodou")
    no(p, "fonte:TD", "aceso")
    no(p, "fonte:FGC", "aceso")  # o contexto tem 3 trechos do FGC
    no(p, "fonte:RFB-IRPF", "nao-rodou", "não lida")
    no(p, "P", "fora", "– fora")
    # 22/11 (decisão do Daniel, "agrupar e recolher"): a cena tem 10 peças, na ordem do caminho, e a Base de dados ao
    # lado da Busca; o rótulo só com o ícone e o nome
    rotulos = p.locator("#palco .rotulo")
    assert rotulos.evaluate_all("rs => rs.map(r => r.dataset.no)") == GRUPOS
    expect(p.locator("#palco")).to_have_attribute("data-pecas", "10")
    for ident, estado_g in (
        ("chat", "aceso"),
        ("busca", "aceso"),
        ("modelo", "aceso"),
        ("validacao", "barrada"),
        ("consistencia", "nao-rodou"),
        ("resposta", "barrada"),
        ("base", "aceso"),
    ):
        cena(p, ident, estado_g)
    expect(p.locator('#palco .rotulo[data-no="validacao"]')).to_have_text("!Validação")
    expect(p.locator('#palco .rotulo[data-no="validacao"]')).to_have_attribute("aria-label", "Validação: barrou")
    caixa = {i: p.locator(f'#palco .rotulo[data-no="{i}"]').bounding_box() for i in GRUPOS}
    caminho = [i for i in GRUPOS if i != "base"]
    assert [caixa[i]["y"] for i in caminho] == sorted(caixa[i]["y"] for i in caminho), "o caminho de cima para baixo"
    assert all(abs(caixa[i]["x"] - caixa["chat"]["x"]) < 4 for i in caminho), "o caminho numa coluna"
    assert (
        abs(caixa["base"]["y"] - caixa["busca"]["y"]) < 4
        and caixa["base"]["x"] > caixa["busca"]["x"] + caixa["busca"]["width"]
    )
    ligacoes = set(p.locator("#palco").get_attribute("data-ligacoes").split())
    assert ligacoes == {
        "chat>api",
        "api>busca",
        "busca>contexto",
        "contexto>modelo",
        "modelo>validacao",
        "validacao>consistencia",
        "consistencia>resposta",
        "resposta>registro",
        "busca>base",
        "base>contexto",
    }, ligacoes
    # a chave do RAG, à esquerda do caminho: R (a busca), A (o contexto), G (o modelo)
    letra = {linha: p.locator(f'#palco .fx-rag-letra[data-letra="{linha}"]') for linha in "RAG"}
    expect(p.locator("#palco .fx-rag")).to_contain_text("RAG")
    meio = lambda b: b["y"] + b["height"] / 2  # noqa: E731
    for linha, palavra, ident in (
        ("R", "recuperação", "busca"),
        ("A", "aumento", "contexto"),
        ("G", "geração", "modelo"),
    ):
        expect(letra[linha]).to_have_attribute("data-estado", "aceso")
        expect(letra[linha]).to_have_attribute("title", re.compile(palavra))
        assert abs(meio(letra[linha].bounding_box()) - meio(caixa[ident])) < 12, linha
    chave = p.locator("#palco .fx-rag").bounding_box()
    assert chave["y"] + chave["height"] < caixa["validacao"]["y"], "os portões ficam fora do RAG"
    assert letra["R"].bounding_box()["x"] + 10 < caixa["chat"]["x"] - 30, (
        "a chave fica à esquerda dos blocos do caminho"
    )

    def sem_encavalar():
        """Nenhum rótulo cobre outro rótulo nem o bloco de outra peça (o bloco fica logo à esquerda do rótulo)."""
        todos = p.evaluate(
            "[...document.querySelectorAll('#palco .rotulo')].map(e => { const r = e.getBoundingClientRect(); "
            "return [e.dataset.no || 'membro:' + e.dataset.membro, r.left, r.top, r.right, r.bottom]; })"
        )
        bloco = {n: (x0 - 40, y0, x0, y1) for n, x0, y0, x1, y1 in todos}
        for a, *ra in todos:
            for b, *rb in todos:
                if a != b:
                    for caixa_b in (rb, bloco[b]):
                        assert (
                            ra[2] <= caixa_b[0] or caixa_b[2] <= ra[0] or ra[3] <= caixa_b[1] or caixa_b[3] <= ra[1]
                        ), f"o rótulo de {a} cobre {b}"

    sem_encavalar()
    # sem zoom nas telas comuns: o Windows com 150% (1280 × 600 de página), 1366 × 768 e 1920 × 1080; o rótulo com
    # 12,5 px de letra (o mínimo legível) e cada um com 24 px de distância do próximo
    for largura, altura in ((1280, 600), (1920, 1080), (1366, 768)):
        p.set_viewport_size({"width": largura, "height": altura})
        p.wait_for_timeout(150)
        sem_encavalar()
        ys = sorted(p.locator(f'#palco .rotulo[data-no="{i}"]').bounding_box()["y"] for i in caminho)
        assert min(b - a for a, b in pairwise(ys)) >= 24, (largura, altura, ys)
        assert p.evaluate("parseFloat(getComputedStyle(document.querySelector('#palco .rotulo')).fontSize)") >= 12.5
    # a barrada em vermelho, o --erro do painel (pedido do Daniel em 20/11), no rótulo e no resumo
    vermelho = p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--erro').trim()")
    cor = "getComputedStyle(document.querySelector(s)).color"
    for seletor in ('#palco .rotulo[data-no="validacao"] .fx-est', "#resumo dd.fx-estado-barrada"):
        assert p.evaluate(f"s => {cor}", seletor) == p.evaluate(
            "c => { const e = document.createElement('i'); e.style.color = c; document.body.append(e); "
            "const r = getComputedStyle(e).color; e.remove(); return r; }",
            vermelho,
        ), seletor
    expect(p.locator("#resumo")).to_contain_text("V3")
    expect(p.locator("#resumo")).to_contain_text("no experimento")
    expect(p.locator("#resumo")).to_contain_text("TD:s13.1")  # o trecho citado
    assert p.locator("#palco canvas").count() == 1 and p.is_hidden("#sem-webgl")
    assert p.evaluate(
        "document.documentElement.scrollHeight <= innerHeight && document.documentElement.scrollWidth <= innerWidth"
    ), "a página não rola em 1366 × 768"
    if TELAS:
        p.screenshot(path=str(TELAS / "fluxo_4_geral_p076_ragcv.png"))
    # a mesma na RAG+C: sem a validação, o C aprovou (s = 0,8 ≥ τ = 0,4) e a resposta errada foi entregue
    mostrar(p, "p076", "base-so-consistencia")
    for v in ("V1", "V2", "V3"):
        no(p, v, "fora", "– fora")
    cena(p, "validacao", "fora")
    cena(p, "consistencia", "entregue")
    no(p, "C", "entregue", "✓", "aprovou")
    no(p, "amostras", "aceso", "responderam")
    expect(p.locator('#resumo li[data-no="amostras"]')).to_have_attribute(
        "title", re.compile("9h30 ×4 · 13h do 1º dia útil após ×1")
    )
    expect(p.locator('#resumo li[data-no="C"]')).to_have_attribute(
        "title", re.compile("4 de 5 amostras repetem a gulosa")
    )
    no(p, "resposta", "entregue", "✓", "entregue")
    # a p074 na RAG+C+V: barrada pelo C
    mostrar(p, "p074", "base-com-controles")
    no(p, "C", "barrada", "!", "barrou")
    cena(p, "consistencia", "barrada")
    cena(p, "validacao", "entregue")
    no(p, "amostras", "aceso", "responderam")
    no(p, "resposta", "barrada")
    if TELAS:
        p.screenshot(path=str(TELAS / "fluxo_4_geral_p074_ragcv.png"))
    # a p032 no modelo sozinho: sem busca, sem contexto, sem portão e sem lastro
    mostrar(p, "p032", "modelo-sozinho")
    for ident in ("bm25", "densa", "rrf", "contexto", "V1", "C", "serving", "gold", "landing", "fonte:TD"):
        no(p, ident, "fora")
    for ident in ("busca", "contexto", "validacao", "consistencia", "base"):
        cena(p, ident, "fora")
    no(p, "gulosa", "aceso", "respondeu")
    no(p, "amostras", "fora")
    for linha, estado_letra in (("R", "fora"), ("A", "fora"), ("G", "aceso")):  # sem busca e sem contexto: só o G
        expect(p.locator(f'#palco .fx-rag-letra[data-letra="{linha}"]')).to_have_attribute("data-estado", estado_letra)
    no(p, "resposta", "entregue")
    no(p, "V1", "fora", "fora da variante")
    expect(p.locator('#resumo li[data-no="V1"]')).to_have_attribute("title", re.compile("não usa este portão"))
    sem_encavalar()
    expect(p.locator("#resumo")).to_contain_text("sem lastro")
    if TELAS:
        p.screenshot(path=str(TELAS / "fluxo_4_geral_p032_llm.png"))

    # a decisão que a página monta a partir dos portões é a do experimento, nas 106 perguntas e nas cinco variantes
    erradas = p.evaluate("""async () => {
        const d = await import('/admin/estatico/flow_3d_data.js');
        const t = sessionStorage.getItem('lastrea-sessao'), h = { Authorization: `Bearer ${t}` };
        const [estado, linhagem] = await Promise.all(['/admin/estado', '/admin/linhagem'].map(u => fetch(u, { headers: h }).then(r => r.json())));
        const erradas = [];
        for (const q of linhagem.perguntas) for (const v of estado.variantes) {
            if (!d.codigoDoExperimento(v)) continue;
            const c = d.deExperimento(linhagem, q.id, v.id, estado);
            const barrou = c.portoes.some(g => g.estado === 'barrou');
            const respondeu = c.decisao.motivo !== 'nao_consta';
            if (c.decisao.entregou !== (respondeu && !barrou)) erradas.push(`${q.id} ${v.id}`);
        }
        return erradas;
    }""")
    assert erradas == [], f"a página decide diferente do experimento: {erradas[:10]}"
    print("página: a decisão montada a partir dos portões é a do experimento em 106 perguntas × 5 variantes")

    # as teclas: 1 e 2 (as visões) e H (recolhe e expande a Observabilidade)
    p.keyboard.press("2")
    expect(p.locator("body")).to_have_attribute("data-visao", "medidas")
    expect(p.locator('#visoes [data-visao="medidas"]')).to_have_attribute("aria-pressed", "true")
    p.keyboard.press("1")
    expect(p.locator("body")).to_have_attribute("data-visao", "geral")
    largura_antes = p.locator("#palco").bounding_box()["width"]
    p.keyboard.press("h")
    expect(p.locator("body")).to_have_class("sem-apoio")
    expect(p.locator("#alternar-lado")).to_have_attribute("aria-expanded", "false")
    expect(p.locator("#alternar-lado")).to_be_visible()  # recolhida, o botão continua à vista
    expect(p.locator("#lado-corpo")).to_be_hidden()
    p.wait_for_function(
        "w => document.querySelector('#palco').getBoundingClientRect().width > w + 200", arg=largura_antes
    )
    # 23/11: recolhida, a cena continua com a altura da tela (o meio ficava numa linha "do tamanho do conteúdo" da
    # grade quando o aviso estava escondido, e a cena caía para 70 px)
    altura = p.evaluate("() => [document.querySelector('#palco').getBoundingClientRect().height, innerHeight]")
    assert altura[0] > altura[1] * 0.6, f"a cena encolheu com a Observabilidade recolhida: {altura}"
    p.click("#alternar-lado")
    assert "sem-apoio" not in (p.get_attribute("body", "class") or "")
    expect(p.locator("#lado-corpo")).to_be_visible()

    # 22/11 (Daniel): aumentar, diminuir e mover as peças; o clique no bloco 3D (e não só no rótulo) abre o cartão; a
    # peça escolhida se abre nas peças dela (a Busca: as duas buscas e a fusão); o duplo clique tira da tela as peças
    # anteriores; com mais peças, a cena cresce e rola dentro da caixa dela, sem diminuir as letras
    mostrar(p, "p076", "base-com-controles")
    y = lambda i: p.locator(f'#palco .rotulo[data-no="{i}"]').bounding_box()["y"]  # noqa: E731
    passo = y("api") - y("chat")
    p.click("#cena-mais")
    p.wait_for_function(
        "d => { const r = i => document.querySelector(`#palco .rotulo[data-no=${i}]`).getBoundingClientRect().y; "
        "return r('api') - r('chat') > d * 1.1; }",
        arg=passo,
    )
    p.click("#cena-menos")
    p.click("#cena-menos")
    assert y("api") - y("chat") < passo * 0.95
    p.click("#cena-centro")
    assert abs((y("api") - y("chat")) - passo) < 2
    antes = p.locator('#palco .rotulo[data-no="chat"]').bounding_box()
    canvas = p.locator("#palco canvas").bounding_box()
    p.mouse.move(canvas["x"] + canvas["width"] * 0.8, canvas["y"] + canvas["height"] * 0.8)
    p.mouse.down()
    p.mouse.move(canvas["x"] + canvas["width"] * 0.8 + 60, canvas["y"] + canvas["height"] * 0.8 + 40, steps=5)
    p.mouse.up()
    depois = p.locator('#palco .rotulo[data-no="chat"]').bounding_box()
    assert abs(depois["x"] - antes["x"] - 60) < 6 and abs(depois["y"] - antes["y"] - 40) < 6, (antes, depois)
    expect(p.locator("#cartao")).to_be_hidden()  # arrastar não é clicar
    p.click("#cena-centro")
    caixa_m = p.locator('#palco .rotulo[data-no="modelo"]').bounding_box()
    p.mouse.click(caixa_m["x"] - 14, caixa_m["y"] + caixa_m["height"] / 2)  # no bloco, à esquerda do rótulo
    expect(p.locator("#cartao")).to_be_visible()
    expect(p.locator('#palco .rotulo[data-no="modelo"]')).to_have_attribute("aria-pressed", "true")
    p.click('#palco .rotulo[data-no="busca"]')
    expect(p.locator("#palco")).to_have_attribute("data-aberto", "busca")
    membros = p.locator('#palco .rotulo[data-membro-de="busca"]')
    assert membros.evaluate_all("rs => rs.map(r => r.dataset.membro)") == ["bm25", "densa", "rrf"]
    expect(membros.nth(0)).to_contain_text("BM25")
    ym = lambda i: p.locator(f'#palco .rotulo[data-membro="{i}"]').bounding_box()["y"]  # noqa: E731
    assert y("busca") < ym("bm25") < ym("densa") < ym("rrf") < y("contexto"), (
        "as peças da Busca, entre ela e o Contexto"
    )
    sem_encavalar()
    if TELAS:
        p.screenshot(path=str(TELAS / "linhagem_busca_aberta.png"))
    p.click('#palco .rotulo[data-membro-de="busca"][data-membro="rrf"]')  # uma peça de dentro abre o cartão do grupo
    expect(p.locator("#cartao h2")).to_have_text("Busca")
    p.keyboard.press("Escape")
    expect(p.locator("#palco .rotulo[data-membro-de]")).to_have_count(0)  # o cartão fechou: o grupo recolhe
    p.set_viewport_size({"width": 1280, "height": 600})
    p.click('#palco .rotulo[data-no="base"]')  # a Base tem 9 peças: a cena cresce e rola
    expect(p.locator('#palco .rotulo[data-membro-de="base"]')).to_have_count(9)
    sem_encavalar()
    ys = sorted(
        b["y"] for b in p.locator("#palco .rotulo").evaluate_all("rs => rs.map(r => r.getBoundingClientRect())")
    )
    assert p.evaluate("parseFloat(getComputedStyle(document.querySelector('#palco .rotulo')).fontSize)") >= 12.5
    assert p.evaluate("(e => e.scrollHeight > e.clientHeight)(document.querySelector('.fx-rolagem-palco'))"), (
        "a cena devia rolar"
    )
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if TELAS:
        p.screenshot(path=str(TELAS / "linhagem_base_aberta_1280x600.png"))
    p.keyboard.press("Escape")
    p.set_viewport_size({"width": 1366, "height": 768})
    # 27/11 (Daniel, opção 2): expandir e recolher as peças. Clicar de novo na peça escolhida recolhe (e fecha o
    # cartão); o botão "Expandir tudo" abre todos os grupos de uma vez, e "Recolher tudo" os fecha.
    p.click('#palco .rotulo[data-no="busca"]')
    expect(p.locator("#palco")).to_have_attribute("data-aberto", "busca")
    p.click('#palco .rotulo[data-no="busca"]')
    expect(p.locator("#palco .rotulo[data-membro-de]")).to_have_count(0)
    expect(p.locator("#cartao")).to_be_hidden()
    expandir = p.locator("#cena-expandir")
    expect(expandir).to_have_text("Expandir tudo")
    expect(expandir).to_have_attribute("aria-pressed", "false")
    expandir.click()
    expect(expandir).to_have_text("Recolher tudo")
    expect(expandir).to_have_attribute("aria-pressed", "true")
    for grupo, n in (("api", 2), ("busca", 3), ("validacao", 4), ("consistencia", 2), ("base", 9)):
        expect(p.locator(f'#palco .rotulo[data-membro-de="{grupo}"]')).to_have_count(n)
    for sozinho in ("chat", "contexto", "modelo", "resposta", "registro"):  # um membro só: nada a abrir
        expect(p.locator(f'#palco .rotulo[data-membro-de="{sozinho}"]')).to_have_count(0)
    sem_encavalar()
    if TELAS:
        p.screenshot(path=str(TELAS / "linhagem_tudo_expandido.png"))
    p.click('#palco .rotulo[data-no="busca"]')  # com tudo aberto, escolher uma peça não recolhe as outras
    expect(p.locator('#palco .rotulo[data-membro-de="base"]')).to_have_count(9)
    p.keyboard.press("Escape")
    expect(p.locator('#palco .rotulo[data-membro-de="busca"]')).to_have_count(3)
    expandir.click()
    expect(expandir).to_have_text("Expandir tudo")
    expect(p.locator("#palco .rotulo[data-membro-de]")).to_have_count(0)
    # 28/11 (Daniel): o tema claro também na Linhagem; a cena redesenha os blocos com as cores do tema
    cor_do_chat = 'getComputedStyle(document.documentElement).getPropertyValue("--acento").trim().toLowerCase()'
    assert p.evaluate(cor_do_chat) == "#7aa7ff"
    p.click("#tema")
    expect(p.locator("html")).to_have_attribute("data-tema", "claro")
    assert p.evaluate(cor_do_chat) == "#1f5bd6"
    expect(p.locator('#palco .rotulo[data-no="chat"]')).to_be_visible()
    p.click("#tema")
    expect(p.locator("html")).not_to_have_attribute("data-tema", "claro")
    p.dblclick('#palco .rotulo[data-no="modelo"]')  # o duplo clique: do Modelo em diante
    expect(p.locator('#palco .rotulo[data-no="modelo"]')).to_be_visible()
    for antes_dele in ("chat", "api", "busca", "contexto", "base"):
        expect(p.locator(f'#palco .rotulo[data-no="{antes_dele}"]')).to_have_count(0)
    expect(p.locator('#palco .rotulo[data-no="registro"]')).to_be_visible()
    expect(p.locator("#cena-tudo")).to_be_visible()
    if TELAS:
        p.screenshot(path=str(TELAS / "linhagem_do_modelo_em_diante.png"))
    p.click("#cena-tudo")
    expect(p.locator("#palco .rotulo:not([data-membro-de])")).to_have_count(10)
    expect(p.locator("#cena-tudo")).to_be_hidden()
    p.keyboard.press("Escape")

    # 22/11 (decisões do Daniel): a 4ª visão, "As medidas" (tecla 4). Os números saem da linhagem e do resultado oficial
    # do teste; a conta da curva feita no navegador tem de dar o mesmo que a do experimento (selecao.py)
    import json as _json

    LIN = _json.loads((paths.PACOTE / "lineage/lineage.json").read_text(encoding="utf-8"))
    OF = LIN["resumo"]["teste"]["oficial"]
    contas = p.evaluate("""async () => {
      const m = await import('/admin/estatico/flow_3d_measures.js');
      const lin = await (await fetch('/admin/linhagem', { headers: { Authorization: 'Bearer ' + sessionStorage.getItem('lastrea-sessao') } })).json();
      const s = m.seletiva(lin), e = m.entrega(lin), q = id => m.daPergunta(lin.perguntas.find(x => x.id === id));
      const exemplo = [0, 0, 1, 1];          // duas certas e duas erradas (o exemplo do texto): a ordem certa e a invertida
      return { n: s.n, eps: s.eps, aurc_s: s.ordens.s.aurc, g_s: s.ordens.s.G, ideal: s.ordens.ideal.aurc, aurc_ent: s.ordens.entropia.aurc,
        aleat: s.ordens.aleatoria.aurc, tau: s.tau,
        exemplo_ideal: m.aurcIdeal(exemplo), exemplo_inverso: m.aurc(m.curvaEsperada([0, 1, 2, 3], [1, 1, 0, 0])),
        exemplo_g: m.ganho(m.aurc(m.curvaEsperada([0, 1, 2, 3], [1, 1, 0, 0])), 0.5, m.aurcIdeal(exemplo)),
        prf: Object.fromEntries(Object.entries(e.configuracoes).map(([k, c]) => [k, [c.P, c.R, c.F1]])),
        custo_1: m.custo(e, 1, 1), custo_10: m.custo(e, 10, 1), p074: q('p074'), p076: q('p076'), p019: q('p019'),
        marca_076: m.naOrdem(s, 'p076'), marca_074: m.naOrdem(s, 'p074') };
    }""")
    H2 = OF["H2_consistencia"]
    assert contas["n"] == H2["n_respostas"] == 41 and abs(contas["eps"] - H2["taxa_erro"]) < 1e-12
    assert abs(contas["aurc_s"] - H2["AURC"]) < 1e-12 and abs(contas["ideal"] - H2["AURC_ideal"]) < 1e-12, contas
    assert abs(contas["aleat"] - H2["AURC_aleatorio"]) < 1e-12 and abs(contas["g_s"] - H2["G"]) < 1e-12, contas
    assert 0 < contas["aurc_ent"] < 1 and contas["tau"] == {"cobertura": 40 / 41, "risco": 15 / 40}, contas
    assert (
        round(contas["exemplo_ideal"], 2) == 0.21
        and round(contas["exemplo_inverso"], 2) == 0.79
        and abs(contas["exemplo_g"] + 1) < 1e-12
    ), (contas["exemplo_ideal"], contas["exemplo_inverso"], contas["exemplo_g"])
    for k, (P, R, F1) in contas["prf"].items():  # P, R e F1 das contagens = os do resultado oficial
        assert all(
            abs(a - b[0]) < 1e-12
            for a, b in (
                (P, OF["configuracoes"][k]["P"]),
                (R, OF["configuracoes"][k]["R"]),
                (F1, OF["configuracoes"][k]["F1"]),
            )
        ), k
    # o custo (Equação 7, com τ fixo): RAG tem 24 erradas e 25 certas perdidas (54 − 29); RAG+C+V, 15 e 29 (54 − 25)
    assert (
        contas["custo_1"]["custos"]["G0"] == 49
        and contas["custo_1"]["custos"]["A3"] == 44
        and contas["custo_1"]["melhor"] == "A3"
    )
    assert contas["custo_10"]["custos"]["A3"] == 15 * 10 + 29 and contas["custo_10"]["melhor"] == "A3"
    # as duas entropias: a de Shannon, do texto literal das 5 amostras; a semântica, a gravada (dos valores)
    assert contas["p076"]["semantica"] == round(
        LIN["perguntas"][[q["id"] for q in LIN["perguntas"]].index("p076")]["consistencia"]["entropia"], 12
    )
    assert abs(contas["p076"]["shannon"] - 0.5004) < 1e-4 and contas["p076"]["s"] == 0.8
    assert (
        contas["p074"]["shannon"] == 0 and contas["p074"]["s"] == 0
    )  # amostras iguais entre si, e todas contra a gulosa
    assert contas["marca_074"]["posicao"] == 41 and contas["marca_076"] is None, (
        contas["marca_074"],
        contas["marca_076"],
    )
    assert "\nB = 10_000" in (paths.EXPERIMENTO / "avaliar.py").read_text(encoding="utf-8")  # o B da tela
    mostrar(p, "p074", "base-com-controles")
    p.keyboard.press("2")
    expect(p.locator("body")).to_have_attribute("data-visao", "medidas")
    expect(p.locator('#visoes [data-visao="medidas"]')).to_have_attribute("aria-pressed", "true")
    expect(p.locator("#medidas")).to_be_visible()
    expect(p.locator("#palco")).to_be_hidden()
    expect(p.locator("#medidas-pergunta")).to_contain_text("Entropia de Shannon")
    expect(p.locator("#medidas-pergunta")).to_contain_text("Entropia semântica")
    expect(p.locator("#medidas-pergunta")).to_contain_text("p074")
    expect(p.locator("#curva-rc [data-ordem]")).to_have_count(4)
    for ordem in ("s", "entropia", "aleatoria", "ideal"):
        expect(p.locator(f'#curva-rc [data-ordem="{ordem}"]')).to_have_count(1)
    expect(p.locator("#medidas-seletiva")).to_contain_text("AURC = 0,377")
    expect(p.locator("#medidas-seletiva")).to_contain_text("AURC* = 0,093")
    expect(p.locator("#medidas-seletiva")).to_contain_text("G = 0,046")
    expect(p.locator("#medidas-seletiva")).to_contain_text("−0,229 a 0,340")  # o IC 95% de G
    # 22/11 (Daniel): o Analytics, para o engenheiro. Terceira rodada: gráficos no lugar do texto; o número exato fica na
    # dica de cada barra e em "Ver os números" (recolhido); sem os quadros "em palavras simples" nem o exemplo de 4
    assert p.locator("#medidas .fx-simples, #exemplo-aurc").count() == 0
    assert p.locator("#medidas-seletiva .fx-texto, #medidas-entrega .fx-texto").count() == 0, (
        "os parágrafos viraram gráficos"
    )
    expect(p.locator("#grafico-amostras rect.fx-barra")).to_have_count(1)  # a p074: as 5 amostras disseram "2"
    expect(p.locator("#grafico-amostras rect.fx-barra")).to_have_attribute(
        "data-categoria", '"2", fora do formato pedido'
    )
    expect(p.locator("#grafico-s .fx-marca-nome")).to_have_text("τ = 0,4")
    expect(p.locator("#grafico-aurc rect.fx-barra")).to_have_count(4)
    expect(p.locator("#medidas-seletiva")).to_contain_text("G = (0,390 − 0,377) ÷ (0,390 − 0,093) = 0,046")
    expect(p.locator("#grafico-prf rect.fx-barra")).to_have_count(15)  # P, R e F1 das cinco configurações
    expect(p.locator('#grafico-prf rect[data-serie="P, precisão"][data-categoria="RAG+C+V"] title')).to_contain_text(
        "IC 95%"
    )
    expect(p.locator("#grafico-recall rect.fx-barra")).to_have_count(12)  # 3 buscas × recall@1, 3, 5 e 10
    expect(p.locator("#grafico-custo rect.fx-barra")).to_have_count(5)
    expect(p.locator("#medidas-entrega details.fx-numeros")).to_have_count(3)  # P/R/F1, o custo e o recall@k
    # os 143 s, medidos: a média do experimento, a barra e as 7 chamadas da pergunta, com os tokens e os segundos
    tempo_c = p.locator("#medidas-tempo")
    for texto in (
        "142,6 s por pergunta",
        "lendo o pedido 81,1 s",
        "escrevendo 35,0 s",
        "outros 26,5 s, 25,9 s de conexão",
        "81,1 ÷ 142,6 = 57%",
    ):
        expect(tempo_c).to_contain_text(texto)
    expect(p.locator("#barra-tempo [data-parte]")).to_have_count(3)
    expect(p.locator("#grafico-chamadas rect[data-parte]")).to_have_count(21)  # 7 chamadas × leitura, escrita e outros
    # cada parte com o seu número: a resposta da p074 leu 1.874 tokens em 75,2 s e levou 84,9 s ao todo
    resposta = p.locator('#grafico-chamadas rect[data-categoria="a resposta"]')
    expect(resposta.and_(p.locator('[data-parte="leitura"]')).locator("title")).to_contain_text("75,2 s")
    expect(p.locator("#grafico-chamadas text.fx-valor").first).to_have_text("84,9 s")
    primeira = (
        p.locator("#tempo-chamadas tr").nth(1).locator("th, td").all_text_contents()
    )  # recolhida: o texto, não o visível
    assert primeira == ["a resposta", "0", "2026", "1.874", "75,24", "33", "5,50", "84,89"], primeira
    expect(p.locator("#tempo-chamadas tr")).to_have_count(8)  # o cabeçalho e as 7 chamadas da p074
    expect(p.locator("#tempo-chamadas")).to_contain_text("amostra 5")
    expect(tempo_c).to_contain_text("tokens por segundo")
    # as equações e os algoritmos registrados (saíram de Operação › Configuração)
    for texto in (
        "H = −Σ p · ln p",
        "s = amostras que repetem a resposta ÷ 5",
        "G = (ε − AURC) ÷ (ε − AURC*)",
        "C = c_FP · FP + c_FN · FN",
        "1 ÷ (60 + posição no BM25)",
    ):
        expect(p.locator("#medidas-equacoes")).to_contain_text(texto)
    expect(p.locator("#algoritmos-registrados")).to_contain_text("hibrida")
    # baixar: cada gráfico e cada tabela, em CSV, XLSX e PDF
    for alvo in (
        "amostras",
        "tempo-media",
        "tempo-chamadas",
        "curva",
        "filas",
        "prf",
        "ic",
        "custo",
        "recall",
        "algoritmos",
    ):
        expect(p.locator(f'[data-baixar="{alvo}"] button')).to_have_count(3)
    with p.expect_download() as baixado:
        p.click('[data-baixar="curva"] button[data-formato="csv"]')
    arquivo = baixado.value
    assert arquivo.suggested_filename == "risco-e-cobertura-das-41-respostas-validadas.csv", arquivo.suggested_filename
    linhas_csv = Path(arquivo.path()).read_text(encoding="utf-8-sig").splitlines()
    assert len(linhas_csv) == 42 and linhas_csv[0].startswith("cobertura;risco, ordem pela consistência s"), linhas_csv[
        :2
    ]
    for formato, comeco in (("xlsx", b"PK"), ("pdf", b"%PDF")):
        with p.expect_download() as baixado:
            p.click(f'[data-baixar="prf"] button[data-formato="{formato}"]')
        assert Path(baixado.value.path()).read_bytes().startswith(comeco), formato
    expect(p.locator("#ordem-s .fx-quadro")).to_have_count(41)
    expect(p.locator('#ordem-s .fx-quadro[data-esta="true"]')).to_have_count(1)  # a p074, a última da fila
    expect(p.locator("#medidas-entrega")).to_contain_text("10.000")
    expect(p.locator("#medidas-entrega")).to_contain_text("Δ = 0,078")
    expect(p.locator("#medidas-entrega")).to_contain_text("p = 0,023")
    expect(p.locator("#medidas-entrega")).to_contain_text("recall@5")
    expect(p.locator("#ic-grafico [data-ic]")).to_have_count(7)  # P das 5, o Δ da H1 e o G
    p.locator("#custo-razao").fill("10")
    expect(p.locator("#custo-melhor")).to_contain_text("RAG+C+V")
    expect(p.locator("#custo-tabela")).to_contain_text("179")
    if TELAS:
        p.locator("#medidas").evaluate("e => { e.scrollTop = 0; }")
        p.screenshot(path=str(TELAS / "fluxo_medidas.png"))
        p.locator("#medidas").evaluate("e => { e.scrollTop = e.scrollHeight; }")
        p.screenshot(path=str(TELAS / "fluxo_medidas_fim.png"))
    mostrar(p, "p076", "base-com-controles")  # fora das 41: a fila diz por quê
    expect(p.locator("#medidas-seletiva")).to_contain_text("A p076 não está entre as 41")
    expect(p.locator('#ordem-s .fx-quadro[data-esta="true"]')).to_have_count(0)
    p.keyboard.press("1")
    expect(p.locator("#palco")).to_be_visible()
    expect(p.locator("#medidas")).to_be_hidden()

    # o ato ao vivo, com a API no modo demonstração: as consultas do registro, e a faixa diz de onde vieram
    p.click('#atos [data-ato="ao-vivo"]')
    expect(p.locator("#faixa-ato")).to_have_attribute("data-ato", "reserva")
    expect(p.locator("#faixa-ato")).to_contain_text("modo demonstração")
    expect(p.locator("#consultas option")).to_have_count(NO_REGISTRO)
    expect(p.locator("#resumo")).to_contain_text(perguntas["p032"])  # a mais nova primeiro
    expect(p.locator("#resumo")).to_contain_text("desta consulta")
    no(p, "rrf", "fora")
    # a plataforma agora (21/11, pedido do Daniel): a API e o modo, o modelo, o chat e a internet; sem consulta em
    # andamento, o chat está esperando uma pergunta
    expect(p.locator("#plataforma")).to_be_visible()
    expect(p.locator('#plataforma [data-componente="api"]')).to_contain_text("modo demonstração")
    expect(p.locator('#plataforma [data-componente="modelo"]')).to_contain_text("não é chamado no modo demonstração")
    expect(p.locator('#plataforma [data-componente="chat"]')).to_contain_text("no ar")
    expect(p.locator('#plataforma [data-componente="internet"]')).to_contain_text("desligada")
    expect(p.locator("#agora")).to_have_text("O chat está esperando uma pergunta.")
    # uma pergunta chega pelo chat: "respondendo agora", com a pergunta e a etapa; quando termina, ela aparece sozinha
    estado.chamar = lento
    chegou.clear()
    liberar.clear()
    fio = threading.Thread(target=consultar, args=(variante["base-com-controles"], perguntas["p016"], None))
    fio.start()
    assert chegou.wait(20), "a consulta não chegou ao modelo"
    expect(p.locator("#agora")).to_contain_text("Respondendo agora", timeout=10000)
    expect(p.locator("#agora")).to_contain_text(perguntas["p016"])
    if TELAS:
        p.screenshot(path=str(TELAS / "fluxo_ao_vivo_respondendo.png"))
    liberar.set()
    fio.join(30)
    estado.chamar = gravado
    expect(p.locator("#consultas option")).to_have_count(NO_REGISTRO + 1, timeout=10000)
    expect(p.locator("#resumo")).to_contain_text(perguntas["p016"])  # quem olhava a mais nova vê a nova
    expect(p.locator("#agora")).to_have_text("O chat está esperando uma pergunta.", timeout=10000)
    expect(p.locator("#consulta-nova")).to_be_hidden()
    # uma consulta do registro com portões: a p076 na RAG+C+V, lida do registro (e não do lineage.json)
    p.select_option("#consultas", index=2)
    expect(p.locator("#resumo")).to_contain_text(perguntas["p076"])
    no(p, "V3", "barrada", "barrou")
    for ident in ("V1", "V2"):
        no(p, ident, "entregue", "aprovou")
    no(p, "amostras", "nao-rodou")
    no(p, "C", "nao-rodou")
    no(p, "gulosa", "aceso", "respondeu")
    no(p, "resposta", "barrada")
    no(p, "fila", "aceso", "esperou")
    for linha in "RAG":
        expect(p.locator(f'#palco .fx-rag-letra[data-letra="{linha}"]')).to_have_attribute("data-estado", "aceso")
    expect(p.locator("#resumo")).to_contain_text("desta consulta")
    # quem escolheu uma consulta antiga não perde o lugar: a nova fica num botão
    consultar(variante["base-com-controles"], perguntas["p016"], None)
    expect(p.locator("#consulta-nova")).to_be_visible(timeout=10000)
    expect(p.locator("#resumo")).to_contain_text(perguntas["p076"])
    p.click("#consulta-nova")
    expect(p.locator("#consultas option")).to_have_count(NO_REGISTRO + 2)
    expect(p.locator("#consultas")).to_have_value(str(estado.registro.ultimas(1)[0]["id"]))
    expect(p.locator("#consulta-nova")).to_be_hidden()
    # sem consulta nenhuma no registro, a cena mostra a plataforma esperando: as camadas prontas, o chat esperando
    espera = p.evaluate("""async () => {
      const m = await import('/admin/estatico/flow_3d_data.js');
      const estado = await (await fetch('/admin/estado', { headers: { Authorization: 'Bearer ' + sessionStorage.getItem('lastrea-sessao') } })).json();
      const nos = m.nosEmEspera(estado, { chat: true });
      const de = id => nos.find(n => n.id === id);
      return { chat: [de('chat').estado, de('chat').palavra], gulosa: de('gulosa').estado, serving: [de('serving').estado, de('serving').palavra],
               fora: m.nosEmEspera(estado, { chat: false }).find(n => n.id === 'chat').palavra };
    }""")
    assert espera == {
        "chat": ["aceso", "esperando"],
        "gulosa": "nao-rodou",
        "serving": ["aceso", "pronta"],
        "fora": "desligado",
    }, espera
    p.click('#atos [data-ato="experimento"]')
    expect(p.locator("#faixa-ato")).to_have_attribute("data-ato", "experimento")

    # 22/11 (decisão do Daniel, "Cartão no próprio Fluxo"): o clique numa peça abre ao lado um cartão em linguagem
    # simples (o que ela faz, um exemplo, o que aconteceu nesta consulta); os detalhes técnicos ficam num link para o
    # painel (o "Fluxo da consulta" e a "Linhagem dos dados", fora do menu desde 21/11), com "Voltar ao Fluxo"
    NOSSOS_CARTOES = (
        "chat",
        "api",
        "busca",
        "contexto",
        "modelo",
        "validacao",
        "consistencia",
        "resposta",
        "registro",
        "base",
    )
    mostrar(p, "p076", "base-com-controles")
    for ident in NOSSOS_CARTOES:  # todo cartão abre, com as três partes, sem jargão
        p.click(f'#palco .rotulo[data-no="{ident}"]')
        cartao = p.locator("#cartao")
        expect(cartao).to_be_visible()
        expect(p.locator("#resumo")).to_be_hidden()
        expect(p.locator(f'#palco .rotulo[data-no="{ident}"]')).to_have_attribute("aria-pressed", "true")
        for parte in ("O que faz", "Um exemplo", "Nesta consulta"):
            expect(cartao.locator("h3", has_text=parte)).to_have_count(1)
        texto = cartao.inner_text()
        assert not re.search(
            r"\bgulosa\b|\bT = 0\b|\bRRF\b|\bBM25\b|\bτ\b|undefined|null|NaN", texto.split("Os nomes técnicos")[0]
        ), (ident, texto)
    p.click('#palco .rotulo[data-no="validacao"]')
    cartao = p.locator("#cartao")
    expect(cartao.locator("h2")).to_have_text("Validação")
    expect(cartao).to_contain_text("barrou")
    expect(cartao.locator('li[data-no="V3"]')).to_contain_text(
        "o valor da resposta (9h30) não aparece no trecho que ela cita"
    )
    expect(cartao.locator('li[data-no="V1"]')).to_contain_text("passou")
    p.click('#palco .rotulo[data-no="consistencia"]')
    expect(p.locator("#cartao")).to_contain_text("Não chegou a rodar: a validação barrou antes")
    p.click('#palco .rotulo[data-no="base"]')
    for camada in ("Landing", "Bronze", "Silver", "Gold", "Serving"):
        expect(p.locator("#cartao")).to_contain_text(camada)
    expect(p.locator("#cartao")).to_contain_text("Regulamento do FGC")  # as fontes lidas nesta consulta
    # 23/11 (Daniel): a página "A linhagem dos dados" saiu do painel; as camadas (com os arquivos e o SHA-256), a
    # quarentena e os portões vêm para o cartão da Base de dados, depois dos nomes técnicos. Sem o botão do painel.
    base = p.locator("#cartao")
    expect(base.locator("#cartao-painel")).to_have_count(0)
    expect(base).to_contain_text("Retrato da base: sex 16/10")
    camadas = base.locator(".fx-camadas > li")
    assert camadas.evaluate_all("ls => ls.map(l => l.dataset.camada)") == [
        "landing",
        "bronze",
        "silver",
        "quarentena",
        "gold",
        "serving",
    ]
    assert [t.strip() for t in base.locator(".fx-camadas .fx-funcao").all_inner_texts()] == [
        "Extração",
        "Conversão",
        "Padronização",
        "Validação",
        "Consolidação",
        "Disponibilização",
    ]
    assert [t.strip() for t in base.locator(".fx-camadas .fx-conta").all_inner_texts()] == [
        "4 arquivos originais",
        "350 páginas convertidas em texto",
        "112 trechos padronizados",
        "2 trechos retidos",
        "110 trechos aprovados",
        "110 trechos pesquisáveis",
    ]
    expect(base.locator(".fx-camadas details[open]")).to_have_count(0)  # começam recolhidas
    base.locator('.fx-camadas [data-camada="landing"] summary').click()
    landing = base.locator('.fx-camadas [data-camada="landing"]')
    expect(landing.locator(".fx-arquivo")).to_have_count(4)
    expect(landing).to_contain_text("b3-tarifas-tesouro-direto.htm")
    expect(landing.get_by_text("confere com o original")).to_have_count(4)
    expect(landing).to_contain_text("11/10")  # a captura de cada original
    sha = landing.locator("button[data-copiar]").first.get_attribute("data-copiar")
    assert re.fullmatch(r"[0-9a-f]{64}", sha or ""), sha  # o botão copia o SHA-256 inteiro
    base.locator('.fx-camadas [data-camada="bronze"] summary').click()
    bronze = base.locator('.fx-camadas [data-camada="bronze"]')
    expect(bronze.locator(".fx-arquivo")).to_have_count(2)
    for texto in ("manifesto.jsonl", "paginas.jsonl", "SHA-256", "gravado por", "vem de", "350 páginas"):
        expect(bronze).to_contain_text(texto)
    expect(bronze.locator(".fx-fora")).to_contain_text("fora desta cópia")  # o que não existe aqui, dito
    base.locator("#base-camadas-todas").click()  # expandir todas
    expect(base.locator(".fx-camadas details[open]")).to_have_count(6)
    quarentena = base.locator('.fx-camadas [data-camada="quarentena"]')
    for texto in ("112 − 2 = 110", "Regulamento do FGC, Art. 11", "revogado", "curto demais", "quarentena.jsonl"):
        expect(quarentena).to_contain_text(texto)
    serving = base.locator('.fx-camadas [data-camada="serving"]')
    for texto in ("110 vetores de 1.024 números", "indice.json", "embeddings.npy"):
        expect(serving).to_contain_text(texto)
    base.locator("#base-camadas-todas").click()  # e recolher todas
    expect(base.locator(".fx-camadas details[open]")).to_have_count(0)
    expect(base.locator(".fx-portoes > li")).to_have_count(10)
    for texto in (
        "10 de 10 verificações aprovadas",
        "diferentes da quarentena",
        "2 retidas, todas com o motivo: 1 curta, 1 revogada",
    ):
        expect(base).to_contain_text(texto)
    tela = base.inner_text()
    assert not re.search(r"python |\.py\b|undefined|\bnull\b|NaN|B3-TD:s04", tela), tela
    p.click('#palco .rotulo[data-no="busca"]')
    expect(p.locator("#cartao")).to_contain_text("2º lugar")  # o trecho citado na lista fundida
    # as amostras, uma a uma, com as contas do s e das entropias (22/11, pedido do Daniel)
    mostrar(p, "p076", "base-so-consistencia")
    p.click('#palco .rotulo[data-no="consistencia"]')
    expect(p.locator("#cartao table.fx-amostras tr.fx-repete")).to_have_count(4)
    expect(p.locator("#cartao table.fx-amostras tr.fx-nao-repete")).to_have_count(1)
    for texto in (
        "«13h do 1º dia útil após»",
        "4 ÷ 5 = 0,8",
        "pelo menos 2 de 5: passou",
        "Entropia semântica (pelo valor)",
        "Soma = 0,500 nat",
        "Entropia de Shannon (pelo texto literal)",
        "2027",
    ):
        expect(p.locator("#cartao")).to_contain_text(texto)
    mostrar(p, "p074", "base-com-controles")  # o mesmo cartão, com os números da outra pergunta
    expect(p.locator("#cartao table.fx-amostras tr.fx-nao-repete")).to_have_count(5)
    for texto in ("«2 dias úteis»", "«2»", '"2", fora do formato pedido', "0 ÷ 5 = 0", "barrou", "não com a resposta"):
        expect(p.locator("#cartao")).to_contain_text(texto)
    if TELAS:
        p.screenshot(path=str(TELAS / "fluxo_cartao_amostras.png"))
    mostrar(p, "p076", "base-com-controles")
    p.keyboard.press("Escape")  # o Esc fecha o cartão
    expect(p.locator("#cartao")).to_be_hidden()
    expect(p.locator("#resumo")).to_be_visible()
    expect(p.locator('#palco .rotulo[aria-pressed="true"]')).to_have_count(0)
    p.click('#palco .rotulo[data-no="modelo"]')
    p.click("#cartao-fechar")
    expect(p.locator("#cartao")).to_be_hidden()
    # os detalhes técnicos: o link do cartão abre o painel no lugar certo, e "Voltar ao Fluxo" volta ao mesmo ponto
    mostrar(p, "p074", "base-so-validacao")
    p.click('#palco .rotulo[data-no="validacao"]')
    p.click("#cartao-painel")
    p.wait_for_url(re.compile(r"/admin#fluxo-consulta"))
    expect(p.locator("#parte-fluxo-consulta")).to_be_visible()
    expect(p.locator('#fc-etapas button[data-ver="validacoes"]')).to_have_attribute("aria-pressed", "true")
    expect(p.locator("#subabas button[aria-current=true]")).to_have_count(
        0
    )  # o detalhe, em Dados, mas nenhuma sub-aba (22/11)
    expect(p.locator("#voltar-fluxo")).to_be_visible()
    p.click("#voltar-fluxo")
    p.wait_for_url(re.compile(r"/admin/fluxo"))
    expect(p.locator("#pergunta-exp")).to_have_value("p074")
    expect(p.locator("#variante")).to_have_value("base-so-validacao")
    expect(p.locator("#resumo")).to_contain_text(perguntas["p074"])
    # 23/11: o endereço #cartao=base (o link do painel para as camadas e os portões) abre a Linhagem no cartão da base
    p.goto("about:blank")  # só trocar o # não recarrega a página; do painel, recarrega
    p.goto(f"{BASE}/admin/fluxo#cartao=base")
    expect(p.locator("#cartao h2")).to_have_text("Base de dados")
    expect(p.locator("#cartao .fx-portoes > li")).to_have_count(10)
    p.click('#atos [data-ato="ao-vivo"]')  # ao vivo: o detalhe acompanha a consulta escolhida
    p.wait_for_function(
        "t => [...document.querySelectorAll('#consultas option')].some(o => o.textContent.includes(t))",
        arg=perguntas["p076"],
    )
    escolhida = p.evaluate(
        "t => [...document.querySelectorAll('#consultas option')].find(o => o.textContent.includes(t)).value",
        perguntas["p076"],
    )
    p.select_option("#consultas", escolhida)
    expect(p.locator("#resumo")).to_contain_text(perguntas["p076"])
    p.click('#palco .rotulo[data-no="consistencia"]')  # ao vivo: a rota diz que a consistência não rodou
    expect(p.locator("#cartao")).to_contain_text("a validação barrou")
    p.keyboard.press("2")  # e as medidas mostram a consulta, não o gabarito
    expect(p.locator("#medidas-pergunta")).to_contain_text(f"Consulta nº {escolhida}")
    expect(p.locator("#medidas-pergunta")).to_contain_text("a validação barrou")
    # ao vivo, as chamadas da consulta, com as colunas da CPU e da memória (no modo demonstração, não medidas)
    expect(p.locator("#medidas-tempo")).to_contain_text(f"As chamadas da consulta nº {escolhida}")
    expect(p.locator("#tempo-chamadas th", has_text="CPU (% da máquina)")).to_have_count(1)
    expect(p.locator("#medidas-tempo")).to_contain_text("não foram medidas nesta consulta")
    p.keyboard.press("1")
    p.click('#palco .rotulo[data-no="modelo"]')
    expect(p.locator("#cartao")).to_contain_text("9h30")
    if TELAS:
        p.screenshot(path=str(TELAS / "fluxo_cartao_modelo.png"))
    p.click("#cartao-painel")
    expect(p.locator("#parte-fluxo-consulta")).to_be_visible()
    expect(p.locator("#fc-consulta")).to_have_value(escolhida)
    expect(p.locator('#fc-etapas button[data-ver="geracao"]')).to_have_attribute("aria-pressed", "true")
    expect(p.locator("#fc-prov .prov-cadeia")).to_contain_text("não foi entregue")  # a p076 barrada na V3
    expect(p.locator("#fc-prov")).to_contain_text("trecho T2, de")
    if TELAS:
        p.locator("#fc-prov").screenshot(path=str(TELAS / "prov_p076.png"))
    p.click("#voltar-fluxo")
    p.wait_for_url(re.compile(r"/admin/fluxo"))
    expect(p.locator('#atos [data-ato="ao-vivo"]')).to_have_attribute("aria-pressed", "true")
    expect(p.locator("#consultas")).to_have_value(escolhida)
    expect(p.locator("#resumo")).to_contain_text(perguntas["p076"])
    p.click('#atos [data-ato="experimento"]')

    # 22/11 (pedido do Daniel): o site todo responsivo. De 375 px (celular) a 1366 px, nenhuma página rola de lado (só
    # uma região por dentro, como a barra de abas do painel), e no celular os botões do Fluxo têm 44 px de altura (toque)
    # o html e o body: um body que rola sozinho esconderia a rolagem do html
    LARGURAS = "[Math.max(document.documentElement.scrollWidth, document.body.scrollWidth), document.documentElement.clientWidth]"

    def sem_rolagem_lateral(onde):
        # espera o layout assentar (até 3 s): a aba recém-aberta ainda preenche as tabelas, e no Windows do GitHub uma
        # medida no meio disso deu 4 px a mais uma vez e nenhum na outra, com o mesmo código (23/11)
        # (a espera é daqui do Python: o wait_for_function avalia a condição com eval na página, e a CSP o barra)
        limite = time.monotonic() + 3
        while (larg := p.evaluate(LARGURAS))[0] > larg[1] and time.monotonic() < limite:
            p.wait_for_timeout(100)
        if larg[0] <= larg[1]:
            return
        # quem estica a página de verdade: passa da borda e nenhum ancestral rola ou corta (uma tabela que rola dentro
        # da caixa dela não conta); os fixos também, que o offsetParent escondia
        # quem estica a página: os elementos que passam da borda sem ancestral que role ou corte (os fixos também, que o
        # offsetParent escondia) e o TEXTO que transborda da caixa dele (uma palavra longa sem quebra: a caixa fica
        # dentro, o texto não; em 23/11, no Windows, a lista de elementos veio vazia com 4 px a mais)
        fora = p.evaluate(
            """w => {
              const solto = e => { for (let a = e.parentElement; a && a !== document.body; a = a.parentElement)
                if (getComputedStyle(a).overflowX !== 'visible') return false; return true; };
              const nome = e => `${e.tagName.toLowerCase()}#${e.id}.${e.className}`;
              const caixas = [...document.querySelectorAll('body *')].filter(e => {
                const r = e.getBoundingClientRect(); return r.right > w + 0.5 && r.width > 0 && solto(e); })
                .slice(0, 6).map(e => `${nome(e)} (${getComputedStyle(e).position}) → ${Math.round(e.getBoundingClientRect().right)}`);
              const textos = [], andar = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
              while (andar.nextNode() && textos.length < 6) {
                const n = andar.currentNode, faixa = document.createRange();
                faixa.selectNodeContents(n);
                const r = faixa.getBoundingClientRect();
                if (r.right > w + 0.5 && n.parentElement && solto(n.parentElement))
                  textos.push(`texto "${n.textContent.trim().slice(0, 40)}" em ${nome(n.parentElement)} → ${Math.round(r.right)}`);
              }
              return [...caixas, ...textos];
            }""",
            larg[1],
        )
        raise AssertionError(f"{onde}: a página rola de lado ({larg[0]} > {larg[1]} px): {fora}")

    for largura in (375, 768, 1024, 1366):
        p.set_viewport_size({"width": largura, "height": 800})
        p.goto("about:blank")
        p.goto(f"{BASE}/admin/fluxo#ato=experimento&pergunta=p076&variante=base-com-controles")
        expect(p.locator("#resumo")).to_contain_text(perguntas["p076"])
        expect(p.locator('#palco .rotulo[data-no="validacao"]')).to_be_visible()
        caixa = p.locator("#palco").bounding_box()
        assert caixa["width"] >= min(320, largura - 40) and caixa["height"] >= 300, (largura, caixa)
        sem_rolagem_lateral(f"Fluxo, visão geral, {largura} px")
        sem_encavalar()  # os rótulos não se cobrem em largura nenhuma
        # a cena inteira cabe na caixa dela, sem rolar (22/11: com 10 peças, cabe até no celular)
        dentro = p.evaluate(
            "(() => { const c = document.querySelector('#palco').getBoundingClientRect(); return [...document"
            ".querySelectorAll('#palco .rotulo')].every(r => { const b = r.getBoundingClientRect(); "
            "return b.left >= c.left - 1 && b.right <= c.right + 1 && b.top >= c.top - 1 && b.bottom <= c.bottom + 1; }); })()"
        )
        assert dentro, f"um rótulo sai da cena em {largura} px"
        assert p.evaluate("(e => e.scrollWidth <= e.clientWidth)(document.querySelector('.fx-rolagem-palco'))")
        if largura == 375:
            for sel in (
                "#atos button",
                "#visoes button",
                "#alternar-lado",
                "#cena-mais",
                "#cena-menos",
                "#cena-centro",
                "#pergunta-exp",
                "#variante",
            ):
                for i in range(p.locator(sel).count()):
                    alto = p.locator(sel).nth(i).bounding_box()["height"]
                    assert alto >= 44, f"{sel} nº {i}: {alto} px de altura no celular (o toque pede 44)"
        p.click('#visoes [data-visao="medidas"]')
        expect(p.locator("#medidas-seletiva")).to_be_visible()
        sem_rolagem_lateral(f"Fluxo, as medidas, {largura} px")
        p.click('#visoes [data-visao="geral"]')
        p.click('#atos [data-ato="ao-vivo"]')
        expect(p.locator("#plataforma")).to_be_visible()
        sem_rolagem_lateral(f"Fluxo, ao vivo, {largura} px")
        p.click('#atos [data-ato="experimento"]')
        p.click('#palco .rotulo[data-no="base"]')  # 23/11: o cartão da base, com tudo aberto
        p.click("#base-camadas-todas")
        expect(p.locator("#cartao .fx-camadas details[open]")).to_have_count(6)
        sem_rolagem_lateral(f"Fluxo, o cartão da base, {largura} px")
        p.keyboard.press("Escape")
        p.goto(f"{BASE}/admin")
        p.wait_for_selector("#app:not([hidden])")
        for aba in p.locator("#abas button[data-aba]").evaluate_all("bs => bs.map(b => b.dataset.aba)"):
            p.click(f"#abas button[data-aba={aba}]")
            sem_rolagem_lateral(f"painel, {aba}, {largura} px")
        for detalhe in ("fluxo-consulta",):  # a Linhagem dos dados saiu (23/11)
            p.evaluate(f"location.hash = '{detalhe}'")
            expect(p.locator(f"#parte-{detalhe}")).to_be_visible()
            sem_rolagem_lateral(f"painel, {detalhe}, {largura} px")
        if TELAS and largura == 375:
            p.goto(f"{BASE}/admin/fluxo#ato=experimento&pergunta=p076&variante=base-com-controles")
            expect(p.locator("#resumo")).to_contain_text(perguntas["p076"])
            p.screenshot(path=str(TELAS / "fluxo_celular.png"))
    p.set_viewport_size({"width": 1366, "height": 768})
    p.goto("about:blank")
    p.goto(f"{BASE}/admin/fluxo")
    expect(p.locator("#resumo")).to_contain_text("A consulta")

    # a sessão vence no meio da apresentação (foco 2 da revisão): o aviso, com o link para o painel
    token = p.evaluate("sessionStorage.getItem('lastrea-sessao')")
    assert cliente.post("/admin/sair", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    p.click('#atos [data-ato="ao-vivo"]')
    expect(p.locator("#aviso-sessao")).to_be_visible()
    expect(p.locator('#aviso-sessao a[href="/admin"]')).to_be_visible()
    navegador.close()
servidor.should_exit = True
# espera o uvicorn fechar: sem isso, o Python sai com uma requisição pela metade e imprime um erro que esconde o resto
linha_do_servidor.join(timeout=10)
# o 401 da sessão vencida é esperado; o "GPU stall due to ReadPixels" é do driver de software do Chromium de teste
# (SwiftShader) quando o teste tira as capturas: não vem da página
outros = [x for x in problemas if "401" not in x and "Unauthorized" not in x and "GPU stall due to ReadPixels" not in x]
assert outros == [], outros
print(
    "página: a faixa do ato; a visão geral da p076, da p074 e da p032, com o estado de cada peça em ícone e palavra; "
    "as teclas; o ato ao vivo com a plataforma agora (o chat esperando ou respondendo), as consultas do registro e a nova "
    "aparecendo sozinha (ou num botão, para quem olha uma antiga); a sessão vencida com o aviso; nada no console"
)
print("tudo ok")
