"""Testes do "esqueci a senha" (lastrea/governance/access/password.py), sem o Open WebUI: um banco falso com as mesmas
tabelas "user" e auth do Open WebUI 0.12.3 (copiadas do banco de verdade), três contas e senhas com bcrypt.

    python tests/test_password.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; menos de 10 s: cada bcrypt leva ~0,2 s de propósito)

Confere: a lista de contas; a conferência da senha (a do login do painel), com e-mail em maiúsculas, conta
desativada, e-mail que não existe e hash que não é bcrypt; os limites da senha (8 caracteres, 72 bytes); a senha
provisória; a redefinição (a cópia do banco antes, o hash novo, o session_stamp trocado, o MFA sem desafios, a
outra conta intacta, nada gravado se der erro); e a linha de comando, com as teclas simuladas.
Termina em "tudo ok".
"""

import contextlib
import io
import json
import re
import shutil
import sqlite3
import tempfile
from pathlib import Path

import bcrypt

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)

from lastrea.governance.access import password as senha  # noqa: E402

# As tabelas como o Open WebUI 0.12.3 as cria (só as colunas que importam aqui ficam com valor)
ESQUEMA = """
CREATE TABLE "user" (id VARCHAR NOT NULL, name VARCHAR, email VARCHAR, role VARCHAR, profile_image_url TEXT,
    last_active_at BIGINT, updated_at BIGINT, created_at BIGINT, username VARCHAR(50), oauth JSON, info JSON,
    settings JSON, PRIMARY KEY (id));
CREATE TABLE auth (id VARCHAR NOT NULL, email VARCHAR, password TEXT, active BOOLEAN, mfa JSON,
    session_stamp TEXT, PRIMARY KEY (id));
"""
TMP = Path(tempfile.mkdtemp(prefix="senha-teste-"))
BANCO = TMP / "webui.db"


def hash_de(texto: str) -> str:
    return bcrypt.hashpw(texto.encode(), bcrypt.gensalt(rounds=4)).decode()  # 4 rodadas: o teste fica rápido


with contextlib.closing(sqlite3.connect(BANCO)) as con, con:
    con.executescript(ESQUEMA)
    contas_falsas = [
        ("u1", "Daniel", "admin@exemplo.com", "admin", "senha-do-admin", 1, None, 100),
        (
            "u2",
            "Ana",
            "ana@exemplo.com",
            "user",
            "senha-da-ana",
            1,
            json.dumps(
                {
                    "revision": "r0",
                    "secret": None,
                    "login_challenge": {"x": 1},
                    "manage_challenge": None,
                    "reset_ticket": {"y": 2},
                }
            ),
            200,
        ),
        ("u3", "Bia", "bia@exemplo.com", "pending", "senha-da-bia", 0, None, 300),
    ]
    for uid, nome, email, papel, texto, ativa, mfa, criada in contas_falsas:
        con.execute(
            'INSERT INTO "user" (id, name, email, role, created_at, last_active_at) VALUES (?,?,?,?,?,?)',
            (uid, nome, email, papel, criada, criada),
        )
        con.execute("INSERT INTO auth VALUES (?,?,?,?,?,?)", (uid, email, hash_de(texto), ativa, mfa, f"carimbo-{uid}"))


def auth(uid: str) -> sqlite3.Row:
    with contextlib.closing(sqlite3.connect(BANCO)) as con:
        con.row_factory = sqlite3.Row
        return con.execute("SELECT * FROM auth WHERE id = ?", (uid,)).fetchone()


# ---------------------------------------------------------------- 1. as contas e a conferência da senha
lista = senha.contas(BANCO)
assert [c["email"] for c in lista] == ["admin@exemplo.com", "ana@exemplo.com", "bia@exemplo.com"]
assert [c["papel"] for c in lista] == ["admin", "user", "pending"] and [c["ativa"] for c in lista] == [
    True,
    True,
    False,
]
assert senha.conferir(BANCO, "admin@exemplo.com", "senha-do-admin")["papel"] == "admin"
assert senha.conferir(BANCO, "  ADMIN@Exemplo.com ", "senha-do-admin")["email"] == "admin@exemplo.com"
assert senha.conferir(BANCO, "admin@exemplo.com", "senha-errada") is None
assert senha.conferir(BANCO, "ninguem@exemplo.com", "senha-do-admin") is None
assert senha.conferir(BANCO, "bia@exemplo.com", "senha-da-bia") is None  # desativada
assert senha.conferir(BANCO, "", "") is None
with contextlib.closing(sqlite3.connect(BANCO)) as con, con:  # um hash argon2 não é conferido aqui
    con.execute("UPDATE auth SET password = '$argon2id$v=19$m=65536$xx' WHERE id = 'u3'")
assert senha.conferir(BANCO, "bia@exemplo.com", "senha-da-bia") is None
try:
    senha.contas(TMP / "nao-existe.db")
    raise AssertionError("um banco que não existe passou")
except senha.ErroDeSenha as erro:
    assert "não achei o banco do chat" in str(erro)
print(
    "contas e conferência: e-mail sem diferença de maiúsculas, conta desativada, e-mail inexistente e argon2 recusados"
)

