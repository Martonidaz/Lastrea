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
  2. `ambiente()`: as variáveis com que o Open WebUI sobe: as do lastrea/chat/.env e os padrões da Lastrea (o nome,
     o aviso do escopo e as quatro perguntas de exemplo); os dados (contas e conversas) ficam em
     %LOCALAPPDATA%\\tcc-open-webui\\dados (o webui.db, que o "esqueci a senha" e o painel leem);
  3. `comando()`: a linha que sobe o Open WebUI em http://127.0.0.1:3000 (ou, com `host="0.0.0.0"`, também na rede
     local: o antigo passo 4 com --rede, hoje em academic/history/operations_steps; `ip_na_rede()` acha o endereço do notebook nela).

Por que o chat fica fora da pasta do repositório: o OneDrive não precisa sincronizar gigabytes de pacotes, e o
banco do chat, com os hashes das senhas, não vai para a nuvem nem para o Git.
Por que não `pip install open-webui` no ambiente do TCC: além do Python 3.13, o Open WebUI traz centenas de
dependências com versões fixas, que brigariam com as do TCC (numpy, fastapi...). Ambientes separados não brigam.
"""
import contextlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from lastrea.configuration import PASTA, ler_env, pasta_do_chat

VERSAO = "0.12.3"            # a versão testada com a Lastrea (lastrea/chat/README.md, "Conferir depois de trocar")
PYTHON_DO_CHAT = "3.12"
HOST, PORTA = "127.0.0.1", 3000
TODOS = "0.0.0.0"           # todos os endereços do computador: o da rede local também (o antigo passo 4 com --rede; ADR-0018)
ENV = PASTA / "chat" / ".env"
# O chat sem login (21/11, decisão do Daniel): com WEBUI_AUTH=False, o Open WebUI entra sozinho com uma conta automática,
# a deste e-mail e da senha "admin", escritas no código dele (routers/auths.py). Ela nunca entra no painel (a senha é
# pública), e a consulta de quem usa o chat assim fica anônima no registro (api/app.py, email_do_cabecalho).
CONTA_SEM_LOGIN = "admin@localhost"


def caminhos() -> dict:
    pasta = pasta_do_chat()
    venv = pasta / "venv"
    scripts = venv / ("Scripts" if os.name == "nt" else "bin")           # no Windows, os executáveis ficam em Scripts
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


def versao_instalada(python: Path) -> str | None:
    r = subprocess.run([str(python), "-c", "import importlib.metadata as m; print(m.version('open-webui'))"],
                       capture_output=True, text=True)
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
        subprocess.run([*comando_uv(), "pip", "install", "--python", str(c["python"]), f"open-webui=={VERSAO}"],
                       check=True)
    if versao_instalada(c["python"]) != VERSAO:
        raise SystemExit(f"a instalação terminou, mas o Open WebUI {VERSAO} não está em {c['venv']}: veja as mensagens acima")
    copia = arquivar_contas(c["dados"], sem_login=ambiente().get("WEBUI_AUTH", "").lower() != "true")
    if copia:
        print(f"O chat agora é sem login: as contas e conversas de antes foram guardadas em {copia}, e o chat começa do zero.")
    return c["python"]


def arquivar_contas(dados: Path, sem_login: bool = True) -> Path | None:
    """Guarda numa cópia a pasta de dados do chat que ainda tem contas de verdade, e devolve onde ficou (ou None).

    O Open WebUI recusa o modo sem login se o banco já tem contas ("You can't turn off authentication because there are
    existing users"). Então, na primeira partida sem login, a pasta `dados` inteira (o webui.db com as contas, as
    senhas em hash e as conversas) é renomeada para `dados-com-login-AAAAMMDD-HHMMSS`, ao lado; nada é apagado, e
    para voltar basta renomear de volta e pôr WEBUI_AUTH=true no .env. Sem o banco, ou só com a conta automática, ou
    com o login ligado, não faz nada."""
    banco = dados / "webui.db"
    if not sem_login or not banco.exists():
        return None
    with contextlib.closing(sqlite3.connect(f"file:{banco}?mode=ro", uri=True)) as con:
        emails = {e for (e,) in con.execute('SELECT email FROM "user"')}
    if emails <= {CONTA_SEM_LOGIN}:
        return None
    copia = dados.with_name(f"dados-com-login-{datetime.now():%Y%m%d-%H%M%S}")
    try:
        dados.rename(copia)
    except OSError as erro:                       # no Windows, o banco aberto pelo chat não deixa renomear
        raise SystemExit(f"não consegui guardar as contas do chat em {copia} ({erro}): feche o chat e tente de novo")
    return copia


SUGESTOES = [   # os quatro casos da demonstração (chat/README.md, seção 7): um acerto, dois barrados e um sem resposta
    {"title": ["Taxa de custódia", "da B3 no Tesouro Direto"],                                  # p016: entregue certo
     "content": "Qual a taxa de custódia anual cobrada pela B3 no Tesouro Direto?"},
    {"title": ["Juros semestrais", "quando o título sai da lista"],                           # p074: a consistência barra
     "content": "Quantos dias úteis antes do pagamento de juros semestrais o título sai da lista de títulos disponíveis "
                "para compra?"},
    {"title": ["Extrato do Tesouro", "aplicação feita às 10h"],                                 # p076: a V3 barra
     "content": "Aplicação feita às 10h de um dia útil: a partir de que horas do dia útil seguinte ela aparece no extrato?"},
    {"title": ["Cooperativas de crédito", "garantia do FGCoop"],                                # p007: sem resposta na base
     "content": "Até quanto o FGCoop garante os depósitos em cooperativas de crédito?"},
]
AVISO_DO_ESCOPO = {
    "id": "lastrea-escopo", "type": "info", "title": "", "dismissible": True, "timestamp": 1792800000,
    "content": "A Lastrea responde sobre o IR de aplicações financeiras e renda variável (Receita Federal), a garantia "
               "do FGC e as regras e tarifas do Tesouro Direto. Cada resposta cita a fonte; sem lastro na base, ela "
               "diz \"Não encontrei\" em vez de arriscar.",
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


def ambiente(arquivo: Path = ENV, rede: str | None = None, publico: str | None = None) -> dict:
    """As variáveis do Open WebUI: as do .env (que vencem as do terminal) e três padrões.
    Com `rede` (o IP do notebook na rede local), o endereço da rede entra no WEBUI_URL e na lista do CORS: sem isso,
    o navegador de outro aparelho abriria a página, mas o chat recusaria os pedidos dela (origem desconhecida).
    Com `publico` (o endereço https do túnel; o antigo passo 4 com --publico, ADR-0018), o mesmo para o endereço da internet."""
    amb = {**os.environ, **ler_env(arquivo)}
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
    # o chat sem login (21/11, decisão do Daniel): abre direto na conversa; o painel entra pelo link do start.py ou pela
    # chave da API. Para ter contas de novo: WEBUI_AUTH=true no .env (que vence este padrão)
    amb.setdefault("WEBUI_AUTH", "False")
    amb["DATA_DIR"] = str(caminhos()["dados"])
    if rede or publico:
        endereco = publico.rstrip("/") if publico else f"http://{rede}:{PORTA}"
        amb["WEBUI_URL"] = endereco
        origens = [o for o in amb.get("CORS_ALLOW_ORIGIN", "").split(";") if o and o != "*"]
        amb["CORS_ALLOW_ORIGIN"] = ";".join(dict.fromkeys(
            [*origens, f"http://127.0.0.1:{PORTA}", f"http://localhost:{PORTA}", endereco]))
    return amb


# O ponto de entrada do Open WebUI (o `open_webui:app` do entry_points.txt dele, o mesmo que o atalho chama). Desde
# 21/11, o chat abre pelo python.exe do ambiente com esta linha, e não pelo atalho Scripts\open-webui.exe que o pip gera:
# o Controle Inteligente de Aplicativos do Windows 11 bloqueou o atalho, que não tem assinatura digital (WinError 4551),
# e o python.exe do mesmo ambiente abre. O Open WebUI não tem __main__.py, por isso o `-c` em vez do `-m`.
ENTRADA = "from open_webui import app; app()"


def comando(python: Path, host: str = HOST) -> list[str]:
    """A linha que sobe o Open WebUI: o Python do ambiente do chat, o ponto de entrada e `serve` (o typer lê o resto)."""
    return [str(python), "-c", ENTRADA, "serve", "--host", host, "--port", str(PORTA)]
