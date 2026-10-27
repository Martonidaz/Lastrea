r"""Estudo 2 (experimento2/PROTOCOLO.md, passos 6 a 8): a rodada única e a avaliação.

Na raiz do repositório, com o Ollama aberto e o selo (experimento2/selo.json) já no Git:

  python experimento2\avaliar2.py responder      # a rodada ÚNICA: só a resposta gulosa de cada pergunta (~1 a 2 h)
  python experimento2\avaliar2.py avaliar        # RAG, RAG+V e RAG+V+P sobre a MESMA gulosa; H2 por bootstrap

Congelado antes da rodada: o SHA-256 deste arquivo está em experimento2/congelamento_avaliar2.json, conferido
pelo testes/test_avaliar2.py a cada verificar.py. Daqui em diante, mudar este arquivo é desvio (seção 9).

O que é reaproveitado, sem copiar (o mesmo código que produziu o estudo 1):
  - a resposta: sistema/resposta/responder.py (a busca híbrida, o contexto, a gulosa com T = 0 e semente 2026);
  - os controles: sistema/controles/validacao.py (V1 a V3, o base.validar congelado) e papel.py (R1 a R3);
  - o juiz e a estatística: experimento/avaliar.py (valor_julgado, contagens, prf, reamostras, com_ic,
    diferenca), com B = 10.000 e semente 2026.
Tudo o que este arquivo grava fica em experimento2/.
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

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.dont_write_bytecode = True                         # nada de __pycache__ dentro da pasta congelada
os.environ.setdefault("LASTREA_CODIGO", str(RAIZ / "experimento"))
os.environ.setdefault("LASTREA_DADOS", str(RAIZ / "experimento" / "dados"))
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "experimento"))

from sistema.congelado import base                      # noqa: E402  (o base.py congelado)
from sistema.controles.papel import Papel               # noqa: E402
from sistema.controles.validacao import Validacao       # noqa: E402
from sistema.resposta.responder import responder        # noqa: E402
import avaliar as lab                                   # noqa: E402  (o laboratório congelado do estudo 1)

PERGUNTAS, SELO = AQUI / "perguntas.jsonl", AQUI / "selo.json"
RESPOSTAS, RESULTADOS = AQUI / "respostas.jsonl", AQUI / "resultados.json"
CONFIGS = ("RAG", "RAG+V", "RAG+V+P")
DIFERENCA_MINIMA = 0.05                                 # relevância prática (PROTOCOLO.md, seção 3)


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


# ------------------------------------------------------------------------------------------- passo 7: a rodada
def rodar(perguntas: list[dict], indice, recuperador, chamar, tau: float, saida: Path, meta: dict) -> int:
    """Uma resposta gulosa por pergunta, na ordem selada, sem controles (os três são aplicados depois, sobre a
    mesma gulosa). Cada resposta é gravada assim que sai; rodando de novo, só as que faltam são feitas, e a
    retomada fica marcada na linha (o protocolo pede a sequência sem interrupção: uma retomada é relatada)."""
    feitas = {l["id"] for l in base.ler_jsonl(saida) if "id" in l}
    if not feitas:
        saida.write_text(json.dumps({"meta": meta}, ensure_ascii=False) + "\n", encoding="utf-8")
    novas = 0
    for q in perguntas:
        if q["id"] in feitas:
            continue
        tipo = q["tipo"] if q["estrato"] == "A" else None      # sem resposta na base: o tipo sai da pergunta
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
    from sistema import busca as registro_buscas
    from sistema.camadas import ArmazenamentoLocal
    from sistema.configuracao import carregar
    from sistema.modelos import ollama
    perguntas = perguntas_seladas()
    cfg = carregar()
    arm = ArmazenamentoLocal(cfg.dados)
    indice = base.Indice(arm.unidades_publicadas(), arm.embeddings(), ollama.montar_embedder(cfg))
    recuperador = registro_buscas.montar(indice)["hibrida"]
    if not base.ler_jsonl(RESPOSTAS):
        base.descarregar(cfg.modelo, cfg.ollama)          # o modelo recém-carregado no início, como no estudo 1
    meta = {"selo": json.loads(SELO.read_text(encoding="utf-8"))["sha256"], "modelo": cfg.modelo,
            "digest": base.digest_modelo(cfg.modelo, cfg.ollama), "tau": cfg.tau, "so_cpu": cfg.so_cpu,
            "avaliar2_sha256": sha256(Path(__file__)), "inicio": agora()}
    inicio = time.perf_counter()
    novas = rodar(perguntas, indice, recuperador, ollama.montar_llm(cfg), cfg.tau, RESPOSTAS, meta)
    print(f"{novas} respostas novas em {(time.perf_counter() - inicio) / 60:.1f} min, em {RESPOSTAS.name}")


# ------------------------------------------------------------------------------------------ passo 8: avaliar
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
    h2 = lab.diferenca(c["RAG+V+P"], c["RAG+V"], idx)          # P(V+P) − P(V) = risco(V) − risco(V+P)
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
        "H2": {"delta_risco": h2["P"]["delta"], "ic95": h2["P"]["ic95"],
               "limite_inf_unilateral_95": h2["P"]["limite_inf_unilateral_95"], "p_unilateral": h2["P"]["p_unilateral"],
               "rejeita_H0": h2["P"]["limite_inf_unilateral_95"] > 0,
               "relevancia_pratica": {"diferenca_minima": DIFERENCA_MINIMA,
                                      "estimativa_supera": h2["P"]["delta"] >= DIFERENCA_MINIMA,
                                      "limite_inferior_supera": h2["P"]["limite_inf_unilateral_95"] >= DIFERENCA_MINIMA}},
        "custo_revocacao": {"delta": h2["R"]["delta"], "ic95": h2["R"]["ic95"]},
        "exploratorio": {
            "RAG+V_contra_RAG": lab.diferenca(c["RAG+V"], c["RAG"], idx)["P"],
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
    unidades = {u["id"]: u for u in base.ler_jsonl(Path(os.environ["LASTREA_DADOS"]) / "gold" / "unidades.jsonl")}
    linhas = julgar(perguntas, respostas, unidades)
    res = {"meta": next((l["meta"] for l in linhas_r if "meta" in l), {}), "avaliado_em": agora(),
           "retomadas": sum(1 for l in linhas_r if l.get("retomada")), **resumo(linhas)}
    RESULTADOS.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (AQUI / "linhas.jsonl").write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in linhas), encoding="utf-8")
    h = res["H2"]
    print(f"{res['n']} perguntas ({res['n_A']} com resposta na base, {res['n_C']} sem)")
    for cfg, v in res["configuracoes"].items():
        print(f"  {cfg:8} certas {v['entregues_certas']:3}  erradas {v['entregues_erradas']:3}  "
              f"risco {v['risco'][0]:.3f} ({v['risco'][1]:.3f} a {v['risco'][2]:.3f})  "
              f"revocação {v['revocacao'][0]:.3f}")
    print(f"H2: Δ risco = {h['delta_risco']:.3f} (IC 95%: {h['ic95'][0]:.3f} a {h['ic95'][1]:.3f}; "
          f"p unilateral = {h['p_unilateral']:.3f}) -> {'rejeita' if h['rejeita_H0'] else 'não rejeita'} H0")
    print(f"gravado em {RESULTADOS.name} e linhas.jsonl")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("etapa", choices=("responder", "avaliar"))
    a = p.parse_args()
    responder_todas() if a.etapa == "responder" else avaliar_todas()


if __name__ == "__main__":
    main()
