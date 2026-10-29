"""A entrada no painel do administrador: quem pode entrar, como e por quanto tempo.

Três jeitos de entrar; todos dão uma sessão de 12 horas, guardada só na memória da API:

  1. a conta de ADMINISTRADOR do chat (e-mail e senha), conferida no banco do Open WebUI com o mesmo bcrypt
     dele (sistema/acesso/senha.py). Um usuário comum do chat não entra;
  2. a chave da API (a OPENAI_API_KEY de sistema/chat/.env), para quando o banco do chat não está à mão (o chat
     nunca foi aberto neste computador, ou roda no Docker);
  3. o link de uso único que o passo 3 (executar/3_api) cria e o passo 5 (executar/5_abrir) abre no navegador (o "#entrada=..." no fim do
     endereço): vale uma vez só, por 10 minutos. Mesmo que fique no histórico do navegador, já não serve.

Proteções:
  - 5 tentativas erradas em um minuto travam a entrada até a mais antiga delas fazer um minuto (contra quem
    tenta adivinhar a senha);
  - a sessão é um número aleatório de 256 bits (secrets.token_urlsafe(32)) que só existe na memória da API:
    reiniciar a API derruba todas;
  - a página guarda o número da sessão só na aba (sessionStorage), que some ao fechá-la.
"""
import secrets
import threading
import time
from collections import deque

DURACAO = 12 * 3600          # segundos de uma sessão
DURACAO_LINK = 10 * 60       # segundos de validade do link de uso único
LIMITE_DE_ERROS = 5          # tentativas erradas...
JANELA = 60                  # ...dentro de quantos segundos travam a entrada


class Sessoes:
    def __init__(self, relogio=time.time):
        self.relogio = relogio                 # no teste, um relógio falso que anda quando o teste quer
        self.trava = threading.Lock()
        self.ativas: dict[str, dict] = {}      # token -> quem entrou e quando expira
        self.links: dict[str, float] = {}      # link de uso único -> quando expira
        self.erros: deque[float] = deque()     # os instantes das tentativas erradas recentes

    def criar(self, quem: dict) -> dict:
        token = secrets.token_urlsafe(32)
        expira = self.relogio() + DURACAO
        with self.trava:
            self.ativas[token] = {**quem, "expira": expira}
        return {"token": token, **quem, "expira": expira}

    def conferir(self, token: str | None) -> dict | None:
        """Quem é o dono do token, se a sessão existe e não venceu."""
        if not token:
            return None
        with self.trava:
            sessao = self.ativas.get(token)
            if sessao and sessao["expira"] < self.relogio():
                del self.ativas[token]
                sessao = None
        return sessao

    def encerrar(self, token: str) -> None:
        with self.trava:
            self.ativas.pop(token, None)

    def travado(self) -> float:
        """Quantos segundos faltam para destravar a entrada (0 = pode tentar)."""
        agora = self.relogio()
        with self.trava:
            while self.erros and self.erros[0] <= agora - JANELA:
                self.erros.popleft()
            return self.erros[0] + JANELA - agora if len(self.erros) >= LIMITE_DE_ERROS else 0.0

    def errou(self) -> None:
        with self.trava:
            self.erros.append(self.relogio())

    def acertou(self) -> None:
        with self.trava:
            self.erros.clear()

    def aceitar_link(self, link: str) -> None:
        """Registra o link de uso único que o passo 3 gerou (ele chega pela variável LASTREA_PAINEL_LINK)."""
        with self.trava:
            self.links[link] = self.relogio() + DURACAO_LINK

    def usar_link(self, link: str) -> bool:
        """O link vale? Se valer, deixa de valer agora (uso único)."""
        with self.trava:
            expira = self.links.pop(link, None)
        return expira is not None and expira >= self.relogio()
