"""Testes dos cinco passos de lastrea/operations/ (subir a Lastrea), sem o Ollama e sem o Open WebUI.

    python lastrea/tests/test_operations.py          (na raiz do repositório; ~10 s)

Confere, passo a passo, com dublês no lugar do Ollama, do navegador e das portas:
  1. preparar: acha a biblioteca que falta; cria as chaves na primeira vez e só confere nas outras;
  2. conferir_ollama: Ollama ausente (manda para o --reproducao), fechado (abre e espera), modelo faltando (pergunta
     antes de baixar; "n" para); o --parar fecha o Ollama que ele abriu e não toca em outro;
  3. subir_api: recusa a porta ocupada e a falta de chave (dizendo que o passo 1 resolve);
  4. subir_chat: recusa sem a chave; avisa, sem parar, se a API não responde; mostra só avisos e erros do chat;
  5. abrir_navegador: sem a API, para; com o chat, abre os dois; o link do painel vale uma vez.
E, de ponta a ponta, de verdade: o passo 3 sobe a API em modo reprodução numa porta livre, o passo 5 a encontra e
gasta o link, e o Ctrl+C fecha a API e apaga o link. Termina em "tudo ok".
"""
import dataclasses
import importlib.util
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp())
os.environ["LASTREA_LOGS"] = str(TMP / "dados")       # antes de importar o comum: nada vai para lastrea/data
sys.path.insert(0, str(RAIZ / "lastrea" / "operations"))
sys.dont_write_bytecode = True


