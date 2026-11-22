"""O acesso: a chave que protege a API e a senha das contas do chat.

  api_key.py   a chave da API: aleatória, guardada só como hash SHA-256, conferida em tempo constante
  __main__.py    python -m lastrea.governance.access        gera a chave e a grava nos dois .env (o da API e o do chat)
  password.py       python -m lastrea.governance.access.password  "esqueci a senha": redefine a senha de uma conta do chat

O login das pessoas (senha, Google, Microsoft) é do Open WebUI (lastrea/chat/): ele guarda as senhas com
bcrypt e faz o OAuth. A API da base não vê senha nenhuma; só aceita pedidos que tragam a chave da API, que só
o Open WebUI e o administrador têm. O painel do administrador aceita a conta de administrador do chat (a senha
é conferida no banco do chat, com o mesmo bcrypt) ou a chave da API."""
