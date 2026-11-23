"""As contas do painel sobre o registro das consultas: o comportamento do sistema, do modelo e dos usuários.

Tudo sai das colunas leves do registro (sem o texto das perguntas): a variante, a decisão, o motivo, a
consistência s, as chamadas ao modelo, o tempo, o e-mail e a data. Nada aqui chama o modelo nem muda o registro.

  fluxo(...)     quantas consultas passaram por cada caixa do fluxograma (busca, gulosa, validação, amostras,
                 consistência, entrega), por variante e no total: os números que aparecem nas caixas;
  calcular(...)  o resumo da visão geral: totais, motivos do "não encontrei", tempos (mediana e p90), chamadas
                 ao modelo e as que o curto-circuito poupou, por dia, por usuário e a distribuição de s;
  a_partir(...)  só as consultas de uma hora em diante (o "hoje" do Início, e depois o período escolhido);
  ler_fuso(...)  o fuso de quem olha ("-03:00"), para contar as consultas pelo dia dessa pessoa, e não pelo de UTC.

O curto-circuito: o experimento fazia sempre 1 + M chamadas por pergunta (a gulosa e as M amostras), porque media
tudo; o sistema só pede as amostras se a gulosa respondeu e a validação aprovou (resposta/responder.py). Nas
variantes com consistência, cada consulta que parou antes poupa M chamadas, cerca de 20 s de CPU cada.
"""

import re
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta, timezone

REGRA = {"formato": "V1", "citacao_inexistente": "V2", "sem_ancoragem": "V3"}
CAIXAS = (
    "perguntas",
    "absteve",
    "falha",
    "respondeu",
    "validacao",
    "barrou_V1",
    "barrou_V2",
    "barrou_V3",
    "barrou_papel",
    "amostras",
    "barrou_consistencia",
    "entregues",
)


