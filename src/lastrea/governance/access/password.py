"""O "esqueci a senha" do chat: redefine a senha de uma conta do Open WebUI, direto no banco dele.

O Open WebUI não manda e-mail de recuperação: não há servidor de e-mail neste computador, e o projeto dele não
tem essa função. Quem redefine é o administrador, de três jeitos:

  1. no painel do Open WebUI (Painel do administrador › Usuários › editar a conta › Senha), com o chat aberto;
  2. no painel da Lastrea (http://127.0.0.1:8000/admin, parte Usuários): "Gerar senha provisória";
  3. por este comando, que serve também para a conta do PRÓPRIO administrador (quando é ela que esqueceu, os
     dois painéis ficam trancados):

    python -m lastrea.governance.access.password                          lista as contas e pergunta qual redefinir
    python -m lastrea.governance.access.password --email ana@exemplo.com  pede a senha nova duas vezes, sem mostrá-la
    python -m lastrea.governance.access.password --email ana@exemplo.com --provisoria   gera uma senha e a mostra uma vez
    python -m lastrea.governance.access.password --listar                 só lista as contas (e-mail, nome e papel)
    python -m lastrea.governance.access.password --banco C:\\...\\webui.db  outro banco (padrão: o do lastrea/chat/open_webui.py)

O que o comando faz, passo a passo (o mesmo que o Open WebUI 0.12.3 faz quando a senha é trocada no painel dele):
  1. acha a conta pelo e-mail, em minúsculas (o Open WebUI guarda e confere os e-mails assim);
  2. copia o banco inteiro antes (webui.db.copia-AAAAMMDD-HHMMSS, na mesma pasta), com a cópia do próprio
     SQLite, que sai consistente mesmo com o chat aberto;
  3. calcula o hash bcrypt da senha nova, com um sal aleatório (o hash começa por $2b$12$: 2b é a versão do
     bcrypt, e 12 quer dizer 2^12 = 4.096 rodadas, o que deixa cada palpite de quem roubasse o banco lento);
  4. grava o hash, troca o session_stamp (o "carimbo" das sessões: quem estava logado nessa conta precisa entrar
     de novo) e limpa os desafios de MFA pendentes, como o Open WebUI;
  5. confere que exatamente uma conta mudou.

Por que bcrypt, e não o SHA-256 da chave da API: está explicado em api_key.py. Senhas de pessoas são curtas e
previsíveis; um hash lento de propósito faz cada palpite custar caro. O bcrypt só lê os primeiros 72 bytes da
senha, por isso uma senha maior é recusada (o Open WebUI recusa também), em vez de virar um hash que ignora o fim.
"""

import argparse
import contextlib
import getpass
import json
import secrets
import sqlite3
import sys
import uuid
from contextlib import closing
from datetime import datetime
from pathlib import Path

import bcrypt

MINIMO = 8  # caracteres
COPIAS_GUARDADAS = 3  # cópias do banco do chat que ficam (cada uma tem as senhas e as conversas: doc 21, A10)
MAXIMO_BYTES = 72  # o limite do bcrypt (o Open WebUI usa o mesmo, PASSWORD_BCRYPT_MAX_BYTES)
# um hash qualquer, para a conferência de um e-mail que não existe gastar o mesmo tempo que a de um que existe
# (sem isso, o tempo de resposta diria quais e-mails têm conta)
HASH_FALSO = bcrypt.hashpw(b"nenhuma-senha", bcrypt.gensalt()).decode()
LETRAS = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sem 0/O, 1/l/I: fácil de ditar


class ErroDeSenha(Exception):
    """Algo impede a redefinição; a mensagem diz o quê, em português, para quem roda o comando."""


def banco_padrao() -> Path:
    from lastrea.configuration import carregar

    return carregar().webui_db


