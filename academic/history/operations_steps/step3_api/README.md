# Passo 3: a API

```powershell
python lastrea\operations\step3_api\start_api.py                 # ao vivo: o modelo de verdade (o passo 2 antes)
python lastrea\operations\step3_api\start_api.py --reproducao    # sem o Ollama: as respostas gravadas pelo experimento
```

A API é o coração da Lastrea em uso. Ela recebe a pergunta, busca na base, chama o modelo, aplica os controles e
devolve a resposta com a fonte, ou "Não encontrei". Fica em `http://127.0.0.1:8000`, e só este computador a
alcança. O painel do administrador mora nela, em `/admin`.

**Este terminal fica aberto** enquanto a API estiver no ar. Para fechar: Ctrl+C.

O passo:

1. Confere a chave (passo 1), a porta 8000 livre e, ao vivo, o Ollama com os dois modelos (passo 2). Se faltar
   algo, diz qual passo resolve.
2. Cria o link de uso único do painel, que o passo 5 abre: entra sem senha, uma vez, por 10 minutos.
3. Sobe a API (`python -m lastrea.api`) e avisa com "API no ar" quando o índice terminou de carregar. Leva alguns
   segundos.

Tudo o que a API escreve vai para a tela e para `lastrea\data\api.log`.

**Modo reprodução.** As 106 perguntas do gabarito passam pelo mesmo caminho de resposta, com as respostas que o
modelo deu no experimento. Por isso saem na hora. É o plano B da demonstração se o Ollama falhar ou o tempo for
curto: ao vivo, na CPU, cada pergunta leva cerca de 2 minutos. Uma pergunta fora do gabarito não tem resposta
gravada.

**Próximo:** o passo 4 (`lastrea\operations\step4_chat`), num terminal novo. Sem o chat, vá ao passo 5.
