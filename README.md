# Lastrea

**Lastrea** é a plataforma de qualidade de dados construída no TCC **Lastrea: Plataforma de Qualidade de Dados com
Rastreabilidade da Fonte à Resposta de um Modelo de Linguagem** (Daniel Marton Barbosa, Engenharia de Computação,
2026). Ela registra a **linhagem** de cada dado, da fonte à resposta de um modelo de linguagem local, e o submete a
**portões de qualidade** em cada camada da arquitetura medalhão. Com isso, o engenheiro de dados vê no painel **o que**
perdeu qualidade, **quando** e **em que etapa**. As regras de negócio de uma corretora (fictícia) são o **domínio de
aplicação**, e não o objeto da pesquisa: só as fontes, a política, os tipos de valor e o gabarito dependem dele. O nome
vem de *lastrear*, dar lastro: sem lastro numa fonte, a resposta vira "Não encontrei". A documentação do TCC é
entregue até **17/11/2026**; as definições estão no `docs/24_PROPOSTA_TCC18.md`, seção 2, e no `CONTEXT.md`.

**Este é o ramo `tcc18-plataforma`** (05/11/2026): as pastas organizadas pelos conceitos do TCC 18. O estudo 2 roda no
ramo `tcc16-objetividade`, com as pastas onde o protocolo as congelou (`docs/24_PROPOSTA_TCC18.md`, seção 11.1); depois
da rodada, os resultados vêm para `pesquisa/estudo2/`.

## Por onde começar

**Primeiro, o `COMECE_AQUI.md`**: onde o TCC e o código começam e terminam, o que é núcleo e o que é a mais, em uma
página. Este README é o mapa detalhado de cada pasta. Os nomes e os números, com a fonte de cada um, estão no `CONTEXT.md`.

| Quero... | Vá para |
|---|---|
| ler o TCC | `texto/TCC_18_com_glossario.pdf` (o documento de entrega: 25 páginas e o glossário depois delas); o TCC 17, de 29/10, é o `texto/TCC_17_com_glossario.pdf`; o impresso em 23/10 é o `texto/TCC_15.pdf`; a fonte que os gera está em `texto/fonte/`, e o guia, em `texto/LEIA-ME.md` |
| pôr a Lastrea de pé (o chat, a API e o painel) | `operacao/LEIA-ME.md` (os 5 passos); do zero, com a instalação: `COMO_EXECUTAR.md` |
| entender como cada parte se liga às outras | a seção 2 deste arquivo |
| ver o sistema por dentro | o painel, em `http://127.0.0.1:8000/admin` (o passo 5 o abre) |
| estudar as contas, com lápis e papel | `pesquisa/contas/EQUACOES.md` e os cadernos de `pesquisa/contas/` |
| saber o que está pronto e o que falta | `docs/13_ONDE_ESTAMOS.md` |
| saber o que muda no texto depois da revisão do orientador | `docs/14_FILA_DO_TEXTO.md` |
| a usabilidade (Nielsen), a governança e a observabilidade da Lastrea em uso | `docs/15_USABILIDADE_GOVERNANCA_OBSERVABILIDADE.md` e `plataforma/LEIA-ME.md`, seção 7 |
| a tese, as forças e as fraquezas; o mercado; o lakehouse; o estudo 2 | `docs/18_...`, `docs/17_...`, `docs/19_...` e `pesquisa/estudo2/PROTOCOLO.md` |

## 1. As pastas, pelo conceito de cada uma

A raiz mostra a pesquisa em quatro partes: a **plataforma** (independente do domínio), o **domínio** (a corretora), a
**pesquisa** (o que o TCC prova) e o **texto**; a **operação** sobe a plataforma, e os **testes** conferem tudo.

