import math
import tempfile
from pathlib import Path

import numpy as np

from ahp import ahp
from corpus import fragmentar_por_artigo, registrar
from dispositivo import Dispositivo, acerto_fundamentacao, normalizar
from entropia import agrupar, entropia_normalizada, entropia_semantica, miller_madow, resposta_modal
from estatistica import (fisher_abstencao, ic_bootstrap_pareado, kappa_cohen, mcnemar_exato,
                         n_pareado, poder_por_simulacao, utilidade, wilcoxon_com_efeito)
from grafo import montar_grafo
from selecao import (aurc, aurc_aleatorio, aurc_ideal, auroc, calibrar_limiar, cobertura,
                     ganho_normalizado, risco, teste_permutacao)

# ---------- entropia ----------
grupos = [[0, 1, 2, 3], [4, 5], [6], [7]]       # p = (1/2, 1/4, 1/8, 1/8), M = 8
assert abs(entropia_semantica(grupos) - 1.75 * math.log(2)) < 1e-12
assert abs(entropia_normalizada(grupos) - 1.75 / 3) < 1e-12
print("SE =", round(entropia_semantica(grupos), 4), "SE_norm =", round(entropia_normalizada(grupos), 4))
assert entropia_normalizada([[0, 1, 2]]) == 0.0
assert abs(entropia_normalizada([[0], [1], [2], [3]]) - 1.0) < 1e-12
print("Miller-Madow =", round(miller_madow(grupos), 4))

# agrupamento com "implica" falso baseado em prazo
amostras = ["o prazo é D+2", "liquida em D+2", "o prazo é D+2", "o prazo é D+3", "liquida em D+2"]
chave_prazo = lambda s: s.split()[-1]
implica = lambda a, b: chave_prazo(a) == chave_prazo(b)
g = agrupar(amostras, implica)
assert g == [[0, 1, 2, 4], [3]], g
assert resposta_modal(g, amostras) == "o prazo é D+2"
chamadas = []
def implica_contado(a, b):
    chamadas.append((a, b)); return implica(a, b)
agrupar(amostras, implica_contado, chaves=[chave_prazo(a) for a in amostras])
print("chamadas ao juiz com pré-filtro:", len(chamadas))

# ---------- dispositivo ----------
d = normalizar("Resolução CVM nº 35, art. 5º, § 2º, inciso III")
assert d == Dispositivo("RCVM35", "5", "2", "III", None), d
assert normalizar("Res. CVM 35/2021, Art. 10-A, parágrafo único") == Dispositivo("RCVM35", "10-A", "unico", None, None)
assert normalizar("art. 7, II, alínea 'b' da Instrução CVM 555") == Dispositivo("ICVM555", "7", None, "II", "b"), normalizar("art. 7, II, alínea 'b' da Instrução CVM 555")
assert normalizar("RCVM 35 artigo 5 §2 inc. ")[:3] == ("RCVM35", "5", "2")
assert acerto_fundamentacao(["RCVM 35, art. 5, § 2º, III"], ["Resolução CVM 35, art. 5º, § 2º"]) == 1
assert acerto_fundamentacao(["RCVM 35, art. 5"], ["Resolução CVM 35, art. 5º, § 2º"]) == 0
assert acerto_fundamentacao(["RCVM 35, art. 5", "RCVM 35, art. 9"], ["RCVM 35 art. 5", "RCVM 35 art. 9"]) == 1
assert acerto_fundamentacao(["RCVM 35, art. 5"], ["RCVM 35 art. 5", "RCVM 35 art. 9"]) == 0
print("normalizador ok")

# ---------- seleção ----------
e = np.array([0, 0, 1, 0, 1, 1, 0, 0, 0, 1])
u_ideal = np.where(e == 1, 0.9, 0.1)
assert abs(aurc(u_ideal, e) - aurc_ideal(e)) < 1e-12
assert abs(ganho_normalizado(u_ideal, e) - 1.0) < 1e-12
u_const = np.zeros(10)                           # tudo empatado = ordenação aleatória
assert abs(aurc(u_const, e) - aurc_aleatorio(e)) < 1e-12
assert abs(ganho_normalizado(u_const, e)) < 1e-12
# esperança por desempate aleatório confere com média de permutações (Monte Carlo)
rng = np.random.default_rng(0)
u_emp = np.array([0, 0, 0, .3, .3, .3, .3, .6, .6, 1.0])
def aurc_ordem(ordem):
    ee = e[ordem]; k = np.arange(1, 11); return np.mean(np.cumsum(ee) / k)
