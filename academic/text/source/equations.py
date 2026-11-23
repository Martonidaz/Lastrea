"""Gera as imagens das equações do TCC (desde a versão 14) no mesmo padrão do TCC 11:
LaTeX, classe standalone 12 pt, mathptmx (matemática em Times), estilo de exibição,
borda de 3 pt, rasterização a 600 dpi. A fonte LaTeX de cada uma fica em eq/src/ para reedição."""

import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "equations" / "src"
PREAMBULO = r"""\documentclass[12pt,border=3pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{mathptmx}
\usepackage{amsmath,amssymb}
\begin{document}
"""
INDICADORA = r"\mathbb{I}"  # a função indicadora (1 se a condição vale, 0 se não)
EQ = {
    "eq1": r"\mathrm{RRF}(d) = \sum_{\ell \in \mathcal{L}} \frac{1}{k + r_{\ell}(d)}",
    "eq2": r"H = -K\sum_{j=1}^{J} p_j \log p_j",
    "eq3": r"SE(x) = -\sum_{i=1}^{|C|} P(C_i \mid x) \log P(C_i \mid x)",
    "eq4": rf"s(x) = \frac{{1}}{{M}}\sum_{{j=1}}^{{M}} {INDICADORA}\left[\, v(y_j) = v(y_0) \,\right]",
    "eq5": r"P = \frac{\mathrm{VP}}{\mathrm{VP}+\mathrm{FP}} \qquad R = \frac{\mathrm{VP}}{\mathrm{VP}+\mathrm{FN}}"
    r" \qquad F_1 = \frac{2PR}{P+R}",
    "eq6": r"\mathrm{AURC} = \frac{1}{n}\sum_{k=1}^{n} r_{(k)} \qquad "
    r"\mathrm{AURC}^{*} = \frac{1}{n}\sum_{k=n_c+1}^{n} \frac{k-n_c}{k} \qquad "
    r"G = \frac{\mathrm{AURC}_{\mathrm{aleat}} - \mathrm{AURC}}{\mathrm{AURC}_{\mathrm{aleat}} - \mathrm{AURC}^{*}}",
    # TCC 17 (29/10): o tamanho da amostra pareada para um teste z unilateral (Montgomery; Runger, 2012)
    "eq7": r"n = \left( \frac{(z_{1-\alpha} + z_{1-\beta})\,\sigma}{\delta} \right)^{2}",
    # TCC 17 (30/10): o custo da decisão de entregar (Chow, 1970), minimizado sobre a configuração k e o limiar τ
    "eq8": r"C(k,\tau) = c_{\mathrm{FP}}\,\mathrm{FP}(k,\tau) + c_{\mathrm{FN}}\,\mathrm{FN}(k,\tau) \qquad "
    r"(k^{*},\tau^{*}) = \operatorname*{arg\,min}_{k \in \mathcal{K},\; \tau \in \mathcal{T}} C(k,\tau)",
}


def gerar():
    SRC.mkdir(parents=True, exist_ok=True)
    for nome, expr in EQ.items():
        tex = SRC / f"{nome}.tex"
        tex.write_text(PREAMBULO + f"$\\displaystyle {expr}$\n\\end{{document}}\n", encoding="utf-8")
        r = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex.name],
            cwd=SRC,
            capture_output=True,
            text=True,
        )
        if r.returncode != 0:
            raise SystemExit(f"{nome}: erro no LaTeX\n{r.stdout[-1500:]}")
        subprocess.run(
            ["pdftoppm", "-r", "600", "-png", "-singlefile", f"{nome}.pdf", str(BASE / "equations" / nome)],
            cwd=SRC,
            check=True,
        )
        print(nome, "ok")
    # um arquivo único com todas as fórmulas, para o autor reeditar no Overleaf ou converter para o Word
    corpo = "\n".join(f"% {n}\n\\[ {e} \\]\n" for n, e in EQ.items())
    (BASE / "equations" / "equations.tex").write_text(
        PREAMBULO.replace("standalone", "article").replace(",border=3pt", "") + corpo + "\\end{document}\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    gerar()
