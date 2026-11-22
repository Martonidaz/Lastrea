"""Os caminhos de falha da Lastrea em uso (doc 21, lote 6: segurança, LGPD e robustez), sem Ollama e sem rede.

    python tests/test_robustness.py          (em C:\\Lastrea\\lastrea, a pasta do repositório)

Escrito ANTES das correções (M18): cada bloco reproduz um achado da revisão de 27/10 e diz o que se espera.

  A9   dados corrompidos (gold cortada, vetores apagados): a Governança e o /metrics respondem 200, com a
       verificação em ok=False e um alerta crítico, em vez de cair com erro 500
  A10  apagar os dados de uma pessoa: nenhum arquivo da pasta de dados guarda mais o e-mail dela (o banco passa
       pelo VACUUM; o log não leva a pergunta nem o e-mail); só ficam as 3 cópias mais novas do banco do chat
  M1   a chave da API só serve para ENTRAR no painel; uma conta de administrador não recebe senha provisória
  M2   a fila: com a base ocupada, a segunda consulta espera um tempo limitado e recebe "a base está ocupada";
       quem desistiu na fila não gasta o modelo; o painel mostra "ocupada desde"
  M3   o base.py carregado é o congelado (o SHA-256 do lastrea/tests/freeze.json); se não for, alerta crítico
  M6   o 👍/👎 vai para a consulta certa quando dois textos lidos são iguais (o e-mail desempata; senão, ambígua)
  M7   as métricas do Prometheus que podem diminuir são gauge, sem o sufixo _total
  M8   a frase de um bloqueio da validação é a do controle congelado (uma frase só)
  M10  exportar, apagar e reter: as mesmas funções no terminal e no painel
  B25  um Host estranho (DNS rebinding) recebe 400; os erros de uma conta não travam a entrada das outras
  B26  a auditoria não grava o que se digitou no campo e-mail, só o pseudônimo
  B27  a saída do modelo entra no Markdown escapada; um cabeçalho de e-mail inválido é ignorado
  B28  o `exportar --saida` recusa gravar dentro do repositório fora de lastrea/data (o Git veria)

Termina em "tudo ok"; qualquer falha para com AssertionError. A pasta de dados do experimento não é tocada: o
teste trabalha numa cópia."""
import asyncio
import contextlib
import dataclasses
import hashlib
import json
import logging
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", message=".*httpx2.*")

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
ORIGINAL = RAIZ / "lastrea" / "frozen_experiment" / "dados"
TMP = Path(tempfile.mkdtemp(prefix="robustez-"))
DADOS = TMP / "dados_do_experimento"                      # uma cópia: o teste corrompe arquivos dela
shutil.copytree(ORIGINAL, DADOS)
PRIVADO = TMP / "dados"                                   # o papel de lastrea/data: o registro, os eventos, o log
PRIVADO.mkdir()
CHAVE = "tcc-chave-do-teste-de-robustez"
TAU = json.loads((ORIGINAL / "laboratorio" / "tau.json").read_text(encoding="utf-8"))["tau"]
os.environ.update({"LASTREA_CODIGO": str(RAIZ / "lastrea" / "frozen_experiment"), "LASTREA_DADOS": str(DADOS),
                   "LASTREA_BANCO": str(PRIVADO / "queries.sqlite"), "LASTREA_OLLAMA": "http://127.0.0.1:9",
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
                   "LASTREA_TAU": str(TAU), "LASTREA_M": "5", "LASTREA_K": "5",
                   "LASTREA_WEBUI_DB": str(TMP / "chat" / "webui.db")})
for nome in ("LASTREA_PORTA", "PLATAFORMA_PORTA", "LASTREA_PAINEL_LINK"):
    os.environ.pop(nome, None)
sys.path.insert(0, str(RAIZ))

import bcrypt  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from lastrea import governance as governanca, observability as observabilidade  # noqa: E402

