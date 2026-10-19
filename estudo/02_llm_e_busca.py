# %% [markdown]
# # Estudo 2 — Como o LLM escolhe as palavras (2.1) e como a busca acha os trechos (2.2)
#
# Responde aos pontos da revisão sobre: decodificação gulosa e temperatura; BM25 e a busca lexical; a busca densa
# (vetores, cosseno, norma 1 e produto interno); o bge-m3; a fusão recíproca de posições (RRF), variável por variável;
# e por que a recuperação não elimina a alucinação.
#
# Precisa de `numpy` (o código-base do TCC já usa). O `matplotlib` é opcional: sem ele, os gráficos são pulados.

# %%
import json                                    # lê o linhagem.json
import math                                    # exp, log
import re                                      # expressões regulares
import unicodedata                             # tirar acentos
from collections import Counter                # contar termos
from pathlib import Path

import numpy as np                             # vetores e sorteios

try:
    import matplotlib.pyplot as plt            # opcional: gráficos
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
        get_ipython()                          # só existe dentro do Jupyter/VS Code
        plt.show()
    except NameError:
        fig.savefig(nome, dpi=120, bbox_inches="tight")
        plt.close(fig)
        print(f"(gráfico salvo em {nome})")


LIN = carregar_linhagem()
PERG = {q["id"]: q for q in LIN["perguntas"]}
UNID = {u["id"]: u for u in LIN["unidades"]}

# %% [markdown]
# ---
# # Parte A — 2.1: "escolhendo a cada passo o mais provável (decodificação gulosa, ou temperatura zero) ou uma amostra"
#
# **Token** é o pedaço de texto com que o modelo trabalha (uma palavra, parte de uma palavra, um número, uma
# pontuação). O LLM escreve **um token por vez**. A cada passo ele dá uma **nota** (*logit*) para cada token possível
# e transforma as notas em **probabilidades** com a função *softmax*:
#
# $$p_i = \frac{e^{z_i/T}}{\sum_j e^{z_j/T}}$$
#
# Lendo símbolo por símbolo:
# - $z_i$ é a nota do token $i$ (pode ser negativa); $T$ é a **temperatura**;
# - $e \approx 2{,}718$ é o número de Euler; $e^{x}$ (exponencial) transforma qualquer número num número **positivo**, e
#   nota maior vira número maior;
# - $\sum_j$ é a soma sobre todos os tokens; dividir pela soma faz as probabilidades somarem 1.
#
# Depois, o modelo **escolhe** um token:
# - **decodificação gulosa** (*greedy*): pega sempre o de maior probabilidade. Não tem sorteio: a mesma entrada dá a
#   mesma saída. É o que acontece com **temperatura zero** (no Ollama, `temperature = 0`).
# - **amostragem**: sorteia um token de acordo com as probabilidades. Aí a **temperatura** controla a dispersão:
#   - $T < 1$ (como 0,7) acentua as diferenças: o favorito fica ainda mais provável;
#   - $T = 1$ usa as probabilidades originais;
#   - $T > 1$ achata: tokens improváveis ganham chance.
#
# **Exemplo à mão**, dois tokens com notas 2 e 1:
# - $T = 1$: $e^2 = 7{,}389$ e $e^1 = 2{,}718$; soma $= 10{,}107$; probabilidades $0{,}731$ e $0{,}269$.
# - $T = 0{,}5$: as notas viram $2/0{,}5 = 4$ e $1/0{,}5 = 2$; $e^4 = 54{,}598$ e $e^2 = 7{,}389$; probabilidades
#   $0{,}881$ e $0{,}119$.
# - $T = 2$: as notas viram $1$ e $0{,}5$; $e^1 = 2{,}718$ e $e^{0{,}5} = 1{,}649$; probabilidades $0{,}622$ e $0{,}378$.
# - $T \to 0$: a probabilidade do favorito vai a 1: é a gulosa.

