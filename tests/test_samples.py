"""Testes das amostras de cada consulta (22/11, pedido do Daniel): a consistência mostrada amostra por amostra.

    python tests/test_samples.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; ~15 s; sem o Ollama)

A consistência pede ao modelo a mesma resposta mais 5 vezes, com sorteio, e conta quantas repetem a resposta. O Fluxo
mostra, para cada pergunta feita no chat, as 5 amostras (a semente, o texto que o modelo escreveu, o valor que a
Lastrea leu e se ele repete a resposta) e as contas do escore s e das duas entropias, passo a passo. Elas saem do
analítico da consulta (as chamadas gravadas: no modo demonstração, as do experimento; no modo execução, as do modelo).
  1. a p076 na RAG+C: 4 das 5 amostras dizem 9h30 e uma diz "13h do 1º dia útil após": s = 0,8, passa; a entropia
     semântica é a da linhagem (0,5004), e o s é o do registro;
  2. a p074 na RAG+C+V: as 5 amostras dizem só "2", sem unidade, e a resposta diz "2 dias úteis": s = 0, barra;
     a entropia é 0 (as amostras concordam entre si);
  3. a p076 na RAG+C+V (a validação barrou antes) e a p032 no modelo sozinho: a consistência não rodou, e a rota diz
     por quê;
  4. a rota: sem a sessão, 401; uma consulta que não existe, 404.
Termina em "tudo ok".
"""

import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
TMP = Path(tempfile.mkdtemp(prefix="amostras-"))
CHAVE = "tcc-chave-so-do-teste-das-amostras"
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

estado = modulo_app.montar_estado(carregar(), reproducao=True)
app = modulo_app.criar_app(estado)
cliente = TestClient(app, base_url="http://127.0.0.1:8000")
variante = {v.id: v for v in VARIANTES}
P = {
    json.loads(x)["id"]: json.loads(x)["pergunta"]
    for x in (paths.EXPERIMENTO / "dados/laboratorio/perguntas.jsonl").read_text(encoding="utf-8").splitlines()
}
LIN = {q["id"]: q for q in json.loads((paths.PACOTE / "lineage/lineage.json").read_text(encoding="utf-8"))["perguntas"]}
ids = {}
for pid, vid in (
    ("p076", "base-so-consistencia"),
    ("p074", "base-com-controles"),
    ("p076", "base-com-controles"),
    ("p032", "modelo-sozinho"),
):
    app.state.consultar(variante[vid], P[pid], None)
    ids[(pid, vid)] = estado.registro.ultimas(1)[0]["id"]
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}


def ler(pid, vid):
    r = cliente.get(f"/admin/consultas/{ids[(pid, vid)]}/amostras", headers=S)
    assert r.status_code == 200, r.text
    return r.json()


# ---------------------------------------------------------------- 1. a p076 na RAG+C: passa
a = ler("p076", "base-so-consistencia")
assert a["rodou"] and a["m"] == 5 and len(a["amostras"]) == 5
assert [x["semente"] for x in a["amostras"]] == [2027, 2028, 2029, 2030, 2031] and {
    x["temperatura"] for x in a["amostras"]
} == {0.7}
assert a["gulosa"]["texto"] == "9h30" and a["gulosa"]["valor"] == "hora:09:30" and a["gulosa"]["temperatura"] == 0
gravadas = [c["resposta"] for c in LIN["p076"]["chamadas"] if c["execucao"] == "rag" and c["amostra"] >= 0]
assert [x["texto"] for x in a["amostras"]] == gravadas, ([x["texto"] for x in a["amostras"]], gravadas)
assert [x["repete"] for x in a["amostras"]].count(True) == a["iguais"] == 4
linha = next(x for x in estado.registro.ultimas(10) if x["id"] == ids[("p076", "base-so-consistencia")])
assert a["s"] == linha["s"] == 0.8 and a["minimo"] == 2 and a["passou"] is True
assert (
    round(a["entropia_semantica"], 4) == LIN["p076"]["consistencia"]["entropia"] == 0.5004
)  # a linhagem grava com 4 casas
assert (
    sum(c["n"] for c in a["classes"]) == 5
    and abs(sum(c["termo"] for c in a["classes"]) - a["entropia_semantica"]) < 1e-12
)
assert a["classes"][0] == {"valor": "hora:09:30", "texto": "9h30", "n": 4, "p": 0.8, "termo": -0.8 * math.log(0.8)}, a[
    "classes"
][0]
assert abs(a["shannon"]["valor"] - a["entropia_semantica"]) < 1e-12  # aqui o texto e o valor agrupam igual
print(
    "amostras: a p076 na RAG+C, 4 de 5 repetem 9h30: s = 0,8 (o do registro), passa; a entropia semântica é a da "
    "linhagem, com cada termo −p·ln p"
)

# ---------------------------------------------------------------- 2. a p074 na RAG+C+V: barra
a = ler("p074", "base-com-controles")
assert a["rodou"] and [x["texto"] for x in a["amostras"]] == ["2"] * 5 and a["gulosa"]["texto"] == "2 dias úteis"
assert (
    a["gulosa"]["valor"] == "prazo:2:du"
    and {x["valor"] for x in a["amostras"]} == {"?2"}
    and not any(x["repete"] for x in a["amostras"])
)
assert (
    a["s"] == 0
    and a["iguais"] == 0
    and a["passou"] is False
    and a["entropia_semantica"] == 0
    and a["shannon"]["valor"] == 0
)
print(
    'amostras: a p074, as 5 dizem só "2", sem unidade, e a resposta diz "2 dias úteis": s = 0, barra; a '
    "entropia é 0, porque as amostras concordam entre si"
)

# ---------------------------------------------------------------- 3. quando a consistência não roda
a = ler("p076", "base-com-controles")
assert a["rodou"] is False and a["amostras"] == [] and "validação" in a["motivo"], a
a = ler("p032", "modelo-sozinho")
assert a["rodou"] is False and "não usa" in a["motivo"], a
print("amostras: sem a consistência (barrada antes, ou a variante não a usa), a rota diz por quê")

# ---------------------------------------------------------------- 4. a rota
assert cliente.get(f"/admin/consultas/{ids[('p074', 'base-com-controles')]}/amostras").status_code == 401
assert cliente.get("/admin/consultas/999999/amostras", headers=S).status_code == 404
print("amostras: a rota pede a sessão do painel; consulta inexistente, 404")
print("tudo ok")
