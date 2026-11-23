"""As amostras de uma consulta (22/11, pedido do Daniel): a consistência mostrada amostra por amostra.

A consistência (gates/delivery/consistency.py) pede ao modelo a mesma resposta mais M = 5 vezes, com sorteio
(temperatura 0,7, sementes 2027 a 2031), e compara o VALOR de cada amostra com o da resposta (a gulosa, temperatura 0).
O valor é o que a Lastrea lê no texto, já normalizado: "9h30" e "9:30" viram "hora:09:30"; "2 dias úteis", "prazo:2:du";
um "2" sem unidade, numa pergunta de prazo, fica fora do formato ("?2"), e não é o mesmo valor que "2 dias úteis".

Daqui saem, com as funções do experimento congelado (frozen_experiment/base.py, só lidas):
  - o escore s = (amostras com o mesmo valor da resposta) ÷ M, e o mínimo para passar, ⌈τ·M⌉ (2 de 5 com τ = 0,4);
  - a entropia semântica, −Σ p·ln p sobre os grupos de amostras de mesmo VALOR (a Equação 3), termo a termo;
  - a entropia de Shannon do TEXTO literal das amostras (a Equação 2), para comparar: "9h30" e "9:30" contam como dois.

As amostras vêm do analítico da consulta (serving/analytics.py): as chamadas gravadas, no modo demonstração as do
experimento e no modo execução as do modelo. Quem usa: GET /admin/consultas/{id}/amostras (admin_panel/routes.py), que
o Fluxo mostra no cartão da Consistência e nas medidas.
"""

import math
from collections import Counter

from lastrea.configuration import VARIANTES
from lastrea.frozen import base


def _texto(saida: dict | None) -> str:
    if saida is None:
        return "(resposta cortada)"
    return saida["resposta"] if saida["status"] == "RESPONDE" else "não consta"


def _grupos(chaves: list[str], textos: list[str]) -> list[dict]:
    """Os grupos de mesma chave, do maior para o menor, com p = n/M e o termo −p·ln p (0 quando p = 1)."""
    m = len(chaves)
    exemplo = {}
    for c, t in zip(chaves, textos, strict=True):
        exemplo.setdefault(c, t)
    return [
        {"valor": c, "texto": exemplo[c], "n": n, "p": n / m, "termo": -(n / m) * math.log(n / m) if n < m else 0.0}
        for c, n in Counter(chaves).most_common()
    ]


def da_consulta(linha: dict, analitico: dict | None, tau: float) -> dict:
    """As amostras da consulta e as contas, ou {"rodou": False, "motivo": ...} se a consistência não rodou."""
    d = linha["detalhes"]
    v = next((x for x in VARIANTES if x.id == linha["variante"]), None)
    controles = d.get("controles") or {}
    if v is not None and "consistencia" not in v.controles:
        return {"rodou": False, "amostras": [], "motivo": f"a variante {v.nome} não usa a consistência"}
    if "consistencia" not in controles:
        motivo = (
            "o modelo disse que a resposta não está nos trechos: não havia valor para conferir"
            if linha.get("motivo") == "nao_consta"
            else "não chegou a rodar: a validação barrou a resposta antes"
        )
        return {"rodou": False, "amostras": [], "motivo": motivo}
    tipo = d.get("tipo") or "numero"  # como a consistência faz (gates/delivery/consistency.py)
    gulosa = d.get("gulosa") or {}
    valor_g = base.canonico(gulosa if gulosa.get("status") else None, tipo)
    chamadas = (analitico or {}).get("chamadas") or []
    primeira = next((c for c in chamadas if c.get("temperatura") == 0), {})
    saidas = [
        (c, base.ler_saida({"conteudo": c.get("conteudo", "")})) for c in chamadas if (c.get("temperatura") or 0) > 0
    ]
    amostras = [
        {
            "n": i,
            "semente": c.get("semente"),
            "temperatura": c.get("temperatura"),
            "texto": _texto(s),
            "valor": base.canonico(s, tipo),
            "repete": base.canonico(s, tipo) == valor_g,
        }
        for i, (c, s) in enumerate(saidas, 1)
    ]
    r = {
        "rodou": True,
        "tipo": tipo,
        "tau": tau,
        "gulosa": {
            "texto": _texto(gulosa if gulosa.get("status") else None),
            "valor": valor_g,
            "temperatura": 0,
            "semente": primeira.get("semente"),
        },
        "amostras": amostras,
        "s": controles["consistencia"].get("s"),
    }
    if not amostras:  # o registro tem o s, mas as amostras não foram gravadas
        return {**r, "aviso": "as amostras desta consulta não foram gravadas no analítico"}
    valores, textos = [a["valor"] for a in amostras], [a["texto"] for a in amostras]
    m = len(amostras)
    classes = _grupos(valores, textos)
    literais = _grupos(textos, textos)
    s = base.consistencia(valor_g, valores)
    minimo = math.ceil(tau * m - 1e-9)
    return {
        **r,
        "m": m,
        "iguais": sum(a["repete"] for a in amostras),
        "s": s,
        "minimo": minimo,
        "passou": s >= tau - 1e-9,
        "classes": classes,
        "entropia_semantica": base.entropia_semantica(valores) + 0.0,
        "shannon": {"grupos": literais, "valor": sum(g["termo"] for g in literais) + 0.0},
    }
