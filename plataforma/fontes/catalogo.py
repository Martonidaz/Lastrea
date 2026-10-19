"""O catálogo das fontes: a última ingestão de cada uma (bronze/manifesto) e quantas unidades ela tem na gold
e na quarentena. Serve ao usuário ("o que a base cobre?") e, depois, à interface do administrador."""
from collections import Counter


def listar(armazenamento) -> list[dict]:
    publicadas = Counter(u["fonte"] for u in armazenamento.unidades_publicadas())
    quarentena = Counter(u["fonte"] for u in armazenamento.quarentena())
    ultima = {e["fonte"]: e for e in armazenamento.manifesto()}       # a ingestão mais recente de cada fonte vale
    return [{"fonte": f, "nome": e["nome"], "url": e["url"], "conferida_em": e.get("vigencia_conferida_em"),
             "formato": e["tipo"], "unidades": publicadas[f], "quarentena": quarentena[f]}
            for f, e in sorted(ultima.items())]
