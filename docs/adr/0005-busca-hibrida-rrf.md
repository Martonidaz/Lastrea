# ADR-0005: Busca híbrida BM25 + densa (bge-m3), fundida por RRF (k = 60), com as vizinhas até 6.000 caracteres

**Status:** aceita · **Data:** 11 e 12/10/2026

## Contexto

As perguntas têm termos exatos ("come-cotas") e paráfrases; as notas do BM25 e do cosseno estão em escalas diferentes e não se somam.

## Decisão

Duas listas fundidas pela posição (fusão recíproca de posições, RRF, com k = 60); entram no contexto as 5 achadas e a vizinha de cada uma na mesma seção, até 6.000 caracteres; o reranqueador fica para depois.

## Consequências

- + a evidência está entre as 5 primeiras em 98% das perguntas do teste (recall@5): o elo fraco passa a ser a leitura do modelo, não a busca;
- − o contexto é longo para a CPU (a leitura é a maior parte do tempo).

## Fontes

- TCC, 2.2 (Equação 1, Figura 1) e 3.2
- `docs/18`, seção 5
- `experimento/base.py` (`Indice`, `rrf`, `ORCAMENTO_CONTEXTO`)
