"""O que os cinco passos de lastrea/operations/ dividem: os endereços, as pastas, as conferências e o jeito de rodar um programa.

Cada passo é um script na sua pasta (lastrea/operations/step1_prepare, step2_ollama, step3_api, step4_chat, step5_open) e começa com:

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # esta pasta, a operacao
    import common as comum

Este arquivo põe a raiz do repositório no caminho do Python; daí em diante, `from sistema...` funciona.
"""
import dataclasses
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]                 # a raiz do repositório (lastrea/operations/common.py)
sys.path.insert(0, str(RAIZ))
sys.dont_write_bytecode = True                            # nada de __pycache__ nas pastas de lastrea/operations/

from lastrea.configuration import PASTA, carregar as _carregar  # noqa: E402

URL_CHAT = "http://127.0.0.1:3000"
PORTA_CHAT = 3000
# O que os passos escrevem (os registros e os dois arquivos de passagem entre passos) fica em lastrea/data, fora do
# Git, como o registro das consultas. LASTREA_LOGS troca a pasta (os testes usam uma temporária).
LOGS = Path(os.environ.get("LASTREA_LOGS") or PASTA / "data")
LINK = LOGS / "panel_link.txt"         # o passo 3 grava o link de uso único do painel; o passo 5 lê e apaga
PID_OLLAMA = LOGS / "ollama.pid"        # o Ollama que o passo 2 abriu (para fechá-lo com --parar)
COMANDO = {                             # como chamar cada passo (na raiz do repositório, no Windows)
    1: r"python lastrea\operations\step1_prepare\prepare.py",
    2: r"python lastrea\operations\step2_ollama\check_ollama.py",
    3: r"python lastrea\operations\step3_api\start_api.py",
    4: r"python lastrea\operations\step4_chat\start_chat.py",
    5: r"python lastrea\operations\step5_open\open_browser.py",
}


