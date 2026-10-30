# Estudo 2: o controle do papel do valor fora da amostra (protocolo pré-registrado)

**Situação:** **aprovado pelo Daniel em 24/10/2026** (a comunicar ao orientador), com o download dos dois modelos
(gerador `llama3.1:8b`, 2º conferente `gemma2:9b`). Congelado no commit `9b9e2d5` e no `experimento2/congelamento.json`, que o `testes/test_estudo2.py` confere a cada `verificar.py` (o proxy da nuvem não envia marcas; a tag `estudo2-congelado` o Daniel cria no Windows). Daqui em diante, nada nesta
página muda sem um registro na seção 9 (desvios), com data e motivo.

**Por que existe.** No estudo 1 (o TCC), 14 dos 24 erros de RAG trouxeram um valor do trecho citado que responde a
outra pergunta, e passaram pela validação estrutural. O controle do papel do valor (`sistema/controles/papel.py`,
três regras auditáveis: R1 extremo, R2 faixa de prazo, R3 assunto) barra 16 dos 20 desses erros nas 106 perguntas sem
barrar nenhuma resposta certa. Mas as regras foram escritas olhando esses erros, então esse número é otimista. O
estudo 2 mede o efeito num conjunto **novo**, escrito sem olhar as regras, com o controle congelado antes.

O estudo 1 não muda: `experimento/` continua congelada, e nenhum número do TCC 15 é recalculado.

---

## 1. Hipóteses

- **H2 (primária).** Com o controle do papel do valor, o risco é menor: H~0~: risco(RAG+V+P) ≥ risco(RAG+V);
  H~1~: risco(RAG+V+P) < risco(RAG+V).
- **Secundária (custo).** A diferença de revocação, RAG+V+P − RAG+V, com IC de 95% (o controle não deveria barrar
  respostas certas).
- **Exploratórias.** O efeito por regra (R1, R2, R3), por estrato (A e C) e a tipologia dos erros que passam.

## 2. Configurações

Todas vêm da **mesma resposta gulosa** de cada pergunta (uma chamada ao modelo por pergunta), avaliada três vezes:

| Nome | O que entrega |
|---|---|
| RAG | a resposta gulosa, sem controle |
| RAG+V | só se aprovada em V1 (formato), V2 (integridade referencial) e V3 (ancoragem), as funções congeladas do estudo 1 |
| RAG+V+P | só se aprovada em V e no papel do valor (R1 a R3) |

Sem a consistência: no estudo 1 ela não discriminou (*G* = 0,05) e custa cinco chamadas a mais. O modelo, a
instrução, a busca, o contexto e o juiz são os do estudo 1, chamados pela ponte `sistema/congelado.py`; só CPU; o
modelo recém-carregado no início; as perguntas na ordem da lista selada, sem outras chamadas no meio. **No Windows**,
como o estudo 1 (não no WSL), e com a versão do Ollama registrada em cada arquivo gerado: se não for a 0.40.3 do
estudo 1, entra como desvio na seção 9.

## 3. Análise

- Δ = risco(RAG+V) − risco(RAG+V+P), por *bootstrap* pareado de perguntas, *B* = 10.000, semente registrada.
- H~0~ é rejeitada ao nível de 5% se o percentil 5 de Δ for positivo (unilateral), como no estudo 1.
- Relevância prática contra uma diferença mínima de 5 pontos percentuais.
- O script de avaliação (`experimento2/avaliar2.py`) é escrito, testado com perguntas plantadas e congelado **antes**
  da rodada (passo 6 da seção 5).

## 4. O conjunto de perguntas

| Item | Regra |
|---|---|
| Tamanho | **120 perguntas**: ~88 do estrato A (a base tem a resposta) e ~32 do C (não tem), a proporção do estudo 1 |
| Por que 120 | *bootstrap* pareado sobre a estrutura do teste do estudo 1: 120 dão 80% de poder para detectar metade do efeito exploratório (−12,6 pontos); o efeito inteiro (−25 pontos) pediria ~31, e −8 pontos, ~300. Conta a refazer no `estudo/06` |
| Fatos do estrato A | só pares (unidade, valor) que o gabarito do estudo 1 **não** usa (há ~89 fatos numéricos livres, além de sim ou não) |
| Sem paráfrases do estudo 1 | é descartada a pergunta nova cujo cosseno (bge-m3) com qualquer pergunta do estudo 1 passe de 0,90 |
| Estrato C | assuntos ausentes do recorte da base, conferidos pelo `experimento/conferir.py` (termos ausentes) |
| Quem propõe | um LLM local de **outra família** (nem Qwen, o avaliado, nem Claude, que já viu as regras do `papel.py`): `llama3.1:8b`, com as palavras de um assessor ou cliente; *prompt*, modelo e *digest* registrados |
| Quem confere | o Daniel, no documento original (não na base), com a página de conferência do estudo 1 |
| Segundo conferente | um LLM de uma **terceira família**, `gemma2:9b`, cego ao gabarito: recebe a pergunta e o trecho do original e responde. O Daniel decide as divergências no original. Relata-se a concordância |
| Regra de parada | se menos de 100 perguntas forem aprovadas até 01/11, roda-se com as aprovadas, e o poder real é relatado |

