# Proteja o estudo 2, depois arrume a casa

**Data:** 27/10/2026 · **Ramo revisado:** `tcc16-objetividade`, commit `43bd67b` · **Para:** Daniel, que aprova lote
por lote · **Base:** cinco revisões feitas só lendo o repositório (nenhum arquivo foi alterado). Este relatório também
não altera nada.

**De onde vem cada achado.** Entre colchetes está a nota e o número do achado lá dentro:
[SIS] `codigo_sistema.md` · [FER] `codigo_ferramentas_testes.md` · [DOC] `documentacao.md` ·
[ARQ] `arquitetura_dominio.md` · [SEG] `seguranca_operacao.md`. Exemplo: [FER 1] é o achado 1 da nota de ferramentas.

**Palavras deste relatório que talvez sejam novas**

| Palavra | O que quer dizer aqui |
|---|---|
| fecho de importação | todos os arquivos que um programa carrega, direta ou indiretamente, quando roda |
| *digest* | a "impressão digital" (um hash) de um modelo no Ollama; muda se o arquivo do modelo mudar |
| *pre-flight* | uma conferência automática feita logo antes de rodar algo, que recusa a rodada se algo estiver fora do lugar |
| teste dourado (*golden*) | um arquivo de saída guardado; o teste falha se a saída nova for diferente dele |
| 500 | o código HTTP de "erro interno do servidor": a tela quebra em vez de mostrar uma mensagem |
| `VACUUM` | comando do SQLite que reescreve o arquivo e apaga de fato os bytes das linhas removidas |
| ADR | *Architecture Decision Record*: uma página curta por decisão (contexto, decisão, consequências) |
| P / M / G | esforço: P até 1 h; M meio dia; G mais de um dia |

> **Aviso sobre os nomes.** Você pediu os achados numerados como A1, A2… Mas "A1" também é o código da configuração
> RAG+C no experimento. Aqui, **A1 sempre quer dizer "achado A1"**. Para a gravidade Crítica uso **CR1, CR2…**, porque
> "C1" já é o nome antigo da consistência no código. Esse choque de nomes é, ele mesmo, um dos achados (A8).

---

## 1. Resumo

O projeto está saudável no que importa para a banca. O caminho de resposta chama o código congelado. A equivalência
com o experimento está provada nas 106 perguntas e nas 4 combinações de controles. Os números do teste batem com o
`resultados_teste.json`. O painel tem uma segurança cuidadosa, e nenhum segredo entrou no Git. Os problemas estão nas
bordas: no registro do estudo 2, numa documentação que ficou no TCC 15 e em promessas de privacidade maiores do que o
código cumpre. **Os três riscos que mais importam até 17/11:**
**(1)** o congelamento do estudo 2 não cobre 12 arquivos que a rodada usa, nem o ambiente (versões, *digest*), e os
dados do estudo 2 não estão no Git: isso só tem conserto antes de 02/11;
**(2)** a defesa: documentos que apontam o TCC 15, uma explicação errada da p074 no roteiro da demonstração e
vocabulário antigo no painel e no explorador;
**(3)** a LGPD: os dados das pessoas ficam numa pasta do OneDrive, e "apagar" não alcança o chat, as cópias nem os logs.

---

## 2. Antes da rodada do estudo 2 (até 01/11)

Tudo aqui pode ser feito **sem tocar nenhum arquivo congelado**. A regra é: o que falta registrar vai para arquivos
novos fora de `experimento/`, e cada reforço vira uma linha na **seção 9 do `PROTOCOLO.md`** (como reforço do
registro, não como desvio de método [ARQ P01]).

