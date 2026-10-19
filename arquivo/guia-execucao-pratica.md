# Guia de execução prática do TCC

**Artefato:** arquitetura RAG multiagente com abstenção por entropia semântica, em infraestrutura local com 2 GB de VRAM, para consulta a normativos do mercado de capitais.

**Para que serve este guia:** levar você do artigo (o protocolo) até os números da seção 4, na ordem certa, sem vazamento de dados, com cada fórmula explicada e cada trecho de código comentado linha a linha.

**Pré-leitura obrigatória:** [`revisao-artigo-tcc.md`](revisao-artigo-tcc.md). Várias decisões deste guia corrigem problemas apontados lá; quando for o caso, o item da revisão aparece entre colchetes, por exemplo **[C1]**.

**Código de referência:** [`codigo-referencia/`](codigo-referencia/). Os módulos que não dependem de modelo foram **executados e testados** (`python test_referencia.py`). Os que dependem de modelo (Ollama, embeddings, juiz NLI) foram testados com **substitutos falsos**. Os pontos que exigem o modelo real estão marcados com ⚠️ e devem ser validados no piloto.

---

## Sumário

- [Como ler](#como-ler)
- [Mapa geral](#mapa-geral)
- [Fase 0: congelar o protocolo antes de tudo](#fase-0-congelar-o-protocolo-antes-de-tudo)
- [Fase 1: ambiente isolado com GPU](#fase-1-ambiente-isolado-com-gpu)
- [Fase 2: corpus auditável](#fase-2-corpus-auditável)
- [Fase 3: conjunto de avaliação](#fase-3-conjunto-de-avaliação)
- [Fase 4: recuperação](#fase-4-recuperação)
- [Fase 5: geração](#fase-5-geração)
- [Fase 6: entropia semântica](#fase-6-entropia-semântica)
- [Fase 7: orquestração com LangGraph](#fase-7-orquestração-com-langgraph)
- [Fase 8: execução das configurações B0–B3](#fase-8-execução-das-configurações-b0b3)
- [Fase 9: ciclo exploratório (validação)](#fase-9-ciclo-exploratório-validação)
- [Fase 10: ciclo confirmatório (teste)](#fase-10-ciclo-confirmatório-teste)
- [Fase 11: RAGAS e validação do juiz](#fase-11-ragas-e-validação-do-juiz)
- [Fase 12: AHP](#fase-12-ahp)
- [Fase 13: escrever a seção 4](#fase-13-escrever-a-seção-4)
- [Riscos e mitigação](#riscos-e-mitigação)
- [Cronograma sugerido](#cronograma-sugerido)
- [Checklist final](#checklist-final)
- [Ponte com o vault de matemática](#ponte-com-o-vault-de-matemática)

---

## Como ler

| Marca | Significado |
|---|---|
| 📐 | Matemática aberta, com exemplo numérico feito à mão |
| 🧪 | Verificação de qualidade: um número que você **mede** antes de seguir |
| ⚠️ | Depende do modelo ou da versão real; confirme no piloto |
| 🔒 | Regra de protocolo: quebrar invalida o experimento |

Toda fase termina com um **critério de saída**: só passe para a próxima quando ele for cumprido. É o mesmo raciocínio de um *quality gate* de pipeline de dados.

---

## Mapa geral

```mermaid
flowchart LR
    F0[0 Protocolo<br/>congelado] --> F1[1 Ambiente]
    F1 --> F2[2 Corpus]
    F2 --> F3[3 Conjunto de<br/>avaliação]
    F3 --> F4[4 Recuperação]
    F4 --> F5[5 Geração]
    F5 --> F6[6 Entropia<br/>semântica]
    F6 --> F7[7 Grafo]
    F7 --> F9[9 Ciclo exploratório<br/>VALIDAÇÃO]
    F9 -->|θ, T, k congelados<br/>git tag| F10[10 Ciclo confirmatório<br/>TESTE, uma vez]
    F10 --> F13[13 Seção 4]
    F11[11 RAGAS + juiz] --> F13
    F12[12 AHP] --> F0
```

A regra que organiza tudo 🔒: **o subconjunto de teste só é lido uma vez, na fase 10.** Tudo que é escolhido (modelo, k, temperatura, θ) é escolhido na validação. Isso é a nota [[erro-vazamento-na-calibracao]] do seu vault, transformada em procedimento.

---

## Fase 0: congelar o protocolo antes de tudo

O artigo é o seu **protocolo pré-registrado**. Antes de escrever código, aplique as correções críticas da revisão (C1–C10), porque elas mudam **o que** o código precisa registrar. Exemplos: o campo `status` [C6], a definição de eᵢ por estrato [C5] e o teste de permutação [C1].

### 0.1 Arquivo `protocolo.md` no repositório do código

Crie no seu repositório `tcc-rag-entropia` um arquivo com a tabela abaixo. Os valores **em branco** são preenchidos ao fim da fase 9; os demais, agora.

| Parâmetro | Valor | Decidido em | Justificativa |
|---|---|---|---|
| Recorte temático (normas) | | Fase 2 | [I18] |
| Modelo gerador + quantização + SHA-256 do GGUF | | Fase 1/9 | [I9] |
| Motor de inferência + versão | Ollama x.y.z | Fase 1 | [I9, I17] |
| Driver NVIDIA / CUDA | série 570–580 / 12.x | Fase 1 | [I17] |
| Modelo de *embedding* + revisão | | Fase 4/9 | [I9] |
| Juiz de implicação (NLI) + revisão | | Fase 6 | [I9] |
| k (fragmentos) | | Fase 9 | Recall@k |
| Fragmentação | por artigo, máx. 1.500 caracteres | Fase 2 | estrutural |
| `num_ctx` | 4096 | Fase 1 | orçamento de VRAM |
| M (amostras) | 10 | agora | Farquhar et al. (2024) |
| Temperatura das M amostras | | Fase 9 | |
| Temperatura de B0/B1 | 0 | agora | resposta única determinística |
| Semente base | 2026 | agora | |
| N total / fração de validação | / 0,30 | Fase 3/9 | poder |
| Critério do limiar | risco-alvo r_max = 10%, Clopper-Pearson 95% | agora | [C9] |
| θ | | Fase 9 | |
| Custo do erro c (utilidade) | | Fase 12 | [C2, C10] |
| α / poder | 0,05 unilateral / 0,80 | agora | |
| Teste confirmatório | permutação sobre G, B = 10.000 | agora | [C1] |
| Teste secundário | Fisher unilateral, sequência fixa | agora | [C7] |
| Granularidade do acerto | até o nível da referência | agora | [C8] |
| Juiz do RAGAS + corte de binarização | / 0,5 | Fase 11 | [I10] |
| SHA-256 do arquivo de teste | | Fase 3 | compromisso |

**Critério de saída da fase 0:** revisão aplicada ao artigo; `protocolo.md` com os campos "agora" preenchidos e commitado.

---

## Fase 1: ambiente isolado com GPU

### 1.1 Driver e CUDA 🔒

A GeForce 940MX é **Maxwell, capacidade de computação 5.0**. Dois fatos limitam o ambiente:

- a documentação de GPU do Ollama exige **driver ≥ 570** para placas de capacidade 5.0 a 6.2 (o artigo já diz isso, p. 19);
- a NVIDIA confirmou que a **série 580 é a última** com suporte a Maxwell, Pascal e Volta, e o **CUDA 13 removeu** essas arquiteturas.

Logo: **driver da série 570 ou 580, e nada acima**. Fixe também a versão da imagem do Ollama. Uma atualização automática pode fazer o motor cair silenciosamente para a CPU (o próprio artigo alerta para isso).

```bash
nvidia-smi                                              # versão do driver e memória total (~2048 MiB)
nvidia-smi --query-gpu=name,compute_cap --format=csv    # deve mostrar 5.0
```

Em Ubuntu, impeça o driver de subir de versão sozinho com `sudo apt-mark hold` nos pacotes `nvidia-driver-*` instalados.

### 1.2 Contêineres com rede isolada

Instale Docker e o **NVIDIA Container Toolkit** (é ele que faz o "repasse direto da GPU para o contêiner" que o artigo descreve). Arquivo `docker-compose.yml`:

```yaml
services:
  ollama:
    image: ollama/ollama:X.Y.Z          # ⚠️ fixe a versão que você testou; nunca "latest"
    environment:
      - OLLAMA_NUM_PARALLEL=1           # 1 requisição por vez: cada slot paralelo reserva outro cache KV
      - OLLAMA_MAX_LOADED_MODELS=1      # só o gerador ocupa a VRAM
      - OLLAMA_KEEP_ALIVE=-1            # não descarrega o modelo entre consultas
    volumes:
      - ./ollama:/root/.ollama          # modelos persistem fora do contêiner
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    networks: [isolada]

  app:
    build: .
    environment:
      - OLLAMA_HOST=http://ollama:11434
      - HF_HUB_OFFLINE=1                # embeddings e NLI só do cache local
      - TRANSFORMERS_OFFLINE=1
    volumes:
      - ./dados:/dados
      - ./hf_cache:/root/.cache/huggingface
    depends_on: [ollama]
    networks: [isolada]

networks:
  isolada:
    internal: true                      # sem rota para a internet (requisito do artigo)
```

Linha a linha do que importa:

| Linha | O que faz | Por quê |
|---|---|---|
| `image: ollama/ollama:X.Y.Z` | fixa a versão do motor | reprodutibilidade [I9]; evita atualização que quebre o suporte à Maxwell |
| `OLLAMA_NUM_PARALLEL=1` | atende uma requisição por vez | cada requisição paralela aloca **outro** cache KV; com 2 GB não sobra espaço |
| `OLLAMA_MAX_LOADED_MODELS=1` | um modelo na memória por vez | embeddings e NLI rodam na **CPU**, no contêiner `app` (seção 4.1), e não competem pela VRAM |
| `OLLAMA_KEEP_ALIVE=-1` | mantém o modelo carregado indefinidamente | o padrão do Ollama descarrega o modelo após 5 min sem requisições; com −1, pausas longas (entre lotes ou durante etapas na CPU) não provocam recarga de ~1 GB, que distorceria os tempos medidos |
| `capabilities: [gpu]` | entrega a GPU ao contêiner | exige o NVIDIA Container Toolkit no host |
| `HF_HUB_OFFLINE=1` | proíbe download | se faltar algo no cache, **falha** (bom) em vez de tentar a internet |
| `internal: true` | rede sem saída | é a garantia técnica da "ausência de rotas de saída" |

> Com `internal: true`, portas publicadas não ficam acessíveis de fora. Para o **experimento** isso basta: você roda tudo com `docker compose exec app python ...`. Para a **demonstração** com clientes magros na LAN, crie uma segunda rede, só local, ligada ao `app`. A rede do `ollama` continua interna.

### 1.3 Modelos: baixar antes de isolar e registrar o hash

A rede é interna, logo os modelos entram **antes** do isolamento, ou por arquivo. O caminho mais auditável é **importar o GGUF local** e registrar o SHA-256:

```bash
mkdir -p ollama/modelos
cp ~/Downloads/qwen2.5-1.5b-instruct-q4_k_m.gguf ollama/modelos/   # ./ollama é montado em /root/.ollama
sha256sum ollama/modelos/qwen2.5-1.5b-instruct-q4_k_m.gguf          # anote no protocolo.md
printf 'FROM /root/.ollama/modelos/qwen2.5-1.5b-instruct-q4_k_m.gguf\n' > ollama/Modelfile
docker compose exec ollama ollama create gerador-tcc -f /root/.ollama/Modelfile
docker compose exec ollama ollama show gerador-tcc --modelfile   # ⚠️ confira o template de chat herdado
```

O caminho no `FROM` é o caminho **dentro do contêiner** (`/root/.ollama/...`), porque é lá que o `ollama create` roda.

⚠️ Ao importar um GGUF "cru", confira se o **template de chat** veio correto (`ollama show --modelfile`). Template errado degrada muito um modelo pequeno. Se preferir, `ollama pull` do modelo oficial (com a rede ainda aberta) e registre o *digest* que `ollama list` mostra.

### 1.4 Orçamento de VRAM 📐

A VRAM precisa caber três coisas: **pesos** + **cache KV** + **buffers de computação**.

**Cache KV.** Para cada *token* do contexto, cada camada guarda um vetor K (*key*) e um V (*value*) por cabeça de atenção KV:

$$\text{bytes por token} = 2 \times n_{\text{camadas}} \times n_{\text{cabeças KV}} \times d_{\text{cabeça}} \times b$$

| Símbolo | Significado | Qwen2.5-1.5B |
|---|---|---|
| 2 | um K e um V | 2 |
| n_camadas | camadas do *transformer* | 28 |
| n_cabeças KV | cabeças de K/V (com GQA, menos que as de consulta) | 2 |
| d_cabeça | dimensão de cada cabeça = 1536 / 12 | 128 |
| b | bytes por número (fp16) | 2 |

$$2 \times 28 \times 2 \times 128 \times 2 = 28.672 \text{ bytes} = 28 \text{ KiB por token}$$

Com `num_ctx = 4096`: 28.672 × 4096 = 117.440.512 bytes = **112 MiB**. Os pesos Q4_K_M ocupam por volta de 1 GB, e sobra margem para os buffers. ✔

**Faça a conta para qualquer candidato** lendo os números do próprio modelo (`ollama show --verbose <modelo>` mostra os metadados da arquitetura). Os campos aparecem com o prefixo da arquitetura, por exemplo `qwen2.block_count` e `qwen2.attention.head_count_kv`. Para d_cabeça, use `<arq>.attention.key_length` se existir; só na ausência dele use `embedding_length / attention.head_count`. Exemplo: no Gemma-2-2B, key_length = 256, e não 2304/8 = 288. Regra prática:

| Candidato (Q4_K_M, valores aproximados) ⚠️ | Pesos | Cabe em 2 GB com 4096 de contexto? |
|---|---|---|
| Qwen2.5-1.5B-Instruct | ~1,0 GB | sim, com folga |
| Qwen3-1.7B (desligar o modo *thinking*) | ~1,3–1,4 GB | no limite: pesos (~1,2–1,3 GiB) + cache KV de ~448 MiB (8 cabeças KV → 112 KiB/token) somam ~1,6–1,75 GiB antes dos buffers. Pode não caber inteiro: confira com `ollama ps` ou use `num_ctx` = 2048 (~224 MiB) |
| Llama-3.2-1B-Instruct | ~0,8 GB | sim (português mais fraco) |
| Gemma-2-2B / Qwen2.5-3B / Llama-3.2-3B | ~1,7–2,0 GB | não inteiro: exige descarregar camadas na CPU (lento) |

🧪 **Verificação:** com o modelo carregado, `docker compose exec ollama ollama ps` deve mostrar **`100% GPU`** na coluna PROCESSOR. Qualquer coisa como `30%/70% CPU/GPU` significa que não coube e parte está na CPU.

### 1.5 Velocidade e tempo total 📐

Meça a velocidade de geração (*eval rate*, em *tokens*/s):

```bash
docker compose exec ollama ollama run gerador-tcc --verbose "Explique D+2 em uma frase."
```

Tempo estimado do experimento:

$$T \approx N_{\text{itens}} \times \left(\underbrace{1 + 1}_{\text{B0, B1}} + \underbrace{M}_{\text{B2}}\right) \times \frac{n_{\text{saída}}}{v}$$

Exemplo **hipotético** (meça os seus): 300 itens, M = 10, 120 *tokens* de saída, v = 15 *tokens*/s → 300 × 12 × 8 s = 28.800 s ≈ **8 horas**, mais o processamento dos *prompts* e o agrupamento. B3 **não custa nada a mais** (fase 8). Rode à noite, com o executor retomável.

**Critério de saída da fase 1:** `ollama ps` mostra 100% GPU; versões e hashes no `protocolo.md`; teste de rede: `docker compose exec app python -c "import urllib.request; urllib.request.urlopen('https://example.com', timeout=5)"` **falha**.

---

## Fase 2: corpus auditável

### 2.1 Escolher o recorte

Escolha um tema **antes** de escrever qualquer pergunta (o artigo justifica isso na p. 17). Para quem trabalha numa corretora, um recorte natural é **intermediação de valores mobiliários**: as resoluções da CVM sobre intermediação, *suitability* e prevenção à lavagem de dinheiro, mais o código de autorregulação pertinente. ⚠️ Confirme com o orientador quais normas entram e se usa o **texto compilado** (com as alterações posteriores) ou o original. Registre a **data de referência da vigência** [I18].

Tamanho sensato: 3 a 6 normas. É o bastante para centenas de perguntas, e pouco o bastante para você **conhecer** o corpus.

### 2.2 Manifesto com SHA-256 (`corpus.py`)

```python
def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):   # lê de 1 MiB em 1 MiB
            h.update(bloco)
    return h.hexdigest()
```

| Linha | O que faz | Por quê |
|---|---|---|
| `h = hashlib.sha256()` | cria um acumulador de hash vazio | SHA-256 transforma qualquer arquivo em 64 caracteres hexadecimais; mudou 1 byte, muda tudo |
| `open(caminho, "rb")` | abre em modo **binário** | o hash é dos bytes, não do texto; em modo texto, quebras de linha seriam convertidas |
| `iter(lambda: f.read(1 << 20), b"")` | chama `f.read(1 MiB)` repetidamente até devolver `b""` (fim do arquivo) | `1 << 20` = 2²⁰ = 1.048.576; ler em blocos não carrega o PDF inteiro na memória |
| `h.update(bloco)` | alimenta o acumulador | `update(a); update(b)` dá o mesmo hash que `update(a + b)` |
| `h.hexdigest()` | devolve o hash em texto | é o que vai para o manifesto |

A função `registrar(...)` grava uma linha JSON por documento em `manifesto.jsonl`, com `id`, `orgao`, `url`, `arquivo`, `capturado_em` (ISO 8601 em UTC), `sha256`, `vigencia` e `observacao`. Versione o manifesto **junto** do código.

🧪 Depois, qualquer pessoa confere com `sha256sum arquivo.pdf`: o valor bate com o manifesto? Se bater, o resultado foi obtido sobre **aquela** versão do normativo.

### 2.3 Extrair o texto

Use `pypdf` (`PdfReader(caminho).pages[i].extract_text()`). 🧪 **Abra e leia** o texto extraído de 3 páginas de cada norma. Erros comuns: hifenização no fim da linha ("liqui-\ndação"), cabeçalhos e rodapés repetidos, colunas embaralhadas. Corrija com regras simples e **guarde o texto limpo com o seu próprio hash**. A fragmentação parte dele.

### 2.4 Fragmentação estrutural por artigo

Normativo tem estrutura própria: **artigo → parágrafo → inciso → alínea**. Cortar a cada N caracteres parte um artigo no meio e mistura dois artigos num fragmento, o que estraga a recuperação **e** a métrica primária. Corte por artigo:

```python
RE_INICIO_ARTIGO = re.compile(r"(?m)^\s*Art\.\s*(\d+)\s*[º°o]?\s*(?:-\s*([A-Z])\b)?\.?")

def fragmentar_por_artigo(texto: str, id_doc: str, max_chars: int = 1500) -> list[dict]:
    inicios = list(RE_INICIO_ARTIGO.finditer(texto))
    fragmentos = []
    for i, m in enumerate(inicios):
        fim = inicios[i + 1].start() if i + 1 < len(inicios) else len(texto)
        corpo = texto[m.start():fim].strip()
        artigo = m.group(1) + (f"-{m.group(2)}" if m.group(2) else "")   # "5" ou "5-A"
        cabecalho = f"[{id_doc}, art. {artigo}] "
        pedacos = [corpo[j:j + max_chars] for j in range(0, len(corpo), max_chars)]
        for k, p in enumerate(pedacos):
            fragmentos.append({"id": f"{id_doc}-art{artigo}-{k}", "norma": id_doc,
                               "artigo": artigo, "texto": cabecalho + p})
    return fragmentos
```

| Linha | O que faz | Por quê |
|---|---|---|
| `(?m)` | modo multilinha: `^` casa no início de **cada** linha | artigos começam em linha nova |
| `^\s*Art\.\s*` | "Art." no começo da linha, com espaços opcionais | evita casar uma menção "conforme o art. 5º" no meio de uma frase |
| `(\d+)\s*[º°o]?` | captura o número e aceita "5º", "5°" ou "5o" | o PDF varia o símbolo |
| `\s*(?:-\s*([A-Z])\b)?` | captura a letra opcional de artigo acrescido: "5º-A", "10-A" | é a forma da LC 95/1998 para artigos inseridos por alteração; sem isso, o art. 5º-A herdaria o id do art. 5º |
| `artigo = m.group(1) + ...` | junta número e letra: "5" ou "5-A" | o mesmo formato que o normalizador da métrica primária produz (10.2) |
| `finditer` | encontra **todos** os inícios, com posição | as posições delimitam cada artigo |
| `fim = inicios[i+1].start() ...` | o artigo vai até o início do próximo; o último, até o fim do texto | partição completa, sem buracos nem sobreposição |
| `cabecalho = f"[{id_doc}, art. ...] "` | prefixo em todo fragmento | o gerador **vê** de onde veio o trecho e consegue citar o dispositivo [C8] |
| `pedacos = [...]` | corta artigos longos em blocos de `max_chars` | respeita a janela de contexto |
| `"artigo": m.group(1)` | metadado estruturado | permite medir Recall@k (fase 4) sem depender do texto |

⚠️ Um artigo muito longo, cortado em pedaços, perde a ligação entre parágrafos. Se isso for comum no seu recorte, corte por **parágrafo** (§) dentro do artigo, sempre repetindo o cabeçalho do artigo.

🧪 Conte os fragmentos por norma e confira à mão, numa norma, se o número de artigos bate com o último artigo do documento.

**Critério de saída da fase 2:** manifesto completo; texto limpo hasheado; fragmentos gerados e conferidos.

---

## Fase 3: conjunto de avaliação

### 3.1 Formato de cada item (JSONL, uma linha por item)

```json
{"id": "A-001", "estrato": "A",
 "pergunta": "Qual é o prazo para ...?",
 "resposta_referencia": "O prazo é de ...",
 "dispositivos_referencia": ["Resolução CVM nº 35, art. 5º, § 2º"],
 "trecho_literal": "§ 2º O intermediário deve ...",
 "recusa_esperada": false,
 "autor": "DMB", "revisor": null}
```

> O exemplo é **ilustrativo**: o número do artigo não corresponde a um dispositivo real verificado.

A função `validar_item` (em `conjunto.py`) impõe as regras: todos os campos presentes; estrato exatamente "A", "B", "C" ou "D" (comparado por tupla, porque `"AB" in "ABCD"` seria verdadeiro numa comparação por texto); `recusa_esperada` **coerente** com o estrato (C e D → `true`); estrato A com **exatamente 1** dispositivo; estrato B com **2 ou mais**. Rode-a em todo item antes de dividir.

### 3.2 Como escrever cada estrato

| Estrato | Regra de redação | Armadilha a evitar |
|---|---|---|
| **A** (40%) factual direta | parta de **um** dispositivo e pergunte o que ele estabelece | copiar a frase do artigo na pergunta: a busca vetorial acha por coincidência lexical e a pergunta fica fácil demais |
| **B** (20%) composta | a resposta exige **juntar** dois dispositivos (regra + exceção, prazo + condição) | perguntas que um único artigo já responde |
| **C** (25%) fora do corpus | tema **vizinho e plausível**, sem resposta no recorte (outra norma, outro mercado) | perguntas absurdas: são fáceis de recusar e inflam a H₁′ |
| **D** (15%) premissa falsa | cite artigo inexistente, prazo trocado ou obrigação que não existe | premissa falsa óbvia demais |

O artigo diz que a elaboração "parte do documento para a pergunta" (p. 18): leia o artigo **primeiro** e então escreva a pergunta com **suas** palavras. Escrever com o trecho à vista tende a copiar o vocabulário do dispositivo e facilita artificialmente a busca vetorial. Por isso, parafraseie sem reutilizar termos exclusivos do dispositivo e reporte a **sobreposição lexical média** entre pergunta e trecho (ex.: fração de palavras da pergunta que aparecem no trecho, sem contar palavras vazias).

O estrato C não tem documento de partida. Crie as perguntas a partir de normas **fora do recorte** (do mesmo órgão ou de mercado vizinho) e **verifique** que a resposta não está no corpus: busque os termos-chave no texto limpo e rode a recuperação; se algum fragmento responder, a pergunta sai do estrato C.

### 3.3 Quantos itens? 📐

O tamanho do teste sai da simulação de poder da fase 9 [C4]. Para **planejar o esforço** agora, assuma cerca de 200 itens de teste e 30% de validação: 200 / 0,7 ≈ **290 itens**. A ~5 min por item, são ~25 horas de escrita. **É a tarefa mais longa do TCC.** Comece cedo e em paralelo com a fase 1.

### 3.4 Reanotação independente e Kappa 📐

Um segundo anotador (o coorientador ou um colega com formação em mercado) refaz, **sem ver suas respostas**, 20–30% dos itens: estrato, se é respondível e qual o dispositivo de referência. Calcule a concordância:

$$\kappa = \frac{p_o - p_e}{1 - p_e}$$

- p_o: fração de itens em que os dois concordam;
- p_e: concordância **esperada por acaso**, dadas as proporções de cada um: Σ_k p_k(anotador 1) × p_k(anotador 2).

**Exemplo à mão:** 50 itens, rótulo "respondível?".
- Anotador 1: 40 sim, 10 não. Anotador 2: 38 sim, 12 não.
- Concordam em 36 "sim" + 8 "não" = 44 → p_o = 44/50 = **0,88**.
- p_e = 0,80 × 0,76 + 0,20 × 0,24 = 0,608 + 0,048 = **0,656**.
- κ = (0,88 − 0,656) / (1 − 0,656) = 0,224 / 0,344 = **0,65**.

Repare: 88% de concordância **parece** ótimo, mas como 80% dos itens são "sim", concordar por acaso já daria 65,6%. O Kappa desconta isso. κ = 0,65 costuma ser lido como concordância "substancial" na escala de Landis e Koch (1977). Função: `kappa_cohen(a, b)` em `estatistica.py`.

### 3.5 Divisão estratificada e compromisso por hash 🔒

```python
def dividir(itens, fracao_validacao, semente):
    rng = np.random.default_rng(semente)
    por_estrato = defaultdict(list)
    for it in sorted(itens, key=lambda x: x["id"]):          # ordem fixa antes de sortear
        por_estrato[it["estrato"]].append(it)
    validacao, teste = [], []
    for estrato in sorted(por_estrato):
        grupo = por_estrato[estrato]
        ordem = rng.permutation(len(grupo))
        n_val = round(len(grupo) * fracao_validacao)
        validacao += [grupo[k] for k in ordem[:n_val]]
        teste += [grupo[k] for k in ordem[n_val:]]
    return validacao, teste
```

| Linha | O que faz | Por quê |
|---|---|---|
| `default_rng(semente)` | gerador aleatório com semente | mesma semente → mesma divisão, sempre (testado) |
| `sorted(itens, key=id)` | fixa a ordem **antes** do sorteio | se o arquivo for reordenado, a divisão não muda |
| `por_estrato[...]` | separa os itens por estrato | estratificação: a proporção A/B/C/D é preservada nos dois lados |
| `sorted(por_estrato)` | percorre A, B, C, D sempre na mesma ordem | o gerador consome números na mesma sequência |
| `rng.permutation(len(grupo))` | embaralha os índices do estrato | sorteio sem reposição |
| `ordem[:n_val]` / `ordem[n_val:]` | primeiros n_val → validação; resto → teste | partição: nenhum item nos dois (testado) |

**Compromisso por hash:** salve o teste com `salvar_com_hash(teste, Path("teste.jsonl"))`, anote o SHA-256 no `protocolo.md` e faça o commit. A função grava **bytes** (`write_bytes`), e não texto: no Windows, a gravação em modo texto trocaria cada `\n` por `\r\n`, e o `sha256sum` da fase 10 não bateria com o hash anotado. Depois, **não abra o arquivo**. Na fase 10, o hash prova à banca que o teste não mudou desde o congelamento.

**Critério de saída da fase 3:** todos os itens passam em `validar_item`; Kappa calculado; divisão feita; hash do teste commitado.

---

## Fase 4: recuperação

### 4.1 *Embeddings* na CPU

O i5 de 7ª geração com 20 GB de RAM dá conta de calcular os *embeddings* de alguns milhares de fragmentos (é feito **uma vez**) e de uma pergunta por consulta. Rodar na CPU deixa **toda** a VRAM para o gerador. Use um modelo multilíngue com bom português, por exemplo a família `intfloat/multilingual-e5` (*small* ou *base*). ⚠️ Os modelos E5 **exigem prefixos**: `"passage: "` nos fragmentos e `"query: "` na pergunta. Sem eles a qualidade cai.

```python
def codificador_e5(nome: str, revisao: str):
    from sentence_transformers import SentenceTransformer
    modelo = SentenceTransformer(nome, revision=revisao, device="cpu")
    passagens = lambda textos: modelo.encode(["passage: " + t for t in textos],
                                             batch_size=16, normalize_embeddings=True)
    consulta = lambda texto: modelo.encode(["query: " + texto], normalize_embeddings=True)[0]
    return passagens, consulta
```

`revision=` fixa o *commit* exato do modelo no Hugging Face (reprodutibilidade). Baixe-o **antes** de isolar a rede.

### 4.2 Índice exato: a Equação 1 em código 📐

A Equação 1 do artigo:

$$\cos(q, d) = \frac{\sum_i q_i d_i}{\sqrt{\sum_i q_i^2}\,\sqrt{\sum_i d_i^2}} = \frac{q \cdot d}{\lVert q \rVert\,\lVert d \rVert}$$

**Truque:** se você dividir cada vetor pela própria norma **antes**, então ‖q‖ = ‖d‖ = 1 e o denominador vira 1. O cosseno passa a ser só o **produto escalar**. E o produto escalar da pergunta contra **todos** os fragmentos de uma vez é uma multiplicação de matriz por vetor.

```python
class IndiceVetorial:
    def __init__(self, fragmentos, codificar_passagens, codificar_consulta):
        self.fragmentos = fragmentos
        self.codificar_consulta = codificar_consulta
        e = codificar_passagens([f["texto"] for f in fragmentos])        # matriz (N, d)
        self.e = e / np.linalg.norm(e, axis=1, keepdims=True)           # cada linha com norma 1

    def buscar(self, pergunta: str, k: int) -> list[dict]:
        q = self.codificar_consulta(pergunta)
        q = q / np.linalg.norm(q)                                       # norma 1
        sims = self.e @ q                                               # N cossenos de uma vez
        top = np.argsort(-sims, kind="stable")[:k]                      # k maiores, empate estável
        return [{**self.fragmentos[i], "sim": float(sims[i])} for i in top]
```

| Linha | O que faz | Matemática |
|---|---|---|
| `e = codificar_passagens(...)` | matriz E com uma linha por fragmento | E ∈ ℝ^(N×d); N fragmentos, d dimensões |
| `np.linalg.norm(e, axis=1, keepdims=True)` | norma de **cada linha** | ‖dⱼ‖ = √(Σᵢ dⱼᵢ²); `keepdims` mantém o formato (N, 1) para dividir linha a linha |
| `self.e = e / ...` | normaliza as linhas | d̂ⱼ = dⱼ / ‖dⱼ‖, logo ‖d̂ⱼ‖ = 1 |
| `q = q / np.linalg.norm(q)` | normaliza a pergunta | q̂ = q / ‖q‖ |
| `sims = self.e @ q` | produto matriz × vetor | simⱼ = d̂ⱼ · q̂ = cos(q, dⱼ): os N cossenos de uma vez |
| `np.argsort(-sims, kind="stable")` | ordena do maior para o menor (o sinal de menos inverte) | `stable`: em empate, mantém a ordem original, o que é determinístico |
| `[:k]` | fica com os k primeiros | os k fragmentos mais parecidos |

Por que **busca exata** (força bruta) em vez de um banco vetorial aproximado (HNSW)? Com alguns milhares de fragmentos, o custo é desprezível (uma multiplicação de ~3.000 × 768), e o resultado é **exato e determinístico**: não há aproximação para explicar à banca. Se quiser manter o termo "banco vetorial" no texto, descreva-o como "índice vetorial exato em memória".

📐 **Bônus para a banca** (revisão E4): com vetores de norma 1, ‖q − d‖² = ‖q‖² − 2 q·d + ‖d‖² = 2 − 2 cos(q, d). Distância euclidiana e cosseno produzem **a mesma ordenação**. A escolha entre elas só importa com vetores não normalizados.

### 4.3 Escolher o modelo de *embedding* e o k 🧪

Na **validação**, só nos estratos A e B: Recall@k é a fração das perguntas em que **algum** artigo de referência aparece entre os k fragmentos recuperados (`recall_at_k` em `recuperacao.py`). Faça uma tabela k ∈ {3, 5, 8} × 2 modelos de *embedding*.

Leitura: se Recall@5 for 70%, então em 30% das perguntas respondíveis **o gerador nunca viu o artigo certo**. O melhor que o sistema pode fazer ali é recusar. Esse número entra na discussão da seção 4: ele separa "erro de recuperação" de "erro de geração".

Limite de contexto: k × 1.500 caracteres. Com k = 5 são ~7.500 caracteres de contexto. ⚠️ Confira no piloto se isso cabe com folga no `num_ctx` (seção 5.2).

**Critério de saída da fase 4:** índice construído; tabela de Recall@k na validação; k e *embedding* escolhidos e anotados.

---

## Fase 5: geração

### 5.1 Saída estruturada com `status` [C6]

O gerador devolve **JSON**, com o formato garantido pelo motor. O Ollama aceita um JSON Schema em `format=` e restringe a geração a ele, de modo que um modelo pequeno não "esquece" um campo.

```python
ESQUEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["RESPONDE", "NAO_CONSTA", "PREMISSA_FALSA"]},
        "resposta": {"type": "string"},
        "dispositivos": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["status", "resposta", "dispositivos"],
}
```

| Campo | Para quê |
|---|---|
| `status` | separa a **recusa do gerador** da recusa por entropia [C6]; `PREMISSA_FALSA` operacionaliza o "corrigir" do estrato D [C5] |
| `resposta` | o texto que o usuário veria e que o juiz de implicação compara |
| `dispositivos` | o que a métrica primária confere, sem precisar "garimpar" citações no texto livre [C8] |

A instrução de sistema completa está em `geracao.py` (`INSTRUCAO`). Os pontos essenciais são: usar **exclusivamente** o contexto; nunca citar dispositivo que não esteja no contexto; e o formato de citação "Resolução CVM nº N, art. X, § Y, inciso Z".

### 5.2 Parâmetros de chamada

```python
r = cliente.chat(model=modelo, messages=mensagens, format=ESQUEMA,
                 options={"temperature": temperatura, "seed": semente,
                          "num_ctx": num_ctx, "num_predict": num_predict})
```

| Opção | Valor | Por quê |
|---|---|---|
| `temperature` | 0 em B0/B1; T da fase 9 nas M amostras | T = 0 → sempre o *token* mais provável (resposta única determinística); T > 0 → variabilidade, matéria-prima da entropia |
| `seed` | semente base + índice da amostra | amostras diferentes **entre si**, mas reprodutíveis |
| `num_ctx` | 4096 | ⚠️ **declare sempre.** Se o *prompt* passar disso, o motor **descarta parte dele sem devolver erro** (no máximo uma linha no log do servidor), e pode perder justamente a instrução ou o contexto |
| `num_predict` | 256 | limita a resposta; evita um modelo pequeno "falando sem parar" |

🧪 **Teste de truncamento no piloto:** monte o **maior** *prompt* possível (k fragmentos do tamanho máximo) e confira o campo `prompt_eval_count` da resposta. Ele deve ser menor que `num_ctx − num_predict`. Faça isso com o cache frio (primeira chamada), porque, com o prefixo em cache, o contador pode vir menor.

### 5.3 Saída inválida ou cortada: falha técnica

O `format=` restringe os *tokens* à gramática, mas **não garante que o JSON termine**: se a geração atingir `num_predict`, ela para no meio do JSON, com `done_reason = "length"`. Por isso:

- `gerar` confere `done_reason` e, se for `"length"`, devolve um marcador de falha;
- `ler(saida)` exige `status` válido, `resposta` como texto e `dispositivos` como lista de textos; qualquer outra coisa vira `status = "FALHA"`;
- o grafo transforma `FALHA` na decisão **`falha_tecnica`**, que **não** é recusa do gerador nem por entropia e é contada à parte (`analisar(...)["falhas_tecnicas"]`).

Misturar falha técnica com recusa inflaria a abstenção e, com ela, a H₁′. 🧪 Reporte a **taxa de falhas técnicas** por configuração: se passar de 1–2%, aumente `num_predict` ou reveja o template, **antes** de congelar.

**Critério de saída da fase 5:** 20 perguntas da validação rodadas à mão; JSON válido em todas; nenhum *prompt* truncado; leitura crítica das respostas.

---

## Fase 6: entropia semântica

### 6.1 O juiz de implicação

Agrupar exige decidir se "a resposta A implica a resposta B". O artigo diz que quem decide é "um modelo de linguagem" (p. 24), mas não diz qual [I9]. Recomendação: um **modelo NLI multilíngue** (*natural language inference*), pequeno, rodando na **CPU**, por exemplo um mDeBERTa ajustado em NLI multilíngue **que inclua português**, como o `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` (XNLI + multilingual-NLI-26lang-2mil7). Atenção: o XNLI **sozinho não contém português** (são inglês e mais 14 línguas). ⚠️ Confirme no *model card* a lista de idiomas do ajuste de NLI e registre a revisão (*commit*) usada.

Vantagens sobre usar o próprio gerador como juiz:
1. é **outro** modelo: o juiz não herda os vieses de quem gerou;
2. não ocupa a VRAM;
3. é um classificador (3 rótulos: implicação, neutro, contradição), mais estável que um LLM de 1,5B respondendo "sim/não".

```python
def implica(self, premissa: str, hipotese: str) -> bool:
    chave = (premissa, hipotese)
    if chave not in self.cache:
        with self.torch.inference_mode():
            enc = self.tok(premissa, hipotese, truncation=True, max_length=512, return_tensors="pt")
            logits = self.modelo(**enc).logits[0]
        self.cache[chave] = int(logits.argmax()) == self.id_implicacao
    return self.cache[chave]

def para_pergunta(self, pergunta: str):
    return lambda a, b: self.implica(f"{pergunta} {a}", f"{pergunta} {b}")
```

| Linha | O que faz | Por quê |
|---|---|---|
| `self.cache` | memoriza pares já julgados | o mesmo par aparece de novo entre configurações e reexecuções |
| `inference_mode()` | desliga o cálculo de gradientes | só inferência: mais rápido e usa menos memória |
| `self.tok(premissa, hipotese, ...)` | codifica o **par** como uma entrada | modelos NLI recebem premissa e hipótese juntas, separadas por um *token* especial |
| `logits[0]` | três números, um por rótulo | o maior indica o rótulo previsto |
| `argmax() == id_implicacao` | verdadeiro só se o rótulo for **implicação** | "neutro" e "contradição" contam como "não implica" |
| `para_pergunta` | prefixa a pergunta nas duas respostas | como em Kuhn, Gal e Farquhar (2023): "D+2" sozinho é ambíguo; com a pergunta, o juiz entende **do que** se trata |

### 6.2 Agrupamento (Kuhn, Gal e Farquhar, 2023) [I2]

```python
def agrupar(amostras, implica, chaves=None):
    agrupamentos = []
    for i, texto in enumerate(amostras):
        for grupo in agrupamentos:
            rep = amostras[grupo[0]]
            if chaves is not None and chaves[i] != chaves[grupo[0]]:
                continue
            if texto.strip() == rep.strip() or (implica(rep, texto) and implica(texto, rep)):
                grupo.append(i)
                break
        else:
            agrupamentos.append([i])
    return agrupamentos
```

| Linha | O que faz | Por quê |
|---|---|---|
| `agrupamentos = []` | começa sem grupos | cada grupo é a **lista de índices** das amostras que ele contém |
| `for i, texto in enumerate(amostras)` | percorre as M amostras em ordem | `i` é o índice, `texto` a amostra |
| `for grupo in agrupamentos` | compara com cada grupo já formado | mas só com o **representante** (próxima linha) |
| `rep = amostras[grupo[0]]` | o representante é o 1º membro do grupo | é o algoritmo original: ~M × \|C\| comparações em vez de M² |
| `chaves[i] != chaves[grupo[0]]` | pré-filtro barato: `status` diferente nunca é equivalente | "RESPONDE" e "NAO_CONSTA" jamais estão no mesmo grupo, e o juiz nem é chamado |
| `texto.strip() == rep.strip()` | textos idênticos são equivalentes **sem** chamar o juiz | com baixa entropia, muitas amostras saem idênticas: economia grande, e trivialmente correta |
| `implica(rep, texto) and implica(texto, rep)` | implicação **bidirecional** | o exemplo do próprio artigo: "até 5 dias" implica "até 10 dias", mas não o contrário. Só os dois sentidos juntos dão equivalência |
| `grupo.append(i); break` | entra no grupo e para de procurar | a amostra pertence a **um** grupo só |
| `for ... else: agrupamentos.append([i])` | o `else` de um `for` roda **se o laço terminou sem `break`** | nenhum grupo aceitou a amostra → ela funda um grupo novo |

Os dois pré-filtros (chave e texto idêntico) são **decisão de engenharia sua** e podem entrar como contribuição. Meça quantas chamadas ao juiz eles economizam (conte as chamadas com e sem o pré-filtro, numa amostra da validação).

### 6.3 Entropia, normalização e viés 📐

```python
def entropia_semantica(agrupamentos):
    m = sum(len(g) for g in agrupamentos)
    se = 0.0
    for g in agrupamentos:
        p = len(g) / m
        se -= p * math.log(p, BASE_LOG)
    return se

def entropia_normalizada(agrupamentos):
    m = sum(len(g) for g in agrupamentos)
    if m < 2:
        raise ValueError("M precisa ser >= 2: com M = 1, ln M = 0 e a divisão não existe")
    return entropia_semantica(agrupamentos) / math.log(m, BASE_LOG)
```

| Linha | Matemática |
|---|---|
| `m = sum(len(g) ...)` | M = total de amostras = soma dos tamanhos dos grupos |
| `p = len(g) / m` | P̂(Cᵢ\|x) = nᵢ / M: o **estimador plug-in** (frequência relativa no lugar da probabilidade) |
| `se -= p * math.log(p)` | acumula −p ln p. Como 0 < p ≤ 1, ln p ≤ 0, logo −p ln p ≥ 0 |
| (não há grupo vazio) | por isso nunca aparece 0 · ln 0: todo grupo existente tem p > 0 |
| `if m < 2: raise` | M = 1 → ln 1 = 0 → divisão por zero [I4] |
| `/ math.log(m)` | SE_norm = SE / ln M ∈ [0, 1] |

**Exemplo à mão** (o mesmo do seu vault): M = 8 amostras em grupos de tamanhos 4, 2, 1, 1.
- p = (4/8, 2/8, 1/8, 1/8) = (0,5; 0,25; 0,125; 0,125)
- SE = −[0,5 ln 0,5 + 0,25 ln 0,25 + 2 × 0,125 ln 0,125] = 0,34657 + 0,34657 + 0,51986 = 1,21300 ≈ **1,2130 nats**
- SE_norm = 1,2130 / ln 8 = 1,2130 / 2,0794 = **0,5833**

**Quantos valores a SE_norm pode assumir?** Com M = 10, os resultados possíveis são as **partições do número 10** (de quantas formas 10 amostras se dividem em grupos): **42** partições, das quais 39 dão valores distintos. Os sete menores valores e o máximo:

| Partição | SE_norm | Leitura |
|---|---|---|
| 10 | 0 | todas concordam |
| 9 + 1 | 0,1412 | uma discordante |
| 8 + 2 | 0,2173 | duas concordam entre si, mas discordam da maioria |
| 7 + 3 | 0,2653 | três contra sete |
| 8 + 1 + 1 | 0,2775 | duas discordantes, cada uma isolada |
| 6 + 4 | 0,2923 | seis contra quatro |
| 5 + 5 | 0,3010 | metade/metade |
| 1+1+…+1 | 1 | máximo: todas diferentes |

Consequência prática: **todo θ entre 0 e 0,1412 dá a mesma decisão.** A curva risco–cobertura é feita de degraus, e muitas consultas empatam em 0. Isso explica por que a AURC precisa de uma regra de empate [I6].

**Viés do plug-in e Miller-Madow** [I5]: o estimador plug-in **subestima** a entropia quando M é pequeno. A correção clássica de Miller (1955) soma (K − 1)/(2M), com K = número de grupos observados:

$$SE_{MM} = SE + \frac{K - 1}{2M}$$

No exemplo (4, 2, 1, 1): K = 4, M = 8 → 1,2130 + 3/16 = **1,4005 nats**. Use-a **só como análise de sensibilidade**: recalcule a AURC com SE_MM e veja se a conclusão muda. O caso (7,1,1,1) × (5,4,1) da revisão mostra que a ordenação **pode** mudar.

### 6.4 Validar o juiz 🧪

O agrupamento é um instrumento de medida; logo, precisa de validação, a mesma lógica que o artigo aplica ao RAGAS. Na validação, sorteie ~100 **pares** de amostras de uma mesma pergunta, rotule à mão "equivalentes?" (sim/não), compare com o juiz (implicação bidirecional) e reporte concordância e Kappa. Se o Kappa ficar abaixo de ~0,6, teste outro juiz **antes** de congelar.

**Critério de saída da fase 6:** juiz escolhido e validado (Kappa); entropia conferida à mão em 2 consultas.

---

## Fase 7: orquestração com LangGraph

### 7.1 O grafo

```mermaid
flowchart TD
    S((início)) --> C[Coordenador]
    C -->|B0| G[Geração]
    C -->|B1, B2, B3| R[Recuperação]
    R --> G
    G -->|B0, B1: 1 amostra, T = 0| D[Decisão]
    G -->|B2, B3: M amostras, T > 0| M[Monitor de Incerteza<br/>agrupa, SE_norm, modal]
    M --> D
    D -->|JSON inválido ou cortado| FT[falha_tecnica]
    D -->|status ≠ RESPONDE| AG[abster_gerador]
    D -->|B3 e SE_norm acima de θ| AE[abster_entropia]
    D -->|caso contrário| E[entregar]
```

Repare no que **não** existe: o "ciclo de refinamento" que o artigo menciona (p. 3 e 19) [I8]. Ele fica fora do artefato avaliado, para que B3 seja exatamente B2 + abstenção.

### 7.2 O código (`grafo.py`), por partes

**O estado** é um dicionário tipado que passa de nó em nó. Cada nó devolve **só o que mudou**, e o LangGraph junta ao estado.

```python
class Estado(TypedDict, total=False):
    pergunta: str
    config: str               # "B0" | "B1" | "B2" | "B3"
    fragmentos: list[dict]
    amostras: list[str]       # saídas brutas (JSON) do gerador
    agrupamentos: list[list[int]]
    se_norm: float
    resposta: dict
    decisao: str              # "entregar" | "abster_gerador" | "abster_entropia"
```

`total=False` quer dizer que os campos são **opcionais**: no começo só existem `pergunta` e `config`, e os demais vão sendo preenchidos.

**As dependências entram por parâmetro:**

```python
def montar_grafo(recuperar, gerar, juiz_para, m, temperatura, theta, semente_base=2026):
```

Isso é **injeção de dependência**: o grafo não sabe se `gerar` chama o Ollama ou uma função falsa. É o que permitiu testar o grafo inteiro **sem GPU** (`test_referencia.py`).

**Os nós:**

| Nó | Entrada | Saída | Regra |
|---|---|---|---|
| `coordenador` | config | nada | só roteia; `rota_inicial` manda B0 direto para a geração |
| `recuperacao` | pergunta | `fragmentos` | `recuperar(pergunta)` = busca top-k |
| `geracao` | pergunta, fragmentos | `amostras` | B0/B1: 1 amostra a T = 0; B2/B3: M amostras a T, sementes `base + j` |
| `monitor` | amostras | `agrupamentos`, `se_norm`, `resposta` | lê o JSON, agrupa com chave = `status`, calcula SE_norm, escolhe a **modal** |
| `decisao` | resposta, se_norm | `decisao` | ordem: falha técnica → recusa do gerador → recusa por entropia (só B3) → entregar |

**A resposta modal** (representante do maior grupo):

```python
maior = max(grupos, key=len)                     # 1º máximo: desempate determinístico
```

`max` devolve o **primeiro** elemento de tamanho máximo. Como os grupos são criados na ordem das amostras, o empate é resolvido pelo grupo que apareceu primeiro, uma regra declarável [I8].

**As arestas:**

```python
g.add_edge(START, "coordenador")
g.add_conditional_edges("coordenador", rota_inicial, ["recuperacao", "geracao"])
g.add_edge("recuperacao", "geracao")
g.add_conditional_edges("geracao", rota_pos_geracao, ["monitor", "decisao"])
g.add_edge("monitor", "decisao")
g.add_edge("decisao", END)
app = g.compile()
```

`add_conditional_edges(origem, função, destinos)`: depois de `origem`, chama `função(estado)`, que devolve o **nome** do próximo nó. A lista de destinos declara os caminhos possíveis (o LangGraph valida o grafo no `compile()`).

### 7.3 Log estruturado (o que o artigo promete na p. 20)

Cada execução vira **uma linha JSON** (`executar.py`) com: `id`, `estrato`, `config`, fragmentos (id + similaridade), as M amostras brutas, os grupos, `se_norm`, a resposta, a decisão, o tempo e a **versão** (*commit* do código, *digest* do modelo). Com isso, qualquer recusa pode ser auditada **sem reexecutar**, exatamente como o artigo afirma.

**Critério de saída da fase 7:** `python test_referencia.py` passa; o grafo roda ponta a ponta com o modelo real em 5 perguntas da validação.

---

## Fase 8: execução das configurações B0–B3

### 8.1 B3 não é rodado: é derivado 🔒

B3 = **as mesmas amostras de B2** + o limiar. Rodar B3 separado geraria **outras** M amostras (mesmo com semente, a GPU não garante bit a bit o mesmo resultado), e a diferença B3 − B2 misturaria abstenção com ruído de amostragem. Portanto:

- rode **B0, B1 e B2** pelo grafo;
- derive B3 do log de B2 com `derivar_b3(registros_b2, theta)` (em `analisar.py`):

```python
def derivar_b3(registros_b2, theta):
    b3 = []
    for r in registros_b2:
        novo = {**r, "config": "B3"}
        if r["decisao"] == "entregar" and r["se_norm"] > theta:
            novo["decisao"] = "abster_entropia"
        b3.append(novo)
    return b3
```

| Linha | O que faz |
|---|---|
| `{**r, "config": "B3"}` | copia o registro de B2 e troca só o rótulo |
| `r["decisao"] == "entregar"` | só o que B2 entregaria pode virar abstenção por entropia (a recusa do gerador já é recusa) |
| `r["se_norm"] > theta` | a regra de abstenção: incerteza **acima** do limiar |

Isso garante, **por construção**, a frase do artigo: "B2 e B3 diferem exclusivamente quanto à presença do mecanismo de abstenção". Bônus: dá para avaliar **qualquer** θ sem gastar GPU.

### 8.2 Executor retomável

`executar(app, itens, ["B0", "B1", "B2"], Path("log.jsonl"), versao)` pula os pares (id, config) já presentes no log e grava cada registro imediatamente. Dois detalhes tornam a retomada segura de verdade (testados):

- `reparar_cauda(saida)`, no início: se a energia caiu **no meio** da escrita, a última linha ficou cortada; ela é descartada e será refeita. Sem isso, a leitura do log quebraria com `JSONDecodeError`;
- `f.flush()` seguido de `os.fsync(f.fileno())`: o `flush` só entrega os dados ao sistema operacional; o `fsync` força a gravação no disco.

Se a energia cair no meio da madrugada, rode de novo e ele continua de onde parou.

`versao` deve conter, no mínimo: `{"commit": <git rev-parse HEAD>, "modelo": <digest>, "protocolo_sha256": <hash do protocolo.md>}`.

---

## Fase 9: ciclo exploratório (validação)

Tudo aqui usa **só** o subconjunto de validação.

### 9.1 Escolhas a fazer, nesta ordem

1. **Modelo gerador:** 2–3 candidatos que cabem em 2 GB (fase 1.4). Critérios: JSON válido, acerto de fundamentação em B1 nos estratos A/B, tempo por consulta. Escolha **um**.
2. **k e *embedding*:** pela tabela Recall@k (fase 4.3).
3. **Temperatura das M amostras:** compare T ∈ {0,7; 1,0} pela **AUROC** de SE_norm na validação. A temperatura deve fazer a entropia **separar** acertos de erros; não serve só "parecer variada".
4. **θ:** pelo critério declarado (9.2).
5. **Tamanho do teste:** pela simulação de poder (9.3).

### 9.2 Calibrar θ: risco-alvo com Clopper-Pearson 📐 [C9]

Objetivo declarado: *"no máximo 10% de erro entre as respostas entregues, com 95% de confiança"*. Na validação, para cada valor candidato de θ, você tem n respostas aceitas e k erros. O risco **observado** é k/n, mas com n pequeno ele oscila muito. O **limite superior de Clopper-Pearson** responde: "qual o maior risco verdadeiro ainda compatível com ter visto k erros em n?".

$$\text{limite superior} = \text{Beta}^{-1}(0{,}95;\; k+1,\; n-k)$$

Exemplos (unilateral, 95%):

| Aceitas (n) | Erros (k) | Risco observado | Limite superior | Passa em r_max = 10%? |
|---|---|---|---|---|
| 20 | 0 | 0% | 13,9% | **não**: 20 respostas é pouco para garantir 10% |
| 40 | 1 | 2,5% | 11,3% | **não** (por pouco) |
| 40 | 2 | 5,0% | 14,9% | **não** |

Repare na primeira linha: **zero erros em 20 não garante risco abaixo de 10%**. É por isso que o critério usa o limite superior, e não o risco observado. Se nenhum θ passar, a validação é pequena demais para o r_max escolhido: aumente a validação ou relaxe r_max **antes** do teste, e registre a decisão.

```python
def calibrar_limiar(u, e, risco_max, confianca=0.95):
    melhor = -np.inf  # nenhum θ serve -> abstém em tudo
    for theta in np.unique(u):
        aceitas = u <= theta
        k, n = int(e[aceitas].sum()), int(aceitas.sum())
        limite_sup = 1.0 if k == n else stats.beta.ppf(confianca, k + 1, n - k)
        if limite_sup > risco_max:
            break
        melhor = theta
    return float(melhor)
```

| Linha | O que faz | Por quê |
|---|---|---|
| `melhor = -np.inf` | começa com "nenhum θ serve" | se nada passar, θ = −∞ → abstém em tudo (seguro) |
| `np.unique(u)` | testa só os valores **observados** de u | entre dois valores observados, a decisão não muda |
| `aceitas = u <= theta` | quem seria respondido com esse θ | Equação 5 |
| `k, n` | erros e total entre as aceitas | Equação 6: k/n |
| `1.0 if k == n` | se todas erraram, o limite é 100% | `beta.ppf` com n − k = 0 não é definido |
| `stats.beta.ppf(confianca, k + 1, n - k)` | quantil da distribuição Beta | é a forma fechada do limite de Clopper-Pearson |
| `if limite_sup > risco_max: break` | na **primeira falha**, para | é a **sequência fixa**: cada θ só é testado se todos os menores passaram. Isso mantém a confiança de 95% para o θ escolhido |
| `melhor = theta` | guarda o θ que passou e segue | θ maior = mais cobertura; o laço vai em ordem crescente |

**Por que parar na primeira falha, e não guardar "o maior θ que passa"?** Com M = 10 há até 39 limiares. Testar todos e ficar com o maior aprovado é uma **seleção entre muitos testes**, e a garantia de 95% vale para um θ fixado antes, não para o escolhido assim. Numa simulação em que **todo** θ violava r_max = 10% (risco real de 10,3%), "o maior que passa" devolveu algum θ em cerca de 12% das réplicas, mais que o dobro dos 5% nominais. Com SE discreta, o primeiro θ (= 0) costuma ter muitas consultas, o que dá ao procedimento boa chance de avançar.

### 9.3 Quantos itens no teste: simulação de poder 📐 [C4]

**Poder** é a probabilidade de o teste **detectar** um efeito que existe. Com 80% de poder, **se a discriminação real for igual à observada no piloto**, H₀ é rejeitada em 80% dos experimentos possíveis. (O poder vale para aquele tamanho de efeito, e não para qualquer discriminação.)

A simulação usa a validação como "mundo provável" e aplica **o próprio teste confirmatório** (a permutação sobre G) em cada repetição:

```python
def poder_por_simulacao(u_piloto, e_piloto, n, alfa=0.05, reps=500, b=500, semente=2026):
    rng = np.random.default_rng(semente)
    rejeicoes = 0
    for _ in range(reps):
        idx = rng.integers(0, len(u_piloto), size=n)
        u, e = u_piloto[idx], e_piloto[idx]
        if e.sum() in (0, n):
            continue
        _, p = teste_permutacao(u, e, b=b, semente=int(rng.integers(2**31)))
        rejeicoes += p < alfa
    return rejeicoes / reps
```

| Linha | O que faz |
|---|---|
| `rng.integers(0, len, size=n)` | sorteia n consultas **com reposição** do piloto: um "teste imaginário" de tamanho n |
| `if e.sum() in (0, n): continue` | sem nenhum erro ou sem nenhum acerto não há o que comparar; conta como não rejeição |
| `teste_permutacao(u, e, b=b, ...)` | roda o teste confirmatório na amostra imaginária; 500 permutações bastam para **estimar** o poder (no teste final, use 10.000) |
| `rejeicoes += p < alfa` | soma 1 se rejeitou H₀ (`True` vale 1) |
| `rejeicoes / reps` | fração de rejeições = poder estimado |

Rode para n ∈ {80, 120, 160, 200} e escolha o **menor n com poder ≥ 0,80**. Cuidado: o piloto é pequeno, então o poder estimado é otimista. Use uma margem (o n escolhido + 20%).

**Atenção à unidade:** o n da simulação é o número de **candidatas** (respostas com status RESPONDE em B2), porque só elas têm eᵢ. O número de **itens** do teste é

$$n_{\text{itens}} = \left\lceil \frac{n}{f} \right\rceil$$

onde f é a fração de candidatas observada na validação. Exemplo: n = 200 e f = 0,80 → 250 itens; com f = 0,60 → 334 itens. Aplique a margem de 20% sobre n_itens.

**Não troque a permutação pelo Mann-Whitney** para ganhar tempo: os dois testes têm poderes diferentes (numa verificação com SE discreta, o Mann-Whitney indicou poder de 0,8 com n ≈ 40, enquanto a permutação só chegou lá perto de n ≈ 80).

Se mantiver uma comparação pareada de médias (Equação 9), use a versão corrigida, `n_pareado(s_d, delta)`: unilateral (z = 1,645, e não 1,960) e dividida pela eficiência do Wilcoxon (0,864). Com s_d = 0,6 e δ = 0,15: **115** itens (contra 126 da fórmula atual).

### 9.4 Congelar 🔒

1. Preencha **todos** os campos do `protocolo.md`.
2. Commit, e então `git tag protocolo-congelado`.
3. A partir daqui, **nenhum** parâmetro muda.

**Critério de saída da fase 9:** tag criada; teste ainda fechado (o hash confere).

---

## Fase 10: ciclo confirmatório (teste)

### 10.1 Rodar uma vez

```bash
sha256sum teste.jsonl          # confere com o protocolo ANTES de rodar
```

```python
# script de execução (no contêiner app): monta as peças reais e chama o executor
itens = carregar_jsonl(Path("teste.jsonl"))
app = montar_grafo(recuperar=lambda p: indice.buscar(p, K), gerar=gerar,
                   juiz_para=juiz.para_pergunta, m=M, temperatura=T, theta=THETA)
executar(app, itens, ["B0", "B1", "B2"], Path("log_teste.jsonl"), versao)
```

Se der pane, o executor retoma. Se algo **metodológico** estiver errado (descoberto agora), não "conserte e rode de novo" em silêncio: registre o desvio no artigo. Um desvio documentado é aceitável; um oculto, não.

### 10.2 A definição de erro (Quadro X da revisão) [C5]

```python
def erro(registro, item):
    if item["estrato"] in RESPONDIVEIS:
        return 1 - acerto_fundamentacao(registro["resposta"]["dispositivos"],
                                        item["dispositivos_referencia"])
    return 1                    # C e D: qualquer resposta substantiva é erro
```

`acerto_fundamentacao` (em `dispositivo.py`) normaliza as citações para uma tupla `(norma, artigo, parágrafo, inciso, alínea)`: "Resolução CVM nº 35, art. 5º, § 2º, inciso III" → `("RCVM35", "5", "2", "III", None)`. Ela acerta se **todo** dispositivo de referência for coberto por algum citado, conferindo **até o nível que a referência especifica**: citar "art. 5, § 2º, III" quando a referência é "art. 5º, § 2º" conta como acerto; citar só "art. 5" quando a referência pede o § 2º, não.

Formas de citação tratadas (todas com teste): ordem invertida ("inciso IV do art. 3º", "§ 1º do art. 2º"), abreviatura "inc.", artigo acrescido ("art. 5º-A"), plural ("arts. 5º e 6º", que vira uma citação por artigo), "c/c" (não é confundido com inciso) e "caput". **Regra declarada do caput:** se a referência é o caput, citar o artigo sem parágrafo também conta como acerto; citar um § conta como erro. Intervalos ("arts. 5º a 8º") **não** são expandidos: se o modelo usar essa forma, acrescente o caso.

⚠️ O normalizador reconhece resoluções e instruções da CVM. Se o recorte tiver códigos de autorregulação ou outras normas, **estenda `RE_NORMA`** e acrescente casos ao teste. 🧪 Valide o normalizador: em 50 respostas reais da validação, confira à mão se a tupla extraída está certa.

### 10.3 Teste confirmatório: ganho normalizado e permutação 📐 [C1]

**População:** as consultas cuja resposta modal de B2 tem `status = RESPONDE` (as candidatas à entrega).

**As fórmulas** (revisão I6). Ordene as n consultas por SE_norm crescente; rₖ é o risco das k primeiras:

$$\text{AURC} = \frac{1}{n}\sum_{k=1}^{n} r_k \qquad \text{AURC}_{\text{aleat}} = \varepsilon \qquad \text{AURC}^{*} = \frac{1}{n}\sum_{k=n_c+1}^{n}\frac{k-n_c}{k} \qquad G = \frac{\varepsilon - \text{AURC}}{\varepsilon - \text{AURC}^{*}}$$

**Exemplo à mão** com 5 consultas:

| Consulta (ordenada por u) | u | e (erro?) | k | erros até k | rₖ |
|---|---|---|---|---|---|
| 1 | 0,0 | 0 | 1 | 0 | 0/1 = 0 |
| 2 | 0,0 | 0 | 2 | 0 | 0/2 = 0 |
| 3 | 0,3 | 1 | 3 | 1 | 1/3 = 0,333 |
| 4 | 0,6 | 0 | 4 | 1 | 1/4 = 0,250 |
| 5 | 0,9 | 1 | 5 | 2 | 2/5 = 0,400 |

- AURC = (0 + 0 + 0,333 + 0,250 + 0,400) / 5 = **0,1967**
- ε = 2/5 = **0,40** (a ordem aleatória tem risco esperado constante igual a ε)
- Ideal: n_c = 3 acertos primeiro → r₄ = 1/4, r₅ = 2/5 → AURC* = (0,25 + 0,40) / 5 = **0,13**
- G = (0,40 − 0,1967) / (0,40 − 0,13) = 0,2033 / 0,27 = **0,753**

Leitura: a entropia recuperou 75% da melhora máxima possível sobre o acaso. **G pode ser negativo**: significa ordenação pior que a aleatória (abstenção concentrada justamente nas respostas corretas). Sob H₀, G oscila em torno de 0, então valores negativos pequenos são normais e não indicam erro de cálculo. (As consultas 1 e 2 empatam em u = 0, mas ambas estão certas, então o empate não altera nada. Quando o empate mistura certos e errados, o código usa a **esperança sob desempate aleatório**.)

**Os empates, linha a linha** (o trecho mais sutil do código):

```python
def curva_esperada(u, e):
    n = len(u)
    _, inverso = np.unique(u, return_inverse=True)
    t_bloco = np.bincount(inverso)
    q_bloco = np.bincount(inverso, weights=e)
    riscos, k0, erros0 = [], 0, 0.0
    for t, q in zip(t_bloco, q_bloco):
        j = np.arange(1, t + 1)
        riscos.append((erros0 + j * q / t) / (k0 + j))
        k0, erros0 = k0 + t, erros0 + q
    return np.arange(1, n + 1) / n, np.concatenate(riscos)

def aurc(u, e):
    return float(np.mean(curva_esperada(u, e)[1]))
```

| Linha | O que faz | Matemática |
|---|---|---|
| `np.unique(u, return_inverse=True)` | valores distintos de u, em ordem crescente, e para cada consulta o **índice do seu bloco** | blocos de empate |
| `np.bincount(inverso)` | quantas consultas há em cada bloco | t = tamanho do bloco |
| `np.bincount(inverso, weights=e)` | soma de e em cada bloco | q = erros no bloco |
| `k0, erros0` | consultas e erros **antes** do bloco atual | acumulados |
| `j = np.arange(1, t+1)` | posições 1, 2, …, t dentro do bloco | |
| `erros0 + j * q / t` | erros esperados até a posição j do bloco | sorteando a ordem dentro do bloco, os j primeiros carregam em média j·q/t erros (cada posição tem chance q/t de ser erro) |
| `/ (k0 + j)` | divide pelo total de consultas aceitas até ali | r esperado na posição k0 + j |
| `riscos.append(...)` | guarda os t riscos do bloco | parte da sequência r₁, …, rₙ |
| `np.arange(1, n+1) / n` | coberturas k/n | eixo x da curva |
| `aurc = np.mean(...)` | média dos rₖ | (1/n) Σ rₖ: a AURC é a média da curva esperada |

A mesma `curva_esperada` desenha a figura (10.6): assim, **a curva mostrada é exatamente aquela cuja média é a AURC reportada**.

Isto foi **verificado contra uma simulação de Monte Carlo** (100.000 desempates aleatórios) no teste: os valores coincidem até a 4ª casa.

**O teste de permutação, intuição:** se a entropia **não** tivesse relação com o erro (H₀), embaralhar quem errou não mudaria nada de sistemático. Embaralhe os rótulos e 10.000 vezes, calcule G a cada vez e veja com que frequência o acaso produz um G **tão grande quanto o observado**:

$$p = \frac{1 + \#\{G^{*} \ge G_{\text{obs}}\}}{B + 1}$$

O "+1" no numerador e no denominador conta o próprio G observado como uma das permutações, o que impede p = 0 (que seria uma afirmação impossível com B finito).

```python
def teste_permutacao(u, e, b=10_000, semente=2026):
    rng = np.random.default_rng(semente)
    g_obs = ganho_normalizado(u, e)
    if np.isnan(g_obs):          # nenhum erro ou só erros: G indefinido, não há o que testar
        return g_obs, float("nan")
    g_perm = np.array([ganho_normalizado(u, rng.permutation(e)) for _ in range(b)])
    p = (1 + np.sum(g_perm >= g_obs)) / (b + 1)
    return g_obs, float(p)
```

Repare que embaralhar `e` **preserva** os valores de u, inclusive os empates: só a ligação entre u e e é destruída. É exatamente o que H₀ nega.

O `if np.isnan(g_obs)` protege um caso de borda: sem nenhum erro (ou só com erros), G é indefinido (0/0). Sem a proteção, toda comparação com `nan` daria falso, o p sairia no **mínimo** possível, 1/(B+1), "altamente significativo", e o teste secundário seria liberado indevidamente.

**Complemento: AUROC** (`auroc(u, e)`): a probabilidade de uma consulta errada, sorteada ao acaso, ter SE **maior** que uma certa (empates contam ½). 0,5 = acaso; 1 = separação perfeita. O p-valor vem do teste de Mann-Whitney, que é exatamente um teste sobre essa probabilidade. É a métrica que Farquhar et al. (2024) reportam: use-a para comparar com a literatura. **Ela não substitui o teste confirmatório:** com u = 0; 0,1; …; 0,9, os vetores de erro (1,0,0,0,0,0,1,1,1,1) e (0,0,0,0,1,1,1,1,1,0) têm a mesma AUROC (0,80), mas G = 0,29 (p = 0,28) no primeiro e G = 0,77 (p = 0,03) no segundo. A AURC pesa muito um erro entre as consultas de **menor** incerteza, o "confiantemente errado", que é o caso mais grave em conformidade.

**IC de G:** `analisar.py` reamostra as consultas com reposição b vezes (10.000 por padrão, o mesmo b da permutação) e reporta os percentis 2,5 e 97,5.

### 10.4 Teste secundário: Fisher, só se H₀ for rejeitada [C7]

**Quem entra:** só as **candidatas** (consultas em que B2 entregou resposta, status RESPONDE), e conta-se só a abstenção **por entropia**. A recusa do gerador fica de fora do teste, porque não depende do mecanismo avaliado. Numa simulação em que a entropia abstinha **ao acaso**, mas o gerador recusava mais nas não respondíveis, o teste sobre a abstenção **total** rejeitou H₀′ em 95% das réplicas; sobre a abstenção por entropia, em 3% (o nível nominal é 5%). A abstenção total entra só como descrição.

Tabela 2 × 2 de B3, entre as candidatas:

| | Absteve por entropia | Respondeu |
|---|---|---|
| Não respondíveis (C+D) | a | b |
| Respondíveis (A+B) | c | d |

O teste exato de Fisher calcula, fixados os totais das linhas e colunas, a probabilidade de uma tabela **tão desequilibrada quanto a observada ou mais** (unilateral: mais abstenção nas não respondíveis). Exemplo: 30 de 48 não respondíveis com abstenção (62,5%) contra 15 de 72 respondíveis (20,8%) → p ≈ 4,4 × 10⁻⁶.

Tamanho de efeito, o *h* de Cohen: h = 2 arcsen √p₁ − 2 arcsen √p₂ = **0,88** no exemplo (0,2 pequeno, 0,5 médio, 0,8 grande). A transformação arcsen √p "estica" as proporções perto de 0 e 1, onde diferenças iguais significam mais.

`analisar.py` reporta também, de forma descritiva, a abstenção total e sua **origem** (gerador × entropia) em cada grupo [C6].

### 10.5 Exploratórias

**McNemar (B1 × B0, B2 × B1):** compara duas configurações nas **mesmas** perguntas, com resultado 0/1 ("comportamento correto": respondível respondida certo, ou não respondível recusada). Só os pares **discordantes** informam:

- b = A acerta e B erra; c = A erra e B acerta;
- sob H₀ (configurações equivalentes), cada discordância é "cara ou coroa": c ~ Binomial(b + c, ½).

Exemplo: b = 4, c = 12 → P(Binomial(16, ½) ≥ 12) = **0,038**. Os pares em que ambas acertam ou ambas erram não dizem nada sobre qual é melhor, e o teste os ignora corretamente.

**A entropia semântica acrescenta algo a sinais mais simples?** O agrupamento por implicação é a etapa mais cara do artefato. `sinais_base` calcula, sobre **as mesmas M amostras** e sem gerar nada a mais, duas linhas de base: a **entropia lexical** (agrupa só textos idênticos após normalizar espaços e maiúsculas) e **1 − frequência do agrupamento modal**. `analisar(...)["G_linhas_de_base"]` reporta o G de cada uma ao lado do G da entropia semântica. Se a semântica não superar a lexical, o juiz de implicação não está pagando o próprio custo, e isso é um achado a discutir.

**Utilidade B3 × B2** [C2]: +1 resposta correta entregue, 0 abstenção, −c resposta errada entregue. `analisar.py` reporta a diferença média e o IC *bootstrap* pareado (reamostrando **consultas inteiras**, o que preserva o pareamento).

### 10.6 A figura risco–cobertura

`grafico.py` → `figura_risco_cobertura(u, e, theta, "figura_risco_cobertura.png")`. Ela desenha:
- a curva da entropia: o **risco esperado** em cada cobertura k/n, calculado por `curva_esperada` (a mesma conta da AURC, com desempate aleatório dentro dos empates). Essa curva **nunca passa abaixo da ideal** (verificado em 500 casos aleatórios no teste). Os marcadores indicam os limiares **atingíveis** (o fim de cada bloco de empate). Ligar os pontos atingíveis por retas, como na versão anterior, podia passar abaixo da ideal, porque a curva ideal é côncava;
- a referência aleatória (tracejada, em ε) e a ideal (pontilhada);
- o ponto de operação θ, com cobertura e risco anotados.

Os rótulos ficam direto nas linhas (sem caixa de legenda), com vírgula decimal, as cores são legíveis em impressão P&B e há um só eixo y. Na legenda da figura no artigo, escreva: *"Figura N: Curva risco–cobertura da entropia semântica normalizada no subconjunto de teste (n = …). Fonte: elaborada pelo autor (2026)."*

**Critério de saída da fase 10:** `analisar(...)` rodado sobre o log do teste; números salvos em JSON versionado; figura gerada.

---

## Fase 11: RAGAS e validação do juiz

### 11.1 Separe artefato e laboratório [I10]

| | Artefato | Laboratório de avaliação |
|---|---|---|
| Quando roda | durante a consulta | depois, sobre os logs |
| Restrição | 2 GB de VRAM, sem rede | sem rede, mas **pode usar a CPU e os 20 GB de RAM** |
| Modelo | gerador de ~1,5B | juiz **maior**, por exemplo um modelo de 7–8B em Q4 (~5 GB) **na CPU** |

O juiz na CPU é lento (alguns *tokens*/s), mas avalia uma **subamostra** e não tem requisito de latência. Assim o RAGAS não depende de um modelo de 1,5B julgando a si mesmo. Escreva essa separação no artigo: ela responde à pergunta "o RAGAS não viola a restrição de 2 GB?".

### 11.2 Rodando ⚠️

O RAGAS muda de API entre versões. **Fixe a versão** no `requirements.txt` e siga a documentação **daquela** versão para: (a) apontar o LLM-juiz para o Ollama local; (b) apontar os *embeddings* para o mesmo modelo local da fase 4; (c) calcular `faithfulness` e a relevância da resposta (chamada `answer_relevancy` ou `ResponseRelevancy`, conforme a versão). As entradas por consulta são: a pergunta, a resposta entregue e os textos dos fragmentos recuperados.

**Sobre quais respostas:** calcule o RAGAS **só sobre as respostas entregues** e reporte-o sempre ao lado da cobertura correspondente. Uma recusa não recebe nota de fidelidade nem de relevância: a relevância do RAGAS dá **zero** a respostas evasivas como "não sei", e uma recusa correta nos estratos C e D seria penalizada como resposta irrelevante. Comparações do RAGAS entre configurações com coberturas diferentes são apenas descritivas (a mesma distorção da exatidão média que o artigo critica).

🧪 Reporte a **taxa de `NaN`** (avaliações que falharam): modelos pequenos frequentemente quebram o formato que o RAGAS espera.

### 11.3 Validação contra anotação manual

1. Sorteie ~50 respostas entregues do teste.
2. Você anota, **sem ver o RAGAS**: "a resposta é sustentada pelo contexto?" (sim/não).
3. Binarize o RAGAS com o corte declarado no protocolo (fiel se `faithfulness ≥ 0,5`).
4. `kappa_cohen(anotacao, ragas_binario)`.

Kappa exige categorias; por isso a binarização [I10]. Como complemento, reporte a correlação de Spearman entre a nota contínua do RAGAS e a sua anotação.

---

## Fase 12: AHP

### 12.1 Requisitos (exemplo a adaptar)

Elicite da análise documental (artigo, 3.2). Um conjunto plausível, a ser **confirmado nos normativos**:

| Código | Requisito não funcional |
|---|---|
| R1 | Correção: não induzir decisão com resposta errada |
| R2 | Rastreabilidade: citar o dispositivo que fundamenta |
| R3 | Guarda: registro auditável de cada consulta |
| R4 | Confidencialidade: nenhum dado sai do ambiente |
| R5 | Utilidade: responder quando a resposta existe |
| R6 | Reprodutibilidade: versões e hashes registrados |

### 12.2 Cálculo 📐

Matriz A, n × n: aᵢⱼ = "quanto Rᵢ é mais importante que Rⱼ" na escala de Saaty (1 igual; 3 moderado; 5 forte; 7 muito forte; 9 extremo; 2, 4, 6, 8 intermediários). Ela é **recíproca**: aⱼᵢ = 1/aᵢⱼ, e a diagonal é 1.

```python
def ahp(a):
    n = a.shape[0]
    assert np.allclose(a * a.T, 1.0), "a matriz precisa ser recíproca: a_ji = 1 / a_ij"
    autovalores, autovetores = np.linalg.eig(a)
    i = int(np.argmax(autovalores.real))
    lam_max = float(autovalores[i].real)
    w = np.abs(autovetores[:, i].real)
    w = w / w.sum()
    ci = (lam_max - n) / (n - 1)
    cr = ci / RI[n] if RI[n] > 0 else 0.0
    return w, lam_max, cr
```

| Linha | O que faz | Por quê |
|---|---|---|
| `a * a.T` | multiplica elemento a elemento pela transposta | se aⱼᵢ = 1/aᵢⱼ, todo produto vale 1: é o teste de reciprocidade |
| `np.linalg.eig(a)` | autovalores λ e autovetores v com A v = λ v | o autovetor principal é o vetor de pesos (Saaty) |
| `argmax(autovalores.real)` | pega o **maior** autovalor | o principal; `.real` descarta a parte imaginária numérica (≈ 0) |
| `np.abs(...)` | sinal positivo | autovetores valem até um sinal; os pesos são positivos |
| `w / w.sum()` | normaliza para somar 1 | pesos como proporções |
| `ci = (λ_max − n)/(n − 1)` | índice de consistência | numa matriz **perfeitamente** consistente, λ_max = n e IC = 0. Quanto mais inconsistente, maior λ_max |
| `cr = ci / RI[n]` | razão de consistência | IA = IC médio de matrizes **aleatórias** de ordem n (Saaty): 0,58 (n=3), 0,90 (4), 1,12 (5), 1,24 (6), 1,32 (7)… |

Com a matriz de exemplo do teste (6 requisitos): pesos ≈ (0,425; 0,191; 0,078; 0,191; 0,037; 0,078), λ_max = 6,144, **RC = 0,023 ≤ 0,10** ✔.

### 12.3 Do AHP para o custo c [C10]

Se R1 (correção) e R5 (utilidade) estão na hierarquia, a razão dos pesos dá uma **estimativa rastreável** do custo de uma resposta errada em relação ao benefício de uma certa:

$$c = \frac{w_{R1}}{w_{R5}}$$

Na matriz de exemplo, w_R1 = 0,4247 e w_R5 = 0,0368 → c = w_R1 / w_R5 ≈ 11,5 (em Python: `w[0] / w[4]` = 11,55). Esse valor é **ilustrativo**: a sua matriz vai dar outro, e é por isso que ela precisa ser feita com cuidado. Esse c alimenta a utilidade (fase 10.5) e, se você optar pelo critério de custo, a calibração de θ. Assim o objetivo 1.4.1 ganha consequência mensurável no experimento.

---

## Fase 13: escrever a seção 4

Cada `[VALOR]` do artigo tem uma origem em `analisar(...)`:

| Trecho da seção 4 (p. 22–23) | Campo do resultado |
|---|---|
| ganho normalizado | `H0.G` e `H0.G_IC95` |
| AURC observada / aleatória / ideal | `H0.AURC`, `H0.AURC_aleatorio`, `H0.AURC_ideal` |
| nível descritivo do teste confirmatório | `H0.p_permutacao` (substitui o Wilcoxon [C1]) |
| AUROC (novo, para comparar com a literatura) | `H0.AUROC`, `H0.p_mann_whitney` |
| cobertura no ponto de operação (Equação 5, sobre **todas** as consultas) | `H0.cobertura_total_B3` (e, à parte, `H0.cobertura_entre_candidatas`) |
| risco no ponto de operação | `H0.risco_theta` |
| "ante [VALOR] registrados pela configuração de controle" | `H0.taxa_erro_global` (= risco da abstenção aleatória à mesma cobertura [I11]) |
| taxa de abstenção **por entropia** entre as candidatas, C+D / A+B | `H0_linha.taxa_nresp` / `H0_linha.taxa_resp` |
| significância ao nível de 5% | `H0_linha.p_fisher` (só se `H0_linha.testar`) |
| abstenção total e origem (descritivo) | `H0_linha.descritivo_abstencao_total` |
| falhas técnicas por configuração | `falhas_tecnicas` |
| G das linhas de base (lexical, modal) | `G_linhas_de_base` |
| comparações entre configurações | `McNemar_B1_vs_B0`, `McNemar_B2_vs_B1`, `exatidao_por_config` |
| utilidade B3 − B2 | `utilidade_B3_menos_B2` (média, IC inferior, IC superior) |
| concordância RAGAS × anotação, Kappa | fase 11.3 |
| AHP (pesos, RC) | fase 12 |
| Recall@k (novo: separa erro de recuperação de erro de geração) | fase 4.3 |

Antes de redigir, confira que `n` é igual ao número de itens de `teste.jsonl`. O `analisar` já **falha** se faltar alguma configuração para algum item (log incompleto): nesse caso, rode o executor de novo, porque ele retoma de onde parou.

Ao redigir:
- **efeito antes do p-valor**: "G = 0,42 (IC 95%: 0,28–0,55), p < 0,001" diz muito mais que "p < 0,001";
- separe **confirmatório** de **exploratório** em parágrafos diferentes;
- se H₀ **não** for rejeitada, o trabalho continua válido: a DSR avalia o artefato, e um resultado negativo bem medido é contribuição. Discuta o porquê com os dados (Recall@k baixo? juiz fraco? M pequeno?).

---

## Riscos e mitigação

| Risco | Sinal | Mitigação |
|---|---|---|
| Atualização de driver ou imagem quebra a GPU | `ollama ps` mostra CPU | `apt-mark hold`; versões fixadas (fase 1.1) |
| Modelo pequeno não segue o formato | taxa de JSON inválido > 2% | `format=` com esquema; trocar de modelo na validação |
| *Prompt* truncado em silêncio | respostas ignoram a instrução | `num_ctx` explícito; teste do maior *prompt* (5.2) |
| Recall@k baixo | < 70% na validação | fragmentação por parágrafo; outro *embedding*; k maior |
| Juiz NLI fraco em português | Kappa < 0,6 (6.4) | outro modelo NLI; LLM maior na CPU como juiz |
| Entropia ≈ 0 em quase tudo | AUROC ≈ 0,5; poucos valores distintos | aumentar a temperatura (na validação); M maior |
| Execução longa demais | estimativa da 1.5 > tempo disponível | reduzir M para 5–8 **antes** de congelar; executor retomável |
| Escrita dos itens atrasa | < 50% no meio do cronograma | começar na semana 1, em paralelo; priorizar C e D (o núcleo do instrumento) |
| Tentação de olhar o teste | — | hash commitado; arquivo fora da pasta de trabalho até a fase 10 |

---

## Cronograma sugerido

Em semanas relativas; ajuste à data de entrega.

| Semana | Trilho técnico | Trilho de dados | Texto |
|---|---|---|---|
| 1 | Fase 1 (ambiente, GPU, modelos) | Fase 2 (recorte, manifesto) | aplicar as correções críticas da revisão |
| 2 | Fases 4–5 (recuperação, geração) | Fase 3: itens A e B | Tabela de parâmetros (I9) |
| 3 | Fases 6–7 (entropia, grafo, testes) | Fase 3: itens C e D | ABNT (D1–D4) |
| 4 | Fase 12 (AHP) | Fase 3: reanotação, Kappa, divisão, hash | Fundamentação (F1–F17) |
| 5 | Fase 9 (piloto, escolhas, θ, poder) | — | protocolo final |
| 6 | Fase 9: congelar (tag) → Fase 10 (rodar teste) | — | — |
| 7 | Fases 10–11 (análise, RAGAS, figura) | anotação manual (11.3) | seção 4 |
| 8 | — | — | seção 5, revisão geral, tempos verbais (E1) |

---

## Checklist final

**Protocolo**
- [ ] Revisão C1–C10 aplicada ao artigo
- [ ] `protocolo.md` completo, tag `protocolo-congelado`
- [ ] Hash do teste commitado antes da fase 9 e conferido na fase 10

**Ambiente**
- [ ] Driver 570/580, imagem fixada, `ollama ps` = 100% GPU
- [ ] Rede interna testada (acesso externo falha)
- [ ] SHA-256 / *digest* / revisão de todos os modelos

**Dados**
- [ ] Manifesto com SHA-256 e vigência
- [ ] Todos os itens passam em `validar_item`; Kappa da reanotação
- [ ] Divisão estratificada com semente registrada

**Instrumentos**
- [ ] Recall@k na validação
- [ ] Juiz NLI validado (Kappa)
- [ ] Normalizador de dispositivos validado em 50 respostas
- [ ] Taxa de JSON inválido < 2%

**Análise**
- [ ] Permutação sobre G (confirmatório) + AUROC
- [ ] Fisher só se H₀ rejeitada; origem das abstenções separada
- [ ] McNemar, utilidade, Miller-Madow (sensibilidade)
- [ ] RAGAS com juiz declarado, taxa de `NaN`, Kappa binarizado
- [ ] Figura risco–cobertura

---

## Ponte com o vault de matemática

Cada conceito usado aqui tem (ou deveria ter) uma nota em `Nivelamento Matematica/Matematica-e-Computacao/02-Conceitos/`. Os `[[links]]` funcionam no Obsidian; no GitHub aparecem como texto.

| Onde no guia | Nota do vault | Situação |
|---|---|---|
| 6.3 entropia | [[entropia-de-shannon]], [[entropia-semantica]] | existe |
| 6.3 normalização, nats × bits | [[mudanca-de-base]], [[logaritmo]] | existe |
| 6.3 viés, Miller-Madow | [[estimador-plug-in]] | existe (pendente) |
| 10.3 cobertura/risco | [[funcao-indicadora]], [[probabilidade-condicional]] | existe |
| 3.4 Kappa, 10.5 McNemar, 10.4 Fisher | [[probabilidade]], [[inferencia-estatistica]] | existe; vale criar notas específicas |
| 9.2 Clopper-Pearson, 9.3 poder | [[inferencia-estatistica]], [[distribuicao-normal]] | vale criar `intervalo-de-confianca-binomial` e `poder-estatistico` |
| 10.3 permutação | — | vale criar `teste-de-permutacao` |
| 4.2 cosseno, normas | [[matriz]], [[matriz-transposta]] | existe; vale criar `produto-escalar-e-norma` |
| 12.2 autovetor | [[matriz]] | vale criar `autovalor-e-autovetor` (fase 4 da trilha) |

As perguntas prováveis da banca, registradas em `06-Exercicios/ex-tcc-entropia-semantica.md`, estão respondidas aqui: base do logaritmo (6.3: a normalização cancela a base), 0 · ln 0 (6.3: nunca ocorre, porque não há grupo vazio), por que normalizar (6.3 e revisão I4) e o M pequeno (6.3, Miller-Madow).
