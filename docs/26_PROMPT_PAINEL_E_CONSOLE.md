# 26 · Prompt: o painel da Lastrea como produto final (interface, configuração e arquitetura)

**07/11/2026 (chat do Claude).** O Daniel revisou o desenho do painel ("Painel da Lastrea: proposta de redesenho", no
Claude Design) e listou o que quer. Este documento é o **prompt para colar numa conversa nova deste Projeto**. Ele
transforma os pedidos em etapas, da mais simples para a mais complexa, e cada etapa é resolvida e aprovada antes da
próxima. Copie tudo o que está entre as duas linhas abaixo.

---

## O pedido

Você vai me ajudar a transformar o painel do administrador da **Lastrea** num **produto final**, uma etapa por vez,
**da mais simples para a mais complexa**. Algumas etapas mudam a arquitetura e o funcionamento do projeto e, por isso,
a organização das pastas e dos arquivos. Antes de começar, leia este prompt inteiro, o `README.md` do repositório, o
`docs/13_ONDE_ESTAMOS.md`, a última entrada "Andamento" do `docs/11_PIVO_BASE_DE_CONHECIMENTO.md` e o
`plataforma/LEIA-ME.md`.

### Quem eu sou e como quero que você trabalhe

- Sou o Daniel, estudante de Engenharia de Computação no último semestre e assistente de engenharia de dados. Quero
  aprender: explique em português e em detalhe, **linha a linha**, o que cada mudança faz e por quê. Minha base de
  matemática é fraca, então defina cada termo na primeira vez que ele aparecer.
- **Uma etapa por vez.** No começo de cada etapa, diga em poucas linhas o que vai mudar, quais arquivos serão tocados e
  como vamos conferir. Depois implemente, teste, me mostre o resultado (com uma captura de tela quando for interface) e
  **pare para eu aprovar** antes da etapa seguinte. Se eu pedir uma mudança, corrija na mesma etapa.
- Se uma etapa depender de uma decisão minha (um nome, uma cor, um comportamento), pergunte antes de construir, com no
  máximo três opções e a sua recomendação.
- Se discordar de algum pedido meu (por exemplo, por segurança ou porque contradiz o TCC), diga isso com clareza e
  proponha uma alternativa. Não implemente em silêncio uma versão diferente da que pedi.

### O projeto em poucas linhas

- **Lastrea: Plataforma de Qualidade de Dados com Rastreabilidade da Fonte à Resposta de um Modelo de Linguagem** é o
  meu TCC. O texto (TCC 24), que é a documentação, foi entregue à banca em 06/11/2026; o que falta é a defesa.
- A Lastrea registra a **linhagem** de cada dado, da fonte à resposta de um LLM local (qwen2.5:3b no Ollama), e o
  submete a **portões de qualidade** em cada camada da arquitetura medalhão (Landing → Bronze → Silver → Gold →
  Serving). Os portões da entrega são a validação (V1 formato, V2 o trecho citado existe, V3 o valor está no trecho) e
  a consistência (C, o escore *s* com τ = 0,4). O painel deve responder: **o que** perdeu qualidade, **quando** e
  **onde**.
- O domínio de aplicação é uma corretora **fictícia** com quatro fontes públicas (Receita Federal, FGC, Tesouro Direto
  e B3).
- O repositório é o **github.com/Martonidaz/Lastrea** (privado). O ramo de trabalho é o `tcc18-plataforma`, que chega ao
  `main` por *pull request* a cada lote terminado. Não crie outros ramos.

### Como o painel está hoje

- Fica em `plataforma/painel/` (`rotas.py`, `leitura.py`, `metricas.py`, `sessoes.py`, `vitrine.py` e
  `estatico/painel.html`, `painel.css`, `painel.js`). Ele é servido pela **própria API**, em
  `http://127.0.0.1:8000/admin`, e o login usa uma sessão aberta pela chave da API.
- As 12 partes do menu (o `data-parte` de cada botão): visão geral, fluxo de uma pergunta, consultas, usuários,
  governança, configuração, linhagem dos arquivos, fontes e unidades, passo a passo, perguntas e resultado,
  conferências e como usar.
- Para subir tudo hoje, são os cinco passos de `operacao/` (1_preparar, 2_ollama, 3_api, 4_chat, 5_abrir). A API usa a
  porta 8000, o Ollama a 11434 e o chat (Open WebUI) a 3000. Cada um é aberto num terminal.
- Os testes do painel: `testes/test_painel_navegador.py` (com o Playwright; `LASTREA_TELAS=<pasta>` grava as capturas),
  `testes/test_painel_citacao.py`, `testes/test_fila.py`, `testes/test_robustez.py` e `testes/test_executar.py`.
