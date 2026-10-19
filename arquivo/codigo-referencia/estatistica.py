"""Testes, tamanhos de efeito e dimensionamento amostral do desenho experimental."""
import math

import numpy as np
from scipy import stats

from selecao import teste_permutacao


def mcnemar_exato(certo_a: np.ndarray, certo_b: np.ndarray) -> tuple[int, int, float]:
    """H1: B acerta mais que A (pareado, binário). Só os pares discordantes informam."""
    b = int(np.sum((certo_a == 1) & (certo_b == 0)))   # A acerta, B erra
    c = int(np.sum((certo_a == 0) & (certo_b == 1)))   # A erra, B acerta
    p = stats.binomtest(c, b + c, 0.5, alternative="greater").pvalue if b + c else 1.0
    return b, c, float(p)


def utilidade(entregou: np.ndarray, errou: np.ndarray, custo_erro: float) -> np.ndarray:
    """+1 resposta entregue correta; 0 abstenção; -custo_erro resposta entregue errada."""
    return np.where(entregou == 0, 0.0, np.where(errou == 1, -custo_erro, 1.0))


def wilcoxon_com_efeito(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Wilcoxon pareado unilateral (H1: x > y) e correlação rank-biserial pareada."""
    d = x - y
    d = d[d != 0]                        # diferenças nulas não informam o sentido
    if len(d) == 0:
        return 1.0, 0.0
    p = stats.wilcoxon(d, alternative="greater").pvalue
    postos = stats.rankdata(np.abs(d))
    t_mais, t_menos = postos[d > 0].sum(), postos[d < 0].sum()
    return float(p), float((t_mais - t_menos) / (t_mais + t_menos))


def ic_bootstrap_pareado(x: np.ndarray, y: np.ndarray, b: int = 10_000,
                         semente: int = 2026) -> tuple[float, float, float]:
    """Diferença de médias (x - y) e IC 95% percentil, reamostrando CONSULTAS inteiras."""
    rng = np.random.default_rng(semente)
    n = len(x)
    idx = rng.integers(0, n, size=(b, n))
    difs = x[idx].mean(axis=1) - y[idx].mean(axis=1)
    return float(np.mean(x - y)), float(np.percentile(difs, 2.5)), float(np.percentile(difs, 97.5))


def n_pareado(s_d: float, delta: float, alfa: float = 0.05, poder: float = 0.80,
              unilateral: bool = True, are: float | None = 0.864) -> int:
    """Equação 9 corrigida. Unilateral usa z_(1-α), não z_(1-α/2).
    `are`: eficiência relativa assintótica mínima do Wilcoxon frente ao t (0,864)."""
    z_a = stats.norm.ppf(1 - alfa) if unilateral else stats.norm.ppf(1 - alfa / 2)
    z_b = stats.norm.ppf(poder)
    n = ((z_a + z_b) * s_d / delta) ** 2
    if are:
        n /= are
    return math.ceil(n)


def poder_por_simulacao(u_piloto: np.ndarray, e_piloto: np.ndarray, n: int,
                        alfa: float = 0.05, reps: int = 500, b: int = 500,
                        semente: int = 2026) -> float:
    """Fração de reamostras de tamanho n (n = CANDIDATAS) do piloto em que o teste
    confirmatório (permutação sobre G) rejeita H0. b = 500 permutações por réplica basta
    para estimar o poder; no teste final use 10.000."""
    rng = np.random.default_rng(semente)
    rejeicoes = 0
    for _ in range(reps):
        idx = rng.integers(0, len(u_piloto), size=n)
        u, e = u_piloto[idx], e_piloto[idx]
        if e.sum() in (0, n):
            continue
        _, p = teste_permutacao(u, e, b=b, semente=int(rng.integers(2**31)))
        rejeicoes += p < alfa
    return rejeicoes / reps


def fisher_abstencao(abst_nresp: int, n_nresp: int, abst_resp: int, n_resp: int):
    """H1': a taxa de abstenção é MAIOR nas não respondíveis. Fisher exato unilateral + h de Cohen."""
    tabela = [[abst_nresp, n_nresp - abst_nresp], [abst_resp, n_resp - abst_resp]]
    p = stats.fisher_exact(tabela, alternative="greater").pvalue
    p1, p2 = abst_nresp / n_nresp, abst_resp / n_resp
    h = 2 * math.asin(math.sqrt(p1)) - 2 * math.asin(math.sqrt(p2))
    return float(p), p1, p2, h


def kappa_cohen(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    """Concordância observada p_o e κ = (p_o - p_e) / (1 - p_e)."""
    categorias = np.union1d(a, b)
    p_o = float(np.mean(a == b))
    p_e = float(sum(np.mean(a == k) * np.mean(b == k) for k in categorias))
    return p_o, (p_o - p_e) / (1 - p_e) if p_e < 1 else float("nan")
