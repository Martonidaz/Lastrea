# ADR-0007: Congelamento por tag e pelo SHA-256 de cada arquivo, conferido a cada verificação; bytes preservados

**Status:** aceita · **Data:** 15/10/2026 (tag) e 19/10/2026 (repositório)

## Contexto

É preciso provar que o teste avaliou um sistema não ajustado a ele. O GitHub recusa o histórico em que a tag nasceu (um .zip de outra disciplina com mais de 100 MB).

## Decisão

A tag `protocolo-congelado` (commit `d14863c` do repositório Faculdade, só no disco); o `testes/congelamento.json` guarda o SHA-256 dos 34 arquivos, conferido no nível 0 do `verificar.py`; nada se acrescenta a `experimento/`; o `.gitattributes` com `* -text` (sem conversão de fim de linha).

## Consequências

- + a prova se reproduz sem a tag;
- − tudo o que vem depois mora fora de `experimento/`, mesmo o que conceitualmente pertence a ele (LEIA-ME, testes novos).

## Fontes

- `README.md`, seções 3 e 6
- `CLAUDE.md`
- `testes/conferir_congelamento.py`
- `.gitattributes`
