# ADR-0011: O número do dia sem LLM (Selic por SQL) e a recaptura diária das fontes, sem trocar as fontes do experimento

**Status:** aceita · **Data:** 24 a 26/10/2026

## Contexto

"As fontes são estáticas." APIs diárias trazem números, não regras; e a regra que muda tem de chegar à base sem quebrar a medição.

## Decisão

A Selic (série 432 do Banco Central) vai para uma tabela Delta incremental e é respondida por SQL, com a citação da série e da data. As 4 fontes são baixadas todo dia e comparadas por SHA-256; se mudaram, são refeitas com os mesmos extratores numa pasta de trabalho, e as unidades alteradas ficam pendentes de reconferência. Agendar a tarefa diária é decisão do Daniel.

## Consequências

- + onde dá para não depender do modelo, não se depende; o gabarito ganha data (*time travel*);
- − a recaptura ainda não alimenta o sistema em uso nem os alertas do painel.

## Fontes

- `docs/18`, seções 8.3 e 8.7
- `docs/19`, seção 7
- `docs/23`, seção 2
- `ferramentas/recaptura/`, `ferramentas/selic/`
