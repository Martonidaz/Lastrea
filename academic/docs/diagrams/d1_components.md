# D1. Componentes: as pastas e quem importa, lê ou grava o quê

Seta cheia: importa código. Tracejada: lê arquivos. Grossa: grava. Em vermelho, o que está congelado (o
`pesquisa/estudo1/` desde 15/10; o `avaliar2.py` e os 17 arquivos de `plataforma/` do fecho do estudo 2 até a avaliação).
Os nomes seguem o `CONTEXT.md`; as decisões, os ADRs de `docs/adr/`.

```mermaid
flowchart LR
  classDef congelado fill:#fde8e6,stroke:#c4320a,color:#1d2939
  classDef hub fill:#eaf1fc,stroke:#1f5fbf,color:#1d2939

  subgraph EXP["pesquisa/estudo1/ (congelado, ADR-0007)"]
    base["base.py"]:::congelado
    aval["avaliar.py e selecao.py"]:::congelado
    conf["conferir.py"]:::congelado
    dados[("dados/: landing, bronze, silver, gold, laboratorio")]:::congelado
  end

  subgraph E2["pesquisa/estudo2/ (estudo 2, ADR-0010)"]
    est2["estudo2.py"]
    av2["avaliar2.py"]:::congelado
    jsonl[("candidatas, filtradas, conferencia, perguntas, selo")]
  end

  subgraph SIS["plataforma/ (a Lastrea em uso)"]
    ponte["congelado.py (a ponte, ADR-0008)"]:::congelado
    nucleo["busca, controles, resposta, modelos, camadas, configuracao (fecho, ADR-0016)"]:::congelado
    api["api/ (OpenAI, SSE)"]
    painel["painel/ (/admin)"]
    oper["registro, governanca, observabilidade"]
    chatcfg["chat/open_webui.py"]
    sdados[("plataforma/dados/: consultas.sqlite, eventos.jsonl, logs")]
  end

  subgraph EXE["operacao/ (os 5 passos, ADR-0017)"]
    passos["1_preparar … 5_abrir; comum.py"]
  end

  subgraph FER["operacao/ferramentas/"]
    lin["linhagem/ (exportar, explorar, conferir_gabarito)"]
    linj[("linhagem.json")]:::hub
    lak["lakehouse/ (L1, ADR-0009)"]
    tab[("tabelas Delta e historico/")]
    rec["recaptura/ e selic/ (ADR-0011)"]
    neo["neo4j/"]
    gpu["gpu/"]
    fe2["estudo2/ (janela de conferência, preparar_rodada)"]
  end

  ponte --> base
  nucleo --> ponte
  api --> nucleo
  api --> painel
  painel --> api
  oper --> nucleo
  passos --> api
  passos --> chatcfg
  av2 --> nucleo
  av2 --> aval
  est2 --> base
  est2 --> conf
  fe2 --> est2
  rec --> base
  lin --> base
  gpu --> base

  base -.-> dados
  nucleo -.-> dados
  lin -.-> dados
  painel -.-> linj
  lak -.-> linj
  neo -.-> linj
  lin ==> linj
  lak ==> tab
  rec ==> tab
  api ==> sdados
  fe2 ==> jsonl
  av2 ==> jsonl
```

**O que este desenho mostra que a lista de pastas não mostra:**

- o `linhagem.json` é o centro dos dados derivados: o painel, o lakehouse, o Neo4j e os cadernos leem dele;
- o estudo 2 importa o `plataforma/` (a seta `avaliar2.py → sistema`), o contrário do "um sentido só" da ponte: por
  isso o fecho do `plataforma/` ficou congelado (ADR-0016);
- o painel e a API se importam nos dois sentidos (o painel usa o `plataforma/api/formato.py` para mostrar o texto entregue);
- três escritores gravam no lakehouse: o `lakehouse.py` (tabelas derivadas, sobrescritas), a recaptura e a Selic
  (acréscimo, no `historico/`).
