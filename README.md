# Lastrea: mapa do repositório

**Lastrea** é o sistema construído no TCC **Mitigação de alucinações como controle de qualidade numa base de
conhecimento consultada por LLM** (Daniel Marton Barbosa, Engenharia de Computação, 2026): uma base de conhecimento
consultada por um LLM local em que cada resposta entregue tem lastro numa fonte citada, e o que não tem lastro vira
"Não encontrei" (o nome vem de *lastrear*, dar lastro). Este arquivo é o mapa: o que mora em cada pasta, por onde o
dado anda, em que ordem as etapas rodaram e como conferir que tudo continua de pé.

## 1. O que há aqui

```
TCC\                       (o repositório Lastrea: seção 8)
├── README.md              este mapa
├── CLAUDE.md              as regras para o Claude Code, que trabalha nesta pasta
├── verificar.py           confere o congelamento e roda os testes dos quatro níveis (seção 4)
├── codigo-base\           1. o experimento: o artefato e o laboratório, CONGELADO
├── extras\                2. ferramentas que só leem o que o experimento gravou
├── estudo\                3. cadernos que refazem as contas do texto com os dados reais
├── tcc14-fonte\           4. o texto: conteudo.txt -> build.py -> .docx
├── plataforma\            5. a Lastrea em uso: o chat (Open WebUI), a API e o painel do administrador
├── TCC_14_artigo_completo.docx e .pdf     o TCC atual (15 páginas)
├── TCC_14_com_glossario.docx e .pdf       o mesmo, com o glossário depois das referências
├── docs\                  o diário do projeto e os documentos de apoio
└── arquivo\               o que não se usa mais: pivôs e versões anteriores (nada foi apagado)
```

## 2. A arquitetura: o dado anda num sentido só

```
 4 sites públicos (Receita, FGC, Tesouro Direto, B3)
        |  os arquivos foram salvos em 11/10
        v
 codigo-base\   O EXPERIMENTO (congelado na tag protocolo-congelado: seção 8)
   base.py        o artefato:    landing -> bronze -> silver -> gold -> serving (busca, LLM, controles)
   avaliar.py     o laboratório: gabarito -> divisão -> tau na validação -> resultados no teste
   conferir.py    a conferência automática do gabarito, direto nos originais
   dados\         o que cada etapa gravou: landing\ bronze\ silver\ gold\ laboratorio\
        |  só leitura
        v
 extras\        AS FERRAMENTAS DE INSPEÇÃO
   exportar_linhagem.py    dados\ -> linhagem.json, conferindo 7 coisas antes de gravar
   explorar.py, conferir_gabarito.py, neo4j\    leem o linhagem.json
   gpu\                    lê dados\ e grava só em gpu\medicoes\
        |  só leitura
        v
 estudo\        OS CADERNOS: as contas do texto refeitas a partir do linhagem.json

 tcc14-fonte\   O TEXTO: conteudo.txt -> build.py -> TCC_14_*.docx
                os números vieram de codigo-base\dados\laboratorio\resultados_teste.json

 plataforma\    A LASTREA EM USO: importa o base.py e lê dados\gold (só leitura); grava só no próprio
                plataforma\dados\consultas.sqlite. O chat (Open WebUI) conversa com a API dela, e o
                administrador vê o estado da base em /admin.
```

Quatro regras dão forma ao repositório:

1. **Um sentido só.** Cada parte lê a de cima e nunca escreve nela. O `test_extras.py` e o `test_plataforma.py`
   conferem, byte a byte, que a pasta `dados` não mudou.
2. **Separação dentro do experimento.** A base (`base.py`) não lê o gabarito, e o laboratório (`avaliar.py`) não chama
   o LLM. O único valor que passa do laboratório para a base é o τ.
3. **Congelamento.** O `codigo-base` não muda desde a tag `protocolo-congelado`. Tudo o que veio depois (linhagem,
   scripts, Neo4j, GPU, cadernos, plataforma) mora fora dele, para não haver dúvida sobre qual código produziu os
   resultados.
