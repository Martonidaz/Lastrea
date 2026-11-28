"""As Rodadas (doc 38c): uma etapa de estudo começa por um botão e termina sozinha, com 100% das chamadas gravadas.

1. o catálogo: uma lista fechada; cada comando aponta para um arquivo ou módulo que existe;
2. uma etapa que adia 2 chamadas na 1ª passada termina na 2ª, com 100%;
3. uma etapa que sai com erro sem adiar nada falha na 1ª passada (repetir não ajudaria);
4. o Ollama desligado: o supervisor o liga, espera responder e baixa o modelo que falta;
5. iniciar abre o supervisor separado e recusa uma segunda rodada; cancelar encerra;
6. as rotas do painel: a lista, começar (na auditoria), 404 fora da lista, 409 com uma rodando.
Sem rede e sem o Ollama de verdade: o Ollama e as etapas são dublês.
"""

import json
import os
import socket
import sys
import tempfile
import textwrap
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", message=".*httpx2.*")

from lastrea import paths
from lastrea.operations import rounds as rodadas

TMP = Path(tempfile.mkdtemp(prefix="rodadas-"))


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ---------------------------------------------------------------- 1. o catálogo
esperadas = {
    "estudo1_segundo",
    "estudo3_gerar",
    "estudo3_parafrases",
    "estudo3_segundo",
    "estudo3_responder",
    "estudo3_avaliar",
    "recaptura",
    "selic",
}
assert set(rodadas.CATALOGO) == esperadas, set(rodadas.CATALOGO) ^ esperadas
for etapa in rodadas.CATALOGO.values():
    assert etapa.rotulo and etapa.descricao, etapa.id
    assert all(isinstance(a, str) for a in etapa.argumentos), etapa.id
    if etapa.argumentos[0] == "-m":  # um módulo do pacote
        import importlib.util

        assert importlib.util.find_spec(etapa.argumentos[1]) is not None, etapa.argumentos
    else:  # um script do estudo, a partir da raiz
        assert (paths.RAIZ / etapa.argumentos[0]).is_file(), etapa.argumentos
assert "conferir" not in {a for e in rodadas.CATALOGO.values() for a in e.argumentos}  # o humano fica no terminal
assert rodadas.CATALOGO["estudo1_segundo"].progresso()[1] == 78  # o estrato A do estudo 1
print(f"catálogo: {len(esperadas)} etapas, cada uma com um comando que existe; a conferência humana fica de fora")

# ---------------------------------------------------------------- dublês: a etapa e o Ollama
diario = TMP / "diario.jsonl"
marca = TMP / "ja_rodou_uma_vez"
etapa_falsa = TMP / "etapa_falsa.py"
etapa_falsa.write_text(
    textwrap.dedent(f"""
    import sys
    from pathlib import Path
    diario, marca = Path({str(diario)!r}), Path({str(marca)!r})
    feitas = set(diario.read_text().split()) if diario.exists() else set()
    for chave in ("p1", "p2", "p3", "p4", "p5"):
        if chave in feitas:
            continue
        if not marca.exists() and chave in ("p2", "p4"):
            print(f"{{chave}}: a chamada falhou (recusada); fica para a próxima execução", flush=True)
            continue
        with diario.open("a") as f:
            f.write(chave + "\\n")
        print(f"{{chave}} ok", flush=True)
    marca.touch()
    """),
    encoding="utf-8",
)
etapa_com_erro = TMP / "etapa_com_erro.py"
etapa_com_erro.write_text(
    "import sys\nprint('falta o selo: rode estudo3.py selar antes')\nsys.exit(1)\n", encoding="utf-8"
)
etapa_lenta = TMP / "etapa_lenta.py"
etapa_lenta.write_text("import time\nprint('rodando', flush=True)\ntime.sleep(120)\n", encoding="utf-8")