from lastrea.observability import feedback as retorno
from lastrea.governance.access import password as contas_do_chat  # noqa: E402
from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.api import formatting as formato  # noqa: E402
from lastrea.configuration import carregar  # noqa: E402
from lastrea.gates.delivery import validation as validacao  # noqa: E402
from lastrea.lineage.registry import Registro  # noqa: E402

LOG = PRIVADO / "api.log"                                 # o que o passo 3 grava em lastrea/data/api.log
manipulador = logging.FileHandler(LOG, encoding="utf-8")
logging.getLogger("lastrea").addHandler(manipulador)
logging.getLogger("lastrea").setLevel(logging.INFO)
logging.getLogger("lastrea").propagate = False

perguntas = {q["id"]: q["pergunta"] for q in map(json.loads, (ORIGINAL / "laboratorio" / "perguntas.jsonl")
                                                  .read_text(encoding="utf-8").splitlines())}
cfg = carregar()
estado = modulo_app.montar_estado(cfg, reproducao=True)
app = modulo_app.criar_app(estado)
cliente = TestClient(app, base_url="http://127.0.0.1:8000")
H = {"Authorization": f"Bearer {CHAVE}"}
EMAIL = "titular@exemplo.com"


def perguntar(pid: str, email: str | None = None, variante: str = "base-com-controles"):
    extra = {"X-OpenWebUI-User-Email": email} if email else {}
    return cliente.post("/perguntar", headers={**H, **extra}, json={"pergunta": perguntas[pid], "variante": variante})


# o banco do chat, falso, com as tabelas do Open WebUI 0.12.3: um administrador e uma usuária
(TMP / "chat").mkdir()
with contextlib.closing(sqlite3.connect(cfg.webui_db)) as con, con:
    con.executescript('CREATE TABLE "user" (id VARCHAR, name VARCHAR, email VARCHAR, role VARCHAR, created_at BIGINT, '
                      'last_active_at BIGINT); CREATE TABLE auth (id VARCHAR, email VARCHAR, password TEXT, '
                      'active BOOLEAN, mfa JSON, session_stamp TEXT);')
    for uid, nome, email, papel, texto in (("u1", "Daniel", "admin@exemplo.com", "admin", "senha-do-admin"),
                                           ("u2", "Titular", EMAIL, "user", "senha-da-titular")):
        con.execute('INSERT INTO "user" VALUES (?,?,?,?,?,?)', (uid, nome, email, papel, 1760000000, 1760000000))
        con.execute("INSERT INTO auth VALUES (?,?,?,1,NULL,?)",
                    (uid, email, bcrypt.hashpw(texto.encode(), bcrypt.gensalt(rounds=4)).decode(), "carimbo-" + uid))


def entrar(corpo: dict):
    return cliente.post("/admin/entrar", json=corpo)


# ---------------------------------------------------------------------------------------------- B25: o Host
assert cliente.get("/saude").status_code == 200
assert cliente.get("/saude", headers={"Host": "localhost:8000"}).status_code == 200
assert cliente.get("/saude", headers={"Host": "host.docker.internal:8000"}).status_code == 200   # o chat no Docker
for estranho in ("evil.example", "evil.example:8000", "127.0.0.1.evil.example"):
    assert cliente.get("/saude", headers={"Host": estranho}).status_code == 400, estranho
print("B25: um Host que não é este computador (DNS rebinding) recebe 400; 127.0.0.1, localhost e o Docker passam")

# ------------------------------------------------------------------------- M1: a chave só serve para entrar
for caminho in ("/admin/estado", "/admin/consultas", "/admin/usuarios", "/admin/saude", "/admin/auditoria"):
    r = cliente.get(caminho, headers=H)
    assert r.status_code == 401 and "entrar" in r.json()["error"]["message"], (caminho, r.text)
