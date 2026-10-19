# %% [markdown]
# # Estudo 6 — Quantas perguntas precisa ter um teste novo? Tamanho da amostra e poder
#
# Responde à pergunta de 17/10. Para medir as ideias da Cerebras depois da defesa (Postgres, destilação,
# reclassificador...), é preciso um conjunto **novo** de perguntas, porque o teste do TCC já foi usado. Quantas? A conta
# do documento 11 deu **cerca de 300**. Aqui ela é feita três vezes: à mão (Parte B), em Python com os dados do teste
# (Parte C) e por simulação, para tirar a limpo (Parte D).
#
# **Fontes** (as duas primeiras já estão nas referências do TCC):
# - MONTGOMERY, D. C.; RUNGER, G. C. *Estatística aplicada e probabilidade para engenheiros*. 5. ed. Rio de Janeiro:
#   LTC, 2012. Capítulo 9: erro tipo II e escolha do tamanho da amostra no teste da média.
# - EFRON, B.; TIBSHIRANI, R. J. *An introduction to the bootstrap*. New York: Chapman & Hall, 1993. O erro padrão pelo
#   *bootstrap*.
# - NIST/SEMATECH. *e-Handbook of Statistical Methods*, seção 7.2.2.2, "Sample sizes required". Aberto:
#   https://itl.nist.gov/div898/handbook/prc/section2/prc222.htm
# - CARD, D. et al. With little power comes great responsibility. *In*: EMNLP 2020. Aberto:
#   https://arxiv.org/abs/2010.06595. A mesma ideia aplicada a avaliações de modelos de linguagem, com simulação.
#
# Precisa só de `numpy` (`matplotlib` é opcional). A distribuição normal vem da biblioteca padrão
# (`statistics.NormalDist`), sem `scipy`.

# %%
import json
from pathlib import Path
from statistics import NormalDist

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


# %% [markdown]
# ---
# # Parte A — A ideia, antes da fórmula
#
# Um teste estatístico pode errar de dois jeitos:
#
# | | o efeito **não existe** de verdade | o efeito **existe** de verdade |
# |---|---|---|
# | o teste **rejeita** $H_0$ | falso alarme: **erro tipo I**, chance α | acerto: chance $1 - \beta$, o **poder** |
# | o teste **não rejeita** $H_0$ | acerto | efeito perdido: **erro tipo II**, chance β |
#
# Planejar o tamanho do teste é fixar quatro números **antes** de rodar qualquer coisa:
# 1. **α = 5%**: o risco de falso alarme que se aceita (o mesmo do TCC).
# 2. **poder = 80%**, ou seja, β = 20%: a chance de enxergar o efeito, se ele existir. 80% é a convenção mais comum.
# 3. **δ = 0,05**: o menor efeito que interessa. Aqui, 5 pontos de redução do risco, a diferença mínima de interesse da
#    Seção 3.4.
# 4. **σ**: o quanto o resultado varia de uma pergunta para outra. Esse não se escolhe: estima-se com dados que já
#    existem, aqui o próprio teste do TCC.
#
# A peça que liga os quatro é o **erro padrão** (EP), o desvio da estimativa de uma amostra para outra. Com *n*
# perguntas, ele cai com a raiz de *n*:
#
# $$\text{EP} = \frac{\sigma}{\sqrt{n}}$$
#
# Quadruplicar as perguntas só **divide o erro por 2**. Por isso medir efeitos pequenos sai caro.
#
# Para ver a lei funcionando, uma moeda honesta: em cada lançamento, sai cara (1) ou coroa (0), com desvio
# $\sigma = \sqrt{0{,}5 \times 0{,}5} = 0{,}5$. A fração de caras em *n* lançamentos varia menos quando *n* cresce:

# %%
rng = np.random.default_rng(2026)                          # a mesma semente do TCC, para repetir os sorteios
for n in (25, 100, 400):
    fracoes = rng.binomial(n, 0.5, size=20_000) / n        # 20.000 experimentos de n lançamentos cada
    print(f"n = {n:3d}: EP simulado = {fracoes.std():.4f}   fórmula 0,5 / raiz(n) = {0.5 / np.sqrt(n):.4f}")

