r"""Estudo 3 (academic/research/study3/PROTOCOLO.md): as perguntas novas de um terceiro gerador, da geração ao selo,
e o segundo conferente nas 106 do estudo 1.

Em C:\Lastrea\lastrea, com o venv ativo e o Ollama aberto (os modelos: ollama pull gemma2:9b, ollama pull mistral:7b):

  python academic\research\study3\estudo3.py gerar                # candidatas pelo modelo do papel "gerar" (gemma2:9b)
  python academic\research\study3\estudo3.py parafrases           # tira as quase iguais às dos estudos 1 e 2 (bge-m3)
  python academic\research\study3\estudo3.py conferir             # o Daniel, no original; retoma de onde parou
  python academic\research\study3\estudo3.py segundo              # 2º conferente, cego: o modelo do papel "conferir"
  python academic\research\study3\estudo3.py segundo --estudo1    # o mesmo nas 106 do estudo 1 (o gabarito não muda)
  python academic\research\study3\estudo3.py selar                # sorteia 88 A + 32 C e grava o SHA-256

O modelo de cada etapa vem dos papéis escolhidos no painel (Operação › Configuração; data/modelos.json): "gerar"
para o gerar, "conferir" para o segundo. --modelo troca só nesta execução (e fica registrado em cada arquivo).

Regra: só LÊ a pasta congelada (lastrea/frozen_experiment: o código e os dados do estudo 1) e as perguntas do estudo 2
(academic/research/study2); tudo o que grava fica nesta pasta (ou na de LASTREA_ESTUDO3_PASTA, nos testes).
A lógica é a do estudo 2 (academic/research/study2/estudo2.py, congelado no ramo dele), com três mudanças: os
caminhos do repositório achatado; os modelos dos papéis; e a exclusão dos fatos e das paráfrases dos DOIS estudos.
"""
import argparse
import hashlib
import json
import os
import random
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]                     # C:\Lastrea\lastrea, a raiz do repositório
EXP = RAIZ / "frozen_experiment"
DADOS = EXP / "dados"
ESTUDO2 = RAIZ / "academic" / "research" / "study2"
AQUI = Path(os.environ.get("LASTREA_ESTUDO3_PASTA") or Path(__file__).resolve().parent)
sys.path[:0] = [str(EXP), str(RAIZ.parent)]
sys.dont_write_bytecode = True                  # nada de __pycache__ dentro da pasta congelada
import base       # noqa: E402  (congelado: só leitura)
import conferir   # noqa: E402  (congelado: só leitura; o cache dos originais já existe)

# o base.py congelado chama "localhost"; no Windows, ele tenta primeiro o IPv6, que o Ollama não escuta, e cada chamada
# esperava ~4 s a mais (os 25,9 s de conexão por pergunta do estudo 1; ADR-0018). Aqui, o endereço direto
OLLAMA = base.OLLAMA.replace("localhost", "127.0.0.1")
TIPOS = base.TIPOS_RESPOSTA
ARQ = {n: AQUI / f"{n}.jsonl" for n in ("candidatas", "filtradas", "conferencia", "perguntas")}
METAS = {"A": 88, "C": 32}


def modelo_do_papel(papel: str) -> str:
    """O modelo que o engenheiro escolheu no painel para este papel (data/modelos.json), ou o padrão."""
    from lastrea.configuration import carregar
    from lastrea.serving.models import roles
    return roles.ler(roles.ARQUIVO(carregar()))[papel]


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def gravar(arquivo: Path, linhas: list[dict]) -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in linhas), encoding="utf-8")


def chamar(modelo: str, prompt: str, esquema: dict, temperatura: float, semente: int, limite: int = 600) -> dict:
    """Uma chamada ao Ollama com saída JSON imposta pelo esquema. `limite`: o máximo de tokens da resposta. Uma falha
    de conexão tenta de novo até duas vezes."""
    corpo = {"model": modelo, "prompt": prompt, "format": esquema, "stream": False,
             "options": {"temperature": temperatura, "seed": semente, "num_ctx": 4096, "num_predict": limite}}
    req = urllib.request.Request(f"{OLLAMA}/api/generate", json.dumps(corpo).encode("utf-8"),
                                 {"Content-Type": "application/json"})
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.loads(json.loads(r.read())["response"])
        except OSError as erro:
            if tentativa == 2:
                raise
            print(f"\n(chamada falhou: {erro}; tentando de novo)", flush=True)


