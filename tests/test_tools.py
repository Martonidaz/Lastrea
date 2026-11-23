"""Autoteste das ferramentas (a linhagem em lastrea/lineage; o Neo4j e a GPU em academic/tools), sem Ollama: roda o exportador sobre a pasta dados congelada, confere os dois scripts
de terminal (explorar e conferir_gabarito), carrega o grafo e confere as 16 consultas Cypher, e simula uma
medição da GPU.

  python tests\\test_tools.py                        lastrea\\frozen_experiment e lastrea\\frozen_experiment\\dados (em C:\\Lastrea\\lastrea, a pasta do repositório)
  python tests\\test_tools.py --codigo C:\\...\\experimento --dados C:\\...\\experimento\\dados
  python tests\\test_tools.py --neo4j-senha SENHA     as consultas num Neo4j de verdade (Desktop ou Docker)

As consultas Cypher rodam num Neo4j de verdade (com --neo4j-senha) ou, sem ele, no motor Cypher embutido
(falkordblite, que só instala em Linux com glibc 2.39 ou mais nova: WSL com Ubuntu 24.04, ou Docker). Sem
nenhum dos dois, o teste confere só as linhas da carga. Ver academic\\tools\\README.md, seção 1.

Termina em "tudo ok"; qualquer falha para com AssertionError. Confere no fim que a pasta dados não mudou.
"""

import argparse
import hashlib
import json
import sys
import tempfile
import types
from collections import Counter
from pathlib import Path

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
FERRAMENTAS = paths.ACADEMICO / "tools"

p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument("--codigo", type=Path, default=paths.EXPERIMENTO)
p.add_argument("--dados", type=Path)
p.add_argument(
    "--neo4j-senha", help="confere as consultas num Neo4j de verdade: carrega a linhagem no banco (MERGE) e consulta"
)
p.add_argument("--neo4j-uri", default="bolt://localhost:7687")
p.add_argument("--neo4j-usuario", default="neo4j")
p.add_argument("--neo4j-banco", default="neo4j")
a = p.parse_args()
CODIGO, DADOS = a.codigo.resolve(), (a.dados or a.codigo / "dados").resolve()


def impressao(pasta: Path) -> str:
    """Um hash de todos os arquivos da pasta (nome + conteúdo): se qualquer byte mudar, muda."""
    h = hashlib.sha256()
    for f in sorted(x for x in pasta.rglob("*") if x.is_file()):
        h.update(str(f.relative_to(pasta)).encode())
        h.update(f.read_bytes())
    return h.hexdigest()


antes = impressao(DADOS)

# ---------------------------------------------------------------- 1. exportador: as conferências e os números do TCC
from lastrea.lineage import export_lineage as ex  # noqa: E402

lin = ex.sem_surrogatos(ex.exportar(CODIGO, DADOS))
json.dumps(lin, ensure_ascii=False).encode("utf-8")  # sem surrogato sozinho: grava em UTF-8
conf = lin["origem"]["conferencias"]
n = len(lin["perguntas"])
assert n == 106 and conf["bm25"] == conf["rrf"] == conf["contexto"] == conf["mensagem"] == n, conf
assert conf["landing_sha256"] in (0, 4)  # 0 se a landing não estiver nesta cópia
assert len(lin["unidades"]) == 112 and sum(u["camada"] == "gold" for u in lin["unidades"]) == 110
assert {u["id"]: u["motivo"] for u in lin["unidades"] if u["motivo"]} == {"B3-TD:s04": "curta", "FGC:art11": "revogada"}
t = lin["resumo"]["teste"]
assert t["n"] == 74 and t["estratos"] == {"A": 54, "C": 20}
assert {c: (v["entregues"], v["acertos"]) for c, v in t["configuracoes"].items()} == {
    "B0": (28, 3),
    "G0": (53, 29),
    "G1": (41, 25),
    "A1": (52, 29),
    "A3": (40, 25),
}
assert t["erros_g0"] == {
    "valor_de_outra_pergunta": 14,
    "sim_nao_invertido": 2,
    "barrado_V3": 4,
    "barrado_V1": 3,
    "barrado_V2": 1,
}
erradas_a = [q for q in lin["perguntas"] if q["conjunto"] == "teste" and q["estrato"] == "A" and q["erro_g0"]]
assert all(q["evidencia_no_contexto"] for q in erradas_a)  # seção 4.3: a evidência estava no contexto em todas
pq = {q["id"]: q for q in lin["perguntas"]}
p076 = pq["p076"]
assert (
    p076["consistencia"]["s"] == 0.8
    and p076["validacao"]["V3"] == "falhou"
    and p076["decisao"]["motivo"] == "sem_ancoragem"
)
assert (
    p076["marcas"]["gabarito"]["TD:s13.1"] and not p076["decisao"]["entrega"]["A3"] and p076["decisao"]["entrega"]["A1"]
)
assert any("\ufffd" in (c["citacao"] or "") for c in pq["p068"]["chamadas"])  # a metade de emoji, trocada por U+FFFD
# as marcas apontam para o valor certo: o trecho marcado, lido pela base, é o próprio valor
from lastrea.frozen import base  # noqa: E402

