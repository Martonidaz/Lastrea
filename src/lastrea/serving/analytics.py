"""O analítico de uma consulta: os números que o Fluxo 3D mostra e que o registro não guarda (academic/docs/31, seção 7;
etapa 3 do academic/docs/33, 18/11/2026).

  - as probabilidades de cada palavra da resposta e das amostras (até 20 alternativas por posição): a própria chamada
    ao vivo pede `logprobs` ao Ollama (`montar_chamada`), e o `Gravador` as guarda. A decisão não muda: ela só lê o
    texto (`message.content`), e o resto da resposta passa sem mudança;
  - depois da consulta (`analisar`): o BM25 termo a termo, a busca densa, a RRF e o cosseno da pergunta com cada unidade
    publicada da Gold. Os campos são os mesmos do `lineage.json` (lastrea/lineage/export_lineage.py, linhas 362
    a 372), para a página ler o ato 1 (o experimento) e o ato 2 (ao vivo) do mesmo jeito.

O arquivo é `lastrea/data/analytics.jsonl`, ao lado do registro (fora do Git): uma linha inteira por consulta, com o
número dela no registro, **sem a pergunta e sem o e-mail**. Os termos da pergunta ficam (o passo do BM25 precisa deles),
e por isso apagar as consultas de uma pessoa, ou aplicar a retenção, apaga também as linhas delas (`apagar`, chamado
pelo `linhagem/registro.py`)."""

import json
import time
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np

from lastrea.frozen import base

NOME = "analytics.jsonl"
N_BUSCA = 20  # o `n` do `Indice.buscar` congelado
K_RRF = 60  # o `k` do `base.rrf` congelado
NS = 1e9  # o Ollama mede os tempos em nanossegundos


def ARQUIVO(cfg) -> Path:  # noqa: N802 (o nome do plano: o caminho do arquivo, ao lado do registro)
    return Path(cfg.banco).parent / NOME


def montar_chamada(cfg, top: int = 20):
    """O `base.montar_chamada` do experimento (lastrea/frozen_experiment/base.py, linha 686), com o mesmo corpo, mais
    `logprobs` e `top_logprobs` no nível de cima do pedido: o Ollama devolve, para cada palavra gerada, a
    probabilidade dela e a das `top` mais prováveis naquela posição (em logaritmo natural)."""

    def chamar(sistema: str, usuario: str, temperatura: float, semente: int) -> dict:
        corpo = {
            "model": cfg.modelo,
            "stream": False,
            "format": base.ESQUEMA,
            "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
            "options": {
                "temperature": temperatura,
                "seed": semente,
                "num_ctx": 4096,
                "num_predict": 128,
                **(base.SO_CPU if cfg.so_cpu else {}),
            },
            "logprobs": True,
            "top_logprobs": top,
        }
        req = urllib.request.Request(
            f"{cfg.ollama}/api/chat",
            data=json.dumps(corpo).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=1800) as r:
            return json.loads(r.read())

    return chamar


def _tokens(resposta: dict) -> list[dict] | None:
    """As probabilidades no formato do Ollama ([{token, logprob, top_logprobs: [{token, logprob}]}]) -> a lista do
    analítico, ou None se a resposta não as trouxe (um Ollama antigo, ou um pedido sem `logprobs`)."""
    lista = resposta.get("logprobs")
    if not isinstance(lista, list) or not lista:
        return None
    return [
        {
            "token": x.get("token"),
            "logprob": x.get("logprob"),
            "alternativas": [
                {"token": a.get("token"), "logprob": a.get("logprob")} for a in x.get("top_logprobs") or []
            ],
        }
        for x in lista
        if isinstance(x, dict)
    ]


def _segundos(resposta: dict, campo: str) -> float | None:
    valor = resposta.get(campo)
    return round(valor / NS, 3) if isinstance(valor, (int, float)) else None


