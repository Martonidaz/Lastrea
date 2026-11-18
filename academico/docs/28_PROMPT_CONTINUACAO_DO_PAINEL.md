# 28 · Prompt: continuar o painel da Lastrea até a apresentação de 17/11

**08/11/2026, 22h40 (chat do Claude).** O Daniel aceitou o Fluxo da consulta como está para a versão que pode
apresentar em **17/11/2026** ("ainda não está do jeito que eu queria, mas serve") e pediu um prompt para seguir a
implementação em outra conversa deste Projeto, com o mínimo de chance de alucinação. Este documento é esse prompt: ele
manda a conversa nova **ler** o repositório antes de responder, em vez de confiar na memória, e usa o teste do
navegador como o contrato da tela. Copie tudo o que está entre as duas linhas abaixo.

---

## O pedido

Você vai continuar a transformar o painel do administrador da **Lastrea** num produto final, a partir de onde a
conversa de 07 e 08/11 parou. Eu posso ter de **apresentar a Lastrea em 17/11/2026**: até lá, a prioridade é deixar o
que já existe confiável e apresentável; o resto do plano continua depois.

### Antes de tudo: leia, não adivinhe

Antes da primeira resposta, leia:

1. este prompt inteiro;
2. `docs/27_PAINEL_PRODUTO_FINAL.md`, principalmente a seção 6 (a interface aprovada, o mapa das abas, a ordem das
   etapas e as decisões de 08/11);
3. as entradas "Andamento de 08/11" do `docs/11_PIVO_BASE_DE_CONHECIMENTO.md` (ficam no começo do arquivo, a mais
   nova primeiro);
4. `plataforma/LEIA-ME.md` e `testes/LEIA-ME.md`;
5. `testes/test_painel_navegador.py`: ele é **o contrato da tela**. Cada pedido meu até aqui virou uma asserção, com
   a data do pedido no comentário ("08/11, 20h47: ...").

Quando falar de uma função, uma rota, um arquivo ou um número, abra o arquivo e diga onde está (arquivo e linha). Se
não achar, diga que não achou; não suponha. Se este prompt e o código discordarem, vale o código, e você me avisa.

### Quem eu sou e como quero que você trabalhe

- Sou o Daniel, estudante de Engenharia de Computação no último semestre e assistente de engenharia de dados. Quero
  aprender: explique em português e em detalhe, **linha a linha**, o que cada mudança faz e por quê. Minha base de
  matemática é fraca: defina cada termo na primeira vez que ele aparecer.
- **Uma etapa por vez.** No começo de cada etapa, diga em poucas linhas o que vai mudar, quais arquivos serão tocados e
  como vamos conferir. Escreva os testes antes do código, implemente, rode, me mostre o resultado e **pare para eu
  aprovar**. Se eu pedir uma mudança, corrija na mesma etapa.
- Se uma etapa depender de uma decisão minha, pergunte antes de construir, com no máximo três opções e a sua
  recomendação.
- Se discordar de um pedido meu, diga com clareza e proponha uma alternativa. **Não implemente em silêncio uma versão
  diferente da que pedi.** Um exemplo real de 08/11: eu pedi para trocar "experimental" por "modelo puro", e a
  conversa anterior não trocou, porque a variante "experimental" é a RAG+C+V com o papel do valor, e não o modelo
  puro; ela explicou e deixou a decisão para mim. É assim que quero.
- Quando eu disser que algo "não ficou como pedi", releia o meu pedido original (o `docs/11` e o `docs/27` guardam a
  especificação) e me diga, item por item, o que foi feito e o que falta, **antes** de mexer.

### O projeto em poucas linhas

- **Lastrea: Plataforma de Qualidade de Dados com Rastreabilidade da Fonte à Resposta de um Modelo de Linguagem** é o
  meu TCC. O texto (TCC 24) foi entregue em 06/11/2026.
- A Lastrea registra a **linhagem** de cada dado, da fonte à resposta de um LLM local (qwen2.5:3b no Ollama), e o
  submete a **portões de qualidade** em cada camada da arquitetura medalhão (Landing → Bronze → Silver → Gold →
  Serving). Os portões da entrega são a validação (V1 formato, V2 o trecho citado existe, V3 o valor está no trecho) e
  a consistência (C: o modelo responde mais 5 vezes, com temperatura 0,7, e a resposta passa se pelo menos 2 das 5 a
  repetirem, ou seja, s ≥ τ = 0,4).
- O domínio é uma corretora **fictícia** com quatro fontes públicas (Receita Federal, FGC, Tesouro Direto e B3).
- O repositório é o **github.com/Martonidaz/Lastrea** (privado). O ramo de trabalho é o `tcc18-plataforma`, que chega
  ao `main` por *pull request* a cada lote terminado. Não crie outros ramos.

