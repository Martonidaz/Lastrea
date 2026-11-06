Conjunto: teste · 74 perguntas {'A': 54, 'C': 20} · τ = 0,40 · falhas técnicas: 0

| Config. | Descrição | Entregues | Cobertura | Risco | Precisão (IC 95%) | Revocação (IC 95%) | Respondeu o que a base não tem (C) |
|---|---|---|---|---|---|---|---|
| B0 | LLM sem a base (o que ele sabe sozinho) | 28 | 0,38 | 0,89 | 0,11 (0,00–0,24) | 0,06 (0,00–0,12) | 7 |
| G0 | base, resposta única, sem controle | 53 | 0,72 | 0,45 | 0,55 (0,41–0,68) | 0,54 (0,40–0,67) | 9 |
| G1 | G0 + validação estrutural | 41 | 0,55 | 0,39 | 0,61 (0,46–0,76) | 0,46 (0,33–0,60) | 6 |
| A1 | G0 + consistência entre amostras | 52 | 0,70 | 0,44 | 0,56 (0,42–0,69) | 0,54 (0,40–0,67) | 9 |
| A3 | consistência + validação (artefato) | 40 | 0,54 | 0,38 | 0,62 (0,47–0,77) | 0,46 (0,33–0,60) | 6 |

H1 (A3 − G0, precisão = 1 − risco): Δ = 0,08, IC 95% 0,00 a 0,16, p unilateral (bootstrap) = 0,023 → H0 rejeitada
H2 (consistência): G = 0,05, IC 95% -0,23 a 0,34, p (permutação) = 0,322, 41 respostas validadas, 39,02% erradas
Recuperação (recall@5): bm25 0,98 · densa 0,96 · hibrida 0,98
Processador das chamadas: cpu 518