# 23 — Spark, Iceberg, Kafka e streaming; a Lastrea na rede local; o design do painel

**Data:** 29/10/2026 · **Para que serve:** responder a quatro perguntas do Daniel (29/10, 17h54) com vantagens,
desvantagens e uma recomendação para cada uma. Continua o doc 19 (L1 local × L2 Databricks), que já decidiu o
*lakehouse* local em Delta + DuckDB. Nada aqui muda o experimento, o estudo 2 ou o texto sem a aprovação do Daniel.

---

## 1. Spark, Iceberg e Kafka no TCC, para ficar mais perto do Databricks

### 1.1 O que cada um é, numa frase

| Peça | O que é | No Databricks | Na Lastrea hoje |
|---|---|---|---|
| **Apache Spark** | motor de processamento distribuído: divide uma tabela em partes e processa as partes em várias máquinas ao mesmo tempo, com a mesma API para lote (*batch*) e fluxo (*streaming*) | é o motor de tudo (e o Photon, a versão acelerada) | o DuckDB faz esse papel, numa máquina só (doc 19, seção 2) |
| **Apache Iceberg** | formato aberto de tabela, como o Delta: um registro de transações sobre arquivos Parquet, com esquema, versões e *time travel* | as tabelas gerenciadas do Unity Catalog aceitam Delta e Iceberg (Delta é o padrão) | Delta Lake (`ferramentas/lakehouse/`) |
| **Apache Kafka** | registro de eventos distribuído: produtores escrevem mensagens num tópico, em ordem, e consumidores as leem no próprio ritmo, de onde pararam | lido pelo Structured Streaming (e pelo Lakeflow); o Databricks não traz um Kafka próprio | não há: as fontes mudam no máximo uma vez por dia, e a recaptura (R1) as confere uma vez por dia |

### 1.2 Vantagens e desvantagens de cada um no TCC

**Spark (PySpark local)**

| A favor | Contra |
|---|---|
| a mesma API do Databricks (DataFrame, Spark SQL): um código escrito no notebook roda no Free Edition quase sem mudança | os dados do TCC são minúsculos para ele: 4 documentos, 112 unidades, alguns MB. O Spark existe para o que não cabe numa máquina; aqui, só acrescenta a partida da JVM (10 a 20 s) a cada execução |
| no currículo, "PySpark" pesa mais que "DuckDB" | no Windows, pede Java (o JDK 17 no Spark 4) e, para gravar arquivos locais, os binários do Hadoop (`winutils.exe`, `hadoop.dll`): é a instalação que mais quebra em notebook |
| as 8 restrições de qualidade do L1 já são SQL e passariam para o Spark SQL quase iguais | não muda nenhum número do TCC, e o texto tem 25 páginas cheias; e o experimento está congelado: o Spark só poderia entrar ao redor dele, como o DuckDB |

**Iceberg**

| A favor | Contra |
|---|---|
| é o formato aberto que mais motores leem (Spark, Trino, Snowflake, o próprio Databricks) | a Lastrea já usa o Delta, que é o padrão do Databricks: trocar ou duplicar o formato afasta do Databricks em vez de aproximar |
| o Databricks comprou a Tabular (a empresa dos criadores do Iceberg) em 2024 e hoje aceita tabelas Iceberg no Unity Catalog: a convergência dos formatos é um fato do mercado que vale **citar** | em Python local, o Iceberg pede um catálogo (o `pyiceberg` com um catálogo em SQLite resolve, mas é mais uma peça) |
| | ter dois formatos não produz nenhum achado novo para a tese |

**Kafka**

| A favor | Contra |
|---|---|
| é a peça mais comum de *streaming* em corretoras (cotações, ordens, eventos de conta) | **as fontes do TCC não são fluxos**: o regulamento do FGC, o Perguntas e Respostas da Receita (anual) e as tarifas da B3 mudam raramente. Um Kafka com quatro eventos por dia é arquitetura sem problema para resolver, e a banca pode perguntar exatamente isso |
| desacopla quem produz de quem consome, e guarda o histórico de eventos | precisa de um servidor (o Kafka 4 dispensou o ZooKeeper e roda só em modo KRaft, mas ainda é uma JVM ou um contêiner Docker ligado), mais uma coisa para dar errado na demonstração |
| | atrapalha a reprodutibilidade: o experimento depende de uma fotografia fixa das fontes (o SHA-256 de cada arquivo); um fluxo contínuo é o contrário disso, se não houver versões |

