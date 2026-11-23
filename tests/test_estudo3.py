"""Testes do estudo 3 (academic/research/study3/PROTOCOLO.md), com dublês no lugar do Ollama: nada vai a um modelo.

    python tests/test_estudo3.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; ~30 s; sem o Ollama)

  1. os modelos vêm dos papéis do painel: sem escolha gravada, gerar = gemma2:9b e conferir = mistral:7b;
  2. a exclusão: os fatos (unidade, valor) dos estudos 1 E 2 ficam proibidos; uma candidata com um deles, com o valor
     fora do trecho, ou de sim ou não começando por "Qual", é recusada; as que passam têm o valor no trecho;
  3. a retomada: rodando o gerar de novo, nenhuma chamada volta ao modelo (o diário);
  4. as paráfrases: a candidata quase igual a uma pergunta de um estudo anterior sai;
  5. o selo: só as aprovadas ou corrigidas (com a resposta corrigida), ids e3-001…, o SHA-256 do arquivo no selo.json;
  6. o segundo conferente nas 106 do estudo 1: um arquivo por modelo, a concordância contada, e o gabarito do estudo 1
     não muda (o SHA-256 antes e depois);
  7. tudo o que o estudo grava fica na pasta dele (aqui, uma pasta temporária); a pasta congelada não ganha arquivo;
  8. o avaliar3.py com perguntas plantadas: 4 respostas certas, 3 com um valor que não está no trecho (a validação as
     barra) e 2 sem resposta na base (o modelo se abstém): RAG entrega 7 (3 erradas), RAG+V entrega 4 (nenhuma errada),
     e a H3 dá Δ = 1 − 4/7 = 0,429; uma lista que não é a selada para tudo; a retomada da rodada;
  9. o congelamento: o SHA-256 do estudo3.py e do avaliar3.py conferem com o study3/congelamento.json.
Termina em "tudo ok".
"""

import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import numpy as np

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
REPO = paths.RAIZ
TMP = Path(tempfile.mkdtemp(prefix="estudo3-"))
os.environ.update({"LASTREA_ESTUDO3_PASTA": str(TMP / "study3"), "LASTREA_BANCO": str(TMP / "data" / "queries.sqlite")})
sys.dont_write_bytecode = True
congelada_antes = sorted(p.name for p in (REPO / "frozen_experiment").rglob("*") if "__pycache__" not in p.parts)

espec = importlib.util.spec_from_file_location("estudo3", REPO / "academic" / "research" / "study3" / "estudo3.py")
e3 = importlib.util.module_from_spec(espec)
espec.loader.exec_module(e3)
base = e3.base
PASTA = TMP / "study3"
assert e3.AQUI == PASTA and e3.OLLAMA.startswith("http://127.0.0.1:"), (e3.AQUI, e3.OLLAMA)

# ---------------------------------------------------------------- 1. os papéis
assert e3.modelo_do_papel("gerar") == "gemma2:9b" and e3.modelo_do_papel("conferir") == "mistral:7b"
print("papéis: gerar = gemma2:9b e conferir = mistral:7b, os do painel")

# ---------------------------------------------------------------- 2. a exclusão e a geração
estudo1 = base.ler_jsonl(e3.DADOS / "laboratorio" / "perguntas.jsonl")
so_estudo1 = set()
for q in estudo1:
    if q["estrato"] == "A" and q["tipo"] != "booleano":
        v = base.valores(q["resposta"], q["tipo"])
        so_estudo1 |= {(e3.chave(x), v[0]) for x in q["evidencias"] if v}
proibidos = e3.usados()
assert so_estudo1 < proibidos, (len(so_estudo1), len(proibidos))  # o estudo 2 acrescenta fatos
unidades = base.ler_jsonl(e3.DADOS / "gold" / "unidades.jsonl")
um_proibido = next(
    (u, v)
    for u in unidades
    for k, v in proibidos
    if k == e3.chave(u["id"]) and v in base.valores(u["texto"], "percentual")
)
com_percentual = [u for u in unidades if base.valores(u["texto"], "percentual")][:6]
amostra = [um_proibido[0], *[u for u in com_percentual if u["id"] != um_proibido[0]["id"]][:5]]
chamadas = []