- O que já existe e quase não aparece no painel: o frescor das fontes (`GET /admin/frescor`; a recaptura com o GET
  condicional em `plataforma/camadas/recaptura/`), a fila com prioridade (`plataforma/servico/fila.py`; no painel, só
  aparece o número de quem espera), todas as violações de uma resposta (`plataforma/portoes/entrega/validacao.py`) e o
  diagnóstico na ordem de correção (`plataforma/diagnostico/`). O lakehouse (tabelas Delta + DuckDB) está em
  `plataforma/camadas/lakehouse/`.
- A revisão de 07/11 encontrou: um menu com nomes antigos ("base de conhecimento", "controles"); uma visão geral que
  responde "está de pé?" em vez de "o que falhou, quando e onde"; no fluxo, o seletor de variante podendo discordar da
  consulta acompanhada e "T = 0,7" (a temperatura) confundindo com o τ; a governança misturando o texto das métricas
  do Prometheus com as tabelas do dia a dia; e o teste do navegador falhando uma vez com a máquina ocupada (o
  "atualizado às" ainda vazio).

### As regras que não mudam

1. **O experimento está congelado.** Nada muda em `pesquisa/estudo1/`, nada é acrescentado ali, e o experimento não
   roda de novo (`base.py responder`, `avaliar.py avaliar`). O nível 0 do `testes/verificar.py` confere o SHA-256 de
   cada arquivo.
2. **O sistema decide igual ao experimento:** o `testes/test_sistema.py` confere as 106 perguntas e não pode quebrar.
   Toda mudança na `plataforma/` tem um teste escrito **antes** do código. Um teste novo entra na lista do nível 4 do
   `verificar.py`.
3. **Antes de cada commit:** `python testes/verificar.py` terminando em "tudo ok" e `git status` sem segredo. Commits
   pequenos, com a mensagem em português. Comece cada sessão com `git pull`.
4. **Segredos fora do Git:** os `.env`, `plataforma/dados/` (o registro das consultas, com e-mails e perguntas) e
   `pacotes/`. Não crie contas nem digite senhas por mim.
5. **Nenhum dado de empresa**, e nada vai para o Google Drive.
6. **O texto do TCC não muda nesta tarefa** (`texto/`). Se uma etapa contradisser o que o TCC 24 diz, avise.
7. Ao terminar cada etapa, registre no `docs/11` uma entrada "Andamento de \<data\>", com o que mudou e os resultados.

### Os princípios da interface (valem para todas as etapas)

- **Do geral para o específico.** Cada tela mostra primeiro o resumo; o detalhe aparece ao **passar o mouse** (um
  *tooltip*) ou ao **clicar** num card, gráfico ou linha, que leva à seção de detalhe. Nada de despejar tudo de uma vez.
- **Menos é mais.** Fica só a informação que ajuda a decidir. Um gráfico só fica na tela principal se facilitar o
  entendimento; senão, vai para o detalhe.
