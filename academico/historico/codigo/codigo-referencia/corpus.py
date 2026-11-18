"""Manifesto auditável do corpus e fragmentação estrutural por artigo."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):   # lê de 1 MiB em 1 MiB
            h.update(bloco)
    return h.hexdigest()


def registrar(manifesto: Path, arquivo: Path, id_doc: str, orgao: str, url: str,
              vigencia: str, observacao: str = "") -> dict:
    entrada = {
        "id": id_doc, "orgao": orgao, "url": url, "arquivo": arquivo.name,
        "capturado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sha256": sha256_arquivo(arquivo), "vigencia": vigencia, "observacao": observacao,
    }
    with open(manifesto, "a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
    return entrada


RE_INICIO_ARTIGO = re.compile(r"(?m)^\s*Art\.\s*(\d+)\s*[º°o]?\s*(?:-\s*([A-Z])\b)?\.?")


def fragmentar_por_artigo(texto: str, id_doc: str, max_chars: int = 1500) -> list[dict]:
    """Um fragmento por artigo. Artigo longo vira vários pedaços, todos com o cabeçalho."""
    inicios = list(RE_INICIO_ARTIGO.finditer(texto))
    fragmentos = []
    for i, m in enumerate(inicios):
        fim = inicios[i + 1].start() if i + 1 < len(inicios) else len(texto)
        corpo = texto[m.start():fim].strip()
        artigo = m.group(1) + (f"-{m.group(2)}" if m.group(2) else "")   # "5" ou "5-A"
        cabecalho = f"[{id_doc}, art. {artigo}] "
        pedacos = [corpo[j:j + max_chars] for j in range(0, len(corpo), max_chars)]
        for k, p in enumerate(pedacos):
            fragmentos.append({"id": f"{id_doc}-art{artigo}-{k}", "norma": id_doc,
                               "artigo": artigo, "texto": cabecalho + p})
    return fragmentos
