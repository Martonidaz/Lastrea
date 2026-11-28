"""Os serviços que o painel liga e desliga (academic/docs/adr/0018): o Ollama, o chat e o modo da API.

A API é subida pelo `start.py` com `--servicos`; só então ela cria um `Servicos` e a rota
POST /admin/servicos/{nome}/{acao} existe. A lista de ações é fechada (ACOES): ninguém de fora passa um comando, um
caminho ou um argumento; os programas estão escritos aqui.

  ollama/ligar        abre o `ollama serve`, sem janela, e espera ele responder (até 3 min: ao subir, ele testa as GPUs)
  ollama/desligar     fecha o Ollama, SÓ se foi o painel que o abriu
  chat/ligar          abre o Open WebUI (na 1ª vez, instala; alguns minutos) e espera o /health
  chat/desligar       fecha o chat, SÓ se foi o painel que o abriu
  modo/execucao       passa a API para o modelo de verdade; exige o Ollama no ar com os dois modelos
  modo/demonstracao   volta para as respostas gravadas pelo experimento (não precisa do Ollama)
  internet/ligar      deixa a Lastrea (automático) buscar na internet (DuckDuckGo) quando a pessoa pede; as 6 variantes do
  internet/desligar   TCC nunca buscam. Começa desligada a cada partida da API (21/11)

Ligar volta na hora ("ligando"): o painel pergunta de novo (GET /admin/componentes) até ver "no ar". Trocar o modo
espera a consulta em andamento terminar: a troca pega a mesma trava das consultas.
"""

import os
import shutil
import signal
import subprocess
import threading

from lastrea.operations import common as comum
from lastrea.serving.models import ollama

ACOES = {
    "ollama": ("ligar", "desligar"),
    "chat": ("ligar", "desligar"),
    "modo": ("execucao", "demonstracao"),
    "internet": ("ligar", "desligar"),
}  # a internet da Lastrea (automático), 21/11: desligada a cada partida
NOME_DO_MODO = {"reprodução": "demonstração", "ao vivo": "execução"}
# o que muda no estado da API quando o modo troca (o resto, como o registro e as sessões, fica)
CAMPOS_DO_MODO = ("indice", "recuperadores", "chamar", "modo", "integridade", "conversar")


def separado() -> dict:
    """Um programa que não morre com o Ctrl+C deste terminal e não abre janela. No Windows, com um console próprio e
    INVISÍVEL (CREATE_NO_WINDOW): os programas que o Ollama abre por dentro o herdam, e nenhuma janela de cmd
    aparece (com DETACHED_PROCESS, cada um ganhava uma). Fora do Windows, uma sessão própria (o grupo inteiro fecha
    junto, em `encerrar`)."""
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def encerrar(p: subprocess.Popen) -> None:
    """Fecha o programa e os que ele abriu (o Ollama abre um por modelo; o chat, o servidor dele)."""
    if p.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
    else:
        os.killpg(p.pid, signal.SIGTERM)
    try:
        p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait(10)


def comando_do_chat() -> list[str]:
    """O Open WebUI, instalado na 1ª vez (lastrea/chat/open_webui.py), só neste computador (127.0.0.1:3000)."""
    from lastrea.chat import open_webui

    python = open_webui.preparar()  # o Python do ambiente do chat (sem o atalho open-webui.exe; 21/11)
    open_webui.caminhos()["dados"].mkdir(parents=True, exist_ok=True)
    exe, _ = open_webui.abrir(python)  # no Windows, o Python de verdade, sem o lançador bloqueado (27/11)
    return open_webui.comando(exe, open_webui.HOST)


def ambiente_do_chat() -> dict:
    from lastrea.chat import open_webui

    _, extra = open_webui.abrir(open_webui.caminhos()["python"])  # a variável que aponta o ambiente do chat (27/11)
    return {**open_webui.ambiente(), **extra}


