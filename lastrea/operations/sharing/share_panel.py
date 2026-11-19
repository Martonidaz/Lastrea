r"""Opcional: o painel do administrador SÓ DE LEITURA pela internet, num link para o orientador.

    python start.py --share                                   a Lastrea e o link, num terminal só
    python lastrea\operations\sharing\share_panel.py          com a Lastrea já no ar; o link vale 12 horas
    python lastrea\operations\sharing\share_panel.py --horas 48

FICA ABERTO neste terminal; Ctrl+C fecha o link na hora. O que faz:
  1. confere que a API responde e que o cloudflared está instalado (uma vez: winget install --id
     Cloudflare.cloudflared);
  2. sorteia um código de leitura e grava só o hash dele em lastrea\data\read_only.json (lastrea/admin_panel/read_only.py);
  3. sobe a vitrine em 127.0.0.1:8010, o repasse que só deixa LER (lastrea/admin_panel/showcase.py);
  4. abre um túnel gratuito da Cloudflare até a vitrine e mostra o link https://....trycloudflare.com/admin#leitura=...
Quem abre o link vê o painel inteiro, sem os e-mails (viram pseudônimos) e sem nenhum botão que mude algo. Ao fechar,
o código é apagado e o link deixa de valer.
"""
import argparse
import secrets
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # a pasta lastrea/operations (o common.py)
import common as comum  # noqa: E402

from lastrea.admin_panel import read_only as leitura, showcase as vitrine  # noqa: E402


def subir_vitrine(porta: int = vitrine.PORTA, api: str | None = None):
    """A vitrine numa thread deste processo (o uvicorn), para fechar junto com o terminal."""
    import uvicorn
    servidor = uvicorn.Server(uvicorn.Config(vitrine.criar_vitrine(api or comum.url_api()), host="127.0.0.1",
                                             port=porta, log_level="warning"))
    threading.Thread(target=servidor.run, daemon=True).start()
    for _ in range(100):
        if comum.responde(f"http://127.0.0.1:{porta}/admin"):
            return servidor
        time.sleep(0.1)
    raise SystemExit(f"  a vitrine não subiu na porta {porta} (outra coisa a usa?)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--horas", type=float, default=12, help="por quanto tempo o link vale (padrão: 12)")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\nCompartilhar o painel só de leitura pela internet\n", flush=True)
    if not comum.responde(f"{comum.url_api()}/saude"):
        raise SystemExit(f"  a API não responde em {comum.url_api()}: suba-a antes, num terminal: {comum.COMANDO}")
    comum.achar_cloudflared()
    pasta = comum.carregar().banco.parent             # onde a API procura o read_only.json (lastrea\data)
    codigo = secrets.token_urlsafe(16)                # 128 bits: não se adivinha
    leitura.gravar(pasta, codigo, a.horas)
    tunel = None
    try:
        servidor = subir_vitrine()
        print("  abrindo o túnel para a internet ...", flush=True)
        tunel, endereco = comum.abrir_tunel(vitrine.PORTA, comum.LOGS / "tunel_painel.log")
        print(f"\n  Link do painel, só de leitura (vale {a.horas:g} h ou até você fechar aqui):\n\n"
              f"    {endereco}/admin#leitura={codigo}\n\n"
              "  Quem abre vê tudo, sem os e-mails (viram pseudônimos) e sem botão que mude alguma coisa. Mande o\n"
              "  link só a quem deve vê-lo: com ele, qualquer pessoa entra, até o link vencer ou você fechar aqui.\n"
              "  Deixe este terminal aberto. Ctrl+C fecha o link na hora.", flush=True)
        while tunel.poll() is None:
            time.sleep(1)
        print("  o túnel caiu (a internet oscilou?): rode de novo para um link novo.")
    except KeyboardInterrupt:
        print("\n  Ctrl+C: fechando o link ...")
    finally:
        if tunel is not None:
            comum.fechar(tunel)
        leitura.apagar(pasta)                         # o código deixa de valer, mesmo com a API aberta
        print("  link fechado: o código de leitura foi apagado.")


if __name__ == "__main__":
    main()
