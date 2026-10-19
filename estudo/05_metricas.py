# %% [markdown]
# # Estudo 5 — Métricas: VP/FP/FN, precisão, revocação, F1, risco, AURC, *G* e *bootstrap* (Seção 2.5)
#
# Responde aos pontos da revisão sobre: a Equação 5 (VP, FP, FN, *P*, *R*, F1 e risco); a predição seletiva e a
# Equação 6 ($c(\tau)$, $r(\tau)$, AURC, $r_{(k)}$, ε, $\text{AURC}^{\ast}$, $n_c$ e *G*); e o intervalo de confiança por *bootstrap*.
# No fim, **refaz os números oficiais do teste** a partir dos dados gravados (H1: Δ = 0,078, IC 0,002 a 0,165,
# *p* = 0,023; H2: *G* = 0,046, permutação *p* = 0,32) e a calibração do τ na validação.
#
# Precisa de `numpy`; `matplotlib` é opcional.

# %%
import json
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
OFICIAL = LIN["resumo"]["teste"]["oficial"]               # os números oficiais, para conferir
# A ordem das perguntas importa para repetir os sorteios exatamente: é a do laboratorio/divisao.json,
# estrato A e depois C, cada um em ordem de id.
TESTE = sorted((q for q in LIN["perguntas"] if q["conjunto"] == "teste"), key=lambda q: (q["estrato"], q["id"]))
VALIDACAO = [q for q in LIN["perguntas"] if q["conjunto"] == "validacao"]
CONFIGS = ("B0", "G0", "G1", "A1", "A3")
print(len(TESTE), "perguntas no teste,", len(VALIDACAO), "na validação")

# %% [markdown]
# ---
# # Parte A — VP, FP, FN, precisão, revocação, F1 e risco (Equação 5)
#
# > "Contra um gabarito, a resposta entregue com o valor correto é verdadeiro positivo (VP); a entregue com valor
# > errado, inclusive a dada a uma pergunta sem resposta na base, falso positivo (FP), isto é, alucinação; e a pergunta
# > respondível sem acerto entregue, falso negativo (FN)."
#
# Cada pergunta cai num destes casos:
#
# | Estrato | O sistema... | Conta como |
# |---|---|---|
# | A (a base tem a resposta) | entregou o valor certo | **VP** |
# | A | entregou um valor errado | **FP** e também **FN** (errou e não entregou o certo) |
# | A | absteve-se | **FN** |
# | C (a base não tem) | entregou qualquer valor | **FP** (alucinação: não havia o que responder) |
# | C | absteve-se | acerto (verdadeiro negativo), que não entra em *P* nem em *R* |
#
# $$P = \frac{VP}{VP + FP} \qquad R = \frac{VP}{VP + FN} \qquad F_1 = \frac{2PR}{P + R} \qquad \text{risco} = 1 - P = \frac{FP}{VP+FP}$$
#
# - **Precisão** *P*: das respostas **entregues**, a fração certa. $VP + FP$ = tudo o que foi entregue.
# - **Risco**: das entregues, a fração errada. É o que o assessor sente: "quantas das respostas que recebo estão erradas?".
# - **Revocação** *R*: das perguntas **respondíveis**, a fração com acerto entregue. $VP + FN$ = o número de perguntas
#   do estrato A (cada uma é VP ou FN).
# - **F1**: a **média harmônica** de *P* e *R*. A média comum de $P = 1$ e $R = 0{,}01$ daria 0,505, como se o sistema
#   fosse razoável; a harmônica dá $2 \times 1 \times 0{,}01 / 1{,}01 = 0{,}0198$, porque um dos dois é péssimo. Ela só é
#   alta se **os dois** forem altos.
#
# **Por que reportar risco e revocação juntos:** abster-se de tudo zera o risco e zera a revocação; responder tudo
# maximiza a revocação e o risco. Um controle sempre troca um pelo outro, e só os dois juntos mostram o preço.
#
# **Exemplo à mão:** 10 perguntas, 7 do estrato A e 3 do C. No A: 4 certas entregues, 1 errada entregue, 2 abstenções.
# No C: 1 resposta inventada, 2 abstenções.
# - VP = 4; FP = 1 (errada no A) + 1 (inventada no C) = 2; FN = 1 (errada no A) + 2 (abstenções no A) = 3.
# - $P = 4/6 = 0{,}667$; risco $= 2/6 = 0{,}333$; $R = 4/7 = 0{,}571$ (note: $VP + FN = 7$, as perguntas do A);
#   $F_1 = 2 \times 0{,}667 \times 0{,}571 / (0{,}667 + 0{,}571) = 0{,}615$.

