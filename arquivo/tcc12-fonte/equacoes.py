"""Gera as imagens das equações do TCC v12 no mesmo padrão do TCC 11:
LaTeX, classe standalone 12 pt, mathptmx (matemática em Times), estilo de exibição,
borda de 3 pt, rasterização a 600 dpi. A fonte LaTeX de cada uma fica em eq/src/ para reedição."""
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "eq" / "src"
PREAMBULO = r"""\documentclass[12pt,border=3pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{mathptmx}
\usepackage{amsmath,amssymb}
\begin{document}
"""
I = r"\mathbb{I}"
EQ = {
    "eq1": r"H = -K\sum_{j=1}^{J} p_j \log p_j",
    "eq3": rf"s(k) = \frac{{1}}{{M}}\sum_{{j=1}}^{{M}} {I}[k \in K_j(a)]",
    "eq4": r"H\big(s(k)\big) = -s(k)\ln s(k) - \big(1 - s(k)\big)\ln\big(1 - s(k)\big)",
    "eq5": r"P = \frac{\mathrm{VP}}{\mathrm{VP}+\mathrm{FP}} \qquad R = \frac{\mathrm{VP}}{\mathrm{VP}+\mathrm{FN}}"
           r" \qquad F_1 = \frac{2PR}{P+R}",
    "eq6": rf"c(\tau) = \frac{{1}}{{n}}\sum_{{i=1}}^{{n}} {I}[s_i \geq \tau]",
    "eq7": rf"r(\tau) = \frac{{\displaystyle\sum_{{i=1}}^{{n}} e_i \cdot {I}[s_i \geq \tau]}}"
           rf"{{\displaystyle\sum_{{i=1}}^{{n}} {I}[s_i \geq \tau]}}",
    "eq8": r"\mathrm{AURC} = \frac{1}{n}\sum_{k=1}^{n} r_{(k)}",
    "eq9": r"G = \frac{\mathrm{AURC}_{\mathrm{aleat}} - \mathrm{AURC}}{\mathrm{AURC}_{\mathrm{aleat}} - \mathrm{AURC}^{*}}"
           r" \qquad \mathrm{AURC}^{*} = \frac{1}{n}\sum_{k=n_c+1}^{n} \frac{k-n_c}{k}",
}


def gerar():
    SRC.mkdir(parents=True, exist_ok=True)
    for nome, expr in EQ.items():
        tex = SRC / f"{nome}.tex"
        tex.write_text(PREAMBULO + f"$\\displaystyle {expr}$\n\\end{{document}}\n", encoding="utf-8")
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex.name],
                           cwd=SRC, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"{nome}: erro no LaTeX\n{r.stdout[-1500:]}")
        subprocess.run(["pdftoppm", "-r", "600", "-png", "-singlefile", f"{nome}.pdf", str(BASE / "eq" / nome)],
                       cwd=SRC, check=True)
        print(nome, "ok")
    # um arquivo único com todas as fórmulas, para o autor reeditar no Overleaf ou converter para o Word
    corpo = "\n".join(f"% {n}\n\\[ {e} \\]\n" for n, e in EQ.items())
    (BASE / "eq" / "equacoes.tex").write_text(
        PREAMBULO.replace("standalone", "article").replace(",border=3pt", "") + corpo + "\\end{document}\n",
        encoding="utf-8")


if __name__ == "__main__":
    gerar()
