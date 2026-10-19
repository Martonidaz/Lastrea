"""A chave que protege a API: só quem a tem (o Open WebUI) consulta a base.

A chave é aleatória, com 256 bits (secrets.token_urlsafe(32)), e a API guarda só o hash SHA-256 dela. Se o
plataforma/.env vazar, o hash não serve para entrar: seria preciso achar uma chave com aquele hash, e com
2^256 chaves possíveis isso é inviável. Para uma chave aleatória longa, um hash rápido como o SHA-256 basta.
Senhas de pessoas são outra coisa (curtas e previsíveis, "Daniel2026!"): um hash rápido deixaria testar
bilhões de palpites por segundo; por isso senhas usam hashes lentos de propósito, como bcrypt e argon2 — e é
com bcrypt que o Open WebUI guarda as senhas das contas do chat."""
import hashlib
import hmac
import secrets

PREFIXO = "tcc-"        # só para reconhecer a chave num arquivo; não acrescenta segurança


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