def comecar(numero: int, titulo: str) -> None:
    """O cabeçalho de cada passo; também deixa o terminal do Windows escrever acentos sem erro."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(f"\nPasso {numero} de 5: {titulo}\n", flush=True)


def proximo(texto: str) -> None:
    print(f"\nPróximo: {texto}", flush=True)


def local(url: str) -> str:
    """Troca `localhost` por `127.0.0.1` num endereço deste computador.

    Por quê: no Windows, o nome `localhost` dá dois endereços, primeiro o do IPv6 (::1) e depois o do IPv4
    (127.0.0.1). O Ollama e a API só escutam no IPv4. O Python tenta o ::1 primeiro, o Windows recusa, mas só desiste
    depois de ~2 s (ele repete a tentativa de conexão antes de aceitar a recusa), e aí o Python passa ao 127.0.0.1.
    São ~2 s perdidos em CADA conexão: a /saude da API, que pergunta ao Ollama, passava dos 2 s de espera do
    `responde` e nunca ficava pronta ("ainda subindo"). Com 127.0.0.1, a conexão é imediata.
    Um endereço de outra máquina (http://192.168...) não muda."""
    return re.sub(r"//localhost(?=[:/]|$)", "//127.0.0.1", url)


def carregar():
    """A configuração da Lastrea (lastrea/configuration.py, congelado), com o Ollama em 127.0.0.1 (ver `local`).
    Só o endereço muda: o servidor, o modelo e as respostas são os mesmos."""
    cfg = _carregar()
    return dataclasses.replace(cfg, ollama=local(cfg.ollama))


def url_api(cfg=None) -> str:
    cfg = cfg or carregar()
    return f"http://127.0.0.1:{cfg.porta}"


def responde(url: str, tempo: float = 5) -> bool:
    """A url responde com 2xx em até `tempo` segundos? (Sem resposta, recusa ou erro HTTP: não.)
    5 s de folga: a /saude da API pergunta ao Ollama antes de responder."""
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
    """Cria o link, que só a API deste computador aceita, uma vez, por 10 minutos (lastrea/admin_panel/sessions.py)."""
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

LOG_MAXIMO = 5 * 1024 * 1024        # bytes de um log antes de girar (doc 21, B24)
LOGS_GUARDADOS = 3                  # api.log.1, .2 e .3: os anteriores


def girar(registro: Path, maximo: int = LOG_MAXIMO, guardar: int = LOGS_GUARDADOS) -> None:
    """Se o log passou de `maximo`, ele vira registro.1 (o .1 vira .2, e assim por diante; o mais velho sai) e um
    arquivo novo começa. Sem isso, o api.log cresce para sempre, com o registro de cada consulta."""
    if not registro.exists() or registro.stat().st_size < maximo:
        return
    for n in range(guardar, 0, -1):
        velho = registro.with_name(f"{registro.name}.{n}")
        if n == guardar:
            velho.unlink(missing_ok=True)
        elif velho.exists():
            velho.replace(registro.with_name(f"{registro.name}.{n + 1}"))
    registro.replace(registro.with_name(f"{registro.name}.1"))


CODIGOS_DO_CTRL_C = (0, 0xC000013A, 0xC000013A - (1 << 32), -signal.SIGINT, 128 + signal.SIGINT)


def rodar(nome: str, comando: list[str], ambiente: dict, registro: Path, mostrar=lambda linha: True,
          pronto: tuple[str, str] | None = None) -> int:
    """Roda o programa NESTE terminal até ele sair ou até o Ctrl+C.

    - Antes de começar, o log gira se passou de 5 MB (`girar`): ficam o atual e os 3 anteriores.
    - Cada linha que ele escreve vai inteira para `registro` (lastrea/data/api.log ou chat.log) e, se `mostrar`
      deixar, para a tela, com [nome] na frente.
    - `pronto` = (url, mensagem): quando a url responder, a mensagem aparece (o "pode ir para o próximo passo").
    - Ctrl+C: no Windows, o programa recebe o mesmo Ctrl+C e sai sozinho; espera-se até 10 s por isso e, se não
      sair, ele é fechado à força. Devolve o código de saída do programa.
    """
    registro.parent.mkdir(parents=True, exist_ok=True)
    girar(registro)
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
            # Fechado pelo Ctrl+C, como pedido: é um fim normal. No Windows, um processo que sai pelo Ctrl+C (ou
            # Ctrl+Break) volta com o código 0xC000013A (STATUS_CONTROL_C_EXIT); fora dele, -2 (o SIGINT) ou 130.
            return 0 if codigo in CODIGOS_DO_CTRL_C else codigo
        leitor.join(2)
    if codigo != 0:
        print("\n".join(f"  {linha}" for linha in ultimas))
        print(f"\n{nome} parou com o código {codigo} (as últimas linhas estão acima; tudo em {registro})")
    return codigo


# ---------------------------------------------------------------- o túnel para a internet (o chat e o painel públicos)
RE_TUNEL = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
CLOUDFLARED_WINDOWS = (Path(r"C:\Program Files (x86)\cloudflared\cloudflared.exe"),
                       Path(r"C:\Program Files\cloudflared\cloudflared.exe"))
INSTALAR_CLOUDFLARED = "winget install --id Cloudflare.cloudflared"


def achar_cloudflared() -> str:
    """O cloudflared (o programa do túnel da Cloudflare): LASTREA_CLOUDFLARED, o do PATH ou o da pasta padrão."""
    if os.environ.get("LASTREA_CLOUDFLARED"):
        return os.environ["LASTREA_CLOUDFLARED"]
    import shutil
    if caminho := shutil.which("cloudflared"):
        return caminho
    for caminho in CLOUDFLARED_WINDOWS:
        if caminho.exists():
            return str(caminho)
    raise SystemExit(f"  falta o cloudflared, o programa do túnel (gratuito, sem conta). Instale uma vez, num "
                     f"PowerShell:\n    {INSTALAR_CLOUDFLARED}\n  feche e abra o terminal, e rode de novo.")


def abrir_tunel(porta: int, registro: Path, espera: float = 60,
                programa: list[str] | None = None) -> tuple[subprocess.Popen, str]:
    """Abre um túnel rápido da Cloudflare (Quick Tunnel: sem conta, sem domínio, sem custo) de um endereço público
    https://<palavras>.trycloudflare.com para http://127.0.0.1:<porta>, e devolve (o processo, o endereço).

    O que isso significa: o cloudflared, rodando aqui, abre uma conexão DE SAÍDA até a Cloudflare, e os pedidos de
    quem abre o endereço voltam por ela. Nenhuma porta do roteador nem do firewall se abre, e o endereço muda a
    cada vez. Limites (a página da Cloudflare): sem garantia de disponibilidade, até 200 pedidos simultâneos e sem
    Server-Sent Events. O endereço só vale enquanto este processo estiver aberto. `programa`: no teste, um dublê."""
    registro.parent.mkdir(parents=True, exist_ok=True)
    comando = [*(programa or [achar_cloudflared()]), "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{porta}"]
    extra = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {}
    p = subprocess.Popen(comando, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                         errors="replace", bufsize=1, **extra)
    achado: list[str] = []
    pronto = threading.Event()

    def ler() -> None:
        with registro.open("a", encoding="utf-8") as arquivo:
            for linha in p.stderr:
                arquivo.write(linha)
                arquivo.flush()
                if not achado and (m := RE_TUNEL.search(linha)):
                    achado.append(m.group(0))
                    pronto.set()
        pronto.set()

    threading.Thread(target=ler, daemon=True).start()
    if not pronto.wait(espera) or not achado:
        fechar(p)
        raise SystemExit(f"  o túnel não abriu em {espera:.0f} s (sem internet? o log está em {registro}).")
    return p, achado[0]


def fechar(p: subprocess.Popen) -> None:
    """Fecha um processo filho (o túnel), com educação primeiro e à força se ele não sair em 10 s."""
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
