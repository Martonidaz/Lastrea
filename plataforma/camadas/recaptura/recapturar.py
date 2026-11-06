r"""R1: a recaptura diária das quatro fontes (docs/18, seção 8.7). Responde a "as fontes são estáticas".

Na raiz do repositório, no notebook (a nuvem não alcança os sites):

  python plataforma\camadas\recaptura\recapturar.py              # baixa, compara, grava o histórico e avisa
  python plataforma\camadas\recaptura\recapturar.py --frescor    # só o alerta de frescor (sem baixar)
  powershell -ExecutionPolicy Bypass -File plataforma\camadas\recaptura\agendar.ps1   # agenda todo dia (o Daniel decide)

O que faz, para cada fonte do manifesto congelado (pesquisa/estudo1/dados/bronze/manifesto.jsonl):
  1. baixa o endereço oficial e calcula o SHA-256;
  2. se o SHA-256 é o congelado, não há o que fazer: a fonte não mudou;
  3. se mudou, guarda o arquivo em capturas/AAAA-MM-DD/ e refaz Bronze e Silver dessa fonte numa pasta de
     trabalho, com os MESMOS extratores e conectores do experimento (base.ingerir e base.construir_silver), e
     compara unidade por unidade com a Silver congelada: alterada, nova ou removida;
  4. grava duas tabelas Delta no histórico do lakehouse (plataforma/camadas/lakehouse/historico/), em modo de acréscimo, uma versão
     por execução: recaptura_fontes (o que foi baixado) e recaptura_quarentena (as unidades que mudaram e, por
     isso, ficam em quarentena até nova conferência: a base continua servindo a versão conferida, e o alerta diz
     que ela pode estar desatualizada);
  5. o alerta de frescor: uma fonte sem captura bem-sucedida há mais de 2 dias.

Só LÊ a pasta pesquisa/estudo1/; grava em plataforma/camadas/recaptura/ e no histórico do lakehouse. Fora do Git: capturas/
(os arquivos baixados que mudaram: a prova do que o site publicou naquele dia, NÃO se regenera), trabalho/ (rascunho,
regenerável) e o histórico (plataforma/camadas/lakehouse/LEIA-ME.md). Testes: testes/test_recaptura.py (sem rede: o download é trocado por arquivos locais).
"""
import argparse
import hashlib
import http.client
import json
import re
import shutil
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pyarrow as pa
from deltalake import write_deltalake

RAIZ = Path(__file__).resolve().parents[3]
AQUI = Path(__file__).resolve().parent
DADOS = RAIZ / "pesquisa" / "estudo1" / "dados"
TABELAS = RAIZ / "plataforma" / "camadas" / "lakehouse" / "historico"     # o histórico: não se regenera (lakehouse/LEIA-ME.md)
DIAS_DE_FRESCOR = 2
sys.dont_write_bytecode = True                          # nada de __pycache__ dentro da pasta congelada
sys.path.insert(0, str(RAIZ / "pesquisa" / "estudo1"))
import base  # noqa: E402  (congelado: só leitura)
sys.path.insert(0, str(RAIZ / "plataforma" / "camadas" / "lakehouse"))
import tabela_delta  # noqa: E402  (a leitura sem o sistema de arquivos do deltalake)


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha_texto(u: dict) -> str:
    """O que a conferência olhou numa unidade: o título, a seção e o texto."""
    return hashlib.sha256(f"{u.get('titulo')}\n{u.get('secao')}\n{u.get('texto')}".encode("utf-8")).hexdigest()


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


def comparar(fonte: str, conteudo: bytes, m: dict, trabalho: Path) -> list[dict]:
    """Refaz Bronze e Silver da fonte com o arquivo novo (pasta de trabalho) e compara com a Silver congelada."""
    d = trabalho / fonte
    shutil.rmtree(d, ignore_errors=True)
    (d / "landing").mkdir(parents=True)
    arquivo = d / "landing" / m["arquivo"]
    arquivo.write_bytes(conteudo)
    margem = re.search(r"margem(\d+(?:\.\d+)?)", m["extrator"])
    base.ingerir(arquivo, fonte, m["tipo"], m["nome"], m["url"], m["vigencia_conferida_em"], d=d,
                 filtro=m.get("filtro", ""), margem=float(margem.group(1)) if margem else 0)
    novas = {u["id"]: u for u in base.construir_silver(d)[0]}
    antigas = {u["id"]: u for u in base.ler_jsonl(DADOS / "silver" / "unidades.jsonl") if u["fonte"] == fonte}
    mudancas = []
    for uid in sorted(antigas.keys() | novas.keys()):
        a, n = antigas.get(uid), novas.get(uid)
        if a and n and sha_texto(a) == sha_texto(n):
            continue
        mudancas.append({"unidade": uid, "mudanca": "removida" if n is None else "nova" if a is None else "alterada",
                         "sha_texto_conferido": sha_texto(a) if a else None, "sha_texto_novo": sha_texto(n) if n else None})
    return mudancas