| # | O que ameaça o estudo 2 | Evidência | Correção (sem tocar congelados) | Quem | Até |
|---|---|---|---|---|---|
| E1 | **O congelamento não cobre tudo o que decide a rodada.** O `avaliar2.py` carrega 18 arquivos; 12 de `sistema/` não estão em nenhum congelamento | Os 12: `sistema/__init__.py`, `configuracao.py`, `camadas.py`, `busca/__init__.py`, `busca/bm25.py`, `busca/densa.py`, `busca/hibrida_rrf.py`, `controles/__init__.py`, `controles/consistencia.py`, `modelos/__init__.py`, `modelos/ollama.py`, `resposta/__init__.py` [ARQ 0.1, P01] | Criar `testes/congelamento_fecho_estudo2.json` com o SHA-256 dos 12 e um teste no nível 4 que recalcula o fecho e falha se aparecer arquivo de `sistema/` fora dos congelamentos. Commit **antes do selo** | Claude Code | 31/10 |
| E2 | **O `sistema/.env` e as variáveis `LASTREA_*` mudam a rodada sem mudar nenhum arquivo.** Um `LASTREA_MODELO`, `LASTREA_EMBED` ou `LASTREA_SO_CPU=false` esquecido troca o modelo ou a CPU | `configuracao.carregar()` lê o `sistema/.env` (fora do Git) [ARQ P01]; `avaliar2.py:31-32` usa `setdefault`, que mantém o valor que já estiver no terminal [FER 14] | *Pre-flight* que recusa a rodada se `carregar()` não devolver `qwen2.5:3b`, `bge-m3`, `so_cpu=True`, `codigo=experimento` e `dados=experimento/dados`, ou se o `.env` tiver `LASTREA_*`/`PLATAFORMA_*` além da chave. À mão, no PowerShell: `$env:LASTREA_CODIGO` e `$env:LASTREA_DADOS` vazios | Claude Code (script); Daniel (conferir) | 31/10 |
| E3 | **O ambiente da rodada não fica registrado.** O protocolo pede a versão do Ollama "em cada arquivo gerado", e o `respostas.jsonl` não a grava | `PROTOCOLO.md` §2; o `meta` do `avaliar2.py` tem selo, modelo, *digest* do LLM, τ, `so_cpu`, SHA do `avaliar2.py` e início, mas não tem versão do Ollama, modelo de embeddings e *digest* dele, Python, NumPy, nem SHA do fecho [ARQ P02] | Script à parte (sugestão: `ferramentas/estudo2/ambiente.py`) rodado **logo antes** do `responder`. Ele grava `experimento2/ambiente_rodada.json` com: `/api/version`; *digests* de `qwen2.5:3b` e `bge-m3`; versões do Python, NumPy e SciPy (`pip freeze`); commit; SHA-256 do fecho; `ollama ps` vazio; porta 8000 livre. Commit junto com o `respostas.jsonl` | Claude Code (script); Daniel (rodar) | script 31/10; rodar 02/11 |
| E4 | **Os dados do estudo 2 não estão no Git**, embora o protocolo diga "cada passo registrado no Git" | `git ls-files experimento2` mostra só os 5 arquivos de código e protocolo. Ficam só no notebook: `candidatas.jsonl`, `filtradas.jsonl`, `segundo_estudo1.jsonl`, `segundo_estudo2.jsonl` e os `*.diario.jsonl` (`PROTOCOLO.md` §5, L63) [DOC A10] | Commit agora: "estudo 2: candidatas e 2º conferente (parte 5)". Não há dado pessoal. Novo commit com as decisões da conferência, antes do selo. Se houver motivo para não versionar, registrar o SHA-256 de cada arquivo | Daniel (no notebook) | **hoje ou amanhã** |
| E5 | **O script que gerou as 214 candidatas não existe no repositório** | `COMO_EXECUTAR.md:194` e o doc 11 citam `_rodar_estudo2_parte5.ps1` e `_parte4.ps1`; não estão no Git nem no histórico [DOC A9, SEG A20] | Versionar em `ferramentas/estudo2/` (dentro de `experimento2/` não pode: o `congelamento.json` não muda) ou escrever no doc 11 a sequência exata de comandos que ele rodou | Daniel (tem o arquivo) + Claude Code | 29/10 |
| E6 | **O `selar` sorteia menos perguntas sem avisar** se faltarem aprovadas | `estudo2.py:292-296`: `rng.sample(grupo, min(meta, len(grupo)))`; metas 88 (A) e 32 (C). A regra de parada do protocolo (§4) permite, mas o fato tem de ficar registrado [FER 11] | Agora, sem mexer no código: ao rodar `selar`, ler a linha "N perguntas (x A, y C)". Se for menos que 88/32, registrar na §9 e no doc 11. Corrigir o código só depois do selo | Daniel | no selo |
| E7 | **O `CLAUDE.md` manda refazer passos já feitos.** O item 6 manda rodar `gerar`, `parafrases` e `segundo` e criar a tag `estudo2-congelado`. O `gerar` **regrava** o `candidatas.jsonl`. E a tabela "Onde mexer" diz que `sistema\` pode mudar, mas 5 arquivos dele estão congelados | `CLAUDE.md`, "Quem faz o quê", item 6; a tag já existe [DOC A11]; "Onde mexer" sem os congelados de `sistema/` [ARQ P03] | Marcar o item 6 como feito ("não rodar de novo"). Acrescentar em "Onde mexer": os 5 congelados de `sistema/` e, até a avaliação, os 12 do fecho. Com E4 feito, os dados ficam protegidos de qualquer forma | Claude Code (com seu aval) | 28/10 |
| E8 | **Nada pode disputar o Ollama nem a CPU durante a rodada** | A ordem das chamadas faz parte do experimento (ADR-04) [ARQ D5]; a tarefa agendada da recaptura rodaria às 7h13 [SEG A6] | No *pre-flight* (E3): `ollama ps` vazio e porta 8000 livre. Não agendar a recaptura até a defesa. Não rodar o `verificar.py`, a GPU nem o `iniciar` no notebook durante o `responder` | Daniel | 02–05/11 |

**Para saber, sem urgência:** sair do `estudo2.py conferir` com Ctrl+C ou Ctrl+Z mostra um *traceback* que assusta,
mas **nada se perde**: cada decisão já foi gravada [FER 12].

---

## 3. Achados consolidados por gravidade

**Valores da coluna "restrição":**
- **livre**: pode ser feito já.
- **esperar o selo**: só o `estudo2.py`.
- **congelado: depois do estudo 2**: arquivo congelado ou um dos 12 do fecho (E1). Até a avaliação terminar (≈05/11),
  trato os 12 como congelados.
- **texto: pede aprovação**: muda o `conteudo.txt`, frase a frase.

> **Uma correção que as notas fizeram sem ver o fecho.** A nota do sistema marca como "não congelado" correções em
> `camadas.py`, `configuracao.py`, `consistencia.py`, `controles/__init__.py` e `sistema/__init__.py` [SIS A1, B2, B4,
> B6, B10, B12, B13], e a de segurança propõe mudar `modelos/ollama.py` e `configuracao.py` [SEG A1, A5]. Todos estão
> no fecho do `avaliar2.py` [ARQ 0.1]. Por isso ficam para depois da avaliação, ou mudam de lugar (como em M3).

### 3.1 Crítica: só tem conserto antes de 02/11

As três notas que trataram desses pontos os chamaram de **Alta** [ARQ P01, P02; DOC A10]. Eu os subo para Crítica por
um motivo só: depois da rodada única, não dá mais para corrigir.

| id | área | problema | arquivo(s) | correção | esf. | restrição |
|---|---|---|---|---|---|---|
| CR1 | arquitetura | O congelamento do estudo 2 não cobre os 12 arquivos do fecho, o `sistema/.env` nem as variáveis do terminal (E1, E2) | `experimento2/congelamento.json`; `avaliar2.py:31-32`; `sistema/configuracao.py` | `testes/congelamento_fecho_estudo2.json` + teste no nível 4 + *pre-flight* + linha na §9 | M | livre |
| CR2 | arquitetura | A rodada não registra a versão do Ollama (que o protocolo exige), o modelo de embeddings, os *digests*, o NumPy e o SHA do fecho (E3) | `avaliar2.py` (`meta`); `PROTOCOLO.md` §2 | `ambiente_rodada.json` gravado por um script à parte, com commit junto das respostas | M | livre |
| CR3 | documentação | Os dados do estudo 2 (candidatas, filtro, 2º conferente, diários) estão fora do Git (E4) | `experimento2/` | Commit no notebook, antes do selo | P | livre |

**Uma dúvida que a nota não mediu.** A afirmação de que o `default_rng().integers` do NumPy pode dar outra sequência
em outra versão vem da política documentada do NumPy. Não foi medida [ARQ E]. Ela é o motivo para gravar a versão
(CR2), não uma prova de que o resultado mudaria.

### 3.2 Alta

| id | área | problema | arquivo(s) | correção | esf. | restrição |
|---|---|---|---|---|---|---|
| A1 | ferramentas | A recaptura diária cai inteira, sem gravar nada, quando uma fonte devolve uma página de bloqueio no lugar do PDF. A falha foi reproduzida com o FGC [FER 1] | `ferramentas/recaptura/recapturar.py:111-125`; o `except` da L113 não pega `http.client.IncompleteRead` | `try/except Exception` nas L120-124: grava `erro` na linha da fonte e uma quarentena `fonte:*`; acrescentar `http.client.HTTPException`; teste novo (0,8 s) | P | livre |
| A2 | documentação | O passo crítico do momento (conferir, selar, rodar) está em "Ferramentas opcionais" e cita um script ausente. A nota de documentação chama de Alta; a de segurança, de Baixa (só o script) [DOC A9; SEG A20] | `COMO_EXECUTAR.md` §9 (L181, L193-217, L194) | Criar `experimento2/LEIA-ME.md`: estado de cada passo, onde estão os dados, "como conferir" (a tabela de teclas e motivos sai do COMO_EXECUTAR), selo e rodada. No COMO_EXECUTAR fica uma linha | P | livre |
| A3 | documentação | O `CLAUDE.md` mistura regras permanentes com uma lista de tarefas vencida, que pode levar um assistente a refazer passos (E7). Também não tem os congelados de `sistema/`, só usa caminhos do Windows e gera o texto sem `--glossario` [DOC A11, B7, M2; ARQ P03] | `CLAUDE.md` ("Quem faz o quê", "Onde mexer", "Comandos") | Ficam só as regras que não mudam (~60 linhas); o estado aponta para o doc 13 §4. Três regras novas: atualizar os LEIA-ME quando mudar a versão do TCC; usar os nomes do texto; o estado mora só no doc 13. Também: `--glossario` e uma linha para Linux/WSL | P | livre |
| A4 | documentação | A documentação parou no TCC 15: versão, 15 páginas, 75 termos, Tabela 1/Figura 2 antigas e comandos que não geram o documento de entrega [DOC A1-A4, M2, M5; FER 25; SIS B13] | `tcc/LEIA-ME.md` (L5, 9-11, 17-34, 42-43, 53-57, 66-69); `tcc/fonte/LEIA-ME.md` (L11, 12, 14, 30, 40); `README.md` (L12, 30, 75, 94-98); `build.py:6`; `sistema/LEIA-ME.md:7`; `COMO_EXECUTAR.md` L171-175; doc 14 (L1, L24-30); doc 15 (L3) | Reescrever o `tcc/LEIA-ME.md` como guia prático (TCC 16: 23 de 25 páginas, 87 termos, 52/52 citações, `TCC_16_com_glossario.pdf`). Nos outros: TCC_16, "até 25", "Figura 3 (linha `3 \| Risco e cobertura`, 15,9 cm)", `build.py --glossario` e `medir.py --glossario` | M | livre |
| A5 | documentação | Os números do piloto têm três fontes que discordam, e o README aponta a que o texto não usa [DOC A5] | `README.md` L97 → `resultados_piloto.json` (anterior à regra do juiz de 14/10: Δ = 0,00); o texto usa o doc 12, nota 4 (Δ = −0,06); `linhagem.json` `resumo.piloto` (A3 com 11 entregues e 6 acertos, contra 10 e 5) | Explicar no README e no CONTEXT.md qual fonte vale e por quê. Um arquivo de números do piloto fora de `experimento/`, conferido por `assert` no caderno 05. **A conferir:** a nota supõe que o `linhagem.json` recalcula o piloto com τ = 0,4 em vez de 0,6, mas não confirmou | M | livre |
| A6 | documentação | O roteiro da demonstração e as respostas para a banca dizem coisas que outros documentos desmentem [DOC A7, M7] | doc 16 L38: a p074 "barrada porque o modelo não repetiu o valor" (o doc 13 L149, o doc 12 nota 10.1 e o `ferramentas/LEIA-ME` L171 dizem que foi o formato: "2" contra "2 dias úteis"); doc 13 L152 e L157: "um segundo conferente nos trabalhos futuros" (ele já rodou: 83%, 65 de 78) | Reescrever a fala do passo 4 do doc 16 e as duas respostas do doc 13 §7 | P | livre (`docs/` é do chat do Claude) |
| A7 | documentação | O estado do projeto está escrito em cinco lugares, que já divergem [DOC A8, M6, M7, M8] | doc 13 L61 × L90 (formatação do TCC 7 por fazer × feita); conferência 3,5-4 h × 5-6 h (doc 18 §8.6); ensaio "antes de 09/11" × "até 15/11" (Guia L177); doc 11, pendências 17/33/35; doc 18 §8.6 com plano superado; doc 13 L100-101 com as colunas trocadas; doc 14 L59 × L61 (item 26) | O doc 13 §3-4 vira **a única** lista de pronto/falta/quem/quando. O Guia, o doc 11 e o doc 18 §8.6 passam a apontar para ele | M | livre (`docs/`: chat) |
| A8 | vocabulário (agregado) | Os mesmos nomes têm sentidos diferentes, e nomes antigos aparecem para quem usa: o chat diz ao usuário "(regra **C1**)" (`api/formato.py:83`); o painel e o explorador mostram B0…A3 e "estrato A/C". Ver o mapa abaixo. Gravidade: Alta na nota de documentação; Média nas de sistema e ferramentas [DOC A6, M4; SIS B2, D3; FER 27, 28; ARQ A.2, A.3] | `painel.js` (os trechos de estrato, G0…A3 e C1…C3 em [SIS B2]); `explorar.py:21, 69-90, 128-179, 216`; `formato.py:83`; `sistema/LEIA-ME.md:50,171`; `EQUACOES.md`; doc 15 L71-96; `README.md` L98 | Tradução **só na exibição** (mapas `ROTULO`, `NOME_CONTROLE`, `GRUPO`); chaves dos dados intactas; o CONTEXT.md como fonte única (Lote 4) | M | livre na exibição; `consistencia.py`, `controles/__init__.py`, `configuracao.py`, `sistema/__init__.py`: congelado (depois do estudo 2); `validacao.py`/`papel.py`: só sobrescrever na tela |
| A9 | sistema | As verificações de dados que deveriam *relatar* uma gold, silver ou vetor errado levantam exceção. A Governança (`/admin/saude`) e o `/metrics` dão **500** justamente quando os dados estão errados. Foi reproduzido [SIS A1] | `camadas.py:39-41, 48-50` (`SystemExit`); `governanca.py:134, 143` (`np.load` direto); teste só da landing (`test_sistema.py:597`) | **Já (livre):** em `governanca.verificacoes`, ler a gold sem a trava, verificar o hash dos ids e pôr `try/except` em cada bloco, que vira `ok=False`. **Depois do estudo 2:** em `camadas.py`, `DadosInconsistentes` no lugar de `SystemExit`. Teste com gold cortada e `embeddings.npy` apagado | M | livre (`governanca.py`) / congelado: depois do estudo 2 (`camadas.py`) |
| A10 | segurança | A eliminação (LGPD, art. 18, VI) apaga só o `consultas.sqlite`. Continuam: as conversas e o 👍/👎 no `webui.db`; as cópias `webui.db.copia-*`; 60 caracteres da pergunta e e-mails no `api.log`; o pseudônimo, que se recalcula, no `eventos.jsonl`; e os bytes, sem `VACUUM`. Gravidade: Alta para a segurança; Média para sistema e arquitetura [SEG A2; SIS A7; ARQ P09] | `registro.py:176-185`; `api/app.py:192-193`; `painel/rotas.py:250, 327, 393-402`; `acesso/senha.py:116-126`; `observabilidade.py:53`; `governanca.py:217-223`; `sistema/LEIA-ME.md` §7.3; doc 15 L109 | (1) Tirar a pergunta do `log.info` e pôr o pseudônimo no lugar do e-mail. (2) `VACUUM` depois do `DELETE`. (3) Avisar na tela e no LEIA-ME §7.3 que as conversas se apagam no Open WebUI. (4) Guardar só as 3 últimas cópias. (5) Depois, um HMAC no pseudônimo. Teste: depois de apagar, nenhum arquivo em `dados/` contém o e-mail | M | livre |
| A11 | segurança | A pasta oficial está no **OneDrive**. O banco de consultas, os logs e o `sistema/chat/.env` (chave em texto puro) vão para a nuvem, e a política diz "só neste computador". É plausível: falta confirmar se o OneDrive sincroniza `Documentos`. Há também o risco de um SQLite ou um `_delta_log` corromper durante a sincronização [SEG A1, A8; ARQ P12] | `COMO_EXECUTAR.md:6`; `configuracao.py:184`; `iniciar.py:43`; `acesso/__main__.py:73-80`; `politica_de_dados.json:43` | Padrões em `%LOCALAPPDATA%\lastrea\dados`, como o chat já faz (`iniciar_chat.py:18-19`); corrigir a frase da política; cópia com `sqlite3.backup`. **Até lá:** pausar o OneDrive na rodada e na defesa | M | congelado: depois do estudo 2 (`configuracao.py`); o aviso e a pausa: livre |

**O mapa de termos (achado A8).** Regra geral: o **texto do TCC 16 prevalece**. O código congelado e as chaves dos
dados não mudam; o CONTEXT.md registra a tradução [ARQ A.2].

| Conceito | Nome no texto (use este) | Nome no código ou nos dados (não muda) | O que colide | O que fazer |
|---|---|---|---|---|
| Grupos de perguntas | com / sem resposta na base | `estrato` = `A` / `C`; `--estrato C` | "C" também é a consistência | Na tela: "com resposta na base (A)" na primeira vez; o PROTOCOLO fica como está |
| Configurações do estudo 1 | LLM, RAG, RAG+V, RAG+C, RAG+C+V | B0, G0, G1, A1, A3 (`linhagem.json`, cadernos, Neo4j) | os ids dos achados deste relatório | Mapa de exibição no `painel.js`, `explorar.py`, `comparar_processadores`, `conferir_gabarito`; `c.nome` no Neo4j; coluna `grupo` no lakehouse |
| Controles | V (V1 formato, V2 integridade referencial, V3 ancoragem), C (consistência), P (papel do valor) | C1 = consistência, C2 = validação, C3 = papel (`sistema/`, `painel.js`, `EQUACOES.md` §2, `fluxograma.html`) | C1–C5 do doc 15 (usabilidade) | `NOME_CONTROLE` no painel; `formato.py:83` → "(regra C)"; o doc 15 passa a usar U1–U5 |
| Hipóteses | H₀/H₁ e H₀′/H₁′ (estudo 1); "H2 do estudo 2" | `H2_consistencia` em `resultados_teste.json`; `avaliar.py` L154, 316; `explorar.py:86` | H2 do estudo 2 = "o papel reduz o risco" | Sempre "H2 do estudo 2". `README.md` L98: "H1 rejeitada" → "H₀ rejeitada" |
| R1, R2, R3 | regras do papel: extremo, faixa de prazo, assunto | `papel.py` (congelado), `avaliar2.papel_por_regra` | recaptura (R1), Selic (R2), CVM/DOU (R3) em docs 18 e 19, Guia, `CLAUDE.md`, `verificar.py` | As ferramentas cedem o nome: "recaptura diária" e "Selic por SQL" [DOC A6]; a nota de arquitetura sugere também F1–F3 [ARQ A.3] |
| "o artefato" | a **Lastrea** (sistema); **RAG+C+V** (configuração) | `configuracao.py`, `test_sistema.py` (= RAG+C+V); `README.md` §2 e §4 e o nível 1 do `verificar.py` (= `base.py`) | três sentidos, mais "*pipeline*" e "plataforma" | Nunca "o artefato" sem qualificar fora do texto; `base.py` = "código congelado do estudo 1"; "caminho de resposta" para busca → decisão |
| Estudos | estudo 1, estudo 2 | cadernos com o título "# Estudo 1 — …" até "Estudo 7" | "Estudo 2" é um caderno e também o experimento novo | "Caderno 01–07" |
| Quarentena | quarentena da Gold (2 unidades) | `gold/quarentena.jsonl`; `recaptura_quarentena` | a da recaptura é "pendente de reconferência" | Qualificar sempre |
| Conferência | conferência = só do gabarito | `lakehouse.py conferir`; "as 7 conferências do exportador" | verificação de dados, restrição, teste | Depois de 17/11: `lakehouse.py verificar` |
| Papel | papel do valor | `papel` = achada/vizinha (`linhagem.json`, Neo4j `RECUPEROU.papel`); papel de administrador | três sentidos | "origem no contexto"; "perfil" de administrador |
| Variante | configuração exposta no chat | `base-com-papel` = **RAG+C+V+P** | o estudo 2 mede **RAG+V+P** | Dizer isso no CONTEXT.md |

**Uma divergência a conferir.** A nota de arquitetura contou **0 ocorrências** de R1/R2 no `conteudo.txt` [ARQ A.3].
O doc 13 (L90) diz "R1 e R2 na 3.2 e na 5". O mais provável é que o texto descreva as duas ferramentas sem as siglas.
Se for isso, a troca de nome não toca o texto.

### 3.3 Média

| id | área | problema | arquivo(s) | correção | esf. | restrição |
|---|---|---|---|---|---|---|
| M1 | segurança | A chave de serviço do chat vale como administrador em toda rota `/admin`: com ela dá para gerar senha provisória até para a conta de administrador. As notas concordam no problema e divergem na correção [SIS A8; SEG A3] | `painel/rotas.py:186-187, 225-229, 313-329` | Mínimo [SIS]: aceitar a chave só em `POST /admin/entrar` (sessão auditada). Mais forte [SEG]: uma chave própria do painel e `senha_provisoria` recusando contas `admin`. Os testes entram primeiro | P/M | livre |
| M2 | sistema | A fila não tem limite: a consulta de quem desistiu roda mesmo assim, e a espera na fila não é medida. Com o Ollama travado, a espera chega a 1.800 s por chamada [SIS A3; SEG A4] | `api/app.py:115-145, 167-174`; `experimento/base.py:695` (congelado; só envolver) | `trava.acquire(timeout=…)` com a mensagem "a base está ocupada"; `request.is_disconnected()` ou um `Event`; `etapas["fila"]`; "ocupada desde HH:MM" no painel; teste com duas consultas | M | livre |
| M3 | sistema | Nada confere se os modelos do Ollama são os do experimento (o *digest*), nem se o `base.py` carregado é o congelado (`LASTREA_CODIGO` pode apontar outra pasta) [SEG A5; ARQ P08] | `modelos/ollama.py:215-223`; `api/__main__.py:28-39`; `api/app.py` (`montar_estado`) | Comparar `base.digest_modelo(...)` com `indice.json["digest_embed"]` e o SHA do `base.py` com `testes/congelamento.json`; alerta crítico. **Fazer em `app.py`** (fora do fecho), não em `ollama.py` como a nota de segurança sugere | P | livre (em `app.py`) |
| M4 | sistema | As perguntas de exemplo do chat não são as do código: vence o `.env.exemplo`, que mostra a p074 e a p076 (erros conhecidos) e a p007 (sem resposta). O LEIA-ME §7.6 promete "todas respondidas certo" [SIS A2] | `chat/iniciar_chat.py:308-340`; `chat/.env.exemplo:48, 51` | Escolher uma fonte só; corrigir o comentário das L336-338; teste com o `.env.exemplo` real | P | livre |
| M5 | sistema | O painel lê a citação de um jeito diferente da V2: `[[T1]]` aparece como citado, e `T²` dá 500. É a tela que explica o controle na defesa [SIS A5, D1] | `painel/rotas.py:138-140` | Usar `responder.citado` (importar não altera o congelado); teste com 8 entradas | P | livre |
| M6 | sistema | O 👍/👎 vai para a consulta errada quando dois textos lidos são iguais, o que é comum numa demonstração. Foi reproduzido [SIS A4] | `registro.py:140-148`; `retorno.py:95` | Candidatos por e-mail e pela hora mais próxima; se ainda houver empate, `ambigua=True` | M | livre |
| M7 | sistema | Os "counters" do Prometheus diminuem depois da retenção ou de uma eliminação [SIS A6] | `observabilidade.py:107-130` | Declarar como `gauge`, sem `_total` | P | livre |
| M8 | sistema | As frases dos bloqueios existem duas vezes, com redação diferente no painel e no chat [SIS B3] | `api/formato.py:19-20, 65-88`; `controles/validacao.py:6-14` | `from ..controles.validacao import PEDIDO`; uma frase só por bloqueio | P | livre (só importar do congelado) |
| M9 | arquitetura | A abstração do armazenamento vaza: a governança abre arquivos direto, e o LEIA-ME §6 promete "Databricks com cinco métodos" [SIS B4; ARQ P21] | `camadas.py:10-14`; `governanca.py:101-143`; `painel/rotas.py:73` | `silver()`, `sha256_do_original()` e `embeddings()` no armazenamento, que passa a vir do `Estado`; ou corrigir a promessa para "sete métodos" | M | congelado: depois do estudo 2 (`camadas.py`) |
| M10 | arquitetura | "Exportar", "apagar" e "reter" estão escritos duas vezes, no terminal e no painel [ARQ P10] | `governanca.py` (`main`) × `painel/rotas.py` | Funções `exportar_titular`, `apagar_titular`, `aplicar_retencao`, chamadas pelos dois | M | livre |
| M11 | ferramentas | O histórico do R1 e do R2 e as `capturas/` ficam em pastas chamadas de "regeneráveis", mas não se regeneram [FER 2; ARQ P05] | `lakehouse/.gitignore:2`; `lakehouse/LEIA-ME.md:4`; `lakehouse.py:14`; `recapturar.py:40`; `selic.py:30`; `recaptura/.gitignore` | Pasta própria (`lakehouse/historico/`) registrada no `conectar`; ao menos corrigir o LEIA-ME e os comentários; cópia de segurança | P | livre |
| M12 | ferramentas | A quarentena da recaptura não tem estado: uma fonte que mudou "muda" de novo todo dia e duplica as linhas [ARQ P06] | `recapturar.py` (`executar`, `comparar`) | Comparar com a última captura; tabela `recaptura_pendencias` (aberta_em, fechada_em) | M | livre |
| M13 | texto | O texto (3.2, último parágrafo) descreve uma integração que não existe: "as unidades alteradas vão para a quarentena … com um alerta". O sistema em uso não lê as tabelas da recaptura [ARQ P11] | `tcc/fonte/conteudo.txt` 3.2; `observabilidade.py` | Ligar por dados (os alertas leem `recaptura_fontes`) ou ajustar a frase (vai para a fila do doc 14) | M | texto: pede aprovação |
| M14 | ferramentas | `explorar.py --so-erros` filtra pelos erros de RAG e mostra a decisão do RAG+C+V: 9 dos 24 erros aparecem como "abstém" [FER 4] | `ferramentas/linhagem/explorar.py:208-216` | `cfg = config or ("G0" if so_erros else "A3")` nas duas partes | P | livre |
| M15 | testes | O `linhagem.json` gravado nunca é comparado com o recalculado, e o painel, os cadernos e o lakehouse leem o gravado [FER 31, 32] | `testes/test_ferramentas.py:53-81` | Comparar os dois, sem `gerado_em` e `origem.git`. Vira o teste dourado das refatorações | P | livre |
| M16 | testes | O texto do TCC não tem teste, e o `conferir_citacoes.py` sempre sai com código 0 [FER 3, 33] | `tcc/fonte/conferir_citacoes.py:76, 109-113` | `sys.exit(1)` quando houver pendência; `testes/test_texto.py` (< 2 s): marcação, XML, citações, glossário gerado, dados da Figura 3 | M | livre |
| M17 | testes | O `verificar.py` levou 1 min 46 s no Linux (3 a 4 min no Windows), e 54 s disso são o PDF da Receita. Os documentos dizem "~1 min" e não listam 5 testes [FER 29, 30; DOC M13] | `test_recaptura.py:318-320`; `verificar.py:3, 57, 62`; `testes/LEIA-ME.md`; README §3; `CLAUDE.md`; `COMO_EXECUTAR.md` L155-158 | Opção `--rapido` (pula a RFB-IRPF) ou cache por SHA; corrigir o tempo; listar `test_estudo2`, `test_avaliar2`, `test_lakehouse`, `test_recaptura` e `test_selic` | P/M | livre |
| M18 | testes | Faltam os testes dos caminhos de falha: dados corrompidos, `.env.exemplo` real, textos iguais, citação, corpo malformado, Prometheus, desistência na fila, recaptura com falha, R2 com resposta que não é lista [SIS E1; FER 39] | `testes/test_sistema.py`, `test_recaptura.py`, `test_selic.py`, `test_ferramentas.py` | Um teste por achado, escrito **antes** da correção; cada um entra no nível 4 | M | livre |
| M19 | ferramentas | As mesmas constantes e regras aparecem em 3 a 5 lugares; há `sys.path` em 19 linhas; existe `experimento/__pycache__/` [FER 15, 16; ARQ P07, P19] | `CONFIGS` em 4 arquivos; a regex da V2 em 4; `MOTIVO_DA_REGRA` em 2; `verificar.py:33` | **Já:** `PYTHONDONTWRITEBYTECODE=1` no `verificar.py` e no `iniciar.py`. **Depois de 17/11:** `ferramentas/comum.py` e uma ponte única | P (já) / M | livre |
| M20 | ferramentas | `exportar()` tem ~225 linhas numa função só [FER 17] | `exportar_linhagem.py:246-472` | Extrair funções, protegido pelo teste dourado (M15) | M | livre (depois de 17/11) |
| M21 | sistema | O `painel.js` tem 1.701 linhas e 12 globais; a `montarExplorador` tem ~680 linhas, sem recuo [SIS B1] | `painel/estatico/painel.js:221-230, 901-1583` | Módulos ES (`nucleo`, `visao`, `fluxo`, `governanca`, `explorador`) | G | livre (depois de 17/11) |
| M22 | arquitetura | Dependência invertida: o estudo 2 (pesquisa) importa o sistema em uso (produto), e o README §2 diz "um sentido só" [ARQ P04] | `experimento2/` → `sistema/` | Agora: só documentar (diagrama D1, ADR-10). Depois da 4.4: um pacote `nucleo/` com versão marcada | G | congelado: depois do estudo 2 |
| M23 | segurança | A tarefa agendada roda com `Bypass`, cai para o `python` do PATH e sempre sai com 0: falha todo dia em silêncio. O código roda como estiver depois de um `git pull` [SEG A6] | `recaptura/agendar.ps1:9`; `rodar.ps1:19-22`; `recapturar.py:148-167` | `exit` com o código certo; `RemoteSigned`; `sys.exit(1)` com fonte em erro; não agendar até a defesa | P | livre |
| M24 | segurança | As dependências não estão travadas (`numpy>=1.26`, `scipy>=1.11`, `pdfplumber>=0.11`…), e o Open WebUI resolve centenas de pacotes na hora [SEG A7; FER 39, 26] | `requirements.txt:17-47`; `chat/iniciar_chat.py:59, 78` | `requirements-lock.txt` (o `pip freeze` do ambiente que dá "tudo ok"); um lock do chat; os pacotes opcionais à parte | P/M | livre |
| M25 | documentação | Números e tempos sem definição: 742 × 748 × 602 chamadas; 143 s × 134 s × 113 s × "~2 min" [DOC M1, M19] | `README.md` L173; `lakehouse/LEIA-ME.md` L14; `ferramentas/LEIA-ME.md` L200; doc 13 L43, L50 | "602 da rodada (742 com o piloto)"; as 6 a mais são a consulta avulsa `consulta-4c3c16aae9e3`; uma linha por tempo no CONTEXT.md | P | livre |
| M26 | documentação | "Tabela 1" e "Figura 2" antigas no material de estudo [DOC M3] | `EQUACOES.md` L476, 515, 534, 607, 631; `estudo/LEIA-ME.md` L55; `lakehouse/LEIA-ME.md` L17; `testes/LEIA-ME.md` L97; doc 19 L99/L104; cadernos 01 e 05 | Tabela 1 → 2; Figura 2 → 3 (2a → 3a, 2b → 3b) | P | livre |
| M27 | documentação | O `ferramentas/LEIA-ME.md` não conhece 3 das 7 subpastas e fala em 3 variantes [DOC M12; FER 25; ARQ P22] | `ferramentas/LEIA-ME.md` L10-37, 161, 183 | Acrescentar `lakehouse/`, `recaptura/`, `selic/` e os testes; "quatro variantes" | P | livre |
| M28 | documentação | Dois "pontos de partida", nenhum caminho por leitor, conteúdo repetido em 3 a 6 lugares, cabeçalhos sem padrão, cópia manual no Projeto do Claude [DOC M9, M10, M16, M17] | `docs/LEIA-ME.md` L3, L7, L18; README "Por onde começar" | Caminhos de leitura (banca, engenheiro, Daniel), um dono por conteúdo, cabeçalho de 3 linhas, o repositório como fonte (Lote 8) | M | livre |
| M29 | documentação | Nada testa a documentação, e por isso ela divergiu [DOC M11] | `testes/` | `testes/test_documentacao.py`: caminhos entre crases existem; termos proibidos ("TCC_15_artigo", "tem de dar 15"…); números do doc 13 §2 contra o `resultados_teste.json` | M | livre |
| M30 | documentação | O caderno 01 e o `estudo/LEIA-ME.md` explicam o resumo do TCC 15 [DOC M14] | `estudo/LEIA-ME.md` L45; caderno 01 | Nota no topo: "sobre o resumo do TCC 15"; refazer depois | P (nota) | livre |
| M31 | documentação | O doc 11 tem 967 linhas e três documentos num só (decisões, diário em duas ordens, proposta de 11/10) [DOC M15] | `docs/11_PIVO_BASE_DE_CONHECIMENTO.md` | `11_DECISOES.md` + diário + proposta em `historico/`; avisar o `CLAUDE.md` | G | livre (depois de 17/11) |
| M32 | documentação | Os pré-requisitos não citam os modelos do estudo 2 [DOC M18] | `COMO_EXECUTAR.md` §0 L19-24 | "Só para o estudo 2: `llama3.1:8b` e `gemma2:9b` (~10 GB a mais; conferir com `ollama list`)" | P | livre |

### 3.4 Baixa

Agrupados por área. Cada linha leva a nota de origem. Os itens marcados "depois de 17/11" vão para a seção 5.

| id | área | problema → correção | arquivo(s) | esf. | restrição |
|---|---|---|---|---|---|
| B1 | sistema | E/S que bloqueia dentro de rotas `async` → `def` ou `asyncio.to_thread` [SIS A9] | `painel/rotas.py:355-359, 387, 399-418` | P | livre |
| B2 | sistema | `model` ou `variante` como lista dá 500 → `isinstance(m, str)` e 400 [SIS A10] | `api/app.py:231, 261` | P | livre |
| B3 | sistema | ~~Possível *traceback* no Ctrl+C (plausível, não reproduzido) → `leitor.join`, `deque(maxlen=25)` [SIS A11]~~ **Superado em 29/10:** o `iniciar.py` saiu; o `executar/comum.py` espera o leitor (`join`) | `iniciar.py:100-125` | P | livre |
| B4 | sistema | Limpeza no `formato.py`: um ramo que tira e repõe o mesmo texto; aprovação detectada por prefixo → `APROVADO` do `papel` [SIS B5] | `api/formato.py:49-62, 84-87` | P | livre |
| B5 | sistema | Contas repetidas: catálogo × ficha [SIS B6]; `_percentil` copiado [SIS B7]; `Registro` com o mesmo bloco 6 vezes e `getattr` morto [SIS B15] | `camadas.py:66-74`; `governanca.py:56-82`; `metricas.py:121`; `observabilidade.py:56`; `registro.py` | P | B6: congelado (depois do estudo 2); o resto: livre |
| B6 | sistema | `chat()` trata o *streaming* em dois lugares, com 5 lambdas [SIS B8]; nomes que se confundem: `eventos` (SSE) × `Eventos` (log), dois `COLUNAS` [SIS B9] | `api/app.py:115, 225-252`; `registro.py:63`; `rotas.py:64` | P | livre |
| B7 | sistema | Endereços e portas em 6 lugares [SIS B10]; configuração lida fora da `Configuracao` [SIS B11]; ids de variante fixos nos alertas [SIS B12] | `iniciar.py:41, 185-186`; `rotas.py:66, 151-155`; `iniciar_chat.py:253, 354`; `observabilidade.py:134, 167` | P | as partes em `configuracao.py`: congelado (depois do estudo 2) |
| B8 | sistema | Comentários desatualizados ("três variantes", "nenhuma variante liga o papel", "15 páginas") [SIS B13]; `sistema/__init__.py` diz que `camadas` lê a silver [ARQ P22] | `controles/__init__.py:12`; `configuracao.py:39`; `registro.py:41`; `contratos.py:5-6`; `api/app.py:2` | P | `registro`, `contratos` e `app`: livre; os do fecho: depois do estudo 2 |
| B9 | sistema | `acesso/__main__` usado como biblioteca e "garantir a chave" em dobro [SIS B14]; datas em dois formatos [SIS B16]; a observabilidade puxa a governança só pelo `pseudonimo` [SIS B17; ARQ P13] | `iniciar.py:76-84, 209`; `rotas.py:153, 389`; `observabilidade.py:29` | P | livre |
| B10 | sistema | bcrypt calculado na importação e mensagem enganosa para conta argon2 [SIS B18]; `assert` como validação [SIS B19] | `acesso/senha.py:48, 92-93`; `api/app.py:153`; `modelos/gravado.py:43` | P | livre |
| B11 | sistema | `test_sistema.py` é um script de 627 linhas: o primeiro `assert` esconde o resto → funções + `main()` que junta as falhas [SIS E2] | `testes/test_sistema.py` | M | livre |
| B12 | sistema | Arquivos congelados: só anotar agora. Quatro leituras da citação [SIS D1]; o caminho conhece os controles pelo nome [SIS D2]; `descricao` com "C2"/"C3" [SIS D3]; `papel.py` usa funções privadas do `base` [SIS D4; ARQ P18]; `congelado.py` com efeitos na importação [SIS D5] | `responder.py`, `papel.py`, `validacao.py`, `congelado.py` | P-M | congelado (depois do estudo 2; ver seção 5) |
| B13 | ferramentas | `conferir_gabarito` quebra com linha em branco [FER 5]; `normalizar` duplicado e termo não normalizado [FER 19] | `conferir_gabarito.py:34-55, 65-86` | P | livre |
| B14 | ferramentas | `comparar` pode gravar dentro de `experimento/` e quebrar o nível 0 → gravar sempre em `medicoes/` [FER 6]; laços duplicados e M = 5 fixo no código [FER 20] | `comparar_processadores.py:156-171, 263` | P | livre |
| B15 | ferramentas | Guardas de dados escritas com `assert` (o `python -O` as apaga) → `raise SystemExit` [FER 7] | `exportar_linhagem.py:259-433`; `comparar_processadores.py:63`; `carregar.py:110`; `build.py:427` | P-M | livre |
| B16 | ferramentas | A "origem" da linhagem registra o HEAD do repositório inteiro → `git log -- .` restrito à pasta [FER 8]; frase "paginas.jsonl não vem nesta cópia", que está errada [FER 18] | `exportar_linhagem.py:42, 105-117`; `test_ferramentas.py:58` | P | livre |
| B17 | ferramentas | O R2 quebra se o SGS devolver um dicionário (a confirmar no notebook) [FER 9]; `CAST` → `TRY_CAST` no SQL da V2 [FER 26] | `selic.py:62, 107`; `lakehouse.py:118`; `test_lakehouse.py:185` | P | livre |
| B18 | ferramentas | `carregar.py` se dobra ao dublê do teste [FER 21]; `figura_grafos.py` esconde o erro do `neato` [FER 10] | `carregar.py:189-192`; `fig/figura_grafos.py:95-97` | P | livre |
| B19 | ferramentas | `build.py`: código morto do TCC 11 [FER 22]; `ppr` calculado duas vezes; `--glossario` lido na importação; `.docx` com datas que mudam a cada build → datas fixas, `argparse` [FER 23] | `tcc/fonte/build.py:25, 28, 59, 96-102, 241-247, 315-353, 431` | P | livre (avisar o chat: a L1-2 do `conteudo.txt` descreve `[VALOR]`) |
| B20 | ferramentas | Os dados da Figura 3 foram copiados à mão → ler do `linhagem.json` [FER 24] | `fig/figura3.py:26-42` | P | livre |
| B21 | testes | `impressao_experimento()` copiada em 4 testes → `testes/apoio.py`; rodar o nível 0 também no fim [FER 34]; 9 pastas temporárias deixadas a cada `verificar` [FER 35]; `setattr` sem desfazer [FER 36]; a lista do nível 4 escrita à mão → `assert` que confere a lista [FER 38] | `verificar.py:62`; `test_lakehouse:166, 172`; `test_recaptura:271, 294`; `test_estudo2:19, 48`; `test_avaliar2:142, 217` | P cada | livre |
| B22 | testes | Convenção para teste novo: funções `test_*` + `if __name__` (como no estudo 2); `conftest.py` com `collect_ignore` [FER 37] | `testes/` | P | livre |
| B23 | experimento2 | `selar` sem aviso no código [FER 11]; Ctrl+C no `conferir` [FER 12]; laço difícil de ler no `gerar` [FER 13] | `estudo2.py:160-192, 240-250, 292-296` | P | esperar o selo |
| B24 | segurança | Logs sem rotação; o terminal projetado mostra e-mails e o começo das perguntas [SEG A9] | `iniciar.py:94, 107-108` | P | livre |
| B25 | segurança | Sem `TrustedHostMiddleware` (DNS *rebinding*: um site malicioso finge ser `127.0.0.1`); trava de login global [SEG A10] | `api/app.py:156`; `painel/sessoes.py:60-74` | P | livre |
| B26 | segurança | A auditoria grava para sempre o que se digita no campo e-mail (às vezes, a senha) [SEG A11] | `painel/rotas.py:242` | P | livre |
| B27 | segurança | O e-mail vem de um cabeçalho que quem tem a chave pode escrever [SEG A12]; a saída do modelo entra no Markdown sem escape [SEG A16] | `api/app.py:237, 265`; `api/formato.py:100` | P | livre |
| B28 | segurança | O cadastro reabre a cada reinício (plausível) [SEG A13]; `--saida dados.json` na raiz, que o Git enxerga [SEG A14] | `chat/.env.exemplo:95, 127`; `governanca.py:174, 211-212` | P | livre |
| B29 | segurança | A senha do Neo4j na linha de comando fica no histórico do PowerShell [SEG A15] | `neo4j/carregar.py:181` | P | livre |
| B30 | segurança | Sessões do painel duram 12 h, mesmo depois de trocar senha ou perfil [SEG A17]; o Docker convida a abrir a API para a rede (plausível) [SEG A18]; download sem limite de tamanho [SEG A19] | `painel/sessoes.py:45-54`; `chat/docker-compose.yml:161`; `recapturar.py:64-67` | P | livre |
| B31 | arquitetura | `governanca.py` faz três trabalhos [ARQ P14]; as mesmas regras de dados escritas em 4 lugares [ARQ P16]; acoplamento ao esquema do Open WebUI em 3 módulos [ARQ P17]; `TABELAS` 3 vezes e *time travel* com um número de versão para todas as tabelas [ARQ P15]; `base.DADOS` relativo à pasta atual [ARQ P20] | `governanca.py`; `lakehouse.py`; `recapturar.py`; `selic.py`; `chat/`, `acesso/senha.py`, `retorno.py` | M-G | livre (depois de 17/11) |
| B32 | arquitetura | Os `Protocol` de `contratos.py` não são usados em nenhuma anotação; duas buscas sem variante. **Manter**: é o ponto de extensão documentado [SIS C1] | `contratos.py`; `busca/bm25.py`, `densa.py` | P | busca: congelado (depois do estudo 2) |
| B33 | documentação | `chat/LEIA-ME` com 3 variantes [DOC B1]; o Guia antigo em PDF, com espaço no nome [DOC B2]; coluna errada no `docs/LEIA-ME` L18 [DOC B3]; "slide 17" no doc 16 [DOC B4]; doc 19 §5 descreve um `exportar.py` que não existe [DOC B5]; cabeçalho do doc 12 [DOC B6] | os citados | P cada | livre |
| B34 | documentação | Frases longas e jargão sem definição nos documentos de entrada (medalhão, DSR, τ, *bootstrap*, CSP, OIDC, *time travel*, `MERGE`, SGS) [DOC B8]; listas que deveriam ser tabelas [DOC B9] | README L3-6; doc 13 L61; doc 11 L3 | M | livre |
| B35 | texto | O comentário da L1 do `conteudo.txt` ("TCC 15") e o comentário do `.gitignore` [DOC B10] | `tcc/fonte/conteudo.txt` L1; `.gitignore` | P | texto: pede aprovação (no próximo lote) |

### 3.5 Onde as notas discordam ou duvidam

| Ponto | O que cada nota diz | Como tratei |
|---|---|---|
| Gravidade da LGPD | [SEG] Alta, com logs, cópias e `VACUUM`; [SIS], [ARQ] Média | **Alta** (A10): a evidência da nota de segurança é a mais completa |
| Script `.ps1` ausente | [DOC] Alta (dentro do A9); [SEG] Baixa | **Alta** (A2) e no Lote 1, porque toca a reprodutibilidade do estudo 2 |
| Vocabulário | [DOC] Alta; [SIS], [FER] Média | **Alta** (A8): é o que a banca vê no painel e no explorador |
| Correção da chave = administrador | [SIS]: só `/admin/entrar`; [SEG]: chave separada + recusar contas `admin` | Ofereço as duas (M1); a de [SEG] protege mais |
| "Não congelado" | [SIS] e [SEG] propõem mudanças em arquivos que [ARQ] mostrou estar no fecho | Mudam para depois do estudo 2, ou de lugar (M3) |
| Plausíveis, não confirmados | OneDrive sincroniza `Documentos` [SEG A1]; cadastro reabre [SEG A13]; Docker [SEG A18]; Ctrl+C [SIS A11]; resposta do SGS [FER 9]; τ do piloto no `linhagem.json` [DOC A5]; NumPy [ARQ P02] | Marcados nas tabelas; confirmar no notebook antes de corrigir |
| CONTEXT.md × `NOMES_E_NUMEROS.md` | [ARQ] propõe um CONTEXT.md; [DOC] propõe um `docs/NOMES_E_NUMEROS.md` com quase o mesmo conteúdo | **Um arquivo só**: o CONTEXT.md, com uma seção "Números e de onde vêm" (Lote 4) |
| Tempo do `verificar.py` | [FER] mediu 1 min 46 s; [SEG] não rodou; os documentos dizem ~1 min | Vale a medição (M17) |

---

## 4. O plano em lotes

**Ordem:** primeiro o urgente e barato, depois o que pede o fim do estudo 2, por último o que vai para depois de
17/11.

**Regras de todos os lotes:**
- teste antes da correção (CLAUDE.md);
- `python testes/verificar.py` em **"tudo ok"** antes de cada push;
- `git status` limpo de `.env`, `sistema/dados/` e `pacotes/`;
- uma entrada "Andamento (Claude Code)" no doc 11.

| Lote | Nome | Quando | Esforço |
|---|---|---|---|
| 1 | Proteger o estudo 2 | 27/10 a 01/11 | M |
| 2 | Defeitos baratos antes do notebook e da banca | 28 a 30/10 | M |
| 3 | A documentação aponta para o TCC 16 | 29 a 31/10 | M |
| 4 | CONTEXT.md e vocabulário na tela | 30/10 a 01/11 | M |
| 5 | ADRs e diagramas de arquitetura | 02 a 05/11 (durante a rodada) | M |
| 6 | Segurança, LGPD e robustez da demonstração | 06 a 08/11 | G |
| 7 | Mapa interativo do código | 09 a 10/11 | M |
| 8 | Reorganizar a documentação | 09 a 12/11 | G |
| 9 | Testes e ferramentas baratos | 11 a 13/11 | M |
| 10 | Fechar para a entrega | 14 a 16/11 | P |

### Lote 1: proteger o estudo 2 (27/10 a 01/11)

| | |
|---|---|
| **Objetivo** | Deixar a rodada única à prova de ambiente e registro, sem tocar nada congelado |
| **Entra** | CR1, CR2, CR3, A2, A3 (só o item 6 e a linha "Onde mexer"), E5, E6 (procedimento), E8 |
| **Ordem** | 27-28/10: commit dos dados (CR3, Daniel) e `CLAUDE.md` (E7). 29/10: `.ps1` ou os comandos (E5). 29-31/10: `testes/congelamento_fecho_estudo2.json` + teste; *pre-flight*; script do ambiente; `experimento2/LEIA-ME.md`; linhas na §9. 01-02/11: conferir a linha do `selar`; rodar o script do ambiente logo antes do `responder` |
| **Não entra** | Nenhuma linha de `avaliar2.py`, `estudo2.py`, dos dois `congelamento*.json`, do PROTOCOLO fora da §9 nem dos 17 arquivos de `sistema/` (5 congelados + 12 do fecho) |
| **Restrições** | O script do ambiente fica fora de `experimento2/` e só grava o `ambiente_rodada.json` |
| **Como verificar** | O teste novo do fecho passa e falha se você mudar um byte de `hibrida_rrf.py` numa cópia; o *pre-flight* recusa com `LASTREA_SO_CPU=false` no ambiente; `verificar.py` em "tudo ok"; `git ls-files experimento2` lista os dados |
| **Esforço** | M (Claude Code, meio dia) + ~1 h do Daniel |
| **Situação** | **Feito em 27/10** (commit `670b4db`), menos o CR3 (o commit dos dados, no notebook) e a rodada |

### Lote 2: defeitos baratos antes do notebook e da banca (28 a 30/10)

| | |
|---|---|
| **Objetivo** | Corrigir o que quebra na primeira execução real ou na frente da banca, gastando pouco |
| **Entra** | A1 (antes da 1ª recaptura no notebook), A6 (doc 16 e doc 13 §7, pelo chat do Claude), M4, M5, M14, M15, M11 (no mínimo o LEIA-ME), M23, M16 (só o `sys.exit`), B2, B13, B14, B17 (o R2) |
| **Não entra** | Nada dos 12 arquivos do fecho; o `painel.js` além do necessário para o M5 |
| **Restrições** | `docs/` é do chat do Claude; o Claude Code mexe em `sistema/` fora do fecho, em `ferramentas/` e em `testes/` |
| **Como verificar** | Os testes novos: página de bloqueio do FGC; `.env.exemplo` real; 8 formas de citação; `--so-erros`; `linhagem.json` gravado igual ao recalculado; código de saída da recaptura. Depois, `verificar.py` em "tudo ok" |
| **Situação** | **Feito em 27/10** (doc 11, andamento das 20h10). Achado novo no caminho: a leitura pelo deltalake às vezes travava o fim do processo; a leitura passou a ser pelo pyarrow (`ferramentas/lakehouse/tabela_delta.py`) |
| **Esforço** | M |

### Lote 3: a documentação aponta para o TCC 16 (29 a 31/10)

**Feito em 29/10, 23h, já para o TCC 17** (o texto passou do 16 ao 17 no mesmo dia): `tcc/LEIA-ME.md` reescrito como
guia prático (os arquivos, o que mudou desde o 15 impresso, os comandos com `--glossario`, a entrega pelo Word);
`tcc/fonte/LEIA-ME.md`, `build.py` e o glossário com TCC 17, 88 termos, 7 equações e as seis figuras; o README com
o TCC 17, a numeração das figuras, tabelas e quadros por seção e **os três registros do piloto (A5)**; o
`COMO_EXECUTAR.md` (seções 6 e 8); o tempo do `verificar` (3 a 5 min) e a lista completa dos testes no
`testes/LEIA-ME.md` (M17, sem a opção `--rapido`); Tabela 1 → 2 e Figura 2 → 6 no `EQUACOES.md`, no `estudo/LEIA-ME`,
no lakehouse, no doc 19 e nos comentários dos cadernos 01 e 05 (os `assert` não mudaram) (M26); as quatro pastas
novas no `ferramentas/LEIA-ME.md` (M27); o "slide 17" do doc 16 e o `exportar.py` do doc 19 (B33); docs 13, 14 e 15.
M32 já tinha entrado à tarde. **Ficam:** M25 (os quatro tempos) e M30 (o caderno 01 explica o resumo do TCC 15), que
vão para o CONTEXT.md e o caderno no Lote 4; o Guia do TCC 16 continua com esse nome até o Lote 8.

| | |
|---|---|
| **Objetivo** | Quem abrir qualquer porta de entrada cai no TCC 16 certo, com os comandos certos |
| **Entra** | A4, A5 (explicação no README), M17 (a parte dos documentos), M25, M26, M27, M32, B33 |
| **Não entra** | A reorganização (Lote 8); `historico/`; a seção do doc 14 com os hashes do TCC 15 impresso; o `conteudo.txt` |
| **Restrições** | Os LEIA-ME de pasta, o README e o COMO_EXECUTAR ficam com o Claude Code; os `docs/` ficam com o chat. Os cadernos 01 e 05 mudam só no texto e continuam batendo os `assert` |
| **Como verificar** | `grep` sem "TCC_15_artigo", "tem de dar 15" nem "Figura 2b" fora dos registros datados; `build.py --glossario` gera o `TCC_16_com_glossario`; os cadernos rodam; `verificar.py` em "tudo ok" |
| **Esforço** | M |

### Lote 4: CONTEXT.md e vocabulário na tela (30/10 a 01/11)

**Feito em 30/10, de madrugada.** O `CONTEXT.md` na raiz, com as 10 seções acima (os tempos 143, 134, 113 e 86 s e o
"~2 min" definidos, M25; as 748 linhas explicadas, M1 da nota). Na tela, só a exibição mudou: o painel (V, C e P; LLM
a RAG+C+V, também nas descrições que vêm do `linhagem.json`; "com/sem resposta na base"; H₀, H₁ e H₁′), o
`explorar.py` (`--config RAG+C+V` ou `A3`; `--estrato com` ou `A`), o `conferir_gabarito.py`, o relatório da GPU, o
`nome` das configurações e o `grupo` das perguntas no Neo4j, a coluna `grupo` no lakehouse, o `fluxograma.html`, o
`sistema/LEIA-ME`, o README (H₀ rejeitada), o `EQUACOES.md` (C no lugar de C1) e o doc 15 (U1–U5). O chat diz "(a
regra C, de consistência)" (`api/formato.py`, fora do fecho). O `test_painel_navegador.py` confere que nenhuma chave
dos dados (B0…A3, C1…C3, "estrato") aparece nas partes do experimento; a linhagem mostra os nomes dos campos dos
arquivos, de propósito. **Ficam:** os cadernos 01 a 07 ainda dizem C1/C2 e G0/A3 no texto e nas saídas gravadas
(mudar pede rodá-los de novo; Lote 9), e o M30.

**Objetivo.** Uma fonte única de nomes, e a tela da defesa falando a língua do texto.

**O que o `CONTEXT.md` terá** (na raiz; conteúdo de [ARQ A.1 a A.4], [DOC A6, M19] e o README §4):
1. **O projeto:** Lastrea, estudo 1, estudo 2, Lastrea em uso, organização fictícia.
2. **Dados e camadas:** fonte, landing, bronze, manifesto, silver, unidade (e partes), gold, quarentena da Gold,
   reconciliação, serving, linhagem, captura × vigência.
3. **Pergunta e resposta:** gabarito, com/sem resposta na base, validação/teste, piloto, tipo pedido, contexto,
   trecho, achada/vizinha, resposta gulosa, amostra, saída, citação × evidência, entrega, abstenção / "não consta" /
   barrada, valor barrado, falha técnica, normalização, alucinação, erro sistemático, resposta mal fundamentada.
4. **Controles:** V1–V3, C, P (R1–R3), τ, decisão, curto-circuito.
5. **Configurações e avaliação:** configuração × variante (`base-com-papel` = RAG+C+V+P), juiz, métricas,
   hipóteses, congelamento, selo, rodada única, conferência, laboratório.
6. **Operação:** consulta, registro de consultas, modo ao vivo/reprodução, evento, verificação de dados, política,
   ficha da fonte, pseudônimo, L1/L2, recaptura diária, Selic por SQL.
7. **"Nomes que não usar e por quê":** o mapa do A8 e as 18 linhas de sinônimos de [ARQ A.2].
8. **Números e de onde vêm:** os números-chave com a fonte de cada um; a regra do piloto (A5); os quatro tempos (M25).
9. **Relações do domínio:** Fonte → Ingestão → Unidade → Gold ou quarentena; Pergunta ↔ Unidade; Chamada → Saída →
   Trecho; Configuração → Controles → Decisão → Juiz [ARQ A.4].
10. **Prefixos reservados:** L0–L2, W1–W6, U1–U5, ADR-NN [ARQ A.3, item 4].

| | |
|---|---|
| **Entra no código (só exibição)** | `painel.js`: `ROTULO`, `NOME_CONTROLE`, "com/sem resposta na base", e as `descricao` de V e P sobrescritas na tela; `explorar.py` (`--config` aceita os dois nomes), `conferir_gabarito.py`, `comparar_processadores.relatorio`; `c.nome` no Neo4j; coluna `grupo` no lakehouse; `api/formato.py:83`; `sistema/LEIA-ME.md` §1; `fluxograma.html` |
| **Não entra** | `consistencia.py`, `controles/__init__.py`, `configuracao.py`, `sistema/__init__.py` (fecho); `validacao.py`, `papel.py` (congelados); as chaves do `linhagem.json`, `resultados_*.json` e `perguntas.jsonl`; o PROTOCOLO; o texto |
| **Restrições** | O doc 15 (U1–U5) e o `EQUACOES.md` (estrato → "com resposta na base (A)") passam pelo chat do Claude |
| **Como verificar** | `test_painel_navegador.py` (a tela mostra "RAG+C+V" e nenhum "G0" visível); `test_ferramentas.py`; a saída de `explorar.py resumo` e `pergunta p076` comparada antes/depois (só os rótulos mudam); `verificar.py` em "tudo ok" |
| **Esforço** | M |

### Lote 5: ADRs e diagramas de arquitetura (02 a 05/11, durante a rodada)

**Feito em 30/10, adiantado (antes da rodada).** Os 17 ADRs em `docs/adr/` (os 12 da tabela, os três candidatos
curtos como 13 a 15, o fecho do estudo 2 como 16 e os cinco passos de `executar/` como 17), com o índice em
`docs/adr/LEIA-ME.md`; os seis diagramas em `docs/diagramas/`, com o índice no `LEIA-ME.md` de lá. Os ADRs 12 e 17
já descrevem os cinco passos e o `sistema/chat/open_webui.py` (as notas de 27/10 ainda falavam do comando único).
Os seis renderizam no Mermaid (conferido com o `mmdc`; dois cuidados: nada de ";" nos rótulos, que o Mermaid lê como
fim de linha, nem parênteses dentro de uma classe, que ele lê como método). Os caminhos citados existem. **Falta você
ler e aprovar** (pelo GitHub, que desenha os diagramas sozinho); o D4 é atualizado depois da rodada.

**Objetivo.** Registrar as decisões e desenhar o sistema. É só escrita: não toca código nem gasta a CPU do notebook
enquanto o `responder` roda (pode ser feito na nuvem).

**Os ADRs** (em `docs/adr/NNNN-titulo.md`, formato: Status, Data, Contexto, Decisão, Consequências, Fontes [ARQ B]):

| ADR | Decisão | Data |
|---|---|---|
| 01 | Respostas curtas e verificáveis, julgadas contra gabarito, sem LLM-juiz | 11/10 |
| 02 | Medalhão em cinco camadas; a saída do LLM entra na Bronze como dado não confiável | 11/10 |
| 03 | LLM pequeno e local: `qwen2.5:3b` no Ollama, saída presa ao esquema; `bge-m3` | 10-12/10 |
| 04 | Só CPU, com trava na requisição e registro do processador | 14-15/10 |
| 05 | Busca híbrida BM25 + densa, fundida por RRF (k = 60), com vizinhas até 6.000 caracteres | 11-12/10 |
| 06 | V1–V3 + C, com τ calibrado só na validação; a base não lê o gabarito | 11-15/10 |
| 07 | Congelamento por tag e SHA-256 de cada arquivo; bytes preservados | 15/10, 19/10 |
| 08 | O sistema reutiliza o código congelado pela ponte, com teste de equivalência | 17/10, 22/10 |
| 09 | Lakehouse local (L1): Delta + DuckDB; não PostgreSQL | 24/10 |
| 10 | Estudo 2 pré-registrado | 24-26/10 |
| 11 | Selic por SQL e recaptura diária com quarentena, sem trocar as fontes do experimento | 24-26/10 |
| 12 | Chat Open WebUI em ambiente próprio, API compatível com a OpenAI, uma consulta por vez | 17-22/10 |
| 13-15 | Candidatos curtos: os dois vocabulários (texto × código); a política de dados como arquivo versionado; o nome Lastrea | 17-23/10 |
| 16 (proposta) | O congelamento complementar do fecho e o registro do ambiente (Lote 1). É uma decisão deste plano, não das notas | 27-31/10 |

**Os diagramas** (Mermaid, que o GitHub desenha sozinho; em `docs/diagramas/` [ARQ C]):

| # | Tipo | O que mostra |
|---|---|---|
| D1 | Componentes | As pastas e quem importa, lê ou grava o quê. Em destaque: os 5 congelados + o fecho do `avaliar2`, a seta `experimento2 → sistema`, o ciclo `painel ↔ api.formato`, o `linhagem.json` como centro e os três escritores em `lakehouse/tabelas`. A nota traz um esboço pronto |
| D2 | Sequência | Uma pergunta no sistema: chave → trava → busca → contexto T1…Tk → gulosa → controles sem amostras → 5 amostras → consistência → texto → registro → SSE. Também os caminhos de erro (Ollama fora, `ForaDaGravacao`, pergunta longa) |
| D3 | Fluxo de dados | Landing → Bronze → Silver → Gold → Serving → de volta à Bronze → laboratório → τ, com o comando e o controle de cada passagem e a tag entre calibrar e avaliar |
| D4 | Estados | O estudo 2, do protocolo à 4.4, com os desvios da §9 e os arquivos de cada passo. Situação em 27/10: na conferência humana |
| D5 | Implantação | O notebook: processos, portas, pastas (OneDrive × `%LOCALAPPDATA%`), serviços externos, a tarefa agendada; o que não pode rodar junto |
| D6 | Modelo de domínio | As entidades do CONTEXT.md, com o nome no código entre parênteses |

| | |
|---|---|
| **Não entra** | Mudar qualquer decisão; os diagramas descrevem o que existe |
| **Restrições** | `docs/` é do chat do Claude: combinar quem escreve. Cada ADR cita as fontes de [ARQ B] |
| **Como verificar** | Cada caminho citado existe (o `test_documentacao.py`, quando houver); os diagramas renderizam no GitHub; você lê e aprova os 12 primeiros |
| **Esforço** | M a G (escrita), com pouco tempo seu |

### Lote 6: segurança, LGPD e robustez da demonstração (06 a 08/11)

**A parte livre foi feita em 30/10, adiantada** (a pedido do Daniel). Antes, conferi que nenhum dos 17 arquivos
congelados do fecho importa os arquivos que este lote toca (`api/app.py`, `api/formato.py`, `painel/rotas.py`,
`painel/sessoes.py`, `registro.py`, `retorno.py`, `observabilidade.py`, `governanca.py`, `acesso/senha.py`,
`executar/comum.py`): a rodada do estudo 2 não passa por eles, e o `test_fecho_estudo2.py` continua confirmando os
17 intactos. Os testes vieram primeiro (M18): `testes/test_robustez.py`, no nível 4, falhou no primeiro achado antes
das correções e passa depois.

| Achado | O que mudou |
|---|---|
| A9 (parte livre) | `governanca.verificacoes` não levanta mais erro: cada leitura que falha vira `ok=False` com o erro no detalhe; a gold é lida sem a trava do `camadas.py`, e o hash dos ids virou a 10ª verificação. O cache do painel se refaz quando um arquivo das camadas muda. `/admin/saude` e `/metrics` respondem 200 com a gold cortada ou os vetores apagados |
| A10 (1 a 4) | O `api.log` não leva a pergunta nem o e-mail (só o pseudônimo); `VACUUM` depois de cada `DELETE`; o painel e o terminal avisam que as conversas ficam no Open WebUI; só as 3 cópias mais novas do `webui.db`. Testado: depois de apagar, nenhum arquivo da pasta de dados contém o e-mail |
| A11 (aviso) | A frase da política (`onde`) corrigida; o `COMO_EXECUTAR.md` (seção 1) manda pausar o OneDrive na rodada e na defesa |
| M1 | A chave da API só serve para entrar (`POST /admin/entrar`, auditado) e para o `/metrics`; uma conta de administrador não recebe senha provisória pelo painel (403; só no terminal) |
| M2 | A fila espera no máximo 300 s (`ESPERA_FILA`) e responde "a base está ocupada"; quem fecha a conexão enquanto espera não chama o modelo; a espera vai em `execucao.fila_s` (não nas etapas, para não distorcer a fração de cada etapa); o painel mostra "respondendo desde HH:MM · N na fila" |
| M3 | Na subida, o SHA-256 do `base.py` carregado contra o `testes/congelamento.json` e, ao vivo, o digest dos dois modelos contra a gold e a bronze. Se não bater: alerta crítico (a API não para) |
| M6 | `Registro.textos` devolve todas as consultas de cada texto; `retorno.ligar` escolhe pelo e-mail de quem avaliou e pela mais recente antes da avaliação; sobrando mais de uma, `ambigua=True` (o painel escreve "provável") |
| M7 | As métricas viraram *gauge* sem `_total` (`lastrea_consultas`, `lastrea_avaliacoes`, `..._segundos_soma`) |
| M8 | O chat usa a frase do controle congelado (`validacao.EXPLICACAO`) para V1 a V3, e o `PEDIDO` vem de lá |
| M10 | `governanca.exportar_titular`, `apagar_titular` e `aplicar_retencao`, chamadas pelo terminal e pelo painel |
| B1 | As leituras do registro nas rotas `async` passaram para `asyncio.to_thread` |
| B24 | `executar/comum.girar`: o log gira acima de 5 MB, guardando 3 anteriores |
| B25 | `TrustedHostMiddleware` (127.0.0.1, localhost, host.docker.internal); a trava da entrada conta por conta (5 erros), com um teto geral de 20 por minuto |
| B26 | A entrada recusada vai para a auditoria só com o pseudônimo do que se digitou |
| B27 | A resposta do modelo entra no Markdown com os sinais escapados; o e-mail do cabeçalho só vale com a forma de um e-mail |
| B28 | O `exportar --saida` recusa gravar dentro do repositório fora de `sistema/dados/`. O cadastro que "reabre" (plausível) não foi reproduzido aqui (não há Open WebUI na nuvem); fica mitigado pelo `DEFAULT_USER_ROLE=pending` |

**Contratos que mudaram de propósito** (e os testes junto): a chave no cabeçalho do `/admin` → 401; os nomes das
métricas; 10 verificações em vez de 9; a trava por conta; o `TestClient` com `Host: 127.0.0.1`.

**Fica para depois da avaliação do estudo 2 (≈05/11):** A9 em `camadas.py` (`DadosInconsistentes` no lugar de
`SystemExit`) e A11 em `configuracao.py` (os padrões em `%LOCALAPPDATA%\lastrea\dados`, com a cópia pelo
`sqlite3.backup`). **Depois de 17/11:** o HMAC no pseudônimo (A10, 5) e as sessões ligadas ao chat.

| | |
|---|---|
| **Objetivo** | Fechar as perguntas previsíveis da banca de engenharia e tirar riscos da demonstração ao vivo, antes do ensaio |
| **Entra** | A9 (completo, agora com `camadas.py`), A10, A11, M1, M2, M3, M6, M7, M8, M10, M18 (os testes primeiro), B1, B24, B25, B26, B27, B28 |
| **Não entra** | O `painel.js` além das telas tocadas; o pseudônimo com HMAC e as sessões ligadas ao chat (depois de 17/11); escrever no `webui.db` para apagar conversas (nunca) |
| **Restrições** | Só depois de a avaliação do estudo 2 terminar (≈05/11), porque toca `camadas.py` e `configuracao.py` (fecho). O `test_sistema.py` (equivalência nas 106) não pode quebrar. Os testes que entram no painel pela chave mudam junto com M1 |
| **Como verificar** | Testes novos: dados corrompidos → `/admin/saude` 200 com `ok=False`; nenhum arquivo em `dados/` com o e-mail depois de apagar; caminho padrão fora da pasta do repositório; `Host: evil.example` → 400; duas consultas ao mesmo tempo; *digest* divergente → alerta. `verificar.py` em "tudo ok"; `--reproducao --sem-chat` sobe |
| **Esforço** | G (2 a 3 dias de Claude Code; você aprova as telas) |

### Lote 7: mapa interativo do código (09 a 10/11)

**Objetivo.** Um HTML que se abre sozinho e mostra o repositório como um grafo com zoom, um painel de detalhes, busca
e filtros por camada. Cada nó cita arquivos reais. Fica depois do Lote 6 para mostrar o código final.

**O que o mapa terá:**
- **Camadas (filtros):** `experimento/` (congelado); `experimento2/`; `sistema/` em quatro grupos (ponte; núcleo de
  resposta; borda: api, painel, chat, acesso; operação: registro, governança, observabilidade, retorno);
  `ferramentas/`; `testes/`; `estudo/`; `tcc/`.
- **Marcas:** três níveis de congelamento (tag; `congelamento.json`; fecho complementar). Os nós aparecem com os nomes
  do CONTEXT.md e o nome do código ao lado.
- **Percursos guiados:** uma pergunta no chat (D2); a linhagem de um dado da Landing ao texto (D3); o estudo 2 (D4);
  a recaptura diária.
- **Matrizes:** quem importa quem [ARQ 0.1]; quem lê e grava cada arquivo de dados [ARQ 0.2].
- **Pontos de atenção:** o `linhagem.json` como centro; os três escritores de `tabelas/`; as 19 manipulações de
  `sys.path`.

| | |
|---|---|
| **Como** | A skill `code-map` (modo arquitetura, com os percursos do modo *flow*). O HTML fica no repositório (sugestão: `ferramentas/mapa/`) e pode ser publicado como página privada |
| **Não entra** | Mudar código; documentar `historico/` |
| **Como verificar** | Cada nó aponta um arquivo que existe; os percursos batem com os diagramas D2 a D4; abre sem internet |
| **Esforço** | M |

### Lote 8: reorganizar a documentação (09 a 12/11)

**Objetivo.** Cada documento com um papel só, um dono só, e um caminho de leitura por leitor [DOC, "Proposta de
arquitetura"].

**Entra:** A7, o restante de A3 (`CLAUDE.md` enxuto), M28, M29 (`test_documentacao.py`), M30 (a nota), B34, os
pedidos de texto M13 e B35 (para a fila do doc 14).

**Adiantado em 29/10, a pedido do Daniel** ("não consigo dizer onde começa e nem onde termina o TCC e nem o mesmo
para os códigos"):
- o `COMECE_AQUI.md` na raiz: o TCC em 8 etapas e o código em dois caminhos, cada um com começo e fim; o que é
  núcleo e o que é a mais; qual documento ler. É a porta de entrada que o M28 pedia, e o README passou a apontar
  para ele;
- a subida da Lastrea em cinco passos, um por pasta (`executar/1_preparar` a `5_abrir`), no lugar do
  `python -m sistema.iniciar`, que saiu. O B3 (o Ctrl+C do `iniciar.py`) deixou de existir. A primeira parte do B9 foi feita: a
  gravação da chave mora no `acesso/chave_api.py`, e o `__main__` só a chama.

**A reorganização das pastas da raiz** (decidida em 29/10 para depois da avaliação do estudo 2, ~05/11; **espera a
aprovação do Daniel**). Hoje a raiz está em ordem alfabética. A proposta agrupa as pastas pelo papel que o
`COMECE_AQUI.md` dá a cada uma:

```
Lastrea/
├── COMECE_AQUI.md, README.md, COMO_EXECUTAR.md
├── pesquisa/            o que o TCC prova
│   ├── estudo1/         ← experimento/   (congelado; a tag continua conferida pelo nível 0)
│   ├── estudo2/         ← experimento2/
│   └── contas/          ← estudo/        (os cadernos e o EQUACOES.md)
├── texto/               ← tcc/
├── lastrea/             a demonstração
│   ├── executar/        ← executar/
│   └── sistema/         ← sistema/
├── ferramentas/         além do TCC (a linhagem vai para pesquisa/, se for o caso)
├── testes/  docs/  historico/
```

O que custa:
- os caminhos em todos os documentos, testes e nos dois `congelamento*.json`;
- o `sistema/congelado.py` e o `sistema/configuracao.py`, que só podem mudar depois da avaliação;
- o `python -m sistema...` passa a precisar de `lastrea/` no caminho do Python, o que os passos de `executar/`
  resolvem sozinhos.

O risco é quebrar algo a poucos dias da defesa. A alternativa barata é manter as pastas e deixar o
`COMECE_AQUI.md` como a ordem. Decidir até 06/11; se for feita, num commit só, com o `verificar.py` e um
`test_documentacao.py` (M29) conferindo os caminhos.

| Documento atual | Tipo | Destino |
|---|---|---|
| `README.md` | porta de entrada | **Manter e enxugar.** No alto, os caminhos de leitura: banca, 15 min; engenheiro novo, 1 h; Daniel. A tabela "seção do TCC → código" vai para `docs/MAPA_DO_TCC.md`. "Nomes" vai para o CONTEXT.md |
| `COMO_EXECUTAR.md` | tutorial + guias | **Manter.** O estudo 2 sai para o `experimento2/LEIA-ME.md`; a tabela de comandos antigos (§10) vai para o `historico/LEIA-ME.md` |
| `CLAUDE.md` | instruções do assistente | **Enxugar para ~60 linhas** (A3) |
| `CONTEXT.md` (novo, Lote 4) | referência | Glossário, siglas, números e fontes. Substitui o `docs/NOMES_E_NUMEROS.md` que a nota de documentação propôs |
| `docs/LEIA-ME.md` | índice | **Refazer** com as colunas tipo, para quem, situação e dono; declarar o repositório como fonte e o Projeto como espelho |
| `docs/13_ONDE_ESTAMOS.md` | estado | **O único documento de estado.** O §2 vai para o CONTEXT.md; o §5 vai para o `tcc/LEIA-ME.md`; os §6-7 vão para o `docs/DEFESA.md` |
| `docs/GUIA_DO_TCC_16.md` (+ PDF) | explicação | **Manter.** Sai o estado (§1, §6, §9, §10), que vira link. Escrever como o PDF é gerado |
| `docs/MAPA_DO_TCC.md` (novo) | referência | Cada seção, figura, tabela e quadro do TCC 16 → código, dados, caderno, painel |
| `docs/DEFESA.md` (novo) ou o doc 16 ampliado | guia prático | **Juntar** o doc 13 §6-7 com o doc 16 (já corrigido no A6) e o checklist do dia [SEG] |
| `docs/11_...` | registro | **Dividir depois de 17/11** (M31). Agora: marcar as pendências 33 e 35 e escrever "o que falta está no doc 13" |
| `docs/12_...` | registro | **Manter congelado**, com a linha "continua valendo para os números do piloto" (B33) |
| `docs/14_FILA_DO_TEXTO.md` | estado do texto | **Manter até 17/11**, com uma coluna de situação; depois, para `historico/` |
| docs 15, 17, 18, 19 | explicação | **Manter.** 15: U1–U5; 18 §8.6: "plano superado"; 19 §5: "proposta de 24/10" |
| `docs/16_ROTEIRO_DA_DEMONSTRACAO.md` | guia prático | **Juntar** no `DEFESA.md` (ou manter corrigido) |
| `docs/Guia do TCC.pdf` (13/10) | retrato | **Aposentar** para `historico/documentos/`; o atual vira `GUIA_DO_TCC_16.pdf` |
| `experimento2/PROTOCOLO.md` | registro | **Não mexer** (só a §9) |
| `experimento2/LEIA-ME.md` (novo, Lote 1) | guia + estado do estudo 2 | Já criado |
| `tcc/LEIA-ME.md` | guia prático | Reescrito no Lote 3; recebe o "como revisar" do doc 13 §5 e do Guia §9 |
| `tcc/fonte/LEIA-ME.md`, `testes/LEIA-ME.md`, `sistema/LEIA-ME.md`, `sistema/chat/LEIA-ME.md`, `ferramentas/*/LEIA-ME.md`, `estudo/LEIA-ME.md`, `EQUACOES.md` | referência / tutorial | **Manter**, já corrigidos nos Lotes 3 e 4. O `testes/LEIA-ME` ganha o `test_documentacao.py` |
| `historico/LEIA-ME.md` | índice | **Manter**; recebe a tabela de comandos antigos |

| | |
|---|---|
| **Não entra** | Reescrever entradas de diário; `historico/`; a seção do doc 14 com os hashes; o README §6 (a prova do congelamento está certa: só não repetir em outros lugares) |
| **Restrições** | `docs/` com o chat do Claude; o `CLAUDE.md` com o seu aval; nada de texto sem aprovação frase a frase |
| **Como verificar** | `test_documentacao.py` no nível 4 (caminhos, termos proibidos, números do doc 13 contra o JSON); `verificar.py` em "tudo ok" |
| **Esforço** | G |

### Lote 9: testes e ferramentas baratos (11 a 13/11)

| | |
|---|---|
| **Objetivo** | Um `verificar` mais rápido e honesto, e um build do texto reprodutível, sem refatoração grande |
| **Entra** | M16 (o `test_texto.py`), M17 (`--rapido`), M19 (só a flag de *bytecode*), M24 (os locks), B11, B15, B16, B18, B19, B20, B21, B22, B23 (depois do selo), B29, B30 (o limite de download) |
| **Não entra** | `comum.py` e a ponte única (M19, M20); o pytest; o `painel.js` |
| **Restrições** | O `test_ferramentas.py:263` passa a esperar `SystemExit` (B15). O `.docx` com data fixa muda de bytes uma vez: commit à parte |
| **Como verificar** | `verificar.py` completo em "tudo ok"; `--rapido` ~55 s mais curto; nenhuma pasta temporária sobrando; nenhum `__pycache__` novo em `experimento/`; o `.docx` gerado duas vezes sai igual |
| **Esforço** | M |

### Lote 10: fechar para a entrega (14 a 16/11)

| | |
|---|---|
| **Objetivo** | Nenhuma mudança de código nos últimos dias; tudo conferido |
| **Entra** | `verificar.py` em "tudo ok" na véspera; o doc 13 atualizado; o ensaio com o checklist do dia [SEG] (pausar o OneDrive, desativar a tarefa, copiar os bancos, conferir os *digests*, não rodar `ollama pull`, plano B `--reproducao`, uma pergunta por vez, terminal fora do telão, dados de colegas apagados ou contas `@exemplo.com`); "Andamento" no doc 11; `git push` |
| **Não entra** | Qualquer refatoração; `git push --tags` no repositório Faculdade |
| **Como verificar** | Gerar o `TCC_16_com_glossario.pdf` e conferir as 25 páginas e as 52 citações; abrir o painel no modo reprodução e passar pela p076, p104, p025, p041, p074 e p068 |
| **Esforço** | P |

**Divergência de datas a decidir.** O doc 13 diz "ensaiar antes de 09/11", e o Guia, "até 15/11" [DOC A8]. Este plano
põe a robustez da demonstração (Lote 6) antes de 09/11 e o ensaio final no Lote 10. Se o ensaio for antes de 09/11, o
Lote 6 precisa terminar em 08/11 sem folga.

---

## 5. Depois da entrega (17/11)

| O que fica | Por que esperar |
|---|---|
| Dividir o `painel.js` em módulos (M21) | É G e mexe na tela que a banca vai ver; o risco não compensa antes da defesa |
| Migrar para o pytest (B22, [FER 37]) | 7 testes rodam tudo na importação e 2 chamam `argparse`, o que quebra a coleta; o ganho não paga o risco agora |
| `ferramentas/comum.py`, uma ponte única para o congelado, `pyproject.toml` (M19, [ARQ P07, P20]) | Mexe em ~18 arquivos; o teste dourado (M15) já protege, mas não há tempo para revisar com calma |
| Dividir o `exportar()` (M20) | É só legibilidade; a saída não muda |
| Um pacote `nucleo/` versionado entre o estudo e o sistema (M22) | Muda o sentido das dependências; só depois da 4.4, com uma tag |
| As mudanças nos congelados: uma leitura só da citação, aviso no contrato, descrições "V"/"P", função pública de valores, `importlib` na ponte (B12) | Valor baixo; a ponte por `importlib` pode quebrar o `import base` interno do `avaliar` [SIS D5] |
| Renomear `REGISTRO` → `DISPONIVEIS`, `lakehouse.py conferir` → `verificar`, a propriedade `papel` do Neo4j ([ARQ A.2, itens 10, 11, 14]) | São nomes internos; o CONTEXT.md já explica |
| Quarentena da recaptura com estado e alertas no painel (M12, M13 opção 1) | Pede MERGE e uma tabela nova; o texto pode ser ajustado antes |
| Governança em subpacote, adaptador do Open WebUI, armazenamento comum do lakehouse e *time travel* por tabela, catálogo de verificações (B31) | Organização sem efeito para a banca |
| Dividir o doc 11 (M31) e refazer a parte A do caderno 01 (M30) | G; a nota no topo resolve até lá |
| HMAC no pseudônimo e sessões do painel ligadas ao perfil no chat ([SEG A2 item 5, A17]) | Sistema local com um administrador; o limite fica declarado |
| L2 (Databricks Free Edition), dbt × Lakeflow, R3 (CVM/DOU), GPU, OAuth (doc 13 §4) | Já decididos para depois da entrega |

---

## 6. Não mexer

| O quê | Por quê |
|---|---|
| `experimento/` inteira, inclusive o `README.md` interno (que ainda diz `codigo-base`), o `resultados_piloto.json`, o `timeout=1800` e o `digest_modelo` do `base.py` | É a prova do TCC (tag + SHA-256). As correções só **chamam** ou **envolvem** essas funções e **explicam** fora da pasta. Também não apagar o `experimento/__pycache__/` à mão: o nível 0 o ignora; basta não recriá-lo |
| `testes/congelamento.json` e a tag `protocolo-congelado`; nunca `git push --tags` no Faculdade | O GitHub recusa o histórico da tag |
| `experimento2/avaliar2.py`, `congelamento.json`, `congelamento_avaliar2.json`; o `PROTOCOLO.md` fora da §9 (inclusive "estrato A/C", "H2" e "R1–R3" dele); o `estudo2.py` até o selo | Pré-registro |
| Os 5 congelados de `sistema/` (`congelado.py`, `controles/papel.py`, `controles/validacao.py`, `resposta/responder.py`, `resposta/tipo_pedido.py`) e, até a avaliação, os 12 do fecho | Estudo 2. Não dá para pôr um aviso dentro deles: mudaria o SHA |
| As chaves dos dados: B0…A3, `erro_g0`, `estrato`, `entrega`/`acerto`, `H2_consistencia`, `--estrato A\|C`, os rótulos `"R1".."R3"` | São o contrato com o painel, os cadernos, o Neo4j, o lakehouse e os testes. O vocabulário novo entra só na exibição |
| Os números fixados nos testes (742 respostas, 28/25 de LLM, 74/25/16 de RAG+V…) | São os números oficiais, de propósito |
| O caminho de resposta e o teste de equivalência (106 × 4; curto-circuito de 396 contra 636 chamadas) | É o núcleo provado |
| A segurança do painel: CSP sem script embutido, `esc()` nas ~80 interpolações, lista fechada de estáticos, `no-store`, sessão de 256 bits em memória, link de uso único no `#fragmento`, trava de 5 erros, `hmac.compare_digest`, só o hash da chave, `HASH_FALSO`, limite de 72 bytes do bcrypt, backup antes de redefinir a senha, `mode=ro` no `webui.db`, tudo em `127.0.0.1` | Bem feito; é bom para dizer na defesa [SIS; SEG] |
| SQL sempre com parâmetros e `with closing(...) as con, con:` | Correto e seguro com threads |
| O `formato.py` nunca mostrar o valor barrado; o "Não encontrei" devolver à fonte | É o comportamento central do TCC |
| O *streaming* com `reasoning_content` e sinais de vida; as tarefas de fundo sem LLM; o log sem e-mail nem pergunta no `eventos.jsonl`; a escrita do evento que não derruba a resposta | Funciona e é simples |
| O modo reprodução (`gravado.py`, `ForaDaGravacao`) | É o plano B da defesa |
| `configuracao.py` (imutável, τ do `tau.json`, compatível com `PLATAFORMA_`), a `politica_de_dados.json`, os adaptadores de busca de 13 a 15 linhas, os `Protocol` de `contratos.py` | Simples o bastante; nada de hierarquias ou fábricas novas sem um segundo uso real |
| As docstrings que explicam o porquê, em português | Atendem ao "explique linha a linha"; corrigir as desatualizadas, não encurtar |
| O desenho do R1 (quarentena em vez de troca automática) e do R2 (DuckDB e citação da linha) | São a tese |
| `historico/` inteiro; as entradas "Andamento" já escritas; as decisões datadas dos docs 18 (§7-8) e 19 (§7); a seção do doc 14 com os hashes do TCC 15 impresso; `tcc/TCC_15*` | São registros do dia |
| O `webui.db`: nada de escrever nele à mão | O único ponto de escrita continua sendo o `senha.py`, com cópia antes |
| O README §6 (a prova do congelamento e o porquê de a tag ficar só no disco) | Está certo; só não repetir em outros lugares |
