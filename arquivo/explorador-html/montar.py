"""Monta o explorador: embute o linhagem.json no modelo.html e grava um único arquivo HTML, que abre com dois
cliques, sem servidor e sem internet (só as fontes tipográficas vêm do Google Fonts; sem elas, o navegador usa
as do sistema).

  python montar.py                      ..\\linhagem.json + modelo.html -> explorador.html
  python montar.py --fragmento          o mesmo, sem <!doctype>/<head> (para publicar como artefato do Claude)
"""
import argparse
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MARCA = "__LINHAGEM__"


def montar(modelo: str, linhagem: dict, fragmento: bool = False) -> str:
    # dentro de <script>, a sequência "</" fecharia a tag antes da hora: "<\/" é o mesmo texto para o JSON.
    # O "�" (a metade de emoji que o modelo gerou numa citação da p068) vai escrito como escape do JSON.
    dados = (json.dumps(linhagem, ensure_ascii=False, separators=(",", ":"))
             .replace("</", "<\\/").replace("�", "\\ufffd"))
    assert modelo.count(MARCA) == 1, "o modelo tem de ter exatamente uma marca __LINHAGEM__"
    pagina = modelo.replace(MARCA, dados)
    if fragmento:
        return pagina
    return ('<!doctype html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            f"{pagina}\n</html>\n")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--linhagem", type=Path, default=AQUI.parent / "linhagem.json")
    p.add_argument("--modelo", type=Path, default=AQUI / "modelo.html")
    p.add_argument("--saida", type=Path, default=AQUI / "explorador.html")
    p.add_argument("--fragmento", action="store_true", help="sem <!doctype> e <head>: o formato de publicação do artefato")
    a = p.parse_args()
    linhagem = json.loads(a.linhagem.read_text(encoding="utf-8"))
    a.saida.write_text(montar(a.modelo.read_text(encoding="utf-8"), linhagem, a.fragmento), encoding="utf-8")
    print(f"gravado: {a.saida} ({a.saida.stat().st_size / 1024:.0f} KB, {len(linhagem['perguntas'])} perguntas)")


if __name__ == "__main__":
    main()
