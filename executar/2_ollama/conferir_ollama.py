r"""Passo 2 de 5: conferir o Ollama e os dois modelos (o qwen2.5:3b, que responde, e o bge-m3, da busca).

    python executar\2_ollama\conferir_ollama.py            confere; abre o Ollama se preciso; oferece baixar o que falta
    python executar\2_ollama\conferir_ollama.py --parar    fecha o Ollama que este passo abriu

Termina na hora (ou depois do download de um modelo, na primeira vez). O Ollama continua aberto depois dele:
  1. o Ollama responde em http://localhost:11434? Se não, abre o `ollama serve` em segundo plano (o registro vai
     para sistema\dados\ollama.log). Se o Ollama já estiver aberto como aplicativo (o ícone perto do relógio), nada
     a fazer;
  2. os dois modelos estão baixados? Se faltar um, pergunta se pode baixá-lo (ollama pull; alguns GB, uma vez só).

No modo reprodução (passo 3 com --reproducao), as respostas vêm gravadas do experimento e este passo não é preciso.
"""
import argparse
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # a pasta executar (o comum.py)
import comum  # noqa: E402

from sistema.modelos import ollama  # noqa: E402


def abrir_ollama() -> int:
    """Abre o `ollama serve` desligado deste terminal (continua aberto quando o passo termina). Devolve o PID."""
    comum.LOGS.mkdir(parents=True, exist_ok=True)
    registro = (comum.LOGS / "ollama.log").open("a", encoding="utf-8")
    separado = ({"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
                if os.name == "nt" else {"start_new_session": True})
    p = subprocess.Popen(["ollama", "serve"], stdin=subprocess.DEVNULL, stdout=registro, stderr=subprocess.STDOUT,
                         **separado)
    comum.PID_OLLAMA.write_text(str(p.pid), encoding="utf-8")
    return p.pid


def conferir(cfg, situacao=ollama.situacao, abrir=abrir_ollama, perguntar=input, baixar=None,
             tem_ollama=lambda: shutil.which("ollama") is not None, esperar=comum.esperar) -> list[str]:
    """Deixa o Ollama de pé com os dois modelos. Devolve o que fez (para a tela e para o teste).
    Os parâmetros com padrão existem para o teste trocar o Ollama de verdade por um falso."""
    baixar = baixar or (lambda nome: subprocess.run(["ollama", "pull", nome], check=True))
    feito = []
    estado = situacao(cfg)
    if not estado["ollama"]:
        if not tem_ollama():
            raise SystemExit(f"  o Ollama não respondeu em {cfg.ollama} e não está instalado: instale-o "
                             "(https://ollama.com) ou use o passo 3 com --reproducao, que não precisa dele")
        pid = abrir()
        feito.append(f"abri o Ollama (ollama serve, PID {pid}; o registro em {comum.LOGS / 'ollama.log'})")
        if not esperar(f"{cfg.ollama}/api/tags", 60):
            raise SystemExit("  o Ollama não respondeu em 60 s: veja o ollama.log")
        estado = situacao(cfg)
    else:
        feito.append(f"o Ollama já estava aberto em {cfg.ollama}")
    for papel, nome in (("modelo", cfg.modelo), ("embed", cfg.embed)):
        if estado.get(papel):
            feito.append(f"{nome}: já baixado")
            continue
        if perguntar(f"  falta o modelo {nome}. Baixar agora (ollama pull {nome}, alguns GB)? [s/n] ").strip().lower() != "s":
            raise SystemExit(f"  sem o {nome}, a Lastrea não responde ao vivo: rode ollama pull {nome}, ou use o "
                             "passo 3 com --reproducao")
        baixar(nome)
        feito.append(f"{nome}: baixado agora")
    return feito


def parar() -> str:
    """Fecha o Ollama que o passo 2 abriu. Um Ollama aberto como aplicativo não é tocado."""
    try:
        pid = int(comum.PID_OLLAMA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "este passo não abriu nenhum Ollama (se ele está aberto como aplicativo, feche pelo ícone dele)"
    comum.PID_OLLAMA.unlink(missing_ok=True)
    try:
        os.kill(pid, signal.SIGTERM)                  # no Windows, encerra o processo (TerminateProcess)
    except OSError:
        return f"o Ollama do PID {pid} já estava fechado"
    return f"Ollama (PID {pid}) fechado"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--parar", action="store_true", help="fecha o Ollama que este passo abriu")
    a = p.parse_args()
    if a.parar:
        comum.comecar(2, "fechar o Ollama")
        print(" ", parar())
        return
    comum.comecar(2, "o Ollama e os dois modelos")
    cfg = comum.carregar()
    for linha in conferir(cfg):
        print(" ", linha)
    print(f"  pronto: o Ollama responde, com {cfg.modelo} e {cfg.embed}")
    comum.proximo(f"num terminal novo (a API fica aberta nele), {comum.COMANDO[3]}")


if __name__ == "__main__":
    main()