def diario(nome: str, cabecalho: dict):
    """Retomada: cada resposta do modelo vai para <nome>.diario.jsonl assim que chega; rodando de novo com o mesmo
    cabeçalho, só as chamadas que faltam vão ao modelo. Uma chamada que falhar fica para a próxima vez."""
    arq = AQUI / f"{nome}.diario.jsonl"
    linhas = base.ler_jsonl(arq)
    if linhas and linhas[0] != cabecalho:
        raise SystemExit(f"{arq.name} é de outra configuração ({linhas[0]}); apague-o para recomeçar")
    feitas = {l["chave"]: l["r"] for l in linhas[1:]}
    if not linhas:
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(json.dumps(cabecalho, ensure_ascii=False) + "\n", encoding="utf-8")

    def chamada(chave_: str, *args, **kw) -> dict:
        if chave_ not in feitas:
            try:
                r = chamar(*args, **kw)
            except (OSError, ValueError, KeyError) as erro:
                print(f"\n{chave_}: a chamada falhou ({erro}); fica para a próxima execução", flush=True)
                return {}
            feitas[chave_] = r
            with open(arq, "a", encoding="utf-8") as f:
                f.write(json.dumps({"chave": chave_, "r": r}, ensure_ascii=False) + "\n")
        return feitas[chave_]
    return chamada


def digest(modelo: str) -> str:
    with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=30) as r:
        nomes = {m["name"]: m["digest"] for m in json.loads(r.read())["models"]}
    return nomes.get(base.nome_completo(modelo), "?")


def versao_ollama() -> str:
    with urllib.request.urlopen(f"{OLLAMA}/api/version", timeout=30) as r:
        return json.loads(r.read()).get("version", "?")


def chave(unidade_id: str) -> str:
    """'RFB-IRPF:q736.2' -> 'RFB-IRPF:q736' (a pergunta, o artigo ou a seção inteira)."""
    return unidade_id.split(".")[0]


def perguntas_dos_outros_estudos() -> list[dict]:
    """As 106 do estudo 1 e as do estudo 2 (a lista selada, se já existe; senão, as filtradas e as candidatas)."""
    estudo2 = next((base.ler_jsonl(ESTUDO2 / f) for f in ("perguntas.jsonl", "filtradas.jsonl", "candidatas.jsonl")
                    if (ESTUDO2 / f).exists()), [])
    return [*base.ler_jsonl(DADOS / "laboratorio" / "perguntas.jsonl"), *estudo2]


def usados() -> set:
    """Os pares (unidade, valor) que os estudos 1 e 2 já usam: não podem voltar no estudo 3."""
    out = set()
    for q in perguntas_dos_outros_estudos():
        if q.get("estrato") == "A" and q.get("tipo") != "booleano":
            v = base.valores(q["resposta"], q["tipo"])
            out |= {(chave(e), v[0]) for e in q.get("evidencias", []) if v}
    return out


ABERTA = re.compile(r"^\W*(qual|quais|quem|quando|como|onde|quanto|quantos|quantas|que|o que|por que|em que|"
                    r"a partir de)\b", re.I)


def aceitar_a(c: dict, unidade: dict, proibidos: set) -> bool:
    """Candidata do estrato A: o valor está no texto da unidade e não foi usado antes. Uma pergunta de sim ou não não
    pode começar por palavra interrogativa (o desvio 3 do estudo 2)."""
    if c.get("tipo") not in TIPOS or not str(c.get("pergunta", "")).strip():
        return False
    v = base.valores(c.get("resposta", ""), c["tipo"])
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


