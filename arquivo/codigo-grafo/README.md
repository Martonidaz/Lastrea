# Código do TCC: grafo de remissões normativas com controle de qualidade

| Arquivo | Papel |
|---|---|
| `pipeline.py` | **o artefato**: landing → bronze → silver → gold → serving, com extração por LLM e controle de qualidade (CQ) |
| `avaliar.py` | **o laboratório**: gabarito, divisão validação/teste, calibração de τ, métricas, testes, figura |
| `preanotacao.py` | laboratório: pré-anotação do gabarito por regras, com as armadilhas apontadas (dados do Anotador de remissões) |
| `selecao.py`, `grafico.py` | reaproveitados do `codigo-referencia` (curva risco–cobertura, AURC, ganho G, permutação, figura) |
| `test_grafo.py` | autoteste com um LLM **falso** que planta alucinações conhecidas. Rode antes de tudo |

O pipeline não lê o gabarito, e o laboratório não chama o LLM nem toca na gold. Essa separação impede que a avaliação contamine o artefato: o único valor que passa do laboratório para o artefato é o limiar τ.

## As camadas (pasta `dados\`)

| Camada | O que guarda | Regra |
|---|---|---|
| `landing\` | os PDFs exatamente como baixados da CVM | nunca se edita um arquivo da landing |
| (leitura) | o PDF vira texto **sem o trecho tachado**: o consolidado da CVM mantém a redação revogada riscada ao lado da nova | o jeito de ler é versionado (`EXTRATOR`); mudou, o arquivo entra de novo na bronze como nova versão |
| `bronze\` | `manifesto.jsonl` (URL, data de captura, vigência, SHA-256), `paginas.jsonl` (texto bruto por página) e `extracoes.jsonl` (respostas brutas do LLM, com modelo, *digest*, versão da instrução, semente, tokens e tempos do Ollama) | só acrescenta, nunca reescreve. A resposta do LLM entra aqui como uma **segunda fonte de dados, não confiável**. Guarda as respostas de todas as versões da instrução; a `silver` usa só a versão da extração mais recente |
| `silver\` | `dispositivos.jsonl` (um registro limpo por artigo) e `candidatas.jsonl` (remissões normalizadas, com a frequência entre amostras e o resultado da validação V1–V4) | refeita do zero a partir da bronze: rodar de novo dá o mesmo resultado |
| `gold\` | `arestas.jsonl` (publicadas: V1–V4 ok e consistência ≥ τ) e `quarentena.jsonl` (as demais, com o motivo) | publicadas + quarentena = candidatas (reconciliação) |
| `serving\` | CSVs + `carregar.cypher` para o Neo4j | carga idempotente (`MERGE`) |
| `laboratorio\` | gabarito, regras, divisão, τ, resultados e figura | fora do fluxo do artefato |

Mudou a instrução (o `PROMPT` em `pipeline.py`) ou o texto de um artigo? Rode `extrair` de novo: ele refaz só o que mudou, sem apagar as respostas antigas, que ficam na bronze como histórico. Cada resposta guarda o *hash* do texto que o modelo leu, e a `silver` só usa respostas dadas ao texto atual de cada artigo.

Cada camada confere a anterior antes de andar: a `gold` se recusa a publicar se a `silver` for mais velha que as respostas do LLM na bronze, e o `serving` se recusa a exportar se a `gold` for mais velha que a `silver` (a mesma lógica do `make`).

---

## 0. Preparar (uma vez, ~20 min)

No PowerShell:

```powershell
# 1) ambiente virtual SÓ do TCC, FORA do OneDrive (dentro dele, o OneDrive sincroniza milhares de arquivos)
deactivate                                 # se o prompt já começar com "(venv)" de outro projeto
python -m venv C:\venvs\tcc
C:\venvs\tcc\Scripts\Activate.ps1          # se bloquear: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -c "import sys; print(sys.prefix)"  # tem que mostrar C:\venvs\tcc
$env:PYTHONUTF8 = "1"                      # acentos e "º" sem erro de codificação no Windows

# 2) dependências e autoteste
cd "C:\Users\zakin\OneDrive\Documentos\GitHub\Faculdade\8º Periodo\TCC\codigo-grafo"
python -m pip install -r requirements.txt  # "python -m pip" garante o pip do Python ativo
python -m pip freeze | Out-File -Encoding ascii requirements-lock.txt   # versões exatas (o ">" do PowerShell 5 grava em UTF-16)
python test_grafo.py                       # tem que terminar com "tudo ok"
```

No VS Code, aponte o interpretador para o mesmo ambiente (Ctrl+Shift+P → *Python: Select Interpreter* → `C:\venvs\tcc\Scripts\python.exe`); senão, cada terminal novo volta a ativar o ambiente de outro projeto.

**Ollama.** É um aplicativo, não um pacote do pip: `pip install ollama` instala só um cliente Python, que este código não usa (o pipeline conversa com o Ollama por HTTP, com a biblioteca padrão). Baixe o `OllamaSetup.exe` em <https://ollama.com/download> e instale (não precisa de administrador; exige Windows 10 22H2 ou mais novo). O instalador põe o `ollama` no PATH e deixa o serviço rodando em segundo plano, em `http://localhost:11434`. **Feche e reabra o PowerShell** e então:

