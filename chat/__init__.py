"""O chat do usuário comum: o Open WebUI, configurado para conversar só com a API da Lastrea.

  open_webui.py        o ambiente do chat (Python 3.12, pelo uv), a configuração e a linha que o sobe na porta 3000
                       (quem sobe é o painel: Operação › Serviços, lastrea/operations/services.py)
  .env.example         o modelo da configuração do chat (o .env de verdade, com a chave, fica fora do Git)
  docker-compose.yml   o outro jeito de subir o chat, com o Docker Desktop
  telas/               as telas da demonstração
  README.md           contas, login com Google ou Microsoft, "esqueci a senha" e o roteiro da defesa"""
