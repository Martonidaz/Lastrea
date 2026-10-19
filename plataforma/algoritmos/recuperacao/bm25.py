"""Só o BM25 (k1 = 1,2; b = 0,75): acha o termo exato ("come-cotas", "D+2") e não precisa do modelo de
embeddings. Em geral perde quando a pergunta usa outras palavras para a mesma ideia; neste corpus, cheio de
termos técnicos, foi tão bom quanto a híbrida no teste (recall@5 de 0,98 nos dois; 0,96 na densa)."""


class BM25:
    nome = "bm25"
    descricao = "Só BM25 (termo exato), sem o modelo de embeddings: rápido, mas perde sinônimos"

    def __init__(self, indice):
        self.indice = indice

    def buscar(self, pergunta: str, n: int = 20) -> list[str]:
        return self.indice.bm25(pergunta, n)
