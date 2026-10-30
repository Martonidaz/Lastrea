# ADR-0010: Estudo 2 pré-registrado

**Status:** aceita · **Data:** 24 a 26/10/2026

## Contexto

As regras do papel do valor foram escritas olhando os erros das 106 perguntas: medi-las nelas daria um efeito otimista.

## Decisão

Protocolo aprovado e congelado antes (H2 do estudo 2; 120 perguntas, 88 com e 32 sem resposta na base); gerador de outra família (`llama3.1:8b`); filtro de paráfrases (cosseno > 0,90); 2º conferente LLM cego (`gemma2:9b`); conferência humana no original; selo SHA-256; `avaliar2.py` congelado antes da rodada única; só a gulosa; RAG, RAG+V e RAG+V+P sobre a mesma gulosa; *bootstrap* pareado com B = 10.000; desvios só na seção 9.

## Consequências

- + mede o efeito fora da amostra;
- − 5 arquivos de `sistema/` (e depois o fecho de 12, ADR-0016) ficam congelados até a avaliação; três desvios e dois reforços registrados na seção 9.

## Fontes

- `experimento2/PROTOCOLO.md`
- `experimento2/congelamento.json`, `congelamento_avaliar2.json`
- `docs/18`, seções 6 e 8.5
- `testes/test_estudo2.py`, `test_avaliar2.py`
