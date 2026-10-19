# %% [markdown]
# # Estudo 3 — Entropia, entropia semântica e o escore de consistência (Seção 2.3)
#
# Responde aos pontos da revisão sobre: a entropia de Shannon (o que são *J*, $p_j$, *K*, o sinal negativo e o *nat*);
# a entropia semântica (*M*, *x*, $C_i$, $P(C_i \mid x)$, caixa-preta); o valor normalizado $v(\cdot)$, $y_0$,
# $y_1$…$y_M$ e a função indicadora; a regra $s(x) \ge \tau$; e a limitação "a consistência mede estabilidade, e não
# veracidade".
#
# Precisa de `numpy`; `matplotlib` é opcional.

# %%
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np

try:
    import matplotlib.pyplot as plt
except ImportError:
    plt = None


def carregar_linhagem():
    """Procura extras/linhagem.json subindo a partir da pasta deste arquivo (ou da pasta atual, no caderno)."""
    base = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
    for pasta in (base, base.parent, Path.cwd(), Path.cwd().parent):
        arquivo = pasta / "extras" / "linhagem.json"
        if arquivo.exists():
            return json.loads(arquivo.read_text(encoding="utf-8"))
    raise FileNotFoundError("Não achei extras/linhagem.json: rode este arquivo de dentro da pasta TCC/estudo.")


def mostrar(fig, nome):
    """No caderno, desenha o gráfico; no terminal, salva em PNG na pasta atual."""
    try:
        get_ipython()
        plt.show()
    except NameError:
        fig.savefig(nome, dpi=120, bbox_inches="tight")
        plt.close(fig)
        print(f"(gráfico salvo em {nome})")


LIN = carregar_linhagem()
PERG = {q["id"]: q for q in LIN["perguntas"]}
TESTE = [q for q in LIN["perguntas"] if q["conjunto"] == "teste"]
TAU = LIN["parametros"]["tau"]

# %% [markdown]
# ---
# # Parte A — A entropia de Shannon (Equação 2)
#
# > "A entropia de Shannon mede a incerteza de uma variável discreta com *J* resultados de probabilidades $p_j$; *K*
# > fixa a unidade, e o sinal negativo torna a grandeza não negativa. Com o logaritmo natural, a unidade é o *nat*."
#
# $$H = -K \sum_{j=1}^{J} p_j \log p_j$$
#
# - **Variável discreta**: algo cujo resultado é um entre poucos valores que dá para listar (cara ou coroa; a alíquota
#   que o modelo responde: 15%, 17,5%, 20% ou 22,5%).
# - $J$: quantos resultados possíveis existem (moeda: $J = 2$).
# - $p_j$: a probabilidade do resultado $j$. Cada $p_j$ fica entre 0 e 1, e todas somam 1.
# - $\sum_{j=1}^{J}$: "some, para $j$ de 1 até $J$".
# - $\log$: logaritmo. Para qualquer número entre 0 e 1, o logaritmo é **negativo** (ex.: $\ln 0{,}5 = -0{,}693$). Por
#   isso cada $p_j \log p_j$ é negativo ou zero, e o **sinal de menos** na frente deixa $H \ge 0$.
# - $K$: uma constante positiva que só escolhe a **unidade**, como escolher entre metro e centímetro. Com $K = 1$ e
#   logaritmo natural ($\ln$, base $e \approx 2{,}718$), a unidade é o **nat**; com logaritmo na base 2, é o **bit**.
#   $1 \text{ bit} = \ln 2 \text{ nat} \approx 0{,}693 \text{ nat}$.
# - Convenção: $0 \log 0 = 0$ (resultado impossível não acrescenta incerteza).
#
# **Intuição:** $-\log p_j$ é a "surpresa" de ver o resultado $j$ (raro = muita surpresa; certo = nenhuma). $H$ é a
# **surpresa média**. Se um resultado é certo, $H = 0$; se todos são igualmente prováveis, $H$ é o maior possível,
# $\ln J$.
#
# **Exemplos à mão** (com $\ln$):
# 1. Resultado certo, $p = (1)$: $H = -(1 \times \ln 1) = -(1 \times 0) = 0$ nat.
# 2. Moeda honesta, $p = (0{,}5;\ 0{,}5)$:
#    $H = -(0{,}5 \ln 0{,}5 + 0{,}5 \ln 0{,}5) = -(-0{,}3466 - 0{,}3466) = 0{,}6931$ nat, que é $\ln 2$ (1 bit).
# 3. Moeda viciada, $p = (0{,}9;\ 0{,}1)$:
#    $H = -(0{,}9 \times (-0{,}1054) + 0{,}1 \times (-2{,}3026)) = 0{,}0948 + 0{,}2303 = 0{,}3251$ nat:
#    menos incerteza que a honesta.
# 4. Quatro resultados iguais, $p = (0{,}25 \times 4)$: $H = \ln 4 = 1{,}3863$ nat.

