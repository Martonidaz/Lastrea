"""Os controles disponíveis, um por arquivo. Uma variante liga um conjunto deles; a resposta só é entregue se
o modelo respondeu e TODOS os controles ligados aprovaram (é a regra do `base.decidir`): RAG = nenhum,
RAG+V = validação, RAG+C = consistência, RAG+C+V = os dois (no código do experimento, G0, G1, A1 e A3).

Para criar um controle (por exemplo, um que confira com um modelo de NLI se o trecho citado sustenta a
resposta): um arquivo nesta pasta com uma classe que siga o contrato `Controle` (plataforma/contratos.py) e uma
linha no REGISTRO abaixo."""
from plataforma.portoes.entrega.consistencia import Consistencia
from plataforma.portoes.entrega.papel import Papel
from plataforma.portoes.entrega.validacao import Validacao

# o papel do valor (C3) é experimental: está no registro, mas nenhuma variante do TCC o liga
REGISTRO = {classe.nome: classe for classe in (Validacao, Consistencia, Papel)}


def montar() -> dict:
    return {nome: classe() for nome, classe in REGISTRO.items()}