```powershell
ollama --version
ollama pull qwen2.5:3b                     # ~1,9 GB, guardado em C:\Users\zakin\.ollama (fora do OneDrive)
Measure-Command { ollama run qwen2.5:3b "Em uma frase: o que é liquidação em D+2?" }   # 1ª vez: inclui carregar o modelo
Measure-Command { ollama run qwen2.5:3b "Em uma frase: o que é liquidação em D+2?" }   # 2ª vez: tempo com o modelo já na memória
```

Por que esse modelo: o 3B cabe com folga nos 20 GB de RAM e roda na CPU, o que dispensa a configuração da GPU (driver ≥ 570, Docker, CUDA), que era o maior risco técnico do desenho anterior. Ele também é pequeno o bastante para **alucinar**, e sem alucinação o experimento não teria o que medir. Se a 940MX for detectada, o Ollama a usa sozinho.

---

## 1. Piloto (3–5 h)

O objetivo é ter números reais para a conversa com o orientador e descobrir cedo o que quebra.

```powershell
# landing: o texto CONSOLIDADO da Res. CVM 50 (já com as alterações da Res. CVM 245/2026)
python pipeline.py landing https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol050consolid.pdf
```

Se o download falhar (o comando avisa quando a CVM devolve um erro ou uma página que não é PDF), abra a página da norma no navegador (<https://conteudo.cvm.gov.br/legislacao/resolucoes/resol050.html>), baixe o **texto consolidado** e salve-o em `dados\landing\resol050consolid.pdf`. O resultado é o mesmo: a landing guarda o arquivo como veio. Confira na própria página se o consolidado já incorpora a Resolução CVM nº 245/2026; a data em que você conferiu é o `--vigencia`.

```powershell
python pipeline.py bronze dados\landing\resol050consolid.pdf --norma RCVM50 --nome "Resolução CVM nº 50" `
  --url https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol050consolid.pdf `
  --vigencia 2026-10-10
python pipeline.py silver                  # quantos artigos? "CQ da silver: ok"?
python pipeline.py regex                   # laboratório: dados\laboratorio\gabarito.txt com sugestões "??"
python pipeline.py extrair --limite 15     # respostas do LLM -> dados\bronze\extracoes.jsonl
python pipeline.py silver                  # conforma as respostas em remissões candidatas
```

**Antes de anotar, abra o `dados\silver\dispositivos.jsonl` e leia 3 artigos inteiros.** É ali que a extração de PDF costuma falhar sem avisar: coluna dupla, tabela que vira sopa de letras, cabeçalho no meio do texto.

**Anote no Anotador de remissões** (a página que o Claude publicou a partir de `preanotacao.py`). Para cada artigo, ela mostra o texto com as menções destacadas, cada candidata das regras com o trecho de onde saiu e as armadilhas já apontadas (artigo de anexo, norma no fim de uma coordenação, intervalo). Você decide cada candidata ("é remissão" ou "não é"), acrescenta o que faltou e marca o artigo como conferido. No fim, **Baixar gabarito.txt** e salve em `dados\laboratorio\gabarito.txt`, substituindo o que estiver lá. O formato é o mesmo de antes, e só as linhas `==` entram na avaliação:

```
### RCVM50-art2
Art. 2º Para fins da presente Resolução, considera-se: ... no art. 3º desta Resolução ... do art. 1º do Anexo B ...
== RCVM50:3
```

Anote os artigos 1 a 15 **antes** de abrir o grafo do piloto: assim o que o modelo respondeu não influencia o gabarito. Quando entrar uma norma nova, rode `python preanotacao.py dados anotacao.json` e peça ao Claude para atualizar a página; as decisões já tomadas continuam salvas.

```powershell
python avaliar.py avaliar --conjunto piloto --tau 0.6
```

### Portão 0: o que olhar na saída do piloto

| Pergunta | Onde ver | Se der errado |
|---|---|---|
| A silver está íntegra? | `CQ da silver: ok` | ajuste a leitura; plano B: copie o texto para um `.txt` na landing e ingira o `.txt` |
| O modelo devolve JSON válido? | `falhas técnicas` na saída do `silver` (< 5% das chamadas) | aumente `num_predict` em `montar_chamada` |
| Cabe no tempo? | campo `segundos` em `bronze\extracoes.jsonl` (meta: ≤ 3 min por artigo, somando as 6 chamadas) | `--m 3`, ou um modelo menor |
| **O modelo alucina?** | precisão de G0 < 0,95 | sem alucinação não há o que medir: troque por `qwen2.5:1.5b` |
| O CQ ajuda? | precisão de A3 contra G0, e quanto de revocação se perdeu | é o resultado preliminar que você leva ao orientador |

---

## 2. Execução completa (semanas 2–4 do plano)

```powershell
# landing + bronze das 3 normas (30, 35 e 50), depois:
python pipeline.py silver
python pipeline.py regex             # linha de base REGEX (e rascunho do gabarito, se ainda não houver)
# ... anote todos os artigos no Anotador e baixe o gabarito.txt para dados\laboratorio\ ...
python avaliar.py dividir            # UMA vez. Os artigos do piloto vão sempre para a validação; grava o hash da lista de teste
python pipeline.py extrair           # todos os artigos; deixe rodando à noite. Se cair, rode de novo: continua de onde parou
python pipeline.py silver
python avaliar.py calibrar           # escolhe τ olhando SÓ a validação -> laboratorio\tau.json
git tag protocolo-congelado          # a partir daqui não se muda prompt, modelo, M nem τ
python avaliar.py avaliar --conjunto teste --tau <τ>    # uma vez
python pipeline.py gold --tau <τ>                       # publica + quarentena, com reconciliação
python pipeline.py serving                              # CSVs + script do Neo4j
```

🔒 **Regra que invalida o experimento se for quebrada:** ajustes de prompt, de modelo ou de τ só podem ser feitos com os artigos da **validação**. Se você olhar o resultado do teste e depois mudar alguma coisa, deixa de existir conjunto de teste.

---

## 3. Grafo no Neo4j

1. Neo4j Desktop → crie um DBMS → `...` → **Open folder → Import** → copie para lá os CSVs de `dados\serving\`.
2. Abra o Neo4j Browser, cole o conteúdo de `dados\serving\carregar.cypher` e execute. O script usa `MERGE`, então pode rodar de novo sem duplicar nada (idempotência).
3. Consultas para a seção de resultados (demonstração de uso):

```cypher
// Análise de impacto: o que depende, direta ou indiretamente, do art. 5º da Res. CVM 50?
MATCH p = (d:Dispositivo)-[:REMETE_A*1..3]->(:Dispositivo {id: 'RCVM50-art5'})
RETURN d.id AS dispositivo, length(p) AS distancia ORDER BY distancia;

// O que mudou com a Res. CVM 245/2026 e quem remete aos dispositivos alterados
MATCH (alt:Dispositivo)-[:ALTERADO_POR]->(:Norma {id: 'RCVM245'})
OPTIONAL MATCH (quem:Dispositivo)-[:REMETE_A]->(alt)
RETURN alt.id AS alterado, collect(quem.id) AS dependentes;

// Dispositivos mais referenciados (grau de entrada): candidatos a treinamento de compliance
MATCH (d)<-[r:REMETE_A]-() RETURN d.id, count(r) AS grau ORDER BY grau DESC LIMIT 10;
```

---

## Como ler a saída da avaliação

| Config. | O que é | Para que serve na análise |
|---|---|---|
| REGEX | regras (expressões regulares) | referência determinística: o LLM traz algo que regra não traz? |
| G0 | LLM, 1 extração com T = 0, sem CQ | **o que a maioria faz**: linha de base |
| G1 | G0 + validação estrutural | a validação basta sem amostragem? |
| A0 | união das M amostras, sem CQ | o conjunto de candidatas: revocação máxima, mais alucinação |
| A1 | M amostras + consistência ≥ τ | contribuição isolada da consistência |
| A2 | M amostras + validação | contribuição isolada da validação |
| A3 | M amostras + consistência + validação | **o artefato** (é exatamente o que a gold publica) |

- **H1 (confirmatória):** a precisão de A3 é maior que a de G0. Decisão: limite inferior unilateral de 95% do bootstrap pareado por artigo > 0.
- **H2 (secundária, só se H1 for rejeitada):** a consistência separa aresta correta de alucinada (G > 0) entre as candidatas.
- **Taxonomia:** quantas alucinações cada regra barrou e o que passou mesmo errado (norma trocada, artigo vizinho, remissão inventada). É o material da Discussão.
- **Reconciliação:** publicadas + quarentena = candidatas. Se não fechar, a `gold` para com erro, porque uma aresta sumiu entre as camadas.
