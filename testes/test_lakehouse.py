"""O lakehouse local (L1, ferramentas/lakehouse/lakehouse.py), numa pasta temporária.

Confere: as 8 restrições de qualidade voltam vazias; as métricas reproduzem a Tabela 1 do TCC (o teste); o V2 escrito
em SQL acha exatamente a pergunta que o experimento reprovou em V2 (p068); exportar de novo cria uma versão nova, e a
anterior continua legível (time travel); nada na pasta experimento/ muda."""
import hashlib
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ferramentas" / "lakehouse"))
import lakehouse as lh  # noqa: E402


def impressao() -> dict:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((RAIZ / "experimento").rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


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
             "'^\\s*\\[?[Tt]\\d+\\]?\\s*$') OR CAST(regexp_extract(citacao, '\\d+') AS INT) NOT BETWEEN 1 "
             "AND n_contexto)").fetchall()
assert v2 == [("p068",)], v2
assert (pasta / "powerbi" / "metricas.parquet").exists()

lh.exportar(pasta)                                              # de novo: versão 1
assert lh.DeltaTable(str(pasta / "gold_unidades")).version() == 1
assert lh.conectar(pasta, versao=0).sql("SELECT count(*) FROM gold_unidades").fetchall() == [(110,)]
assert impressao() == antes, "o lakehouse não pode gravar nada em experimento/"
print("tudo ok")
