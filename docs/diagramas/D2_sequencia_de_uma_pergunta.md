# D2. Sequência de uma pergunta no sistema em uso

Do chat à resposta, como o `plataforma/servico/resposta/responder.py` faz (as mesmas funções congeladas do estudo 1, ADR-0008),
com o curto-circuito: as 5 amostras só depois da validação.

```mermaid
sequenceDiagram
  autonumber
  actor U as Usuário
  participant W as Chat (Open WebUI)
  participant A as API (/v1/chat/completions)
  participant R as responder
  participant B as Busca híbrida (BM25 + densa, RRF)
  participant O as Ollama (qwen2.5:3b, bge-m3, só CPU)
  participant C as Controles (V e P, depois C)
  participant G as Registro (SQLite e eventos)

  U->>W: pergunta
  W->>A: POST com a chave da API e o e-mail
  A->>A: confere a chave, pega a trava (uma consulta por vez)
  A->>R: pergunta, variante
  R->>O: embedding da pergunta (bge-m3)
  R->>B: buscar 20 unidades
  B-->>R: 5 achadas + vizinhas (até 6.000 caracteres), rótulos T1…Tk
  R->>O: gulosa (temperatura 0, semente 2026, JSON obrigatório)
  O-->>R: status, valor, citação
  alt o modelo disse que não consta, ou a saída veio cortada
    R-->>A: "Não encontrei" (abstenção)
  else respondeu
    R->>C: validação V1 formato, V2 citação existe, V3 valor no trecho (e P, se ligado)
    alt um controle barrou
      C-->>R: barrada, com o motivo e o valor barrado
    else aprovou e a variante liga a consistência
      loop 5 amostras (temperatura 0,7, sementes 2027 a 2031)
        R->>O: amostra
      end
      R->>C: consistência: s = amostras iguais à gulosa / 5, passa se s ≥ τ = 0,4
    end
  end
  R-->>A: decisão (entrega ou não), motivo, etapas e tempos
  A->>G: grava a consulta (e-mail, pergunta, decisão, valor barrado) e um evento sem dados pessoais
  A-->>W: texto em SSE: o valor e a fonte, ou "Não encontrei" e o porquê
  W-->>U: resposta
  Note over A,O: Ollama fora do ar: a API responde que não conseguiu consultar o modelo. Modo reprodução: as respostas vêm gravadas do experimento, e uma pergunta fora do gabarito não tem resposta.
```
