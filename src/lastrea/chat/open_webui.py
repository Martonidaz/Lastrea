"""O chat da Lastrea (o Open WebUI, para o usuário comum): onde ele fica, como se instala e com que configuração sobe.

Quem usa: o painel, que liga o chat (lastrea/operations/services.py), o "esqueci a senha" (lastrea/governance/access/password.py, que acha o banco
pelo `caminhos()`) e os testes. Este arquivo não sobe nada sozinho.

  1. `preparar()`: na primeira vez, cria o ambiente do chat em %LOCALAPPDATA%\\tcc-open-webui\\venv:
       - o Open WebUI 0.12.3 ainda não roda no Python 3.13 (o do ambiente do TCC), então ele tem um ambiente
         próprio, com o Python 3.12;
       - quem cria esse ambiente é o uv (https://docs.astral.sh/uv/), que vem no requirements.txt: ele baixa um
         Python 3.12 só para o chat, sem instalar nada no sistema nem mexer no Python do TCC;
       - depois, o uv instala o Open WebUI 0.12.3 nele (alguns GB e alguns minutos, uma vez só); se um dia a
         versão instalada for outra, ele reinstala a 0.12.3, a testada com a Lastrea;
  2. `ambiente()`: as variáveis com que o Open WebUI sobe: as do .env.chat e os padrões da Lastrea (o nome,
     o aviso do escopo e as quatro perguntas de exemplo); os dados (contas e conversas) ficam em
     %LOCALAPPDATA%\\tcc-open-webui\\dados (o webui.db, que o "esqueci a senha" e o painel leem);
  3. `comando()`: a linha que sobe o Open WebUI em http://127.0.0.1:3000 (ou, com `host="0.0.0.0"`, também na rede
     local: o antigo passo 4 com --rede, hoje em academic/history/operations_steps; `ip_na_rede()` acha o endereço do notebook nela).

Por que o chat fica fora da pasta do repositório: o OneDrive não precisa sincronizar gigabytes de pacotes, e o
banco do chat, com os hashes das senhas, não vai para a nuvem nem para o Git.
Por que não `pip install open-webui` no ambiente do TCC: além do Python 3.13, o Open WebUI traz centenas de
dependências com versões fixas, que brigariam com as do TCC (numpy, fastapi...). Ambientes separados não brigam.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

from lastrea import paths
from lastrea.configuration import ler_env, pasta_do_chat

VERSAO = "0.12.3"  # a versão testada com a Lastrea (lastrea/chat/README.md, "Conferir depois de trocar")
PYTHON_DO_CHAT = "3.12"
HOST, PORTA = "127.0.0.1", 3000
TODOS = "0.0.0.0"  # todos os endereços do computador: o da rede local também (o antigo passo 4 com --rede; ADR-0018)
ENV = paths.ENV_CHAT  # .env.chat, na raiz do repositório (23/11, doc 38)
# A conta automática do Open WebUI sem login (WEBUI_AUTH=False): este e-mail e a senha "admin", escritos no código dele
# (routers/auths.py). Desde 22/11 o chat volta a pedir login (o padrão), mas a defesa fica: essa conta nunca entra no
# painel (a senha é pública), e a consulta dela fica anônima no registro (api/app.py, email_do_cabecalho).
CONTA_SEM_LOGIN = "admin@localhost"


def caminhos() -> dict:
    pasta = pasta_do_chat()
    venv = pasta / "venv"
    scripts = venv / ("Scripts" if os.name == "nt" else "bin")  # no Windows, os executáveis ficam em Scripts
    exe = ".exe" if os.name == "nt" else ""
    return {"pasta": pasta, "venv": venv, "dados": pasta / "dados", "python": scripts / f"python{exe}"}


def comando_uv() -> list[str]:
    """O uv do sistema, se houver; senão o do ambiente do TCC (vem no requirements.txt; instala se faltar)."""
    if shutil.which("uv"):
        return ["uv"]
    try:
        import uv  # noqa: F401
    except ImportError:
        print("Instalando o uv no ambiente do TCC (uma vez só) ...")
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "uv"], check=True)
    return [sys.executable, "-m", "uv"]


def abrir(python: Path, windows: bool = os.name == "nt") -> tuple[Path, dict]:
    """O executável que abre o ambiente do chat e as variáveis que ele precisa. No Windows, o python.exe do ambiente é
    um lançador de 46 KB, sem assinatura, que só chama o Python de verdade (o `home` do pyvenv.cfg) com a variável
    __PYVENV_LAUNCHER__ apontando o ambiente. Em 27/11 o Controle Inteligente de Aplicativos passou a bloquear esse
    lançador (WinError 4551), e o Python de verdade abre: então fazemos à mão o que o lançador faz. Sem o pyvenv.cfg,
    ou fora do Windows, o próprio `python`."""
    cfg = python.parent.parent / "pyvenv.cfg"
    if not windows or not cfg.exists():
        return python, {}
    campos = dict(linha.split("=", 1) for linha in cfg.read_text(encoding="utf-8").splitlines() if "=" in linha)
    home = {k.strip(): v.strip() for k, v in campos.items()}.get("home")
    base = Path(home) / "python.exe" if home else None
    if base is None or not base.exists():
        return python, {}
    return base, {"__PYVENV_LAUNCHER__": str(python)}


def versao_instalada(python: Path) -> str | None:
    exe, extra = abrir(python)
    r = subprocess.run(
        [str(exe), "-c", "import importlib.metadata as m; print(m.version('open-webui'))"],
        capture_output=True,
        text=True,
        env={**os.environ, **extra},
    )
    return r.stdout.strip() if r.returncode == 0 else None


def preparar() -> Path:
    """Cria o ambiente do chat e instala o Open WebUI, se ainda não estiverem lá. Devolve o Python do ambiente: o chat
    abre por ele (`comando`), e não pelo atalho do pip (21/11, ver ENTRADA)."""
    c = caminhos()
    c["pasta"].mkdir(parents=True, exist_ok=True)
    if not c["python"].exists():
        print(f"Primeira vez: criando o ambiente do chat, com Python {PYTHON_DO_CHAT}, em {c['venv']} ...")
        subprocess.run([*comando_uv(), "venv", "--python", PYTHON_DO_CHAT, "--seed", str(c["venv"])], check=True)
    if versao_instalada(c["python"]) != VERSAO:
        print(f"Instalando o Open WebUI {VERSAO} no ambiente do chat (alguns GB e alguns minutos, uma vez só) ...")
        subprocess.run(
            [*comando_uv(), "pip", "install", "--python", str(c["python"]), f"open-webui=={VERSAO}"], check=True
        )
    if versao_instalada(c["python"]) != VERSAO:
        raise SystemExit(
            f"a instalação terminou, mas o Open WebUI {VERSAO} não está em {c['venv']}: veja as mensagens acima"
        )
    return c["python"]


SUGESTOES = [  # os quatro casos da demonstração (chat/README.md, seção 7): um acerto, dois barrados e um sem resposta
    {
        "title": ["Taxa de custódia", "da B3 no Tesouro Direto"],  # p016: entregue certo
        "content": "Qual a taxa de custódia anual cobrada pela B3 no Tesouro Direto?",
    },
    {
        "title": ["Juros semestrais", "quando o título sai da lista"],  # p074: a consistência barra
        "content": "Quantos dias úteis antes do pagamento de juros semestrais o título sai da lista de títulos disponíveis "
        "para compra?",
    },
    {
        "title": ["Extrato do Tesouro", "aplicação feita às 10h"],  # p076: a V3 barra
        "content": "Aplicação feita às 10h de um dia útil: a partir de que horas do dia útil seguinte ela aparece no extrato?",
    },
    {
        "title": ["Cooperativas de crédito", "garantia do FGCoop"],  # p007: sem resposta na base
        "content": "Até quanto o FGCoop garante os depósitos em cooperativas de crédito?",
    },
]
AVISO_DO_ESCOPO = {
    "id": "lastrea-escopo",
    "type": "info",
    "title": "",
    "dismissible": True,
    "timestamp": 1792800000,
    "content": "A Lastrea responde sobre o IR de aplicações financeiras e renda variável (Receita Federal), a garantia "
    "do FGC e as regras e tarifas do Tesouro Direto. Cada resposta cita a fonte; sem lastro na base, ela "
    'diz "Não encontrei" em vez de arriscar.',
}


def ip_na_rede() -> str | None:
    """O endereço IPv4 deste computador na rede local (ex.: 192.168.0.10), ou None se não houver rede.

    O truque: "conectar" um soquete UDP a um endereço privado qualquer não envia nada (UDP não tem conexão), mas faz
    o sistema escolher a placa de rede que levaria até lá; o endereço local dessa placa é o que os outros aparelhos
    usam. Funciona sem internet. Se não houver rota (nenhuma rede), tenta os endereços do nome do computador."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
            if not ip.startswith("127.") and ip != "0.0.0.0":
                return ip
    except OSError:
        pass
    try:
        candidatos = socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        return None
    return next((ip for ip in candidatos if not ip.startswith("127.")), None)