def falso(modelo, prompt, esquema, temperatura, semente, limite=600):
    """O dublê do Ollama: no A, uma pergunta boa (um percentual do trecho), uma com o fato proibido, uma com um valor
    que não está no trecho e uma de sim ou não que começa por "Qual"; no C, termos que não existem na base."""
    chamadas.append((modelo, semente))
    if "Trecho (" in prompt:
        texto = prompt.split("):\n", 1)[1]
        u = next(u for u in amostra if u["texto"] == texto)
        # o percentual escrito como no trecho ("15%"); base.valores devolve a forma normalizada, para comparar
        livres = [
            m
            for m in re.findall(r"\d+(?:[.,]\d+)?\s?%", texto)
            if base.valores(m, "percentual") and (e3.chave(u["id"]), base.valores(m, "percentual")[0]) not in proibidos
        ]
        perguntas = (
            [{"pergunta": f"Qual percentual vale em {u['id']}?", "tipo": "percentual", "resposta": livres[0]}]
            if livres
            else []
        )
        if u is um_proibido[0]:
            usado = next(
                m
                for m in re.findall(r"\d+(?:[.,]\d+)?\s?%", texto)
                if base.valores(m, "percentual") == [um_proibido[1]]
            )
            perguntas.append({"pergunta": "E o valor já usado?", "tipo": "percentual", "resposta": usado})
        perguntas += [
            {"pergunta": f"Outro percentual de {u['id']}?", "tipo": "percentual", "resposta": "99,97%"},
            {"pergunta": f"Qual é o tipo de {u['id']}?", "tipo": "booleano", "resposta": "Sim"},
        ]
        return {"perguntas": perguntas}
    return {
        "perguntas": [
            {"pergunta": f"Qual a taxa da Debênture Zeta Quântica {semente}?", "termos": [f"Zeta Quântica {semente}"]}
        ]
    }


e3.chamar, e3.digest, e3.versao_ollama = falso, (lambda m: "sha256:teste"), (lambda: "0.0-teste")
e3.gerar("gemma2:9b", n_c=3, semente=2027, passadas=1, unidades=amostra)
cand = base.ler_jsonl(e3.ARQ["candidatas"])
a, c = [x for x in cand if x["estrato"] == "A"], [x for x in cand if x["estrato"] == "C"]
assert a and len(c) == 3 and [x["id"] for x in cand] == [f"g{k:04d}" for k in range(1, len(cand) + 1)], cand
por_id = {u["id"]: u for u in amostra}
for x in a:
    v = base.valores(x["resposta"], x["tipo"])[0]
    assert (
        v in base.valores(por_id[x["evidencias"][0]]["texto"], x["tipo"])
        and (e3.chave(x["evidencias"][0]), v) not in proibidos
    ), x
assert not any(x["resposta"] in ("99,97%", "Sim") or x["pergunta"] == "E o valor já usado?" for x in a), a
assert {x["origem"]["modelo"] for x in cand} == {"gemma2:9b"} and cand[0]["origem"]["papel"] == "gerar"
print(f"gerar: {len(a)} do A (o valor no trecho, nenhum fato dos estudos 1 e 2) e {len(c)} do C; as ruins recusadas")

# ---------------------------------------------------------------- 3. a retomada
antes = len(chamadas)
e3.gerar("gemma2:9b", n_c=3, semente=2027, passadas=1, unidades=amostra)


def sem_a_hora(candidatas: list) -> list:
    """A origem guarda a hora da execução (origem.em, em segundos): a retomada roda depois, e a hora pode virar o segundo
    (falhou assim em 23/11; reproduzido com uma pausa de 1,1 s). O resto tem de ser igual."""
    return [{**c, "origem": {k: v for k, v in c["origem"].items() if k != "em"}} for c in candidatas]


assert len(chamadas) == antes and sem_a_hora(base.ler_jsonl(e3.ARQ["candidatas"])) == sem_a_hora(cand)
print("retomada: a segunda execução lê tudo do diário, sem chamar o modelo")

# ---------------------------------------------------------------- 4. as paráfrases
antigas = [q["pergunta"] for q in e3.perguntas_dos_outros_estudos()]


