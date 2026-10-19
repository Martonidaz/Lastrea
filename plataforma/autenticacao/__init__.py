"""A proteção da API (chave_api.py) e o comando que gera a chave (`python -m plataforma.autenticacao`).

O login das pessoas (senha, Google, Microsoft) é do Open WebUI (interface_usuario/): ele guarda as senhas com
bcrypt e faz o OAuth. A API da base não vê senha nenhuma; só aceita pedidos que tragam a chave da API, que só
o Open WebUI tem."""