assert cliente.post("/admin/usuarios/senha-provisoria", headers=H, json={"email": EMAIL}).status_code == 401
assert cliente.post("/admin/usuarios/apagar", headers=H, json={"email": EMAIL, "confirmar": True}).status_code == 401
r = entrar({"chave": CHAVE})                                              # a chave abre uma sessão, auditada
assert r.status_code == 200
S = {"Authorization": f"Bearer {r.json()['token']}"}
assert cliente.get("/admin/estado", headers=S).status_code == 200
assert cliente.get("/metrics", headers=H).status_code == 200              # o Prometheus lê com a chave (só contagens)
r = cliente.post("/admin/usuarios/senha-provisoria", headers=S, json={"email": "admin@exemplo.com"})
assert r.status_code == 403 and "terminal" in r.json()["erro"], r.text
assert contas_do_chat.conferir(cfg.webui_db, "admin@exemplo.com", "senha-do-admin")    # a senha do admin não mudou
print("M1: a chave da API só abre uma sessão (POST /admin/entrar, auditada); a senha de um administrador não se "
      "troca pelo painel")

# ------------------------------------------------------- B25 e B26: a trava da entrada e o que a auditoria grava
SENHA_DIGITADA = "MinhaSenhaSecreta123"
for _ in range(5):                                       # alguém digita a senha no campo do e-mail, 5 vezes
    assert entrar({"email": SENHA_DIGITADA, "senha": "x"}).status_code == 401
assert entrar({"email": SENHA_DIGITADA, "senha": "x"}).status_code == 429             # esta "conta" travou
r = entrar({"email": "admin@exemplo.com", "senha": "senha-do-admin"})                 # a do administrador não
assert r.status_code == 200, r.text
S = {"Authorization": f"Bearer {r.json()['token']}"}
acoes = cliente.get("/admin/auditoria", headers=S).json()["acoes"]
recusadas = [a for a in acoes if a["acao"] == "entrada_recusada"]
assert len(recusadas) == 5 and SENHA_DIGITADA not in json.dumps(acoes)
assert all(a["quem"] == governanca.pseudonimo(SENHA_DIGITADA) for a in recusadas), recusadas[0]
print("B25 e B26: os erros de uma conta travam só ela; a auditoria guarda o pseudônimo do que se digitou, não o texto")

# -------------------------------------------------------------------------------------- B27: a saída escapada
@dataclasses.dataclass
class Falso:
    resposta: str
    entregou: bool = True
    citacao: dict | None = None
    tipo: str | None = None
    controles: dict = dataclasses.field(default_factory=dict)


t = formato.texto(Falso("0,20%"), [], com_controles=True)
assert t.startswith("**0,20%**"), t                       # um valor comum não muda
t = formato.texto(Falso("[clique](http://evil.example) <img src=x onerror=alert(1)> **x**"), [], com_controles=True)
assert "](http" not in t and not re.search(r"(?<!\\)<img", t) and "\\[clique\\]" in t, t
t = formato.texto(Falso("linha 1\n\n# título"), [], com_controles=False)
assert "\n\n# título" not in t.split("\n\n", 1)[0] and t.startswith("**linha 1 \\# título**"), t
assert modulo_app.email_do_cabecalho("Usuaria@Exemplo.com ") == "usuaria@exemplo.com"
for ruim in ("", "sem-arroba", "a@b@c", "x" * 300 + "@y.com", "a@b.com\nX-Injetado: 1"):
    assert modulo_app.email_do_cabecalho(ruim) is None, ruim
print("B27: a resposta do modelo entra no Markdown com os sinais escapados (nem link nem HTML); e-mail inválido no "
      "cabeçalho é ignorado")

# ------------------------------------------------------------------------- M8: uma frase só por bloqueio
assert formato.PEDIDO is validacao.PEDIDO


@dataclasses.dataclass
class Barrada:
    motivo: str
    tipo: str | None
    controles: dict
    explicacao: str = ""


for chave in ("formato", "citacao_inexistente", "sem_ancoragem"):
    frase = validacao.EXPLICACAO[chave].format(pedido=validacao.PEDIDO["valor"])     # a do controle congelado
    motivo = "validacao:" + chave
    assert formato.porque(Barrada(motivo, "valor", {"validacao": {"explicacao": frase}})) == frase, motivo
    assert formato.porque(Barrada(motivo, "valor", {})) == frase, motivo                # sem o detalhe gravado
