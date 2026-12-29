"""O prazo de revisão de cada fonte, com a data escolhida pelo teste (nunca a do computador).

A vigência das quatro fontes foi conferida em 11/10/2026. FGC, TD e B3-TD vencem em 90 dias (09/01/2027), com aviso 15
dias antes; a RFB-IRPF, em 365. As datas abaixo são as das bordas: o último dia de cada situação e o primeiro da outra.
"""

from datetime import date

import pytest

from lastrea import governance as governanca
from lastrea.configuration import carregar
from lastrea.layers import ArmazenamentoLocal

ARMAZENAMENTO = ArmazenamentoLocal(carregar().dados)
TRES = ("B3-TD", "FGC", "TD")


@pytest.mark.parametrize(
    ("hoje", "esperada"),
    [
        (date(2026, 12, 24), "em dia"),  # faltam 16 dias
        (date(2026, 12, 25), "revisar em breve"),  # faltam 15: começa o aviso
        (date(2027, 1, 9), "revisar em breve"),  # o último dia do prazo
        (date(2027, 1, 10), "vencida"),
    ],
)
def test_situacao_de_cada_fonte(hoje, esperada):
    ficha = {f["fonte"]: f for f in governanca.ficha_das_fontes(ARMAZENAMENTO, governanca.politica(), hoje)}
    assert {f: ficha[f]["situacao"] for f in TRES} == dict.fromkeys(TRES, esperada)
    assert ficha["RFB-IRPF"]["situacao"] == "em dia"