# ---------------------------------------------------------------- 2. os limites e a senha provisória
for ruim, trecho in (
    ("curta12", "pelo menos 8"),
    ("        ", "pelo menos 8"),
    ("a" * 73, "72 bytes"),
    ("ç" * 37, "72 bytes"),
):
    try:
        senha.validar(ruim)
        raise AssertionError(f"a senha {ruim!r} passou")
    except senha.ErroDeSenha as erro:
        assert trecho in str(erro), erro
senha.validar("a" * 72)
senha.validar("ç" * 36)  # 36 letras com acento = 72 bytes: ainda cabe
provisorias = {senha.gerar_provisoria() for _ in range(200)}
assert len(provisorias) == 200 and all(
    re.fullmatch(r"[A-Za-z2-9]{4}-[A-Za-z2-9]{4}-[A-Za-z2-9]{4}", p) for p in provisorias
)
assert not set("".join(provisorias)) & set("0O1lI")
print("limites: 8 caracteres e 72 bytes (acento vale 2); provisória de 12 caracteres sem 0/O/1/l/I")

# ---------------------------------------------------------------- 3. a redefinição
antes_u1 = auth("u1")
copia = senha.redefinir(BANCO, "ANA@exemplo.com", "nova-senha-da-ana")
u2, u1 = auth("u2"), auth("u1")
assert copia.exists() and copia.parent == BANCO.parent and copia.name.startswith("webui.db.copia-")
with contextlib.closing(sqlite3.connect(copia)) as con:  # a cópia tem a senha ANTIGA
    velho = con.execute("SELECT password FROM auth WHERE id = 'u2'").fetchone()[0]
assert bcrypt.checkpw(b"senha-da-ana", velho.encode())
assert u2["password"].startswith("$2b$12$") and bcrypt.checkpw(b"nova-senha-da-ana", u2["password"].encode())
assert senha.conferir(BANCO, "ana@exemplo.com", "nova-senha-da-ana")["nome"] == "Ana"
assert senha.conferir(BANCO, "ana@exemplo.com", "senha-da-ana") is None
assert u2["session_stamp"] not in (None, "carimbo-u2")  # as sessões abertas caem
mfa = json.loads(u2["mfa"])
assert mfa["login_challenge"] is None and mfa["reset_ticket"] is None and mfa["revision"] != "r0"
assert tuple(u1) == tuple(antes_u1)  # a outra conta não muda
copia_admin = senha.redefinir(BANCO, "admin@exemplo.com", "outra-senha-do-admin")
assert auth("u1")["mfa"] is None and auth("u1")["session_stamp"] != "carimbo-u1"  # MFA vazio continua vazio
copias = set(TMP.glob("webui.db.copia-*"))
for email, nova, trecho in (
    ("ninguem@exemplo.com", "uma-senha-boa", "nenhuma conta"),
    ("ana@exemplo.com", "curta", "pelo menos 8"),
):
    try:
        senha.redefinir(BANCO, email, nova)
        raise AssertionError("redefiniu o que não devia")
    except senha.ErroDeSenha as erro:
        assert trecho in str(erro), erro
assert set(TMP.glob("webui.db.copia-*")) == copias  # erro antes de mexer: nem cópia
print("redefinição: cópia do banco antes, hash bcrypt novo, sessões e desafios de MFA zerados, a outra conta intacta")


# ---------------------------------------------------------------- 4. a linha de comando
def comando(argumentos, teclas=(), senhas=()):
    teclas, senhas, saida = iter(teclas), iter(senhas), io.StringIO()
    with contextlib.redirect_stdout(saida):
        try:
            senha.main(
                ["--banco", str(BANCO), *argumentos], entrada=lambda _: next(teclas), pedir_senha=lambda _: next(senhas)
            )
        except SystemExit as fim:
            return saida.getvalue() + str(fim)
    return saida.getvalue()


saida = comando(["--listar"])
assert "3 conta(s)" in saida and "1. admin@exemplo.com (Daniel) · admin" in saida and "desativada" in saida
saida = comando([], teclas=["2"], senhas=["senha-pelo-menu", "senha-pelo-menu"])  # escolhe a Ana pelo número
assert "Pronto: a senha de ana@exemplo.com foi trocada" in saida and "Cópia do banco" in saida
assert senha.conferir(BANCO, "ana@exemplo.com", "senha-pelo-menu")
saida = comando(["--email", "ana@exemplo.com"], senhas=["uma-senha-boa", "outra-senha-boa"])
assert "Não deu: as duas senhas não são iguais" in saida and senha.conferir(BANCO, "ana@exemplo.com", "senha-pelo-menu")
saida = comando(["--email", "ana@exemplo.com"], senhas=["curta"])
assert "Não deu: a senha precisa de pelo menos 8" in saida
saida = comando(["--email", "Ana@Exemplo.com", "--provisoria"])
provisoria = re.search(r"Senha provisória de ana@exemplo.com: (\S+)", saida).group(1)
assert senha.conferir(BANCO, "ana@exemplo.com", provisoria) and "Mostrada só agora" in saida
assert "Não deu: não achei o banco do chat" in comando(["--banco", str(TMP / "outro.db"), "--listar"])
print("linha de comando: lista, escolha pelo número, senhas diferentes, senha curta, provisória e banco ausente")

shutil.rmtree(TMP, ignore_errors=True)
print("tudo ok")
