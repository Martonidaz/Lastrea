"""A conferência do estudo 2 na janela (academic/research/study2/ferramentas/conferir_janela.py), sem abrir a janela: testa a Mesa,
que é onde está toda a lógica. Confere que:
(1) ela lê as 214 candidatas, as decisões e o 2º conferente;
(2) cada decisão sai no MESMO formato do estudo2.py conferir, e o estudo2.decisoes() e o selar a leem;
(3) recusa o que o selo não poderia usar: correção sem valor do tipo, correção no estrato C, descarte sem motivo;
(4) trocar uma decisão acrescenta uma linha, e vale a última;
(5) a marca amarela cai no segmento do original que tem o valor da resposta;
(6) o arquivo de verdade (academic/research/study2/conferencia.jsonl) e a pasta lastrea/frozen_experiment/ não mudam;
(7) o modo --estudo1 lê só as 13 divergências do 2º conferente no gabarito do estudo 1 e grava à parte."""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(RAIZ / "lastrea" / "academic" / "research" / "study2" / "ferramentas"))
import conferir_janela as cj  # noqa: E402

e2 = cj.e2
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "ausente"


def impressao_experimento() -> dict:
    return {str(p): sha(p) for p in sorted((RAIZ / "lastrea" / "frozen_experiment").rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


REAL = RAIZ / "lastrea" / "academic" / "research" / "study2" / "conferencia.jsonl"
antes_real, antes_exp = sha(REAL), impressao_experimento()
antes_e1 = sha(RAIZ / "lastrea" / "academic" / "research" / "study2" / "conferencia_estudo1.jsonl")
tmp = Path(tempfile.mkdtemp())
mesa = cj.Mesa("Teste", arquivo=tmp / "conferencia.jsonl")

# (1) o que ela lê
n = mesa.contagem()
assert n["total"] == 214 and n["total_A"] == 155 and n["total_C"] == 59 and n["feitas"] == 0, n
assert set(mesa.segundo) == {c["id"] for c in mesa.candidatas if c["estrato"] == "A"}, "o 2º conferente leu as 155 do A"
assert mesa.modelo_segundo == "gemma2:9b"
assert mesa.ids("pendentes") == [c["id"] for c in mesa.candidatas]
assert len(mesa.ids("divergências")) == sum(not s["concorda"] for s in mesa.segundo.values())
print(f"lê as 214 (155 A, 59 C) e as {len(mesa.ids('divergências'))} divergências do 2º conferente")

# (2) o formato, igual ao do estudo2.conferir_humano
a_bool = next(c for c in mesa.candidatas if c["estrato"] == "A" and c["tipo"] == "booleano")
a_val = next(c for c in mesa.candidatas if c["estrato"] == "A" and c["tipo"] == "percentual")
um_c = next(c for c in mesa.candidatas if c["estrato"] == "C")
d1 = mesa.decidir(a_bool["id"], "aprovada")
assert list(d1) == ["id", "decisao", "conferente", "em"] and d1["conferente"] == "Teste"
d2 = mesa.decidir(a_val["id"], "corrigida", resposta=" 0,10% ")
assert list(d2) == ["id", "decisao", "conferente", "em", "resposta", "motivo"]
assert d2["resposta"] == "0,10%" and d2["motivo"] == cj.MOTIVO_CORRECAO
d3 = mesa.decidir(um_c["id"], "descartada", motivo="a base responde")
assert list(d3) == ["id", "decisao", "conferente", "em", "motivo"]
linhas = [json.loads(l) for l in (tmp / "conferencia.jsonl").read_text(encoding="utf-8").splitlines()]
assert linhas == [d1, d2, d3]
print("cada decisão sai numa linha, com as chaves do estudo2.py, na ordem")

# (3) o que ela recusa
for args, kw in (((a_val["id"], "corrigida"), {"resposta": "não sei"}),         # sem valor do tipo
                 ((um_c["id"], "corrigida"), {"resposta": "10%"}),               # C não se corrige
                 ((a_bool["id"], "descartada"), {"motivo": "  "}),               # descarte sem motivo
                 ((a_bool["id"], "descartada"), {"motivo": "a base responde"}),  # motivo só do C
                 ((a_bool["id"], "talvez"), {})):
    try:
        mesa.decidir(*args, **kw)
        raise AssertionError(f"devia recusar {args} {kw}")
    except ValueError:
        pass
assert len((tmp / "conferencia.jsonl").read_text(encoding="utf-8").splitlines()) == 3, "recusa não grava nada"
print("recusa correção sem valor, correção no C, descarte sem motivo e o motivo do C no A, sem gravar")

# (4) trocar a decisão: uma linha a mais, vale a última (como no estudo2.decisoes)
mesa.decidir(a_bool["id"], "descartada", motivo="ambígua")
assert len((tmp / "conferencia.jsonl").read_text(encoding="utf-8").splitlines()) == 4
assert cj.Mesa("Teste", arquivo=tmp / "conferencia.jsonl").decisoes[a_bool["id"]]["decisao"] == "descartada"
with open(tmp / "conferencia.jsonl", "a", encoding="utf-8") as f:   # alguém salvou sem o \n final
    f.write(json.dumps({"id": "x", "decisao": "aprovada"}))
mesa.decidir(a_bool["id"], "aprovada")
assert [json.loads(l)["id"] for l in (tmp / "conferencia.jsonl").read_text(encoding="utf-8").splitlines()][-2:] == \
    ["x", a_bool["id"]], "sem \\n no fim, a linha nova não cola na anterior"
print("trocar a decisão acrescenta uma linha e vale a última; um arquivo sem \\n final não corrompe")

# (5) a marca: o segmento com o valor da resposta, e o número escrito igual
com_valor = sem = 0
for c in mesa.candidatas:
    if c["estrato"] != "A" or c["tipo"] == "booleano":
        continue
    blocos = mesa.original(c["id"])
    assert blocos and all(b["texto"] for b in blocos), f"{c['id']}: o original foi localizado"
    marcas = [m for b in blocos for _, m in mesa.marcar(c["id"], b["texto"])]
    if "valor" in marcas:
        com_valor += 1
    else:
        sem += 1
    for b in blocos:                                              # colados, os segmentos são o texto inteiro
        assert "".join(s for s, _ in mesa.marcar(c["id"], b["texto"])) == b["texto"]
assert com_valor >= 0.95 * (com_valor + sem), (com_valor, sem)
assert cj.pedacos("de 0,20% a.a. e 10,20 e 0,205", ["0,20"]) == [("de ", False), ("0,20", True),
                                                                  ("% a.a. e 10,20 e 0,205", False)]
hits, total, dentro = mesa.busca("custódia")
assert total >= dentro > 0 and hits[0]["no_recorte"] and mesa.busca("a") == ([], 0, 0)
assert mesa.aviso_correcao(a_val["id"], "99,99%") and not mesa.aviso_correcao(a_val["id"], a_val["resposta"])
print(f"a marca amarela acha o valor no original em {com_valor} de {com_valor + sem} candidatas com valor; "
      "a busca e o aviso de correção funcionam")

# (2b) de ponta a ponta: as 214 decididas pela Mesa, e o selar do estudo2.py lê e sorteia 88 A + 32 C
pasta = tmp / "selo"
pasta.mkdir()
shutil.copy(RAIZ / "lastrea" / "academic" / "research" / "study2" / "filtradas.jsonl", pasta / "filtradas.jsonl")
arq_antes, aqui_antes = dict(e2.ARQ), e2.AQUI
try:
    setattr(e2, "ARQ", {k: pasta / f"{k}.jsonl" for k in e2.ARQ})
    setattr(e2, "AQUI", pasta)
    m2 = cj.Mesa("Teste", arquivo=e2.ARQ["conferencia"], filtradas=e2.ARQ["filtradas"],
                 segundo=RAIZ / "lastrea" / "academic" / "research" / "study2" / "segundo_estudo2.jsonl")
    while (k := m2.proxima_pendente()) is not None:
        c = m2.por_id[k]
        if c["tipo"] == "percentual":
            m2.decidir(k, "corrigida", resposta="1%")
        else:
            m2.decidir(k, "aprovada")
    assert m2.contagem()["feitas"] == 214 and e2.decisoes() == m2.decisoes
    e2.selar(2026)
    final = e2.base.ler_jsonl(e2.ARQ["perguntas"])
    assert sum(c["estrato"] == "A" for c in final) == 88 and sum(c["estrato"] == "C" for c in final) == 32
    assert all(c["resposta"] == "1%" for c in final if c["tipo"] == "percentual"), "o selo usa a resposta corrigida"
finally:
    setattr(e2, "ARQ", arq_antes)
    setattr(e2, "AQUI", aqui_antes)
print("de ponta a ponta: as 214 decididas pela janela, e o selar do estudo2.py sorteia 88 A + 32 C com as correções")

# (7) o modo do estudo 1: as 13 divergências do 2º conferente no gabarito congelado, num arquivo à parte
m1 = cj.mesa_estudo1("Teste", arquivo=tmp / "conferencia_estudo1.jsonl")
assert m1.estudo == 1 and m1.contagem()["total"] == 13 and all(c["id"].startswith("p") for c in m1.candidatas)
assert all(not m1.segundo[c["id"]]["concorda"] for c in m1.candidatas), "só as divergentes"
for c in m1.candidatas:
    marcas = [m for b in m1.original(c["id"]) for _, m in m1.marcar(c["id"], b["texto"])]
    assert "valor" in marcas, f"{c['id']}: o valor do gabarito marcado no original"
m1.decidir(m1.candidatas[0]["id"], "aprovada")
assert cj.mesa_estudo1("Teste", arquivo=tmp / "conferencia_estudo1.jsonl").contagem()["feitas"] == 1
assert not (RAIZ / "lastrea" / "academic" / "research" / "study2" / "conferencia_estudo1.jsonl").exists() or sha(
    RAIZ / "lastrea" / "academic" / "research" / "study2" / "conferencia_estudo1.jsonl") == antes_e1
print("o modo do estudo 1: as 13 divergências, com o valor do gabarito marcado no original, num arquivo à parte")

# (6) nada de verdade mudou
assert sha(REAL) == antes_real, "o teste não pode gravar no conferencia.jsonl de verdade"
assert impressao_experimento() == antes_exp, "nada em lastrea/frozen_experiment/ pode mudar"
shutil.rmtree(tmp)
print("o conferencia.jsonl de verdade e a pasta lastrea/frozen_experiment/ não mudaram")