def _percentil(valores: list[float], p: float) -> float | None:
    """O percentil p (0 a 100) pela regra do valor mais próximo: em 10 valores ordenados, o p90 é o 9º."""
    if not valores:
        return None
    ordenados = sorted(valores)
    k = max(0, min(len(ordenados) - 1, -(-p * len(ordenados) // 100) - 1))  # teto(p·n/100) − 1
    return ordenados[int(k)]


def a_partir(linhas: list[dict], desde: str) -> list[dict]:
    """As consultas feitas a partir de `desde`, uma data e hora com o fuso ("2026-11-08T00:00:00-03:00").

    O registro grava em UTC ("...+00:00"); quem olha pode estar em outro fuso. Comparar instantes (datetime com
    fuso), e não os textos, faz o "hoje" de quem está em Brasília começar à 0h00 de Brasília, que são 3h00 em UTC.
    Sem o fuso, a hora seria ambígua: ValueError, como um texto que não é data."""
    inicio = datetime.fromisoformat(desde)
    if inicio.tzinfo is None:
        raise ValueError(f"a data precisa do fuso (por exemplo, -03:00): {desde}")
    return [r for r in linhas if datetime.fromisoformat(r["em"]) >= inicio]


FUSO = re.compile(r"([+-])(\d{2}):(\d{2})")


def ler_fuso(texto: str) -> timezone:
    """O fuso de quem olha, no formato do fim de uma data ISO: "-03:00" (Brasília), "+05:30" (Índia), "+00:00".

    O navegador o calcula (panel.js, fusoLocal) e o manda junto com o pedido. Só o formato com sinal, duas casas de
    hora e duas de minuto é aceito, e até ±14:00 (o maior fuso que existe): qualquer outra coisa é ValueError, e a
    rota responde 400, como faz com um ?desde= sem fuso."""
    m = FUSO.fullmatch(texto)
    if not m or int(m[2]) > 14 or int(m[3]) > 59 or (int(m[2]) == 14 and int(m[3]) > 0):
        raise ValueError(f"o fuso precisa ser ±HH:MM, até ±14:00 (por exemplo, -03:00): {texto!r}")
    deslocamento = timedelta(hours=int(m[2]), minutes=int(m[3]))
    return timezone(-deslocamento if m[1] == "-" else deslocamento)


def fluxo(linhas: list[dict], controles_por_variante: dict[str, tuple]) -> dict:
    """Para cada variante (e "todas"): quantas consultas chegaram a cada caixa e quantas cada controle barrou."""
    contas = defaultdict(lambda: dict.fromkeys(CAIXAS, 0))
    for r in linhas:
        ligados = set(controles_por_variante.get(r["variante"], ()))
        motivo = r["motivo"] or ""
        for chave in (r["variante"], "todas"):
            c = contas[chave]
            c["perguntas"] += 1
            if motivo == "nao_consta":  # a gulosa se absteve: nenhum controle roda
                c["absteve"] += 1
                continue
            if motivo == "falha_tecnica":  # a resposta veio cortada ou fora do formato
                c["falha"] += 1
                continue
            c["respondeu"] += 1
            if "validacao" in ligados:
                c["validacao"] += 1
            if motivo.startswith("validacao"):
                c["barrou_" + REGRA.get(motivo.partition(":")[2], "V1")] += 1
                continue
            if motivo.startswith("papel"):
                c["barrou_papel"] += 1
                continue
            if "consistencia" in ligados:  # chegou às amostras
                c["amostras"] += 1
            if motivo.startswith("consistencia"):
                c["barrou_consistencia"] += 1
                continue
            if r["entregou"]:
                c["entregues"] += 1
    return dict(contas)


def calcular(linhas: list[dict], controles_por_variante: dict[str, tuple], m: int, fuso: timezone = UTC) -> dict:
    """O resumo da visão geral. `fuso` decide a que dia cada consulta pertence em "por dia" (sem ele, o de UTC)."""
    total = len(linhas)
    entregues = sum(r["entregou"] for r in linhas)
    por_variante = {}
    for variante in sorted({r["variante"] for r in linhas}):
        rs = [r for r in linhas if r["variante"] == variante]
        tempos = [r["segundos"] for r in rs]
        por_variante[variante] = {
            "n": len(rs),
            "entregues": sum(r["entregou"] for r in rs),
            "chamadas": sum(r["chamadas"] for r in rs),
            "segundos_mediana": _percentil(tempos, 50),
            "segundos_p90": _percentil(tempos, 90),
            "segundos_max": max(tempos) if tempos else None,
        }
    com_consistencia = [r for r in linhas if "consistencia" in controles_por_variante.get(r["variante"], ())]
    poupadas = sum(1 + m - r["chamadas"] for r in com_consistencia)
    por_dia = defaultdict(lambda: {"n": 0, "entregues": 0, "segundos": 0.0})
    por_usuario = defaultdict(lambda: {"n": 0, "entregues": 0, "ultima": None})
    for r in linhas:
        d = por_dia[datetime.fromisoformat(r["em"]).astimezone(fuso).date().isoformat()]  # o dia de quem olha
        d["n"] += 1
        d["entregues"] += r["entregou"]
        d["segundos"] += r["segundos"]
        u = por_usuario[r["usuario"] or ""]
        u["n"] += 1
        u["entregues"] += r["entregou"]
        u["ultima"] = max(u["ultima"] or "", r["em"])
    s_entregues = Counter(round(r["s"], 1) for r in linhas if r["s"] is not None and r["entregou"])
    s_barradas = Counter(round(r["s"], 1) for r in linhas if r["s"] is not None and not r["entregou"])
    return {
        "total": total,
        "entregues": entregues,
        "nao_encontrei": total - entregues,
        "pessoas": len(por_usuario),
        "segundos_mediana": _percentil([r["segundos"] for r in linhas], 50),
        "chamadas": sum(r["chamadas"] for r in linhas),
        "chamadas_poupadas": poupadas,
        "motivos": dict(Counter(r["motivo"] for r in linhas if not r["entregou"]).most_common()),
        "por_variante": por_variante,
        "por_dia": [{"dia": dia, **v, "segundos": round(v["segundos"], 1)} for dia, v in sorted(por_dia.items())],
        "por_usuario": sorted(({"usuario": u or None, **v} for u, v in por_usuario.items()), key=lambda x: -x["n"]),
        "consistencia": [
            {"s": s, "entregues": s_entregues.get(s, 0), "barradas": s_barradas.get(s, 0)}
            for s in sorted({*s_entregues, *s_barradas})
        ],
        "fluxo": fluxo(linhas, controles_por_variante),
        "ultima_id": max((r["id"] for r in linhas), default=0),
    }
