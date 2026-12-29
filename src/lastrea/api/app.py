"""A API da base, no padrão da OpenAI: o Open WebUI conversa com ela como se fosse um provedor de modelos, e
cada variante (com controles, só validação, sem controle) aparece como um "modelo" no seletor do chat.

  GET  /saude                 aberto: a API está em execução? quantas unidades? o Ollama responde?
  GET  /v1/models             as variantes
  POST /v1/chat/completions   a última pergunta do usuário -> a resposta com a citação, ou "não encontrei"
  POST /perguntar             o mesmo em JSON simples, com os detalhes dos controles (testes, administrador)
  GET  /fontes                o que a base cobre
  GET  /admin                 o painel do administrador (lastrea/admin_panel/), com os dados em /admin/...

Tudo, menos /, /saude e a página /admin (que pede a entrada para carregar os dados), exige o cabeçalho
"Authorization: Bearer <chave>" (acesso/chave_api.py). Cada pergunta é independente: a base não lê o
histórico da conversa, só a última mensagem do usuário.

Robustez e segurança (doc 21, lote 6, 30/10/2026):
  - só um Host deste computador passa (127.0.0.1, localhost e o host.docker.internal do chat no Docker): um site
    malicioso que aponte o próprio nome para 127.0.0.1 (DNS rebinding) recebe 400;
  - a fila tem limite: uma consulta espera no máximo ESPERA_FILA segundos pela anterior e, se não der, recebe
    "a base está ocupada"; quem fechou o chat enquanto esperava não gasta o modelo;
  - desde o TCC 20, a fila tem prioridade (servico/fila.py: a mais leve primeiro, com envelhecimento) e recusa na
    hora a consulta cuja espera estimada passaria de ESPERA_FILA, com a espera estimada; e a base se degrada com
    graça, em três degraus: com a fila longa (espera estimada acima de ESPERA_DEGRADAR), a variante com os dois
    portões responde só com a validação (no experimento, risco de 0,390 contra 0,375, em 86 s contra 134 s) e diz
    isso; com o modelo fora do ar, as 106 perguntas do experimento saem da gravação, com o aviso; e o disjuntor
    evita tentar o modelo a cada consulta por DISJUNTOR segundos depois de uma falha (lastrea/tests/test_queue.py);
  - na subida, confere se o base.py carregado é o congelado e, ao vivo, se os modelos do Ollama são os do
    experimento (integridade); se não forem, o painel mostra um alerta crítico;
  - o log (lastrea/data/api.log) não leva a pergunta nem o e-mail: só o pseudônimo de quem perguntou;
  - o e-mail que o Open WebUI repassa (X-OpenWebUI-User-Email) só é aceito se tiver a forma de um e-mail. A API
    confia nele porque só o chat tem a chave; quem tiver a chave pode escrever qualquer e-mail ali."""

import asyncio
import hashlib
import json
import logging
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from lastrea import paths
from lastrea.admin_panel import routes as painel
from lastrea.api import formatting as formato
from lastrea.chat.open_webui import CONTA_SEM_LOGIN
from lastrea.configuration import NOME, VARIANTES, Configuracao
from lastrea.frozen import base
from lastrea.gates import delivery as registro_controles
from lastrea.governance import pseudonimo
from lastrea.governance.access.api_key import confere
from lastrea.layers import ArmazenamentoLocal, catalogo
from lastrea.lineage.registry import Registro
from lastrea.observability import Eventos, evento
from lastrea.serving import analytics as analitico
from lastrea.serving import queue as modulo_fila
from lastrea.serving import search as registro_buscas
from lastrea.serving.answer import conversation as conversa
from lastrea.serving.answer.respond import N_BUSCA, responder
from lastrea.serving.answer.without_base import responder_sem_base
from lastrea.serving.models import ollama
from lastrea.serving.models import roles as papeis
from lastrea.serving.models.recorded import ForaDaGravacao, Gravacao
from lastrea.serving.progress import FRASE_RESERVA, Andamento
from lastrea.serving.web_search import buscar_duckduckgo

