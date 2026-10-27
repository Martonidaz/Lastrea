# Revisão do código: ferramentas/, experimento2/, testes/ e tcc/fonte/*.py

Revisão feita em 27/10/2026, no ramo `tcc16-objetividade` (commit `43bd67b`), só leitura: nenhum arquivo do
repositório foi editado, criado ou apagado (`git status` vazio antes e depois). Rodei `python3 testes/verificar.py`
(com PYTHONDONTWRITEBYTECODE=1) e três scripts de medição na pasta temporária da sessão.

## Resumo

1. O código é enxuto e bem comentado. Achei **um defeito sério**: a recaptura diária (R1) cai inteira e não grava
   nada quando uma fonte devolve um arquivo que não dá para extrair. Simulei uma página de bloqueio no lugar do PDF
   do FGC: `PdfminerException` e nenhuma linha gravada, nem a das outras 3 fontes (achado 1).
2. Há um risco de **perder dados** no lakehouse: o histórico do R1 e do R2 fica em `tabelas/`, que a documentação
   chama de "regenerável" (achado 2). O `conferir_citacoes.py` nunca falha, e o texto do TCC não tem teste (3 e 33).
3. Duplicação: as mesmas constantes e regras aparecem em 3 a 5 lugares (CONFIGS, a regex da V2, MOTIVO_DA_REGRA, o
   manifesto vigente, o RAIZ, o `sys.path` e a "impressão" de experimento/). Um `ferramentas/comum.py` e um
   `testes/apoio.py` resolvem.
4. Os testes: o `verificar.py` levou **1 min 46 s** aqui (Linux; no Windows, 3 a 4 min). O `test_recaptura.py` toma
   59 s, e **54 s deles** são a reconstrução do PDF da Receita (achado 30). Os docs ainda dizem "~1 minuto" e não
   listam 5 dos testes.
5. Vocabulário: o `explorar.py`, que é usado na apresentação, ainda mostra B0/G0/G1/A1/A3 e "estrato A/C". A
   tradução para LLM/RAG/RAG+V/RAG+C/RAG+C+V e "com/sem resposta na base" deve ficar só na exibição, sem mexer nas
   chaves do `linhagem.json` (achado 27). O pytest **não** compensa antes de 17/11 (achado 37).

Legenda: gravidade (Crítica / Alta / Média / Baixa) · esforço P (< 1 h), M (meio dia), G (> 1 dia) · restrição:
**livre**, **esperar o selo** (estudo2.py) ou **congelado** (só registro, não mexer).

---

## A. Defeitos reais

### 1. Alta · `ferramentas/recaptura/recapturar.py:111-125` (função `executar`)
- **Problema:** uma exceção na extração (`comparar` → `base.ingerir` → pdfplumber) derruba a execução inteira, e
  `acrescentar` (linha 126) nunca roda.
- **Cenário:** um site do governo devolve a página de "não sou robô" (HTML com status 200) no lugar do PDF. Testei
  isso com o FGC, num download falso e numa pasta temporária: deu `pdfplumber...PdfminerException: No /Root object!
  - Is this really a PDF?` e **nenhuma** linha em `recaptura_fontes`, nem as das 3 fontes que estavam certas. A tarefa
  agendada falha todo dia em silêncio (o erro só fica no `recaptura.log`). Depois de 2 dias, o alerta de frescor
  acusa as 4 fontes, quando 3 estavam em dia. `http.client.IncompleteRead` (um `HTTPException`, que não é `OSError`)
  também escapa do `except (OSError, ValueError)` da linha 113.
- **Por que importa:** a 1ª execução de verdade do R1 é no notebook (CLAUDE.md, item 7), e os sites da Receita e do FGC
  têm proteção contra robôs.
- **Correção:** envolver as linhas 120-124 em `try/except Exception as erro`: gravar `linha["erro"] = f"extração:
  {type(erro).__name__}: {erro}"[:300]` com `ok=True` e `mudou=True`, e uma linha de quarentena para a fonte inteira
  (`unidade=f"{fonte}:*"`, `mudanca="nao_extraida"`). Acrescentar `http.client.HTTPException` no `except` do
  download. Teste novo no `test_recaptura.py`: o download devolve HTML no lugar do PDF do FGC (0,8 s).
- **Esforço:** P · **Restrição:** livre.

### 2. Média · `ferramentas/lakehouse/.gitignore:2`, `lakehouse/LEIA-ME.md:4`, `lakehouse.py:14`
- **Problema:** `tabelas/` é descrita como "fora do Git, regenerável", mas o R1 (`recaptura_fontes`,
  `recaptura_quarentena`, `recapturar.py:40`) e o R2 (`fonte_selic`, `selic.py:30`) gravam nela um histórico que
  **não** se regenera.
