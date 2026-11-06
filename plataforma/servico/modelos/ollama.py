"""O LLM e o modelo de embeddings pelo Ollama local, com as mesmas funções e opções do experimento: saída
presa ao esquema JSON (status, resposta, citacao), janela de 4.096 tokens, no máximo 128 tokens de resposta
e, por padrão, só CPU (num_gpu = 0, doc 12, nota 1)."""
import json
import urllib.request

from plataforma.congelado import base


def montar_llm(cfg):
    """chamar(sistema, usuario, temperatura, semente) -> a resposta crua do Ollama (um dict)."""
    return base.montar_chamada(cfg.modelo, cfg.ollama, so_cpu=cfg.so_cpu)


def montar_embedder(cfg):
    """embedder(textos) -> matriz com um vetor de norma 1 por texto (usado para vetorizar a pergunta)."""
    return base.montar_embedder(cfg.embed, cfg.ollama, so_cpu=cfg.so_cpu)


def situacao(cfg) -> dict:
    """O Ollama responde? Os dois modelos estão baixados? Não levanta erro: a /saude mostra o que achou."""
    try:
        with urllib.request.urlopen(f"{cfg.ollama}/api/tags", timeout=5) as r:
            baixados = {nome for m in json.loads(r.read())["models"] for nome in (m.get("name"), m.get("model"))}
    except (OSError, ValueError, KeyError) as erro:
        return {"ollama": False, "erro": str(erro)}
    return {"ollama": True, **{papel: base.nome_completo(nome) in baixados
                               for papel, nome in (("modelo", cfg.modelo), ("embed", cfg.embed))}}
