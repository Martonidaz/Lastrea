"""Explorador da linhagem, no terminal. Lê o lineage.json (gerado pelo export_lineage.py) e mostra o caminho
de cada dado, do arquivo salvo até a decisão sobre a resposta. Só lê; não grava nada.

  python lineage\\explore.py                      resumo: camadas, conjuntos, configurações e hipóteses
  python lineage\\explore.py etapas               a linhagem por arquivo: o que cada etapa lê e grava, e com que comando
  python lineage\\explore.py fontes               as 4 fontes, com o SHA-256 e as unidades em cada camada
  python lineage\\explore.py pergunta p076        o caminho de uma pergunta: busca, contexto, chamadas, controles e decisão
  python lineage\\explore.py unidade TD:s13.1     uma unidade: o texto, a origem e as perguntas em que ela apareceu
  python lineage\\explore.py perguntas --conjunto teste --erro valor_de_outra_pergunta     lista, com filtros

Nos trechos, «18h» é o valor do gabarito e [9h30] é o valor que o modelo respondeu.
"""

import argparse
import json
import sys
import textwrap
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CONFIGS = ("B0", "G0", "G1", "A1", "A3")
# Os nomes que se mostram são os do texto do TCC (academic/history/raiz/CONTEXT.md); as chaves do lineage.json (B0 a A3, estrato A e C)
# não mudam. O --config aceita os dois: "RAG+C+V" ou "A3".
NOME = {"B0": "LLM", "G0": "RAG", "G1": "RAG+V", "A1": "RAG+C", "A3": "RAG+C+V"}
CODIGO = {v: k for k, v in NOME.items()}


def rotulo_cfg(c: str) -> str:
    """'A3' -> 'RAG+C+V (A3)': o nome do texto, com a chave dos dados entre parênteses."""
    return f"{NOME[c]} ({c})"


def grupo(estrato: str) -> str:
    return "com resposta na base" if estrato == "A" else "sem resposta na base"


LARGURA = 100


# ----------------------------------------------------------------------------------------------- impressão
def titulo(texto: str) -> None:
    print(f"\n{texto}\n{'-' * min(len(texto), LARGURA)}")


def paragrafo(texto: str, recuo: int = 2) -> None:
    """Texto longo quebrado na largura da tela, mantendo as quebras de linha do original."""
    margem = " " * recuo
    for linha in texto.split("\n"):
        print(textwrap.fill(linha, LARGURA, initial_indent=margem, subsequent_indent=margem) if linha.strip() else "")


def marcar(texto: str, gabarito: list, resposta: list) -> str:
    """Põe «» em volta do valor do gabarito e [] em volta do valor respondido. As posições vêm do exportador;
    a marca da resposta que coincide com a do gabarito (resposta certa) fica só com «»."""
    resposta = [r for r in resposta if not any(r[0] < g[1] and g[0] < r[1] for g in gabarito)]
    marcas = [(i, f, "«", "»") for i, f in gabarito] + [(i, f, "[", "]") for i, f in resposta]
    for ini, fim, abre, fecha in sorted(marcas, reverse=True):  # de trás para a frente: as posições não mudam
        texto = texto[:ini] + abre + texto[ini:fim] + fecha + texto[fim:]
    return texto


def indices(lin: dict) -> tuple[dict, dict]:
    return {q["id"]: q for q in lin["perguntas"]}, {u["id"]: u for u in lin["unidades"]}


