"""Testes da conversa livre (21/11, pedido do Daniel): qualquer pergunta ao qwen2.5:3b, passando pela Lastrea inteira.

    python lastrea/tests/test_conversation.py          (na raiz do repositório; ~10 s; sem o Ollama e sem a internet)

O caminho (lastrea/serving/answer/conversation.py): toda mensagem passa primeiro pela base (a busca híbrida, o
contexto e o modelo, que responde em texto livre e cita o trecho); se a base não tem a resposta, o modelo não inventa:
diz o que buscou e pergunta se pode procurar na internet. "sim" busca no DuckDuckGo (só com a internet ligada no
painel) e a resposta cita os links; "só o modelo" responde com o que o modelo sabe, marcado como sem fonte. O modelo e
a busca na internet são dublês aqui: o teste confere o que a Lastrea manda a eles e o que o chat recebe.
  1. a etapa de cada mensagem, pelo histórico (sem guardar estado no servidor);
  2. a base achou: a resposta em texto livre, com a fonte; a data de hoje no prompt;
  3. a base não achou: a pergunta da internet, e nenhum valor inventado;
  4. "sim" com a internet desligada: diz onde ligar, sem buscar; ligada: busca a pergunta de antes e cita os links;
  5. "só o modelo": o histórico vai junto e o texto diz que não há fonte;
  6. pela API: a variante no seletor do chat (não é do experimento), o modo demonstração recusa, o registro guarda a
     etapa, e a internet do painel (ligar e desligar) vai para a auditoria.
Termina em "tudo ok".
"""
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="conversa-"))
CHAVE = "tcc-chave-so-do-teste-da-conversa"
os.environ.update({"LASTREA_BANCO": str(TMP / "queries.sqlite"), "LASTREA_EVENTOS": str(TMP / "events.jsonl"),
                   "LASTREA_WEBUI_DB": str(TMP / "webui.db"), "LASTREA_OLLAMA": "http://127.0.0.1:9",
                   "LASTREA_LOGS": str(TMP / "data"),
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest()})
sys.path[:0] = [str(RAIZ), str(RAIZ / "lastrea" / "operations")]
sys.dont_write_bytecode = True

from fastapi.testclient import TestClient  # noqa: E402

from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.configuration import VARIANTES, carregar  # noqa: E402
from lastrea.serving.answer import conversation as conversa  # noqa: E402

AGORA = datetime(2026, 11, 21, 21, 55)            # sábado
estado = modulo_app.montar_estado(carregar(), reproducao=True)
# no modo demonstração, a busca densa só conhece os vetores gravados das 106 perguntas; as perguntas de fora do TCC
# usam aqui só a BM25 (no modo execução, o bge-m3 vetoriza qualquer pergunta, e a conversa usa a híbrida)
HIBRIDA, BM25 = estado.recuperadores["hibrida"], estado.recuperadores["bm25"]
P076 = "Aplicação feita às 10h de um dia útil: a partir de que horas do dia útil seguinte ela aparece no extrato?"


class Modelo:
    """O dublê do qwen2.5:3b: guarda cada pedido e devolve a próxima resposta da fila."""

    def __init__(self, *respostas):
        self.respostas, self.pedidos = list(respostas), []

    def __call__(self, mensagens, formato, temperatura, semente, num_predict):
        self.pedidos.append({"mensagens": mensagens, "formato": formato, "temperatura": temperatura,
                             "num_predict": num_predict})
        conteudo = self.respostas.pop(0)
        return {"message": {"content": conteudo if isinstance(conteudo, str) else json.dumps(conteudo, ensure_ascii=False)},
                "done_reason": "stop"}


class Internet:
    def __init__(self):
        self.perguntas = []

    def __call__(self, pergunta, n):
        self.perguntas.append(pergunta)
        return [{"titulo": f"Resultado {i}", "link": f"https://exemplo.com/{i}", "trecho": f"trecho {i}"} for i in range(1, n + 1)]


def responder(mensagens, modelo, internet=False, web=None, busca=BM25):
    return conversa.responder_conversa(mensagens, estado.indice, busca, modelo, k=estado.cfg.k, internet=internet,
                                       buscar_web=web or Internet(), fontes=estado.fontes, agora=AGORA)


u = lambda texto: {"role": "user", "content": texto}  # noqa: E731
a = lambda texto: {"role": "assistant", "content": texto}  # noqa: E731