## 5. Ordem dos passos (cada um registrado no Git)

1. ✅ Aprovar este protocolo (24/10).
2. ✅ **Congelar** (24/10): os SHA-256 da seção 6 em `experimento2/congelamento.json`, conferidos pelo teste; a tag `estudo2-congelado` aponta para o commit `9b9e2d5`.
3. Gerar as candidatas (o LLM de outra família) e a lista de exclusão do estudo 1.
4. Conferir (Daniel) e rodar o segundo conferente; filtrar as paráfrases.
5. **Selar** a lista final por SHA-256 (o *hash* entra no Git antes de qualquer resposta).
6. Escrever, testar e congelar o `avaliar2.py`.
7. **Rodar uma única vez** (só a gulosa; ~1 a 2 h de CPU no notebook).
8. Avaliar e escrever a subseção do TCC.

## 6. Arquivos congelados (SHA-256 em 24/10/2026)

| Arquivo | SHA-256 |
|---|---|
| `sistema/controles/papel.py` | `c6a86c6c0393fa6f3dfe3f2ebc7ab30b16493a359a1c971c4d148200e394e43b` |
| `sistema/controles/validacao.py` | `a3a0be2df5c5b2338497935eb9466b1447d2b5285e3e391a2713c6fcf4ac3186` |
| `sistema/congelado.py` | `3aef508330683d672768fe3d0d0d4dd6dd5438ceb6ae162be7cc90220a271dd5` |
| `sistema/resposta/responder.py` | `a164aaef0439c106777c428257b1f805b9dd36b8b5d789af2db70e6a9dbe7c08` |
| `sistema/resposta/tipo_pedido.py` | `f8fbe814f79215d483bdaf08dc7797bc9cfb5f4ecb64afcfc0226b08cb2aa918` |
| `experimento/` inteira | a do `testes/congelamento.json` (nível 0 do `verificar.py`) |

## 7. Ameaças à validade, declaradas antes

- **O mesmo corpus.** As perguntas são novas, mas as 110 unidades são as mesmas; o efeito vale para esta base.
- **Quem propõe as perguntas muda** (outra família de LLM), o que pode mudar o estilo das perguntas e a taxa de erro.
- **O conferente é um só humano**, triangulado por um LLM, não por um segundo humano.
- **O autor conhece as regras.** A conferência humana julga só se a resposta está no original, não se o controle
  vai barrar; o filtro de paráfrases e o gerador externo reduzem o viés de escolher perguntas fáceis para o controle.

## 8. O que entra no TCC

Uma subseção curta em Resultados (4.4), com a mesma estrutura da 4.2: entregues certas e erradas, risco e revocação
com IC, o teste de H2 e o efeito por regra. Se H2 não for rejeitada, o resultado entra do mesmo jeito.

## 9. Desvios do protocolo