def gerar(modelo: str, n_c: int, semente: int, passadas: int = 2, unidades: list | None = None, docs: dict | None = None) -> None:
    unidades = unidades if unidades is not None else base.ler_jsonl(DADOS / "gold" / "unidades.jsonl")
    proibidos, origem = usados(), {"modelo": modelo, "digest": digest(modelo), "ollama": versao_ollama(), "em": agora(),
                                   "papel": "gerar"}
    out, vistos = [], {base.normalizar(q["pergunta"]) for q in perguntas_dos_outros_estudos()}
    chamada = diario("gerar", {"etapa": "gerar", "modelo": modelo, "semente": semente})
    for p, (i, u) in ((p, iu) for p in range(passadas) for iu in enumerate(unidades)):
        ja = sorted(v for k, v in proibidos if k == chave(u["id"]))
        r = chamada(f"A{p or ''}:{u['id']}", modelo, PROMPT_A.format(proibidos=", ".join(ja) or "nenhum", fonte=u["fonte"],
                    secao=u.get("secao", ""), texto=u["texto"]), ESQ_A, 0.7, semente + i + 10000 * p, limite=600)
        for c in r.get("perguntas", []):
            norma = base.normalizar(c.get("pergunta", ""))
            if norma not in vistos and aceitar_a(c, u, proibidos):
                vistos.add(norma)
                out.append({"estrato": "A", "pergunta": c["pergunta"].strip(), "tipo": c["tipo"],
                            "resposta": c["resposta"].strip(), "evidencias": [u["id"]], "origem": origem})
        print(f"\rpassada {p + 1}/{passadas} · {i + 1}/{len(unidades)} unidades · {len(out)} candidatas do A", end="",
              flush=True)
    docs, rodada = docs if docs is not None else conferir.carregar(DADOS), 0
    while sum(c["estrato"] == "C" for c in out) < n_c and rodada < 30:
        r = chamada(f"C:{rodada}", modelo, PROMPT_C, ESQ_C, 0.9, semente + 2000 + rodada, limite=1000)
        rodada += 1
        for c in r.get("perguntas", []):
            norma, termos = base.normalizar(c.get("pergunta", "")), [t for t in c.get("termos", []) if t.strip()]
            no_recorte = [h for t in termos for h in conferir.achar(docs, t) if h[1][4]]
            if termos and not no_recorte and norma not in vistos:
                vistos.add(norma)
                out.append({"estrato": "C", "pergunta": c["pergunta"].strip(), "tipo": "abstencao",
                            "resposta": "não consta", "termos": termos, "evidencias": [], "origem": origem})
    for k, c in enumerate(out, 1):
        c["id"] = f"g{k:04d}"
    gravar(ARQ["candidatas"], out)
    print(f"\n{sum(c['estrato'] == 'A' for c in out)} do A e {sum(c['estrato'] == 'C' for c in out)} do C "
          f"em {ARQ['candidatas'].name}")


def parafrases(limite: float, embed: str, montar=None) -> None:
    """Tira a candidata quase igual (cosseno > limite) a uma pergunta dos estudos 1 e 2, ou a outra já mantida."""
    antigas = [q["pergunta"] for q in perguntas_dos_outros_estudos()]
    cand = base.ler_jsonl(ARQ["candidatas"])
    e = (montar or (lambda m: base.montar_embedder(m, url=OLLAMA)))(embed)([*antigas, *(c["pergunta"] for c in cand)])
    ant, nov = e[:len(antigas)], e[len(antigas):]
    manter, tiradas = [], 0
    for i, c in enumerate(cand):
        maximo = max(float((ant @ nov[i]).max()) if len(antigas) else 0.0,
                     max((float(nov[j] @ nov[i]) for j in manter), default=0.0))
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


def nome_de_arquivo(modelo: str) -> str:
    """'mistral:7b' -> 'mistral-7b' (o nome do modelo no nome do arquivo: cada conferente tem o seu)."""
    return re.sub(r"[^a-z0-9.]+", "-", modelo.lower()).strip("-")