# %% [markdown]
# De 25 para 100 lançamentos (4 vezes mais), o erro caiu à metade; de 100 para 400, à metade de novo.
#
# ---
# # Parte B — A conta à mão (no caderno de papel)
#
# **Passo 1: a regra de decisão.** No teste unilateral, rejeita-se $H_0$ quando a diferença medida passa de um corte:
#
# $$\hat\Delta > z_{1-\alpha}\,\text{EP}$$
#
# O chapéu em $\hat\Delta$ marca o valor **medido**, que varia de amostra para amostra; sem chapéu, Δ é o valor
# verdadeiro. $z_{1-\alpha}$ é o ponto da normal padrão que deixa $1-\alpha$ da área à esquerda: $z_{0,95}$ = 1,645,
# na tabela da normal.
#
# **Passo 2: o poder.** Se o efeito verdadeiro for δ, a diferença medida varia em torno de δ com desvio EP, isto é,
# $\hat\Delta \sim \text{Normal}(\delta, \text{EP})$. A chance de ela passar do corte é
#
# $$\text{poder} = P\left(\hat\Delta > z_{1-\alpha}\,\text{EP}\right)
#   = P\left(Z > z_{1-\alpha} - \frac{\delta}{\text{EP}}\right)
#   = \Phi\left(\frac{\delta}{\text{EP}} - z_{1-\alpha}\right)$$
#
# Linha a linha: (1) a definição de poder; (2) subtrai-se δ e divide-se por EP dos dois lados da desigualdade, o que
# transforma $\hat\Delta$ na normal padrão $Z = (\hat\Delta - \delta) / \text{EP}$; (3) pela simetria da normal,
# $P(Z > a) = P(Z < -a) = \Phi(-a)$, em que Φ é a área à esquerda.
#
# **Passo 3: exigir poder $1-\beta$.** $\Phi(x) = 1-\beta$ exatamente quando $x = z_{1-\beta}$. Então:
#
# $$\frac{\delta}{\text{EP}} - z_{1-\alpha} = z_{1-\beta}
#   \quad\Rightarrow\quad
#   \text{EP}_{\text{necessário}} = \frac{\delta}{z_{1-\alpha} + z_{1-\beta}}$$
#
# **Passo 4: trocar EP por $\sigma / \sqrt{n}$ e isolar *n*:**
#
# $$\frac{\sigma}{\sqrt{n}} = \frac{\delta}{z_{1-\alpha} + z_{1-\beta}}
#   \quad\Rightarrow\quad
#   \sqrt{n} = \frac{(z_{1-\alpha} + z_{1-\beta})\,\sigma}{\delta}
#   \quad\Rightarrow\quad
#   n = \left(\frac{(z_{1-\alpha} + z_{1-\beta})\,\sigma}{\delta}\right)^2$$
#
# É a fórmula do NIST (seção 7.2.2.2) e de Montgomery e Runger (capítulo 9) para o teste unilateral.
#
# **Passo 5: estimar σ com o que o TCC publicou.** O IC de 95% da redução do risco foi **0,002 a 0,165**, com 74
# perguntas. Um IC de 95% vai de cerca de $\hat\Delta - 1{,}96\,\text{EP}$ a $\hat\Delta + 1{,}96\,\text{EP}$; sua
# largura é $2 \times 1{,}96 \times \text{EP} = 3{,}92\,\text{EP}$. Logo:
#
# $$\text{EP}_{74} \approx \frac{0{,}165 - 0{,}002}{3{,}92} = \frac{0{,}163}{3{,}92} \approx 0{,}0416
#   \qquad
#   \sigma \approx \text{EP}_{74}\sqrt{74} = 0{,}0416 \times 8{,}602 \approx 0{,}358$$
#
# **Passo 6: a conta.** Com $z_{0,95}$ = 1,645 e $z_{0,80}$ = 0,842, ambos da tabela:
#
# $$n = \left(\frac{(1{,}645 + 0{,}842) \times 0{,}358}{0{,}05}\right)^2
#   = \left(\frac{0{,}890}{0{,}05}\right)^2 = 17{,}8^2 \approx 317$$
#
# **O atalho do documento 11 é a mesma conta:** o EP precisa cair de 0,0416 para $0{,}05 \div 2{,}487 = 0{,}0201$.
# Como ele cai com a raiz de *n*, *n* cresce com o quadrado da razão: $74 \times (0{,}0416 \div 0{,}0201)^2 = 74
# \times 4{,}28 \approx 317$.
#
# Arredondando para cima e com alguma folga: **cerca de 300 a 350 perguntas**, contra as 74 do teste do TCC.

# %% [markdown]
# ---
# # Parte C — A mesma conta em Python
#
# Primeiro, refazendo a Parte B com a normal da biblioteca padrão, no lugar da tabela:

