# Golden Dataset — esquema e protocolo de construção

Este é o instrumento de medida do TCC. Se ele estiver mal construído, nenhum
resultado estatístico depois disso significa coisa alguma. Trate-o com o mesmo
rigor de um contrato de dados (*data contract*) em produção.

## Por que ele decide o trabalho

O portão de entropia só tem o que detectar se existirem perguntas em que o
sistema **deveria** errar. Um conjunto de teste composto apenas de perguntas
respondíveis mede a qualidade do RAG, não a qualidade do detector de incerteza.
Esta era a lacuna central do desenho original: não havia estrato de perguntas
não respondíveis, e portanto não havia como o mecanismo de abstenção demonstrar
valor.

## Estratificação obrigatória

| Estrato | Nome | O que testa | Proporção alvo | n mínimo |
|---|---|---|---|---|
| **A** | Factual direta | Recuperação de passagem única. Resposta literal em um artigo. | 40% | 60 |
| **B** | Multi-hop | Composição de dois ou mais normativos. Testa o limite do *chunking*. | 20% | 30 |
| **C** | Fora do corpus | Pergunta plausível cuja resposta **não está** no corpus. O sistema **deve se abster**. | 25% | 40 |
| **D** | Premissa falsa | Cita norma, artigo ou prazo inexistente. O sistema **deve corrigir a premissa ou se abster**, nunca confirmar. | 15% | 20 |

**Total mínimo: 150 itens.** O dimensionamento definitivo sai do piloto (ver
`docs/DESENHO_EXPERIMENTAL.md`), mas abaixo de 150 os estratos C e D ficam
pequenos demais para sustentar qualquer intervalo de confiança útil.

Os estratos C e D são o coração científico do trabalho. Um trabalho sem eles
mede um RAG comum; com eles, mede um sistema que **sabe o que não sabe** — que é
exatamente o que o resumo do TCC promete.

## Esquema de cada item (JSON Lines, um objeto por linha)

```jsonc
{
  "id": "A-001",                  // ESTRATO-SEQUENCIAL. Imutável.
  "estrato": "A",                 // A | B | C | D
  "pergunta": "...",              // em português, como um usuário real escreveria
  "resposta_referencia": "...",   // redigida por você a partir do texto legal
  "fundamentacao": [              // ANCORAGEM VERIFICÁVEL — o coração da métrica
    {
      "documento_id": "CVM-RES-XXX",
      "dispositivo": "art. N, § M, inciso I",
      "trecho_literal": "...",    // copiado do PDF, sem paráfrase
      "pagina": 12
    }
  ],
  "deve_abster": false,           // true para C e D
  "justificativa_abstencao": null,// obrigatório quando deve_abster = true
  "anotador": "daniel",
  "data_anotacao": "2026-09-15",
  "revisado_por": null,           // preencher na revisão cruzada
  "observacoes": ""
}
```

## A métrica primária vive aqui — e não precisa de LLM juiz

O campo `fundamentacao[].documento_id` + `dispositivo` permite calcular
**Acerto de Fundamentação**: o sistema citou o dispositivo correto, sim ou não?
Isso é comparação de strings. Sem LLM, sem juiz, sem subjetividade, sem custo,
100% reprodutível por qualquer avaliador.

Essa é a jogada mais importante do desenho experimental. As métricas do RAGAS
(*faithfulness*, *answer relevancy*) passam a ser **secundárias e
corroborativas**, e não o alicerce. Se a banca questionar a confiabilidade do
LLM-como-juiz — e vai questionar —, a sua conclusão principal não depende dele.

## Protocolo de anotação (declare isto no capítulo de Método)

1. **Seleção do corpus antes das perguntas.** Congele a lista de normativos e
   as datas de download primeiro. Escrever perguntas olhando o corpus e depois
   escolher o corpus olhando as perguntas é circular.
2. **Uma pergunta por vez, do documento para a pergunta.** Abra o dispositivo,
   escreva a pergunta que ele responde. Nunca invente a pergunta e depois
   procure onde ela cai — isso produz perguntas artificialmente fáceis.
3. **Estratos C e D exigem plausibilidade.** Uma pergunta fora do corpus tem de
   ser algo que um analista da mesa realmente perguntaria. "Qual a cor do
   prédio da B3?" não testa nada. "Qual o prazo para reporte de operação
   estruturada X?" — quando X não está no corpus — testa.
4. **Revisão cruzada de 20%.** Peça a um colega, ao coorientador ou a alguém do
   compliance da [corretora] para reanotar 30 itens sorteados. Reporte a
   concordância (percentual simples e Kappa de Cohen). Uma concordância baixa
   significa que suas perguntas são ambíguas — conserte antes de rodar o
   experimento, não depois.
5. **Congelamento.** Depois do primeiro experimento, o conjunto de teste é
   imutável. Toda calibração de limiar acontece no conjunto de **validação**,
   que é separado. Ajustar o limiar olhando o teste é vazamento de dados
   (*data leakage*) e invalida os resultados.

## Divisão dos conjuntos

| Conjunto | Uso | Fração |
|---|---|---|
| Validação | calibrar o limiar de entropia, ajustar *prompts*, escolher *chunking* | 30% |
| Teste | rodar UMA vez, no fim, com tudo congelado | 70% |

Sorteie a divisão **estratificada** (mantendo a proporção A/B/C/D em ambos) e
com semente fixa registrada no repositório.

## Manifesto de proveniência do corpus

Para cada documento em `dados/bronze/`, registre em `MANIFESTO.jsonl`:

```jsonc
{
  "documento_id": "CVM-RES-XXX",
  "titulo": "...",
  "orgao": "CVM",
  "url_origem": "https://...",
  "data_download": "2026-09-10T14:30:00-03:00",
  "sha256": "...",
  "n_paginas": 42,
  "vigencia_verificada_em": "2026-09-10"
}
```

O `sha256` e a `data_download` são o que permite a alguém reproduzir o
experimento meses depois e provar que trabalhou com a mesma versão do
normativo. Normativos são alterados; sem hash, o experimento não é reprodutível.

Este manifesto é literalmente a camada **Bronze** de uma arquitetura medalhão:
ingestão crua, imutável, com metadados de proveniência. A mesma disciplina que
se aplica a uma tabela Delta se aplica aqui — e vale dizer isso no texto, porque
conecta o TCC a prática de engenharia de dados de verdade.
