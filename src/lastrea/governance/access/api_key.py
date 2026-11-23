"""A chave que protege a API: só quem a tem (o Open WebUI) consulta a base.

A chave é aleatória, com 256 bits (secrets.token_urlsafe(32)), e a API guarda só o hash SHA-256 dela. Se o
lastrea/.env vazar, o hash não serve para entrar: seria preciso achar uma chave com aquele hash, e com
2^256 chaves possíveis isso é inviável. Para uma chave aleatória longa, um hash rápido como o SHA-256 basta.
Senhas de pessoas são outra coisa (curtas e previsíveis, "Daniel2026!"): um hash rápido deixaria testar
bilhões de palpites por segundo; por isso senhas usam hashes lentos de propósito, como bcrypt e argon2 — e é
com bcrypt que o Open WebUI guarda as senhas das contas do chat."""
import hashlib
import hmac
import secrets
from pathlib import Path

from lastrea.configuration import ler_env

PREFIXO = "tcc-"        # só para reconhecer a chave num arquivo; não acrescenta segurança
NOMES_ANTIGOS = frozenset({"PLATAFORMA_CHAVE_API_SHA256"})      # o nome da variável até 22/10/2026


def gerar() -> str:
    return PREFIXO + secrets.token_urlsafe(32)       # `secrets` usa o gerador do sistema, próprio para segredos


def resumo(chave: str) -> str:
    return hashlib.sha256(chave.encode("utf-8")).hexdigest()


def confere(chave: str | None, resumo_gravado: str) -> bool:
    """Compara em tempo constante (hmac.compare_digest): a comparação comum (==) para no primeiro caractere
    diferente, e o tempo de resposta revelaria quantos caracteres batem. Sem hash gravado, recusa tudo."""
    if not chave or not resumo_gravado:
        return False
    return hmac.compare_digest(resumo(chave), resumo_gravado)


# ---------------------------------------------------------------- os dois .env (.env e .env.chat, na raiz do repositório)

def chaves_existem(pasta: Path) -> bool:
    """As duas metades da chave estão no lugar? O hash no lastrea/.env (para a API conferir) e a chave no
    .env.chat (para o chat mandar em cada pedido). Sem uma delas, o chat não consegue falar com a API."""
    api, chat = ler_env(pasta / ".env"), ler_env(pasta / ".env.chat")
    tem_hash = api.get("LASTREA_CHAVE_API_SHA256") or api.get("PLATAFORMA_CHAVE_API_SHA256")
    return bool(tem_hash and chat.get("OPENAI_API_KEY"))


def atualizar_env(arquivo: Path, valores: dict, so_se_faltar: frozenset = frozenset(),
                  remover: frozenset = frozenset()) -> None:
    """Troca (ou acrescenta no fim) as linhas CHAVE=valor, mantendo as outras linhas e os comentários. As
    chaves em `so_se_faltar` só são escritas se ainda não tiverem valor; as em `remover` saem do arquivo."""
    linhas = arquivo.read_text(encoding="utf-8").splitlines() if arquivo.exists() else []
    vistas, mantidas = set(), []
    for linha in linhas:
        chave, igual, valor = linha.partition("=")
        chave = chave.strip()
        if igual and not linha.lstrip().startswith("#"):
            if chave in remover:
                continue
            if chave in valores:
                if chave not in so_se_faltar or not valor.strip():
                    linha = f"{chave}={valores[chave]}"
                vistas.add(chave)
        mantidas.append(linha)
    mantidas += [f"{chave}={valor}" for chave, valor in valores.items() if chave not in vistas]
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text("\n".join(mantidas) + "\n", encoding="utf-8")


def gravar_chave_nova(pasta: Path) -> tuple[Path, Path]:
    """Gera uma chave e a grava nos dois .env; um .env que ainda não existe começa como cópia do .env.example da
    mesma pasta (com os comentários). A chave antiga, se havia, deixa de valer. Devolve os dois arquivos."""
    chave = gerar()
    api, chat = pasta / ".env", pasta / ".env.chat"
    for arquivo in (api, chat):
        exemplo = arquivo.with_name(arquivo.name + ".example")        # .env.example e .env.chat.example
        if not arquivo.exists() and exemplo.exists():
            arquivo.write_text(exemplo.read_text(encoding="utf-8"), encoding="utf-8")
    atualizar_env(api, {"LASTREA_CHAVE_API_SHA256": resumo(chave)}, remover=NOMES_ANTIGOS)
    atualizar_env(chat, {"OPENAI_API_KEY": chave, "WEBUI_SECRET_KEY": secrets.token_urlsafe(32)},
                  so_se_faltar=frozenset({"WEBUI_SECRET_KEY"}))
    return api, chat
