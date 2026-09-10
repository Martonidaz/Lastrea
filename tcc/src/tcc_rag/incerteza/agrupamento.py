"""
Agrupamento de respostas em clusters de equivalência semântica.

Este é o passo que fica ANTES do cálculo de entropia e é o que diferencia
entropia semântica de entropia de token. Ele responde à pergunta: "destas M
respostas geradas, quantos SIGNIFICADOS distintos existem?".

Critério adotado: implicação bidirecional (bidirectional entailment), conforme
Farquhar et al. (2024). Duas respostas A e B pertencem ao mesmo cluster se e
somente se:

        A implica B   E   B implica A

Isso é a definição formal de equivalência lógica. Note que a implicação em uma
direção só NÃO basta: "o prazo é de até 5 dias úteis" implica "o prazo é de até
10 dias úteis", mas não o contrário — são afirmações diferentes, e tratá-las como
o mesmo significado esconderia exatamente o tipo de erro que queremos detectar.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Protocol


class VerificadorImplicacao(Protocol):
    """
    Contrato para qualquer implementação de verificador de implicação.

    Definir a interface como Protocol (tipagem estrutural do Python) e não como
    classe base abstrata permite trocar a implementação sem herança: o pipeline
    depende do CONTRATO, não da classe concreta. Na prática isso significa que
    os testes usam um verificador determinístico falso (sem GPU, instantâneo) e
    a execução real usa um SLM via Ollama, sem que o código de agrupamento mude
    uma linha. É inversão de dependência, e é o que torna o experimento testável
    num notebook de 2 GB de VRAM.
    """

    def implica(self, premissa: str, hipotese: str, pergunta: str) -> bool:
        """Retorna True se `premissa` implica logicamente `hipotese`."""
        ...


@dataclass
class ConjuntosDisjuntos:
    """
    Estrutura Union-Find (também chamada Disjoint Set Union, DSU).

    PARA QUE SERVE: precisamos agrupar M respostas em classes de equivalência.
    A abordagem ingênua seria manter listas e, a cada nova equivalência
    descoberta, procurar e mesclar listas — custo alto e código propenso a erro.
    Union-Find resolve isso mantendo, para cada elemento, um ponteiro para um
    "representante" do seu grupo.

    Duas operações:
        find(x)     : devolve o representante do grupo de x.
        unir(x, y)  : funde os grupos de x e y.

    COMPLEXIDADE: com as duas otimizações implementadas abaixo (compressão de
    caminho e união por posto), o custo amortizado de cada operação é
    O(alpha(n)), onde alpha é a função inversa de Ackermann. Na prática alpha(n)
    é menor que 5 para qualquer n que caiba no universo observável — ou seja,
    é constante para todo efeito prático. Este é um dos resultados clássicos de
    estruturas de dados (Tarjan, 1975) e vale citar no TCC quando você justificar
    a escolha da estrutura.
    """

    n: int
    pai: list[int] = field(init=False)
    posto: list[int] = field(init=False)

    def __post_init__(self) -> None:
        # No início cada elemento é seu próprio representante: M grupos unitários.
        self.pai = list(range(self.n))
        # "posto" é um limite superior para a altura da árvore do grupo. Serve
        # para decidir, na união, qual árvore vira filha de qual.
        self.posto = [0] * self.n

    def find(self, x: int) -> int:
        """
        Encontra o representante do grupo de x, com COMPRESSÃO DE CAMINHO.

        Compressão de caminho: ao subir da folha até a raiz, reapontamos todo
        nó visitado diretamente para a raiz. A próxima consulta a qualquer um
        deles custa um salto só. É por isso que a estrutura fica quase O(1).
        """
        raiz = x
        while self.pai[raiz] != raiz:
            raiz = self.pai[raiz]
        # Segunda passada: reapontar todo mundo do caminho para a raiz.
        while self.pai[x] != raiz:
            proximo = self.pai[x]
            self.pai[x] = raiz
            x = proximo
        return raiz

    def unir(self, x: int, y: int) -> bool:
        """
        Funde os grupos de x e y, com UNIÃO POR POSTO.

        União por posto: penduramos sempre a árvore mais BAIXA sob a mais ALTA.
        Se pendurássemos ao contrário, a altura cresceria a cada união e o find
        degeneraria para O(n) — uma lista encadeada disfarçada de árvore.

        Returns:
            True se houve fusão de fato; False se já estavam no mesmo grupo.
        """
        raiz_x, raiz_y = self.find(x), self.find(y)
        if raiz_x == raiz_y:
            return False
        if self.posto[raiz_x] < self.posto[raiz_y]:
            raiz_x, raiz_y = raiz_y, raiz_x
        self.pai[raiz_y] = raiz_x
        # O posto só cresce quando as duas árvores tinham a MESMA altura; em
        # qualquer outro caso a árvore maior já era alta o suficiente.
        if self.posto[raiz_x] == self.posto[raiz_y]:
            self.posto[raiz_x] += 1
        return True


def agrupar_por_implicacao_bidirecional(
    respostas: Sequence[str],
    pergunta: str,
    verificador: VerificadorImplicacao,
    normalizador: Callable[[str], str] | None = None,
) -> list[int]:
    """
    Agrupa respostas em clusters de equivalência semântica.

    ALGORITMO — e a otimização que torna isto viável em 2 GB de VRAM:

    A abordagem ingênua compararia todos os pares: M*(M-1)/2 comparações, cada
    uma exigindo DUAS chamadas ao modelo (A->B e B->A). Com M = 10, são 45 pares
    e 90 inferências por pergunta. Num notebook com GeForce 940MX, a uns 2-4
    segundos por inferência curta, isso são 3 a 6 minutos POR PERGUNTA. Com 200
    perguntas no experimento, 10 a 20 HORAS só de agrupamento.

    A otimização: comparamos cada resposta nova apenas contra o REPRESENTANTE de
    cada cluster já formado, não contra todas as respostas. Como a equivalência
    é transitiva (se A == B e B == C, então A == C), comparar com o representante
    é suficiente. O custo cai de O(M^2) para O(M * |C|), e na prática |C| é
    pequeno (2 a 4 clusters), reduzindo de 90 para cerca de 20-30 inferências.

    Isto é EXATAMENTE o tipo de decisão de engenharia que o capítulo de Método
    do TCC deve registrar e justificar — é uma restrição de hardware virando
    escolha algorítmica, que é o coração da sua contribuição.

    ATENÇÃO À TRANSITIVIDADE: a implicação julgada por um modelo de linguagem
    NÃO é perfeitamente transitiva — o modelo erra. Ao comparar só com o
    representante, um erro no representante propaga para todo o cluster. É uma
    troca consciente de exatidão por viabilidade computacional, e precisa estar
    declarada nas limitações do trabalho.

    Args:
        respostas: as M amostras geradas para a mesma pergunta.
        pergunta: a pergunta original. Vai junto porque a implicação é
            CONTEXTUAL: "5 dias" e "cinco dias úteis" são equivalentes na
            pergunta sobre prazo de liquidação, e podem não ser em outra.
        verificador: implementação do contrato de implicação.
        normalizador: função opcional de pré-processamento (minúsculas, remoção
            de espaços redundantes). Serve de atalho barato: respostas idênticas
            após normalização vão para o mesmo cluster SEM gastar inferência.

    Returns:
        Lista de tamanho M com o ID do cluster de cada resposta. Os IDs são
        reindexados para 0, 1, 2, ... na ordem de primeira aparição, de modo que
        a saída seja estável e comparável entre execuções.
    """
    m = len(respostas)
    if m == 0:
        return []
    if m == 1:
        return [0]

    normalizar = normalizador or (lambda s: " ".join(s.strip().lower().split()))
    respostas_normalizadas = [normalizar(r) for r in respostas]

    dsu = ConjuntosDisjuntos(m)

    # ATALHO BARATO: agrupar strings idênticas antes de qualquer inferência.
    # Modelos de linguagem com temperatura baixa repetem respostas com frequência;
    # cada repetição capturada aqui é uma inferência de GPU economizada.
    vistos: dict[str, int] = {}
    for indice, texto in enumerate(respostas_normalizadas):
        if texto in vistos:
            dsu.unir(vistos[texto], indice)
        else:
            vistos[texto] = indice

    # Representantes dos clusters já formados. Guardamos o índice do primeiro
    # elemento de cada cluster; é contra ele que faremos a comparação semântica.
    representantes: list[int] = []

    for indice in range(m):
        # Se este item já foi absorvido pelo atalho de string idêntica, seu
        # representante já está na lista e não há o que decidir.
        if dsu.find(indice) != indice:
            continue

        for rep in representantes:
            # A ordem das duas chamadas importa para o custo, não para o
            # resultado: usamos avaliação em curto-circuito do `and`. Se a
            # primeira implicação já for falsa, a segunda NUNCA é executada,
            # economizando metade das inferências nos casos negativos — que
            # são a maioria.
            equivalentes = verificador.implica(
                premissa=respostas[rep], hipotese=respostas[indice], pergunta=pergunta
            ) and verificador.implica(
                premissa=respostas[indice], hipotese=respostas[rep], pergunta=pergunta
            )
            if equivalentes:
                dsu.unir(rep, indice)
                break
        else:
            # O `else` de um `for` executa quando o laço termina SEM `break`,
            # isto é, quando nenhuma equivalência foi encontrada. Portanto esta
            # resposta inaugura um cluster novo.
            representantes.append(indice)

    # Reindexação para IDs contíguos na ordem de primeira aparição.
    # Sem isso, os IDs seriam índices arbitrários do Union-Find (ex.: 0, 3, 7),
    # o que não quebra o cálculo de entropia — que só olha as CONTAGENS — mas
    # torna os logs muito mais difíceis de ler numa auditoria.
    mapa_ids: dict[int, int] = {}
    rotulos: list[int] = []
    for indice in range(m):
        raiz = dsu.find(indice)
        if raiz not in mapa_ids:
            mapa_ids[raiz] = len(mapa_ids)
        rotulos.append(mapa_ids[raiz])

    return rotulos