for q in lin["perguntas"]:
    for papel, alvo in (("resposta", q["consistencia"]["gulosa"]), ("gabarito", q["gabarito_valor"])):
        for uid, spans in q["marcas"][papel].items():
            texto = next(u["conteudo"] for u in lin["unidades"] if u["id"] == uid)
            assert all(alvo in base.valores(texto[i:j], q["tipo"]) for i, j in spans), (q["id"], papel, uid)
print("exportador: 7 conferências, contas do teste e tipologia ok")

# o lineage.json gravado (o que o painel, os cadernos e o lakehouse leem) é o que o exportador gera hoje (academic/docs/21, M15)
gravado = json.loads((paths.PACOTE / "lineage" / "lineage.json").read_text(encoding="utf-8"))
recalc = json.loads(json.dumps(lin, ensure_ascii=False))
for d in (gravado, recalc):
    d.pop("gerado_em", None)
    d["origem"].pop("git", None)
assert gravado == recalc, "o lineage.json gravado difere do recalculado: rode python lineage/export_lineage.py"
print("lineage.json gravado igual ao recalculado (teste dourado)")

# ---------------------------------------------------------------- 2. os scripts de terminal: explorar e conferir_gabarito
import contextlib  # noqa: E402
import io  # noqa: E402

from lastrea.lineage import check_answer_key as cg  # noqa: E402
from lastrea.lineage import explore as explorar


