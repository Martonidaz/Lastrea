"""Índice vetorial exato (força bruta) com similaridade de cosseno — Equação 1."""
from collections.abc import Callable

import numpy as np


class IndiceVetorial:
    def __init__(self, fragmentos: list[dict],
                 codificar_passagens: Callable[[list[str]], np.ndarray],
                 codificar_consulta: Callable[[str], np.ndarray]):
        self.fragmentos = fragmentos
        self.codificar_consulta = codificar_consulta
        e = codificar_passagens([f["texto"] for f in fragmentos])        # matriz (N, d)
        self.e = e / np.linalg.norm(e, axis=1, keepdims=True)           # cada linha com norma 1

    def buscar(self, pergunta: str, k: int) -> list[dict]:
        q = self.codificar_consulta(pergunta)
        q = q / np.linalg.norm(q)                                       # norma 1
        sims = self.e @ q                                               # N cossenos de uma vez
        top = np.argsort(-sims, kind="stable")[:k]                      # k maiores, empate estável
        return [{**self.fragmentos[i], "sim": float(sims[i])} for i in top]


def recall_at_k(indice: IndiceVetorial, itens: list[dict], k: int) -> float:
    """Fração das perguntas respondíveis em que ALGUM artigo de referência veio no top-k."""
    from dispositivo import normalizar
    acertos, total = 0, 0
    for it in itens:
        if it["recusa_esperada"]:
            continue
        refs = {(normalizar(r).norma, normalizar(r).artigo) for r in it["dispositivos_referencia"]}
        vindos = {(f["norma"], f["artigo"]) for f in indice.buscar(it["pergunta"], k)}
        acertos += bool(refs & vindos)
        total += 1
    return acertos / total


def codificador_e5(nome: str, revisao: str):
    """Embeddings na CPU (deixa a VRAM inteira para o LLM). Modelos E5 exigem os prefixos."""
    from sentence_transformers import SentenceTransformer
    modelo = SentenceTransformer(nome, revision=revisao, device="cpu")
    passagens = lambda textos: modelo.encode(["passage: " + t for t in textos],
                                             batch_size=16, normalize_embeddings=True)
    consulta = lambda texto: modelo.encode(["query: " + texto], normalize_embeddings=True)[0]
    return passagens, consulta