# %%
def softmax(notas, T):
    """Probabilidades a partir das notas, com temperatura T (T > 0)."""
    z = np.array(notas, dtype=float) / T         # divide cada nota pela temperatura
    z = z - z.max()                              # truque numérico: subtrair o maior não muda o resultado
    ez = np.exp(z)                               # exponencial de cada nota
    return ez / ez.sum()                         # divide pela soma: as probabilidades somam 1


for T in (1, 0.5, 2, 0.05):                      # confere o exemplo à mão
    print(f"T = {T:<4} probabilidades = {np.round(softmax([2, 1], T), 3)}")

# %% [markdown]
# Agora um exemplo **ilustrativo** (as notas são inventadas; o TCC não lê as notas internas do modelo): a pergunta do
# p104 e quatro respostas candidatas. A gulosa pega sempre a de maior nota. As 5 amostras com $T = 0{,}7$ usam as
# sementes 2027 a 2031, como no TCC; a semente fixa torna o sorteio **reproduzível** (rodar de novo dá o mesmo).

# %%
candidatos = ["20%", "17,5%", "22,5%", "15%"]
notas = [2.0, 2.4, 0.5, 0.2]                     # inventadas: o modelo "prefere" 17,5% (o erro sistemático do p104)

print("gulosa (T = 0):", candidatos[int(np.argmax(notas))])          # argmax = posição da maior nota
for T in (0.7, 1.0, 2.0):
    p = softmax(notas, T)
    print(f"T = {T}: " + "  ".join(f"{c} {x:.2f}" for c, x in zip(candidatos, p)))

p = softmax(notas, 0.7)
amostras = [candidatos[np.random.default_rng(s).choice(len(p), p=p)] for s in range(2027, 2032)]
print("5 amostras com T = 0,7 (sementes 2027-2031):", amostras)

# %%
if plt:
    fig, ax = plt.subplots(figsize=(7, 3))
    largura = 0.25
    for k, T in enumerate((0.7, 1.0, 2.0)):
        ax.bar(np.arange(4) + (k - 1) * largura, softmax(notas, T), largura, label=f"T = {T}")
    ax.set_xticks(range(4), candidatos)
    ax.set_ylabel("probabilidade")
    ax.set_title("A temperatura achata ou acentua as probabilidades")
    ax.legend()
    mostrar(fig, "fig_temperatura.png")

