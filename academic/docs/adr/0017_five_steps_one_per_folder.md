# ADR-0017: Subir a Lastrea em cinco passos, um por pasta, no lugar do comando único

**Status:** substituída pela ADR-0018 (18/11/2026) · **Data:** 29/10/2026

## Contexto

O comando único (`python -m sistema.iniciar`) escondia onde cada parte parava e misturava as saídas da API, do chat e do Ollama num terminal só.

## Decisão

`executar/1_preparar` a `5_abrir`, cada um com o seu script e o seu LEIA-ME; a API e o chat ficam abertos, cada um no seu terminal; o que os cinco dividem mora em `executar/comum.py` (inclusive o `127.0.0.1` no lugar de `localhost`, 29/10).

## Consequências

- + fica claro o que cada passo faz e onde parou; cada um diz qual passo resolve o que falta;
- − três terminais em vez de um.

## Fontes

- `executar/LEIA-ME.md`
- `COMECE_AQUI.md`
- `testes/test_executar.py`
- `docs/11`, andamentos de 29/10