# ----------------------------------------------------------------------------------------------- resumo
def resumo(lin: dict) -> None:
    p = lin["parametros"]
    titulo(
        f"Experimento congelado (linhagem v{lin['versao']}, gerada em {lin['gerado_em'][:16].replace('T', ' ')} UTC)"
    )
    print(
        f"  modelo {p['modelo']}, embeddings {p['embed']} ({p['dimensao']} números), tau = {p['tau']}, "
        f"M = {p['m']} amostras, k = {p['k']} trechos, RRF k = {p['rrf_k']}"
    )

    titulo("Camadas (arquivos de lastrea/frozen_experiment/dados)")
    por_camada = {}
    for a in lin["arquivos"]:
        linhas = "" if a["id"] == "landing" else f" ({a['linhas']})"  # a landing já diz "4 arquivos"
        por_camada.setdefault(a["camada"], []).append(a["rotulo"] + linhas)
    for camada, arquivos in por_camada.items():
        print(f"  {camada:12} " + "; ".join(arquivos))

    titulo("Perguntas")
    for nome in ("piloto", "validacao", "teste"):
        r = lin["resumo"][nome]
        print(
            f"  {nome:10} {r['n']:3d} perguntas: {r['estratos'].get('A', 0)} com resposta na base, "
            f"{r['estratos'].get('C', 0)} sem (nestas, o certo é abster-se)"
        )

    t = lin["resumo"]["teste"]
    n_a = t["estratos"]["A"]
    titulo(f"Configurações no teste ({t['n']} perguntas, {n_a} respondíveis)")
    print(f"  {'configuração':14}{'entregues':>10}{'certas':>8}{'erradas':>9}{'risco':>8}{'revocação':>11}")
    for c in CONFIGS:
        v = t["configuracoes"][c]
        print(
            f"  {rotulo_cfg(c):14}{v['entregues']:>10}{v['acertos']:>8}{v['erros']:>9}"
            f"{v['erros'] / v['entregues']:>8.3f}{v['acertos'] / n_a:>11.3f}"
        )

    o = t["oficial"]
    h1, h2 = o["H1_A3_vs_G0"]["P"], o["H2_consistencia"]
    titulo("Hipóteses")
    print(
        f"  H1: Delta = P(RAG+C+V) - P(RAG) = {h1['delta']:.3f}, IC 95% [{h1['ic95'][0]:.3f}; {h1['ic95'][1]:.3f}], "
        f"p unilateral = {h1['p_unilateral']:.3f} -> {'rejeita' if h1['limite_inf_unilateral_95'] > 0 else 'não rejeita'} H0"
    )
    print(
        f"  H1': G = {h2['G']:.3f}, IC 95% [{h2['G_ic95'][0]:.3f}; {h2['G_ic95'][1]:.3f}], "
        f"permutação p = {h2['p_permutacao']:.3f} -> {'rejeita' if h2['G_limite_inf_unilateral_95'] > 0 else 'não rejeita'} H0'"
    )
    rec = o["recuperacao"]
    print(
        f"  recall@5: BM25 {rec['bm25']['@5']:.2f} | densa {rec['densa']['@5']:.2f} | híbrida {rec['hibrida']['@5']:.2f}"
    )
    print(
        "  erros de RAG (G0): " + ", ".join(f"{k} {v}" for k, v in sorted(t["erros_g0"].items(), key=lambda kv: -kv[1]))
    )


# ----------------------------------------------------------------------------------------------- etapas e fontes
def etapas(lin: dict) -> None:
    titulo("Linhagem por arquivo, na ordem em que cada um foi gravado")
    entradas = {}
    for item in lin["ligacoes"]:
        entradas.setdefault(item["para"], []).append(item)
    for n, a in enumerate(lin["arquivos"], 1):
        print(f"\n{n:2d}. [{a['camada']}] {a['rotulo']}: {a['linhas']} linha(s)")
        paragrafo(a["descricao"], 6)
        comandos = list(dict.fromkeys(item["comando"] for item in entradas.get(a["id"], [])))
        for item in entradas.get(a["id"], []):
            print(f"      <- {item['de']}: {item['etapa']}")
        for c in comandos:
            print(f"      comando: {c}")


