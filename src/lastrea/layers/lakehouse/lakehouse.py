r"""L1: a Lastrea como lakehouse local. As camadas viram tabelas Delta; o SQL é do DuckDB (academic/docs/19).

Na raiz do repositório:

  python lastrea\layers\lakehouse\lakehouse.py exportar      # grava as tabelas Delta (cada execução = uma versão nova)
  python lastrea\layers\lakehouse\lakehouse.py conferir      # as restrições de qualidade em SQL: todas têm de voltar vazias
  python lastrea\layers\lakehouse\lakehouse.py sql "SELECT configuracao, risco FROM gold_metricas WHERE conjunto='teste'"
  python lastrea\layers\lakehouse\lakehouse.py versoes gold_unidades    # o histórico (time travel)

Por que assim (academic/docs/19):
  - os dados ficam em formato ABERTO (Parquet + o registro de transações do Delta), e o motor é trocável: as mesmas
    pastas sobem para o Databricks sem conversão (L2);
  - grava com o pacote deltalake (delta-rs) e consulta com o DuckDB sobre o Arrow, sem extensão baixada na hora;
  - só LÊ a pasta lastrea/frozen_experiment/ e o lineage.json; grava em lastrea/layers/lakehouse/tabelas/ (fora do Git, regenerável:
    o `exportar` refaz tudo a partir do experimento).

Duas pastas, porque os dados têm naturezas diferentes:
  - tabelas/   o experimento como tabelas; REGENERÁVEL (apagou, roda `exportar` de novo);
  - history/ o que o R1 (recaptura) e o R2 (Selic) acumulam dia a dia; NÃO se regenera: o site de ontem já mudou.
    Também fica fora do Git (muda todo dia), mas a pasta do repositório está no OneDrive, que guarda a cópia.
O `conectar` registra as tabelas das duas pastas; para o SQL, é um lakehouse só.
"""

import argparse
import json
import sys
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from deltalake import DeltaTable, write_deltalake

from lastrea import paths
from lastrea.layers.lakehouse import delta_table as tabela_delta  # a leitura sem o sistema de arquivos do deltalake

DADOS = paths.EXPERIMENTO / "dados"
LINHAGEM = paths.PACOTE / "lineage" / "lineage.json"
TABELAS = paths.LAKEHOUSE / "tables"  # regenerável: o experimento como tabelas (data/, fora do Git)
HISTORICO = paths.LAKEHOUSE / "history"  # NÃO regenerável: o que o R1 e o R2 acumulam
CONFIGS = {"B0": "LLM", "G0": "RAG", "G1": "RAG+V", "A1": "RAG+C", "A3": "RAG+C+V"}


def jsonl(caminho: Path) -> list[dict]:
    return [json.loads(linha) for linha in caminho.read_text(encoding="utf-8").splitlines() if linha.strip()]


def renomear_sha(linhas: list[dict]) -> list[dict]:
    """'_fonte_sha256' -> 'fonte_sha256' (nome de coluna sem o sublinhado inicial, que o SQL estranha)."""
    return [{("fonte_sha256" if k == "_fonte_sha256" else k): v for k, v in u.items()} for u in linhas]


def tabelas_de_origem() -> dict[str, list[dict]]:
    """Cada tabela como lista de linhas. Bronze, Silver e Gold vêm dos arquivos congelados; lab_*, do lineage.json
    (gerado a partir deles e conferido pelo test_tools.py)."""
    lin = json.loads(LINHAGEM.read_text(encoding="utf-8"))
    perguntas, gulosas, decisoes = [], [], []
    for q in lin["perguntas"]:
        perguntas.append(
            {k: q[k] for k in ("id", "estrato", "tipo", "pergunta", "gabarito", "conjunto", "piloto")}
            | {
                "grupo": "com resposta na base" if q["estrato"] == "A" else "sem resposta na base",
                "evidencias": q["evidencias"],
                "termos_c": q["termos_c"],
            }
        )
        g = next((c for c in q["chamadas"] if c["execucao"] == "rag" and c["amostra"] == -1), {})
        v = q["validacao"]
        gulosas.append(
            {
                "id": q["id"],
                "status": g.get("status"),
                "resposta": g.get("resposta"),
                "citacao": g.get("citacao"),
                "n_contexto": len(q["contexto"]),
                "contexto": [c["id"] for c in q["contexto"]],
                "s": q.get("consistencia", {}).get("s"),
                "v1": v.get("V1"),
                "v2": v.get("V2"),
                "v3": v.get("V3"),
            }
        )
        for cod, nome in CONFIGS.items():
            decisoes.append(
                {
                    "id": q["id"],
                    "configuracao": nome,
                    "codigo": cod,
                    "entregue": bool(q["decisao"]["entrega"][cod]),
                    "acerto": bool(q["decisao"]["acerto"][cod]),
                    "motivo": q["decisao"]["motivo"],
                }
            )
    oficial = json.loads((DADOS / "laboratorio" / "resultados_teste.json").read_text(encoding="utf-8"))
    respostas = [
        {
            k: r.get(k)
            for k in (
                "pergunta_id",
                "execucao",
                "amostra",
                "temperatura",
                "semente",
                "contexto",
                "mensagem_sha",
                "conteudo",
                "segundos",
                "prompt_eval_count",
                "eval_count",
                "modelo",
                "digest",
                "em",
            )
        }
        for r in jsonl(DADOS / "bronze" / "respostas.jsonl")
    ]
    return {
        "bronze_manifesto": jsonl(DADOS / "bronze" / "manifesto.jsonl"),
        "bronze_respostas": respostas,
        "silver_unidades": renomear_sha(jsonl(DADOS / "silver" / "unidades.jsonl")),
        "gold_unidades": renomear_sha(jsonl(DADOS / "gold" / "unidades.jsonl")),
        "gold_quarentena": renomear_sha(jsonl(DADOS / "gold" / "quarentena.jsonl")),
        "lab_perguntas": perguntas,
        "lab_gulosa": gulosas,
        "lab_decisoes": decisoes,
        "lab_oficial": [
            {"configuracao": CONFIGS[c], "entregues": d["entregues"], "precisao": d["P"][0]}
            for c, d in oficial["configuracoes"].items()
        ],
    }


