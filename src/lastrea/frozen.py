"""A ponte para o código congelado do experimento (frozen_experiment/), importado sem copiar nada.

O sistema não reimplementa a busca, a resposta nem os controles: chama as mesmas funções que produziram os
resultados do TCC. Assim, o que o chat entrega é o que o experimento mediu, e o teste de equivalência
(tests/test_system.py) prova isso pergunta por pergunta. Se um dia o sistema precisar de uma versão diferente de
alguma função, a nova versão mora num módulo do sistema, e a pasta congelada continua intocada.

Por que a pasta entra no caminho de importação (o único lugar da Lastrea que faz isso; doc 38): o código congelado
é uma pasta de scripts, e não um pacote; eles se importam pelo nome curto (`from base import ...`, `from selecao
import ...`). Transformá-la em pacote mudaria o SHA-256 dos arquivos. Esta ponte é o adaptador: põe a pasta no
caminho uma vez, sem gravar __pycache__ dentro dela, e devolve o módulo pedido.

Quem usa: `from lastrea.frozen import base` (ou `importar("avaliar")`, `importar("selecao")`)."""
import importlib
import sys
from pathlib import Path
from types import ModuleType

from lastrea.configuration import carregar


def importar(nome: str = "base", codigo: Path | None = None) -> ModuleType:
    """O módulo `nome` da pasta congelada (a da configuração, ou `codigo`, quando a linhagem recebe outra)."""
    codigo = Path(codigo) if codigo else carregar().codigo
    if not (codigo / "base.py").exists():
        raise RuntimeError(f"não achei base.py em {codigo}: ajuste LASTREA_CODIGO no .env")
    if str(codigo) not in sys.path:
        sys.path.insert(0, str(codigo))
    antes, sys.dont_write_bytecode = sys.dont_write_bytecode, True     # nada de __pycache__ na pasta congelada
    try:
        return importlib.import_module(nome)
    finally:
        sys.dont_write_bytecode = antes


base = importar()
