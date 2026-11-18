# ferramentas: o que lê o experimento sem mexer nele

Tudo aqui **lê** a pasta `experimento` (congelada) e nada escreve nela. Por isso esta pasta fica ao lado dela, nunca
dentro: o que veio depois do congelamento (15/10/2026) mora fora, para não haver dúvida sobre qual código produziu os
resultados do TCC. Nenhuma ferramenta é necessária para o TCC; elas servem para entender, conferir e mostrar.

Todos os comandos abaixo rodam **na raiz do repositório**, com o ambiente do TCC ativo (o `README.md`, seção 4).
Cada script acha os seus arquivos pelo próprio caminho, então também funcionam de outra pasta.

```
academic/tools/
├── linhagem/
│   ├── export_lineage.py    lastrea/frozen_experiment/dados → lineage.json, conferindo 7 coisas antes de gravar
│   ├── lineage.json           a linhagem inteira num arquivo (1,3 MB), gerada em 16/10; está no Git
│   ├── explore.py             o explorador no terminal: resumo, etapas, fontes, pergunta, unidade, perguntas
│   └── check_answer_key.py    a conferência humana do gabarito, no terminal → conferencias/<nome>.jsonl
├── fluxograma/
│   └── flowchart.html         o caminho de uma pergunta, de cima para baixo; abre com dois cliques
├── neo4j/
│   ├── load.py             põe a linhagem num Neo4j (tudo com MERGE: rodar de novo não duplica)
│   └── queries.cypher        16 consultas prontas, cada uma com o resultado esperado
├── gpu/
│   └── compare_processors.py   mede o modelo na GPU e compara com o registro da CPU → medicoes/
├── lakehouse/                  L1: as camadas como tabelas Delta, consultadas em SQL pelo DuckDB (LEIA-ME próprio)
├── recaptura/                  R1: a recaptura diária das 4 fontes, com SHA-256 e quarentena (LEIA-ME próprio)
├── selic/                      R2: a meta Selic do Banco Central numa tabela Delta, sem o LLM (LEIA-ME próprio)
└── estudo2/                    o que cerca o estudo 2: a janela de conferência e a conferência antes da rodada
```

| Arquivo | O que é | Quem chama | Rodar? |
|---|---|---|---|
| `linhagem/exportar_linhagem.py` | recalcula, com as funções congeladas, o caminho de cada dado (do arquivo da landing até a decisão sobre cada pergunta) e grava o `lineage.json` | você, se quiser refazer (seção 2) | não precisa: o `lineage.json` já está gerado |
| `linhagem/linhagem.json` | a linhagem: 14 arquivos, as ligações entre eles, 4 fontes, 112 unidades, 106 perguntas com as buscas, as respostas, os controles e as decisões | o painel (partes 5 a 9), o `explore.py`, o `check_answer_key.py`, a carga do Neo4j, os cadernos de `academic/research/notebooks/` | — |
| `linhagem/explorar.py` | o explorador no terminal | você | sim, quando quiser (seção 3) |
| `linhagem/conferir_gabarito.py` | a conferência humana do gabarito, pergunta por pergunta | você, ou um segundo conferente | sim, se for conferir (seção 3) |
| `fluxograma/fluxograma.html` | o fluxograma da Lastrea, para ler ou imprimir | você | abrir no navegador (seção 4) |
| `neo4j/carregar.py` | a carga da linhagem num banco de grafos | você, com o Neo4j aberto | opcional (seção 5) |
| `neo4j/consultas.cypher` | as consultas para colar no Neo4j Browser | você | opcional (seção 5) |
| `gpu/comparar_processadores.py` | a medição da GPU, fora do protocolo | você | opcional, ~35 a 50 min (seção 6) |
| `lakehouse/` | o L1: as 10 tabelas Delta, as 8 restrições de qualidade em SQL e a Tabela 2 recalculada | você | `python lastrea\layers\lakehouse\lakehouse.py exportar` (`lakehouse/README.md`) |
| `recaptura/` | o R1: baixa as 4 fontes, compara o SHA-256 e põe em quarentena o que mudou | você (ou a tarefa diária, se você agendar) | `python lastrea\layers\recapture\recapture.py` (`recaptura/README.md`) |
| `selic/` | o R2: a série 432 do Banco Central numa tabela Delta, consultada sem o LLM | você | `python lastrea\domain\brokerage\selic\selic.py atualizar` (`selic/README.md`) |
| `estudo2/` | a janela da sua conferência das candidatas e a conferência do ambiente antes da rodada única | você | `python academic\research\study2\ferramentas\conferir_janela.py` (`estudo2/README.md`) |

