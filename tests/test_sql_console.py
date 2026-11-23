"""Testes do console SQL do painel (22/11, pedido do Daniel): consultar as tabelas Delta do lakehouse local (L1) como
num notebook ou num CLI de SQL, dentro da Lastrea.

    python tests/test_sql_console.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; ~20 s; sem o Ollama)

O console roda no DuckDB, que sabe muito mais que consultar: ler e gravar qualquer arquivo do computador, baixar
extensões da internet, mudar a própria configuração. Ele só consulta, com quatro travas:
  1. uma instrução por vez, e só das que leem: SELECT (com DESCRIBE, SHOW e SUMMARIZE, que o DuckDB trata como
     SELECT) e EXPLAIN. CREATE, COPY, ATTACH, INSTALL, SET, PRAGMA e duas instruções juntas são recusados;
  2. o acesso a arquivos desligado no DuckDB (enable_external_access = false) e a configuração trancada
     (lock_configuration = true): um SELECT que tenta ler um arquivo do disco é recusado pelo próprio DuckDB;
  3. no máximo 500 linhas na tela (com o aviso de que havia mais);
  4. um limite de tempo: a consulta que passa dele é interrompida.
E ainda: as tabelas (com as colunas e os tipos) e o time travel (a versão de uma tabela Delta); sem as tabelas
exportadas, a mensagem diz como exportar; as rotas exigem a sessão, e só quem pode mudar exporta.
Termina em "tudo ok".
"""

import hashlib
import os
import sys
import tempfile
from pathlib import Path

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
TMP = Path(tempfile.mkdtemp(prefix="console-sql-"))
CHAVE = "tcc-chave-so-do-teste-do-console"
os.environ.update(
    {
        "LASTREA_BANCO": str(TMP / "queries.sqlite"),
        "LASTREA_EVENTOS": str(TMP / "events.jsonl"),
        "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
        "LASTREA_OLLAMA": "http://127.0.0.1:9",
        "LASTREA_LOGS": str(TMP / "data"),
        "LASTREA_LAKEHOUSE_TABELAS": str(TMP / "tables"),
        "LASTREA_LAKEHOUSE_HISTORICO": str(TMP / "history"),
        "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
    }
)
sys.dont_write_bytecode = True

from fastapi.testclient import TestClient  # noqa: E402

from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.configuration import carregar  # noqa: E402
from lastrea.layers.lakehouse import console  # noqa: E402
from lastrea.layers.lakehouse import lakehouse as lh

TABELAS, HIST = TMP / "tables", TMP / "history"

# ---------------------------------------------------------------- 0. sem as tabelas
try:
    console.consultar("SELECT 1", TABELAS, HIST)
    raise AssertionError("consultou sem as tabelas")
except console.SemTabelas as erro:
    assert "exportar" in str(erro), erro
lh.exportar(TABELAS)

# ---------------------------------------------------------------- 1. as tabelas e uma consulta
ts = console.tabelas(TABELAS, HIST)
nomes = [t["nome"] for t in ts]
assert {"gold_metricas", "gold_unidades", "lab_decisoes", "lab_perguntas"} <= set(nomes), nomes
metricas = next(t for t in ts if t["nome"] == "gold_metricas")
assert (
    metricas["linhas"] > 0
    and metricas["versao"] == 0
    and {"configuracao", "risco"} <= {c["nome"] for c in metricas["colunas"]}
), metricas
r = console.consultar(
    "SELECT configuracao, risco FROM gold_metricas WHERE conjunto = 'teste' ORDER BY configuracao", TABELAS, HIST
)
assert r["colunas"] == ["configuracao", "risco"] and len(r["linhas"]) == 5 and not r["truncado"] and r["ms"] >= 0, r
assert all(isinstance(linha[1], float) for linha in r["linhas"]), r["linhas"]
r = console.consultar("DESCRIBE lab_perguntas", TABELAS, HIST)
assert "pergunta" in [linha[0] for linha in r["linhas"]]
r = console.consultar("SELECT * FROM range(2000)", TABELAS, HIST)
assert len(r["linhas"]) == 500 and r["truncado"], (len(r["linhas"]), r["truncado"])
print("console: as tabelas com as colunas; a consulta; DESCRIBE; no máximo 500 linhas, com o aviso")