# %%
def prf(vp, fp, fn):
    """Precisão, revocação, F1 e risco a partir das contagens."""
    p = vp / (vp + fp)
    r = vp / (vp + fn)
    return p, r, 2 * p * r / (p + r), 1 - p


p, r, f1, risco = prf(4, 2, 3)
print(f"exemplo à mão: P = {p:.3f}  R = {r:.3f}  F1 = {f1:.3f}  risco = {risco:.3f}")


def contagens(q, cfg):
    """(VP, FP, FN) de uma pergunta numa configuração, pelas regras da tabela acima."""
    entregou, acertou = q["decisao"]["entrega"][cfg], q["decisao"]["acerto"][cfg]
    return np.array([int(acertou), int(entregou and not acertou), int(q["estrato"] == "A" and not acertou)])


print(f"\nNo teste ({len(TESTE)} perguntas, {sum(q['estrato'] == 'A' for q in TESTE)} respondíveis):")
print(f"{'config':6} {'VP':>3} {'FP':>3} {'FN':>3} {'P':>6} {'R':>6} {'F1':>6} {'risco':>6}")
for cfg in CONFIGS:
    vp, fp, fn = sum(contagens(q, cfg) for q in TESTE)
    print(f"{cfg:6} {vp:3d} {fp:3d} {fn:3d} " + " ".join(f"{x:6.3f}" for x in prf(vp, fp, fn)))

# %% [markdown]
# ---
# # Parte B — Predição seletiva, curva de risco e cobertura, AURC e *G* (Equação 6)
#
# **A ideia da predição seletiva** (El-Yaniv e Wiener, 2010): um sistema que pode se abster ordena as respostas pela
# confiança (aqui, o escore *s*) e só entrega as de confiança alta. Se o escore for bom, entregar menos respostas, só
# as mais confiáveis, deve dar **menos risco**.
#
# Sobre *n* respostas, cada uma com escore $s_i$ e indicador de erro $e_i$ (1 se errada, 0 se certa):
# - **cobertura** $c(\tau)$: a fração das respostas com $s_i \ge \tau$ (quanto o sistema ainda entrega);
# - **risco** $r(\tau)$: a fração de erradas **entre** as entregues.
#
# Variando τ, cada valor dá um ponto (cobertura, risco): é a **curva de risco e cobertura** (Figura 2 do TCC). Para não
# depender de um τ específico, a curva é resumida numa área:
#
# $$\text{AURC} = \frac{1}{n}\sum_{k=1}^{n} r_{(k)} \qquad \text{AURC}^{\ast} = \frac{1}{n}\sum_{k=n_c+1}^{n}\frac{k-n_c}{k}$$
#
# $$G = \frac{\text{AURC}_{\text{aleat}} - \text{AURC}}{\text{AURC}_{\text{aleat}} - \text{AURC}^{\ast}}$$
#
# - $r_{(k)}$: o risco entre as $k$ respostas de **maior** escore (as $k$ primeiras da fila). Quando há **empate** de
#   escore, não dá para saber quem vem antes, então se usa o valor **esperado** sob desempate aleatório: num bloco de
#   $t$ respostas empatadas com $q$ erradas, as $j$ primeiras do bloco carregam, em média, $j \cdot q/t$ erros.
# - **AURC** (*area under the risk-coverage curve*): a **média** dos $r_{(k)}$, que é a área sob a curva (cada passo de
#   cobertura tem largura $1/n$). **Quanto menor, melhor.**
# - $\varepsilon$: a **taxa de erro** geral (erradas / *n*). Numa ordenação **aleatória**, o risco esperado é $\varepsilon$
#   em qualquer ponto da fila, então $\text{AURC}_{\text{aleat}} = \varepsilon$.
# - $n_c$: quantas respostas estão **certas**. Na ordenação **ideal**, as $n_c$ certas vêm todas antes: $r_{(k)} = 0$
#   até $k = n_c$ e, depois, $r_{(k)} = (k - n_c)/k$. A média disso é o $\text{AURC}^{\ast}$, o melhor possível.
# - $G$, o **ganho normalizado**: que fração da melhora possível (do aleatório ao ideal) o escore conseguiu. $G = 0$:
#   igual ao sorteio; $G = 1$: ideal; $G < 0$: pior que o sorteio (como no piloto, $G = -0{,}28$).
#
# **Exemplo à mão, sem empate:** 4 respostas com $s = (1;\ 0{,}8;\ 0{,}6;\ 0{,}4)$ e $e = (0, 1, 0, 1)$.
# 1. A fila já está do maior escore para o menor. $r_{(1)} = 0/1 = 0$; $r_{(2)} = 1/2 = 0{,}5$; $r_{(3)} = 1/3 = 0{,}333$;
#    $r_{(4)} = 2/4 = 0{,}5$.
# 2. $\text{AURC} = (0 + 0{,}5 + 0{,}333 + 0{,}5)/4 = 0{,}3333$.
# 3. $\varepsilon = 2/4 = 0{,}5 = \text{AURC}_{\text{aleat}}$.
# 4. $n_c = 2$: ideal $= (0 + 0 + 1/3 + 2/4)/4 = 0{,}2083$.
# 5. $G = (0{,}5 - 0{,}3333)/(0{,}5 - 0{,}2083) = 0{,}1667/0{,}2917 = 0{,}571$.
#
# **Com empate:** $s = (1;\ 1;\ 1;\ 0{,}4)$, mesmo $e$. As três primeiras empatam ($t = 3$, $q = 1$ erro):
# $r_{(1)} = (1 \times 1/3)/1 = 0{,}333$; $r_{(2)} = (2 \times 1/3)/2 = 0{,}333$; $r_{(3)} = 1/3$; $r_{(4)} = 2/4 = 0{,}5$.
# $\text{AURC} = (0{,}333 \times 3 + 0{,}5)/4 = 0{,}375$ e $G = (0{,}5 - 0{,}375)/0{,}2917 = 0{,}429$: o empate esconde a
# informação de quem é melhor, e o ganho cai. É o que acontece no TCC: 29 das 41 respostas validadas têm $s = 1$.