mc = np.mean([aurc_ordem(np.lexsort((rng.random(10), u_emp))) for _ in range(100_000)])
assert abs(aurc(u_emp, e) - mc) < 2e-3, (aurc(u_emp, e), mc)
print("AURC empates:", round(aurc(u_emp, e), 4), "MC:", round(mc, 4))
eps = e.mean()
print("AURC* exato:", round(aurc_ideal(e), 4), "contínuo:", round(eps + (1 - eps) * math.log(1 - eps), 4))
assert cobertura(u_emp, 0.3) == 0.7 and abs(risco(u_emp, e, 0.3) - 3 / 7) < 1e-12
assert math.isnan(risco(u_emp, e, -1))

# simulação: u informativo
n = 300
e_sim = rng.binomial(1, 0.3, n)
u_sim = np.clip(rng.normal(0.35 + 0.25 * e_sim, 0.2), 0, 1)
g_obs, p = teste_permutacao(u_sim, e_sim, b=2000)
a, p_mw = auroc(u_sim, e_sim)
print(f"G = {g_obs:.3f}, p_perm = {p:.4f}, AUROC = {a:.3f}, p_MW = {p_mw:.2e}")
assert p < 0.01 and a > 0.7
g0, p0 = teste_permutacao(rng.random(n), e_sim, b=2000)
print(f"u aleatório: G = {g0:.3f}, p = {p0:.3f}")
theta = calibrar_limiar(u_sim, e_sim, risco_max=0.15)
print("θ =", round(theta, 3), "cobertura =", round(cobertura(u_sim, theta), 3), "risco =", round(risco(u_sim, e_sim, theta), 3))

# ---------- estatística ----------
ca = np.array([1, 1, 0, 0, 1, 0, 1, 0, 0, 0]); cb = np.array([1, 1, 1, 1, 1, 0, 1, 1, 0, 1])
print("McNemar:", mcnemar_exato(ca, cb))
ent = np.array([1, 1, 1, 0, 1, 0, 1, 1, 1, 1]); err = np.array([0, 1, 0, 0, 1, 1, 0, 0, 1, 0])
print("utilidade:", utilidade(ent, err, 2.0))
x = utilidade(ent, err, 2.0); y = utilidade(np.ones(10, int), err, 2.0)
print("Wilcoxon B3>B2:", wilcoxon_com_efeito(x, y), "IC:", ic_bootstrap_pareado(x, y))
print("n pareado (s_d=0.6, δ=0.15):", n_pareado(0.6, 0.15), "sem ARE:", n_pareado(0.6, 0.15, are=None),
      "bilateral sem ARE:", n_pareado(0.6, 0.15, unilateral=False, are=None))
print("poder (permutação sobre G) n=100:", poder_por_simulacao(u_sim[:60], e_sim[:60], 100, reps=100, b=200))
print("Fisher:", fisher_abstencao(30, 60, 12, 90))
print("kappa:", kappa_cohen(np.array([1, 1, 0, 1, 0, 1, 1, 0]), np.array([1, 0, 0, 1, 0, 1, 1, 1])))

# ---------- AHP ----------
A = np.array([[1, 3, 5, 3, 7, 5],
              [1/3, 1, 3, 1, 5, 3],
              [1/5, 1/3, 1, 1/3, 3, 1],
              [1/3, 1, 3, 1, 5, 3],
              [1/7, 1/5, 1/3, 1/5, 1, 1/3],
              [1/5, 1/3, 1, 1/3, 3, 1]])
w, lam, cr = ahp(A)
print("AHP pesos:", np.round(w, 3), "λmax =", round(lam, 3), "CR =", round(cr, 3))

# ---------- corpus ----------
texto = """CAPÍTULO I
Art. 1º Esta Resolução dispõe sobre intermediação.
Art. 2º Para os fins desta Resolução, considera-se:
I - cliente: ...
II - intermediário: ...
Art. 10-A. O intermediário deve manter registro.
Parágrafo único. O registro deve ser guardado por 5 anos."""
frs = fragmentar_por_artigo(texto, "RCVM35")
print([f["id"] for f in frs]); assert [f["artigo"] for f in frs] == ["1", "2", "10-A"]
with tempfile.TemporaryDirectory() as tmp:
    arq = Path(tmp) / "doc.pdf"; arq.write_bytes(b"conteudo")
    ent_m = registrar(Path(tmp) / "manifesto.jsonl", arq, "RCVM35", "CVM", "https://exemplo", "texto compilado até 2026-01-01")
    import hashlib; assert ent_m["sha256"] == hashlib.sha256(b"conteudo").hexdigest()
    print("sha256:", ent_m["sha256"][:16], "...")