### Como começar a sessão

1. Se o repositório não estiver nesta sessão, anexe o `Martonidaz/Lastrea`, clone e entre no ramo `tcc18-plataforma`.
2. O ambiente: Python 3.13, `python -m pip install -r requirements.txt` e, para o teste do navegador, `pip install
   playwright`. Se `chromium.launch()` já funcionar, não reinstale o Chromium.
3. `git pull` e `git log --oneline -5`: no topo, o commit que acrescentou este `docs/28` (ou um mais novo).
4. `python testes/verificar.py` tem de terminar em **"tudo ok"** antes de qualquer mudança. Se não terminar, pare e me
   mostre o erro.

### Onde estamos (08/11, 22h)

**Feitas:** as etapas 1, 2, 2c e 2d (esta em quatro rodadas) do `docs/27`, seção 6.5. As abas hoje:

| Aba | Sub-abas |
|---|---|
| Início | nenhuma |
| Visão geral | nenhuma |
| Dados | Fontes e frescor · Camadas · Portões |
| Consultas | Todas · Fluxo da consulta · Linhagem dos dados |
| Operação | Serviços · Fila e recursos · Configuração |
| Governança | Usuários e acesso · Dados pessoais · Auditoria |
| Ajuda | nenhuma |

- **Fluxo da consulta** (`#parte-fluxo-consulta`): o fluxograma pergunta → recepção → fila → recuperação (com a base de
  conhecimento ao lado) → contextualização → geração → validações (V1 → V2 → V3) → consistência → destino (liberada ou
  retida, cada uma com o seu registro). O seletor acende o caminho de cada variante (modelo puro, RAG, RAG+V, RAG+C,
  RAG+C+V; as duas que o chat não oferece aparecem sem números, com um aviso); "Acompanhar uma consulta" e os exemplos
  mostram onde uma consulta passou e onde parou; a explicação fica ao lado (no celular, abaixo da etapa). **Ele serve
  para a apresentação; não mexa nele sem eu pedir.**
- **Linhagem dos dados** (`#parte-fluxo`): ainda é o fluxograma antigo em SVG, que mistura as camadas com as etapas da
  consulta e usa termos de dentro ("resposta gulosa"). Ele vai ser refeito na etapa 2f.

**Decisões já tomadas** (não reabra sem eu pedir):

- só o tema escuro;
- http agora, https numa etapa própria (os cartões dizem "Endereço: http://… (só nesta máquina)");
- o registro em duas tabelas físicas, entregues e barradas (etapa 2g);
- o monitoramento externo com Prometheus + Grafana, numa etapa própria;
- **nenhum comando de terminal na tela**: o terminal vira um console de verdade no painel, como o do Databricks (etapa
  12, com uma ADR antes); o botão de iniciar os serviços fica na etapa 13, também com ADR;
- o título do alerta de lentidão é "respostas lentas";
- o modo da API, na tela, se chama **"demonstração"** ou **"execução"**. Por dentro, a API ainda usa "reprodução" e
  "ao vivo"; o `painel.js` converte com `nomeModo()`;
- as funções das camadas: Extração (Landing), Conversão (Bronze), Padronização (Silver), Validação (a quarentena),
  Consolidação (Gold), Disponibilização (Serving); e a palavra é **"trechos"** (e não "unidades").

**Pendências que você vai encontrar:**

1. **Decisão minha:** o "experimental" (a variante `base-com-papel` em `plataforma/configuracao.py`). As opções que a
   conversa anterior me deu: (A, a recomendada) renomear para "RAG+C+V+P", só o nome; (B) oferecer o modelo puro (LLM)
   no chat como variante nova, o que muda o que o sistema responde e exige mexer no `testes/test_sistema.py` (linhas
   305–309, 512 e 567); (C) a A agora e a B numa etapa própria. Pergunte na etapa 0.
2. **Erro:** "Consultas por dia" agrupa pelo dia em UTC (`plataforma/painel/metricas.py`, `calcular`, que usa
   `r["em"][:10]`). Depois das 21h de Brasília, a consulta cai no dia seguinte. O Início já resolve o mesmo problema
   com `/admin/metricas?desde=` e o fuso de quem olha; proponha a correção com o teste antes.
3. A mensagem do chat no modo demonstração (`plataforma/api/app.py`, perto da linha 344) ainda diz "suba a API no modo
   ao vivo". O `testes/test_sistema.py` (linha 316) confere que ela começa por "Modo reprodução": mudar essa mensagem
   mexe no `test_sistema.py`, e isso só com a minha autorização.
