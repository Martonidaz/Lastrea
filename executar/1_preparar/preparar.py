r"""Passo 1 de 5: conferir as bibliotecas e criar as chaves (só faz algo de verdade na primeira vez).

    python executar\1_preparar\preparar.py

Na raiz do repositório, com o ambiente do TCC ativo (C:\Lastrea\.venv\Scripts\Activate.ps1). Termina na hora e pode ser
rodado quantas vezes quiser: o que já está pronto, ele só confere.

  1. as bibliotecas que a API e o chat usam estão instaladas? (se não: pip install -r requirements.txt);
  2. as chaves existem? Na primeira vez, cria a chave da API e os dois arquivos de configuração, fora do Git:
       sistema\.env        o hash da chave (a API só guarda o hash)
       sistema\chat\.env   a chave (o chat a manda em cada pedido à API)
  3. cria a pasta sistema\dados, onde ficam os registros (fora do Git: tem perguntas e e-mails).
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # a pasta executar (o comum.py)
import comum  # noqa: E402

from sistema.acesso.chave_api import chaves_existem, gravar_chave_nova  # noqa: E402

# o que cada passo importa: a API (passo 3), a senha do painel (bcrypt) e quem instala o chat (uv, passo 4)
BIBLIOTECAS = ("numpy", "fastapi", "uvicorn", "bcrypt", "uv")


def faltando(nomes=BIBLIOTECAS) -> list[str]:
    """As bibliotecas que não estão instaladas (procura sem importar: é rápido)."""
    return [nome for nome in nomes if importlib.util.find_spec(nome) is None]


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
                         "repositório: pip install -r requirements.txt (COMO_EXECUTAR.md, seção 2)")
    print(f"  bibliotecas: ok ({', '.join(BIBLIOTECAS)})")
    if preparar_chaves():
        print("  chaves: criadas agora (sistema\\.env e sistema\\chat\\.env; não compartilhe esses arquivos)")
    else:
        print("  chaves: já existiam (sistema\\.env e sistema\\chat\\.env)")
    comum.LOGS.mkdir(parents=True, exist_ok=True)
    print(f"  registros: {comum.LOGS}")
    comum.proximo(f"{comum.COMANDO[2]}   (sem o Ollama, pule para o passo 3 com --reproducao)")


if __name__ == "__main__":
    main()
