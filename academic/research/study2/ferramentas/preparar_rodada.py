r"""Estudo 2: a conferência antes da rodada única e o registro do ambiente (academico/docs/21, achados CR1 e CR2).

Rode LOGO ANTES de `python academico\pesquisa\estudo2\avaliar2.py responder`, na raiz do repositório, com o Ollama aberto:

  python academico\pesquisa\estudo2\ferramentas\preparar_rodada.py              # confere tudo; se passar, grava academico\pesquisa\estudo2\ambiente_rodada.json
  python academico\pesquisa\estudo2\ferramentas\preparar_rodada.py --so-conferir # só confere (não grava nada)

Por que existe. O `avaliar2.py` está congelado, mas a rodada depende de mais coisas do que ele:
  1. de 17 arquivos de `plataforma/` (o "fecho de importação"): 5 congelados no `academico/pesquisa/estudo2/congelamento.json` e 12 no
     `testes/congelamento_fecho_estudo2.json`; o `testes/test_fecho_estudo2.py` confere os dois a cada verificar.py;
  2. da configuração efetiva (`plataforma/.env` e variáveis LASTREA_* do terminal), que pode trocar o modelo ou ligar a
     GPU sem mudar nenhum arquivo;
  3. dos modelos no Ollama: o mesmo nome pode apontar para outros pesos amanhã; o que vale é o digest;
  4. de nada mais disputando a CPU e o Ollama (a ordem das chamadas faz parte do experimento, seção 3.3 do TCC).
O protocolo pede ainda a versão do Ollama em cada arquivo gerado, e o `avaliar2.py` não a grava: este script grava.

Se qualquer conferência falhar, ele diz qual, não grava nada e sai com código 1. Só lê o repositório; grava apenas
`academico/pesquisa/estudo2/ambiente_rodada.json` (que entra no Git junto com o `respostas.jsonl`).
"""
import argparse
import hashlib
import importlib
import json
import os
import platform
import socket
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
SAIDA = RAIZ / "academico" / "pesquisa" / "estudo2" / "ambiente_rodada.json"
# O que o estudo 1 usou (pesquisa/estudo1/dados/bronze/respostas.jsonl e pesquisa/estudo1/dados/gold/indice.json): a rodada do
# estudo 2 tem de usar exatamente os mesmos pesos.
ESPERADO = {"modelo": "qwen2.5:3b", "embed": "bge-m3", "so_cpu": True}
# Os módulos que o `avaliar2.py responder` importa na hora de rodar (dentro de responder_todas), além dos do topo.
MODULOS_DA_RODADA = ("plataforma.servico.busca", "plataforma.camadas", "plataforma.configuracao", "plataforma.servico.modelos.ollama")


def sha256(arquivo: Path) -> str:
    return hashlib.sha256(arquivo.read_bytes()).hexdigest()


def fecho() -> list[str]:
    """Os arquivos do repositório que a rodada carrega, calculados num processo limpo (sem LASTREA_* no ambiente)."""
    codigo = ("import sys, importlib, json\nfrom pathlib import Path\nR = Path(sys.argv[1])\n"
              "sys.path.insert(0, str(R / 'experimento2'))\nsys.dont_write_bytecode = True\nimport avaliar2\n"
              f"for m in {MODULOS_DA_RODADA!r}: importlib.import_module(m)\n"
              "print(json.dumps(sorted(str(Path(m.__file__).resolve().relative_to(R)).replace(chr(92), '/') "
              "for m in list(sys.modules.values()) if getattr(m, '__file__', None) "
              "and Path(m.__file__).resolve().is_relative_to(R))))")
    ambiente = {k: v for k, v in os.environ.items() if not k.startswith(("LASTREA_", "PLATAFORMA_"))}
    saida = subprocess.run([sys.executable, "-I", "-c", codigo, str(RAIZ)], capture_output=True, text=True,
                           env=ambiente, cwd=RAIZ, check=True)
    return json.loads(saida.stdout)


def ollama_get(url: str, caminho: str):
    with urllib.request.urlopen(f"{url}{caminho}", timeout=10) as r:
        return json.loads(r.read())


def esperado_do_estudo1() -> dict:
    dados = RAIZ / "pesquisa" / "estudo1" / "dados"
    with open(dados / "bronze" / "respostas.jsonl", encoding="utf-8") as f:
        llm = json.loads(f.readline())["digest"]
    indice = json.loads((dados / "gold" / "indice.json").read_text(encoding="utf-8"))
    tau = json.loads((dados / "laboratorio" / "tau.json").read_text(encoding="utf-8"))["tau"]
    return {"digest_modelo": llm, "digest_embed": indice["digest_embed"], "tau": tau}


