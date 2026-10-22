"""Figura 1 do TCC (desde a versão 14): a base de conhecimento em cinco camadas (Landing, Bronze, Silver, Gold, Serving),
o LLM local com o controle de qualidade da resposta e o laboratório de avaliação. Tons de cinza (imprime bem em P&B), texto com desenho de Times
(TeX Gyre Termes; símbolos em STIX), 15,8 cm de largura.
Uso: python figura1.py  ->  fig1.png (600 dpi) e fig1.pdf (vetorial, para reedição).
Ao final, confere se algum texto saiu da caixa a que pertence."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

AQUI = Path(__file__).resolve().parent
for f in fm.findSystemFonts():
    if "texgyretermes" in f.lower():
        fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": "TeX Gyre Termes", "mathtext.fontset": "stix"})

L, A = 15.8, 9.35                     # largura e altura em cm
TINTA, CINZA, BORDA = "#000000", "#4d4d4d", "#262626"
FUNDO_ART, FUNDO_QUAR = "#f2f2f2", "#d9d9d9"
TAM_TIT, TAM_TXT, TAM_ROT = 8.2, 7.4, 6.9

fig = plt.figure(figsize=(L / 2.54, A / 2.54))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, L)
ax.set_ylim(0, A)
ax.set_aspect("equal")
ax.axis("off")
CAIXAS = []                            # (caixa, título, [textos]) para a conferência de transbordo
ROTULOS = []                           # rótulos soltos, para conferir sobreposição


def faixa(x, y, w, h, tracejada=False, fundo="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.18",
                                fc=fundo, ec=CINZA, lw=0.8, ls=(0, (4, 2.5)) if tracejada else "-"))


def rotulo_faixa(x, y, texto, ha="left", va="top"):
    ROTULOS.append(ax.text(x, y, texto, ha=ha, va=va, fontsize=TAM_ROT, fontweight="bold", color=CINZA,
                           linespacing=1.25))


def caixa(x, y, w, h, titulo, linhas, fundo="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12",
                                fc=fundo, ec=BORDA, lw=0.9))
    t1 = ax.text(x + w / 2, y + h - 0.17, titulo, ha="center", va="top", fontsize=TAM_TIT,
                 fontweight="bold", color=TINTA)
    t2 = ax.text(x + w / 2, y + h - 0.62, "\n".join(linhas), ha="center", va="top", fontsize=TAM_TXT,
                 color=TINTA, linespacing=1.18)
    c = {"x": x, "y": y, "w": w, "h": h, "cx": x + w / 2, "cy": y + h / 2}
    CAIXAS.append((c, titulo, [t1, t2]))
    return c


def seta(pontos, rotulo=None, pos_rot=None, tracejada=False, ha="center", fundo_rot=FUNDO_ART):
    """Polilinha com ponta de seta no último segmento."""
    estilo = dict(color=TINTA, lw=0.9, ls=(0, (3, 2)) if tracejada else "-")
    for (x1, y1), (x2, y2) in zip(pontos[:-2], pontos[1:-1]):
        ax.plot([x1, x2], [y1, y2], solid_capstyle="butt", **estilo)
    (x1, y1), (x2, y2) = pontos[-2], pontos[-1]
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>,head_length=4.2,head_width=2.4",
                                 mutation_scale=1, shrinkA=0, shrinkB=0, **estilo))
    if rotulo:
        ROTULOS.append(ax.text(*pos_rot, rotulo, fontsize=TAM_ROT, ha=ha, va="center", color=TINTA,
                               style="italic", linespacing=1.15, bbox=dict(fc=fundo_rot, ec="none", pad=0.6)))


# ------------------------------------------------------------------ faixas
faixa(0.08, 2.95, L - 0.16, 6.32, fundo=FUNDO_ART)
rotulo_faixa(0.3, 9.16, "ARTEFATO: BASE DE CONHECIMENTO EM CINCO CAMADAS, EXECUTADA LOCALMENTE (SÓ CPU)")
faixa(0.08, 0.08, L - 0.16, 2.62, tracejada=True)
rotulo_faixa(14.35, 1.95, "LABORATÓRIO\nDE AVALIAÇÃO", ha="center", va="center")
ROTULOS.append(ax.text(14.35, 0.95, "separado do\nartefato, que só\nrecebe o limiar " + r"$\tau$", ha="center",
                       va="center", fontsize=TAM_ROT, color=CINZA, style="italic", linespacing=1.2))

# ------------------------------------------------------------------ as cinco camadas
y1, h1, w1 = 4.7, 2.0, 2.7
landing = caixa(0.35, y1, w1, h1, "Landing", ["4 fontes públicas", "(Receita, FGC,", "Tesouro Direto, B3)",
                                            "como foram salvas"])
bronze = caixa(3.45, y1, w1, h1, "Bronze", ["manifesto (URL,", "vigência, SHA-256),", "texto bruto e registro",
                                          "de buscas e respostas"])
silver = caixa(6.55, y1, w1, h1, "Silver", ["112 unidades num", "esquema único; tabela", "vira “rótulo: valor”;",
                                          "revogação marcada"])
gold = caixa(9.65, y1, w1, h1, "Gold", ["110 publicadas;", "reconciliação;", "índice BM25 e", "vetores (bge-m3)"])
serving = caixa(12.75, y1, w1, h1, "Serving", ["pergunta → busca", "híbrida (RRF,", r"$k = 60$) + vizinhas,",
                                             "até 6.000 caracteres"])
ym = y1 + h1 / 2
for a, b in ((landing, bronze), (bronze, silver), (silver, gold), (gold, serving)):
    seta([(a["x"] + a["w"], ym), (b["x"], ym)])

# ------------------------------------------------------------------ resposta: LLM e controle de qualidade
y2, h2 = 7.25, 1.6
cq = caixa(0.35, y2, 7.2, h2, "Controle de qualidade da resposta",
           [r"consistência (C): $s(x) \geq \tau$ nas $M$ amostras",
            "validação (V): V1 formato · V2 citação existe · V3 ancoragem",
            "→ entrega com a citação, ou “não encontrei”"])
llm = caixa(7.95, y2, 7.5, h2, "LLM local: qwen2.5:3b, 4 bits, Ollama",
            ["lê a pergunta e os trechos T1, T2…; devolve JSON",
             "{status, resposta, citação}: 1 gulosa ($T = 0$)", r"e $M = 5$ amostras ($T = 0{,}7$)"])
seta([(14.1, y1 + h1), (14.1, y2)], "trechos", (14.0, (y1 + h1 + y2) / 2), ha="right")
seta([(llm["x"], llm["cy"]), (cq["x"] + cq["w"], cq["cy"])])
seta([(8.5, y2), (8.5, 6.975), (4.8, 6.975), (4.8, y1 + h1)], "respostas brutas", (6.65, 6.975))

# ------------------------------------------------------------------ quarentena
quar = caixa(10.45, 3.07, 1.9, 1.3, "Quarentena", ["2 unidades:", "revogada, curta"], fundo=FUNDO_QUAR)
seta([(11.4, y1), (11.4, quar["y"] + quar["h"])], "reprovadas", (11.5, (y1 + quar["y"] + quar["h"]) / 2),
     ha="left")

# ------------------------------------------------------------------ laboratório
y3, h3 = 0.38, 1.6
conf = caixa(0.35, y3, 2.7, h3, "Conferência dupla", ["humana e automática,", "nos originais", "(82 de 82 iguais)"])
gab = caixa(3.45, y3, 2.7, h3, "Gabarito", ["106 perguntas:", "78 com resposta (A),", "28 sem (C)"])
aval = caixa(6.55, y3, 2.7, h3, "Avaliação", ["5 configurações:", "risco, revocação,", r"$G$, $bootstrap$"])
cal = caixa(9.65, y3, 2.7, h3, "Calibração de " + r"$\tau$", ["só na validação;", "congelado antes", "do teste"])
ymeio = y3 + h3 / 2
seta([(1.7, y1), (1.7, y3 + h3)], "originais", (1.8, 3.75), ha="left", fundo_rot=FUNDO_ART)
seta([(conf["x"] + conf["w"], ymeio), (gab["x"], ymeio)])
seta([(gab["x"] + gab["w"], ymeio), (aval["x"], ymeio)])
seta([(5.8, y1), (5.8, 2.33), (7.9, 2.33), (7.9, y3 + h3)], "buscas e respostas", (5.7, 3.75), ha="right",
     fundo_rot=FUNDO_ART)
seta([(aval["x"] + aval["w"], ymeio), (cal["x"], ymeio)])
seta([(cal["x"] + cal["w"], ymeio), (13.1, ymeio), (13.1, y1)], r"$\tau$ congelado", (13.2, 3.75), ha="left",
     tracejada=True)

# ------------------------------------------------------------------ conferências
fig.canvas.draw()
inv = ax.transData.inverted()
problemas = []
for c, titulo, textos in CAIXAS:
    for t in textos:
        (x0, y0), (x1_, y1_) = inv.transform(t.get_window_extent())
        if x0 < c["x"] + 0.05 or x1_ > c["x"] + c["w"] - 0.05 or y0 < c["y"] + 0.04:
            problemas.append(f"{titulo}: texto fora da caixa ({x0:.2f}–{x1_:.2f} × {y0:.2f}; "
                             f"caixa {c['x']:.2f}–{c['x'] + c['w']:.2f} × {c['y']:.2f})")
for t in ROTULOS:                                       # rótulo solto não pode invadir caixa
    (x0, y0), (x1_, y1_) = inv.transform(t.get_window_extent())
    for c, titulo, _ in CAIXAS:
        if x0 < c["x"] + c["w"] and x1_ > c["x"] and y0 < c["y"] + c["h"] and y1_ > c["y"]:
            problemas.append(f"rótulo '{t.get_text()[:20]}' invade a caixa {titulo}")
    if x0 < 0.08 or x1_ > L - 0.08:
        problemas.append(f"rótulo '{t.get_text()[:20]}' sai da figura")
print("\n".join(problemas) or "nenhum texto fora do lugar")

fig.savefig(AQUI / "fig1.png", dpi=600)
fig.savefig(AQUI / "fig1.pdf")
print("ok")
