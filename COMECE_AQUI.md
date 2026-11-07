# Comece aqui

**05/11/2026 (TCC 18; ramo `tcc18-plataforma`).** Este é o mapa de entrada do repositório. Ele diz o que a Lastrea é,
onde o TCC e o código começam e terminam, o que é núcleo e o que é a mais, e qual documento ler para cada coisa.

O TCC: **Lastrea: Plataforma de Qualidade de Dados com Rastreabilidade da Fonte à Resposta de um Modelo de
Linguagem**. A Lastrea é uma **plataforma**: registra a **linhagem** de cada dado, da fonte à resposta de um LLM local,
e o submete a **portões de qualidade** em cada camada, para que o engenheiro de dados localize o que perdeu qualidade,
quando e em que etapa. A corretora (fictícia) é o **domínio de aplicação**. O trabalho avalia duas coisas: se a
linhagem localiza cada erro (a rastreabilidade, descritiva) e quanto os portões da entrega reduzem as respostas
erradas do LLM, e a que custo (a avaliação confirmatória, congelada em 15/10).

---

## 0. Os conceitos, cada um na sua pasta

```
                    Painel do engenheiro de dados: o que falhou, quando e onde        plataforma/painel/
 ┌──────────┐
 │ Domínio  │   Landing ─◆─► Bronze ─◆─► Silver ─◆─► Gold ─◆─► Serving ─◆─► Usuário  plataforma/camadas/, servico/
 │(trocável)│        SHA-256    esquema    quarentena  reconciliação  V1–V3 e C       plataforma/portoes/
 └──────────┘                     ▲                                    │
  dominio/                        └──── saída do LLM: dado não confiável ◄┘  (o LLM local, em plataforma/servico/)
  corretora/
                Linhagem: o quê, quando e onde, da fonte (SHA-256) à decisão          plataforma/linhagem/
                Observabilidade: eventos, métricas, alertas e frescor                 plataforma/observabilidade/
                Governança: política versionada, donos, vigência, LGPD e auditoria    plataforma/governanca/
                Diagnóstico: causa provável e sugestão para cada falha                plataforma/diagnostico/
```

| Conceito | A pergunta que responde | Onde está |
|---|---|---|
| **arquitetura medalhão** (a arquitetura de dados) | onde o dado mora e quão refinado ele está? | `plataforma/camadas/`; os dados, em `pesquisa/estudo1/dados/` |
| **portão de qualidade** = medida + limiar + ação | o que precisa ser verdade para o dado passar? | `plataforma/portoes/` (`dados.py`; `entrega/`: V, C e P) |
| **linhagem** (a rastreabilidade) | de onde veio, quando, por onde passou e quem decidiu? | `plataforma/linhagem/` |
| **observabilidade** | o que está acontecendo agora, e o que mudou? | `plataforma/observabilidade/` |
| **governança** | que regra vale, quem responde por ela e até quando? | `plataforma/governanca/` e `dominio/corretora/politica_de_dados.json` |
| **DataOps** | como se opera e melhora: detectar → localizar → diagnosticar → sugerir → corrigir → verificar | `plataforma/diagnostico/`, `testes/verificar.py`, `plataforma/camadas/recaptura/` |
| **mitigação de alucinação** | a família de portões da entrega, sobre o dado gerado pelo LLM | `plataforma/portoes/entrega/` |
| **entropia semântica** | a **medida** do portão estatístico C (o portão é *s*(*x*) ≥ τ) | `plataforma/portoes/entrega/consistencia.py` |

As definições completas: `docs/24_PROPOSTA_TCC18.md`, seção 2, e `CONTEXT.md`.

## 1. O TCC, do começo ao fim

**Começa** na pergunta de pesquisa. **Termina** no PDF entregue e na defesa.

| # | Etapa | Onde está | Situação |
|---|---|---|---|
| 1 | **A pergunta**: como a linhagem localiza o que, quando e onde a qualidade se perdeu, e quanto os portões reduzem o risco de uma resposta errada do LLM | `texto/fonte/conteudo.txt`, seção 1.1 | feita (TCC 18) |
| 2 | **As fontes**: 4 sites públicos (Receita, FGC, Tesouro Direto, B3), salvos em 11/10 | `pesquisa/estudo1/dados/landing/` | feita, congelada |
| 3 | **As camadas**: bronze → silver → gold; 112 unidades, 110 publicadas, 2 em quarentena | `pesquisa/estudo1/base.py` e `dados/` | feita, congelada |
| 4 | **O gabarito**: 106 perguntas conferidas nos originais (32 para calibrar, 74 para testar) | `pesquisa/estudo1/dados/laboratorio/perguntas.jsonl` | feita, congelada |
| 5 | **Os portões da entrega**: o risco cai de 0,45 para 0,38, quase todo pela validação | `pesquisa/estudo1/avaliar.py` → `resultados_teste.json` | feita, congelada em 15/10 |
| 6 | **A rastreabilidade**: 106 de 106 perguntas com a cadeia completa; os 24 erros localizados (0 na busca) | `plataforma/linhagem/rastreabilidade.py` → `rastreabilidade.json` | feita (05/11) |
| 7 | **O estudo 2**: o portão P em perguntas novas, seladas antes | `pesquisa/estudo2/` (roda no ramo `tcc16-objetividade`) | em andamento: a conferência, o selo e a rodada única |
| 8 | **O texto**: o TCC 20, 30 páginas, sem glossário | `texto/fonte/conteudo.txt` → `texto/TCC_20.pdf` | feito (06/11); espera a análise do Daniel e o estudo 2 |
| 9 | **A entrega e a defesa** | `texto/` e `docs/16_ROTEIRO_DA_DEMONSTRACAO.md` | os slides, quando você pedir |