def embedder_falso(_modelo):
    """Vetores unitários: cada pergunta antiga num eixo; a 1ª candidata, no mesmo eixo da 1ª antiga (uma paráfrase)."""

    def embutir(textos):
        n = len(textos)
        m = np.eye(n, dtype=np.float32)
        m[len(antigas)] = m[0]
        return m

    return embutir


e3.parafrases(0.90, "bge-m3", montar=embedder_falso)
filtradas = base.ler_jsonl(e3.ARQ["filtradas"])
assert [x["id"] for x in filtradas] == [x["id"] for x in cand[1:]], [x["id"] for x in filtradas]
print("paráfrases: a candidata igual a uma pergunta de um estudo anterior saiu")

# ---------------------------------------------------------------- 5. o selo
decisoes = [{"id": x["id"], "decisao": "aprovada"} for x in filtradas[:-1]] + [
    {"id": filtradas[-1]["id"], "decisao": "descartada"}
]
decisoes[0] = {"id": filtradas[0]["id"], "decisao": "corrigida", "resposta": "12%"}
e3.gravar(e3.ARQ["conferencia"], decisoes)
e3.selar(2027)
seladas = base.ler_jsonl(e3.ARQ["perguntas"])
selo = json.loads((PASTA / "selo.json").read_text(encoding="utf-8"))
assert len(seladas) == len(filtradas) - 1 and sorted(x["id"] for x in seladas) == [
    f"e3-{k:03d}" for k in range(1, len(seladas) + 1)
]
assert selo["sha256"] == hashlib.sha256(e3.ARQ["perguntas"].read_bytes()).hexdigest() and selo["n"] == len(seladas)
assert any(x["resposta"] == "12%" and x["conferida"] == "corrigida" for x in seladas)
print("selo: só as aprovadas e corrigidas, ids e3-, o SHA-256 no selo.json")

# ---------------------------------------------------------------- 6. o segundo conferente nas 106 do estudo 1
gabarito = e3.DADOS / "laboratorio" / "perguntas.jsonl"
sha_antes = hashlib.sha256(gabarito.read_bytes()).hexdigest()
respostas = {q["pergunta"]: q["resposta"] for q in estudo1}
e3.chamar = lambda modelo, prompt, *a, **k: {
    "resposta": respostas[prompt.rsplit("Pergunta: ", 1)[1]] if len(prompt) % 2 else "não consta"
}
r = e3.segundo("mistral:7b", estudo1=True, docs={})
assert r["arquivo"] == "segundo_estudo1_mistral-7b.jsonl" and r["conferidas"] == sum(
    q["estrato"] == "A" for q in estudo1
), r
linhas = base.ler_jsonl(PASTA / r["arquivo"])
assert (
    linhas[0]["modelo"] == "mistral:7b"
    and linhas[0]["papel"] == "conferir"
    and r["concordam"] == sum(linha["concorda"] for linha in linhas[1:])
)
assert 0 < r["concordam"] < r["conferidas"]
assert hashlib.sha256(gabarito.read_bytes()).hexdigest() == sha_antes, "o gabarito do estudo 1 mudou"
print(
    f"segundo: o mistral:7b nas {r['conferidas']} do estudo 1 com valor; {r['concordam']} concordam; o gabarito não mudou"
)

# ---------------------------------------------------------------- 7. onde grava
assert (
    sorted(p.name for p in (REPO / "frozen_experiment").rglob("*") if "__pycache__" not in p.parts) == congelada_antes
)
assert not (REPO / "academic" / "research" / "study3" / "candidatas.jsonl").exists()
print("onde grava: só na pasta do estudo; a congelada sem arquivo novo")