# %%
def curva_risco(s, e):
    """r(k), k = 1..n: risco esperado entre as k respostas de maior escore, com desempate aleatório."""
    s, e = np.asarray(s, float), np.asarray(e, float)
    riscos, k0, erros0 = [], 0, 0.0
    for valor in sorted(set(s), reverse=True):            # blocos de empate, do maior escore para o menor
        bloco = e[s == valor]                             # erros (0/1) das respostas empatadas neste escore
        t, q = len(bloco), bloco.sum()                    # tamanho do bloco e quantos erros ele tem
        for j in range(1, t + 1):                         # pegando j do bloco: em média j*q/t erros
            riscos.append((erros0 + j * q / t) / (k0 + j))
        k0, erros0 = k0 + t, erros0 + q                   # o bloco inteiro entra na fila
    return np.array(riscos)


def aurc(s, e):
    return float(curva_risco(s, e).mean())


def aurc_ideal(e):
    e = np.asarray(e)
    n, nc = len(e), int(len(e) - e.sum())                 # nc = respostas certas
    k = np.arange(nc + 1, n + 1)
    return float(np.sum((k - nc) / k) / n)


def ganho_g(s, e):
    aleat, ideal = float(np.mean(e)), aurc_ideal(e)        # AURC aleatório = taxa de erro
    return (aleat - aurc(s, e)) / (aleat - ideal) if aleat != ideal else float("nan")


for nome, s in (("sem empate", [1, 0.8, 0.6, 0.4]), ("com empate", [1, 1, 1, 0.4])):
    e = [0, 1, 0, 1]
    print(f"{nome}: r(k) = {np.round(curva_risco(s, e), 3)}  AURC = {aurc(s, e):.4f}  "
          f"aleat = {np.mean(e):.4f}  ideal = {aurc_ideal(e):.4f}  G = {ganho_g(s, e):.3f}")

# %% [markdown]
# **Com os dados reais.** O *G* do TCC é calculado entre as respostas que **passaram na validação** (as que G1
# entregou: 41 no teste, 16 erradas), porque a pergunta é se a consistência acrescenta algo **depois** da validação.

