# Lastrea

**Lastrea** é a plataforma de qualidade de dados construída no TCC **Lastrea: Plataforma de Qualidade de Dados com
Rastreabilidade da Fonte à Resposta de um Modelo de Linguagem** (Daniel Marton Barbosa, Engenharia de Computação,
2026). Ela registra a **linhagem** de cada dado, da fonte à resposta de um modelo de linguagem (LLM) local, e o
submete a **portões de qualidade** em cada camada da arquitetura medalhão. Com isso, o engenheiro de dados vê no
painel **o que** perdeu qualidade, **quando** e **em que etapa**. O nome vem de *lastrear*, dar lastro: sem lastro numa
fonte, a resposta vira "Não encontrei".

As regras de negócio de uma corretora **fictícia** são o **domínio de aplicação**, e não o objeto da pesquisa: só as
fontes, a política, os tipos de valor e o gabarito dependem dele. As fontes são públicas e reais (Receita Federal,
FGC, Tesouro Direto e B3); nenhum dado de empresa entra aqui.

## Onde o projeto está (07/11/2026)

| O quê | Situação |
|---|---|
| O texto e a documentação | **entregues** à banca em 06/11/2026, às 23h55 (o TCC 24): `academico/texto/TCC_24.pdf` (30 páginas, sem glossário) |
| O foco agora | entender o TCC para a defesa, organizar o repositório e melhorar o painel do administrador |
| O estudo 2 (o portão do papel do valor em perguntas novas) | **trabalho futuro** (decisão de 06/11): o protocolo está aprovado e as perguntas geradas, mas a rodada não acontece antes da defesa |
| Os ramos | `main`: o que foi entregue; `tcc18-plataforma`: o ramo de trabalho, que chega ao `main` por *pull request*; `tcc16-objetividade`: guardado, é onde o estudo 2 rodaria |

## Por onde começar

| Quero... | Vá para |
|---|---|
| ler o TCC | `academico/texto/TCC_24.pdf`; as versões anteriores (15 a 23) estão em `academico/texto/`, e o guia do texto, em `academico/texto/LEIA-ME.md` |
| estudar para a defesa | o **Guia de estudo do TCC 24** (no Claude Docs: cada seção explicada, as contas à mão e as perguntas da banca) e as contas em `academico/pesquisa/contas/EQUACOES.md` |
| instalar tudo num computador novo | a seção 4 deste arquivo |
| pôr a Lastrea de pé (o chat, a API e o painel) | `operacao/LEIA-ME.md` (os cinco passos) |
| ver o sistema por dentro | o painel, em `http://127.0.0.1:8000/admin` (o passo 5 o abre) |
| achar no código o que o texto diz | a seção 3 deste arquivo |
| saber o que está pronto e o que falta | `academico/docs/13_ONDE_ESTAMOS.md` |
| saber por que cada decisão foi tomada | o diário, `academico/docs/11_PIVO_BASE_DE_CONHECIMENTO.md`, e as decisões de arquitetura, `academico/docs/adr/` |
| ver como o trabalho evoluiu | `academico/historico/` (as versões antigas do texto, do código e dos guias) |

## 1. As pastas: na raiz, o que a plataforma precisa para funcionar; em `academico/`, o resto

**Desde 18/11/2026** (pedido do Daniel), a raiz guarda só o que a Lastrea precisa para rodar e ser conferida: a
plataforma, o código e os dados congelados que ela chama, a política do domínio, os passos que a sobem e os testes
(o `verificar.py` é a regra de cada commit, e a API lê o `testes/congelamento.json` na subida). O texto do TCC, os
documentos, os cadernos das contas, o estudo 2, as ferramentas avulsas e o histórico foram para `academico/`, com as
mesmas subpastas e os mesmos arquivos (`git mv`: o Git guarda a história de cada um). A tabela dos nomes antigos e
novos está na seção 8.

