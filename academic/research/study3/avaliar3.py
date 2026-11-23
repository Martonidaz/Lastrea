r"""Estudo 3 (academic/research/study3/PROTOCOLO.md, passos 6 e 7): a rodada única e a avaliação.

Em C:\Lastrea\lastrea, com o venv ativo, o Ollama aberto e o selo (study3/selo.json) já no Git:

  python academic\research\study3\avaliar3.py responder    # a rodada ÚNICA: a resposta gulosa de cada pergunta (~1 a 2 h)
  python academic\research\study3\avaliar3.py avaliar      # RAG, RAG+V e RAG+V+P sobre a MESMA gulosa; H3 e H2 por bootstrap

Congelado antes da rodada (o SHA-256 em study3/congelamento.json, conferido pelo tests/test_estudo3.py a cada
verify). Daqui em diante, mudar este arquivo é desvio (seção 9 do protocolo).

O mesmo do estudo 2 (academic/research/study2/avaliar2.py), nos caminhos do repositório achatado:
  - a resposta: serving/answer/respond.py (a busca híbrida, o contexto, a gulosa com T = 0 e semente 2026), com o
    qwen2.5:3b do estudo 1 (a rodada recusa outro modelo: o papel "responder" do painel não vale aqui);
  - os controles: gates/delivery/validation.py (V1 a V3, o base.validar congelado) e value_role.py (R1 a R3);
  - o juiz e a estatística: frozen_experiment/avaliar.py (valor_julgado, contagens, com_ic, diferenca), com
    B = 10.000 e semente 2026.
A diferença: a hipótese primária é a H3, a validação (Δ = risco(RAG) − risco(RAG+V)); a H2 do estudo 2
(Δ = risco(RAG+V) − risco(RAG+V+P)) é a secundária.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
AQUI = Path(os.environ.get("LASTREA_ESTUDO3_PASTA") or Path(__file__).resolve().parent)
sys.dont_write_bytecode = True
sys.path[:0] = [str(RAIZ / "frozen_experiment"), str(RAIZ.parent)]

import avaliar as lab                                            # noqa: E402  (o laboratório congelado do estudo 1)
from lastrea.frozen import base                                  # noqa: E402  (o base.py congelado)
from lastrea.gates.delivery.validation import Validacao          # noqa: E402
from lastrea.gates.delivery.value_role import Papel              # noqa: E402

PERGUNTAS, SELO = AQUI / "perguntas.jsonl", AQUI / "selo.json"
RESPOSTAS, RESULTADOS = AQUI / "respostas.jsonl", AQUI / "resultados.json"
CONFIGS = ("RAG", "RAG+V", "RAG+V+P")
DIFERENCA_MINIMA = 0.05                                          # relevância prática (PROTOCOLO.md, seção 3)
MODELO_DO_ESTUDO1 = "qwen2.5:3b"


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256(arquivo: Path) -> str:
    return hashlib.sha256(arquivo.read_bytes()).hexdigest()


def perguntas_seladas() -> list[dict]:
    """A lista selada; para se o arquivo não for o do selo (o hash entrou no Git antes de qualquer resposta)."""
    selo = json.loads(SELO.read_text(encoding="utf-8"))
    if sha256(PERGUNTAS) != selo["sha256"]:
        raise SystemExit("perguntas.jsonl não é o arquivo selado (SHA-256 diferente do selo.json): nada foi feito")
    return base.ler_jsonl(PERGUNTAS)


# ------------------------------------------------------------------------------------------- a rodada
def rodar(perguntas: list[dict], indice, recuperador, chamar, tau: float, saida: Path, meta: dict, responder=None) -> int:
    """Uma resposta gulosa por pergunta, na ordem selada, sem controles (os três vêm depois, sobre a mesma gulosa).
    Cada resposta é gravada assim que sai; rodando de novo, só as que faltam, e a retomada fica marcada."""
    if responder is None:
        from lastrea.serving.answer.respond import responder
    feitas = {l["id"] for l in base.ler_jsonl(saida) if "id" in l}
    if not feitas:
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_text(json.dumps({"meta": meta}, ensure_ascii=False) + "\n", encoding="utf-8")
    novas = 0
    for q in perguntas:
        if q["id"] in feitas:
            continue
        tipo = q["tipo"] if q["estrato"] == "A" else None
        r = responder(q["pergunta"], indice, recuperador, [], chamar, tau, tipo=tipo)
        linha = {"id": q["id"], "estrato": q["estrato"], "tipo": r.tipo, "gulosa": r.gulosa,
                 "contexto": r.contexto, "busca": r.busca, "segundos": round(r.segundos, 2), "em": agora(),
                 "retomada": bool(feitas)}
        with open(saida, "a", encoding="utf-8") as f:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")
        novas += 1
        print(f"\r{len(feitas) + novas}/{len(perguntas)} respondidas", end="", flush=True)
    print()
    return novas


def responder_todas() -> None:
    from lastrea.configuration import carregar
    from lastrea.layers import ArmazenamentoLocal
    from lastrea.serving import search as registro_buscas
    from lastrea.serving.models import ollama
    perguntas = perguntas_seladas()
    cfg = carregar()                         # o carregar não aplica o papel do painel: o modelo é o do estudo 1
    if cfg.modelo != MODELO_DO_ESTUDO1:
        raise SystemExit(f"a rodada usa o modelo do estudo 1 ({MODELO_DO_ESTUDO1}), e a configuração diz {cfg.modelo}")
    arm = ArmazenamentoLocal(cfg.dados)
    indice = base.Indice(arm.unidades_publicadas(), arm.embeddings(), ollama.montar_embedder(cfg))
    recuperador = registro_buscas.montar(indice)["hibrida"]
    if not base.ler_jsonl(RESPOSTAS):
        base.descarregar(cfg.modelo, cfg.ollama)          # o modelo recém-carregado no início, como no estudo 1
    meta = {"selo": json.loads(SELO.read_text(encoding="utf-8"))["sha256"], "modelo": cfg.modelo,
            "digest": base.digest_modelo(cfg.modelo, cfg.ollama), "tau": cfg.tau, "so_cpu": cfg.so_cpu,
            "avaliar3_sha256": sha256(Path(__file__)), "inicio": agora()}
    inicio = time.perf_counter()
    novas = rodar(perguntas, indice, recuperador, ollama.montar_llm(cfg), cfg.tau, RESPOSTAS, meta)
    print(f"{novas} respostas novas em {(time.perf_counter() - inicio) / 60:.1f} min, em {RESPOSTAS.name}")


# ------------------------------------------------------------------------------------------- avaliar
def julgar(perguntas: list[dict], respostas: dict, unidades: dict) -> list[dict]:
    """Uma linha por pergunta respondida: o que cada configuração entregou e se estava certo (o juiz do estudo 1)."""
    validacao, papel, linhas = Validacao(), Papel(), []
    for q in perguntas:
        r = respostas.get(q["id"])
        if r is None:
            continue
        g, tipo = r["gulosa"], r["tipo"]
        contexto = [unidades[i] for i in r["contexto"] if i in unidades]
        responde = bool(g) and g.get("status") == "RESPONDE"
        ok_v, d_v = validacao.avaliar(g, [], tipo, contexto, 0.0, pergunta=q["pergunta"]) if responde else (False, {})
        ok_p, d_p = papel.avaliar(g, [], tipo, contexto, 0.0, pergunta=q["pergunta"]) if responde and ok_v else (False, {})
        entrega = {"RAG": responde, "RAG+V": responde and ok_v, "RAG+V+P": responde and ok_v and ok_p}
        certo = base.valores(q["resposta"], q["tipo"])[0] if q["estrato"] == "A" else None
        valor = lab.valor_julgado(g["resposta"], q["tipo"] if q["estrato"] == "A" else (tipo or "numero")) \
            if responde else None
        acerto = {c: entrega[c] and certo is not None and valor == certo for c in CONFIGS}
        linhas.append({"id": q["id"], "estrato": q["estrato"], "tipo": q["tipo"], "valor": valor, "certo": certo,
                       "entrega": entrega, "acerto": acerto,
                       "motivo_v": d_v.get("motivo") if responde and not ok_v else None,
                       "regra_p": d_p.get("regra") if responde and ok_v and not ok_p else None,
                       "falha_tecnica": g is None})
    return linhas


def _hipotese(d: dict) -> dict:
    """Uma diferença de precisão (= a de risco, com o sinal certo) e a decisão unilateral de 5%."""
    return {"delta_risco": d["delta"], "ic95": d["ic95"], "limite_inf_unilateral_95": d["limite_inf_unilateral_95"],
            "p_unilateral": d["p_unilateral"], "rejeita_H0": d["limite_inf_unilateral_95"] > 0,
            "relevancia_pratica": {"diferenca_minima": DIFERENCA_MINIMA, "estimativa_supera": d["delta"] >= DIFERENCA_MINIMA,
                                   "limite_inferior_supera": d["limite_inf_unilateral_95"] >= DIFERENCA_MINIMA}}


def resumo(linhas: list[dict], b: int = lab.B) -> dict:
    idx = lab.reamostras(len(linhas), b)
    c = {cfg: lab.contagens(linhas, cfg) for cfg in CONFIGS}
    configs = {}
    for cfg in CONFIGS:
        e = [l["entrega"][cfg] for l in linhas]
        a = [l["acerto"][cfg] for l in linhas]
        ic = lab.com_ic(c[cfg], idx)
        configs[cfg] = {"entregues_certas": sum(a), "entregues_erradas": sum(x and not y for x, y in zip(e, a)),
                        "abstencoes_corretas": sum(not x and l["estrato"] == "C" for x, l in zip(e, linhas)),
                        "abstencoes_indevidas": sum(not x and l["estrato"] == "A" for x, l in zip(e, linhas)),
                        "precisao": ic["P"], "risco": [1 - ic["P"][0], 1 - ic["P"][2], 1 - ic["P"][1]],
                        "revocacao": ic["R"], "F1": ic["F1"]}
    h3 = lab.diferenca(c["RAG+V"], c["RAG"], idx)             # P(V) − P(RAG) = risco(RAG) − risco(V)
    h2 = lab.diferenca(c["RAG+V+P"], c["RAG+V"], idx)         # P(V+P) − P(V) = risco(V) − risco(V+P)
    barradas_p = [l for l in linhas if l["regra_p"]]
    por_estrato = {}
    for estrato in ("A", "C"):
        sub = [l for l in linhas if l["estrato"] == estrato]
        por_estrato[estrato] = {cfg: {"entregues": sum(l["entrega"][cfg] for l in sub),
                                      "erradas": sum(l["entrega"][cfg] and not l["acerto"][cfg] for l in sub)}
                                for cfg in CONFIGS} | {"n": len(sub)}
    return {
        "n": len(linhas), "n_A": sum(l["estrato"] == "A" for l in linhas), "n_C": sum(l["estrato"] == "C" for l in linhas),
        "falhas_tecnicas": sum(l["falha_tecnica"] for l in linhas), "B": b, "semente": lab.SEMENTE,
        "configuracoes": configs,
        "H3": _hipotese(h3["P"]), "custo_revocacao_H3": {"delta": h3["R"]["delta"], "ic95": h3["R"]["ic95"]},
        "H2": _hipotese(h2["P"]), "custo_revocacao_H2": {"delta": h2["R"]["delta"], "ic95": h2["R"]["ic95"]},
        "exploratorio": {
            "papel_por_regra": {r: {"barradas": n, "erradas": sum(1 for l in barradas_p if l["regra_p"] == r
                                                                   and not (l["certo"] is not None and l["valor"] == l["certo"]))}
                                for r, n in sorted(Counter(l["regra_p"] for l in barradas_p).items())},
            "validacao_por_regra": dict(sorted(Counter(l["motivo_v"] for l in linhas if l["motivo_v"]).items())),
            "por_grupo": por_estrato,
            "erradas_que_passam": [l["id"] for l in linhas if l["entrega"]["RAG+V+P"] and not l["acerto"]["RAG+V+P"]],
        },
    }


def avaliar_todas() -> None:
    perguntas = perguntas_seladas()
    linhas_r = base.ler_jsonl(RESPOSTAS)
    respostas = {l["id"]: l for l in linhas_r if "id" in l}
    faltam = [q["id"] for q in perguntas if q["id"] not in respostas]
    if faltam:
        raise SystemExit(f"faltam {len(faltam)} respostas (rode o responder até o fim): {faltam[:5]}...")
    unidades = {u["id"]: u for u in base.ler_jsonl(RAIZ / "frozen_experiment" / "dados" / "gold" / "unidades.jsonl")}
    linhas = julgar(perguntas, respostas, unidades)
    res = {"meta": next((l["meta"] for l in linhas_r if "meta" in l), {}), "avaliado_em": agora(),
           "retomadas": sum(1 for l in linhas_r if l.get("retomada")), **resumo(linhas)}
    RESULTADOS.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (AQUI / "linhas.jsonl").write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in linhas), encoding="utf-8")
    print(f"{res['n']} perguntas ({res['n_A']} com resposta na base, {res['n_C']} sem)")
    for cfg, v in res["configuracoes"].items():
        print(f"  {cfg:8} certas {v['entregues_certas']:3}  erradas {v['entregues_erradas']:3}  "
              f"risco {v['risco'][0]:.3f} ({v['risco'][1]:.3f} a {v['risco'][2]:.3f})  revocação {v['revocacao'][0]:.3f}")
    for nome in ("H3", "H2"):
        h = res[nome]
        print(f"{nome}: Δ risco = {h['delta_risco']:.3f} (IC 95%: {h['ic95'][0]:.3f} a {h['ic95'][1]:.3f}; "
              f"p unilateral = {h['p_unilateral']:.3f}) -> {'rejeita' if h['rejeita_H0'] else 'não rejeita'} H0")
    print(f"gravado em {RESULTADOS.name} e linhas.jsonl")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("etapa", choices=("responder", "avaliar"))
    a = p.parse_args()
    responder_todas() if a.etapa == "responder" else avaliar_todas()


if __name__ == "__main__":
    main()
