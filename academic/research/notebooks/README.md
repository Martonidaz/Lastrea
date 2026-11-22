# estudo: as contas do TCC, para entender e refazer

Aqui ficam dois tipos de material, com o mesmo objetivo: entender cada conta do texto a ponto de refazê-la sozinho.

- **`equations.md`**: todas as equações e contas do TCC, uma por uma, com o significado de cada símbolo, um exemplo
  resolvido com os números de verdade e exercícios com resposta. Para ler com **lápis e papel**, sem computador.
- **Os 7 cadernos (`.ipynb`)**: as mesmas contas feitas em Python com os dados gravados do experimento, com gráficos e
  explicações entre as células. Cada caderno **confere** os números oficiais com `assert`: se um número recalculado
  não bater com o do texto, ele para com `AssertionError`.

A ordem sugerida: ler a seção do `equations.md`, fazer o exemplo à mão, e só então abrir o caderno para ver a mesma
conta feita sobre as 106 perguntas.

## 1. Como abrir os cadernos

**No VS Code (o jeito recomendado):**

1. Instale as extensões **Python** e **Jupyter** (da Microsoft).
2. Abra a pasta do repositório (`Arquivo › Abrir Pasta...` › `Lastrea`) e, nela, o caderno.
3. No canto de cima, à direita, clique em **Select Kernel** › **Python Environments** › `C:\Lastrea\lastrea\venv\Scripts\python.exe`.
   O *kernel* é o Python que executa as células; tem de ser o do ambiente do TCC, que já tem o `ipykernel` e o
   `numpy` (vieram com o `requirements.txt` da raiz).
4. **Run All** roda tudo, de cima para baixo. Para ir aos poucos: Shift+Enter roda uma célula e passa para a próxima.

Os cadernos estão salvos **com as saídas**: dá para ler tudo, inclusive os gráficos, sem rodar nada (no VS Code ou no
próprio GitHub). Rodar de novo regrava as saídas, e o Git vai mostrar o caderno como modificado; se não quiser guardar,
`git restore estudo`.

**Sem o VS Code**, no terminal, na raiz do repositório:

```powershell
python lastrea\tests\run_notebook.py academic\research\notebooks\05_metrics.ipynb
```

Roda as células como um script e imprime o que cada uma imprime. Os gráficos viram arquivos `fig_*.png` na pasta onde
o comando rodou (o Git os ignora). É assim que o `python lastrea\tests\verify.py` confere os 7 cadernos (o nível 3).

**Os dados** vêm de `lastrea\lineage\lineage.json`, a linhagem do experimento congelado (de onde veio cada
número). Os cadernos só leem; nada que eles façam muda o experimento.

## 2. O que cada caderno explica

| Caderno | Seções do TCC | O que explica | Equações (`equations.md`) |
|---|---|---|---|
| `01_resumo_e_introducao` | Resumo, 1 e 1.1 | cada frase do resumo com os casos reais: as quatro fontes e as unidades, a busca híbrida, os dois controles, quem se abstém, o risco de 0,45 para 0,38, o IC, a revocação, o *G* e o erro sistemático; na introdução, a organização fictícia, a Cerebras, o defeito de exatidão, a metacognição; os objetivos (corpus auditável, proveniência, gabarito) | §3, §4 e §5 (a primeira vista) |
| `02_llm_e_busca` | 2.1 e 2.2 | como o modelo escolhe cada palavra (gulosa e temperatura); a BM25 passo a passo, à mão e na p076 (19,142); a busca densa, os vetores e o cosseno; o bge-m3; a RRF variável por variável; por que a busca não elimina a alucinação | §1 e §2.1 |
| `03_consistencia_e_entropia` | 2.3 | a entropia de Shannon, a entropia semântica, o valor normalizado *v*(·), o escore *s*(*x*) e a regra *s*(*x*) ≥ τ; por que estabilidade não é veracidade | §2 |
| `04_engenharia_de_dados` | 2.4 | *data lake*, *warehouse* e *lakehouse*; o medalhão num *pipeline* em miniatura; a quarentena; a reconciliação e a falha silenciosa; a citação como chave estrangeira | §7 |
| `05_metricas` | 2.5, 3.4 e 4 | VP, FP e FN; precisão, revocação, F1 e risco; a curva de risco e cobertura, o AURC (0,3765) e o *G* (0,0463); o *bootstrap* e o IC; o teste de permutação (*p* = 0,3219); a calibração do τ na validação | §3, §4 e §5 |
| `06_tamanho_da_amostra` | continuidade (5) | quantas perguntas um teste novo precisa: os erros tipo I e II, o poder, a fórmula do tamanho da amostra deduzida passo a passo, a conta à mão e em Python, a simulação, o pareamento, Bonferroni | §8 |
| `07_po_tdd_lambda_turing` | 3.3, 4.2 e 4.3 | a fronteira de Pareto entre risco, revocação e tempo; o custo esperado e a sensibilidade do τ; a fila M/M/1; o TDD no controle do papel do valor; os controles como funções e o curto-circuito (396 chamadas em vez de 636); a máquina de Turing e por que não há detector geral de alucinação | §6 e §9 |

**Os números oficiais que os cadernos conferem:** o BM25 da p076 (19,142), a RRF, as entropias, a tabela de VP, FP e
FN, o AURC (0,3765), o *G* (0,0463), a permutação (*p* = 0,3219), o *bootstrap* de H1 (Δ = 0,0778; IC de 0,0020 a
0,1650; *p* = 0,0227), os IC da Tabela 2 e o empate da F1 na calibração (0,45 em τ = 0,2 e em τ = 0,4).

## 3. Nomes no texto e no código

Os cadernos usam os códigos do experimento; o texto do TCC, desde 17/10, chama cada configuração pelo que ela usa:

| No texto | Nos cadernos e no código | O que usa |
|---|---|---|
| LLM | B0 | o modelo sem a base |
| RAG | G0 | a base, com a resposta gulosa e sem controle |
| RAG+V | G1 | + a validação (V1 formato, V2 citação, V3 valor no trecho citado) |
| RAG+C | A1 | + a consistência (*s* ≥ τ) |
| RAG+C+V | A3 | os dois controles: o artefato |

## 4. Se um caderno parar com erro

- `FileNotFoundError ... lineage.json`: o caderno não achou a pasta `ferramentas`. Abra o caderno de dentro da pasta
  do repositório (passo 2 da seção 1).
- `ModuleNotFoundError: No module named 'numpy'`: o *kernel* escolhido não é o do ambiente do TCC (passo 3).
- `AssertionError`: um número recalculado não bateu com o oficial. Isso não deveria acontecer com os dados
  congelados; rode `python lastrea\tests\verify.py` para ver se a pasta `experimento` mudou.