class Servicos:
    """Os parâmetros com padrão existem para o teste trocar o Ollama e o chat por dublês."""

    def __init__(
        self,
        estado,
        programa_ollama=("ollama", "serve"),
        programa_chat=comando_do_chat,
        ambiente_chat=ambiente_do_chat,
        url_chat=None,
        montar=None,
        tem_ollama=lambda: shutil.which("ollama") is not None,
        espera_ollama=180,
        espera_chat=600,
    ):
        if montar is None:
            from lastrea.api.app import montar_estado as montar
        self.estado, self.montar, self.tem_ollama = estado, montar, tem_ollama
        self.programa = {"ollama": lambda: list(programa_ollama), "chat": programa_chat}
        self.ambiente = {"ollama": lambda: dict(os.environ), "chat": ambiente_chat}
        self.url = {"ollama": f"{estado.cfg.ollama}/api/tags", "chat": f"{url_chat or comum.url_chat()}/health"}
        self.espera = {"ollama": espera_ollama, "chat": espera_chat}
        self.processo: dict[str, subprocess.Popen | None] = {"ollama": None, "chat": None}
        self.ligando: dict[str, bool] = {"ollama": False, "chat": False}
        self.mensagem: dict[str, str | None] = {"ollama": None, "chat": None, "modo": None, "internet": None}
        self.trocando = False
        self.trava = threading.Lock()  # uma ação de cada vez em cada serviço

    # ------------------------------------------------------------ o que o painel mostra

    def _nosso(self, nome: str) -> bool:
        p = self.processo[nome]
        return p is not None and p.poll() is None

    def _situacao_de(self, nome: str) -> dict:
        if self.ligando[nome]:
            estado = "ligando"
        elif comum.responde(self.url[nome], 1):
            estado = "no ar"
        else:
            estado = "desligado"
        return {"estado": estado, "nosso": self._nosso(nome), "mensagem": self.mensagem[nome]}

    def situacao(self) -> dict:
        return {
            "ollama": self._situacao_de("ollama"),
            "chat": self._situacao_de("chat"),
            "internet": {
                "estado": "ligada" if self.estado.internet else "desligada",
                "mensagem": self.mensagem["internet"],
            },
            "modo": {
                "atual": NOME_DO_MODO.get(self.estado.modo, self.estado.modo),
                "estado": "trocando" if self.trocando else "pronto",
                "mensagem": self.mensagem["modo"],
            },
        }

    # ------------------------------------------------------------ as ações

    def agir(self, nome: str, acao: str, quem: str) -> dict:
        """Faz a ação e a registra na auditoria. Uma ação fora da lista: KeyError (a rota responde 404)."""
        if acao not in ACOES.get(nome, ()):
            raise KeyError(f"{nome}/{acao}")
        if nome == "modo":
            r = self._trocar_modo(acao == "demonstracao")
        elif nome == "internet":
            self.estado.internet = acao == "ligar"
            r = {
                "ok": True,
                "mensagem": "a Lastrea (automático) pode buscar na internet, quando a pessoa pedir"
                if self.estado.internet
                else "a Lastrea (automático) não busca na internet",
            }
        elif acao == "ligar":
            r = self._ligar(nome)
        else:
            r = self._desligar(nome)
        self.mensagem[nome] = r["mensagem"]
        self.estado.registro.auditar(quem, "servico", f"{nome}/{acao}", r)
        return r

    def _ligar(self, nome: str) -> dict:
        with self.trava:
            if self.ligando[nome]:
                return {"ok": True, "mensagem": "já está ligando"}
            if comum.responde(self.url[nome], 1):
                return {
                    "ok": True,
                    "mensagem": "já estava no ar" + ("" if self._nosso(nome) else " (aberto fora do painel)"),
                }
            if nome == "ollama" and not self.tem_ollama():
                return {
                    "ok": False,
                    "mensagem": "o Ollama não está instalado neste computador: instale-o "
                    "(https://ollama.com) e tente de novo; a demonstração não precisa dele",
                }
            self.ligando[nome] = True
        threading.Thread(target=self._abrir, args=(nome,), daemon=True).start()
        return {"ok": True, "mensagem": "ligando: o painel mostra quando estiver no ar"}

    def _abrir(self, nome: str) -> None:
        """Numa thread: abre o programa (o chat, na 1ª vez, instala antes), espera responder e anota o resultado."""
        try:
            comando = self.programa[nome]()
            comum.LOGS.mkdir(parents=True, exist_ok=True)
            registro = comum.LOGS / f"{nome}.log"
            comum.girar(registro)
            with registro.open("a", encoding="utf-8") as arquivo:
                self.processo[nome] = subprocess.Popen(
                    comando,
                    cwd=comum.RAIZ,
                    env=self.ambiente[nome](),
                    stdin=subprocess.DEVNULL,
                    stdout=arquivo,
                    stderr=subprocess.STDOUT,
                    **separado(),
                )
            if comum.esperar(self.url[nome], self.espera[nome]):
                self.mensagem[nome] = "no ar"
            else:
                self.mensagem[nome] = (
                    f"não respondeu em {self.espera[nome] // 60:.0f} min: veja o fim do lastrea/data/{nome}.log"
                )
        except Exception as erro:  # o chat não instalou, o programa não abriu ...
            self.mensagem[nome] = f"não abriu: {erro}"
        finally:
            self.ligando[nome] = False

    def _desligar(self, nome: str) -> dict:
        with self.trava:
            if not self._nosso(nome):
                return {
                    "ok": False,
                    "mensagem": "não foi aberto pelo painel: feche-o por onde foi aberto"
                    if comum.responde(self.url[nome], 1)
                    else "já estava desligado",
                }
            encerrar(self.processo[nome])
            self.processo[nome] = None
        return {"ok": True, "mensagem": "desligado"}

    def _trocar_modo(self, demonstracao: bool) -> dict:
        cfg = self.estado.cfg
        if not demonstracao:
            s = ollama.situacao(cfg)
            if not s["ollama"]:
                return {"ok": False, "mensagem": "a execução precisa do Ollama no ar: ligue o Ollama antes"}
            faltam = [nome for papel, nome in (("modelo", cfg.modelo), ("embed", cfg.embed)) if not s[papel]]
            if faltam:
                return {
                    "ok": False,
                    "mensagem": "faltam modelos no Ollama: " + "; ".join(f"ollama pull {nome}" for nome in faltam),
                }
        self.trocando = True
        try:
            novo = self.montar(cfg, reproducao=demonstracao)  # fora da trava: carregar os vetores leva segundos
            with self.estado.trava:  # espera a consulta em andamento terminar
                for campo in CAMPOS_DO_MODO:
                    setattr(self.estado, campo, getattr(novo, campo))
                self.estado.reserva, self.estado.modelo_fora_ate = None, 0.0  # o disjuntor recomeça
        except Exception as erro:
            return {"ok": False, "mensagem": f"a troca falhou e a API continua como estava: {erro}"}
        finally:
            self.trocando = False
        return {"ok": True, "mensagem": f"modo {NOME_DO_MODO[self.estado.modo]}"}

    def desligar_tudo(self) -> None:
        """Quando a API fecha: fecha o que o painel abriu (e só isso)."""
        for nome in ("chat", "ollama"):
            p = self.processo[nome]
            if p is not None:
                encerrar(p)
                self.processo[nome] = None
