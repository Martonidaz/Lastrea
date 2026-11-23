"""Testes do R2 (lastrea/domain/brokerage/selic/selic.py), sem rede: a API do Banco Central é trocada por uma lista local.

Confere: (1) a 1ª carga pede os últimos 10 anos, no formato de data da API, e grava a série; (2) a atualização é
incremental: pede só a partir do dia seguinte ao último gravado e nunca duplica uma data, mesmo que a API devolva
dias repetidos; (3) a consulta é determinística: a meta vigente numa data é a do valor mais recente até ela, com a
citação da série e da data; (4) o time travel: a versão antiga da tabela responde com o que se sabia antes; (5) o
aviso de frescor quando o último valor está velho; (6) sem tabela, a resposta é "não encontrei", nunca um número;
(7) se a API devolver um dicionário de erro no lugar da lista, nada é gravado (ValueError); (8) um 404 num intervalo
curto (o valor do dia ainda não saiu) é "nada novo"; num intervalo longo, é erro."""
import sys
import tempfile
from datetime import date
from pathlib import Path
from lastrea import paths

RAIZ = paths.RAIZ                                           # a raiz do repositório (lastrea.paths, doc 38)
from lastrea.domain.brokerage.selic import selic  # noqa: E402

pasta = Path(tempfile.mkdtemp())
assert selic.consultar(date(2026, 10, 26), pasta)["resposta"] is None

pedidos = []


def api(serie_valores):
    def buscar(url):
        pedidos.append(url)
        return [{"data": d, "valor": v} for d, v in serie_valores]
    return buscar


n = selic.atualizar(api([("17/09/2025", "15.00"), ("18/09/2025", "15.00"), ("05/11/2025", "14.75")]),
                    hoje=date(2025, 11, 5), pasta=pasta)
assert n == 3 and "bcdata.sgs.432" in pedidos[0] and "dataInicial=08/11/2015&dataFinal=05/11/2025" in pedidos[0]
print("1ª carga: 3.650 dias (dentro do limite de 10 anos da API), com as datas no formato dela")

n = selic.atualizar(api([("05/11/2025", "14.75"), ("10/12/2025", "14.50")]), hoje=date(2025, 12, 10), pasta=pasta)
assert n == 1 and "dataInicial=06/11/2025" in pedidos[1], (n, pedidos[1])
assert selic.atualizar(api([]), hoje=date(2025, 12, 10), pasta=pasta) == 0
print("incremental: só o que falta, sem duplicar o 05/11/2025 que a API devolveu de novo")

r = selic.consultar(date(2025, 11, 20), pasta)
assert r["resposta"] == "14,75% ao ano" and r["data_referencia"] == "2025-11-05" and r["aviso"] is None
assert "SGS série 432" in r["citacao"] and "05/11/2025" in r["citacao"]
assert selic.consultar(date(2025, 9, 17), pasta)["resposta"] == "15,00% ao ano"
assert selic.consultar(date(2025, 12, 11), pasta)["resposta"] == "14,50% ao ano"
assert selic.consultar(date(2015, 1, 1), pasta)["resposta"] is None
print("consulta determinística: o valor vigente na data, com a citação da série e da data")

assert selic.consultar(date(2025, 12, 11), pasta, versao=0)["resposta"] == "14,75% ao ano"
print("time travel: a versão 0 da tabela responde com o que se sabia em 05/11/2025")

assert "selic.py atualizar" in selic.consultar(date(2026, 1, 30), pasta)["aviso"]
print("aviso de frescor quando o último valor gravado está velho")

for ruim in ({"error": "O sistema aceita uma janela de consulta de, no máximo, 10 anos"}, [{"data": "01/01/2026"}], "x"):
    try:
        selic.atualizar(lambda url: ruim, hoje=date(2026, 1, 30), pasta=pasta)
        raise AssertionError(f"aceitou {ruim!r}")
    except ValueError:
        pass
assert selic.ultima_data(pasta) == date(2025, 12, 10)


def nao_achou(url):
    raise selic.urllib.error.HTTPError(url, 404, "Not Found", {}, None)


assert selic.atualizar(nao_achou, hoje=date(2025, 12, 12), pasta=pasta) == 0      # 2 dias sem valor: nada novo
try:
    selic.atualizar(nao_achou, hoje=date(2026, 1, 30), pasta=pasta)                # 51 dias: erro de verdade
    raise AssertionError("um 404 num intervalo longo passou calado")
except selic.urllib.error.HTTPError:
    pass
assert selic.TABELAS.name == "history"
print("resposta de erro da API (dicionário ou fora do formato): ValueError, e nada gravado")
print("tudo ok")
