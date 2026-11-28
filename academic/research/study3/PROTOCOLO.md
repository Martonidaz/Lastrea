# Estudo 3: as perguntas de um terceiro gerador (protocolo pré-registrado)

**Situação:** **aprovado pelo Daniel em 22/11/2026**, com a H3 (a validação) como hipótese primária. Nada roda antes
do congelamento (seção 5). Daqui em diante, nada nesta página muda sem um registro na seção 9 (desvios), com data e
motivo.

**Decisões do Daniel em 22/11:** um Gemma propõe as perguntas e um Mistral confere às cegas (`gemma2:9b` e
`mistral:7b`); 120 perguntas, com o desenho do estudo 2; o engenheiro escolhe o modelo de cada papel no painel
(Operação › Configuração, `serving/models/roles.py`); e o Mistral também confere às cegas as 106 perguntas do estudo 1.

**Por que existe.** As 106 perguntas do estudo 1 foram propostas por um LLM distinto do avaliado, com as palavras de
um assessor ou cliente. Esse é o ponto mais delicado do TCC: quem escreve as perguntas pode, sem querer, escrever
perguntas fáceis (ou difíceis) para a Lastrea, e o resultado passaria a medir o gerador, não o sistema. O estudo 2
já usa um gerador de outra família (o `llama3.1:8b`). O estudo 3 repete o desenho com um **terceiro** gerador, de
outra família (o `gemma2:9b`), e um conferente cego de uma **quarta** (o `mistral:7b`). Se os efeitos se repetirem com
perguntas de dois geradores independentes, eles não são um artefato de quem escreveu as perguntas.

O estudo 1 não muda: `lastrea/frozen_experiment/` continua congelada, e nenhum número do texto é recalculado. O
estudo 2 também não muda: ele roda antes, no ramo dele, e o estudo 3 só lê o que ele gravou (para não repetir fatos).

---

## 1. Hipóteses

- **H3 (primária).** Com a validação, o risco é menor nas perguntas do terceiro gerador:
  H~0~: risco(RAG+V) ≥ risco(RAG); H~1~: risco(RAG+V) < risco(RAG). É a afirmação central do TCC, agora em perguntas
  que nem o avaliado, nem o Claude, nem o gerador do estudo 2 escreveram.
- **Secundária (a réplica do estudo 2).** A H2 do estudo 2 nas perguntas novas: risco(RAG+V+P) < risco(RAG+V), e o
  custo na revocação, com IC de 95%.
- **Exploratórias.** A diferença entre os geradores (os mesmos Δ no estudo 2 e no estudo 3, lado a lado, sem teste
  formal); o efeito por estrato (A e C); a concordância do Mistral com o gabarito do estudo 1 e do estudo 3.

## 2. Configurações

Como no estudo 2: todas vêm da **mesma resposta gulosa** de cada pergunta (uma chamada ao modelo por pergunta),
avaliada três vezes:

| Nome | O que entrega |
|---|---|
| RAG | a resposta gulosa, sem controle |
| RAG+V | só se aprovada em V1 (formato), V2 (integridade referencial) e V3 (ancoragem), as funções congeladas do estudo 1 |
| RAG+V+P | só se aprovada em V e no papel do valor (R1 a R3), congelado no estudo 2 |

Sem a consistência, pelo mesmo motivo do estudo 2 (no estudo 1, *G* = 0,05, e ela custa cinco chamadas a mais). Quem
responde é o `qwen2.5:3b`, o do estudo 1, com a instrução, a busca, o contexto e o juiz do estudo 1; só CPU; no
Windows; a versão do Ollama registrada em cada arquivo gerado.

## 3. Análise

- Δ = risco(RAG) − risco(RAG+V) (H3) e risco(RAG+V) − risco(RAG+V+P) (H2), por *bootstrap* pareado de perguntas,
  *B* = 10.000, semente registrada.
- H~0~ é rejeitada ao nível de 5% se o percentil 5 de Δ for positivo (unilateral), como nos estudos 1 e 2.
- Relevância prática contra uma diferença mínima de 5 pontos percentuais.
- O script de avaliação (`avaliar3.py`) é escrito, testado com perguntas plantadas e congelado **antes** da rodada.

## 4. As perguntas

| Item | Regra |
|---|---|
| Tamanho | **120 perguntas**: ~88 do estrato A (a base tem a resposta) e ~32 do C (não tem), como no estudo 2 |
| Fatos do estrato A | só pares (unidade, valor) que **nem** o gabarito do estudo 1 **nem** as perguntas do estudo 2 usam |
| Sem paráfrases | é descartada a pergunta nova cujo cosseno (bge-m3) com qualquer pergunta dos estudos 1 ou 2 passe de 0,90 |
| Estrato C | assuntos ausentes do recorte da base, conferidos pelos termos ausentes (`conferir.py`, congelado) |
| Quem propõe | o modelo do papel **gerar** (o `gemma2:9b`), com as palavras de um assessor ou cliente, sem ver a lista de seções da base (o desvio 3 do estudo 2); *prompt*, modelo, *digest* e versão do Ollama registrados |
| Quem confere | o Daniel, no documento original (não na base), com a página de conferência do estudo 1 |
| Segundo conferente | o modelo do papel **conferir** (o `mistral:7b`), cego ao gabarito: recebe a pergunta e o trecho do original e responde. O Daniel decide as divergências no original. Relata-se a concordância |
| Regra de parada | se menos de 100 perguntas forem aprovadas, roda-se com as aprovadas, e o poder real é relatado |

**O Mistral no estudo 1.** O mesmo segundo conferente, cego, nas 106 perguntas do estudo 1 (só o estrato A tem um
valor a conferir). O gabarito não muda: relata-se a concordância, ao lado da do `gemma2:9b` no estudo 2, e o Daniel
olha no original cada divergência.

## 5. Ordem dos passos (cada um registrado no Git)

1. ✅ Aprovar este protocolo (o Daniel, 22/11).
2. ✅ **Congelar** (22/11): os SHA-256 do `estudo3.py` e do `avaliar3.py` no `congelamento.json`, conferidos a cada `verify` (`tests/test_estudo3.py`).
3. Gerar as candidatas (o `gemma2:9b`) e a lista de exclusão (os estudos 1 e 2).
4. Conferir (o Daniel) e rodar o segundo conferente (o `mistral:7b`); filtrar as paráfrases.
5. **Selar** a lista final por SHA-256 (o *hash* entra no Git antes de qualquer resposta).
6. **Rodar uma única vez** (só a gulosa; ~1 a 2 h de CPU no notebook).
7. Avaliar e escrever a subseção do texto.

Em paralelo, a qualquer momento: o Mistral nas 106 do estudo 1 (~30 a 60 min de CPU), que não depende dos passos acima.

**O calendário.** A conferência do estudo 2 ainda está pendente, e a do estudo 3 é do mesmo tamanho (120 perguntas,
cada uma no original). Antes da defesa cabe, com folga, o passo 3 e o Mistral no estudo 1; a conferência e a rodada
do estudo 3 podem ficar para depois dela, relatadas como trabalho em andamento.

## 6. Arquivos congelados (SHA-256 em 22/11/2026)

| Arquivo | SHA-256 |
|---|---|
| `estudo3.py` | `c8025439d959706bc3095d1ed1bb2bbc55db0207db661901af105097ed0350e6` |
| `avaliar3.py` | `a39b9a63ddf987cb6f428581f66d2ba4c95ce56a4da670dd2d206e561a4dda99` |

## 9. Desvios

(nenhum)
