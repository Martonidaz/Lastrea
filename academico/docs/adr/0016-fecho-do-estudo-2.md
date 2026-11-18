# ADR-0016: O congelamento do fecho do estudo 2 e o registro do ambiente da rodada

**Status:** aceita · **Data:** 27/10/2026

## Contexto

O `avaliar2.py` carrega 12 arquivos de `sistema/` que o protocolo não congelava; e o protocolo exige a versão do Ollama, que o avaliador não grava.

## Decisão

O `testes/congelamento_fecho_estudo2.json` guarda o SHA-256 dos 12 arquivos, conferido pelo `test_fecho_estudo2.py`, que recalcula o fecho a cada execução; antes da rodada, o `ferramentas/estudo2/preparar_rodada.py` recusa outra configuração, outro digest, modelo na memória, porta ocupada ou mudança sem commit, e grava o `ambiente_rodada.json`. Registrado como reforço, não desvio (PROTOCOLO, seção 9).

## Consequências

- + a rodada única é verificável;
- − 17 arquivos de `sistema/` ficam congelados até a avaliação do estudo 2.

## Fontes

- `docs/21`, CR1 e CR2
- `experimento2/PROTOCOLO.md`, seção 9
- `testes/test_fecho_estudo2.py`
- `ferramentas/estudo2/preparar_rodada.py`
