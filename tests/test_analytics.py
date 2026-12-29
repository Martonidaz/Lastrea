"""Testes do Analytics da Linhagem (22/11, pedidos do Daniel): o que o engenheiro vê e baixa.

    python tests/test_analytics.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; ~15 s; sem o Ollama)

  1. a CPU e a memória de cada chamada ao modelo: o `Gravador` do analítico mede os processos do Ollama antes e
     depois da chamada (psutil). Com um medidor falso: 2 s de CPU numa chamada de 1 s, numa máquina de 4 núcleos, é
     50% da máquina; sem medidor (psutil ausente, ou o Ollama não achado), os campos ficam None e a resposta passa
     igual;
  2. o tempo de uma pergunta no experimento (a seção 3.3 do texto: "143 s em média, 57% deles na leitura do
     contexto"): das chamadas gravadas (frozen_experiment/dados/bronze/respostas.jsonl, só lido), 142,6 s =
     81,1 (leitura) + 35,0 (geração) + 26,5 (outros), nas 106 perguntas com as 7 chamadas;
  3. a exportação de um gráfico em CSV (com ; e vírgula decimal, que o Excel em português abre direto), XLSX e PDF:
     o mesmo conteúdo nos três; um texto que começa com "=" sai como texto, e não como fórmula (a injeção de fórmulas
     no Excel); os limites (formato desconhecido, linhas demais) dão 400;
  4. a rota POST /admin/analytics/exportar: sem a sessão, 401; com ela, o arquivo, com o nome tirado do título.
Termina em "tudo ok".
"""

import csv
import hashlib
import io
import os
import sys
import tempfile
from pathlib import Path

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
TMP = Path(tempfile.mkdtemp(prefix="analytics-"))
CHAVE = "tcc-chave-so-do-teste-do-analytics"
os.environ.update(
    {
        "LASTREA_BANCO": str(TMP / "queries.sqlite"),
        "LASTREA_EVENTOS": str(TMP / "events.jsonl"),
        "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
        "LASTREA_OLLAMA": "http://127.0.0.1:9",
        "LASTREA_LOGS": str(TMP / "data"),
        "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
    }
)
sys.dont_write_bytecode = True

import openpyxl  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.configuration import carregar  # noqa: E402
from lastrea.observability import export as exportar  # noqa: E402
from lastrea.observability import timing as tempos  # noqa: E402
from lastrea.serving import analytics as analitico  # noqa: E402

# ---------------------------------------------------------------- 1. a CPU e a memória de cada chamada
leituras = iter(
    [{"cpu_s": 10.0, "memoria_mb": 2000.0, "nucleos": 4}, {"cpu_s": 12.0, "memoria_mb": 2300.0, "nucleos": 4}]
)
relogio = iter([100.0, 101.0])
resposta = {
    "message": {"content": '{"status": "RESPONDE"}'},
    "prompt_eval_count": 1900,
    "eval_count": 30,
    "prompt_eval_duration": 700_000_000,
    "eval_duration": 200_000_000,
}
g = analitico.Gravador(lambda *a: resposta, medir=lambda: next(leituras), relogio=lambda: next(relogio))
assert g("sistema", "usuario", 0.0, 2026) is resposta  # a resposta passa sem mudança
c = g.chamadas[0]
assert c["segundos"] == 1.0 and c["cpu_s"] == 2.0 and c["cpu_pct"] == 50.0 and c["memoria_mb"] == 2300.0, c
assert c["tokens_lidos"] == 1900 and c["leitura_s"] == 0.7 and c["geracao_s"] == 0.2
g2 = analitico.Gravador(lambda *a: resposta, medir=lambda: None)  # sem o psutil, ou sem o Ollama achado
g2("s", "u", 0.7, 2027)
assert g2.chamadas[0]["cpu_pct"] is None and g2.chamadas[0]["memoria_mb"] is None and g2.chamadas[0]["segundos"] >= 0
assert analitico.medir_ollama() is None or set(analitico.medir_ollama()) == {"cpu_s", "memoria_mb", "nucleos"}
print("cpu: a CPU (em % da máquina) e a memória do Ollama em cada chamada; sem o medidor, None, e a resposta igual")

# 29/11 (ensaio para a defesa): no Windows, o Ollama 0.40.6 roda o modelo num processo filho chamado
# "llama-server.exe" (2.329 MB no notebook), e não "ollama runner". Pelo nome, o medidor só achava o servidor HTTP
# (52 MB) e mostrava 0% a 2% de CPU numa resposta de 90 s. Agora ele soma cada processo "ollama" e todos os filhos
# dele, sem depender do nome do filho, e cada processo uma vez só (a bandeja é mãe do servidor, que também é achado
# pelo nome). Um processo sem relação com o Ollama não entra.
from types import SimpleNamespace  # noqa: E402

