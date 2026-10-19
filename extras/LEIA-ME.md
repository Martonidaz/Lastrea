# Extras do TCC: explorador, conferência do gabarito, Neo4j e medição da GPU

Tudo aqui **lê** o experimento congelado e não altera nada nele. A pasta fica **ao lado** do `codigo-base`, nunca dentro, porque o `codigo-base` é o protocolo congelado (tag `protocolo-congelado`, commit `d14863c`).

```
TCC\
  codigo-base\                 o experimento (não mexer)
  extras\                      esta pasta
    exportar_linhagem.py       dados\ -> linhagem.json, conferindo 7 coisas antes de gravar
    linhagem.json              já gerado com os dados de 16/10 (1,3 MB)
    test_extras.py             autoteste: termina em "tudo ok"
    explorar.py                o explorador, no terminal: resumo, etapas, fontes, pergunta, unidade, perguntas
    conferir_gabarito.py       a conferência humana do gabarito, no terminal -> conferencias\<nome>.jsonl
    conferir_congelamento.py   o codigo-base igual ao da tag (nível 0 do verificar.py), com congelamento.json
    neo4j\                     carregar.py (carga no Neo4j) e consultas.cypher (16 consultas prontas)
    gpu\                       comparar_processadores.py e, depois de medir, medicoes\
```

Nenhuma biblioteca nova para os scripts e para a GPU. O Neo4j pede só `pip install neo4j`.

## 0. Conferir que tudo funciona (1 min)

```powershell
C:\venvs\tcc\Scripts\Activate.ps1
cd "...\TCC\extras"
python test_extras.py
```

O teste:
1. roda o exportador sobre a sua pasta `dados`;
2. confere que os números saem iguais aos do TCC, como os 24 erros de G0 divididos em 14 + 2 + 4 + 3 + 1;
3. confere os dois scripts de terminal: o resumo, as etapas, o caminho da p076, os filtros e uma conferência com um conferente falso, que tem de retomar de onde parou;
4. confere as linhas da carga do Neo4j e, se houver um banco de grafos à mão, carrega o grafo duas vezes (a segunda não pode duplicar nada) e confere as 16 consultas contra os números do TCC;
5. simula uma medição da GPU;
6. confere no fim que a pasta `dados` não mudou nenhum byte.

**Para conferir também as 16 consultas Cypher**, escolha uma das opções abaixo. Sem nenhuma, o teste confere só as linhas da carga e termina em "tudo ok" do mesmo jeito.

**a) Neo4j Desktop (recomendada).** É o banco de verdade e já está instalado.
1. Crie uma instância só para o TCC, defina a senha e inicie.
2. Rode, no mesmo ambiente do Python:

   ```powershell
   pip install neo4j
   python test_extras.py --neo4j-senha SUA_SENHA
   ```

O teste carrega a linhagem no banco, como o `carregar.py`. Por isso, use um banco sem outros dados com os mesmos rótulos (Pergunta, Unidade...).

**b) Docker, com o Neo4j oficial.** Um banco descartável, que some no fim:

```powershell
docker run -d --name neo4j-tcc -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/senha-de-teste neo4j:5.26
# espere uns 30 s o banco subir
python test_extras.py --neo4j-senha senha-de-teste
docker rm -f neo4j-tcc
```

**c) O motor embutido (`falkordblite`), em Linux.** Ele só instala com glibc 2.39 ou mais nova (Ubuntu 24.04, Debian 13). O Ubuntu 22.04, padrão do WSL até 2024, não serve.

- No WSL (`wsl --install -d Ubuntu-24.04`):

  ```bash
  sudo apt install -y python3-venv
  cd "/mnt/c/Users/zakin/OneDrive/Documentos/GitHub/Faculdade/8º Periodo/TCC/extras"
  python3 -m venv ~/venv-tcc && ~/venv-tcc/bin/pip install numpy falkordblite
  PYTHONDONTWRITEBYTECODE=1 ~/venv-tcc/bin/python test_extras.py
  ```

- No Docker, a partir da pasta `TCC`:

  ```powershell
  docker run --rm -v "${PWD}:/tcc" -w /tcc/extras -e PYTHONDONTWRITEBYTECODE=1 python:3.12-slim-trixie sh -c "pip install -q numpy falkordblite && python test_extras.py"
  ```