- **Cenário:** o Daniel apaga `tabelas/` para refazer o L1 do zero, e com ela vão embora semanas de capturas diárias
  e o *time travel* da Selic.
- **Correção:** gravar o R1 e o R2 numa pasta própria (por exemplo, `ferramentas/lakehouse/historico/`) e fazer o
  `lakehouse.conectar` registrar as duas pastas. Ou, no mínimo, corrigir o LEIA-ME e o comentário do .gitignore:
  "regenerável, exceto recaptura_* e fonte_selic". Os testes passam `pasta=` e não mudam.
- **Esforço:** P · **Restrição:** livre.

### 3. Média · `tcc/fonte/conferir_citacoes.py:109-113`
- **Problema:** o script só imprime: termina com código 0 mesmo com citação sem referência, e não está no
  `verificar.py`.
- **Por que importa:** é a conferência de citações × referências de um texto com 52 referências; uma referência
  órfã passa sem ninguém ver se a saída não for lida.
- **Correção:** `sys.exit(1 if sem_ref or nao_citadas else 0)`. Usar `Path(__file__).with_name("conteudo.txt")` como
  padrão em vez de um caminho relativo à pasta atual (linha 76), e chamar o script no teste do texto (achado 33).
- **Esforço:** P · **Restrição:** livre.

### 4. Média · `ferramentas/linhagem/explorar.py:208-216` (`perguntas`)
- **Problema:** `--so-erros` filtra pelos erros de `config or "G0"`, mas a coluna de decisão mostra `config or
  "A3"`.
- **Cenário:** `explorar.py perguntas --conjunto teste --so-erros` lista os 24 erros de RAG, e 9 deles aparecem como
  "abstém" (são os que o artefato evitou). Parece contradição na frente da banca.
- **Correção:** uma variável só: `cfg = config or ("G0" if so_erros else "A3")`, usada no filtro e na coluna.
- **Esforço:** P · **Restrição:** livre.

### 5. Baixa · `ferramentas/linhagem/conferir_gabarito.py:55` (`ler_decisoes`)
- **Problema:** `map(json.loads, ...splitlines())` quebra com `JSONDecodeError` numa linha em branco ou numa última
  linha cortada (o `if d` vem depois do parse).
- **Cenário:** o conferente abre o `.jsonl` no editor, que salva com uma linha vazia no fim, e a conferência não
  abre mais.
- **Correção:** ler só as linhas com `linha.strip()` e ignorar, com aviso, uma última linha incompleta.
- **Esforço:** P · **Restrição:** livre.

### 6. Baixa · `ferramentas/gpu/comparar_processadores.py:263`
- **Problema:** `comparar` grava `<medição>.resumo.json` ao lado do arquivo comparado, sem a guarda que o `medir`
  tem (linha 63).
- **Cenário:** `comparar experimento/dados/bronze/respostas.jsonl` (comparar o registro com ele mesmo, como prova)
  grava `respostas.resumo.json` dentro da pasta congelada, e o nível 0 passa a falhar com "novo".
- **Correção:** gravar o resumo sempre em `AQUI / "medicoes"`, ou recusar um caminho dentro de `DADOS`.
- **Esforço:** P · **Restrição:** livre.