# %%
Z = NormalDist()                                           # normal padrão: média 0, desvio 1
z_alfa = Z.inv_cdf(0.95)                                   # 1,6449: deixa 95% da área à esquerda (unilateral, 5%)
z_beta = Z.inv_cdf(0.80)                                   # 0,8416: poder de 80%
z_ic = Z.inv_cdf(0.975)                                    # 1,9600: o do IC de 95% bilateral
DELTA_MIN = 0.05                                           # a diferença mínima de interesse do TCC

ep_74_ic = (0.165 - 0.002) / (2 * z_ic)                    # Passo 5: a largura do IC dividida por 3,92
sigma_ic = ep_74_ic * np.sqrt(74)                          # sigma = EP x raiz(n)
n_ic = ((z_alfa + z_beta) * sigma_ic / DELTA_MIN) ** 2     # Passo 6: a fórmula
print(f"z(0,95) = {z_alfa:.4f}   z(0,80) = {z_beta:.4f}   z(0,975) = {z_ic:.4f}")
print(f"EP com 74 = {ep_74_ic:.4f}   sigma = {sigma_ic:.3f}   n necessário = {n_ic:.0f}")

# %% [markdown]
# Agora sem atalho: o EP medido direto nos dados do teste. O *bootstrap* pareado da Seção 3.4 (o mesmo do Estudo 5)
# produz 10.000 valores de $\hat\Delta$; o **desvio padrão** deles é o EP, sem supor que o IC seja simétrico.
#
# Lembrete: a redução do risco é $\Delta = P(\text{RAG+C+V}) - P(\text{RAG})$, pois $P = 1 - \text{risco}$. Nos dados,
# RAG é `G0` e RAG+C+V é `A3` (a tabela de nomes está no LEIA-ME desta pasta).

# %%
LIN = carregar_linhagem()
OFICIAL = LIN["resumo"]["teste"]["oficial"]["H1_A3_vs_G0"]["P"]
# a ordem das perguntas importa para repetir os sorteios do TCC: estrato A e depois C, cada um em ordem de id
TESTE = sorted((q for q in LIN["perguntas"] if q["conjunto"] == "teste"), key=lambda q: (q["estrato"], q["id"]))


def vp_fp(q, cfg):
    """(VP, FP) de uma pergunta numa configuração: entregue e certa, ou entregue e errada."""
    entregou, acertou = q["decisao"]["entrega"][cfg], q["decisao"]["acerto"][cfg]
    return int(entregou and acertou), int(entregou and not acertou)


def precisao(c):
    """Precisão = VP / (VP + FP); c tem as somas de VP e FP na última dimensão."""
    return c[..., 0] / (c[..., 0] + c[..., 1])


c = {cfg: np.array([vp_fp(q, cfg) for q in TESTE], dtype=float) for cfg in ("G0", "A3")}   # 74 x 2 cada
N_TESTE = len(TESTE)
idx = np.random.default_rng(2026).integers(0, N_TESTE, size=(10_000, N_TESTE))   # as reamostras do TCC
delta = precisao(c["A3"].sum(0)) - precisao(c["G0"].sum(0))
delta_boot = precisao(c["A3"][idx].sum(1)) - precisao(c["G0"][idx].sum(1))      # pareado: mesmas perguntas
assert np.allclose([delta, *np.percentile(delta_boot, [2.5, 97.5])], [OFICIAL["delta"], *OFICIAL["ic95"]])

ep_74 = delta_boot.std(ddof=1)                             # o EP pelo bootstrap (Efron e Tibshirani, 1993)
SIGMA = ep_74 * np.sqrt(N_TESTE)
n_necessario = ((z_alfa + z_beta) * SIGMA / DELTA_MIN) ** 2
print(f"Delta medido = {delta:.4f} (oficial {OFICIAL['delta']:.4f})")
print(f"EP pelo bootstrap = {ep_74:.4f} (pela largura do IC: {ep_74_ic:.4f})   sigma = {SIGMA:.3f}")
print(f"n necessário para 5 pontos, 80% de poder, 5% unilateral: {n_necessario:.0f} perguntas")

# %% [markdown]
# **Por que o pareamento economiza tanto.** No TCC, as duas configurações respondem às **mesmas** perguntas, e a
# diferença é medida pergunta a pergunta: a dificuldade de cada uma afeta as duas igual e se cancela. Se fossem dois
# grupos independentes de perguntas, o EP da diferença seria $\sqrt{\text{EP}_{\text{RAG}}^2 +
# \text{EP}_{\text{RAG+C+V}}^2}$, sem cancelamento nenhum. A célula abaixo sorteia as duas configurações com
# reamostras **independentes** e compara:

