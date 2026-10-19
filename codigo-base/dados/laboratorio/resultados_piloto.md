Conjunto: piloto · 20 perguntas {'A': 15, 'C': 5} · τ = 0,60 · falhas técnicas: 0

| Config. | Descrição | Entregues | Cobertura | Risco | Precisão (IC 95%) | Revocação (IC 95%) | Respondeu o que a base não tem (C) |
|---|---|---|---|---|---|---|---|
| B0 | LLM sem a base (o que ele sabe sozinho) | 6 | 0,30 | 1,00 | 0,00 (0,00–0,00) | 0,00 (0,00–0,00) | 4 |
| G0 | base, resposta única, sem controle | 16 | 0,80 | 0,50 | 0,50 (0,26–0,75) | 0,53 (0,29–0,79) | 4 |
| G1 | G0 + validação estrutural | 11 | 0,55 | 0,45 | 0,55 (0,25–0,85) | 0,40 (0,15–0,67) | 2 |
| A1 | G0 + consistência entre amostras | 15 | 0,75 | 0,53 | 0,47 (0,21–0,72) | 0,47 (0,21–0,73) | 4 |
| A3 | consistência + validação (artefato) | 10 | 0,50 | 0,50 | 0,50 (0,18–0,82) | 0,33 (0,11–0,59) | 2 |

H1 (A3 − G0, precisão = 1 − risco): Δ = 0,00, IC 95% -0,21 a 0,20, p unilateral (bootstrap) = 0,513 → H0 não rejeitada
H2 (consistência): G = -0,28, IC 95% -0,71 a 0,00, p (permutação) = 1,000, 11 respostas validadas, 45,45% erradas
Recuperação (recall@5): bm25 1,00 · densa 0,93 · hibrida 0,93