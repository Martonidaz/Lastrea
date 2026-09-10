"""
Métricas de predição seletiva: curva risco-cobertura e AURC.

POR QUE ESTE MÓDULO EXISTE — e por que ele conserta o desenho experimental:

O desenho original do TCC comparava a "precisão média" do sistema com portão de
entropia contra um baseline. Esse desenho tem um defeito lógico grave: quando o
portão se abstém, NÃO EXISTE resposta para pontuar. Se você simplesmente descarta
as abstenções e tira a média do resto, obtém um número artificialmente alto — o
sistema fica ótimo justamente por responder menos. No limite absurdo, um sistema
que se abstém em 99% dos casos e acerta o 1% restante teria "precisão de 100%".
A banca pode derrubar o trabalho inteiro nesse ponto.

A literatura de predição seletiva (selective prediction) resolve isso medindo
DOIS eixos ao mesmo tempo:

    COBERTURA (coverage): a fração das perguntas que o sistema aceitou responder.
    RISCO (risk): a taxa de erro APENAS entre as respostas que ele entregou.

Existe um trade-off necessário entre os dois: baixar o limiar aumenta a cobertura
e tende a aumentar o risco. Um mecanismo de incerteza é BOM se ele consegue,
para uma mesma cobertura, entregar um risco menor que o acaso — ou seja, se ele
abstém preferencialmente nos casos em que erraria.

Referência: EL-YANIV, R.; WIENER, Y. On the foundations of noise-free selective
classification. Journal of Machine Learning Research, v. 11, p. 1605-1641, 2010.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class PontoRiscoCobertura:
    """Um ponto da curva: o risco observado a uma dada cobertura."""

    limiar: float
    cobertura: float
    risco: float
    n_respondidas: int
    n_erros: int


@dataclass(frozen=True)
class CurvaRiscoCobertura:
    """
    A curva completa mais o seu resumo escalar (AURC).

    AURC = Area Under the Risk-Coverage curve. MENOR É MELHOR: a área embaixo da
    curva de risco representa o erro acumulado ao longo de todos os níveis de
    cobertura. Um detector de incerteza perfeito ordenaria todos os acertos antes
    de todos os erros, empurrando a curva para baixo e minimizando a área.
    """

    pontos: tuple[PontoRiscoCobertura, ...]
    aurc: float
    aurc_aleatorio: float
    aurc_otimo: float

    @property
    def ganho_normalizado(self) -> float:
        """
        Quanto do ganho POSSÍVEL o detector capturou, em [0, 1].

        Fórmula:
            ganho = (AURC_aleatorio - AURC_observado)
                    / (AURC_aleatorio - AURC_otimo)

        Interpretação de cada termo:
            AURC_aleatorio : a área que você obteria ordenando as respostas ao
                             acaso. É o piso de desempenho — qualquer detector
                             que não bata isso é inútil.
            AURC_otimo     : a área de um oráculo que soubesse de antemão quais
                             respostas estão erradas. É o teto teórico.
            AURC_observado : o que o seu portão de entropia de fato entregou.

        Um ganho de 0 significa "equivalente a jogar dados". Um ganho de 1
        significa "tão bom quanto um oráculo". Este número único é a MELHOR
        forma de responder à pergunta da banca "sua entropia semântica serve
        para alguma coisa?", porque ele já vem normalizado contra o acaso.
        """
        denominador = self.aurc_aleatorio - self.aurc_otimo
        if math.isclose(denominador, 0.0, abs_tol=1e-12):
            return 0.0
        return (self.aurc_aleatorio - self.aurc) / denominador


def curva_risco_cobertura(
    scores_incerteza: Sequence[float],
    erros: Sequence[int],
) -> CurvaRiscoCobertura:
    """
    Constrói a curva risco-cobertura varrendo todos os limiares possíveis.

    Args:
        scores_incerteza: um valor por pergunta. MAIOR = mais incerto. Aqui será
            a entropia semântica normalizada.
        erros: um valor por pergunta, 1 se a resposta do sistema estava errada e
            0 se estava certa. A definição de "errada" vem da sua métrica
            primária — no nosso caso, "não citou o artigo normativo correto",
            que é verificável sem nenhum LLM como juiz.

    Returns:
        A curva e seus resumos.

    Raises:
        ValueError: se as listas tiverem tamanhos diferentes ou estiverem vazias.
    """
    if len(scores_incerteza) != len(erros):
        raise ValueError(
            f"Tamanhos incompatíveis: {len(scores_incerteza)} scores "
            f"e {len(erros)} rótulos de erro."
        )
    n = len(erros)
    if n == 0:
        raise ValueError("É preciso ao menos uma observação.")
    for e in erros:
        if e not in (0, 1):
            raise ValueError(f"Rótulo de erro deve ser 0 ou 1; recebeu {e!r}.")

    # PASSO 1 — ordenar da MENOR para a MAIOR incerteza.
    # A lógica do portão é: aceitamos primeiro aquilo de que o sistema tem mais
    # certeza. Aumentar a cobertura significa ir aceitando itens cada vez mais
    # incertos. Portanto a varredura natural é em ordem crescente de score.
    #
    # O desempate por índice (o segundo elemento da tupla) é deliberado: sem ele,
    # o resultado dependeria da ordem original em caso de empate, e o experimento
    # deixaria de ser reprodutível. Reprodutibilidade não é detalhe — é o que a
    # banca vai cobrar em "Metodologia".
    ordem = sorted(range(n), key=lambda i: (scores_incerteza[i], i))

    pontos: list[PontoRiscoCobertura] = []
    erros_acumulados = 0

    for k, indice in enumerate(ordem, start=1):
        erros_acumulados += erros[indice]
        # cobertura = fração aceita; risco = erro condicional aos aceitos.
        cobertura = k / n
        risco = erros_acumulados / k
        pontos.append(
            PontoRiscoCobertura(
                limiar=scores_incerteza[indice],
                cobertura=cobertura,
                risco=risco,
                n_respondidas=k,
                n_erros=erros_acumulados,
            )
        )

    # PASSO 2 — AURC observado.
    # Aproximamos a integral pela média dos riscos nos n pontos de cobertura.
    # Como as coberturas são igualmente espaçadas (1/n, 2/n, ..., 1), a média
    # simples É a regra do retângulo com largura 1/n — não há necessidade de
    # trapézio aqui, e a média é numericamente mais estável.
    aurc = math.fsum(p.risco for p in pontos) / n

    # PASSO 3 — as duas referências de comparação.
    total_erros = sum(erros)
    taxa_base = total_erros / n

    # ALEATÓRIO: se a ordenação não tiver relação com o erro, o risco esperado é
    # constante e igual à taxa de erro global, em qualquer cobertura. Logo a área
    # é a própria taxa de erro.
    aurc_aleatorio = taxa_base

    # ÓTIMO: um oráculo colocaria TODOS os acertos primeiro e todos os erros
    # depois. Enquanto k <= n_acertos, o risco é 0. A partir daí, o risco cresce
    # como (k - n_acertos)/k. Calculamos exatamente esse cenário.
    n_acertos = n - total_erros
    riscos_otimos: list[float] = []
    for k in range(1, n + 1):
        erros_ate_k = max(0, k - n_acertos)
        riscos_otimos.append(erros_ate_k / k)
    aurc_otimo = math.fsum(riscos_otimos) / n

    return CurvaRiscoCobertura(
        pontos=tuple(pontos),
        aurc=aurc,
        aurc_aleatorio=aurc_aleatorio,
        aurc_otimo=aurc_otimo,
    )


def risco_na_cobertura(curva: CurvaRiscoCobertura, cobertura_alvo: float) -> float:
    """
    Devolve o risco observado na menor cobertura que atinge `cobertura_alvo`.

    Esta é a forma de relatar o resultado que um gestor entende sem estatística:
    "aceitando responder 80% das perguntas, o sistema erra X% delas". Num comitê
    de risco de corretora, essa é a frase que decide se a ferramenta entra em
    produção — não o valor de p.

    Args:
        curva: saída de curva_risco_cobertura.
        cobertura_alvo: valor em (0, 1].

    Raises:
        ValueError: se a cobertura alvo estiver fora de (0, 1].
    """
    if not 0.0 < cobertura_alvo <= 1.0:
        raise ValueError(
            f"Cobertura alvo deve estar em (0, 1]; recebeu {cobertura_alvo!r}."
        )
    for ponto in curva.pontos:
        if ponto.cobertura >= cobertura_alvo:
            return ponto.risco
    return curva.pontos[-1].risco
