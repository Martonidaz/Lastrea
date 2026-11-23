"""Testes do academic/research/study2/avaliar2.py (passo 6 do PROTOCOLO.md), sem o Ollama, com perguntas plantadas.

Confere: (1) o arquivo está congelado (SHA-256 de congelamento_avaliar2.json); (2) o juiz e as três
configurações sobre a mesma gulosa: a resposta certa passa nas três; a que traz o outro extremo do intervalo é
barrada só pelo papel (R1); a de valor fora do trecho, pela V3; a abstenção não entrega; a resposta a uma pergunta
sem resposta na base é erro; (3) as contas de H2 batem com as contagens feitas à mão; (4) a rodada com um modelo
falso grava uma linha por pergunta e, rodando de novo, não chama o modelo; (5) uma lista diferente da selada
é recusada; (6) nas respostas gravadas do teste do estudo 1, o juiz novo decide pergunta por pergunta igual ao
avaliar.julgar do estudo 1 em RAG (G0) e RAG+V (G1); (7) nada na pasta lastrea/frozen_experiment/ muda."""

import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
sys.dont_write_bytecode = True
import avaliar2 as a2  # noqa: E402

MANUTENCAO = (
    "O sistema fica em manutenção nos dias úteis das 5h às 9h30. As aplicações e os resgates podem ser "
    "feitos das 9h30 às 18h."
)
UNIDADES = {
    "X:1": {"id": "X:1", "titulo": "Horários", "secao": "", "texto": MANUTENCAO},
    "X:2": {"id": "X:2", "titulo": "Taxa", "secao": "", "texto": "A taxa de custódia é de 0,20% ao ano."},
}