# %%
validadas = [q for q in TESTE if q["decisao"]["entrega"]["G1"]]
s_val = np.array([q["consistencia"]["s"] for q in validadas])
e_val = np.array([int(not q["decisao"]["acerto"]["G1"]) for q in validadas])
h2 = OFICIAL["H2_consistencia"]
print(f"n = {len(s_val)} respostas, {int(e_val.sum())} erradas, {len(s_val) - int(e_val.sum())} certas")
print(f"AURC          = {aurc(s_val, e_val):.4f}   (oficial {h2['AURC']:.4f})")
print(f"AURC aleatório = {np.mean(e_val):.4f}   (oficial {h2['AURC_aleatorio']:.4f})  <- a taxa de erro")
print(f"AURC ideal     = {aurc_ideal(e_val):.4f}   (oficial {h2['AURC_ideal']:.4f})")
print(f"G              = {ganho_g(s_val, e_val):.4f}   (oficial {h2['G']:.4f})")
# conferência: se o recalculado não bater com o oficial, o caderno para aqui com AssertionError
assert np.isclose(aurc(s_val, e_val), h2["AURC"]) and np.isclose(ganho_g(s_val, e_val), h2["G"])
assert np.isclose(np.mean(e_val), h2["AURC_aleatorio"]) and np.isclose(aurc_ideal(e_val), h2["AURC_ideal"])
print("escores das validadas:", {float(v): int((s_val == v).sum()) for v in sorted(set(s_val))})

# %%
if plt:
    n = len(s_val)
    cob = np.arange(1, n + 1) / n
    nc = n - int(e_val.sum())
    ideal = [0 if k <= nc else (k - nc) / k for k in range(1, n + 1)]
    fig, ax = plt.subplots(figsize=(6.5, 3.5))
    ax.plot(cob, curva_risco(s_val, e_val), label=f"consistência (AURC {aurc(s_val, e_val):.3f})")
    ax.axhline(np.mean(e_val), ls="--", c="gray", label=f"acaso (AURC {np.mean(e_val):.3f})")
    ax.plot(cob, ideal, ls=":", c="k", label=f"ideal (AURC {aurc_ideal(e_val):.3f})")
    ax.set_xlabel("cobertura (fração das respostas entregues)")
    ax.set_ylabel("risco esperado")
    ax.set_title("Teste: a curva da consistência quase sobre a do acaso (G = 0,05)")
    ax.legend()
    mostrar(fig, "fig_risco_cobertura.png")

# %% [markdown]
# **O teste de permutação** ("permutação: *p* = 0,32"). Se o escore não tivesse relação nenhuma com o acerto, qualquer
# embaralhamento dos rótulos certo/errado entre as respostas daria um *G* parecido com o observado. O teste embaralha os
# 41 rótulos 10.000 vezes, calcula o *G* de cada embaralhamento e conta em que fração deles o *G* saiu **maior ou igual**
# ao observado. Se essa fração (o *p*) for pequena (< 5%), o *G* observado é raro sob o acaso; aqui foi 32%: um *G*
# como 0,05 aparece toda hora por sorte.

# %%
rng = np.random.default_rng(2026)                          # mesma semente do TCC
g_obs = ganho_g(s_val, e_val)
g_perm = np.array([ganho_g(s_val, rng.permutation(e_val)) for _ in range(10_000)])
p_perm = (1 + np.sum(g_perm >= g_obs)) / (10_000 + 1)       # o +1 conta o próprio observado
print(f"G observado = {g_obs:.4f}; p da permutação = {p_perm:.4f} (oficial {h2['p_permutacao']:.4f})")
assert np.isclose(p_perm, h2["p_permutacao"])                                  # conferência

