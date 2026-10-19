"""O código congelado do experimento (codigo-base/base.py), importado sem copiar nada.

A plataforma não reimplementa a busca, a resposta nem os controles: chama as mesmas funções que produziram os
resultados do TCC. Assim, o que o chat entrega é o que o experimento mediu, e o teste de equivalência
(testes/test_plataforma.py) prova isso pergunta por pergunta. Se um dia a plataforma precisar de uma versão
diferente de alguma função, a nova versão mora num módulo da plataforma, e o codigo-base continua intocado."""
import sys

from ..configuracao import carregar


def importar():
    codigo = carregar().codigo
    if not (codigo / "base.py").exists():
        raise RuntimeError(f"não achei base.py em {codigo}: ajuste PLATAFORMA_CODIGO no plataforma/.env")
    if str(codigo) not in sys.path:
        sys.path.insert(0, str(codigo))
    import base  # noqa: E402  (o base.py congelado)
    return base


base = importar()