def carregar(caminho: str):
    """Importa um passo pelo caminho (as pastas começam com número, então não dá para `import step1_prepare`)."""
    spec = importlib.util.spec_from_file_location(Path(caminho).stem, RAIZ / "lastrea" / "operations" / caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


import common as comum  # noqa: E402

preparar = carregar("step1_prepare/prepare.py")
p_ollama = carregar("step2_ollama/check_ollama.py")
p_api = carregar("step3_api/start_api.py")
p_chat = carregar("step4_chat/start_chat.py")
p_abrir = carregar("step5_open/open_browser.py")


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def para_com(funcao, *args, contem: str, **kw) -> None:
    """A função tem de parar (SystemExit) com uma mensagem que contém `contem`."""
    try:
        funcao(*args, **kw)
    except SystemExit as erro:
        assert contem in str(erro), (contem, str(erro))
        return
    raise AssertionError(f"{funcao.__name__} deveria ter parado ({contem})")


# ---------------------------------------------------------------- as peças comuns
for numero, comando in comum.COMANDO.items():                     # cada comando aponta para um arquivo que existe
    assert (RAIZ / comando.split()[1].replace("\\", "/")).is_file(), comando
assert not (RAIZ / "lastrea" / "iniciar.py").exists(), "o comando único saiu (29/10): os passos são os de lastrea/operations/"
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    s.listen()
    assert comum.porta_ocupada(s.getsockname()[1])
assert not comum.porta_ocupada(porta_livre()) and not comum.responde(f"http://127.0.0.1:{porta_livre()}/", 0.5)
link = comum.gravar_link()
assert comum.LINK.parent == TMP / "dados" and comum.tirar_link() == link and comum.tirar_link() is None
print("comum: os comandos existem; portas, link de uso único e registros numa pasta temporária")

# o log gira quando passa do limite (B24, lote 6): o atual vira .1, o .1 vira .2...; ficam 3 anteriores
log = TMP / "girar" / "api.log"
log.parent.mkdir()
for n in range(5):
    log.write_text(f"rodada {n}\n" + "x" * 100, encoding="utf-8")
    comum.girar(log, maximo=50)
assert not log.exists() and sorted(p.name for p in log.parent.iterdir()) == ["api.log.1", "api.log.2", "api.log.3"]
assert (log.parent / "api.log.1").read_text(encoding="utf-8").startswith("rodada 4")
assert (log.parent / "api.log.3").read_text(encoding="utf-8").startswith("rodada 2")
log.write_text("pequeno", encoding="utf-8")
comum.girar(log, maximo=50)
assert log.read_text(encoding="utf-8") == "pequeno"                     # abaixo do limite, nada muda
print("comum: o api.log gira acima de 5 MB, guardando os 3 anteriores")

# o localhost vira 127.0.0.1 (no Windows, o localhost custa ~2 s por conexão: tenta o IPv6 antes), e só ele
assert comum.local("http://localhost:11434") == "http://127.0.0.1:11434"
assert comum.local("http://localhost/api") == "http://127.0.0.1/api"
assert comum.local("http://localhostx:1") == "http://localhostx:1" and comum.local("http://192.168.0.5:11434") == "http://192.168.0.5:11434"
assert "localhost" not in comum.carregar().ollama
fonte_ollama = (RAIZ / "lastrea" / "operations" / "step2_ollama" / "check_ollama.py").read_text(encoding="utf-8")
assert '"creationflags": subprocess.CREATE_NO_WINDOW |' in fonte_ollama and "subprocess.DETACHED_PROCESS" not in fonte_ollama
print("comum: o Ollama em 127.0.0.1, e o ollama serve sem janelas de cmd (console invisível)")
assert p_ollama.modelos_do_estudo2(None, {"llama3.1:8b"}) == [
    "llama3.1:8b (o gerador das perguntas do estudo 2): baixado",
    "gemma2:9b (o 2º conferente do estudo 2): não baixado; não faz falta para a Lastrea"]

# ---------------------------------------------------------------- 1. preparar
assert preparar.faltando(("json", "biblioteca_que_nao_existe")) == ["biblioteca_que_nao_existe"]
pasta = TMP / "plataforma"
(pasta / "chat").mkdir(parents=True)
assert preparar.preparar_chaves(pasta) is True                    # a primeira vez cria
api_env = (pasta / ".env").read_text(encoding="utf-8")
assert preparar.preparar_chaves(pasta) is False                   # a segunda só confere: a chave não muda
assert (pasta / ".env").read_text(encoding="utf-8") == api_env and "OPENAI_API_KEY=tcc-" in (pasta / "chat" / ".env").read_text(encoding="utf-8")
print("passo 1: acha a biblioteca que falta; cria as chaves uma vez e depois só confere")

# ---------------------------------------------------------------- 2. o Ollama
cfg = dataclasses.replace(comum.carregar(), ollama="http://127.0.0.1:9", chave_api_sha256="x" * 64)
para_com(p_ollama.conferir, cfg, situacao=lambda c: {"ollama": False}, tem_ollama=lambda: False, contem="--reproducao")
estados = iter([{"ollama": False}, {"ollama": True, "modelo": False, "embed": True}])
abertos, baixados = [], []
feito = p_ollama.conferir(cfg, situacao=lambda c: next(estados), tem_ollama=lambda: True,
                          abrir=lambda: abertos.append(1) or 4242, esperar=lambda url, limite: True,
                          perguntar=lambda texto: "s", baixar=baixados.append)
assert abertos == [1] and baixados == [cfg.modelo] and any("PID 4242" in f for f in feito), feito
para_com(p_ollama.conferir, cfg, situacao=lambda c: {"ollama": True, "modelo": True, "embed": False},
         perguntar=lambda texto: "n", contem="ollama pull")
assert "não abriu" in p_ollama.parar()                             # sem o PID gravado, não fecha nada
dorminhoco = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
comum.PID_OLLAMA.write_text(str(dorminhoco.pid), encoding="utf-8")
assert "fechado" in p_ollama.parar() and dorminhoco.wait(10) is not None and not comum.PID_OLLAMA.exists()
print("passo 2: Ollama ausente, fechado e com modelo faltando; o --parar fecha só o que o passo abriu")

# ---------------------------------------------------------------- 3. a API
para_com(p_api.conferir, cfg, True, porta_ocupada=lambda porta: True, contem="ocupada")
para_com(p_api.conferir, dataclasses.replace(cfg, chave_api_sha256=""), True, porta_ocupada=lambda porta: False,
         contem="passo 1")
para_com(p_api.conferir, cfg, False, porta_ocupada=lambda porta: False, contem="passo 2")   # ao vivo, sem Ollama
p_api.conferir(cfg, True, porta_ocupada=lambda porta: False)                                # reprodução: passa
print("passo 3: recusa a porta ocupada, a falta de chave (passo 1) e o Ollama fechado ao vivo (passo 2)")

# ---------------------------------------------------------------- 4. o chat
para_com(p_chat.conferir, TMP / "sem_chaves", contem="passo 1")
para_com(p_chat.conferir, pasta, porta_ocupada=lambda porta: True, contem="ocupada")
avisos = p_chat.conferir(pasta, porta_ocupada=lambda porta: False, responde=lambda url: False)
assert len(avisos) == 1 and "passo 3" in avisos[0]
assert p_chat.conferir(pasta, porta_ocupada=lambda porta: False, responde=lambda url: True) == []
assert p_chat.mostrar("ERROR x") and p_chat.mostrar("INFO:     Uvicorn running on ...") and not p_chat.mostrar("INFO ok")
# --rede: o chat escuta em todos os endereços, e o endereço da rede entra no WEBUI_URL e no CORS
from lastrea.chat import open_webui  # noqa: E402
assert open_webui.comando(Path("ow"))[-3:] == ["127.0.0.1", "--port", "3000"]
assert open_webui.comando(Path("ow"), open_webui.TODOS)[-3:] == ["0.0.0.0", "--port", "3000"]
amb = open_webui.ambiente(pasta / "chat" / ".env", rede="192.168.0.10")
assert amb["WEBUI_URL"] == "http://192.168.0.10:3000" and "http://192.168.0.10:3000" in amb["CORS_ALLOW_ORIGIN"].split(";")
assert "http://127.0.0.1:3000" in amb["CORS_ALLOW_ORIGIN"].split(";") and "*" not in amb["CORS_ALLOW_ORIGIN"].split(";")
assert "192.168" not in open_webui.ambiente(pasta / "chat" / ".env").get("WEBUI_URL", "")
ip = open_webui.ip_na_rede()
assert ip is None or (ip.count(".") == 3 and not ip.startswith("127."))
linhas = p_chat.na_rede("192.168.0.10")
assert "http://192.168.0.10:3000" in linhas[0] and any("-LocalPort 3000 -Profile Private" in l for l in linhas)
para_com(p_chat.na_rede, None, contem="nenhuma rede")
print("passo 4, --rede: 0.0.0.0, o endereço da rede no WEBUI_URL e no CORS, o firewall só mostrado; sem rede, para")
print("passo 4: recusa sem a chave e com a porta ocupada; a API fora do ar é só um aviso")

# ---------------------------------------------------------------- 5. o navegador
para_com(p_abrir.abas, False, True, None, "http://127.0.0.1:8000", contem="passo 3")
assert p_abrir.abas(True, True, "abc", "http://h:1") == [comum.URL_CHAT, "http://h:1/admin#entrada=abc"]
assert p_abrir.abas(True, False, None, "http://h:1") == ["http://h:1/admin"]
print("passo 5: sem a API, para; com o chat, abre os dois; o painel entra pelo link, se houver")

# ---------------------------------------------------------------- de ponta a ponta: passo 3 → passo 5 → Ctrl+C
porta = porta_livre()
ambiente = {**os.environ, "LASTREA_PORTA": str(porta), "LASTREA_BANCO": str(TMP / "queries.sqlite"),
            "LASTREA_CHAVE_API_SHA256": "y" * 64, "BROWSER": "true" if os.name != "nt" else "",
            "PYTHONIOENCODING": "utf-8"}
# No Windows, um grupo de processos próprio: o Ctrl+Break chega ao passo 3 e à API, e não ao terminal do teste.
grupo = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {}
api = subprocess.Popen([sys.executable, "-u", str(RAIZ / "lastrea/operations/step3_api/start_api.py"), "--reproducao"], cwd=RAIZ,
                       env=ambiente, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                       **grupo)
try:
    inicio, saida = time.time(), []
    for linha in api.stdout:
        saida.append(linha)
        if "API no ar" in linha or time.time() - inicio > 120:
            break
    assert any("API no ar" in x for x in saida), "".join(saida[-20:])
    assert comum.LINK.exists(), "o passo 3 grava o link do painel"
    if os.name != "nt":            # o BROWSER=true troca o navegador por um comando mudo (no Windows, abriria o de verdade)
        r = subprocess.run([sys.executable, str(RAIZ / "lastrea/operations/step5_open/open_browser.py")], cwd=RAIZ, env=ambiente,
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0 and f"127.0.0.1:{porta}/admin" in r.stdout, r.stdout + r.stderr
        assert not comum.LINK.exists(), "o passo 5 gasta o link"
    api.send_signal(signal.CTRL_BREAK_EVENT if os.name == "nt" else signal.SIGINT)
    codigo = api.wait(30)
    resto = api.stdout.read() if api.stdout else ""
    # O que importa: a API fechou pelo Ctrl+C, por inteiro. Fora do Windows, o código tem de ser 0. No Windows, o
    # código que o processo devolve depois de um Ctrl+Break varia com o Python instalado (no notebook, o da Microsoft
    # Store, ele não foi 0 mesmo com a API fechando certinho); vale então o próprio registro do uvicorn dizendo que
    # terminou ("Finished server process").
    fechou = "Finished server process" in "".join(saida) + resto
    assert codigo == 0 or (os.name == "nt" and fechou), ("".join(saida[-6:]) + resto[-1500:] +
                                                       f"\no passo 3 saiu com o código {codigo} depois do Ctrl+C")
finally:
    if api.poll() is None:
        api.kill()
assert not comum.LINK.exists() and (TMP / "dados" / "api.log").read_text(encoding="utf-8").count("Uvicorn running") == 1
print(f"de ponta a ponta: o passo 3 subiu a API (reprodução) na porta {porta}, o passo 5 a achou e gastou o link, "
      "e o Ctrl+C a fechou")
print("tudo ok")
