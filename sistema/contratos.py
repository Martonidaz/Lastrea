"""Os contratos dos módulos trocáveis.

Um algoritmo novo de busca, ou um controle novo, só precisa ter os atributos e o método do contrato e entrar no
REGISTRO da sua pasta (busca/ ou controles/). O caminho de resposta não sabe qual
algoritmo está usando: só chama o método do contrato. É isso que deixa o administrador escolher a busca e os
controles de cada variante sem mexer no caminho de resposta (resposta/responder.py).

(`Protocol` é a forma do Python de dizer "qualquer classe que tenha estes atributos e métodos serve", sem
herança obrigatória.)
"""
from typing import Protocol


class Recuperador(Protocol):
    nome: str             # o nome no registro e na configuração das variantes, ex.: "hibrida"
    descricao: str        # uma frase para o administrador

    def buscar(self, pergunta: str, n: int = 20) -> list[str]:
        """Os ids das n unidades mais relevantes para a pergunta, da mais para a menos relevante."""
        ...


class Controle(Protocol):
    nome: str             # ex.: "consistencia"
    descricao: str
    precisa_amostras: bool  # True = só decide com as M amostras (T = 0,7); o pipeline só as pede se precisar

    def avaliar(self, gulosa: dict, amostras: list, tipo: str | None, contexto: list[dict],
                tau: float, pergunta: str = "") -> tuple[bool, dict]:
        """(aprovou?, detalhes). `gulosa` e `amostras` são as saídas já lidas do modelo (status, resposta,
        citacao); uma amostra fora do formato vem como None. `tipo` é o tipo de valor pedido, ou None se nem a
        pergunta nem a resposta o indicam (aí vale "numero", como no `perguntar` congelado). `detalhes` precisa
        ter "explicacao": a frase que o usuário lê quando o controle barra a resposta (sem o valor barrado).
        `pergunta` é o texto da pergunta, para os controles que conferem a resposta contra ela (o do papel do
        valor); os outros a ignoram."""
        ...
