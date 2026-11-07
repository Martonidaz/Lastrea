"""O modo reprodução: o LLM e a busca densa devolvem o que o experimento gravou na bronze, sem Ollama.

Serve a duas coisas: ao teste de equivalência (testes/test_sistema.py) e de plano B da demonstração
(`python operacao\\3_api\\subir_api.py --reproducao`), em que as 106 perguntas do gabarito passam pelo mesmo pipeline
e saem na hora, com as respostas que o experimento mediu. Só há gravação para a mensagem exata (pergunta +
trechos), a temperatura e a semente de cada chamada: uma pergunta fora do gabarito, ou escrita de outro
jeito, levanta ForaDaGravacao, e o chat avisa.

Do gabarito, este modo lê só o texto das perguntas (para achar a busca densa gravada de cada uma), nunca a
resposta certa nem o tipo: a decisão continua sendo a dos controles, como no experimento."""
import json
from pathlib import Path

from plataforma.congelado import base


class ForaDaGravacao(LookupError):
    """A pergunta, ou a mensagem montada com ela, não está entre as que o experimento gravou."""


class Gravacao:
    def __init__(self, dados: Path):
        import avaliar          # o laboratório congelado lê as respostas vigentes como o juiz as leu
        dados = Path(dados)
        info = json.loads((dados / "gold" / "indice.json").read_text(encoding="utf-8"))
        indice_sha = info["ids_sha"] + "-" + info["digest_embed"][:12]         # só as buscas deste índice
        buscas = {r["pergunta_id"]: r for r in base.ler_jsonl(dados / "bronze" / "buscas.jsonl")
                  if r["indice_sha"] == indice_sha}
        self.densas = {q["pergunta"]: buscas[q["id"]]["densa"]
                       for q in base.ler_jsonl(dados / "laboratorio" / "perguntas.jsonl") if q["id"] in buscas}
        self.respostas = {}                        # (mensagem, temperatura, semente) -> o registro gravado
        for (_, execucao), regs in avaliar.respostas_vigentes(dados / "bronze" / "respostas.jsonl").items():
            for r in regs.values():
                if execucao == "rag":
                    chave = (r["mensagem_sha"], r["temperatura"], r["semente"])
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
        """No lugar do LLM: o texto gravado para esta mensagem, temperatura e semente."""
        r = self.respostas.get((base.sha12(usuario), temperatura, semente)) if sistema == base.PROMPT else None
        if r is None:
            raise ForaDaGravacao(usuario[:80])
        self.chamadas += 1
        return {"message": {"content": r["conteudo"]}, "done_reason": r["done_reason"]}
