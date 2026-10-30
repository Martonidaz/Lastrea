# ADR-0013: Dois vocabulários, texto × código, traduzidos só na exibição

**Status:** aceita · **Data:** 17/10/2026 (configurações) e 30/10/2026 (lote 4)

## Contexto

O código congelado guarda chaves curtas (B0…A3, estrato A/C, C1…C3); o texto usa nomes que o leitor entende (LLM…RAG+C+V, com/sem resposta na base, V/C/P). Mudar as chaves quebraria o congelamento.

## Decisão

As chaves dos dados não mudam; o `CONTEXT.md` é a fonte única dos nomes; o painel, o explorador, as ferramentas e o chat mostram o nome do texto.

## Consequências

- + uma língua só para a banca, sem tocar no experimento;
- − duas listas a manter em sincronia; o `test_painel_navegador.py` confere que nenhuma chave aparece nas partes do experimento.

## Fontes

- `CONTEXT.md`
- `docs/21`, achado A8 e lote 4
- `sistema/painel/estatico/painel.js` (`NOME_CONFIG`, `NOME_CONTROLE`)
