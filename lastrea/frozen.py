"""A ponte para o código congelado do experimento (lastrea/frozen_experiment/base.py), importado sem copiar nada.

O sistema não reimplementa a busca, a resposta nem os controles: chama as mesmas funções que produziram os
resultados do TCC. Assim, o que o chat entrega é o que o experimento mediu, e o teste de equivalência
(lastrea/tests/test_system.py) prova isso pergunta por pergunta. Se um dia o sistema precisar de uma versão
diferente de alguma função, a nova versão mora num módulo do sistema, e a pasta experimento continua intocada.

Quem usa: camadas.py, resposta/, busca/ (pelo índice), controles/, modelos/ e api/formato.py, sempre com
`from ..congelado import base` (ou `from .congelado import base`)."""
import sys

from lastrea.configuration import carregar


def importar():
    codigo = carregar().codigo
    if not (codigo / "base.py").exists():
        raise RuntimeError(f"não achei base.py em {codigo}: ajuste LASTREA_CODIGO no lastrea/.env")
    if str(codigo) not in sys.path:
        sys.path.insert(0, str(codigo))
    import base  # noqa: E402  (o base.py congelado)
    return base


base = importar()
