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

## 3. O mapa novo do menu (aprovado)

| Grupo (barra lateral) | Sub-abas | De onde vem |
|---|---|---|
| Visão geral | nenhuma | `visao`, reescrita na etapa 4 |
| Dados | Fontes e frescor · Camadas e portões | `fontes`; a ficha e as verificações da governança; o frescor (sem tela hoje) |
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

## 4. A ordem das etapas (aprovada)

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