- **Produto final, não trabalho acadêmico.** Nenhuma referência ao texto ("como na Figura 1", "Quadro 7", "o
  experimento do TCC"), nenhum aviso de desenho ou de rascunho.
- **Uma ideia, um lugar.** "O caminho dos dados" e "a linhagem" são a mesma ideia: ficam numa tela só.
- **O ponto de leitura é guardado.** Em qualquer aba, ao sair e voltar (ou recarregar a página), o usuário volta para
  onde estava, sem rolar de novo; o endereço (URL) também identifica a aba e a seção, para servir de link.
- **Acessível:** botões e links de verdade, foco visível pelo teclado, contraste de pelo menos 4,5:1, e as cores que
  precisam ser distinguidas também diferem em claro e escuro e vêm com um ícone ou uma palavra (nunca só a cor).

### As etapas, da mais simples para a mais complexa

**Etapa 0: o inventário e o plano.** Faça `git pull` e rode o `verificar.py` para partir de "tudo ok". Liste cada parte
do painel, cada rota de `rotas.py` que ela usa e cada teste que a confere. Proponha o **mapa novo do menu** (abaixo, na
etapa 2) e a **ordem final das etapas**, dizendo o que cada uma muda na arquitetura e nas pastas. Pare para eu aprovar.

**Etapa 1: o cabeçalho e os textos que sobram** (só interface).
- Remover do cabeçalho o texto "painel do engenheiro de dados", o "ao vivo" e o "base avaliada de 11/10/2026".
- O cabeçalho mostra **só o essencial**, de forma enxuta: se **API, Modelo, Chat e Fila** estão no ar, cada um com um
  ponto de cor **e** um ícone ou uma palavra; o detalhe (desde quando, o modelo, quantos na fila, a espera estimada)
  aparece ao passar o mouse.
- Na visão geral, remover os subtítulos "O que perdeu qualidade…" e "Desenho para aprovação…".
- Remover "como na Figura 1" e qualquer outra referência ao texto do TCC.

**Etapa 2: o menu enxuto, com sub-abas, e a barra lateral recolhível.**
- **Remover a parte "O experimento do TCC"** (passo a passo, perguntas e resultado, conferências): o painel mostra a
  versão final do projeto. O experimento continua em `pesquisa/` e no `python plataforma/linhagem/explorar.py`. Os
  testes que conferem essas partes são atualizados de propósito, dizendo isso no commit; o `test_sistema.py` continua
  igual.
- **Juntar** o que é a mesma ideia: "fluxo de uma pergunta" e "linhagem dos arquivos" viram uma tela só de linhagem
  (da fonte à resposta); as abas que sobrarem viram **sub-abas** de um grupo. Uma proposta para eu aprovar na etapa 0:
  **Visão geral** · **Dados** (fontes e frescor, camadas e portões) · **Consultas** (a lista, uma consulta, a
  linhagem) · **Operação** (serviços, fila, configuração) · **Governança** (usuários e acesso, dados pessoais,
  auditoria) · **Ajuda**.
- A barra lateral tem um botão para **recolher**, ficando só os ícones (com o nome ao passar o mouse e no leitor de
  tela); a escolha fica guardada.
- O **símbolo da Lastrea** no canto leva à **página inicial** (etapa 5).

**Etapa 3: o ponto de leitura guardado e os links de cada seção.** Cada aba e sub-aba tem o seu endereço (por exemplo,
`/admin#consultas/42`); a posição da rolagem de cada aba fica guardada e volta ao reabrir, inclusive depois de
recarregar. Explique a escolha entre a URL, o `sessionStorage` e o `localStorage` e o que acontece numa janela anônima.

**Etapa 4: a visão geral como resumo da plataforma inteira.** Cards clicáveis, cada um levando ao detalhe:
quantidade de **fontes** e se alguma **mudou** no site; **usuários na fila** e a espera estimada; **perguntas
respondidas** (entregues com a fonte); **perguntas barradas**, por portão; se há **erro em alguma camada** (Landing,
Bronze, Silver, Gold, Serving), com a primeira a corrigir; **quantidade de consultas**; **tempo médio por consulta**.
Os avisos vêm na **ordem de correção** (da origem para a entrega, como o `plataforma/diagnostico/` já ordena). Os
gráficos só ficam se ajudarem; o resto, ao passar o mouse ou no detalhe.

**Etapa 5: a página inicial.** Antes do painel, uma página inicial da Lastrea, a "home" para onde o símbolo leva:
o que é a plataforma em uma frase, o estado geral (tudo certo ou o que pede atenção) e a entrada para cada área (o
painel, o chat e a configuração). É o primeiro degrau do caminho do geral para o específico.

**Etapa 6: Consultas e Frescor, limpos e em ordem lógica.**
- **Consultas:** a lista primeiro (com filtros simples: entregue, barrada, por portão, por período); ao abrir uma
  consulta, a ordem é a da história: a pergunta → o resultado → **o quê, quando e onde** → os portões, na ordem em que
  rodaram, com a sugestão de cada um → a linhagem, da fonte ao usuário → o trecho citado, com o valor destacado. O
  desenho da tela "Uma consulta" é a base, mais limpo.
- **Frescor:** o resumo por fonte (fresca, mudou, nunca capturada, há quanto tempo); o detalhe (o ETag, a resposta 304
  ou 200, o SHA-256, as unidades novas na quarentena) ao passar o mouse ou ao clicar; o botão de recapturar uma fonte.

**Etapa 7: a identidade visual.** Proponha, para eu escolher:
- um **símbolo** (em SVG, original, a partir da ideia de "lastro": uma âncora, um selo, camadas empilhadas) e o
  logotipo;
- **fontes próprias da marca**, de licença livre (OFL) e **servidas pelo próprio projeto**, sem depender de internet;
- uma **paleta** em *tokens* de CSS (variáveis), com o **modo escuro como padrão** e o modo claro;
- os estados (ok, atenção, erro, neutro) com cores que funcionam nos dois modos e para daltônicos.
Reorganize o CSS em arquivos por papel (*tokens*, base, componentes, telas) e o JavaScript em módulos por tela. Pode
usar HTML, CSS e JavaScript à vontade; sem *framework* pesado e sem nada carregado da internet em tempo de execução,
porque a Lastrea precisa funcionar sem rede.

**Etapa 8: as preferências de cada usuário.** Uma tela de preferências, guardadas **por usuário no servidor** (e não
só no navegador), com: o tema (escuro, claro, o do sistema); o tamanho do texto e a densidade; quais cards da visão
geral aparecem e em que ordem; o **idioma** (português do Brasil e inglês, com todos os textos num arquivo por idioma);
e o **modo para daltonismo** (uma paleta segura para protanopia, deuteranopia e tritanopia, com padrões e ícones, além
da cor).

**Etapa 9: o controle de acesso.** Papéis (por exemplo: administrador, engenheiro de dados, leitor) e, para cada um, as
áreas que pode ver e as ações que pode fazer. O administrador concede e retira acesso de outros usuários pelo painel;
cada mudança vai para a trilha de auditoria. Explique a diferença entre autenticação e autorização e onde cada uma fica
no código.

**Etapa 10: o console SQL.** Um espaço no painel para consultas SQL de **só leitura** sobre o lakehouse (DuckDB), para o
engenheiro de dados. Requisitos de segurança, todos com teste: só usuários com permissão; a conexão aberta em modo de
leitura, sem acesso a arquivos externos nem à rede (no DuckDB, `enable_external_access = false` e a configuração
travada); só `SELECT` e `WITH`; limite de tempo e de linhas; nenhuma tabela com dado pessoal (só os pseudônimos); cada
consulta registrada na auditoria. Mostre o resultado numa tabela e permita exportar em CSV.

**Etapa 11: a configuração e o controle dos serviços (a mudança de arquitetura).** Hoje cada serviço sobe num terminal.
A proposta é inverter: **o painel sobe primeiro** e, de lá, o engenheiro escolhe **quando e qual** serviço ligar ou
desligar (a API, o modelo no Ollama, o chat), além de escolher **o modelo** e **CPU ou GPU**. O mesmo controle existe
**pela linha de comando**, para quem preferir configurar à mão. Antes de implementar, faça um documento curto de
decisão (um ADR em `docs/adr/`) com as opções e a recomendação. Pontos que ele precisa responder:
- separar o painel da API (um processo pequeno, o "console", que supervisiona os outros) ou manter junto;
- como ligar e desligar os processos com segurança: uma lista fixa de ações permitidas (nunca um comando livre vindo
  do navegador), só para o administrador, só em `127.0.0.1`, e cada ação na auditoria;
- a saúde de cada serviço, os logs no painel e o que acontece se um cair (a degradação graciosa que já existe);
- **o modelo e o experimento:** o TCC mediu o qwen2.5:3b na CPU. Trocar de modelo ou usar a GPU é permitido, mas o
  painel deve mostrar com clareza quando a configuração é diferente da avaliada, e cada consulta registra o modelo, a
  quantização e o processador que a responderam (é linhagem);
- o que muda nos cinco passos de `operacao/` e no `COMO_EXECUTAR` de antes (`historico/raiz/COMO_EXECUTAR.md`).
Depois da aprovação, implemente com testes, um serviço por vez: primeiro a API, depois o modelo, depois o chat.

**Etapa 12: as pastas e os arquivos, de novo.** Com a arquitetura nova, reorganize as pastas e os arquivos (por
exemplo, `plataforma/painel/` virando `plataforma/console/`, com `estatico/` dividido em `css/`, `js/`, `fontes/`,
`icones/` e `idiomas/`). Use `git mv` para guardar a história, atualize cada referência e cada teste, mantenha o
`verificar.py` em "tudo ok" e atualize o `README.md`, o `operacao/LEIA-ME.md`, o `plataforma/LEIA-ME.md` e o
`docs/13_ONDE_ESTAMOS.md`. Nada é apagado: o que sai vai para `historico/`.

### Ao fim de cada etapa, me entregue

1. o que mudou, em poucas linhas, e a explicação linha a linha das partes novas;
2. as capturas de tela (modo escuro e claro, e a largura de celular quando a etapa mexer na interface);
3. o resultado do `verificar.py`;
4. o commit no `tcc18-plataforma` (e, ao fim de um lote aprovado, o *pull request* para o `main`);
5. a entrada no `docs/11`;
6. a próxima etapa e qualquer decisão que ela vai pedir de mim.

Comece pela etapa 0.

---

## Notas (fora do prompt)

- A ordem vai do que só muda a interface (etapas 1 a 6) para o que muda dados guardados (7 a 9), segurança (10) e a
  arquitetura (11 e 12). Assim, cada etapa entrega algo visível e testável antes que a seguinte mexa no que está por
  baixo.
- **Dois cuidados** que este prompt já pede à outra conversa: (1) tirar "O experimento do TCC" do painel não apaga o
  experimento; ele continua no repositório e na linha de comando, e a defesa pode precisar dele; (2) o console SQL e o
  controle dos serviços são as duas partes com risco de segurança: as duas só para o administrador, sem comando livre,
  e com teste.
- O desenho de referência é o "Painel da Lastrea: proposta de redesenho" (Claude Design), com as três telas de 07/11.
