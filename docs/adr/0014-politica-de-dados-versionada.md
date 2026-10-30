# ADR-0014: A política de dados como arquivo versionado; governança e observabilidade que não mudam decisões

**Status:** aceita · **Data:** 23/10/2026

## Contexto

A Lastrea em uso guarda perguntas e e-mails (LGPD) e depende de fontes com vigência.

## Decisão

As regras (dono, recorte e vigência de cada fonte; retenção; direitos do titular) moram em `sistema/politica_de_dados.json`, no Git; a governança as confere e mostra no painel; os alertas e as métricas só informam: nenhum deles muda uma decisão da base.

## Consequências

- + a regra tem histórico e revisão como código;
- − apagar os dados de uma pessoa não alcança tudo ainda (achado A10 do doc 21).

## Fontes

- `sistema/LEIA-ME.md`, seção 7
- `docs/15`
- `sistema/governanca.py`, `sistema/observabilidade.py`
