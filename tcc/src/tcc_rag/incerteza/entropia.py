"""
Cálculo de Entropia Semântica Discreta.

Este módulo implementa o estimador de incerteza que é o diferencial do artefato.
Ele NÃO depende de acesso às probabilidades internas do modelo (logprobs), o que
é uma escolha de projeto deliberada: o motor de inferência local (Ollama) não
expõe logprobs de forma estável, e o estimador discreto de Farquhar et al. (2024)
funciona apenas com o TEXTO das amostras geradas.

Referência primária:
    FARQUHAR, S. et al. Detecting hallucinations in large language models using
    semantic entropy. Nature, v. 630, p. 625-630, 2024.
    A equação (5) do artigo define o estimador implementado aqui.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Constantes de configuração matemática
# ---------------------------------------------------------------------------

# Base do logaritmo. Farquhar et al. (2024) usam logaritmo natural (base e), e a
# unidade resultante chama-se "nat". Se você usasse base 2, a unidade seria "bit".
# A ESCOLHA DA BASE NÃO MUDA a ordenação das respostas por incerteza — ela apenas
# reescala todos os valores por uma constante multiplicativa, porque
# log_b(x) = ln(x) / ln(b). Mantemos base e para ficar fiel à fonte.
BASE_LOG = math.e


@dataclass(frozen=True)
class ResultadoEntropia:
    """
    Empacota o resultado do cálculo para que o pipeline registre TUDO em log.

    Guardar os campos intermediários (e não só o número final) é um requisito de
    auditoria: sem eles é impossível reproduzir a decisão de bloquear uma resposta
    meses depois, quando a banca — ou um auditor da CVM, no equivalente
    corporativo — perguntar "por que o sistema recusou esta pergunta?".

    Atributos:
        entropia_nats:      SE(x) na unidade nat. Domínio: [0, ln(M)].
        entropia_normalizada: SE(x) / ln(M), reescalada para [0, 1]. É esta que
                              deve ser comparada contra o limiar (threshold),
                              porque ela é comparável entre execuções com números
                              diferentes de amostras.
        n_amostras:         M — quantas respostas foram geradas para a pergunta.
        n_clusters:         |C| — quantos significados distintos foram encontrados.
        distribuicao:       P(C_i|x) para cada cluster, em ordem decrescente.
        tamanhos_clusters:  contagem bruta de amostras por cluster.
    """

    entropia_nats: float
    entropia_normalizada: float
    n_amostras: int
    n_clusters: int
    distribuicao: tuple[float, ...]
    tamanhos_clusters: tuple[int, ...]


def entropia_shannon(probabilidades: Sequence[float], base: float = BASE_LOG) -> float:
    r"""
    Entropia de Shannon (1948) de uma distribuição discreta de probabilidade.

    A fórmula é:

        H(P) = - \sum_{i=1}^{n} p_i \cdot \log_b(p_i)

    Onde cada símbolo significa:
        H(P) : a entropia, ou seja, a "incerteza média" da distribuição P.
        n    : o número de resultados possíveis (aqui, o número de clusters).
        p_i  : a probabilidade do i-ésimo resultado. Por definição de
               probabilidade, 0 <= p_i <= 1 e \sum p_i = 1.
        log_b: o logaritmo na base b (usamos b = e).
        \sum  : o somatório, isto é, "some o termo seguinte para i indo de 1 até n".
        O sinal negativo na frente: como p_i está entre 0 e 1, log(p_i) é sempre
               NEGATIVO ou zero (log de número menor que 1 é negativo). O sinal
               de menos inverte isso e faz a entropia sair positiva.

    Intuição antes da álgebra: entropia mede quão "espalhada" está a distribuição.
        - Se toda a massa está num único resultado (p = [1, 0, 0]), não há
          incerteza nenhuma: H = 0.
        - Se a massa está igualmente dividida (p = [1/3, 1/3, 1/3]), a incerteza é
          máxima para 3 resultados: H = ln(3) ≈ 1,0986 nats.
        - Ou seja: H = 0 significa "o modelo sempre diz a mesma coisa"; H alto
          significa "o modelo diz coisas diferentes a cada vez".

    Args:
        probabilidades: sequência de p_i. Deve somar aproximadamente 1.
        base: base do logaritmo.

    Returns:
        A entropia, sempre >= 0.

    Raises:
        ValueError: se houver probabilidade negativa ou se a soma não for ~1.
    """
    if not probabilidades:
        raise ValueError("A distribuição de probabilidade não pode ser vazia.")

    # Validação defensiva. Em produção, uma distribuição malformada quase sempre
    # indica um bug a montante (ex.: divisão por zero na normalização), e é muito
    # melhor falhar aqui, alto e claro, do que propagar um número sem sentido
    # para dentro da decisão de bloquear ou liberar uma resposta.
    for p in probabilidades:
        if p < 0.0:
            raise ValueError(f"Probabilidade negativa encontrada: {p}")

    soma = math.fsum(probabilidades)
    # Usamos math.fsum e não sum() porque fsum faz soma de ponto flutuante com
    # compensação de erro (algoritmo de Neumaier). Com 10 ou 20 termos a diferença
    # é irrelevante, mas é o hábito correto: somar floats ingenuamente acumula
    # erro, e é exatamente o mesmo motivo pelo qual valores monetários nunca devem
    # ser somados em FLOAT — em finanças, use DECIMAL.
    if not math.isclose(soma, 1.0, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError(
            f"A distribuição deve somar 1,0; somou {soma!r}. "
            "Verifique a normalização a montante."
        )

    entropia = 0.0
    for p in probabilidades:
        # CONVENÇÃO MATEMÁTICA IMPORTANTE: 0 * log(0) é indefinido em álgebra
        # elementar (log(0) tende a -infinito). Mas o LIMITE de p*log(p) quando
        # p tende a 0 pela direita é 0. A teoria da informação adota esse limite
        # como definição. Se você não tratar este caso, o código estoura com
        # ValueError ou devolve NaN sempre que um cluster tiver probabilidade 0.
        if p == 0.0:
            continue
        entropia -= p * math.log(p, base)

    # O resultado pode sair como -0.0 por aritmética de ponto flutuante quando
    # a distribuição é degenerada (p = [1.0]). Somar 0.0 normaliza para +0.0.
    return entropia + 0.0


def entropia_semantica_discreta(
    rotulos_cluster: Sequence[int],
    base: float = BASE_LOG,
) -> ResultadoEntropia:
    r"""
    Estimador discreto da Entropia Semântica — equação (5) de Farquhar et al. (2024).

    A DIFERENÇA CENTRAL em relação à entropia de token: a entropia clássica mede
    a surpresa sobre PALAVRAS. Se o modelo responde "Paris", "a capital é Paris"
    e "fica em Paris", a entropia de token é alta (três sequências diferentes),
    mas o modelo está perfeitamente certo — o significado é um só. A entropia
    semântica primeiro AGRUPA as respostas por significado equivalente e só então
    calcula a entropia sobre esses grupos. O resultado no exemplo seria 0.

    A fórmula é:

        SE(x) = - \sum_{i=1}^{|C|} P(C_i | x) \cdot \log P(C_i | x)

    Onde:
        x        : a pergunta (a entrada do sistema).
        C        : o conjunto de clusters de significado encontrados.
        |C|      : a quantidade de clusters (a barra vertical dupla lê-se
                   "cardinalidade de", isto é, "número de elementos de").
        C_i      : o i-ésimo cluster.
        P(C_i|x) : a probabilidade condicional de a resposta do modelo pertencer
                   ao significado C_i, DADA a pergunta x. A barra vertical "|"
                   lê-se "dado que".

    E a estimativa de P(C_i|x) na variante DISCRETA (a que usamos) é simplesmente
    a frequência relativa:

        P(C_i | x) ≈ (1/M) \sum_{m=1}^{M} 1[c_m \in C_i]

    Onde:
        M    : o número total de amostras geradas para a mesma pergunta.
        c_m  : o cluster ao qual a m-ésima amostra foi atribuída.
        1[·] : a "função indicadora": vale 1 se a condição dentro dos colchetes
               for verdadeira e 0 caso contrário. Somar indicadoras é apenas uma
               forma formal de escrever "conte quantos".

    Em português puro: P(C_i|x) é "quantas das M respostas caíram nesse
    significado, dividido por M".

    POR QUE A VARIANTE DISCRETA: a variante contínua do artigo pondera cada
    amostra pela sua probabilidade de sequência (produto dos logprobs dos tokens).
    O Ollama não expõe isso de forma estável, e num hardware de 2 GB de VRAM o
    custo de obter logprobs confiáveis não se paga. Farquhar et al. reportam que
    a variante discreta tem desempenho competitivo — e ela é o que torna este
    artefato reprodutível por qualquer pessoa com o mesmo hardware.

    ARMADILHA ESTATÍSTICA (declare isto no texto do TCC): este é um estimador
    plug-in, e estimadores plug-in de entropia são VIESADOS PARA BAIXO com M
    pequeno. Com M = 10 amostras, o valor máximo observável de SE é ln(10) ≈ 2,303
    nats, e nunca ln(infinito). Se a distribuição verdadeira tiver mais de 10
    significados possíveis, você subestima sistematicamente a incerteza. Isso não
    invalida o método (a ordenação relativa se preserva), mas precisa ser
    declarado como limitação — a correção clássica chama-se Miller-Madow.

    Args:
        rotulos_cluster: lista de tamanho M em que a posição m contém o ID do
            cluster da m-ésima amostra. Ex.: [0, 0, 1, 0, 2] significa que das
            5 amostras, três caíram no significado 0, uma no 1 e uma no 2.
        base: base do logaritmo.

    Returns:
        Um ResultadoEntropia com o valor bruto, o normalizado e os intermediários.

    Raises:
        ValueError: se a lista de rótulos estiver vazia.
    """
    if not rotulos_cluster:
        raise ValueError(
            "É preciso pelo menos uma amostra para calcular entropia semântica."
        )

    m_amostras = len(rotulos_cluster)

    # PASSO 1 — contar quantas amostras caíram em cada cluster.
    # Counter é uma subclasse de dict otimizada para contagem; percorre a lista
    # uma única vez, custo O(M).
    contagens = Counter(rotulos_cluster)

    # PASSO 2 — transformar contagens em probabilidades (frequência relativa).
    # Ordenamos por contagem decrescente apenas para tornar o log legível: o
    # cluster dominante aparece primeiro. A ordenação NÃO afeta a entropia, pois
    # o somatório é comutativo.
    tamanhos = tuple(sorted(contagens.values(), reverse=True))
    distribuicao = tuple(tamanho / m_amostras for tamanho in tamanhos)

    # PASSO 3 — aplicar Shannon sobre essa distribuição.
    entropia = entropia_shannon(distribuicao, base=base)

    # PASSO 4 — normalizar para o intervalo [0, 1].
    # POR QUE NORMALIZAR: o valor bruto depende de M. Com M = 5 o máximo é ln(5)
    # ≈ 1,609; com M = 10 o máximo é ln(10) ≈ 2,303. Se você calibrar um limiar
    # (threshold) de 1,5 com M = 10 e depois rodar com M = 5, o mesmo limiar passa
    # a significar outra coisa. Dividir pelo máximo teórico ln(M) elimina essa
    # dependência e torna o limiar transferível entre configurações.
    #
    # Caso de borda: com M = 1 amostra, ln(1) = 0, e dividir por zero explode.
    # Mas com uma única amostra a entropia é necessariamente 0 (só existe um
    # cluster possível), então a normalização correta é 0 por definição.
    entropia_maxima = math.log(m_amostras, base)
    if entropia_maxima <= 0.0:  # noqa: SIM108 - forma explícita, mais legível
        entropia_normalizada = 0.0
    else:
        entropia_normalizada = entropia / entropia_maxima

    return ResultadoEntropia(
        entropia_nats=entropia,
        entropia_normalizada=entropia_normalizada,
        n_amostras=m_amostras,
        n_clusters=len(contagens),
        distribuicao=distribuicao,
        tamanhos_clusters=tamanhos,
    )


def decidir_abstencao(
    resultado: ResultadoEntropia,
    limiar_normalizado: float,
) -> bool:
    """
    Regra de decisão do portão de entropia (entropy gate).

    Retorna True quando o sistema DEVE se abster de responder.

    A regra é deliberadamente trivial — um único `>` — e isso é uma virtude, não
    uma limitação. Toda a inteligência do mecanismo está na métrica; a decisão
    precisa ser determinística, auditável e explicável para a banca em uma frase:
    "se a incerteza normalizada excede o limiar calibrado, o sistema recusa".

    ARMADILHA DE CALIBRAÇÃO: o limiar NÃO pode ser escolhido olhando o conjunto
    de teste. Isso é vazamento de dados (data leakage) e invalida o experimento.
    Ele deve ser calibrado num conjunto de validação separado, e só depois
    aplicado, congelado, ao conjunto de teste. Registre o limiar e a data de
    calibração no log de execução.

    Args:
        resultado: saída de entropia_semantica_discreta.
        limiar_normalizado: valor em [0, 1] calibrado em conjunto de validação.

    Returns:
        True para abster-se; False para entregar a resposta.

    Raises:
        ValueError: se o limiar estiver fora de [0, 1].
    """
    if not 0.0 <= limiar_normalizado <= 1.0:
        raise ValueError(
            f"O limiar deve estar em [0, 1]; recebeu {limiar_normalizado!r}. "
            "Lembre-se de que a comparação é feita contra a entropia NORMALIZADA."
        )
    return resultado.entropia_normalizada > limiar_normalizado