4. **Cada parte se testa sozinha, sem o Ollama** (seção 4).

São as ideias da arquitetura medalhão aplicadas ao repositório inteiro: camadas lidas num sentido só, verificação em
cada passagem e o original preservado.

## 3. As etapas, na ordem em que rodaram

| # | Etapa | Comando (na pasta indicada) | Grava |
|---|---|---|---|
| 0 | autoteste, antes de tudo | `codigo-base> python test_base.py` | nada |
| 1 | ingerir as 4 fontes | `codigo-base> python base.py bronze ...`, uma vez por fonte (os 4 comandos estão no README do `codigo-base`) | `dados\bronze\manifesto.jsonl` e `paginas.jsonl` |
| 2 | unidades de conhecimento | `python base.py silver` | `dados\silver\unidades.jsonl` (112) |
| 3 | quarentena e índices | `python base.py gold` | `dados\gold\` (110 publicadas, 2 retidas, embeddings, índice) |
| 4 | gabarito | o Claude propôs; você conferiu (a mesa de 14/10, hoje `extras\conferir_gabarito.py`); `python conferir.py gabarito` conferiu nos originais | `dados\laboratorio\perguntas.jsonl` (106) |
| 5 | sorteio validação/teste | `python avaliar.py dividir` | `divisao.json` (32 + 74, com o hash do teste) |
| 6 | piloto | `python base.py responder --limite 20` e `python avaliar.py avaliar --conjunto piloto --tau 0.6` | `bronze\buscas.jsonl` e `respostas.jsonl` |
| 7 | rodada completa | `python base.py responder` (3,4 h) | as respostas de todas as 742 chamadas |
| 8 | calibrar τ | `python avaliar.py calibrar` (olha só a validação) | `laboratorio\tau.json` (τ = 0,4) |
| 9 | congelar | `git tag protocolo-congelado` | — |
| 10 | avaliar o teste, uma vez | `python avaliar.py avaliar --conjunto teste --tau 0.4` | `laboratorio\resultados_teste.json` |
| 11 | tempos | `python tempos.py` | — |
| 12 | linhagem | `extras> python exportar_linhagem.py` | `extras\linhagem.json` |
| 13 | texto | `tcc14-fonte> python build.py` (o passo a passo está no LEIA-ME de lá) | `TCC_14_*.docx` |

A mesma linhagem, com os arquivos reais, o que cada um lê e o comando que o gravou: `extras> python explorar.py etapas`.

**Nomes no texto e no código.** Desde a revisão de 17/10, o texto chama cada configuração pelo que ela usa. O
`codigo-base` (congelado), seus resultados e os cadernos de `estudo\` mantêm os códigos do experimento:

| No texto | No código | O que usa |
|---|---|---|
| LLM | B0 | o modelo sem a base |
| RAG | G0 | a base, com a resposta gulosa e sem controle |
| RAG+V | G1 | + validação estrutural (V1 formato, V2 citação existe, V3 valor no trecho citado) |
| RAG+C | A1 | + consistência: ao menos τ·5 das 5 amostras repetem o valor da gulosa |
| RAG+C+V | A3 | os dois controles: o artefato |

## 4. Os testes: o congelamento e quatro níveis

| Nível | Arquivo | O que confere | Precisa de |
|---|---|---|---|
| 0. o congelamento | `extras\conferir_congelamento.py` | o SHA-256 de cada arquivo do `codigo-base` contra o `extras\congelamento.json`: os 31 da tag `protocolo-congelado` e os 3 do teste; um arquivo mudado, apagado ou novo faz falhar (seção 8) | nada além do Python |
| 1. o artefato, com dublês | `codigo-base\test_base.py` | a normalização dos valores, cada camada e cada controle, com um LLM falso que planta alucinações conhecidas e um *embedder* falso | numpy |
| 2. os dados reais | `extras\test_extras.py` | recalcula, com as funções congeladas, a BM25, a RRF, o contexto e a mensagem das 106 perguntas e compara com o gravado; as contas do teste e a tipologia dos erros; os dois scripts de terminal; a carga do Neo4j e as 16 consultas; a medição da GPU, simulada; e que a pasta `dados` não mudou | numpy; o Neo4j é opcional |
| 3. as contas do texto | `estudo\0*.py` | refazem, a partir da linhagem, BM25, RRF, entropias, risco, revocação, AURC, *G*, permutação, *bootstrap* e a calibração do τ, e param se algum número divergir do oficial | numpy; matplotlib é opcional |
| 4. a plataforma | `plataforma\testes\test_plataforma.py` e `test_papel.py` | as 106 perguntas pelo pipeline da demonstração, com as respostas gravadas: o mesmo contexto, a mesma mensagem e a mesma decisão do experimento nas quatro combinações de controles; a chave da API; a API (resposta com fonte, "não encontrei" sem o valor barrado, streaming) e o painel do administrador; e o controle experimental do papel do valor, com os erros reais do TCC (escrito antes do controle, TDD) | numpy; fastapi e httpx para a parte da API |

`python verificar.py`, nesta pasta, roda os cinco em ordem, em cerca de 1 minuto, e para na primeira falha. Com
`--neo4j-senha SENHA`, o nível 2 confere também as consultas no Neo4j Desktop (com a instância iniciada).

O texto tem as suas checagens em `tcc14-fonte`: `medir.py` (as 15 páginas, pelo LibreOffice) e `conferir_citacoes.py`
(toda citação tem referência, e toda referência é citada).

**Dois nomes parecidos:** o `codigo-base\conferir.py` é a conferência **automática** do gabarito nos originais; o
`extras\conferir_gabarito.py` é a conferência **humana**, pergunta por pergunta.

## 5. O base.py por dentro

É um arquivo só, mas dividido por camada. As linhas não mudam, porque o arquivo está congelado.

| Linhas | Parte | O que faz | Funções principais |
|---|---|---|---|
| 1–74 | utilidades | ler e gravar JSONL, SHA-256, normalizar texto | `ler_jsonl`, `sha256_arquivo`, `normalizar` |
| 75–165 | Landing + Bronze | guarda o arquivo como veio, o manifesto e o texto bruto | `ingerir`, `ler_paginas` |
| 166–452 | Silver | um conector por formato; todos gravam a mesma unidade | `unidades_pdf_qa`, `unidades_pdf_artigos`, `unidades_html`, `partir`, `construir_silver` |
| 453–554 | Gold | quarentena, *embeddings* (só CPU) e publicação | `motivo_quarentena`, `montar_embedder`, `publicar_gold` |
| 555–650 | Serving 1: busca | BM25, densa, RRF e as unidades vizinhas | `Indice` (`bm25`, `densa`, `buscar`, `expandir`), `rrf` |
| 651–837 | Serving 2: resposta | a instrução, a chamada ao Ollama, a gulosa e as amostras | `mensagem`, `montar_chamada`, `responder`, `reproduzir` |
| 838–988 | Controles | valores normalizados, C1, C2 (V1 a V3) e a decisão | `valores`, `consistencia`, `entropia_semantica`, `validar`, `decidir` |
| 989–1099 | linha de comando | as etapas `bronze`, `silver`, `gold`, `perguntar`, `responder` e `reproduzir` | `main` |

Os outros arquivos do `codigo-base`: `avaliar.py` (julgar, métricas, *bootstrap*, dividir, calibrar, avaliar),
`selecao.py` (AURC, *G* e permutação), `grafico.py` (a Figura 2), `tempos.py` (os tempos e a Lei de Amdahl) e
`conferir.py` (a conferência automática).

## 6. docs\ e arquivo\

| Em `docs\` | O que é |
|---|---|
| `11_PIVO_BASE_DE_CONHECIMENTO.md` | o diário do projeto desde o pivô de 11/10: decisões, andamento e pendências |
| `12_NOTAS_PARA_O_TEXTO_FINAL.md` | as notas que sustentam o texto (CPU, reprodutibilidade, p074 e outras) |
| `glossaário_referencia.md` | as definições, com fonte, usadas no glossário |
| `Guia do TCC.pdf` | o guia do TCC |
| `Comandos\` | as suas anotações de comandos |

| Em `arquivo\` | O que foi |
|---|---|
| `codigo-grafo\` | o artefato das versões 12 e 13: o grafo de remissões normativas |
| `codigo-referencia\` | o código de referência das versões até a 11 |
| `tcc12-fonte\`, `tcc13-fonte\`, `TCC_12_*`, `TCC_13_*` | as versões 12 e 13 do texto |
| `07_...` a `10_...`, `guia-execucao-pratica.md`, `revisao-artigo-tcc.md` | planos, guias e revisões das versões anteriores |
| `explorador-html\` | o explorador em página (16/10), trocado pelo `extras\explorar.py` |

## 7. Comandos de todo dia

```powershell
C:\venvs\tcc\Scripts\Activate.ps1
cd "...\TCC"
python verificar.py                              # tudo de pé?
cd extras
python explorar.py pergunta p104                 # o caminho completo de uma pergunta
python conferir_gabarito.py --conferente daniel  # a conferência humana do gabarito
cd ..
python -m plataforma.servico                     # a API da Lastrea (o chat: plataforma\interface_usuario)
python -m plataforma.servico --reproducao        # ou, sem o Ollama, com as respostas gravadas
# com a API no ar: o painel do administrador em http://127.0.0.1:8000/admin (com a chave da API)
```

## 8. O repositório

O Git deste projeto é o **github.com/Martonidaz/Lastrea** (privado, ramo `main`). Ele começa do estado da pasta
TCC em 18/10/2026. A história anterior, com o congelamento do protocolo, continua no repositório Faculdade, onde
o TCC morou até essa data: a tag `protocolo-congelado` aponta para o commit `d14863c` de lá (15/10, 23:15).

**A tag fica só no disco (e no OneDrive).** O GitHub recusa o histórico dela, que tem três `.zip` de outra
disciplina acima de 100 MB, e tirá-los de lá mudaria o hash `d14863c`, que os documentos de 15/10 citam. Por isso a
prova do congelamento mora também aqui: em 19/10, cada arquivo do `codigo-base` na tag foi comparado com o deste
repositório pelo hash do Git, e os 31 batem (15 depois de trocar CRLF por LF, porque o Git do Windows guardou no
Faculdade os arquivos de texto com LF). Os 3 que não estão na tag são os do teste, gerados depois dela. O
resultado, com o SHA-256 de cada arquivo, está em `extras\congelamento.json`, e o nível 0 do `verificar.py` o
confere a cada rodada. Para refazer a comparação com a própria tag:
`python extras\conferir_congelamento.py --faculdade "<a pasta do repositório Faculdade>"`.

**Quem escreve no repositório.** O Daniel e o Claude Code, nesta pasta; o chat do Claude, pelo GitHub. Por isso: `git pull` antes de mexer e
`git push` depois, com `python verificar.py` em "tudo ok" antes de cada push.

Ficam fora do Git (`.gitignore`): os segredos (`.env`), o registro de consultas (`plataforma\dados\`, que tem
e-mails e perguntas), os pacotes para instalar sem internet (`plataforma\pacotes\`, baixáveis de novo) e os
caches do Python. O `.gitattributes` desliga a conversão de fim de linha: cada arquivo vai para o Git byte a
byte, como está nesta pasta: o manifesto da bronze guarda o SHA-256 de cada original, e um fim de linha
trocado mudaria o hash.