# %%
print("logaritmos naturais: ln 1 =", math.log(1), "| ln 0,5 =", round(math.log(0.5), 4),
      "| ln 0,1 =", round(math.log(0.1), 4), "| ln e =", math.log(math.e))


def entropia(probs, K=1.0, base=math.e):
    """H = -K * soma de p*log(p); p = 0 não contribui (0 log 0 = 0)."""
    h = -K * sum(p * math.log(p, base) for p in probs if p > 0)
    return max(0.0, h)                                   # evita imprimir "-0.0" quando H = 0


for nome, p in (("certo", [1.0]), ("moeda honesta", [0.5, 0.5]), ("moeda viciada", [0.9, 0.1]),
                ("4 iguais", [0.25] * 4)):
    print(f"{nome:14} H = {entropia(p):.4f} nat = {entropia(p, base=2):.4f} bit")

# %%
if plt:
    ps = np.linspace(0.001, 0.999, 300)
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(ps, [entropia([p, 1 - p]) for p in ps])
    ax.axhline(math.log(2), ls="--", c="gray")
    ax.set_xlabel("probabilidade de 'cara'")
    ax.set_ylabel("H (nat)")
    ax.set_title("Entropia de uma moeda: máxima (ln 2) quando p = 0,5")
    mostrar(fig, "fig_entropia_moeda.png")

# %% [markdown]
# ---
# # Parte B — A entropia semântica (Equação 3)
#
# > "...amostram-se *M* respostas para a mesma entrada *x*, agrupam-se as equivalentes e toma-se a entropia sobre os
# > agrupamentos $C_i$, sendo $P(C_i \mid x)$, na variante discreta, para modelos de caixa-preta, a fração das
# > amostras em $C_i$."
#
# $$SE(x) = -\sum_{i=1}^{|C|} P(C_i \mid x) \log P(C_i \mid x)$$
#
# - $x$: a **entrada**, isto é, a pergunta com os trechos do contexto. É a mesma em todas as amostras.
# - $M$: quantas respostas se sorteiam para a mesma $x$ (no TCC, $M = 5$).
# - $C_i$: o $i$-ésimo **agrupamento** (*cluster*) de respostas **equivalentes**, que dizem a mesma coisa com palavras
#   diferentes. $C$ é o conjunto dos agrupamentos e $|C|$, quantos são.
# - $P(C_i \mid x)$: lê-se "probabilidade de $C_i$ **dado** $x$": a chance de a resposta cair no agrupamento $C_i$
#   quando a entrada é $x$.
# - **Caixa-preta** (*black box*): só vemos o texto que o modelo devolve, não as probabilidades internas dele. Por isso
#   se usa a **variante discreta**: $P(C_i \mid x)$ é estimada pela fração das amostras em $C_i$ (contagem / $M$).
#
# É a fórmula de Shannon da Parte A, com os **significados** no lugar das palavras.
#
# **Por que agrupar por significado?** "17,5%", "17.5 %" e "17,5 por cento" são a mesma resposta. Contando as
# palavras, pareceriam três respostas diferentes e a entropia acusaria uma incerteza que não existe.
#
# **Exemplo à mão:** amostras "17,5%", "17.5 %", "20%", "17,5%", "17,5 por cento".
# 1. Agrupando por valor: {17,5: 4 amostras} e {20: 1 amostra}; $|C| = 2$.
# 2. $P(C_1 \mid x) = 4/5 = 0{,}8$ e $P(C_2 \mid x) = 1/5 = 0{,}2$.
# 3. $SE = -(0{,}8 \ln 0{,}8 + 0{,}2 \ln 0{,}2)$
#    $= -(0{,}8 \times (-0{,}2231) + 0{,}2 \times (-1{,}6094)) = 0{,}1785 + 0{,}3219 = 0{,}5004$ nat.
# 4. Sem agrupar (texto puro): 4 textos diferentes, com frações 2/5, 1/5, 1/5, 1/5: $H = 1{,}3322$ nat, quase o triplo.

# %%
amostras_texto = ["17,5%", "17.5 %", "20%", "17,5%", "17,5 por cento"]


