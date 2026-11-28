"""Testes da Lastrea (automático) (21/11, pedidos do Daniel): qualquer pergunta, com as travas do TCC.

    python tests/test_conversation.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; ~20 s; sem o Ollama e sem a internet)

O modelo padrão do chat (lastrea/serving/answer/conversation.py; ADR-0019): toda pergunta passa pelo caminho completo
do TCC (RAG+C+V). Se a base entrega, a resposta é a do TCC, com a fonte. Se não entrega, "Não encontrei na fonte uma
resposta para essa pergunta.": do assunto da corretora (nota BM25 ≥ LIMIAR_ASSUNTO), os links das fontes dos trechos
mais próximos e a internet como segunda opção; fora do assunto, só a pergunta "Quer que eu procure na internet?".
"sim" busca no DuckDuckGo (só com a internet ligada no painel); "só o modelo" responde sem fonte. As perguntas do TCC
rodam pelo caminho de verdade, com as respostas gravadas do experimento; o modelo da conversa e a busca na internet são
dublês.
  1. a etapa de cada mensagem, pelo histórico (sem guardar estado no servidor), e o dia de hoje;
  2. a base entrega (p016): a resposta do TCC, com a fonte e os portões;
  3. a base não entrega: do assunto (p076, barrada na V3; p007, sem resposta, barrada na V1) os links e o porquê; fora do assunto
     ("Como está o clima em Lorena?"), só a pergunta da internet, nenhum valor e nenhuma fonte inventados;
  4. "sim" com a internet desligada: diz onde ligar, sem buscar; ligada: busca a pergunta de antes e cita os links;
  5. "só o modelo": o histórico vai junto e o texto diz que não há fonte; no modo demonstração, explica o que falta;
  6. pela API: o modelo padrão do chat, fora do experimento, no registro (com a nota do assunto) e fora das métricas;
     a internet do painel (ligar e desligar) vai para a auditoria.
Termina em "tudo ok".
"""

import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
TMP = Path(tempfile.mkdtemp(prefix="conversa-"))
CHAVE = "tcc-chave-so-do-teste-da-conversa"
os.environ.update(
    {
        "LASTREA_BANCO": str(TMP / "queries.sqlite"),
        "LASTREA_EVENTOS": str(TMP / "events.jsonl"),
        "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
        "LASTREA_OLLAMA": "http://127.0.0.1:9",
        "LASTREA_LOGS": str(TMP / "data"),
        "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
    }
)
sys.dont_write_bytecode = True

from fastapi.testclient import TestClient  # noqa: E402

from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.chat import open_webui  # noqa: E402
from lastrea.configuration import VARIANTES, carregar  # noqa: E402
from lastrea.serving.answer import conversation as conversa  # noqa: E402
from lastrea.serving.answer.respond import Resultado, responder  # noqa: E402

AGORA = datetime(2026, 11, 21, 21, 55)  # sábado
estado = modulo_app.montar_estado(carregar(), reproducao=True)
auto = next(v for v in VARIANTES if v.id == "lastrea-automatico")
P = {
    json.loads(x)["id"]: json.loads(x)["pergunta"]
    for x in (paths.EXPERIMENTO / "dados/laboratorio/perguntas.jsonl").read_text(encoding="utf-8").splitlines()
}
LORENA = "Como está o clima em Lorena?"
NAO_ACHEI = "Não encontrei na fonte uma resposta para essa pergunta."


def base_do_tcc(pergunta, aviso=None):
    """O caminho completo do TCC (RAG+C+V), com as respostas gravadas: só as 106 perguntas."""
    if pergunta not in P.values():  # fora das 106: o dublê do modelo diz que não consta
        return Resultado(
            pergunta=pergunta,
            entregou=False,
            resposta=None,
            citacao=None,
            motivo="nao_consta",
            explicacao="o modelo disse que a resposta não está nos trechos",
            tipo=None,
            s=None,
            chamadas=1,
        )
    return responder(
        pergunta,
        estado.indice,
        estado.recuperadores["hibrida"],
        [estado.controles[c] for c in auto.controles],
        estado.chamar,
        estado.cfg.tau,
        m=estado.cfg.m,
        k=estado.cfg.k,
        aviso=aviso,
    )


class Modelo:
    """O dublê do qwen2.5:3b para a internet e o "só o modelo": guarda cada pedido e devolve um texto."""

    def __init__(self, *respostas):
        self.respostas, self.pedidos = list(respostas), []

    def __call__(self, mensagens, formato, temperatura, semente, num_predict):
        self.pedidos.append({"mensagens": mensagens, "formato": formato, "temperatura": temperatura})
        return {"message": {"content": self.respostas.pop(0)}, "done_reason": "stop"}


class Internet:
    def __init__(self):
        self.perguntas = []

    def __call__(self, pergunta, n):
        self.perguntas.append(pergunta)
        return [
            {"titulo": f"Resultado {i}", "link": f"https://exemplo.com/{i}", "trecho": f"trecho {i}"}
            for i in range(1, n + 1)
        ]


