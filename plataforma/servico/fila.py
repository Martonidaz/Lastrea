"""A fila de consultas (TCC 20, pedido do Daniel em 06/11): a mais leve primeiro, com envelhecimento, e a recusa
antecipada quando a espera passaria do limite.

O problema. O Ollama, na CPU, gera uma resposta por vez, e cada consulta leva de 1 a 3 min. Com várias pessoas
perguntando ao mesmo tempo (a banca na defesa), alguém espera. A ordem de chegada (FIFO) deixa uma consulta leve
atrás de uma pesada, o bloqueio pela cabeça da fila.

O que os clássicos ensinam, e o que se faz aqui:
  1. a mais curta primeiro minimiza a espera média (Schrage, 1968, para a versão com preempção); mas só se conhece a
     duração DEPOIS de rodar. Os servidores de LLM de hoje estimam: Fu et al. (2024) aprendem a ORDEM dos tamanhos de
     saída, e o FastServe (Wu et al., 2026) usa o tamanho da entrada para escolher a fila inicial. Aqui, a estimativa
     é a do tamanho do contexto que a busca monta: 57% do tempo de uma consulta é a leitura do contexto, e, nas 106
     perguntas do experimento, o tempo da gulosa segue o número de caracteres (`CUSTO`, ajustado na linhagem);
  2. a mais curta primeiro deixa a pesada esperando para sempre se sempre chegar uma mais leve (inanição); a cura
     clássica é o envelhecimento: quem espera ganha prioridade (Silberschatz; Galvin; Gagne, 2018). Aqui, a chave da
     fila é `custo estimado + ALFA × instante de chegada`: com ALFA = 0, é a mais curta primeiro; com ALFA muito
     grande, a ordem de chegada (a da Lastrea é 0,1). A chave não muda enquanto a consulta espera (a soma do custo com a espera cresce igual
     para todas), e uma consulta só pode ser passada por outra que chegue até (custo dela − custo da outra) ÷ ALFA
     segundos depois: a espera tem limite, e não há inanição;
  3. a fila não pode crescer sem fim: pela lei de Little (L = λW), com a chegada maior que a capacidade, a espera
     cresce sem limite. A consulta cuja espera estimada passa de `espera_max`, ou que encontra `limite` consultas na
     fila, é recusada na hora, com a espera estimada (o descarte de carga dos livros de SRE: Beyer et al., 2016),
     em vez de esperar 5 min para ouvir "ocupada".

A fila governa a mesma trava (`estado.trava`) que a API já usava: quem está na cabeça da fila tenta a trava; os
demais esperam a vez. O testes/test_fila.py confere a ordem, o envelhecimento, a recusa e a desistência, sem Ollama.
A simulação com os tempos medidos no experimento está em academico/ferramentas/fila/simular.py."""
import heapq
import itertools
import threading
import time
from dataclasses import dataclass, field

# O custo de uma consulta, em segundos de CPU, ajustado nas 106 perguntas do experimento (plataforma/linhagem/
# linhagem.json): a gulosa leva 26,1 s + 0,0119 s por caractere do contexto (r = 0,75; erro médio de 6,4 s); as
# cinco amostras, 46,0 s, mas só correm se a validação aprovar a gulosa (55% das perguntas).
CUSTO = {"fixo": 26.14, "por_caractere": 0.01187, "amostras": 46.0, "passa_validacao": 0.547}
ALFA = 0.1              # o envelhecimento: 10 s de espera valem 1 s a menos de custo. Escolhido na simulação
                        # (academico/ferramentas/fila/simular.py): quando a banca pergunta junta, a ordem é a da mais
                        # leve; numa sessão longa, uma consulta só é passada por outra que chegue até ~18 min depois
                        # ((171 − 62) s ÷ 0,1), e a espera máxima fica perto da ordem de chegada (sem inanição)
LIMITE = 8              # consultas esperando, no máximo; a nona é recusada na hora
VERIFICAR_A_CADA = 0.1  # segundos: de quanto em quanto a cabeça da fila tenta a trava