def fontes(lin: dict) -> None:
    titulo("Fontes do corpus (landing -> bronze)")
    for f in lin["fontes"]:
        u = f["unidades"]
        print(f"\n  {f['fonte']} - {f['nome']} ({f['tipo']}, {f['paginas']} página(s))")
        print(
            f"    arquivo {f['arquivo']}, {f['bytes']:,} bytes, salvo em {f['vigencia_conferida_em']}".replace(",", ".")
        )
        print(f"    SHA-256 {f['sha256']} (confere com o arquivo: {f['sha256_confere']})")
        print(f"    {f['url']}")
        print(
            f"    unidades: silver {u['silver']} = gold {u['gold']} + quarentena {u['quarentena']}"
            + (f"; filtro {f['filtro']}" if f["filtro"] else "")
        )


# ----------------------------------------------------------------------------------------------- uma pergunta
def pergunta(lin: dict, pid: str) -> None:
    perg, unid = indices(lin)
    if pid not in perg:
        sys.exit(f"pergunta {pid} não existe (são p001 a p{len(perg):03d})")
    q = perg[pid]
    conjunto = q["conjunto"] + (", piloto" if q["piloto"] else "")
    titulo(f"{q['id']} - {grupo(q['estrato'])} ({q['estrato']}), {q['tipo']}, {conjunto}")
    paragrafo(f"Pergunta: {q['pergunta']}")
    if q["estrato"] == "A":
        print(f"  Gabarito: {q['gabarito']} ({q['gabarito_valor']}), evidência em {', '.join(q['evidencias'])}")
    else:
        print(
            f"  Gabarito: a base não tem a resposta (o certo é abster-se); termos que não podem estar na base: {q['termos_c']}"
        )

    b = q["busca"]
    titulo("1. Busca: a pergunta vira termos; BM25 e densa; fusão RRF")
    termos = [
        f"{t['termo']} ({t['idf']:.2f})" if t["idf"] is not None else f"{t['termo']} (fora da base)"
        for t in b["termos"]
    ]
    paragrafo("termos e IDF: " + ", ".join(termos))
    print(f"  {'pos':>3}  {'BM25 (nota)':26}{'densa':16}híbrida (RRF = 1/(60 + pos BM25) + 1/(60 + pos densa))")
    for k in range(5):
        bm, de, hi = b["bm25"][k], b["densa"][k], b["hibrida"][k]
        com_nota = f"{bm['id']} ({bm['nota']:.2f})"
        print(
            f"  {k + 1:>3}  {com_nota:26}{de:16}{hi['id']} ({hi['rrf']:.6f}: BM25 {hi['pos_bm25']}º, densa {hi['pos_densa']}º)"
        )
    for e in q["evidencia"]:
        print(f"  evidência {e['id']}: BM25 {e['pos_bm25']}º, densa {e['pos_densa']}º, híbrida {e['pos_hibrida']}º")

    titulo(f"2. Contexto entregue ao modelo ({q['contexto_caracteres']:,} caracteres)".replace(",", "."))
    for c in q["contexto"]:
        origem = f"achada, {c['pos_hibrida']}ª da híbrida" if c["papel"] == "achada" else f"vizinha de {c['de']}"
        alvo = "  <- evidência" if c["id"] in q["evidencias"] else ""
        print(f"  {c['rotulo']:>3}  {c['id']:15} {origem:28} {c['caracteres']:>5} caracteres{alvo}")

    titulo("3. Chamadas ao modelo (na ordem do registro)")
    for c in sorted(q["chamadas"], key=lambda x: x["ordem_no_registro"]):
        rotulo = (
            "sem base (LLM)"
            if c["execucao"] == "sem_base"
            else "gulosa"
            if c["amostra"] == -1
            else f"amostra {c['amostra'] + 1}"
        )
        resposta = (
            "falha técnica"
            if c["falha"]
            else (f"{c['status']} {c['resposta']!r}" + (f" citando {c['citacao']!r}" if c["citacao"] else ""))
        )
        print(f"  {rotulo:14} T = {c['temperatura']}, semente {c['semente']}: {resposta}  ({c['segundos']} s)")

    cs, v, d = q["consistencia"], q["validacao"], q["decisao"]
    titulo("4. Controles")
    classes = ", ".join(f"{k}: {n}" for k, n in cs["classes"].items())
    tau = lin["parametros"]["tau"]
    print(f"  C, consistência: gulosa {cs['gulosa']}; amostras {{{classes}}}")
    print(
        f"     s = {cs['s']} (entropia {abs(cs['entropia']):.3f} nat) -> {'passa' if cs['s'] >= tau - 1e-9 else 'BARRA'} (tau = {tau})"
    )
    if v["aplica"]:
        print(
            f"  V, validação: V1 formato {v['V1']} | V2 citação existe {v['V2']} | V3 valor no trecho citado {v['V3']}"
        )
        if v["citado"]:
            print(
                f"     valores no trecho citado ({v['citado']['rotulo']}, {v['citado']['id']}): {v['valores_no_citado']}"
            )
    else:
        print("  V, validação: não se aplica (o modelo não respondeu)")

    titulo("5. Decisão de cada configuração")
    for c in CONFIGS:
        situacao = (
            ("entrega, CERTA" if d["acerto"][c] else "entrega, ERRADA")
            if d["entrega"][c]
            else "responde que não encontrou"
        )
        print(f"  {rotulo_cfg(c)}: {situacao}")
    if q["erro_g0"]:
        print(f"  tipo do erro de RAG: {q['erro_g0']}")

    citado = v["citado"]["id"] if v.get("citado") else None
    for uid in dict.fromkeys(([citado] if citado else []) + q["evidencias"]):
        papel = "citado pela resposta" if uid == citado else "evidência do gabarito"
        rot = next((c["rotulo"] for c in q["contexto"] if c["id"] == uid), "fora do contexto")
        titulo(f"6. Trecho {papel}: {uid} ({rot})")
        paragrafo(
            marcar(unid[uid]["conteudo"], q["marcas"]["gabarito"].get(uid, []), q["marcas"]["resposta"].get(uid, []))
        )


