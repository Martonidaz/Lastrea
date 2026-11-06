"""As buscas disponíveis, uma por arquivo.

Para criar uma busca nova (um reranqueador, por exemplo): um arquivo nesta pasta com uma classe que tenha
`nome`, `descricao` e `buscar(pergunta, n)` (o contrato `Recuperador`, em plataforma/contratos.py), recebendo o
índice no construtor, e uma linha no REGISTRO abaixo. Depois, uma variante em configuracao.py que use esse
nome. O LEIA-ME do sistema tem o passo a passo."""
from plataforma.servico.busca.bm25 import BM25
from plataforma.servico.busca.densa import Densa
from plataforma.servico.busca.hibrida_rrf import HibridaRRF

REGISTRO = {classe.nome: classe for classe in (HibridaRRF, BM25, Densa)}


def montar(indice) -> dict:
    """Uma instância de cada busca, todas sobre o mesmo índice (as unidades da gold carregadas uma vez)."""
    return {nome: classe(indice) for nome, classe in REGISTRO.items()}