# ---------------------------------------------------------------- 1. a etapa, pelo histórico
assert conversa.etapa_da_conversa([u("Quais as críticas ao GTA VI?")]) == ("base", "Quais as críticas ao GTA VI?")
pergunta_internet = [u("Quais as críticas ao GTA VI?"), a(f"Não encontrei isso na base. **{conversa.MARCA}**"), u("Sim!")]
assert conversa.etapa_da_conversa(pergunta_internet) == ("internet", "Quais as críticas ao GTA VI?")
assert conversa.etapa_da_conversa([*pergunta_internet[:2], u("pode procurar")])[0] == "internet"
assert conversa.etapa_da_conversa([*pergunta_internet[:2], u("Só o modelo")]) == ("modelo", "Quais as críticas ao GTA VI?")
assert conversa.etapa_da_conversa([*pergunta_internet[:2], u("E o Ibovespa?")]) == ("base", "E o Ibovespa?")   # outra pergunta
assert conversa.etapa_da_conversa([a("Olá"), u("sim")]) == ("base", "sim")                  # "sim" sem a pergunta antes
assert conversa.hoje(AGORA) == "sábado, 21/11/2026, 21h55"
print("etapa: a base primeiro; \"sim\" depois da pergunta da internet busca a pergunta de antes; \"só o modelo\"; o dia de hoje")

# ---------------------------------------------------------------- 2. a base achou
modelo = Modelo({"status": "RESPONDE", "resposta": "A partir das 9h30 do dia útil seguinte.", "citacao": "T2"})
r, texto, etapa = responder([u(P076)], modelo, busca=HIBRIDA)
assert etapa == "base" and r.entregou and r.citacao["id"] == "TD:s13.1" and r.contexto and r.busca, (etapa, r)
assert "A partir das 9h30 do dia útil seguinte." in texto and "Fonte:" in texto and "TD:s13.1" not in texto.split("Fonte:")[0]
pedido = modelo.pedidos[0]
assert pedido["formato"]["properties"]["resposta"]["maxLength"] > 60 and pedido["temperatura"] == 0
assert "sábado, 21/11/2026, 21h55" in pedido["mensagens"][0]["content"] and P076 in pedido["mensagens"][-1]["content"]
assert "T1" in pedido["mensagens"][-1]["content"]                                 # os trechos vão no prompt
print("base: achou nos trechos, respondeu em texto livre e citou a fonte; o dia de hoje no prompt")

# ---------------------------------------------------------------- 3. a base não achou
modelo = Modelo({"status": "NAO_CONSTA", "resposta": "", "citacao": ""})
r, texto, etapa = responder([u("Quais as críticas ao GTA VI?")], modelo)
assert etapa == "base" and not r.entregou and r.motivo == "nao_consta" and conversa.MARCA in texto, texto
assert "só o modelo" in texto and "desligada no painel" in texto                  # a internet começa desligada
# a citação para um trecho que não existe também não passa: a base não tem a resposta
modelo = Modelo({"status": "RESPONDE", "resposta": "Inventado.", "citacao": "T99"})
r, texto, _ = responder([u("Quais as críticas ao GTA VI?")], modelo, internet=True)
assert not r.entregou and "Inventado" not in texto and conversa.MARCA in texto and "desligada" not in texto
print("base: sem a resposta nos trechos, o modelo não inventa; pergunta se pode procurar na internet")

# ---------------------------------------------------------------- 4. a internet
web = Internet()
r, texto, etapa = responder(pergunta_internet, Modelo(), internet=False, web=web)
assert etapa == "internet" and web.perguntas == [] and "Operação › Serviços" in texto and not r.entregou, texto
modelo = Modelo("Segundo [1], o jogo recebeu críticas pelo preço.")
r, texto, etapa = responder(pergunta_internet, modelo, internet=True, web=web)
assert web.perguntas == ["Quais as críticas ao GTA VI?"] and r.entregou and r.busca == [] and r.contexto == []
pedido = modelo.pedidos[0]
assert pedido["formato"] is None and "https://exemplo.com/1" in pedido["mensagens"][-1]["content"]
assert "sábado, 21/11/2026" in pedido["mensagens"][0]["content"] and "recomendação" in pedido["mensagens"][0]["content"]
assert "Segundo [1]" in texto and "[1] [Resultado 1](https://exemplo.com/1)" in texto and "DuckDuckGo" in texto
falhou = lambda pergunta, n: (_ for _ in ()).throw(OSError("sem rede"))  # noqa: E731
r, texto, _ = responder(pergunta_internet, Modelo(), internet=True, web=falhou)
assert not r.entregou and "Não consegui buscar na internet" in texto and "sem rede" in texto
print("internet: desligada, diz onde ligar; ligada, busca a pergunta de antes e a resposta cita os links")

