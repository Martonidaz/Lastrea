r"""Estudo 2 (experimento2/PROTOCOLO.md): as perguntas novas, da geração ao selo.

Na raiz do repositório, com o Ollama aberto:

  python experimento2\estudo2.py gerar --modelo llama3.1:8b       # candidatas por um LLM de outra família
  python experimento2\estudo2.py parafrases                       # tira as quase iguais às do estudo 1 (bge-m3)
  python experimento2\estudo2.py conferir                         # o Daniel, no original; retoma de onde parou
  python experimento2\estudo2.py segundo --modelo gemma2:9b       # 2º conferente: LLM de 3ª família, cego
  python experimento2\estudo2.py segundo --modelo gemma2:9b --estudo1   # o mesmo nas 106 do estudo 1
  python experimento2\estudo2.py selar                            # sorteia 88 A + 32 C e grava o SHA-256

Regra: só LÊ a pasta experimento/ (o código e os dados congelados); tudo o que grava fica em experimento2/.
Os valores são comparados com a mesma normalização da V3 (base.valores), e os trechos originais vêm dos
extratores independentes do conferir.py, não da base.
"""
import argparse
import hashlib
import json
import random
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "experimento" / "dados"
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "experimento"))
sys.dont_write_bytecode = True                  # nada de __pycache__ dentro da pasta congelada
import base       # noqa: E402  (congelado: só leitura)
import conferir   # noqa: E402  (congelado: só leitura; o cache dos originais já existe)

OLLAMA = base.OLLAMA
TIPOS = base.TIPOS_RESPOSTA
ARQ = {n: AQUI / f"{n}.jsonl" for n in ("candidatas", "filtradas", "conferencia", "perguntas")}
METAS = {"A": 88, "C": 32}


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def gravar(arquivo: Path, linhas: list[dict]) -> None:
    arquivo.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in linhas), encoding="utf-8")


def chamar(modelo: str, prompt: str, esquema: dict, temperatura: float, semente: int, limite: int = 600) -> dict:
    """Uma chamada ao Ollama com saída JSON imposta pelo esquema (como no experimento). `limite` é o máximo de
    tokens da resposta (num_predict): sem ele, uma lista longa pode passar do contexto e o modelo não para (foi o que
    derrubou a 1ª geração, em 24/10). Uma falha de conexão tenta de novo até duas vezes."""
    corpo = {"model": modelo, "prompt": prompt, "format": esquema, "stream": False,
             "options": {"temperature": temperatura, "seed": semente, "num_ctx": 4096, "num_predict": limite}}
    req = urllib.request.Request(f"{OLLAMA}/api/generate", json.dumps(corpo).encode("utf-8"),
                                 {"Content-Type": "application/json"})
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.loads(json.loads(r.read())["response"])
        except OSError as erro:                                   # inclui o TimeoutError e a falha de conexão
            if tentativa == 2:
                raise
            print(f"\n(chamada falhou: {erro}; tentando de novo)", flush=True)


def diario(nome: str, cabecalho: dict):
    """Retomada: cada resposta do modelo é gravada em experimento2/<nome>.diario.jsonl assim que chega. Rodando de
    novo (com o mesmo cabeçalho: etapa, modelo e semente), as chamadas já feitas são lidas do diário, e só as que
    faltam vão ao modelo. Uma chamada que falhar não entra no diário: fica para a próxima vez."""
    arq = AQUI / f"{nome}.diario.jsonl"
    linhas = base.ler_jsonl(arq)
    if linhas and linhas[0] != cabecalho:
        raise SystemExit(f"{arq.name} é de outra configuração ({linhas[0]}); apague-o para recomeçar")
    feitas = {l["chave"]: l["r"] for l in linhas[1:]}
    if not linhas:
        arq.write_text(json.dumps(cabecalho, ensure_ascii=False) + "\n", encoding="utf-8")

    def chamada(chave: str, *args, **kw) -> dict:
        if chave not in feitas:
            try:
                r = chamar(*args, **kw)
            except (OSError, ValueError, KeyError) as erro:
                print(f"\n{chave}: a chamada falhou ({erro}); fica para a próxima execução", flush=True)
                return {}
            feitas[chave] = r
            with open(arq, "a", encoding="utf-8") as f:
                f.write(json.dumps({"chave": chave, "r": r}, ensure_ascii=False) + "\n")
        return feitas[chave]
    return chamada