def responder_auto(mensagens, modelo=None, internet=False, web=None, avisos=None):
    return conversa.responder_automatico(
        mensagens,
        responder_base=base_do_tcc,
        indice=estado.indice,
        conversar=modelo,
        internet=internet,
        buscar_web=web or Internet(),
        fontes=estado.fontes,
        agora=AGORA,
        aviso=avisos.append if avisos is not None else None,
    )


u = lambda texto: {"role": "user", "content": texto}  # noqa: E731
a = lambda texto: {"role": "assistant", "content": texto}  # noqa: E731

# ---------------------------------------------------------------- 1. a etapa, pelo histórico
assert conversa.etapa_da_conversa([u(LORENA)]) == ("base", LORENA)
pergunta_internet = [u(LORENA), a(f"{NAO_ACHEI} **{conversa.MARCA}**"), u("Sim!")]
assert conversa.etapa_da_conversa(pergunta_internet) == ("internet", LORENA)
assert conversa.etapa_da_conversa([*pergunta_internet[:2], u("pode procurar")])[0] == "internet"
assert conversa.etapa_da_conversa([*pergunta_internet[:2], u("Só o modelo")]) == ("modelo", LORENA)
assert conversa.etapa_da_conversa([*pergunta_internet[:2], u("E o Ibovespa?")]) == ("base", "E o Ibovespa?")
assert conversa.etapa_da_conversa([a("Olá"), u("sim")]) == ("base", "sim")
assert conversa.hoje(AGORA) == "sábado, 21/11/2026, 21h55"
print(
    'etapa: a base primeiro; "sim" depois da pergunta da internet busca a pergunta de antes; "só o modelo"; o dia de hoje'
)

# ---------------------------------------------------------------- 2. a base entrega
avisos = []
r, texto, etapa, extra = responder_auto([u(P["p016"])], avisos=avisos)
assert etapa == "base" and r.entregou and r.controles and "0,20%" in texto and "Fonte:" in texto, texto
assert "Lastrea (automático)" in texto and extra["nota_assunto"] > conversa.LIMIAR_ASSUNTO and extra["do_assunto"]
assert any(x.startswith("Achei") and "O modelo está lendo" in x for x in avisos), (
    avisos
)  # o andamento do caminho do TCC
print("base: a p016 entregue pelo caminho do TCC (RAG+C+V), com a fonte e os portões")

# ---------------------------------------------------------------- 3. a base não entrega
r, texto, etapa, extra = responder_auto([u(P["p076"])])  # barrada na V3: do assunto
assert not r.entregou and r.motivo.startswith("validacao") and texto.startswith(NAO_ACHEI), texto
assert "Por quê:" in texto and "Quer conferir em uma destas fontes?" in texto and "TD:s13.1" in texto, texto
assert conversa.MARCA in texto and "9h30" not in texto  # o valor barrado não aparece
r, texto, _, extra = responder_auto([u(P["p007"])])  # sem resposta na base: do assunto; o modelo arriscou e a V1 barrou
assert not r.entregou and r.motivo == "validacao:formato" and extra["do_assunto"] and "regra V1" in texto
assert "Quer conferir em uma destas fontes?" in texto and "[Regulamento do FGC](https://fgc.org.br/" in texto
r, texto, _, extra = responder_auto([u(LORENA)])  # fora do assunto
assert not extra["do_assunto"] and extra["nota_assunto"] < conversa.LIMIAR_ASSUNTO
assert texto.startswith(f"{NAO_ACHEI} **{conversa.MARCA}**") and "Fonte" not in texto and "fontes" not in texto, texto
assert "só o modelo" in texto and "desligada no painel" in texto  # a internet começa desligada
print("não achou: do assunto, os links das fontes (e o porquê, se um portão barrou); fora do assunto, só a internet")

# ---------------------------------------------------------------- 4. a internet
web = Internet()
r, texto, etapa, _ = responder_auto(pergunta_internet, Modelo(), internet=False, web=web)
assert etapa == "internet" and web.perguntas == [] and "Operação › Serviços" in texto and not r.entregou, texto
modelo, avisos = Modelo("Segundo [1], faz 24 °C em Lorena."), []
r, texto, etapa, _ = responder_auto(pergunta_internet, modelo, internet=True, web=web, avisos=avisos)
assert web.perguntas == [LORENA] and r.entregou and r.busca == [] and r.contexto == []
pedido = modelo.pedidos[0]
assert pedido["formato"] is None and "https://exemplo.com/1" in pedido["mensagens"][-1]["content"]
assert "sábado, 21/11/2026" in pedido["mensagens"][0]["content"] and "recomendação" in pedido["mensagens"][0]["content"]
assert "Segundo [1]" in texto and "[1] [Resultado 1](https://exemplo.com/1)" in texto and "DuckDuckGo" in texto
assert "Achei 5 resultados na internet; analisando se algum deles responde." in avisos, avisos
falhou = lambda pergunta, n: (_ for _ in ()).throw(OSError("sem rede"))  # noqa: E731
r, texto, _, _ = responder_auto(pergunta_internet, Modelo(), internet=True, web=falhou)
assert not r.entregou and "Não consegui buscar na internet" in texto and "sem rede" in texto
print("internet: desligada, diz onde ligar; ligada, busca a pergunta de antes e a resposta cita os links")