LIMITE_PERGUNTA = 2000  # caracteres; a janela do modelo é de 4.096 tokens, e os trechos ocupam quase 2.000
ESPERA_KEEPALIVE = 10  # segundos entre os sinais de vida no streaming, enquanto o modelo pensa
ESPERA_FILA = 300  # segundos que uma consulta espera a anterior (o artefato leva ~143 s na CPU)
ESPERA_DEGRADAR = 120  # TCC 20: com a espera estimada acima disto, a variante com C responde só com a V
DISJUNTOR = 60  # TCC 20: segundos sem tentar o modelo depois de uma falha (o disjuntor)
CONTEXTO_MEDIO = 5189  # caracteres do contexto, em média, no experimento: o custo quando a busca falha
HOSTS = ("127.0.0.1", "localhost", "host.docker.internal")  # quem a API aceita no cabeçalho Host
CONGELAMENTO = paths.RAIZ / "tests" / "freeze.json"  # o SHA-256 de cada arquivo congelado
RE_EMAIL = re.compile(r"[^@\s]{1,64}@[^@\s]{1,189}")
# As tarefas de fundo do Open WebUI (título da conversa, etiquetas, sugestões, buscas, autocompletar) chegam
# como uma pergunta que começa com "### Task:" e esperam um JSON com uma destas chaves.
TAREFAS = (("follow_ups", []), ("queries", []), ("tags", []), ("title", "Consulta à base"), ("text", ""))
log = logging.getLogger("lastrea")


@dataclass
class Estado:
    """Tudo o que a API usa, montado uma vez na subida (o índice fica na memória)."""

    cfg: Configuracao
    indice: object  # base.Indice: as unidades da gold, o BM25 e os vetores
    recuperadores: dict  # nome -> busca (lastrea/busca)
    controles: dict  # nome -> controle (lastrea/controles)
    chamar: object  # chamar(sistema, usuario, temperatura, semente) -> resposta crua do LLM
    registro: Registro
    fontes: list
    modo: str = "ao vivo"  # ou "reprodução": as respostas gravadas pelo experimento, sem Ollama
    trava: threading.Lock = field(default_factory=threading.Lock)
    sessoes: object = None  # as sessões do painel do administrador (painel/sessoes.py)
    iniciado_em: str = ""  # quando a API subiu (o painel mostra)
    eventos: object = None  # o log estruturado (observabilidade.Eventos)
    integridade: dict = field(default_factory=dict)  # o código e os modelos são os do experimento? (integridade)
    ocupada_desde: float | None = None  # quando a consulta em andamento começou (o painel mostra)
    na_fila: int = 0  # quantas consultas esperam a trava
    trava_fila: threading.Lock = field(default_factory=threading.Lock)  # só para contar a fila
    fila: object = None  # TCC 20: a fila com prioridade (servico/fila.py), sobre a trava
    reserva: object = None  # TCC 20: o estado da gravação, aberto quando o modelo cai
    modelo_fora_ate: float = 0.0  # TCC 20: o disjuntor (time.monotonic)
    andamento: Andamento = field(default_factory=Andamento)  # Fluxo 3D (18/11): a consulta que o modelo responde agora
    servicos: object = None  # ADR-0018: o Ollama, o chat e o modo, pelo painel (--servicos)
    # a Lastrea (automático), 21/11: o modelo com a conversa inteira, a busca na internet e o botão dela (desligada)
    conversar: object = None  # ollama.montar_conversa(cfg), só no modo execução
    buscar_web: object = buscar_duckduckgo
    internet: bool = False

    def __post_init__(self):
        if self.fila is None:
            self.fila = modulo_fila.Fila(self.trava)


def _sha256(arquivo: Path) -> str:
    return hashlib.sha256(Path(arquivo).read_bytes()).hexdigest()