# %%
idx_outro = np.random.default_rng(2027).integers(0, N_TESTE, size=(10_000, N_TESTE))
delta_indep = precisao(c["A3"][idx_outro].sum(1)) - precisao(c["G0"][idx].sum(1))      # perguntas diferentes
ep_indep = delta_indep.std(ddof=1)
n_indep = ((z_alfa + z_beta) * ep_indep * np.sqrt(N_TESTE) / DELTA_MIN) ** 2
print(f"EP pareado = {ep_74:.4f} -> n = {n_necessario:.0f}")
print(f"EP com grupos independentes = {ep_indep:.4f} -> n = {n_indep:.0f} (em cada grupo)")

# %% [markdown]
# ---
# # Parte D — Tirando a limpo por simulação
#
# A fórmula depende de duas suposições: (1) o EP cai com $1/\sqrt{n}$; (2) $\hat\Delta$ segue uma normal. As duas
# podem ser testadas simulando. A ideia (a mesma de Card et al., 2020) é tratar as 74 perguntas como se fossem a
# **população** e sortear delas, com reposição, testes novos de *n* perguntas.
#
# **D1. O EP cai mesmo com a raiz de *n*?**

# %%
rng = np.random.default_rng(1)
print("   n   EP simulado   fórmula sigma/raiz(n)")
for n in (74, 150, 300, 600):
    ix = rng.integers(0, N_TESTE, size=(4_000, n))       # 4.000 testes simulados de n perguntas
    d = precisao(c["A3"][ix].sum(1)) - precisao(c["G0"][ix].sum(1))
    print(f"{n:4d}   {d.std(ddof=1):.4f}        {SIGMA / np.sqrt(n):.4f}")

# %% [markdown]
# **D2. O poder da fórmula bate com o do procedimento do TCC?** Agora cada teste simulado passa pelo procedimento
# inteiro da Seção 3.4: seu próprio *bootstrap* pareado (aqui com 1.000 reamostras, para caber no tempo), rejeitando
# $H_0$ se o percentil 5 de $\hat\Delta$ for positivo. O poder simulado é a fração dos testes que rejeitam. Nesta
# "população", o efeito verdadeiro é o medido no TCC, 0,078; a fórmula prevê $\Phi(0{,}078 / \text{EP}_n - 1{,}645)$.
# Demora de 20 s a 1 min.

# %%
def rejeita(ix_teste, rng, b=1_000):
    """O procedimento do TCC num teste simulado: bootstrap pareado e percentil 5 > 0."""
    a3, g0 = c["A3"][ix_teste], c["G0"][ix_teste]
    re = rng.integers(0, len(ix_teste), size=(b, len(ix_teste)))
    d = precisao(a3[re].sum(1)) - precisao(g0[re].sum(1))
    return np.nanpercentile(d, 5) > 0                      # nan: reamostra sem nenhuma entrega (rara)


rng = np.random.default_rng(3)
print("   n   poder simulado   poder pela fórmula")
for n in (74, 150, 300):
    poder_sim = np.mean([rejeita(rng.integers(0, N_TESTE, size=n), rng) for _ in range(400)])
    poder_formula = Z.cdf(delta / (SIGMA / np.sqrt(n)) - z_alfa)
    print(f"{n:4d}   {poder_sim:.2f}             {poder_formula:.2f}")

# %% [markdown]
# Com 400 testes simulados, o poder simulado tem incerteza de cerca de ±0,05 (é uma proporção: $\sqrt{0{,}6 \times
# 0{,}4 / 400} \approx 0{,}025$, vezes 2). Em 74 perguntas, a simulação dá um pouco mais que a fórmula (0,66 contra
# 0,59): o *bootstrap* não supõe a normal, e a distribuição de $\hat\Delta$, uma diferença de razões, é um pouco
# assimétrica. Por isso o *p* do TCC (0,023) saiu menor que o da normal ($1 - \Phi(0{,}078 / 0{,}0414) \approx 0{,}03$).
# Com mais perguntas, as duas convergem (0,99 contra 0,98 em 300). A fórmula é, portanto, **um pouco conservadora**:
# erra para o lado de pedir perguntas a mais, que é o lado seguro para planejar.
#
# **D3. A curva de poder.** Para cada *n*, a chance de detectar uma redução de 5 pontos (a diferença mínima de
# interesse) e uma de 7,8 (a medida no TCC):

