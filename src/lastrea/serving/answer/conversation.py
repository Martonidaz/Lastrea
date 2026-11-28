"""A Lastrea (automático) (21/11/2026, pedidos do Daniel): o modelo padrão do chat, para qualquer pergunta.

Para a banca ver que há um LLM de verdade no computador, e não um robô de respostas prontas para as 106 perguntas do
TCC, sem precisar escolher um "modo conversa": toda pergunta passa pelas travas do TCC, e só o que a base não tem vai
para a internet, se a pessoa pedir (ADR-0019). Não é do experimento (configuration.py, `livre=True`): as 6 variantes do
TCC não mudam (e nunca usam a internet). Três etapas, decididas pelo histórico da conversa (o Open WebUI manda a
conversa inteira a cada mensagem; o servidor não guarda estado):

  1. base      toda mensagem nova: o caminho completo do TCC (RAG+C+V: a busca híbrida, o contexto, a gulosa, a
               validação e a consistência; `responder_base`). Entregou: a resposta do TCC, com a fonte. Não entregou:
               "Não encontrei na fonte uma resposta para essa pergunta." Se a pergunta é do assunto da base (a nota
               BM25 mais alta passa de LIMIAR_ASSUNTO), os links das fontes dos trechos mais próximos e a internet
               como segunda opção; senão, só a pergunta "Quer que eu procure na internet?" (MARCA). Se um portão
               barrou, o porquê, em uma linha.
  2. internet  "sim" logo depois da MARCA: com a internet ligada no painel, a busca no DuckDuckGo
               (serving/web_search.py) da pergunta de antes, os 5 primeiros resultados no prompt, e a resposta cita
               os links. Com a internet desligada (o padrão), o chat diz onde ligar e não busca nada.
  3. modelo    "só o modelo" logo depois da MARCA: o modelo responde com o que sabe, sem fonte (útil para "escreva
               uma poesia"), e o texto diz isso.

As etapas 2 e 3 precisam do modelo de verdade (o modo execução). O prompt delas diz o dia e a hora de hoje (o modelo
não sabe a data; "hoje" vira uma data de verdade), e o texto do modelo vai ao chat como ele o escreveu (o Open WebUI
formata o Markdown).

A fronteira do assunto (LIMIAR_ASSUNTO) é uma heurística, medida em 21/11 com a nota BM25 mais alta da pergunta
(`nota_assunto`, sem o Ollama): nas 106 perguntas do TCC, a menor é 4,76 (p015 e p041, do assunto e sem resposta) e a
mediana 15,8; em 16 perguntas de fora do assunto escritas para isso, de 0 ("Como está o clima em Lorena?") a 6,58 ("Vale
a pena investir no Ibovespa hoje?"). Com o corte em 6, a p015 e a p041 recebem só a oferta da internet, e "Ibovespa
hoje" recebe os links e a internet: nos dois erros, a internet continua oferecida. A nota de cada consulta vai para o
registro, para calibrar com as perguntas de verdade; a melhoria futura é um classificador (README.md, seção 6).
"""

import re
import time
import unicodedata
from datetime import datetime

from lastrea.api import formatting as formato
from lastrea.frozen import base
from lastrea.serving.answer.respond import Resultado

MARCA = "Quer que eu procure na internet?"
NAO_ACHEI = "Não encontrei na fonte uma resposta para essa pergunta."
LIMIAR_ASSUNTO = 6.0  # a nota BM25 mais alta a partir da qual a pergunta é do assunto (ver acima)
LINKS = 3  # quantos trechos mais próximos viram links das fontes
SEMENTE = 2026
TOKENS_LIVRE = 768  # o experimento usa 128: aqui a resposta é um texto, não um valor
RESULTADOS_WEB = 5
DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")
SIM = {
    "sim",
    "s",
    "pode",
    "pode sim",
    "sim pode",
    "claro",
    "quero",
    "ok",
    "procure",
    "procura",
    "pode procurar",
    "busque",
    "busca",
    "pode buscar",
    "sim por favor",
    "yes",
}
SEM_MODELO = (
    "Essa etapa precisa do modelo de verdade, e a API está no modo demonstração (as respostas gravadas do "
    "experimento). No painel do administrador: Operação › Serviços › Ligar o Ollama e Passar para o modo execução."
)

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
    if (
        len(msgs) >= 3
        and msgs[-2]["role"] == "assistant"
        and MARCA in texto_de(msgs[-2])
        and msgs[-3]["role"] == "user"
    ):
        resposta = normal(agora)
        if resposta in SIM or resposta.startswith("sim "):
            return "internet", texto_de(msgs[-3])
        if resposta in ("so o modelo", "so modelo", "modelo", "responda so com o modelo"):
            return "modelo", texto_de(msgs[-3])
    return "base", agora


