# 38c. O plano da E3: as Rodadas (Operação › Rodadas)

**Objetivo.** Uma etapa de estudo começa por um botão no painel e termina sozinha, com 100% das chamadas gravadas,
mesmo que a janela do `python -m lastrea` feche, o Ollama caia no meio ou o notebook queira suspender.

**Arquitetura.** Um supervisor por rodada (`python -m lastrea.operations.rounds rodar <n>`), aberto separado da API
(`services.separado()`: sem janela, fora do grupo do Ctrl+C). Ele segura o notebook acordado, garante o Ollama (liga um
`ollama serve` próprio, separado, se ninguém responde) e os modelos (baixa o que falta), roda a etapa e, se a saída
disser que alguma chamada ficou para depois ("fica para a próxima execução", a marca do diário do estudo 3), roda de
novo, até 3 passadas. O estado fica numa tabela SQLite (`data/rodadas.sqlite`); a API só lê e começa/cancela.

**Arquivos:** `src/lastrea/operations/rounds.py`, as rotas em `admin_panel/routes.py`, a sub-aba em `panel.html`,
`panel.js`, `panel.css`; `tests/test_rounds.py` (o executor, com dublês do Ollama e da etapa) e a sub-aba no
`test_panel_browser.py`.

## As decisões

- **Lista fechada** (`CATALOGO`): o painel escolhe uma etapa pelo nome; nenhum comando vem da tela.
  | etapa | comando | modelos | progresso |
  |---|---|---|---|
  | `estudo1_segundo` | `estudo3.py segundo --estudo1` | o do papel "conferir" | diário ÷ 78 (o estrato A) |
  | `estudo3_gerar` | `estudo3.py gerar` | o do papel "gerar" | chamadas no diário |
  | `estudo3_parafrases` | `estudo3.py parafrases` | bge-m3 | — |
  | `estudo3_segundo` | `estudo3.py segundo` | o do papel "conferir" | diário ÷ estrato A das perguntas |
  | `estudo3_responder` | `avaliar3.py responder` | qwen2.5:3b e bge-m3 | respostas ÷ perguntas seladas |
  | `estudo3_avaliar` | `avaliar3.py avaliar` | — | — |
  | `recaptura` | `-m lastrea.layers.recapture.recapture` | — | — |
  | `selic` | `-m lastrea.domain.brokerage.selic.selic atualizar` | — | — |
  A conferência humana (`conferir`) e o selo ficam no terminal: são o Daniel decidindo.
- **Uma rodada por vez:** o Ollama na CPU atende uma geração por vez.
- **O fim:** código 0 e nenhuma marca de chamada adiada → `terminada`; marca de chamada adiada → nova passada (até 3,
  depois `incompleta`); código diferente de 0 sem a marca → `falhou` (um pré-requisito faltando: repetir não ajuda).
- **Acordado:** no Windows, `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)` enquanto o supervisor vive.
- **Cancelar:** encerra o supervisor e o que ele abriu (`services.encerrar`), estado `cancelada`.

## Os testes (tests/test_rounds.py)

1. O catálogo: cada comando aponta para um arquivo ou módulo que existe; nenhuma etapa tem texto livre.
2. Com uma etapa de mentira que adia 2 chamadas na 1ª passada: `terminada`, 2 passadas, 100%.
3. Uma etapa que sai com erro sem a marca: `falhou` depois de 1 passada.
4. O Ollama de mentira desligado: o supervisor o liga, espera responder, baixa o modelo que falta (o `/api/pull`).
5. `iniciar` abre o supervisor separado e recusa uma segunda rodada; `cancelar` encerra.
6. As rotas: a lista com o progresso, começar (com a auditoria), 404 para uma etapa fora da lista, 409 com uma rodando.
