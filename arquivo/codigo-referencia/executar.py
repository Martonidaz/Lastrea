"""Roda as configurações sobre um subconjunto e grava um registro JSONL por (consulta, configuração)."""
import json
import os
import time
from pathlib import Path


def carregar_jsonl(caminho: Path) -> list[dict]:
    if not Path(caminho).exists():
        return []
    with open(caminho, encoding="utf-8") as f:
        return [json.loads(linha) for linha in f if linha.strip()]


def reparar_cauda(caminho: Path) -> None:
    """Se a última linha ficou cortada (queda no meio da escrita), descarta-a: será refeita."""
    p = Path(caminho)
    if p.exists():
        dados = p.read_bytes()
        if dados and not dados.endswith(b"\n"):
            p.write_bytes(dados[: dados.rfind(b"\n") + 1])


def executar(app, itens: list[dict], configs: list[str], saida: Path, versao: dict) -> None:
    """Retomável: o que já está no log não é refeito (execuções longas caem)."""
    reparar_cauda(saida)
    feitos = {(r["id"], r["config"]) for r in carregar_jsonl(saida)}
    with open(saida, "a", encoding="utf-8") as f:
        for it in itens:
            for cfg in configs:
                if (it["id"], cfg) in feitos:
                    continue
                t0 = time.perf_counter()
                r = app.invoke({"pergunta": it["pergunta"], "config": cfg})
                registro = {
                    "id": it["id"], "estrato": it["estrato"], "config": cfg,
                    "fragmentos": [{"id": fr["id"], "sim": fr.get("sim")} for fr in r.get("fragmentos", [])],
                    "amostras": r["amostras"], "agrupamentos": r.get("agrupamentos"),
                    "se_norm": r.get("se_norm"), "resposta": r["resposta"], "decisao": r["decisao"],
                    "segundos": round(time.perf_counter() - t0, 2), **versao,
                }
                f.write(json.dumps(registro, ensure_ascii=False) + "\n")
                f.flush()                                   # do Python para o sistema operacional
                os.fsync(f.fileno())                        # do sistema operacional para o disco
