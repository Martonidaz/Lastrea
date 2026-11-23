"""O console SQL do painel (22/11, pedido do Daniel): as tabelas Delta do lakehouse local (L1), consultadas em SQL de
dentro da Lastrea, como num notebook ou num CLI de SQL. O motor é o mesmo do `lakehouse.py sql`: o DuckDB, com cada
tabela Delta registrada como visão (lakehouse.conectar).

O DuckDB sabe muito mais que consultar: lê e grava qualquer arquivo do computador (read_csv, COPY), anexa outros
bancos (ATTACH), baixa extensões da internet (INSTALL) e muda a própria configuração (SET). No console, ele só consulta:

  1. uma instrução por vez, e só das que leem: SELECT (o DuckDB trata DESCRIBE, SHOW e SUMMARIZE como SELECT) e
     EXPLAIN. O tipo vem do próprio analisador do DuckDB (extract_statements), e não de procurar palavras no texto,
     que um comentário ou uma maiúscula enganariam;
  2. depois de registrar as tabelas, o acesso a arquivos é desligado (enable_external_access = false) e a configuração,
     trancada (lock_configuration = true): nem um SELECT com read_csv lê o disco, e nenhum SET desfaz isso;
  3. no máximo `limite` linhas voltam (500), com o aviso de que havia mais;
  4. um relógio interrompe a consulta que passa de `segundos` (con.interrupt).

As tabelas ficam onde o `lakehouse.py exportar` as grava (lastrea/layers/lakehouse/tables e history); as variáveis
LASTREA_LAKEHOUSE_TABELAS e LASTREA_LAKEHOUSE_HISTORICO trocam as pastas (os testes usam uma pasta temporária)."""

import datetime
import decimal
import os
import threading
import time
from pathlib import Path

import duckdb
from deltalake import DeltaTable

from lastrea.layers.lakehouse import lakehouse as lh

LIMITE, SEGUNDOS = 500, 10
TIPOS_QUE_LEEM = {duckdb.StatementType.SELECT, duckdb.StatementType.EXPLAIN}


class Recusada(ValueError):
    """A consulta não roda: o motivo, em palavras, para a tela."""


class SemTabelas(Recusada):
    """Nenhuma tabela Delta exportada ainda."""


def pastas() -> tuple[Path, Path]:
    return (
        Path(os.environ.get("LASTREA_LAKEHOUSE_TABELAS") or lh.TABELAS),
        Path(os.environ.get("LASTREA_LAKEHOUSE_HISTORICO") or lh.HISTORICO),
    )


def _conectar(pasta: Path, historico: Path, versao: int | None = None):
    if not lh.pastas_delta(pasta, historico):
        raise SemTabelas(
            'ainda não há tabelas: exporte com o botão "Exportar as tabelas" (ou, no terminal, '
            "python -m lastrea.layers.lakehouse.lakehouse exportar)"
        )
    try:
        con = lh.conectar(pasta, versao, historico)
    except Exception as erro:  # uma versão que a tabela não tem, por exemplo
        raise Recusada(f"não deu para abrir as tabelas na versão {versao}: {erro}") from None
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con


def _valor(v):
    """Um valor do DuckDB que o JSON aceita."""
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, (datetime.date, datetime.datetime, datetime.time)):
        return v.isoformat()
    if isinstance(v, (bytes, bytearray)):
        return bytes(v).hex()
    if isinstance(v, (list, tuple)):
        return [_valor(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _valor(x) for k, x in v.items()}
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    return str(v)


def tabelas(pasta: Path, historico: Path) -> list[dict]:
    """Cada tabela: o nome, a pasta (tables ou history), as colunas com o tipo, as linhas e a versão Delta mais nova."""
    achadas = lh.pastas_delta(pasta, historico)
    if not achadas:
        return []
    con = _conectar(pasta, historico)
    saida = []
    for nome, caminho in achadas.items():
        colunas = [{"nome": c[0], "tipo": c[1]} for c in con.execute(f'DESCRIBE "{nome}"').fetchall()]
        saida.append(
            {
                "nome": nome,
                "pasta": caminho.parent.name,
                "colunas": colunas,
                "linhas": con.execute(f'SELECT count(*) FROM "{nome}"').fetchone()[0],
                "versao": DeltaTable(str(caminho)).version(),
            }
        )
    return saida


def consultar(
    sql: str, pasta: Path, historico: Path, versao: int | None = None, limite: int = LIMITE, segundos: float = SEGUNDOS
) -> dict:
    """{colunas, linhas, truncado, ms, versao} ou Recusada (o motivo)."""
    if not (sql or "").strip():
        raise Recusada("escreva uma consulta, por exemplo: SELECT * FROM gold_metricas")
    con = _conectar(pasta, historico, versao)
    try:
        instrucoes = con.extract_statements(sql)
    except duckdb.Error as erro:
        raise Recusada(str(erro).splitlines()[0]) from None
    if len(instrucoes) != 1:
        raise Recusada("uma instrução por vez")
    if instrucoes[0].type not in TIPOS_QUE_LEEM:
        raise Recusada("o console faz só consultas: SELECT, DESCRIBE, SHOW, SUMMARIZE ou EXPLAIN")
    relogio = threading.Timer(segundos, con.interrupt)
    relogio.start()
    t0 = time.perf_counter()
    try:
        cursor = con.execute(sql)
        linhas = cursor.fetchmany(limite + 1)
        colunas = [d[0] for d in cursor.description or []]
    except duckdb.PermissionException:
        raise Recusada("o console não lê arquivo do disco: só as tabelas do lakehouse") from None
    except duckdb.InterruptException:
        raise Recusada(f"a consulta passou de {segundos:g} segundos e foi interrompida") from None
    except duckdb.Error as erro:
        raise Recusada(str(erro).splitlines()[0]) from None
    finally:
        relogio.cancel()
        ms = round((time.perf_counter() - t0) * 1000, 1)
    return {
        "colunas": colunas,
        "linhas": [[_valor(v) for v in linha] for linha in linhas[:limite]],
        "truncado": len(linhas) > limite,
        "ms": ms,
        "versao": versao,
    }
