"""A busca do experimento: BM25 e densa (bge-m3), fundidas pela posição (RRF, k = 60).

Chama o `Indice.buscar` congelado, que roda as duas buscas e funde as listas. É a busca que produziu os
resultados do TCC, e por isso é a padrão das variantes."""


class HibridaRRF:
    nome = "hibrida"
    descricao = "BM25 + densa (bge-m3), fundidas pela posição (RRF, k = 60): a busca do experimento"

    def __init__(self, indice):
        self.indice = indice                         # o Indice congelado: unidades, BM25 e vetores

    def buscar(self, pergunta: str, n: int = 20) -> list[str]:
        return self.indice.buscar(pergunta, n=n)["hibrida"]