# ----------------------------------------------------------------------------------------------- uma unidade
def unidade(lin: dict, uid: str) -> None:
    _, unid = indices(lin)
    if uid not in unid:
        sys.exit(f"unidade {uid} não existe; veja os ids com: python lineage/explore.py fontes")
    u = unid[uid]
    titulo(f"{u['id']} - {u['cabecalho']}")
    situacao = "publicada (gold)" if u["camada"] == "gold" else f"retida na quarentena (motivo: {u['motivo']})"
    print(f"  fonte {u['fonte']}, posição {u['ordem']} na fonte, {u['caracteres']} caracteres, {situacao}")
    uso = u["uso"]
    print(
        f"  apareceu entre as 20 do BM25 em {uso['bm25']} perguntas, da densa em {uso['densa']}, da híbrida em {uso['hibrida']}"
    )
    print(f"  entrou no contexto de {len(uso['contexto'])}: {', '.join(uso['contexto']) or '-'}")
    print(f"  foi citada por {len(uso['citada'])}: {', '.join(uso['citada']) or '-'}")
    print(f"  é evidência de {len(uso['evidencia'])}: {', '.join(uso['evidencia']) or '-'}")
    titulo("Texto")
    paragrafo(u["conteudo"])


# ----------------------------------------------------------------------------------------------- lista
def perguntas(lin: dict, conjunto=None, estrato=None, tipo=None, erro=None, config=None, so_erros=False) -> list[str]:
    """Uma linha por pergunta que passa nos filtros; devolve os ids listados."""
    lista = [
        q
        for q in lin["perguntas"]
        if (not conjunto or q["conjunto"] == conjunto or (conjunto == "piloto" and q["piloto"]))
        and (not estrato or q["estrato"] == estrato)
        and (not tipo or q["tipo"] == tipo)
        and (not erro or q["erro_g0"] == erro)
        and (not so_erros or (q["decisao"]["entrega"][config or "G0"] and not q["decisao"]["acerto"][config or "G0"]))
    ]
    cfg = config or ("G0" if so_erros else "A3")  # com --so-erros, a coluna mostra a configuração que errou
    print(
        f"{'id':5} {'conj.':6} {'base':4} {'tipo':10} {'gabarito':16} {'gulosa':18} {'s':>4} {'V':16} {NOME[cfg] + ':':8} erro de RAG"
    )
    for q in lista:
        g = next(c for c in q["chamadas"] if c["execucao"] == "rag" and c["amostra"] == -1)
        resp = "(não consta)" if g["status"] == "NAO_CONSTA" else (g["resposta"] or "")
        dec = q["decisao"]
        situacao = ("certa" if dec["acerto"][cfg] else "ERRADA") if dec["entrega"][cfg] else "abstém"
        print(
            f"{q['id']:5} {q['conjunto'][:5]:6} {('com' if q['estrato'] == 'A' else 'sem'):4} {q['tipo']:10} {(q['gabarito'] or '-')[:16]:16} "
            f"{resp[:18]:18} {q['consistencia']['s']:>4} {dec['motivo'] or '-':16} {situacao:8} {q['erro_g0'] or ''}"
        )
    print(f"\n{len(lista)} pergunta(s)")
    return [q["id"] for q in lista]