# %% [markdown]
# **Ligação com o TCC:** a resposta **entregue** é a gulosa (temperatura 0, semente 2026); as 5 amostras (temperatura
# 0,7, sementes 2027 a 2031) só servem para o controle de consistência (Estudo 3). Se o modelo está "em dúvida" entre
# dois valores, as amostras discordam; se ele "prefere" com folga um valor errado, as amostras repetem o erro.
#
# ("Pesos quantizados em cerca de quatro *bits*", no mesmo parágrafo: cada um dos cerca de 3 bilhões de números do modelo é
# guardado com 4 *bits*, isto é, 16 níveis possíveis, em vez de 16 *bits*. O modelo fica cerca de 4 vezes menor,
# perto de 2 GB, e cabe num computador comum, com pequena perda de precisão.)
#
# ---
# # Parte B — 2.2: a busca lexical e o BM25
#
# > "A busca lexical ordena os trechos pelos termos em comum com a pergunta, ponderados pela raridade e pelo tamanho do
# > trecho, como no BM25"
#
# O BM25 dá uma nota para cada trecho, somando a contribuição de cada termo da pergunta que aparece nele. Três ideias:
# 1. **Raridade (IDF):** um termo que aparece em poucos trechos ("extrato") separa mais do que um que aparece em quase
#    todos ("dia"). Vale mais.
# 2. **Frequência com saturação:** repetir o termo no trecho ajuda, mas cada repetição ajuda menos que a anterior.
# 3. **Tamanho:** a mesma ocorrência vale mais num trecho curto do que num longo (no longo, o termo pode estar lá por
#    acaso).
#
# $$\text{BM25}(q, d) = \sum_{t \in q} \text{IDF}(t)\cdot\frac{f(t,d)\,(k_1+1)}{f(t,d) + k_1\left(1 - b + b\,\frac{|d|}{\text{med}}\right)}$$
#
# $$\text{IDF}(t) = \ln\!\left(1 + \frac{N - n(t) + 0{,}5}{n(t) + 0{,}5}\right)$$
#
# Lendo símbolo por símbolo:
# - $q$ é a pergunta e $d$ um trecho; $t \in q$ é "cada termo $t$ da pergunta" (depois de tirar acentos, maiúsculas e
#   palavras vazias como "de", "a", "que");
# - $f(t,d)$: quantas vezes $t$ aparece em $d$;
# - $|d|$: quantos termos $d$ tem; $\text{med}$: a média de termos por trecho na base (82,4 no TCC);
# - $N$: quantos trechos há na base (110); $n(t)$: em quantos trechos $t$ aparece;
# - $k_1 = 1{,}2$ controla a saturação; $b = 0{,}75$ controla o peso do tamanho;
# - $\ln$ é o logaritmo natural: $\ln x$ é o expoente que faz $e^{\ln x} = x$ (ex.: $\ln 1 = 0$, $\ln e = 1$).
#
# (Este IDF tem o "1 +" dentro do logaritmo, como no Lucene, para nunca ficar negativo; a versão clássica de Robertson e
# Zaragoza não tem e pode ficar negativa para termos muito comuns.)
#
# ## Exemplo à mão
#
# Base com 3 trechos, já em termos: d1 = [resgate, tesouro, dois, dias, uteis] (5 termos); d2 = [imposto, renda,
# resgate] (3); d3 = [imposto, acoes, imposto, fundos] (4). Pergunta: "imposto de renda" → termos [imposto, renda].
#
# 1. $N = 3$; $\text{med} = (5+3+4)/3 = 4$.
# 2. "imposto" está em 2 trechos: $\text{IDF} = \ln(1 + (3-2+0{,}5)/(2+0{,}5)) = \ln 1{,}6 = 0{,}4700$.
#    "renda" está em 1: $\text{IDF} = \ln(1 + (3-1+0{,}5)/(1+0{,}5)) = \ln 2{,}6667 = 0{,}9808$ (mais rara, vale o dobro).
# 3. **d2** ($|d| = 3$): tamanho $1 - 0{,}75 + 0{,}75 \times 3/4 = 0{,}8125$; cada termo aparece 1 vez:
#    $1 \times 2{,}2 / (1 + 1{,}2 \times 0{,}8125) = 2{,}2/1{,}975 = 1{,}1139$.
#    Nota $= 0{,}4700 \times 1{,}1139 + 0{,}9808 \times 1{,}1139 = 0{,}5235 + 1{,}0926 = 1{,}6161$.
# 4. **d3** ($|d| = 4$): tamanho $= 1$; "imposto" 2 vezes: $2 \times 2{,}2/(2 + 1{,}2) = 1{,}375$.
#    Nota $= 0{,}4700 \times 1{,}375 = 0{,}6463$.
# 5. **d1**: nenhum termo da pergunta; nota 0.
#
# Ordem: d2 > d3 > d1. O d3 repete "imposto", mas o d2 ganha porque tem também "renda", o termo raro.

# %%
K1, B = 1.2, 0.75                                            # os parâmetros do TCC


def bm25(pergunta, trechos):
    """Nota BM25 de cada trecho (lista de termos) para a pergunta (lista de termos)."""
    N = len(trechos)                                         # quantos trechos há na base
    med = sum(len(d) for d in trechos) / N                   # média de termos por trecho
    n = Counter(t for d in trechos for t in set(d))          # n(t): em quantos trechos cada termo aparece
    notas = []
    for d in trechos:
        f = Counter(d)                                       # f(t, d): quantas vezes cada termo aparece em d
        nota = 0.0
        for t in set(pergunta):
            if f[t] == 0:
                continue                                     # termo ausente não contribui
            idf = math.log(1 + (N - n[t] + 0.5) / (n[t] + 0.5))
            tam = 1 - B + B * len(d) / med                   # correção pelo tamanho do trecho
            nota += idf * f[t] * (K1 + 1) / (f[t] + K1 * tam)
        notas.append(nota)
    return notas


