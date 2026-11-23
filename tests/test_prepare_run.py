"""A conferência antes da rodada do estudo 2 (academic/research/study2/ferramentas/preparar_rodada.py), sem o Ollama: um Ollama falso
devolve versão, modelos e o que está na memória. Confere que passa com tudo igual ao estudo 1 e que RECUSA quando:
o terminal liga a GPU (LASTREA_SO_CPU=false) ou troca o modelo; os pesos mudaram (digest diferente); há outro modelo
na memória; a porta 8000 está ocupada; o Ollama não responde; há mudança não gravada em arquivo da rodada."""

import os
import sys

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
sys.dont_write_bytecode = True
import preparar_rodada as pr  # noqa: E402

for k in [k for k in os.environ if k.startswith(("LASTREA_", "PLATAFORMA_"))]:
    del os.environ[k]
EST1 = pr.esperado_do_estudo1()


def ollama(digest_llm=EST1["digest_modelo"], na_memoria=(), fora=False):
    def get(url, caminho):
        if fora:
            raise OSError("conexão recusada")
        return {
            "/api/version": {"version": "0.40.6"},
            "/api/tags": {
                "models": [
                    {"name": "qwen2.5:3b", "digest": digest_llm},
                    {"name": "bge-m3:latest", "digest": EST1["digest_embed"]},
                ]
            },
            "/api/ps": {"models": [{"name": n} for n in na_memoria]},
        }[caminho]

    return get


def conferir(get=None, porta=True, git_sujo=""):
    return pr.conferir(
        ollama_get=get or ollama(),
        porta_livre=lambda p: porta,
        git=lambda *a: git_sujo if a[0] == "status" else "abc123",
    )


problemas, amb = conferir()
assert problemas == [], problemas
assert (
    amb["ollama_versao"] == "0.40.6" and amb["digest_modelo"] == EST1["digest_modelo"] and amb["git_commit"] == "abc123"
)
assert "lastrea/serving/search/hybrid_rrf.py" in amb["fecho"] and amb["numpy"]
print("tudo igual ao estudo 1: passa, e o ambiente traz a versão do Ollama, os digests, o fecho e o NumPy")

os.environ["LASTREA_SO_CPU"] = "false"
assert any("so_cpu" in p for p in conferir()[0]), "a GPU ligada pelo terminal tem de ser recusada"
del os.environ["LASTREA_SO_CPU"]
os.environ["LASTREA_MODELO"] = "llama3.1:8b"
assert any("modelo" in p for p in conferir()[0])
del os.environ["LASTREA_MODELO"]
print("o terminal não troca o modelo nem liga a GPU sem ser recusado")

assert any("digest" in p for p in conferir(ollama(digest_llm="0" * 64))[0])
assert any("memória" in p for p in conferir(ollama(na_memoria=["gemma2:9b"]))[0])
assert any("8000" in p for p in conferir(porta=False)[0])
assert any("não respondeu" in p for p in conferir(ollama(fora=True))[0])
assert any("não gravadas" in p for p in conferir(git_sujo=" M lastrea/layers/__init__.py")[0])
print("recusa: pesos diferentes, outro modelo na memória, porta 8000 ocupada, Ollama fechado, mudança não gravada")
print("tudo ok")