4. As etapas da seção 6.5 do `docs/27` que faltam: 2e, 2f, 2g, 2b, 3 a 14, o https e o Prometheus + Grafana.
5. No `docs/27`, fora do plano: testar ao vivo, na apresentação, as cinco variantes (LLM, RAG, RAG+V, RAG+C e
   RAG+C+V). Hoje o chat oferece RAG, RAG+V, RAG+C+V e a experimental; depende da decisão 1.

### A ordem que proponho até 17/11 (confirme comigo na etapa 0)

- **Etapa 0.** A leitura acima, o `verificar.py`, um resumo curto do que mudou desde a seção 6.5 do `docs/27`, as
  decisões pendentes e o plano com datas até 17/11. Pare para eu aprovar.
- **P1. Correções pequenas.** "Consultas por dia" no fuso de quem olha; o nome da variante experimental, conforme a
  decisão; a mensagem do chat, se eu autorizar.
- **P2. A Linhagem dos dados (a 2f, reduzida).** Só a linhagem dos dados: as camadas em fluxo e, ao clicar numa
  camada, os arquivos dela (o tamanho, o SHA-256, a etapa que os gravou). O passo a passo de uma consulta sai daqui,
  porque já está no Fluxo da consulta; os termos de dentro também. Descreva o desenho e espere a minha aprovação antes
  do código.
- **P3. A 2e.** A ergonomia do Início e das Fontes (a lista está no `docs/27`, seção 6.5).
- **P4. O ensaio da apresentação.** Atualizar o `docs/16_ROTEIRO_DA_DEMONSTRACAO.md` para o painel novo: o caminho dos
  cliques, o que dizer em cada tela, o plano B se o Ollama ou o chat caírem (o modo demonstração) e a lista da véspera
  (o `verificar.py`, subir os serviços, uma pergunta de cada destino).
- **Congelar as funcionalidades em 15/11:** depois disso, só correções, para não chegar à apresentação com algo novo e
  não testado.
- **Depois de 17/11:** a 2g, a 2b, o https, o Prometheus + Grafana e as etapas 3 a 14.

### As regras que não mudam

1. **O experimento está congelado.** Nada muda em `pesquisa/estudo1/`, nada é acrescentado ali, e o experimento não
   roda de novo. O nível 0 do `testes/verificar.py` confere o SHA-256 de cada arquivo.
2. **O sistema decide igual ao experimento:** o `testes/test_sistema.py` confere as 106 perguntas e não pode quebrar.
   Toda mudança na `plataforma/` tem um teste escrito **antes** do código. Um teste novo entra na lista do nível 4 do
   `verificar.py`.
3. **Antes de cada commit:** `python testes/verificar.py` terminando em "tudo ok" e `git status` sem segredo. Commits
   pequenos, com a mensagem em português. Comece cada sessão com `git pull`.
4. **Segredos fora do Git:** os `.env`, `plataforma/dados/` (o registro das consultas, com e-mails e perguntas) e
   `pacotes/`. Não crie contas nem digite senhas por mim.
5. **Nenhum dado de empresa**, e nada vai para o Google Drive.
6. **O texto do TCC não muda nesta tarefa** (`texto/`). Se uma etapa contradisser o que o TCC 24 diz, avise.
7. Ao terminar cada etapa, registre no `docs/11` uma entrada "Andamento de \<data\>" (no começo, a mais nova primeiro)
   e, se o plano mudar, atualize o `docs/27`.
8. **Só o tema escuro**, com os *tokens* do `painel.css` (contraste de pelo menos 4,5:1; o teste confere).
9. **Nenhum comando de terminal na tela**, nem dentro das sugestões do catálogo de diagnóstico.
10. **Produto, não trabalho acadêmico:** nenhuma citação do texto do TCC; nenhum termo de dentro sem explicação
    ("gulosa", "gabarito", "artefato"); nada de "de pé", "num", "numa" ou "passo 3" na tela. Os testes conferem.
11. **Nada carregado da internet** em tempo de execução: as fontes e os scripts vêm da própria API, a lista dos
    arquivos servidos é fechada (`ARQUIVOS`, em `plataforma/painel/rotas.py`), e a política de conteúdo (CSP) não
    permite `eval`.
12. **Nenhum número inventado na tela:** tudo sai do registro, da linhagem ou da configuração. O que não existe nesta
    fase aparece tracejado, como "desligado nesta fase".

### O mapa do código (para não procurar às cegas)