### 1.3 Recomendação

1. **No TCC (até 17/11): nenhum dos três entra no código.** O que aproxima de verdade do Databricks já está feito
   e é o que o Databricks usa por padrão: tabelas **Delta**, camadas **medalhão**, **restrições de qualidade** em
   SQL, *time travel*, e um motor trocável (o DuckDB aqui, o Spark lá). Isso está no doc 19.
2. **No texto**, se você aprovar, uma frase na seção 5 (trabalhos futuros), sem nova referência obrigatória:
   *"As camadas já são tabelas Delta; o mesmo pipeline pode ser portado para o Spark num ambiente distribuído, e
   a recaptura diária, para uma ingestão orientada a eventos de mudança, sem alterar os controles."*
3. **Depois da defesa, o que mais aproxima do Databricks** (o L2 do doc 19), na ordem:
   - subir as tabelas Delta do L1 para o Free Edition (workspace pessoal, sem dado de empresa);
   - reescrever o medalhão como um **pipeline declarativo do Lakeflow**, em que as 8 restrições viram
     **expectativas** (*expectations*): é o mesmo conceito do TCC (dado que não passa na regra não segue) com o nome
     que o Databricks usa, e é a melhor ponte entre o trabalho e a corretora;
   - a ingestão dos arquivos por **Auto Loader**: ele trata cada arquivo novo numa pasta como um evento (seção 2).
   - Limites do Free Edition para lembrar: só *serverless*; um *pipeline* ativo por tipo; internet de saída só
     para domínios confiáveis (a recaptura das fontes não roda de lá: os arquivos sobem para um *Volume*); uso não
     comercial.

## 2. Streaming com PDFs e HTMLs estáticos: a fronteira

A ideia de "fluxo" não depende de a fonte ser rápida. A fronteira atual é tratar **lote e fluxo como a mesma
coisa**: um fluxo é uma tabela que só cresce, e cada execução processa só o que chegou desde a última (o modelo do
Structured Streaming do Spark e do Auto Loader do Databricks). Visto assim, a Lastrea já tem dois fluxos lentos:

| Fluxo | Evento | O que já faz | O que seria o passo "de fronteira" |
|---|---|---|---|
| **as fontes** (R1, recaptura) | "um documento mudou" | baixa as 4 fontes, compara o SHA-256 com a versão anterior e põe em quarentena o que mudou: é a captura de mudanças (*CDC*) aplicada a documentos | cada mudança vira um evento que reprocessa **só** as unidades afetadas, com a validade de cada unidade (início e fim) na tabela Delta: a base sabe responder "o que valia em 11/10" |
| **a Selic** (R2) | "saiu um valor novo na série 432 do Banco Central" | carga incremental na tabela Delta, consulta sem LLM, *time travel* | o mesmo, agendado |
| **as consultas do chat** | "alguém perguntou" | cada consulta já é uma linha no `eventos.jsonl` (um evento estruturado) e no SQLite | este é o único fluxo de verdade da Lastrea: um painel que lê os eventos de forma incremental (como um *streaming* de arquivos) mostraria a taxa de "Não encontrei" e os motivos ao vivo |

**O argumento para o TCC e para a banca:** para uma base que existe para evitar alucinação, frescor sem versão é
um risco, não uma vantagem. Uma resposta só tem lastro se dá para dizer **de qual versão** da fonte ela veio. Por
isso, o caminho certo é **incremental e versionado** (Delta, SHA-256, quarentena) antes de ser "tempo real". É
exatamente o que o R1 já faz, e é uma frase que posiciona o trabalho na fronteira sem prometer o que ele não mede.

## 3. O chat e o painel na rede local, sem internet

### 3.1 Como funciona hoje

Os três programas escutam só em `127.0.0.1`, o endereço que **só o próprio notebook** alcança:

| Programa | Endereço | Quem acessa |
|---|---|---|
| o chat (Open WebUI) | `127.0.0.1:3000` | só o notebook |
| a API e o painel | `127.0.0.1:8000` (`/admin`) | só o notebook; o chat fala com a API por dentro do notebook |
| o Ollama | `127.0.0.1:11434` | só o notebook |

