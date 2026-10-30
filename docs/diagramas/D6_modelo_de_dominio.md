# D6. Modelo de domínio

As entidades do `CONTEXT.md` e como se relacionam; entre parênteses, o nome no código ou nos dados.

```mermaid
classDiagram
  direction LR
  class Fonte { nome; url; vigência }
  class Ingestao { manifesto; sha256; extrator }
  class Unidade { id fonte:local; seção; texto }
  class Quarentena { motivo }
  class Pergunta { id; tipo pedido; grupo (estrato A ou C) }
  class Gabarito { resposta; evidências }
  class Chamada { gulosa ou amostra, numero -1 ou de 0 a 4; temperatura; semente }
  class Saida { status; valor; citação }
  class Trecho { rótulo T1..Tk; origem achada ou vizinha (papel) }
  class Controle { V1, V2, V3 (validacao); C (consistencia); P com R1 a R3 (papel) }
  class Configuracao { LLM, RAG, RAG+V, RAG+C, RAG+C+V (B0, G0, G1, A1, A3) }
  class Decisao { entrega ou abstenção; motivo; valor barrado }
  class Julgamento { certo ou errado, contra o gabarito }
  class Variante { no chat: base-com-controles... }
  class Consulta { e-mail; pergunta; decisão; tempos }

  Fonte "1" --> "1..*" Ingestao
  Ingestao "1" --> "*" Unidade
  Unidade "0..1" --> "1" Quarentena : ou publicada na Gold
  Pergunta "1" --> "1" Gabarito
  Gabarito "*" --> "*" Unidade : evidência
  Pergunta "1" --> "*" Trecho : contexto
  Trecho "*" --> "1" Unidade
  Pergunta "1" --> "7" Chamada : no estudo 1
  Chamada "1" --> "1" Saida
  Saida "0..1" --> "1" Trecho : cita
  Configuracao "1" --> "*" Controle : liga
  Configuracao "1" --> "*" Decisao
  Decisao "1" --> "1" Julgamento
  Variante "1" --> "1" Configuracao : expõe no chat
  Consulta "*" --> "1" Variante
```
