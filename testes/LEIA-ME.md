# testes: as conferências de tudo

Um comando confere o repositório inteiro, do congelamento do experimento ao painel no navegador:

```powershell
python testes\verificar.py        # na raiz, com o ambiente do TCC ativo; 3 a 5 minutos, sem o Ollama
```

Tem de terminar em **"tudo ok"**. Ele roda cada conferência em ordem e **para na primeira que falhar**, mostrando as
últimas 15 linhas do erro. Rode antes de cada commit (é a regra do repositório), depois de qualquer mudança no código
e na véspera da defesa.

## 1. O que é conferido, em cinco níveis

A ordem vai do mais básico ao mais completo: se o nível 0 falha, não adianta olhar os outros.

| Nível | Arquivo | O que confere | Por que importa |
|---|---|---|---|
| 0 | `testes/conferir_congelamento.py` | o SHA-256 de cada arquivo da pasta `experimento` é o do `congelamento.json`: nenhum arquivo mudado, apagado ou novo | é a prova de que o código e os dados que produziram os números do TCC são os da tag `protocolo-congelado` (15/10) |
| 1 | `pesquisa/estudo1/test_base.py` | o artefato inteiro (landing → serving, a busca, os controles, a decisão) com **dublês**: um LLM falso, que planta alucinações conhecidas, e embeddings falsos | os controles barram o que deveriam barrar; esse teste é parte do experimento e está congelado com ele |
| 2 | `testes/test_ferramentas.py` | os dados reais: o exportador da linhagem (as 7 conferências), o explorador, a conferência do gabarito, a carga do Neo4j e a medição da GPU simulada; no fim, que `pesquisa/estudo1/dados` não mudou um byte | os números do TCC saem iguais quando recalculados por outro caminho |
| 3 | `academico/pesquisa/contas/0*.ipynb`, por `testes/rodar_caderno.py` | cada caderno refaz as contas do texto com os dados gravados e confere com `assert` os números oficiais | o que o texto diz bate com os dados (o BM25 da p076, o AURC, o *G*, o *bootstrap*, os IC da Tabela 1...) |
| 4 | `testes/test_sistema.py` | o sistema decide igual ao experimento nas 106 perguntas; os contratos; a chave; a API; o painel pela API | a Lastrea em uso é o artefato que o TCC mediu, e não outra coisa |
| 4 | `testes/test_papel.py` | o controle experimental do papel do valor (`plataforma/portoes/entrega/papel.py`) | escrito **antes** do controle (TDD): o teste define o que o controle tem de fazer |
| 4 | `testes/test_estudo2.py` | o estudo 2 com um LLM falso: os filtros das candidatas, o selo de ponta a ponta e nada gravado em `pesquisa/estudo1/` | o estudo 2 é um protocolo pré-registrado: cada etapa tem de fazer só o que ele diz |
| 4 | `testes/test_avaliar2.py` | a avaliação do estudo 2 (congelada), com perguntas plantadas, e igual à do estudo 1 nas 74 do teste | a rodada única não se repete: o avaliador tem de estar certo antes |
| 4 | `testes/test_fecho_estudo2.py` | os 17 arquivos de `plataforma/` que a rodada do estudo 2 carrega continuam com o SHA-256 congelado | o que decide RAG+V e RAG+V+P não pode mudar antes da avaliação |
| 4 | `testes/test_preparar_rodada.py` | a conferência antes da rodada, com um Ollama falso: recusa a GPU, outro modelo, outro digest, a porta ocupada | a rodada só começa no mesmo ambiente do estudo 1 |
| 4 | `testes/test_conferir_janela.py` | a janela da conferência do estudo 2, sem abri-la: o formato do `conferencia.jsonl`, as recusas, a troca de decisão e o `selar` de ponta a ponta numa pasta temporária | a sua conferência é o gabarito do estudo 2: tem de chegar inteira ao selo |
| 4 | `testes/test_lakehouse.py` | o lakehouse local (L1): as restrições em SQL, a Tabela 2 recalculada e o *time travel* | as tabelas Delta dizem o mesmo que o experimento |
| 4 | `testes/test_recaptura.py` | o R1, a recaptura diária das fontes: fonte igual, alterada, site fora do ar, frescor (é o teste que lê o PDF da Receita: quase metade do tempo do `verificar`) | uma fonte que mudou vai para a quarentena, não para a base |
| 4 | `testes/test_selic.py` | o R2, a Selic numa tabela Delta: carga incremental, consulta sem LLM, *time travel* | o número do dia vem da série oficial, com a citação |
| 4 | `testes/test_senha.py` | o "esqueci a senha": a redefinição no banco do chat, com bcrypt, sem tocar nas outras contas | uma senha mal gravada trancaria o administrador fora do chat |
| 4 | `testes/test_executar.py` | os cinco passos de `operacao\` (subir a Lastrea): cada conferência, com dublês do Ollama e do navegador; de ponta a ponta, o passo 3 sobe a API em modo reprodução, o passo 5 a acha e o Ctrl+C a fecha | um passo que mandasse para o passo errado, ou deixasse a API aberta, travaria a demonstração |
| 4 | `testes/test_painel_citacao.py` | o painel e o experimento leem a citação do modelo do mesmo jeito, em 8 formas ("T2", "[T2]", "t2", "Trecho 2"...) | um painel que dissesse "citação inválida" onde o experimento aprovou mostraria à banca outro resultado |
| 4 | `testes/test_robustez.py` | os caminhos de falha do lote 6 (doc 21): gold cortada e vetores apagados viram ok=False; depois de apagar uma pessoa, nenhum arquivo de dados guarda o e-mail; a fila com limite e a desistência; Host estranho → 400; a chave só serve para entrar; o `base.py` é o congelado; o 👍/👎 com textos iguais; a saída do modelo escapada; o `exportar --saida` fora do Git | uma Governança que caísse com erro 500 justo quando os dados estão errados, ou um e-mail que sobrasse depois da eliminação, contradiriam o que o TCC afirma sobre qualidade e LGPD |
| 4 | `testes/test_compartilhar.py` | o compartilhamento pela internet (operacao/6_compartilhar e o passo 4 com --publico): o código de leitura só como hash e com prazo; a sessão de leitura sem e-mails e com 403 nas ações; a vitrine que só deixa ler (recusa a senha e a chave); o túnel com um dublê do cloudflared; o CORS do chat público; no navegador, o link #leitura= | um link público que deixasse apagar dados ou mostrasse e-mails seria um incidente de segurança e de LGPD |
| 4 | `testes/test_texto.py` | o texto do TCC: toda citação tem referência e vice-versa, as seções 1 a 5, as figuras existem e têm até 16 cm, a numeração de figuras e tabelas, o glossário igual ao gerado e os dados da Figura 3 iguais à linhagem | um número ou uma figura fora do lugar no texto entregue |
| 4 | `testes/test_metricas.py` | "Consultas por dia" no fuso de quem olha: duas consultas da mesma noite em Brasília (20h30 e 22h30) ficam no mesmo dia, sem fuso o dia é o de UTC, e um fuso mal escrito é recusado | o registro grava em UTC: sem o fuso, uma consulta feita depois das 21h de Brasília apareceria no dia seguinte |
| 4 | `testes/test_roteiro.py` | o roteiro da apresentação (`academico/docs/16`) é um contrato: as perguntas escritas como no gabarito, as respostas de cada variante iguais às da API no modo demonstração, as sugestões do chat, os comandos e os lugares do painel | um roteiro desatualizado trava a apresentação na frente da banca (o de 23/10 ainda citava a pasta antiga dos comandos) |
| 4 | `testes/test_painel_navegador.py` | o painel num Chromium de verdade: as 12 partes, nenhum erro no console, nenhuma violação da CSP, nenhum XSS, o celular no escuro | só um navegador mostra o que o usuário vê e o que a política de segurança barra |

**Palavras que aparecem aqui:**

- **Dublê** (*test double*): uma peça falsa que ocupa o lugar de uma de verdade durante o teste. O LLM falso do nível 1
  devolve respostas escolhidas, inclusive erradas de propósito, para ver se os controles as barram, sem precisar do
  Ollama e sempre do mesmo jeito.
- **Equivalência** (nível 4): o sistema chama as funções congeladas do experimento; o teste prova que, com as mesmas
  respostas gravadas do modelo, ele monta o mesmo contexto, a mesma mensagem e toma a mesma decisão, pergunta por
  pergunta.
- **TDD** (*test-driven development*): escrever o teste primeiro, vê-lo falhar (vermelho), escrever o mínimo de código
  para ele passar (verde) e só então melhorar o código. O `test_papel.py` foi escrito assim (`academico/pesquisa/contas/07`).
- **SHA-256**: uma "impressão digital" de 64 caracteres calculada a partir de todos os bytes de um arquivo. Mudar um
  único byte muda a impressão inteira; por isso compará-la prova que o arquivo não mudou.
- **XSS** (*cross-site scripting*): fazer o navegador rodar um código escondido num dado (uma pergunta com
  `<script>`, por exemplo). O teste do navegador planta esses dados e confere que aparecem só como texto.

## 2. Cada arquivo

| Arquivo | O que é | Quem chama | Rodar sozinho? |
|---|---|---|---|
| `verificar.py` | roda todos os níveis em ordem e para na primeira falha | você | **sim**: `python testes\verificar.py` |
| `conferir_congelamento.py` | o nível 0; com `--faculdade "<pasta do repositório Faculdade>"`, refaz também a comparação com a própria tag, lendo o Git de lá (só leitura) | o `verificar` | pode |
| `congelamento.json` | o SHA-256 de cada arquivo da pasta `experimento`, conferido contra a tag em 19/10 | o `conferir_congelamento.py` | — |
| `rodar_caderno.py` | roda as células de código de um `.ipynb` como um script, sem o Jupyter | o `verificar` (nível 3); você, sem o VS Code | `python testes\rodar_caderno.py academico\pesquisa\contas\05_metricas.ipynb` |
| `test_ferramentas.py` | o nível 2; com `--neo4j-senha SENHA`, confere também as 16 consultas num Neo4j aberto | o `verificar` | pode |
| `test_sistema.py` | o nível 4: equivalência, contratos, chave, API e painel | o `verificar` | pode |
| `test_papel.py` | o controle do papel do valor | o `verificar` | pode |
| `test_senha.py` | o "esqueci a senha" | o `verificar` | pode |
| `test_executar.py` | os cinco passos de subir a Lastrea | o `verificar` | pode |
| `test_painel_citacao.py` | a citação lida pelo painel e pelo experimento | o `verificar` | pode |
| `test_robustez.py` | os caminhos de falha (segurança, LGPD, robustez) | o `verificar` | pode |
| `test_compartilhar.py` | o painel só de leitura e o chat pela internet | o `verificar` | pode |
| `test_texto.py` | o texto do TCC (sem gerar o `.docx`) | o `verificar` | pode |
| `test_metricas.py` | as contas do painel por dia, no fuso de quem olha | o `verificar` | pode |
| `test_roteiro.py` | o roteiro da apresentação contra a API, o chat e o painel | o `verificar` | pode |
| `test_painel_navegador.py` | o painel no navegador; com `LASTREA_TELAS=<pasta>`, grava as telas (só o escuro, computador e celular, com o dobro de pixels) | o `verificar` | pode |

Todos rodam **na raiz do repositório** e terminam em "tudo ok". O `pesquisa/estudo1/test_base.py` (nível 1) mora na pasta do
experimento porque faz parte dela desde antes do congelamento; ele não é copiado para cá.

## 3. O que pode ser pulado (e é avisado)

O `verificar` mostra, logo abaixo do "ok", toda linha com a palavra "pulada": nada é pulado em silêncio.

| Aviso | Por quê | Para não pular |
|---|---|---|
| `neo4j: ... as 16 consultas puladas` | não há banco de grafos à mão; as linhas da carga são conferidas assim mesmo | `python testes\verificar.py --neo4j-senha SUA_SENHA`, com o Neo4j Desktop aberto (`academico\ferramentas\LEIA-ME.md`, seção 1) |
| `navegador: pulada (sem o Playwright ...)` | o Playwright é opcional (não está no `requirements.txt`) | `python -m pip install playwright` e `python -m playwright install chromium` |
| `API: pulada` | faltam o FastAPI ou o httpx | `python -m pip install -r requirements.txt` |

## 4. Se falhar

A linha `FALHOU` diz qual nível e qual arquivo; as linhas de baixo, o erro. Os casos mais prováveis:

| Onde | Causa provável | O que fazer |
|---|---|---|
| nível 0 | um arquivo da pasta `experimento` mudou (até um fim de linha trocado pelo editor) | `git status` mostra qual; `git restore experimento` desfaz |
| nível 0, "arquivo novo" | alguém criou um arquivo dentro de `experimento` (um gráfico, um `.csv`) | apague o arquivo novo: nada se cria dentro do experimento |
| níveis 1 a 4, `No module named ...` | o ambiente do TCC não está ativo, ou faltou instalar | `C:\Lastrea\venv\Scripts\Activate.ps1` e `python -m pip install -r requirements.txt` |
| nível 3, `AssertionError` num caderno | um número recalculado não bate com o oficial | o erro aponta a célula (`[célula N]`); compare com o `resultados_teste.json` |
| nível 4, equivalência | uma mudança no `plataforma/` mudou uma decisão | desfaça a mudança ou explique a diferença: o sistema não pode decidir diferente do experimento |
| `test_painel_navegador.py` | uma mudança no painel quebrou uma parte, ou criou um erro no console | rode só ele, com `LASTREA_TELAS=C:\temp\telas`, e olhe as telas |

## 5. Para escrever um teste novo

Siga o padrão dos que existem: um arquivo `test_<assunto>.py` aqui, que roda sozinho na raiz, usa `assert` com uma
mensagem que diga o que se esperava, não precisa do Ollama nem da internet e termina com `print("tudo ok")`. Depois,
acrescente o nome dele na lista do nível 4, no fim do `verificar.py`. Se o teste criar arquivos, use uma pasta
temporária (`tempfile.TemporaryDirectory()`), nunca a pasta `experimento`.
