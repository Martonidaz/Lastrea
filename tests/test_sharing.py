"""O compartilhamento pela internet (lastrea/operations/sharing e o passo 4 com --publico), sem internet e sem o
cloudflared de verdade:

    python tests/test_sharing.py          (em C:\\Lastrea\\lastrea, a pasta do repositório)

  1. o código de leitura: só o hash fica gravado; vale até vencer ou até ser apagado (lastrea/admin_panel/read_only.py);
  2. a API: a sessão de leitura vê os dados sem e-mails nem nomes e recebe 403 em toda ação que muda algo;
  3. a vitrine (lastrea/admin_panel/showcase.py): pelo link público só passa o que o painel de leitura usa; a entrada com a
     senha do administrador ou com a chave da API é recusada, o chat (/v1) e o /metrics não existem;
  4. o túnel (lastrea/operations/comum.abrir_tunel), com um dublê do cloudflared que escreve um endereço trycloudflare.com;
  5. o chat público: o endereço do túnel entra no WEBUI_URL e no CORS do Open WebUI;
  6. no navegador (se houver o Playwright): o link #leitura= abre o painel com o aviso de só leitura, sem os botões
     que mudam algo e sem nenhum e-mail na tela.
Termina em "tudo ok"."""
import asyncio
import contextlib
import hashlib
import json
import os
import re
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import warnings
from pathlib import Path
from lastrea import paths

warnings.filterwarnings("ignore", message=".*httpx2.*")
RAIZ = paths.RAIZ                                           # a raiz do repositório (lastrea.paths, doc 38)
TMP = Path(tempfile.mkdtemp(prefix="compartilhar-"))
CHAVE = "tcc-chave-do-teste-de-compartilhar"
os.environ.update({"LASTREA_BANCO": str(TMP / "dados" / "queries.sqlite"), "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
                   "LASTREA_OLLAMA": "http://127.0.0.1:9", "LASTREA_LOGS": str(TMP / "dados"),
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest()})
for nome in ("LASTREA_PORTA", "PLATAFORMA_PORTA", "LASTREA_PAINEL_LINK"):
    os.environ.pop(nome, None)

import bcrypt  # noqa: E402
import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from lastrea.operations import common as comum  # noqa: E402
from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.chat import open_webui  # noqa: E402
from lastrea.configuration import carregar  # noqa: E402
from lastrea.governance import pseudonimo  # noqa: E402
from lastrea.admin_panel import read_only as leitura, showcase as vitrine  # noqa: E402

EMAIL = "colega@exemplo.com"
RE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

# ------------------------------------------------------------------------------------------- 1. o código
DADOS = TMP / "dados"
codigo = "codigo-de-leitura-do-teste"
arquivo = leitura.gravar(DADOS, codigo, horas=1)
assert codigo not in arquivo.read_text(encoding="utf-8")                    # só o hash
assert leitura.conferir(DADOS, codigo) and not leitura.conferir(DADOS, "outro") and not leitura.conferir(DADOS, "")
assert not leitura.conferir(DADOS, codigo, agora=time.time() + 2 * 3600)  # venceu
m = leitura.mascarar({"usuario": EMAIL, "texto": f"pergunta de {EMAIL}", "contas": [{"email": EMAIL, "nome": "Ana", "papel": "user"}],
                      "quem": {"nome": "visitante (só leitura)", "email": None, "como": "leitura", "papel": "leitor"}})
assert EMAIL not in json.dumps(m) and m["usuario"] == pseudonimo(EMAIL) and m["contas"][0]["nome"] == leitura.OCULTO
assert m["quem"]["nome"] == "visitante (só leitura)"
print("código de leitura: só o hash gravado, vence com o tempo; a máscara troca e-mails por pseudônimos e esconde nomes")