frase = validacao.EXPLICACAO["formato_sem_tipo"]
assert formato.porque(Barrada("validacao:formato", None, {})) == frase
print("M8: o chat usa a frase do controle congelado (validacao.EXPLICACAO) para V1, V2 e V3: uma frase só")

# ---------------------------------------------------------------- M3: o código carregado é o congelado
inte = estado.integridade
assert inte["ok"] and inte["base_py"]["ok"] and "modelo" not in inte, inte   # no modo reprodução, sem o Ollama
falso = TMP / "congelamento_falso.json"
falso.write_text(json.dumps({"arquivos": {"base.py": {"sha256": "0" * 64}}}), encoding="utf-8")
ruim = modulo_app.integridade(cfg, reproducao=True, congelamento=falso)
assert not ruim["ok"] and not ruim["base_py"]["ok"], ruim
al = observabilidade.alertas([], {"integridade": ruim}, [], [], [], governanca.politica())
assert al and al[0]["nivel"] == "crítico" and "congelad" in al[0]["titulo"], al
assert modulo_app.integridade(cfg, reproducao=True, congelamento=TMP / "nao-existe.json")["ok"] is False
c = cliente.get("/admin/componentes", headers=S).json()
assert c["integridade"]["ok"] and c["api"]["ocupada_desde"] is None and c["api"]["na_fila"] == 0, c
print("M3: o SHA-256 do base.py carregado é conferido contra o lastrea/tests/freeze.json na subida; se não bater, "
      "alerta crítico (ao vivo, também o digest dos dois modelos do Ollama)")

# ----------------------------------------------------------------------------------- M2: a fila
assert perguntar("p016").status_code == 200                          # aquece: a base responde
espera_antes = modulo_app.ESPERA_FILA
modulo_app.ESPERA_FILA = 0.3
estado.trava.acquire()                                               # alguém está sendo respondido
estado.ocupada_desde = time.time()
r = perguntar("p016")
assert r.status_code == 503 and "ocupada" in r.json()["error"]["message"], r.text
c = cliente.get("/admin/componentes", headers=S).json()
assert c["api"]["ocupada_desde"], c["api"]
n_antes = estado.registro.contar()
desistiu = threading.Event()
resultado = {}
fio = threading.Thread(target=lambda: resultado.update(r=app.state.consultar(
    modulo_app.VARIANTES[0], perguntas["p016"], None, None, desistiu)))
modulo_app.ESPERA_FILA = 5
fio.start()
fim = time.monotonic() + 5
while cliente.get("/admin/componentes", headers=S).json()["api"]["na_fila"] != 1:   # esperando a vez, contada
    assert time.monotonic() < fim, "a consulta não entrou na fila"
    time.sleep(0.05)
desistiu.set()                                                       # a pessoa fechou o chat enquanto esperava
fio.join(5)                                                          # TCC 20: sai da fila na hora, sem a trava
assert resultado["r"][0] is None and "desistiu" in resultado["r"][1] and estado.registro.contar() == n_antes
assert cliente.get("/admin/componentes", headers=S).json()["api"]["na_fila"] == 0
estado.ocupada_desde = None
estado.trava.release()
modulo_app.ESPERA_FILA = espera_antes
ultima = estado.registro.ultimas(1)[0]
assert ultima["detalhes"]["execucao"]["fila_s"] >= 0, ultima["detalhes"]["execucao"]


async def fechar_cedo():
    """O Open WebUI fecha a conexão (a pessoa desistiu) enquanto a consulta espera: o sinal de desistência vale."""
    solta, sinal = threading.Event(), threading.Event()
    modulo_app.ESPERA_KEEPALIVE = 0.05
    gerador = modulo_app.eventos(lambda: (solta.wait(5), "pronto")[1], "base-com-controles", None, sinal)
    await gerador.__anext__()                                       # o papel
    await gerador.__anext__()                                       # o sinal de vida
    await gerador.aclose()
    solta.set()
    return sinal.is_set()