Os testes: `lastrea/tests/test_tools.py` (linhagem, explorador, gabarito, Neo4j e GPU; seção 1), `test_lakehouse.py`,
`test_recapture.py`, `test_selic.py`, `test_review_window.py` e `test_prepare_run.py`, todos no `verify.py`.

**Dois nomes parecidos:** o `lastrea/lineage/check_answer_key.py` é a conferência **humana** (você lê e decide);
o `lastrea/frozen_experiment/conferir.py`, congelado, foi a conferência **automática** do gabarito nos originais, em 15/10.

## 1. Conferir que tudo funciona (cerca de 1 minuto)

```powershell
python lastrea\tests\test_tools.py
```

É o nível 2 do `python lastrea\tests\verify.py`, que já o roda. O teste:

1. roda o exportador sobre a pasta `lastrea\frozen_experiment\dados`, na memória (não regrava o `lineage.json`);
2. confere que os números saem iguais aos do TCC, como os 24 erros de RAG (G0) divididos em 14 + 2 + 4 + 3 + 1;
3. confere os dois scripts de terminal: o resumo, as etapas, o caminho da p076, os filtros e uma conferência com um
   conferente falso, que tem de retomar de onde parou;
4. confere as linhas da carga do Neo4j e, se houver um banco de grafos à mão, carrega o grafo duas vezes (a segunda
   não pode duplicar nada) e confere as 16 consultas contra os números do TCC;
5. simula uma medição da GPU;
6. confere no fim que a pasta `lastrea\frozen_experiment\dados` não mudou nenhum byte.

**Para conferir também as 16 consultas Cypher**, escolha uma das opções abaixo. Sem nenhuma, o teste confere só as
linhas da carga e termina em "tudo ok" do mesmo jeito.

**a) Neo4j Desktop (recomendada).** O banco de verdade, já instalado no seu computador.

1. Crie uma instância só para o TCC, defina a senha e inicie.
2. Rode: `python lastrea\tests\test_tools.py --neo4j-senha SUA_SENHA`.

O teste carrega a linhagem no banco, como o `load.py`; por isso, use um banco sem outros dados com os mesmos
rótulos (Pergunta, Unidade...).

**b) Docker, com o Neo4j oficial.** Um banco descartável, que some no fim:

```powershell
docker run -d --name neo4j-tcc -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/senha-de-teste neo4j:5.26
# espere uns 30 s o banco subir
python lastrea\tests\test_tools.py --neo4j-senha senha-de-teste
docker rm -f neo4j-tcc
```

**c) O motor embutido (`falkordblite`), em Linux.** Ele só instala com a glibc 2.39 ou mais nova (Ubuntu 24.04,
Debian 13); o Ubuntu 22.04, padrão do WSL até 2024, não serve.

- No WSL (`wsl --install -d Ubuntu-24.04`):

  ```bash
  sudo apt install -y python3-venv
  cd "/mnt/c/Lastrea"
  python3 -m venv ~/venv-tcc && ~/venv-tcc/bin/pip install numpy falkordblite
  PYTHONDONTWRITEBYTECODE=1 ~/venv-tcc/bin/python lastrea/tests/test_tools.py
  ```

- No Docker, na raiz do repositório:

  ```powershell
  docker run --rm -v "${PWD}:/tcc" -w /tcc -e PYTHONDONTWRITEBYTECODE=1 python:3.12-slim-trixie sh -c "pip install -q numpy falkordblite && python lastrea/tests/test_tools.py"
  ```

O `PYTHONDONTWRITEBYTECODE=1` evita que o Python do Linux grave arquivos `.pyc` na sua pasta do OneDrive.

## 2. A linhagem: de onde veio cada número

```powershell
python lastrea\lineage\export_lineage.py
```

