"""Testes do PROV de uma consulta (22/11, decisão do Daniel): a história da resposta no modelo do W3C.

    python tests/test_prov.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; ~15 s; sem o Ollama)

O modelo PROV (MOREAU; MISSIER, 2013) tem três tipos de elemento: a entidade (uma coisa: a pergunta, um trecho, a
resposta), a atividade (uma ação: a busca, a chamada ao modelo, um portão) e o agente (quem responde por ela: a API da
Lastrea, o modelo, quem perguntou). O painel o mostra no detalhe da consulta (Consultas › Fluxo da consulta).
  1. a p016 na RAG+C+V (entregue): a busca usou a pergunta e o índice e gerou o contexto; o modelo gerou a gulosa, que
     deriva do trecho citado; as amostras, a validação e a consistência; a resposta entregue, atribuída à Lastrea;
  2. a p076 na RAG+C+V (barrada na V3): a validação rodou, a consistência não; a resposta é a abstenção, com o motivo;
  3. a p032 no modelo sozinho: sem busca, sem contexto e sem trecho; só a pergunta, a chamada e a resposta;
  4. a rota: sem a sessão, 401; uma consulta que não existe, 404; o e-mail de quem perguntou vira pseudônimo;
  5. toda relação liga elementos que existem, com os nomes do PROV.
Termina em "tudo ok".
"""

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
TMP = Path(tempfile.mkdtemp(prefix="prov-"))
CHAVE = "tcc-chave-so-do-teste-do-prov"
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
from lastrea.configuration import VARIANTES, carregar  # noqa: E402
from lastrea.lineage import prov  # noqa: E402

estado = modulo_app.montar_estado(carregar(), reproducao=True)
app = modulo_app.criar_app(estado)
cliente = TestClient(app, base_url="http://127.0.0.1:8000")
variante = {v.id: v for v in VARIANTES}
P = {
    json.loads(x)["id"]: json.loads(x)["pergunta"]
    for x in (paths.EXPERIMENTO / "dados/laboratorio/perguntas.jsonl").read_text(encoding="utf-8").splitlines()
}
for pid, vid, quem in (
    ("p016", "base-com-controles", "usuaria@exemplo.com"),
    ("p076", "base-com-controles", None),
    ("p032", "modelo-sozinho", None),
):
    app.state.consultar(variante[vid], P[pid], quem)
ids = {x["pergunta"]: x["id"] for x in estado.registro.ultimas(3)}
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}


def ler(pid):
    r = cliente.get(f"/admin/consultas/{ids[P[pid]]}/prov", headers=S)
    assert r.status_code == 200, r.text
    return r.json()


def rel(g, tipo, de, para):
    return {"tipo": tipo, "de": de, "para": para} in g["relacoes"]


def coerente(g):
    """5. toda relação liga elementos que existem, e cada tipo liga os tipos de elemento que o PROV prevê."""
    tipo_de = {
        **{e["id"]: "entidade" for e in g["entidades"]},
        **{a["id"]: "atividade" for a in g["atividades"]},
        **{a["id"]: "agente" for a in g["agentes"]},
    }
    assert len(tipo_de) == len(g["entidades"]) + len(g["atividades"]) + len(g["agentes"]), "ids repetidos"
    for r in g["relacoes"]:
        assert r["tipo"] in prov.RELACOES, r
        assert (tipo_de.get(r["de"]), tipo_de.get(r["para"])) == prov.RELACOES[r["tipo"]], r


