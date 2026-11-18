# 27 · O painel como produto final: o inventário e o plano aprovado

**07/11/2026, 16h41 (chat do Claude).** A etapa 0 do doc 26. O Daniel aprovou o mapa do menu, a ordem das etapas (com
a etapa 2b) e a decisão sobre o "ao vivo". Cada etapa segue o protocolo do doc 26: o que muda e como conferir,
implementação com teste antes, capturas de tela, `verificar.py` em "tudo ok", commit no `tcc18-plataforma`, entrada
no doc 11 e parada para aprovação.

## 1. O ponto de partida

- **Os ramos.** O `tcc18-plataforma` (07/11, 16h14) é o mais atual e tem tudo. O `main` tem o mesmo conteúdo (o
  *merge* do PR #21). O `tcc16-objetividade` (05/11, 23h07) tem dois commits fora do `tcc18-plataforma`, mas o
  conteúdo deles já está lá: a entrada de 05/11 do doc 11, o doc 24 marcado como aplicado e a frase "nº 531 do
  registro" no `texto/fonte/conteudo.txt`. Ele continua guardado para o estudo 2.
- **O `verificar.py`:** tudo ok (o Neo4j pulado, sem `--neo4j-senha`).
- **O painel de hoje é o de 29/10.** O desenho de 07/11 (Claude Design, "Painel da Lastrea: proposta de redesenho")
  nunca foi implementado. Os textos que a etapa 1 do doc 26 manda tirar ("painel do engenheiro de dados", "base
  avaliada de 11/10/2026", "O que perdeu qualidade…", "Desenho para aprovação…", "como na Figura 1") estão só no
  desenho. No código, o cabeçalho tem "Administração", quatro pílulas, a caixa "ao vivo", "atualizado às", o e-mail e
  Sair; as referências ao TCC estão no fluxo ("No TCC: …"), na explicação do *s* e na Ajuda.

## 2. O inventário: cada parte, as rotas e os testes

Uma **rota** é um endereço da API que devolve dados; todas abaixo começam com `/admin/`. "Navegador §n" é a seção n
do `testes/test_painel_navegador.py`.

| Parte (`data-parte`) | Rotas que usa | Testes que a conferem |
|---|---|---|
| Visão geral (`visao`) | `estado`, `metricas`, `consultas`, `componentes`, `saude`, `avaliacoes` | navegador §2; `test_sistema`; `test_robustez`; `test_fila` |
| Fluxo de uma pergunta (`fluxo`) | `metricas`, `consultas`, `consultas/{id}`, `estado` | navegador §3 e §4; `test_sistema`; `test_painel_citacao` |
| Consultas (`consultas`) | `consultas?n=&depois_de=` (a cada 8 s) | navegador §4; `test_sistema`; `test_compartilhar` |
| Usuários (`usuarios`) | `usuarios`, `POST usuarios/senha-provisoria` | navegador §5; `test_sistema`; `test_robustez`; `test_senha` |
| Governança (`governanca`) | `saude`, `avaliacoes`, `auditoria`, `POST usuarios/exportar`, `usuarios/apagar`, `retencao`, `/metrics` | navegador §5b; `test_sistema`; `test_robustez`; `test_compartilhar` |
| Configuração (`config`) | `estado` | navegador §2b; `test_sistema` |
| Linhagem dos arquivos, Fontes e unidades, Passo a passo, Perguntas e resultado, Conferências | `linhagem` (o `linhagem.json`, 1,3 MB) | navegador §6; `test_sistema`; `test_ferramentas` |
| Como usar (`ajuda`) | nenhuma (texto fixo) | navegador §6 |
| A entrada, a saída e a sessão | `POST entrar`, `POST sair`, `estatico/{nome}` | `test_sistema`, `test_robustez`, `test_compartilhar`, `test_executar` |

**O que a API já tem e o painel não mostra:** o frescor (`GET /admin/frescor`) e o aviso de mudança
(`POST /admin/fontes/{fonte}/avisar`); a fila inteira (`fila.situacao()`, em `componentes.api.fila`; hoje só aparece
o número de quem espera); todas as violações de uma resposta (`diagnosticos`, em `consultas/{id}`); e as falhas na
ordem de correção (`falhas_em_ordem`, em `saude`).

**A falha intermitente do teste do navegador (achado 6 da revisão de 07/11).** O teste lê o `#atualizado` logo depois
que o `#app` aparece (linha 127), mas o `painel.js` mostra o `#app` (linha 1690) antes de carregar as métricas e de
chamar `marcarAtualizado()` (linhas 1696 a 1700). Com a máquina ocupada, o campo ainda está vazio. O erro é do teste,
que lê sem esperar; a correção é um `expect(...)` do Playwright, que espera o texto chegar.

## 3. O mapa novo do menu (aprovado; revisto na seção 6)

| Grupo (barra lateral) | Sub-abas | De onde vem |
|---|---|---|
| Visão geral | nenhuma | `visao`, reescrita na etapa 4 |
| Dados | Fontes e frescor · Camadas · Portões (08/11) | `fontes`; a ficha e as verificações da governança; o frescor (sem tela hoje) |
| Consultas | Todas · O caminho (a linhagem, da fonte à resposta) | `consultas`; `fluxo` e `linhagem` numa tela só |
| Operação | Serviços · Fila · Configuração | os cartões dos componentes; a fila (sem tela hoje); `config` |
| Governança | Usuários e acesso · Dados pessoais · Auditoria | `usuarios`; a LGPD e a retenção; a trilha e a política |
| Ajuda | nenhuma | `ajuda`, sem referências ao TCC |
| **sai do painel** | — | `passos`, `perguntas`, `sobre`: continuam em `pesquisa/` e no `python plataforma/linhagem/explorar.py` |

Os três ajustes à proposta do doc 26:
- "Uma consulta" não é sub-aba: é o detalhe que se abre da lista, em `#consultas/42` (sem uma consulta escolhida,
  a sub-aba ficaria vazia).
- O texto do Prometheus sai da Governança (achado 5 da revisão); o `/metrics` continua para os coletores, com um link
  em Operação › Serviços.
- Em "O caminho", a linhagem dos arquivos vai da Landing à Serving; os arquivos do laboratório (gabarito, divisão, τ,
  resultados) são do experimento e saem com ele.

## 4. A ordem das etapas (aprovada; revista na seção 6)

| Etapa | O que muda | Arquitetura e pastas | Lote (PR) |
|---|---|---|---|
| 1. Cabeçalho e textos | `painel.html`, `painel.js`, `painel.css`; o teste do navegador | nada | A |
| 2. Menu, sub-abas, barra recolhível; o experimento sai | sai cerca de um quarto do `painel.js`; os testes do navegador | nada no servidor | A |
| 2b. A casa arrumada | o CSS em `css/` (*tokens*, base, componentes, telas) e o JS em `js/`, um módulo por tela; nada muda na tela | `estatico/css/`, `estatico/js/`; a rota dos estáticos com uma lista fechada; `vitrine.py` | A |
| 3. Endereço e ponto de leitura | o roteador (`js/rotas.js`) | nada | A |
| 4. Visão geral | cards clicáveis; avisos na ordem de correção | talvez uma função de ordenar os alertas em `diagnostico/` (teste antes) | B |
| 5. Página inicial | `#inicio`, a primeira tela depois da entrada | nada (a mesma página) | B |
| 6. Consultas e frescor | a lista com filtros; a consulta na ordem da história; Recapturar | o `avisar` pela sessão de escrita e na auditoria (teste antes) | B |
| 7. Identidade visual | o símbolo, as fontes OFL locais, a paleta escura padrão | `fontes/`, `icones/` | C |
| 8. Preferências | a tela; a tabela `preferencias`; `idiomas/pt-BR.json` e `en.json` | tabela nova; a LGPD passa a incluí-la | C |
| 9. Acesso | papéis e permissões | tabela de papéis; muda a regra de entrada | D |
| 10. Console SQL | DuckDB só de leitura | módulo novo | D |
| 11. Serviços | o ADR; depois a API, o modelo e o chat | `docs/adr/`; talvez o processo do console | E |
| 12. Pastas | `git mv` para a forma final | `painel/` → `console/`, se o ADR confirmar | E |

**Por que a 2b.** Com a divisão dos arquivos na etapa 7, as etapas 3 a 6 reescreveriam quatro telas dentro de um
arquivo de 1.719 linhas, e a 7 as recortaria de novo. O recorte vem antes; a escolha de cor, fonte e símbolo continua
na 7, que passa a mexer só nos valores dos *tokens*. A prova de que a 2b não mudou nada é o teste do navegador passar
igual. Pelo mesmo motivo, os textos vão para `idiomas/` uma vez só, na etapa 8, sobre os textos finais.

**O "ao vivo" (decisão aprovada).** A caixa sai: o painel atualiza sempre, a cada 8 s, e para quando a aba está
escondida (como já faz); o "atualizado às" vai para a dica do cabeçalho.

**A data da defesa** ainda não foi informada. Se ela cair antes do fim da etapa 6, os lotes A e B vão ao `main` antes
dela, e o `main` não muda até a defesa passar.

## 5. Cuidados que entram nas etapas

- **A dica só ao passar o mouse** não funciona pelo teclado nem no celular: a mesma dica aparece com o foco do
  teclado, e o toque leva à seção de detalhe.
- **Etapa 10:** com `enable_external_access = false`, o DuckDB também não lê as tabelas Delta (são arquivos). O
  caminho: carregar as tabelas permitidas na memória, travar a configuração e só então rodar a consulta.
- **Etapa 11:** "desligar o modelo" pode ser descarregá-lo da memória (`keep_alive: 0` na API do Ollama) ou encerrar o
  Ollama; a primeira é a mais segura no Windows. Vai para o ADR.
- **O link público só de leitura:** cada rota ou arquivo estático novo também entra na lista do `vitrine.py`; o
  `test_compartilhar.py` confere a cada etapa.
- **Etapa 8:** as sessões abertas pela chave da API ou pelo link do passo 3 não têm e-mail; as preferências delas são
  as do "administrador", compartilhadas. Decide-se na etapa 8.
- **O `plataforma/LEIA-ME.md`** ainda cita caminhos antigos (`controles/`, `camadas.py`, `registro.py`); a etapa 12 o
  atualiza.

## 6. A interface aprovada (07/11, 22h10) e o plano revisto

O Daniel achou o painel de antes "artificial" e pediu cinco direções visuais a partir de sites de referência (Linear,
Vercel, Stripe e Stripe Press, Tableau, Tremor, Apple, Cuberto e outros). Elas estão no Claude Design, em "Lastrea:
cinco direções visuais", na página "As cinco direções". Ele escolheu o melhor de cada uma, e a combinação foi revista
três vezes até a aprovação. Ela está na página "A interface combinada" do mesmo desenho, com quatro telas: Início,
Visão geral, Consultas e Operação › Fila e recursos. **Esse desenho é o modelo**: as etapas seguintes o implementam.

### 6.1 A identidade

- **Só o tema escuro** (decisão do Daniel em 08/11: o tema claro saiu do CSS, e não há botão de tema). Fundo `#0F141B`; superfícies `#131A23`, `#151C25` e `#1B2430`; linhas `#222B38` e
  `#253041`; texto `#E8EDF3`, `#C3CCD8` e, o mais suave, `#8E9BAD` (contraste de pelo menos 4,5:1 sobre as superfícies).
- **O acento** é o azul `#7AA7FF` (botões principais, links e o símbolo). **Os estados:** certo `#5BC08A`, atenção
  `#E9B44C`, erro `#F07B6E`; sempre com um ícone ou uma palavra (✓, !, ✕, –), nunca só a cor.
- **Os sete tipos de pergunta** (os de `plataforma/servico/resposta/tipo_pedido.py`) têm cor fixa, sempre ao lado do
  nome: valor `#7AA7FF`, percentual `#C59BF2`, prazo `#4FC3C7`, horário `#F5C26B`, sim ou não `#9AD27A`, número
  `#E58FB5`, em aberto `#8E9BAD`.
- **As letras:** Newsreader (com serifa) nos títulos e nos textos para ler; Public Sans nos controles, nas tabelas e
  nos números (com algarismos tabulares). As duas têm licença OFL e serão servidas pelo próprio projeto, sem internet.
- **O símbolo:** uma medalha (o círculo com um anel e o L) no azul do acento; leva ao Início.

### 6.2 A estrutura

- **O cabeçalho:** o símbolo e o nome à esquerda; API, Modelo, Chat e Fila **centralizados**, numa cápsula; à direita,
  a busca rápida (Ctrl K) e só a inicial do usuário, que abre um cartão (nome, e-mail, papel, Preferências e Sair) ao
  passar o mouse ou ao clicar.
- **As abas ficam na horizontal, abaixo do cabeçalho, com ícones**, e um botão as expande para mostrar os nomes (no
  Início, elas aparecem com os nomes). A primeira é o **Início**, com o ícone de casa, que faz o mesmo que o símbolo.
  Isso substitui a barra lateral recolhível do doc 26.
- **O Início** é a página de relatório: a data e a hora, um título objetivo ("24 consultas hoje, e duas coisas para
  você conferir."), o resumo em prosa, "O que fazer, em ordem" (com os termos técnicos dentro de "Detalhes técnicos"),
  a estante das quatro fontes (a que mudou sobe e ganha uma etiqueta, sem contorno vermelho) e os números do dia.

### 6.3 Os princípios novos (valem para todas as etapas)

- **Data sempre com hora, e hora sempre com data** ("sáb 07/11, 14h31"). Um total de um dia mostra a janela na dica
  ("qui 05/11, das 00h00 às 23h59").
- **Todo gráfico responde ao mouse e ao clique**: passar o mouse mostra os números daquele ponto; clicar filtra os
  outros gráficos e as listas da página, como num painel do Power BI. O filtro aparece num chip com ✕ para tirar.
- **Os termos técnicos** (TD, Landing, 200/304, V3) ficam no detalhe; a tela fala por extenso ("Conferir o que mudou
  nas Regras do Tesouro Direto"). Os percentuais de um todo somam 100% (o método do maior resto).
- **O período** é um botão discreto ao lado do título: Hoje, 7 dias, 30 dias e Personalizado (data e hora de início e
  de fim). O cartão de tempo e recursos tem o seu próprio período.
- **Exportar** em CSV, XLSX e PDF, com os filtros de agora.

### 6.4 O mapa do menu, revisto

| Aba | Sub-abas | Etapa |
|---|---|---|
| Início | nenhuma | 6 |
| Visão geral | nenhuma | 5 |
| Dados | Fontes e frescor · Camadas · Portões (08/11) | 2 (a estrutura) e 8 |
| Consultas | Todas · O caminho (a linhagem, da fonte à resposta; opção A: o fluxograma é a tela única, e clicar numa camada mostra os arquivos dela) | 2 e 7 |
| Operação | Serviços · Fila e recursos · Configuração | 2 e 9 |
| Governança | Usuários e acesso · Dados pessoais · Auditoria | 2 |
| Ajuda | nenhuma | 2 |

### 6.5 A ordem das etapas, revista

As etapas de 1 a 3 continuam; a identidade visual vem para a 2c; entram as etapas novas pedidas na revisão do desenho
(os recursos, a exportação e a tela da fila).

| Etapa | O que muda | Lote |
|---|---|---|
| 1. Cabeçalho e textos | feita (commit `22dbbe6`) | A |
| 2. As abas e as sub-abas; o experimento sai; "O caminho" junta o fluxo e a linhagem | feita (commits `581e2fd`, `b8c3193`, `25f35b4` e `06c1499`); no servidor, só o `onde` de três alertas | A |
| 2c. A identidade e o Início (antecipada em 08/11, antes da 2b) | feita (commits `9fe3ea0` e `186b1c2`): a seção 6.1 no painel inteiro, só no escuro; o cabeçalho da 6.2; a casa e os nomes das abas como no desenho; o Início com os dados de hoje. No servidor: as fontes na lista dos estáticos, `/admin/metricas?desde=`, o `onde` de três alertas e dois textos do catálogo | A |
| 2d. Textos e cartões (pedidos de 08/11) | feita em quatro rodadas (a última nos commits `ad4f4ba` e `63bd76c`): a entrada sem dicas; os alertas com o que aconteceu, o impacto e como resolver; a Visão geral enxuta; Serviços; as camadas recolhíveis, com as funções novas e os números em trechos; as abas reorganizadas; o modo "demonstração" ou "execução"; **o fluxograma do Fluxo da consulta** (a parte da 2f que era dele) | A |
| 2e. Ergonomia do Início e das Fontes | feita em 13/11 (a P3 do `docs/28`): seções recolhíveis com o título preso ao rolar; a estante na cor da situação (com ícone e palavra), agrupada e filtrada por domínio (campo novo da política de dados), com o formato de cada fonte; a ficha das fontes em cartões no celular; as datas por extenso, com a hora quando o dado a tem e o ano quando não é o de agora; sem "gabarito" e "gulosa" | A |
| 2f. A Linhagem dos dados redesenhada | feita em 13/11 (a P2 do `docs/28`): só a linhagem, as camadas em fluxo e, ao clicar numa camada, os arquivos dela (tamanho, SHA-256, quem gravou, de onde veio); o passo a passo antigo da consulta, os termos de dentro e os comandos de terminal saíram | A |
| 2g. O registro em duas tabelas (decisão de 08/11) | as consultas entregues e as barradas em tabelas separadas, com a migração dos dados gravados; quem lê o registro (o painel, as métricas, a LGPD, a retenção) lê as duas; o teste antes | B |
| 2b. A casa arrumada | o CSS e o JS divididos em arquivos por papel, sem mudar a tela | A |
| 3. Endereço e ponto de leitura | cada aba e sub-aba com o seu endereço; a rolagem guardada | A |
| 4. Os recursos de cada consulta | o registro guarda o processador e a memória do Ollama durante cada resposta (a fila responde uma por vez, então a medida é da consulta) e o tipo da pergunta; teste antes | B |
| 5. Visão geral | o caminho dos dados, as perguntas por tipo, por dia, tempo e recursos, a fila; os gráficos que filtram | B |
| 6. Início, o que falta | o botão de período; o texto de cada alerta em linguagem de quem lê (hoje vem o do servidor, com termos técnicos) | B |
| 7. Consultas | a lista com os filtros, o gráfico de linhas, uma consulta na ordem da história, a exportação (CSV, XLSX, PDF) | B |
| 8. Dados | as fontes e o frescor (Recapturar), as camadas e os portões | B |
| 9. Operação › Fila e recursos | quem espera, a fila hora a hora, a espera e a resposta de cada consulta, o processador e a memória | B |
| 10. Preferências | o tema, o tamanho do texto, os cards, o idioma, o modo para daltonismo | C |
| 11. Acesso | papéis e permissões | D |
| 12. Console SQL | DuckDB só de leitura | D |
| 13. Serviços | o ADR; depois a API, o modelo e o chat | E |
| 14. Pastas | `git mv` para a forma final | E |

**O que já se sabe das etapas novas:** o registro guarda `segundos`, mas não o processador, a memória nem o tipo da
pergunta (o tipo existe em `responder.py`, no `Resultado`). O `psutil` já está instalado (vem com outro pacote) e
entraria no `requirements.txt`. O `openpyxl` (para o XLSX) não está; a alternativa sem dependência nova é escrever o
XLSX com a biblioteca padrão (um arquivo zip com XML), e o PDF pode sair da impressão do navegador. Decide-se na
etapa 7.

**Fora deste plano, para outra conversa:** testar ao vivo, na apresentação, as cinco variantes (LLM, RAG, RAG+V, RAG+C
e RAG+C+V).

**Decisões de 08/11.** Só o tema escuro. O https dos serviços locais vira uma etapa própria (certificado local e
proxy); até lá, os cartões mostram "Endereço: http://… (só nesta máquina)". O registro em duas tabelas físicas
(etapa 2g). O monitoramento externo: Prometheus + Grafana, numa etapa depois da 2f. O botão que inicia o chat ou o
modelo pelo painel fica na etapa 13 (Serviços, com a ADR), porque dá à API o poder de abrir programas na máquina.
O título do alerta de lentidão virou "respostas lentas", com o aval do Daniel (a linha do `test_sistema.py` que
confere a palavra mudou junto). **O console no painel** (pedido de 08/11): o painel não mostra comandos de terminal;
o terminal vira um console de verdade no painel, como o do Databricks, na etapa 12 (que era só o console SQL), com
uma ADR antes: só o administrador, uma lista fechada do que pode rodar e tudo na trilha de auditoria.

**A reorganização de 08/11 (terceira rodada da 2d).** Dados: Fontes e frescor · Camadas · Portões. Consultas: Todas ·
Fluxo da consulta · Linhagem dos dados. Operação: Serviços · Fila e recursos · Configuração. A Visão geral ficou só
com os números, as consultas por dia e a avaliação dos usuários. **A etapa 2f é o fluxograma do Fluxo da consulta**,
como o Daniel o descreveu: a pergunta (e as variantes), a recepção pela API, a fila, a recuperação (as duas buscas e
a fusão), a base de conhecimento, a contextualização (com a base externa desligada nesta fase), a geração (a
temperatura), as validações como portões em sequência, a consistência, e o destino: retida ou liberada, cada uma
gravada na sua tabela (a etapa 2g).

**A quarta rodada da 2d e o plano até 17/11 (08/11, 22h40).** O fluxograma do Fluxo da consulta foi feito (o
`docs/11` descreve) e o Daniel o aceitou para a apresentação de 17/11, mesmo não estando ainda do jeito que ele queria.
A continuação vai para outra conversa, com o prompt do `docs/28_PROMPT_CONTINUACAO_DO_PAINEL.md`, que propõe esta ordem
até 17/11: as correções pequenas ("Consultas por dia" no fuso de quem olha, o nome da variante experimental conforme a
decisão do Daniel, a mensagem do chat no modo demonstração se ele autorizar mexer no `test_sistema.py`), a Linhagem dos
dados reduzida (2f), a 2e e o ensaio da apresentação (o `docs/16`), com as funcionalidades congeladas a partir de 15/11.

**O plano até 30/11 (12/11, 22h).** A apresentação passou de 17/11 para **30/11**. A ordem aprovada na etapa 0 do
`docs/28`: **P1** em 13/11 (feita em 12/11: o fuso de "Consultas por dia", o nome RAG+C+V+P e a mensagem do chat);
**P2**, a Linhagem dos dados (a 2f reduzida, com o desenho aprovado antes do código), de 14 a 17/11; **P3**, a 2e, de
18 a 20/11; **P5**, o modelo puro (LLM) como variante do chat, para mostrar as cinco variantes ao vivo, de 21 a 24/11,
só se as anteriores fecharem no prazo; **P4**, o roteiro da apresentação (`docs/16`), em 25/11; **funcionalidades
congeladas em 26/11**; de 27 a 29/11, o ensaio na máquina do Daniel, com o Ollama; 30/11, a apresentação. Depois: a
2g, a 2b, o https, o Prometheus + Grafana e as etapas 3 a 14.

**13/11: a P2 feita** (a Linhagem dos dados, a 2f reduzida: as camadas em fluxo e os arquivos de cada uma; o passo a
passo de uma consulta ficou só no Fluxo da consulta). Próxima: a P3, a 2e.

**13/11: a P3 feita** (a 2e). Com a P1, a P2 e a P3 prontas antes do previsto, o que falta até 30/11 é a P5 (o modelo
puro no chat, se o Daniel quiser), a P4 (o roteiro da apresentação) e o ensaio.

**13/11: a P4 feita** (o roteiro da apresentação, `docs/16`, conferido pelo `testes/test_roteiro.py`). Falta, até
30/11: a P5 (o modelo puro no chat), se o Daniel quiser, e o ensaio na máquina dele.