# ---------------------------------------------------------------- 5. só o modelo
modelo = Modelo("Um poema sobre o TCC.")
pedido_poema = [u("Escreva uma poesia sobre este TCC"), a(f"... **{conversa.MARCA}** ..."), u("só o modelo")]
r, texto, etapa, _ = responder_auto(pedido_poema, modelo)
assert etapa == "modelo" and r.entregou and "Um poema sobre o TCC." in texto and "sem fonte" in texto.lower()
pedido = modelo.pedidos[0]
assert pedido["formato"] is None and pedido["mensagens"][-1]["content"] == "Escreva uma poesia sobre este TCC"
assert "sem acesso à internet" in pedido["mensagens"][0]["content"] and "sábado" in pedido["mensagens"][0]["content"]
r, texto, _, _ = responder_auto(pedido_poema, None)  # modo demonstração: sem o modelo
assert not r.entregou and "modo execução" in texto
print("só o modelo: responde com o que sabe e diz que não há fonte; no modo demonstração, explica o que falta")

# ---------------------------------------------------------------- 6. pela API
assert auto.livre and auto.controles == ("validacao", "consistencia") and auto.nome == "Lastrea (automático)"
assert "conversa-livre" not in {v.id for v in VARIANTES} and [v.id for v in VARIANTES if v.livre] == [
    "lastrea-automatico"
]
assert open_webui.ambiente()["DEFAULT_MODELS"] == "lastrea-automatico"  # o padrão do chat
cliente = TestClient(modulo_app.criar_app(estado), base_url="http://127.0.0.1:8000")
C = {"Authorization": f"Bearer {CHAVE}"}
assert "lastrea-automatico" in [m["id"] for m in cliente.get("/v1/models", headers=C).json()["data"]]
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}
assert next(v for v in cliente.get("/admin/estado", headers=S).json()["variantes"] if v["id"] == "lastrea-automatico")[
    "livre"
]
corpo = lambda *msgs: {"model": "lastrea-automatico", "messages": list(msgs)}  # noqa: E731
r = cliente.post("/v1/chat/completions", headers=C, json=corpo(u(P["p016"])))  # modo demonstração: a gravação
assert "0,20%" in r.json()["choices"][0]["message"]["content"], r.text
primeira = cliente.post("/v1/chat/completions", headers=C, json=corpo(u(P["p076"]))).json()["choices"][0]["message"][
    "content"
]
assert primeira.startswith(NAO_ACHEI) and conversa.MARCA in primeira, primeira
estado.modo, estado.conversar, estado.buscar_web, estado.internet = (
    "ao vivo",
    Modelo("Críticas: [1]."),
    Internet(),
    True,
)
r = cliente.post("/v1/chat/completions", headers=C, json=corpo(u(P["p076"]), a(primeira), u("sim")))
assert "Críticas: [1]." in r.json()["choices"][0]["message"]["content"] and estado.buscar_web.perguntas == [P["p076"]]
ultimas = estado.registro.ultimas(3)
assert [x["variante"] for x in ultimas] == ["lastrea-automatico"] * 3 and ultimas[0]["pergunta"] == P["p076"]
execucoes = [x["detalhes"]["execucao"] for x in ultimas]
assert [x["conversa"] for x in execucoes] == ["internet", "base", "base"] and execucoes[1]["do_assunto"] is True, (
    execucoes
)
assert execucoes[1]["nota_assunto"] > conversa.LIMIAR_ASSUNTO
# as métricas do painel são da base do TCC: a Lastrea (automático) fica no registro, mas fora delas
m = cliente.get("/admin/metricas", headers=S).json()
assert m["total"] == 0 and "lastrea-automatico" not in m["fluxo"], (m["total"], list(m["fluxo"]))
assert len(cliente.get("/admin/consultas", headers=S).json()["consultas"]) == 3
# a internet do painel: só com os serviços (start.py); ligar e desligar vão para a auditoria
from lastrea.operations import services  # noqa: E402

estado.internet = False
estado.servicos = services.Servicos(estado, tem_ollama=lambda: False)
assert estado.servicos.situacao()["internet"] == {"estado": "desligada", "mensagem": None}
assert estado.servicos.agir("internet", "ligar", "teste@exemplo.com")["ok"] and estado.internet is True
assert estado.servicos.situacao()["internet"]["estado"] == "ligada"
assert estado.servicos.agir("internet", "desligar", "teste@exemplo.com")["ok"] and estado.internet is False
assert [x["alvo"] for x in estado.registro.auditoria(10) if x["acao"] == "servico"] == [
    "internet/desligar",
    "internet/ligar",
]
print(
    "API: a Lastrea (automático) é o padrão do chat, fora do experimento; no registro com a nota do assunto, fora das "
    "métricas da base; a internet do painel vai para a auditoria"
)
print("tudo ok")