def custo_estimado(caracteres_do_contexto: int, usa_amostras: bool) -> float:
    """Segundos estimados de uma consulta, antes de chamar o modelo (só a busca já rodou)."""
    c = CUSTO["fixo"] + CUSTO["por_caractere"] * caracteres_do_contexto
    return c + (CUSTO["passa_validacao"] * CUSTO["amostras"] if usa_amostras else 0.0)


def chave(custo: float, chegada: float, alfa: float = ALFA) -> float:
    """A prioridade: menor sai antes. alfa = 0: a mais curta primeiro; alfa grande: a ordem de chegada."""
    return custo + alfa * chegada


@dataclass(order=True)
class Lugar:
    chave: float
    seq: int
    custo: float = field(compare=False)
    chegada: float = field(compare=False)


class Fila:
    def __init__(self, trava: threading.Lock, alfa: float = ALFA, limite: int = LIMITE, relogio=time.monotonic):
        self.trava, self.alfa, self.limite, self.relogio = trava, alfa, limite, relogio
        self._heap: list[Lugar] = []
        self._cond = threading.Condition()
        self._seq = itertools.count()
        self.em_andamento: tuple[float, float] | None = None     # (início, custo estimado) da consulta que roda

    def __len__(self) -> int:
        with self._cond:
            return len(self._heap)

    def _restante(self) -> float:
        if self.em_andamento is None:
            return 0.0
        inicio, custo = self.em_andamento
        return max(0.0, custo - (self.relogio() - inicio))

    def espera_estimada(self, custo: float, chegada: float | None = None) -> float:
        """Quanto uma consulta com este custo esperaria se entrasse agora: o que falta da que roda mais o custo das
        que ficariam à frente dela."""
        k = chave(custo, self.relogio() if chegada is None else chegada, self.alfa)
        with self._cond:
            return self._restante() + sum(l.custo for l in self._heap if l.chave <= k)

    def posicao(self, lugar: Lugar) -> int:
        """1 = a próxima."""
        with self._cond:
            return 1 + sum(1 for l in self._heap if l < lugar)

    def admitir(self, custo: float, espera_max: float) -> tuple[bool, float]:
        """(entra?, espera estimada). Recusa se a fila está cheia ou se a espera passaria do máximo."""
        espera = self.espera_estimada(custo)
        return len(self) < self.limite and espera <= espera_max, espera

    def entrar(self, custo: float, espera_max: float, desistiu: threading.Event | None = None) -> Lugar | None:
        """Espera a vez e pega a trava. Devolve o lugar (a consulta pode rodar; chame `sair` no fim) ou None, se o
        tempo acabou ou quem perguntou desistiu (a consulta não chama o modelo)."""
        agora = self.relogio()
        lugar = Lugar(chave(custo, agora, self.alfa), next(self._seq), custo, agora)
        with self._cond:
            heapq.heappush(self._heap, lugar)
        limite = time.monotonic() + espera_max
        try:
            while True:
                with self._cond:
                    vez = self._heap[0] is lugar
                if vez and self.trava.acquire(blocking=False):
                    self.em_andamento = (self.relogio(), custo)
                    return lugar
                if (desistiu is not None and desistiu.is_set()) or time.monotonic() >= limite:
                    return None
                with self._cond:
                    self._cond.wait(VERIFICAR_A_CADA)
        finally:
            with self._cond:
                if lugar in self._heap:
                    self._heap.remove(lugar)
                    heapq.heapify(self._heap)
                self._cond.notify_all()

    def sair(self) -> None:
        self.em_andamento = None
        self.trava.release()
        with self._cond:
            self._cond.notify_all()

    def situacao(self) -> dict:
        with self._cond:
            fila = sorted(self._heap)
        return {"na_fila": len(fila), "custos_estimados_s": [round(l.custo) for l in fila],
                "restante_da_atual_s": round(self._restante()), "alfa": self.alfa, "limite": self.limite}