| Data | Desvio | Motivo |
|---|---|---|
| 24/10/2026 | o Ollama do notebook está na versão **0.40.6** (cliente), e não na 0.40.3 do estudo 1; a versão do servidor fica gravada em cada arquivo gerado | o Ollama do Windows se atualiza sozinho. A comparação do estudo 2 é interna (RAG+V e RAG+V+P sobre a mesma resposta gulosa) e não é afetada; comparar o nível de risco com o do estudo 1 fica com essa ressalva |
| 25/10/2026 | **a 1ª geração das candidatas caiu e foi refeita** (passo 3). As 110 unidades geraram 122 candidatas com resposta na base, mas a 1ª chamada das sem resposta passou de 30 min e o programa parou antes de gravar (nada foi conferido, selado ou respondido). Na nova geração: (a) cada resposta do modelo é gravada num diário (`experimento2/*.diario.jsonl`) e a execução retoma de onde parou; (b) cada chamada tem limite de tokens na resposta (`num_predict`: 600 nas candidatas com resposta, 1.000 nas sem resposta, 60 no 2º conferente); (c) no *prompt* das sem resposta, a lista de seções vai agrupada por fonte, sem os títulos "Art. 1", "Art. 2"… repetidos (a mesma informação, ~1.000 tokens em vez de ~2.900, numa janela de 4.096), e cada rodada pede 8 perguntas em vez de 15, até 30 rodadas | a lista longa mais 15 perguntas passava da janela de contexto, e sem limite o modelo não parava. O gerador, a temperatura, a semente, o *prompt* das candidatas com resposta e todos os filtros são os mesmos; a conferência humana e o selo continuam antes de qualquer resposta |
| 25/10/2026 | **desvio 3, aprovado pelo Daniel às 9h27** (passo 3, antes de qualquer conferência). A geração da noite deu 122 candidatas com resposta na base e só 1 sem resposta, e o 2º conferente (`gemma2:9b`) concordou em 52 de 114 (46%). Mudanças: (a) uma pergunta de sim ou não não pode começar por palavra interrogativa (qual, quais, quem, quando, como, quanto…): as 38 abertas rotuladas "booleano" (por exemplo, "Qual é o tipo de Tesouro que é prefixado?", "Sim") foram todas reprovadas pelo 2º conferente; (b) uma 2ª passada nas 110 unidades, com o mesmo *prompt* e outra semente (semente + 10.000), porque o filtro deixa 83 candidatas para uma meta de 88 aprovadas; (c) nas perguntas sem resposta na base, o gerador não vê mais a lista de seções (com ela, o `llama3.1:8b` reescrevia as próprias seções: 1 aproveitada em 30 rodadas); pede perguntas variadas e específicas, e o filtro de termos decide o que está fora do recorte; (d) o 2º conferente responde com até 150 tokens (com 60, 5 respostas foram cortadas), e o diário dele passa a ser indexado pelo texto da pergunta | o gerador de outra família errou o rótulo e a tarefa negativa; o 2º conferente mostrou isso, como previsto. Modelos, temperaturas, o *prompt* das perguntas com resposta, os filtros de valor e de paráfrase, a conferência humana e o selo não mudam. Concordância do 2º conferente no estudo 1: 65 de 78 (83%) |
| 27/10/2026 | **reforço do registro, não de método** (docs/21, CR1 e CR2; antes da conferência e do selo): (a) o congelamento passa a cobrir os 12 arquivos de `sistema/` que a rodada do `avaliar2.py` também carrega e que não estavam na seção 6 (`testes/congelamento_fecho_estudo2.json`, conferido pelo `testes/test_fecho_estudo2.py`, que recalcula o fecho a cada execução); (b) antes do `responder`, o `ferramentas/estudo2/preparar_rodada.py` recusa a rodada se a configuração efetiva não for `qwen2.5:3b`, `bge-m3` e só CPU, se os digests não forem os do estudo 1, se houver modelo na memória do Ollama, se a porta 8000 estiver ocupada ou se houver mudança sem commit nos arquivos da rodada, e grava `experimento2/ambiente_rodada.json` com a versão do Ollama (a exigência da seção 2, que o `avaliar2.py` não cumpre sozinho), os digests, Python, NumPy e o SHA-256 do fecho | nada do método muda: os mesmos arquivos, o mesmo modelo e a mesma rodada; só se torna verificável o que já era exigido |
| 29/10/2026 | **reforço da ferramenta da conferência, não do método** (passo 4, antes de qualquer decisão: o `conferencia.jsonl` estava vazio): a conferência humana pode ser feita numa janela, `ferramentas/estudo2/conferir_janela.py`, que grava no mesmo `experimento2/conferencia.jsonl`, no mesmo formato e com as mesmas três decisões e os mesmos motivos do `estudo2.py conferir` (o terminal continua valendo). Ela mostra o original inteiro (o terminal cortava em 2.500 caracteres), com o segmento que tem o valor marcado e uma busca nas 4 fontes. A resposta do 2º conferente fica **oculta até a primeira decisão** de cada candidata e aparece ao rever; trocar uma decisão acrescenta uma linha (vale a última, como no `selar`), e a primeira fica no registro. As 13 divergências do 2º conferente no gabarito do estudo 1 são decididas na mesma janela (`--estudo1`), em `experimento2/conferencia_estudo1.jsonl`; o gabarito do estudo 1 não muda | a janela pedida pelo Daniel (29/10) para conferir com o original à vista, como na conferência do estudo 1. Ocultar o 2º conferente até a primeira decisão mantém as duas conferências independentes, e o registro das trocas permite relatar a concordância antes e depois da revisão das divergências. Testado por `testes/test_conferir_janela.py` (formato, recusas e o `selar` de ponta a ponta numa pasta temporária) |
| 30/10/2026 | **a pasta e o ambiente mudam de lugar, não o método** (antes da conferência e do selo): o repositório sai do OneDrive para `C:\Lastrea`, clonado do GitHub, e o ambiente Python passa a ser `C:\Lastrea\.venv`, criado do zero com o `requirements.txt` (`executar/0_mudar_de_pasta/mudar_de_pasta.ps1`). Os arquivos da rodada vêm do mesmo commit, e o script só termina se o `verificar.py` der "tudo ok" no ambiente novo, o que inclui a equivalência do sistema nas 106 perguntas (`test_sistema.py`), o congelamento (nível 0) e o fecho (`test_fecho_estudo2.py`). As versões de Python e NumPy do ambiente novo ficam gravadas no `ambiente_rodada.json` pelo `preparar_rodada.py`, como já previa a linha de 27/10 | o OneDrive prendia arquivos da pasta `.git` e sincronizaria o banco de consultas e os dados da rodada no meio de uma escrita (docs/21, A11). Mudar antes do selo, e não entre o selo e a rodada, mantém a rodada inteira num ambiente só |