Só **lê**: não chama o Ollama, não refaz a busca densa (o vetor de cada pergunta não foi gravado) e não grava nada em
`lastrea\frozen_experiment\dados`. Recalcula, com as mesmas funções do código congelado (`base.py` e `avaliar.py`), o que já estava
decidido, e confere sete coisas no caminho. Se uma falhar, para sem gravar:

1. o SHA-256 de cada arquivo da landing é o do manifesto (bronze);
2. silver = gold + quarentena (112 = 110 + 2), com o motivo de cada unidade retida;
3. a BM25 recalculada dá a lista BM25 gravada em `buscas.jsonl`;
4. a fusão RRF das listas gravadas dá a lista híbrida gravada;
5. o contexto recalculado (`Indice.expandir`) dá o contexto gravado em `respostas.jsonl`;
6. a mensagem remontada tem o hash gravado: o texto que o explorador mostra é o que o modelo leu;
7. as contas de cada configuração no teste batem com `laboratorio\resultados_teste.json`.

**Precisa rodar?** Não. Os dados estão congelados, então o resultado é sempre o mesmo; rodar de novo só muda a data
(`gerado_em`) dentro do `lineage.json`, e o Git vai mostrar o arquivo como modificado. Rode se quiser ver as sete
conferências passando; depois, `git restore lastrea\lineage\lineage.json` volta a data.

## 3. O explorador e a conferência do gabarito

O explorador mostra o caminho de cada dado, do arquivo salvo do site até a decisão sobre a resposta. Há três jeitos de
abri-lo, todos sem o Ollama e sem o Claude:

| Jeito | Comando | Para quê |
|---|---|---|
| **no painel** (o mais completo) | a API com `python lastrea\operations\step3_api\start_api.py --reproducao`, o passo 5 e, no painel, as partes 5 a 9 | ver com gráficos e clicar de uma coisa na outra; serve para a apresentação |
| **no terminal** | `python lastrea\lineage\explore.py ...` (abaixo) | consultar rápido, copiar um trecho |
| a página de 16/10, **com dois cliques** | `academic\history\explorador-html\explorador.html` | a versão antiga, com os dados embutidos; abre sem nada instalado |

No terminal:

```powershell
python lastrea\lineage\explore.py                    # resumo: camadas, conjuntos, configurações e hipóteses
python lastrea\lineage\explore.py etapas             # o que cada etapa lê e grava, e com que comando
python lastrea\lineage\explore.py fontes             # as 4 fontes, com o SHA-256 e as unidades em cada camada
python lastrea\lineage\explore.py pergunta p076      # o caminho completo de uma pergunta
python lastrea\lineage\explore.py unidade TD:s13.1   # uma unidade: o texto, a origem e as perguntas que a usaram
python lastrea\lineage\explore.py perguntas --conjunto teste --so-erros   # filtros: --estrato, --tipo, --erro, --config
```

O `pergunta` mostra o caminho em 6 partes: (1) a busca, com os termos e o IDF, as 5 primeiras da BM25 (com a nota), da
densa e da híbrida (com a conta da RRF); (2) o contexto, de T1 a Tk, dizendo qual unidade é achada e qual é vizinha;
(3) as chamadas ao modelo, na ordem do registro; (4) os dois controles, com as classes das amostras, o *s* e o
resultado de V1, V2 e V3; (5) a decisão de cada configuração; (6) o trecho citado e o da evidência, com o valor do
gabarito entre «» e o valor respondido entre [].

**A conferência do gabarito** (a mesa de revisão de 14/10, agora no terminal):

```powershell
python lastrea\lineage\check_answer_key.py --conferente daniel              # as que faltam, retomando de onde parou
python lastrea\lineage\check_answer_key.py --conferente ana --conjunto teste --estrato C
python lastrea\lineage\check_answer_key.py --conferente daniel --resumo     # só as contagens
```

Cada pergunta aparece com a resposta esperada e a evidência marcada; nas do estrato C (a base não tem a resposta), o
script procura na base os termos que não podem estar lá. Teclas: `c` confere, `x` corrige (pede o valor certo e o que
estava errado), `d` descarta (pede o motivo), `p` pula, `s` sai. Cada decisão é gravada na hora em
`lastrea\lineage\conferencias\<nome>.jsonl`; o gabarito congelado não muda. Serve para refazer a conferência ou
para o segundo conferente que o TCC propõe como continuidade.