### 7. Baixa · guardas escritas com `assert`
- **Onde:** `exportar_linhagem.py:259-433` (as 7 conferências), `comparar_processadores.py:63` ("nunca grava em
  dados"), `carregar.py:110` e `build.py:427`.
- **Problema:** o `python -O` apaga os `assert`. O exportador gravaria então o `linhagem.json` sem conferir nada, e
  o `medir` perderia a guarda da pasta congelada.
- **Correção:** nas guardas que protegem dados, `if not ...: raise SystemExit("...")`. O `assert` fica para os
  testes. O `test_ferramentas.py:263` espera `AssertionError`: trocar para `SystemExit`.
- **Esforço:** P a M · **Restrição:** livre.

### 8. Baixa · `ferramentas/linhagem/exportar_linhagem.py:105-117` (`git`)
- **Problema:** dentro do Lastrea, `git -C experimento rev-parse HEAD` registra o HEAD do **repositório inteiro**, e
  `alteracoes_nao_commitadas` fica verdadeiro com qualquer mudança (até em `docs/`). A "origem" da linhagem engana.
- **Correção:** `git log -1 --format=%h -- .` e `git status --porcelain -- .` (restritos à pasta) e o SHA-256 do
  `testes/congelamento.json` na origem.
- **Esforço:** P · **Restrição:** livre (regenerar o `linhagem.json` muda só a `origem`).

### 9. Baixa · `ferramentas/selic/selic.py:62` (`atualizar`)
- **Problema:** se a API do SGS devolver um objeto de erro (dict) em vez de uma lista, `for x in buscar(url)`
  percorre as chaves e quebra com `TypeError`, que escapa do `except (OSError, ValueError)` do `main` (linha 107).
- **A confirmar no notebook:** o que o SGS devolve num intervalo sem valor (a rodada das 7h13 pede "de amanhã até
  hoje" quando o valor do dia ainda não saiu). Se for HTTP 404, cai no `except` e o log registra um falso "a API não
  respondeu".
- **Correção:** `if not isinstance(dados, list): raise ValueError(f"resposta inesperada: {str(dados)[:200]}")`, e
  tratar um 404 de "sem valor" como 0 valores novos.
- **Esforço:** P · **Restrição:** livre.

### 10. Baixa · `tcc/fonte/fig/figura_grafos.py:95-97`
- **Problema:** `stderr=subprocess.DEVNULL` com `check=True` esconde a mensagem de erro do `neato`
  (`CalledProcessError` sem o motivo). A largura é lida à mão nos bytes do PNG, embora o PIL já esteja instalado.
- **Correção:** `capture_output=True` e mostrar o `stderr` quando falhar; `Image.open(png).size[0]` no lugar da
  leitura do IHDR.
- **Esforço:** P · **Restrição:** livre.

## B. experimento2/

### 11. Média · `experimento2/estudo2.py:292-296` (`selar`)
- **Problema:** sorteia `min(meta, len(grupo))` em silêncio. Com menos de 88 do grupo A ou 32 do C aprovadas, sela
  menos sem avisar. A regra de parada (PROTOCOLO, seção 4) permite isso, mas o fato tem de ficar registrado.
- **Ação agora (sem mexer no código):** ao rodar `selar`, conferir a linha "N perguntas (x A, y C)". Se for menos que
  88/32, registrar na seção 9 do protocolo e no doc 11.
- **Depois do selo:** imprimir um aviso explícito e gravar `metas` e `aprovadas_por_estrato` no `selo.json`.
- **Esforço:** P · **Restrição:** **esperar o selo** (o código); a conferência manual vale já.

### 12. Baixa · `experimento2/estudo2.py:240-250` (`conferir_humano`)
- **Problema:** Ctrl+Z/Ctrl+D (`EOFError`) ou Ctrl+C no `input` sai com *traceback*. Nada se perde: cada decisão já
  foi gravada com `flush`. Mas assusta quem está conferindo.
- **Correção:** `except (EOFError, KeyboardInterrupt)` → "saiu; N decididas nesta sessão".
- **Esforço:** P · **Restrição:** **esperar o selo**.

### 13. Baixa · `experimento2/estudo2.py:160-192` (`gerar`)
- **Problema:** o laço `for p, (i, u) in ((p, iu) for p in range(passadas) for iu in enumerate(unidades))` (linha
  165) é dois `for` aninhados escritos de um jeito difícil de ler, e `gerar` faz os grupos A e C na mesma função.
- **Correção:** dois `for` explícitos, e `gerar_com_resposta()` e `gerar_sem_resposta()` chamadas por `gerar`.
- **Esforço:** P · **Restrição:** **esperar o selo**.

### 14. Baixa (registro) · `experimento2/avaliar2.py:31-32`
- **Problema:** `os.environ.setdefault("LASTREA_DADOS", ...)` mantém um valor que já esteja no terminal, e a `meta`
  da rodada (linha 101) não grava a pasta de dados nem o `ids_sha` da gold.
- **Ação operacional antes do `responder`:** no PowerShell, conferir que `$env:LASTREA_CODIGO` e
  `$env:LASTREA_DADOS` estão vazios (ou apontam para o repositório).
- **Esforço:** P · **Restrição:** **congelado** (não mudar o arquivo; só a conferência antes da rodada).

## C. Clareza, duplicação e código morto

### 15. Média · constantes e regras repetidas entre as ferramentas
- **Onde:**
  - `CONFIGS` em `exportar_linhagem.py:32`, `explorar.py:21`, `carregar.py:29` e `comparar_processadores.py:28`, e o
    congelado já tem `avaliar.CONFIGS`;
  - `MOTIVO_DA_REGRA` em `exportar_linhagem.py:223` e `carregar.py:35`;
  - a regex da V2 em `exportar_linhagem.py:208`, `carregar.py:76`, `lakehouse.py:117` e `test_lakehouse.py:184`;
  - o "manifesto vigente" em `exportar_linhagem.py:252-254` e `recapturar.py:56-61`;
  - a conversão de ns para s em `exportar_linhagem.py:239` e `comparar_processadores.py:94`;
  - o bloco `sys.stdout.reconfigure(...)` em 8 `main()`.
- **Por que importa:** uma correção feita num lugar e esquecida em outro faz o explorador, o Neo4j e o lakehouse
  discordarem.
- **Correção:** um `ferramentas/comum.py` com `RAIZ`, `EXPERIMENTO`, `DADOS`, `importar_congelado()`,
  `CONFIGS = avaliar.CONFIGS`, `NOMES_TCC16`, `MOTIVO_DA_REGRA`, `rotulo_valido()`, `manifesto_vigente()`,
  `segundos()` e `saida_utf8()`. Os scripts continuam rodando como arquivo: uma linha `sys.path.insert(0,
  str(Path(__file__).resolve().parents[1]))` no lugar das várias de hoje.
- **Esforço:** M · **Restrição:** livre.

### 16. Média · caminhos, `sys.path` e `__pycache__` na pasta congelada
- **Problema:** `RAIZ` é calculada de 4 jeitos (`parents[2]`, `parent.parent`, `parents[1]`, `AQUI.parent`). Há 2
  `importar_codigo` iguais (`exportar_linhagem.py:95-102`, `comparar_processadores.py:32-39`). E só 3 dos 6
  módulos que importam o congelado ligam `sys.dont_write_bytecode`: por isso `experimento/__pycache__/` existe hoje,
  com `base`, `avaliar`, `conferir`, `selecao` e `tempos`, todos `.pyc` de 24/10.
- **Por que importa:** o nível 0 ignora o `__pycache__`, então os testes não falham, mas a regra "nada de
  `__pycache__` na pasta congelada" vale pela metade.
- **Correção:** `importar_congelado()` em `comum.py` (achado 15) liga a flag. No `verificar.py:33`,
  `AMBIENTE = {..., "PYTHONDONTWRITEBYTECODE": "1"}` (ou `PYTHONPYCACHEPREFIX` fora do repositório, que mantém o
  cache).
- **Esforço:** P · **Restrição:** livre.

### 17. Média · `ferramentas/linhagem/exportar_linhagem.py:246-472` (`exportar`, cerca de 225 linhas)
- **Problema:** uma função só faz as fontes, a reconciliação, as 4 conferências por pergunta, a decisão, a tipologia,
  o uso das unidades, o resumo e os metadados. Só o corpo do laço por pergunta tem cerca de 95 linhas.
- **Correção:** extrair `_fontes(d)`, `_pergunta(q, ...)`, `_unidades(...)` e `_resumo(...)`, sem mudar a saída.
  O achado 31 prova isso: o `linhagem.json` regenerado tem de continuar igual.
- **Esforço:** M · **Restrição:** livre.

### 18. Baixa · `ferramentas/linhagem/exportar_linhagem.py:42` e `testes/test_ferramentas.py:58`
- **Problema:** dois textos desatualizados sobre o que "não vem nesta cópia dos dados":
  - `ARQUIVOS` diz que `bronze/paginas.jsonl` não vem e "fica no seu notebook", mas ele está no repositório
    (1,5 MB). A frase vai para o `linhagem.json` e aparece no `explorar.py etapas` e no painel;
  - o teste aceita `landing_sha256 in (0, 4)` ("0 se a landing não estiver nesta cópia"), mas a landing também está
    no repositório.
- **Correção:** atualizar a frase e regenerar o `linhagem.json`; trocar a condição do teste por `== 4`.
- **Esforço:** P · **Restrição:** livre.

### 19. Baixa · `ferramentas/linhagem/conferir_gabarito.py:34-48, 65-86`
- **Problema:** `normalizar` duplica `base.normalizar`, que também troca º por o. `procurar` normaliza o texto mas
  não o termo (linha 46): hoje os 41 termos já vêm normalizados (conferi), mas um termo novo com acento ou
  maiúscula nunca seria achado e daria um falso "nenhuma unidade publicada tem esses termos". A `ficha` também
  remonta os dicionários de unidades, fontes e publicadas a cada pergunta.
- **Correção:** `base.normalizar` nos dois lados, e os índices montados uma vez em `conferir`.
- **Esforço:** P · **Restrição:** livre.

### 20. Baixa · `ferramentas/gpu/comparar_processadores.py:156, 164-171`
- **Problema:** dois laços iguais montam `vig_n` e `vig_c`; `{-1, 0, 1, 2, 3, 4}` fixa M = 5 no código; e a função
  usa a privada `base._json_ou_none`.
- **Correção:** um laço só; `set(range(-1, M))` com o `M` tirado do registro; um `json.loads` local com
  `try/except`.
- **Esforço:** P · **Restrição:** livre.

### 21. Baixa · `ferramentas/neo4j/carregar.py:189-192`
- **Problema:** o código de produção se dobra ao dublê do teste (`AuthError = ServiceUnavailable = ()` quando falta
  `neo4j.exceptions`).
- **Correção:** o falso do `test_ferramentas.py:222` passa a fornecer também `exceptions=SimpleNamespace(AuthError=...,
  ServiceUnavailable=...)`, e o `try/except ImportError` sai.
- **Esforço:** P · **Restrição:** livre.

### 22. Baixa · `tcc/fonte/build.py`: código morto herdado do TCC 11
- **Problema:** nada disto é usado no `conteudo.txt` nem no `glossario.txt` (contei os blocos):
  - o ramo `| SE |` da `@equacao` e o `SE_MEDIA` (linhas 28 e 326-328);
  - o realce automático `[VALOR]`/`[VALUE]` (linhas 59 e 96-102);
  - os blocos `@figura-vazia` (346-353) e `@lista` (315-316).
- **Correção:** remover (talvez manter `@lista`, se o chat for usá-la) e avisar o chat do Claude: a 1ª e a 2ª linhas
  do `conteudo.txt` descrevem `[VALOR]` e `{{realce}}`.
- **Esforço:** P · **Restrição:** livre (o `conteudo.txt` é do chat).

### 23. Baixa · `tcc/fonte/build.py:241-247, 25, 431`
- **Problema:** três coisas no mesmo arquivo:
  - em `tabela_xml`, `al` e `ppr` são calculados duas vezes (a 1ª atribuição de `ppr` é morta);
  - `COM_GLOSSARIO = "--glossario" in sys.argv` é lido na importação (e o `medir.py` importa o `build`): um
    `--glosario` digitado errado gera em silêncio a versão sem glossário;
  - `created`/`modified` com a hora atual e as datas do zip fazem o `.docx` mudar a cada build, e o `.docx` está no
    Git.
- **Correção:** apagar as linhas mortas; usar `argparse` em `main()`; datas fixas (`SOURCE_DATE_EPOCH` ou uma
  constante, com `ZipInfo` de data fixa). Com o build reprodutível, um teste confere que o `TCC_16.docx` do Git
  saiu do `conteudo.txt` do Git (achado 33).
- **Esforço:** P · **Restrição:** livre.

### 24. Baixa · `tcc/fonte/fig/figura3.py:26-42`
- **Problema:** os dados da Figura 3 foram copiados à mão (PILOTO com 11 respostas, TESTE com 41), e
  `curva_esperada` foi reescrita, embora o docstring diga "mesmo cálculo de `selecao.curva_esperada`". Conferi: os
  dois dicionários batem hoje com o `linhagem.json` (`s` e acerto de RAG+V/G1).
- **Correção:** ler do `linhagem.json` (no piloto e no teste, as perguntas entregues por G1) e importar
  `curva_esperada` do `experimento/selecao.py`, só leitura. Ou, no mínimo, um teste que compara os dois.
- **Esforço:** P · **Restrição:** livre.

### 25. Baixa · documentação desatualizada (LEIA-ME e docstrings)
- **Onde:**
  - `tcc/fonte/LEIA-ME.md` diz TCC_15 (o build gera TCC_16), "tem de dar 15" páginas (são 25), "Figura 2 ... 13,5 cm"
    (a de risco e cobertura é a Figura 3) e "75 termos" (o `glossario_fonte.py` tem 87);
  - o docstring do `build.py:6` diz "as 15 páginas";
  - `ferramentas/LEIA-ME.md` (a árvore e a tabela) não lista `lakehouse/`, `recaptura/` nem `selic/`.
- **Correção:** atualizar os textos (os LEIA-ME de pasta são do Claude Code; `docs/` é do chat).
- **Esforço:** P · **Restrição:** livre.

### 26. Baixa · excesso de engenharia: pouco, e quase todo justificado
- **Veredito:**
  - o DuckDB do `selic.py` para uma consulta numa tabela de cerca de 3.650 linhas é a tese (consulta SQL citável):
    manter;
  - o `tabela_arrow` do `lakehouse.py:125-128`, compatível com o DuckDB 1.x e 2.x, só existe porque o
    `requirements.txt` não fixa versões (achado 39);
  - o `consultas.cypher` é dividido por `;` depois de tirar as linhas `//` (`test_ferramentas.py:147-148`): basta;
  - no SQL da V2, `CAST(regexp_extract(...) AS INT)` depende de o DuckDB não avaliar o CAST quando o regex falhou
    (com "Tarifas," daria erro de conversão). Usar `TRY_CAST` (`lakehouse.py:118` e `test_lakehouse.py:185`).
- **Esforço:** P · **Restrição:** livre.

## D. Vocabulário do TCC 16

### 27. Média · `ferramentas/linhagem/explorar.py:21, 69-90, 128-179, 216`
- **Problema:** o explorador imprime B0/G0/G1/A1/A3 e "estrato A/C". O `ferramentas/LEIA-ME.md` o recomenda para a
  apresentação ("Perguntas boas para a apresentação").
- **Correção:** só na exibição: `NOMES = {"B0": "LLM", "G0": "RAG", "G1": "RAG+V", "A1": "RAG+C", "A3": "RAG+C+V"}`
  e `GRUPO = {"A": "com resposta na base", "C": "sem resposta na base"}`, em `comum.py`. `--config` aceita os dois
  nomes e traduz. As chaves do `linhagem.json` **não** mudam.
- **Esforço:** P · **Restrição:** livre.

### 28. Baixa · os outros pontos de vocabulário
- **Onde:**
  - `conferir_gabarito.py` (a `ficha` e `--estrato A/C`);
  - `comparar_processadores.relatorio` (a linha "Acertos" com B0…A3);
  - `carregar.py`: o nó `Configuracao` só tem o `id` B0…; acrescentar `c.nome = 'RAG+C+V'` como propriedade (o `id`
    fica);
  - `lakehouse.py`: a coluna `estrato` de `lab_perguntas` ganha uma coluna `grupo` ("com/sem resposta na base");
    `lab_decisoes` já usa os nomes novos.
- **Correção:** a mesma tradução do achado 27, a partir do `comum.py`.
- **Esforço:** P · **Restrição:** livre.

## E. Estratégia de testes

### 29. Média · `testes/verificar.py` e os LEIA-ME: o tempo e a lista estão errados
- **Problema:** o docstring do `verificar.py:3`, o `testes/LEIA-ME.md`, o README (§3) e o CLAUDE.md dizem "~1
  minuto". Medi **1 min 46 s** aqui, e no Windows são 3 a 4 min. As seções 1 e 2 do `testes/LEIA-ME.md` não listam
  `test_estudo2`, `test_avaliar2`, `test_lakehouse`, `test_recaptura` nem `test_selic`.
- **Correção:** atualizar o tempo e acrescentar as 5 linhas.
- **Esforço:** P · **Restrição:** livre.

### 30. Média · lentidão: `testes/test_recaptura.py:318-320`
- **O que medi (Linux):**

  | Teste | Tempo |
  |---|---|
  | `test_recaptura` | 59 s (56% do total) |
  | caderno 06 | 14 s |
  | `test_painel_navegador` | 7 s |
  | `test_ferramentas` | 6 s |
  | `test_sistema` | 6 s |
  | os demais | 4 s ou menos cada |

  Dentro do `test_recaptura`, cronometrei o `comparar` com o arquivo original de cada fonte: **RFB-IRPF (PDF de
  4,7 MB) 54,3 s**, FGC 0,8 s, os dois HTML 0,0 s.
- **Por que importa:** a regra é rodar o `verificar` antes de cada commit; meio minuto a menos por rodada pesa.
- **Correção (escolher uma):**
  - (a) guardar o resultado da reconstrução por (SHA-256 do PDF, SHA-256 do `base.py`, versão do pdfplumber), numa
    pasta fora do repositório. Ela roda uma vez por versão do extrator, que é justamente o que o teste quer pegar;
  - (b) `verificar.py --rapido`, que pula só a RFB-IRPF com uma linha "pulada" (o `verificar` já as mostra), e o
    completo continua antes do push.

  Atenção: hoje os argumentos do `verificar` vão todos para o `test_ferramentas` (linha 57), então um `--rapido`
  pede separar os argumentos de cada teste.
- **Ganho:** cerca de 55 s por rodada.
- **Esforço:** P (b) ou M (a) · **Restrição:** livre.

### 31. Média · `testes/test_ferramentas.py:53-81`: o `linhagem.json` gravado não é conferido
- **Problema:** o teste recalcula a linhagem na memória e confere os números, mas nunca a compara com o arquivo
  gravado. É esse arquivo que o painel, os cadernos, o `test_papel` e o lakehouse leem.
- **Cenário:** uma correção no `exportar_linhagem.py` (na tipologia, por exemplo) sem regenerar o json passa no
  `verificar`, e o painel continua mostrando o dado antigo. Conferi agora: estão iguais (fora `gerado_em` e
  `origem.git`).
- **Correção:** 3 linhas: carregar o json gravado, tirar `gerado_em` e `origem.git` dos dois e fazer `assert`
  igual.
- **Esforço:** P · **Restrição:** livre.

### 32. Baixa · a prova do refatoramento
- **O que é:** com o achado 31 no lugar, o `linhagem.json` vira o "teste dourado" (*golden*) das ferramentas: os
  achados 15, 17 e 19 podem ser feitos sem medo, porque qualquer diferença de saída aparece. Para o `explorar.py`,
  vale o mesmo: guardar a saída de `resumo` e `pergunta p076` e comparar.
- **Esforço:** P · **Restrição:** livre.

### 33. Média · o texto do TCC não tem teste
- **Problema:** o `build.py`, o `conferir_citacoes.py`, o `glossario_fonte.py` e a marcação do `conteudo.txt` só
  rodam quando o Daniel gera o `.docx`.
- **Correção:** `testes/test_texto.py` (menos de 2 s, sem o LibreOffice), que confere:
  - `ler_blocos` e `montar_corpo` do `conteudo.txt` e do `glossario.txt` rodam: pega marcação desbalanceada, campo
    faltando em `@tabela`/`@figura` e imagem ausente;
  - cada parte XML sai bem formada;
  - o `conferir_citacoes` não tem pendências (achado 3);
  - o `glossario.txt` é o que o `glossario_fonte.py` gera (pega edição à mão);
  - os dados da Figura 3 são os do `linhagem.json` (achado 24);
  - com o build reprodutível (achado 23), o `.docx` do Git é o gerado.

  Entra no nível 4.
- **Esforço:** M · **Restrição:** livre.

### 34. Baixa · duplicação nos testes
- **Problema:** `impressao_experimento()` está copiada em 4 testes (`test_lakehouse:166`, `test_recaptura:271`,
  `test_estudo2:19`, `test_avaliar2:142`), `impressao(pasta)` em 2 (`test_ferramentas:39`, `test_sistema:80`), e
  `sys.path.insert` aparece em todos.
- **Correção:** `testes/apoio.py` com `impressao_experimento()`, que reaproveita
  `conferir_congelamento.arquivos_de_hoje`, e, no `verificar.py`, rodar o nível 0 **também no fim**: assim qualquer
  escrita em `experimento/` por qualquer nível é pega, mesmo num teste sem a checagem.
- **Esforço:** P · **Restrição:** livre.

### 35. Baixa · pastas temporárias que ficam para trás
- **Problema:** cada `verificar` deixa 9 pastas no temporário (cerca de 8,4 MB, 7,5 MB delas do `test_recaptura`).
  Vêm de `tempfile.mkdtemp()` sem limpeza em `test_lakehouse:172`, `test_selic:211`, `test_recaptura:294`,
  `test_estudo2:48 e 83`, `test_avaliar2:217 e 248` e `test_painel_navegador:45`. O `sistema-teste-*` do
  `test_sistema:53/626` também sobrou. No Windows, o `%TEMP%` cresce a cada commit.
- **Correção:** `with tempfile.TemporaryDirectory()` (ou o `tmp_path` do pytest).
- **Esforço:** P · **Restrição:** livre.

### 36. Baixa · testes frágeis fora do processo isolado
- **Problema:** `test_estudo2` e `test_avaliar2` trocam variáveis globais dos módulos com `setattr` sem desfazer
  (`e2.AQUI`, `e2.chamar`, `e2.ARQ`, `a2.PERGUNTAS`, `a2.SELO`). Hoje funciona porque cada arquivo roda num processo
  próprio. Sob o pytest, um teste contamina o seguinte. Além disso, `test_avaliar2.test_juiz_e_configuracoes`
  devolve um valor (o pytest avisa `PytestReturnNotNoneWarning`; rodei).
- **Correção:** um `contextmanager` `trocado(modulo, **valores)` no `apoio.py` (ou o `monkeypatch`), e a função
  auxiliar `linhas_plantadas()` separada do teste.
- **Esforço:** P · **Restrição:** livre (os testes não são congelados).

### 37. Média · vale adotar o pytest?
- **O que medi:** `pytest -p no:cacheprovider testes/test_estudo2.py testes/test_avaliar2.py` → 10 passaram e 1 aviso,
  em 1,1 s: esses dois já são compatíveis. Os outros (`test_ferramentas`, `test_sistema`, `test_lakehouse`,
  `test_selic`, `test_papel`, `test_senha`, `test_painel_navegador`) rodam tudo na importação. O `test_ferramentas`
  e o `test_sistema` chamam `argparse.parse_args()` ao serem importados, e isso quebraria a coleta do pytest.
- **Recomendação: não migrar antes de 17/11.**
  - **Agora (P):** a convenção para teste novo passa a ser funções `test_*` mais um `if __name__ == "__main__"` que
    as chama e imprime "tudo ok" (como os dois do estudo 2). Um `testes/conftest.py` com `collect_ignore` para os
    scripts antigos, para `pytest testes` funcionar como opção
    (com `-p no:cacheprovider` ou `.pytest_cache/` no .gitignore).
  - **Depois da defesa (M a G):** converter os scripts em funções. O `verificar.py` continua chamando cada arquivo
    como script, então o "tudo ok" não quebra.
- **Benefício:** relatório por teste, `-k`, `--durations`, `tmp_path`/`monkeypatch` (resolvem os achados 35 e 36).
  O xdist não compensa: o gargalo é um teste só (achado 30).
- **Restrição:** livre.

### 38. Baixa · `testes/verificar.py:62`
- **Problema:** a lista do nível 4 está escrita à mão numa linha de mais de 200 caracteres; um teste novo esquecido
  fora dela nunca roda.
- **Correção:** a lista em várias linhas, mais
  `assert {p.name for p in TESTES.glob("test_*.py")} == set(NIVEL_4) | {"test_ferramentas.py"}`.
- **Esforço:** P · **Restrição:** livre.

### 39. Baixa · o que mais falta testar, e as versões soltas
- **Falta testar** (além dos achados 31 e 33):
  - a recaptura com falha de extração (achado 1);
  - o R2 com resposta que não é lista e o caminho de erro do `main`;
  - `explorar fontes` e `explorar unidade` (nunca exercitados);
  - `--so-erros` com e sem `--config` (achado 4);
  - `carregar.main` com `AuthError` e `ServiceUnavailable`;
  - o `selar` com menos aprovadas que a meta (**esperar o selo**).
- **Versões soltas:** `pdfplumber>=0.11` não tem versão fixa (aqui, 0.11.10 com pdfminer 20260107), e o manifesto
  registra só "pdfplumber-v1". A reconstrução da Silver no R1 e o `test_recaptura` dependem dessa versão.
- **Correção:** um `requirements-travado.txt` (o `pip freeze` do `C:\venvs\tcc`) para o `verificar`, ou ao menos as
  versões de `pdfplumber` e `pdfminer.six` fixadas.
- **Esforço:** P cada · **Restrição:** livre.

---

## Ordem sugerida (antes de 17/11)

1. O achado 1, antes da 1ª recaptura de verdade no notebook.
2. A conferência manual do achado 11, no `selar`.
3. O achado 14, antes do `avaliar2.py responder`.
4. Os achados 2, 3, 4 e 31 (todos P).
5. O achado 30 (o tempo do `verificar`).
6. O achado 27 (o vocabulário do explorador, para a apresentação).
7. Os achados 29 e 25 (documentação).
8. O achado 33 (o teste do texto).
9. O resto (achados 15 a 17, 34 a 38) pode ficar para depois da defesa.

## Não mexer

- `experimento/` inteira, inclusive o `test_base.py`, o `README.md` interno e os dados. Também não apagar o
  `experimento/__pycache__/` à mão por causa do achado 16: o nível 0 o ignora, e basta evitar que seja recriado.
- `testes/congelamento.json` e a tag `protocolo-congelado`.
- `experimento2/congelamento.json`, `experimento2/congelamento_avaliar2.json`, `experimento2/avaliar2.py` e
  `experimento2/PROTOCOLO.md` (só a seção 9 recebe registros).
- `experimento2/estudo2.py` até o selo (os achados 11 a 13 esperam).
- Os arquivos congelados pelo estudo 2, fora do escopo mas tocados pelas ideias acima: `sistema/controles/papel.py`,
  `sistema/controles/validacao.py`, `sistema/congelado.py`, `sistema/resposta/responder.py` e
  `sistema/resposta/tipo_pedido.py`. O `comum.py` das ferramentas não deve ir para dentro do `sistema/`.
- As chaves do `linhagem.json` (`B0`…`A3`, `erro_g0`, `estrato`, `entrega`/`acerto`): são o contrato com o painel, os
  cadernos, o Neo4j, o lakehouse e o `test_papel`. O vocabulário novo entra só na exibição.
- Os números fixados nos testes (742 respostas, 28/25 de LLM, 74/25/16 de RAG+V…): são os números oficiais, de
  propósito.
- O desenho do R1 (quarentena em vez de troca automática) e do R2 (DuckDB e citação da linha): são a tese.
- O "estrato A/C" do estudo 2: está no protocolo congelado (seção 4); a tradução fica para o texto do TCC.