# As métricas da Gold analítica: o que a Tabela 1 do TCC mostra, calculado em SQL a partir das decisões.
SQL_METRICAS = """
SELECT p.conjunto, d.configuracao,
       count(*)                                                AS perguntas,
       count_if(d.entregue)                                    AS entregues,
       count_if(d.entregue AND d.acerto)                       AS certas,
       count_if(d.entregue AND NOT d.acerto)                   AS erradas,
       count_if(NOT d.entregue AND p.estrato = 'C')            AS abstencoes_corretas,
       count_if(NOT d.entregue AND p.estrato = 'A')            AS abstencoes_indevidas,
       count_if(d.entregue AND NOT d.acerto) / nullif(count_if(d.entregue), 0)      AS risco,
       count_if(d.entregue AND d.acerto) / nullif(count_if(p.estrato = 'A'), 0)     AS revocacao
FROM lab_decisoes d JOIN lab_perguntas p USING (id)
GROUP BY ALL ORDER BY p.conjunto, d.configuracao
"""

# As restrições de qualidade: cada consulta devolve as linhas que VIOLAM a regra; vazia = ok.
RESTRICOES = {
    "gold: id único": "SELECT id FROM gold_unidades GROUP BY id HAVING count(*) > 1",
    "reconciliação: silver = gold + quarentena (112 = 110 + 2)": "SELECT * FROM (SELECT (SELECT count(*) FROM silver_unidades) s, (SELECT count(*) FROM gold_unidades) g, "
    "(SELECT count(*) FROM gold_quarentena) q) WHERE s <> g + q",
    "chave estrangeira: unidade -> fonte do manifesto": "SELECT u.id FROM silver_unidades u ANTI JOIN bronze_manifesto m ON u.fonte = m.fonte",
    "proveniência: SHA-256 da unidade = SHA-256 da fonte": "SELECT u.id FROM silver_unidades u JOIN bronze_manifesto m ON u.fonte = m.fonte "
    "WHERE u.fonte_sha256 <> m.sha256",
    "chave estrangeira: evidência do gabarito -> unidade": "SELECT p.id, e AS evidencia FROM lab_perguntas p, unnest(p.evidencias) t(e) "
    "WHERE NOT EXISTS (SELECT 1 FROM silver_unidades u WHERE u.id = e OR u.id LIKE e || '.%')",
    "estratos coerentes: A com evidência, C sem": "SELECT id FROM lab_perguntas WHERE (estrato = 'A') <> (len(evidencias) > 0)",
    "métricas = resultados oficiais do teste": "SELECT o.configuracao, o.entregues, m.entregues AS calc FROM lab_oficial o "
    "JOIN gold_metricas m ON m.configuracao = o.configuracao AND m.conjunto = 'teste' "
    "WHERE o.entregues <> m.entregues OR abs((1 - o.precisao) - m.risco) > 1e-9",
    # V2 do experimento escrito como integridade referencial: a citação aponta para um trecho que existe?
    # Tem de achar EXATAMENTE as perguntas que o experimento reprovou em V2 (devolve a diferença simétrica).
    "V2 em SQL = V2 do experimento": "WITH sql_v2 AS (SELECT id FROM lab_gulosa WHERE status = 'RESPONDE' AND v1 = 'ok' AND ("
    "  NOT regexp_matches(citacao, '^\\s*\\[?[Tt]\\d+\\]?\\s*$') OR "
    "  TRY_CAST(regexp_extract(citacao, '\\d+') AS INT) NOT BETWEEN 1 AND n_contexto)), "
    "exp_v2 AS (SELECT id FROM lab_gulosa WHERE v2 = 'falhou') "
    "(SELECT id, 'só no SQL' AS onde FROM sql_v2 EXCEPT SELECT id, 'só no SQL' FROM exp_v2) UNION ALL "
    "(SELECT id, 'só no experimento' FROM exp_v2 EXCEPT SELECT id, 'só no experimento' FROM sql_v2)",
}