**Perguntas boas para a apresentação** (no painel, "Passo a passo"; no terminal, `explore.py pergunta ...`):

| Pergunta | O que mostra |
|---|---|
| p076 | a consistência passa (4 de 5) e a V3 barra: o 9h30 não está no trecho citado (o certo é 18h) |
| p104 | o erro sistemático: as 5 amostras dizem 17,5% (s = 1), o valor está no trecho citado (a V3 passa), mas para 200 dias a alíquota é 20% |
| p025 | as 5 amostras concordam (s = 1) em "2 dias úteis", e só a V3 barra; o certo, 3 dias úteis, está no próprio trecho citado |
| p041 | estrato C (a base não tem a resposta): o modelo entrega R$ 2.000.000,00, o limite mensal do Tesouro Direto, e nenhum controle percebe |
| p074 | a C1 barra (s = 0): a gulosa diz "2 dias úteis" (o certo é 4) e as 5 amostras dizem só "2"; barrou porque o "2" sem unidade conta como outro valor, não porque o modelo duvidou |
| p068 | a V2 barra: a gulosa citou "Tarifas," em vez de um rótulo T1…T6 |

**O que não aparece, porque não foi gravado:** as similaridades da busca densa (o registro guardou só a ordem) e o
raciocínio interno do modelo. O que se vê é o que ele leu e o que respondeu; as 5 amostras são a janela para a dúvida
dele.

## 4. O fluxograma

Abra `academic\tools\flowchart\flowchart.html` com dois cliques: é uma página só, sem nada para instalar, que funciona
sem internet (sem ela, as letras são as do sistema). Mostra, de cima para baixo, o que acontece a cada pergunta (o
chat, a API, a busca, o contexto, a gulosa, a validação, as amostras, a entrega), a engenharia de dados que roda uma
vez antes (landing → serving) e as variantes do seletor. Para imprimir: Ctrl+P no navegador.