# ---------------------------------------------------------------- 2. as travas
segredo = TMP / "segredo.csv"
segredo.write_text("senha\nnao-deve-sair\n", encoding="utf-8")
recusadas = {
    "CREATE TABLE x AS SELECT 1": "só consultas",
    f"COPY (SELECT 1) TO '{(TMP / 'saida.csv').as_posix()}'": "só consultas",
    "INSTALL httpfs": "só consultas",
    f"ATTACH '{(TMP / 'outro.db').as_posix()}'": "só consultas",
    "SET enable_external_access = true": "só consultas",
    "PRAGMA enable_profiling": "só consultas",  # um PRAGMA que muda o estado (tipo PRAGMA)
    "PRAGMA threads = 1": "só consultas",  # um PRAGMA que muda a configuração (tipo SET)
    "SELECT 1; SELECT 2": "uma instrução por vez",
    f"SELECT * FROM read_csv('{segredo.as_posix()}')": "arquivo",
    "": "escreva uma consulta",
}
for sql, motivo in recusadas.items():
    try:
        console.consultar(sql, TABELAS, HIST)
        raise AssertionError(f"aceitou: {sql}")
    except console.Recusada as erro:
        assert motivo in str(erro), (sql, str(erro))
assert not (TMP / "saida.csv").exists() and not (TMP / "outro.db").exists()
# 23/11: na DuckDB 1.5 (a do requirements.txt), o analisador reescreve os PRAGMAs que só leem como um SELECT numa
# função de tabela ("PRAGMA version" vira "SELECT * FROM pragma_version()"): é uma consulta, e o console a aceita. Na
# 2.0 ele vem como PRAGMA e é recusado. Nas duas, nada muda: ou a recusa, ou só a versão.
try:
    r = console.consultar("PRAGMA version", TABELAS, HIST)
    assert "library_version" in r["colunas"] and len(r["linhas"]) == 1, r
except console.Recusada as erro:
    assert "só consultas" in str(erro), str(erro)
try:
    console.consultar(
        "SELECT sum(a.range * b.range) FROM range(100000) a, range(100000) b", TABELAS, HIST, segundos=0.3
    )
    raise AssertionError("a consulta lenta não foi interrompida")
except console.Recusada as erro:
    assert "segundos" in str(erro), erro
print("travas: só SELECT e EXPLAIN, uma instrução por vez, nenhum arquivo do disco, a configuração trancada, o tempo")

# ---------------------------------------------------------------- 3. o time travel
lh.exportar(TABELAS)  # uma versão nova de cada tabela
assert next(t for t in console.tabelas(TABELAS, HIST) if t["nome"] == "gold_metricas")["versao"] == 1
r0 = console.consultar("SELECT count(*) FROM gold_metricas", TABELAS, HIST, versao=0)
r1 = console.consultar("SELECT count(*) FROM gold_metricas", TABELAS, HIST)
assert r0["linhas"] == r1["linhas"] and r0["versao"] == 0, (r0, r1)
print("time travel: a versão 0 e a última de cada tabela Delta")

# ---------------------------------------------------------------- 4. as rotas
estado = modulo_app.montar_estado(carregar(), reproducao=True)
cliente = TestClient(modulo_app.criar_app(estado), base_url="http://127.0.0.1:8000")
assert cliente.post("/admin/sql", json={"consulta": "SELECT 1"}).status_code == 401
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}
r = cliente.get("/admin/sql/tabelas", headers=S)
assert r.status_code == 200 and "gold_metricas" in [t["nome"] for t in r.json()["tabelas"]], r.text[:300]
r = cliente.post("/admin/sql", json={"consulta": "SELECT configuracao FROM gold_metricas LIMIT 2"}, headers=S)
assert r.status_code == 200 and r.json()["colunas"] == ["configuracao"] and len(r.json()["linhas"]) == 2, r.text[:300]
r = cliente.post("/admin/sql", json={"consulta": "DROP TABLE gold_metricas"}, headers=S)
assert r.status_code == 400 and "só consultas" in r.json()["erro"], r.text
r = cliente.post("/admin/sql", json={"consulta": "SELECT * FROM tabela_que_nao_existe"}, headers=S)
assert r.status_code == 400 and "tabela_que_nao_existe" in r.json()["erro"], r.text
r = cliente.post("/admin/sql/exportar", headers=S)
assert r.status_code == 200 and r.json()["tabelas"]["gold_metricas"] > 0, r.text[:300]
assert cliente.get("/admin/sql/tabelas").status_code == 401
print("rotas: 401 sem a sessão; as tabelas; a consulta; 400 com o motivo; exportar as tabelas pelo painel")
print("tudo ok")
