"""A conversa livre (21/11/2026, pedido do Daniel): qualquer pergunta ao qwen2.5:3b, passando pela Lastrea inteira.

Para a banca ver que há um LLM de verdade no computador, e não um robô de respostas prontas para as 106 perguntas do
TCC. A conversa livre NÃO é do experimento: é uma variante a mais no chat (configuration.py, `livre=True`), e as 6
variantes do TCC não mudam (nem usam a internet). O caminho, em três etapas, decididas pelo histórico da conversa
(o Open WebUI manda a conversa inteira a cada mensagem; o servidor não guarda estado):

  1. base      toda mensagem nova: a busca híbrida da Lastrea, o contexto e o modelo, que responde em texto livre
               só com os trechos e cita o trecho (T1, T2...). Se a base não tem a resposta (o modelo diz NAO_CONSTA,
               ou cita um trecho que não existe), o modelo não inventa: o chat diz o que buscou e pergunta
               "Quer que eu procure na internet?" (MARCA).
  2. internet  "sim" logo depois dessa pergunta: com a internet ligada no painel, a busca no DuckDuckGo
               (serving/web_search.py) da pergunta de antes, os 5 primeiros resultados no prompt, e a resposta cita
               os links. Com a internet desligada (o padrão), o chat diz onde ligar e não busca nada.
  3. modelo    "só o modelo" logo depois dessa pergunta: o modelo responde com o que sabe, sem fonte (útil para
               "escreva uma poesia"), e o texto diz isso.

Em todas, o prompt diz o dia e a hora de hoje (o modelo não sabe a data; "hoje" vira uma data de verdade). O texto
do modelo vai ao chat como ele o escreveu (parágrafos, listas, um poema): o Open WebUI formata o Markdown.
"""
import re
import time
import unicodedata
from datetime import datetime

from lastrea.api.formatting import link_da_fonte
from lastrea.frozen import base
from lastrea.serving.answer.respond import N_BUSCA, Resultado, citado

MARCA = "Quer que eu procure na internet?"
SEMENTE = 2026
TOKENS_BASE, TOKENS_LIVRE = 384, 768         # o experimento usa 128: aqui a resposta é um texto, não um valor
RESULTADOS_WEB = 5
DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")
SIM = {"sim", "s", "pode", "pode sim", "sim pode", "claro", "quero", "ok", "procure", "procura", "pode procurar",
       "busque", "busca", "pode buscar", "sim por favor", "yes"}
# o esquema da etapa da base: o mesmo do experimento (status, resposta, citação), com a resposta em texto livre
ESQUEMA = {"type": "object", "required": ["status", "resposta", "citacao"], "properties": {
    "status": {"type": "string", "enum": ["RESPONDE", "NAO_CONSTA"]},
    "resposta": {"type": "string", "maxLength": 1500},
    "citacao": {"type": "string", "maxLength": 8}}}

PROMPT_BASE = """Você é a Lastrea, a base de conhecimento de uma corretora de valores, numa conversa com uma pessoa. Hoje é {hoje}.
Responda à PERGUNTA usando SOMENTE os TRECHOS numerados que vêm depois dela.
Responda em JSON com três campos:
- status: "RESPONDE" se algum trecho responde à pergunta; "NAO_CONSTA" se nenhum trecho responde.
- resposta: a resposta em português, em uma a quatro frases, com as palavras dos trechos. Vazio se NAO_CONSTA.
- citacao: o rótulo do trecho que mais sustenta a resposta, como "T2". Vazio se NAO_CONSTA.
Não use conhecimento de fora dos trechos. Se os trechos não falam do assunto da pergunta, responda NAO_CONSTA."""

PROMPT_INTERNET = """Você é o qwen2.5:3b, um modelo de linguagem rodando neste computador. Hoje é {hoje}.
A base de conhecimento da corretora não tinha a resposta, e a pessoa pediu para procurar na internet.
Responda à PERGUNTA em português, usando só os RESULTADOS DA INTERNET numerados [1] a [{n}], e cite os números entre
colchetes, como [2]. Se os resultados não respondem, diga isso. Em perguntas de investimento, dê informação, nunca uma
recomendação de compra ou venda: você não é um consultor financeiro."""

PROMPT_LIVRE = """Você é o qwen2.5:3b, um modelo de linguagem de 3 bilhões de parâmetros rodando neste computador,
sem acesso à internet. Hoje é {hoje}. Responda em português. A base de conhecimento da corretora não tinha a resposta, e a pessoa
pediu a sua resposta sem fonte: responda com o que você sabe e diga quando não souber ou quando a informação pode estar
desatualizada. Em perguntas de investimento, dê informação, nunca uma recomendação de compra ou venda."""


