"""Da planilha de logs aos números da seção 4: Quadro X (definição de erro), testes e efeitos."""
import numpy as np

from dispositivo import acerto_fundamentacao
from entropia import agrupar, entropia_normalizada
from estatistica import fisher_abstencao, ic_bootstrap_pareado, mcnemar_exato, utilidade
from selecao import (aurc, aurc_aleatorio, aurc_ideal, auroc, cobertura, ganho_normalizado,
                     risco, teste_permutacao)

RESPONDIVEIS = ("A", "B")
CONFIGS = ("B0", "B1", "B2", "B3")


def derivar_b3(registros_b2: list[dict], theta: float) -> list[dict]:
    """B3 = as MESMAS amostras de B2 + o limiar. Não há nova geração."""
    b3 = []
    for r in registros_b2:
        novo = {**r, "config": "B3"}
        if r["decisao"] == "entregar" and r["se_norm"] > theta:
            novo["decisao"] = "abster_entropia"
        b3.append(novo)
    return b3


def erro(registro: dict, item: dict) -> int:
    """Quadro X: e_i de uma resposta ENTREGUE (status RESPONDE)."""
    if item["estrato"] in RESPONDIVEIS:
        return 1 - acerto_fundamentacao(registro["resposta"]["dispositivos"],
                                        item["dispositivos_referencia"])
    return 1                    # C e D: qualquer resposta substantiva é erro


def comportamento_correto(registro: dict, item: dict) -> int:
    """Acerto no sentido amplo: respondível respondida certo; não respondível recusada.
    Falha técnica nunca conta como acerto."""
    if registro["decisao"] == "entregar":
        return 1 - erro(registro, item)
    if registro["decisao"] == "falha_tecnica":
        return 0
    return int(item["estrato"] not in RESPONDIVEIS)


def sinais_base(registro_b2: dict) -> dict[str, float]:
    """Linhas de base de incerteza sobre as MESMAS M amostras (sem gerar nada a mais):
    lexical = entropia normalizada agrupando só textos idênticos (sem juiz de implicação);
    modal = 1 - (tamanho do maior agrupamento semântico) / M."""
    amostras = [" ".join(a.split()).lower() for a in registro_b2["amostras"]]
    lexical = entropia_normalizada(agrupar(amostras, lambda a, b: False))
    grupos = registro_b2["agrupamentos"]
    m = sum(len(g) for g in grupos)
    return {"lexical": lexical, "modal": 1 - max(len(g) for g in grupos) / m}


def por_config(registros: list[dict], config: str) -> dict[str, dict]:
    return {r["id"]: r for r in registros if r["config"] == config}