```
Lastrea/
├── README.md · requirements.txt · .gitignore · .gitattributes
├── plataforma/                A LASTREA, independente do domínio (o pacote Python)
│   ├── camadas/               a arquitetura medalhão: Landing → Bronze → Silver → Gold; lakehouse/ e recaptura/
│   ├── portoes/
│   │   ├── dados.py           os portões das camadas: SHA-256, esquema, ids únicos, proveniência, reconciliação
│   │   └── entrega/           os portões da resposta do LLM: V (validação), C (consistência) e P (papel do valor)
│   ├── linhagem/              o quê, quando e onde: o registro das consultas, a linhagem do experimento
│   ├── observabilidade/       eventos, métricas, alertas e as avaliações 👍/👎
│   ├── diagnostico/           o catálogo de falhas: causa provável, sugestão e a ordem de correção
│   ├── governanca/            a ficha das fontes, a LGPD, a retenção, a auditoria e o acesso
│   ├── servico/               a Serving: a busca híbrida, o modelo, o caminho de uma resposta e a fila
│   ├── api/ · chat/ · painel/ as interfaces: para outros sistemas, para quem pergunta e para o engenheiro de dados
│   └── configuracao.py · congelado.py · contratos.py
├── pesquisa/estudo1/          O EXPERIMENTO, CONGELADO (nunca muda): o código que a plataforma importa e os dados
├── dominio/corretora/         o que muda ao trocar de domínio: a política de dados e a Selic
├── operacao/                  SUBIR A LASTREA: os cinco passos (1_preparar a 5_abrir) e o 6_compartilhar
├── testes/                    todas as conferências: python testes/verificar.py
└── academico/                 O QUE NÃO É PRECISO PARA A PLATAFORMA FUNCIONAR (academico/LEIA-ME.md)
    ├── texto/                 o TCC 24 (e os anteriores), em .pdf e .docx, e a fonte que os gera
    ├── docs/                  o diário, as propostas, as decisões (adr/) e onde estamos
    ├── pesquisa/
    │   ├── contas/            as equações à mão (EQUACOES.md) e os cadernos que refazem cada número
    │   └── estudo2/           o estudo 2, pré-registrado (trabalho futuro)
    ├── ferramentas/           avulsas: a simulação da fila, a GPU, o Neo4j e o fluxograma
    └── historico/             o que não se usa mais; nada foi apagado
```

| Pasta | O que é | Você roda alguma coisa aqui? | Explicação de cada arquivo |
|---|---|---|---|
| `plataforma/` | a plataforma: camadas, portões, linhagem, observabilidade, diagnóstico, governança, Serving e as interfaces | nada direto: quem sobe são os passos de `operacao/` | `plataforma/LEIA-ME.md` |
| `pesquisa/estudo1/` | o código e os dados que produziram os resultados do TCC; a plataforma importa as funções dele e lê a Gold e a gravação | não: só se lê (o `verificar` roda o autoteste dele) | a seção 6 deste arquivo |
| `dominio/corretora/` | a política de dados (donos, recortes, vigências, retenção, limites dos alertas) e a Selic pela API do Banco Central | `python dominio/corretora/selic/selic.py atualizar` | `dominio/corretora/LEIA-ME.md` |
| `operacao/` | os cinco passos que sobem a Lastrea, cada um com um LEIA-ME | os cinco, em ordem | `operacao/LEIA-ME.md` |
| `testes/` | as conferências, do congelamento ao painel | `python testes/verificar.py` | `testes/LEIA-ME.md` |
| `academico/texto/` | o documento entregue e a fonte dele | `python build.py`, na `academico/texto/fonte` | `academico/texto/LEIA-ME.md` |
| `academico/docs/` | o diário (doc 11), as notas do texto (12), onde estamos (13), as propostas (22 e 24), a fila e o frescor (25), o Fluxo 3D (31 a 33), as decisões (`adr/`) | não | `academico/docs/LEIA-ME.md` |
| `academico/pesquisa/contas/` | 7 cadernos (`.ipynb`) e o `EQUACOES.md` | os cadernos, no VS Code | `academico/pesquisa/contas/LEIA-ME.md` |
| `academico/pesquisa/estudo2/` | o protocolo pré-registrado, as perguntas novas geradas e o script da rodada | não, por enquanto (trabalho futuro) | `academico/pesquisa/estudo2/LEIA-ME.md` |
| `academico/ferramentas/` | a simulação da fila, a medição da GPU, o grafo no Neo4j e o fluxograma | cada uma diz como | `academico/ferramentas/LEIA-ME.md` |
| `academico/historico/` | as versões anteriores do texto, do código e dos guias da raiz | não | `academico/historico/LEIA-ME.md` |