import psutil  # noqa: E402


class Processo:  # um processo de mentira, com o que o medidor lê do psutil
    def __init__(self, pid, nome, cpu_s, mb, filhos=()):
        self.pid, self.info, self.cpu_s, self.mb, self.filhos = pid, {"name": nome}, cpu_s, mb, list(filhos)

    def cpu_times(self):
        return SimpleNamespace(user=self.cpu_s, system=0.0)

    def memory_info(self):
        return SimpleNamespace(rss=self.mb * 2**20)

    def children(self, recursive=False):
        if not recursive:
            return list(self.filhos)
        return [d for f in self.filhos for d in (f, *f.children(recursive=True))]


modelo = Processo(14988, "llama-server.exe", 18.75, 2329)  # quem carrega e roda o qwen2.5:3b
servidor = Processo(9996, "ollama.exe", 44.25, 52, [modelo])  # o ollama serve (a API HTTP)
bandeja = Processo(9000, "ollama app.exe", 1.0, 30, [servidor])  # o ícone da bandeja do Windows
outro = Processo(1234, "python.exe", 99.0, 500)  # sem relação com o Ollama
listar_de_verdade = psutil.process_iter
psutil.process_iter = lambda *a, **k: iter([bandeja, servidor, modelo, outro])
try:
    medida = analitico.medir_ollama()
finally:
    psutil.process_iter = listar_de_verdade
assert medida is not None and medida["memoria_mb"] == 30 + 52 + 2329, medida  # 2.411 MB, cada processo uma vez
assert medida["cpu_s"] == 1.0 + 44.25 + 18.75, medida  # 64 s de CPU: o llama-server entra
print("cpu: o processo filho que roda o modelo (llama-server) entra na conta, cada processo uma vez só")

# ---------------------------------------------------------------- 2. o tempo de uma pergunta no experimento
t = tempos.do_experimento(paths.EXPERIMENTO / "dados/bronze/respostas.jsonl")
assert t["perguntas"] == 106 and t["chamadas_por_pergunta"] == 7, t
assert (round(t["media_s"], 1), round(t["leitura_s"], 1), round(t["geracao_s"], 1), round(t["outros_s"], 1)) == (
    142.6,
    81.1,
    35.0,
    26.5,
), t
assert (
    round(t["fracao_leitura"] * 100) == 57 and round(t["ollama_s"], 1) == 116.6 and round(t["conexao_s"], 1) == 25.9
), t
assert abs(t["media_s"] - (t["leitura_s"] + t["geracao_s"] + t["outros_s"])) < 1e-9
print("tempo: 142,6 s por pergunta = 81,1 (leitura, 57%) + 35,0 (geração) + 26,5 (outros, quase só a conexão: 25,9)")

# ---------------------------------------------------------------- 3. CSV, XLSX e PDF
colunas = ["cobertura", "risco pela consistência", "nota"]
linhas = [[0.5, 0.25, "=1+1"], [1.0, 0.375, "certa"]]
arq, tipo, nome = exportar.exportar("csv", "Risco e cobertura (41 respostas)", colunas, linhas)
assert (
    tipo.startswith("text/csv")
    and nome == "risco-e-cobertura-41-respostas.csv"
    and arq.startswith("\ufeff".encode("utf-8"))
)
lido = list(csv.reader(io.StringIO(arq.decode("utf-8-sig")), delimiter=";"))
assert lido == [colunas, ["0,5", "0,25", "'=1+1"], ["1", "0,375", "certa"]], lido  # sem fórmula
arq, tipo, nome = exportar.exportar("xlsx", "Risco e cobertura (41 respostas)", colunas, linhas)
assert nome.endswith(".xlsx") and "spreadsheetml" in tipo
folha = openpyxl.load_workbook(io.BytesIO(arq)).active
assert [c.value for c in folha[1]] == colunas and folha["A2"].value == 0.5 and folha["B3"].value == 0.375
assert folha["C2"].value == "=1+1" and folha["C2"].data_type == "s", (folha["C2"].value, folha["C2"].data_type)  # texto
arq, tipo, nome = exportar.exportar("pdf", "Risco e cobertura (41 respostas)", colunas, linhas)
assert arq.startswith(b"%PDF") and tipo == "application/pdf" and nome.endswith(".pdf")
for errado in (
    ("doc", colunas, linhas),
    ("csv", [], linhas),
    ("csv", colunas, [[1, 2, 3]] * 5001),
    ("csv", colunas, [[1, 2]]),
):
    try:
        exportar.exportar(errado[0], "x", errado[1], errado[2])
        raise AssertionError(f"aceitou {errado[0]} com {len(errado[1])} colunas e {len(errado[2])} linhas")
    except ValueError:
        pass