## 2. O código, do começo ao fim

**A. Construir e medir** (o experimento; rodou uma vez e está congelado):

```
os 4 sites ─► pesquisa/estudo1/base.py ─► bronze ─► silver ─► gold (os índices)
                                                            │
     pesquisa/estudo1/dados/laboratorio/perguntas.jsonl ────┤ (o gabarito)
                                                            ▼
                        pesquisa/estudo1/avaliar.py ─► resultados_teste.json ─► os números do texto
                                                            │
                     plataforma/linhagem/exportar_linhagem.py ─► linhagem.json ─► rastreabilidade.py
```

**B. Responder uma pergunta** (a Lastrea em uso). **Começa** em `operacao/1_preparar` e **termina** na resposta:

```
operacao/1 a 5 ─► sobem o chat (plataforma/chat) e a API (plataforma/api)
pergunta no chat ─► plataforma/api/app.py ─► plataforma/servico/resposta/responder.py
   ─► plataforma/servico/busca/      (acha os trechos na Gold)
   ─► plataforma/servico/modelos/    (o modelo lê os trechos e responde: a gulosa e as amostras)
   ─► plataforma/portoes/entrega/    (V: validação; C: consistência)
   ─► plataforma/api/formato.py      ─► "0,20% — fonte: B3" ou "Não encontrei"
   ─► plataforma/linhagem/registro.py e plataforma/observabilidade/ (o registro e o evento)
   ─► plataforma/painel/             (o engenheiro vê o caminho, o portão que barrou e a sugestão do diagnóstico)
```

A Lastrea **não reimplementa** o experimento: chama as mesmas funções de `pesquisa/estudo1/base.py`
(`plataforma/congelado.py`). O `testes/test_sistema.py` prova, nas 106 perguntas, que ela decide igual.

**C. Conferir tudo:** `python testes/verificar.py`, em 3 a 5 minutos, tem de terminar em "tudo ok".

## 3. O que é núcleo e o que é a mais

| Papel | Pastas | Por quê |
|---|---|---|
| **A contribuição: a plataforma** | `plataforma/` (e o que é do domínio, em `dominio/corretora/`) | a arquitetura de referência instanciada |
| **A prova** | `pesquisa/estudo1/`, `pesquisa/estudo2/`, `testes/`, `pesquisa/contas/` | o que o texto afirma, refeito e conferido |
| **O texto** | `texto/` | o TCC |
| **A operação** | `operacao/` | subir a Lastrea (a demonstração) e as ferramentas avulsas (GPU, Neo4j, fluxograma) |
| **O registro** | `docs/` e `historico/` | por que algo é como é (com os caminhos de quando foram escritos) |

## 4. Qual documento ler

| Para... | Leia |
|---|---|
| as definições do TCC 18 e a reorganização | `docs/24_PROPOSTA_TCC18.md` |
| os nomes e os números, com a fonte de cada um | `CONTEXT.md` |
| subir a Lastrea | `operacao/LEIA-ME.md` (os 5 passos); do zero: `COMO_EXECUTAR.md` |
| o texto: gerar, conferir as 30 páginas e entregar | `texto/LEIA-ME.md` |
| o mapa de cada pasta e de cada arquivo | `README.md` |
| por que uma decisão foi tomada | `docs/11_PIVO_BASE_DE_CONHECIMENTO.md` (o diário) |

## 5. O ramo e o estudo 2

Este ramo (`tcc18-plataforma`) tem as pastas pelos conceitos. O estudo 2 continua no ramo `tcc16-objetividade`, porque
o `avaliar2.py` congelado procura `experimento/` e importa `sistema.*` (docs/24, seção 11.1). Depois da rodada única,
os resultados vêm para `pesquisa/estudo2/`, os testes do estudo 2 passam a conferir o commit da rodada, e este ramo
vai para o `main` por um *pull request*. Até lá, o `verificar.py` deste ramo pula esses cinco testes e diz por quê.
