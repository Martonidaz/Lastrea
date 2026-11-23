"""As contas do painel por dia, no fuso de quem olha (P1 do academic/docs/28, 13/11/2026).

    python tests/test_metrics.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; menos de 1 s)

O registro grava a hora de cada consulta em UTC ("2026-11-09T01:30:00+00:00"). Antes, "Consultas por dia" pegava
os 10 primeiros caracteres desse texto ("2026-11-09"), e uma consulta feita às 22h30 de 08/11 em Brasília caía no
dia 09/11. Agora o painel manda o fuso de quem olha ("-03:00") e a conta converte cada instante para esse fuso antes
de tirar o dia. Sem fuso, continua em UTC (é o que o lastrea/tests/test_system.py e quem já chamava esperam).
"""
import sys
from datetime import timedelta, timezone
from pathlib import Path
from lastrea import paths

RAIZ = paths.RAIZ                                           # a raiz do repositório (lastrea.paths, doc 38)

from lastrea.admin_panel import metrics as metricas  # noqa: E402


def consulta(n, em, entregou):
    """Uma linha do registro com só as colunas que a conta usa."""
    return {"id": n, "em": em, "usuario": "a@exemplo.com", "variante": "base-com-controles", "entregou": entregou,
            "segundos": 1.0, "chamadas": 1, "motivo": None if entregou else "nao_consta", "s": None}


# duas consultas da mesma noite em Brasília (08/11): 20h30 e 22h30. Em UTC, a segunda já é 09/11, 1h30.
NOITE = [consulta(1, "2026-11-08T23:30:00+00:00", True), consulta(2, "2026-11-09T01:30:00+00:00", False)]
CONTROLES = {"base-com-controles": ("validacao", "consistencia")}

# 1. o fuso de quem olha: "±HH:MM", o mesmo formato do fim do ?desde=
assert metricas.ler_fuso("-03:00") == timezone(timedelta(hours=-3))
assert metricas.ler_fuso("+05:30") == timezone(timedelta(hours=5, minutes=30))
assert metricas.ler_fuso("+00:00") == timezone.utc
for ruim in ("ontem", "-3", "-03", "−03:00", "-0300", "+15:00", "-03:60", ""):     # "−" é o sinal de menos tipográfico
    try:
        metricas.ler_fuso(ruim)
        raise AssertionError(f"aceitou o fuso {ruim!r}")
    except ValueError:
        pass

# 2. no fuso de Brasília, as duas consultas são do mesmo dia, 08/11
dias = metricas.calcular(NOITE, CONTROLES, 5, fuso=metricas.ler_fuso("-03:00"))["por_dia"]
assert [(d["dia"], d["n"], d["entregues"]) for d in dias] == [("2026-11-08", 2, 1)], dias

# 3. sem fuso, o de antes: o dia em UTC (a segunda consulta vai para 09/11)
dias = metricas.calcular(NOITE, CONTROLES, 5)["por_dia"]
assert [(d["dia"], d["n"]) for d in dias] == [("2026-11-08", 1), ("2026-11-09", 1)], dias

# 4. um fuso adiantado leva para o dia seguinte: 23h30 em UTC são 11h30 de 09/11 em +12:00
dias = metricas.calcular(NOITE[:1], CONTROLES, 5, fuso=metricas.ler_fuso("+12:00"))["por_dia"]
assert [d["dia"] for d in dias] == ["2026-11-09"], dias

# 5. a soma por dia continua sendo o total, em qualquer fuso
for f in ("-03:00", "+12:00", "+00:00"):
    m = metricas.calcular(NOITE, CONTROLES, 5, fuso=metricas.ler_fuso(f))
    assert sum(d["n"] for d in m["por_dia"]) == m["total"] == 2, (f, m["por_dia"])

print("métricas por dia: o fuso de quem olha (Brasília junta 20h30 e 22h30 de 08/11), UTC sem fuso, fusos inválidos recusados")
print("tudo ok")
