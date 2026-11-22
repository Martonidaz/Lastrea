"""Testes de subir a Lastrea (academic/docs/adr/0018): o `start.py`, um script só, e os serviços que o painel liga.

    python tests/test_operations.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; ~20 s; sem o Ollama e sem o Open WebUI)

Confere, com dublês no lugar do Ollama e do Open WebUI (dois servidores HTTP pequenos, em Python):
  1. o comum: as portas, o link de uso único do painel, o log que gira, o 127.0.0.1 no lugar do localhost;
  2. a preparação (o que era o passo 1): a biblioteca que falta, as chaves criadas uma vez, a pasta antiga;
  3. os serviços (lastrea/operations/services.py), com a lista fechada de ações:
     - o Ollama: ligar abre o programa e espera ele responder; um Ollama que já estava aberto não é tocado ao
       desligar (só o que o painel abriu é fechado); sem o Ollama instalado, uma mensagem clara;
     - o chat: ligar abre o Open WebUI e espera o /health; desligar fecha o que o painel abriu;
     - o modo: a execução exige o Ollama com os dois modelos; a troca espera a consulta em andamento terminar (a
       trava da fila) e volta para a demonstração do mesmo jeito;
     - cada ação vai para a trilha de auditoria;
  4. a rota POST /admin/servicos/{nome}/{acao}: só existe com os serviços ligados (`--servicos`); sem sessão, 401;
     a sessão só de leitura, 403; uma ação fora da lista, 404; e o /admin/componentes mostra os serviços;
  5. o start.py, de ponta a ponta: sobe a API (demonstração, com os serviços) numa porta livre, avisa que está no ar,
     abre o painel (o navegador é um comando mudo) e o Ctrl+C a fecha.
Termina em "tudo ok".
"""
import dataclasses
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="operacoes-"))
CHAVE = "tcc-chave-so-do-teste-de-operacoes"
os.environ.update({"LASTREA_LOGS": str(TMP / "data"),        # antes de importar o comum: nada vai para lastrea/data
                   "LASTREA_BANCO": str(TMP / "queries.sqlite"), "LASTREA_EVENTOS": str(TMP / "events.jsonl"),
                   "LASTREA_WEBUI_DB": str(TMP / "webui.db"), "LASTREA_OLLAMA": "http://127.0.0.1:9",
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest()})
sys.path[:0] = [str(RAIZ), str(RAIZ / "lastrea" / "operations")]
sys.dont_write_bytecode = True

import common as comum  # noqa: E402
import prepare as preparar  # noqa: E402
import services as servicos  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.configuration import carregar  # noqa: E402


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def esperar_ate(condicao, limite: float = 20) -> bool:
    fim = time.time() + limite
    while time.time() < fim:
        if condicao():
            return True
        time.sleep(0.1)
    return False


# os dublês: um "Ollama" que lista os dois modelos e um "chat" que responde ao /health, cada um numa porta
DUBLE = TMP / "duble.py"
DUBLE.write_text('''import http.server, json, sys
porta, papel = int(sys.argv[1]), sys.argv[2]
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        corpo = json.dumps({"models": [{"name": "qwen2.5:3b"}, {"name": "bge-m3:latest"}]} if papel == "ollama"
                           else {"status": True}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(corpo))); self.end_headers()
        self.wfile.write(corpo)
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", porta), H).serve_forever()
''', encoding="utf-8")

# ---------------------------------------------------------------- 1. o comum
assert comum.COMANDO == "python start.py" and (RAIZ / "lastrea" / "start.py").is_file()
assert not (RAIZ / "lastrea" / "operations" / "step3_api").exists(), "os cinco passos saíram (ADR-0018)"
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    s.listen()
    assert comum.porta_ocupada(s.getsockname()[1])
assert not comum.porta_ocupada(porta_livre()) and not comum.responde(f"http://127.0.0.1:{porta_livre()}/", 0.5)
link = comum.gravar_link()
assert comum.LINK.parent == TMP / "data" and comum.tirar_link() == link and comum.tirar_link() is None
log = TMP / "girar" / "api.log"
log.parent.mkdir()
for n in range(5):
    log.write_text(f"rodada {n}\n" + "x" * 100, encoding="utf-8")
    comum.girar(log, maximo=50)
