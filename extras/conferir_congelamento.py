"""O congelamento do protocolo, conferido a cada `python verificar.py` (o nível 0).

O protocolo foi congelado na tag `protocolo-congelado` (commit d14863c do repositório Faculdade, 15/10/2026,
23:15), antes do teste. Em 19/10, cada arquivo do codigo-base na tag foi comparado com o desta pasta pelo hash
que o Git dá a um arquivo (o "blob"): os 31 batem, 15 deles depois de trocar CRLF por LF, porque o Git do
Windows gravou no Faculdade os arquivos de texto com LF, e o Lastrea guarda os bytes como estão no disco. Os 3
arquivos que não estão na tag são os do teste, gerados depois dela. O resultado está em congelamento.json, com
o SHA-256 de cada arquivo.

    python extras\\conferir_congelamento.py
        refaz o SHA-256 de cada arquivo do codigo-base e compara com o congelamento.json: um arquivo mudado,
        apagado ou novo faz o teste falhar. Ficam de fora os __pycache__ (o Python os regera sozinho) e os
        arquivos que o Windows e o Office criam sozinhos, os mesmos do .gitignore.

    python extras\\conferir_congelamento.py --faculdade "C:\\...\\GitHub\\Faculdade"
        refaz também a comparação com a própria tag, lendo o repositório Faculdade com o git (só leitura).
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CONGELAMENTO = json.loads(Path(__file__).with_name("congelamento.json").read_text(encoding="utf-8"))
DO_SISTEMA = {"Thumbs.db", "desktop.ini", ".DS_Store"}


def blob(dados: bytes) -> str:
    """O hash que o Git dá ao conteúdo de um arquivo: o SHA-1 de "blob <tamanho em bytes>\\0" seguido dos bytes."""
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


def arquivos_de_hoje() -> dict[str, bytes]:
    """Os arquivos do codigo-base, caminho (como no congelamento.json) -> bytes."""
    return {p.relative_to(RAIZ).as_posix(): p.read_bytes()
            for p in sorted((RAIZ / "codigo-base").rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and p.name not in DO_SISTEMA
            and not p.name.startswith("~$")}


def conferir_hoje(hoje: dict[str, bytes]) -> list[str]:
    """O que mudou desde o congelamento.json (a lista vazia quer dizer tudo igual)."""
    esperados = CONGELAMENTO["arquivos"]
    problemas = [f"apagado: {p}" for p in esperados if p not in hoje]
    problemas += [f"novo: {p}" for p in hoje if p not in esperados]
    problemas += [f"mudou: {p}" for p, dados in hoje.items()
                  if p in esperados and hashlib.sha256(dados).hexdigest() != esperados[p]["sha256"]]
    return problemas


def conferir_tag(hoje: dict[str, bytes], faculdade: Path) -> list[str]:
    """O que difere entre o codigo-base de hoje e o da tag, lido do repositório Faculdade."""
    saida = subprocess.run(["git", "-c", "core.quotepath=false", "ls-tree", "-r", CONGELAMENTO["commit"], "--",
                            CONGELAMENTO["pasta_na_tag"]], cwd=faculdade, capture_output=True, text=True,
                           encoding="utf-8", check=True).stdout
    prefixo = CONGELAMENTO["pasta_na_tag"].rsplit("/", 1)[0] + "/"            # "8º Periodo/TCC/"
    na_tag = {}
    for linha in saida.splitlines():                                         # "<modo> blob <hash>\t<caminho>"
        info, caminho = linha.split("\t", 1)
        if "__pycache__" not in caminho:
            na_tag[caminho.removeprefix(prefixo)] = info.split()[2]
    problemas = [f"falta (está na tag): {p}" for p in na_tag if p not in hoje]
    problemas += [f"diferente da tag: {p}" for p, h in na_tag.items()
                  if p in hoje and h not in (blob(hoje[p]), blob(hoje[p].replace(b"\r\n", b"\n")))]
    do_teste = {p for p, i in CONGELAMENTO["arquivos"].items() if i["situacao"] == "criado depois da tag"}
    problemas += [f"fora da tag, sem ser do teste: {p}" for p in hoje if p not in na_tag and p not in do_teste]
    return problemas


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    opcoes = argparse.ArgumentParser(description="O codigo-base continua igual ao da tag protocolo-congelado?")
    opcoes.add_argument("--faculdade", type=Path, help="a pasta do repositório Faculdade, para comparar com a tag")
    faculdade = opcoes.parse_args().faculdade
    hoje = arquivos_de_hoje()
    problemas = conferir_hoje(hoje)
    assert not problemas, "o codigo-base mudou desde o congelamento:\n  " + "\n  ".join(problemas)
    r = CONGELAMENTO["resumo"]
    print(f"congelamento: os {len(hoje)} arquivos do codigo-base batem com o congelamento.json, "
          f"{r['na_tag']} da tag {CONGELAMENTO['tag']} ({CONGELAMENTO['commit'][:7]}) e {r['criados_depois_da_tag']} do teste")
    if faculdade:
        problemas = conferir_tag(hoje, faculdade)
        assert not problemas, "diferenças em relação à tag:\n  " + "\n  ".join(problemas)
        print(f"tag: os {r['na_tag']} arquivos da tag, lidos agora do repositório Faculdade, batem pelo hash do Git")
    print("tudo ok")


if __name__ == "__main__":
    main()
