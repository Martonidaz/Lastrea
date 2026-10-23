"""A API da base, no padrão da OpenAI: o Open WebUI conversa com ela como se fosse um provedor de modelos, e
cada variante (com controles, só validação, sem controle) aparece como um "modelo" no seletor do chat.

  GET  /saude                 aberto: a API está de pé? quantas unidades? o Ollama responde?
  GET  /v1/models             as variantes
  POST /v1/chat/completions   a última pergunta do usuário -> a resposta com a citação, ou "não encontrei"
  POST /perguntar             o mesmo em JSON simples, com os detalhes dos controles (testes, administrador)
  GET  /fontes                o que a base cobre
  GET  /admin                 o painel do administrador (sistema/painel/), com os dados em /admin/...

Tudo, menos /, /saude e a página /admin (que pede a entrada para carregar os dados), exige o cabeçalho
"Authorization: Bearer <chave>" (acesso/chave_api.py). Cada pergunta é independente: a base não lê o
histórico da conversa, só a última mensagem do usuário."""
import asyncio
import json
import logging
import threading
import time
import uuid
from dataclasses import dataclass, field

import numpy as np
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from .. import busca as registro_buscas
from .. import controles as registro_controles
from ..acesso.chave_api import confere
from ..camadas import ArmazenamentoLocal, catalogo
from ..configuracao import NOME, VARIANTES, Configuracao
from ..congelado import base
from ..modelos import ollama
from ..modelos.gravado import ForaDaGravacao, Gravacao
from ..observabilidade import Eventos, evento
from ..painel import rotas as painel
from ..registro import Registro
from ..resposta.responder import responder
from . import formato

LIMITE_PERGUNTA = 2000          # caracteres; a janela do modelo é de 4.096 tokens, e os trechos ocupam quase 2.000
ESPERA_KEEPALIVE = 10           # segundos entre os sinais de vida no streaming, enquanto o modelo pensa
# As tarefas de fundo do Open WebUI (título da conversa, etiquetas, sugestões, buscas, autocompletar) chegam
# como uma pergunta que começa com "### Task:" e esperam um JSON com uma destas chaves.
TAREFAS = (("follow_ups", []), ("queries", []), ("tags", []), ("title", "Consulta à base"), ("text", ""))
log = logging.getLogger("lastrea")


@dataclass
class Estado:
    """Tudo o que a API usa, montado uma vez na subida (o índice fica na memória)."""
    cfg: Configuracao
    indice: object                  # base.Indice: as unidades da gold, o BM25 e os vetores
    recuperadores: dict             # nome -> busca (sistema/busca)
    controles: dict                 # nome -> controle (sistema/controles)
    chamar: object                  # chamar(sistema, usuario, temperatura, semente) -> resposta crua do LLM
    registro: Registro
    fontes: list
    modo: str = "ao vivo"           # ou "reprodução": as respostas gravadas pelo experimento, sem Ollama
    trava: threading.Lock = field(default_factory=threading.Lock)
    sessoes: object = None          # as sessões do painel do administrador (painel/sessoes.py)
    iniciado_em: str = ""           # quando a API subiu (o painel mostra)
    eventos: object = None          # o log estruturado (observabilidade.Eventos)


def montar_estado(cfg: Configuracao, reproducao: bool = False) -> Estado:
    armazenamento = ArmazenamentoLocal(cfg.dados)
    unidades = armazenamento.unidades_publicadas()
    if reproducao:                  # a densa e o LLM vêm da gravação; os vetores nem são lidos
        gravacao = Gravacao(cfg.dados)
        indice = base.Indice(unidades, np.zeros((len(unidades), 1), np.float32), embedder=None)
        indice.densa, chamar = gravacao.densa, gravacao.chamar
    else:
        indice = base.Indice(unidades, armazenamento.embeddings(), ollama.montar_embedder(cfg))
        chamar = ollama.montar_llm(cfg)
    return Estado(cfg=cfg, indice=indice, recuperadores=registro_buscas.montar(indice),
                  controles=registro_controles.montar(), chamar=chamar, registro=Registro(cfg.banco),
                  fontes=catalogo(armazenamento), modo="reprodução" if reproducao else "ao vivo",
                  eventos=Eventos(cfg.eventos))


