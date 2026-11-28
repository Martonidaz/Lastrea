"""A simulação da fila (TCC 20): quanto cada política de ordem economiza de espera, com os tempos de verdade.

    python academic/tools/queue/simulate.py            (grava simulation.json ao lado; ~10 s)

Não chama o modelo: os tempos de serviço são os medidos nas 106 perguntas do experimento (src/lastrea/lineage/
lineage.json). Na Lastrea com os dois portões (RAG+C+V), uma consulta leva a gulosa e, se a validação aprovar, as
cinco amostras; com a degradação para RAG+V, só a gulosa. A estimativa do custo, a que a fila conhece ANTES de rodar,
é a de src/lastrea/serving/queue.py (pelo tamanho do contexto); o oráculo conhece o tempo verdadeiro (o limite do que
uma estimativa poderia dar).

Um servidor (o Ollama na CPU atende uma consulta por vez), sem preempção. Dois cenários:
  A. a banca pergunta junta: 6 perguntas sorteadas das 106, chegando ao acaso no mesmo minuto (10.000 sorteios);
  B. uma sessão longa: 300 perguntas com chegadas de Poisson, na carga ρ = λ·E[S] de 0,8 e 0,95 (200 sorteios), onde
     aparece a inanição da "mais curta primeiro" sem envelhecimento.
As políticas: a ordem de chegada (FIFO); a mais curta primeiro pela estimativa (SJF); a mesma com envelhecimento
(ALFA = 1, a da Lastrea); e a mais curta primeiro pelo tempo verdadeiro (oráculo). O lastrea/tests/test_queue.py refaz uma
parte e confere com o simulation.json."""

import heapq
import json
import random
import statistics as st
from pathlib import Path

from lastrea import paths
from lastrea.serving import queue as F

SAIDA = Path(__file__).with_name("simulation.json")


def tarefas() -> list[dict]:
    """As 106 perguntas: o tempo verdadeiro (RAG+C+V e RAG+V) e o estimado, em segundos."""
    lin = json.loads((paths.PACOTE / "lineage" / "lineage.json").read_text(encoding="utf-8"))
    saida = []
    for q in lin["perguntas"]:
        rag = [c for c in q["chamadas"] if c["execucao"] == "rag"]
        g = next(c["segundos"] for c in rag if c["amostra"] == -1)
        a = sum(c["segundos"] for c in rag if c["amostra"] >= 0)
        passa = bool(q["decisao"]["entrega"]["G1"])  # a validação aprovou: as amostras rodam
        saida.append(
            {
                "id": q["id"],
                "cv": g + (a if passa else 0.0),
                "v": g,
                "est_cv": F.custo_estimado(q["contexto_caracteres"], True),
                "est_v": F.custo_estimado(q["contexto_caracteres"], False),
            }
        )
    return saida


def servir(chegadas: list[float], s: list[float], est: list[float], politica: str) -> list[float]:
    """As esperas de cada consulta, num servidor sem preempção, na política dada."""
    n, ordem = len(s), sorted(range(len(s)), key=lambda i: chegadas[i])
    espera, t, j, pronto = [0.0] * n, 0.0, 0, []
    while j < n or pronto:
        if not pronto and chegadas[ordem[j]] > t:
            t = chegadas[ordem[j]]
        while j < n and chegadas[ordem[j]] <= t:
            i = ordem[j]
            k = {
                "fifo": chegadas[i],
                "sjf": F.chave(est[i], chegadas[i], 0.0),
                "envelhecimento": F.chave(est[i], chegadas[i], F.ALFA),
                "oraculo": s[i],
            }[politica]
            heapq.heappush(pronto, (k, i))
            j += 1
        _, i = heapq.heappop(pronto)
        espera[i] = t - chegadas[i]
        t += s[i]
    return espera


POLITICAS = ("fifo", "sjf", "envelhecimento", "oraculo")


def resumo(esperas: list[list[float]]) -> dict:
    todas = [e for lote in esperas for e in lote]
    todas.sort()
    return {
        "media_s": round(st.mean(todas), 1),
        "p95_s": round(todas[int(0.95 * (len(todas) - 1))], 1),
        "max_s": round(max(todas), 1),
    }


def cenario_a(T: list[dict], sorteios: int = 10_000, n: int = 6, semente: int = 20261106, chave: str = "cv") -> dict:
    rng = random.Random(semente)
    esperas = {p: [] for p in POLITICAS}
    for _ in range(sorteios):
        lote = [rng.choice(T) for _ in range(n)]
        chegadas = [rng.uniform(0, 60) for _ in range(n)]
        s = [x[chave] for x in lote]
        est = [x["est_" + chave] for x in lote]
        for p in POLITICAS:
            esperas[p].append(servir(chegadas, s, est, p))
    return {p: resumo(e) for p, e in esperas.items()}


def cenario_b(T: list[dict], rho: float, sorteios: int = 200, n: int = 300, semente: int = 20261106) -> dict:
    rng = random.Random(semente)
    media = st.mean(x["cv"] for x in T)
    esperas = {p: [] for p in POLITICAS}
    for _ in range(sorteios):
        lote = [rng.choice(T) for _ in range(n)]
        t, chegadas = 0.0, []
        for _ in range(n):
            t += rng.expovariate(rho / media)
            chegadas.append(t)
        s, est = [x["cv"] for x in lote], [x["est_cv"] for x in lote]
        for p in POLITICAS:
            esperas[p].append(servir(chegadas, s, est, p))
    return {p: resumo(e) for p, e in esperas.items()}


def calcular() -> dict:
    T = tarefas()
    cv = [x["cv"] for x in T]
    return {
        "o_que": __doc__.splitlines()[0],
        "servico": {
            "media_cv_s": round(st.mean(cv), 1),
            "dp_cv_s": round(st.pstdev(cv), 1),
            "coef_variacao": round(st.pstdev(cv) / st.mean(cv), 2),
            "media_v_s": round(st.mean(x["v"] for x in T), 1),
        },
        "A_banca_junta_rag_cv": cenario_a(T),
        "A_banca_junta_degradada_rag_v": cenario_a(T, chave="v"),
        "B_sessao_rho_0.8": cenario_b(T, 0.8),
        "B_sessao_rho_0.95": cenario_b(T, 0.95),
    }


if __name__ == "__main__":
    r = calcular()
    SAIDA.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=1))