assert not log.exists() and sorted(p.name for p in log.parent.iterdir()) == ["api.log.1", "api.log.2", "api.log.3"]
assert (log.parent / "api.log.1").read_text(encoding="utf-8").startswith("rodada 4")
assert comum.local("http://localhost:11434") == "http://127.0.0.1:11434" and comum.local("http://localhostx:1") == "http://localhostx:1"
assert "localhost" not in comum.carregar().ollama
fonte = (RAIZ / "lastrea" / "operations" / "services.py").read_text(encoding="utf-8")
assert "subprocess.CREATE_NO_WINDOW |" in fonte and "subprocess.DETACHED_PROCESS" not in fonte   # sem janelas de cmd
print("comum: portas, link de uso único, o log que gira e o 127.0.0.1; o comando é um só: python start.py")

# ---------------------------------------------------------------- 2. a preparação
assert preparar.faltando(("json", "biblioteca_que_nao_existe")) == ["biblioteca_que_nao_existe"]
pasta = TMP / "lastrea"
(pasta / "chat").mkdir(parents=True)
assert preparar.preparar_chaves(pasta) is True and preparar.preparar_chaves(pasta) is False   # cria uma vez
antiga = TMP / "antiga"
(antiga / "plataforma" / "dados").mkdir(parents=True)
(antiga / "plataforma" / "dados" / "consultas.sqlite").write_text("x", encoding="utf-8")
assert preparar.migrar_da_pasta_antiga(antiga) == ["plataforma/dados -> lastrea/data"]
assert (antiga / "lastrea" / "data" / "consultas.sqlite").exists()
# 22/11: o repositório é a pasta do pacote lastrea; o venv dela ganha uma linha (um .pth) com a pasta de cima, para que
# "python -m lastrea.algo" funcione de dentro de C:\Lastrea\lastrea; só dentro de um venv, e uma vez
site = TMP / "site-packages"
site.mkdir()
pth = preparar.apontar_o_venv(site, dentro_de_venv=True)
assert pth == site / "lastrea_repositorio.pth" and pth.read_text(encoding="utf-8").strip() == str(RAIZ), pth.read_text(encoding="utf-8")
assert preparar.apontar_o_venv(site, dentro_de_venv=True) is None                 # já aponta: nada a fazer
assert preparar.apontar_o_venv(TMP / "outro-site", dentro_de_venv=False) is None   # fora de um venv: não mexe no Python
assert not (TMP / "outro-site").exists()
# 22/11: o Controle Inteligente de Aplicativos do Windows bloqueou a DLL da duckdb 2.0.1 (nova, sem reputação); a 1.5.6
# carrega: o requirements.txt põe o teto <2; e o venv do README chama-se só venv (o terminal mostra "(venv)")
requisitos = (RAIZ / "lastrea" / "requirements.txt").read_text(encoding="utf-8").splitlines()
assert "duckdb>=1.3,<2" in requisitos, [r for r in requisitos if "duckdb" in r]
leia = (RAIZ / "lastrea" / "README.md").read_text(encoding="utf-8")
assert "python -m venv venv" in leia and "--prompt" not in leia
print("preparação: a biblioteca que falta, as chaves criadas uma vez, os dados da pasta antiga levados para lastrea/data; "
      "o venv aponta para a pasta de cima uma vez (python -m lastrea... de dentro da pasta)")

# ---------------------------------------------------------------- 3. os serviços
p_ollama, p_chat = porta_livre(), porta_livre()
cfg = dataclasses.replace(carregar(), ollama=f"http://127.0.0.1:{p_ollama}")
estado = modulo_app.montar_estado(cfg, reproducao=True)
assert estado.modo == "reprodução"
chamar_gravado = estado.chamar


def montar_dublê(cfg_, reproducao):
    """No lugar do montar_estado ao vivo (que carrega os vetores e pede ao Ollama os digests): o da demonstração,
    com o modo trocado, para o teste ver a troca."""
    novo = modulo_app.montar_estado(cfg_, reproducao=True)
    return dataclasses.replace(novo, modo="reprodução" if reproducao else "ao vivo")


s = servicos.Servicos(estado, programa_ollama=[sys.executable, str(DUBLE), str(p_ollama), "ollama"],
                      programa_chat=lambda: [sys.executable, str(DUBLE), str(p_chat), "chat"],
                      url_chat=f"http://127.0.0.1:{p_chat}", montar=montar_dublê, tem_ollama=lambda: True,
                      espera_ollama=20, espera_chat=20)
estado.servicos = s
QUEM = "teste@exemplo.com"
assert s.situacao()["ollama"]["estado"] == "desligado" and s.situacao()["chat"]["estado"] == "desligado"
assert s.situacao()["modo"] == {"atual": "demonstração", "estado": "pronto", "mensagem": None}