assert asyncio.run(fechar_cedo())
modulo_app.ESPERA_KEEPALIVE = 10
print("M2: com a base ocupada, a consulta espera um tempo limitado e recebe 'a base está ocupada' (503); quem "
      "desistiu na fila não chama o modelo nem entra no registro; a espera na fila fica na execução")

# --------------------------------------------------------------------------- M6: o 👍/👎 na consulta certa
reg = Registro(TMP / "m6.sqlite")


@dataclasses.dataclass
class R:
    pergunta: str = "q"
    entregou: bool = True
    resposta: str = "1"
    citacao: dict | None = None
    motivo: str | None = None
    s: float | None = None
    chamadas: int = 1
    segundos: float = 1.0
    tipo: str = "numero"
    contexto: list = dataclasses.field(default_factory=list)
    controles: dict = dataclasses.field(default_factory=dict)
    gulosa: dict = dataclasses.field(default_factory=dict)
    explicacao: str = ""


id_a = reg.registrar(R(), "base-com-controles", "a@exemplo.com", "**1**")
id_b = reg.registrar(R(), "base-com-controles", "b@exemplo.com", "**1**")
id_b2 = reg.registrar(R(), "base-com-controles", "b@exemplo.com", "**1**")
candidatos = reg.textos()["**1**"]
assert sorted(c["id"] for c in candidatos) == [id_a, id_b, id_b2]
assert retorno.ligar(candidatos, "a@exemplo.com", "2999-01-01T00:00:00+00:00") == (id_a, False)
assert retorno.ligar(candidatos, "B@exemplo.com", "2999-01-01T00:00:00+00:00") == (id_b2, True)   # a mais nova, ambígua
assert retorno.ligar(candidatos, None, "2999-01-01T00:00:00+00:00")[1] is True
assert retorno.ligar([], "a@exemplo.com", "2999-01-01T00:00:00+00:00") == (None, False)
print("M6: com textos iguais, o e-mail de quem avaliou escolhe a consulta; se ainda sobrar mais de uma, a mais "
      "recente antes da avaliação, marcada como ambígua")

# ----------------------------------------------------------------------------------------- M7: gauge
texto = observabilidade.prometheus([{"variante": "v", "entregou": 1, "chamadas": 6, "segundos": 2.0, "motivo": None}],
                                   avaliacoes=[{"variante": "v", "nota": 1}])
assert "_total" not in texto and "# TYPE lastrea_consultas gauge" in texto and "counter" not in texto, texto
print("M7: as contagens do registro (que a retenção e a eliminação diminuem) são gauge, sem _total")

# ------------------------------------------------- A10 e M10: apagar uma pessoa não deixa o e-mail nos arquivos
for pid in ("p016", "p074", "p001"):
    assert perguntar(pid, EMAIL).status_code == 200
assert perguntar("p016", "  " + EMAIL.upper()).status_code == 200                       # o mesmo e-mail, escrito diferente
exportado = cliente.post("/admin/usuarios/exportar", headers=S, json={"email": EMAIL}).json()
assert len(exportado["consultas"]) == 4
r = cliente.post("/admin/usuarios/apagar", headers=S, json={"email": EMAIL, "confirmar": True}).json()
assert r["apagadas"] == 4 and "Open WebUI" in r["aviso"], r
manipulador.flush()
for arquivo in PRIVADO.rglob("*"):
    if arquivo.is_file():
        bruto = arquivo.read_bytes().lower()
        assert EMAIL.encode() not in bruto, f"o e-mail ficou em {arquivo.name}"
        assert perguntas["p074"].encode("utf-8").lower() not in bruto or arquivo.suffix == ".sqlite", arquivo.name
assert perguntas["p074"] not in LOG.read_text(encoding="utf-8")                        # o log não leva a pergunta
print("A10: depois de apagar, nenhum arquivo da pasta de dados guarda o e-mail (o banco passou pelo VACUUM, a "
      "auditoria tem o pseudônimo, o log e os eventos nunca o tiveram); o aviso lembra das conversas no chat")

