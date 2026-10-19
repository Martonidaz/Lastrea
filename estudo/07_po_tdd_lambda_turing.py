# %% [markdown]
# # Estudo 7 — Pesquisa operacional, TDD, cálculo lambda e Turing, aplicados ao TCC
#
# Responde às perguntas de 17 e 18/10: o que cada área traz ao TCC, medido nos dados gravados.
#
# | Parte | Área | Pergunta |
# |---|---|---|
# | A | PO: otimização multiobjetivo | qual configuração vale o tempo que custa? (fronteira de Pareto) |
# | B | PO: teoria da decisão | o τ escolhido pela F1 muda se a resposta errada custar mais? (análise de sensibilidade) |
# | C | PO: teoria das filas | quantas perguntas por hora um notebook atende? |
# | D | Engenharia de software: TDD | como os testes escritos antes guiaram o controle do papel do valor |
# | E | Cálculo lambda | os controles como funções, e por que a plataforma chama o LLM menos vezes |
# | F | Turing (1937) | por que não existe um detector geral de alucinação |
#
# **Fontes:** Hillier e Lieberman, *Introdução à pesquisa operacional* (filas e decisão); Beck, *Test-Driven
# Development: By Example* (2002); Church (1936), "A note on the Entscheidungsproblem", e Turing (1937), "On
# computable numbers", ambos nas referências do TCC; Xu, Jain e Kankanhalli (2024), "Hallucination is inevitable".
#
# Precisa de `numpy` (`matplotlib` é opcional). Os dados vêm de `..\extras\linhagem.json`; a Parte D roda o teste
# `plataforma\testes\test_papel.py`, que lê `codigo-base\dados`.

# %%
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

try:
    import matplotlib.pyplot as plt
except ImportError:
    plt = None


def raiz_tcc():
    """A pasta TCC: sobe a partir deste arquivo (ou da pasta atual, no caderno) até achar extras/linhagem.json."""
    base = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
    for pasta in (base, base.parent, Path.cwd(), Path.cwd().parent):
        if (pasta / "extras" / "linhagem.json").exists():
            return pasta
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


RAIZ = raiz_tcc()
LIN = json.loads((RAIZ / "extras" / "linhagem.json").read_text(encoding="utf-8"))
TESTE = [q for q in LIN["perguntas"] if q["conjunto"] == "teste"]
VALIDACAO = [q for q in LIN["perguntas"] if q["conjunto"] == "validacao"]
NOMES = {"B0": "LLM", "G0": "RAG", "G1": "RAG+V", "A1": "RAG+C", "A3": "RAG+C+V"}
print(len(TESTE), "perguntas no teste,", len(VALIDACAO), "na validação")

# %% [markdown]
# ---
# # Parte A — Fronteira de Pareto: risco, revocação e tempo
#
# Na PO, quando há mais de um objetivo (aqui, **menos risco**, **mais revocação** e **menos tempo**), não existe
# uma única "melhor" configuração. Uma configuração **domina** outra se é tão boa quanto ela em todos os objetivos
# e melhor em pelo menos um. As que ninguém domina formam a **fronteira de Pareto**: escolher entre elas é uma
# troca, não um erro.
#
# O tempo de cada configuração sai das chamadas gravadas (cada chamada tem os seus segundos):
# - LLM: só a chamada sem a base;
# - RAG e RAG+V: a resposta gulosa (que inclui ler o contexto);
# - RAG+C e RAG+C+V: a gulosa e as 5 amostras;
# - RAG+C+V na plataforma: as amostras só quando a validação aprovou (o curto-circuito da Parte E).

# %%
def segundos(q, execucao, amostra):
    return next(c["segundos"] for c in q["chamadas"] if c["execucao"] == execucao and c["amostra"] == amostra)


