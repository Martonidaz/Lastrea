"""A consulta em andamento, na memória da API: o que o Fluxo 3D mostra enquanto o modelo responde (academic/docs/31,
seção 6; etapa 2 do academic/docs/33, 18/11/2026).

O caminho de resposta (servico/resposta/responder.py, que não muda) já anuncia cada etapa com uma frase fixa, que vai
para o chat como "raciocínio". A API passa a anotar essas mesmas frases aqui, com a hora, e a rota
GET /admin/fluxo/andamento as devolve. A página pergunta a cada meio segundo e monta a cena da etapa que começou.

Uma consulta por vez fala com o modelo (a trava da fila), mas outras podem chegar, ser recusadas ou desistir ao mesmo
tempo. Por isso cada consulta atendida recebe uma **vez** (um número): só a dona da vez anota frases e encerra o
andamento. O fim de uma consulta recusada nunca apaga o da que está sendo respondida.

Nada daqui vai para o disco nem para o log: a pergunta fica só na memória, até a próxima consulta começar, e só a
sessão do painel a lê (a mesma regra do registro, que a guarda inteira)."""
import itertools
import threading
from datetime import datetime

# o começo de cada frase e a etapa dela, na ordem em que se confere. O lastrea/tests/test_flow_3d.py (seção 1) roda o caminho de
# resposta em todas as variantes e confere que toda frase cai numa etapa: mudar o começo de uma frase no respond.py
# sem mudar aqui faz o teste falhar com a frase na mensagem.
FRASE_RESERVA = "O modelo não respondeu: a resposta vem da gravação do experimento de 15/10/2026."
FRASES = (
    ("Buscando a pergunta", "busca"),                  # respond.py, linha 85: a busca começou
    ("Achei", "modelo"),                               # linha 91: a busca e o contexto terminaram; o modelo lê
    ("Perguntando ao modelo sozinho", "modelo"),       # without_base.py: o modelo sozinho, sem a base
    ("Tentativa", "amostra"),                          # linha 100: mais uma amostra do C
    ("O modelo respondeu", "portoes"),                 # linha 109: a gulosa chegou; os portões começam
    ("Perguntando de novo", "amostras"),               # linha 120: as amostras do C começaram
    ("Conferindo", "portao"),                          # AVISO_CONTROLE (linha 29): a validação e o papel do valor
    ("Comparando", "portao"),                          # AVISO_CONTROLE: a consistência
    ("O modelo não respondeu", "reserva"),             # app.py: o Ollama caiu, e a resposta sai da gravação
)


def etapa_da_frase(frase: str) -> str | None:
    """A etapa de uma frase do caminho de resposta, pelo começo dela; None se nenhuma etapa conhece a frase."""
    return next((etapa for comeco, etapa in FRASES if frase.startswith(comeco)), None)


def _agora() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")      # com o fuso, como o registro


class Andamento:
    def __init__(self):
        self._trava = threading.Lock()
        self._vezes = itertools.count(1)
        self._vez = None              # a vez da consulta que está sendo respondida
        self._atual = None            # o que a rota devolve dela
        self._ultima = None           # o número, no registro, da última consulta que terminou

    def comecar(self, pergunta: str, variante: str, fila_s: float, pedida: str | None = None) -> int:
        """A consulta ganhou a vez na fila e vai chamar o modelo. `variante` é a que vai responder; `pedida`, a que o
        usuário escolheu (diferem quando a fila longa tirou a consistência). Devolve a vez."""
        with self._trava:
            self._vez = next(self._vezes)
            self._atual = {"pergunta": pergunta, "variante": variante, "pedida": pedida or variante,
                           "desde": _agora(), "fila_s": round(fila_s, 2), "etapas": []}
            return self._vez

    def anotar(self, vez: int, frase: str) -> None:
        """Mais uma frase do caminho de resposta, se a vez ainda for a desta consulta."""
        with self._trava:
            if vez == self._vez and self._atual is not None:
                self._atual["etapas"].append({"etapa": etapa_da_frase(frase), "frase": frase, "em": _agora()})

    def terminar(self, vez: int, consulta: int | None = None) -> None:
        """A consulta terminou (`consulta` é o número dela no registro) ou parou sem entrar nele (None). Só a dona
        da vez encerra o andamento; chamar de novo não apaga a última consulta registrada."""
        with self._trava:
            if vez == self._vez:
                self._vez = self._atual = None
                if consulta is not None:
                    self._ultima = consulta

    def agora(self) -> dict:
        """{"andamento": a consulta em andamento ou None, "ultima": o número da última registrada ou None}."""
        with self._trava:
            atual = None if self._atual is None else {**self._atual, "etapas": list(self._atual["etapas"])}
            return {"andamento": atual, "ultima": self._ultima}
