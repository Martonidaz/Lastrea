"""Só a busca densa: o bge-m3 transforma a pergunta num vetor, e as unidades mais parecidas (cosseno) vêm
primeiro. Acha o mesmo sentido com outras palavras; pode errar quando a pergunta depende de um termo exato."""


class Densa:
    nome = "densa"
    descricao = "Só a busca densa (bge-m3, cosseno): acha o sentido com outras palavras, mas erra termos exatos"

    def __init__(self, indice):
        self.indice = indice

    def buscar(self, pergunta: str, n: int = 20) -> list[str]:
        return self.indice.densa(pergunta, n)
