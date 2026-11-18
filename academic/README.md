# academic: o que a plataforma não usa para funcionar

**Desde 18/11/2026** (pedidos do Daniel, 17h38 e 19h23). A raiz do repositório tem duas pastas: `lastrea/`, com tudo o
que a Lastrea precisa para rodar e ser conferida (o código, o experimento congelado que ela chama, o domínio, os
passos que a sobem e os testes), e esta, com o resto. As subpastas são as de antes, com nomes em inglês (`git mv`:
nenhum byte mudou, e o Git guarda a história de cada arquivo; a tabela completa está em
`docs/37_en_us_reorganization.md`).

| Pasta | O que é | Antes de 18/11 | Explicação de cada arquivo |
|---|---|---|---|
| `text/` | o TCC 24 entregue (e os anteriores), em `.pdf` e `.docx`, e a fonte que os gera | `texto/` | `text/README.md` |
| `docs/` | o diário, as propostas, as decisões (`adr/`), os diagramas e onde estamos | `docs/` | `docs/README.md` |
| `research/notebooks/` | os 7 cadernos que refazem cada número do texto (o nível 3 do `verify` os roda) e o `equations.md` | `pesquisa/contas/` | `research/notebooks/README.md` |
| `research/study2/` | o estudo 2, pré-registrado (trabalho futuro; a rodada é no ramo `tcc16-objetividade`) | `pesquisa/estudo2/` | `research/study2/README.md` |
| `tools/` | as avulsas: a simulação da fila, a medição da GPU, o grafo no Neo4j e o fluxograma | `operacao/ferramentas/` | `tools/README.md` |
| `history/` | o que não se usa mais; nada foi apagado | `historico/` | `history/README.md` |
| `captures/` | as capturas das conversas do chat do Claude (`visao/`, `painel/`): **só no computador, fora do Git** (36 MB de imagens) | — | — |

**Por que os testes e o experimento ficam em `lastrea/`:** o `python lastrea/tests/verify.py` é a regra de cada commit, a
API lê o `lastrea/tests/freeze.json` na subida (para conferir que o `base.py` carregado é o congelado), e a plataforma
importa o código do experimento congelado e lê os dados dele.

**Os caminhos antigos nos documentos.** Os documentos numerados de `docs/` e o `history/` guardam os caminhos de quando
foram escritos: são o registro. O TCC 24 entregue cita `pesquisa/contas/EQUACOES.md`,
`operacao/ferramentas/fila/simulacao.json` e `plataforma/linhagem/linhagem.json`; o `README.md` da raiz, seção 9, é a
ponte.

**As 15 conferências do estudo 2 se perderam em 18/11** (a pasta antiga foi apagada e a Lixeira esvaziada antes da
cópia de segurança): o `research/study2/conferencia.jsonl` está vazio, como no GitHub. Quem rodar o estudo 2 refaz a
conferência.
