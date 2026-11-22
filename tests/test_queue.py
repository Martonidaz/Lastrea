"""A fila de consultas e a degradação graciosa (TCC 20), sem Ollama e sem rede. Escrito antes de ligar a fila à API.

    python tests/test_queue.py

1. a ordem: com a base ocupada, três consultas que chegam juntas saem da mais leve para a mais pesada;
2. o envelhecimento: uma consulta pesada que chegou antes não é passada por uma leve que chega muito depois, e a
   janela em que pode ser passada é (diferença de custo) ÷ ALFA; ALFA = 0 é a mais curta primeiro, e ALFA muito
   grande, a ordem de chegada;
3. a recusa antecipada: com a fila cheia, ou com a espera estimada acima do máximo, a consulta é recusada na hora,
   com a espera estimada;
4. a desistência: quem desiste sai da fila e não pega a trava;
5. o custo estimado: o do contexto médio do experimento fica perto do tempo médio medido (88 s a gulosa; 113 s
   com as amostras quando a validação aprova);
6. na API (modo reprodução): a recusa antecipada vem com a espera estimada; com a fila longa, a variante com os
   dois portões responde só com a validação e diz isso; com o modelo fora do ar, uma das 106 perguntas é respondida
   pela gravação do experimento, com o aviso, e o modelo não é chamado de novo por um tempo (o disjuntor).
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from lastrea.serving import queue as F  # noqa: E402


def esperar(cond, segundos=3.0):
    fim = time.monotonic() + segundos
    while not cond():
        assert time.monotonic() < fim, "tempo esgotado"
        time.sleep(0.01)


# 1. a ordem: a mais leve primeiro
trava = threading.Lock()
fila = F.Fila(trava, alfa=1.0, limite=8, relogio=lambda: 1000.0)        # todas "chegam" no mesmo instante
ordem = []
trava.acquire()                                                          # alguém está sendo respondido


def consulta(nome, custo):
    lugar = fila.entrar(custo, espera_max=5)
    assert lugar is not None
    ordem.append(nome)
    fila.sair()


fios = [threading.Thread(target=consulta, args=(n, c)) for n, c in (("pesada", 150), ("leve", 60), ("media", 100))]
for f in fios:
    f.start()
esperar(lambda: len(fila) == 3)
assert fila.situacao()["custos_estimados_s"] == [60, 100, 150]
trava.release()
for f in fios:
    f.join(3)
assert ordem == ["leve", "media", "pesada"], ordem
print("fila: com a base ocupada, as consultas saem da mais leve para a mais pesada")

# 2. o envelhecimento: a chave não muda com a espera, e a janela de ultrapassagem tem limite
assert F.chave(150, 0, alfa=1) < F.chave(60, 100, alfa=1)    # a pesada chegou 100 s antes: a leve não a passa
assert F.chave(150, 0, alfa=1) > F.chave(60, 80, alfa=1)     # a que chega até 90 s depois passa (janela = 90 ÷ 1)
assert F.chave(150, 0) > F.chave(60, 800) and F.chave(150, 0) < F.chave(60, 901)   # ALFA = 0,1: janela de 900 s
assert F.chave(150, 0, alfa=0) > F.chave(60, 10_000, alfa=0)             # ALFA = 0: a mais curta primeiro, sempre
assert F.chave(150, 0, alfa=1e9) < F.chave(1, 0.001, alfa=1e9)           # ALFA grande: a ordem de chegada
print("fila: com envelhecimento, a consulta só é passada por outra que chegue até (diferença de custo) ÷ ALFA s depois")

# 3. a recusa antecipada
cheia = F.Fila(threading.Lock(), limite=0)
assert cheia.admitir(60, espera_max=300) == (False, 0.0)
lenta = F.Fila(threading.Lock())
lenta.em_andamento = (time.monotonic(), 400.0)                           # uma consulta que ainda leva ~400 s
ok, espera = lenta.admitir(60, espera_max=300)
assert not ok and 399 <= espera <= 400, (ok, espera)
print("fila: com a fila cheia ou a espera estimada acima do máximo, a consulta é recusada na hora")

# 4. a desistência
trava = threading.Lock()
trava.acquire()
fila = F.Fila(trava)
sinal = threading.Event()
saida = {}
fio = threading.Thread(target=lambda: saida.update(lugar=fila.entrar(60, espera_max=5, desistiu=sinal)))
fio.start()
esperar(lambda: len(fila) == 1)
sinal.set()
fio.join(3)
assert saida["lugar"] is None and len(fila) == 0 and trava.locked()
trava.release()
print("fila: quem desiste sai da fila e não pega a trava")

# 5. o custo estimado bate com os tempos medidos no experimento
lin = json.loads((RAIZ / "lastrea" / "lineage" / "lineage.json").read_text(encoding="utf-8"))
media_chars = sum(q["contexto_caracteres"] for q in lin["perguntas"]) / len(lin["perguntas"])
assert abs(F.custo_estimado(media_chars, False) - 87.7) < 1.0
assert abs(F.custo_estimado(media_chars, True) - 112.9) < 1.5
print(f"fila: o custo estimado do contexto médio ({media_chars:.0f} caracteres) é "
      f"{F.custo_estimado(media_chars, False):.0f} s só com a validação e {F.custo_estimado(media_chars, True):.0f} s "
      "com as amostras, como no experimento")

# 6. na API, no modo reprodução
TMP = Path(tempfile.mkdtemp(prefix="fila-"))
CHAVE = "tcc-chave-do-teste-da-fila"
TAU = json.loads((RAIZ / "lastrea" / "frozen_experiment" / "dados" / "laboratorio" / "tau.json").read_text(encoding="utf-8"))["tau"]
os.environ.update({"LASTREA_CODIGO": str(RAIZ / "lastrea" / "frozen_experiment"),
                   "LASTREA_DADOS": str(RAIZ / "lastrea" / "frozen_experiment" / "dados"),
                   "LASTREA_BANCO": str(TMP / "queries.sqlite"), "LASTREA_OLLAMA": "http://127.0.0.1:9",
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
                   "LASTREA_TAU": str(TAU), "LASTREA_M": "5", "LASTREA_K": "5",
                   "LASTREA_EVENTOS": str(TMP / "events.jsonl"), "LASTREA_WEBUI_DB": str(TMP / "webui.db")})
from lastrea.api import app as A  # noqa: E402
from lastrea.configuration import VARIANTES, carregar  # noqa: E402

estado = A.montar_estado(carregar(), reproducao=True)
app = A.criar_app(estado)
consultar = app.state.consultar
perguntas = {json.loads(l)["id"]: json.loads(l)["pergunta"] for l in
             (RAIZ / "lastrea" / "frozen_experiment" / "dados" / "laboratorio" / "perguntas.jsonl").read_text(encoding="utf-8").splitlines()}
dois, so_v = VARIANTES[0], VARIANTES[1]
assert dois.controles == ("validacao", "consistencia") and so_v.controles == ("validacao",)

r, texto = consultar(dois, perguntas["p016"], None)                       # a base livre: responde normal
assert r is not None and r.controles.get("consistencia") is not None and "fila" not in texto

estado.fila.em_andamento = (time.monotonic(), 10_000.0)                  # uma consulta enorme rodando
estado.trava.acquire()
r, texto = consultar(dois, perguntas["p016"], None)
assert r is None and "espera estimada" in texto and "ocupada" in texto, texto
estado.trava.release()
estado.fila.em_andamento = None
print("API: com a espera estimada acima do máximo, a consulta é recusada na hora, com a espera estimada")

espera_antes = A.ESPERA_DEGRADAR
A.ESPERA_DEGRADAR = -1                                                   # qualquer fila já conta como longa
r, texto = consultar(dois, perguntas["p016"], None)
A.ESPERA_DEGRADAR = espera_antes
assert r is not None and "consistencia" not in r.controles and "validacao" in r.controles, r.controles
assert "só com a validação" in texto, texto
ultima = estado.registro.ultimas(1)[0]["detalhes"]["execucao"]
assert ultima["degradada"] == {"de": dois.id, "para": so_v.id}, ultima
print("API: com a fila longa, a variante com os dois portões responde só com a validação, e o texto e o registro dizem")
# 18/11 (Fluxo 3D, etapa 1; decisão 3 do Daniel): a RAG+C não se degrada. Sem a consistência, ela viraria a RAG, sem
# portão nenhum, e o aviso "só com a validação" seria falso: com a fila longa, ela responde com o C, como pedida
so_c = next(v for v in VARIANTES if v.id == "base-so-consistencia")
A.ESPERA_DEGRADAR = -1
r, texto = consultar(so_c, perguntas["p016"], None)
A.ESPERA_DEGRADAR = espera_antes
assert r is not None and "consistencia" in r.controles and "só com a validação" not in texto, (r.controles, texto)
assert estado.registro.ultimas(1)[0]["detalhes"]["execucao"]["degradada"] is None
print("API: com a fila longa, a RAG+C continua com a consistência (sem ela, viraria a RAG, sem portão nenhum)")

gravado = estado.chamar


def fora_do_ar(*_a, **_k):
    raise OSError("conexão recusada")


chamadas = []
estado.chamar = lambda *a, **k: (chamadas.append(1), fora_do_ar())[1]
estado.reserva = None                                                    # a gravação é aberta sob demanda
r, texto = consultar(dois, perguntas["p016"], None)
assert r is not None and "gravada" in texto and "fora do ar" in texto, texto
assert len(chamadas) == 1 and estado.modelo_fora_ate > time.monotonic()
r, texto = consultar(dois, perguntas["p016"], None)                       # o disjuntor: nem tenta o modelo
assert r is not None and len(chamadas) == 1, len(chamadas)
# 18/11 (etapa 1): o LLM puro também sai da gravação (a execução "sem_base" do experimento), sem busca
sozinho = next(v for v in VARIANTES if v.id == "modelo-sozinho")
r, texto = consultar(sozinho, perguntas["p032"], None)
assert r is not None and r.entregou and r.resposta == "2 dias úteis" and r.contexto == [] and "gravada" in texto, texto
assert estado.registro.ultimas(1)[0]["detalhes"]["execucao"]["reserva"] is True
r, texto = consultar(dois, "Qual a cor do céu em Marte?", None)           # fora das 106: aviso claro, sem resposta
assert r is None and "fora do ar" in texto, texto
estado.chamar, estado.modelo_fora_ate = gravado, 0.0
print("API: com o modelo fora do ar, as 106 perguntas do experimento saem da gravação, com o aviso; o disjuntor evita "
      "tentar o modelo a cada consulta")
# o frescor das fontes no painel e o aviso de mudança (o webhook), com a chave da API
from fastapi.testclient import TestClient  # noqa: E402

cliente = TestClient(app, base_url="http://127.0.0.1")
H = {"Authorization": f"Bearer {CHAVE}"}                                  # a chave da API: o webhook
assert cliente.get("/admin/frescor", headers=H).status_code == 401          # a chave só abre a sessão (M1)
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}
fr = cliente.get("/admin/frescor", headers=S).json()
assert {f["fonte"] for f in fr["fontes"]} == {"B3-TD", "FGC", "RFB-IRPF", "TD"} and fr["dias_de_frescor"] >= 1, fr
assert cliente.post("/admin/fontes/NAO-EXISTE/avisar", headers=H).status_code == 404
c = cliente.get("/admin/componentes", headers=S).json()
assert c["api"]["fila"]["na_fila"] == 0 and c["api"]["fila"]["limite"] == F.LIMITE, c["api"]
print("painel: o frescor de cada fonte, a situação da fila e o aviso de mudança, que recusa fonte desconhecida")
shutil.rmtree(TMP, ignore_errors=True)
# a simulação (academic/tools/queue/simulate.py): refeita aqui, tem de dar o simulation.json gravado
sys.path.insert(0, str(RAIZ / "lastrea" / "academic" / "tools" / "queue"))
import simulate as simular  # noqa: E402

gravada = json.loads(simular.SAIDA.read_text(encoding="utf-8"))
assert simular.calcular() == gravada, "simulation.json desatualizado: rode academic/tools/queue/simulate.py"
A, B = gravada["A_banca_junta_rag_cv"], gravada["B_sessao_rho_0.95"]
assert A["envelhecimento"]["media_s"] < A["fifo"]["media_s"]                       # a mais leve primeiro ajuda
assert B["sjf"]["max_s"] > 5 * B["fifo"]["max_s"]                                 # sem envelhecimento: inanição
assert B["envelhecimento"]["max_s"] <= 1.05 * B["fifo"]["max_s"]                  # com envelhecimento: sem
assert gravada["A_banca_junta_degradada_rag_v"]["fifo"]["media_s"] < 0.8 * A["fifo"]["media_s"]   # a degradação
print(f"simulação: banca junta, espera média {A['fifo']['media_s']:.0f} s na ordem de chegada, "
      f"{A['envelhecimento']['media_s']:.0f} s na da Lastrea e "
      f"{gravada['A_banca_junta_degradada_rag_v']['fifo']['media_s']:.0f} s só com a validação; sessão longa (ρ = 0,95), "
      f"espera máxima {B['sjf']['max_s']:.0f} s sem envelhecimento e {B['envelhecimento']['max_s']:.0f} s com")
print("tudo ok")