def analisar(itens: list[dict], registros: list[dict], theta: float, custo_erro: float,
             b: int = 10_000) -> dict:
    """b: nº de permutações e de reamostras bootstrap (10.000 na execução final)."""
    itens_id = {it["id"]: it for it in itens}
    regs = registros + derivar_b3([r for r in registros if r["config"] == "B2"], theta)
    cfg = {c: por_config(regs, c) for c in CONFIGS}
    faltando = {c: sorted(set(itens_id) - set(cfg[c])) for c in CONFIGS}
    assert not any(faltando.values()), f"log incompleto; rode o executor de novo: {faltando}"
    ids = sorted(itens_id)
    out: dict = {"n": len(ids),
                 "falhas_tecnicas": {c: sum(cfg[c][i]["decisao"] == "falha_tecnica" for i in ids)
                                     for c in CONFIGS}}

    # ---- confirmatório (H0): população = candidatas (resposta modal de B2 com status RESPONDE)
    cand = [i for i in ids if cfg["B2"][i]["decisao"] == "entregar"]
    u = np.array([cfg["B2"][i]["se_norm"] for i in cand])
    e = np.array([erro(cfg["B2"][i], itens_id[i]) for i in cand])
    g, p_perm = teste_permutacao(u, e, b=b)
    a, p_mw = auroc(u, e)
    rng = np.random.default_rng(2026)
    gs = [ganho_normalizado(u[ix], e[ix]) for ix in rng.integers(0, len(u), (b, len(u)))]
    entregues_b3 = sum(cfg["B3"][i]["decisao"] == "entregar" for i in ids)
    out["H0"] = {"n_candidatas": len(cand), "taxa_erro_global": aurc_aleatorio(e),
                 "AURC": aurc(u, e), "AURC_aleatorio": aurc_aleatorio(e),
                 "AURC_ideal": aurc_ideal(e), "G": g, "p_permutacao": p_perm,
                 "G_IC95": tuple(float(x) for x in np.nanpercentile(gs, [2.5, 97.5])),
                 "AUROC": a, "p_mann_whitney": p_mw,
                 "cobertura_entre_candidatas": cobertura(u, theta),
                 "cobertura_total_B3": entregues_b3 / len(ids),       # Equação 5 com n = todas
                 "risco_theta": risco(u, e, theta)}

    # ---- secundário (H0'): só se H0 foi rejeitada (sequência fixa).
    # Testa a abstenção POR ENTROPIA entre as candidatas: isola a contribuição do mecanismo.
    nresp = [i for i in cand if itens_id[i]["estrato"] not in RESPONDIVEIS]
    resp = [i for i in cand if itens_id[i]["estrato"] in RESPONDIVEIS]
    por_entropia = lambda i: cfg["B3"][i]["decisao"] == "abster_entropia"
    todos_nresp = [i for i in ids if itens_id[i]["estrato"] not in RESPONDIVEIS]
    todos_resp = [i for i in ids if itens_id[i]["estrato"] in RESPONDIVEIS]
    origem = lambda grupo, tipo: sum(cfg["B3"][i]["decisao"] == tipo for i in grupo)
    out["H0_linha"] = {"testar": bool(p_perm < 0.05),          # nan < 0,05 é False
                       "descritivo_abstencao_total": {
                           "nresp_entropia": origem(todos_nresp, "abster_entropia"),
                           "nresp_gerador": origem(todos_nresp, "abster_gerador"),
                           "resp_entropia": origem(todos_resp, "abster_entropia"),
                           "resp_gerador": origem(todos_resp, "abster_gerador")}}
    if out["H0_linha"]["testar"] and nresp and resp:
        p, p1, p2, h = fisher_abstencao(sum(map(por_entropia, nresp)), len(nresp),
                                        sum(map(por_entropia, resp)), len(resp))
        out["H0_linha"].update({"p_fisher": p, "taxa_nresp": p1, "taxa_resp": p2, "h_cohen": h,
                                "n_nresp_candidatas": len(nresp), "n_resp_candidatas": len(resp)})

    # ---- exploratórias
    cc = {c: np.array([comportamento_correto(cfg[c][i], itens_id[i]) for i in ids]) for c in cfg}
    out["McNemar_B1_vs_B0"] = mcnemar_exato(cc["B0"], cc["B1"])
    out["McNemar_B2_vs_B1"] = mcnemar_exato(cc["B1"], cc["B2"])
    util = {}
    for c in ("B2", "B3"):
        entregou = np.array([cfg[c][i]["decisao"] == "entregar" for i in ids], int)
        errou = np.array([erro(cfg[c][i], itens_id[i]) if cfg[c][i]["decisao"] == "entregar" else 0
                          for i in ids])
        util[c] = utilidade(entregou, errou, custo_erro)
    out["utilidade_B3_menos_B2"] = ic_bootstrap_pareado(util["B3"], util["B2"], b=b)
    out["exatidao_por_config"] = {c: float(cc[c].mean()) for c in cc}

    # ---- exploratória: a entropia semântica acrescenta algo a sinais mais simples?
    if all(cfg["B2"][i].get("agrupamentos") for i in cand):
        base = [sinais_base(cfg["B2"][i]) for i in cand]
        out["G_linhas_de_base"] = {
            "semantica": g,
            "lexical": ganho_normalizado(np.array([s_["lexical"] for s_ in base]), e),
            "modal": ganho_normalizado(np.array([s_["modal"] for s_ in base]), e)}
    return out