- `plataforma/painel/estatico/painel.html`: uma `<section class="parte" id="parte-…">` por sub-aba.
- `plataforma/painel/estatico/painel.js` (cerca de 1.700 linhas, ainda em um arquivo só; a divisão é a etapa 2b):
  - `ABAS` e `irParte()`: as abas, as sub-abas e qual parte aparece;
  - `desenharInicio()`, o Início; `desenharVisao()`, os números da Visão geral, as camadas, a configuração, e chama
    `desenharEtapas()` (Onde o tempo vai) e `desenharFluxoConsulta()`;
  - o bloco do Fluxo da consulta: `fcCaminhos()`, `fcUsa()`, `fcPercurso()`, `desenharFluxoConsulta()`,
    `fcExplica()`, `fcNesta()` e `fcAcompanhar()`;
  - a Linhagem dos dados antiga: `desenharFluxo()`, `CAIXA`, `TEXTO` e `EXPLICA`; `blocosDaConsulta()` monta o
    detalhe de uma consulta, e o Fluxo da consulta também o usa;
  - `desenharConsultas()`, a tabela de Consultas › Todas; `montarExplorador()`, as fontes, com a linhagem;
  - `nomeModo()`, "demonstração" ou "execução"; `medirAlto()`, a altura do topo fixo, na variável CSS `--alto`.
- `plataforma/painel/estatico/painel.css`: os *tokens* no começo; os blocos de cada tela, com um comentário datado.
- O servidor: `plataforma/painel/rotas.py` (as rotas `/admin/…`); `plataforma/painel/metricas.py` (`fluxo()`, as
  contas por etapa, e `calcular()`, o resumo); `plataforma/observabilidade/__init__.py` (`alertas()` e
  `tempos_por_etapa()`); `plataforma/diagnostico/catalogo.json`; `plataforma/configuracao.py` (`VARIANTES`);
  `plataforma/servico/resposta/responder.py` (as etapas medidas: busca, gulosa, controles e amostras);
  `plataforma/linhagem/registro.py` (o registro em SQLite).
- Os testes da tela: `testes/test_painel_navegador.py` (as seções 0 a 7, uma por parte; com `LASTREA_TELAS=<pasta>`,
  grava as capturas) e `testes/test_diagnostico.py` (a lista `PARTES_DO_PAINEL` e o filtro de termos informais).

### Armadilhas que já custaram tempo

- No Playwright, `has_text` não diferencia maiúsculas e acha pedaços de palavras ("a API" aparece dentro de outros
  cartões): para um nome exato, use `get_by_text(nome, exact=True)`. Já o `to_contain_text` diferencia maiúsculas.
- Nunca use `wait_for_function("...")`: a CSP do painel barra o `eval`. Para esperar, use `expect` e seletores.
- Os dados do teste do navegador: 5 consultas do administrador e 1 com HTML malicioso (a de XSS). A p074 (RAG+C+V) passa
  nas validações e é barrada na consistência (0 de 5 amostras repetem), com a resposta barrada "2 dias úteis".
- No celular, a explicação do Fluxo da consulta (`#fc-lado`) é movida para dentro da etapa clicada: antes de refazer a
  lista, ela volta para o lugar dela (senão some junto).
- Uma regra de CSS de computador (`align-items: start`) já fez um bloco alargar a página no celular. Depois de mexer
  na interface, confira a largura da página com 390 px (o teste do navegador faz isso).
- A API chama o modo de "reprodução"; a tela, de "demonstração". Não misture os dois nomes na tela.

### Ao fim de cada etapa, me entregue

1. o que mudou, em poucas linhas, e a explicação linha a linha das partes novas;
2. as capturas no tema escuro: computador (1366 × 900) e celular (390 de largura), em boa resolução (o
   `deviceScaleFactor` 2 do Playwright);
3. o resultado do `verificar.py`;
4. o commit no `tcc18-plataforma` (e, ao fim de um lote aprovado, o *pull request* para o `main`);
5. a entrada no `docs/11` (e o `docs/27`, se o plano mudou);
6. a próxima etapa e qualquer decisão que ela vai pedir de mim.

Comece pela etapa 0.

---

## Notas (fora do prompt)

- **Por que este formato reduz a alucinação:** a conversa nova não herda a memória desta; por isso o prompt manda ler
  os arquivos que guardam o estado (o `docs/27`, o `docs/11` e o teste do navegador), citar arquivo e linha, e dizer
  quando não achar. O teste do navegador é a especificação executável: um pedido que ela esquecer quebra um teste.
- **O que foi decidido e o que está aberto** fica separado no prompt, para a conversa nova não reabrir uma decisão nem
  decidir sozinha uma pendência.
- A proposta de ordem até 17/11 vai do menor risco para o maior e congela as funcionalidades dois dias antes: a
  apresentação usa o que já está testado.
