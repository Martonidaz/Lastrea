r"""R1: a recaptura diária das quatro fontes (academic/docs/18, seção 8.7). Responde a "as fontes são estáticas".

Na raiz do repositório, no notebook (a nuvem não alcança os sites):

  python lastrea\layers\recapture\recapture.py              # baixa, compara, grava o histórico e avisa
  python lastrea\layers\recapture\recapture.py --frescor    # só o alerta de frescor (sem baixar)
  powershell -ExecutionPolicy Bypass -File lastrea\layers\recapture\schedule.ps1   # agenda todo dia (o Daniel decide)

O que faz, para cada fonte do manifesto congelado (lastrea/frozen_experiment/dados/bronze/manifesto.jsonl):
  1. baixa o endereço oficial e calcula o SHA-256;
  2. se o SHA-256 é o congelado, não há o que fazer: a fonte não mudou;
  3. se mudou, guarda o arquivo em capturas/AAAA-MM-DD/ e refaz Bronze e Silver dessa fonte numa pasta de
     trabalho, com os MESMOS extratores e conectores do experimento (base.ingerir e base.construir_silver), e
     compara unidade por unidade com a Silver congelada: alterada, nova ou removida;
  4. grava duas tabelas Delta no histórico do lakehouse (lastrea/layers/lakehouse/historico/), em modo de acréscimo, uma versão
     por execução: recaptura_fontes (o que foi baixado) e recaptura_quarentena (as unidades que mudaram e, por
     isso, ficam em quarentena até nova conferência: a base continua servindo a versão conferida, e o alerta diz
     que ela pode estar desatualizada);
  5. o alerta de frescor: uma fonte sem captura bem-sucedida há mais de 2 dias.

Só LÊ a pasta frozen_experiment/; grava em data/recapture/ e no histórico do lakehouse (data/lakehouse/history). Fora do Git: capturas/
(os arquivos baixados que mudaram: a prova do que o site publicou naquele dia, NÃO se regenera), trabalho/ (rascunho,
regenerável) e o histórico (layers/lakehouse/README.md). Testes: tests/test_recapture.py (sem rede: o download é trocado por arquivos locais).
"""

import argparse
import hashlib
import http.client
import json
import re
import shutil
import sys
import urllib.error
import urllib.request
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pyarrow as pa
from deltalake import write_deltalake

from lastrea import paths
from lastrea.frozen import base  # o base.py congelado: só leitura
from lastrea.layers.lakehouse import delta_table as tabela_delta  # a leitura sem o sistema de arquivos do deltalake

AQUI = paths.RECAPTURA  # data/recapture: capturas/, trabalho/ e validators.json (fora do Git)
DADOS = paths.EXPERIMENTO / "dados"
TABELAS = paths.LAKEHOUSE / "history"  # o histórico: não se regenera (lakehouse/README.md)
DIAS_DE_FRESCOR = 2


def agora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def sha_texto(u: dict) -> str:
    """O que a conferência olhou numa unidade: o título, a seção e o texto."""
    return hashlib.sha256(f"{u.get('titulo')}\n{u.get('secao')}\n{u.get('texto')}".encode()).hexdigest()


def manifesto_congelado() -> dict[str, dict]:
    """A entrada vigente de cada fonte (a última do manifesto), como a Silver congelada usou."""
    vigentes = {}
    for m in base.ler_jsonl(DADOS / "bronze" / "manifesto.jsonl"):
        vigentes[m["fonte"]] = m
    return vigentes


def baixar_http(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Lastrea; recaptura diaria; TCC)"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


# ------------------------------------------------------------------ TCC 20: o GET condicional (RFC 9110, seção 13.1)
# As quatro fontes não avisam quando mudam (não há webhook): a recaptura pergunta todo dia. Para não baixar de novo
# um arquivo igual, ela guarda os validadores da última resposta (o ETag e o Last-Modified) e manda o GET condicional
# (If-None-Match, If-Modified-Since); se nada mudou, o site responde 304 (Not Modified), sem o arquivo. O 304 conta
# como captura (a fonte continua fresca), com o SHA-256 da última vez. Os validadores ficam fora do Git.
VALIDADORES = AQUI / "validators.json"


def cabecalhos_condicionais(v: dict | None) -> dict:
    cab = {}
    if v and v.get("etag"):
        cab["If-None-Match"] = v["etag"]
    if v and v.get("last_modified"):
        cab["If-Modified-Since"] = v["last_modified"]
    return cab


class BaixarCondicional:
    """O `baixar` padrão: devolve os bytes (200) ou None (304), e lembra os validadores e o SHA-256 por URL."""

    def __init__(self, arquivo: Path = VALIDADORES):
        self.arquivo = arquivo
        self.v = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else {}

    def __call__(self, url: str) -> bytes | None:
        cab = {"User-Agent": "Mozilla/5.0 (Lastrea; recaptura diaria; TCC)", **cabecalhos_condicionais(self.v.get(url))}
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=90) as r:
                conteudo = r.read()
                self.v[url] = {
                    "etag": r.headers.get("ETag"),
                    "last_modified": r.headers.get("Last-Modified"),
                    "sha256": hashlib.sha256(conteudo).hexdigest(),
                }
                return conteudo
        except urllib.error.HTTPError as erro:
            if erro.code == 304:
                return None
            raise

    def sha_anterior(self, url: str) -> str | None:
        return (self.v.get(url) or {}).get("sha256")

    def salvar(self) -> None:
        self.arquivo.write_text(json.dumps(self.v, ensure_ascii=False, indent=1), encoding="utf-8")


