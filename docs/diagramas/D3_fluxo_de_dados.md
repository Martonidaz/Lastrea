# D3. Fluxo de dados: das fontes ao texto do TCC

Cada seta tem o comando que grava e o controle de qualidade da passagem (ADR-0002). A tag `protocolo-congelado`
fica entre calibrar e avaliar o teste.

```mermaid
flowchart TB
  F["4 fontes públicas (Receita, FGC, Tesouro Direto, B3)"] -->|"salvas em 11/10"| L[("Landing: os arquivos")]
  L -->|"base.py bronze · SHA-256 no manifesto"| BZ[("Bronze: manifesto e páginas")]
  BZ -->|"base.py silver · esquema único, chave fonte:local"| SV[("Silver: 112 unidades")]
  SV -->|"base.py gold · quarentena e reconciliação 112 = 110 + 2"| GD[("Gold: 110 publicadas, índices BM25 e vetores")]
  SV -->|"curta ou revogada"| Q[("quarentena da Gold: 2")]
  GD -->|"Serving: busca híbrida e contexto"| SR["Serving: gulosa, amostras, V e C"]
  SR -->|"base.py responder · cada resposta registrada"| BR[("Bronze: buscas e respostas (742 chamadas)")]
  P[("laboratorio/perguntas.jsonl: 106, conferidas no original")] -->|"avaliar.py dividir · hash da lista do teste"| D[("divisao.json: 32 validação, 74 teste")]
  BR --> CAL["avaliar.py calibrar (só a validação)"]
  D --> CAL
  CAL --> TAU[("tau.json: τ = 0,4")]
  TAU -->|"o único valor que volta à base"| SR
  TAU --> TAG{{"tag protocolo-congelado (15/10)"}}
  TAG --> AV["avaliar.py avaliar --conjunto teste (uma vez)"]
  AV --> RT[("resultados_teste.json")]
  RT --> TCC["o texto do TCC: Tabelas 2 a 4, Figura 6"]
  BR --> LJ[("linhagem.json")]
  RT --> LJ
  LJ --> DER["painel, explorador, Neo4j, lakehouse (lab_*), cadernos de estudo"]
```