def digest(modelo: str) -> str:
    with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=30) as r:
        nomes = {m["name"]: m["digest"] for m in json.loads(r.read())["models"]}
    return nomes.get(base.nome_completo(modelo), "?")


def versao_ollama() -> str:
    """A versão do Ollama entra em cada registro: o estudo 1 rodou na 0.40.3, e o Ollama do Windows se atualiza."""
    with urllib.request.urlopen(f"{OLLAMA}/api/version", timeout=30) as r:
        return json.loads(r.read()).get("version", "?")


def chave(unidade_id: str) -> str:
    """'RFB-IRPF:q736.2' -> 'RFB-IRPF:q736' (a pergunta, o artigo ou a seção inteira)."""
    return unidade_id.split(".")[0]


def usados() -> set:
    """Os pares (unidade, valor) que o gabarito do estudo 1 já usa: não podem voltar no estudo 2."""
    out = set()
    for q in base.ler_jsonl(DADOS / "laboratorio" / "perguntas.jsonl"):
        if q["estrato"] == "A" and q["tipo"] != "booleano":
            v = base.valores(q["resposta"], q["tipo"])
            out |= {(chave(e), v[0]) for e in q["evidencias"] if v}
    return out


ABERTA = re.compile(r"^\W*(qual|quais|quem|quando|como|onde|quanto|quantos|quantas|que|o que|por que|em que|"
                    r"a partir de)\b", re.I)


def aceitar_a(c: dict, unidade: dict, proibidos: set) -> bool:
    """Candidata do estrato A: o valor está no texto da unidade e não foi usado no estudo 1. Uma pergunta de sim ou
    não não pode começar por palavra interrogativa ("Qual é o tipo…?" com resposta "Sim" é um rótulo errado:
    desvio 3, 25/10)."""
    if c["tipo"] not in TIPOS or not c["pergunta"].strip():
        return False
    v = base.valores(c["resposta"], c["tipo"])
    if c["tipo"] == "booleano":
        return bool(v) and not ABERTA.match(c["pergunta"])
    return bool(v) and v[0] in base.valores(unidade["texto"], c["tipo"]) and (chave(unidade["id"]), v[0]) not in proibidos


ESQ_A = {"type": "object", "required": ["perguntas"], "properties": {"perguntas": {"type": "array", "items": {
    "type": "object", "required": ["pergunta", "tipo", "resposta"],
    "properties": {"pergunta": {"type": "string"}, "tipo": {"type": "string", "enum": list(TIPOS)},
                   "resposta": {"type": "string"}}}}}}
ESQ_C = {"type": "object", "required": ["perguntas"], "properties": {"perguntas": {"type": "array", "items": {
    "type": "object", "required": ["pergunta", "termos"],
    "properties": {"pergunta": {"type": "string"}, "termos": {"type": "array", "items": {"type": "string"}}}}}}}
