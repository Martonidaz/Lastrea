"""A Lastrea em uso: a base de conhecimento do TCC servida a quem vai consultá-la.

O usuário comum pergunta no chat (o Open WebUI, em chat/); o chat chama a API (api/); a API passa a pergunta
pelo caminho de resposta (resposta/), que usa a busca (busca/), o modelo (modelos/) e os controles
(controles/), e grava cada consulta no registro (registry.py). O administrador acompanha tudo no painel
(painel/). Nada aqui reimplementa o experimento: frozen.py importa as funções congeladas de
lastrea/frozen_experiment/base.py, e o lastrea/tests/test_system.py prova, pergunta por pergunta, que o sistema decide igual a ele.

Um comando sobe tudo (API, chat e painel): python -m plataforma.iniciar   (o passo a passo: README.md, seção 4, e lastrea/operations/README.md)

  iniciar.py       sobe a API, o chat e o painel juntos, e abre o navegador
  configuration.py  os padrões (os do experimento), o .env e as quatro variantes do chat
  frozen.py     a ponte para o código congelado (lastrea/frozen_experiment/base.py), sem copiar nada
  contracts.py     o que uma busca e um controle precisam ter para entrar no sistema
  camadas.py       a leitura das camadas do medalhão (bronze, silver, gold) e o catálogo das fontes
  registry.py      o registro das consultas e a trilha de auditoria (SQLite em lastrea/data/, fora do Git)
  governanca.py    a ficha das fontes, as verificações de dados por camada, a retenção e a LGPD
  observabilidade.py  o log estruturado, o tempo por etapa, as métricas (Prometheus) e os alertas
  feedback.py       as avaliações 👍 e 👎 do chat, ligadas à consulta
  data_policy.json  as regras de dados, como dado (o dono e o prazo das fontes, a retenção, os alertas)
  api/             a API no padrão da OpenAI, que o chat entende, e o texto que o usuário lê
  resposta/        o caminho de uma pergunta: busca, contexto, modelo, controles e decisão
  busca/           as buscas, uma por arquivo: híbrida (a do TCC), BM25 e densa
  controles/       os controles, um por arquivo: validação (C2), consistência (C1) e papel do valor (C3)
  modelos/         o LLM e os embeddings pelo Ollama, e o modo reprodução (as respostas gravadas)
  acesso/          a chave que protege a API e a redefinição de senha das contas do chat
  painel/          o painel do administrador: o sistema agora, a linhagem e o experimento
  chat/            o Open WebUI: como subir, contas, login com Google ou Microsoft
"""
