"""Plataforma de demonstração do TCC: a base de conhecimento com controle de alucinação, servida ao usuário comum
(chat no Open WebUI) por uma API. Usa o código congelado do experimento (codigo-base) sem alterá-lo.

Cada pasta é um módulo com um papel só (o mapa está no README.md desta pasta):
  nucleo/        o acesso ao código congelado e os contratos dos módulos trocáveis
  fontes/        as fontes da base (o que foi ingerido)
  algoritmos/    as buscas, os controles (cada um num arquivo, com um registro por tipo) e o tipo pedido
  modelos/       o LLM e o modelo de embeddings (Ollama), e o modo reprodução (as respostas gravadas)
  pipelines/     o caminho de uma consulta: busca, contexto, chamadas, controles e decisão
  banco/         onde as camadas são lidas e onde as consultas ficam registradas
  autenticacao/  a chave que protege a API
  servico/       a API (FastAPI), no padrão OpenAI que o Open WebUI entende
  interface_usuario/  o Open WebUI: chat, login com senha e com Google ou Microsoft
  testes/        a prova de que a plataforma decide igual ao experimento, e os testes da API
"""