```
Lastrea/
├── COMECE_AQUI.md · README.md · COMO_EXECUTAR.md · CONTEXT.md · CLAUDE.md · requirements.txt
├── plataforma/                A LASTREA, independente do domínio (o pacote Python; era sistema/)
│   ├── camadas/               a arquitetura medalhão: a leitura das camadas; lakehouse/ (L1) e recaptura/ (R1)
│   ├── portoes/
│   │   ├── dados.py           os portões das camadas: SHA-256, esquema, ids únicos, proveniência, reconciliação
│   │   └── entrega/           os portões da resposta do LLM: V (validação), C (consistência) e P (papel do valor)
│   ├── linhagem/              o quê, quando e onde: o registro das consultas, a linhagem do experimento, a rastreabilidade
│   ├── observabilidade/       eventos, métricas, alertas e as avaliações 👍/👎
│   ├── diagnostico/           o catálogo de falhas: causa provável, sugestão e evidência (TCC 18, Quadro 4)
│   ├── governanca/            a ficha das fontes, a LGPD, a retenção, a auditoria e o acesso (chaves e senhas)
│   ├── servico/               a Serving: a busca híbrida, o modelo e o caminho de uma resposta
│   ├── api/ · chat/ · painel/ as interfaces: para outros sistemas, para quem pergunta e para o engenheiro de dados
│   └── configuracao.py · congelado.py · contratos.py (os pontos de extensão de busca e de portão)
├── dominio/corretora/         o que muda ao trocar de domínio: a política de dados e a Selic (R2)
├── pesquisa/
│   ├── estudo1/               O EXPERIMENTO, CONGELADO (era experimento/; os mesmos bytes, outro caminho)
│   ├── estudo2/               o estudo 2 (era experimento2/), com as ferramentas da conferência e da rodada
│   └── contas/                os cadernos e o EQUACOES.md (era estudo/)
├── texto/                     O TEXTO: o TCC 18 (e os anteriores), em .pdf e .docx, e a fonte que os gera (era tcc/)
├── operacao/                  SUBIR A LASTREA: os cinco passos (1_preparar a 5_abrir, e o 6_compartilhar) e
│                              ferramentas/ avulsas: a GPU, o Neo4j e o fluxograma (era executar/)
├── testes/                    todas as conferências: python testes/verificar.py
├── docs/                      o diário, as propostas (o doc 24 é a do TCC 18) e onde estamos
└── historico/                 as versões anteriores do texto e do código (nada foi apagado)
```

Os documentos numerados de `docs/` e o `historico/` guardam os caminhos de quando foram escritos (`sistema/`,
`experimento/`, `ferramentas/`...): são o registro. A correspondência está no `docs/24_PROPOSTA_TCC18.md`, seção 11.3.

| Pasta | O que é | Você roda alguma coisa aqui? | Explicação de cada arquivo |
|---|---|---|---|
| `texto/` | o documento entregue e a fonte dele | `python build.py`, na `texto/fonte`, para gerar o texto de novo | `texto/LEIA-ME.md` |
| `pesquisa/estudo1/` | o código e os dados que produziram os resultados do TCC; congelado na tag `protocolo-congelado` | não: só se lê (o `verificar` roda o autoteste dele) | a seção 4 deste arquivo |
| `pesquisa/estudo2/` | o estudo 2: protocolo pré-registrado, congelamento e o script que gera, confere e sela as perguntas novas | `python pesquisa/estudo2/estudo2.py ...` (no Windows) | `pesquisa/estudo2/PROTOCOLO.md` |
| `operacao/` | os cinco passos que sobem a Lastrea, cada um na sua pasta, com um LEIA-ME | `python operacao\1_preparar\preparar.py` e os outros quatro, em ordem | `operacao/LEIA-ME.md` |
| `plataforma/` | a plataforma: as camadas, os portões, a linhagem, a observabilidade, o diagnóstico, a governança, a Serving e as interfaces (o chat, a API e o painel do engenheiro) | nada direto: quem sobe são os passos de `operacao/` | `plataforma/LEIA-ME.md` e `plataforma/chat/LEIA-ME.md` |
| `operacao/ferramentas/` | as ferramentas avulsas: a medição da GPU, a carga no Neo4j e o fluxograma. A linhagem foi para `plataforma/linhagem/`; o lakehouse e a recaptura, para `plataforma/camadas/`; a Selic, para `dominio/corretora/selic/` | a GPU e o Neo4j, se quiser | `operacao/ferramentas/LEIA-ME.md` |
| `dominio/corretora/` | o que é da corretora: a política de dados (donos, recortes, vigências, retenção, limites dos alertas) e a Selic por SQL (R2) | `python dominio/corretora/selic/selic.py atualizar` | `dominio/corretora/LEIA-ME.md` |
| `pesquisa/contas/` | 7 cadernos (`.ipynb`) e o `EQUACOES.md` | os cadernos, no VS Code | `pesquisa/contas/LEIA-ME.md` |
| `testes/` | as conferências de tudo, do congelamento ao painel | `python testes/verificar.py` | `testes/LEIA-ME.md` |
| `docs/` | o diário (doc 11), as notas do texto (doc 12), onde estamos (doc 13), a fila do texto (doc 14), a usabilidade e a governança (doc 15), a demonstração (16), o mercado (17), a tese e as fraquezas (18), o lakehouse (19), o **Guia do TCC 16** (26/10, `GUIA_DO_TCC_16.md` e o PDF) e o Guia de 13/10, como registro | não | `docs/LEIA-ME.md` |
| `historico/` | o que não se usa mais: as versões 12, 13 e 14 do texto, o código antigo, os planos | não | `historico/LEIA-ME.md` |