def integridade(cfg: Configuracao, reproducao: bool, congelamento: Path = CONGELAMENTO) -> dict:
    """O que a base vai usar é o que o experimento mediu? Conferido uma vez, na subida (M3 do doc 21):

      base_py  o SHA-256 do base.py carregado (LASTREA_CODIGO pode apontar outra pasta) contra o lastrea/tests/freeze.json;
      embed    ao vivo: o digest do bge-m3 no Ollama contra o que a gold gravou (gold/indice.json);
      modelo   ao vivo: o digest do qwen2.5:3b contra o que a bronze gravou em cada resposta (bronze/respostas.jsonl).

    O digest identifica os pesos; o nome do modelo pode passar a apontar outro arquivo depois de um `ollama pull`.
    Não para a API: o painel mostra um alerta crítico, e quem decide é o administrador."""
    saida = {}
    arquivo = Path(base.__file__)
    try:
        esperado = json.loads(Path(congelamento).read_text(encoding="utf-8"))["arquivos"]["base.py"]["sha256"]
        saida["base_py"] = {"ok": _sha256(arquivo) == esperado, "arquivo": str(arquivo)}
    except (OSError, ValueError, KeyError) as erro:
        saida["base_py"] = {"ok": False, "arquivo": str(arquivo), "erro": f"não deu para conferir: {erro}"}
    if not reproducao:
        try:
            gravado = {
                "embed": json.loads((cfg.dados / "gold" / "indice.json").read_text(encoding="utf-8"))["digest_embed"]
            }
            with open(cfg.dados / "bronze" / "respostas.jsonl", encoding="utf-8") as f:
                gravado["modelo"] = json.loads(f.readline())["digest"]
        except (OSError, ValueError, KeyError) as erro:
            gravado = {"erro": str(erro)}
        for papel, nome in (("embed", cfg.embed), ("modelo", cfg.modelo)):
            try:
                atual = base.digest_modelo(nome, cfg.ollama)
                saida[papel] = {
                    "ok": atual == gravado.get(papel),
                    "nome": nome,
                    "digest": atual[:12],
                    "do_experimento": (gravado.get(papel) or "?")[:12],
                }
            except SystemExit as erro:  # o Ollama fora ou o modelo ausente
                saida[papel] = {"ok": False, "nome": nome, "erro": str(erro)}
    return {"ok": all(x["ok"] for x in saida.values()), **saida}


def email_do_cabecalho(valor: str | None) -> str | None:
    """O e-mail que o Open WebUI repassa, em minúsculas, se tiver a forma de um e-mail; senão, None. A conta automática
    do chat sem login (CONTA_SEM_LOGIN) também vira None: a consulta fica anônima, não de um "admin" que ninguém é."""
    valor = (valor or "").strip().lower()
    return valor if len(valor) <= 254 and RE_EMAIL.fullmatch(valor) and valor != CONTA_SEM_LOGIN else None


def montar_estado(cfg: Configuracao, reproducao: bool = False) -> Estado:
    cfg = papeis.aplicar(cfg)  # o modelo que responde, se o engenheiro trocou no painel (22/11)
    armazenamento = ArmazenamentoLocal(cfg.dados)
    unidades = armazenamento.unidades_publicadas()
    if reproducao:  # a densa e o LLM vêm da gravação; os vetores nem são lidos
        gravacao = Gravacao(cfg.dados)
        indice = base.Indice(unidades, np.zeros((len(unidades), 1), np.float32), embedder=None)
        indice.densa, chamar = gravacao.densa, gravacao.chamar
    else:
        indice = base.Indice(unidades, armazenamento.embeddings(), ollama.montar_embedder(cfg))
        chamar = analitico.montar_chamada(cfg)  # a do experimento, mais as probabilidades (Fluxo 3D, 18/11)
    return Estado(
        cfg=cfg,
        indice=indice,
        recuperadores=registro_buscas.montar(indice),
        controles=registro_controles.montar(),
        chamar=chamar,
        registro=Registro(cfg.banco),
        fontes=catalogo(armazenamento),
        modo="reprodução" if reproducao else "ao vivo",
        eventos=Eventos(cfg.eventos),
        integridade=integridade(cfg, reproducao),
        conversar=None if reproducao else ollama.montar_conversa(cfg),
    )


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
    return JSONResponse(
        {"error": {"message": mensagem, "type": "invalid_request_error", "code": codigo}},
        status_code=status,
        headers=headers,
    )