def tabela_arrow(rel) -> pa.Table:
    """O resultado como tabela Arrow (o DuckDB 2.x devolve um leitor em lotes; o 1.x, a tabela)."""
    t = rel.arrow()
    return t.read_all() if hasattr(t, "read_all") else t


def pastas_delta(*pastas: Path) -> dict[str, Path]:
    """nome da tabela -> pasta Delta, juntando as pastas dadas (a que não existe é ignorada)."""
    achadas = {}
    for pasta in pastas:
        for t in sorted(p for p in pasta.glob("*") if (p / "_delta_log").is_dir()):
            assert t.name not in achadas, f"a tabela {t.name} existe em duas pastas: {achadas[t.name]} e {t}"
            achadas[t.name] = t
    return achadas


def conectar(
    pasta: Path = TABELAS, versao: int | None = None, historico: Path = HISTORICO
) -> duckdb.DuckDBPyConnection:
    """Uma conexão DuckDB com cada tabela Delta (das tabelas e do histórico) registrada como visão, na versão pedida
    ou na última."""
    con = duckdb.connect()
    for nome, t in pastas_delta(pasta, historico).items():
        con.register(nome, tabela_delta.dataset(t, versao))
    return con


def exportar(pasta: Path = TABELAS) -> dict[str, int]:
    pasta.mkdir(parents=True, exist_ok=True)
    contagens = {}
    for nome, linhas in tabelas_de_origem().items():
        write_deltalake(str(pasta / nome), pa.Table.from_pylist(linhas), mode="overwrite", schema_mode="overwrite")
        contagens[nome] = len(linhas)
    con = conectar(pasta)
    metricas = tabela_arrow(con.sql(SQL_METRICAS))
    write_deltalake(str(pasta / "gold_metricas"), metricas, mode="overwrite", schema_mode="overwrite")
    contagens["gold_metricas"] = metricas.num_rows
    (pasta / "powerbi").mkdir(exist_ok=True)  # o Power BI lê Parquet nativamente (academic/docs/19)
    pq.write_table(metricas, pasta / "powerbi" / "metricas.parquet")
    pq.write_table(
        tabela_arrow(
            con.sql("SELECT d.*, p.conjunto, p.estrato, p.tipo FROM lab_decisoes d JOIN lab_perguntas p USING (id)")
        ),
        pasta / "powerbi" / "decisoes.parquet",
    )
    return contagens


def conferir(pasta: Path = TABELAS) -> dict[str, list]:
    con = conectar(pasta)
    return {nome: con.sql(sql).fetchall() for nome, sql in RESTRICOES.items()}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="etapa", required=True)
    sub.add_parser("exportar")
    sub.add_parser("conferir")
    s = sub.add_parser("sql")
    s.add_argument("consulta")
    s.add_argument("--versao", type=int)
    v = sub.add_parser("versoes")
    v.add_argument("tabela")
    a = p.parse_args()
    if a.etapa == "exportar":
        for nome, n in exportar().items():
            print(f"{nome:20} {n:6d} linhas   versão {DeltaTable(str(TABELAS / nome)).version()}")
    elif a.etapa == "conferir":
        falhas = 0
        for nome, linhas in conferir().items():
            print(f"{'ok    ' if not linhas else 'FALHOU'} {nome}" + (f": {linhas[:5]}" if linhas else ""))
            falhas += bool(linhas)
        sys.exit(1 if falhas else 0)
    elif a.etapa == "sql":
        print(conectar(versao=a.versao).sql(a.consulta))
    else:
        tabelas = pastas_delta(TABELAS, HISTORICO)
        if a.tabela not in tabelas:
            sys.exit(f"não há a tabela {a.tabela}; as que existem: {', '.join(tabelas) or 'nenhuma'}")
        for h in DeltaTable(str(tabelas[a.tabela])).history():
            print(
                h.get("version"), h.get("timestamp"), h.get("operation"), h.get("operationParameters", {}).get("mode")
            )


if __name__ == "__main__":
    main()
