"""Sobe a Lastrea inteira com um comando: a API, o chat do usuário e o painel do administrador.

    python -m sistema.iniciar                  ao vivo: o modelo de verdade, pelo Ollama (o que a defesa mostra)
    python -m sistema.iniciar --reproducao     sem Ollama: as 106 perguntas do gabarito com as respostas gravadas
    python -m sistema.iniciar --sem-chat       só a API e o painel (rápido: para estudar a linhagem e o experimento)
    python -m sistema.iniciar --sem-navegador  não abre o navegador

(na raiz do repositório, com o ambiente do TCC ativo; também funciona como python sistema\\iniciar.py)

O que ele faz, na ordem, dizendo no terminal cada passo:
  1. confere as bibliotecas (pip install -r requirements.txt) e as chaves: na primeira vez, cria a chave da API
     e os dois .env (o mesmo que python -m sistema.acesso);
  2. ao vivo, confere o Ollama: se ele não responde, tenta abri-lo (ollama serve); se falta um dos dois modelos,
     pergunta se pode baixá-lo (ollama pull);
  3. sobe a API (python -m sistema.api) e espera ela responder em /saude;
  4. sobe o chat (sistema/chat/iniciar_chat.py: na primeira vez, instala o Open WebUI, alguns minutos) e espera;
  5. abre o navegador no chat (http://127.0.0.1:3000) e no painel (http://127.0.0.1:8000/admin), este já dentro,
     por um link de uso único (vale uma vez, por 10 minutos; depois, o painel pede a conta de administrador do chat);
  6. fica de pé, mostrando o que a API escreve ([api] na frente) e os avisos do chat ([chat]), até o Ctrl+C, que
     fecha tudo o que ele abriu. O registro completo do chat fica em sistema/dados/chat.log.
"""
import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

if __package__ in (None, ""):                    # rodado como arquivo (python sistema\iniciar.py)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sistema.configuracao import PASTA, RAIZ, carregar, ler_env  # noqa: E402

URL_CHAT = "http://127.0.0.1:3000"
AMBIENTE = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
LOGS = PASTA / "dados"                           # fora do Git, como o registro das consultas


def passo(texto: str) -> None:
    print(f"\n» {texto}", flush=True)


def responde(url: str, tempo: float = 2) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=tempo) as r:
            return 200 <= r.status < 300
    except OSError:
        return False