def medir_ollama() -> dict | None:
    """O tempo de CPU somado (usuário + sistema, em s) e a memória (RSS, em MB) dos processos do Ollama agora, e os
    núcleos da máquina (22/11, pedido do Daniel: o consumo de cada chamada no Analytics). O Ollama roda o modelo num
    processo filho, e o nome dele muda de uma versão para outra ("ollama runner", "ollama_llama_server" e, no Ollama
    0.40.6 do Windows, "llama-server.exe"; 29/11). Por isso entram os processos cujo nome começa com "ollama" e todos
    os filhos deles, sem olhar o nome do filho, e cada processo uma vez só (a bandeja é mãe do servidor, que também
    é achado pelo nome). Sem o psutil, ou sem nenhum processo do Ollama (o modo demonstração), None."""
    try:
        import psutil
    except ImportError:
        return None
    familia = {}  # pid -> processo: o mesmo processo achado duas vezes conta uma vez
    for raiz in psutil.process_iter(["name"]):
        if not (raiz.info.get("name") or "").lower().startswith("ollama"):
            continue
        try:
            filhos = raiz.children(recursive=True)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            filhos = []
        for p in (raiz, *filhos):
            familia.setdefault(p.pid, p)
    cpu, memoria, achou = 0.0, 0, False
    for p in familia.values():
        try:
            t = p.cpu_times()
            cpu += t.user + t.system
            memoria += p.memory_info().rss
            achou = True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return {"cpu_s": cpu, "memoria_mb": memoria / 2**20, "nucleos": psutil.cpu_count() or 1} if achou else None


class Gravador:
    """Envolve o `chamar` de uma consulta e guarda, de cada chamada, o que o analítico mostra. Devolve a resposta do
    modelo sem mudança: quem decide é o caminho de resposta, que só lê o texto.

    22/11: também o consumo de cada chamada. Antes e depois dela, `medir` lê a CPU e a memória do Ollama:
      segundos   o tempo da chamada, no relógio (do pedido à resposta);
      cpu_s      o tempo de CPU que o Ollama gastou nela (depois − antes, somando os núcleos);
      cpu_pct    a fração da máquina inteira que isso ocupou: cpu_s ÷ segundos ÷ núcleos × 100. Exemplo: 2 s de CPU numa
                 chamada de 1 s, numa máquina de 4 núcleos, são 2 ÷ 1 ÷ 4 = 50% da máquina;
      memoria_mb a memória do Ollama no fim da chamada (o modelo carregado mais o contexto)."""

    def __init__(self, chamar, medir=medir_ollama, relogio=time.perf_counter):
        self.chamar_modelo, self.chamadas, self.medir, self.relogio = chamar, [], medir, relogio

    def __call__(self, sistema: str, usuario: str, temperatura: float, semente: int) -> dict:
        antes, t0 = self.medir(), self.relogio()
        resposta = self.chamar_modelo(sistema, usuario, temperatura, semente)
        segundos, depois = self.relogio() - t0, self.medir()
        cpu_s = cpu_pct = memoria = None
        if antes and depois:
            cpu_s = round(depois["cpu_s"] - antes["cpu_s"], 3)
            cpu_pct = round(cpu_s / segundos / depois["nucleos"] * 100, 1) if segundos > 0 else None
            memoria = round(depois["memoria_mb"], 1)
        self.chamadas.append(
            {
                "instrucao": "sem_base" if sistema == base.PROMPT_SEM_BASE else "rag",
                "temperatura": temperatura,
                "semente": semente,
                "conteudo": resposta.get("message", {}).get("content", ""),
                "tokens": _tokens(resposta),
                "tokens_lidos": resposta.get("prompt_eval_count"),
                "tokens_gerados": resposta.get("eval_count"),
                "leitura_s": _segundos(resposta, "prompt_eval_duration"),
                "geracao_s": _segundos(resposta, "eval_duration"),
                "segundos": round(segundos, 3),
                "cpu_s": cpu_s,
                "cpu_pct": cpu_pct,
                "memoria_mb": memoria,
            }
        )
        return resposta