# --------------------------------------------------------------------------------------- 2. a API
with contextlib.closing(sqlite3.connect(TMP / "webui.db")) as con, con:
    con.executescript('CREATE TABLE "user" (id VARCHAR, name VARCHAR, email VARCHAR, role VARCHAR, created_at BIGINT, '
                      'last_active_at BIGINT); CREATE TABLE auth (id VARCHAR, email VARCHAR, password TEXT, '
                      'active BOOLEAN, mfa JSON, session_stamp TEXT);')
    for uid, nome, email, papel in (("u1", "Daniel", "admin@exemplo.com", "admin"), ("u2", "Colega", EMAIL, "user")):
        con.execute('INSERT INTO "user" VALUES (?,?,?,?,?,?)', (uid, nome, email, papel, 1760000000, 1760000000))
        con.execute("INSERT INTO auth VALUES (?,?,?,1,NULL,?)",
                    (uid, email, bcrypt.hashpw(b"senha-do-admin", bcrypt.gensalt(rounds=4)).decode(), "c-" + uid))
estado = modulo_app.montar_estado(carregar(), reproducao=True)
from lastrea.operations import services as servicos  # noqa: E402
estado.servicos = servicos.Servicos(estado, tem_ollama=lambda: False)     # como o start.py sobe: com os botões (ADR-0018)
api = modulo_app.criar_app(estado)
cliente = TestClient(api, base_url="http://127.0.0.1:8000")
H = {"Authorization": f"Bearer {CHAVE}", "X-OpenWebUI-User-Email": EMAIL}
perguntas = [json.loads(x)["pergunta"] for x in (paths.EXPERIMENTO / "dados/laboratorio/perguntas.jsonl")
             .read_text(encoding="utf-8").splitlines()[:3]]
for p in perguntas:
    assert cliente.post("/perguntar", headers=H, json={"pergunta": p}).status_code == 200

r = cliente.post("/admin/entrar", json={"leitura": codigo})
assert r.status_code == 200 and r.json()["papel"] == "leitor", r.text
L = {"Authorization": "Bearer " + r.json()["token"]}
assert cliente.get("/admin/estado", headers=L).json()["quem"]["papel"] == "leitor"
for caminho in ("/admin/consultas", "/admin/usuarios", "/admin/metricas", "/admin/auditoria", "/admin/saude",
                "/admin/componentes", "/admin/avaliacoes"):
    r = cliente.get(caminho, headers=L)
    assert r.status_code == 200 and not RE_EMAIL.search(r.text), (caminho, RE_EMAIL.findall(r.text)[:3])
consultas = cliente.get("/admin/consultas", headers=L).json()["consultas"]
assert consultas and all(c["usuario"] == pseudonimo(EMAIL) for c in consultas)
ident = consultas[0]["id"]
assert not RE_EMAIL.search(cliente.get(f"/admin/consultas/{ident}", headers=L).text)
assert all(c["nome"] == leitura.OCULTO for c in cliente.get("/admin/usuarios", headers=L).json()["contas"])
for caminho, corpo in (("/admin/usuarios/senha-provisoria", {"email": EMAIL}), ("/admin/usuarios/exportar", {"email": EMAIL}),
                       ("/admin/usuarios/apagar", {"email": EMAIL, "confirmar": True}), ("/admin/retencao", {"aplicar": True}),
                       ("/admin/servicos/ollama/ligar", None), ("/admin/servicos/modo/execucao", None)):
    r = cliente.post(caminho, headers=L, json=corpo)
    assert r.status_code == 403 and "leitura" in r.json()["error"]["message"], (caminho, r.text)
assert estado.registro.contar() == 3                                         # nada foi apagado
assert cliente.post("/admin/entrar", json={"leitura": "errado"}).status_code == 401
leitura.apagar(DADOS)
assert cliente.post("/admin/entrar", json={"leitura": codigo}).status_code == 401   # fechado o link, não vale mais
leitura.gravar(DADOS, codigo, horas=1)
print("API: a sessão de leitura vê consultas, usuários, métricas, auditoria e saúde sem nenhum e-mail; as ações "
      "que mudam algo (os serviços também) respondem 403; código errado ou apagado não entra")

