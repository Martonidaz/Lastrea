"""A preparação que o start.py faz antes de subir a API (o que era o passo 1 até 18/11; academic/docs/adr/0018).

Só faz algo de verdade na primeira vez; nas outras, só confere:
  1. as bibliotecas que a API usa estão instaladas? (se não: pip install -r requirements.txt);
  2. as chaves existem? Na primeira vez, cria a chave da API e os dois arquivos de configuração, fora do Git, na raiz
     do repositório:
       .env        o hash da chave (a API só guarda o hash)
       .env.chat   a chave (o chat a manda em cada pedido à API)
  3. leva o que mudou de lugar no layout novo (23/11, doc 38) para o lugar novo, sem sobrescrever: o chat/.env vira
     .env.chat; e tira o atalho antigo do venv (lastrea_repositorio.pth), que o pip install -e . substituiu.
"""
import importlib.util
import shutil
import sys
import sysconfig
from pathlib import Path

from lastrea.governance.access.api_key import chaves_existem, gravar_chave_nova
from lastrea.operations import common as comum

# o que a API importa, a senha do painel (bcrypt) e quem instala o chat (uv)
BIBLIOTECAS = ("numpy", "fastapi", "uvicorn", "bcrypt", "uv")


def faltando(nomes=BIBLIOTECAS) -> list[str]:
    """As bibliotecas que não estão instaladas (procura sem importar: é rápido)."""
    return [nome for nome in nomes if importlib.util.find_spec(nome) is None]


# os arquivos fora do Git que mudaram de lugar: (de onde, para onde), a partir da raiz do repositório. 23/11 (doc 38): o
# pacote foi para src/lastrea, e o .env do chat, que morava em chat/, foi para a raiz como .env.chat
DA_PASTA_ANTIGA = (("chat/.env", ".env.chat"),)


def migrar_da_pasta_antiga(raiz: Path = comum.RAIZ) -> list[str]:
    """Leva cada arquivo para o lugar novo, só se o destino ainda não existe (nunca sobrescreve)."""
    movidos = []
    for de, para in DA_PASTA_ANTIGA:
        origem, destino = raiz / de, raiz / para
        if origem.exists() and not destino.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(origem), str(destino))
            movidos.append(f"{de} -> {para}")
    return movidos


def remover_pth_antigo(site: Path | None = None) -> Path | None:
    """Até 23/11, um arquivo lastrea_repositorio.pth no venv punha a pasta de cima (C:\\Lastrea) no caminho do Python,
    para o "import lastrea" achar o repositório. Com o pacote instalado (pip install -e .), ele sobra: sai. Devolve o
    arquivo removido, ou None."""
    pth = Path(site or sysconfig.get_paths()["purelib"]) / "lastrea_repositorio.pth"
    if not pth.exists():
        return None
    pth.unlink()
    return pth


def preparar_chaves(pasta: Path = comum.RAIZ) -> bool:
    """Cria as chaves se faltar alguma metade. Devolve True se criou agora."""
    if chaves_existem(pasta):
        return False
    gravar_chave_nova(pasta)
    return True