O `PYTHONDONTWRITEBYTECODE=1` evita que o Python do Linux grave arquivos `.pyc` na sua pasta do OneDrive.

## 1. Os scripts de terminal: explorar e conferir_gabarito

Os dois leem o `linhagem.json` (já gerado com os dados de 16/10; para gerar de novo, `python exportar_linhagem.py`).

```powershell
python explorar.py                             # resumo: camadas, conjuntos, configurações e hipóteses
python explorar.py etapas                      # a linhagem por arquivo: o que cada etapa lê e grava, e com que comando
python explorar.py fontes                      # as 4 fontes, com o SHA-256 e as unidades em cada camada
python explorar.py pergunta p076               # o caminho completo de uma pergunta
python explorar.py unidade TD:s13.1            # uma unidade: o texto, a origem e as perguntas que a usaram
python explorar.py perguntas --conjunto teste --so-erros      # outros filtros: --estrato, --tipo, --erro, --config
```

O `pergunta` mostra o caminho em 6 partes: (1) a busca, com os termos e o IDF, as 5 primeiras do BM25 (com a nota), da densa e da híbrida (com a conta da RRF); (2) o contexto, de T1 a Tk, dizendo qual é achada e qual é vizinha; (3) as 7 chamadas ao modelo, na ordem do registro; (4) os dois controles, com as classes das amostras, o *s* e o resultado de V1, V2 e V3; (5) a decisão de cada configuração; (6) o trecho citado e o da evidência, com o valor do gabarito entre «» e o valor respondido entre [].

**A conferência do gabarito** (a mesa de revisão de 14/10, agora no terminal):

```powershell
python conferir_gabarito.py --conferente daniel                       # as que faltam, retomando de onde parou
python conferir_gabarito.py --conferente ana --conjunto teste --estrato C
python conferir_gabarito.py --conferente daniel --resumo              # só as contagens
```

Cada pergunta aparece com a resposta esperada e a evidência marcada; nas do estrato C, o script procura na base os termos que não podem estar lá. Teclas: `c` confere, `x` corrige (pede o valor certo e o que estava errado), `d` descarta (pede o motivo), `p` pula, `s` sai. Cada decisão é gravada na hora em `conferencias\<nome>.jsonl`; o gabarito congelado não muda. Serve para refazer a conferência ou para o segundo conferente que o TCC propõe como continuidade.

**Perguntas boas para a apresentação** (`python explorar.py pergunta ...`):

| Pergunta | O que mostra |
|---|---|
| p076 | a consistência passa (4 de 5) e a V3 barra: o 9h30 não está no trecho citado (o certo é 18h) |
| p104 | o erro sistemático: as 5 amostras dizem 17,5% (s = 1), o valor está no trecho citado (V3 passa), mas para 200 dias a alíquota é 20% |
| p025 | as 5 amostras concordam (s = 1) em “2 dias úteis”, e só a V3 barra. O certo, 3 dias úteis, está no próprio trecho citado |
| p041 | estrato C (a base não tem a resposta): o modelo entrega R$ 2.000.000,00, o limite mensal do Tesouro Direto, e nenhum controle percebe |
| p074 | a C1 barra (s = 0): a gulosa diz “2 dias úteis” (o certo é 4) e as 5 amostras dizem só “2”. Barrou porque o “2” sem unidade conta como outro valor, não porque o modelo duvidou |
| p068 | a V2 barra: a gulosa citou “Tarifas,” em vez de um rótulo T1…T6 |

**O que não aparece, porque não foi gravado:** as similaridades da busca densa (o registro guardou só a ordem) e o raciocínio interno do modelo. O que se vê é o que ele leu e o que respondeu; as 5 amostras são a janela para a dúvida dele.

A versão em página HTML do explorador (16/10) foi para `..\arquivo\explorador-html`. O `explorador.html` de lá ainda abre com dois cliques; para gerá-lo de novo: `python montar.py --linhagem ..\..\extras\linhagem.json`.

## 2. A linhagem no Neo4j