# ------------------------------------------------------------------------------------- 3. a vitrine
assert vitrine.permitido("GET", "/admin") and vitrine.permitido("GET", "/admin/consultas/12")
assert vitrine.permitido("POST", "/admin/entrar", b'{"leitura": "x"}') and vitrine.permitido("POST", "/admin/sair")
for metodo, caminho, corpo in (("GET", "/v1/models", b""), ("POST", "/v1/chat/completions", b"{}"), ("GET", "/metrics", b""),
                               ("POST", "/perguntar", b"{}"), ("GET", "/fontes", b""), ("GET", "/admin/estatico/rotas.py", b""),
                               ("POST", "/admin/entrar", b'{"chave": "x"}'), ("POST", "/admin/entrar", b'{"email": "a", "senha": "b"}'),
                               ("POST", "/admin/entrar", b'{"leitura": "x", "chave": "y"}'), ("POST", "/admin/entrar", b"lixo"),
                               ("POST", "/admin/usuarios/apagar", b"{}"), ("POST", "/admin/retencao", b"{}"),
                               ("DELETE", "/admin/consultas/1", b""), ("GET", "/admin/../v1/models", b"")):
    assert not vitrine.permitido(metodo, caminho, corpo), (metodo, caminho, corpo)

vit = TestClient(vitrine.criar_vitrine("http://127.0.0.1:8000", transport=httpx.ASGITransport(app=api)))
pagina = vit.get("/admin")
assert pagina.status_code == 200 and "content-security-policy" in pagina.headers and "aviso-leitura" in pagina.text
assert vit.get("/admin/estatico/panel.js").status_code == 200
assert vit.post("/admin/entrar", json={"chave": CHAVE}).status_code == 403              # nem com a chave certa
assert vit.post("/admin/entrar", json={"email": "admin@exemplo.com", "senha": "senha-do-admin"}).status_code == 403
assert vit.get("/v1/models", headers={"Authorization": f"Bearer {CHAVE}"}).status_code == 404
assert vit.get("/metrics", headers={"Authorization": f"Bearer {CHAVE}"}).status_code == 404
r = vit.post("/admin/entrar", json={"leitura": codigo})
assert r.status_code == 200 and r.json()["papel"] == "leitor"
V = {"Authorization": "Bearer " + r.json()["token"]}
r = vit.get("/admin/consultas", headers=V)
assert r.status_code == 200 and not RE_EMAIL.search(r.text) and len(r.json()["consultas"]) == 3
assert vit.post("/admin/usuarios/apagar", headers=V, json={"email": EMAIL, "confirmar": True}).status_code == 404
assert vit.post("/admin/servicos/ollama/ligar", headers=V).status_code == 404       # pelo link público, nem chega à API
lin = vit.get("/admin/linhagem", headers={**V, "Accept-Encoding": "gzip"})
assert lin.status_code == 200 and lin.headers.get("content-encoding") == "gzip" and len(lin.json()["perguntas"]) == 106
fora = TestClient(vitrine.criar_vitrine("http://127.0.0.1:9"))                         # a Lastrea desligada
assert fora.get("/admin").status_code == 503
print("vitrine: só passam a página e as leituras; a entrada só com o código de leitura (a senha do administrador e "
      "a chave são recusadas); /v1, /metrics e as ações não existem; a linhagem vai comprimida")

# ---------------------------------------------------------------------------------------- 4. o túnel
duble = TMP / "cloudflared_falso.py"
duble.write_text("import sys, time\n"
                 "print('INF Requesting new quick Tunnel on trycloudflare.com...', file=sys.stderr, flush=True)\n"
                 "print('INF |  https://palavras-de-teste-123.trycloudflare.com  |', file=sys.stderr, flush=True)\n"
                 "time.sleep(60)\n", encoding="utf-8")
p, endereco = comum.abrir_tunel(8010, TMP / "dados" / "tunel.log", espera=20, programa=[sys.executable, str(duble)])
assert endereco == "https://palavras-de-teste-123.trycloudflare.com" and p.poll() is None
comum.fechar(p)
assert p.poll() is not None and "trycloudflare" in (TMP / "dados" / "tunel.log").read_text(encoding="utf-8")
mudo = TMP / "cloudflared_mudo.py"
mudo.write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
try:
    comum.abrir_tunel(8010, TMP / "dados" / "tunel.log", espera=1, programa=[sys.executable, str(mudo)])
    raise AssertionError("o túnel mudo deveria parar")
except SystemExit as erro:
    assert "não abriu" in str(erro)