def comparar(fonte: str, conteudo: bytes, m: dict, trabalho: Path) -> list[dict]:
    """Refaz Bronze e Silver da fonte com o arquivo novo (pasta de trabalho) e compara com a Silver congelada."""
    d = trabalho / fonte
    shutil.rmtree(d, ignore_errors=True)
    (d / "landing").mkdir(parents=True)
    arquivo = d / "landing" / m["arquivo"]
    arquivo.write_bytes(conteudo)
    margem = re.search(r"margem(\d+(?:\.\d+)?)", m["extrator"])
    base.ingerir(
        arquivo,
        fonte,
        m["tipo"],
        m["nome"],
        m["url"],
        m["vigencia_conferida_em"],
        d=d,
        filtro=m.get("filtro", ""),
        margem=float(margem.group(1)) if margem else 0,
    )
    novas = {u["id"]: u for u in base.construir_silver(d)[0]}
    antigas = {u["id"]: u for u in base.ler_jsonl(DADOS / "silver" / "unidades.jsonl") if u["fonte"] == fonte}
    mudancas = []
    for uid in sorted(antigas.keys() | novas.keys()):
        a, n = antigas.get(uid), novas.get(uid)
        if a and n and sha_texto(a) == sha_texto(n):
            continue
        mudancas.append(
            {
                "unidade": uid,
                "mudanca": "removida" if n is None else "nova" if a is None else "alterada",
                "sha_texto_conferido": sha_texto(a) if a else None,
                "sha_texto_novo": sha_texto(n) if n else None,
            }
        )
    return mudancas