ollama_falso = TMP / "ollama_falso.py"
estado_ollama = TMP / "ollama.json"
estado_ollama.write_text(json.dumps({"modelos": ["qwen2.5:3b"], "puxados": []}), encoding="utf-8")
ollama_falso.write_text(
    textwrap.dedent(f"""
    import json, sys
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from pathlib import Path
    ESTADO = Path({str(estado_ollama)!r})
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _json(self, obj):
            corpo = json.dumps(obj).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(corpo))); self.end_headers(); self.wfile.write(corpo)
        def do_GET(self):
            e = json.loads(ESTADO.read_text())
            if self.path == "/api/version": return self._json({{"version": "0.0-falso"}})
            if self.path == "/api/tags": return self._json({{"models": [{{"name": m}} for m in e["modelos"]]}})
            self.send_response(404); self.end_headers()
        def do_POST(self):
            pedido = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            e = json.loads(ESTADO.read_text())
            e["modelos"].append(pedido["model"]); e["puxados"].append(pedido["model"])
            ESTADO.write_text(json.dumps(e))
            self._json({{"status": "success"}})
    HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
    """),
    encoding="utf-8",
)


def catalogo_de_teste() -> dict:
    def contar():
        return (len(diario.read_text().split()) if diario.exists() else 0, 5)

    return {
        "falsa": rodadas.Etapa(
            "falsa", "Etapa falsa", "adia 2 chamadas na 1ª vez", (str(etapa_falsa),), contar, ("mistral:7b",)
        ),
        "com_erro": rodadas.Etapa("com_erro", "Com erro", "falta um pré-requisito", (str(etapa_com_erro),)),
        "lenta": rodadas.Etapa("lenta", "Lenta", "demora", (str(etapa_lenta),)),
    }


CATALOGO = catalogo_de_teste()
banco = rodadas.Banco(TMP / "rodadas.sqlite")
porta = porta_livre()
url = f"http://127.0.0.1:{porta}"
programa = (sys.executable, str(ollama_falso), str(porta))

# ---------------------------------------------------------------- 2 e 4. adia, retoma e termina; liga o Ollama e baixa o modelo
assert not rodadas.ollama_no_ar(url)
n = banco.criar("falsa", "teste@exemplo.com", CATALOGO["falsa"])
final = rodadas.executar(n, banco, CATALOGO, ollama=url, programa_ollama=programa, espera_ollama=30)
assert final["estado"] == "terminada" and final["passada"] == 2, final
assert diario.read_text().split() == ["p1", "p3", "p5", "p2", "p4"], diario.read_text()
assert CATALOGO["falsa"].progresso() == (5, 5)
e = json.loads(estado_ollama.read_text())
assert e["puxados"] == ["mistral:7b"], e  # só o que faltava
log = Path(final["log"]).read_text(encoding="utf-8")
assert "fica para a próxima execução" in log and "passada 2" in log and "o Ollama não respondia: liguei" in log, log
assert rodadas.ollama_no_ar(url)
print(
    "executar: o Ollama desligado foi ligado, o modelo que faltava baixado, e as 2 chamadas adiadas feitas na 2ª passada (100%)"
)

# de novo, com tudo pronto: uma passada só, nada a baixar
n = banco.criar("falsa", "teste@exemplo.com", CATALOGO["falsa"])
final = rodadas.executar(n, banco, CATALOGO, ollama=url, programa_ollama=programa, espera_ollama=30)
assert final["estado"] == "terminada" and final["passada"] == 1, final
assert json.loads(estado_ollama.read_text())["puxados"] == ["mistral:7b"]

# ---------------------------------------------------------------- 3. o erro de verdade não se repete
n = banco.criar("com_erro", "teste@exemplo.com", CATALOGO["com_erro"])
final = rodadas.executar(n, banco, CATALOGO, ollama=url, programa_ollama=programa)
assert final["estado"] == "falhou" and final["passada"] == 1 and final["codigo"] == 1, final
assert "falta o selo" in final["mensagem"], final
print(
    "executar: um erro sem chamada adiada (um pré-requisito faltando) falha na 1ª passada, com a última linha da saída"
)

# ---------------------------------------------------------------- 5. iniciar separado, uma por vez, cancelar
ambiente_antes = dict(os.environ)
n = rodadas.iniciar("lenta", "teste@exemplo.com", banco, CATALOGO)
try:
    for _ in range(100):
        if banco.ler(n)["estado"] == "rodando":
            break
        time.sleep(0.1)
    assert banco.ler(n)["estado"] == "rodando", banco.ler(n)
    try:
        rodadas.iniciar("falsa", "teste@exemplo.com", banco, CATALOGO)
        raise AssertionError("começou duas rodadas ao mesmo tempo")
    except rodadas.Ocupado as erro:
        assert "Lenta" in str(erro), str(erro)