def saida_de(funcao, *args, **kw) -> str:
    """O que a função imprimiu, como texto (e o que ela devolveu fica em saida_de.valor)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        saida_de.valor = funcao(*args, **kw)
    return buf.getvalue()


txt = saida_de(explorar.resumo, lin)
assert "RAG+C+V (A3)" in txt and "0.375" in txt and "-> rejeita H0" in txt and "-> não rejeita H0'" in txt
assert saida_de(explorar.etapas, lin).count("<- ") == len(lin["ligacoes"])
txt = saida_de(explorar.pergunta, lin, "p076")
assert "s = 0.8" in txt and "V3 valor no trecho citado falhou" in txt and "«18h»" in txt
assert "RAG+C+V (A3): responde que não encontrou" in txt and "RAG (G0): entrega, ERRADA" in txt
saida_de(explorar.perguntas, lin, conjunto="teste", erro="valor_de_outra_pergunta")
assert len(saida_de.valor) == t["erros_g0"]["valor_de_outra_pergunta"]
txt = saida_de(explorar.perguntas, lin, conjunto="teste", so_erros=True)  # academic/docs/21, M14
assert "24 pergunta(s)" in txt and "abstém" not in txt and "RAG:" in txt, (
    "--so-erros mostra a decisão de quem errou (RAG)"
)
assert (
    explorar.marcar("de 9h30 às 18h", [[11, 14]], [[3, 7], [11, 14]]) == "de [9h30] às «18h»"
)  # resposta certa: só «»
publicadas = [u for u in lin["unidades"] if u["camada"] == "gold"]
assert not any(cg.procurar(q["termos_c"], publicadas) for q in lin["perguntas"] if q["estrato"] == "C")
fila = cg.fila(lin, conjunto="teste")
teclas = iter(["c", "x", "20%", "era de outra faixa", "d", "ambígua", "s"])  # um conferente falso
with tempfile.TemporaryDirectory() as tmp:
    arq = Path(tmp) / "conferencias" / "teste.jsonl"
    saida_de(cg.conferir, lin, arq, "teste", fila, entrada=lambda _: next(teclas))
    assert saida_de.valor == Counter({"confere": 1, "corrige": 1, "descarta": 1})
    decididas = cg.ler_decisoes(arq)
    assert list(decididas) == [q["id"] for q in fila[:3]] and decididas[fila[1]["id"]]["valor"] == "20%"

    def fim_da_entrada(_):
        raise EOFError

    assert f"faltam {len(fila) - 3}" in saida_de(cg.conferir, lin, arq, "teste", fila, entrada=fim_da_entrada)
    assert len(arq.read_text(encoding="utf-8").splitlines()) == 3  # retomou sem gravar nada novo
    with arq.open("a", encoding="utf-8") as f:  # academic/docs/21, B13: o arquivo editado à mão
        f.write("\n\n" + '{"id": "p0')  # linhas vazias e a última cortada
    assert list(cg.ler_decisoes(arq)) == [q["id"] for q in fila[:3]]
for s in ("Nº 3,  Cooperativa\tde CRÉDITO ", "1ª faixa: 20°C", ""):  # a mesma forma do base congelado
    assert cg.normalizar(s) == base.normalizar(s), s
uma_a = next(q for q in lin["perguntas"] if q["estrato"] == "A")  # um termo com maiúscula e acento acha
uid = uma_a["evidencias"][0]
palavra = next(
    w for w in next(u for u in publicadas if u["id"] == uid)["conteudo"].split() if len(w) > 6 and w.isalpha()
)
assert cg.procurar([palavra.upper()], [u for u in publicadas if u["id"] == uid]), palavra
print("explorar e conferir_gabarito: resumo, etapas, caminho da p076, filtros e conferência retomável ok")

# ---------------------------------------------------------------- 3. Neo4j: as linhas da carga e as consultas
import load as carregar  # noqa: E402

linhas = carregar.montar_linhas(lin)
for chave, ls in linhas.items():  # propriedade do Neo4j: valor simples ou lista simples
    for item in ls:
        for v in (item.get("props") or {}).values():
            assert not isinstance(v, dict) and not (
                isinstance(v, list) and any(isinstance(x, (dict, list)) for x in v)
            ), (chave, v)
assert len(linhas["respostas"]) == 742 and len(linhas["entregas"]) == sum(
    q["decisao"]["entrega"][c] for q in lin["perguntas"] for c in carregar.CONFIGS
)
barradas = Counter(b["controle"] for b in linhas["barradas"])
assert barradas["V1"] + barradas["V2"] + barradas["V3"] == sum(1 for q in lin["perguntas"] if q["decisao"]["motivo"])


def conferir_consultas(rodar) -> None:
    """As 16 consultas de queries.cypher dão o que os comentários prometem (conferido por fora, em Python).
    `rodar(cypher)` devolve as linhas como listas. Só os rótulos deste modelo contam: o banco pode ter outros."""

    def nossos(pares):
        return {k: v for k, v in pares if k in carregar.ROTULOS}

    nos = nossos(rodar("MATCH (n) RETURN labels(n)[0], count(*)"))
    assert nos == {
        "Resposta": 742,
        "Unidade": 112,
        "Pergunta": 106,
        "Arquivo": 14,
        "Camada": 6,
        "Configuracao": 5,
        "Controle": 4,
        "Fonte": 4,
    }, f"nós com os rótulos do modelo: {nos} (o banco tem outros dados com estes rótulos?)"
    assert rodar("MATCH ()-[r:RECUPEROU]->() RETURN count(r)")[0][0] == len(linhas["recuperou"])
    texto = (FERRAMENTAS / "neo4j" / "queries.cypher").read_text(encoding="utf-8")
    semcom = "\n".join(item for item in texto.splitlines() if not item.strip().startswith("//"))
    cs = [c.strip() for c in semcom.split(";") if c.strip()]
    assert len(cs) == 16, len(cs)
    r = [rodar(c) for c in cs]
    teste = [q for q in lin["perguntas"] if q["conjunto"] == "teste"]
    assert nossos((x[0], x[1]) for x in r[0]) == nos
    assert len(r[1]) == len(lin["ligacoes"]) and len(r[2]) == 11
    assert sorted(x[0] for x in r[3]) == sorted(
        q["id"] for q in lin["perguntas"] if any(t["id"].startswith("FGC:") for t in q["contexto"])
    )
    assert len(r[4]) >= 1 and [x[0] for x in r[5]] == ["gulosa"] + [f"amostra {k}" for k in range(1, 6)] + [
        "sem base (B0)"
    ]
    assert {x[0]: (x[1], x[2]) for x in r[6]} == {
        c: (v["entregues"], v["acertos"]) for c, v in t["configuracoes"].items()
    }
    assert {x[0]: x[1] for x in r[7]} == t["erros_g0"]
    evitou = sorted(q["id"] for q in teste if q["erro_g0"] and not q["decisao"]["entrega"]["A3"])
    perdeu = sorted(q["id"] for q in teste if q["decisao"]["acerto"]["G0"] and not q["decisao"]["entrega"]["A3"])
    assert [x[0] for x in r[8]] == evitou and len(evitou) == 9 and [x[0] for x in r[9]] == perdeu and len(perdeu) == 4
    s_erros = Counter(
        q["consistencia"]["s"] for q in teste if q["decisao"]["entrega"]["G0"] and not q["decisao"]["acerto"]["G0"]
    )
    assert {x[0]: x[1] for x in r[10]} == dict(s_erros) and s_erros[1.0] == 15
    rec = lin["resumo"]["teste"]["oficial"]["recuperacao"]
    assert r[11][0][0] == rec["n_perguntas"] == 54
    assert [round(x, 2) for x in r[11][0][1:]] == [round(rec[k]["@5"], 2) for k in ("bm25", "densa", "hibrida")]
    citadas = Counter()  # a citação da gulosa com rótulo válido (V1 à parte)
    for q in lin["perguntas"]:
        g0 = next(c for c in q["chamadas"] if c["execucao"] == "rag" and c["amostra"] == -1)
        if kc := carregar.rotulo_valido(g0["citacao"], len(q["contexto"])):
            citadas[q["contexto"][kc - 1]["id"]] += 1
    assert [(x[0], x[2]) for x in r[12]] == sorted(citadas.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    nunca = sorted(u["id"] for u in lin["unidades"] if u["camada"] == "gold" and not u["uso"]["contexto"])
    assert sorted(x[1] for x in r[13]) == nunca
    assert [x[1] for x in r[14]] == ["B3-TD:s04", "FGC:art11"]
    assert {x[0]: x[1] for x in r[15]} == {"gulosa": 106, "amostras": 530}


def carregar_duas_vezes(argumentos: list[str]) -> None:
    """O main() do load.py, como na linha de comando, duas vezes: a segunda não pode duplicar nada (MERGE)."""
    import contextlib
    import io

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(lin, f, ensure_ascii=False)
    argv = sys.argv
    sys.argv = ["load.py", "--linhagem", f.name, *argumentos]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            carregar.main()
            carregar.main()
    finally:
        sys.argv = argv
        Path(f.name).unlink()


try:
    from redislite.falkordb_client import FalkorDB  # motor Cypher embutido (pip install falkordblite)
except ImportError:
    FalkorDB = None
if a.neo4j_senha:  # um Neo4j de verdade: o Desktop ou um contêiner Docker
    from neo4j import GraphDatabase

    carregar_duas_vezes(
        ["--uri", a.neo4j_uri, "--usuario", a.neo4j_usuario, "--senha", a.neo4j_senha, "--banco", a.neo4j_banco]
    )
    with GraphDatabase.driver(a.neo4j_uri, auth=(a.neo4j_usuario, a.neo4j_senha)) as driver:
        versao = driver.execute_query(
            "CALL dbms.components() YIELD name, versions RETURN versions[0]", database_=a.neo4j_banco
        ).records[0][0]
        conferir_consultas(
            lambda c: [list(rec.values()) for rec in driver.execute_query(c, database_=a.neo4j_banco).records]
        )
    print(
        f"neo4j: carga (2×, sem duplicar) e as 16 consultas conferidas no Neo4j {versao} ({a.neo4j_uri}, banco {a.neo4j_banco})"
    )
elif FalkorDB is not None:
    with tempfile.TemporaryDirectory() as tmp:
        db = FalkorDB(str(Path(tmp) / "linhagem.db"))
        g = db.select_graph("linhagem")

        class _Driver:  # o driver do Neo4j, falso, levando tudo ao motor embutido
            def __init__(self, *_, **__):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def verify_connectivity(self):
                pass

            def execute_query(self, cypher, parametros=None, database_=None):
                if cypher.startswith("CREATE CONSTRAINT"):  # sintaxe do Neo4j; o motor embutido não tem
                    return [], None, []
                r = g.query(cypher, parametros or {})
                chaves = [h[1] if isinstance(h, (list, tuple)) else h for h in (r.header or [])]
                return [dict(zip(chaves, linha, strict=True)) for linha in r.result_set], None, chaves

        sys.modules["neo4j"] = types.SimpleNamespace(GraphDatabase=types.SimpleNamespace(driver=_Driver))
        carregar_duas_vezes(["--senha", "x", "--limpar"])
        conferir_consultas(lambda c: g.query(c).result_set)
        try:  # as consultas já foram conferidas: um erro ao
            db.close()  # desligar o servidor embutido (acontece às vezes
        except (AttributeError, OSError) as erro:  # no redislite) não é falha do grafo
            print(f"neo4j: aviso ao fechar o motor embutido ({erro.__class__.__name__}), ignorado")
    print("neo4j: carga (2×, sem duplicar) e as 16 consultas conferidas num motor Cypher embutido")
else:
    print(
        "neo4j: linhas da carga ok; as 16 consultas puladas: pedem um Neo4j (--neo4j-senha) ou o motor embutido em Linux (academic/tools/README.md, seção 1)"
    )

# ---------------------------------------------------------------- 4. GPU: seleção, medição simulada e comparação
import compare_processors as cp  # noqa: E402

_, av, tempos = cp.importar_codigo(CODIGO)
chamadas, perguntas = cp.selecionar(base, DADOS)
ids = list(dict.fromkeys(r["pergunta_id"] for _, r in chamadas))
assert len(chamadas) == 140 and ids == [f"p{k:03d}" for k in range(1, 21)]
assert [pos for pos, _ in chamadas] == sorted(pos for pos, _ in chamadas)
assert [(r["execucao"], r["amostra"]) for _, r in chamadas[:7]] == [("rag", -1)] + [("rag", k) for k in range(5)] + [
    ("sem_base", -1)
]
registro = {(r["pergunta_id"], r["execucao"], r["amostra"]): r for _, r in chamadas}


def gpu_falsa(sistema, usuario, temperatura, semente):
    """Um Ollama falso "na GPU": devolve o texto gravado, com leitura 3× e geração 1,25× mais rápidas."""
    r = next(
        x
        for x in registro.values()
        if x["semente"] == semente
        and x["temperatura"] == temperatura
        and base.sha12(usuario) == x["mensagem_sha"]
        and (sistema == base.PROMPT) == (x["execucao"] == "rag")
    )
    return {
        "message": {"content": r["conteudo"]},
        "done_reason": r["done_reason"],
        "prompt_eval_count": r["prompt_eval_count"],
        "eval_count": r["eval_count"],
        "load_duration": r["load_duration"],
        "prompt_eval_duration": r["prompt_eval_duration"] / 3,
        "eval_duration": r["eval_duration"] / 1.25,
        "total_duration": r["total_duration"],
    }


with tempfile.TemporaryDirectory() as tmp:
    destino = Path(tmp) / "medicoes" / "gpu_teste.jsonl"
    descarregou = []
    iguais = cp.medir(
        base,
        DADOS,
        destino,
        chamadas[:14],
        perguntas,
        gpu_falsa,
        lambda: "gpu 59%",
        lambda: descarregou.append(1),
        "gpu liberada",
        chamadas[0][1]["digest"],
        aviso=lambda *_: None,
    )
    assert iguais == 14 and descarregou == [1] and len(base.ler_jsonl(destino)) == 14
    try:  # nunca grava dentro da pasta dados
        cp.medir(
            base,
            DADOS,
            DADOS / "x.jsonl",
            chamadas[:1],
            perguntas,
            gpu_falsa,
            str,
            lambda: None,
            "",
            "",
            aviso=lambda *_: None,
        )
        raise RuntimeError("deveria ter recusado")
    except SystemExit as recusa:  # um `if` com SystemExit: vale também com python -O
        assert "pasta dados" in str(recusa)
# a comparação: 140 chamadas "medidas" com tempos menores, uma diferença só de espaços e um valor trocado
novos = []
for pos, r in chamadas:
    x = dict(r, processador="gpu 59%", pedido="gpu liberada", ordem_no_registro=pos)
    x["prompt_eval_duration"] = r["prompt_eval_duration"] / 3
    x["eval_duration"] = r["eval_duration"] / 1.25
    x["segundos"] = round(
        r["segundos"]
        - (r["prompt_eval_duration"] - x["prompt_eval_duration"]) / 1e9
        - (r["eval_duration"] - x["eval_duration"]) / 1e9,
        2,
    )
    novos.append(x)
k_esp = next(
    k for k, x in enumerate(novos) if x["pergunta_id"] == "p002" and x["amostra"] == -1 and x["execucao"] == "rag"
)
novos[k_esp] = dict(
    novos[k_esp], conteudo=json.dumps(json.loads(novos[k_esp]["conteudo"]))
)  # mesmo JSON, outros espaços
k_val = next(
    k for k, x in enumerate(novos) if x["pergunta_id"] == "p001" and x["amostra"] == -1 and x["execucao"] == "rag"
)
saida = json.loads(novos[k_val]["conteudo"])
saida["resposta"] = "não" if saida["resposta"].lower().startswith("sim") else "sim"
novos[k_val] = dict(novos[k_val], conteudo=json.dumps(saida, ensure_ascii=False))
res = cp.comparar(base, av, tempos, DADOS, novos)
assert res["respostas"] == {"idêntica": 138, "mesmo JSON": 1, "valor diferente": 1}, res["respostas"]
assert res["valores_diferentes"][0]["pergunta"] == "p001" and res["decisoes"]["perguntas_completas"] == 20
mudou = {(m["pergunta"], m["config"]) for m in res["decisoes"]["mudancas"]}
assert ("p001", "G0") in mudou and all(q == "p001" for q, _ in mudou)
S = sum(r["segundos"] for _, r in chamadas) / sum(x["segundos"] for x in novos)
assert abs(res["tempos"]["S"] - S) < 1e-9 and res["tempos"]["f_medido"] == 0.59
assert abs(res["tempos"]["S_leitura"] - 3) < 1e-6 and abs(res["tempos"]["S_geracao_tok_s"] - 1.25) < 1e-6
k = res["tempos"]["k_inferido"]
assert k is None or abs(1 / ((1 - 0.59) + 0.59 / k) - S) < 1e-9  # o k inferido reproduz o S medido
prev = res["tempos"]["previsto"]
assert (
    1 < prev["DDR3"]["S"] < prev["teto"] and abs(prev["f"] - (tempos.VRAM - tempos.VRAM_FIXA) / tempos.S_TOTAL) < 1e-12
)
assert "Aceleração medida" in cp.relatorio(res)
r_bronze = cp.caminho_do_resumo(DADOS / "bronze" / "respostas.jsonl")  # academic/docs/21, B14: nunca na pasta congelada
assert r_bronze.parent == cp.AQUI / "medicoes" and DADOS.resolve() not in r_bronze.resolve().parents
print(
    f"gpu: 140 chamadas selecionadas na ordem do registro; medição e comparação simuladas ok (S previsto DDR3 = {prev['DDR3']['S']:.2f})"
)

assert impressao(DADOS) == antes, "a pasta dados mudou durante o teste"
print("pasta dados intacta")
print("tudo ok")