antes = os.environ.pop("PATH", "")
os.environ["PATH"] = str(TMP)                                                  # sem cloudflared no PATH
try:
    if not any(c.exists() for c in comum.CLOUDFLARED_WINDOWS):
        try:
            comum.achar_cloudflared()
            raise AssertionError("deveria pedir para instalar")
        except SystemExit as erro:
            assert comum.INSTALAR_CLOUDFLARED in str(erro)
finally:
    os.environ["PATH"] = antes
print("túnel: o endereço trycloudflare.com é lido do cloudflared; sem endereço em tempo, para; sem o programa, diz "
      "como instalar")

# ------------------------------------------------------------------------------------- 5. o chat público
amb = open_webui.ambiente(TMP / "nao-existe.env", publico="https://palavras-de-teste-123.trycloudflare.com/")
assert amb["WEBUI_URL"] == "https://palavras-de-teste-123.trycloudflare.com"
assert "https://palavras-de-teste-123.trycloudflare.com" in amb["CORS_ALLOW_ORIGIN"].split(";")
assert "http://127.0.0.1:3000" in amb["CORS_ALLOW_ORIGIN"].split(";") and "*" not in amb["CORS_ALLOW_ORIGIN"].split(";")
print("chat público: o endereço do túnel entra no WEBUI_URL e no CORS (sem '*')")

# ---------------------------------------------------------------------------- 6. no navegador (opcional)
try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    sync_playwright = None
if sync_playwright is None:
    print("navegador: pulado (sem o Playwright)")
else:
    import uvicorn

    def porta_livre() -> int:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]

    def subir(app, porta):
        servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=porta, log_level="warning"))
        threading.Thread(target=servidor.run, daemon=True).start()
        while not servidor.started:
            time.sleep(0.05)
        return servidor

    p_api, p_vit = porta_livre(), porta_livre()
    s_api = subir(api, p_api)
    s_vit = subir(vitrine.criar_vitrine(f"http://127.0.0.1:{p_api}"), p_vit)
    with sync_playwright() as pw:
        navegador = pw.chromium.launch()
        pagina = navegador.new_page()
        erros = []
        pagina.on("console", lambda msg: erros.append(msg.text) if msg.type == "error" else None)
        pagina.goto(f"http://127.0.0.1:{p_vit}/admin#leitura={codigo}")
        expect(pagina.locator("#aviso-leitura")).to_be_visible()
        assert "leitura=" not in pagina.url                                     # o código sai da barra de endereço
        pagina.click("#abas button[data-aba=governanca]")                      # Governança › Usuários e acesso
        pagina.click("#subabas button[data-parte=usuarios]")
        expect(pagina.locator("#parte-usuarios")).to_be_visible()
        pagina.wait_for_timeout(500)
        assert pagina.locator("[data-senha]:visible").count() == 0 and pagina.locator("[data-titular]:visible").count() == 0
        pagina.click("#subabas button[data-parte=dados-pessoais]")              # Governança › Dados pessoais
        expect(pagina.locator("#parte-dados-pessoais")).to_be_visible()
        pagina.wait_for_timeout(300)
        assert pagina.locator("#form-titular:visible").count() == 0
        pagina.click("#abas button[data-aba=operacao]")                        # Operação › Serviços (ADR-0018)
        pagina.click("#subabas button[data-parte=servicos]")
        expect(pagina.locator("#componentes .componente")).to_have_count(5)
        botoes = pagina.locator("#componentes [data-servico]")              # os botões dos serviços: escondidos
        assert botoes.count() > 0 and pagina.locator("#componentes [data-servico]:visible").count() == 0
        expect(pagina.locator("#saude [data-servico]:visible")).to_have_count(4)     # a saúde no cabeçalho: à vista
        expect(pagina.locator("#ir-fluxo")).to_be_hidden()
        corpo = pagina.inner_text("body")
        assert not RE_EMAIL.search(corpo), RE_EMAIL.findall(corpo)[:3]
        assert not [e for e in erros if "Content Security Policy" in e], erros
        navegador.close()
    s_vit.should_exit = s_api.should_exit = True
    print("navegador: o link #leitura= entra sozinho, mostra o aviso de só leitura, esconde os botões que mudam algo (os dos serviços também) "
          "e não mostra nenhum e-mail")

print("tudo ok")