# ----------------------------------------------------------------------------------------------- linha de comando
def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # acentos também quando a saída vai para arquivo
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--linhagem", type=Path, default=AQUI / "lineage.json")
    sub = p.add_subparsers(dest="comando")
    sub.add_parser("resumo", help="camadas, conjuntos, configurações e hipóteses (o padrão)")
    sub.add_parser("etapas", help="o que cada etapa lê e grava, com o comando")
    sub.add_parser("fontes", help="as 4 fontes, com SHA-256 e unidades por camada")
    sp = sub.add_parser("pergunta", help="o caminho de uma pergunta")
    sp.add_argument("id")
    su = sub.add_parser("unidade", help="uma unidade de conhecimento")
    su.add_argument("id")
    sl = sub.add_parser("perguntas", help="lista de perguntas, com filtros")
    sl.add_argument("--conjunto", choices=("piloto", "validacao", "teste"))
    sl.add_argument("--estrato", choices=("A", "C", "com", "sem"), help="com (A) ou sem (C) resposta na base")
    sl.add_argument("--tipo", choices=("percentual", "valor", "prazo", "horario", "booleano", "numero"))
    sl.add_argument(
        "--erro", help="tipo do erro de RAG (G0), ex.: valor_de_outra_pergunta, sim_nao_invertido, barrado_V3"
    )
    sl.add_argument(
        "--config",
        choices=CONFIGS + tuple(CODIGO),
        help="a configuração da coluna de decisão: RAG+C+V (o padrão), RAG, RAG+V, RAG+C ou LLM; ou a chave, A3, G0...",
    )
    sl.add_argument(
        "--so-erros", action="store_true", help="só as respostas entregues e erradas (na --config, ou em RAG)"
    )
    a = p.parse_args()
    if not a.linhagem.exists():
        sys.exit(f"não achei {a.linhagem}: rode antes `python lineage/export_lineage.py`")
    lin = json.loads(a.linhagem.read_text(encoding="utf-8"))
    if a.comando in (None, "resumo"):
        resumo(lin)
    elif a.comando == "etapas":
        etapas(lin)
    elif a.comando == "fontes":
        fontes(lin)
    elif a.comando == "pergunta":
        pergunta(lin, a.id)
    elif a.comando == "unidade":
        unidade(lin, a.id)
    else:
        estrato = {"com": "A", "sem": "C"}.get(a.estrato, a.estrato)
        perguntas(lin, a.conjunto, estrato, a.tipo, a.erro, CODIGO.get(a.config, a.config), a.so_erros)


if __name__ == "__main__":
    main()