def ultima_pergunta(mensagens: list) -> str | None:
    """O texto da última mensagem do usuário. O conteúdo vem como texto ou como lista de partes
    ([{"type": "text", "text": "..."}], o formato com anexos); as partes que não são texto são ignoradas."""
    for m in reversed(mensagens):
        if isinstance(m, dict) and m.get("role") == "user":
            c = m.get("content")
            if isinstance(c, list):
                c = " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
            return c.strip() if isinstance(c, str) and c.strip() else None
    return None


def tarefa(texto: str) -> str:
    """Resposta a uma tarefa de fundo do Open WebUI, sem chamar o LLM: um JSON vazio na chave esperada. O .env
    da interface já desliga essas tarefas; isto é a segunda linha de defesa (cada uma custaria ~20 s de CPU)."""
    for chave, vazio in TAREFAS:
        if f'"{chave}"' in texto:
            return json.dumps({chave: vazio}, ensure_ascii=False)
    return "{}"


def erro_openai(status: int, mensagem: str, codigo: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse({"error": {"message": mensagem, "type": "invalid_request_error", "code": codigo}},
                        status_code=status, headers=headers)


def conclusao(texto: str, modelo: str) -> dict:
    """A resposta inteira de uma vez, no formato chat.completion da OpenAI."""
    return {"id": "chatcmpl-" + uuid.uuid4().hex[:24], "object": "chat.completion", "created": int(time.time()),
            "model": modelo, "choices": [{"index": 0, "message": {"role": "assistant", "content": texto},
                                          "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}


async def eventos(trabalho, modelo: str, avisos: asyncio.Queue | None = None):
    """A resposta em streaming (Server-Sent Events, linhas "data: {...}"), como a OpenAI: o papel, o texto, o
    fim e "[DONE]". O texto só fica pronto depois das chamadas ao modelo (até ~2 min na CPU). Enquanto isso:
    - cada aviso do caminho de resposta (`avisos`) vai como `reasoning_content`, o campo que o Open WebUI mostra
      num bloco recolhível de "raciocínio", com o tempo correndo: quem pergunta vê em que passo a base está
      (Nielsen, heurística 1: visibilidade do estado do sistema), e o texto da resposta não muda;
    - sem aviso novo por ESPERA_KEEPALIVE segundos, vai uma linha de comentário (": ..."), que os clientes
      ignoram, para a conexão não ficar muda."""
    ident, criado = "chatcmpl-" + uuid.uuid4().hex[:24], int(time.time())

    def pedaco(delta: dict, fim: str | None = None) -> str:
        return "data: " + json.dumps({"id": ident, "object": "chat.completion.chunk", "created": criado,
                                      "model": modelo, "choices": [{"index": 0, "delta": delta, "finish_reason": fim}]},
                                     ensure_ascii=False) + "\n\n"

    yield pedaco({"role": "assistant", "content": ""})
    pronto = asyncio.ensure_future(asyncio.to_thread(trabalho))      # o caminho de resposta roda numa thread à parte
    ultimo = time.monotonic()
    while True:
        while avisos is not None and not avisos.empty():             # o andamento, à medida que acontece
            yield pedaco({"reasoning_content": avisos.get_nowait() + "\n\n"})
            ultimo = time.monotonic()
        if pronto.done():
            break
        await asyncio.wait({pronto}, timeout=0.25)
        if time.monotonic() - ultimo >= ESPERA_KEEPALIVE:            # ainda pensando: só um sinal de vida
            yield ": consultando a base\n\n"
            ultimo = time.monotonic()
    yield pedaco({"content": pronto.result()})
    yield pedaco({}, "stop")
    yield "data: [DONE]\n\n"


def criar_app(estado: Estado) -> FastAPI:
    variantes = {v.id: v for v in VARIANTES}
    for v in VARIANTES:                                              # falha na subida, não na primeira pergunta
        faltam = [v.recuperador] * (v.recuperador not in estado.recuperadores)
        faltam += [c for c in v.controles if c not in estado.controles]
        assert not faltam, f"a variante {v.id} usa algoritmos que não estão nos registros: {faltam}"
    criada = int(time.time())
    # sem /docs nem /openapi.json: a API é só para o Open WebUI, e não há por que expor o esquema
    app = FastAPI(title=NOME, docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(HTTPException)
    async def erro_http(_request, exc: HTTPException):
        return erro_openai(exc.status_code, str(exc.detail), str(exc.status_code), exc.headers)

    def exigir_chave(authorization: str | None = Header(default=None)) -> None:
        esquema, _, chave = (authorization or "").partition(" ")
        if esquema.lower() != "bearer" or not confere(chave.strip(), estado.cfg.chave_api_sha256):
            raise HTTPException(401, "chave da API ausente ou errada", headers={"WWW-Authenticate": "Bearer"})

    def consultar(variante, pergunta: str, usuario: str | None, aviso=None):
        """Roda o caminho de resposta, registra e devolve (resultado, texto para o chat). Uma consulta por vez: o Ollama
        na CPU atende uma chamada por vez, e duas consultas intercaladas atrasariam as duas."""
        try:
            with estado.trava:
                r = responder(pergunta, estado.indice, estado.recuperadores[variante.recuperador],
                              [estado.controles[c] for c in variante.controles], estado.chamar,
                              estado.cfg.tau, m=estado.cfg.m, k=estado.cfg.k, aviso=aviso)
        except OSError as erro:                                      # Ollama fechado, modelo ausente, tempo esgotado
            log.error("o Ollama não respondeu: %s", erro)
            return None, (f"A base não conseguiu consultar o modelo: o Ollama não respondeu em {estado.cfg.ollama} "
                          f"({erro}). Abra o Ollama e tente de novo.")
        except ForaDaGravacao:
            return None, ("Modo reprodução: esta pergunta não está entre as 106 do experimento (ou foi escrita de "
                          "outro jeito), então não há resposta gravada. Use uma das sugestões do chat, ou suba a "
                          "API no modo ao vivo.")
        texto = formato.texto(r, estado.fontes, com_controles=bool(variante.controles), indice=estado.indice)
        execucao = {"modo": estado.modo, "modelo": estado.cfg.modelo, "embed": estado.cfg.embed,
                    "tau": estado.cfg.tau, "m": estado.cfg.m, "k": estado.cfg.k, "controles": list(variante.controles)}
        ident = estado.registro.registrar(r, variante.id, usuario, texto, execucao)
        if estado.eventos is not None:
            try:                                                     # o log não pode derrubar a resposta
                estado.eventos.escrever(evento(ident, r, variante.id, usuario, execucao))
            except OSError as erro:
                log.warning("não consegui gravar o evento da consulta %s: %s", ident, erro)
        log.info("%s · %s · %s · %d chamadas · %.0f s", variante.id, "entregou" if r.entregou else r.motivo,
                 r.pergunta[:60], r.chamadas, r.segundos)
        return r, texto

    def seguro(trabalho):
        """Um erro inesperado vira uma mensagem no chat (e o detalhe vai para o terminal da API)."""
        def envolto():
            try:
                return trabalho()
            except Exception:
                log.exception("erro ao responder")
                return "Erro interno na base: o detalhe está no terminal da API."
        return envolto

    @app.get("/")
    def raiz():
        """Quem abre a API no navegador vê para onde ir, em vez de um 404 (nada aqui exige a chave)."""
        return {"servico": f"{NOME}: a API da base de conhecimento do TCC", "saude": "/saude",
                "chat": "o Open WebUI, em http://127.0.0.1:3000 (sistema/chat/LEIA-ME.md)",
                "admin": "/admin (o painel do administrador; entra com a conta de administrador do chat ou a chave)",
                "api": "POST /perguntar e /v1/chat/completions, com a chave no cabeçalho Authorization"}

    @app.get("/saude")
    def saude():
        return {"ok": True, "modo": estado.modo, "unidades": len(estado.indice.unidades),
                "variantes": list(variantes), "ollama": ollama.situacao(estado.cfg)}

    @app.get("/v1/models", dependencies=[Depends(exigir_chave)])
    def modelos():
        sufixo = " · gravado" if estado.modo == "reprodução" else ""
        return {"object": "list", "data": [{"id": v.id, "name": v.nome + sufixo, "object": "model", "created": criada,
                                            "owned_by": "tcc", "description": v.descricao} for v in VARIANTES]}

    @app.post("/v1/chat/completions", dependencies=[Depends(exigir_chave)])
    async def chat(request: Request):
        try:
            corpo = await request.json()
        except ValueError:
            return erro_openai(400, "o corpo do pedido não é JSON", "json_invalido")
        variante = variantes.get(corpo.get("model")) if isinstance(corpo, dict) else None
        if variante is None:
            return erro_openai(404, f"modelo desconhecido; use um destes: {', '.join(variantes)}", "model_not_found")
        pergunta = ultima_pergunta(corpo.get("messages") or [])
        if pergunta is None:
            return erro_openai(400, "nenhuma mensagem do usuário com texto", "sem_pergunta")
        usuario = request.headers.get("x-openwebui-user-email")      # se o Open WebUI repassar (opcional)
        if pergunta.startswith("### Task:"):
            trabalho = lambda: tarefa(pergunta)                      # noqa: E731
        elif len(pergunta) > LIMITE_PERGUNTA:
            trabalho = lambda: (f"A pergunta tem mais de {LIMITE_PERGUNTA} caracteres: "  # noqa: E731
                                "escreva uma pergunta curta, sobre um ponto só.")
        elif corpo.get("stream"):                                    # o andamento vai junto (eventos)
            avisos, laco = asyncio.Queue(), asyncio.get_running_loop()
            aviso = lambda frase: laco.call_soon_threadsafe(avisos.put_nowait, frase)  # noqa: E731
            trabalho = lambda: consultar(variante, pergunta, usuario, aviso)[1]  # noqa: E731
            return StreamingResponse(eventos(seguro(trabalho), variante.id, avisos), media_type="text/event-stream")
        else:
            trabalho = lambda: consultar(variante, pergunta, usuario)[1]  # noqa: E731
        if corpo.get("stream"):
            return StreamingResponse(eventos(seguro(trabalho), variante.id), media_type="text/event-stream")
        return conclusao(await asyncio.to_thread(seguro(trabalho)), variante.id)

    @app.post("/perguntar", dependencies=[Depends(exigir_chave)])
    async def perguntar(request: Request):
        try:
            corpo = await request.json()
        except ValueError:
            return erro_openai(400, "o corpo do pedido não é JSON", "json_invalido")
        pergunta = str(corpo.get("pergunta", "")).strip() if isinstance(corpo, dict) else ""
        variante = variantes.get(corpo.get("variante", VARIANTES[0].id)) if isinstance(corpo, dict) else None
        if not pergunta or len(pergunta) > LIMITE_PERGUNTA or variante is None:
            return erro_openai(400, f"mande {{\"pergunta\": \"...\", \"variante\": um de {list(variantes)}}}, "
                                    f"com até {LIMITE_PERGUNTA} caracteres", "pedido_invalido")
        r, texto = await asyncio.to_thread(consultar, variante, pergunta, request.headers.get("x-openwebui-user-email"))
        if r is None:
            return erro_openai(503, texto, "indisponivel")
        citacao = r.citacao and {k: r.citacao[k] for k in ("id", "fonte", "nome_fonte", "secao", "titulo")}
        return {"variante": variante.id, "entregou": r.entregou, "resposta": r.resposta, "citacao": citacao,
                "motivo": r.motivo, "explicacao": r.explicacao, "tipo": r.tipo, "s": r.s, "controles": r.controles,
                "contexto": r.contexto, "chamadas": r.chamadas, "segundos": round(r.segundos, 2), "texto": texto}

    @app.get("/fontes", dependencies=[Depends(exigir_chave)])
    def fontes():
        return {"fontes": estado.fontes}

    painel.registrar(app, estado, exigir_chave)
    return app
