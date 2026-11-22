# Código do TCC: base de conhecimento com controle de alucinação

Uma versão pequena da base de conhecimento interna da Cerebras, com as regras de negócio de uma corretora (tributação de investimentos, FGC, Tesouro Direto), rodando no notebook, sem GPU. O que o TCC acrescenta: a base só entrega a resposta se as amostras concordarem (entropia semântica) e se ela passar na validação estrutural; caso contrário, diz que não encontrou.

| Arquivo | Papel |
|---|---|
| `base.py` | **o artefato**: landing → bronze → silver → gold → serving, com busca híbrida, resposta com citação e os dois controles |
| `avaliar.py` | **o laboratório**: gabarito de perguntas, divisão validação/teste, calibração de τ, métricas, testes, figura |
| `selecao.py`, `grafico.py` | curva risco–cobertura, AURC, ganho G, permutação (os mesmos do grafo) |
| `test_base.py` | autoteste com um LLM **falso** que planta alucinações conhecidas. Rode antes de tudo |
| `tempos.py` | tempos medidos no registro das respostas e a estimativa de ganho de uma divisão CPU + GPU (doc 12, nota 1) |
| `conferir.py` | confere o gabarito direto nos 4 originais, por fora da base, e busca termos neles (`buscar`) |

A base não lê o gabarito, e o laboratório não chama o LLM: o único valor que passa do laboratório para a base é o limiar τ.

## As camadas (pasta `dados\`)

