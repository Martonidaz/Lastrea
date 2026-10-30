# ADR-0002: Pipeline medalhão em cinco camadas, com a saída do LLM na Bronze como dado não confiável

**Status:** aceita · **Data:** 11/10/2026

## Contexto

A tese trata a alucinação como um defeito de exatidão, isto é, de qualidade de dados. A engenharia de dados tem padrões para isso: camadas, restrições, quarentena e linhagem.

## Decisão

Landing → Bronze → Silver → Gold → Serving, cada camada com o seu controle: SHA-256 e manifesto na Bronze; esquema único e chave `fonte:local` na Silver; quarentena e reconciliação (112 = 110 + 2) na Gold; V1 a V3 e C na Serving. Cada busca e cada resposta do modelo volta à Bronze como registro só acrescentado.

## Consequências

- + linhagem completa e reprodutível; toda resposta do modelo é auditável;
- − a Bronze recebe também os registros da Serving (buscas e respostas), o que fecha um laço Bronze → … → Serving → Bronze que os diagramas mostram (D3).

## Fontes

- `docs/11`, seção 4
- TCC, 2.4 (Quadro 1) e 3.2
- `experimento/base.py` (`ingerir`, `construir_silver`, `publicar_gold`, `Indice`)
