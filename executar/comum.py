"""O que os cinco passos de executar/ dividem: os endereços, as pastas, as conferências e o jeito de rodar um programa.

Cada passo é um script na sua pasta (executar/1_preparar, 2_ollama, 3_api, 4_chat, 5_abrir) e começa com:

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # esta pasta, a executar
    import comum

Este arquivo põe a raiz do repositório no caminho do Python; daí em diante, `from sistema...` funciona.
"""
import os
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]                 # a raiz do repositório
sys.path.insert(0, str(RAIZ))
sys.dont_write_bytecode = True                            # nada de __pycache__ nas pastas de executar/

from sistema.configuracao import PASTA, carregar  # noqa: E402

URL_CHAT = "http://127.0.0.1:3000"
PORTA_CHAT = 3000
# O que os passos escrevem (os registros e os dois arquivos de passagem entre passos) fica em sistema/dados, fora do
# Git, como o registro das consultas. LASTREA_LOGS troca a pasta (os testes usam uma temporária).
LOGS = Path(os.environ.get("LASTREA_LOGS") or PASTA / "dados")
LINK = LOGS / "painel_link.txt"         # o passo 3 grava o link de uso único do painel; o passo 5 lê e apaga
PID_OLLAMA = LOGS / "ollama.pid"        # o Ollama que o passo 2 abriu (para fechá-lo com --parar)
COMANDO = {                             # como chamar cada passo (na raiz do repositório, no Windows)
    1: r"python executar\1_preparar\preparar.py",
    2: r"python executar\2_ollama\conferir_ollama.py",
    3: r"python executar\3_api\subir_api.py",
    4: r"python executar\4_chat\subir_chat.py",
    5: r"python executar\5_abrir\abrir_navegador.py",
}


def comecar(numero: int, titulo: str) -> None:
    """O cabeçalho de cada passo; também deixa o terminal do Windows escrever acentos sem erro."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(f"\nPasso {numero} de 5: {titulo}\n", flush=True)


def proximo(texto: str) -> None:
    print(f"\nPróximo: {texto}", flush=True)


def url_api(cfg=None) -> str:
    cfg = cfg or carregar()
    return f"http://127.0.0.1:{cfg.porta}"


def responde(url: str, tempo: float = 2) -> bool:
    """A url responde com 2xx? (Sem resposta, recusa ou erro HTTP: não.)"""
    try:
        with urllib.request.urlopen(url, timeout=tempo) as r:
            return 200 <= r.status < 300
    except OSError:
        return False


def porta_ocupada(porta: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def esperar(url: str, limite: float) -> bool:
    """Espera a url responder, por até `limite` segundos. Devolve se respondeu."""
    fim = time.time() + limite
    while time.time() < fim:
        if responde(url):
            return True
        time.sleep(1)
    return False


# ---------------------------------------------------------------- o link de uso único do painel (passo 3 → passo 5)

def gravar_link() -> str:
    """Cria o link, que só a API deste computador aceita, uma vez, por 10 minutos (sistema/painel/sessoes.py)."""
    link = secrets.token_urlsafe(24)
    LOGS.mkdir(parents=True, exist_ok=True)
    LINK.write_text(link, encoding="utf-8")
    return link


def tirar_link() -> str | None:
    """Lê o link e apaga o arquivo: vale uma vez, e o arquivo não fica para trás."""
    try:
        link = LINK.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    LINK.unlink(missing_ok=True)
    return link or None


# ---------------------------------------------------------------- rodar um programa que fica aberto (a API, o chat)

def rodar(nome: str, comando: list[str], ambiente: dict, registro: Path, mostrar=lambda linha: True,
          pronto: tuple[str, str] | None = None) -> int:
    """Roda o programa NESTE terminal até ele sair ou até o Ctrl+C.

    - Cada linha que ele escreve vai inteira para `registro` (sistema/dados/api.log ou chat.log) e, se `mostrar`
      deixar, para a tela, com [nome] na frente.
    - `pronto` = (url, mensagem): quando a url responder, a mensagem aparece (o "pode ir para o próximo passo").
    - Ctrl+C: no Windows, o programa recebe o mesmo Ctrl+C e sai sozinho; espera-se até 10 s por isso e, se não
      sair, ele é fechado à força. Devolve o código de saída do programa.
    """
    registro.parent.mkdir(parents=True, exist_ok=True)
    ambiente = {**ambiente, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
    with registro.open("a", encoding="utf-8") as arquivo:
        p = subprocess.Popen(comando, cwd=RAIZ, env=ambiente, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace", bufsize=1)
        ultimas: list[str] = []

        def ler() -> None:
            for linha in p.stdout:
                linha = linha.rstrip()
                ultimas[:] = (ultimas + [linha])[-15:]
                arquivo.write(linha + "\n")
                arquivo.flush()
                if mostrar(linha):
                    print(f"[{nome}] {linha}", flush=True)

        def vigiar() -> None:
            url, mensagem = pronto
            inicio, aviso = time.time(), 30
            while p.poll() is None:
                if responde(url):
                    print(f"\n{mensagem}\n", flush=True)
                    return
                if time.time() - inicio > aviso:
                    print(f"  ainda subindo ({time.time() - inicio:.0f} s) ...", flush=True)
                    aviso += 30
                time.sleep(1)

        if hasattr(signal, "SIGBREAK"):           # Windows: o Ctrl+Break (e o teste) valem como o Ctrl+C
            signal.signal(signal.SIGBREAK, signal.default_int_handler)
        leitor = threading.Thread(target=ler, daemon=True)
        leitor.start()
        if pronto:
            threading.Thread(target=vigiar, daemon=True).start()
        try:
            codigo = p.wait()
        except KeyboardInterrupt:
            print(f"\nCtrl+C: fechando {nome} ...", flush=True)
            if os.name != "nt":                   # fora do Windows, o Ctrl+C chega só a este script: repassa
                p.send_signal(signal.SIGINT)      # o mesmo Ctrl+C
            try:
                codigo = p.wait(10)
            except subprocess.TimeoutExpired:
                p.terminate()
                codigo = p.wait(10)
            leitor.join(2)
            return codigo
        leitor.join(2)
    if codigo != 0:
        print("\n".join(f"  {linha}" for linha in ultimas))
        print(f"\n{nome} parou com o código {codigo} (as últimas linhas estão acima; tudo em {registro})")
    return codigo
