# ADR-0004: Só CPU, com a trava na própria requisição e o registro do processador

**Status:** aceita · **Data:** 14 e 15/10/2026

## Contexto

O driver da NVIDIA apareceu no meio do protocolo. Dividir o modelo entre CPU e GPU mudaria a ordem das somas em ponto flutuante (que não é associativa) e daria um ganho estimado de só 1,35 vez (Lei de Amdahl, teto de 2,4).

## Decisão

`num_gpu = 0` em toda chamada; o `responder` grava o processador de cada resposta e para na primeira chamada fora da CPU; a GPU só se mede depois, à parte (`ferramentas/gpu`).

## Consequências

- + 21 de 21 chamadas idênticas refeitas na mesma ordem;
- − cerca de 2 min por pergunta; a ordem das chamadas passa a fazer parte do experimento: nenhuma outra chamada ao Ollama durante uma rodada (vale também para o estudo 2).

## Fontes

- `docs/12`, seções 1.3 a 1.8
- TCC, 3.3
- `experimento/base.py` (`SO_CPU`, `registrar_processador`)
- `ferramentas/LEIA-ME.md`, seção 6