Ficam **fora do Git**, e por isso não aparecem no GitHub: os segredos (`plataforma/.env` e `plataforma/chat/.env`), o
registro das consultas (`plataforma/dados/`, com e-mails e perguntas), os pacotes baixados (`pacotes/`), o ambiente
Python (`venv/`), a saída do build do texto e o ambiente do chat (em `%LOCALAPPDATA%\tcc-open-webui`).

## 2. Como tudo se conecta

O dado anda num sentido só, de cima para baixo. Cada parte lê a de cima e nunca escreve nela:

```
 4 sites públicos (Receita, FGC, Tesouro Direto, B3), salvos em 11/10/2026
        │
        ▼
 pesquisa/estudo1/  ── O EXPERIMENTO (congelado) ──────────────────────────────────────────────────────────
   base.py        a plataforma como foi medida: Landing → Bronze → Silver → Gold → Serving (busca, modelo, portões)
   avaliar.py     o laboratório: gabarito → divisão → τ na validação → resultado no teste
   dados/         o que cada etapa gravou: landing/ bronze/ silver/ gold/ laboratorio/
        │                                   │                                    │
        │ os números do teste               │ a Gold (só leitura)                │ tudo (só leitura)
        ▼                                   ▼                                    ▼
 academico/texto/  O TEXTO           plataforma/  A LASTREA EM USO              plataforma/linhagem/
   conteudo.txt → build.py →         chat (Open WebUI, porta 3000)            exportar_linhagem.py → linhagem.json
   TCC_24.docx e .pdf                  → API (porta 8000) → fila                  │
   os números vêm de                   → busca → modelo → portões                 ├──► academico/pesquisa/contas/ (os cadernos)
   resultados_teste.json             painel do administrador (/admin) ◄───────────┼──► o painel: a base e o experimento
                                       grava só em plataforma/dados/              └──► academico/ferramentas/neo4j (o grafo)

 testes/  confere tudo isso, do congelamento ao painel: python testes/verificar.py → "tudo ok"
```

**O caminho de uma pergunta**, do chat à resposta: o chat manda a pergunta à API; a consulta entra na fila (a mais
leve primeiro, com envelhecimento); a busca híbrida (BM25 + densa, fundidas pela RRF) devolve os trechos; os cinco
primeiros viram o contexto; o modelo responde (a gulosa, com temperatura 0); a validação confere o formato (V1), se o
trecho citado existe (V2) e se o valor está nele (V3); se ela aprovou, cinco amostras medem a consistência (C); se tudo
passou, o usuário recebe o valor com a fonte, e senão "Não encontrei". Cada passo fica no registro, e o painel o
mostra.

## 3. Cada seção do TCC 24 no repositório