finally:
    rodadas.cancelar(n, banco)
assert banco.ler(n)["estado"] == "cancelada" and banco.rodando() is None
assert dict(os.environ) == ambiente_antes
print("iniciar: o supervisor roda separado; uma segunda rodada espera a primeira; cancelar encerra")

# ---------------------------------------------------------------- a situação, para o painel
sit = {s["id"]: s for s in rodadas.situacao(banco, CATALOGO)}
assert sit["falsa"]["feitas"] == 5 and sit["falsa"]["total"] == 5 and sit["falsa"]["ultima"]["estado"] == "terminada"
assert sit["com_erro"]["ultima"]["estado"] == "falhou" and sit["lenta"]["ultima"]["estado"] == "cancelada"
assert all(isinstance(linha, str) for linha in sit["falsa"]["ultima"]["log_fim"])
print("situação: o progresso e a última rodada de cada etapa, com o fim do registro")

# ---------------------------------------------------------------- 6. as rotas
os.environ.update({"LASTREA_RODADAS_BANCO": str(TMP / "rotas.sqlite")})
from fastapi.testclient import TestClient

from lastrea.api import app as A
from lastrea.configuration import carregar

os.environ.update(
    {
        "LASTREA_BANCO": str(TMP / "queries.sqlite"),
        "LASTREA_OLLAMA": "http://127.0.0.1:9",
        "LASTREA_CHAVE_API_SHA256": __import__("hashlib").sha256(b"chave-das-rodadas").hexdigest(),
        "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
    }
)
estado = A.montar_estado(carregar(), reproducao=True)
cliente = TestClient(A.criar_app(estado), base_url="http://127.0.0.1:8000")
T = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': 'chave-das-rodadas'}).json()['token']}"}
r = cliente.get("/admin/rodadas", headers=T)
assert r.status_code == 200 and {s["id"] for s in r.json()["etapas"]} == esperadas and r.json()["rodando"] is None, (
    r.text
)
assert cliente.get("/admin/rodadas").status_code == 401
assert cliente.post("/admin/rodadas/rm_rf", headers=T).status_code == 404
# uma rodada rodando: a segunda espera (409); cancelar pelo painel
das_rotas = rodadas.Banco()
assert das_rotas.arquivo == TMP / "rotas.sqlite"
ocupada = das_rotas.criar("selic", "outra@exemplo.com", rodadas.CATALOGO["selic"])
das_rotas.atualizar(ocupada, estado="rodando")
r = cliente.post("/admin/rodadas/estudo3_avaliar", headers=T)
assert r.status_code == 409 and "Atualizar a Selic" in r.json()["erro"], r.text
r = cliente.post(f"/admin/rodadas/cancelar/{ocupada}", headers=T)
assert r.status_code == 200 and r.json()["estado"] == "cancelada", r.text
# começar de verdade: o avaliar do estudo 3, sem o selo (numa pasta vazia), falha na 1ª passada, com o motivo
os.environ["LASTREA_ESTUDO3_PASTA"] = str(TMP / "estudo3_vazio")
r = cliente.post("/admin/rodadas/estudo3_avaliar", headers=T)
assert r.status_code == 200, r.text
n = r.json()["n"]
for _ in range(300):
    if das_rotas.ler(n)["estado"] in rodadas.ESTADOS_FINAIS:
        break
    time.sleep(0.1)
final = das_rotas.ler(n)
assert final["estado"] == "falhou" and final["passada"] == 1 and final["quem"], final
acoes = [a["acao"] for a in estado.registro.auditoria(50)]
assert "rodada_iniciada" in acoes and "rodada_cancelada" in acoes, acoes
print(
    "rotas: a lista (401 sem sessão), 404 fora da lista, 409 com uma rodando, cancelar, e uma rodada de verdade "
    "que falha sem o selo; começar e cancelar ficam na auditoria"
)
print("tudo ok")
