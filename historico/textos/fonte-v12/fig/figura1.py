"""Figura 1 do TCC v12: arquitetura do artefato e do laboratório de avaliação.
Tons de cinza (imprime bem em P&B), texto com desenho de Times (TeX Gyre Termes; símbolos em STIX),
15,8 cm de largura. Uso: python figura1.py  ->  fig1.png (600 dpi) e fig1.pdf (vetorial, para reedição).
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

L, A = 15.8, 9.4                      # largura e altura em cm
TINTA, CINZA, BORDA = "#000000", "#4d4d4d", "#262626"
FUNDO_ART, FUNDO_QUAR = "#f2f2f2", "#d9d9d9"
TAM_TIT, TAM_TXT, TAM_ROT = 8.2, 7.4, 6.9

fig = plt.figure(figsize=(L / 2.54, A / 2.54))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, L)
ax.set_ylim(0, A)
ax.set_aspect("equal")
ax.axis("off")
CAIXAS = []                            # (caixa, [textos]) para a conferência de transbordo


def faixa(x, y, w, h, tracejada=False, fundo="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.18",
                                fc=fundo, ec=CINZA, lw=0.8, ls=(0, (4, 2.5)) if tracejada else "-"))


def rotulo_faixa(x, y, texto, ha="left", va="top"):
    ax.text(x, y, texto, ha=ha, va=va, fontsize=TAM_ROT, fontweight="bold", color=CINZA, linespacing=1.25)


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
        ax.text(*pos_rot, rotulo, fontsize=TAM_ROT, ha=ha, va="center", color=TINTA, style="italic",
                linespacing=1.15, bbox=dict(fc=fundo_rot, ec="none", pad=0.6))


# ------------------------------------------------------------------ faixas
faixa(0.08, 3.72, L - 0.16, 5.6, fundo=FUNDO_ART)
rotulo_faixa(0.3, 9.12, "ARTEFATO: PIPELINE EM ARQUITETURA MEDALHÃO, EXECUTADO LOCALMENTE")
faixa(0.08, 0.08, L - 0.16, 3.36, tracejada=True)
rotulo_faixa(14.25, 2.2, "LABORATÓRIO\nDE AVALIAÇÃO", ha="center", va="center")
ax.text(14.25, 1.25, "separado do artefato,\nque só recebe o\nlimiar " + r"$\tau$", ha="center", va="center",
        fontsize=TAM_ROT, color=CINZA, style="italic", linespacing=1.2)

# ------------------------------------------------------------------ linha principal
y1, h1 = 6.25, 2.35
bronze = caixa(0.35, y1, 2.75, h1, "Bronze", ["PDFs consolidados", "da CVM; manifesto:", "URL, data, vigência,", "SHA-256"])
silver = caixa(3.45, y1, 2.75, h1, "Silver", ["1 registro por artigo;", "sequência sem", "lacunas; notas →", "ALTERADO_POR"])
llm = caixa(6.55, y1, 2.85, h1, "Extração por LLM",
            ["Qwen2.5-3B (Ollama);", r"1 extração ($T = 0$)", r"+ $M = 5$ amostras", r"($T = 0{,}7$); JSON"])
cq = caixa(9.75, y1, 2.85, h1, "Controle de qualidade",
           ["validação V1–V4:", "formato, autorremissão,", "ancoragem, integridade", r"consistência $s(k) \geq \tau$"])
gold = caixa(12.95, y1, 2.6, h1, "Gold", ["arestas aprovadas", "no Neo4j (MERGE):", "REMETE_A,", "ALTERADO_POR"])

ym = y1 + h1 / 2
for a, b in ((bronze, silver), (silver, llm), (llm, cq)):
    seta([(a["x"] + a["w"], ym), (b["x"], ym)])
seta([(cq["x"] + cq["w"], ym + 0.35), (gold["x"], ym + 0.35)])

# ------------------------------------------------------------------ segunda linha do artefato
y2, h2 = 4.0, 1.75
aud = caixa(6.55, y2, 2.85, h2, "Registro de auditoria", ["cada chamada: modelo,", "digest, prompt, semente", "e saída bruta"])
quar = caixa(12.95, y2, 2.6, h2, "Quarentena", ["reprovadas + motivo;", "aprovadas + quarentena", "= candidatas"],
             fundo=FUNDO_QUAR)
seta([(llm["cx"], y1), (aud["cx"], y2 + h2)])
seta([(cq["x"] + cq["w"], ym - 0.55), (12.78, ym - 0.55), (12.78, y2 + h2 / 2), (quar["x"], y2 + h2 / 2)],
     "reprovadas", (12.78, y2 + h2 + 0.12))

# ------------------------------------------------------------------ laboratório
y3, h3 = 0.6, 2.05
gab = caixa(0.35, y3, 2.75, h3, "Gabarito manual", ["artigos conferidos;", "divisão validação/", "teste com semente"])
reg = caixa(3.45, y3, 2.75, h3, "Regras (REGEX)", ["linha de base e", "pré-anotação", "do gabarito"])
aval = caixa(6.55, y3, 2.85, h3, "Avaliação", ["P, R e F1 das sete", "configurações; G;", "bootstrap; taxonomia"])
cal = caixa(9.75, y3, 2.85, h3, "Calibração de " + r"$\tau$", ["somente na validação;", "congelado antes", "do teste"])

seta([(silver["cx"], y1), (reg["cx"], y3 + h3)], "texto dos\nartigos", (silver["cx"] + 0.15, 5.0), ha="left")
seta([(reg["x"], y3 + h3 / 2 + 0.3), (gab["x"] + gab["w"], y3 + h3 / 2 + 0.3)])
seta([(reg["x"] + reg["w"], y3 + h3 / 2 + 0.3), (aval["x"], y3 + h3 / 2 + 0.3)])
seta([(aud["cx"], y2), (aval["cx"], y3 + h3)], "extrações", (aud["cx"] + 0.15, 3.05), ha="left", fundo_rot="white")
seta([(gab["cx"], y3), (gab["cx"], 0.33), (aval["cx"] - 0.6, 0.33), (aval["cx"] - 0.6, y3)])
seta([(aval["x"] + aval["w"], y3 + h3 / 2), (cal["x"], y3 + h3 / 2)])
seta([(cal["cx"], y3 + h3), (cq["cx"], y1)], r"$\tau$ congelado", (cq["cx"], 4.88), tracejada=True)

# ------------------------------------------------------------------ conferência de transbordo
fig.canvas.draw()
inv = ax.transData.inverted()
problemas = []
for c, titulo, textos in CAIXAS:
    for t in textos:
        (x0, y0), (x1_, y1_) = inv.transform(t.get_window_extent())
        if x0 < c["x"] + 0.05 or x1_ > c["x"] + c["w"] - 0.05 or y0 < c["y"] + 0.04:
            problemas.append(f"{titulo}: texto fora da caixa ({x0:.2f}–{x1_:.2f} cm; caixa {c['x']:.2f}–{c['x'] + c['w']:.2f})")
print("\n".join(problemas) or "nenhum texto fora das caixas")

fig.savefig(AQUI / "fig1.png", dpi=600)
fig.savefig(AQUI / "fig1.pdf")
print("ok")