Para outro aparelho da mesma rede abrir o chat, o chat precisa escutar em `0.0.0.0` (todos os endereços do
notebook), e o Windows precisa deixar entrar conexões na porta 3000. **Não precisa de internet**: basta os
aparelhos estarem na mesma rede (o mesmo roteador, mesmo sem internet, ou o roteador do celular com os dados
móveis desligados). O `OFFLINE_MODE=true` do chat já está ligado.

### 3.2 O caminho recomendado: só o chat na rede

1. **O chat escuta na rede**: uma opção nova no passo 4 (`subir_chat.py --rede`), que sobe o Open WebUI em
   `0.0.0.0:3000`, acrescenta o endereço do notebook (por exemplo, `http://192.168.0.10:3000`) ao `WEBUI_URL` e ao
   `CORS_ALLOW_ORIGIN`, e mostra o endereço para os outros digitarem. **Feito em 29/10** (aprovado pelo Daniel):
   `sistema/chat/open_webui.py` (`ip_na_rede`, `ambiente(rede=...)`, `comando(host)`) e o passo 4, testados no
   `testes/test_executar.py`; o passo a passo está no `executar\4_chat\LEIA-ME.md`.
2. **O Windows deixa entrar**, só em rede privada (você mesmo, num PowerShell de administrador, uma vez):
   `New-NetFirewallRule -DisplayName "Lastrea chat" -Direction Inbound -Protocol TCP -LocalPort 3000 -Profile Private -Action Allow`.
   A rede do Wi-Fi tem de estar marcada como **privada** nas configurações do Windows.
3. **A API e o painel continuam só no notebook.** Quem está na rede só fala com o chat, e o chat fala com a API por
   dentro do notebook. O painel você abre no próprio notebook.
4. **As contas**: o chat já está com `DEFAULT_USER_ROLE=pending`: quem se cadastra pela rede fica esperando você
   aprovar (no painel de administração do chat).

### 3.3 Por que não pôr o painel na rede

Dá (`LASTREA_HOST=0.0.0.0` e a porta 8000 no firewall), mas tudo trafega em HTTP, sem criptografia: a sua senha
de administrador e os dados das consultas passariam abertos pela rede. Numa rede da faculdade, qualquer um nela
poderia ler. Se um dia for preciso, o certo é HTTPS com um certificado local (por exemplo, um proxy reverso como o
Caddy) ou um túnel SSH, o que é trabalho para depois da defesa.

### 3.4 Cuidado no dia da defesa

Redes Wi-Fi de faculdade costumam **isolar os aparelhos** uns dos outros (*client isolation*): cada um vê a
internet, mas não os vizinhos. Teste antes. O plano B é o roteador do celular, com os dados desligados.

## 4. Um painel mais profissional, como o do Databricks

### 4.1 O que já está bom (não perder)

O painel tem a estrutura certa: menu lateral agrupado, faixa de estado no topo (API, modelo, chat, consultas),
alertas em destaque, o fluxo de uma pergunta passo a passo, tabelas acessíveis por teclado, modo escuro no
celular, e os testes de segurança (CSP, nenhum XSS) no `test_painel_navegador.py`.

### 4.2 O que o afasta de um produto como o Databricks (vendo as telas de 29/10)

| Problema | Onde | Como as plataformas fazem |
|---|---|---|
| **texto demais**: cada cartão explica a si mesmo num parágrafo | Visão geral: "tempo do artefato…", "p90: 9 em cada 10…", "s = fração…" | o número grande e um rótulo de 2 a 4 palavras; a explicação num ícone ⓘ, que abre ao passar o mouse, e na página "Como usar" |
| **uma página só, muito longa**: a Visão geral mistura estado, métricas, camadas, parâmetros congelados, variantes e algoritmos | 2 telas de rolagem | a página inicial mostra só o que pede ação (alertas, 4 indicadores, 1 ou 2 gráficos); configuração e catálogo ficam em páginas próprias ("Configuração", "Catálogo") |
| **duas famílias de letra nos títulos** (com serifa no "Lastrea" e no título da página; sem serifa no resto) | topo e títulos | uma família sem serifa em tudo, de 3 a 4 tamanhos; a monoespaçada só para identificadores (`p074`, `T5`) |
| **números no menu** (1 a 10) | menu lateral | ícones simples e o nome; o número não ajuda a achar |
| **gráficos quase vazios** (uma barra por dia) | consultas por dia, consistência | com poucos dados, um número e uma linha pequena (*sparkline*) dizem mais que um gráfico de barras; o gráfico aparece quando há dados |
| **a tabela de consultas sem detalhe ao lado** | Consultas | clicar numa linha abre um painel lateral (*drawer*) com o rastro da consulta: pergunta → trechos → amostras → controles → decisão, como o *trace* do MLflow no Databricks |

