# D5. Implantação: o que roda no notebook

O notebook do Daniel (Windows, Intel Core i5-7200U, 20 GB; a GPU GeForce 940MX não é usada, ADR-0004), com os
processos que o `python start.py` sobe e os que o painel liga (ADR-0018, 18/11), as portas e onde fica cada dado.

```mermaid
flowchart TB
  subgraph NB["Notebook (Windows)"]
    subgraph PROC["Processos"]
      OL["Ollama · 127.0.0.1:11434 · qwen2.5:3b e bge-m3, num_gpu = 0 (o painel liga)"]
      AP["API e painel · 127.0.0.1:8000 · uvicorn (python start.py, o único terminal)"]
      CH["Chat Open WebUI · 127.0.0.1:3000 (o painel liga)"]
      NJ["Neo4j Desktop · 7687 (opcional)"]
    end
    subgraph DISCO["Pastas"]
      REPO[("C:\\Lastrea: lastrea/frozen_experiment/dados só leitura, lastrea/data, lakehouse")]
      LOC[("%LOCALAPPDATA%\\tcc-open-webui: o ambiente do chat e o webui.db, com as contas")]
    end
  end
  CH -->|"OpenAI API com a chave"| AP
  AP -.->|"abre e fecha (Operação › Serviços)"| OL
  AP -.->|"abre e fecha"| CH
  AP --> OL
  AP --> REPO
  AP -->|"lê as contas e grava a senha provisória"| LOC
  CH --> LOC
  EXT["Sites da Receita, FGC, Tesouro Direto, B3 e api.bcb.gov.br"] -.->|"recaptura e Selic, quando rodadas"| REPO
  GH["GitHub · Martonidaz/Lastrea"] <-.->|"git pull e push"| REPO
```

**O que não pode rodar junto:** durante a rodada única do estudo 2 (e qualquer rodada do experimento), nada mais
chama o Ollama: nem a API ao vivo, nem a medição da GPU, nem o `verify.py` (ADR-0004). A recaptura não usa o
modelo, mas também fica para depois da rodada.