| Seção do TCC 24 | O que ela diz | No código | Nos dados | Para estudar |
|---|---|---|---|---|
| Resumo, 1 e 1.1 | o problema, a pergunta, os objetivos e as hipóteses H1 e H2 | — | — | `academico/pesquisa/contas/01` |
| 2.1 Qualidade de Dados | dimensões, restrições declarativas, quarentena, reconciliação | `plataforma/portoes/dados.py` | `pesquisa/estudo1/dados/gold/` (a quarentena) | `academico/pesquisa/contas/04` |
| 2.2 Arquitetura de Dados e DataOps (Figura 2) | o medalhão, o lakehouse, o ciclo de DataOps | `plataforma/camadas/` | `landing/`, `bronze/`, `silver/`, `gold/` | `academico/pesquisa/contas/04` |
| 2.3 Linhagem, Observabilidade e Governança | o PROV (entidade, atividade, agente) | `plataforma/linhagem/`, `observabilidade/`, `governanca/` | `plataforma/linhagem/linhagem.json` | — |
| 2.4 O LLM como Fonte de Dados Não Confiável (Figura 3, Quadro 1, Equação 1) | gulosa e temperatura, alucinação, RAG, BM25, busca densa, RRF | `plataforma/servico/busca/` (`bm25.py`, `densa.py`, `hibrida_rrf.py`) | `bronze/buscas.jsonl` | `academico/pesquisa/contas/02`; `EQUACOES.md` §1 |
| 2.5 Consistência e Entropia Semântica (Quadro 2, Equações 2 a 4) | a entropia de Shannon, a semântica e o escore *s* | `plataforma/portoes/entrega/consistencia.py` | `bronze/respostas.jsonl` | `academico/pesquisa/contas/03`; `EQUACOES.md` §2 |
| 2.6 Métricas de Avaliação (Quadros 3 e 4, Equações 5 a 7) | P, R, F1, risco, AURC, *G*, custo, *bootstrap*, IC e *p* | `pesquisa/estudo1/avaliar.py` e `selecao.py` | `laboratorio/resultados_teste.json` | `academico/pesquisa/contas/05`; `EQUACOES.md` §3 a §5 |
| 2.7 Trabalhos Relacionados (Quadro 5) | plataformas de dados, barreiras de LLM e a Lastrea | — | — | `academico/docs/17_REFERENCIAS_DE_MERCADO.md` |
| 3.1 Delineamento e Requisitos | a DSR e os requisitos | — | — | `academico/docs/24_PROPOSTA_TCC18.md` |
| 3.2 A Plataforma Lastrea (Quadros 6 e 7, Figura 4) | os registros, os portões, a linhagem de uma resposta barrada | `plataforma/` inteira; a fila em `plataforma/servico/fila.py` | `plataforma/dados/` (o registro, fora do Git) | `plataforma/LEIA-ME.md` |
| 3.3 A Instanciação no Domínio | as 4 fontes, as 112 unidades, as 106 perguntas | `dominio/corretora/`; `pesquisa/estudo1/base.py` | `laboratorio/perguntas.jsonl`, `divisao.json` | `academico/pesquisa/contas/01` e `04` |
| 3.4 Ambiente de Execução e Reprodutibilidade | só CPU, o modelo quantizado, a semente e a ordem fixa | `pesquisa/estudo1/tempos.py`; `academico/ferramentas/gpu/` | os tempos em `bronze/respostas.jsonl` | `EQUACOES.md` §6 |
| 3.5 Desenho das Avaliações (Quadro 8, Equação 8) | as 5 configurações, o τ, H1 e H2, o tamanho da amostra | `avaliar.py` (`calibrar`, `avaliar`) | `laboratorio/tau.json` | `academico/pesquisa/contas/05` e `06` |
| 4.1 Rastreabilidade (Figura 5) | a cadeia completa e a origem dos 24 erros | `plataforma/linhagem/rastreabilidade.py` | `plataforma/linhagem/rastreabilidade.json` | `python plataforma/linhagem/explorar.py pergunta p076` |
| 4.2 Portões da Entrega (Tabelas 1 e 2, Figura 6) | risco 0,453 → 0,375; H1 sustentada; *G* = 0,05 | `avaliar.py`, `selecao.py`; `academico/texto/fonte/fig/figura3.py` | `laboratorio/resultados_teste.json`; o piloto, no doc 12 | `EQUACOES.md` §4 e §5 |
| 4.3 Discussão | o custo, o erro sistemático, o portão do papel do valor | `plataforma/portoes/entrega/papel.py` (o protótipo) | `plataforma/linhagem/linhagem.json` | `academico/pesquisa/contas/07` |
| 4.4 Limitações (Quadro 9) | as ameaças à validade | — | — | `academico/pesquisa/contas/06` |
| 5 Considerações Finais | as contribuições e a continuidade | `plataforma/` (a Lastrea em uso) | — | — |