def segundo(modelo: str, estudo1: bool, docs: dict | None = None) -> dict:
    """2º conferente: um LLM de outra família lê a pergunta e o trecho ORIGINAL e responde, sem ver o gabarito. Só o
    estrato A (o C já tem a conferência automática dos termos). As divergências vão para o Daniel decidir no original.
    No estudo 1, o gabarito não muda: só se relata a concordância."""
    if estudo1:
        perguntas, rotulo = base.ler_jsonl(DADOS / "laboratorio" / "perguntas.jsonl"), "estudo1"
    else:
        perguntas, rotulo = base.ler_jsonl(ARQ["perguntas"]) or base.ler_jsonl(ARQ["filtradas"]), "estudo3"
    saida = AQUI / f"segundo_{rotulo}_{nome_de_arquivo(modelo)}.jsonl"
    esquema = {"type": "object", "required": ["resposta"], "properties": {"resposta": {"type": "string"}}}
    docs, out = docs if docs is not None else conferir.carregar(DADOS), []
    chamada = diario(saida.stem, {"etapa": saida.stem, "modelo": modelo})
    for q in [q for q in perguntas if q["estrato"] == "A"]:
        prompt = ("Responda à pergunta usando SOMENTE o texto abaixo, com um valor curto (ou 'sim'/'não'). "
                  "Se o texto não responder, escreva 'não consta'.\n\nTexto:\n" + "\n\n".join(
                      trechos_originais(docs, q["evidencias"]))[:9000] + f"\n\nPergunta: {q['pergunta']}")
        r = chamada(q["id"], modelo, prompt, esquema, 0.0, 0, limite=150).get("resposta", "")
        out.append({"id": q["id"], "tipo": q["tipo"], "gabarito": q["resposta"], "segundo": r,
                    "concorda": concorda(r, q["resposta"], q["tipo"])})
        print(f"\r{len(out)} conferidas · {sum(o['concorda'] for o in out)} concordam", end="", flush=True)
    gravar(saida, [{"modelo": modelo, "digest": digest(modelo), "ollama": versao_ollama(), "em": agora(),
                    "papel": "conferir", "estudo": rotulo}, *out])
    div = [o for o in out if not o["concorda"]]
    print(f"\nconcordância: {len(out) - len(div)}/{len(out)} ({100 * (len(out) - len(div)) / max(1, len(out)):.1f}%)."
          f" Divergências para decidir no original: {[o['id'] for o in div]}")
    return {"conferidas": len(out), "concordam": len(out) - len(div), "arquivo": saida.name}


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
        c["id"] = f"e3-{k:03d}"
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
    g.add_argument("--modelo", help="só nesta execução; o padrão é o do papel \"gerar\" no painel")
    g.add_argument("--n-c", type=int, default=60)
    g.add_argument("--semente", type=int, default=2027)
    g.add_argument("--passadas", type=int, default=2)
    pf = sub.add_parser("parafrases")
    pf.add_argument("--limite", type=float, default=0.90)
    pf.add_argument("--embed", default="bge-m3")
    cf = sub.add_parser("conferir")
    cf.add_argument("--conferente", default="Daniel")
    s = sub.add_parser("segundo")
    s.add_argument("--modelo", help="só nesta execução; o padrão é o do papel \"conferir\" no painel")
    s.add_argument("--estudo1", action="store_true")
    sl = sub.add_parser("selar")
    sl.add_argument("--semente", type=int, default=2027)
    a = p.parse_args()
    if a.etapa == "gerar":
        gerar(a.modelo or modelo_do_papel("gerar"), a.n_c, a.semente, a.passadas)
    elif a.etapa == "parafrases":
        parafrases(a.limite, a.embed)
    elif a.etapa == "conferir":
        conferir_humano(a.conferente)
    elif a.etapa == "segundo":
        segundo(a.modelo or modelo_do_papel("conferir"), a.estudo1)
    else:
        selar(a.semente)


if __name__ == "__main__":
    main()