Ficam fora do Git, e por isso não aparecem no GitHub: os segredos (`plataforma/.env` e `plataforma/chat/.env`), o registro
das consultas (`plataforma/dados/`, com e-mails e perguntas), a saída do build do texto e o ambiente do chat (em
`%LOCALAPPDATA%\tcc-open-webui`, fora do repositório).

## 2. Como tudo se conecta

O dado anda num sentido só, de cima para baixo. Cada parte lê a de cima e nunca escreve nela:

```
 4 sites públicos (Receita, FGC, Tesouro Direto, B3), salvos em 11/10/2026
        │
        ▼
 pesquisa/estudo1/  ── O EXPERIMENTO (congelado) ───────────────────────────────────────────────────────────
   base.py        o artefato: landing → bronze → silver → gold → serving (busca, modelo, controles)
   avaliar.py     o laboratório: gabarito → divisão → τ na validação → resultado no teste
   dados/         o que cada etapa gravou: landing/ bronze/ silver/ gold/ laboratorio/
        │                                   │                                    │
        │ os números do teste               │ a gold (só leitura)                │ tudo (só leitura)
        ▼                                   ▼                                    ▼
 texto/  O TEXTO                     plataforma/  A LASTREA EM USO              plataforma/linhagem/
   conteudo.txt → build.py →         chat (Open WebUI, porta 3000)            exportar_linhagem.py → linhagem.json
   TCC_17.docx e .pdf                  → API (porta 8000) → resposta/              │
   os números vêm de                   → busca → modelo → controles               ├──► pesquisa/contas/ (os cadernos)
   resultados_teste.json             painel do administrador (/admin) ◄───────────┼──► o painel: a base e o experimento
                                       grava só em plataforma/dados/                 └──► operacao/ferramentas/neo4j (o grafo)

 testes/  confere tudo isso, do congelamento ao painel: python testes/verificar.py → "tudo ok"
```

E cada seção do TCC tem o seu lugar no código, nos dados, nos cadernos e no painel:

| Seção do TCC | O que ela diz | No código | Nos dados | Para estudar | No painel |
|---|---|---|---|---|---|
| Resumo, 1 e 1.1 | o problema, a pergunta, os objetivos e as hipóteses | — | — | `pesquisa/contas/01` | — |
| 2.1 Alucinação | gulosa (definida na 2.1) e amostras; alucinação e abstenção | `pesquisa/estudo1/base.py` (`montar_chamada`) | — | `pesquisa/contas/01` e `02` | Fluxo › 5 |
| 2.2 RAG e busca híbrida (Equação 1, Figura 1) | BM25, busca densa e a fusão RRF | `base.py` (`Indice`: `bm25`, `densa`, `buscar`; `rrf`); `plataforma/servico/busca/` | `gold/` (índice e vetores), `bronze/buscas.jsonl` | `pesquisa/contas/02`; `EQUACOES.md` §1 | Fluxo › 3; Passo a passo › BM25, densa, RRF |
| 2.3 Consistência e entropia (Equações 2 a 4) | a entropia de Shannon, a semântica e o escore s(x) | `base.py` (`consistencia`, `entropia_semantica`); `plataforma/portoes/entrega/consistencia.py` | `bronze/respostas.jsonl` | `pesquisa/contas/03`; `EQUACOES.md` §2 | Fluxo › 7; Passo a passo › C |
| 2.4 Engenharia e qualidade de dados (Figura 2, Quadro 1) | medalhão, SHA-256, quarentena, reconciliação, integridade | `base.py` (`ingerir`, `construir_silver`, `publicar_gold`); `plataforma/camadas/__init__.py` | `landing/`, `bronze/`, `silver/`, `gold/` | `pesquisa/contas/04` | Linhagem dos arquivos; Fontes e unidades |
| 2.5 Métricas (Equações 5 e 6, Quadro 2) | P, R, F1, risco, AURC, G, *bootstrap*, IC e valor-p | `pesquisa/estudo1/avaliar.py` e `selecao.py` | `laboratorio/resultados_teste.json` | `pesquisa/contas/05`; `EQUACOES.md` §3 e §4 | Perguntas e resultado |
| 2.6 Bases de conhecimento de mercado (Quadro 3) | Cerebras, Morgan Stanley e o que eles não publicam | — | — | `docs/17_REFERENCIAS_DE_MERCADO.md` | — |
| 3.1 Corpus e gabarito (Tabela 1) | as 4 fontes, as 106 perguntas, a conferência dupla, a divisão | `base.py bronze`, `pesquisa/estudo1/conferir.py`, `avaliar.py dividir` | `landing/`, `laboratorio/perguntas.jsonl` e `divisao.json` | `pesquisa/contas/01` e `04` | Fontes e unidades; Conferências |
| 3.2 Implementação (Figuras 3 a 5) | as cinco camadas, o modelo, a validação V1 a V3 e a decisão | `base.py`; `plataforma/servico/resposta/responder.py` (as mesmas funções) | `gold/`, `bronze/respostas.jsonl` | `pesquisa/contas/02` a `04` | Fluxo de uma pergunta (todas as caixas) |
| 3.3 Ambiente e reprodutibilidade (Quadro 4) | só CPU, a Lei de Amdahl, a soma não associativa, o tempo de conexão local | `pesquisa/estudo1/tempos.py`; `operacao/ferramentas/gpu/` | os tempos em `bronze/respostas.jsonl` | `pesquisa/contas/07` (fila M/M/1); `EQUACOES.md` §6 | — |
| 3.4 Desenho experimental (Quadro 5, Equação 7) | as 5 configurações, o τ, H1 e H2, o tamanho da amostra | `avaliar.py` (`calibrar`, `avaliar`), `selecao.py` | `laboratorio/tau.json` | `pesquisa/contas/05` e `06` | Perguntas e resultado |
| 4.1 Piloto (Tabela 2, Figura 6a) | 20 perguntas: os controles ainda não ajudam | `avaliar.py`, `pesquisa/estudo1/grafico.py` | doc 12, nota 4 (**não** o `laboratorio/resultados_piloto.json`: ver abaixo) | `pesquisa/contas/05` | — |
| 4.2 Avaliação confirmatória (Tabelas 2 e 3, Figura 6b) | risco 0,45 → 0,38; H₀ rejeitada; G = 0,05 | `avaliar.py`, `selecao.py`, `grafico.py` | `laboratorio/resultados_teste.json` | `pesquisa/contas/05`; `EQUACOES.md` §4 e §5 | Perguntas e resultado |
| 4.3 Discussão (Tabela 4) | o erro sistemático, a tipologia dos 24 erros, os limites das regras | `plataforma/linhagem/` (a tipologia); `plataforma/portoes/entrega/papel.py` (o passo seguinte) | `plataforma/linhagem/linhagem.json` | `pesquisa/contas/07` (TDD e Turing) | Passo a passo (p076, p104) |
| 5 Considerações finais | a resposta à pergunta e a continuidade | `plataforma/` (a Lastrea em uso) | — | `pesquisa/contas/06` (o tamanho de um teste novo) | o painel inteiro |

**Os números do piloto (4.1) têm três registros, e o texto usa um só.** O texto e a Tabela 2 usam o doc 12, nota 4:
o piloto julgado com a regra do juiz de 14/10, com o τ do piloto (0,6), e Δ = −0,06. O
`pesquisa/estudo1/dados/laboratorio/resultados_piloto.json` foi gravado **antes** dessa regra (dá Δ = 0,00) e fica como
registro do que rodou em 13/10. O `plataforma/linhagem/linhagem.json` (`resumo.piloto`) recalcula o piloto pelas
funções de hoje, e por isso pode diferir em uma resposta. Na dúvida, vale o doc 12, nota 4.

**O caminho de uma pergunta**, do chat à resposta: o chat manda a pergunta à API; a busca híbrida devolve 20
unidades; as 5 primeiras e as vizinhas viram o contexto; o modelo responde (a gulosa, com temperatura 0); a validação
confere o formato, a citação e o valor no trecho; se ela aprovou, 5 amostras medem a consistência; se tudo passou, o
usuário recebe o valor com a fonte, e senão "Não encontrei". O desenho, com os números de verdade de cada caixa, está
no painel (parte 2, "Fluxo de uma pergunta"); o mesmo desenho, para imprimir: `operacao/ferramentas/fluxograma/fluxograma.html`.