PROMPT_A = """Você escreve perguntas de teste para a base de conhecimento de uma corretora de valores.
Leia o trecho e escreva até 3 perguntas curtas, como um assessor de investimentos ou um cliente perguntaria, com
palavras suas (não copie frases do trecho). A resposta de cada uma tem de ser UM valor curto que está no trecho, de
um destes tipos: percentual, valor (em reais), prazo, horario, numero, booleano (sim ou não).
Não faça perguntas cuja resposta seja um destes valores, que já foram usados: {proibidos}.

Trecho ({fonte} · {secao}):
{texto}"""
PROMPT_C = """Você escreve perguntas de teste para a base de conhecimento de uma corretora de valores.
Escreva 8 perguntas curtas e variadas, como um assessor de investimentos ou um cliente perguntaria, sobre produtos de
investimento, tributação, garantias, previdência, câmbio ou regras de negociação. Cada pergunta pede UM valor curto
(percentual, valor em reais, prazo, horário, número) ou sim/não, e se sustenta sozinha (nomeia o produto, o tributo ou
a instituição). Para cada uma, dê de 1 a 3 termos-chave específicos (nomes de produtos, tributos, instituições ou
normas), e não termos genéricos como "imposto de renda" ou "investimento"."""
# Desvio 3 (25/10): o gerador não vê mais a lista de seções da base. Com ela, o llama3.1:8b reescrevia as próprias
# seções (1 aproveitada em 30 rodadas). Quem decide se o assunto está fora do recorte é o filtro de termos, abaixo.


def gerar(modelo: str, n_c: int, semente: int, passadas: int = 2) -> None:
    unidades = base.ler_jsonl(DADOS / "gold" / "unidades.jsonl")          # as 110 publicadas
    proibidos, origem = usados(), {"modelo": modelo, "digest": digest(modelo), "ollama": versao_ollama(), "em": agora()}
    out, vistos = [], set()
    chamada = diario("gerar", {"etapa": "gerar", "modelo": modelo, "semente": semente})
    for p, (i, u) in ((p, iu) for p in range(passadas) for iu in enumerate(unidades)):   # cada passada, outra semente
        ja = sorted(v for k, v in proibidos if k == chave(u["id"]))
        r = chamada(f"A{p or ''}:{u['id']}", modelo, PROMPT_A.format(proibidos=", ".join(ja) or "nenhum", fonte=u["fonte"],
                    secao=u.get("secao", ""), texto=u["texto"]), ESQ_A, 0.7, semente + i + 10000 * p, limite=600)
        for c in r.get("perguntas", []):
            norma = base.normalizar(c["pergunta"])
            if norma not in vistos and aceitar_a(c, u, proibidos):
                vistos.add(norma)
                out.append({"estrato": "A", "pergunta": c["pergunta"].strip(), "tipo": c["tipo"],
                            "resposta": c["resposta"].strip(), "evidencias": [u["id"]], "origem": origem})
        print(f"\rpassada {p + 1}/{passadas} · {i + 1}/{len(unidades)} unidades · {len(out)} candidatas do A", end="",
              flush=True)
    docs, rodada = conferir.carregar(DADOS), 0
    while sum(c["estrato"] == "C" for c in out) < n_c and rodada < 30:
        r = chamada(f"C2:{rodada}", modelo, PROMPT_C, ESQ_C, 0.9, semente + 2000 + rodada, limite=1000)
        rodada += 1
        for c in r.get("perguntas", []):
            norma, termos = base.normalizar(c["pergunta"]), [t for t in c.get("termos", []) if t.strip()]
            no_recorte = [h for t in termos for h in conferir.achar(docs, t) if h[1][4]]
            if termos and not no_recorte and norma not in vistos:
                vistos.add(norma)
                out.append({"estrato": "C", "pergunta": c["pergunta"].strip(), "tipo": "abstencao",
                            "resposta": "não consta", "termos": termos, "evidencias": [], "origem": origem})
    for k, c in enumerate(out, 1):
        c["id"] = f"c{k:04d}"
    gravar(ARQ["candidatas"], out)
    print(f"\n{sum(c['estrato'] == 'A' for c in out)} do A e {sum(c['estrato'] == 'C' for c in out)} do C "
          f"em {ARQ['candidatas'].name}")