def conclusao(texto: str, modelo: str) -> dict:
    """A resposta inteira de uma vez, no formato chat.completion da OpenAI."""
    return {
        "id": "chatcmpl-" + uuid.uuid4().hex[:24],
        "object": "chat.completion",
        "created": int(time.time()),
        "model": modelo,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": texto}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


async def eventos(trabalho, modelo: str, avisos: asyncio.Queue | None = None, desistiu: threading.Event | None = None):
    """A resposta em streaming (Server-Sent Events, linhas "data: {...}"), como a OpenAI: o papel, o texto, o
    fim e "[DONE]". O texto só fica pronto depois das chamadas ao modelo (até ~2 min na CPU). Enquanto isso:
    - cada aviso do caminho de resposta (`avisos`) vai como `reasoning_content`, o campo que o Open WebUI mostra
      num bloco recolhível de "raciocínio", com o tempo correndo: quem pergunta vê em que passo a base está
      (Nielsen, heurística 1: visibilidade do estado do sistema), e o texto da resposta não muda;
    - sem aviso novo por ESPERA_KEEPALIVE segundos, vai uma linha de comentário (": ..."), que os clientes
      ignoram, para a conexão não ficar muda.
    Se a conexão fechar antes do fim (a pessoa fechou o chat ou parou a resposta), o gerador é fechado aqui e
    `desistiu` é marcado: uma consulta que ainda espera na fila não chega a chamar o modelo."""
    ident, criado = "chatcmpl-" + uuid.uuid4().hex[:24], int(time.time())

    def pedaco(delta: dict, fim: str | None = None) -> str:
        return (
            "data: "
            + json.dumps(
                {
                    "id": ident,
                    "object": "chat.completion.chunk",
                    "created": criado,
                    "model": modelo,
                    "choices": [{"index": 0, "delta": delta, "finish_reason": fim}],
                },
                ensure_ascii=False,
            )
            + "\n\n"
        )

    pronto = None
    try:
        yield pedaco({"role": "assistant", "content": ""})
        pronto = asyncio.ensure_future(asyncio.to_thread(trabalho))  # o caminho de resposta roda numa thread à parte
        ultimo = time.monotonic()
        while True:
            while avisos is not None and not avisos.empty():  # o andamento, à medida que acontece
                yield pedaco({"reasoning_content": avisos.get_nowait() + "\n\n"})
                ultimo = time.monotonic()
            if pronto.done():
                break
            await asyncio.wait({pronto}, timeout=0.25)
            if time.monotonic() - ultimo >= ESPERA_KEEPALIVE:  # ainda pensando: só um sinal de vida
                yield ": consultando a base\n\n"
                ultimo = time.monotonic()
        yield pedaco({"content": pronto.result()})
        yield pedaco({}, "stop")
        yield "data: [DONE]\n\n"
    finally:
        if desistiu is not None and (pronto is None or not pronto.done()):
            desistiu.set()


def hosts_aceitos(host: str, extras: tuple[str, ...]) -> list[str]:
    """Os nomes que a API aceita no cabeçalho Host (a defesa contra o DNS rebinding).

    Escutando só neste computador: os de sempre (HOSTS) e o próprio endereço. Escutando em todos os endereços
    (0.0.0.0): sem `extras`, qualquer nome (a rede local, ADR-0018); com `extras` (o Docker, doc 38, E6: a API escuta em
    todos os endereços do contêiner, mas a porta só é publicada em 127.0.0.1), os de sempre mais os `extras`."""
    if host in ("0.0.0.0", "::") and not extras:
        return ["*"]
    return sorted({*HOSTS, *extras} | ({host} - {"0.0.0.0", "::"}))


def criar_app(estado: Estado) -> FastAPI:
    variantes = {v.id: v for v in VARIANTES}
    for v in VARIANTES:  # falha na subida, não na primeira pergunta
        faltam = [v.recuperador] * (v.recuperador is not None and v.recuperador not in estado.recuperadores)
        faltam += [c for c in v.controles if c not in estado.controles]
        assert not faltam, f"a variante {v.id} usa algoritmos que não estão nos registros: {faltam}"
    criada = int(time.time())
    # sem /docs nem /openapi.json: a API é só para o Open WebUI, e não há por que expor o esquema
    app = FastAPI(title=NOME, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts_aceitos(estado.cfg.host, estado.cfg.hosts))

    @app.exception_handler(HTTPException)
    async def erro_http(_request, exc: HTTPException):
        return erro_openai(exc.status_code, str(exc.detail), str(exc.status_code), exc.headers)

    def exigir_chave(authorization: str | None = Header(default=None)) -> None:
        esquema, _, chave = (authorization or "").partition(" ")
        if esquema.lower() != "bearer" or not confere(chave.strip(), estado.cfg.chave_api_sha256):
            raise HTTPException(401, "chave da API ausente ou errada", headers={"WWW-Authenticate": "Bearer"})

    def leve(variante):
        """A variante que a de `variante` vira com a fila longa: a mesma, sem a consistência (None se não houver).
        Só se sobrar a validação (18/11, decisão do Daniel): a RAG+C sem a consistência viraria a RAG, sem portão
        nenhum, e o aviso "respondida só com a validação" seria falso."""
        sem_c = tuple(c for c in variante.controles if c != "consistencia")
        if variante.livre or sem_c == variante.controles or "validacao" not in sem_c:  # a automática não troca
            return None
        return next((v for v in VARIANTES if v.controles == sem_c and v.recuperador == variante.recuperador), None)

    def custo_de(variante, pergunta: str) -> float:
        """O custo estimado (servico/fila.py) pelo tamanho do contexto que a busca monta; se a busca falhar (o
        modelo de vetores fora, ou a pergunta fora da gravação), o do contexto médio do experimento. O modelo sozinho
        não busca: o custo é o de uma chamada sem trechos."""
        if variante.recuperador is None:
            return modulo_fila.custo_estimado(0, False)
        try:
            ids = estado.recuperadores[variante.recuperador].buscar(pergunta, n=N_BUSCA)
            pos = estado.indice.expandir(ids[: estado.cfg.k])
            caracteres = sum(len(base.conteudo(estado.indice.unidades[i])) for i in pos)
        except Exception:  # noqa: BLE001 (só a estimativa)
            caracteres = CONTEXTO_MEDIO
        return modulo_fila.custo_estimado(caracteres, "consistencia" in variante.controles)

    def pela_reserva(variante, pergunta: str, aviso):
        """O modelo caiu: a resposta gravada no experimento, se a pergunta for uma das 106 (senão, ForaDaGravacao)."""
        if estado.reserva is None:
            estado.reserva = montar_estado(estado.cfg, reproducao=True)
        return caminho(estado.reserva, variante, pergunta, aviso)

    def caminho(onde, variante, pergunta: str, aviso, chamar=None):
        """O caminho de resposta da variante, com o índice, as buscas, os controles e o modelo de `onde` (o estado
        da API ou o da reserva): o `responder` congelado ou, para o modelo sozinho, uma chamada sem busca (18/11).
        `chamar`, se vier, fica no lugar do modelo de `onde` (o gravador do analítico, que o envolve)."""
        chamar = chamar or onde.chamar
        if variante.recuperador is None:
            return responder_sem_base(pergunta, chamar, aviso=aviso)
        return responder(
            pergunta,
            onde.indice,
            onde.recuperadores[variante.recuperador],
            [onde.controles[c] for c in variante.controles],
            chamar,
            estado.cfg.tau,
            m=estado.cfg.m,
            k=estado.cfg.k,
            aviso=aviso,
        )

    def consultar(
        variante,
        pergunta: str,
        usuario: str | None,
        aviso=None,
        desistiu: threading.Event | None = None,
        mensagens: list | None = None,
    ):
        """O `atender` abaixo, com o andamento sempre encerrado (Fluxo 3D, 18/11): se a consulta ganhou a vez na fila e
        parou no meio, por um erro ou sem entrar no registro, o andamento dela não fica preso na tela."""
        vez = []  # a vez no andamento, se ela chegou a ser atendida
        try:
            return atender(variante, pergunta, usuario, aviso, desistiu, vez, mensagens)
        finally:
            if vez:
                estado.andamento.terminar(vez[0])  # já encerrado (com o número) não muda nada

    def atender(
        variante,
        pergunta: str,
        usuario: str | None,
        aviso,
        desistiu: threading.Event | None,
        vez: list,
        mensagens: list | None = None,
    ):
        """Roda o caminho de resposta, registra e devolve (resultado, texto para o chat). Uma consulta por vez: o Ollama
        na CPU atende uma chamada por vez, e duas consultas intercaladas atrasariam as duas. A ordem é a da fila com
        prioridade (servico/fila.py); a consulta cuja espera estimada passa de ESPERA_FILA é recusada na hora, e a que
        espera mais que isso desiste; se a pessoa desistiu enquanto esperava, nada é chamado. A degradação graciosa
        (TCC 20) está no docstring do módulo."""
        chegou = time.monotonic()
        pedida, aviso_degradada, reserva = variante, None, False
        custo = custo_de(variante, pergunta)
        espera = estado.fila.espera_estimada(custo)
        if espera > ESPERA_DEGRADAR and leve(variante) is not None:  # 1º degrau: a fila longa
            variante = leve(variante)
            custo = custo_de(variante, pergunta)
            aviso_degradada = (
                f"Respondida só com a validação: a base estava com fila (espera estimada de "
                f"{espera / 60:.0f} min). No experimento, o risco foi de 0,390 só com a validação, "
                "contra 0,375 com os dois portões."
            )
        admitida, espera = estado.fila.admitir(custo, ESPERA_FILA)
        if not admitida:  # o descarte de carga: recusa na hora
            log.warning("fila: consulta recusada na entrada (espera estimada de %.0f s)", espera)
            return None, (
                f"A base está ocupada: há {len(estado.fila)} consulta(s) na fila, e a espera estimada é de "
                f"{espera / 60:.0f} min. Tente de novo em alguns minutos."
            )
        with estado.trava_fila:
            estado.na_fila += 1
        try:
            lugar = estado.fila.entrar(custo, ESPERA_FILA, desistiu)
        finally:
            with estado.trava_fila:
                estado.na_fila -= 1
        if lugar is None and desistiu is not None and desistiu.is_set():
            log.info("fila: quem perguntou desistiu enquanto esperava; o modelo não foi chamado")
            return None, "Consulta cancelada: quem perguntou desistiu enquanto esperava na fila."
        if lugar is None:
            desde = estado.ocupada_desde
            quando = f" desde as {time.strftime('%H:%M', time.localtime(desde))}" if desde else ""
            log.warning("fila: uma consulta desistiu depois de %d s esperando", ESPERA_FILA)
            return None, (
                f"A base está ocupada respondendo outra pergunta{quando} e esta esperou {ESPERA_FILA // 60} min "
                "na fila. Tente de novo em alguns minutos."
            )
        fila = time.monotonic() - chegou
        vez.append(estado.andamento.comecar(pergunta, variante.id, fila, pedida=pedida.id))
        avisar_chat = aviso

        def aviso(frase: str) -> None:  # cada frase vai para o andamento e para o chat
            estado.andamento.anotar(vez[0], frase)
            if avisar_chat is not None:
                avisar_chat(frase)

        # as chamadas desta consulta, para o analítico. No modo demonstração a resposta vem gravada e o Ollama não
        # trabalha: a CPU e a memória ficam como não medidas, mesmo com ele aberto (28/11, revisão para a defesa)
        medir = (lambda: None) if estado.modo == "reprodução" else analitico.medir_ollama
        gravador = analitico.Gravador(estado.chamar, medir=medir)
        etapa_livre = None
        try:
            estado.ocupada_desde = time.time()
            if time.monotonic() < estado.modelo_fora_ate:  # o disjuntor aberto: nem tenta o modelo
                raise OSError(f"o disjuntor está aberto: o modelo falhou há menos de {DISJUNTOR} s")
            if variante.livre:  # a Lastrea (automático), 21/11: o TCC, depois a internet
                r, texto_livre, etapa_livre, extra_livre = conversa.responder_automatico(
                    mensagens or [{"role": "user", "content": pergunta}],
                    responder_base=lambda p, av: caminho(estado, variante, p, av, chamar=gravador),
                    indice=estado.indice,
                    conversar=estado.conversar,
                    internet=estado.internet,
                    buscar_web=estado.buscar_web,
                    fontes=estado.fontes,
                    aviso=aviso,
                )
            else:
                r = caminho(estado, variante, pergunta, aviso, chamar=gravador)
        except OSError as erro:  # Ollama fechado, modelo ausente, tempo esgotado
            log.error("o Ollama não respondeu: %s", erro)
            if "disjuntor" not in str(erro):
                estado.modelo_fora_ate = time.monotonic() + DISJUNTOR
            if variante.livre:  # a Lastrea (automático) não usa a gravação
                return None, f"O modelo está fora do ar: o Ollama não respondeu em {estado.cfg.ollama} ({erro})."
            estado.andamento.anotar(vez[0], FRASE_RESERVA)  # só no andamento: o chat recebe o aviso no texto
            try:  # 2º degrau: a gravação do experimento
                r, reserva = pela_reserva(variante, pergunta, aviso), True
            except ForaDaGravacao:
                return None, (
                    f"O modelo está fora do ar: o Ollama não respondeu em {estado.cfg.ollama} ({erro}), e "
                    "esta pergunta não está entre as 106 gravadas no experimento. Abra o Ollama e tente de "
                    "novo."
                )
        except ForaDaGravacao:
            # o nome que o usuário vê é o do painel (13/11): "demonstração" e "execução"; por dentro, reprodução e ao vivo
            return None, (
                "Modo demonstração: esta pergunta não está entre as 106 do experimento (ou foi escrita de "
                "outro jeito), então não há resposta gravada. Use uma das sugestões do chat, ou suba a "
                "API no modo execução."
            )
        finally:
            estado.ocupada_desde = None
            estado.fila.sair()
        texto = (
            texto_livre
            if variante.livre
            else formato.texto(
                r,
                estado.fontes,
                com_controles=bool(variante.controles),
                indice=estado.indice,
                sem_base=variante.recuperador is None,
            )
        )
        avisos_degradacao = [
            a
            for a in (
                aviso_degradada,
                reserva
                and (
                    "Resposta gravada no experimento de 15/10/2026: o modelo está fora do ar agora (o Ollama não respondeu)."
                ),
            )
            if a
        ]
        if avisos_degradacao:
            texto = "\n\n".join(["> " + a for a in avisos_degradacao] + [texto])
        execucao = {
            "modo": estado.modo,
            "modelo": estado.cfg.modelo,
            "embed": estado.cfg.embed,
            "tau": estado.cfg.tau,
            "m": estado.cfg.m,
            "k": estado.cfg.k,
            "controles": list(variante.controles),
            "fila_s": round(fila, 2),
            "custo_estimado_s": round(custo, 1),
            "degradada": {"de": pedida.id, "para": variante.id} if variante is not pedida else None,
            "reserva": reserva,
            **({"conversa": etapa_livre, **extra_livre} if variante.livre else {}),
        }
        ident = estado.registro.registrar(r, variante.id, usuario, texto, execucao)
        try:  # o analítico (Fluxo 3D): nunca derruba a resposta
            dados = analitico.analisar(
                pergunta,
                estado.indice,
                gravador.chamadas,
                embedder=estado.indice.embedder,
                busca=variante.recuperador is not None,
            )
            if reserva:
                dados["aviso"] = "; ".join(filter(None, [dados["aviso"], "a resposta veio da gravação do experimento"]))
            analitico.gravar(
                analitico.ARQUIVO(estado.cfg), ident, datetime.now().astimezone().isoformat(timespec="seconds"), dados
            )
        except Exception as erro:  # noqa: BLE001
            log.warning("não consegui gravar o analítico da consulta %s: %s", ident, erro)
        estado.andamento.terminar(vez[0], ident)  # a página carrega o registro desta consulta
        if estado.eventos is not None:
            try:  # o log não pode derrubar a resposta
                estado.eventos.escrever(evento(ident, r, variante.id, usuario, execucao))
            except OSError as erro:
                log.warning("não consegui gravar o evento da consulta %s: %s", ident, erro)
        # sem a pergunta nem o e-mail: o log é copiado para outros lugares (LGPD; a pergunta fica no registro)
        log.info(
            "consulta %s · %s · %s · %s · %d chamadas · %.0f s",
            ident,
            variante.id,
            "entregou" if r.entregou else r.motivo,
            pseudonimo(usuario) or "sem e-mail",
            r.chamadas,
            r.segundos,
        )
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
        return {
            "servico": f"{NOME}: a API da base de conhecimento do TCC",
            "saude": "/saude",
            "chat": "o Open WebUI, em http://127.0.0.1:3000 (lastrea/chat/README.md)",
            "admin": "/admin (o painel do administrador; entra com a conta de administrador do chat ou a chave)",
            "api": "POST /perguntar e /v1/chat/completions, com a chave no cabeçalho Authorization",
        }

    @app.get("/saude")
    def saude():
        return {
            "ok": True,
            "modo": estado.modo,
            "unidades": len(estado.indice.unidades),
            "variantes": list(variantes),
            "ollama": ollama.situacao(estado.cfg),
        }

    @app.get("/v1/models", dependencies=[Depends(exigir_chave)])
    def modelos():
        sufixo = " · gravado" if estado.modo == "reprodução" else ""
        return {
            "object": "list",
            "data": [
                {
                    "id": v.id,
                    "name": v.nome + sufixo,
                    "object": "model",
                    "created": criada,
                    "owned_by": "tcc",
                    "description": v.descricao,
                }
                for v in VARIANTES
            ],
        }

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
        mensagens = corpo.get("messages") if variante.livre and isinstance(corpo.get("messages"), list) else None
        if mensagens and pergunta is not None and not pergunta.startswith("### Task:"):
            pergunta = conversa.etapa_da_conversa(mensagens)[1] or pergunta
        if pergunta is None:
            return erro_openai(400, "nenhuma mensagem do usuário com texto", "sem_pergunta")
        usuario = email_do_cabecalho(request.headers.get("x-openwebui-user-email"))  # se o Open WebUI repassar
        if pergunta.startswith("### Task:"):

            def trabalho():
                return tarefa(pergunta)

        elif len(pergunta) > LIMITE_PERGUNTA:

            def trabalho():
                return (
                    f"A pergunta tem mais de {LIMITE_PERGUNTA} caracteres: "
                    "escreva uma pergunta curta, sobre um ponto só."
                )

        elif corpo.get("stream"):  # o andamento vai junto (eventos)
            avisos, laco = asyncio.Queue(), asyncio.get_running_loop()
            desistiu = threading.Event()  # marcado se a conexão fechar antes do fim

            def aviso(frase):
                laco.call_soon_threadsafe(avisos.put_nowait, frase)

            def trabalho():
                return consultar(variante, pergunta, usuario, aviso, desistiu, mensagens)[1]

            return StreamingResponse(
                eventos(seguro(trabalho), variante.id, avisos, desistiu), media_type="text/event-stream"
            )
        else:

            def trabalho():
                return consultar(variante, pergunta, usuario, mensagens=mensagens)[1]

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
            return erro_openai(
                400,
                f'mande {{"pergunta": "...", "variante": um de {list(variantes)}}}, '
                f"com até {LIMITE_PERGUNTA} caracteres",
                "pedido_invalido",
            )
        r, texto = await asyncio.to_thread(
            consultar, variante, pergunta, email_do_cabecalho(request.headers.get("x-openwebui-user-email"))
        )
        if r is None:
            return erro_openai(503, texto, "indisponivel")
        citacao = r.citacao and {k: r.citacao[k] for k in ("id", "fonte", "nome_fonte", "secao", "titulo")}
        return {
            "variante": variante.id,
            "entregou": r.entregou,
            "resposta": r.resposta,
            "citacao": citacao,
            "motivo": r.motivo,
            "explicacao": r.explicacao,
            "tipo": r.tipo,
            "s": r.s,
            "controles": r.controles,
            "contexto": r.contexto,
            "chamadas": r.chamadas,
            "segundos": round(r.segundos, 2),
            "texto": texto,
        }

    @app.get("/fontes", dependencies=[Depends(exigir_chave)])
    def fontes():
        return {"fontes": estado.fontes}

    app.state.consultar = consultar  # para os testes (lastrea/tests/test_robustness.py)
    painel.registrar(app, estado, exigir_chave)
    return app
