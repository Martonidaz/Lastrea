"""O lakehouse local (L1, lastrea/layers/lakehouse/lakehouse.py), numa pasta temporária.

Confere: as 8 restrições de qualidade voltam vazias; as métricas reproduzem a Tabela 1 do TCC (o teste); o V2 escrito
em SQL acha exatamente a pergunta que o experimento reprovou em V2 (p068); exportar de novo cria uma versão nova, e a
anterior continua legível (time travel); o histórico do R1 e do R2 (outra pasta, não regenerável) aparece no mesmo SQL,
e um nome repetido nas duas pastas é recusado; a leitura própria (delta_table.py) respeita a versão e o esquema,
inclusive de uma versão vazia; nada na pasta lastrea/frozen_experiment/ muda."""
import hashlib
import sys
import tempfile
from pathlib import Path
from lastrea import paths

RAIZ = paths.RAIZ                                           # a raiz do repositório (lastrea.paths, doc 38)
from lastrea.layers.lakehouse import lakehouse as lh  # noqa: E402


def impressao() -> dict:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((paths.EXPERIMENTO).rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


antes = impressao()
pasta = Path(tempfile.mkdtemp())
n = lh.exportar(pasta)
assert n["silver_unidades"] == 112 and n["gold_unidades"] == 110 and n["gold_quarentena"] == 2, n
assert n["lab_perguntas"] == 106 and n["lab_decisoes"] == 530, n

falhas = {k: v for k, v in lh.conferir(pasta).items() if v}
assert not falhas, falhas

con = lh.conectar(pasta)
tabela1 = dict((c, (e, er)) for c, e, er in con.sql(
    "SELECT configuracao, entregues, erradas FROM gold_metricas WHERE conjunto = 'teste'").fetchall())
assert tabela1 == {"LLM": (28, 25), "RAG": (53, 24), "RAG+V": (41, 16), "RAG+C": (52, 23), "RAG+C+V": (40, 15)}, tabela1
v2 = con.sql("SELECT id FROM lab_gulosa WHERE status = 'RESPONDE' AND v1 = 'ok' AND (NOT regexp_matches(citacao, "
             "'^\\s*\\[?[Tt]\\d+\\]?\\s*$') OR TRY_CAST(regexp_extract(citacao, '\\d+') AS INT) NOT BETWEEN 1 "
             "AND n_contexto)").fetchall()
assert v2 == [("p068",)], v2
assert (pasta / "powerbi" / "metricas.parquet").exists()

lh.exportar(pasta)                                              # de novo: versão 1
assert lh.DeltaTable(str(pasta / "gold_unidades")).version() == 1
assert lh.conectar(pasta, versao=0).sql("SELECT count(*) FROM gold_unidades").fetchall() == [(110,)]

historico = Path(tempfile.mkdtemp())                            # o histórico (R1/R2) entra no mesmo SQL
lh.write_deltalake(str(historico / "fonte_selic"), lh.pa.table({"data": ["2026-10-27"], "valor": [15.0]}))
assert lh.conectar(pasta, historico=historico).sql("SELECT count(*) FROM fonte_selic").fetchall() == [(1,)]
assert lh.HISTORICO.name == "history" and lh.HISTORICO != lh.TABELAS
lh.write_deltalake(str(historico / "gold_unidades"), lh.pa.table({"id": ["x"]}))
try:
    lh.conectar(pasta, historico=historico)
    raise AssertionError("aceitou a mesma tabela nas duas pastas")
except AssertionError as erro:
    assert "duas pastas" in str(erro), erro

vazia = historico / "vazia"                                     # a leitura própria (delta_table.py): versão e esquema
lh.write_deltalake(str(vazia), lh.pa.table({"n": lh.pa.array([], lh.pa.int64())}))
lh.write_deltalake(str(vazia), lh.pa.table({"n": [1, 2]}), mode="append")
assert lh.tabela_delta.ler(vazia, versao=0).schema.names == ["n"] and lh.tabela_delta.ler(vazia, versao=0).num_rows == 0
assert lh.tabela_delta.ler(vazia, colunas=["n"]).column("n").to_pylist() == [1, 2]
assert impressao() == antes, "o lakehouse não pode gravar nada em lastrea/frozen_experiment/"
print("tudo ok")
