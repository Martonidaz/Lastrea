# D4. O estudo 2, do protocolo à seção 4.4

Os estados, os arquivos de cada passo e os desvios registrados na seção 9 do `pesquisa/estudo2/PROTOCOLO.md`
(ADR-0010 e ADR-0016). Situação em 30/10: na conferência humana (até 01/11).

```mermaid
stateDiagram-v2
  direction LR
  [*] --> Protocolo: 24/10, aprovado e congelado (congelamento.json)
  Protocolo --> Gerar: llama3.1:8b, diário retomável (gerar.diario.jsonl)
  Gerar --> Parafrases: bge-m3, cosseno > 0,90 (filtradas.jsonl, 214)
  Parafrases --> Segundo: gemma2:9b, cego ao gabarito (segundo_*.jsonl)
  Segundo --> Conferencia: o Daniel, no original (conferencia.jsonl)
  Conferencia --> Selo: sorteio de 88 + 32 (perguntas.jsonl, selo.json)
  Selo --> Preparar: preparar_rodada.py (ambiente_rodada.json)
  Preparar --> Rodada: avaliar2.py responder, uma vez (respostas.jsonl)
  Rodada --> Avaliar: RAG, RAG+V e RAG+V+P, bootstrap com B = 10.000 (resultados.json)
  Avaliar --> Texto: seção 4.4
  Texto --> [*]

  note right of Gerar
    desvios 1 a 3 (24 e 25/10): a versão do Ollama,
    a 1ª geração refeita, as perguntas abertas
  end note
  note right of Conferencia
    reforços (27 e 29/10): o fecho do sistema congelado
    e a janela de conferência (o 2º conferente oculto
    até a 1ª decisão)
  end note
```
