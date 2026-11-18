"""Entropia semântica discreta (Farquhar et al., 2024; Kuhn; Gal; Farquhar, 2023)."""
import math
from collections.abc import Callable

BASE_LOG = math.e  # nats: mesma convenção da fonte primária


def agrupar(amostras: list[str],
            implica: Callable[[str, str], bool],
            chaves: list | None = None) -> list[list[int]]:
    """Agrupa amostras por implicação bidirecional, comparando só com o representante.

    Devolve uma lista de agrupamentos; cada agrupamento é a lista dos ÍNDICES das amostras.
    `chaves` (opcional) é um pré-filtro barato, uma chave por amostra: se as chaves
    diferem, não há equivalência e a chamada cara a `implica` nem é feita.
    """
    agrupamentos: list[list[int]] = []
    for i, texto in enumerate(amostras):
        for grupo in agrupamentos:
            rep = amostras[grupo[0]]
            if chaves is not None and chaves[i] != chaves[grupo[0]]:
                continue
            if texto.strip() == rep.strip() or (implica(rep, texto) and implica(texto, rep)):
                grupo.append(i)
                break
        else:
            agrupamentos.append([i])
    return agrupamentos


def entropia_semantica(agrupamentos: list[list[int]]) -> float:
    """SE(x) = -sum P(C_i|x) * ln P(C_i|x), com P estimada pela frequência relativa."""
    m = sum(len(g) for g in agrupamentos)
    se = 0.0
    for g in agrupamentos:
        p = len(g) / m
        se -= p * math.log(p, BASE_LOG)
    return se


def entropia_normalizada(agrupamentos: list[list[int]]) -> float:
    """SE_norm(x) = SE(x) / ln M, no intervalo [0, 1]. Exige M >= 2."""
    m = sum(len(g) for g in agrupamentos)
    if m < 2:
        raise ValueError("M precisa ser >= 2: com M = 1, ln M = 0 e a divisão não existe")
    return entropia_semantica(agrupamentos) / math.log(m, BASE_LOG)


def miller_madow(agrupamentos: list[list[int]]) -> float:
    """Correção de Miller (1955) para o viés do plug-in: SE + (K - 1) / (2M)."""
    m = sum(len(g) for g in agrupamentos)
    k = len(agrupamentos)
    return entropia_semantica(agrupamentos) + (k - 1) / (2 * m)


def resposta_modal(agrupamentos: list[list[int]], amostras: list[str]) -> str:
    """Representante do maior agrupamento; empate -> o agrupamento formado primeiro."""
    maior = max(agrupamentos, key=len)  # max devolve o PRIMEIRO máximo: desempate determinístico
    return amostras[maior[0]]
