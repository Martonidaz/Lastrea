"""Figura 6 do TCC 17 (Figura 3 no TCC 16; Figura 2 nas versões 14 e 15): curva de risco e cobertura da consistência entre as respostas validadas,
(a) no piloto e (b) no teste. Mesmo cálculo do laboratório (selecao.curva_esperada: risco esperado sob
desempate aleatório), no estilo das figuras do texto: tons de cinza, Times (TeX Gyre Termes),
letra de 12 pt na página: 15,9 cm de largura e 9,4 de altura (TCC 18; 12,8 no TCC 17), inserida sem redução, com um painel embaixo do outro.
Uso: python figure3.py  ->  fig3.png (600 dpi) e fig3.pdf.
Dados: as respostas aprovadas na validação estrutural (RAG+V; G1 no código do experimento), com a consistência s e o acerto pelo juiz
(regra do R$ de 14/10). Piloto: 13/10/2026, τ = 0,6. Teste: 15/10/2026, τ = 0,4, depois da tag
protocolo-congelado (resultados_teste.json)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np

AQUI = Path(__file__).resolve().parent
for f in fm.findSystemFonts():
    if "texgyretermes" in f.lower():
        fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": "TeX Gyre Termes", "mathtext.fontset": "stix"})
TINTA, CINZA, GRADE = "#000000", "#555555", "#d9d9d9"

# pergunta: (consistência s, 1 se a resposta entregue estava errada)
PILOTO = {
    "p001": (1.0, 0),
    "p002": (0.4, 0),
    "p003": (1.0, 1),
    "p006": (1.0, 1),
    "p009": (1.0, 0),
    "p010": (1.0, 1),
    "p014": (1.0, 1),
    "p016": (1.0, 0),
    "p018": (1.0, 1),
    "p019": (0.8, 0),
    "p020": (1.0, 0),
}
TESTE = {
    "p021": (1.0, 0),
    "p023": (1.0, 0),
    "p024": (1.0, 0),
    "p028": (1.0, 0),
    "p029": (0.8, 0),
    "p031": (1.0, 0),
    "p033": (1.0, 0),
    "p037": (1.0, 1),
    "p041": (0.8, 1),
    "p042": (1.0, 0),
    "p043": (1.0, 0),
    "p046": (1.0, 1),
    "p048": (0.8, 0),
    "p050": (0.8, 0),
    "p051": (1.0, 1),
    "p053": (1.0, 1),
    "p056": (1.0, 1),
    "p057": (1.0, 0),
    "p059": (1.0, 1),
    "p060": (1.0, 1),
    "p061": (1.0, 1),
    "p063": (1.0, 0),
    "p066": (0.8, 0),
    "p069": (0.8, 0),
    "p072": (0.6, 1),
    "p073": (1.0, 0),
    "p074": (0.0, 1),
    "p075": (1.0, 1),
    "p078": (1.0, 0),
    "p081": (1.0, 0),
    "p082": (1.0, 0),
    "p084": (0.8, 0),
    "p088": (1.0, 0),
    "p089": (1.0, 0),
    "p095": (0.8, 1),
    "p097": (0.8, 1),
    "p099": (0.8, 0),
    "p103": (1.0, 0),
    "p104": (1.0, 1),
    "p105": (1.0, 1),
    "p106": (1.0, 0),
}
PAINEIS = (("(a) piloto", PILOTO, 0.6), ("(b) teste", TESTE, 0.4))


def curva_esperada(u: np.ndarray, e: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Risco esperado das k respostas de menor incerteza u = 1 - s, k = 1..n; empates pela esperança."""
    _, inverso = np.unique(u, return_inverse=True)
    t_bloco, q_bloco = np.bincount(inverso), np.bincount(inverso, weights=e)
    riscos, k0, erros0 = [], 0, 0.0
    for t, q in zip(t_bloco, q_bloco, strict=True):
        j = np.arange(1, t + 1)
        riscos.append((erros0 + j * q / t) / (k0 + j))
        k0, erros0 = k0 + t, erros0 + q
    return np.arange(1, len(u) + 1) / len(u), np.concatenate(riscos)


def pct(x: float) -> str:
    return f"{x:.0%}".replace(".", ",")


L = 12  # tamanho da letra, em pontos, na página
fig, eixos = plt.subplots(2, 1, figsize=(15.9 / 2.54, 9.4 / 2.54), sharex=True)
for ax, (titulo, dados, tau) in zip(eixos, PAINEIS, strict=True):
    s = np.array([v[0] for v in dados.values()])
    e = np.array([v[1] for v in dados.values()], dtype=float)
    u = 1 - s
    n, n_certas, eps = len(e), int(len(e) - e.sum()), float(e.mean())
    cob, ris = curva_esperada(u, e)
    k = np.arange(1, n + 1)
    ideal = np.maximum(0, k - n_certas) / k
    G = (eps - ris.mean()) / (eps - ideal.mean())
    print(f"{titulo}: n = {n}; erradas = {int(e.sum())} (ε = {eps:.4f}); AURC = {ris.mean():.4f}; G = {G:.4f}")
    ax.plot(k / n, ideal, color=CINZA, lw=1.0, ls=":")
    ax.axhline(eps, color=CINZA, lw=1.0, ls="--")
    ax.plot(cob, ris, color=TINTA, lw=1.6)
    fim_bloco = np.searchsorted(np.sort(u), np.unique(u), side="right") - 1
    ax.plot(cob[fim_bloco], ris[fim_bloco], "o", ms=3.4, color=TINTA, mec="white", mew=0.8, zorder=3)
    c_tau, r_tau = float(np.mean(s >= tau)), float(e[s >= tau].mean())
    ax.plot([c_tau], [r_tau], "o", ms=6, color=TINTA, mec="white", mew=1.3, zorder=4)
    ax.annotate(
        f"τ = {tau:.1f}: cobertura {pct(c_tau)}, risco {pct(r_tau)}".replace(".", ","),
        (c_tau, r_tau),
        xytext=(-4, 14),
        textcoords="offset points",
        ha="right",
        va="bottom",
        fontsize=L,
    )
    ax.text(0.03, eps + 0.012, f"acaso (ε = {pct(eps)})", fontsize=L, color=CINZA, va="bottom")
    j = int(np.searchsorted(k / n, (n_certas + 0.6 * (n - n_certas)) / n))
    ax.annotate("ideal", (k[j] / n, ideal[j]), xytext=(5, -14), textcoords="offset points", fontsize=L, color=CINZA)
    ax.set_title(
        f"{titulo}: {n} respostas, {int(e.sum())} erradas; G = {G:.2f}".replace(".", ",").replace("-", "−"), fontsize=L
    )
    fmt = matplotlib.ticker.FuncFormatter(lambda x, _: pct(x))
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)
    ax.set_xlim(0, 1.03)
    ax.set_ylim(0, 0.82)
    ax.set_ylabel("Risco", fontsize=L)
    ax.tick_params(labelsize=L)
    ax.grid(True, color=GRADE, lw=0.5)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
eixos[1].set_xlabel("Cobertura (fração entregue)", fontsize=L)
fig.tight_layout(pad=0.3, h_pad=1.0)
fig.savefig(AQUI / "fig3.png", dpi=600)
fig.savefig(AQUI / "fig3.pdf")
print("ok")
