"""Figura da curva risco–cobertura para a seção 4 (estática, legível em impressão P&B)."""
import matplotlib

matplotlib.use("Agg")                       # sem janela: gera arquivo
import matplotlib.pyplot as plt
import numpy as np

from selecao import curva_esperada

AZUL, TINTA, TINTA_2, GRADE = "#2a78d6", "#0b0b0b", "#52514e", "#e4e3df"


def _pct(x: float) -> str:
    return f"{x:.0%}".replace(".", ",")


def figura_risco_cobertura(u: np.ndarray, e: np.ndarray, theta: float, caminho: str,
                           rotulo: str = "consistência entre amostras") -> None:
    """Desenha o risco ESPERADO em cada cobertura k/n (a curva cuja média é a AURC).
    Essa curva nunca passa abaixo da ideal. Os marcadores são os limiares atingíveis."""
    cob, ris = curva_esperada(u, e)
    n = len(e)
    eps, n_certos = float(e.mean()), int(n - e.sum())
    k = np.arange(1, n + 1)
    ideal = np.maximum(0, k - n_certos) / k                  # ordenador ideal, ponto a ponto
    fim_bloco = np.searchsorted(np.sort(u), np.unique(u), side="right") - 1   # último k de cada empate

    fig, ax = plt.subplots(figsize=(6.4, 4.0), dpi=200)
    ax.plot(k / n, ideal, color=TINTA_2, lw=1.2, ls=":")
    ax.axhline(eps, color=TINTA_2, lw=1.2, ls="--")
    ax.plot(cob, ris, color=AZUL, lw=2)
    ax.plot(cob[fim_bloco], ris[fim_bloco], "o", ms=4.5, color=AZUL, mec="white", mew=1)
    c_theta, r_theta = float(np.mean(u <= theta)), float(e[u <= theta].mean())
    ax.plot([c_theta], [r_theta], "o", ms=8, color=AZUL, mec="white", mew=2, zorder=3)

    # rótulos diretos no lugar de legenda (texto em tinta, nunca na cor da série)
    rotulo_theta = f"τ = {1 - theta:.2f}".replace(".", ",")      # aceita se consistência >= τ (u <= 1 - τ)
    y_max = max(0.05, float(ris.max()), eps) * 1.15
    perto_da_borda = c_theta > 0.6                                         # texto para dentro do gráfico
    dy = 8 if r_theta < 0.15 * y_max else (-26 if perto_da_borda else -14)  # longe do eixo x e da linha ε
    ax.annotate(f"{rotulo_theta}: cobertura {_pct(c_theta)}, risco {_pct(r_theta)}",
                (c_theta, r_theta), xytext=(-8 if perto_da_borda else 8, dy), textcoords="offset points",
                color=TINTA, fontsize=8, ha="right" if perto_da_borda else "left")
    ax.text(0.02, eps + 0.01, f"aleatório (ε = {_pct(eps)})", color=TINTA_2, fontsize=8, va="bottom")
    j = int(np.searchsorted(k / n, (n_certos + 0.5 * (n - n_certos)) / n))   # meio do trecho subindo
    ax.annotate("ideal", (k[j] / n, ideal[j]), xytext=(6, -10), textcoords="offset points",
                color=TINTA_2, fontsize=8)
    i = n // 2                                                                 # ponto no meio da curva
    ax.annotate(rotulo, (cob[i], ris[i]), xytext=(-8, 10), textcoords="offset points",
                color=TINTA, fontsize=8, ha="right")

    fmt = matplotlib.ticker.FuncFormatter(lambda x, _: _pct(x))
    ax.set_xlabel("Cobertura (fração das respostas validadas que são entregues)", color=TINTA_2)
    ax.set_ylabel("Risco (fração errada entre as entregues)", color=TINTA_2)
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, y_max)
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)
    ax.grid(True, color=GRADE, lw=0.6)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(GRADE)
    ax.tick_params(colors=TINTA_2, labelsize=8)
    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)