def porta_livre(porta: int) -> bool:
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", porta)) != 0


def git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, cwd=RAIZ, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def conferir(ollama_get=ollama_get, porta_livre=porta_livre, git=git) -> tuple[list[str], dict]:
    """(problemas, ambiente). Sem problemas, o ambiente é o que se grava."""
    sys.path.insert(0, str(RAIZ))
    from plataforma.configuracao import carregar
    problemas, est1 = [], esperado_do_estudo1()
    cfg = carregar()
    efetivo = {"modelo": cfg.modelo, "embed": cfg.embed, "so_cpu": cfg.so_cpu}
    for chave, valor in ESPERADO.items():
        if efetivo[chave] != valor:
            problemas.append(f"configuração: {chave} = {efetivo[chave]!r}, e a rodada exige {valor!r} "
                             "(confira o plataforma/.env e as variáveis LASTREA_* do terminal)")
    for nome, pasta in (("codigo", RAIZ / "pesquisa" / "estudo1"), ("dados", RAIZ / "pesquisa" / "estudo1" / "dados")):
        if Path(getattr(cfg, nome)).resolve() != pasta.resolve():
            problemas.append(f"configuração: {nome} aponta para {getattr(cfg, nome)}, e não para {pasta}")
    if abs(cfg.tau - est1["tau"]) > 1e-12:
        problemas.append(f"configuração: τ = {cfg.tau}, e o calibrado é {est1['tau']}")
    ambiente = {"em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "configuracao": efetivo,
                "tau": cfg.tau, "ollama_url": cfg.ollama}
    try:
        ambiente["ollama_versao"] = ollama_get(cfg.ollama, "/api/version").get("version")
        digests = {m["name"]: m.get("digest") for m in ollama_get(cfg.ollama, "/api/tags").get("models", [])}
        carregados = [m.get("name") for m in ollama_get(cfg.ollama, "/api/ps").get("models", [])]
    except (OSError, ValueError) as erro:
        problemas.append(f"Ollama: não respondeu em {cfg.ollama} ({erro}); abra o Ollama e rode de novo")
        return problemas, ambiente
    for papel, nome, chave in (("LLM", ESPERADO["modelo"], "digest_modelo"), ("embeddings", ESPERADO["embed"], "digest_embed")):
        achado = digests.get(nome) or digests.get(f"{nome}:latest")
        ambiente[chave] = achado
        if achado != est1[chave]:
            problemas.append(f"Ollama: o {papel} {nome} tem digest {str(achado)[:12]}…, e o estudo 1 usou "
                             f"{est1[chave][:12]}… (os pesos mudaram; não rode)")
    ambiente["modelos_carregados_antes"] = carregados
    if carregados:
        problemas.append(f"Ollama: há modelos na memória ({', '.join(carregados)}); feche o que os usa ou rode "
                         "`ollama stop <modelo>` (nada pode disputar a CPU durante a rodada)")
    if not porta_livre(8000):
        problemas.append("a porta 8000 está em uso: a API da Lastrea está aberta? Feche-a (Ctrl+C) antes da rodada")
    arquivos = fecho()
    ambiente["fecho"] = {a: sha256(RAIZ / a) for a in arquivos}
    ambiente["python"] = platform.python_version()
    ambiente["sistema_operacional"] = platform.platform()
    for pacote in ("numpy", "scipy"):
        try:
            ambiente[pacote] = importlib.import_module(pacote).__version__
        except ImportError:
            ambiente[pacote] = None
    ambiente["git_commit"] = git("rev-parse", "HEAD")
    sujos = git("status", "--porcelain", "--", "sistema", "experimento", "academico/pesquisa/estudo2/avaliar2.py",
                "academico/pesquisa/estudo2/congelamento.json", "testes/congelamento_fecho_estudo2.json")
    if sujos:
        problemas.append(f"git: há mudanças não gravadas em arquivos da rodada:\n{sujos}")
    return problemas, ambiente


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--so-conferir", action="store_true", help="só confere; não grava o ambiente_rodada.json")
    a = p.parse_args()
    problemas, ambiente = conferir()
    if problemas:
        print("NÃO RODE AINDA. Problemas encontrados:")
        for x in problemas:
            print(" -", x)
        sys.exit(1)
    print(f"Tudo conferido: {ambiente['configuracao']}, Ollama {ambiente['ollama_versao']}, digests iguais aos do "
          f"estudo 1, {len(ambiente['fecho'])} arquivos no fecho, porta 8000 livre.")
    if not a.so_conferir:
        SAIDA.write_text(json.dumps(ambiente, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Gravado: {SAIDA.relative_to(RAIZ)}. Agora: python pesquisa\\estudo2\\avaliar2.py responder")


if __name__ == "__main__":
    main()