# 3a. o modo execução sem o Ollama: não troca, e diz o que falta
r = s.agir("modo", "execucao", QUEM)
assert r["ok"] is False and "Ollama" in r["mensagem"] and estado.modo == "reprodução", r

# 3b. ligar o Ollama: abre o programa, espera responder, confere os dois modelos
r = s.agir("ollama", "ligar", QUEM)
assert r["ok"] and s.situacao()["ollama"]["estado"] in ("ligando", "no ar"), r
assert esperar_ate(lambda: s.situacao()["ollama"]["estado"] == "no ar"), s.situacao()
assert s.situacao()["ollama"]["nosso"] is True and comum.responde(f"{cfg.ollama}/api/tags")

# 3c. o modo execução, agora: a troca espera a consulta em andamento (a trava da fila)
lugar = estado.fila.entrar(0, 5)                 # uma "consulta" segurando a vez
assert lugar is not None
resultado = {}
fio = threading.Thread(target=lambda: resultado.update(s.agir("modo", "execucao", QUEM)))
fio.start()
time.sleep(0.5)
assert estado.modo == "reprodução" and fio.is_alive(), "a troca não pode passar na frente da consulta em andamento"
estado.fila.sair()
fio.join(30)
assert resultado.get("ok") and estado.modo == "ao vivo" and s.situacao()["modo"]["atual"] == "execução", resultado
assert estado.reserva is None and estado.modelo_fora_ate == 0.0
r = s.agir("modo", "demonstracao", QUEM)
assert r["ok"] and estado.modo == "reprodução" and s.situacao()["modo"]["atual"] == "demonstração", r
print("serviços: o modo execução exige o Ollama; a troca espera a consulta em andamento e volta para a demonstração")

# 3d. desligar o Ollama que o painel abriu; um Ollama aberto por fora não é tocado
r = s.agir("ollama", "desligar", QUEM)
assert r["ok"] and esperar_ate(lambda: not comum.responde(f"{cfg.ollama}/api/tags", 0.5)), r
assert s.situacao()["ollama"]["estado"] == "desligado"
de_fora = subprocess.Popen([sys.executable, str(DUBLE), str(p_ollama), "ollama"])
try:
    assert esperar_ate(lambda: comum.responde(f"{cfg.ollama}/api/tags", 0.5))
    r = s.agir("ollama", "ligar", QUEM)
    assert r["ok"] and s.situacao()["ollama"] == {**s.situacao()["ollama"], "estado": "no ar", "nosso": False}, r
    r = s.agir("ollama", "desligar", QUEM)
    assert r["ok"] is False and "não foi aberto pelo painel" in r["mensagem"] and de_fora.poll() is None, r
finally:
    de_fora.terminate()
    de_fora.wait(10)
sem = servicos.Servicos(estado, tem_ollama=lambda: False)
r = sem.agir("ollama", "ligar", QUEM)
assert r["ok"] is False and "não está instalado" in r["mensagem"] and "ollama.com" in r["mensagem"], r
print("serviços: o Ollama ligado e desligado pelo painel; o aberto por fora não é tocado; sem o Ollama, a mensagem")

# 3e. o chat
r = s.agir("chat", "ligar", QUEM)
assert r["ok"] and esperar_ate(lambda: s.situacao()["chat"]["estado"] == "no ar"), s.situacao()
assert comum.responde(f"http://127.0.0.1:{p_chat}/health")
r = s.agir("chat", "desligar", QUEM)
assert r["ok"] and esperar_ate(lambda: not comum.responde(f"http://127.0.0.1:{p_chat}/health", 0.5))
assert s.situacao()["chat"]["estado"] == "desligado"
print("serviços: o chat ligado (espera o /health) e desligado pelo painel")

# 3f. uma ação fora da lista; a auditoria
for nome, acao in (("ollama", "apagar"), ("bash", "ligar"), ("modo", "ligar")):
    try:
        s.agir(nome, acao, QUEM)
        raise AssertionError(f"{nome}/{acao} deveria ser recusada")
    except KeyError:
        pass
auditadas = [a for a in estado.registro.auditoria(50) if a["acao"] == "servico"]
assert {a["alvo"] for a in auditadas} == {"modo/execucao", "modo/demonstracao", "ollama/ligar", "ollama/desligar",
                                         "chat/ligar", "chat/desligar"}, auditadas