# ---------- grafo ----------
import json
def j(status, resp, disp): return json.dumps({"status": status, "resposta": resp, "dispositivos": disp})
def recuperar_falso(p): return [{"id": "RCVM35-art5-0", "norma": "RCVM35", "artigo": "5", "texto": "[RCVM35, art. 5] ..."}]
def gerar_falso(p, frag, t, semente):
    if "inexistente" in p: return j("PREMISSA_FALSA", "", [])
    if "dúbia" in p: return j("RESPONDE", "prazo", [["art. 5", "art. 6", "art. 7", "art. 8"][semente % 4]])
    if "quebrada" in p: return "{nao e json"
    return j("RESPONDE", "D+2", ["RCVM 35, art. 5"])
juiz_para = lambda pergunta: (lambda a, b: a == b)
app = montar_grafo(recuperar_falso, gerar_falso, juiz_para, m=8, temperatura=1.0, theta=0.5)
for cfg in ["B0", "B1", "B2", "B3"]:
    r = app.invoke({"pergunta": "pergunta dúbia", "config": cfg})
    print(cfg, r["decisao"], round(r.get("se_norm", float('nan')), 3), "fragmentos" in r)
assert app.invoke({"pergunta": "art. inexistente", "config": "B3"})["decisao"] == "abster_gerador"
assert app.invoke({"pergunta": "json quebrada", "config": "B1"})["decisao"] == "falha_tecnica"
r = app.invoke({"pergunta": "clara", "config": "B3"})
assert r["decisao"] == "entregar" and r["se_norm"] == 0.0 and r["resposta"]["dispositivos"] == ["RCVM 35, art. 5"]

# ---------- recuperação (codificador falso: saco de palavras) ----------
from recuperacao import IndiceVetorial, recall_at_k
vocab = {}
def bow(t):
    v = np.zeros(64)
    for w in t.lower().split(): v[vocab.setdefault(w, len(vocab) % 64)] += 1
    return v + 1e-9
frs2 = [{"id": "x1", "norma": "RCVM35", "artigo": "1", "texto": "prazo de liquidacao em dois dias"},
        {"id": "x2", "norma": "RCVM35", "artigo": "2", "texto": "cadastro do cliente e suitability"}]
idx = IndiceVetorial(frs2, lambda ts: np.array([bow(t) for t in ts]), bow)
assert idx.buscar("qual o prazo de liquidacao", 1)[0]["id"] == "x1"
itens_r = [{"pergunta": "prazo de liquidacao", "recusa_esperada": False, "dispositivos_referencia": ["RCVM 35, art. 1"]},
           {"pergunta": "cadastro cliente", "recusa_esperada": False, "dispositivos_referencia": ["RCVM 35, art. 2"]},
           {"pergunta": "fora", "recusa_esperada": True, "dispositivos_referencia": []}]
assert recall_at_k(idx, itens_r, 1) == 1.0
print("recuperação ok")

# ---------- geração (cliente falso no formato do Ollama) ----------
from geracao import montar_gerador, ler
class ClienteFalso:
    def chat(self, model, messages, format, options):
        assert format["required"] == ["status", "resposta", "dispositivos"] and options["seed"] == 7
        return {"message": {"content": j("RESPONDE", "ok", ["RCVM 35, art. 1"])}}
g = montar_gerador(ClienteFalso(), "modelo", 4096)
assert ler(g("p", frs2, 0.0, 7))["status"] == "RESPONDE"
assert ler("lixo")["invalida"] is True
print("geração ok")

# ---------- conjunto ----------
from conjunto import validar_item, dividir, salvar_com_hash
props = {"A": 40, "B": 20, "C": 25, "D": 15}
itens = []
for est, q in props.items():
    for k in range(q * 3):
        itens.append({"id": f"{est}-{k:03d}", "estrato": est, "pergunta": f"pergunta {est} {k}",
                      "resposta_referencia": "", "trecho_literal": "", "recusa_esperada": est in "CD",
                      "dispositivos_referencia": (["RCVM 35, art. %d" % (k % 30 + 1)] if est == "A" else
                                                  ["RCVM 35, art. %d" % (k % 30 + 1), "RCVM 35, art. %d" % (k % 30 + 2)] if est == "B" else [])})
