# ferramentas/estudo2: o que cerca a rodada do estudo 2

O estudo 2 mora em `experimento2/` (o protocolo, o gerador e o avaliador congelado). Aqui fica o que **não pode** morar
lá, porque `experimento2/congelamento.json` e `avaliar2.py` não mudam:

| Arquivo | O que é | Quando |
|---|---|---|
| `preparar_rodada.py` | a conferência antes da rodada única (configuração efetiva, digests dos modelos iguais aos do estudo 1, nada na memória do Ollama, porta 8000 livre, nada sem commit nos arquivos da rodada) e o registro do ambiente em `experimento2/ambiente_rodada.json` (versão do Ollama, digests, Python, NumPy, commit e o SHA-256 dos 21 arquivos do fecho) | **logo antes** de `python experimento2\avaliar2.py responder` |
| `scripts/_rodar_estudo2*.ps1` | os scripts PowerShell que rodaram a geração no notebook, de 24 a 26/10 (partes 1 a 5), guardados como registro do que foi executado (docs/21, E5) | só leitura; não rode de novo (o `gerar` regravaria as candidatas) |

Testes: `testes/test_preparar_rodada.py` (com um Ollama falso) e `testes/test_fecho_estudo2.py` (o fecho da rodada e o
`testes/congelamento_fecho_estudo2.json`), os dois no nível 4 do `verificar.py`.