assert all(a["quem"] == QUEM and isinstance(a["detalhe"]["ok"], bool) and a["detalhe"]["mensagem"] for a in auditadas)
recusada = next(a for a in reversed(auditadas) if a["alvo"] == "modo/execucao")      # a primeira: sem o Ollama
assert recusada["detalhe"]["ok"] is False and "Ollama" in recusada["detalhe"]["mensagem"]
print("serviços: só as ações da lista; cada uma na trilha de auditoria, com quem pediu e o resultado")

# ---------------------------------------------------------------- 4. a rota
cliente = TestClient(modulo_app.criar_app(estado), base_url="http://127.0.0.1:8000")
assert cliente.post("/admin/servicos/ollama/ligar").status_code == 401
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}
r = cliente.post("/admin/servicos/chat/ligar", headers=S)
assert r.status_code == 200 and r.json()["ok"], r.text
assert esperar_ate(lambda: cliente.get("/admin/componentes", headers=S).json()["servicos"]["chat"]["estado"] == "no ar")
assert cliente.post("/admin/servicos/chat/desligar", headers=S).json()["ok"]
assert cliente.post("/admin/servicos/bash/ligar", headers=S).status_code == 404
assert cliente.post("/admin/servicos/ollama/rm", headers=S).status_code == 404
leitor = estado.sessoes.criar({"nome": "link de leitura", "papel": "leitor", "como": "leitura"})["token"]
assert cliente.post("/admin/servicos/ollama/ligar", headers={"Authorization": f"Bearer {leitor}"}).status_code == 403
estado_sem = modulo_app.montar_estado(cfg, reproducao=True)                 # a API sem os serviços (sem --servicos)
sem_servicos = TestClient(modulo_app.criar_app(estado_sem), base_url="http://127.0.0.1:8000")
T = {"Authorization": f"Bearer {sem_servicos.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}
assert sem_servicos.post("/admin/servicos/ollama/ligar", headers=T).status_code == 404
assert sem_servicos.get("/admin/componentes", headers=T).json()["servicos"] is None
for c, cab in ((cliente, S), (sem_servicos, T)):                         # o /metrics não conta os serviços como componente
    metricas = c.get("/metrics", headers=cab)
    assert metricas.status_code == 200 and 'componente="servicos"' not in metricas.text, metricas.text[:300]
print("rota: 401 sem sessão, 403 só de leitura, 404 fora da lista e sem --servicos; o /admin/componentes mostra os serviços")
s.desligar_tudo()

# ---------------------------------------------------------------- 5. o start.py, de ponta a ponta
porta = porta_livre()
ambiente = {**os.environ, "LASTREA_PORTA": str(porta), "BROWSER": "true" if os.name != "nt" else "",
            "LASTREA_SEM_NAVEGADOR": "1" if os.name == "nt" else "", "PYTHONIOENCODING": "utf-8"}
grupo = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {}
inicio = subprocess.Popen([sys.executable, "-u", str(RAIZ / "lastrea" / "start.py")], cwd=RAIZ, env=ambiente, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, encoding="utf-8", **grupo)
try:
    comeco, saida = time.time(), []
    for linha in inicio.stdout:
        saida.append(linha)
        if "painel aberto" in linha or time.time() - comeco > 120:
            break
    texto = "".join(saida)
    assert "API no ar" in texto and "painel aberto" in texto and f"127.0.0.1:{porta}/admin" in texto, texto[-2000:]
    assert "modo demonstração" in texto, texto[-2000:]
    import urllib.error
    import urllib.request
    try:
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{porta}/admin/servicos/ollama/ligar",
                                                      method="POST"), timeout=10)
        raise AssertionError("sem sessão, a rota dos serviços tem de recusar")
    except urllib.error.HTTPError as erro:
        assert erro.code == 401, erro.code                        # 401, e não 404: a rota existe (--servicos)
    inicio.send_signal(signal.CTRL_BREAK_EVENT if os.name == "nt" else signal.SIGINT)
    codigo = inicio.wait(30)
    resto = inicio.stdout.read() if inicio.stdout else ""
    fechou = "Finished server process" in texto + resto
    assert codigo == 0 or (os.name == "nt" and fechou), (texto[-800:] + resto[-1500:] + f"\ncódigo {codigo}")
finally:
    if inicio.poll() is None:
        inicio.kill()
assert not comum.LINK.exists() and (TMP / "data" / "api.log").read_text(encoding="utf-8").count("Uvicorn running") == 1
print(f"start.py: subiu a API (demonstração, com os serviços) na porta {porta}, abriu o painel e o Ctrl+C a fechou")
print("tudo ok")
