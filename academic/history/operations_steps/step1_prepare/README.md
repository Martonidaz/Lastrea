# Passo 1: preparar

```powershell
python lastrea\operations\step1_prepare\prepare.py
```

Confere se as bibliotecas que a API e o chat usam estão instaladas e, **na primeira vez**, cria a chave que protege
a API. Termina na hora, e pode ser rodado quantas vezes quiser: o que já existe, ele só confere.

**A chave, em duas metades** (o porquê está em `lastrea\governance\access\api_key.py`):

| Arquivo | O que guarda | Quem usa |
|---|---|---|
| `lastrea\.env` | o **hash** da chave (SHA-256) | a API, para conferir quem pede |
| `lastrea\chat\.env` | a **chave** | o chat, que a manda em cada pergunta |

Os dois ficam fora do Git e não devem ser compartilhados. Para trocar a chave (se vazar): `python -m lastrea.governance.access`;
depois, feche e abra de novo a API e o chat.

**Próximo:** o passo 2 (`lastrea\operations\step2_ollama`). Sem o Ollama, vá direto ao passo 3 com `--reproducao`.
