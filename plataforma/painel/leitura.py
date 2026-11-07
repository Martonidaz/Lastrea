"""O painel SÓ DE LEITURA, para quem recebe o link público (o orientador, os colegas): ver tudo, mudar nada, e sem os
e-mails de ninguém.

Como funciona. O `operacao\\6_compartilhar\\compartilhar_painel.py` sorteia um código (128 bits, como a sessão),
grava em plataforma/dados/leitura.json só o SHA-256 dele e até quando vale, e monta o link
https://<endereço do túnel>/admin#leitura=<código>. Quem abre o link entra com POST /admin/entrar {"leitura": código}
e recebe uma sessão de papel "leitor". Ao fechar o compartilhamento, o arquivo é apagado e o código deixa de valer.

O que muda para o leitor (painel/rotas.py):
  - as ações que mudam alguma coisa (senha provisória, exportar, apagar, retenção) respondem 403;
  - cada resposta JSON do /admin passa por `mascarar`: todo e-mail vira o pseudônimo (pessoa:xxxx, o mesmo do log)
    e o nome das contas do chat vira "—". As perguntas e o passo a passo continuam visíveis: são o que o painel mostra.

Por que o código fica só como hash: quem lesse o plataforma/dados não ganharia o código (o mesmo cuidado da chave da
API, acesso/chave_api.py)."""
import hashlib
import hmac
import json
import re
import time
from pathlib import Path

from plataforma.governanca import pseudonimo

ARQUIVO = "leitura.json"
RE_EMAIL = re.compile(r"[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63})+")
OCULTO = "—"


def _sha(codigo: str) -> str:
    return hashlib.sha256(codigo.encode("utf-8")).hexdigest()


def gravar(pasta: Path, codigo: str, horas: float) -> Path:
    """Grava o hash do código e até quando ele vale (agora + `horas`)."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / ARQUIVO
    arquivo.write_text(json.dumps({"sha256": _sha(codigo), "expira": time.time() + horas * 3600}), encoding="utf-8")
    return arquivo


def apagar(pasta: Path) -> None:
    (Path(pasta) / ARQUIVO).unlink(missing_ok=True)


def conferir(pasta: Path, codigo: str, agora: float | None = None) -> bool:
    """O código vale? (Existe o arquivo, o hash bate, comparado em tempo constante, e ainda não venceu.)"""
    try:
        dados = json.loads((Path(pasta) / ARQUIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not codigo or not isinstance(dados, dict):
        return False
    bate = hmac.compare_digest(_sha(str(codigo)), str(dados.get("sha256", "")))
    return bate and float(dados.get("expira", 0)) >= (agora if agora is not None else time.time())


def mascarar(valor):
    """O mesmo dado, sem os e-mails (viram pseudônimos) e sem o nome das contas do chat."""
    if isinstance(valor, str):
        return RE_EMAIL.sub(lambda m: pseudonimo(m.group(0)), valor)
    if isinstance(valor, list):
        return [mascarar(v) for v in valor]
    if isinstance(valor, dict):
        saida = {k: mascarar(v) for k, v in valor.items()}
        if "nome" in saida and ("email" in saida or "papel" in saida) and saida.get("como") != "leitura":
            saida["nome"] = OCULTO                           # o nome de uma conta do chat
        return saida
    return valor
