"""O LLM e o modelo de embeddings pelo Ollama local, com as mesmas funções e opções do experimento: saída
presa ao esquema JSON (status, resposta, citacao), janela de 4.096 tokens, no máximo 128 tokens de resposta
e, por padrão, só CPU (num_gpu = 0, doc 12, nota 1)."""

import json
import urllib.request

from lastrea import rede
from lastrea.frozen import base


def montar_llm(cfg):
    """chamar(sistema, usuario, temperatura, semente) -> a resposta crua do Ollama (um dict)."""
    return base.montar_chamada(cfg.modelo, cfg.ollama, so_cpu=cfg.so_cpu)


def montar_embedder(cfg):
    """embedder(textos) -> matriz com um vetor de norma 1 por texto (usado para vetorizar a pergunta)."""
    return base.montar_embedder(cfg.embed, cfg.ollama, so_cpu=cfg.so_cpu)


def montar_conversa(cfg):
    """conversar(mensagens, formato, temperatura, semente, num_predict) -> resposta crua do Ollama (dict), para a conversa
    livre (serving/answer/conversation.py, 21/11): a conversa inteira em `mensagens`, com ou sem o esquema JSON
    (`formato` None: texto livre). O mesmo modelo, a mesma janela e o mesmo só-CPU do experimento."""

    def conversar(
        mensagens: list[dict], formato: dict | None, temperatura: float, semente: int, num_predict: int
    ) -> dict:
        corpo = {
            "model": cfg.modelo,
            "stream": False,
            "messages": mensagens,
            "options": {
                "temperature": temperatura,
                "seed": semente,
                "num_ctx": 4096,
                "num_predict": num_predict,
                **(base.SO_CPU if cfg.so_cpu else {}),
            },
        }
        if formato is not None:
            corpo["format"] = formato
        req = urllib.request.Request(
            f"{cfg.ollama}/api/chat",
            data=json.dumps(corpo).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=1800) as r:
            return json.loads(r.read())

    return conversar


def situacao(cfg) -> dict:
    """O Ollama responde? Os dois modelos estão baixados? Não levanta erro: a /saude mostra o que achou."""
    if not rede.atende(cfg.ollama):  # desligado: 0,5 s em vez dos ~2 s do Windows (lastrea/rede.py)
        return {"ollama": False, "erro": f"ninguém atende em {cfg.ollama}"}
    try:
        with urllib.request.urlopen(f"{cfg.ollama}/api/tags", timeout=5) as r:
            baixados = {nome for m in json.loads(r.read())["models"] for nome in (m.get("name"), m.get("model"))}
    except (OSError, ValueError, KeyError) as erro:
        return {"ollama": False, "erro": str(erro)}
    return {
        "ollama": True,
        **{
            papel: base.nome_completo(nome) in baixados
            for papel, nome in (("modelo", cfg.modelo), ("embed", cfg.embed))
        },
    }
