"""O modo reprodução: o LLM e a busca densa devolvem o que o experimento gravou na bronze, sem Ollama.

Serve a duas coisas: ao teste de equivalência (lastrea/tests/test_system.py) e de plano B da demonstração
(`python -m lastrea`, o modo demonstração), em que as 106 perguntas do gabarito passam pelo mesmo pipeline
e saem na hora, com as respostas que o experimento mediu. Só há gravação para a mensagem exata (pergunta +
trechos), a temperatura e a semente de cada chamada: uma pergunta fora do gabarito, ou escrita de outro
jeito, levanta ForaDaGravacao, e o chat avisa.

Desde 18/11/2026 (Fluxo 3D, etapa 1), também as respostas "sem a base" (o LLM puro, B0 no experimento), que o
experimento gravou com o PROMPT_SEM_BASE e a mensagem só com a pergunta: elas servem ao "Modelo sozinho (LLM)".

Do gabarito, este modo lê só o texto das perguntas (para achar a busca densa gravada de cada uma), nunca a
resposta certa nem o tipo: a decisão continua sendo a dos controles, como no experimento."""

import json
from pathlib import Path

from lastrea.frozen import base


class ForaDaGravacao(LookupError):
    """A pergunta, ou a mensagem montada com ela, não está entre as que o experimento gravou."""


class Gravacao:
    def __init__(self, dados: Path):
        from lastrea.frozen import importar

        avaliar = importar("avaliar")  # o laboratório congelado lê as respostas vigentes como o juiz as leu

        dados = Path(dados)
        info = json.loads((dados / "gold" / "indice.json").read_text(encoding="utf-8"))
        indice_sha = info["ids_sha"] + "-" + info["digest_embed"][:12]  # só as buscas deste índice
        buscas = {
            r["pergunta_id"]: r
            for r in base.ler_jsonl(dados / "bronze" / "buscas.jsonl")
            if r["indice_sha"] == indice_sha
        }
        self.densas = {
            q["pergunta"]: buscas[q["id"]]["densa"]
            for q in base.ler_jsonl(dados / "laboratorio" / "perguntas.jsonl")
            if q["id"] in buscas
        }
        self.respostas = {}  # (instrução, mensagem, temperatura, semente) -> o registro gravado
        for (_, execucao), regs in avaliar.respostas_vigentes(dados / "bronze" / "respostas.jsonl").items():
            sistema = {"rag": base.PROMPT, "sem_base": base.PROMPT_SEM_BASE}.get(execucao)
            for r in regs.values():
                if sistema is not None:
                    chave = (sistema, r["mensagem_sha"], r["temperatura"], r["semente"])
                    assert self.respostas.get(chave, r)["conteudo"] == r["conteudo"], f"duas gravações para {chave}"
                    self.respostas[chave] = r
        self.chamadas = 0

    def perguntas(self) -> list[str]:
        """As perguntas que têm gravação (as do gabarito)."""
        return list(self.densas)

    def densa(self, pergunta: str, n: int) -> list[str]:
        """No lugar de Indice.densa: a lista que a busca densa devolveu no experimento."""
        if pergunta not in self.densas:
            raise ForaDaGravacao(pergunta)
        return self.densas[pergunta][:n]

    def chamar(self, sistema: str, usuario: str, temperatura: float, semente: int) -> dict:
        """No lugar do LLM: o texto gravado para esta instrução, mensagem, temperatura e semente."""
        r = self.respostas.get((sistema, base.sha12(usuario), temperatura, semente))
        if r is None:
            raise ForaDaGravacao(usuario[:80])
        self.chamadas += 1
        return {"message": {"content": r["conteudo"]}, "done_reason": r["done_reason"]}