def valor_percentual(texto):
    """'17,5%', '17.5 %' e '17,5 por cento' -> 17.5 (versão mínima do v(.) para percentuais)."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:%|por cento)", texto)
    return float(m.group(1).replace(",", ".")) if m else None


def entropia_das_amostras(classes):
    """SE discreta: a fração de cada classe é a sua probabilidade."""
    M = len(classes)
    return max(0.0, -sum((n / M) * math.log(n / M) for n in Counter(classes).values()))


por_significado = [valor_percentual(a) for a in amostras_texto]
print("classes por significado:", Counter(por_significado), "-> SE =", round(entropia_das_amostras(por_significado), 4))
print("classes por texto puro :", Counter(amostras_texto), "-> H  =", round(entropia_das_amostras(amostras_texto), 4))

q = PERG["p076"]
print("\np076, dados reais:", q["consistencia"]["classes"], "-> SE gravada =", q["consistencia"]["entropia"],
      "| recalculada =", round(entropia_das_amostras(q["consistencia"]["amostras"]), 4))
assert round(entropia_das_amostras(q["consistencia"]["amostras"]), 4) == q["consistencia"]["entropia"]   # conferência

# %% [markdown]
# ---
# # Parte C — O valor normalizado $v(\cdot)$ e o escore de consistência (Equação 4)
#
# > "Com respostas curtas, a equivalência reduz-se à igualdade dos valores normalizados: “2 dias úteis”, “dois dias
# > úteis” e “D+2” são o mesmo prazo. Sendo $v(\cdot)$ o valor normalizado, ou a abstenção, $y_0$ a resposta gulosa e
# > $y_1$, …, $y_M$ as amostras, o escore de consistência é a fração das amostras que repetem o valor da gulosa"
#
# (Na revisão, o exemplo mudou de "dezessete e meio por cento" para "D+2": o normalizador do código, `base.valores`,
# reconhece número por extenso inteiro, como "dois", mas não "e meio"; o texto agora só promete o que o código faz.)
#
# $$s(x) = \frac{1}{M} \sum_{j=1}^{M} \mathbb{1}\left[v(y_j) = v(y_0)\right]$$
#
# - $v(\cdot)$: a função que transforma uma resposta no seu **valor canônico** (uma forma única de escrever). "2 dias
#   úteis", "dois dias úteis" e "D+2" viram todos `prazo:2:du`; "NAO_CONSTA" vira `abstencao`. O "(·)" só indica que
#   ela recebe alguma coisa.
# - $y_0$: a resposta **gulosa** (temperatura 0), a que será entregue.
# - $y_1, \dots, y_M$: as $M = 5$ **amostras** (temperatura 0,7).
# - $\mathbb{1}[\text{condição}]$, a **função indicadora**: vale **1** se a condição é verdadeira e **0** se é falsa.
#   Ex.: $\mathbb{1}[2 = 2] = 1$ e $\mathbb{1}[2 = 3] = 0$. Somar indicadoras é **contar** quantas vezes a condição vale.
# - $\frac{1}{M}\sum$: soma e divide por $M$, isto é, tira a **fração**.
#
# **Exemplo à mão (p076):** $v(y_0)$ = 09:30; amostras 09:30, 09:30, 13:00, 09:30, 09:30 → indicadoras 1, 1, 0, 1, 1 →
# soma 4 → $s = 4/5 = 0{,}8$. Com $M = 5$, $s$ só pode valer 0; 0,2; 0,4; 0,6; 0,8 ou 1.

# %%
EXTENSO = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5}   # (o código-base vai até 900)


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def v(resposta):
    """Versão mínima do v(.) do TCC para prazos e percentuais (a completa é o base.valores)."""
    if resposta == "NAO_CONSTA":
        return "abstencao"
    t = sem_acento(resposta)
    for palavra, numero in EXTENSO.items():                        # "dois dias" -> "2 dias"
        t = re.sub(rf"\b{palavra}\b", str(numero), t)
    if m := re.search(r"\bd\s*\+\s*(\d+)", t):                     # "D+2" = 2 dias úteis
        return f"prazo:{m.group(1)}:du"
    if m := re.search(r"(\d+)\s*dias? uteis", t):                  # "2 dias úteis"
        return f"prazo:{m.group(1)}:du"
    if (p := valor_percentual(t)) is not None:                     # "17,5%"
        return f"pct:{p:g}"
    return "?" + t                                                 # fora do formato: classe própria


for r in ("2 dias úteis", "dois dias úteis", "D+2", "17,5%", "17.5 por cento", "NAO_CONSTA", "2"):
    print(f"v({r!r:18}) = {v(r)}")


def escore_s(y0, amostras):
    """s = fração das amostras cujo valor normalizado é igual ao da gulosa."""
    indicadoras = [1 if v(y) == v(y0) else 0 for y in amostras]    # a função indicadora, amostra por amostra
    return sum(indicadoras) / len(amostras), indicadoras


s, ind = escore_s("2 dias úteis", ["D+2", "dois dias úteis", "3 dias úteis", "2 dias úteis", "NAO_CONSTA"])
print("\nexemplo: indicadoras =", ind, "-> s =", s)

# %% [markdown]
# ---
# # Parte D — Entropia e consistência não são a mesma coisa
#
# > "Diferentemente da entropia, que mede a dispersão das amostras, *s*(*x*) mede se elas confirmam a resposta gulosa"
#
# A entropia olha **só para as amostras** (elas concordam entre si?). O escore $s$ compara as amostras **com a
# gulosa** (elas confirmam o que vai ser entregue?). O p074 mostra a diferença: as 5 amostras disseram "2" sem a
# unidade, todas iguais entre si (entropia 0, nenhuma dispersão), mas nenhuma igual ao valor da gulosa, "2 dias úteis"
# ($s = 0$). Pela entropia, o modelo parece seguríssimo; pelo $s$, a gulosa não tem confirmação nenhuma.

# %%
for pid in ("p076", "p104", "p074"):
    c = PERG[pid]["consistencia"]
    print(f"{pid}: gulosa {c['gulosa']:12} amostras {c['amostras']}")
    print(f"       entropia = {abs(c['entropia']):.4f} nat | s = {c['s']:.1f} | C1 {'passa' if c['s'] >= TAU else 'barra'}")

# %% [markdown]
# ---
# # Parte E — A regra $s(x) \ge \tau$ e a limitação: estabilidade não é veracidade
#
# > "...que só é entregue se $s(x) \ge \tau$. [...] a consistência mede estabilidade, e não veracidade, e o erro repetido em
# > todas as amostras recebe escore máximo."
#
# Com τ = 0,4 e $M = 5$: a gulosa só passa no C1 se **pelo menos 2 das 5** amostras repetirem o valor dela ($2/5 = 0{,}4$).
#
# **A limitação:** uma testemunha que conta a mesma história errada cinco vezes é **consistente**, não **verdadeira**.
# Se o modelo erra sempre do mesmo jeito (erro sistemático), $s = 1$ e o C1 deixa passar. A consistência só pega o
# erro que **varia** entre as amostras (a confabulação). Manakul, Liusie e Gales (2023) usam o mesmo princípio
# (amostrar e comparar, em caixa-preta) e herdam a mesma limitação.
#
# A simulação abaixo cria dois modelos imaginários, com 1.000 perguntas cada. Os dois sabem 60% das respostas. Nos
# outros 40%:
# - o **confabulador** chuta: cada amostra sorteia um valor qualquer entre 5 candidatos;
# - o **sistemático** é desviado pelo contexto: escolhe sempre o mesmo valor errado (em 95% das amostras).

# %%
rng = np.random.default_rng(2026)                     # semente fixa: o resultado se repete


def simular(tipo, n=1000, M=5):
    """Devolve, para cada pergunta, (gulosa certa?, s)."""
    resultado = []
    for _ in range(n):
        if rng.random() < 0.6:                        # o modelo sabe: valor 0 (certo), amostras quase sempre certas
            gulosa = 0
            amostras = [0 if rng.random() < 0.9 else int(rng.integers(1, 5)) for _ in range(M)]
        elif tipo == "confabulador":                  # não sabe e chuta, a cada amostra, um entre 5 valores
            gulosa = int(rng.integers(0, 5))
            amostras = [int(rng.integers(0, 5)) for _ in range(M)]
        else:                                         # sistemático: o contexto empurra sempre para o mesmo erro
            gulosa = 3
            amostras = [3 if rng.random() < 0.95 else int(rng.integers(0, 5)) for _ in range(M)]
        s = sum(a == gulosa for a in amostras) / M    # a Equação 4
        resultado.append((gulosa == 0, s))
    return resultado


for tipo in ("confabulador", "sistemático"):
    r = simular(tipo)
    s_certas = [s for certa, s in r if certa]
    s_erradas = [s for certa, s in r if not certa]
    barradas = sum(s < TAU for certa, s in r if not certa) / len(s_erradas)
    print(f"{tipo:13}: s médio das certas = {np.mean(s_certas):.2f} | das erradas = {np.mean(s_erradas):.2f}"
          f" | erradas barradas pelo C1 (s < {TAU}) = {barradas:.0%}")

# %% [markdown]
# O C1 barra a maior parte dos erros do confabulador e quase nenhum do sistemático. **Os dados do TCC se parecem com o
# segundo modelo**: dos 24 erros de G0 no teste, 15 tiveram $s = 1$, e o C1 barrou poucos.

# %%
erros = [q for q in TESTE if q["decisao"]["entrega"]["G0"] and not q["decisao"]["acerto"]["G0"]]
print("erros de G0 no teste:", len(erros))
print("  com s = 1 (o mesmo erro nas 5 amostras):", sum(q["consistencia"]["s"] == 1.0 for q in erros))
print("  barrados pelo C1 (s < 0,4):", sum(q["consistencia"]["s"] < TAU for q in erros))
print("  distribuição de s entre os erros:", dict(sorted(Counter(q["consistencia"]["s"] for q in erros).items())))
assert len(erros) == 24 and sum(q["consistencia"]["s"] == 1.0 for q in erros) == 15   # conferência: Seção 4.3