def porta_ocupada(porta: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def conferir_bibliotecas() -> None:
    faltam = []
    for nome in ("numpy", "fastapi", "uvicorn", "bcrypt"):
        try:
            __import__(nome)
        except ImportError:
            faltam.append(nome)
    if faltam:
        raise SystemExit(f"faltam bibliotecas ({', '.join(faltam)}). Com o ambiente do TCC ativo, na raiz do "
                         "repositório: pip install -r requirements.txt (COMO_EXECUTAR.md, passo 2)")


def conferir_chaves() -> None:
    api, chat = ler_env(PASTA / ".env"), ler_env(PASTA / "chat" / ".env")
    tem_hash = api.get("LASTREA_CHAVE_API_SHA256") or api.get("PLATAFORMA_CHAVE_API_SHA256")
    if tem_hash and chat.get("OPENAI_API_KEY"):
        print("  as chaves já existem (sistema/.env e sistema/chat/.env)")
        return
    from sistema.acesso.__main__ import main as gerar_chave
    print("  primeira vez: criando a chave da API e os dois .env")
    gerar_chave()


class Processo:
    """Um programa filho (a API, o chat ou o Ollama), com a saída lida numa thread e mostrada com um prefixo."""

    def __init__(self, nome: str, comando: list[str], ambiente: dict, mostrar=lambda linha: True,
                 arquivo: Path | None = None, cwd: Path = RAIZ):
        self.nome = nome
        self.ultimas: list[str] = []
        self.arquivo = arquivo.open("a", encoding="utf-8") if arquivo else None
        self.p = subprocess.Popen(comando, cwd=cwd, env=ambiente, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding="utf-8", errors="replace", bufsize=1)
        self.mostrar = mostrar
        threading.Thread(target=self._ler, daemon=True).start()

    def _ler(self) -> None:
        for linha in self.p.stdout:
            linha = linha.rstrip()
            self.ultimas = (self.ultimas + [linha])[-25:]
            if self.arquivo:
                self.arquivo.write(linha + "\n")
                self.arquivo.flush()
            if self.mostrar(linha):
                print(f"[{self.nome}] {linha}", flush=True)

    def vivo(self) -> bool:
        return self.p.poll() is None

    def parar(self, espera: float = 0) -> None:
        """Fecha o programa. Depois de um Ctrl+C, ele recebeu o mesmo Ctrl+C e costuma sair sozinho: `espera`
        dá esse tempo antes de forçar (terminate; kill se nem assim)."""
        try:
            self.p.wait(espera)
        except subprocess.TimeoutExpired:
            self.p.terminate()
            try:
                self.p.wait(10)
            except subprocess.TimeoutExpired:
                self.p.kill()
        if self.arquivo:
            self.arquivo.close()


def esperar(nome: str, url: str, processo: Processo | None, limite: float, aviso: str = "") -> None:
    """Espera a url responder; se o processo morrer antes, mostra o fim da saída dele e para."""
    inicio, proximo_aviso = time.time(), 15
    while not responde(url):
        if processo and not processo.vivo():
            print("\n".join(f"  {linha}" for linha in processo.ultimas[-15:]))
            raise SystemExit(f"{nome} parou antes de responder (as últimas linhas estão acima)")
        decorrido = time.time() - inicio
        if decorrido > limite:
            raise SystemExit(f"{nome} não respondeu em {url} depois de {limite:.0f} s")
        if decorrido > proximo_aviso:
            print(f"  ainda subindo ({decorrido:.0f} s){aviso}", flush=True)
            proximo_aviso += 15
        time.sleep(1)


def conferir_ollama(cfg, processos: list) -> None:
    from sistema.modelos import ollama
    situacao = ollama.situacao(cfg)
    if not situacao["ollama"]:
        if not shutil.which("ollama"):
            raise SystemExit(f"o Ollama não respondeu em {cfg.ollama} e o comando ollama não está instalado: "
                             "instale-o (https://ollama.com) ou use --reproducao, que não precisa dele")
        print("  o Ollama não respondeu: abrindo (ollama serve) ...")
        processos.append(Processo("ollama", ["ollama", "serve"], AMBIENTE, mostrar=lambda linha: False,
                                  arquivo=LOGS / "ollama.log"))
        esperar("o Ollama", f"{cfg.ollama}/api/tags", processos[-1], 60)
        situacao = ollama.situacao(cfg)
    for papel, nome in (("modelo", cfg.modelo), ("embed", cfg.embed)):
        if not situacao.get(papel):
            if input(f"  falta o modelo {nome} no Ollama. Baixar agora (ollama pull {nome})? [s/n] ").strip().lower() != "s":
                raise SystemExit(f"sem o {nome}, a Lastrea não responde ao vivo: rode ollama pull {nome} ou use --reproducao")
            subprocess.run(["ollama", "pull", nome], check=True)
    print(f"  Ollama no ar, com {cfg.modelo} e {cfg.embed}")


def mostrar_do_chat(linha: str) -> bool:
    """Do chat, só o que importa no terminal: os erros, os avisos e a linha de quando ele fica pronto."""
    return any(marca in linha for marca in ("ERROR", "WARNING", "Uvicorn running", "Traceback"))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="Sobe a API, o chat e o painel da Lastrea.")
    p.add_argument("--reproducao", action="store_true", help="sem Ollama: as respostas gravadas pelo experimento")
    p.add_argument("--sem-chat", action="store_true", help="só a API e o painel do administrador")
    p.add_argument("--sem-navegador", action="store_true", help="não abre o navegador")
    a = p.parse_args()
    LOGS.mkdir(parents=True, exist_ok=True)
    processos: list[Processo] = []
    espera = 0
    try:
        passo("1. bibliotecas e chaves")
        conferir_bibliotecas()
        conferir_chaves()
        cfg = carregar()
        url_api = f"http://127.0.0.1:{cfg.porta}"
        for porta, quem in ((cfg.porta, "a API"), *(() if a.sem_chat else ((3000, "o chat"),))):
            if porta_ocupada(porta):
                raise SystemExit(f"a porta {porta}, de {quem}, já está ocupada: a Lastrea já está aberta em outro "
                                 "terminal? Feche-o (Ctrl+C lá) e rode de novo.")

        passo("2. o modelo")
        if a.reproducao:
            print("  modo reprodução: sem Ollama, com as respostas gravadas pelo experimento (as 106 do gabarito)")
        else:
            conferir_ollama(cfg, processos)

        passo(f"3. a API em {url_api}")
        # o link de uso único do painel: o navegador entra sem digitar a senha, uma vez só, nos próximos 10 minutos
        link = secrets.token_urlsafe(24)
        processos.append(Processo("api", [sys.executable, "-m", "sistema.api", *(["--reproducao"] if a.reproducao else [])],
                                  {**AMBIENTE, "LASTREA_PAINEL_LINK": link}, arquivo=LOGS / "api.log"))
        esperar("a API", f"{url_api}/saude", processos[-1], 180, " (carregando o índice)")
        saude = json.loads(urllib.request.urlopen(f"{url_api}/saude", timeout=5).read())
        print(f"  API no ar: {saude['unidades']} unidades publicadas, modo {saude['modo']}")

        if not a.sem_chat:
            passo(f"4. o chat em {URL_CHAT}")
            from sistema.chat import iniciar_chat
            iniciar_chat.garantir_chave()
            executavel = iniciar_chat.preparar()
            iniciar_chat.caminhos()["dados"].mkdir(parents=True, exist_ok=True)
            processos.append(Processo("chat", iniciar_chat.comando(executavel), iniciar_chat.ambiente(),
                                      mostrar=mostrar_do_chat, arquivo=LOGS / "chat.log"))
            esperar("o chat", f"{URL_CHAT}/health", processos[-1], 900,
                    " (na primeira vez, o Open WebUI prepara o banco: um ou dois minutos)")
            print("  chat no ar")

        passo("5. pronto")
        print(f"  Painel do administrador: {url_api}/admin   (abre já dentro; depois, entre com a conta de administrador do chat)")
        if not a.sem_chat:
            print(f"  Chat do usuário comum:   {URL_CHAT}   (a primeira conta criada vira a do administrador)")
        print("  Esqueceu a senha do chat? Em outro terminal: python -m sistema.acesso.senha\n"
              "  Para parar tudo: Ctrl+C neste terminal.")
        if not a.sem_navegador:
            if not a.sem_chat:
                webbrowser.open_new_tab(URL_CHAT)
            webbrowser.open_new_tab(f"{url_api}/admin#entrada={link}")
        while all(proc.vivo() for proc in processos):
            time.sleep(1)
        parado = next(proc for proc in processos if not proc.vivo())
        print("\n".join(f"  {linha}" for linha in parado.ultimas[-15:]))
        raise SystemExit(f"{parado.nome} parou sozinho (as últimas linhas estão acima); fechando o resto")
    except KeyboardInterrupt:
        print("\nCtrl+C: fechando tudo ...")
        espera = 5                               # os filhos receberam o mesmo Ctrl+C: tempo para saírem sozinhos
    finally:
        fim = time.time() + espera               # a espera vale para todos juntos, não para cada um
        for proc in reversed(processos):
            proc.parar(max(0.0, fim - time.time()))


if __name__ == "__main__":
    main()