def acrescentar(tabela: str, linhas: list[dict], esquema: pa.Schema, pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    write_deltalake(str(pasta / tabela), pa.Table.from_pylist(linhas, schema=esquema), mode="append")


ESQ_FONTES = pa.schema(
    [
        ("data", pa.string()),
        ("em", pa.string()),
        ("fonte", pa.string()),
        ("url", pa.string()),
        ("ok", pa.bool_()),
        ("erro", pa.string()),
        ("bytes", pa.int64()),
        ("sha256", pa.string()),
        ("sha256_conferido", pa.string()),
        ("mudou", pa.bool_()),
        ("unidades_em_quarentena", pa.int64()),
        ("nao_modificada", pa.bool_()),
    ]
)  # TCC 20: o 304 do GET condicional
ESQ_QUARENTENA = pa.schema(
    [
        ("data", pa.string()),
        ("fonte", pa.string()),
        ("unidade", pa.string()),
        ("mudanca", pa.string()),
        ("sha_texto_conferido", pa.string()),
        ("sha_texto_novo", pa.string()),
    ]
)


def executar(
    baixar=None,
    hoje: str | None = None,
    pasta: Path = TABELAS,
    capturas: Path = AQUI / "capturas",
    trabalho: Path = AQUI / "trabalho",
    so: set | None = None,
) -> dict:
    """Recaptura as fontes (todas, ou só as de `so`: o aviso de uma fonte que ofereça webhook, TCC 20)."""
    hoje = hoje or date.today().isoformat()
    condicional = BaixarCondicional() if baixar is None else None
    baixar = baixar or condicional
    fontes, quarentena = [], []
    for fonte, m in sorted(manifesto_congelado().items()):
        if so is not None and fonte not in so:
            continue
        linha = {
            "data": hoje,
            "em": agora(),
            "fonte": fonte,
            "url": m["url"],
            "ok": False,
            "erro": None,
            "bytes": None,
            "sha256": None,
            "sha256_conferido": m["sha256"],
            "mudou": None,
            "unidades_em_quarentena": 0,
            "nao_modificada": False,
        }
        try:
            conteudo = baixar(m["url"])
        except (OSError, ValueError, http.client.HTTPException) as erro:  # sem rede, fora do ar, resposta cortada...
            linha["erro"] = f"{type(erro).__name__}: {erro}"[:300]
            fontes.append(linha)
            continue
        if conteudo is None:  # 304: o site diz que nada mudou desde a última captura
            anterior = (condicional.sha_anterior(m["url"]) if condicional else None) or m["sha256"]
            linha.update(ok=True, sha256=anterior, mudou=anterior != m["sha256"], nao_modificada=True)
            fontes.append(linha)
            continue
        sha = hashlib.sha256(conteudo).hexdigest()
        linha.update(ok=True, bytes=len(conteudo), sha256=sha, mudou=sha != m["sha256"])
        if linha["mudou"]:
            (capturas / hoje).mkdir(parents=True, exist_ok=True)
            (capturas / hoje / m["arquivo"]).write_bytes(conteudo)
            try:
                mudancas = comparar(fonte, conteudo, m, trabalho)
            except Exception as erro:  # ex.: uma página de bloqueio no lugar do PDF
                linha["erro"] = f"não deu para ler o arquivo novo ({type(erro).__name__}: {erro})"[:300]
                mudancas = [
                    {
                        "unidade": f"{fonte}:*",
                        "mudanca": "ilegível",
                        "sha_texto_conferido": None,
                        "sha_texto_novo": None,
                    }
                ]  # a fonte inteira fica em quarentena até alguém olhar
            quarentena += [{"data": hoje, "fonte": fonte, **x} for x in mudancas]
            linha["unidades_em_quarentena"] = len(mudancas)
        fontes.append(linha)
    if condicional is not None:
        condicional.salvar()
    acrescentar("recaptura_fontes", fontes, ESQ_FONTES, pasta)
    if quarentena:
        acrescentar("recaptura_quarentena", quarentena, ESQ_QUARENTENA, pasta)
    return {"fontes": fontes, "quarentena": quarentena, "alertas": frescor(pasta, hoje)}


def codigo_de_saida(r: dict) -> int:
    """Para o Agendador de Tarefas enxergar o resultado: 0 = tudo igual ao conferido; 1 = alguma fonte com erro
    (fora do ar, ilegível); 2 = sem erro, mas há unidades novas em quarentena."""
    if any(f["erro"] for f in r["fontes"]):
        return 1
    return 2 if r["quarentena"] else 0


def frescor(pasta: Path = TABELAS, hoje: str | None = None) -> list[str]:
    """Uma fonte sem captura bem-sucedida há mais de DIAS_DE_FRESCOR dias (ou nunca) gera um alerta."""
    hoje_d = date.fromisoformat(hoje or date.today().isoformat())
    if not (pasta / "recaptura_fontes" / "_delta_log").is_dir():
        return ["nenhuma recaptura registrada ainda"]
    linhas = tabela_delta.ler(pasta / "recaptura_fontes").to_pylist()
    alertas = []
    for fonte in sorted(manifesto_congelado()):
        ok = [date.fromisoformat(item["data"]) for item in linhas if item["fonte"] == fonte and item["ok"]]
        if not ok:
            alertas.append(f"{fonte}: nenhuma captura bem-sucedida")
        elif hoje_d - max(ok) > timedelta(days=DIAS_DE_FRESCOR):
            alertas.append(f"{fonte}: última captura bem-sucedida em {max(ok)} (mais de {DIAS_DE_FRESCOR} dias)")
    return alertas


def situacao(pasta: Path = TABELAS, hoje: str | None = None) -> list[dict]:
    """O frescor de cada fonte, para o painel (/admin/frescor): a última captura bem-sucedida, a idade em dias, o
    estado (fresca, vencida ou nunca capturada), se a última captura difere da versão conferida e se foi um 304."""
    hoje_d = date.fromisoformat(hoje or date.today().isoformat())
    linhas = (
        tabela_delta.ler(pasta / "recaptura_fontes").to_pylist()
        if (pasta / "recaptura_fontes" / "_delta_log").is_dir()
        else []
    )
    saida = []
    for fonte in sorted(manifesto_congelado()):
        ok = sorted(
            (item for item in linhas if item["fonte"] == fonte and item["ok"]),
            key=lambda item: (item["data"], item["em"]),
        )
        if not ok:
            saida.append(
                {
                    "fonte": fonte,
                    "estado": "nunca capturada",
                    "ultima_captura": None,
                    "dias": None,
                    "difere_da_conferida": None,
                    "nao_modificada": None,
                }
            )
            continue
        u = ok[-1]
        dias = (hoje_d - date.fromisoformat(u["data"])).days
        saida.append(
            {
                "fonte": fonte,
                "estado": "vencida" if dias > DIAS_DE_FRESCOR else "fresca",
                "ultima_captura": u["data"],
                "dias": dias,
                "difere_da_conferida": bool(u["mudou"]),
                "nao_modificada": bool(u.get("nao_modificada")),
            }
        )
    return saida


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--frescor", action="store_true", help="só o alerta de frescor, sem baixar")
    a = p.parse_args()
    if a.frescor:
        alertas = frescor()
    else:
        r = executar()
        for f in r["fontes"]:
            estado = (
                ("ERRO " + f["erro"])
                if f["erro"]
                else ("MUDOU: " + f"{f['unidades_em_quarentena']} unidade(s) em quarentena")
                if f["mudou"]
                else "igual à conferida"
            )
            print(f"{f['fonte']:9} {estado}")
        for q in r["quarentena"]:
            print(f"  quarentena: {q['unidade']} ({q['mudanca']})")
        alertas = r["alertas"]
    for x in alertas:
        print("ALERTA de frescor:", x)
    print('histórico: python layers\\lakehouse\\lakehouse.py sql "SELECT * FROM recaptura_fontes ORDER BY em DESC"')
    if not a.frescor:
        sys.exit(codigo_de_saida(r))


if __name__ == "__main__":
    main()