# %%
ns = np.arange(20, 801)
poder_5 = np.array([Z.cdf(DELTA_MIN / (SIGMA / np.sqrt(n)) - z_alfa) for n in ns])
poder_78 = np.array([Z.cdf(delta / (SIGMA / np.sqrt(n)) - z_alfa) for n in ns])
poder_tcc = Z.cdf(DELTA_MIN / ep_74 - z_alfa)
print(f"Poder do teste do TCC (74 perguntas) para uma redução verdadeira de 5 pontos: {poder_tcc:.0%}")
if plt:
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    ax.plot(ns, poder_5, label="redução verdadeira de 5 pontos")
    ax.plot(ns, poder_78, ls="--", label="redução verdadeira de 7,8 pontos")
    ax.axhline(0.8, c="gray", lw=0.8)
    ax.axvline(N_TESTE, c="crimson", lw=0.8, label=f"teste do TCC: {N_TESTE} perguntas")
    ax.axvline(n_necessario, c="k", lw=0.8, ls=":", label=f"80% para 5 pontos: {n_necessario:.0f}")
    ax.set_xlabel("perguntas no teste (n)")
    ax.set_ylabel("poder")
    ax.set_ylim(0, 1)
    ax.legend(fontsize=8, loc="lower right")
    ax.set_title("Poder do teste unilateral a 5%, com o sigma do TCC")
    mostrar(fig, "fig_poder.png")

# %% [markdown]
# Leitura: com 74 perguntas, o TCC tinha cerca de **1 chance em 3** de detectar uma redução verdadeira de 5 pontos
# (pela fórmula, que é um pouco conservadora; o poder real pode ser um pouco maior).
# Ele rejeitou $H_0$, mas o limite inferior (0,01) ficou abaixo dos 5 pontos, o que a Seção 4.2 já chama de efeito
# "estatisticamente significativo, porém modesto". O poder é calculado com o efeito mínimo de interesse, fixado antes;
# calculá-lo depois com o efeito medido só repete o *p*-valor com outras palavras.
#
# ---
# # Parte E — Testar várias ideias ao mesmo tempo
#
# Se as seis ideias forem testadas cada uma a 5%, a chance de **ao menos um** falso alarme é
# $1 - 0{,}95^6 \approx 26\%$. A correção de Bonferroni divide α pelo número de testes *k*: cada um a $5\% / k$, e o
# total fica em no máximo 5%. O preço é um $z_{1-\alpha/k}$ maior e, portanto, mais perguntas:

# %%
print(f"chance de ao menos um falso alarme em 6 testes a 5%: {1 - 0.95 ** 6:.0%}")
print(" k   alfa de cada   z       n necessário")
for k in (1, 2, 3, 6):
    z_k = Z.inv_cdf(1 - 0.05 / k)
    n_k = ((z_k + z_beta) * SIGMA / DELTA_MIN) ** 2
    print(f"{k:2d}   {0.05 / k:.4f}       {z_k:.3f}   {n_k:.0f}")

# %% [markdown]
# ---
# # Parte F — Cuidados ao planejar o teste novo
#
# 1. **σ veio de 74 perguntas, e também é incerto.** Planeje com folga (10 a 20% a mais) ou reestime σ com as
#    primeiras perguntas do teste novo, olhando só a variação, nunca a diferença entre as configurações.
# 2. **A mesma mistura.** O σ vale para perguntas parecidas com as do TCC: 73% do estrato A e 27% do C, de resposta
#    curta. Com outra mistura, o número de respostas entregues muda, e o σ também.
# 3. **O risco é uma razão** (erradas ÷ entregues): o que conta são as respostas **entregues**, e o *bootstrap* já leva
#    isso em conta no EP.
# 4. **Fixar antes:** δ, α, poder, *n* e a lista das perguntas, selada por SHA-256 antes de qualquer resposta, como na
#    Seção 3.1.
# 5. **Uma pergunta por vez no teste.** As escolhas (qual ideia, qual τ) se fazem na validação; o teste confirma, uma
#    única vez.
#
# **Resumo:**

# %%
print(f"teste pareado, uma ideia, 5 pontos, 80% de poder, 5% unilateral: {n_necessario:.0f} perguntas")
print(f"sem pareamento (grupos independentes de perguntas):           {n_indep:.0f} em cada grupo")
k6 = ((Z.inv_cdf(1 - 0.05 / 6) + z_beta) * SIGMA / DELTA_MIN) ** 2
print(f"seis ideias ao mesmo tempo (Bonferroni):                       {k6:.0f} perguntas")
print(f"poder do teste do TCC, 74 perguntas, para 5 pontos:            {poder_tcc:.0%}")