base_mini = [["resgate", "tesouro", "dois", "dias", "uteis"],
             ["imposto", "renda", "resgate"],
             ["imposto", "acoes", "imposto", "fundos"]]
for i, nota in enumerate(bm25(["imposto", "renda"], base_mini), 1):
    print(f"d{i}: {nota:.4f}")

# %% [markdown]
# **Saturação e tamanho, em números.** A tabela mostra o fator de frequência $f(k_1+1)/(f + k_1 \cdot \text{tam})$:
# cada repetição acrescenta menos, e o teto é $k_1 + 1 = 2{,}2$; e a mesma ocorrência vale mais em trecho curto.

# %%
print("f (vezes no trecho):  ", "  ".join(f"{f:5d}" for f in (1, 2, 3, 5, 10, 100)))
print("fator (trecho médio): ", "  ".join(f"{f * 2.2 / (f + 1.2):5.2f}" for f in (1, 2, 3, 5, 10, 100)))
for rotulo, razao in (("metade da média", 0.5), ("igual à média", 1.0), ("o dobro da média", 2.0)):
    tam = 1 - B + B * razao
    print(f"1 ocorrência num trecho com tamanho {rotulo:17}: fator {2.2 / (1 + 1.2 * tam):.3f}")

# %% [markdown]
# ## O mesmo cálculo com os dados reais do TCC (pergunta p076)
#
# A célula abaixo refaz o BM25 do TCC **inteiro**, com as 110 unidades publicadas, e confere com as notas gravadas na
# hora da busca. As funções `normalizar` e `termos` são cópias das do `base.py`.

# %%
PARADAS = set("a o e de da do das dos em no na nos nas um uma uns umas para por com sem que se ao aos as os "
              "ou como qual quais quanto quanta e eh ser sao foi pelo pela pelos pelas sua seu suas seus "
              "isso este esta esse essa ele ela eles elas nao mais muito ja tem ter ha".split())


def normalizar(s):
    """Minúsculas, sem acento e com espaços simples: a forma em que tudo é comparado."""
    s = s.replace("º", "o").replace("°", "o").replace("ª", "a")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")   # tira acentos
    return re.sub(r"\s+", " ", s.lower()).strip()


def termos(texto):
    """Os termos que o BM25 conta: palavras e números, sem as palavras vazias."""
    return [t for t in re.findall(r"[a-z0-9]+(?:[.,][0-9]+)*", normalizar(texto)) if t not in PARADAS]


gold = [u for u in LIN["unidades"] if u["camada"] == "gold"]                 # as 110 unidades publicadas
trechos = [termos(u["cabecalho"] + "\n" + u["conteudo"]) for u in gold]    # o que foi indexado
q = PERG["p076"]
print("pergunta:", q["pergunta"])
print("termos da pergunta:", termos(q["pergunta"]))
notas = bm25(termos(q["pergunta"]), trechos)
ordem = sorted(range(len(gold)), key=lambda i: -notas[i])[:5]
gravadas = {b["id"]: b["nota"] for b in q["busca"]["bm25"]}
print(f"\nN = {len(gold)}, média de termos = {sum(map(len, trechos)) / len(trechos):.1f}")
for pos, i in enumerate(ordem, 1):
    print(f"{pos}. {gold[i]['id']:12} nota calculada {notas[i]:7.3f} | gravada no TCC {gravadas[gold[i]['id']]:7.3f}")
    assert round(notas[i], 3) == gravadas[gold[i]["id"]]                       # conferência

# %% [markdown]
# E a conta termo a termo da 1ª colocada (TD:s13.1), igual à do exemplo à mão. Repare: (1) "dia" e "util" aparecem
# duas vezes na pergunta, mas contam uma vez só (o código usa o **conjunto** de termos da pergunta); (2) termos que não
# estão em nenhuma unidade ("10h", "horas", "aparece") têm $n(t) = 0$ e não contribuem; (3) "feita" existe na base,
# mas não neste trecho.