def nota_assunto(indice, pergunta: str) -> float:
    """A nota BM25 mais alta da pergunta entre os trechos da base (a mesma conta da linhagem; sem o Ollama)."""
    from lastrea.lineage.export_lineage import notas_bm25  # aqui dentro: a linhagem é pesada de importar

    _, notas, _ = notas_bm25(base, indice, pergunta)
    return round(float(max(notas)), 2) if len(notas) else 0.0


def _resultado(pergunta, inicio, entregou, resposta=None, motivo=None, explicacao="", saida=None) -> Resultado:
    segundos = time.perf_counter() - inicio
    return Resultado(
        pergunta=pergunta,
        entregou=entregou,
        resposta=resposta,
        citacao=None,
        motivo=motivo,
        explicacao=explicacao,
        tipo=None,
        s=None,
        controles={},
        contexto=[],
        busca=[],
        gulosa=saida,
        chamadas=1 if saida is not None else 0,
        segundos=segundos,
        etapas={"conversa": round(segundos, 3)},
    )


def _texto(resposta_crua: dict) -> str:
    return (resposta_crua.get("message") or {}).get("content", "").strip()


def _desligada(internet: bool) -> str:
    return (
        ""
        if internet
        else (
            " A busca na internet está **desligada no painel**: para usá-la, ligue em Operação › "
            "Serviços › Ligar a internet, e então responda *sim*."
        )
    )