1. Instale o **Neo4j Desktop** (gratuito): https://neo4j.com/download/. Crie uma instância local, defina a senha e inicie.
2. No mesmo ambiente do Python: `pip install neo4j`.
3. Carregue (leva poucos segundos):

   ```powershell
   python neo4j\carregar.py --senha SUA_SENHA          # bolt://localhost:7687, usuário neo4j, banco neo4j
   python neo4j\carregar.py --senha SUA_SENHA --limpar # recarrega do zero
   ```

   Rodar de novo não duplica nada: tudo é `MERGE`. No fim, o script mostra os nós por rótulo: Resposta 742 · Unidade 112 · Pergunta 106 · Arquivo 14 · Camada 6 · Configuracao 5 · Controle 4 · Fonte 4.
4. Abra o Neo4j Browser (ou a aba de consultas do Desktop) e rode as consultas de `neo4j\consultas.cypher`, uma por vez (Ctrl+Enter). Cada consulta diz no comentário o que mostra e o resultado esperado.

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

Cada Pergunta guarda também o estrato, o tipo, o conjunto, o s, a entropia, o erro de G0 (tipologia) e `entrega_*` e `acerto_*` de cada configuração. Cada Resposta guarda a semente, a temperatura, o valor, os tempos e o processador.

**Consultas que mostram o valor do grafo:**
- a **3** responde “de onde vem o resultado do teste”: 11 arquivos, a qualquer distância;
- a **4** responde “se o regulamento do FGC mudar, quais respostas refazer”: a análise de impacto, que numa tabela exigiria juntar 4 arquivos;
- a **5** desenha o caminho landing → fonte → unidade → resposta → pergunta.

Os 40 comandos (restrições, carga e consultas) passam no verificador oficial de Cypher do Neo4j (`@neo4j-cypher/language-support`) sem nenhum aviso.

## 3. A medição da GPU (opcional, fora do protocolo)

A seção 3.3 do TCC **estimou** que dividir o modelo entre CPU e GPU daria S ≈ 1,35. Esta medição mede o ganho e o efeito do processador sobre as respostas. Ela refaz as **mesmas** chamadas gravadas: mesma mensagem, instrução, temperatura e semente, na mesma ordem, a partir do modelo recém-carregado. Só o processador muda.

Ela não usa o `responder --permitir-gpu`, por dois motivos:
- ele poria também o `bge-m3` na GPU, o que poderia mudar a busca e misturar dois efeitos;
- ele exigiria copiar a pasta `dados`.

Aqui nada é gravado em `dados`: cada medição vai para `gpu\medicoes\`.

```powershell
ollama stop qwen2.5:3b                                   # começa do zero
python gpu\comparar_processadores.py medir               # 140 chamadas das 20 do piloto, GPU liberada (~35 a 50 min)
#   em outro terminal, durante a medição:  ollama ps    -> a coluna PROCESSOR mostra a divisão, ex.: 41%/59% CPU/GPU
python gpu\comparar_processadores.py comparar gpu\medicoes\gpu_AAAAMMDD-HHMM.jsonl
```

**Controle do mesmo dia (opcional, ~50 min).** `medir --cpu` refaz as mesmas chamadas só na CPU. Depois, `comparar gpu_... --referencia cpu_...` compara os tempos com uma CPU nas mesmas condições (temperatura do notebook, programas abertos). Esse controle também estende o 21/21 de 15/10 às 20 perguntas do piloto: o esperado é 140/140 idênticas.

**Como ler o `comparar`:**

| Linha | O que é |
|---|---|
| Respostas | idêntica / mesmo JSON (só espaços) / mesmo valor / valor diferente, chamada a chamada, contra o registro |
| Decisões | quantas perguntas mudaram de entrega ou de acerto em alguma configuração |
| S medido | tempo da referência ÷ tempo da medição, por pergunta; à parte, a leitura e a geração |
| f | a fração do modelo na GPU, lida do `ollama ps` |
| k inferido | quantas vezes a GPU acelerou a parte dela, tirado de S = 1/[(1 − f) + f/k] |
| Previsto | a conta da seção 3.3 refeita para estas 20 perguntas: S = 1,43 com DDR3 (na rodada inteira, 1,35) |

**Cuidados:**
- notebook na tomada;
- nada mais chamando o Ollama durante a medição;
- o script recusa se o modelo no Ollama não for o mesmo do registro (digest).

**No TCC:** nada obrigatório. Se couber, uma frase na 3.3 ou na discussão, dizendo que é uma medição posterior, fora do protocolo. Decida depois de ver o número.
