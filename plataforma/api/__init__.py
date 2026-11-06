"""A API da base, no padrão da OpenAI, que o chat (Open WebUI) entende como um provedor de modelos.

  app.py        as rotas: /saude, /v1/models, /v1/chat/completions, /perguntar, /fontes (e o painel, de painel/)
  formato.py    o texto que o usuário lê: o valor, a fonte e a frase do trecho, ou "Não encontrei" e o motivo
  __main__.py   python -m plataforma.api   (ou --reproducao): sobe a API; quem o chama é o passo 3 (operacao\\3_api)"""