# ---------------------------------------------------------------- 8. o avaliar3.py com perguntas plantadas
espec = importlib.util.spec_from_file_location("avaliar3", REPO / "academic" / "research" / "study3" / "avaliar3.py")
av3 = importlib.util.module_from_spec(espec)
espec.loader.exec_module(av3)
assert av3.AQUI == PASTA
unidades = {u["id"]: u for u in base.ler_jsonl(e3.DADOS / "gold" / "unidades.jsonl")}
boas = [
    q
    for q in estudo1
    if q["estrato"] == "A"
    and q["tipo"] == "percentual"
    and q["evidencias"][0] in unidades
    and base.valores(q["resposta"], "percentual")[0]
    in base.valores(unidades[q["evidencias"][0]]["texto"], "percentual")
][:7]
sem_base = [q for q in estudo1 if q["estrato"] == "C"][:2]
assert len(boas) == 7 and len(sem_base) == 2
respostas_p = {}
for i, q in enumerate(boas):
    resposta = q["resposta"] if i < 4 else "99,97%"  # as 3 últimas: um valor fora do trecho
    respostas_p[q["id"]] = {
        "id": q["id"],
        "tipo": "percentual",
        "contexto": [q["evidencias"][0]],
        "gulosa": {"status": "RESPONDE", "resposta": resposta, "citacao": "T1"},
    }
for q in sem_base:
    respostas_p[q["id"]] = {
        "id": q["id"],
        "tipo": None,
        "contexto": [],
        "gulosa": {"status": "NAO_CONSTA", "resposta": "", "citacao": ""},
    }
linhas = av3.julgar([*boas, *sem_base], respostas_p, unidades)
res = av3.resumo(linhas, b=500)
cf = res["configuracoes"]
assert (cf["RAG"]["entregues_certas"], cf["RAG"]["entregues_erradas"]) == (4, 3), cf["RAG"]
assert (cf["RAG+V"]["entregues_certas"], cf["RAG+V"]["entregues_erradas"]) == (4, 0), cf["RAG+V"]
assert abs(res["H3"]["delta_risco"] - (1 - 4 / 7)) < 1e-9 and res["H3"]["rejeita_H0"], res["H3"]
assert res["exploratorio"]["validacao_por_regra"] and set(res) >= {
    "H3",
    "H2",
    "custo_revocacao_H3",
    "custo_revocacao_H2",
}
e3.gravar(av3.PERGUNTAS, [*boas, *sem_base])
(PASTA / "selo.json").write_text(json.dumps({"sha256": "0" * 64}), encoding="utf-8")
try:
    av3.perguntas_seladas()
    raise AssertionError("aceitou uma lista que não é a selada")
except SystemExit as erro:
    assert "não é o arquivo selado" in str(erro)


class Falsa:  # o que o responder devolve
    def __init__(self, q):
        self.tipo, self.gulosa, self.contexto, self.busca, self.segundos = (
            q["tipo"],
            {"status": "NAO_CONSTA"},
            [],
            [],
            0.1,
        )


feitas = []
saida = PASTA / "rodada_teste.jsonl"
assert (
    av3.rodar(
        boas[:3],
        None,
        None,
        None,
        0.4,
        saida,
        {"teste": 1},
        responder=lambda p, *a, **k: feitas.append(p) or Falsa(boas[0]),
    )
    == 3
)
assert (
    av3.rodar(
        boas[:5],
        None,
        None,
        None,
        0.4,
        saida,
        {"teste": 1},
        responder=lambda p, *a, **k: feitas.append(p) or Falsa(boas[0]),
    )
    == 2
)
linhas_r = base.ler_jsonl(saida)
assert len(feitas) == 5 and [linha.get("retomada") for linha in linhas_r[1:]] == [False, False, False, True, True], (
    linhas_r
)
print("avaliar3: RAG 4 certas e 3 erradas; RAG+V 4 e 0; H3 Δ = 0,429; a lista não selada para tudo; a retomada")

# ---------------------------------------------------------------- 9. o congelamento
cong = json.loads((REPO / "academic" / "research" / "study3" / "congelamento.json").read_text(encoding="utf-8"))
for nome in ("estudo3.py", "avaliar3.py"):
    atual = hashlib.sha256((REPO / "academic" / "research" / "study3" / nome).read_bytes()).hexdigest()
    assert cong["arquivos"][nome]["sha256"] == atual, f"{nome} mudou depois do congelamento: é desvio (seção 9)"
print("congelamento: o estudo3.py e o avaliar3.py conferem com o congelamento.json")
print("tudo ok")