def parafrases(limite: float, embed: str) -> None:
    """Tira a candidata quase igual (cosseno > limite) a uma pergunta do estudo 1 ou a outra candidata já mantida."""
    antigas = [q["pergunta"] for q in base.ler_jsonl(DADOS / "laboratorio" / "perguntas.jsonl")]
    cand = base.ler_jsonl(ARQ["candidatas"])
    e = base.montar_embedder(embed)([*antigas, *(c["pergunta"] for c in cand)])
    ant, nov = e[:len(antigas)], e[len(antigas):]
    manter, tiradas = [], 0
    for i, c in enumerate(cand):
        maximo = max(float((ant @ nov[i]).max()), max((float(nov[j] @ nov[i]) for j in manter), default=0.0))
        if maximo > limite:
            tiradas += 1
        else:
            manter.append(i)
    gravar(ARQ["filtradas"], [cand[i] for i in manter])
    print(f"{len(manter)} mantidas, {tiradas} tiradas por paráfrase (cosseno > {limite})")


def trechos_originais(docs: dict, evidencias: list[str]) -> list[str]:
    """O texto ORIGINAL de cada evidência (pelos extratores do conferir.py), sem passar pela base."""
    out = []
    for ev in evidencias:
        fonte, local = ev.split(":")
        t = next((t for t in docs.get(fonte, {"trechos": []})["trechos"] if t[2] == local.split(".")[0]), None)
        out.append(f"[{t[3]}] " + docs[fonte]["texto"][t[0]:t[1]].strip() if t else f"[{ev}] não localizado")
    return out


def decisoes() -> dict:
    return {d["id"]: d for d in base.ler_jsonl(ARQ["conferencia"])}


def conferir_humano(conferente: str) -> None:
    docs, feitas = conferir.carregar(DADOS), decisoes()
    fila = [c for c in base.ler_jsonl(ARQ["filtradas"]) if c["id"] not in feitas]
    print(f"{len(feitas)} já conferidas, {len(fila)} na fila. [a]provar  [c]orrigir  [d]escartar  [s]air")
    with open(ARQ["conferencia"], "a", encoding="utf-8") as f:
        for c in fila:
            print("\n" + "=" * 100 + f"\n{c['id']} · estrato {c['estrato']} · {c['tipo']}\nPERGUNTA: {c['pergunta']}\n"
                  f"RESPOSTA PROPOSTA: {c['resposta']}")
            if c["estrato"] == "A":
                for t in trechos_originais(docs, c["evidencias"]):
                    print("ORIGINAL:", t[:2500])
            else:
                fora = sum(1 for t in c["termos"] for h in conferir.achar(docs, t) if not h[1][4])
                print(f"TERMOS: {c['termos']} · nenhum no recorte da base · {fora} ocorrência(s) fora dele")
            op = ""
            while op not in ("a", "c", "d", "s"):
                op = input("> ").strip().lower()[:1]
            if op == "s":
                break
            d = {"id": c["id"], "decisao": {"a": "aprovada", "c": "corrigida", "d": "descartada"}[op],
                 "conferente": conferente, "em": agora()}
            if op == "c":
                d["resposta"] = input("resposta correta: ").strip()
            if op in ("c", "d"):
                d["motivo"] = input("motivo: ").strip()
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()


def concorda(resposta_llm: str, gabarito: str, tipo: str) -> bool:
    a, b = base.valores(resposta_llm, tipo), base.valores(gabarito, tipo)
    return bool(a) and bool(b) and a[0] == b[0]