# %%
d = trechos[[u["id"] for u in gold].index("TD:s13.1")]
f, N, med = Counter(d), len(trechos), sum(map(len, trechos)) / len(trechos)
n = Counter(t for tr in trechos for t in set(tr))
total = 0.0
print(f"|d| = {len(d)} termos; tamanho = 1 - 0,75 + 0,75 x {len(d)}/{med:.1f} = {1 - B + B * len(d) / med:.4f}")
for t in dict.fromkeys(termos(q["pergunta"])):                # termos da pergunta, sem repetir, na ordem
    if f[t] == 0:                                            # o termo não está neste trecho
        motivo = "não está em nenhum trecho da base" if n[t] == 0 else "não está neste trecho"
        print(f"  {t:10} n(t) = {n[t]:3d}  f = 0  -> {motivo}: não contribui")
        continue
    idf = math.log(1 + (N - n[t] + 0.5) / (n[t] + 0.5))
    parcela = idf * f[t] * (K1 + 1) / (f[t] + K1 * (1 - B + B * len(d) / med))
    total += parcela
    print(f"  {t:10} n(t) = {n[t]:3d}  IDF = {idf:.4f}  f = {f[t]}  parcela = {parcela:.3f}")
print(f"nota total = {total:.3f}")

# %% [markdown]
# ---
# # Parte C — 2.2: a busca densa, vetores e cosseno
#
# > "a densa representa pergunta e trechos como vetores e os ordena pelo cosseno, que, com vetores de norma 1, é o
# > produto interno, e acha o mesmo sentido em outras palavras"
#
# **Vetor** é uma lista de números, como $(3, 4)$, que dá para desenhar como uma seta saindo da origem. Um modelo de
# *embeddings* (o bge-m3) transforma um texto num vetor de 1.024 números, de modo que **textos de sentido parecido viram
# setas que apontam para direções parecidas**.
#
# - **Produto interno**: $a \cdot b = a_1 b_1 + a_2 b_2 + \dots$ (multiplica posição a posição e soma).
# - **Norma** (comprimento da seta): $\|a\| = \sqrt{a_1^2 + a_2^2 + \dots}$ (Pitágoras).
# - **Cosseno** do ângulo entre as setas: $\cos(a,b) = \dfrac{a \cdot b}{\|a\|\,\|b\|}$. Vale 1 se apontam para o
#   mesmo lado, 0 se são perpendiculares (sentidos sem relação) e $-1$ se são opostas.
# - **Norma 1**: se as duas setas têm comprimento 1, o denominador é $1 \times 1$ e o cosseno **é** o produto interno.
#   Por isso o código do TCC faz só `self.e @ q` (todos os produtos internos de uma vez): os vetores do bge-m3 já vêm
#   com norma 1.
#
# **Exemplo à mão:** $a = (3, 4)$ e $b = (4, 3)$.
# 1. $a \cdot b = 3 \times 4 + 4 \times 3 = 24$.
# 2. $\|a\| = \sqrt{9 + 16} = 5$ e $\|b\| = 5$.
# 3. $\cos(a, b) = 24 / (5 \times 5) = 0{,}96$: quase a mesma direção.
# 4. Com $c = (-4, 3)$: $a \cdot c = -12 + 12 = 0$, logo $\cos = 0$: perpendiculares.
# 5. Normalizando (dividindo cada vetor pela norma): $a' = (0{,}6;\ 0{,}8)$, $b' = (0{,}8;\ 0{,}6)$, e
#    $a' \cdot b' = 0{,}48 + 0{,}48 = 0{,}96$: o mesmo cosseno, só com o produto interno.

# %%
a, b, c = np.array([3.0, 4.0]), np.array([4.0, 3.0]), np.array([-4.0, 3.0])


def cosseno(x, y):
    return float(x @ y / (np.linalg.norm(x) * np.linalg.norm(y)))   # @ é o produto interno no numpy


print("a.b =", a @ b, "| |a| =", np.linalg.norm(a), "| cos(a,b) =", cosseno(a, b), "| cos(a,c) =", cosseno(a, c))
a1, b1 = a / np.linalg.norm(a), b / np.linalg.norm(b)                # norma 1
print("normalizados:", a1, b1, "| produto interno =", round(float(a1 @ b1), 4))