## 3. As regras do repositório

1. **Um sentido só.** Cada parte lê a de cima e nunca escreve nela. Os testes conferem, byte a byte, que a pasta
   `pesquisa/estudo1/dados` não mudou.
2. **Congelamento.** A pasta `experimento` não muda desde a tag `protocolo-congelado` (15/10/2026, antes do teste).
   Tudo o que veio depois (a linhagem, o sistema, o painel, os cadernos) mora fora dela, para não haver dúvida sobre
   qual código produziu os resultados. O nível 0 do `verificar` confere o SHA-256 de cada arquivo dela.
3. **Os números do texto** vêm de `pesquisa/estudo1/dados/laboratorio/resultados_teste.json` (o teste) e do doc 12 (o
   piloto). Os cadernos de `pesquisa/contas/` refazem as contas e param se algum número divergir.
4. **Separação dentro do experimento.** A base (`base.py`) não lê o gabarito, e o laboratório (`avaliar.py`) não chama
   o modelo. O único valor que passa do laboratório para a base é o τ.
5. **Cada parte se testa sozinha, sem o Ollama:** `python testes/verificar.py`, em 3 a 5 minutos.

São as ideias da arquitetura medalhão aplicadas ao repositório inteiro: camadas lidas num sentido só, verificação em
cada passagem e o original preservado.

## 4. A pasta experimento (congelada)

Ela se chamava `codigo-base` até 22/10/2026; só o nome da pasta mudou, e os bytes de cada arquivo são os da tag. Por
isso nenhum arquivo foi acrescentado a ela (nem um LEIA-ME), e o `README.md` de dentro, congelado, ainda diz
`codigo-base`. O que é cada arquivo:

| Arquivo | O que é | Quem chama | Rodar? |
|---|---|---|---|
| `base.py` | o artefato inteiro, por camada: ingestão (landing e bronze), unidades (silver), quarentena e índice (gold), busca, resposta e controles | o sistema (`plataforma/congelado.py`), as ferramentas e os testes importam as funções dele | não: as etapas já rodaram; rodar `responder` de novo refaria o experimento |
| `avaliar.py` | o laboratório: julgar contra o gabarito, métricas, *bootstrap*, dividir, calibrar o τ, avaliar o teste | o modo reprodução do sistema e os testes | não |
| `selecao.py` | as contas da predição seletiva: AURC, *G* e o teste de permutação | `avaliar.py` | não |
| `conferir.py` | a conferência **automática** do gabarito, direto nos originais da landing | rodou em 15/10 | não |
| `grafico.py` | a figura de risco e cobertura (Figura 6 no TCC 17) | rodou em 15/10; o texto usa `texto/fonte/fig/figura3.py` | não |
| `tempos.py` | os tempos da rodada e a Lei de Amdahl (seção 3.3) | o doc 12, nota 1 | pode: só lê e imprime |
| `test_base.py` | o autoteste do artefato, com um LLM falso que planta alucinações conhecidas | o `verificar` (nível 1) | pelo `verificar` |
| `README.md` | os comandos de 11 a 15/10, com o nome antigo da pasta | — | não |
| `requirements.txt` | as bibliotecas do experimento em 15/10 (o `requirements.txt` da raiz já as tem) | — | não |
| `dados/landing/` | os 4 arquivos como vieram dos sites | a bronze | — |
| `dados/bronze/` | o manifesto (com o SHA-256), o texto bruto, e toda busca e resposta do modelo | a silver, o laboratório, a linhagem | — |
| `dados/silver/` | as 112 unidades de conhecimento | a gold | — |
| `dados/gold/` | as 110 publicadas, as 2 da quarentena, os vetores e a identidade do índice | o sistema (a busca) | — |
| `dados/laboratorio/` | o gabarito, a divisão, o τ e os resultados do piloto e do teste | o texto, os cadernos, a linhagem | — |

**Dois nomes parecidos:** o `pesquisa/estudo1/conferir.py` é a conferência **automática** do gabarito nos originais; o
`plataforma/linhagem/conferir_gabarito.py` é a conferência **humana**, pergunta por pergunta. E `laboratorio` (os
dados da avaliação, congelados) não é `testes` (as conferências do código, que rodam a cada mudança).

**Nomes no texto e no código.** Desde 17/10, o texto chama cada configuração pelo que ela usa; o código congelado, os
resultados e os cadernos mantêm os códigos do experimento:

| No texto | No código | O que usa |
|---|---|---|
| LLM | B0 | o modelo sem a base |
| RAG | G0 | a base, com a resposta gulosa e sem controle |
| RAG+V | G1 | + validação estrutural (V1 formato, V2 citação existe, V3 valor no trecho citado) |
| RAG+C | A1 | + consistência: ao menos τ·5 das 5 amostras repetem o valor da gulosa |
| RAG+C+V | A3 | os dois controles: o artefato |

## 5. As etapas, na ordem em que rodaram

| # | Etapa | Comando (na pasta do experimento, que então se chamava `codigo-base`) | Gravou |
|---|---|---|---|
| 0 | autoteste, antes de tudo | `python test_base.py` | nada |
| 1 | ingerir as 4 fontes | `python base.py bronze ...`, uma vez por fonte | `bronze/manifesto.jsonl` e `paginas.jsonl` |
| 2 | unidades de conhecimento | `python base.py silver` | `silver/unidades.jsonl` (112) |
| 3 | quarentena e índices | `python base.py gold` | `gold/` (110 publicadas, 2 retidas, embeddings, índice) |
| 4 | gabarito | o Claude propôs; o Daniel conferiu; `python conferir.py gabarito` conferiu nos originais | `laboratorio/perguntas.jsonl` (106) |
| 5 | sorteio validação/teste | `python avaliar.py dividir` | `divisao.json` (32 + 74, com o hash do teste) |
| 6 | piloto | `python base.py responder --limite 20` e `python avaliar.py avaliar --conjunto piloto --tau 0.6` | `bronze/buscas.jsonl` e `respostas.jsonl` |
| 7 | rodada completa | `python base.py responder` (3,4 h) | as 602 chamadas da rodada (742 com as 140 do piloto; `CONTEXT.md`, seção 8) |
| 8 | calibrar o τ | `python avaliar.py calibrar` (olha só a validação) | `laboratorio/tau.json` (τ = 0,4) |
| 9 | congelar | `git tag protocolo-congelado` | — |
| 10 | avaliar o teste, uma vez | `python avaliar.py avaliar --conjunto teste --tau 0.4` | `laboratorio/resultados_teste.json` |
| 11 | tempos | `python tempos.py` | — |
| 12 | linhagem | `python plataforma/linhagem/exportar_linhagem.py` | `plataforma/linhagem/linhagem.json` |
| 13 | texto | `python build.py`, na `texto/fonte` (hoje gera o TCC 17) | `texto/TCC_15.docx` (na época) |

## 6. O repositório

O Git deste projeto é o **github.com/Martonidaz/Lastrea** (privado, ramo `main`). Ele começa do estado da pasta TCC em
18/10/2026. A história anterior, com o congelamento do protocolo, continua no repositório Faculdade, onde o TCC morou
até essa data: a tag `protocolo-congelado` aponta para o commit `d14863c` de lá (15/10, 23:15).

**A tag fica só no disco (e no OneDrive).** O GitHub recusa o histórico dela, que tem três `.zip` de outra disciplina
acima de 100 MB, e tirá-los de lá mudaria o hash `d14863c`, que os documentos de 15/10 citam. Por isso a prova do
congelamento mora também aqui: em 19/10, cada arquivo da pasta do experimento na tag foi comparado com o deste
repositório pelo hash do Git, e os 31 batem (15 depois de trocar CRLF por LF, porque o Git do Windows guardou no
Faculdade os arquivos de texto com LF). Os 3 que não estão na tag são os do teste, gerados depois dela. O resultado,
com o SHA-256 de cada arquivo, está em `testes/congelamento.json`, e o nível 0 do `verificar` o confere a cada rodada.
Para refazer a comparação com a própria tag:
`python testes/conferir_congelamento.py --faculdade "<a pasta do repositório Faculdade>"`.

**Quem escreve no repositório:** o Daniel e o Claude Code, na pasta oficial (`C:\Lastrea`, desde 30/10; antes, no OneDrive);
o chat do Claude, pelo GitHub. Por isso: `git pull` antes de mexer e `git push` depois, com `python testes/verificar.py`
em "tudo ok" antes de cada push.

O `.gitattributes` desliga a conversão de fim de linha: cada arquivo vai para o Git byte a byte, como está na pasta,
porque o manifesto da bronze guarda o SHA-256 de cada original, e um fim de linha trocado mudaria o hash.