# ---------------------------------------------------------------- 1. a p016, entregue
g = ler("p016")
coerente(g)
assert g["consulta"] == ids[P["p016"]]
assert {a["id"] for a in g["agentes"]} >= {"pessoa", "lastrea", "modelo", "embeddings"}
modelo = next(a for a in g["agentes"] if a["id"] == "modelo")
assert modelo["rotulo"] == estado.cfg.modelo == "qwen2.5:3b", modelo
pessoa = next(a for a in g["agentes"] if a["id"] == "pessoa")
assert "usuaria@exemplo.com" not in json.dumps(g) and pessoa["pseudonimo"].startswith("pessoa:"), pessoa  # pseudônimo
assert pessoa["rotulo"] == "quem perguntou"  # na tela, sem o código do pseudônimo (22/11)
trecho = next(e for e in g["entidades"] if e["id"].startswith("trecho:"))
assert trecho["rotulo"].startswith("trecho T") and ":" not in trecho["rotulo"].split(",")[0][len("trecho T1") :], trecho
assert (
    next(a for a in g["atividades"] if a["id"] == "entrega")["quando"]
    == next(x for x in estado.registro.ultimas(3) if x["id"] == ids[P["p016"]])["em"]
)
assert [a["id"] for a in g["atividades"]] == [
    "recepcao",
    "busca",
    "chamada",
    "validacao",
    "amostragem",
    "consistencia",
    "entrega",
]
assert rel(g, "wasAttributedTo", "pergunta", "pessoa")
assert rel(g, "used", "busca", "pergunta") and rel(g, "used", "busca", "indice")
assert rel(g, "wasAssociatedWith", "busca", "embeddings") and rel(g, "wasGeneratedBy", "contexto", "busca")
trechos = [e for e in g["entidades"] if e["id"].startswith("trecho:")]
assert trechos and all(rel(g, "wasDerivedFrom", "contexto", t["id"]) for t in trechos)
assert all(rel(g, "wasDerivedFrom", t["id"], f"fonte:{t['fonte']}") for t in trechos)
assert rel(g, "used", "chamada", "contexto") and rel(g, "wasAssociatedWith", "chamada", "modelo")
assert rel(g, "wasGeneratedBy", "gulosa", "chamada")
citado = cliente.get(f"/admin/consultas/{ids[P['p016']]}", headers=S).json()["citado"]
assert rel(g, "wasDerivedFrom", "gulosa", f"trecho:{citado['id']}")  # a resposta vem do trecho citado
assert rel(g, "used", "consistencia", "amostras") and rel(g, "wasGeneratedBy", "amostras", "amostragem")
resposta = next(e for e in g["entidades"] if e["id"] == "resposta")
assert "0,20%" in resposta["rotulo"] and "entregue" in resposta["detalhe"], resposta
assert rel(g, "wasGeneratedBy", "resposta", "entrega") and rel(g, "wasDerivedFrom", "resposta", "gulosa")
assert rel(g, "wasAttributedTo", "resposta", "lastrea")
print(
    "PROV: a p016 entregue: a busca, o contexto dos trechos (cada um da sua fonte), a gulosa do trecho citado, os "
    "portões e a resposta, atribuída à Lastrea; quem perguntou, em pseudônimo"
)

# ---------------------------------------------------------------- 2. a p076, barrada na V3
g = ler("p076")
coerente(g)
assert [a["id"] for a in g["atividades"]] == ["recepcao", "busca", "chamada", "validacao", "entrega"]  # a C não rodou
resposta = next(e for e in g["entidades"] if e["id"] == "resposta")
assert "Não encontrei" in resposta["rotulo"] and "V3" in resposta["detalhe"] and "9h30" not in json.dumps(resposta)
assert next(a for a in g["agentes"] if a["id"] == "pessoa")["rotulo"] == "quem perguntou (anônimo)"
assert rel(g, "used", "entrega", "gulosa") and not rel(g, "wasDerivedFrom", "resposta", "gulosa")
print(
    "PROV: a p076 barrada na V3: a validação rodou e a consistência não; a resposta é a abstenção, com o motivo, "
    "sem o valor barrado; quem perguntou pelo chat sem login, anônimo"
)

# ---------------------------------------------------------------- 3. a p032, o modelo sozinho
g = ler("p032")
coerente(g)
assert [a["id"] for a in g["atividades"]] == ["recepcao", "chamada", "entrega"]
assert not [e for e in g["entidades"] if e["id"].startswith(("trecho:", "fonte:")) or e["id"] in ("contexto", "indice")]
assert "embeddings" not in {a["id"] for a in g["agentes"]} and rel(g, "used", "chamada", "pergunta")
print("PROV: a p032 no modelo sozinho: sem busca, sem contexto e sem trecho; nada liga a resposta a uma fonte")

# ---------------------------------------------------------------- 4. a rota
assert cliente.get(f"/admin/consultas/{ids[P['p016']]}/prov").status_code == 401
assert cliente.get("/admin/consultas/999999/prov", headers=S).status_code == 404
print("PROV: a rota pede a sessão do painel; consulta inexistente, 404")
print("tudo ok")
