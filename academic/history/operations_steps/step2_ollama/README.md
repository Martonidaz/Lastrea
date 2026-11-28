# Passo 2: o Ollama e os dois modelos

```powershell
python lastrea\operations\step2_ollama\check_ollama.py            # confere, abre se preciso, oferece baixar o que falta
python lastrea\operations\step2_ollama\check_ollama.py --parar    # fecha o Ollama que este passo abriu
```

O Ollama é o programa que roda os modelos neste computador, só na CPU. A Lastrea usa dois:

| Modelo | Para quê | Tamanho |
|---|---|---|
| `qwen2.5:3b` | responde à pergunta, lendo os trechos da base | ~2 GB |
| `bge-m3` | transforma a pergunta em vetor, para a busca densa | ~1 GB |

Os outros dois modelos do TCC, `llama3.1:8b` (o gerador das perguntas do estudo 2) e `gemma2:9b` (o 2º conferente
delas), não respondem na Lastrea. O passo só **mostra** se estão baixados, sem exigir (`academic/history/raiz/COMO_EXECUTAR.md`, seção 3).

O passo:

1. Pergunta ao Ollama, em `http://127.0.0.1:11434`, se ele está de pé.
   - Se ele já está aberto como aplicativo (o ícone perto do relógio), não há nada a fazer. **Abrir o Ollama à mão
     antes dá no mesmo.**
   - Se não está, abre o `ollama serve` em segundo plano, **sem janela**, e o registro vai para
     `lastrea\data\ollama.log`. Ao subir, ele testa as placas de vídeo, o que leva até 2 min no seu notebook;
     o passo espera até 3 min.

Por que `127.0.0.1` e não `localhost`: no Windows, o `localhost` tenta primeiro o IPv6, que o Ollama não escuta, e
só desiste depois de ~2 s, em cada conexão. Era o que fazia a API ficar "ainda subindo" (29/10).
2. Confere os dois modelos. Se faltar um, **pergunta antes** de baixá-lo (`ollama pull`, uma vez só).

Termina na hora, e o Ollama continua aberto depois dele.

Não é preciso no modo reprodução (`start_api.py --reproducao`), em que as respostas vêm gravadas do experimento.

**Próximo:** o passo 3 (`lastrea\operations\step3_api`), num terminal novo.
