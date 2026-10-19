# Estudo — explicações e exemplos da revisão de 16/10

Cada estudo existe em dois formatos, com o mesmo conteúdo:

- `.ipynb`: caderno já executado, com as saídas e os gráficos (dá para ler sem rodar);
- `.py`: script; roda inteiro no terminal ou célula a célula no VS Code (*Run Cell* acima de cada `# %%`).

**Como rodar**, de dentro desta pasta, no ambiente do TCC (`C:\venvs\tcc`):

```
python 05_metricas.py
python 06_tamanho_da_amostra.py
python 07_po_tdd_lambda_turing.py
```

Precisa de Python 3.10+ e `numpy`. O `matplotlib` é opcional: sem ele, os gráficos são pulados; no terminal, eles viram
arquivos `fig_*.png`. Para abrir o `.ipynb` no VS Code: extensão Jupyter e `pip install ipykernel` no mesmo ambiente.
Os dados vêm de `..\extras\linhagem.json`.

| Arquivo | Pontos da revisão |
|---|---|
| `01_resumo_e_introducao` | Resumo: conector, quatro fontes (e se mais fontes ajudariam), unidades de conhecimento, busca híbrida, os dois controles com casos reais, quem se abstém, quais controles reduziram o risco, IC, revocação, *G*, erro sistemático. Introdução: organização fictícia, Cerebras, alíquota, defeito de exatidão, *pipelines* maduros, metacognição. Seção 1.1: corpus auditável, proveniência e esquema único, gabarito, a frase do objetivo d |
| `02_llm_e_busca` | 2.1: decodificação gulosa e temperatura. 2.2: BM25 passo a passo, busca densa, cosseno e norma 1, bge-m3, RRF variável por variável, por que a recuperação não elimina a alucinação |
| `03_consistencia_e_entropia` | 2.3: entropia de Shannon (*J*, *p*j, *K*, sinal, *nat*), entropia semântica (*M*, *x*, *C*i, *P*(*C*i \| *x*), caixa-preta), *v*(·), *y*0…*y*M e a indicadora, *s*(*x*) ≥ τ e a limitação |
| `04_engenharia_de_dados` | 2.4: *lakehouse* e medalhão com exemplos, um *pipeline* em miniatura, quarentena, reconciliação, falhas silenciosas, integridade referencial |
| `05_metricas` | 2.5: VP/FP/FN, *P*, *R*, F1, risco; predição seletiva, AURC, *G*; *bootstrap*; calibração do τ |
| `06_tamanho_da_amostra` | Quantas perguntas precisa um teste novo (para as ideias da Cerebras, depois da defesa): erros tipo I e II, poder, a fórmula do tamanho da amostra deduzida passo a passo, a conta à mão com o IC do TCC, a mesma conta em Python com o *bootstrap*, por que o pareamento economiza perguntas, conferência por simulação, Bonferroni para várias ideias. Fontes: NIST e-Handbook 7.2.2.2, Montgomery e Runger (2012), Efron e Tibshirani (1993), Card et al. (2020) |
| `07_po_tdd_lambda_turing` | O que pesquisa operacional, TDD, cálculo lambda e Turing trazem ao TCC, com os dados gravados: a fronteira de Pareto entre risco, revocação e tempo; o custo esperado e a análise de sensibilidade do τ (a frase da 4.2); a fila M/M/1 (quantas perguntas por hora um notebook atende); o ciclo do TDD no controle do papel do valor; os controles como funções e o curto-circuito (396 chamadas em vez de 636); uma máquina de Turing e o argumento da diagonal, por que não há detector geral de alucinação (a frase da 4.3) |

**Conferência.** Os cadernos refazem, a partir dos dados gravados, e conferem com `assert` (se algum número divergir,
param com AssertionError) os números oficiais: o BM25 da p076
(19,142), a RRF, as entropias, a tabela de VP/FP/FN, o AURC (0,3765), o *G* (0,0463), a permutação (*p* = 0,3219), o
*bootstrap* de H1 (Δ = 0,0778; IC 0,0020 a 0,1650; *p* = 0,0227), os IC da Tabela 1 e o empate da F1 na calibração
(0,45 em τ = 0,2 e 0,4).

O `verificar.py` da pasta TCC roda os cinco, junto com os outros testes (o nível 3 do README da raiz).

Os cadernos usam os códigos do experimento (B0, G0, G1, A1 e A3). No texto do TCC, desde 17/10, as configurações se
chamam pelo que usam: LLM (B0), RAG (G0), RAG+V (G1), RAG+C (A1) e RAG+C+V (A3), o artefato. A tabela completa está
no README da raiz, seção 3.