def acrescentar(tabela: str, linhas: list[dict], esquema: pa.Schema, pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    write_deltalake(str(pasta / tabela), pa.Table.from_pylist(linhas, schema=esquema), mode="append")


ESQ_FONTES = pa.schema([("data", pa.string()), ("em", pa.string()), ("fonte", pa.string()), ("url", pa.string()),
                        ("ok", pa.bool_()), ("erro", pa.string()), ("bytes", pa.int64()), ("sha256", pa.string()),
                        ("sha256_conferido", pa.string()), ("mudou", pa.bool_()), ("unidades_em_quarentena", pa.int64())])
ESQ_QUARENTENA = pa.schema([("data", pa.string()), ("fonte", pa.string()), ("unidade", pa.string()),
                            ("mudanca", pa.string()), ("sha_texto_conferido", pa.string()), ("sha_texto_novo", pa.string())])


def executar(baixar=baixar_http, hoje: str | None = None, pasta: Path = TABELAS, capturas: Path = AQUI / "capturas",
             trabalho: Path = AQUI / "trabalho") -> dict:
    hoje = hoje or date.today().isoformat()
    fontes, quarentena = [], []
    for fonte, m in sorted(manifesto_congelado().items()):
        linha = {"data": hoje, "em": agora(), "fonte": fonte, "url": m["url"], "ok": False, "erro": None, "bytes": None,
                 "sha256": None, "sha256_conferido": m["sha256"], "mudou": None, "unidades_em_quarentena": 0}
        try:
            conteudo = baixar(m["url"])
        except (OSError, ValueError, http.client.HTTPException) as erro:   # sem rede, fora do ar, resposta cortada...
            linha["erro"] = f"{type(erro).__name__}: {erro}"[:300]
            fontes.append(linha)
            continue
        sha = hashlib.sha256(conteudo).hexdigest()
        linha.update(ok=True, bytes=len(conteudo), sha256=sha, mudou=sha != m["sha256"])
        if linha["mudou"]:
            (capturas / hoje).mkdir(parents=True, exist_ok=True)
            (capturas / hoje / m["arquivo"]).write_bytes(conteudo)
            try:
                mudancas = comparar(fonte, conteudo, m, trabalho)
            except Exception as erro:                    # ex.: uma página de bloqueio no lugar do PDF
                linha["erro"] = f"não deu para ler o arquivo novo ({type(erro).__name__}: {erro})"[:300]
                mudancas = [{"unidade": f"{fonte}:*", "mudanca": "ilegível", "sha_texto_conferido": None,
                             "sha_texto_novo": None}]       # a fonte inteira fica em quarentena até alguém olhar
            quarentena += [{"data": hoje, "fonte": fonte, **x} for x in mudancas]
            linha["unidades_em_quarentena"] = len(mudancas)
        fontes.append(linha)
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
        ok = [date.fromisoformat(l["data"]) for l in linhas if l["fonte"] == fonte and l["ok"]]
        if not ok:
            alertas.append(f"{fonte}: nenhuma captura bem-sucedida")
        elif hoje_d - max(ok) > timedelta(days=DIAS_DE_FRESCOR):
            alertas.append(f"{fonte}: última captura bem-sucedida em {max(ok)} (mais de {DIAS_DE_FRESCOR} dias)")
    return alertas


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
            estado = ("ERRO " + f["erro"]) if f["erro"] else ("MUDOU: " + f"{f['unidades_em_quarentena']} unidade(s) em "
                                                                "quarentena") if f["mudou"] else "igual à conferida"
            print(f"{f['fonte']:9} {estado}")
        for q in r["quarentena"]:
            print(f"  quarentena: {q['unidade']} ({q['mudanca']})")
        alertas = r["alertas"]
    for x in alertas:
        print("ALERTA de frescor:", x)
    print("histórico: python plataforma\\camadas\\lakehouse\\lakehouse.py sql \"SELECT * FROM recaptura_fontes ORDER BY em DESC\"")
    if not a.frescor:
        sys.exit(codigo_de_saida(r))


if __name__ == "__main__":
    main()