for it in itens: validar_item(it)
val, tes = dividir(itens, 0.3, 2026)
assert len(val) + len(tes) == len(itens) and not ({i["id"] for i in val} & {i["id"] for i in tes})
assert dividir(itens, 0.3, 2026)[0] == val            # mesma semente, mesma divisão
print("validação", len(val), "teste", len(tes), {e: sum(i["estrato"] == e for i in tes) for e in "ABCD"})
with tempfile.TemporaryDirectory() as tmp:
    h1 = salvar_com_hash(tes, Path(tmp) / "teste.jsonl"); h2 = salvar_com_hash(tes, Path(tmp) / "t2.jsonl")
    assert h1 == h2 and len(h1) == 64

# ---------- análise ponta a ponta com logs sintéticos ----------
from analisar import analisar, derivar_b3
rng2 = np.random.default_rng(1)
regs = []
for it in tes:
    resp = it["estrato"] in "AB"
    for cfg in ("B0", "B1", "B2"):
        p_ok = {"B0": .2, "B1": .55, "B2": .6}[cfg]
        if not resp:
            status = "NAO_CONSTA" if rng2.random() < (0.1 if cfg == "B0" else 0.4) else "RESPONDE"
            disp = ["RCVM 35, art. 99"]
        else:
            status = "RESPONDE" if rng2.random() > 0.05 else "NAO_CONSTA"
            ok = rng2.random() < p_ok
            disp = it["dispositivos_referencia"] if ok else ["RCVM 35, art. 77"]
        dec = "entregar" if status == "RESPONDE" else "abster_gerador"
        se = None
        if cfg == "B2":
            certo = status == "RESPONDE" and resp and disp == it["dispositivos_referencia"]
            se = float(np.clip(rng2.normal(0.2 if certo else 0.5, 0.2), 0, 1))
        regs.append({"id": it["id"], "estrato": it["estrato"], "config": cfg, "se_norm": se, "decisao": dec,
                     "resposta": {"status": status, "resposta": "", "dispositivos": disp}})
res = analisar(tes, regs, theta=0.35, custo_erro=2.0, b=2000)
for k, v in res.items(): print(k, v)
assert res["H0"]["p_permutacao"] < 0.05 and res["H0_linha"]["testar"]
b3 = derivar_b3([r for r in regs if r["config"] == "B2"], 0.35)
assert all(r["config"] == "B3" for r in b3)

# ---------- casos acrescentados pela verificação adversarial ----------
from dispositivo import normalizar_varios
casos = {
    "Resolução CVM nº 35, inciso IV do art. 3º": ("RCVM35", "3", None, "IV", None),
    "alínea b do inciso II do art. 7º da Instrução CVM 555": ("ICVM555", "7", None, "II", "b"),
    "Resolução CVM nº 35, art. 5º, § 2º, inc. III": ("RCVM35", "5", "2", "III", None),
    "Resolução CVM nº 35, art. 5º - a regra geral": ("RCVM35", "5", None, None, None),
    "Resolução CVM nº 35, art. 5º, c/c art. 6º": ("RCVM35", "5", None, None, None),
    "Resolução CVM nº 35, art. 5º-A": ("RCVM35", "5-A", None, None, None),
    "Resolução CVM nº 35, art. 5º, caput": ("RCVM35", "5", "caput", None, None),
    "§ 1º do art. 2º da Resolução CVM 35": ("RCVM35", "2", "1", None, None),
}
for c, esperado in casos.items():
    assert tuple(normalizar(c)) == esperado, (c, normalizar(c))
assert [d.artigo for d in normalizar_varios("RCVM 35, arts. 5º, 6º e 7º-A")] == ["5", "6", "7-A"]
A = acerto_fundamentacao
assert A(["RCVM 35, art. 5º, § 2º, inc. III"], ["RCVM 35, art. 5º, § 2º, inciso III"]) == 1
assert A(["RCVM 35, art. 3º, inciso V"], ["inciso IV do art. 3º da Resolução CVM nº 35"]) == 0
assert A(["RCVM 35, arts. 5º e 6º"], ["RCVM 35, art. 5º", "RCVM 35, art. 6º"]) == 1
assert A(["RCVM 35, art. 5º, § 2º"], ["RCVM 35, art. 5º, caput"]) == 0
assert A(["RCVM 35, art. 5º"], ["RCVM 35, art. 5º, caput"]) == 1      # regra declarada do caput
print("normalizador: casos de borda ok")

