r"""R2: uma fonte estruturada, a meta Selic do Banco Central (SGS, série 432), numa tabela Delta, consultada sem LLM.

A tese aplicada (academic/docs/18, seção 8.7): "qual a Selic hoje?" não é caso de RAG. É um número do dia, publicado como
dado estruturado; a resposta certa vem de uma consulta determinística a uma tabela, citando a linha (a série e a
data de referência), sem um modelo lendo número em texto. Onde dá para não depender do modelo, não se depende.

No notebook (a nuvem não alcança a API):

  python lastrea\domain\brokerage\selic\selic.py atualizar                 # ingestão incremental (a 1ª vez traz ~10 anos)
  python lastrea\domain\brokerage\selic\selic.py consultar                 # a meta Selic vigente hoje, com a citação
  python lastrea\domain\brokerage\selic\selic.py consultar --em 2025-06-18 # a vigente naquela data ("o gabarito ganha data")

A API: https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados?formato=json&dataInicial=dd/mm/aaaa&dataFinal=dd/mm/aaaa
(diária, % a.a., licença ODbL; desde 26/03/2025 os filtros de data são obrigatórios, e cada consulta cobre no
máximo 10 anos). A tabela fica em lastrea/layers/lakehouse/historico/fonte_selic (fora do Git e
NÃO regenerável: lakehouse/README.md), uma versão Delta por atualização.
Teste: lastrea/tests/test_selic.py (sem rede).
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import duckdb
import pyarrow as pa
from deltalake import write_deltalake

from lastrea import paths
from lastrea.layers.lakehouse import delta_table as tabela_delta  # a leitura sem o sistema de arquivos do deltalake

TABELAS = paths.LAKEHOUSE / "history"  # o histórico: não se regenera (layers/lakehouse/README.md)
SERIE = 432
NOME = "Meta Selic definida pelo Copom"
API = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados?formato=json&dataInicial={ini}&dataFinal={fim}"
ESQUEMA = pa.schema(
    [
        ("serie", pa.int32()),
        ("data", pa.date32()),
        ("valor", pa.float64()),
        ("unidade", pa.string()),
        ("capturado_em", pa.string()),
        ("url", pa.string()),
    ]
)
DIAS_DE_FRESCOR = 3


def buscar_http(url: str) -> list[dict]:
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (Lastrea; TCC)", "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def conferir_resposta(dados) -> list[dict]:
    """A API devolve uma LISTA de {"data", "valor"}. Em erro (filtro de datas faltando, intervalo acima de 10 anos,
    série fora do ar), ela pode devolver 200 com um DICIONÁRIO de erro; aí, ValueError com a mensagem, e nada é gravado."""
    if isinstance(dados, dict):
        raise ValueError(f"a API devolveu um erro, não a série: {json.dumps(dados, ensure_ascii=False)[:200]}")
    if not isinstance(dados, list) or not all(isinstance(x, dict) and {"data", "valor"} <= x.keys() for x in dados):
        raise ValueError(f"resposta fora do formato esperado (lista de data e valor): {str(dados)[:200]}")
    return dados


def ultima_data(pasta: Path) -> date | None:
    if not (pasta / "fonte_selic" / "_delta_log").is_dir():
        return None
    datas = tabela_delta.ler(pasta / "fonte_selic", colunas=["data"]).column("data").to_pylist()
    return max(datas) if datas else None


def atualizar(buscar=buscar_http, hoje: date | None = None, pasta: Path = TABELAS) -> int:
    """Traz só o que falta: da data seguinte à última gravada até hoje (na 1ª vez, os últimos 10 anos)."""
    hoje = hoje or date.today()
    ultima = ultima_data(pasta)
    inicio = ultima + timedelta(days=1) if ultima else hoje - timedelta(days=3650)
    if inicio > hoje:
        return 0
    url = API.format(serie=SERIE, ini=inicio.strftime("%d/%m/%Y"), fim=hoje.strftime("%d/%m/%Y"))
    agora = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        dados = buscar(url)
    except urllib.error.HTTPError as erro:
        # Um intervalo curto sem valor publicado (a rodada das 7h13 pede "de ontem até hoje", e o valor do dia pode
        # ainda não ter saído) pode voltar como 404: aí não há nada novo, e não é falha. Num intervalo longo, um 404
        # é erro de verdade (endereço ou série errados) e sobe. A confirmar na 1ª rodada no notebook (academic/docs/21, B17).
        if erro.code == 404 and ultima is not None and (hoje - inicio).days <= DIAS_DE_FRESCOR:
            return 0
        raise
    linhas = []
    for x in conferir_resposta(dados):
        d = datetime.strptime(x["data"], "%d/%m/%Y").date()
        if (ultima is None or d > ultima) and d <= hoje:  # nunca duplica uma data já gravada
            linhas.append(
                {
                    "serie": SERIE,
                    "data": d,
                    "valor": float(x["valor"]),
                    "unidade": "% a.a.",
                    "capturado_em": agora,
                    "url": url,
                }
            )
    if linhas:
        pasta.mkdir(parents=True, exist_ok=True)
        write_deltalake(str(pasta / "fonte_selic"), pa.Table.from_pylist(linhas, schema=ESQUEMA), mode="append")
    return len(linhas)


def consultar(em: date | None = None, pasta: Path = TABELAS, versao: int | None = None) -> dict:
    """A meta Selic vigente na data pedida: a linha de data mais recente que não passa dela. Determinístico."""
    em = em or date.today()
    if not (pasta / "fonte_selic" / "_delta_log").is_dir():
        return {"resposta": None, "motivo": "a tabela fonte_selic ainda não existe: rode `selic.py atualizar`"}
    dt = tabela_delta.abrir(pasta / "fonte_selic", versao)
    with duckdb.connect() as con:  # a tabela é pequena (~3.650 linhas): lida inteira
        con.register("fonte_selic", tabela_delta.ler(pasta / "fonte_selic", versao))
        linha = con.execute(
            "SELECT data, valor, capturado_em, url FROM fonte_selic WHERE serie = ? AND data <= ? "
            "ORDER BY data DESC LIMIT 1",
            [SERIE, em],
        ).fetchall()
        ultima = con.execute("SELECT max(data) FROM fonte_selic WHERE serie = ?", [SERIE]).fetchall()[0][0]
    if not linha:
        return {"resposta": None, "motivo": f"não há valor da série {SERIE} até {em.isoformat()}"}
    data_ref, valor, capturado, url = linha[0]
    texto = f"{valor:.2f}".replace(".", ",") + "% ao ano"
    aviso = (
        f"a tabela vai só até {ultima:%d/%m/%Y}: rode `selic.py atualizar`"  # dado velho, não data antiga
        if (em - ultima).days > DIAS_DE_FRESCOR
        else None
    )
    return {
        "resposta": texto,
        "data_referencia": data_ref.isoformat(),
        "versao_tabela": dt.version(),
        "aviso": aviso,
        "citacao": f"Banco Central do Brasil, SGS série {SERIE} ({NOME}), valor de {data_ref:%d/%m/%Y}; "
        f"capturado em {capturado[:10]}",
        "url": url,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="etapa", required=True)
    sub.add_parser("atualizar")
    c = sub.add_parser("consultar")
    c.add_argument("--em", type=date.fromisoformat, help="data (AAAA-MM-DD); padrão: hoje")
    a = p.parse_args()
    if a.etapa == "atualizar":
        try:
            n = atualizar()
        except (OSError, ValueError) as erro:  # sem rede, fora do ar ou resposta de erro (conferir_resposta)
            print(f"a API do Banco Central não respondeu com a série ({erro}); nada foi gravado")
            sys.exit(1)
        print(f"{n} valor(es) novo(s) da série {SERIE}; última data gravada: {ultima_data(TABELAS)}")
    else:
        r = consultar(a.em)
        if r["resposta"] is None:
            print("Não encontrei:", r["motivo"])
        else:
            print(f"Meta Selic: {r['resposta']}\nFonte: {r['citacao']}")
            if r["aviso"]:
                print("Aviso:", r["aviso"])


if __name__ == "__main__":
    main()
