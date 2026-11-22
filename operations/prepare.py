"""A preparação que o start.py faz antes de subir a API (o que era o passo 1 até 18/11; academic/docs/adr/0018).

Só faz algo de verdade na primeira vez; nas outras, só confere:
  1. as bibliotecas que a API usa estão instaladas? (se não: pip install -r requirements.txt);
  2. as chaves existem? Na primeira vez, cria a chave da API e os dois arquivos de configuração, fora do Git:
       lastrea/.env        o hash da chave (a API só guarda o hash)
       lastrea/chat/.env   a chave (o chat a manda em cada pedido à API)
  3. leva as chaves e os registros de uma pasta antiga (sistema/ ou plataforma/) para lastrea/, sem sobrescrever.
"""
import importlib.util
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))         # esta pasta (o common.py)
import common as comum  # noqa: E402

from lastrea.governance.access.api_key import chaves_existem, gravar_chave_nova  # noqa: E402

# o que a API importa, a senha do painel (bcrypt) e quem instala o chat (uv)
BIBLIOTECAS = ("numpy", "fastapi", "uvicorn", "bcrypt", "uv")


def faltando(nomes=BIBLIOTECAS) -> list[str]:
    """As bibliotecas que não estão instaladas (procura sem importar: é rápido)."""
    return [nome for nome in nomes if importlib.util.find_spec(nome) is None]


# os arquivos fora do Git que moravam em sistema/ (até 05/11/2026) e em plataforma/ (até 18/11/2026): (de onde, para
# onde), a partir da raiz
DA_PASTA_ANTIGA = (("plataforma/.env", "lastrea/.env"), ("plataforma/chat/.env", "lastrea/chat/.env"),
                   ("plataforma/dados", "lastrea/data"), ("sistema/.env", "lastrea/.env"),
                   ("sistema/chat/.env", "lastrea/chat/.env"), ("sistema/dados", "lastrea/data"))


def migrar_da_pasta_antiga(raiz: Path = comum.RAIZ) -> list[str]:
    """Leva as chaves e os registros de sistema/ para lastrea/, só se o destino ainda não existe."""
    movidos = []
    for de, para in DA_PASTA_ANTIGA:
        origem, destino = raiz / de, raiz / para
        if origem.exists() and not destino.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(origem), str(destino))
            movidos.append(f"{de} -> {para}")
    return movidos


def apontar_o_venv(site: Path | None = None, dentro_de_venv: bool | None = None) -> Path | None:
    """22/11/2026: o repositório é a própria pasta do pacote (C:\\Lastrea\\lastrea). Para "python -m lastrea.algo" funcionar
    de dentro dela, o venv precisa saber da pasta de cima (C:\\Lastrea): uma linha num arquivo .pth do site-packages, que
    o Python lê ao abrir. Só dentro de um venv (o Python do sistema não é mexido), e só se a linha ainda não está lá.
    Devolve o arquivo gravado, ou None."""
    import sysconfig
    if dentro_de_venv is None:
        dentro_de_venv = sys.prefix != sys.base_prefix
    if not dentro_de_venv:
        return None
    site = Path(site or sysconfig.get_paths()["purelib"])
    pth = site / "lastrea_repositorio.pth"
    if pth.exists() and pth.read_text(encoding="utf-8").strip() == str(comum.RAIZ):
        return None
    site.mkdir(parents=True, exist_ok=True)
    pth.write_text(str(comum.RAIZ) + "\n", encoding="utf-8")
    return pth


def preparar_chaves(pasta: Path = comum.PASTA) -> bool:
    """Cria as chaves se faltar alguma metade. Devolve True se criou agora."""
    if chaves_existem(pasta):
        return False
    gravar_chave_nova(pasta)
    return True
