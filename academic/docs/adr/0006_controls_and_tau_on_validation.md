# ADR-0006: Controles determinísticos (V) e consistência (C), com o τ calibrado só na validação; a base não lê o gabarito

**Status:** aceita · **Data:** 11 a 15/10/2026

## Contexto

Compara-se um sinal do próprio modelo (a consistência entre amostras) com regras sobre o dado (a validação). O limiar não pode ser ajustado olhando o teste.

## Decisão

A base entrega só se o modelo respondeu e todos os controles ligados aprovam. O τ ∈ {0,2; 0,4; …; 1,0} é o de maior F1 do RAG+C+V na validação (τ = 0,4, no empate com 0,2 vale o maior). O único valor que passa do laboratório para a base é o τ.

## Consequências

- + as 5 configurações saem do mesmo registro de respostas: as diferenças são atribuíveis aos controles;
- − a consistência não separou certas de erradas (*G* = 0,05) e custa 5 chamadas: na operação, RAG+V é a configuração eficiente (86 s contra 134 s, risco 0,390 contra 0,375).

## Fontes

- TCC, 3.4 e 4.2
- `experimento/avaliar.py` (`calibrar`)
- `experimento/dados/laboratorio/tau.json`