# ---------------------------------------------------------------- 5. só o modelo
modelo = Modelo("Um poema sobre o TCC.")
r, texto, etapa = responder([u("Escreva uma poesia sobre este TCC"), a(f"... **{conversa.MARCA}** ..."), u("só o modelo")], modelo)
assert etapa == "modelo" and r.entregou and "Um poema sobre o TCC." in texto and "sem fonte" in texto.lower()
pedido = modelo.pedidos[0]
assert pedido["formato"] is None and pedido["mensagens"][-1]["content"] == "Escreva uma poesia sobre este TCC"
assert "sem acesso à internet" in pedido["mensagens"][0]["content"] and "sábado" in pedido["mensagens"][0]["content"]
print("só o modelo: responde com o que sabe, a pergunta de antes, e o texto diz que não há fonte")

# ---------------------------------------------------------------- 6. pela API
livre = next(v for v in VARIANTES if v.id == "conversa-livre")
assert livre.livre and all(not v.livre for v in VARIANTES if v.id != "conversa-livre")
cliente = TestClient(modulo_app.criar_app(estado), base_url="http://127.0.0.1:8000")
C = {"Authorization": f"Bearer {CHAVE}"}
assert "conversa-livre" in [m["id"] for m in cliente.get("/v1/models", headers=C).json()["data"]]
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}
variante_api = next(v for v in cliente.get("/admin/estado", headers=S).json()["variantes"] if v["id"] == "conversa-livre")
assert variante_api["livre"] is True
corpo = lambda *msgs: {"model": "conversa-livre", "messages": list(msgs)}  # noqa: E731
r = cliente.post("/v1/chat/completions", headers=C, json=corpo(u(P076)))
assert "modo execução" in r.json()["choices"][0]["message"]["content"], r.text          # demonstração: sem modelo
estado.modo, estado.conversar = "ao vivo", Modelo({"status": "NAO_CONSTA", "resposta": "", "citacao": ""}, "Críticas: [1].")
estado.buscar_web = Internet()
r = cliente.post("/v1/chat/completions", headers=C, json=corpo(u(P076)))      # o dublê diz: não consta
primeira = r.json()["choices"][0]["message"]["content"]
assert conversa.MARCA in primeira, primeira
estado.internet = True
r = cliente.post("/v1/chat/completions", headers=C, json=corpo(u(P076), a(primeira), u("sim")))
assert "Críticas: [1]." in r.json()["choices"][0]["message"]["content"] and estado.buscar_web.perguntas == [P076]
assert estado.registro.ultimas(1)[0]["pergunta"] == P076                         # o registro guarda a pergunta, não o "sim"
ultimas = estado.registro.ultimas(2)
assert [x["variante"] for x in ultimas] == ["conversa-livre", "conversa-livre"]
assert [x["detalhes"]["execucao"]["conversa"] for x in ultimas] == ["internet", "base"], [x["detalhes"]["execucao"] for x in ultimas]
# as métricas do painel são da base do TCC: a conversa livre fica no registro, mas fora delas
m = cliente.get("/admin/metricas", headers=S).json()
assert m["total"] == 0 and "conversa-livre" not in m["fluxo"], (m["total"], list(m["fluxo"]))
assert len(cliente.get("/admin/consultas", headers=S).json()["consultas"]) == 2               # no registro, sim
# a internet do painel: só com os serviços (start.py); ligar e desligar vão para a auditoria
import services  # noqa: E402

estado.internet = False
estado.servicos = services.Servicos(estado, tem_ollama=lambda: False)
assert estado.servicos.situacao()["internet"] == {"estado": "desligada", "mensagem": None}
assert estado.servicos.agir("internet", "ligar", "teste@exemplo.com")["ok"] and estado.internet is True
assert estado.servicos.situacao()["internet"]["estado"] == "ligada"
assert estado.servicos.agir("internet", "desligar", "teste@exemplo.com")["ok"] and estado.internet is False
assert [x["alvo"] for x in estado.registro.auditoria(10) if x["acao"] == "servico"] == ["internet/desligar", "internet/ligar"]
print("API: a conversa livre no seletor do chat (não é do experimento); a demonstração recusa; o registro guarda a etapa, "
      "fora das métricas da base; a internet do painel vai para a auditoria")
print("tudo ok")