**Os números do piloto têm três registros, e o texto usa um só.** O texto usa o doc 12, nota 4: o piloto julgado com
a regra do juiz de 14/10, com τ = 0,6, e Δ = −0,06. O `pesquisa/estudo1/dados/laboratorio/resultados_piloto.json`
foi gravado antes dessa regra (dá Δ = 0,00) e fica como registro do que rodou em 13/10. O `linhagem.json`
(`resumo.piloto`) recalcula o piloto pelas funções de hoje e pode diferir em uma resposta. Na dúvida, vale o doc 12.

## 4. Instalar, uma vez, num computador novo (Windows)

**O que precisa estar instalado:** Python 3.13 (marque "Add python.exe to PATH"), Git, Ollama (ollama.com/download) e
uns 12 GB livres. Opcionais: o VS Code com as extensões Python e Jupyter (os cadernos), o LibreOffice (contar as
páginas do texto) e o Neo4j Desktop (a linhagem em grafo).

```powershell
git clone https://github.com/Martonidaz/Lastrea.git C:\Lastrea      # na primeira vez; depois, só "git pull"
cd C:\Lastrea
python -m venv --prompt lastrea venv              # o ambiente Python, dentro do repositório (fora do Git)
venv\Scripts\Activate.ps1                         # o terminal passa a mostrar (lastrea) no começo da linha
python -m pip install -r requirements.txt         # tudo: a plataforma, o experimento, os cadernos e o texto
ollama pull qwen2.5:3b                            # o modelo que responde (~1,9 GB)
ollama pull bge-m3                                # o modelo da busca densa (~1,2 GB)
python testes\verificar.py                        # 3 a 5 min, sem o Ollama: tem de terminar em "tudo ok"
```

- **Por que `python -m pip`, e não só `pip`:** garante o pip do Python ativo (o do `venv`); um `pip` solto pode ser o
  de outro Python e instalar no lugar errado.
- **Se o Windows recusar o `Activate.ps1`:** rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (só
  para o seu usuário; não use `Unrestricted`).
- **Por que esses dois modelos e nenhum outro:** são os do experimento congelado; outro modelo daria outras respostas,
  e o sistema deixaria de ser o que o TCC mediu.
- **Fora do Git, ao trocar de computador:** os dois `.env` (a chave da API e o segredo das sessões do chat) e a pasta
  `plataforma/dados/` (o registro das consultas). O passo 1 cria os `.env` na primeira vez.

**Depois, para subir:** os cinco passos de `operacao/LEIA-ME.md`. O guia completo de antes (a rede local, a internet,
o estudo 2, os problemas comuns) ficou em `academico/historico/raiz/COMO_EXECUTAR.md`.

```powershell
python operacao\1_preparar\preparar.py            # 1. as bibliotecas e as chaves
python operacao\2_ollama\conferir_ollama.py       # 2. o Ollama e os modelos
python operacao\3_api\subir_api.py                # 3. a API (fica aberta; --reproducao: sem o Ollama)
python operacao\4_chat\subir_chat.py              # 4. o chat (fica aberto)
python operacao\5_abrir\abrir_navegador.py        # 5. o navegador no chat e no painel
python -m plataforma.governanca.acesso.senha      # "esqueci a senha" do chat
```

