"""Testes dos modelos de cada papel (22/11, decisão do Daniel): o engenheiro escolhe, no painel (Operação ›
Configuração), qual modelo do Ollama faz cada papel.

    python tests/test_model_roles.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; ~10 s; sem o Ollama)

Os três papéis e o padrão de cada um:
  responder   qwen2.5:3b   o que o experimento avaliou; com outro, a consulta fica marcada como fora do experimento;
  gerar       gemma2:9b    quem propõe as perguntas do estudo 3;
  conferir    mistral:7b   quem confere o gabarito às cegas (o estudo 3 e as 106 do estudo 1).
  1. sem escolha gravada, os padrões; a escolha fica em data/modelos.json, ao lado do registro;
  2. um nome que não é de modelo (com espaço, barra ou ponto e vírgula), ou um papel que não existe, é recusado;
  3. a rota: GET /admin/modelos com os papéis, os quatro modelos conhecidos e os instalados (sem o Ollama, nenhum);
     POST sem sessão, 401; um modelo que não está instalado nem é conhecido, 400 (a sessão só de leitura recebe 403,
     como em toda rota que muda algo: exigir_escrita);
     a troca fica na trilha de auditoria;
  4. trocar quem responde muda o modelo da API (o que /admin/estado mostra e o que o registro grava em cada
     consulta) e marca fora do experimento; voltar ao qwen2.5:3b desfaz.
Termina em "tudo ok".
"""

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
TMP = Path(tempfile.mkdtemp(prefix="papeis-"))
CHAVE = "tcc-chave-so-do-teste-dos-papeis"
os.environ.update(
    {
        "LASTREA_BANCO": str(TMP / "data" / "queries.sqlite"),
        "LASTREA_EVENTOS": str(TMP / "events.jsonl"),
        "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
        "LASTREA_OLLAMA": "http://127.0.0.1:9",
        "LASTREA_LOGS": str(TMP / "data"),
        "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
    }
)
sys.dont_write_bytecode = True

from fastapi.testclient import TestClient  # noqa: E402

from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.configuration import carregar  # noqa: E402
from lastrea.serving.models import roles as papeis  # noqa: E402

# ---------------------------------------------------------------- 1. os padrões e a gravação
arquivo = TMP / "papeis" / "modelos.json"
assert papeis.ler(arquivo) == {"responder": "qwen2.5:3b", "gerar": "gemma2:9b", "conferir": "mistral:7b"}
assert papeis.CONHECIDOS == ("qwen2.5:3b", "llama3.1:8b", "gemma2:9b", "mistral:7b")
papeis.gravar(arquivo, "gerar", "llama3.1:8b")
assert papeis.ler(arquivo)["gerar"] == "llama3.1:8b" and papeis.ler(arquivo)["responder"] == "qwen2.5:3b"
assert json.loads(arquivo.read_text(encoding="utf-8"))["gerar"] == "llama3.1:8b"
print("papéis: os padrões (qwen2.5:3b, gemma2:9b, mistral:7b); a escolha gravada em modelos.json")

# ---------------------------------------------------------------- 2. as recusas
for papel, modelo in (
    ("gerar", "gemma2:9b; rm -rf"),
    ("gerar", "../../x"),
    ("gerar", ""),
    ("pintar", "gemma2:9b"),
    ("gerar", "a" * 80),
):
    try:
        papeis.gravar(arquivo, papel, modelo)
        raise AssertionError(f"aceitou {papel} = {modelo!r}")
    except ValueError:
        pass
print("recusas: um nome que não é de modelo, ou um papel que não existe")

# ---------------------------------------------------------------- 3. a rota
estado = modulo_app.montar_estado(carregar(), reproducao=True)
app = modulo_app.criar_app(estado)
cliente = TestClient(app, base_url="http://127.0.0.1:8000")
assert cliente.get("/admin/modelos").status_code == 401
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}
r = cliente.get("/admin/modelos", headers=S).json()
assert r["papeis"] == {"responder": "qwen2.5:3b", "gerar": "gemma2:9b", "conferir": "mistral:7b"}, r
assert r["do_experimento"] == "qwen2.5:3b" and r["conhecidos"] == list(papeis.CONHECIDOS) and r["instalados"] == [], r
assert cliente.post("/admin/modelos", json={"papel": "gerar", "modelo": "phi3:mini"}, headers=S).status_code == 400
r = cliente.post("/admin/modelos", json={"papel": "conferir", "modelo": "gemma2:9b"}, headers=S)
assert r.status_code == 200 and r.json()["papeis"]["conferir"] == "gemma2:9b", r.text
assert papeis.ler(papeis.ARQUIVO(estado.cfg))["conferir"] == "gemma2:9b"
print("rota: 401 sem sessão; os papéis, os conhecidos e os instalados; 400 num modelo desconhecido; a troca gravada")

# ---------------------------------------------------------------- 4. quem responde
assert cliente.get("/admin/estado", headers=S).json()["parametros"]["modelo"] == "qwen2.5:3b"
r = cliente.post("/admin/modelos", json={"papel": "responder", "modelo": "llama3.1:8b"}, headers=S)
assert r.status_code == 200 and r.json()["fora_do_experimento"] is True, r.text
assert estado.cfg.modelo == "llama3.1:8b"
assert cliente.get("/admin/estado", headers=S).json()["parametros"]["modelo"] == "llama3.1:8b"
r = cliente.post("/admin/modelos", json={"papel": "responder", "modelo": "qwen2.5:3b"}, headers=S)
assert r.json()["fora_do_experimento"] is False and estado.cfg.modelo == "qwen2.5:3b"
acoes = [a["acao"] for a in cliente.get("/admin/auditoria", headers=S).json()["acoes"]]
assert acoes.count("modelo_do_papel") == 3, acoes
print("responder: trocar muda o modelo da API e marca fora do experimento; voltar ao qwen2.5:3b desfaz; na auditoria")

# ---------------------------------------------------------------- 5. uma consulta ao Ollama por troca (23/11)
# No Windows, perguntar a um Ollama desligado leva ~2 s (ele tenta de novo depois da recusa). A troca perguntava três
# vezes (validar, responder e o GET do painel) e passou do prazo do teste no navegador, no GitHub Actions; agora o POST
# pergunta uma vez e devolve a situação inteira, e o painel desenha com ela (sem outro GET).
# Toda consulta ao Ollama começa pela conferência rápida da porta (lastrea/rede.py, 24/11): é ela que se conta, porque
# com o Ollama desligado nenhuma pergunta HTTP chega a sair.
from lastrea import rede  # noqa: E402

consultas, original = [], rede.atende


def contar(url, *argumentos, **nomeados):
    consultas.append(url)
    return original(url, *argumentos, **nomeados)


rede.atende = contar
try:
    r = cliente.post("/admin/modelos", json={"papel": "conferir", "modelo": "mistral:7b"}, headers=S)
finally:
    rede.atende = original
assert r.status_code == 200 and r.json()["papeis"]["conferir"] == "mistral:7b" and "instalados" in r.json(), r.text
assert len(consultas) == 1, f"a troca perguntou ao Ollama {len(consultas)} vezes"
print("troca: uma consulta ao Ollama só (no Windows, cada uma a um Ollama desligado leva ~2 s)")
print("tudo ok")