# %% [markdown]
# ---
# # Parte C — O intervalo de confiança por *bootstrap*
#
# > "Os intervalos de confiança de 95% vêm do *bootstrap*: reamostram-se as perguntas com reposição e tomam-se os
# > percentis 2,5 e 97,5 da métrica."
#
# **O problema:** a métrica foi medida em 74 perguntas, uma **amostra** de todas as perguntas possíveis. Com outras 74,
# daria outro número. Quanto ela variaria? Não dá para fazer outro gabarito mil vezes, então o *bootstrap* (Efron e
# Tibshirani, 1993) **simula** isso com as próprias 74:
# 1. **Reamostrar com reposição:** sortear 74 perguntas entre as 74, podendo repetir (algumas saem 2 ou 3 vezes, outras
#    nenhuma). É como tirar bolinhas numeradas de um saco e **devolvê-las** antes do próximo sorteio.
# 2. Recalcular a métrica nessa amostra sorteada.
# 3. Repetir $B$ = 10.000 vezes: saem 10.000 valores da métrica.
# 4. O **percentil 2,5** (o valor abaixo do qual ficam 2,5% deles) e o **97,5** são os limites do IC de 95%: os 95% do
#    meio.
#
# **Pareado:** para comparar A3 com G0, cada reamostra usa **as mesmas perguntas** nas duas configurações e calcula a
# diferença $\Delta = P(\text{A3}) - P(\text{G0})$ ali mesmo. Assim, a dificuldade de cada pergunta afeta as duas igual
# e se cancela na diferença, e o intervalo fica mais estreito.
#
# **O teste unilateral de H1:** a hipótese é de um lado só (A3 tem risco **menor**). Rejeita-se $H_0$ ao nível de 5% se
# o **percentil 5** de Δ for positivo; o *p* unilateral é a fração das reamostras com $\Delta \le 0$.
#
# **Exemplo à mão, com 5 perguntas e 3 reamostras:**

# %%
# (VP, FP) de cada pergunta em G0 e em A3: em A3, os controles barraram a errada da pergunta 2
mini_g0 = np.array([[1, 0], [0, 1], [1, 0], [0, 1], [1, 0]])
mini_a3 = np.array([[1, 0], [0, 0], [1, 0], [0, 1], [1, 0]])


def precisao(c):
    return c[..., 0].sum(axis=-1) / (c[..., 0].sum(axis=-1) + c[..., 1].sum(axis=-1))


print(f"original: P(G0) = {precisao(mini_g0):.3f}, P(A3) = {precisao(mini_a3):.3f}, "
      f"Delta = {precisao(mini_a3) - precisao(mini_g0):.3f}")
rng_mini = np.random.default_rng(7)
for b in range(3):
    idx = rng_mini.integers(0, 5, size=5)                  # 5 sorteios com reposição entre as perguntas 0..4
    d = precisao(mini_a3[idx]) - precisao(mini_g0[idx])
    print(f"reamostra {b + 1}: perguntas {idx.tolist()} -> Delta = {d:.3f}")

# %% [markdown]
# **Os números oficiais de H1, refeitos:**

# %%
c = {cfg: np.array([contagens(q, cfg) for q in TESTE], dtype=float) for cfg in ("G0", "A3")}
idx = np.random.default_rng(2026).integers(0, len(TESTE), size=(10_000, len(TESTE)))   # B x 74 sorteios


def precisao_vp_fp(c):
    return c[..., 0] / (c[..., 0] + c[..., 1])


delta = precisao_vp_fp(c["A3"].sum(0)) - precisao_vp_fp(c["G0"].sum(0))                # na amostra original
delta_boot = precisao_vp_fp(c["A3"][idx].sum(1)) - precisao_vp_fp(c["G0"][idx].sum(1))  # em cada reamostra
lo, hi, p5 = np.percentile(delta_boot, [2.5, 97.5, 5])
h1 = OFICIAL["H1_A3_vs_G0"]["P"]
print(f"Delta = {delta:.4f}  IC 95% = [{lo:.4f}; {hi:.4f}]  percentil 5 = {p5:.4f}  p = {np.mean(delta_boot <= 0):.4f}")
print(f"oficial: Delta = {h1['delta']:.4f}  IC 95% = [{h1['ic95'][0]:.4f}; {h1['ic95'][1]:.4f}]  "
      f"percentil 5 = {h1['limite_inf_unilateral_95']:.4f}  p = {h1['p_unilateral']:.4f}")
assert np.allclose([delta, lo, hi, p5, np.mean(delta_boot <= 0)],                 # conferência
                   [h1["delta"], *h1["ic95"], h1["limite_inf_unilateral_95"], h1["p_unilateral"]])
for cfg in ("G0", "A3"):                                   # o IC do risco de cada configuração (Tabela 1)
    pb = precisao_vp_fp(c[cfg][idx].sum(1))
    print(f"risco {cfg} = {1 - precisao_vp_fp(c[cfg].sum(0)):.2f}  IC 95% = "
          f"({1 - np.percentile(pb, 97.5):.2f}-{1 - np.percentile(pb, 2.5):.2f})")
    assert np.allclose(np.percentile(pb, [2.5, 97.5]), OFICIAL["configuracoes"][cfg]["P"][1:])   # conferência

