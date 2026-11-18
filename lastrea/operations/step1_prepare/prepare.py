r"""Passo 1 de 5: conferir as bibliotecas e criar as chaves (só faz algo de verdade na primeira vez).

    python lastrea\operations\step1_prepare\prepare.py

Na raiz do repositório, com o ambiente do TCC ativo (C:\Lastrea\venv\Scripts\Activate.ps1). Termina na hora e pode ser
rodado quantas vezes quiser: o que já está pronto, ele só confere.

  1. as bibliotecas que a API e o chat usam estão instaladas? (se não: pip install -r requirements.txt);
  2. as chaves existem? Na primeira vez, cria a chave da API e os dois arquivos de configuração, fora do Git:
       lastrea\.env        o hash da chave (a API só guarda o hash)
       lastrea\chat\.env   a chave (o chat a manda em cada pedido à API)
  3. cria a pasta lastrea\dados, onde ficam os registros (fora do Git: tem perguntas e e-mails).

Desde 05/11/2026 (TCC 18), a pasta sistema\ se chama lastrea\. Os arquivos fora do Git (as duas chaves e a pasta
dos registros) não mudam de lugar sozinhos com o git pull: na primeira vez, este passo os leva de sistema\ para
lastrea\, sem sobrescrever nada que já exista lá.
"""
import importlib.util
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # a pasta operacao (o common.py)
import common as comum  # noqa: E402

from lastrea.governance.access.api_key import chaves_existem, gravar_chave_nova  # noqa: E402

# o que cada passo importa: a API (passo 3), a senha do painel (bcrypt) e quem instala o chat (uv, passo 4)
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


def preparar_chaves(pasta: Path = comum.PASTA) -> bool:
    """Cria as chaves se faltar alguma metade. Devolve True se criou agora."""
    if chaves_existem(pasta):
        return False
    gravar_chave_nova(pasta)
    return True


def main() -> None:
    comum.comecar(1, "bibliotecas e chaves")
    print(f"  Python {sys.version.split()[0]} em {sys.executable}")
    faltam = faltando()
    if faltam:
        raise SystemExit(f"  faltam bibliotecas ({', '.join(faltam)}). Com o ambiente do TCC ativo, na raiz do "
                         "repositório: pip install -r requirements.txt (README.md, seção 4)")
    print(f"  bibliotecas: ok ({', '.join(BIBLIOTECAS)})")
    for movido in migrar_da_pasta_antiga():
        print(f"  da pasta antiga (TCC 18): {movido}")
    if preparar_chaves():
        print("  chaves: criadas agora (lastrea\\.env e lastrea\\chat\\.env; não compartilhe esses arquivos)")
    else:
        print("  chaves: já existiam (lastrea\\.env e lastrea\\chat\\.env)")
    comum.LOGS.mkdir(parents=True, exist_ok=True)
    print(f"  registros: {comum.LOGS}")
    comum.proximo(f"{comum.COMANDO[2]}   (sem o Ollama, pule para o passo 3 com --reproducao)")


if __name__ == "__main__":
    main()
