# Passo 2: o Ollama e os dois modelos

```powershell
python executar\2_ollama\conferir_ollama.py            # confere, abre se preciso, oferece baixar o que falta
python executar\2_ollama\conferir_ollama.py --parar    # fecha o Ollama que este passo abriu
```

O Ollama é o programa que roda os modelos neste computador, só na CPU. A Lastrea usa dois:

| Modelo | Para quê | Tamanho |
|---|---|---|
| `qwen2.5:3b` | responde à pergunta, lendo os trechos da base | ~2 GB |
| `bge-m3` | transforma a pergunta em vetor, para a busca densa | ~1 GB |

O passo:

1. Pergunta ao Ollama, em `http://localhost:11434`, se ele está de pé.
   - Se ele já está aberto como aplicativo (o ícone perto do relógio), não há nada a fazer.
   - Se não está, abre o `ollama serve` em segundo plano, e o registro vai para `sistema\dados\ollama.log`.
2. Confere os dois modelos. Se faltar um, **pergunta antes** de baixá-lo (`ollama pull`, uma vez só).

Termina na hora, e o Ollama continua aberto depois dele.

Não é preciso no modo reprodução (`subir_api.py --reproducao`), em que as respostas vêm gravadas do experimento.

**Próximo:** o passo 3 (`executar\3_api`), num terminal novo.
