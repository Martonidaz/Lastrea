# Passo 5: abrir o navegador

```powershell
python operacao\5_abrir\abrir_navegador.py
```

Abre duas abas e termina:

| Aba | Endereço | Para quem |
|---|---|---|
| o chat | `http://127.0.0.1:3000` | o usuário comum: pergunta e recebe a resposta com a fonte |
| o painel | `http://127.0.0.1:8000/admin` | o administrador: o sistema agora, o fluxo de cada pergunta, a base e o experimento |

Precisa da API no ar (passo 3). Sem o chat (passo 4), abre só o painel.

**Na primeira vez depois do passo 3**, o painel abre já dentro, pelo link de uso único (vale uma vez, por 10
minutos). Nas outras, ele pede a conta de administrador do chat. Esqueceu a senha? `python -m plataforma.governanca.acesso.senha`
(`COMO_EXECUTAR.md`, seção 5).

Pode rodar este passo de novo quando quiser, por exemplo se fechou o navegador.
