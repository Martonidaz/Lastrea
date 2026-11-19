# Os cinco passos de subir a Lastrea (29/10 a 18/11/2026)

Guardados como registro: de 29/10 a 18/11, a Lastrea subia em cinco passos, um por pasta, em três terminais
(ADR-0017). Em 18/11 eles deram lugar ao `python start.py`, na raiz, e aos botões do painel (ADR-0018:
`academic/docs/adr/0018_one_script_and_services_from_the_panel.md`). Estes scripts não rodam mais daqui: eles
procuravam o `common.py` na pasta de cima, que agora é `lastrea/operations/common.py`.

O que saiu com eles e não voltou (ainda): o chat na rede local (`step4_chat --rede`) e pela internet
(`step4_chat --publico`). Se fizerem falta, voltam como opções do `start.py`.
