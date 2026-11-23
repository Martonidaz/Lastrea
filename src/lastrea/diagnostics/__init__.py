"""O diagnóstico da Lastrea (TCC 18, seção 3.2 e Quadro 4; o ciclo de DataOps da Figura 3): para cada falha que a
plataforma detecta, a causa provável, a sugestão de correção e a evidência a olhar na linhagem.

O catálogo é um arquivo (catalog.json), como a política de dados: muda-se editando, e o Git versiona. As funções
só leem e devolvem um dicionário {onde, causa, sugestao, evidencia}, ou None quando a falha não está no catálogo.
Sugerem, e não corrigem: quem corrige é o engenheiro, e a correção passa pelos mesmos portões.

Uma IA de diagnóstico, no futuro (seção 5 do TCC), entraria aqui como mais uma fonte de sugestões, e a saída dela
seria um dado não confiável: passaria por portões, como a V2 aplicada às evidências que citar."""

import json
from functools import lru_cache
from pathlib import Path

CATALOGO = Path(__file__).with_name("catalog.json")


@lru_cache(maxsize=1)
def catalogo() -> dict:
    return json.loads(CATALOGO.read_text(encoding="utf-8"))


def sugerir_motivo(motivo: str | None) -> dict | None:
    """O motivo gravado no registro ("validacao:sem_ancoragem", "consistencia", "nao_consta"...)."""
    if not motivo:
        return None
    motivos = catalogo()["motivos"]
    return motivos.get(motivo) or motivos.get(motivo.split(":")[0])


def sugerir_verificacao(v: dict) -> dict | None:
    """Uma verificação de dados que falhou ({camada, nome, ok, detalhe}); a que passou não precisa de sugestão."""
    if v.get("ok"):
        return None
    for e in catalogo()["verificacoes"]:
        if e["camada"] == v.get("camada") and e["contem"] in v.get("nome", ""):
            return {"onde": e["camada"], **{k: e[k] for k in ("causa", "sugestao", "evidencia")}}
    return None


def sugerir_alerta(a: dict) -> dict | None:
    """Um alerta da observabilidade ({nivel, titulo, detalhe, onde})."""
    titulo = a.get("titulo", "")
    for e in catalogo()["alertas"]:
        if titulo.startswith(e["comeca"]) or e["comeca"] in titulo:
            return {"onde": a.get("onde"), **{k: e[k] for k in ("causa", "sugestao", "evidencia")}}
    return None


# ----------------------------------------------------------------------------- TCC 20: todas as falhas, em ordem
# Quando há mais de uma falha, a ordem importa: corrigir primeiro a que bloqueia as outras. Na entrega, a V3
# depende da V1 e da V2 (portoes/entrega/validacao.py); nas camadas de dados, uma falha a montante (Landing) pode
# causar as de jusante (Gold), como na análise de causa raiz pela linhagem: começa-se pela origem.
ORDEM_DAS_CAMADAS = ("Landing", "Bronze", "Silver", "Gold", "Registro")


def sugerir_violacoes(violacoes: list[dict]) -> list[dict]:
    """As violações da validação ({regra, motivo, depende_de?}), cada uma com a sugestão do catálogo e com o que ela
    bloqueia; as que bloqueiam vêm primeiro, e as que dependem de outras, por último."""
    saida = []
    for x in violacoes:
        s = sugerir_motivo(f"validacao:{x['motivo']}") or {}
        bloqueia = [y["regra"] for y in violacoes if x["regra"] in y.get("depende_de", [])]
        saida.append(
            {
                "regra": x["regra"],
                "motivo": x["motivo"],
                **s,
                "bloqueia": bloqueia,
                "depende_de": x.get("depende_de", []),
            }
        )
    return sorted(saida, key=lambda d: (bool(d["depende_de"]), not d["bloqueia"], d["regra"]))


def priorizar_verificacoes(verificacoes: list[dict]) -> list[dict]:
    """As verificações de dados que falharam, da montante para a jusante, numeradas (prioridade 1 = corrigir antes),
    cada uma com a sugestão do catálogo. As que passaram ficam de fora."""
    falhas = [v for v in verificacoes if not v.get("ok")]
    pos = {c: i for i, c in enumerate(ORDEM_DAS_CAMADAS)}
    falhas = sorted(falhas, key=lambda v: pos.get(v.get("camada"), len(pos)))  # estável: a ordem do código fica
    return [{**v, "prioridade": i, "diagnostico": sugerir_verificacao(v)} for i, v in enumerate(falhas, 1)]