## 5. As regras do repositório

1. **O experimento está congelado.** Nada muda em `pesquisa/estudo1/` (código, instrução, modelo, busca, τ, dados),
   nenhum arquivo é acrescentado ali, e o experimento não roda de novo (`base.py responder`, `avaliar.py avaliar`). O
   nível 0 do `testes/verificar.py` confere o SHA-256 de cada arquivo contra o `testes/congelamento.json`.
2. **Os números do texto** vêm de `pesquisa/estudo1/dados/laboratorio/resultados_teste.json` (o teste) e do doc 12 (o
   piloto). Os cadernos de `academico/pesquisa/contas/` refazem as contas e param (`assert`) se algum número divergir.
3. **O sistema decide igual ao experimento:** o `testes/test_sistema.py` confere, nas 106 perguntas. Mudar a
   `plataforma/` pede um teste antes, e esse não pode quebrar.
4. **O texto tem uma fonte só:** o `academico/texto/fonte/conteudo.txt`. O `.docx` e o `.pdf` são gerados (`academico/texto/LEIA-ME.md`) e
   nunca editados à mão. No máximo 30 páginas, do título às referências, sem glossário.
5. **Um sentido só.** Cada parte lê a de cima e nunca escreve nela. Dentro do experimento, a base (`base.py`) não lê o
   gabarito, e o laboratório (`avaliar.py`) não chama o modelo; o único valor que passa de um para o outro é o τ.
6. **Segredos fora do Git** (`.env`, `plataforma/dados/`, `pacotes/`), e a organização é fictícia: nenhum dado de
   empresa.
7. **Antes de cada push:** `python testes/verificar.py` em "tudo ok" e `git status` sem segredo. Comece com `git pull`
   (o chat do Claude também faz commits) e termine com `git push`.

São as ideias da arquitetura medalhão aplicadas ao repositório inteiro: camadas lidas num sentido só, verificação em
cada passagem e o original preservado.

## 6. O experimento congelado (`pesquisa/estudo1/`)

| Arquivo | O que é |
|---|---|
| `base.py` | a plataforma como foi medida, por camada: ingestão (Landing e Bronze), unidades (Silver), quarentena e índice (Gold), busca, resposta e portões; a `plataforma/` importa as funções dele (`plataforma/congelado.py`) |
| `avaliar.py` | o laboratório: julgar contra o gabarito, métricas, *bootstrap*, dividir, calibrar o τ, avaliar o teste |
| `selecao.py` | a predição seletiva: AURC, *G* e o teste de permutação |
| `conferir.py` | a conferência **automática** do gabarito, nos originais da Landing (a humana é a `plataforma/linhagem/conferir_gabarito.py`) |
| `grafico.py` · `tempos.py` | a figura de risco e cobertura de 15/10 e os tempos da rodada (o `tempos.py` pode rodar: só lê) |
| `test_base.py` | o autoteste, com um LLM falso que planta alucinações conhecidas (o nível 1 do `verificar`) |
| `dados/landing/` | os 4 arquivos como vieram dos sites |
| `dados/bronze/` | o manifesto (com o SHA-256), o texto bruto e toda busca e resposta do modelo |
| `dados/silver/` · `dados/gold/` | as 112 unidades; as 110 publicadas, as 2 da quarentena, os vetores e o índice |
| `dados/laboratorio/` | o gabarito (106 perguntas), a divisão (32 de validação, 74 de teste), o τ e os resultados |

**Nomes no texto e no código.** O texto chama cada configuração pelo que ela usa; o código congelado e os resultados
mantêm os códigos do experimento:

| No texto | No código | O que usa |
|---|---|---|
| LLM | B0 | o modelo sem a base |
| RAG | G0 | a base, com a resposta gulosa e sem portão |
| RAG+V | G1 | + validação (V1 formato, V2 o trecho citado existe, V3 o valor está no trecho) |
| RAG+C | A1 | + consistência: ao menos τ × 5 das 5 amostras repetem o valor da gulosa |
| RAG+C+V | A3 | os dois portões |