O mesmo desenho, com o número de consultas em cada caixa e o caminho de cada consulta, está no painel ("Fluxo de uma
pergunta").

## 5. A linhagem no Neo4j (opcional)

1. Instale o **Neo4j Desktop** (gratuito): https://neo4j.com/download/. Crie uma instância local, defina a senha e
   inicie.
2. O driver já vem no `requirements.txt` da raiz (`neo4j`).
3. Carregue (leva poucos segundos):

   ```powershell
   python academic\tools\neo4j\load.py --senha SUA_SENHA            # bolt://localhost:7687, usuário neo4j, banco neo4j
   python academic\tools\neo4j\load.py --senha SUA_SENHA --limpar   # recarrega do zero
   ```

   Rodar de novo não duplica nada: tudo é `MERGE`. No fim, o script mostra os nós por rótulo: Resposta 742 ·
   Unidade 112 · Pergunta 106 · Arquivo 14 · Camada 6 · Configuracao 5 · Controle 4 · Fonte 4.
4. Abra o Neo4j Browser (ou a aba de consultas do Desktop) e rode as consultas de `academic\tools\neo4j\queries.cypher`,
   uma por vez (Ctrl+Enter). Cada consulta diz no comentário o que mostra e o resultado esperado.

**O modelo:**

| Relação | Entre | Propriedades |
|---|---|---|
| `NA_CAMADA` | Arquivo → Camada | — |
| `ALIMENTA` | Arquivo → Arquivo (a linhagem dos arquivos) | etapa, comando |
| `VEIO_DE` | Fonte → Arquivo `landing` | arquivo |
| `GEROU` | Fonte → Unidade | ordem |
| `GRAVADA_EM` | Unidade, Pergunta, Resposta → Arquivo | — |
| `TEM_EVIDENCIA` | Pergunta → Unidade (o gabarito) | — |
| `RECUPEROU` | Pergunta → Unidade | pos_bm25, nota_bm25, pos_densa, pos_hibrida, rrf, rotulo (T1…), papel (achada ou vizinha), no_contexto |
| `TEVE_RESPOSTA` | Pergunta → Resposta | — |
| `CITOU` | Resposta → Unidade | rotulo |
| `BARRADA_POR` | Pergunta → Controle (C1, V1, V2, V3) | detalhe |
| `ENTREGUE_POR` | Pergunta → Configuracao (B0, G0, G1, A1, A3) | acerto |

Cada Pergunta guarda também o estrato, o tipo, o conjunto, o *s*, a entropia, o erro de RAG (a tipologia) e
`entrega_*` e `acerto_*` de cada configuração. Cada Resposta guarda a semente, a temperatura, o valor, os tempos e o
processador.

**Consultas que mostram o valor do grafo:**

- a **3** responde "de onde vem o resultado do teste": 11 arquivos, a qualquer distância;
- a **4** responde "se o regulamento do FGC mudar, quais respostas refazer": a análise de impacto, que numa tabela
  exigiria juntar 4 arquivos;
- a **5** desenha o caminho landing → fonte → unidade → resposta → pergunta.

Os 40 comandos (restrições, carga e consultas) passam no verificador oficial de Cypher do Neo4j
(`@neo4j-cypher/language-support`) sem nenhum aviso.

## 6. A medição da GPU (opcional, fora do protocolo)

A seção 3.3 do TCC **estimou** que dividir o modelo entre a CPU e a GPU daria S ≈ 1,35 (a Lei de Amdahl:
`academic\research\notebooks\equations.md`, seção 6). Esta medição mede o ganho e o efeito do processador sobre as respostas. Ela refaz as
**mesmas** chamadas gravadas: mesma mensagem, instrução, temperatura e semente, na mesma ordem, a partir do modelo
recém-carregado. Só o processador muda.

Ela não usa o `base.py responder --permitir-gpu`, por dois motivos: ele poria também o `bge-m3` na GPU, o que poderia
mudar a busca e misturar dois efeitos; e ele gravaria na pasta `lastrea\frozen_experiment\dados`, que está congelada. Aqui, cada
medição vai para `academic\tools\gpu\medicoes\`.

```powershell
ollama stop qwen2.5:3b                                                   # começa do zero
python academic\tools\gpu\compare_processors.py medir                   # 140 chamadas das 20 do piloto, GPU liberada (~35 a 50 min)
#   em outro terminal, durante a medição:  ollama ps    -> a coluna PROCESSOR mostra a divisão, ex.: 41%/59% CPU/GPU
python academic\tools\gpu\compare_processors.py comparar academic\tools\gpu\medicoes\gpu_AAAAMMDD-HHMM.jsonl
```

**Controle do mesmo dia (opcional, ~50 min).** `medir --cpu` refaz as mesmas chamadas só na CPU. Depois,
`comparar ...\gpu_... --referencia ...\cpu_...` compara os tempos com uma CPU nas mesmas condições (a temperatura do
notebook, os programas abertos). Esse controle também estende o 21/21 de 15/10 às 20 perguntas do piloto: o esperado
é 140/140 idênticas.

**Como ler o `comparar`:**

| Linha | O que é |
|---|---|
| Respostas | idêntica / mesmo JSON (só espaços) / mesmo valor / valor diferente, chamada a chamada, contra o registro |
| Decisões | quantas perguntas mudaram de entrega ou de acerto em alguma configuração |
| S medido | o tempo da referência ÷ o tempo da medição, por pergunta; à parte, a leitura e a geração |
| f | a fração do modelo na GPU, lida do `ollama ps` |
| k inferido | quantas vezes a GPU acelerou a parte dela, tirado de S = 1/[(1 − f) + f/k] |
| Previsto | a conta da seção 3.3 refeita para estas 20 perguntas: S = 1,43 com DDR3 (na rodada inteira, 1,35) |

**Cuidados:** o notebook na tomada; nada mais chamando o Ollama durante a medição (feche a Lastrea); o script recusa
se o modelo no Ollama não for o mesmo do registro (o *digest*).

**No TCC:** nada obrigatório. Se couber, uma frase na 3.3 ou na discussão, dizendo que é uma medição posterior, fora do
protocolo. Decida depois de ver o número.
