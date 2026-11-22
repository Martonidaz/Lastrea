"""Testes do R1 (lastrea/layers/recapture/recapture.py), sem rede: o download é trocado pelos arquivos da Landing.

Confere: (1) com as fontes iguais às conferidas, nenhuma unidade vai para a quarentena e as quatro capturas ficam
registradas na tabela Delta; (2) mudando um valor no HTML do Tesouro Direto, só a fonte TD é refeita, e a unidade
que contém o valor vai para a quarentena como "alterada"; (3) um site fora do ar fica registrado como erro, e,
passados mais de 2 dias sem captura bem-sucedida, sai o alerta de frescor; (4) cada execução é uma versão nova
da tabela (time travel); (5) refazer cada fonte com o arquivo ORIGINAL reproduz a Silver congelada (zero mudanças:
sem isso, uma versão diferente do extrator de PDF daria alarme falso todo dia); (6) nada em lastrea/frozen_experiment/ muda."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "lastrea" / "layers" / "recapture"))
sys.dont_write_bytecode = True
import recapture as r1  # noqa: E402
from deltalake import DeltaTable  # noqa: E402
import delta_table as tabela_delta  # noqa: E402  (o recapturar já pôs lastrea/layers/lakehouse no caminho)

LANDING = RAIZ / "lastrea" / "frozen_experiment" / "dados" / "landing"


def impressao_experimento() -> dict:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((RAIZ / "lastrea" / "frozen_experiment").rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def pelo_disco(trocas: dict | None = None, fora: str | None = None):
    """O 'download' lê o arquivo da Landing; `trocas` altera o conteúdo de uma fonte; `fora` simula o site fora do ar."""
    por_url = {m["url"]: m for m in r1.manifesto_congelado().values()}

    def baixar(url):
        m = por_url[url]
        if m["fonte"] == fora:
            raise OSError("simulado: site fora do ar")
        conteudo = (LANDING / m["arquivo"]).read_bytes()
        for antes, depois in (trocas or {}).get(m["fonte"], []):
            assert antes.encode() in conteudo, antes
            conteudo = conteudo.replace(antes.encode(), depois.encode(), 1)
        return conteudo
    return baixar


def main():
    antes = impressao_experimento()
    pasta = Path(tempfile.mkdtemp())
    kw = {"pasta": pasta / "tabelas", "capturas": pasta / "capturas", "trabalho": pasta / "trabalho"}

    r = r1.executar(pelo_disco(), hoje="2026-10-26", **kw)
    assert len(r["fontes"]) == 4 and all(f["ok"] and not f["mudou"] for f in r["fontes"]), r["fontes"]
    assert r["quarentena"] == [] and r["alertas"] == []
    assert not (pasta / "capturas").exists(), "fonte igual não guarda cópia"
    print("fontes iguais às conferidas: nada em quarentena")

    r = r1.executar(pelo_disco({"TD": [("R$ 10.000,00", "R$ 12.000,00")]}), hoje="2026-10-27", **kw)
    mudou = {f["fonte"]: f["mudou"] for f in r["fontes"]}
    assert mudou == {"B3-TD": False, "FGC": False, "RFB-IRPF": False, "TD": True}, mudou
    assert r["quarentena"] and all(q["fonte"] == "TD" and q["mudanca"] == "alterada" for q in r["quarentena"])
    assert len(r["quarentena"]) == 1, r["quarentena"]
    assert (pasta / "capturas" / "2026-10-27" / "td-regras.htm").exists()
    print(f"um valor mudou no TD: {r['quarentena'][0]['unidade']} em quarentena")

    r = r1.executar(pelo_disco(fora="FGC"), hoje="2026-10-28", **kw)
    fgc = next(f for f in r["fontes"] if f["fonte"] == "FGC")
    assert not fgc["ok"] and "fora do ar" in fgc["erro"] and r["alertas"] == []
    assert r1.frescor(kw["pasta"], "2026-10-29") == []                                # 2 dias: ainda fresco
    assert r1.frescor(kw["pasta"], "2026-10-30") == ["FGC: última captura bem-sucedida em 2026-10-27 (mais de 2 dias)"]
    print("site fora do ar: erro registrado e alerta de frescor depois de 2 dias")

    bloqueio = b"<html><body>Acesso negado: verifique que voce nao e um robo</body></html>"
    por_url = {m["url"]: m for m in r1.manifesto_congelado().values()}
    original = pelo_disco()
    r = r1.executar(lambda url: bloqueio if por_url[url]["fonte"] == "FGC" else original(url), hoje="2026-10-29", **kw)
    fgc = next(f for f in r["fontes"] if f["fonte"] == "FGC")
    assert fgc["ok"] and fgc["mudou"] and "não deu para ler" in fgc["erro"], fgc
    assert [q["unidade"] for q in r["quarentena"]] == ["FGC:*"], r["quarentena"]
    assert all(f["ok"] and not f["mudou"] for f in r["fontes"] if f["fonte"] != "FGC")
    assert r1.codigo_de_saida(r) == 1
    print("página de bloqueio no lugar do PDF: a fonte inteira vai para a quarentena, e as outras são gravadas")

    for fonte, m in sorted(r1.manifesto_congelado().items()):
        assert r1.comparar(fonte, (LANDING / m["arquivo"]).read_bytes(), m, pasta / "reproducao") == [], fonte
    print("as 4 fontes refeitas com os arquivos originais reproduzem a Silver congelada")

    tabela = DeltaTable(str(kw["pasta"] / "recaptura_fontes"))
    assert tabela.version() == 3 and tabela_delta.ler(kw["pasta"] / "recaptura_fontes").num_rows == 16
    assert tabela_delta.ler(kw["pasta"] / "recaptura_fontes", versao=0).num_rows == 4
    print("quatro execuções, quatro versões da tabela (time travel)")

    # TCC 20: o GET condicional. Um `baixar` que devolve None é o 304 (Not Modified): o site diz que nada mudou desde
    # a última captura, sem mandar o arquivo; a fonte conta como capturada (fresca), com o SHA-256 da última vez.
    def sem_mudanca(url):
        return None
    r = r1.executar(sem_mudanca, hoje="2026-10-31", **kw)
    assert all(f["ok"] and f["nao_modificada"] and not f["mudou"] and f["bytes"] is None for f in r["fontes"]), r
    assert all(f["sha256"] == f["sha256_conferido"] for f in r["fontes"]) and r["quarentena"] == []
    assert r1.frescor(kw["pasta"], "2026-11-01") == []                                # 304 conta como captura
    print("GET condicional: o 304 conta como captura, sem baixar o arquivo, e a fonte continua fresca")

    # o cabeçalho condicional sai com os validadores da última captura (ETag e Last-Modified, RFC 9110)
    validadores = {"FGC": {"etag": '"abc"', "last_modified": "Sat, 11 Oct 2026 10:00:00 GMT", "sha256": "x"}}
    cab = r1.cabecalhos_condicionais(validadores.get("FGC"))
    assert cab == {"If-None-Match": '"abc"', "If-Modified-Since": "Sat, 11 Oct 2026 10:00:00 GMT"}, cab
    assert r1.cabecalhos_condicionais(None) == {}

    # a situação de cada fonte, para o painel (/admin/frescor)
    s = {x["fonte"]: x for x in r1.situacao(kw["pasta"], "2026-11-04")}
    assert set(s) == {"B3-TD", "FGC", "RFB-IRPF", "TD"} and all(x["estado"] == "vencida" for x in s.values()), s
    assert s["TD"]["ultima_captura"] == "2026-10-31" and s["TD"]["dias"] == 4 and s["TD"]["difere_da_conferida"] is False
    s = {x["fonte"]: x for x in r1.situacao(kw["pasta"], "2026-11-01")}
    assert all(x["estado"] == "fresca" for x in s.values()) and s["FGC"]["nao_modificada"], s
    assert r1.situacao(pasta / "nao-existe", "2026-11-01")[0]["estado"] == "nunca capturada"
    print("frescor por fonte: a última captura, a idade em dias e se a fonte difere da versão conferida")
    assert impressao_experimento() == antes, "a recaptura não pode gravar nada em lastrea/frozen_experiment/"


if __name__ == "__main__":
    main()
    print("tudo ok")
