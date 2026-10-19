"""As buscas disponíveis, uma por arquivo.

Para criar uma busca nova (um reranqueador, por exemplo): um arquivo nesta pasta com uma classe que tenha
`nome`, `descricao` e `buscar(pergunta, n)` (o contrato `Recuperador`, em nucleo/contratos.py), recebendo o
índice no construtor, e uma linha no REGISTRO abaixo. Depois, uma variante em configuracao.py que use esse
nome. O README da plataforma tem o passo a passo."""
from .bm25 import BM25
from .densa import Densa
from .hibrida_rrf import HibridaRRF

REGISTRO = {classe.nome: classe for classe in (HibridaRRF, BM25, Densa)}


def montar(indice) -> dict:
    """Uma instância de cada busca, todas sobre o mesmo índice (as unidades da gold carregadas uma vez)."""
    return {nome: classe(indice) for nome, classe in REGISTRO.items()}