# as funções da governança são as mesmas do terminal e do painel (M10)
reg2 = Registro(TMP / "m10.sqlite")
reg2.registrar(R(), "base-com-controles", "c@exemplo.com", "**1**")
assert governanca.exportar_titular(reg2, "C@exemplo.com", "terminal")["consultas"][0]["usuario"] == "c@exemplo.com"
assert governanca.apagar_titular(reg2, "c@exemplo.com", "terminal", confirmar=False) == {
    "email": "c@exemplo.com", "seriam_apagadas": 1, "apagadas": 0}
assert governanca.apagar_titular(reg2, "c@exemplo.com", "terminal", confirmar=True)["apagadas"] == 1
pol = governanca.politica()
assert governanca.aplicar_retencao(reg2, pol, "terminal", aplicar=False)["apagadas"] == 0
assert {a["acao"] for a in reg2.auditoria()} == {"exportar", "apagar"}
print("M10: exportar, apagar e reter são funções da governança, chamadas pelo terminal e pelo painel")

# as cópias do banco do chat: só as 3 mais novas ficam (cada uma tem as senhas e as conversas)
for _ in range(5):
    contas_do_chat.copiar(cfg.webui_db)
    time.sleep(0.01)
copias = sorted(cfg.webui_db.parent.glob("webui.db.copia-*"))
assert len(copias) == contas_do_chat.COPIAS_GUARDADAS == 3, copias
print("A10: das cópias do banco do chat feitas antes de trocar uma senha, só as 3 mais novas ficam")

# ---------------------------------------------------- B28: o exportar não grava onde o Git vê
saida_ruim = RAIZ / "dados_exportados_do_teste.json"
try:
    codigo = governanca.main(["exportar", "c@exemplo.com", "--saida", str(saida_ruim)])
except SystemExit as erro:
    codigo = erro.code
assert codigo not in (0, None) and not saida_ruim.exists(), codigo
saida_boa = TMP / "fora_do_repositorio.json"
assert governanca.main(["exportar", "c@exemplo.com", "--saida", str(saida_boa)]) == 0 and saida_boa.exists()
print("B28: o exportar recusa gravar dentro do repositório fora de lastrea/data (o Git veria os dados pessoais)")

# ------------------------------------------------- A9: dados corrompidos viram ok=False, não erro 500
gold = DADOS / "gold" / "unidades.jsonl"
linhas_gold = gold.read_text(encoding="utf-8").splitlines()
gold.write_text("\n".join(linhas_gold[:-1]) + "\n", encoding="utf-8")       # a gold cortada: falta uma unidade
(DADOS / "gold" / "embeddings.npy").unlink()                                # os vetores apagados
r = cliente.get("/admin/saude", headers=S)
assert r.status_code == 200, r.text[:300]
g = r.json()
falhas = {v["nome"]: v for v in g["verificacoes"] if not v["ok"]}
assert any("hash dos ids" in n for n in falhas) and any("vetor" in n for n in falhas), falhas
assert any(a["nivel"] == "crítico" and "verificação" in a["titulo"] for a in g["alertas"]), g["alertas"]
assert cliente.get("/metrics", headers=S).status_code == 200
v = governanca.verificacoes(governanca.ArmazenamentoLocal(DADOS))
assert not all(x["ok"] for x in v) and all(set(x) == {"camada", "nome", "ok", "detalhe"} for x in v)
gold.write_text("{ isto não é JSON\n", encoding="utf-8")                      # a gold ilegível
v = governanca.verificacoes(governanca.ArmazenamentoLocal(DADOS))
assert any(not x["ok"] and x["camada"] == "Gold" for x in v), v
print("A9: com a gold cortada ou ilegível e os vetores apagados, a Governança e o /metrics respondem 200, as "
      "verificações mostram ok=False e sai um alerta crítico")

logging.getLogger("lastrea").removeHandler(manipulador)
manipulador.close()
shutil.rmtree(TMP, ignore_errors=True)
print("tudo ok")
