"""Para onde vai o tempo de uma pergunta no experimento (a seção 3.3 do texto: "143 s em média, 57% deles na leitura do
contexto"), medido nas chamadas gravadas, e não estimado (22/11, pedido do Daniel: os exemplos e as contas reais).

Cada pergunta do experimento teve 7 chamadas ao modelo: a do modelo sozinho (sem a base), a resposta com a base e as
5 amostras da consistência. De cada chamada, o experimento gravou (lastrea/frozen_experiment/dados/bronze/respostas.jsonl,
que aqui só é lido):

  segundos               o tempo no relógio do Python, do pedido à resposta;
  prompt_eval_duration   o tempo que o Ollama levou lendo o pedido (a instrução, a pergunta e os trechos): a leitura;
  eval_duration          o tempo escrevendo a resposta, palavra a palavra: a geração;
  total_duration         o tempo inteiro dentro do Ollama (os três medidos em nanossegundos).

Por pergunta, somam-se as 7 chamadas; depois, a média nas perguntas:

  T = leitura + geração + outros,      outros = T − leitura − geração
  fração da leitura = leitura ÷ T
  conexão = T − tempo dentro do Ollama  (o Python esperando a resposta chegar pela rede local)

Nas 106 perguntas: 142,6 = 81,1 + 35,0 + 26,5 s; a leitura é 81,1 ÷ 142,6 = 57%; e dos 26,5 s de "outros", 25,9 são a
conexão (no Windows, o "localhost" tentava primeiro o IPv6, que o Ollama não escuta). Uma pergunta extra do registro
(uma consulta de antes, com 6 chamadas) fica de fora: só entram as perguntas com as 7."""

import json
from collections import defaultdict
from pathlib import Path

NS = 1e9  # o Ollama mede em nanossegundos
CHAMADAS = 7


def do_experimento(arquivo: Path) -> dict:
    """As médias por pergunta (em s) e um exemplo: a pergunta com o tempo mais perto da média, chamada por chamada."""
    por_pergunta = defaultdict(list)
    with open(arquivo, encoding="utf-8") as f:
        for linha in f:
            c = json.loads(linha)
            por_pergunta[c["pergunta_id"]].append(c)
    completas = {k: v for k, v in por_pergunta.items() if len(v) == CHAMADAS}
    n = len(completas)
    soma = lambda v, campo, escala=1: sum(c[campo] for c in v) / escala  # noqa: E731
    total = {k: soma(v, "segundos") for k, v in completas.items()}
    leitura = sum(soma(v, "prompt_eval_duration", NS) for v in completas.values()) / n
    geracao = sum(soma(v, "eval_duration", NS) for v in completas.values()) / n
    ollama = sum(soma(v, "total_duration", NS) for v in completas.values()) / n
    media = sum(total.values()) / n
    perto = min(completas, key=lambda k: (abs(total[k] - media), k))
    ordem = {"sem_base": 0, "rag": 1}
    exemplo = [
        {
            "chamada": "o modelo sozinho"
            if c["execucao"] == "sem_base"
            else "a resposta"
            if c["amostra"] < 0
            else f"amostra {c['amostra'] + 1}",
            "temperatura": c["temperatura"],
            "semente": c["semente"],
            "tokens_lidos": c["prompt_eval_count"],
            "tokens_gerados": c["eval_count"],
            "leitura_s": round(c["prompt_eval_duration"] / NS, 2),
            "geracao_s": round(c["eval_duration"] / NS, 2),
            "carga_s": round(c["load_duration"] / NS, 2),
            "segundos": c["segundos"],
        }
        for c in sorted(completas[perto], key=lambda c: (ordem[c["execucao"]], c["amostra"]))
    ]
    return {
        "perguntas": n,
        "chamadas_por_pergunta": CHAMADAS,
        "media_s": media,
        "leitura_s": leitura,
        "geracao_s": geracao,
        "outros_s": media - leitura - geracao,
        "fracao_leitura": leitura / media,
        "ollama_s": ollama,
        "conexao_s": media - ollama,
        "exemplo": {"pergunta_id": perto, "total_s": round(total[perto], 2), "chamadas": exemplo},
    }