def hoje(agora: datetime) -> str:
    """'sábado, 21/11/2026, 21h55': o dia da semana em português (o strftime dependeria do idioma do Windows)."""
    return f"{DIAS[agora.weekday()]}, {agora:%d/%m/%Y}, {agora.hour}h{agora.minute:02d}"


def normal(texto: str) -> str:
    """Sem acento, sem pontuação, em minúsculas: "Sim!" e "só o modelo." comparam com "sim" e "so o modelo"."""
    sem = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sem.lower())).strip()


def texto_de(m: dict) -> str:
    c = m.get("content")
    if isinstance(c, list):
        c = " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
    # o Open WebUI devolve no histórico o bloco de "raciocínio" (o andamento) dentro de <details>: fora dele
    return re.sub(r"<details\b.*?</details>", "", c, flags=re.S).strip() if isinstance(c, str) else ""


def etapa_da_conversa(mensagens: list) -> tuple[str, str]:
    """(etapa, pergunta) pelo histórico: "internet" ou "modelo" se a última resposta da Lastrea perguntou se podia
    procurar na internet e a pessoa respondeu "sim" ou "só o modelo" (a pergunta é a de antes); senão, "base", com a
    mensagem de agora."""
    msgs = [m for m in mensagens if isinstance(m, dict) and m.get("role") in ("user", "assistant")]
    agora = texto_de(msgs[-1]) if msgs else ""
    if len(msgs) >= 3 and msgs[-2]["role"] == "assistant" and MARCA in texto_de(msgs[-2]) and msgs[-3]["role"] == "user":
        resposta = normal(agora)
        if resposta in SIM or resposta.startswith("sim "):
            return "internet", texto_de(msgs[-3])
        if resposta in ("so o modelo", "so modelo", "modelo", "responda so com o modelo"):
            return "modelo", texto_de(msgs[-3])
    return "base", agora


def _resultado(pergunta, inicio, entregou, resposta=None, citacao=None, motivo=None, explicacao="", contexto=(), busca=(),
               saida=None) -> Resultado:
    segundos = time.perf_counter() - inicio
    return Resultado(pergunta=pergunta, entregou=entregou, resposta=resposta, citacao=citacao, motivo=motivo,
                     explicacao=explicacao, tipo=None, s=None, controles={}, contexto=list(contexto), busca=list(busca),
                     gulosa=saida, chamadas=1 if saida is not None or entregou else 0, segundos=segundos,
                     etapas={"conversa": round(segundos, 3)})


def _texto(resposta_crua: dict) -> str:
    return (resposta_crua.get("message") or {}).get("content", "").strip()


