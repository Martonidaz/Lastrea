"""Predição seletiva: cobertura, risco, AURC, ganho normalizado e teste de permutação."""
import numpy as np
from scipy import stats


def cobertura(u: np.ndarray, theta: float) -> float:
    """Equação 5: c(θ) = (1/n) Σ 1[u_i <= θ]."""
    return float(np.mean(u <= theta))


def risco(u: np.ndarray, e: np.ndarray, theta: float) -> float:
    """Equação 6: r(θ) = Σ e_i 1[u_i <= θ] / Σ 1[u_i <= θ]. Sem entregas -> nan."""
    aceitas = u <= theta
    if aceitas.sum() == 0:
        return float("nan")
    return float(e[aceitas].sum() / aceitas.sum())


def curva_esperada(u: np.ndarray, e: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Risco esperado r_k das k consultas de menor incerteza, para k = 1..n.

    Empates em u são tratados pela ESPERANÇA sob desempate aleatório: dentro de um bloco
    de t itens empatados com q erros, os j primeiros carregam, em média, j*q/t erros.
    Devolve (cobertura k/n, risco r_k). Essa curva nunca fica abaixo da ideal.
    """
    n = len(u)
    _, inverso = np.unique(u, return_inverse=True)   # blocos de empate, em ordem crescente
    t_bloco = np.bincount(inverso)                    # tamanho de cada bloco
    q_bloco = np.bincount(inverso, weights=e)         # erros em cada bloco
    riscos, k0, erros0 = [], 0, 0.0
    for t, q in zip(t_bloco, q_bloco):
        j = np.arange(1, t + 1)
        riscos.append((erros0 + j * q / t) / (k0 + j))
        k0, erros0 = k0 + t, erros0 + q
    return np.arange(1, n + 1) / n, np.concatenate(riscos)


def aurc(u: np.ndarray, e: np.ndarray) -> float:
    """AURC = (1/n) Σ_k r_k: a média da curva esperada."""
    return float(np.mean(curva_esperada(u, e)[1]))


def aurc_aleatorio(e: np.ndarray) -> float:
    """Ordenação aleatória: risco esperado constante = taxa de erro global ε."""
    return float(np.mean(e))


def aurc_ideal(e: np.ndarray) -> float:
    """Ordenador ideal: todos os acertos primeiro. Versão exata para n finito."""
    n = len(e)
    n_certos = int(n - e.sum())
    k = np.arange(n_certos + 1, n + 1)
    return float(np.sum((k - n_certos) / k) / n)


def ganho_normalizado(u: np.ndarray, e: np.ndarray) -> float:
    """G = (AURC_aleatório - AURC) / (AURC_aleatório - AURC_ideal). 0 = acaso, 1 = ideal."""
    a_rand, a_ideal = aurc_aleatorio(e), aurc_ideal(e)
    if a_rand == a_ideal:   # nenhum erro, ou só erros: não há o que discriminar
        return float("nan")
    return float((a_rand - aurc(u, e)) / (a_rand - a_ideal))


def teste_permutacao(u: np.ndarray, e: np.ndarray, b: int = 10_000,
                     semente: int = 2026) -> tuple[float, float]:
    """H0: u não carrega informação sobre e. Unilateral (H1: G > 0). Devolve (G_obs, p)."""
    rng = np.random.default_rng(semente)
    g_obs = ganho_normalizado(u, e)
    if np.isnan(g_obs):          # nenhum erro ou só erros: G indefinido, não há o que testar
        return g_obs, float("nan")
    g_perm = np.array([ganho_normalizado(u, rng.permutation(e)) for _ in range(b)])
    p = (1 + np.sum(g_perm >= g_obs)) / (b + 1)
    return g_obs, float(p)


def auroc(u: np.ndarray, e: np.ndarray) -> tuple[float, float]:
    """P(u_errado > u_certo) + 0,5·P(empate), e o p-valor unilateral de Mann-Whitney."""
    res = stats.mannwhitneyu(u[e == 1], u[e == 0], alternative="greater")
    return float(res.statistic / ((e == 1).sum() * (e == 0).sum())), float(res.pvalue)


def calibrar_limiar(u: np.ndarray, e: np.ndarray, risco_max: float,
                    confianca: float = 0.95) -> float:
    """θ por sequência fixa: percorre os valores observados de u em ordem crescente e PARA na
    primeira falha. Cada θ só é testado se todos os menores passaram, o que mantém a confiança
    declarada para o θ escolhido. Usar SOMENTE no subconjunto de validação."""
    melhor = -np.inf  # nenhum θ serve -> abstém em tudo
    for theta in np.unique(u):
        aceitas = u <= theta
        k, n = int(e[aceitas].sum()), int(aceitas.sum())
        limite_sup = 1.0 if k == n else stats.beta.ppf(confianca, k + 1, n - k)
        if limite_sup > risco_max:
            break
        melhor = theta
    return float(melhor)