# %% [markdown]
# **Por que "acha o mesmo sentido em outras palavras".** Um brinquedo com 3 dimensões que **nós** batizamos (num
# *embedding* real, as 1.024 dimensões não têm nome): [imposto, prazo, garantia]. A pergunta e o trecho d1 não têm
# nenhuma palavra em comum, e mesmo assim ficam próximos, porque falam do mesmo assunto. O BM25 daria nota 0 ao d1.

# %%
frases = {"pergunta: quanto pago de imposto no resgate?": [0.90, 0.30, 0.00],
          "d1: alíquota regressiva de IR sobre o ganho": [0.95, 0.20, 0.00],
          "d2: liquidação em D+1 após a venda": [0.10, 0.95, 0.00],
          "d3: o FGC cobre até R$ 250 mil por pessoa": [0.00, 0.10, 0.95]}
vetores = {k: np.array(v) / np.linalg.norm(v) for k, v in frases.items()}   # norma 1, como no bge-m3
pergunta = vetores.pop("pergunta: quanto pago de imposto no resgate?")
for k, v in sorted(vetores.items(), key=lambda kv: -(kv[1] @ pergunta)):
    print(f"{float(v @ pergunta):.3f}  {k}")

# %% [markdown]
# ---
# # Parte D — o bge-m3 (agora no glossário)
#
# O **bge-m3** (CHEN et al., 2024) é o modelo de *embeddings* do TCC: transforma cada texto num vetor de **1.024
# números**. O "M3" do nome resume três "multi":
# - **multi-linguality**: treinado em mais de 100 idiomas, inclusive o português;
# - **multi-functionality**: produz vetores densos (os do TCC), pesos por palavra (uma busca lexical aprendida) e
#   vetores por *token*; o TCC usa só o denso;
# - **multi-granularity**: aceita de frases curtas a documentos longos.
#
# No TCC ele roda no Ollama, também só na CPU, e o *digest* (identificador do arquivo do modelo) fica registrado, para
# a busca ser reproduzível.
#
# ---
# # Parte E — 2.2: a fusão recíproca de posições (RRF), variável por variável
#
# $$\text{RRF}(d) = \sum_{\ell \in \mathcal{L}} \frac{1}{k + r_\ell(d)}$$
#
# - $d$: um trecho candidato (uma unidade).
# - $\mathcal{L}$ (um "L" caligráfico): o **conjunto das listas** ordenadas que serão fundidas. No TCC, duas: a do
#   BM25 e a da densa.
# - $\ell \in \mathcal{L}$: lê-se "ℓ pertence a $\mathcal{L}$", isto é, "cada uma das listas".
# - $r_\ell(d)$: a **posição** (*rank*) de $d$ na lista $\ell$, contando de 1 (1 = primeiro lugar).
# - $\sum_{\ell \in \mathcal{L}}$: soma uma parcela por lista; se $d$ não está numa lista, ela não soma nada.
# - $k = 60$: uma constante fixa.
#
# **Por que a posição, e não a nota?** As notas não se comparam: o BM25 deu 19,14 à TD:s13.1, e o cosseno vai de −1 a 1.
# Somar as duas daria peso quase total ao BM25. A posição tem a mesma escala nas duas listas.
#
# **Por que "$k = 60$ atenua o peso das primeiras posições"?** Compare as parcelas com $k = 0$ e com $k = 60$:

# %%
print("posição:            ", "  ".join(f"{r:8d}" for r in range(1, 6)), "     10")
for k in (0, 60):
    print(f"parcela com k = {k:2d}: ", "  ".join(f"{1 / (k + r):8.5f}" for r in range(1, 6)), f"{1 / (k + 10):8.5f}")
print(f"\n1º lugar vale {(1 / 1) / (1 / 2):.2f}x o 2º com k = 0, e só {(1 / 61) / (1 / 62):.3f}x com k = 60")

