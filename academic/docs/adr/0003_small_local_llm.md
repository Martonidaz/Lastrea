# ADR-0003: LLM pequeno e local: Qwen2.5-3B no Ollama, com a saída presa ao esquema; embeddings bge-m3

**Status:** aceita · **Data:** 10 a 12/10/2026

## Contexto

O equipamento é comum (Intel Core i5-7200U, 20 GB de memória, uma GPU de 2 GB sem uso útil), e os dados de uma corretora não saem da máquina.

## Decisão

`qwen2.5:3b` (digest `357c53fb659c`), janela de 4.096 tokens e até 128 tokens de resposta, com o formato JSON imposto pelo Ollama; embeddings `bge-m3` (digest `7907646426070`, 1.024 dimensões).

## Consequências

- + roda no notebook e se reproduz;
- − a leitura do contexto é 57% do tempo (143 s por pergunta nas 7 chamadas; `CONTEXT.md`, seção 8); um modelo de 7B seria cerca de 2 vezes mais lento; os resultados podem não valer para modelos maiores (limitação declarada no texto).

## Fontes

- `docs/12`, seção 1 e 6
- `docs/18`, seção 5
- TCC, 3.2 e 3.3 (Quadro 4)
- `experimento/base.py` (`montar_chamada`)
- `ferramentas/linhagem/linhagem.json` (`parametros`)
