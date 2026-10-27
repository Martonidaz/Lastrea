"""Sobe o chat da Lastrea (o Open WebUI, para o usuário comum) neste computador, sem Docker.

    python -m sistema.iniciar               o jeito de todo dia: sobe a API, este chat e o painel juntos
    python -m sistema.chat.iniciar_chat     só o chat (a API tem de estar no ar em outro terminal: python -m sistema.api)

O que este arquivo faz, na ordem:
  1. confere o sistema/chat/.env, com a chave da API; se faltar, cria (o mesmo que python -m sistema.acesso);
  2. na primeira vez, prepara o ambiente do chat em %LOCALAPPDATA%\\tcc-open-webui\\venv:
       - o Open WebUI 0.12.3 ainda não roda no Python 3.13 (o do ambiente do TCC), então ele tem um ambiente
         próprio, com o Python 3.12;
       - quem cria esse ambiente é o uv (https://docs.astral.sh/uv/), que vem no requirements.txt: ele baixa um
         Python 3.12 só para o chat, sem instalar nada no sistema nem mexer no Python do TCC;
       - depois, o uv instala o Open WebUI 0.12.3 nele (alguns GB e alguns minutos, uma vez só); se um dia a
         versão instalada for outra, ele reinstala a 0.12.3, a testada com a Lastrea;
  3. lê o .env e sobe o Open WebUI em http://127.0.0.1:3000, com os dados (contas e conversas) em
     %LOCALAPPDATA%\\tcc-open-webui\\dados (o webui.db, que o "esqueci a senha" e o painel leem).

Por que o chat fica fora da pasta do repositório: o OneDrive não precisa sincronizar gigabytes de pacotes, e o
banco do chat, com os hashes das senhas, não vai para a nuvem nem para o Git.
Por que não `pip install open-webui` no ambiente do TCC: além do Python 3.13, o Open WebUI traz centenas de
dependências com versões fixas, que brigariam com as do TCC (numpy, fastapi...). Ambientes separados não brigam.
Para parar: Ctrl+C.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

if __package__ in (None, ""):                    # rodado como arquivo (python sistema\chat\iniciar_chat.py)
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sistema.configuracao import PASTA, ler_env, pasta_do_chat  # noqa: E402

VERSAO = "0.12.3"            # a versão testada com a Lastrea (sistema/chat/LEIA-ME.md, "Conferir depois de trocar")
PYTHON_DO_CHAT = "3.12"
HOST, PORTA = "127.0.0.1", 3000
ENV = PASTA / "chat" / ".env"


def caminhos() -> dict:
    pasta = pasta_do_chat()
    venv = pasta / "venv"
    scripts = venv / ("Scripts" if os.name == "nt" else "bin")           # no Windows, os executáveis ficam em Scripts
    exe = ".exe" if os.name == "nt" else ""
    return {"pasta": pasta, "venv": venv, "dados": pasta / "dados", "python": scripts / f"python{exe}",
            "open_webui": scripts / f"open-webui{exe}"}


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
    """Cria o ambiente do chat e instala o Open WebUI, se ainda não estiverem lá. Devolve o executável."""
    c = caminhos()
    c["pasta"].mkdir(parents=True, exist_ok=True)
    if not c["python"].exists():
        print(f"Primeira vez: criando o ambiente do chat, com Python {PYTHON_DO_CHAT}, em {c['venv']} ...")
        subprocess.run([*comando_uv(), "venv", "--python", PYTHON_DO_CHAT, "--seed", str(c["venv"])], check=True)
    if not c["open_webui"].exists() or versao_instalada(c["python"]) != VERSAO:
        print(f"Instalando o Open WebUI {VERSAO} no ambiente do chat (alguns GB e alguns minutos, uma vez só) ...")
        subprocess.run([*comando_uv(), "pip", "install", "--python", str(c["python"]), f"open-webui=={VERSAO}"],
                       check=True)
    if not c["open_webui"].exists():
        raise SystemExit(f"a instalação terminou, mas {c['open_webui']} não existe: veja as mensagens acima")
    return c["open_webui"]


def garantir_chave() -> None:
    """Sem a chave no .env do chat, o Open WebUI não teria como falar com a API: cria a chave e os dois .env."""
    if not ler_env(ENV).get("OPENAI_API_KEY"):
        from sistema.acesso.__main__ import main as gerar_chave
        print("Falta a chave da API em sistema/chat/.env: criando agora (o mesmo que python -m sistema.acesso) ...")
        gerar_chave()


SUGESTOES = [   # os quatro casos da demonstração (chat/LEIA-ME.md, seção 7): um acerto, dois barrados e um sem resposta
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


def ambiente(arquivo: Path = ENV) -> dict:
    """As variáveis do Open WebUI: as do .env (que vencem as do terminal) e três padrões."""
    amb = {**os.environ, **ler_env(arquivo)}
    # o Open WebUI carregaria na partida um modelo próprio de busca em documentos, que a Lastrea não usa (o envio de
    # arquivos está desligado); sem internet (OFFLINE_MODE), isso apareceria como erro. Com "ollama", nada carrega.
    amb.setdefault("RAG_EMBEDDING_ENGINE", "ollama")
    # o nome no topo do chat e na aba; o Open WebUI acrescenta " (Open WebUI)", como pede a licença dele
    amb.setdefault("WEBUI_NAME", "Lastrea")
    # A ajuda na tela vazia (heurística 10 de Nielsen: ajuda e documentação; e a 6, reconhecer em vez de lembrar):
    # quem abre o chat vê do que a base trata e quatro exemplos em vez de adivinhar o que perguntar. Os exemplos são os
    # casos da demonstração (SUGESTOES, acima): esta é a única fonte deles (o .env.exemplo não os define mais). Com
    # ENABLE_PERSISTENT_CONFIG=false (no .env), o Open WebUI relê estas variáveis a cada partida.
    amb.setdefault("DEFAULT_PROMPT_SUGGESTIONS", json.dumps(SUGESTOES, ensure_ascii=False))
    amb.setdefault("WEBUI_BANNERS", json.dumps([AVISO_DO_ESCOPO], ensure_ascii=False))
    amb["DATA_DIR"] = str(caminhos()["dados"])
    return amb


def comando(executavel: Path) -> list[str]:
    return [str(executavel), "serve", "--host", HOST, "--port", str(PORTA)]


def main() -> None:
    garantir_chave()
    executavel = preparar()
    caminhos()["dados"].mkdir(parents=True, exist_ok=True)
    print(f"Open WebUI em http://{HOST}:{PORTA}: abra quando aparecer 'Uvicorn running' (Ctrl+C para parar).\n"
          "A primeira conta criada vira a do administrador. O chat conversa com a API em http://127.0.0.1:8000: "
          "ela tem de estar no ar (python -m sistema.api em outro terminal, ou use python -m sistema.iniciar).")
    try:
        subprocess.run(comando(executavel), env=ambiente())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