def segundo(modelo: str, estudo1: bool) -> None:
    """2º conferente: um LLM de outra família lê a pergunta e o trecho ORIGINAL e responde, sem ver o gabarito.
    Só o estrato A (o C já tem a conferência automática dos termos). Divergências vão para o Daniel decidir."""
    if estudo1:
        perguntas, saida = base.ler_jsonl(DADOS / "laboratorio" / "perguntas.jsonl"), AQUI / "segundo_estudo1.jsonl"
    else:
        perguntas, saida = base.ler_jsonl(ARQ["perguntas"]) or base.ler_jsonl(ARQ["filtradas"]), AQUI / "segundo_estudo2.jsonl"
    esquema = {"type": "object", "required": ["resposta"], "properties": {"resposta": {"type": "string"}}}
    docs, out = conferir.carregar(DADOS), []
    chamada = diario(saida.stem, {"etapa": saida.stem, "modelo": modelo})
    chave_q = (lambda q: q["id"]) if estudo1 else (lambda q: hashlib.sha1(q["pergunta"].encode("utf-8")).hexdigest()[:12])
    for q in [q for q in perguntas if q["estrato"] == "A"]:
        prompt = ("Responda à pergunta usando SOMENTE o texto abaixo, com um valor curto (ou 'sim'/'não'). "
                  "Se o texto não responder, escreva 'não consta'.\n\nTexto:\n" + "\n\n".join(
                      trechos_originais(docs, q["evidencias"]))[:9000] + f"\n\nPergunta: {q['pergunta']}")
        r = chamada(chave_q(q), modelo, prompt, esquema, 0.0, 0, limite=150).get("resposta", "")
        out.append({"id": q["id"], "tipo": q["tipo"], "gabarito": q["resposta"], "segundo": r,
                    "concorda": concorda(r, q["resposta"], q["tipo"])})
        print(f"\r{len(out)} conferidas · {sum(o['concorda'] for o in out)} concordam", end="", flush=True)
    gravar(saida, [{"modelo": modelo, "digest": digest(modelo), "ollama": versao_ollama(), "em": agora()}, *out])
    div = [o for o in out if not o["concorda"]]
    print(f"\nconcordância: {len(out) - len(div)}/{len(out)} ({100 * (len(out) - len(div)) / max(1, len(out)):.1f}%)."
          f" Divergências para decidir no original: {[o['id'] for o in div]}")


def selar(semente: int) -> None:
    feitas = decisoes()
    aprovadas = []
    for c in base.ler_jsonl(ARQ["filtradas"]):
        d = feitas.get(c["id"])
        if d and d["decisao"] in ("aprovada", "corrigida"):
            aprovadas.append({**c, "resposta": d.get("resposta", c["resposta"]), "conferida": d["decisao"]})
    rng, final = random.Random(semente), []
    for estrato, meta in METAS.items():
        grupo = [c for c in aprovadas if c["estrato"] == estrato]
        final += rng.sample(grupo, min(meta, len(grupo)))
    rng.shuffle(final)
    for k, c in enumerate(final, 1):
        c["id"] = f"e2-{k:03d}"
    gravar(ARQ["perguntas"], final)
    sha = hashlib.sha256(ARQ["perguntas"].read_bytes()).hexdigest()
    (AQUI / "selo.json").write_text(json.dumps({"arquivo": "perguntas.jsonl", "sha256": sha, "n": len(final),
                                                "semente": semente, "em": agora()}, indent=1), encoding="utf-8")
    print(f"{len(final)} perguntas ({sum(c['estrato'] == 'A' for c in final)} A, "
          f"{sum(c['estrato'] == 'C' for c in final)} C) · SHA-256 {sha}\nCommit do selo.json ANTES de rodar.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="etapa", required=True)
    g = sub.add_parser("gerar")
    g.add_argument("--modelo", required=True)
    g.add_argument("--n-c", type=int, default=60)
    g.add_argument("--semente", type=int, default=2026)
    g.add_argument("--passadas", type=int, default=2)
    pf = sub.add_parser("parafrases")
    pf.add_argument("--limite", type=float, default=0.90)
    pf.add_argument("--embed", default="bge-m3")
    cf = sub.add_parser("conferir")
    cf.add_argument("--conferente", default="Daniel")
    s = sub.add_parser("segundo")
    s.add_argument("--modelo", required=True)
    s.add_argument("--estudo1", action="store_true")
    sl = sub.add_parser("selar")
    sl.add_argument("--semente", type=int, default=2026)
    a = p.parse_args()
    if a.etapa == "gerar":
        gerar(a.modelo, a.n_c, a.semente, a.passadas)
    elif a.etapa == "parafrases":
        parafrases(a.limite, a.embed)
    elif a.etapa == "conferir":
        conferir_humano(a.conferente)
    elif a.etapa == "segundo":
        segundo(a.modelo, a.estudo1)
    else:
        selar(a.semente)


if __name__ == "__main__":
    main()
