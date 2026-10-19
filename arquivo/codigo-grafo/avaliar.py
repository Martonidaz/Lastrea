"""Laboratório de avaliação: compara as arestas de cada configuração com o gabarito humano.

Separado do artefato de propósito: o pipeline não lê o gabarito, e este módulo não chama o LLM.
Lê a silver (artigos) e a bronze (respostas do LLM), recalcula as candidatas com a mesma função
da silver e grava tudo o que produz em dados/laboratorio/. Nunca lê nem escreve a gold.

  python avaliar.py dividir                      sorteia validação/teste (estratificado por norma)
  python avaliar.py calibrar                     escolhe τ na VALIDAÇÃO (F1 máximo do artefato)
  python avaliar.py avaliar --conjunto piloto --tau 0.6   tudo que já foi anotado e extraído
  python avaliar.py avaliar --conjunto teste  --tau 0.6   uma vez, no fim, com τ congelado
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from pipeline import DADOS, artigo_de, candidatos, configuracoes, extracoes_vigentes, ler_jsonl, norma_de, pasta
from selecao import aurc, aurc_aleatorio, aurc_ideal, ganho_normalizado, teste_permutacao

CONFIGS = ("REGEX", "G0", "G1", "A0", "A1", "A2", "A3")
DESCRICAO = {"REGEX": "regras (expressões regulares)", "G0": "LLM, extração única, sem CQ",
             "G1": "LLM, extração única + validação", "A0": "LLM, união das M amostras, sem CQ",
             "A1": "M amostras + consistência", "A2": "M amostras + validação",
             "A3": "M amostras + consistência + validação (artefato)"}
B = 10_000                    # reamostras bootstrap e permutações
SEMENTE = 2026
LAB = "laboratorio"           # dados/laboratorio/: gabarito, regex, divisão, τ, resultados, figura


# ----------------------------------------------------------------------------------------
# Gabarito: só entram as linhas '==' (artigo conferido). Erro de digitação PARA a avaliação.
# ----------------------------------------------------------------------------------------

def ler_gabarito(caminho: Path, normas: dict[str, str]) -> dict[str, set]:
    """gabarito.txt -> {id_artigo: {(norma, artigo)}}. `normas`: id_artigo -> norma do artigo."""
    gab, atual = {}, None
    for n_linha, linha in enumerate(caminho.read_text(encoding="utf-8-sig").splitlines(), 1):
        if linha.startswith("### "):
            atual = linha[4:].strip()
        elif linha.startswith("== ") and atual:
            if atual not in normas:
                raise SystemExit(f"gabarito, linha {n_linha}: {atual} não está na silver")
            itens = set()
            for bruto in linha[3:].split("|"):
                bruto = bruto.strip()
                if bruto in ("", "-"):
                    continue
                if ":" not in bruto:
                    raise SystemExit(f"gabarito, linha {n_linha}: '{bruto}' sem ':' (use NORMA:ARTIGO)")
                n, a = bruto.split(":", 1)
                norma, artigo = norma_de(n, normas[atual]), artigo_de(a)
                if norma is None or artigo is None:
                    raise SystemExit(f"gabarito, linha {n_linha}: não entendi '{bruto}'")
                itens.add((norma, artigo))
            gab[atual] = itens
    return gab


# ----------------------------------------------------------------------------------------
# Divisão validação/teste: por ARTIGO, estratificada por norma, semente registrada.
# O hash da lista de teste é o compromisso: se ela mudar depois, o hash denuncia.
# ----------------------------------------------------------------------------------------

def dividir(artigos: list[dict], fracao_validacao: float, semente: int,
            desenvolvimento: frozenset = frozenset()) -> dict:
    """Artigos de desenvolvimento (os que o modelo já leu antes do sorteio: o piloto, que orientou a versão
    da instrução) vão sempre para a validação. No teste só entram artigos que nenhuma decisão de projeto viu.
    Os demais são sorteados por norma até a validação somar `fracao_validacao` do total."""
    rng = np.random.default_rng(semente)
    por_norma = defaultdict(list)
    for a in sorted(artigos, key=lambda x: x["id"]):                 # ordem fixa antes de sortear
        if a["id"] not in desenvolvimento:
            por_norma[a["norma"]].append(a["id"])
    fixos = sorted(a["id"] for a in artigos if a["id"] in desenvolvimento)
    faltam = max(0, round(len(artigos) * fracao_validacao) - len(fixos))
    restantes = sum(len(ids) for ids in por_norma.values())
    validacao, teste = list(fixos), []
    for norma in sorted(por_norma):
        ids = por_norma[norma]
        ordem = rng.permutation(len(ids))
        n_val = round(len(ids) * faltam / restantes) if restantes else 0
        validacao += sorted(ids[k] for k in ordem[:n_val])
        teste += sorted(ids[k] for k in ordem[n_val:])
    return {"semente": semente, "fracao_validacao": fracao_validacao, "desenvolvimento": fixos,
            "validacao": validacao, "teste": teste,
            "sha256_teste": hashlib.sha256("\n".join(teste).encode()).hexdigest()}


# ----------------------------------------------------------------------------------------
# Métricas: precisão, revocação, F1 (micro, somando sobre os artigos) com IC por bootstrap.
# A unidade reamostrada é o ARTIGO, não a aresta: arestas do mesmo artigo não são independentes.
# ----------------------------------------------------------------------------------------

def contagens(pred: dict, gab: dict, ids: list[str]) -> np.ndarray:
    """Matriz n_artigos x 3 com (VP, FP, FN) de cada artigo."""
    return np.array([[len(pred.get(i, set()) & gab[i]), len(pred.get(i, set()) - gab[i]),
                      len(gab[i] - pred.get(i, set()))] for i in ids], dtype=float)


def prf(c: np.ndarray) -> np.ndarray:
    """c: (..., 3) somado sobre artigos -> (..., 3) com precisão, revocação, F1 (nan se 0/0)."""
    vp, fp, fn = c[..., 0], c[..., 1], c[..., 2]
    with np.errstate(invalid="ignore", divide="ignore"):
        p, r = vp / (vp + fp), vp / (vp + fn)
        f1 = 2 * p * r / (p + r)
    return np.stack([p, r, f1], axis=-1)


def reamostras(n: int, b: int = B, semente: int = SEMENTE) -> np.ndarray:
    """Índices b x n: cada linha é um conjunto de artigos sorteado com reposição."""
    return np.random.default_rng(semente).integers(0, n, size=(b, n))


def percentis(x: np.ndarray, qs: tuple) -> list[float]:
    """Percentis ignorando NaN. Se a métrica for indefinida em todas as reamostras (0/0: nenhuma aresta
    publicada, ou nenhuma no gabarito), devolve NaN em vez de quebrar."""
    x = x[~np.isnan(x)]
    return [float(np.percentile(x, q)) for q in qs] if x.size else [float("nan")] * len(qs)


def com_ic(c: np.ndarray, idx: np.ndarray) -> dict:
    """Ponto + IC 95% percentil para P, R e F1."""
    ponto = prf(c.sum(axis=0))
    boot = prf(c[idx].sum(axis=1))                                    # b x 3
    return {m: [float(ponto[k]), *percentis(boot[:, k], (2.5, 97.5))] for k, m in enumerate(("P", "R", "F1"))}


def diferenca(c1: np.ndarray, c2: np.ndarray, idx: np.ndarray) -> dict:
    """c1 - c2, pareado (mesmos artigos em cada reamostra). p_unilateral = P*(Δ <= 0)."""
    d_ponto = prf(c1.sum(axis=0)) - prf(c2.sum(axis=0))
    d_boot = prf(c1[idx].sum(axis=1)) - prf(c2[idx].sum(axis=1))
    out = {}
    for k, m in enumerate(("P", "R", "F1")):
        col = d_boot[:, k][~np.isnan(d_boot[:, k])]
        lo, hi, p5 = percentis(col, (2.5, 97.5, 5))
        out[m] = {"delta": float(d_ponto[k]), "ic95": [lo, hi], "limite_inf_unilateral_95": p5,
                  "p_unilateral": float(np.mean(col <= 0)) if col.size else float("nan")}
    return out


# ----------------------------------------------------------------------------------------
# Consistência como sinal de alucinação: curva risco-cobertura sobre as arestas candidatas.
# u = 1 - freq/M (incerteza); e = 1 se a aresta NÃO está no gabarito (alucinação).
# ----------------------------------------------------------------------------------------

def sinal_consistencia(linhas: list[dict], gab: dict, ids: list[str], so_validas: bool,
                       b: int = B) -> dict:
    ids_set = set(ids)
    cand = [l for l in linhas if l["fonte"] in ids_set and l["freq"] > 0 and (l["motivo"] is None or not so_validas)]
    if not cand:
        return {"n_candidatas": 0}
    u = np.array([1 - l["freq"] / l["m"] for l in cand])
    e = np.array([int((l["norma"], l["artigo"]) not in gab[l["fonte"]]) for l in cand])
    g, p_perm = teste_permutacao(u, e, b=b, semente=SEMENTE)
    # IC de G reamostrando ARTIGOS (cada reamostra leva todas as arestas do artigo sorteado)
    por_artigo = defaultdict(list)
    for k, l in enumerate(cand):
        por_artigo[l["fonte"]].append(k)
    grupos = list(por_artigo.values())
    rng = np.random.default_rng(SEMENTE)
    gs = []
    for _ in range(min(b, 5_000)):
        ix = np.concatenate([grupos[j] for j in rng.integers(0, len(grupos), len(grupos))])
        gs.append(ganho_normalizado(u[ix], e[ix]))
    gs = np.array(gs)[~np.isnan(gs)]
    return {"n_candidatas": len(cand), "taxa_alucinacao": float(e.mean()), "AURC": aurc(u, e),
            "AURC_aleatorio": aurc_aleatorio(e), "AURC_ideal": aurc_ideal(e), "G": g,
            "G_ic95": [float(np.percentile(gs, 2.5)), float(np.percentile(gs, 97.5))] if len(gs) else None,
            "G_limite_inf_unilateral_95": float(np.percentile(gs, 5)) if len(gs) else None,
            "p_permutacao": p_perm, "_u": u, "_e": e}


def taxonomia(linhas: list[dict], gab: dict, ids: list[str], aceitas: dict) -> dict:
    """Para onde foram as alucinações: barradas por qual regra, ou o que escapou do CQ."""
    ids_set, barradas, escaparam = set(ids), Counter(), Counter()
    for l in linhas:
        if l["fonte"] not in ids_set or l["freq"] == 0:
            continue
        k = (l["norma"], l["artigo"])
        if k in gab[l["fonte"]]:
            continue                                                  # aresta correta
        if k not in aceitas.get(l["fonte"], set()):
            barradas[l["motivo"] or "baixa_consistencia"] += 1
        else:                                                         # alucinação publicada
            mesma_norma = {a for n, a in gab[l["fonte"]] if n == l["norma"]}
            mesmo_artigo = {n for n, a in gab[l["fonte"]] if a == l["artigo"]}
            if mesmo_artigo:
                escaparam["norma_trocada"] += 1
            elif any(a.split("-")[0].isdigit() and l["artigo"].split("-")[0].isdigit()
                     and abs(int(a.split("-")[0]) - int(l["artigo"].split("-")[0])) == 1 for a in mesma_norma):
                escaparam["artigo_vizinho"] += 1
            else:
                escaparam["remissao_inventada"] += 1
    return {"barradas_pelo_cq": dict(barradas), "publicadas_mesmo_erradas": dict(escaparam)}


def concordancia(gab_a: dict, gab_b: dict) -> dict:
    """Entre dois anotadores, nos artigos que ambos conferiram: F1 de B contra A (simétrico)."""
    comuns = sorted(set(gab_a) & set(gab_b))
    c = contagens(gab_b, gab_a, comuns).sum(axis=0)
    return {"artigos": len(comuns), "F1_entre_anotadores": float(prf(c)[2]) if comuns else None}


# ----------------------------------------------------------------------------------------
# Execução
# ----------------------------------------------------------------------------------------

def carregar(d: Path):
    """Artigos (silver), gabarito e regras (laboratório) e candidatas recalculadas a partir das
    respostas brutas do LLM (bronze), com a mesma função que monta a silver: não há como avaliar
    uma silver desatualizada."""
    artigos = ler_jsonl(d / "silver" / "dispositivos.jsonl")
    normas = {a["id"]: a["norma"] for a in artigos}
    gab = ler_gabarito(d / LAB / "gabarito.txt", normas)
    extracoes = extracoes_vigentes(d / "bronze" / "extracoes.jsonl", artigos)   # protocolo e textos vigentes
    linhas, falhas = candidatos(artigos, extracoes)
    extraidos = {r["id"] for r in extracoes}
    regex = {r["id"]: {tuple(x) for x in r["remissoes"]} for r in ler_jsonl(d / LAB / "regex.jsonl")}
    return artigos, gab, linhas, falhas, extraidos, regex


def avaliar(d: Path, conjunto: str, tau: float, figura: bool = True) -> dict:
    artigos, gab, linhas, falhas, extraidos, regex = carregar(d)
    if conjunto == "piloto":
        ids = sorted(set(gab) & extraidos)
    else:
        div = json.loads((d / LAB / "divisao.json").read_text(encoding="utf-8"))
        ids = div[conjunto]
        if conjunto == "teste":
            assert hashlib.sha256("\n".join(ids).encode()).hexdigest() == div["sha256_teste"], \
                "a lista de teste mudou depois do sorteio"
        faltam = [i for i in ids if i not in gab or i not in extraidos]
        assert not faltam, f"{len(faltam)} artigos sem gabarito '==' ou sem extração: {faltam[:5]}..."
    assert ids, "nada para avaliar: anote ('==') e extraia pelo menos um artigo"
    preds = {"REGEX": regex, **configuracoes(linhas, tau)}
    idx = reamostras(len(ids))
    c = {k: contagens(preds[k], gab, ids) for k in CONFIGS}
    out = {"conjunto": conjunto, "tau": tau, "n_artigos": len(ids),
           "n_arestas_gabarito": int(sum(len(gab[i]) for i in ids)), "falhas_tecnicas": falhas,
           "configuracoes": {k: {**com_ic(c[k], idx), "arestas": int(c[k][:, :2].sum())} for k in CONFIGS},
           # H1 (confirmatória): o CQ aumenta a precisão em relação ao LLM sem CQ
           "H1_A3_vs_G0": diferenca(c["A3"], c["G0"], idx),
           # exploratórias: de onde vem o ganho (ablação) e comparação com as regras
           "A3_vs_A2_contribuicao_consistencia": diferenca(c["A3"], c["A2"], idx),
           "A3_vs_A1_contribuicao_validacao": diferenca(c["A3"], c["A1"], idx),
           "A3_vs_REGEX": diferenca(c["A3"], c["REGEX"], idx),
           "taxonomia": taxonomia(linhas, gab, ids, preds["A3"])}
    # H2 (secundária, só se H1 for rejeitada): a consistência discrimina aresta certa de alucinada
    for nome, so_validas in (("H2_consistencia_todas", False), ("H2_consistencia_pos_validacao", True)):
        s = sinal_consistencia(linhas, gab, ids, so_validas)
        u, e = s.pop("_u", None), s.pop("_e", None)
        out[nome] = s
        if figura and nome == "H2_consistencia_todas" and u is not None and 0 < e.sum() < len(e):
            from grafico import figura_risco_cobertura
            figura_risco_cobertura(u, e, 1 - tau, str(pasta(d, LAB) / f"risco_cobertura_{conjunto}.png"))
    return out


def calibrar(d: Path) -> dict:
    """τ na VALIDAÇÃO: o que maximiza o F1 do artefato (A3). Empate -> o maior τ (mais conservador).
    Só existem M+1 valores possíveis (0, 1/M, ..., 1), então basta testar todos."""
    artigos, gab, linhas, _, extraidos, _ = carregar(d)
    ids = json.loads((d / LAB / "divisao.json").read_text(encoding="utf-8"))["validacao"]
    faltam = [i for i in ids if i not in gab or i not in extraidos]
    assert not faltam, f"validação incompleta: {faltam[:5]}..."
    m = max(l["m"] for l in linhas if l["fonte"] in set(ids))
    tabela = {}
    for k in range(1, m + 1):
        tau = round(k / m, 4)
        tabela[tau] = prf(contagens(configuracoes(linhas, tau)["A3"], gab, ids).sum(axis=0)).tolist()
    melhor = max(tabela, key=lambda t: (np.nan_to_num(tabela[t][2], nan=-1), t))
    return {"tau": melhor, "tabela_validacao_P_R_F1": tabela, "n_artigos_validacao": len(ids)}


def fmt(x: float) -> str:
    return "—" if x is None or np.isnan(x) else f"{x:.2f}".replace(".", ",")


def fmt_p(p: float) -> str:
    return "—" if p is None or np.isnan(p) else "< 0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")


def tabela_md(res: dict) -> str:
    """Tabela pronta para o capítulo de resultados (vírgula decimal)."""
    linhas = [f"Conjunto: {res['conjunto']} · {res['n_artigos']} artigos · "
              f"{res['n_arestas_gabarito']} arestas no gabarito · τ = {fmt(res['tau'])}", "",
              *([f"Atenção: só {res['n_artigos']} artigo(s) com gabarito '=='; com tão poucos, os números ainda "
                 "não dizem nada.", ""] if res["n_artigos"] < 10 else []),
              "| Config. | Descrição | Arestas | Precisão (IC 95%) | Revocação (IC 95%) | F1 (IC 95%) |",
              "|---|---|---|---|---|---|"]
    for k in CONFIGS:
        r = res["configuracoes"][k]
        cel = [f"{fmt(r[m][0])} ({fmt(r[m][1])}–{fmt(r[m][2])})" for m in ("P", "R", "F1")]
        linhas.append(f"| {k} | {DESCRICAO[k]} | {r['arestas']} | " + " | ".join(cel) + " |")
    h1 = res["H1_A3_vs_G0"]["P"]
    decisao = "rejeitada" if h1["limite_inf_unilateral_95"] > 0 else "não rejeitada"
    linhas += ["", f"H1 (A3 − G0, precisão): Δ = {fmt(h1['delta'])}, IC 95% {fmt(h1['ic95'][0])} a "
               f"{fmt(h1['ic95'][1])}, p unilateral (bootstrap) = {fmt_p(h1['p_unilateral'])} · "
               f"percentil 5 = {fmt(h1['limite_inf_unilateral_95'])} → H0 {decisao}"]
    h2 = res["H2_consistencia_todas"]
    if h2.get("n_candidatas"):
        linhas.append(f"H2 (consistência): G = {fmt(h2['G'])}, IC 95% {fmt(h2['G_ic95'][0])} a "
                      f"{fmt(h2['G_ic95'][1])}, p (permutação) = {fmt_p(h2['p_permutacao'])}, "
                      f"{h2['n_candidatas']} candidatas, {fmt(100 * h2['taxa_alucinacao'])}% alucinadas · "
                      f"percentil 5 = {fmt(h2['G_limite_inf_unilateral_95'])} → H0′ "
                      + ("rejeitada" if (h2["G_limite_inf_unilateral_95"] or 0) > 0 and decisao == "rejeitada"
                         else "não rejeitada" if decisao == "rejeitada" else "não testada (H0 não foi rejeitada)"))
    return "\n".join(linhas)


def main() -> None:
    p = argparse.ArgumentParser(description="Laboratório de avaliação do TCC")
    p.add_argument("--dados", type=Path, default=DADOS)
    sub = p.add_subparsers(dest="etapa", required=True)
    dv = sub.add_parser("dividir")
    dv.add_argument("--fracao", type=float, default=0.3)
    dv.add_argument("--semente", type=int, default=SEMENTE)
    sub.add_parser("calibrar")
    av = sub.add_parser("avaliar")
    av.add_argument("--conjunto", choices=("piloto", "validacao", "teste"), required=True)
    av.add_argument("--tau", type=float, required=True)
    ct = sub.add_parser("concordancia")
    ct.add_argument("segundo_gabarito", type=Path)
    a = p.parse_args()
    d = a.dados
    lab = pasta(d, LAB)

    if a.etapa == "dividir":
        destino = lab / "divisao.json"
        if destino.exists():
            raise SystemExit("divisao.json já existe: a divisão é sorteada UMA vez (apague só se nada foi rodado)")
        vistos = frozenset(r["id"] for r in ler_jsonl(d / "bronze" / "extracoes.jsonl"))   # o piloto
        div = dividir(ler_jsonl(d / "silver" / "dispositivos.jsonl"), a.fracao, a.semente, vistos)
        destino.write_text(json.dumps(div, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"validação: {len(div['validacao'])} artigos ({len(div['desenvolvimento'])} do piloto) · "
              f"teste: {len(div['teste'])} · sha256 {div['sha256_teste'][:12]}…")
    elif a.etapa == "calibrar":
        res = calibrar(d)
        (lab / "tau.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        for t, (pp, rr, ff) in res["tabela_validacao_P_R_F1"].items():
            print(f"τ = {fmt(t)}: P = {fmt(pp)}  R = {fmt(rr)}  F1 = {fmt(ff)}")
        print(f"τ escolhido: {fmt(res['tau'])} (gravado em {lab / 'tau.json'} — congele antes de olhar o teste)")
    elif a.etapa == "avaliar":
        res = avaliar(d, a.conjunto, a.tau)
        (lab / f"resultados_{a.conjunto}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        md = tabela_md(res)
        (lab / f"resultados_{a.conjunto}.md").write_text(md, encoding="utf-8")
        print(md)
    elif a.etapa == "concordancia":
        normas = {x["id"]: x["norma"] for x in ler_jsonl(d / "silver" / "dispositivos.jsonl")}
        print(concordancia(ler_gabarito(lab / "gabarito.txt", normas), ler_gabarito(a.segundo_gabarito, normas)))


if __name__ == "__main__":
    main()
