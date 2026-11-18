"""Figura 1 do TCC 13: o artefato em cinco camadas (Landing, Bronze, Silver, Gold, Serving) e o
laboratório de avaliação. Tons de cinza (imprime bem em P&B), texto com desenho de Times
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

L, A = 15.8, 8.95                     # largura e altura em cm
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
faixa(0.08, 2.95, L - 0.16, 5.92, fundo=FUNDO_ART)
rotulo_faixa(0.3, 8.74, "ARTEFATO: PIPELINE EM CINCO CAMADAS, EXECUTADO LOCALMENTE")
faixa(0.08, 0.08, L - 0.16, 2.62, tracejada=True)
rotulo_faixa(14.1, 1.8, "LABORATÓRIO\nDE AVALIAÇÃO", ha="center", va="center")
ROTULOS.append(ax.text(14.1, 0.9, "separado do artefato,\nque só recebe o\nlimiar " + r"$\tau$", ha="center",
                       va="center", fontsize=TAM_ROT, color=CINZA, style="italic", linespacing=1.2))

# ------------------------------------------------------------------ as cinco camadas
y1, h1, w1 = 4.7, 2.0, 2.7
landing = caixa(0.35, y1, w1, h1, "Landing", ["PDFs da CVM", "exatamente como", "baixados, sem", "edição"])
bronze = caixa(3.45, y1, w1, h1, "Bronze", ["imutável: manifesto", "(URL, data, vigência,", "SHA-256), páginas e",
                                            "respostas do LLM"])
silver = caixa(6.55, y1, w1, h1, "Silver", ["1 registro por artigo;", "remissões", r"normalizadas, $s(k)$",
                                            "e validação V1–V4"])
gold = caixa(9.65, y1, w1, h1, "Gold", ["publica se V1–V4 ok", r"e $s(k) \geq \tau$;", "reconciliação",
                                        "com a quarentena"])
serving = caixa(12.75, y1, w1, h1, "Serving", ["Neo4j (MERGE):", "CONTEM,", "REMETE_A,", "ALTERADO_POR"])

ym = y1 + h1 / 2
for a, b in ((landing, bronze), (bronze, silver), (silver, gold), (gold, serving)):
    seta([(a["x"] + a["w"], ym), (b["x"], ym)])

# ------------------------------------------------------------------ LLM (segunda fonte) e CQ
y2, h2 = 7.08, 1.3
llm = caixa(3.95, y2, 5.0, h2, "Extração por LLM (local)",
            ["Qwen2.5-3B, 4 bits, Ollama; JSON;", r"1 gulosa ($T = 0$) + $M = 5$ amostras ($T = 0{,}7$)"])
cq = caixa(9.65, y2, 5.8, h2, "Controle de qualidade",
           ["V1 formato · V2 autorremissão · V3 ancoragem",
            r"V4 integridade referencial · $s(k) \geq \tau$ em $M$ amostras"])
seta([(7.55, y1 + h1), (7.55, y2)], "artigos", (7.65, (y1 + h1 + y2) / 2), ha="left")
seta([(5.0, y2), (5.0, y1 + h1)], "respostas brutas", (4.9, (y1 + h1 + y2) / 2), ha="right")

# ------------------------------------------------------------------ quarentena
quar = caixa(10.45, 3.07, 1.9, 1.3, "Quarentena", ["reprovadas,", "com o motivo"], fundo=FUNDO_QUAR)
seta([(11.4, y1), (11.4, quar["y"] + quar["h"])], "reprovadas", (11.5, (y1 + quar["y"] + quar["h"]) / 2),
     ha="left")

# ------------------------------------------------------------------ laboratório
y3, h3 = 0.38, 1.6
gab = caixa(0.35, y3, 2.7, h3, "Gabarito manual", ["artigos conferidos;", "validação e teste;", "teste selado (SHA-256)"])
reg = caixa(3.45, y3, 2.7, h3, "Regras (REGEX)", ["linha de base e", "pré-anotação", "do gabarito"])
aval = caixa(6.55, y3, 2.7, h3, "Avaliação", ["P, R e F1 das sete", "configurações; G;", "bootstrap; taxonomia"])
cal = caixa(9.65, y3, 2.7, h3, "Calibração de " + r"$\tau$", ["somente na validação;", "congelado antes", "do teste"])

ymeio = y3 + h3 / 2
seta([(7.15, y1), (7.15, y3 + h3)], "artigos e candidatas", (7.05, 3.75), ha="right", fundo_rot=FUNDO_ART)
seta([(7.15, 2.33), (4.8, 2.33), (4.8, y3 + h3)])
seta([(reg["x"], ymeio), (gab["x"] + gab["w"], ymeio)])
seta([(reg["x"] + reg["w"], ymeio), (aval["x"], ymeio)])
seta([(gab["cx"], y3), (gab["cx"], 0.21), (aval["x"] + 0.95, 0.21), (aval["x"] + 0.95, y3)])
seta([(aval["x"] + aval["w"], ymeio), (cal["x"], ymeio)])
seta([(10.0, y3 + h3), (10.0, y1)], r"$\tau$ congelado", (9.9, 3.75), ha="right", tracejada=True)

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