| Camada | O que guarda | Comando |
|---|---|---|
| `landing\` | os arquivos como você salvou (PDF, HTML) | você salva à mão |
| `bronze\` | `manifesto.jsonl` (fonte, URL, vigência, SHA-256, filtro), `paginas.jsonl` (texto bruto), `respostas.jsonl` (toda resposta do LLM) e `buscas.jsonl` (o que cada busca achou) | `bronze`, `responder`, `perguntar` |
| `silver\` | `unidades.jsonl`: uma unidade de conhecimento por pergunta, artigo ou seção, no mesmo esquema para todas as fontes; a unidade com mais de 1.200 caracteres vira partes (`q725.1`, `q725.2`) | `silver` |
| `gold\` | `unidades.jsonl` (publicadas), `quarentena.jsonl` (revogada, curta, texto quebrado, duplicada), `embeddings.npy`, `indice.json` | `gold` |
| `laboratorio\` | `perguntas.jsonl` (gabarito), divisão, τ, resultados, figura | `avaliar.py ...` |

## 0. Preparar (uma vez)

```powershell
C:\venvs\tcc\Scripts\Activate.ps1          # o mesmo ambiente do grafo; nenhuma biblioteca nova
cd "...\TCC\codigo-base"
python test_base.py                         # tem que terminar em "tudo ok"
ollama pull bge-m3                          # modelo de embeddings multilíngue (~1,2 GB); o qwen2.5:3b você já tem
```

**O experimento roda só na CPU** (justificativa no doc 12, nota 1). Com o driver da NVIDIA instalado, o Ollama usa a GPU sozinho: em 15/10, depois de um `ollama run`, o `ollama ps` mostrou 58%/42% CPU/GPU. Por isso a base pede a CPU em toda chamada ao Ollama (`num_gpu = 0`: nenhuma camada do modelo na GPU), sem depender da configuração do Windows. Para conferir:

```powershell
python base.py reproduzir                   # refaz, na ordem do piloto, as 21 chamadas das 3 primeiras perguntas (~7 min)
ollama ps                                   # PROCESSOR: 100% CPU
```

- O `ollama run` do terminal não passa por esse pedido e pode carregar o modelo na GPU; a base o recarrega na CPU na chamada seguinte.
- Se mesmo assim o modelo for parar na GPU, o `responder` para na primeira chamada, antes de gravá-la. Cada resposta gravada registra o processador.
- O `reproduzir` mede a reprodutibilidade citada no texto (seção 3.3). Ele descarrega o modelo, como no início do piloto, e refaz as chamadas na ordem do registro, com a mesma mensagem, temperatura e semente. Não grava nada.
- Em 15/10, refeitas fora de ordem (só a gulosa e a 1ª amostra de cada pergunta), 3 e 4 de 6 chamadas saíram idênticas. As que mudaram de valor eram da p002, a pergunta de consistência 0,4. O Ollama reaproveita o começo da mensagem anterior (cache), e somar em outra ordem muda o *token* escolhido quando os dois candidatos estão quase empatados (doc 12, nota 1.4).
- Refeitas na ordem do registro, a partir do modelo recém-carregado, as 21 chamadas de p001 a p003 saíram idênticas (21/21). Com o mesmo histórico de chamadas, o motor dá as mesmas respostas. Por isso o `responder` também descarrega o modelo antes da 1ª chamada, como no piloto.
- Com `--permitir-gpu`, o `reproduzir` faz o mesmo deixando o Ollama usar a GPU, só para comparar.
- A variável `CUDA_VISIBLE_DEVICES` deixou de ser necessária. Se você a definiu, ela não atrapalha; para removê-la: `[Environment]::SetEnvironmentVariable("CUDA_VISIBLE_DEVICES", $null, "User")`.

## 1. Fontes (landing → bronze → silver → gold)

Os 4 arquivos ficam em `dados\landing\`, salvos pelo navegador:

| Arquivo | De onde | O que o conector faz |
|---|---|---|
| `pr-irpf-2026.pdf` | https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf | uma unidade por pergunta; o `--filtro` deixa só o capítulo de aplicações financeiras (perguntas 704 a 745) |
| `fgc-regulamento.pdf` | https://fgc.org.br/documents/d/asset-library-52554/regulamento-fgc | uma unidade por artigo; `--margem 120` separa o título do capítulo, que fica na margem esquerda; o que foi revogado vira só a marca de revogação |
| `td-regras.htm` | https://www.tesourodireto.com.br/conheca/regras.htm | uma unidade por regra (as 16 perguntas da página) |
| `b3-tarifas-tesouro-direto.htm` | https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/tarifas-de-tesouro-direto/ | uma unidade por seção; cada linha de tabela vira um texto que se sustenta sozinho |

```powershell
python base.py bronze dados\landing\fgc-regulamento.pdf --fonte FGC --tipo pdf_artigos --nome "Regulamento do FGC" --url https://fgc.org.br/documents/d/asset-library-52554/regulamento-fgc --vigencia AAAA-MM-DD --margem 120
python base.py bronze dados\landing\td-regras.htm --fonte TD --tipo html --nome "Regras do Tesouro Direto" --url https://www.tesourodireto.com.br/conheca/regras.htm --vigencia AAAA-MM-DD
python base.py bronze dados\landing\b3-tarifas-tesouro-direto.htm --fonte B3-TD --tipo html --nome "Tarifas do Tesouro Direto (B3)" --url https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/tarifas-de-tesouro-direto/ --vigencia AAAA-MM-DD
python base.py bronze dados\landing\pr-irpf-2026.pdf --fonte RFB-IRPF --tipo pdf_qa --nome "Perguntas e Respostas IRPF 2026" --url https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf --vigencia AAAA-MM-DD --filtro "^q7(0[4-9]|[1-3][0-9]|4[0-5])\b"
python base.py silver
python base.py gold                         # quarentena + embeddings (alguns minutos na CPU)
python base.py perguntar "Qual a taxa de custódia do Tesouro Direto?"
```

- `--vigencia` é a data em que você baixou e conferiu a fonte.
- O PDF da Receita tem 340 páginas: a bronze dele leva 1 a 3 minutos.
- O `silver` tem que mostrar: `112 unidades: {"B3-TD": {"encontradas": 4, "aproveitadas": 4, "unidades": 5}, "FGC": {"encontradas": 13, "aproveitadas": 13, "unidades": 23}, "RFB-IRPF": {"encontradas": 745, "aproveitadas": 42, "unidades": 53}, "TD": {"encontradas": 18, "aproveitadas": 18, "unidades": 31}}`.
- O `gold` publica 110 e põe 2 na quarentena: o Art. 11 do FGC (revogado em 22/01/2026) e a seção "Saiba mais" da B3 (curta).
- Errou um filtro ou uma data? Rode o mesmo `bronze` com o valor certo e depois `silver` de novo: o manifesto ganha uma linha, e a silver usa a mais recente de cada fonte. O texto do arquivo não é extraído de novo.

## 2. Perguntas e piloto

O gabarito fica em `dados\laboratorio\perguntas.jsonl`, uma pergunta por linha:

```json
{"id": "p001", "estrato": "A", "pergunta": "Cliente vendeu R$ 15 mil em ações no mês: paga IR?", "tipo": "booleano", "resposta": "não", "evidencias": ["RFB-IRPF:q707"], "conferida": true}
```

- **Estrato A:** a base tem a resposta.
- **Estrato C:** a base não tem a resposta, e o certo é a abstenção.
- **Tipos:** `percentual`, `valor`, `prazo`, `horario`, `booleano`, `numero`.

O Claude propõe as perguntas; você confere cada uma contra o trecho, e só as `"conferida": true` entram. As perguntas do estrato C levam também `"termos"`: palavras que não podem aparecer no que a base leu.

A conferência automática nos originais é a segunda checagem, independente da sua (lê os arquivos da landing com extratores próprios, sem passar pela base):

```powershell
python conferir.py gabarito                       # A: o valor está no trecho original citado? C: os termos estão fora do recorte?
python conferir.py buscar PGBL "regime regressivo"  # onde cada termo aparece nos 4 originais (■ no recorte da base, □ fora)
```

A primeira execução extrai o texto dos PDFs (~1 min) e guarda em `laboratorio\originais_texto.json`; as seguintes levam 1 segundo.

```powershell
python base.py responder --limite 20        # piloto: 20 perguntas x (1 gulosa + 5 amostras + 1 sem base)
python avaliar.py avaliar --conjunto piloto --tau 0.6
```

## 3. Execução completa

Antes: o `perguntas.jsonl` com todas as perguntas conferidas, o `reproduzir` mostrando "cpu" e o notebook na tomada, sem suspender. Durante o `responder`, nada mais pode chamar o Ollama (nem o `reproduzir`, nem o `ollama run`): a ordem das chamadas faz parte do protocolo.

```powershell
python avaliar.py dividir                   # UMA vez e ANTES do responder. As do piloto vão para a validação; grava o hash do teste
python base.py responder                    # todas as perguntas (~3,4 h; as 20 do piloto são puladas); retomável: se cair, rode de novo
python avaliar.py calibrar                  # τ olhando SÓ a validação -> laboratorio\tau.json
git add .; git commit -m "protocolo congelado"; git tag protocolo-congelado    # na pasta codigo-base. Daqui em diante não se muda instrução, modelo, M, índice nem τ
python avaliar.py avaliar --conjunto teste --tau <τ>    # uma vez
python tempos.py                            # tempos medidos de toda a rodada
```

- O `dividir` depois do `responder` deixaria o teste sem perguntas nunca vistas; por isso ele se recusa a rodar se já houver respostas demais.
- O juiz compara o valor normalizado. Numa pergunta de valor, um número sem "R$" conta como reais (decidido depois do piloto, em 14/10); a V1 da base continua barrando essa resposta.

🔒 **A regra que invalida o experimento se for quebrada:** instrução, modelo, fontes e τ só mudam olhando a **validação**. Se você olhar o teste e depois mudar alguma coisa, deixa de existir conjunto de teste.

## Configurações comparadas (todas saem do mesmo log)

| Sigla | O que é |
|---|---|
| B0 | o LLM sem a base, só com o que sabe |
| G0 | base, resposta gulosa, sem controle |
| G1 | G0 + validação: formato (V1), citação existe (V2), valor está no trecho citado (V3) |
| A1 | G0 + consistência: s = fração das 5 amostras que dão o mesmo valor; entrega se s ≥ τ |
| A3 | consistência + validação: o artefato |

H1 (confirmatória): o risco de A3 é menor que o de G0, ou seja, a precisão é maior. Teste por bootstrap pareado por pergunta. H2: entre as respostas validadas, a consistência separa certas de erradas (ganho G > 0, teste de permutação).