# %%
if plt:
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    ax.hist(delta_boot, bins=40, color="#7fa7d9")
    ax.axvline(0, c="k", label="zero (nenhuma redução)")
    ax.axvline(lo, ls="--", c="k", label=f"IC 95%: {lo:.3f} a {hi:.3f}")
    ax.axvline(hi, ls="--", c="k")
    ax.axvline(p5, ls=":", c="crimson", label=f"percentil 5: {p5:.3f}")
    ax.legend(fontsize=8)
    ax.set_xlabel("Delta = P(A3) - P(G0) nas 10.000 reamostras")
    ax.set_title("Bootstrap pareado da redução do risco")
    mostrar(fig, "fig_bootstrap.png")

# %% [markdown]
# **Como ler "0,078 (IC 95%: 0,002 a 0,165; *p* unilateral = 0,023)":**
# - a melhor estimativa da redução do risco é 7,8 pontos percentuais;
# - os valores compatíveis com os dados vão de quase zero a 16,5 pontos;
# - só 2,3% das reamostras deram redução nula ou negativa, e o percentil 5 (0,0135) é positivo: rejeita-se $H_0$ a 5%;
# - mas o limite inferior (0,01) fica abaixo da diferença mínima de interesse (5 pontos): o efeito é
#   **estatisticamente significativo, porém modesto**, como diz a Seção 4.2.
#
# (Rigor: "95% de confiança" quer dizer que o **método** acerta 95% das vezes, isto é, intervalos feitos assim contêm o
# valor verdadeiro em 95% das amostras possíveis, e não que haja 95% de chance de o valor estar neste intervalo.)
#
# O IC do *G* (−0,23 a 0,34) sai do mesmo jeito: 5.000 reamostras das 41 respostas validadas.

# %%
rng = np.random.default_rng(2026)
gs = np.array([ganho_g(s_val[ix], e_val[ix]) for ix in rng.integers(0, len(s_val), size=(5_000, len(s_val)))])
gs = gs[~np.isnan(gs)]                                     # reamostra sem nenhum erro (ou só erros) não tem G
print(f"IC 95% do G = [{np.percentile(gs, 2.5):.3f}; {np.percentile(gs, 97.5):.3f}]  "
      f"(oficial [{h2['G_ic95'][0]:.3f}; {h2['G_ic95'][1]:.3f}])")
assert np.allclose(np.percentile(gs, [2.5, 97.5]), h2["G_ic95"])               # conferência

# %% [markdown]
# ---
# # Parte D — A calibração do τ na validação ("limiar calibrado em subconjunto disjunto do de teste")
#
# > "O limiar τ é o valor de {1/*M*, …, 1} que maximiza a F1 de A3 na validação (no empate, o maior)"
#
# Com $M = 5$, os candidatos são 0,2; 0,4; 0,6; 0,8 e 1. Para cada um, calcula-se a F1 do artefato (A3) nas 32
# perguntas da **validação** (nunca no teste). No empate, fica o **maior** τ, o mais conservador (barra mais).

# %%
f1_por_tau = {}
for tau in (0.2, 0.4, 0.6, 0.8, 1.0):
    vp = fp = fn = 0
    for q in VALIDACAO:
        d = q["decisao"]
        entrega = d["entrega"]["G1"] and q["consistencia"]["s"] >= tau - 1e-9      # A3 = validação + consistência
        certa = q["estrato"] == "A" and d["valor_julgado_gulosa"] == q["gabarito_valor"]
        vp += entrega and certa
        fp += entrega and not certa
        fn += q["estrato"] == "A" and not (entrega and certa)
    p, r, f1, _ = prf(vp, fp, fn)
    f1_por_tau[tau] = f1
    print(f"tau = {tau:.1f}: VP = {vp:2d} FP = {fp:2d} FN = {fn:2d} -> F1 = {f1:.3f}")
melhor = max(f1_por_tau.values())
empatados = [t for t, f in f1_por_tau.items() if np.isclose(f, melhor)]
print(f"\nmaior F1 = {melhor:.3f} em tau = {empatados}; no empate, fica o maior: tau = {max(empatados)}")
assert max(empatados) == LIN["parametros"]["tau"]                                # conferência: o tau congelado