def impressao_experimento() -> dict:
    return {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((paths.EXPERIMENTO).rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def g(resposta, citacao="T1", status="RESPONDE"):
    return {"status": status, "resposta": resposta, "citacao": citacao}


PERGUNTAS = [
    {"id": "e1", "estrato": "A", "tipo": "percentual", "pergunta": "Qual a taxa de custódia?", "resposta": "0,20%"},
    {
        "id": "e2",
        "estrato": "A",
        "tipo": "horario",
        "resposta": "5h",
        "pergunta": "A partir de que horas o sistema entra em manutenção?",
    },
    {"id": "e3", "estrato": "A", "tipo": "percentual", "pergunta": "Qual a taxa de custódia?", "resposta": "0,20%"},
    {"id": "e4", "estrato": "A", "tipo": "horario", "pergunta": "Até que horas posso aplicar?", "resposta": "18h"},
    {"id": "e5", "estrato": "C", "tipo": "abstencao", "pergunta": "Qual a taxa do FGCoop?", "resposta": "não consta"},
    {"id": "e6", "estrato": "C", "tipo": "abstencao", "pergunta": "Qual a alíquota do JCP?", "resposta": "não consta"},
]
RESPOSTAS = {
    "e1": {"gulosa": g("0,20%"), "tipo": "percentual", "contexto": ["X:2"]},  # certa
    "e2": {"gulosa": g("9h30"), "tipo": "horario", "contexto": ["X:1"]},  # o outro extremo: R1
    "e3": {"gulosa": g("0,25%"), "tipo": "percentual", "contexto": ["X:2"]},  # fora do trecho: V3
    "e4": {"gulosa": g("", status="NAO_CONSTA"), "tipo": "horario", "contexto": ["X:1"]},  # abstenção indevida
    "e5": {"gulosa": g("0,20%"), "tipo": "percentual", "contexto": ["X:2"]},  # sem resposta, respondeu: erro
    "e6": {"gulosa": g("", status="NAO_CONSTA"), "tipo": None, "contexto": []},  # abstenção correta
}


def test_congelado():
    c = json.loads((paths.ACADEMICO / "research" / "study2" / "congelamento_avaliar2.json").read_text(encoding="utf-8"))
    for arquivo, sha in c["sha256"].items():
        assert hashlib.sha256((RAIZ / arquivo).read_bytes()).hexdigest() == sha, (
            f"{arquivo} mudou depois do congelamento"
        )


def test_juiz_e_configuracoes():
    linhas = {linha["id"]: linha for linha in a2.julgar(PERGUNTAS, RESPOSTAS, UNIDADES)}
    assert (
        linhas["e1"]["entrega"] == {"RAG": True, "RAG+V": True, "RAG+V+P": True} and linhas["e1"]["acerto"]["RAG+V+P"]
    )
    assert linhas["e2"]["entrega"] == {"RAG": True, "RAG+V": True, "RAG+V+P": False} and linhas["e2"]["regra_p"] == "R1"
    assert not linhas["e2"]["acerto"]["RAG"]
    assert linhas["e3"]["entrega"] == {"RAG": True, "RAG+V": False, "RAG+V+P": False}
    assert linhas["e3"]["motivo_v"] == "sem_ancoragem"
    assert not any(linhas["e4"]["entrega"].values())
    assert all(linhas["e5"]["entrega"].values()) and not any(linhas["e5"]["acerto"].values())
    assert not any(linhas["e6"]["entrega"].values())
    return list(linhas.values())


def test_contas_de_h2():
    linhas = test_juiz_e_configuracoes()
    r = a2.resumo(linhas, b=2000)
    # à mão: RAG entrega e1 (certa), e2, e3, e5 (erradas): risco 3/4. RAG+V: e1, e2, e5: 2/3. RAG+V+P: e1, e5: 1/2.
    assert np.isclose(r["configuracoes"]["RAG"]["risco"][0], 3 / 4)
    assert np.isclose(r["configuracoes"]["RAG+V"]["risco"][0], 2 / 3)
    assert np.isclose(r["configuracoes"]["RAG+V+P"]["risco"][0], 1 / 2)
    assert np.isclose(r["H2"]["delta_risco"], 2 / 3 - 1 / 2)
    assert np.isclose(r["custo_revocacao"]["delta"], 0.0)  # o papel não barrou a certa
    assert r["exploratorio"]["papel_por_regra"] == {"R1": {"barradas": 1, "erradas": 1}}
    assert r["exploratorio"]["erradas_que_passam"] == ["e5"]
    assert r["configuracoes"]["RAG+V+P"]["abstencoes_corretas"] == 1 and r["n_C"] == 2


def test_rodada_retomavel():
    from lastrea.frozen import base

    unidades = base.ler_jsonl(paths.EXPERIMENTO / "dados" / "gold" / "unidades.jsonl")
    indice = base.Indice(unidades, np.zeros((len(unidades), 1), np.float32), embedder=None)
    indice.densa = lambda pergunta, n: []
    from lastrea.serving.search import montar

    rec = montar(indice)["hibrida"]
    chamadas = []

    def falso(sistema, usuario, temperatura, semente):
        chamadas.append(semente)
        conteudo = json.dumps({"status": "RESPONDE", "resposta": "0,20%", "citacao": "T1"})
        return {"message": {"content": conteudo}, "done_reason": "stop"}

    saida = Path(tempfile.mkdtemp()) / "respostas.jsonl"
    qs = [
        {"id": "e1", "estrato": "A", "tipo": "percentual", "pergunta": "Qual a taxa de custódia do Tesouro Direto?"},
        {"id": "e2", "estrato": "C", "tipo": "abstencao", "pergunta": "Qual a alíquota do JCP?"},
    ]
    assert a2.rodar(qs[:1], indice, rec, falso, 0.4, saida, {"teste": True}) == 1
    assert a2.rodar(qs, indice, rec, falso, 0.4, saida, {"teste": True}) == 1  # retoma: só a e2
    linhas = base.ler_jsonl(saida)
    assert linhas[0] == {"meta": {"teste": True}} and [linha["id"] for linha in linhas[1:]] == ["e1", "e2"]
    assert chamadas == [2026, 2026], "uma gulosa (T = 0, semente 2026) por pergunta, sem amostras"
    assert linhas[2]["retomada"] and not linhas[1]["retomada"]
    assert a2.rodar(qs, indice, rec, falso, 0.4, saida, {"teste": True}) == 0 and len(chamadas) == 2


def test_igual_ao_estudo1():
    from lastrea.frozen import base

    d = paths.EXPERIMENTO / "dados"
    perguntas, unidades, vigentes = a2.lab.carregar(d)
    alvo = a2.lab.selecionar(d, perguntas, "teste", vigentes)
    antigo = {linha["id"]: linha for linha in a2.lab.julgar(alvo, vigentes, unidades, 0.4)}
    respostas = {
        q["id"]: {
            "gulosa": base.ler_saida(vigentes[(q["id"], "rag")][-1]),
            "tipo": q["tipo"],
            "contexto": vigentes[(q["id"], "rag")][-1]["contexto"],
        }
        for q in alvo
    }
    novo = {linha["id"]: linha for linha in a2.julgar(alvo, respostas, unidades)}
    for i, linha in novo.items():
        for velho, cfg in (("G0", "RAG"), ("G1", "RAG+V")):
            assert (
                linha["entrega"][cfg] == antigo[i]["entrega"][velho]
                and linha["acerto"][cfg] == antigo[i]["acerto"][velho]
            ), (i, cfg)
    certas = sum(linha["acerto"]["RAG+V"] for linha in novo.values())
    erradas = sum(linha["entrega"]["RAG+V"] and not linha["acerto"]["RAG+V"] for linha in novo.values())
    assert (len(novo), certas, erradas) == (74, 25, 16), "os números oficiais do teste (Tabela 2 do TCC)"


def test_selo():
    pasta = Path(tempfile.mkdtemp())
    a2.PERGUNTAS = pasta / "perguntas.jsonl"
    a2.SELO = pasta / "selo.json"
    a2.PERGUNTAS.write_text('{"id": "e1"}\n', encoding="utf-8")
    a2.SELO.write_text(json.dumps({"sha256": a2.sha256(a2.PERGUNTAS)}), encoding="utf-8")
    assert a2.perguntas_seladas() == [{"id": "e1"}]
    a2.PERGUNTAS.write_text('{"id": "e1"}\n{"id": "e2"}\n', encoding="utf-8")
    try:
        a2.perguntas_seladas()
        raise AssertionError("uma lista diferente da selada tem de ser recusada")
    except SystemExit:
        pass


if __name__ == "__main__":
    antes = impressao_experimento()
    test_congelado()
    test_juiz_e_configuracoes()
    test_contas_de_h2()
    test_rodada_retomavel()
    test_igual_ao_estudo1()
    test_selo()
    assert impressao_experimento() == antes, "o avaliar2 não pode gravar nada em lastrea/frozen_experiment/"
    print("tudo ok")
