# ADR-0001: Respostas curtas e verificáveis, julgadas contra um gabarito, sem LLM-juiz

**Status:** aceita · **Data:** 11/10/2026

## Contexto

Avaliar resposta livre exige um juiz automático (RAGAS, NLI), que também alucina: foi o motivo de abandonar o desenho anterior. Uma afirmação sobre o risco de alucinação precisa de um juiz que não erre do mesmo jeito.

## Decisão

O modelo responde num JSON fixo (o estado RESPONDE ou NAO_CONSTA, o valor com até 60 caracteres e o rótulo do trecho citado). A avaliação compara valores normalizados (percentual, valor em R$, prazo, horário, número, sim/não) com um gabarito conferido no original.

## Consequências

- + o juiz é determinístico, e a validação (V1 a V3) e a consistência (C) podem comparar valores;
- − perguntas abertas ("como funciona o come-cotas?") tendem a "Não encontrei": o escopo de perguntas é estreito, e isso é declarado no texto (4.3, a indecidibilidade da verificação geral).

## Fontes

- `docs/11`, seção 5
- `docs/18`, seção 5
- TCC, 2.5 e 4.3
- `experimento/base.py` (`ESQUEMA`)
- `experimento/avaliar.py` (`julgar`)