def tempo(q, cfg):
    gulosa = segundos(q, "rag", -1)
    amostras = sum(segundos(q, "rag", a) for a in range(5))
    if cfg == "B0":
        return segundos(q, "sem_base", -1)
    if cfg in ("G0", "G1"):
        return gulosa
    if cfg == "A3*":                                       # a plataforma: amostras só se a validação aprovou
        return gulosa + amostras * q["decisao"]["entrega"]["G1"]
    return gulosa + amostras


def medidas(qs, cfg):
    chave = cfg.rstrip("*")
    entregues = sum(q["decisao"]["entrega"][chave] for q in qs)
    certas = sum(q["decisao"]["entrega"][chave] and q["decisao"]["acerto"][chave] for q in qs)
    n_a = sum(q["estrato"] == "A" for q in qs)
    return {"risco": (entregues - certas) / entregues, "revocacao": certas / n_a,
            "tempo": float(np.mean([tempo(q, cfg) for q in qs]))}


CONFIGS = ["B0", "G0", "G1", "A1", "A3", "A3*"]
TAB = {c: medidas(TESTE, c) for c in CONFIGS}


def domina(a, b):
    """a domina b: risco <=, revocação >=, tempo <=, e estritamente melhor em pelo menos um."""
    pior_em_nada = a["risco"] <= b["risco"] and a["revocacao"] >= b["revocacao"] and a["tempo"] <= b["tempo"]
    melhor_em_algo = a["risco"] < b["risco"] or a["revocacao"] > b["revocacao"] or a["tempo"] < b["tempo"]
    return pior_em_nada and melhor_em_algo


print(f"{'configuração':24s} {'risco':>6s} {'revoc.':>7s} {'s/perg.':>8s}  dominada por")
for c in CONFIGS:
    rotulo = NOMES[c.rstrip('*')] + (" (plataforma)" if c.endswith("*") else "")
    por = [NOMES[o.rstrip('*')] + ("*" if o.endswith("*") else "") for o in CONFIGS if o != c and domina(TAB[o], TAB[c])]
    print(f"{rotulo:24s} {TAB[c]['risco']:6.3f} {TAB[c]['revocacao']:7.3f} {TAB[c]['tempo']:8.1f}  {', '.join(por) or '—'}")

# %% [markdown]
# Leitura: pelo critério estrito, só o RAG+C+V do experimento é dominado, pela versão da plataforma (mesmo risco
# e mesma revocação, menos tempo: é o curto-circuito da Parte E). O resto é troca, e o preço da consistência
# aparece: RAG+C tem 0,011 de risco a menos que RAG por 55% a mais de tempo, e RAG+C+V (plataforma) tem 0,015 a
# menos que RAG+V por 31% a mais (*p* = 0,38: a diferença nem é significativa). É a conclusão da Seção 4.2 com o
# custo à vista: na produção, a configuração eficiente seria RAG+V, e a consistência só compensaria se os erros
# do modelo variassem entre as amostras (confabulação), o que não acontece com o contexto recuperado.