def analisar(pergunta: str, indice, chamadas: list[dict], embedder=None, busca: bool = True) -> dict:
    """O BM25, a densa, a RRF e o cosseno de uma pergunta, com os campos do `lineage.json`. Com o `embedder` (o modo
    execução), a densa e o cosseno saem do vetor da pergunta contra os vetores da Gold, como no `Indice.densa`; sem
    ele (o modo demonstração), a densa vem do índice (a gravação) e o cosseno fica None. `busca=False`: o modelo
    sozinho, que não busca nada."""
    avisos = []
    if any(c.get("tokens") is None for c in chamadas):
        avisos.append("o Ollama não devolveu as probabilidades das palavras de alguma chamada")
    if not busca:
        avisos.append("o modelo sozinho não busca: não há BM25, densa, RRF nem cosseno")
        return {
            "termos": None,
            "bm25": None,
            "densa": None,
            "hibrida": None,
            "cosseno": None,
            "chamadas": chamadas,
            "aviso": "; ".join(avisos),
        }
    from lastrea.lineage.export_lineage import notas_bm25  # aqui dentro: a linhagem é pesada de importar

    termos, notas, parcelas = notas_bm25(base, indice, pergunta)
    df = Counter(t for c in indice.docs for t in c)
    l_bm25 = indice.bm25(pergunta, N_BUSCA)
    bm25 = [
        {
            "id": i,
            "pos": p,
            "nota": round(notas[indice.pos[i]], 3),
            "parcelas": {t: round(v, 3) for t, v in parcelas[indice.pos[i]].items()},
            "f": {t: indice.docs[indice.pos[i]][t] for t in parcelas[indice.pos[i]]},
            "termos_na_unidade": int(indice.tam[indice.pos[i]]),
        }
        for p, i in enumerate(l_bm25, 1)
    ]
    cosseno = None
    if embedder is not None:
        sims = indice.e @ np.asarray(embedder([pergunta])[0])
        ordem = np.argsort(-sims, kind="stable")  # o mesmo desempate do Indice.densa
        cosseno = [{"id": indice.unidades[i]["id"], "cos": round(float(sims[i]), 6)} for i in ordem]
        densa = [x["id"] for x in cosseno[:N_BUSCA]]
    else:
        densa = indice.densa(pergunta, N_BUSCA)
        avisos.append("o cosseno não foi calculado: a API está no modo demonstração, sem o modelo de embeddings")
    p_bm25 = {i: p for p, i in enumerate(l_bm25, 1)}
    p_densa = {i: p for p, i in enumerate(densa, 1)}
    hibrida = []
    for pos, i in enumerate(base.rrf([l_bm25, densa], K_RRF)[:N_BUSCA], 1):
        pb, pd = p_bm25.get(i), p_densa.get(i)
        parc_b = 1 / (K_RRF + pb) if pb else 0.0
        parc_d = 1 / (K_RRF + pd) if pd else 0.0
        hibrida.append(
            {
                "id": i,
                "pos": pos,
                "pos_bm25": pb,
                "pos_densa": pd,
                "parcela_bm25": round(parc_b, 6),
                "parcela_densa": round(parc_d, 6),
                "rrf": round(parc_b + parc_d, 6),
            }
        )
    return {
        "termos": [
            {"termo": t, "idf": round(indice.idf[t], 4) if t in indice.idf else None, "df": df.get(t, 0)}
            for t in termos
        ],
        "bm25": bm25,
        "densa": densa,
        "hibrida": hibrida,
        "cosseno": cosseno,
        "chamadas": chamadas,
        "aviso": "; ".join(avisos) or None,
    }


def gravar(arquivo: Path, consulta: int, calculado_em: str, dados: dict) -> None:
    """Acrescenta a linha de uma consulta. O texto inteiro é montado antes de abrir o arquivo: uma falha no meio não
    deixa uma linha pela metade."""
    linha = json.dumps({"consulta": consulta, "calculado_em": calculado_em, **dados}, ensure_ascii=False) + "\n"
    Path(arquivo).parent.mkdir(parents=True, exist_ok=True)
    with open(arquivo, "a", encoding="utf-8") as f:
        f.write(linha)


def _linhas(arquivo: Path) -> list[dict]:
    if not Path(arquivo).exists():
        return []
    saida = []
    for texto in Path(arquivo).read_text(encoding="utf-8").splitlines():
        try:
            saida.append(json.loads(texto))
        except ValueError:  # uma linha estragada não derruba a leitura
            continue
    return saida


def ler(arquivo: Path, consulta: int) -> dict | None:
    """A linha mais nova de uma consulta, ou None."""
    return next((x for x in reversed(_linhas(arquivo)) if x.get("consulta") == consulta), None)


def apagar(arquivo: Path, consultas: set[int]) -> int:
    """Reescreve o arquivo sem as linhas das `consultas` (LGPD e retenção). Devolve quantas linhas saíram."""
    linhas = _linhas(arquivo)
    ficam = [x for x in linhas if x.get("consulta") not in consultas]
    if len(ficam) != len(linhas):
        Path(arquivo).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in ficam), encoding="utf-8")
    return len(linhas) - len(ficam)
