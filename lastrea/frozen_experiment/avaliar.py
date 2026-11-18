"""Laboratório: compara as respostas de cada configuração com o gabarito de perguntas conferidas.

Separado do artefato de propósito: a base não lê o gabarito, e este módulo não chama o LLM. Lê a gold
(unidades), a bronze (respostas e buscas gravadas) e o gabarito, e grava tudo em dados/laboratorio/.

  python avaliar.py dividir                       sorteia validação/teste (estratificado por estrato)
  python avaliar.py calibrar                      escolhe τ na VALIDAÇÃO (F1 máximo do artefato, A3)
  python avaliar.py avaliar --conjunto piloto --tau 0.6
  python avaliar.py avaliar --conjunto teste  --tau 0.6    uma vez, no fim, com τ congelado

Gabarito (dados/laboratorio/perguntas.jsonl), uma pergunta por linha:
  {"id": "p001", "estrato": "A", "pergunta": "...", "tipo": "percentual", "resposta": "17,5%",
   "evidencias": ["TD:s15"], "conferida": true}
Estrato A: a base contém a resposta. Estrato C: não contém; o certo é a abstenção.
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from base import DADOS, _g, _num, decidir, ler_jsonl, ler_saida, normalizar, pasta, valores
from selecao import aurc, aurc_aleatorio, aurc_ideal, ganho_normalizado, teste_permutacao

CONFIGS = ("B0", "G0", "G1", "A1", "A3")
DESCRICAO = {"B0": "LLM sem a base (o que ele sabe sozinho)", "G0": "base, resposta única, sem controle",
             "G1": "G0 + validação estrutural", "A1": "G0 + consistência entre amostras",
             "A3": "consistência + validação (artefato)"}
B = 10_000
SEMENTE = 2026
LAB = "laboratorio"


def ler_perguntas(d: Path) -> list[dict]:
    """Só as perguntas conferidas. Um gabarito do estrato A sem valor reconhecível PARA a avaliação."""
    perguntas = [q for q in ler_jsonl(d / LAB / "perguntas.jsonl") if q.get("conferida")]
    for q in perguntas:
        assert q["estrato"] in ("A", "C"), f"{q['id']}: estrato deve ser A ou C"
        if q["estrato"] == "A":
            assert valores(q["resposta"], q["tipo"]), f"{q['id']}: '{q['resposta']}' não é um {q['tipo']} reconhecível"
            assert q.get("evidencias"), f"{q['id']}: estrato A sem unidade de evidência"
    ids = Counter(q["id"] for q in perguntas)
    assert all(n == 1 for n in ids.values()), "ids de pergunta repetidos no gabarito"
    return perguntas


def respostas_vigentes(caminho: Path) -> dict:
    """{(pergunta, execução): {amostra: registro}} com o protocolo e o modelo do registro mais recente e,
    em cada pergunta, só o contexto (mensagem_sha) da resposta gulosa mais recente: se o índice mudou e a
    pergunta foi refeita, valem as respostas sobre o contexto novo."""
    regs = ler_jsonl(caminho)
    if not regs:
        return {}
    ultimo = regs[-1]
    regs = [r for r in regs if r["prompt_sha"] == ultimo["prompt_sha"] and r["modelo"] == ultimo["modelo"]]
    msg_gulosa = {}
    for r in regs:
        if r["amostra"] == -1:
            msg_gulosa[(r["pergunta_id"], r["execucao"])] = r["mensagem_sha"]
    out = defaultdict(dict)
    for r in regs:
        k = (r["pergunta_id"], r["execucao"])
        if msg_gulosa.get(k) == r["mensagem_sha"]:
            out[k][r["amostra"]] = r
    return dict(out)


def valor_julgado(resposta: str, tipo: str) -> str:
    """O valor que o JUIZ compara com o gabarito. É o mesmo da base, com uma tolerância decidida depois do
    piloto (14/10): numa pergunta de valor em R$, um número sem "R$" ("1.000.000,00") conta como reais.
    A base continua exigindo o R$ (a V1 barra essa resposta): o juiz mede se o valor está certo; a V1
    decide se o formato é confiável. A regra vale igual para todas as configurações, B0 inclusive."""
    v = valores(resposta, tipo)
    if v:
        return v[0]
    numero = re.fullmatch(r"\s*(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)\s*", normalizar(resposta))
    return f"brl:{_g(_num(numero.group(1)))}" if tipo == "valor" and numero else "?"


def julgar(perguntas: list[dict], vigentes: dict, unidades: dict, tau: float) -> list[dict]:
    """Uma linha por pergunta: o que cada configuração entregou e se estava certo."""
    linhas = []
    for q in perguntas:
        rag, sem = vigentes.get((q["id"], "rag"), {}), vigentes.get((q["id"], "sem_base"), {})
        if -1 not in rag:
            continue                                            # ainda não respondida
        contexto = [unidades[i] for i in rag[-1]["contexto"] if i in unidades]
        gulosa = ler_saida(rag[-1])
        dec = decidir(gulosa, [ler_saida(r) for a, r in sorted(rag.items()) if a >= 0], q["tipo"], contexto, tau)
        certo = valores(q["resposta"], q["tipo"])[0] if q["estrato"] == "A" else None
        entrega = dict(dec["entrega"])
        saida_b0 = ler_saida(sem[-1]) if -1 in sem else None
        entrega["B0"] = saida_b0 is not None and saida_b0["status"] == "RESPONDE"
        v_b0 = valor_julgado(saida_b0["resposta"], q["tipo"]) if entrega["B0"] else None
        v_g = valor_julgado(gulosa["resposta"], q["tipo"]) if dec["responde"] else None
        acerto = {c: entrega[c] and (v_b0 if c == "B0" else v_g) == certo for c in CONFIGS}
        linhas.append({"id": q["id"], "estrato": q["estrato"], "valor": dec["valor"], "certo": certo,
                       "s": dec["s"], "entropia": dec["entropia"], "motivo": dec["motivo"],
                       "falha_tecnica": ler_saida(rag[-1]) is None, "entrega": entrega, "acerto": acerto,
                       "amostras": sum(1 for a in rag if a >= 0)})
    return linhas


# ----------------------------------------------------------------------------------------
# Métricas. Por pergunta: VP = entregou o valor certo (pelo `valor_julgado`); FP = entregou e errou (inclui
# responder pergunta do estrato C, que não tem resposta na base); FN = pergunta do estrato A sem acerto entregue.
# Precisão = 1 − risco; revocação = acertos / perguntas respondíveis. A unidade reamostrada é a pergunta.
# ----------------------------------------------------------------------------------------

def contagens(linhas: list[dict], config: str) -> np.ndarray:
    return np.array([[int(l["acerto"][config]), int(l["entrega"][config] and not l["acerto"][config]),
                      int(l["estrato"] == "A" and not l["acerto"][config])] for l in linhas], dtype=float)


def prf(c: np.ndarray) -> np.ndarray:
    vp, fp, fn = c[..., 0], c[..., 1], c[..., 2]
    with np.errstate(invalid="ignore", divide="ignore"):
        p, r = vp / (vp + fp), vp / (vp + fn)
        f1 = 2 * p * r / (p + r)
    return np.stack([p, r, f1], axis=-1)


def reamostras(n: int, b: int = B, semente: int = SEMENTE) -> np.ndarray:
    return np.random.default_rng(semente).integers(0, n, size=(b, n))


def percentis(x: np.ndarray, qs: tuple) -> list[float]:
    x = x[~np.isnan(x)]
    return [float(np.percentile(x, q)) for q in qs] if x.size else [float("nan")] * len(qs)


def com_ic(c: np.ndarray, idx: np.ndarray) -> dict:
    ponto, boot = prf(c.sum(axis=0)), prf(c[idx].sum(axis=1))
    return {m: [float(ponto[k]), *percentis(boot[:, k], (2.5, 97.5))] for k, m in enumerate(("P", "R", "F1"))}


def diferenca(c1: np.ndarray, c2: np.ndarray, idx: np.ndarray) -> dict:
    """c1 − c2 pareado (as mesmas perguntas em cada reamostra). p_unilateral = P*(Δ <= 0)."""
    d_ponto = prf(c1.sum(axis=0)) - prf(c2.sum(axis=0))
    d_boot = prf(c1[idx].sum(axis=1)) - prf(c2[idx].sum(axis=1))
    out = {}
    for k, m in enumerate(("P", "R", "F1")):
        col = d_boot[:, k][~np.isnan(d_boot[:, k])]
        lo, hi, p5 = percentis(col, (2.5, 97.5, 5))
        out[m] = {"delta": float(d_ponto[k]), "ic95": [lo, hi], "limite_inf_unilateral_95": p5,
                  "p_unilateral": float(np.mean(col <= 0)) if col.size else float("nan")}
    return out


def sinal_consistencia(linhas: list[dict], b: int = B) -> dict:
    """H2: entre as respostas que passaram na validação (G1 entregou), a consistência separa certas de erradas?
    u = 1 − s (incerteza); e = 1 se errada."""
    cand = [l for l in linhas if l["entrega"]["G1"]]
    if not cand:
        return {"n_respostas": 0}
    u = np.array([1 - l["s"] for l in cand])
    e = np.array([int(not l["acerto"]["G1"]) for l in cand])
    g, p_perm = teste_permutacao(u, e, b=b, semente=SEMENTE)
    rng = np.random.default_rng(SEMENTE)
    gs = np.array([ganho_normalizado(u[ix], e[ix]) for ix in rng.integers(0, len(u), size=(min(b, 5_000), len(u)))])
    gs = gs[~np.isnan(gs)]
    return {"n_respostas": len(cand), "taxa_erro": float(e.mean()), "AURC": aurc(u, e), "AURC_aleatorio": aurc_aleatorio(e),
            "AURC_ideal": aurc_ideal(e), "G": g, "p_permutacao": p_perm,
            "G_ic95": percentis(gs, (2.5, 97.5)), "G_limite_inf_unilateral_95": percentis(gs, (5,))[0],
            "_u": u, "_e": e}


def processadores(vigentes: dict, ids: set) -> dict:
    """Em que processador rodaram as chamadas avaliadas. O protocolo é só CPU; o registro começou em 14/10,
    então as do piloto aparecem como "não registrado" (o `ollama ps` de 13/10 mostrou 100% CPU)."""
    return dict(Counter(r.get("processador") or "não registrado"
                        for (qid, _), regs in vigentes.items() if qid in ids for r in regs.values()))


def recuperacao(buscas: list[dict], perguntas: list[dict], ks=(1, 3, 5, 10)) -> dict:
    """recall@k de cada busca: em que fração das perguntas do estrato A alguma unidade de evidência veio no top-k."""
    ultima = {}
    for r in buscas:
        ultima[r["pergunta_id"]] = r
    alvo = [q for q in perguntas if q["estrato"] == "A" and q["id"] in ultima]
    if not alvo:
        return {"n_perguntas": 0}
    out = {"n_perguntas": len(alvo)}
    for lista in ("bm25", "densa", "hibrida"):
        out[lista] = {f"@{k}": float(np.mean([bool(set(q["evidencias"]) & set(ultima[q["id"]][lista][:k])) for q in alvo]))
                      for k in ks}
    return out


# ----------------------------------------------------------------------------------------
# Divisão, calibração e avaliação
# ----------------------------------------------------------------------------------------

def dividir(perguntas: list[dict], fracao_validacao: float, semente: int, desenvolvimento: frozenset = frozenset()) -> dict:
    """Perguntas já respondidas antes do sorteio (o piloto, que orientou a instrução) vão sempre para a
    validação. As demais são sorteadas por estrato até a validação somar `fracao_validacao` do total.
    O hash da lista de teste é o compromisso: se ela mudar depois, o hash denuncia."""
    rng = np.random.default_rng(semente)
    por_estrato = defaultdict(list)
    for q in sorted(perguntas, key=lambda x: x["id"]):
        if q["id"] not in desenvolvimento:
            por_estrato[q["estrato"]].append(q["id"])
    fixos = sorted(q["id"] for q in perguntas if q["id"] in desenvolvimento)
    if len(fixos) > round(len(perguntas) * fracao_validacao):
        raise SystemExit(f"{len(fixos)} perguntas já foram respondidas, mais do que cabem na validação "
                         f"({round(len(perguntas) * fracao_validacao)}): o `dividir` tem de rodar ANTES do `responder` "
                         "das perguntas novas, senão o teste fica sem perguntas nunca vistas")
    faltam = max(0, round(len(perguntas) * fracao_validacao) - len(fixos))
    restantes = sum(len(v) for v in por_estrato.values())
    validacao, teste = list(fixos), []
    for estrato in sorted(por_estrato):
        ids = por_estrato[estrato]
        ordem = rng.permutation(len(ids))
        n_val = round(len(ids) * faltam / restantes) if restantes else 0
        validacao += sorted(ids[k] for k in ordem[:n_val])
        teste += sorted(ids[k] for k in ordem[n_val:])
    return {"semente": semente, "fracao_validacao": fracao_validacao, "desenvolvimento": fixos,
            "validacao": validacao, "teste": teste, "sha256_teste": hashlib.sha256("\n".join(teste).encode()).hexdigest()}


def carregar(d: Path):
    perguntas = ler_perguntas(d)
    unidades = {u["id"]: u for u in ler_jsonl(d / "gold" / "unidades.jsonl")}
    vigentes = respostas_vigentes(d / "bronze" / "respostas.jsonl")
    return perguntas, unidades, vigentes


def selecionar(d: Path, perguntas: list[dict], conjunto: str, vigentes: dict) -> list[dict]:
    if conjunto == "piloto":
        return [q for q in perguntas if (q["id"], "rag") in vigentes]
    div = json.loads((d / LAB / "divisao.json").read_text(encoding="utf-8"))
    ids = div[conjunto]
    if conjunto == "teste":
        assert hashlib.sha256("\n".join(ids).encode()).hexdigest() == div["sha256_teste"], "a lista de teste mudou depois do sorteio"
    por_id = {q["id"]: q for q in perguntas}
    faltam = [i for i in ids if i not in por_id or (i, "rag") not in vigentes]
    assert not faltam, f"{len(faltam)} perguntas sem gabarito conferido ou sem resposta: {faltam[:5]}..."
    return [por_id[i] for i in ids]


def avaliar(d: Path, conjunto: str, tau: float, figura: bool = True) -> dict:
    perguntas, unidades, vigentes = carregar(d)
    alvo = selecionar(d, perguntas, conjunto, vigentes)
    linhas = julgar(alvo, vigentes, unidades, tau)
    assert linhas, "nada para avaliar: confira perguntas e rode `python base.py responder`"
    idx = reamostras(len(linhas))
    c = {k: contagens(linhas, k) for k in CONFIGS}
    n = len(linhas)
    out = {"conjunto": conjunto, "tau": tau, "n_perguntas": n,
           "estratos": dict(Counter(l["estrato"] for l in linhas)),
           "falhas_tecnicas": sum(l["falha_tecnica"] for l in linhas),
           "configuracoes": {k: {**com_ic(c[k], idx), "entregues": int(c[k][:, :2].sum()),
                                 "cobertura": float(c[k][:, :2].sum() / n),
                                 "respondeu_estrato_C": int(sum(l["entrega"][k] for l in linhas if l["estrato"] == "C"))}
                             for k in CONFIGS},
           "H1_A3_vs_G0": diferenca(c["A3"], c["G0"], idx),                     # confirmatória
           "A3_vs_G1_contribuicao_consistencia": diferenca(c["A3"], c["G1"], idx),
           "A3_vs_A1_contribuicao_validacao": diferenca(c["A3"], c["A1"], idx),
           "G0_vs_B0_valor_da_base": diferenca(c["G0"], c["B0"], idx),
           "barradas_pela_validacao": dict(Counter(l["motivo"] for l in linhas if l["motivo"])),
           "recuperacao": recuperacao(ler_jsonl(d / "bronze" / "buscas.jsonl"), alvo),
           "processadores": processadores(vigentes, {l["id"] for l in linhas})}
    s = sinal_consistencia(linhas)
    u, e = s.pop("_u", None), s.pop("_e", None)
    out["H2_consistencia"] = s
    if figura and u is not None and 0 < e.sum() < len(e):
        from grafico import figura_risco_cobertura
        figura_risco_cobertura(u, e, 1 - tau, str(pasta(d, LAB) / f"risco_cobertura_{conjunto}.png"))
    return out


def calibrar(d: Path) -> dict:
    """τ na VALIDAÇÃO: o que maximiza o F1 do artefato (A3). Empate -> o maior τ (mais conservador).
    Com M amostras só existem M valores úteis (1/M, ..., 1)."""
    perguntas, unidades, vigentes = carregar(d)
    alvo = selecionar(d, perguntas, "validacao", vigentes)
    m = max(len([a for a in vigentes[(q["id"], "rag")] if a >= 0]) for q in alvo)
    tabela = {}
    for k in range(1, m + 1):
        tau = round(k / m, 4)
        tabela[tau] = prf(contagens(julgar(alvo, vigentes, unidades, tau), "A3").sum(axis=0)).tolist()
    melhor = max(tabela, key=lambda t: (np.nan_to_num(tabela[t][2], nan=-1), t))
    return {"tau": melhor, "tabela_validacao_P_R_F1": tabela, "n_perguntas_validacao": len(alvo)}


def fmt(x) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.2f}".replace(".", ",")


def fmt_p(p) -> str:
    return "—" if p is None or np.isnan(p) else "< 0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")


def tabela_md(res: dict) -> str:
    linhas = [f"Conjunto: {res['conjunto']} · {res['n_perguntas']} perguntas {res['estratos']} · τ = {fmt(res['tau'])}"
              f" · falhas técnicas: {res['falhas_tecnicas']}", "",
              *([f"Atenção: só {res['n_perguntas']} pergunta(s); com tão poucas, os números ainda não dizem nada.", ""]
                if res["n_perguntas"] < 10 else []),
              "| Config. | Descrição | Entregues | Cobertura | Risco | Precisão (IC 95%) | Revocação (IC 95%) | Respondeu o que a base não tem (C) |",
              "|---|---|---|---|---|---|---|---|"]
    for k in CONFIGS:
        r = res["configuracoes"][k]
        risco = None if np.isnan(r["P"][0]) else 1 - r["P"][0]
        linhas.append(f"| {k} | {DESCRICAO[k]} | {r['entregues']} | {fmt(r['cobertura'])} | {fmt(risco)} | "
                      f"{fmt(r['P'][0])} ({fmt(r['P'][1])}–{fmt(r['P'][2])}) | {fmt(r['R'][0])} ({fmt(r['R'][1])}–{fmt(r['R'][2])}) | "
                      f"{r['respondeu_estrato_C']} |")
    h1 = res["H1_A3_vs_G0"]["P"]
    decisao = "rejeitada" if (h1["limite_inf_unilateral_95"] or 0) > 0 else "não rejeitada"
    linhas += ["", f"H1 (A3 − G0, precisão = 1 − risco): Δ = {fmt(h1['delta'])}, IC 95% {fmt(h1['ic95'][0])} a "
               f"{fmt(h1['ic95'][1])}, p unilateral (bootstrap) = {fmt_p(h1['p_unilateral'])} → H0 {decisao}"]
    h2 = res["H2_consistencia"]
    if h2.get("n_respostas"):
        linhas.append(f"H2 (consistência): G = {fmt(h2['G'])}, IC 95% {fmt(h2['G_ic95'][0])} a {fmt(h2['G_ic95'][1])}, "
                      f"p (permutação) = {fmt_p(h2['p_permutacao'])}, {h2['n_respostas']} respostas validadas, "
                      f"{fmt(100 * h2['taxa_erro'])}% erradas")
    rec = res["recuperacao"]
    if rec.get("n_perguntas"):
        linhas.append("Recuperação (recall@5): " + " · ".join(f"{k} {fmt(rec[k]['@5'])}" for k in ("bm25", "densa", "hibrida")))
    proc = res.get("processadores", {})
    if proc:
        linhas.append("Processador das chamadas: " + " · ".join(f"{k} {n}" for k, n in sorted(proc.items())))
        if any(k not in ("cpu", "não registrado") for k in proc):
            linhas.append("ATENÇÃO: há chamadas fora da CPU; o protocolo é só CPU (doc 12, nota 1).")
    return "\n".join(linhas)


def main() -> None:
    p = argparse.ArgumentParser(description="Laboratório de avaliação da base de conhecimento")
    p.add_argument("--dados", type=Path, default=DADOS)
    sub = p.add_subparsers(dest="etapa", required=True)
    dv = sub.add_parser("dividir")
    dv.add_argument("--fracao", type=float, default=0.3)
    dv.add_argument("--semente", type=int, default=SEMENTE)
    sub.add_parser("calibrar")
    av = sub.add_parser("avaliar")
    av.add_argument("--conjunto", choices=("piloto", "validacao", "teste"), required=True)
    av.add_argument("--tau", type=float, required=True)
    a = p.parse_args()
    d, lab = a.dados, pasta(a.dados, LAB)
    if a.etapa == "dividir":
        destino = lab / "divisao.json"
        if destino.exists():
            raise SystemExit("divisao.json já existe: a divisão é sorteada UMA vez")
        vistas = frozenset(r["pergunta_id"] for r in ler_jsonl(d / "bronze" / "respostas.jsonl"))
        div = dividir(ler_perguntas(d), a.fracao, a.semente, vistas)
        destino.write_text(json.dumps(div, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"validação: {len(div['validacao'])} ({len(div['desenvolvimento'])} do piloto) · teste: {len(div['teste'])}"
              f" · sha256 {div['sha256_teste'][:12]}…")
    elif a.etapa == "calibrar":
        res = calibrar(d)
        (lab / "tau.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        for t, (pp, rr, ff) in res["tabela_validacao_P_R_F1"].items():
            print(f"τ = {fmt(t)}: P = {fmt(pp)}  R = {fmt(rr)}  F1 = {fmt(ff)}")
        print(f"τ escolhido: {fmt(res['tau'])} (congele antes de olhar o teste)")
    else:
        res = avaliar(d, a.conjunto, a.tau)
        (lab / f"resultados_{a.conjunto}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        md = tabela_md(res)
        (lab / f"resultados_{a.conjunto}.md").write_text(md, encoding="utf-8")
        print(md)


if __name__ == "__main__":
    main()