# %%
if plt:
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    for c in CONFIGS:
        if c == "B0":
            continue                                       # o LLM sozinho (risco 0,89) achataria o gráfico
        m = TAB[c]
        ax.scatter(m["tempo"], m["risco"], s=40)
        ax.annotate(NOMES[c.rstrip('*')] + (" (plataforma)" if c.endswith("*") else ""), (m["tempo"], m["risco"]),
                    textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.set_xlabel("tempo médio por pergunta (s, CPU)")
    ax.set_ylabel("risco (erradas ÷ entregues)")
    ax.set_title("Risco contra tempo no teste: mais embaixo e mais à esquerda é melhor")
    mostrar(fig, "fig_pareto.png")

# %% [markdown]
# ---
# # Parte B — Custo esperado e análise de sensibilidade do τ
#
# A F1 pesa igual a precisão e a revocação. Numa corretora, uma resposta errada com citação (pode virar
# orientação errada a um cliente) custa mais que uma abstenção (o assessor procura a resposta). A teoria da
# decisão troca a F1 por um **custo esperado**:
#
# $$\text{custo}(\tau) = r \cdot FP(\tau) + Abst_A(\tau)$$
#
# em que $FP$ são as respostas erradas entregues, $Abst_A$ as abstenções em perguntas que tinham resposta (o
# estrato A), e *r* quantas abstenções valem uma resposta errada. Escolhe-se o τ de menor custo. A **análise de sensibilidade**
# pergunta: a escolha muda quando *r* muda? Só se pode fazer isso na **validação**, como o TCC fez com a F1.

# %%
TAUS = (0.2, 0.4, 0.6, 0.8, 1.0)
N_A_VAL = sum(q["estrato"] == "A" for q in VALIDACAO)


def contagens(tau):
    """VP, FP e abstenções no estrato A do artefato (validação + consistência >= τ) na validação."""
    vp = fp = abst_a = 0
    for q in VALIDACAO:
        s = q["consistencia"]["s"]
        entrega = q["decisao"]["entrega"]["G1"] and s is not None and s >= tau - 1e-9
        certa = entrega and q["decisao"]["acerto"]["G1"]
        vp += certa
        fp += entrega and not certa
        abst_a += q["estrato"] == "A" and not entrega
    return vp, fp, abst_a


for tau in TAUS:
    vp, fp, abst_a = contagens(tau)
    p, r_ = vp / (vp + fp), vp / N_A_VAL
    print(f"τ = {tau}: VP = {vp}, FP = {fp}, abstenções no A = {abst_a}, F1 = {2 * p * r_ / (p + r_):.3f}")
print()
for r in (1, 2, 3, 5, 10):
    custos = {tau: r * contagens(tau)[1] + contagens(tau)[2] for tau in TAUS}
    menor = min(custos.values())
    escolhido = max(t for t in TAUS if custos[t] == menor)       # no empate, o maior (a mesma regra do TCC)
    print(f"errada = {r:2d} abstenções: custos {list(custos.values())} -> τ = {escolhido}")

# %% [markdown]
# Leitura: na validação, nenhum limiar barrou resposta errada (FP = 7 em todos), então aumentar o peso da errada
# não muda nada, e o τ é sempre 0,4. A escolha **resiste ao critério**: é a frase que entrou na Seção 4.2. O
# mesmo fato diz algo menos confortável: na validação, a consistência só barrou respostas certas.
#
# ---
# # Parte C — Teoria das filas: quantas perguntas por hora?
#
# Um notebook na CPU atende uma pergunta por vez. No modelo **M/M/1** (chegadas aleatórias, tempo de atendimento
# aleatório, um atendente), com λ perguntas chegando por hora e μ atendidas por hora:
# - ocupação: $\rho = \lambda / \mu$ (precisa ser menor que 1, senão a fila cresce sem limite);
# - tempo médio de quem pergunta, esperando e sendo atendido: $W = 1 / (\mu - \lambda)$, em horas.
#
# μ sai do tempo médio da Parte A: $\mu = 3600 / \text{segundos por pergunta}$.

# %%
for c in ("G1", "A3", "A3*"):
    mu = 3600 / TAB[c]["tempo"]
    rotulo = NOMES[c.rstrip('*')] + (" (plataforma)" if c.endswith("*") else "")
    partes = []
    for lam in (5, 10, 20, 30):
        if lam < mu:
            partes.append(f"λ={lam}: ρ={lam / mu:.2f}, W={60 / (mu - lam):.1f} min")
        else:
            partes.append(f"λ={lam}: ρ={lam / mu:.2f}, a fila cresce sem limite")
    print(f"{rotulo:22s} μ = {mu:.1f}/h | " + " | ".join(partes))

# %% [markdown]
# Leitura: com o artefato completo, um notebook atende menos de 27 perguntas por hora; com 30 por hora, a fila
# nunca esvazia. É a resposta para "isso aguenta uma corretora?": a Cerebras recebe 15 mil perguntas por dia.
# O caminho é mais processadores (μ maior, ou vários atendentes, M/M/c) ou menos trabalho por pergunta (RAG+V,
# o curto-circuito, um contexto menor).
#
# ---
# # Parte D — TDD: os testes escritos antes do controle
#
# No TDD (Beck, 2002), o ciclo é **vermelho → verde → refatorar**: escreve-se um teste que falha, o código mínimo
# que o faz passar e, com os testes de guarda, melhora-se o código. Aqui, os testes vieram dos **erros reais**:
#
# 1. **Vermelho:** `test_papel.py` lista os erros "valor de outra pergunta" que o controle tem de barrar (com a
#    regra que deve barrar cada um) e exige que as respostas certas continuem passando. Sem o controle, falha.
# 2. **Verde:** `papel.py` implementa as três regras até tudo passar.
# 3. **Refatorar com guarda:** duas correções vieram dos testes de regressão: "mercado à vista de ações" e
#    "operações em bolsa" são o mesmo assunto; "salário mínimo" não é um "mínimo" que a pergunta pede.
#
# O TDD não melhora a precisão sozinho: ele transforma cada erro conhecido em uma meta verificável e impede que a
# correção de um caso quebre outro. Os números abaixo são de **desenvolvimento** (as regras foram escritas
# olhando estes erros); o efeito de verdade só se mede num conjunto novo de perguntas (Estudo 6).

# %%
teste_papel = RAIZ / "plataforma" / "testes" / "test_papel.py"
if teste_papel.exists() and (RAIZ / "codigo-base" / "dados" / "gold" / "unidades.jsonl").exists():
    r = subprocess.run([sys.executable, str(teste_papel)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=str(RAIZ))
    print(r.stdout[-1800:] if r.returncode == 0 else "o teste falhou:\n" + (r.stdout + r.stderr)[-1500:])
    assert r.returncode == 0
else:
    print("Parte D pulada: falta a plataforma ou os dados do codigo-base nesta pasta.")

# %% [markdown]
# ---
# # Parte E — Cálculo lambda: os controles como funções
#
# O cálculo lambda (Church) só tem duas operações: **criar** uma função (λx. corpo) e **aplicar** uma função a um
# argumento. Até os valores lógicos são funções. Em Python, `lambda` é exatamente isso:

# %%
VERDADEIRO = lambda a: lambda b: a                         # λa.λb.a: dos dois, escolhe o primeiro
FALSO = lambda a: lambda b: b                              # λa.λb.b: escolhe o segundo
E = lambda p: lambda q: p(q)(p)                            # λp.λq.p q p: se p é verdadeiro, vale q; senão, p
para_bool = lambda p: p(True)(False)
print("E(V, V) =", para_bool(E(VERDADEIRO)(VERDADEIRO)), "| E(V, F) =", para_bool(E(VERDADEIRO)(FALSO)),
      "| E(F, V) =", para_bool(E(FALSO)(VERDADEIRO)))

# %% [markdown]
# Repare em `E(FALSO)(q)`: o resultado é `FALSO` **sem olhar o q**. É a avaliação preguiçosa do "e": se o
# primeiro termo é falso, o segundo nem é calculado. A decisão do artefato é um "e" de controles,
# entrega = V(x) ∧ C(x), e C(x) custa 5 chamadas ao LLM. A plataforma calcula V primeiro e só pede as amostras
# se V aprovou. Nas 106 perguntas:

# %%
todas = LIN["perguntas"]
respondeu_e_passou_v = sum(q["decisao"]["entrega"]["G1"] for q in todas)
experimento = 6 * len(todas)                               # sempre a gulosa e as 5 amostras
plataforma = len(todas) + 5 * respondeu_e_passou_v         # a gulosa sempre; as amostras só depois de V
print(f"experimento: {experimento} chamadas; plataforma: {len(todas)} + 5 × {respondeu_e_passou_v} = {plataforma}")

# %% [markdown]
# As decisões são as mesmas (o teste da plataforma confere as 106 × 4), porque V ∧ C = C ∧ V; só muda o custo.
#
# A segunda ideia do cálculo lambda é a **função pura**: o mesmo argumento dá sempre o mesmo resultado, sem
# efeito escondido. O *pipeline* do TCC foi escrito assim (cada camada é função da anterior), e é isso que
# permite conferir pelo conteúdo: se as unidades são as mesmas, o *hash* é o mesmo, e os índices também.

# %%
unidades = [u["id"] for u in LIN["unidades"]] if "unidades" in LIN else []
h1 = hashlib.sha256("\n".join(sorted(unidades)).encode()).hexdigest()[:12]
h2 = hashlib.sha256("\n".join(sorted(unidades)).encode()).hexdigest()[:12]
print(f"{len(unidades)} unidades; o mesmo conteúdo dá o mesmo hash: {h1} == {h2} -> {h1 == h2}")

# %% [markdown]
# ---
# # Parte F — Turing (1937): por que não existe um detector geral de alucinação
#
# Turing definiu o que é calcular com uma máquina mínima: uma fita de símbolos, uma cabeça que lê e escreve, e
# uma tabela de regras "(estado, símbolo lido) → (símbolo a escrever, movimento, próximo estado)". Esta soma 1 a
# um número binário:

# %%
REGRAS = {                                                 # (estado, lido) -> (escreve, move, próximo)
    ("direita", "0"): ("0", +1, "direita"), ("direita", "1"): ("1", +1, "direita"),
    ("direita", "_"): ("_", -1, "soma"),                   # achou o fim: volta para somar
    ("soma", "1"): ("0", -1, "soma"),                      # 1 + 1 = 0, "vai um"
    ("soma", "0"): ("1", 0, "fim"), ("soma", "_"): ("1", 0, "fim"),
}


def rodar(fita, estado="direita", pos=0):
    fita = list(fita)
    while estado != "fim":
        if pos < 0:
            fita.insert(0, "_")
            pos = 0
        if pos >= len(fita):
            fita.append("_")
        escreve, move, estado = REGRAS[(estado, fita[pos])]
        fita[pos] = escreve
        pos += move
    return "".join(fita).strip("_")


for n in ("1011", "111", "0"):
    print(f"{n} (= {int(n, 2)}) + 1 -> {rodar(n)} (= {int(rodar(n), 2)})")

# %% [markdown]
# O resultado central do artigo é um **limite**. Suponha um programa `para(p, x)` que sempre responda, em tempo
# finito, se o programa `p` termina com a entrada `x`. Monte então:
#
# ```python
# def contrario(p):
#     if para(p, p):        # se p termina quando recebe a si mesmo...
#         while True: pass  # ...fique em laço para sempre
#     return                # senão, termine
# ```
#
# `contrario(contrario)` termina? Se `para` disser que sim, ele entra em laço; se disser que não, ele termina. As
# duas respostas estão erradas, então `para` não pode existir. É o argumento da diagonal. Turing usou a mesma
# ideia para provar que não há procedimento geral que decida se um enunciado da lógica de primeira ordem é
# válido (o *Entscheidungsproblem*); Church provou o mesmo com o cálculo lambda, e Turing mostrou, no apêndice,
# que os dois modelos calculam exatamente as mesmas coisas.
#
# **O que isso tem a ver com o TCC.** Conferir se uma frase da fonte sustenta uma resposta, em geral, é pelo
# menos tão difícil quanto decidir se um enunciado decorre de premissas: não há regra que resolva todos os casos.
# Xu, Jain e Kankanhalli (2024) provam, com um argumento do mesmo tipo, que um LLM não consegue eliminar a
# alucinação. Por isso o TCC fez duas escolhas que a Seção 4.3 explica:
# 1. **perguntas de resposta curta**, em que conferir se reduz a comparar valores normalizados, o que um programa
#    decide sempre e rápido;
# 2. **abstenção**, quando a conferência não aprova: como não dá para garantir acerto, garante-se a honestidade.
#
# O controle do papel do valor (Parte D) vive dentro desse limite: pega 16 dos 20 erros conhecidos, e os outros 4
# precisam de mais contexto do que regras alcançam.