### 4.3 As regras de um visual "limpo" (para aplicar em qualquer tecnologia)

1. **Uma cor de destaque** (o azul-marinho atual), cinzas neutros para o resto, e cores de estado só com sentido:
   verde = entregue, âmbar = barrada, vermelho = erro de sistema. Nunca a cor sozinha: sempre com ícone ou palavra.
2. **Um espaçamento só** (múltiplos de 8 px) e cartões do mesmo tamanho na mesma linha.
3. **Uma família de letra do sistema** (Segoe UI no Windows, sem baixar nada, o que importa porque o painel funciona
   sem internet), com algarismos tabulares nos números.
4. **Hierarquia em três níveis**: o número (grande) → o rótulo (pequeno, cinza) → o detalhe (só ao clicar).
5. **Estados vazios que orientam** ("nenhuma consulta ainda: pergunte algo no chat") e esqueletos de carregamento,
   em vez de tabelas vazias.
6. **Filtros como fichas** (*chips*) acima da tabela, e a busca sempre no mesmo lugar.

### 4.4 Com que tecnologia (e o pedido de passar o painel para Python)

| Caminho | Como fica | Esforço | Risco até 17/11 |
|---|---|---|---|
| **A. redesenhar o visual no código atual** (HTML, CSS e o JavaScript que já existe) | as regras da 4.3 aplicadas; páginas separadas; o painel lateral de detalhe | 1 a 2 dias | baixo: os testes de navegador continuam valendo |
| **B. reescrever em Python com NiceGUI** (componentes prontos e modernos, servidos pelo próprio FastAPI, sem Node e sem internet) | visual de produto pronto; o código do painel vira Python | 4 a 6 dias, e reescrever o `test_painel_navegador.py` | médio: refaz 1.700 linhas de JavaScript testadas |
| **C. Python com Jinja2 + HTMX** (páginas montadas no servidor; o HTMX é uma biblioteca pequena que troca pedaços da página sem você escrever JavaScript) | igual ao A no visual; o código vira Python e HTML | 3 a 5 dias | médio |
| **D. Streamlit** | o mais rápido de escrever em Python | 2 a 3 dias | a aparência é a do Streamlit (difícil de deixar "Databricks"), roda em outra porta e teria outra entrada de senha |

**Decisão do Daniel (29/10, 18h23): A agora. Feito no mesmo dia** (`sistema/LEIA-ME.md`, seção 3): uma família de letra, o menu com ícones e sem números, o topo e o menu fixos, indicadores com rótulo curto e nota, a parte nova "Configuração" (o fim da visão geral), os textos de abertura mais curtos e o celular em duas colunas; o teste de navegador confere as 12 partes.

**Recomendação: A agora, B ou C depois da defesa.** O painel não é prova do TCC (é demonstração), e o tempo até
17/11 é do estudo 2 e do texto. O redesenho visual (A) dá o salto de aparência que você pediu, com risco baixo; a
migração para Python (B, a mais próxima de "componentes prontos de plataforma") fica para depois, junto com os itens
do `sistema/LEIA-ME.md`, seção 6.

## 5. Fontes (conferidas em 29/10/2026)

- Databricks, limites do Free Edition (só *serverless*, um *pipeline* por tipo, internet de saída restrita, uso
  não comercial): https://docs.databricks.com/aws/getting-started/free-edition-limitations
- Databricks, tabelas gerenciadas do Unity Catalog em Delta e Iceberg (Delta é o padrão):
  https://docs.databricks.com/aws/tables/managed
- Apache Spark 4.0 (notas da versão): https://spark.apache.org/releases/spark-release-4-0-0.html
- Doc 19 deste repositório: L1 × L2 e por que DuckDB.
