# ADR-0008: A Lastrea em uso reutiliza o código congelado pela ponte, com teste de equivalência

**Status:** aceita · **Data:** 17 e 22/10/2026

## Contexto

A demonstração precisa decidir exatamente como o experimento mediu; reescrever a busca ou os controles abriria a dúvida.

## Decisão

`sistema/` não reimplementa busca, mensagem nem controles: importa `experimento/base.py` pela ponte `sistema/congelado.py`. O `testes/test_sistema.py` prova, nas 106 perguntas e nas combinações de controles, que o sistema decide igual ao `avaliar.julgar`. O caminho de resposta usa o curto-circuito (as amostras só depois da validação: 396 chamadas em vez de 636, as mesmas decisões).

## Consequências

- + a equivalência é provada a cada `verificar.py`;
- − acoplamento direto a um módulo de cerca de 1.100 linhas, inclusive a funções internas; a ponte depende do `.env` (`LASTREA_CODIGO`) para achar o código.

## Fontes

- `sistema/LEIA-ME.md`, seções 1, 2 e 4
- `sistema/congelado.py`
- `sistema/resposta/responder.py`
- `testes/test_sistema.py`