## 7. O repositório e os ramos

O Git é o **github.com/Martonidaz/Lastrea** (privado). Ele começa do estado da pasta TCC em 18/10/2026; a história
anterior, com o congelamento do protocolo, continua no repositório Faculdade, onde a tag `protocolo-congelado` aponta
para o commit `d14863c` (15/10, 23h15). **A tag fica só no disco:** o GitHub recusa o histórico dela (três `.zip` de
outra disciplina acima de 100 MB). Por isso a prova do congelamento mora também aqui: em 19/10, os 31 arquivos do
experimento na tag foram comparados com os deste repositório, e o SHA-256 de cada um está em `testes/congelamento.json`.
Para refazer: `python testes/conferir_congelamento.py --faculdade "<a pasta do repositório Faculdade>"`.

| Ramo | O que tem |
|---|---|
| `main` | o TCC 24 entregue e a árvore pelos conceitos (PR #19, de 07/11); recebe o `tcc18-plataforma` por *pull request* a cada lote terminado com o `verificar` em "tudo ok" |
| `tcc18-plataforma` | o ramo de trabalho |
| `tcc16-objetividade` | guardado: as pastas onde o protocolo do estudo 2 as congelou (`experimento/`, `experimento2/`, `sistema/`) |

O TCC 15 impresso fica na tag `tcc15-impresso` (commit `4a78c55`).

**Quem escreve:** o Daniel e o Claude Code, na pasta `C:\Lastrea`; o chat do Claude, pelo GitHub. O `.gitattributes`
desliga a conversão de fim de linha: cada arquivo vai para o Git byte a byte, porque o manifesto da Bronze guarda o
SHA-256 de cada original, e um fim de linha trocado mudaria o hash.

## 8. O que saiu da raiz em 07/11/2026

Os guias e os scripts que ficavam na raiz foram para `academico/historico/raiz/`, sem mudar uma linha: o `CLAUDE.md` (as
instruções do Claude Code), o `COMECE_AQUI.md` (o mapa de uma página), o `COMO_EXECUTAR.md` (o passo a passo
completo), o `CONTEXT.md` (os nomes e os números, com a fonte de cada um) e os dez `_rodar_estudo2*` (os scripts e os
logs da preparação do estudo 2, de 26/10). O que ainda vale de cada um está neste README. Os documentos numerados de
`academico/docs/` guardam os caminhos de quando foram escritos: são o registro.

## 9. A reorganização de 18/11/2026: os nomes antigos e os novos

O que não é preciso para a plataforma funcionar saiu da raiz e foi para `academico/`, com `git mv` (o Git guarda a
história de cada arquivo; nenhum byte mudou). O `pesquisa/estudo1/` ficou no lugar: é código e dados que a plataforma
usa, e o nível 0 do `verificar` confere o SHA-256 de cada arquivo.

| Antes | Agora |
|---|---|
| `docs/` | `academico/docs/` |
| `texto/` | `academico/texto/` |
| `historico/` | `academico/historico/` |
| `pesquisa/contas/` | `academico/pesquisa/contas/` |
| `pesquisa/estudo2/` | `academico/pesquisa/estudo2/` |
| `operacao/ferramentas/` | `academico/ferramentas/` |

**O TCC 24 entregue cita dois caminhos de antes:** `pesquisa/contas/EQUACOES.md` (hoje
`academico/pesquisa/contas/EQUACOES.md`) e `operacao/ferramentas/fila/simulacao.json` (hoje
`academico/ferramentas/fila/simulacao.json`). O texto entregue não muda; esta tabela é a ponte. Os documentos
numerados de `academico/docs/` e o `academico/historico/` também guardam os caminhos de quando foram escritos.