# %% [markdown]
# Com $k = 0$, ser 1º numa única lista vale o dobro de ser 2º: uma lista sozinha decide. Com $k = 60$, as parcelas
# ficam quase iguais, e o que pesa é **aparecer bem nas duas listas**: a concordância entre os métodos.
#
# **Exemplo à mão.** BM25 = [X, A, Y] e densa = [B, C, Y].
# - $k = 0$: X = 1/1 = 1; B = 1/1 = 1; Y = 1/3 + 1/3 = 0,667. Vencem X e B, cada um 1º numa lista só.
# - $k = 60$: X = 1/61 = 0,016393; B = 0,016393; Y = 1/63 + 1/63 = 0,031746. **Vence Y**, o 3º nas duas.

# %%
def rrf(listas, k=60):
    """Cópia do base.rrf: nota(d) = soma de 1/(k + posição), posição a partir de 1; empate -> ordem do id."""
    nota = {}
    for lista in listas:
        for pos, d in enumerate(lista, 1):
            nota[d] = nota.get(d, 0.0) + 1.0 / (k + pos)
    return sorted(nota.items(), key=lambda par: (-par[1], par[0]))


for k in (0, 60):
    print(f"k = {k:2d}:", [(d, round(v, 6)) for d, v in rrf([["X", "A", "Y"], ["B", "C", "Y"]], k)])

# %% [markdown]
# **Com os dados reais do p076.** A unidade com a resposta (TD:s13.1) foi 1ª no BM25, mas só 5ª na densa; a TD:s13.2
# foi 2ª e 3ª. Pela concordância, a TD:s13.2 ficou em 1º na híbrida e virou o **T1** do contexto. Guarde isso para a
# Parte F.

# %%
busca = PERG["p076"]["busca"]
l_bm25 = [b["id"] for b in busca["bm25"]]                     # as 20 primeiras do BM25
l_densa = busca["densa"]                                      # as 20 primeiras da densa
fundida = rrf([l_bm25, l_densa])
gravada = {h["id"]: h for h in busca["hibrida"]}
for pos, (d, v) in enumerate(fundida[:5], 1):
    h = gravada[d]
    print(f"{pos}. {d:11} BM25 {h['pos_bm25']:>2}º, densa {h['pos_densa']:>2}º: "
          f"1/(60+{h['pos_bm25']}) + 1/(60+{h['pos_densa']}) = {v:.6f} (gravado: {h['rrf']:.6f})")
    assert round(v, 6) == h["rrf"] and pos == h["pos"]                         # conferência

# %% [markdown]
# ---
# # Parte F — "A recuperação não elimina a alucinação: o modelo pode ser desviado por um trecho que trata de outro assunto"
#
# A busca acertou no p076: a unidade com a resposta (18h) estava no contexto, como T2. Mas o contexto também tinha
# **outros horários, de outras regras**: o T1 fala do **resgate** (9h30 às 13h), o T3 do horário de funcionamento (9h30
# às 18h). A pergunta tem "a partir de que horas", e o modelo pegou "9h30", que responde a outra pergunta. É a distração
# por contexto irrelevante de Shi et al. (2023). Veja onde o 9h30 aparece:

# %%
q = PERG["p076"]
rotulo = {c["id"]: c["rotulo"] for c in q["contexto"]}
print("contexto:", [(c["rotulo"], c["id"]) for c in q["contexto"]])
print("resposta do modelo:", q["chamadas"][0]["resposta"], "citando", q["chamadas"][0]["citacao"], "| gabarito:", q["gabarito"])
for uid, spans in q["marcas"]["resposta"].items():            # onde o valor respondido aparece no contexto
    texto = UNID[uid]["conteudo"]
    for ini, fim in spans:
        print(f"  {rotulo[uid]} ({uid}): ...{texto[max(0, ini - 70):fim + 40]}...".replace("\n", " / "))

# %% [markdown]
# Aqui a V3 salvou: o modelo citou o T2, e o 9h30 não está no T2. No p104 (Estudo 1, A12), o valor errado estava no
# **próprio** trecho citado, e nada barrou. É por isso que a recuperação, sozinha, não basta.