from selecao import curva_esperada
assert all(map(lambda x: x != x, teste_permutacao(np.arange(6.0), np.zeros(6, int), b=99)))   # (nan, nan)
u_c = np.array([0.0, 0.0, 0.1, 0.2]); e_c = np.array([0, 1, 0, 0])
assert calibrar_limiar(u_c, e_c, risco_max=0.99) == 0.2      # limites: 0,975; 0,902; 0,811
u_s = np.array([0.0] * 5 + [0.1] * 5 + [0.2] * 200); e_s = np.array([1] * 5 + [0] * 5 + [0] * 200)
assert calibrar_limiar(u_s, e_s, risco_max=0.10) == -np.inf          # θ=0 falha: PARA, mesmo que θ=0,2 passasse
rng3 = np.random.default_rng(5)
for _ in range(500):
    n3 = int(rng3.integers(2, 25)); e3 = rng3.binomial(1, rng3.random(), n3); u3 = np.round(rng3.random(n3), 1)
    c3, r3 = curva_esperada(u3, e3)
    k3 = np.arange(1, n3 + 1); ideal3 = np.maximum(0, k3 - (n3 - e3.sum())) / k3
    assert (r3 - ideal3).min() > -1e-12 and abs(r3.mean() - aurc(u3, e3)) < 1e-12
print("curva esperada >= ideal e média = AURC: ok")

frs3 = fragmentar_por_artigo("Art. 5º Regra.\nArt. 5º-A Acrescido.\nArt. 6º Outra.", "RCVM35")
assert [f["artigo"] for f in frs3] == ["5", "5-A", "6"] and len({f["id"] for f in frs3}) == 3

from executar import executar, carregar_jsonl
class AppFalso:
    def invoke(self, estado):
        return {"amostras": ["x"], "resposta": {"status": "RESPONDE"}, "decisao": "entregar"}
with tempfile.TemporaryDirectory() as tmp:
    log_p = Path(tmp) / "log.jsonl"
    executar(AppFalso(), [{"id": "A-1", "estrato": "A", "pergunta": "p"}], ["B1"], log_p, {"commit": "x"})
    with open(log_p, "a", encoding="utf-8") as f:
        f.write('{"id": "A-2", "estrato": "A", "conf')                # queda no meio da escrita
    executar(AppFalso(), [{"id": "A-1", "estrato": "A", "pergunta": "p"},
                          {"id": "A-2", "estrato": "A", "pergunta": "q"}], ["B1"], log_p, {"commit": "x"})
    assert [r["id"] for r in carregar_jsonl(log_p)] == ["A-1", "A-2"]
print("executor retoma após cauda cortada: ok")

assert ler('{"status": "RESPONDE"}')["status"] == "FALHA"
assert ler('{"status": "RESPONDE", "resposta": "r", "dispositivos": "RCVM 35, art. 5"}')["status"] == "FALHA"
class ClienteCortado:
    def chat(self, model, messages, format, options):
        return {"message": {"content": '{"status": "RESPONDE", "resp'}, "done_reason": "length"}
assert ler(montar_gerador(ClienteCortado(), "m", 4096)("p", [], 0.0, 1))["status"] == "FALHA"

for ruim in ("", "AB", "CD"):
    try:
        validar_item({**itens[0], "estrato": ruim}); raise RuntimeError("aceitou estrato inválido")
    except AssertionError:
        pass

try:
    analisar(tes, [r for r in regs if not (r["config"] == "B0" and r["id"] == tes[0]["id"])], 0.35, 2.0, b=200)
    raise RuntimeError("aceitou log incompleto")
except AssertionError:
    pass
print("validações: ok")

from grafico import figura_risco_cobertura
with tempfile.TemporaryDirectory() as tmp:
    figura_risco_cobertura(u_sim, e_sim, 0.35, str(Path(tmp) / "f.png"))
    assert (Path(tmp) / "f.png").stat().st_size > 10_000
print("figura: ok")

from analisar import sinais_base
sb = sinais_base({"amostras": ["O prazo é D+2", "o prazo é  D+2", "liquida em D+2", "D+3"],
                  "agrupamentos": [[0, 1, 2], [3]]})
assert abs(sb["lexical"] - 0.75) < 1e-12 and abs(sb["modal"] - 0.25) < 1e-12
print("linhas de base: ok")
print("TODOS OS TESTES PASSARAM")
