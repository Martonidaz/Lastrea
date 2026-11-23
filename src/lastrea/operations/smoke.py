"""python -m lastrea.operations.smoke: o teste de fumaça com o modelo de verdade (doc 38, E8).

Responde a duas perguntas, toda semana, numa máquina limpa (o workflow fumaca.yml, com o Ollama 0.40.6 num contêiner):
  1. O nome do modelo ainda aponta os mesmos pesos? A integridade da API (api/app.py, `integridade`) compara o digest
     do qwen2.5:3b e do bge-m3 baixados agora com os que o experimento gravou. Um `ollama pull` que trouxesse outros
     pesos com o mesmo nome mudaria as respostas sem ninguém perceber: aqui, reprova.
  2. A Lastrea inteira responde com eles? A p076 (a pergunta do BM25 no texto) vai pelo /perguntar, na variante com
     controles, com a busca, o modelo, os controles e o registro. O relatório põe ao lado a resposta que o experimento
     gravou (o modo demonstração): para comparar, sem reprovar, porque outra CPU pode amostrar diferente.

Sem tocar em data/: o registro da consulta vai para uma pasta de trabalho, e a chave é criada só para esta execução.
  python -m lastrea.operations.smoke                 # com o Ollama no ar (os dois modelos baixados)
  python -m lastrea.operations.smoke --reproducao    # sem o Ollama (o teste: tests/test_smoke.py)
"""

import argparse
import contextlib
import hashlib
import json
import os
import secrets
import sys
import tempfile
import time
from pathlib import Path

from lastrea import paths

PERGUNTA = "p076"
VARIANTE = "base-com-controles"


@contextlib.contextmanager
def _ambiente(valores: dict):
    """As variáveis só durante a execução: a configuração (configuration.carregar) as lê; depois, volta o que era."""
    antes = {k: os.environ.get(k) for k in valores}
    os.environ.update(valores)
    try:
        yield
    finally:
        for k, v in antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _texto_da_pergunta(pid: str) -> str:
    arquivo = paths.EXPERIMENTO / "dados" / "laboratorio" / "perguntas.jsonl"
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        q = json.loads(linha)
        if q["id"] == pid:
            return q["pergunta"]
    raise KeyError(pid)


def _perguntar(reproducao: bool, pergunta: str, chave: str) -> tuple[dict, float]:
    from fastapi.testclient import TestClient

    from lastrea.api import app
    from lastrea.configuration import carregar

    estado = app.montar_estado(carregar(), reproducao=reproducao)
    cliente = TestClient(app.criar_app(estado), base_url="http://127.0.0.1:8000")
    inicio = time.perf_counter()
    r = cliente.post(
        "/perguntar", headers={"Authorization": f"Bearer {chave}"}, json={"pergunta": pergunta, "variante": VARIANTE}
    )
    segundos = time.perf_counter() - inicio
    return ({"status": r.status_code, **r.json()} if r.status_code == 200 else {"status": r.status_code}), segundos


def executar(reproducao: bool = False, trabalho: Path | None = None) -> dict:
    from lastrea.api import app
    from lastrea.configuration import carregar

    trabalho = Path(trabalho or tempfile.mkdtemp(prefix="fumaca-"))
    chave = secrets.token_urlsafe(24)
    valores = {
        "LASTREA_BANCO": str(trabalho / "queries.sqlite"),
        "LASTREA_CHAVE_API_SHA256": hashlib.sha256(chave.encode()).hexdigest(),
    }
    pergunta = _texto_da_pergunta(PERGUNTA)
    with _ambiente(valores):
        integridade = app.integridade(carregar(), reproducao)
        resposta, segundos = _perguntar(reproducao, pergunta, chave)
        gravado = resposta if reproducao else _perguntar(True, pergunta, chave)[0]
    respondeu = resposta.get("status") == 200 and "entregou" in resposta
    return {
        "ok": bool(integridade["ok"] and respondeu),
        "modo": "demonstração" if reproducao else "execução",
        "pergunta": PERGUNTA,
        "variante": VARIANTE,
        "integridade": integridade,
        "resposta": resposta,
        "gravado": {k: gravado.get(k) for k in ("entregou", "resposta", "citacao", "motivo")},
        "segundos": round(segundos, 1),
    }


def resumo(r: dict) -> str:
    """O relatório em Markdown (o GitHub mostra no resumo da execução)."""
    integ = r["integridade"]
    linhas = [
        f"## Teste de fumaça: {'ok' if r['ok'] else 'FALHOU'} ({r['modo']})",
        "",
        "| O que | Agora | O experimento |",
        "|---|---|---|",
    ]
    for papel in ("modelo", "embed"):
        if papel in integ:
            x = integ[papel]
            linhas.append(
                f"| digest do {x.get('nome', papel)} | {x.get('digest', x.get('erro', '?'))} | "
                f"{x.get('do_experimento', '?')} {'✓' if x['ok'] else '✗'} |"
            )
    linhas.append(f"| base.py congelado | {'✓' if integ['base_py']['ok'] else '✗'} | |")
    resp, grav = r["resposta"], r["gravado"]
    linhas.append(f"| {r['pergunta']}: entregou? | {resp.get('entregou')} | {grav.get('entregou')} |")
    linhas.append(f"| {r['pergunta']}: resposta | {resp.get('resposta')} | {grav.get('resposta')} |")
    linhas.append(f"| tempo da pergunta | {r['segundos']} s | |")
    return "\n".join(linhas) + "\n"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--reproducao", action="store_true", help="sem o Ollama: as respostas gravadas")
    a = p.parse_args()
    r = executar(reproducao=a.reproducao)
    print(json.dumps(r, ensure_ascii=False, indent=2, default=str))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(resumo(r))
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