# 22/11: um verdadeiro ou falso (a coluna "piloto" do console SQL) e um texto longo (o de uma fonte) também saem
arq, _, _ = exportar.exportar("csv", "x", ["piloto", "texto"], [[True, "a" * 4000], [False, None]])
assert list(csv.reader(io.StringIO(arq.decode("utf-8-sig")), delimiter=";"))[1:] == [["sim", "a" * 4000], ["não", ""]]
arq, _, _ = exportar.exportar("xlsx", "x", ["piloto"], [[True]])
assert openpyxl.load_workbook(io.BytesIO(arq)).active["A2"].value is True
assert exportar.exportar("pdf", "x", ["piloto"], [[True]])[0].startswith(b"%PDF")
print('exportar: CSV (; e vírgula decimal), XLSX e PDF com o mesmo conteúdo; o "=" sai como texto; os limites')

# ---------------------------------------------------------------- 4. a rota
estado = modulo_app.montar_estado(carregar(), reproducao=True)
cliente = TestClient(modulo_app.criar_app(estado), base_url="http://127.0.0.1:8000")
corpo = {"formato": "xlsx", "titulo": "O tempo de cada chamada", "colunas": colunas, "linhas": linhas}
assert cliente.post("/admin/analytics/exportar", json=corpo).status_code == 401
S = {"Authorization": f"Bearer {cliente.post('/admin/entrar', json={'chave': CHAVE}).json()['token']}"}
r = cliente.post("/admin/analytics/exportar", json=corpo, headers=S)
assert r.status_code == 200 and r.content.startswith(b"PK"), r.text[:200]
assert r.headers["content-disposition"] == 'attachment; filename="o-tempo-de-cada-chamada.xlsx"', r.headers
assert cliente.post("/admin/analytics/exportar", json={**corpo, "formato": "exe"}, headers=S).status_code == 400
r = cliente.get("/admin/analytics/tempo", headers=S)
assert r.status_code == 200 and round(r.json()["media_s"], 1) == 142.6, r.text[:200]
print("rota: 401 sem a sessão; o arquivo com o nome do título; 400 num formato desconhecido; o tempo do experimento")


# 28/11 (revisão para a defesa): no modo demonstração a resposta vem gravada e o Ollama não trabalha. Mesmo com o
# Ollama aberto (o caso da apresentação), a CPU e a memória dessa consulta ficam None ("não foram medidas"), e não
# o consumo do Ollama parado, que seria um número sem relação com a resposta.
class OllamaParado:  # um processo "ollama" de mentira, como o psutil o vê com o Ollama do Windows aberto
    info = {"name": "ollama.exe"}
    pid = 4242

    def children(self, recursive=False):  # parado: sem o processo filho do modelo
        return []

    def cpu_times(self):
        return SimpleNamespace(user=5.0, system=1.0)

    def memory_info(self):
        return SimpleNamespace(rss=147 * 2**20)


listar_de_verdade = psutil.process_iter
psutil.process_iter = lambda *a, **k: iter([OllamaParado()])
assert analitico.medir_ollama() is not None, "o processo de mentira tem de ser achado"
try:
    r = cliente.post(
        "/perguntar",
        headers={"Authorization": f"Bearer {CHAVE}"},
        json={"pergunta": "Qual a taxa de custódia anual cobrada pela B3 no Tesouro Direto?"},
    )
    assert r.status_code == 200, r.text[:200]
    ultima = cliente.get("/admin/consultas?n=1", headers=S).json()
    num = (ultima.get("consultas") or ultima)[0]["id"]
    chamadas = cliente.get(f"/admin/fluxo/analitico?consulta={num}", headers=S).json()["analitico"]["chamadas"]
    assert chamadas and all(c["cpu_pct"] is None and c["memoria_mb"] is None for c in chamadas), chamadas[:1]
finally:
    psutil.process_iter = listar_de_verdade
print("demonstração: com o Ollama aberto, a CPU e a memória das chamadas gravadas ficam como não medidas")
print("tudo ok")