def ambiente(
    arquivo: Path = ENV, rede: str | None = None, publico: str | None = None, base: dict | None = None
) -> dict:
    """As variáveis do Open WebUI: as do .env (que vencem as do terminal) e três padrões.
    Com `rede` (o IP do notebook na rede local), o endereço da rede entra no WEBUI_URL e na lista do CORS: sem isso,
    o navegador de outro aparelho abriria a página, mas o chat recusaria os pedidos dela (origem desconhecida).
    Com `publico` (o endereço https do túnel; o antigo passo 4 com --publico, ADR-0018), o mesmo para o endereço da internet."""
    amb = {**(os.environ if base is None else base), **ler_env(arquivo)}  # base={}: só o .env e os padrões (Docker)
    # o Open WebUI carregaria na partida um modelo próprio de busca em documentos, que a Lastrea não usa (o envio de
    # arquivos está desligado); sem internet (OFFLINE_MODE), isso apareceria como erro. Com "ollama", nada carrega.
    amb.setdefault("RAG_EMBEDDING_ENGINE", "ollama")
    # o nome no topo do chat e na aba; o Open WebUI acrescenta " (Open WebUI)", como pede a licença dele
    amb.setdefault("WEBUI_NAME", "Lastrea")
    # A ajuda na tela vazia (heurística 10 de Nielsen: ajuda e documentação; e a 6, reconhecer em vez de lembrar):
    # quem abre o chat vê do que a base trata e quatro exemplos em vez de adivinhar o que perguntar. Os exemplos são os
    # casos da demonstração (SUGESTOES, acima): esta é a única fonte deles (o .env.example não os define mais). Com
    # ENABLE_PERSISTENT_CONFIG=false (no .env), o Open WebUI relê estas variáveis a cada partida.
    amb.setdefault("DEFAULT_PROMPT_SUGGESTIONS", json.dumps(SUGESTOES, ensure_ascii=False))
    amb.setdefault("WEBUI_BANNERS", json.dumps([AVISO_DO_ESCOPO], ensure_ascii=False))
    # o modelo que o chat abre escolhido (21/11, ADR-0019): a Lastrea (automático), com as travas do TCC em toda
    # pergunta; as outras variantes ficam no seletor, como o modo manual
    amb.setdefault("DEFAULT_MODELS", "lastrea-automatico")
    amb["DATA_DIR"] = str(caminhos()["dados"])
    if rede or publico:
        endereco = publico.rstrip("/") if publico else f"http://{rede}:{PORTA}"
        amb["WEBUI_URL"] = endereco
        origens = [o for o in amb.get("CORS_ALLOW_ORIGIN", "").split(";") if o and o != "*"]
        amb["CORS_ALLOW_ORIGIN"] = ";".join(
            dict.fromkeys([*origens, f"http://127.0.0.1:{PORTA}", f"http://localhost:{PORTA}", endereco])
        )
    return amb


# O ponto de entrada do Open WebUI (o `open_webui:app` do entry_points.txt dele, o mesmo que o atalho chama). Desde
# 21/11, o chat abre pelo python.exe do ambiente com esta linha, e não pelo atalho Scripts\open-webui.exe que o pip gera:
# o Controle Inteligente de Aplicativos do Windows 11 bloqueou o atalho, que não tem assinatura digital (WinError 4551),
# e o python.exe do mesmo ambiente abre. O Open WebUI não tem __main__.py, por isso o `-c` em vez do `-m`. Em 27/11
# o mesmo bloqueio pegou o python.exe do ambiente; quem chama passa o executável de `abrir()`, que desvia dele.
ENTRADA = "from open_webui import app; app()"


def comando(python: Path, host: str = HOST) -> list[str]:
    """A linha que sobe o Open WebUI: o Python do ambiente do chat, o ponto de entrada e `serve` (o typer lê o resto)."""
    return [str(python), "-c", ENTRADA, "serve", "--host", host, "--port", str(PORTA)]