def responder_automatico(
    mensagens: list,
    *,
    responder_base,
    indice,
    conversar,
    internet: bool,
    buscar_web,
    fontes: list[dict],
    agora: datetime | None = None,
    aviso=None,
) -> tuple[Resultado, str, str, dict]:
    """(resultado para o registro, texto para o chat, etapa, o que vai junto em `execucao`).
    `responder_base(pergunta, aviso)` é o caminho completo do TCC (RAG+C+V; api/app.py, `caminho`);
    `conversar(mensagens, formato, temperatura, semente, num_predict)` chama o modelo (serving/models/ollama.py,
    montar_conversa), ou é None no modo demonstração; `buscar_web(pergunta, n)` busca na internet
    ([{titulo, link, trecho}]); `internet` é o botão do painel."""
    inicio, quando = time.perf_counter(), hoje(agora or datetime.now())
    avisar = aviso or (lambda frase: None)
    etapa, pergunta = etapa_da_conversa(mensagens)

    if etapa == "base":
        r = responder_base(pergunta, aviso)
        nota = nota_assunto(indice, pergunta)
        extra = {"nota_assunto": nota, "do_assunto": nota >= LIMIAR_ASSUNTO}
        if r.entregou:
            texto = formato.texto(r, fontes, com_controles=True, indice=indice)
            return (
                r,
                texto + "\n\n*Lastrea (automático): a base respondeu, conferida pela validação e pela consistência.*",
                etapa,
                extra,
            )
        porque = [f"*Por quê: {formato.porque(r)}.*"] if r.motivo not in ("nao_consta", "falha_tecnica") else []
        oferta = (
            f"**{MARCA}** Responda *sim* para eu buscar no DuckDuckGo, ou *só o modelo* para eu responder com o "
            f"que sei, sem fonte.{_desligada(internet)}"
        )
        if extra["do_assunto"] and r.contexto:  # do assunto: os links das fontes, e a internet
            unidades = [indice.unidades[indice.pos[i]] for i in r.contexto[:LINKS]]
            texto = "\n\n".join(
                [
                    NAO_ACHEI,
                    *porque,
                    "Quer conferir em uma destas fontes?",
                    "\n".join(f"- {formato.link_da_fonte(x, fontes)}" for x in unidades),
                    f"Ou, se preferir: {oferta}",
                ]
            )
        else:  # fora do assunto: só a internet
            texto = "\n\n".join([f"{NAO_ACHEI} {oferta}", *porque])
        return r, texto, etapa, extra

    if conversar is None:  # o modo demonstração: sem o modelo de verdade
        return (
            _resultado(pergunta, inicio, False, motivo="sem_modelo", explicacao="modo demonstração"),
            SEM_MODELO,
            etapa,
            {},
        )

    if etapa == "internet":
        if not internet:
            texto = (
                "A busca na internet está **desligada no painel**: ela fica desligada por padrão, porque a Lastrea "
                "responde só com a própria base. Para ligar: no painel do administrador, Operação › Serviços › "
                "Ligar a internet. Depois, responda *sim* de novo; ou responda *só o modelo*."
            )
            return (
                _resultado(
                    pergunta,
                    inicio,
                    False,
                    motivo="internet_desligada",
                    explicacao="a internet está desligada no painel",
                ),
                texto,
                etapa,
                {},
            )
        avisar("Buscando na internet (DuckDuckGo).")
        try:
            resultados = buscar_web(pergunta, RESULTADOS_WEB)
        except Exception as erro:  # noqa: BLE001 (a rede, o DuckDuckGo bloqueando...)
            return (
                _resultado(pergunta, inicio, False, motivo="internet_falhou", explicacao=str(erro)),
                (
                    f"Não consegui buscar na internet agora ({erro}). Tente de novo em instantes, ou responda *só o modelo*."
                ),
                etapa,
                {},
            )
        if not resultados:
            return (
                _resultado(pergunta, inicio, False, motivo="internet_vazia", explicacao="nenhum resultado"),
                ("A busca na internet não devolveu nenhum resultado para essa pergunta."),
                etapa,
                {},
            )
        lista = "\n\n".join(f"[{i}] {x['titulo']}\n{x['link']}\n{x['trecho']}" for i, x in enumerate(resultados, 1))
        avisar(f"Achei {len(resultados)} resultados na internet; analisando se algum deles responde.")
        cru = conversar(
            [
                {"role": "system", "content": PROMPT_INTERNET.format(hoje=quando, n=len(resultados))},
                {"role": "user", "content": f"PERGUNTA: {pergunta}\n\nRESULTADOS DA INTERNET:\n{lista}"},
            ],
            None,
            0.0,
            SEMENTE,
            TOKENS_LIVRE,
        )
        resposta = _texto(cru)
        links = "\n".join(f"[{i}] [{x['titulo']}]({x['link']})" for i, x in enumerate(resultados, 1))
        texto = (
            f"{resposta}\n\nFontes, da internet (DuckDuckGo, consultado em {quando}):\n\n{links}\n\n"
            "*Lastrea (automático): a base não tinha a resposta; esta veio da internet, que você ligou no painel.*"
        )
        return (
            _resultado(
                pergunta,
                inicio,
                True,
                resposta,
                explicacao="a resposta veio da internet",
                saida={"resultados": resultados},
            ),
            texto,
            etapa,
            {},
        )

    # só o modelo: a conversa até aqui (sem a pergunta da internet), para ele entender o contexto
    avisar("Perguntando ao modelo sozinho, sem fonte.")
    historico = [
        {"role": m["role"], "content": texto_de(m)}
        for m in mensagens[:-2]
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and MARCA not in texto_de(m)
    ][-6:]
    cru = conversar(
        [{"role": "system", "content": PROMPT_LIVRE.format(hoje=quando)}, *historico], None, 0.7, SEMENTE, TOKENS_LIVRE
    )
    resposta = _texto(cru)
    texto = f"{resposta}\n\n*Lastrea (automático), sem fonte: o modelo respondeu com o que sabe; nada liga esta resposta a uma fonte.*"
    return (
        _resultado(
            pergunta, inicio, True, resposta, explicacao="o modelo respondeu sem fonte", saida={"resposta": resposta}
        ),
        texto,
        etapa,
        {},
    )