def responder_conversa(mensagens: list, indice, recuperador, conversar, *, k: int, internet: bool, buscar_web,
                       fontes: list[dict], agora: datetime | None = None, aviso=None) -> tuple[Resultado, str, str]:
    """(resultado para o registro, texto para o chat, etapa). `conversar(mensagens, formato, temperatura, semente,
    num_predict)` chama o modelo (serving/models/ollama.py, montar_conversa); `buscar_web(pergunta, n)` busca na
    internet ([{titulo, link, trecho}]); `internet` é o botão do painel."""
    inicio, quando = time.perf_counter(), hoje(agora or datetime.now())
    avisar = aviso or (lambda frase: None)
    etapa, pergunta = etapa_da_conversa(mensagens)

    if etapa == "base":
        avisar("Buscando a pergunta na base da Lastrea (busca híbrida: BM25 e densa).")
        ids = recuperador.buscar(pergunta, n=N_BUSCA)
        contexto = [indice.unidades[indice.pos[i]] for i in indice.expandir(ids[:k])]
        avisar(f"Achei {len(contexto)} trechos; perguntando ao modelo se algum deles responde.")
        cru = conversar([{"role": "system", "content": PROMPT_BASE.format(hoje=quando)},
                         {"role": "user", "content": base.mensagem(pergunta, contexto)}], ESQUEMA, 0.0, SEMENTE, TOKENS_BASE)
        saida = base.ler_saida({"conteudo": _texto(cru), "done_reason": cru.get("done_reason")})
        u = citado(saida, contexto) if saida and saida["status"] == "RESPONDE" else None
        lidos = [c["id"] for c in contexto]
        if u is not None and saida["resposta"].strip():
            texto = "\n\n".join([saida["resposta"].strip(), "Fonte: " + link_da_fonte(u, fontes),
                                 "*Conversa livre: a resposta saiu da base da Lastrea.*"])
            return _resultado(pergunta, inicio, True, saida["resposta"].strip(), u, None,
                              "conversa livre: a base tinha a resposta", lidos, ids, saida), texto, etapa
        avisar("A base não tem a resposta: perguntando se pode procurar na internet.")
        desligada = "" if internet else (" A busca na internet está **desligada no painel**: para usá-la, ligue em "
                                         "Operação › Serviços › Ligar a internet, e então responda *sim*.")
        mais_perto = f" (o mais próximo: {contexto[0]['nome_fonte']}, {contexto[0]['titulo']})" if contexto else ""
        texto = (f"Não encontrei isso na base da Lastrea: busquei nos {len(contexto)} trechos mais próximos da sua "
                 f"pergunta{mais_perto}, e nenhum deles responde.\n\n**{MARCA}** Responda *sim* para eu buscar no "
                 f"DuckDuckGo, ou *só o modelo* para eu responder com o que sei, sem fonte.{desligada}")
        explicacao = ("o modelo citou um trecho que não existe" if saida and saida["status"] == "RESPONDE"
                      else "a base não tinha a resposta")
        return _resultado(pergunta, inicio, False, motivo="nao_consta", explicacao=explicacao, contexto=lidos, busca=ids,
                          saida=saida), texto, etapa

    if etapa == "internet":
        if not internet:
            texto = ("A busca na internet está **desligada no painel**: ela fica desligada por padrão, porque a Lastrea "
                     "responde só com a própria base. Para ligar: no painel do administrador, Operação › Serviços › "
                     "Ligar a internet. Depois, responda *sim* de novo; ou responda *só o modelo*.")
            return _resultado(pergunta, inicio, False, motivo="internet_desligada",
                              explicacao="a internet está desligada no painel"), texto, etapa
        avisar("Buscando na internet (DuckDuckGo).")
        try:
            resultados = buscar_web(pergunta, RESULTADOS_WEB)
        except Exception as erro:                                    # noqa: BLE001 (a rede, o DuckDuckGo bloqueando...)
            return _resultado(pergunta, inicio, False, motivo="internet_falhou", explicacao=str(erro)), (
                f"Não consegui buscar na internet agora ({erro}). Tente de novo em instantes, ou responda *só o modelo*."), etapa
        if not resultados:
            return _resultado(pergunta, inicio, False, motivo="internet_vazia", explicacao="nenhum resultado"), (
                "A busca na internet não devolveu nenhum resultado para essa pergunta."), etapa
        lista = "\n\n".join(f"[{i}] {r['titulo']}\n{r['link']}\n{r['trecho']}" for i, r in enumerate(resultados, 1))
        avisar(f"Achei {len(resultados)} resultados; perguntando ao modelo.")
        cru = conversar([{"role": "system", "content": PROMPT_INTERNET.format(hoje=quando, n=len(resultados))},
                         {"role": "user", "content": f"PERGUNTA: {pergunta}\n\nRESULTADOS DA INTERNET:\n{lista}"}],
                        None, 0.0, SEMENTE, TOKENS_LIVRE)
        resposta = _texto(cru)
        links = "\n".join(f"[{i}] [{r['titulo']}]({r['link']})" for i, r in enumerate(resultados, 1))
        texto = (f"{resposta}\n\nFontes, da internet (DuckDuckGo, consultado em {quando}):\n\n{links}\n\n"
                 "*Conversa livre: a base da Lastrea não tinha a resposta; esta veio da internet, que você ligou no painel.*")
        return _resultado(pergunta, inicio, True, resposta, explicacao="conversa livre: a resposta veio da internet",
                          saida={"resultados": resultados}), texto, etapa

    # só o modelo: a conversa até aqui (sem a pergunta da internet), para ele entender o contexto
    avisar("Perguntando ao modelo sozinho, sem fonte.")
    historico = [{"role": m["role"], "content": texto_de(m)} for m in mensagens[:-2]
                 if isinstance(m, dict) and m.get("role") in ("user", "assistant") and MARCA not in texto_de(m)][-6:]
    cru = conversar([{"role": "system", "content": PROMPT_LIVRE.format(hoje=quando)}, *historico], None, 0.7, SEMENTE,
                    TOKENS_LIVRE)
    resposta = _texto(cru)
    texto = f"{resposta}\n\n*Conversa livre, sem fonte: o modelo respondeu com o que sabe; nada liga esta resposta a uma fonte.*"
    return _resultado(pergunta, inicio, True, resposta, explicacao="conversa livre: o modelo respondeu sem fonte",
                      saida={"resposta": resposta}), texto, etapa