def _abrir(banco: Path, so_leitura: bool):
    banco = Path(banco)
    if not banco.exists():
        raise ErroDeSenha(
            f"não achei o banco do chat em {banco}. O chat já foi aberto alguma vez neste computador "
            "(pelo painel: Operação › Serviços)? Com o Docker, o banco fica dentro do volume: veja o "
            "lastrea/chat/README.md. Outro lugar: --banco CAMINHO."
        )
    alvo = banco.resolve().as_uri() + ("?mode=ro" if so_leitura else "")  # mode=ro: nem por engano escreve
    con = sqlite3.connect(alvo, uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    return closing(con)


def contas(banco: Path) -> list[dict]:
    """As contas do chat: e-mail, nome, papel (admin, user ou pending), se está ativa e as datas (segundos desde
    1970, como o Open WebUI grava). Só lê."""
    with _abrir(banco, so_leitura=True) as con:
        linhas = con.execute(
            "SELECT u.id, u.email, u.name, u.role, u.created_at, u.last_active_at, a.active "
            'FROM "user" u LEFT JOIN auth a ON a.id = u.id ORDER BY u.created_at'
        ).fetchall()
    return [
        {
            "id": r["id"],
            "email": r["email"],
            "nome": r["name"],
            "papel": r["role"],
            "ativa": bool(r["active"]),
            "criada_em": r["created_at"],
            "ativa_em": r["last_active_at"],
        }
        for r in linhas
    ]


def conferir(banco: Path, email: str, senha: str) -> dict | None:
    """A conta, se o e-mail e a senha batem e a conta está ativa; senão, None. Confere como o Open WebUI: bcrypt
    sobre os primeiros 72 bytes. Serve ao login do painel da Lastrea com a conta do chat."""
    email = (email or "").strip().lower()
    with _abrir(banco, so_leitura=True) as con:
        r = con.execute(
            'SELECT u.id, u.email, u.name, u.role, a.password, a.active FROM "user" u '
            "JOIN auth a ON a.id = u.id WHERE u.email = ?",
            (email,),
        ).fetchone()
    gravado = (r["password"] if r else None) or HASH_FALSO
    if not gravado.startswith("$2"):  # argon2 (PASSWORD_HASH_ALGORITHM=argon2): não conferido aqui
        gravado = HASH_FALSO
    try:
        bate = bcrypt.checkpw((senha or "").encode("utf-8")[:MAXIMO_BYTES], gravado.encode("utf-8"))
    except ValueError:
        bate = False
    if not (r and bate and r["active"]):
        return None
    return {"id": r["id"], "email": r["email"], "nome": r["name"], "papel": r["role"]}


def validar(nova: str) -> None:
    if len(nova.strip()) < MINIMO:
        raise ErroDeSenha(f"a senha precisa de pelo menos {MINIMO} caracteres")
    if len(nova.encode("utf-8")) > MAXIMO_BYTES:
        raise ErroDeSenha(f"a senha passa de {MAXIMO_BYTES} bytes, o limite do bcrypt (letras com acento valem 2)")


def gerar_provisoria() -> str:
    """Uma senha aleatória de 12 caracteres em 3 grupos (ex.: Kp7m-Qx3t-W9rf): 55^12, cerca de 2^69
    possibilidades, e sem as letras que se confundem ao ditar."""
    return "-".join("".join(secrets.choice(LETRAS) for _ in range(4)) for _ in range(3))


def copiar(banco: Path) -> Path:
    """Uma cópia consistente do banco, ao lado dele: a cópia do próprio SQLite (backup), que funciona mesmo com o
    chat aberto escrevendo no banco."""
    destino = banco.with_name(f"{banco.name}.copia-{datetime.now():%Y%m%d-%H%M%S}")
    n = 1
    while destino.exists():  # duas cópias no mesmo segundo: a segunda ganha -2
        n += 1
        destino = banco.with_name(f"{banco.name}.copia-{datetime.now():%Y%m%d-%H%M%S}-{n}")
    with closing(sqlite3.connect(banco, timeout=10)) as origem, closing(sqlite3.connect(destino)) as copia:
        origem.backup(copia)
    # só as COPIAS_GUARDADAS mais novas ficam: cada cópia guarda as senhas (com hash) e as conversas de todos
    velhas = sorted(banco.parent.glob(f"{banco.name}.copia-*"), key=lambda a: a.stat().st_mtime_ns)[:-COPIAS_GUARDADAS]
    for velha in velhas:
        with contextlib.suppress(OSError):  # aberta por outro programa: fica para a próxima
            velha.unlink()
    return destino


def _mfa_sem_desafios(valor):
    """O MFA da conta sem os desafios pendentes e com revisão nova, como o Open WebUI faz ao trocar a senha."""
    if not valor:
        return valor
    mfa = json.loads(valor) if isinstance(valor, str) else dict(valor)
    mfa.update(login_challenge=None, manage_challenge=None, reset_ticket=None, revision=str(uuid.uuid4()))
    return json.dumps(mfa)


def redefinir(banco: Path, email: str, nova: str) -> Path:
    """Troca a senha da conta e devolve onde ficou a cópia do banco feita antes."""
    banco, email = Path(banco), (email or "").strip().lower()
    validar(nova)
    with _abrir(banco, so_leitura=True) as con:
        r = con.execute('SELECT u.id FROM "user" u JOIN auth a ON a.id = u.id WHERE u.email = ?', (email,)).fetchone()
    if r is None:
        raise ErroDeSenha(f"nenhuma conta do chat com o e-mail {email}")
    copia = copiar(banco)
    hash_novo = bcrypt.hashpw(nova.encode("utf-8"), bcrypt.gensalt()).decode()
    with _abrir(banco, so_leitura=False) as con, con:  # o segundo "con": commit se der certo, rollback se não
        colunas = {linha["name"] for linha in con.execute("PRAGMA table_info(auth)")}
        valores = {"password": hash_novo}
        if "session_stamp" in colunas:
            valores["session_stamp"] = str(uuid.uuid4())
        if "mfa" in colunas:
            valores["mfa"] = _mfa_sem_desafios(
                con.execute("SELECT mfa FROM auth WHERE id = ?", (r["id"],)).fetchone()[0]
            )
        # os nomes das colunas são constantes deste arquivo; os valores vão só como parâmetros (?)
        trocas = ", ".join(f"{coluna} = ?" for coluna in valores)
        mudou = con.execute(f"UPDATE auth SET {trocas} WHERE id = ?", (*valores.values(), r["id"])).rowcount
        if mudou != 1:
            raise ErroDeSenha(f"esperava mudar 1 conta e mudaria {mudou}: nada foi gravado")
    return copia


# ------------------------------------------------------------------------------------------- linha de comando
def _quando(segundos) -> str:
    return datetime.fromtimestamp(segundos).strftime("%d/%m/%Y %H:%M") if segundos else "—"


def _listar(lista: list[dict]) -> None:
    for i, c in enumerate(lista, 1):
        situacao = "" if c["ativa"] else " · desativada"
        print(f"  {i}. {c['email']} ({c['nome']}) · {c['papel']}{situacao} · criada em {_quando(c['criada_em'])}")


def main(argumentos=None, entrada=input, pedir_senha=getpass.getpass) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="Redefine a senha de uma conta do chat (o Open WebUI da Lastrea).")
    p.add_argument("--email", help="a conta (o e-mail do login)")
    p.add_argument("--provisoria", action="store_true", help="gera uma senha provisória e a mostra uma vez")
    p.add_argument("--listar", action="store_true", help="só lista as contas")
    p.add_argument("--banco", type=Path, help="o webui.db (padrão: o do open_webui.py, em %%LOCALAPPDATA%%)")
    a = p.parse_args(argumentos)
    banco = a.banco or banco_padrao()
    try:
        lista = contas(banco)
        print(f"Banco do chat: {banco}")
        if a.listar or not a.email:
            print(f"{len(lista)} conta(s):")
            _listar(lista)
            if a.listar:
                return
            if not lista:
                raise ErroDeSenha(
                    "o chat ainda não tem conta: a primeira criada em http://127.0.0.1:3000 vira a do administrador"
                )
            escolha = entrada("Qual conta? (o número ou o e-mail): ").strip()
            a.email = (
                lista[int(escolha) - 1]["email"] if escolha.isdigit() and 0 < int(escolha) <= len(lista) else escolha
            )
        if a.provisoria:
            nova = gerar_provisoria()
        else:
            nova = pedir_senha("Senha nova (não aparece enquanto você digita): ")
            validar(nova)
            if pedir_senha("Repita a senha nova: ") != nova:
                raise ErroDeSenha("as duas senhas não são iguais; nada foi mudado")
        copia = redefinir(banco, a.email, nova)
    except ErroDeSenha as erro:
        raise SystemExit(f"Não deu: {erro}.") from None
    print(f"Cópia do banco, feita antes: {copia}")
    if a.provisoria:
        print(
            f"Senha provisória de {a.email.strip().lower()}: {nova}\n(Mostrada só agora. Passe-a à pessoa, que a "
            "troca em Configurações › Conta, no chat.)"
        )
    print(
        f"Pronto: a senha de {a.email.strip().lower()} foi trocada. As sessões abertas dessa conta caíram; "
        "entre de novo em http://127.0.0.1:3000."
    )


if __name__ == "__main__":
    main()
