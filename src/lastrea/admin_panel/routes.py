"""As rotas do painel do administrador, no mesmo endereço da API: http://127.0.0.1:8000/admin

A página (estatico/panel.html, panel.css e panel.js) abre sem dado nenhum; ela pede a entrada e só então
busca os dados nas rotas abaixo, com o número da sessão no cabeçalho Authorization. A chave da API só serve para
ENTRAR (POST /admin/entrar, que abre uma sessão e fica na auditoria) e para avisar que uma fonte foi revisada: a
chave fica no .env do chat, e quem a lesse não deve agir como administrador sem deixar rastro (doc 21, M1).

  POST /admin/entrar                      a entrada: conta de administrador do chat, chave da API, link ou o código de
                                          leitura do link público (read_only.py: uma sessão só de leitura, sem e-mails)
  POST /admin/sair                        encerra a sessão
  GET  /admin/estado                      o que a Lastrea está usando: parâmetros, variantes, algoritmos, camadas, fontes
  GET  /admin/componentes                 o que está em execução: a API, o modelo (Ollama), o chat e o registro
  GET  /admin/metricas?desde=&fuso=       as contas do registro: o fluxo ao vivo, motivos, tempos, dias e usuários
                                          (desde: só as de uma data e hora em diante, com o fuso; o "hoje" do Início;
                                          fuso: "-03:00", o dia de quem olha em "por dia"; sem ele, o de UTC)
  GET  /admin/consultas?n=&depois_de=     as últimas consultas, com o valor que um controle barrou
  GET  /admin/consultas/{id}              uma consulta passo a passo: a busca, o contexto, a gulosa e cada controle
  GET  /admin/usuarios                    as contas do chat (só leitura do banco do Open WebUI) e quanto cada uma perguntou
  POST /admin/usuarios/senha-provisoria   gera uma senha provisória para uma conta (acesso/senha.py) e a mostra uma vez
  GET  /admin/linhagem                    a linhagem do experimento (lastrea/lineage/lineage.json)
  GET  /admin/consultas/{id}/prov         o PROV da consulta (22/11): entidades, atividades e agentes (lineage/prov.py)
  GET  /admin/consultas/{id}/amostras     as 5 amostras da consistência e as contas do s e das entropias (lineage/samples.py)
  GET  /admin/analytics/tempo             o tempo de uma pergunta no experimento, medido (observability/timing.py)
  POST /admin/analytics/exportar          um gráfico do Analytics em CSV, XLSX ou PDF (observability/export.py)
  GET  /admin/modelos                     os modelos de cada papel (responder, gerar, conferir) e os instalados no Ollama
  POST /admin/modelos                     troca o modelo de um papel (serving/models/roles.py), na trilha de auditoria
  GET  /admin/sql/tabelas                 o console SQL: as tabelas Delta do lakehouse, com as colunas (layers/lakehouse/console.py)
  POST /admin/sql                         uma consulta (só SELECT e EXPLAIN; sem arquivos do disco; 500 linhas; 10 s)
  POST /admin/sql/exportar                grava as tabelas Delta de novo (uma versão nova), na trilha de auditoria
  GET  /admin/saude                       os alertas, as verificações de dados por camada, a ficha das fontes e a retenção
  GET  /admin/avaliacoes                  as avaliações (👍/👎) dos usuários no chat, ligadas às consultas (feedback.py)
  GET  /admin/auditoria?n=                o que os administradores fizeram (entrar, senha, exportar, apagar, retenção)
  POST /admin/usuarios/exportar           as consultas de uma pessoa, em JSON (LGPD, direito de acesso)
  POST /admin/usuarios/apagar             apaga as consultas de uma pessoa (LGPD, eliminação), com confirmação
  POST /admin/retencao                    conta ou apaga as consultas que passaram do prazo da política de dados
  POST /admin/servicos/{nome}/{acao}      liga ou desliga o Ollama e o chat e troca o modo da API (lista fechada;
                                          só com `python -m lastrea.api --servicos`, o que o start.py faz; ADR-0018)
  GET  /admin/fluxo                       a página do Fluxo da Lastrea em 3D (academic/docs/31); os dados vêm das rotas abaixo
  GET  /admin/fluxo/andamento             Fluxo 3D (18/11): a consulta que o modelo está respondendo agora, com as etapas
                                          e a hora de cada uma (servico/andamento.py), o número da última registrada e
                                          quantas esperam na fila
  GET  /admin/fluxo/analitico?consulta=N  Fluxo 3D (18/11): o analítico de uma consulta (servico/analitico.py): as
       /admin/fluxo/analitico?pergunta=p  probabilidades, o BM25, a densa, a RRF e o cosseno; ou, para o ato 1, o de
                                          uma pergunta do gabarito, calculado na hora (sem gravar)

Mudam alguma coisa só a senha provisória (no banco do chat; nunca a de uma conta de administrador, que se troca
no terminal) e as ações da LGPD e da retenção (no registro de consultas, pelas mesmas funções do terminal:
governanca.exportar_titular, apagar_titular e aplicar_retencao); a base de conhecimento só é lida. Cada uma dessas ações, e cada entrada no painel, vai para a trilha de
auditoria (a tabela `auditoria` do registro).

Segurança da página. As perguntas do registro foram digitadas por usuários: a página as escreve como texto (a
função esc do panel.js troca < > & " ' pelos códigos do HTML), nunca como HTML, para que uma pergunta com
<script> não vire código no painel (XSS). Segunda linha de defesa, a política de conteúdo (CSP): o navegador só
roda o panel.js servido por esta API (nenhum script embutido na página, nenhum eval) e só fala com a própria API.
Os estilos podem vir em atributos (style="..."), porque os desenhos do painel usam cores por elemento; um estilo
não roda código.
"""

import asyncio
import dataclasses
import gzip
import json
import logging
import os
import threading
import time
import urllib.request
from datetime import UTC
from pathlib import Path

from fastapi import Depends, Header, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from lastrea import diagnostics as diagnostico
from lastrea import governance as governanca
from lastrea import observability as observabilidade
from lastrea import rede
from lastrea.admin_panel import metrics as metricas
from lastrea.admin_panel import read_only as leitura
from lastrea.admin_panel.sessions import Sessoes
from lastrea.api.formatting import frase_com_valor
from lastrea.chat.open_webui import CONTA_SEM_LOGIN
from lastrea.configuration import NOME, VARIANTES
from lastrea.frozen import base
from lastrea.governance.access import password as contas_do_chat
from lastrea.governance.access.api_key import confere
from lastrea.layers import ArmazenamentoLocal
from lastrea.lineage import prov
from lastrea.lineage import samples as amostras
from lastrea.observability import export as exportacao
from lastrea.observability import feedback as retorno
from lastrea.observability import timing as tempos
from lastrea.serving import analytics as analitico
from lastrea.serving.answer.respond import TEMPERATURA as TEMPERATURA_AMOSTRAS
from lastrea.serving.answer.respond import citado
from lastrea.serving.models import ollama
from lastrea.serving.models import roles as papeis

LIVRES = {v.id for v in VARIANTES if v.livre}  # a Lastrea (automático), 21/11: fora das métricas da base

ESTATICO = Path(__file__).with_name("static")
ARQUIVOS = {
    "panel.css": "text/css; charset=utf-8",
    "panel.js": "text/javascript; charset=utf-8",
    "tema.js": "text/javascript; charset=utf-8",  # o tema claro (28/11)
    # as fontes do painel (OFL), servidas daqui: a CSP só deixa carregar fonte da própria API (font-src 'self')
    "newsreader.woff2": "font/woff2",
    "public_sans.woff2": "font/woff2",
    "fonts_ofl.txt": "text/plain; charset=utf-8",
    # o Fluxo da Lastrea em 3D (academic/docs/31 e 33, etapa 4): a página e o Three.js 0.170.0 (licença MIT)
    "flow_3d.css": "text/css; charset=utf-8",
    "flow_3d.js": "text/javascript; charset=utf-8",
    "flow_3d_data.js": "text/javascript; charset=utf-8",
    "flow_3d_scene.js": "text/javascript; charset=utf-8",
    "flow_3d_measures.js": "text/javascript; charset=utf-8",
    "flow_3d_card.js": "text/javascript; charset=utf-8",
    "flow_3d_base.js": "text/javascript; charset=utf-8",
    "three.module.min.js": "text/javascript; charset=utf-8",
    "three_license.txt": "text/plain; charset=utf-8",
}
CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; style-src-attr 'unsafe-inline'; "
    "img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'"
)
SEGURANCA = {"Content-Security-Policy": CSP, "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff"}
COLUNAS = (
    "id",
    "em",
    "usuario",
    "variante",
    "pergunta",
    "entregou",
    "resposta",
    "citacao",
    "motivo",
    "s",
    "chamadas",
    "segundos",
)
CHAT = "http://127.0.0.1:3000"
log = logging.getLogger("lastrea")


def estado_do_sistema(estado) -> dict:
    """Tudo o que o painel mostra sobre a configuração, lido da configuração e dos registros da gold. A silver
    é a soma: a gold reparte cada unidade da silver entre publicada e quarentena (a reconciliação do base.py)."""
    armazenamento = ArmazenamentoLocal(estado.cfg.dados)
    publicadas, quarentena = armazenamento.indice_info()["unidades"], armazenamento.quarentena()
    return {
        "sistema": NOME,
        "modo": estado.modo,
        "parametros": {
            "modelo": estado.cfg.modelo,
            "embeddings": estado.cfg.embed,
            "tau": estado.cfg.tau,
            "amostras": estado.cfg.m,
            "trechos": estado.cfg.k,
            "so_cpu": estado.cfg.so_cpu,
            "temperatura_amostras": TEMPERATURA_AMOSTRAS,
        },  # o Fluxo 3D a mostra (21/11)
        "variantes": [
            {
                "id": v.id,
                "nome": v.nome,
                "busca": v.recuperador,
                "controles": list(v.controles),
                "descricao": v.descricao,
                "livre": v.livre,
            }
            for v in VARIANTES
        ],  # livre: a conversa (21/11)
        "buscas": {nome: r.descricao for nome, r in estado.recuperadores.items()},
        "controles": {nome: c.descricao for nome, c in estado.controles.items()},
        "camadas": {
            "fontes": len(estado.fontes),
            "unidades": publicadas + len(quarentena),
            "publicadas": publicadas,
            "quarentena": len(quarentena),
        },
        # a quarentena com o que o painel precisa para uma frase legível ("Regulamento do FGC, Art. 11: revogado")
        "quarentena": [{k: u.get(k) for k in ("id", "motivo", "nome_fonte", "titulo", "texto")} for u in quarentena],
        "fontes": estado.fontes,
    }


def _responde(url: str) -> bool:
    if not rede.atende(url):  # ninguém na porta: não, em 0,5 s (lastrea/rede.py)
        return False
    try:
        with urllib.request.urlopen(url, timeout=1.5) as r:
            return 200 <= r.status < 300
    except OSError:
        return False


def componentes(estado) -> dict:
    cfg = estado.cfg
    if estado.modo == "reprodução":
        modelo = {"ok": True, "nota": "modo reprodução: o modelo não é chamado; as respostas são as gravadas"}
    else:
        s = ollama.situacao(cfg)
        modelo = {
            "ok": bool(s.get("ollama") and s.get("modelo") and s.get("embed")),
            **s,
            "nomes": [cfg.modelo, cfg.embed],
            "endereco": cfg.ollama,
        }
    chat = {
        "ok": _responde(f"{CHAT}/health"),
        "endereco": CHAT,
        "banco": str(cfg.webui_db),
        "banco_existe": cfg.webui_db.exists(),
        "contas": None,
    }
    if chat["banco_existe"]:
        try:
            chat["contas"] = len(contas_do_chat.contas(cfg.webui_db))
        except Exception as erro:  # banco travado ou de outra versão
            chat["erro"] = str(erro)
    desde = estado.ocupada_desde
    api = {
        "ok": True,
        "modo": estado.modo,
        "desde": estado.iniciado_em,
        "na_fila": estado.na_fila,
        "ocupada_desde": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(desde)) if desde else None,
        "fila": estado.fila.situacao() if getattr(estado, "fila", None) is not None else None,
    }  # TCC 20
    return {
        "api": api,
        "integridade": estado.integridade or {"ok": True},
        "modelo": modelo,
        "chat": chat,
        "registro": {"ok": True, "arquivo": str(cfg.banco), "consultas": estado.registro.contar()},
        "linhagem": {"ok": cfg.linhagem.exists(), "arquivo": str(cfg.linhagem)},
        "servicos": estado.servicos.situacao() if estado.servicos is not None else None,
    }  # ADR-0018


def citado_pela_v2(gulosa: dict, contexto: list[dict]) -> dict | None:
    """O trecho que a resposta cita, lido com a mesma regra da V2 (`responder.citado`, congelado): só "T2" ou "[T2]".
    Antes, o painel tinha uma leitura própria, que aceitava "[[T1]]" (a V2 o barra) e quebrava com "T²"."""
    return citado({"citacao": gulosa.get("citacao") or ""}, contexto)


def detalhe(estado, linha: dict) -> dict:
    """Uma consulta do registro, com o que o painel precisa para mostrá-la passo a passo: cada trecho do contexto
    com o rótulo, o texto e o papel (achada pela busca ou vizinha), e a frase do trecho citado com o valor."""
    d = linha["detalhes"]
    busca = d.get("busca") or []
    achadas = busca[: estado.cfg.k]
    gulosa = d.get("gulosa") or {}
    tipo = d.get("tipo")
    contexto = []
    for k, uid in enumerate(d.get("contexto") or [], 1):
        u = estado.indice.unidades[estado.indice.pos[uid]] if uid in estado.indice.pos else None
        if u is None:
            contexto.append({"rotulo": f"T{k}", "id": uid, "ausente": True})
            continue
        contexto.append(
            {
                "rotulo": f"T{k}",
                "id": uid,
                "fonte": u["fonte"],
                "nome_fonte": u["nome_fonte"],
                "secao": u["secao"],
                "titulo": u["titulo"],
                "conteudo": base.conteudo(u),
                "papel": ("achada" if uid in achadas else "vizinha") if busca else None,
                "pos_busca": busca.index(uid) + 1 if uid in busca else None,
            }
        )
    citado = citado_pela_v2(gulosa, contexto)  # o mesmo critério da V2: "[[T1]]" e "T²" não citam nada
    if citado and gulosa.get("resposta") and not citado.get("ausente"):
        u = estado.indice.unidades[estado.indice.pos[citado["id"]]]
        citado = {**citado, "frase": frase_com_valor(u, gulosa["resposta"], tipo) if tipo else None}
    return {
        **{c: linha.get(c) for c in COLUNAS},
        "tipo": tipo,
        "gulosa": gulosa,
        "controles": d.get("controles") or {},
        "explicacao": d.get("explicacao"),
        "texto": d.get("texto"),
        "busca": busca,
        "contexto": contexto,
        "citado": citado,
        "barrado": None if linha["entregou"] else gulosa.get("resposta"),
        "diagnostico": None if linha["entregou"] else diagnostico.sugerir_motivo(linha.get("motivo")),
        # TCC 20: todas as violações da validação, cada uma com a sugestão, as que bloqueiam primeiro
        "diagnosticos": []
        if linha["entregou"]
        else diagnostico.sugerir_violacoes(((d.get("controles") or {}).get("validacao") or {}).get("violacoes") or []),
    }


def registrar(app, estado, exigir_chave) -> None:
    """Acrescenta a página, os arquivos dela e as rotas de dados ao app da API."""
    sessoes = Sessoes()
    estado.sessoes = sessoes
    estado.iniciado_em = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    if os.environ.get("LASTREA_PAINEL_LINK"):  # o link de uso único do passo 3
        sessoes.aceitar_link(os.environ["LASTREA_PAINEL_LINK"])
    controles_por_variante = {v.id: v.controles for v in VARIANTES}
    cache_linhagem: dict = {}
    cache_dados: dict = {}
    armazenamento = ArmazenamentoLocal(estado.cfg.dados)

    def ator(quem: dict) -> str:
        return quem.get("email") or quem.get("nome") or quem.get("como") or "?"

    def marca_dos_dados() -> tuple:
        """O tamanho e a data de cada arquivo das camadas: se um mudar (ou sumir), as verificações são refeitas na
        hora, sem esperar os 60 s do cache."""
        marcas = []
        for pasta in (
            "bronze/manifesto.jsonl",
            "silver/unidades.jsonl",
            "gold/unidades.jsonl",
            "gold/quarentena.jsonl",
            "gold/indice.json",
            "gold/embeddings.npy",
        ):
            try:
                s = (armazenamento.dados / pasta).stat()
                marcas.append((pasta, s.st_size, s.st_mtime_ns))
            except OSError:
                marcas.append((pasta, None, None))
        return tuple(marcas)

    def dados_verificados() -> dict:
        """A ficha das fontes e as verificações de dados, refeitas no máximo a cada 60 s (leem ~6 MB). Um dado
        corrompido não derruba a rota: vira uma verificação com ok=False (governanca.verificacoes)."""
        marca = marca_dos_dados()
        if time.time() - cache_dados.get("em", 0) > 60 or cache_dados.get("marca") != marca:
            pol = governanca.politica()
            cache_dados.update(
                em=time.time(),
                marca=marca,
                politica=pol,
                ficha=governanca.ficha_das_fontes(armazenamento, pol),
                verificacoes=governanca.verificacoes(armazenamento, estado.registro),
            )
        return cache_dados

    def avaliacoes() -> list[dict]:
        try:
            return retorno.avaliacoes(estado.cfg.webui_db, estado.registro.textos())
        except Exception as erro:  # banco do chat travado ou de outra versão
            log.warning("não consegui ler as avaliações do chat: %s", erro)
            return []

    def exigir_admin(authorization: str | None = Header(default=None)) -> dict:
        """Só uma sessão aberta pelo POST /admin/entrar. A chave da API não serve aqui (M1)."""
        esquema, _, token = (authorization or "").partition(" ")
        token = token.strip()
        if esquema.lower() == "bearer" and token:
            sessao = sessoes.conferir(token)
            if sessao:
                return {**sessao, "token": token}
        raise HTTPException(
            401,
            "entre no painel primeiro (POST /admin/entrar): conta de administrador do chat, chave da API ou link",
            headers={"WWW-Authenticate": "Bearer"},
        )

    def exigir_escrita(quem: dict = Depends(exigir_admin)) -> dict:
        """As ações que mudam alguma coisa: não para a sessão só de leitura do link público (read_only.py)."""
        if quem.get("papel") == "leitor":
            raise HTTPException(
                403, "o painel está no modo só de leitura (o link público): nada pode ser mudado por aqui"
            )
        return quem

    def exigir_admin_ou_chave(authorization: str | None = Header(default=None)) -> dict:
        """Uma sessão ou a chave da API (um programa de fora não entra no painel): o aviso de fonte revisada."""
        esquema, _, token = (authorization or "").partition(" ")
        if esquema.lower() == "bearer" and confere(token.strip(), estado.cfg.chave_api_sha256):
            return {"nome": "chave da API", "email": None, "como": "chave"}
        return exigir_admin(authorization)

    @app.middleware("http")
    async def so_leitura(request: Request, chamar):
        """Para a sessão só de leitura: cada resposta JSON do /admin sai sem e-mails nem nomes (leitura.mascarar). A
        linhagem fica de fora: só tem as perguntas do gabarito, e é grande."""
        resposta = await chamar(request)
        caminho = request.url.path
        if not caminho.startswith("/admin/") or caminho in ("/admin/linhagem", "/admin/entrar"):
            return resposta
        esquema, _, token = request.headers.get("authorization", "").partition(" ")
        sessao = sessoes.conferir(token.strip()) if esquema.lower() == "bearer" else None
        if not sessao or sessao.get("papel") != "leitor" or "json" not in resposta.headers.get("content-type", ""):
            return resposta
        corpo = b"".join([pedaco async for pedaco in resposta.body_iterator])
        cabecalhos = {k: v for k, v in resposta.headers.items() if k.lower() not in ("content-length", "content-type")}
        return JSONResponse(leitura.mascarar(json.loads(corpo)), status_code=resposta.status_code, headers=cabecalhos)

    def sem_cache(resposta: Response) -> None:
        resposta.headers["Cache-Control"] = "no-store"  # dados do administrador não ficam no cache

    @app.get("/admin", response_class=HTMLResponse)
    def pagina():
        return HTMLResponse(
            (ESTATICO / "panel.html").read_text(encoding="utf-8"), headers={**SEGURANCA, "Cache-Control": "no-cache"}
        )

    @app.get("/admin/estatico/{nome}")
    def estatico(nome: str):
        if nome not in ARQUIVOS:  # só os arquivos da lista: nada de ../
            raise HTTPException(404, "arquivo desconhecido")
        return FileResponse(
            ESTATICO / nome, media_type=ARQUIVOS[nome], headers={**SEGURANCA, "Cache-Control": "no-cache"}
        )

    @app.get("/admin/fluxo", response_class=HTMLResponse)
    def pagina_fluxo():  # pública como a /admin: os dados pedem a sessão
        return HTMLResponse(
            (ESTATICO / "flow_3d.html").read_text(encoding="utf-8"), headers={**SEGURANCA, "Cache-Control": "no-cache"}
        )

    @app.post("/admin/entrar")
    async def entrar(request: Request):
        try:
            corpo = await request.json()
        except ValueError:
            corpo = None
        if not isinstance(corpo, dict):
            return JSONResponse({"erro": 'mande {"email", "senha"}, {"chave"} ou {"link"}'}, 400)
        quem_tenta = (
            "link"
            if corpo.get("link")
            else "chave"
            if corpo.get("chave")
            else "leitura"
            if corpo.get("leitura")
            else str(corpo.get("email", "")).strip().lower()[:200]
        )
        espera = sessoes.travado(quem_tenta)
        if espera > 0:
            return JSONResponse(
                {"erro": f"muitas tentativas erradas: espere {int(espera) + 1} s e tente de novo"},
                429,
                headers={"Retry-After": str(int(espera) + 1)},
            )
        if corpo.get("leitura"):  # o link público, só de leitura (read_only.py)
            if leitura.conferir(estado.cfg.banco.parent, str(corpo["leitura"])):
                sessoes.acertou(quem_tenta)
                estado.registro.auditar("link de leitura", "entrada")
                return sessoes.criar(
                    {"nome": "visitante (só leitura)", "email": None, "como": "leitura", "papel": "leitor"}
                )
            sessoes.errou(quem_tenta)
            return JSONResponse(
                {"erro": "este link de leitura venceu ou não é mais válido: peça um novo a quem o enviou"}, 401
            )
        if corpo.get("link"):
            if sessoes.usar_link(str(corpo["link"])):
                sessoes.acertou(quem_tenta)
                estado.registro.auditar("link do iniciar", "entrada")
                return sessoes.criar({"nome": "administrador", "email": None, "como": "link do iniciar"})
            sessoes.errou(quem_tenta)
            return JSONResponse({"erro": "este link de entrada já foi usado ou venceu: entre com a sua conta"}, 401)
        if corpo.get("chave"):
            if confere(str(corpo["chave"]).strip(), estado.cfg.chave_api_sha256):
                sessoes.acertou(quem_tenta)
                estado.registro.auditar("chave da API", "entrada")
                return sessoes.criar({"nome": "chave da API", "email": None, "como": "chave"})
            sessoes.errou(quem_tenta)
            return JSONResponse({"erro": "chave errada (é a OPENAI_API_KEY do .env.chat)"}, 401)
        if str(corpo.get("email", "")).strip().lower() == CONTA_SEM_LOGIN:  # a senha dela é pública (open_webui.py)
            sessoes.errou(quem_tenta)
            estado.registro.auditar(
                CONTA_SEM_LOGIN, "entrada_recusada", None, {"motivo": "a conta automática do chat sem login"}
            )
            return JSONResponse(
                {
                    "erro": "a conta automática do chat sem login (senha pública) não entra no painel: entre "
                    "com a conta de administrador do chat, o link que o start.py abre ou a chave da API"
                },
                403,
            )
        if not estado.cfg.webui_db.exists():
            return JSONResponse(
                {
                    "erro": f"o banco do chat não está em {estado.cfg.webui_db} (o chat nunca foi aberto "
                    "neste computador, ou roda no Docker): entre com a chave da API"
                },
                503,
            )
        try:
            conta = await asyncio.to_thread(
                contas_do_chat.conferir, estado.cfg.webui_db, str(corpo.get("email", "")), str(corpo.get("senha", ""))
            )
        except contas_do_chat.ErroDeSenha as erro:
            return JSONResponse({"erro": str(erro)}, 503)
        if conta is None:
            sessoes.errou(quem_tenta)
            # só o pseudônimo do que se digitou: às vezes é a senha, escrita no campo errado (B26)
            estado.registro.auditar(
                governanca.pseudonimo(quem_tenta) or "?",
                "entrada_recusada",
                None,
                {"motivo": "e-mail ou senha errados"},
            )
            return JSONResponse({"erro": "e-mail ou senha errados (os mesmos do chat)"}, 401)
        if conta["papel"] != "admin":
            sessoes.errou(quem_tenta)
            estado.registro.auditar(
                conta["email"], "entrada_recusada", None, {"motivo": "conta sem papel de administrador"}
            )
            return JSONResponse({"erro": "esta conta do chat não é de administrador"}, 403)
        sessoes.acertou(quem_tenta)
        log.info("painel: entrada de %s", governanca.pseudonimo(conta["email"]))
        estado.registro.auditar(conta["email"], "entrada")
        return sessoes.criar({"nome": conta["nome"], "email": conta["email"], "como": "conta do chat"})

    @app.post("/admin/sair")
    def sair(quem: dict = Depends(exigir_admin)):
        if quem.get("token"):
            sessoes.encerrar(quem["token"])
        return {"ok": True}

    @app.get("/admin/estado")
    def estado_admin(resposta: Response, quem: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        return {
            **estado_do_sistema(estado),
            "quem": {**{c: quem.get(c) for c in ("nome", "email", "como")}, "papel": quem.get("papel") or "admin"},
        }

    @app.get("/admin/fluxo/andamento")
    def fluxo_andamento(resposta: Response, _quem: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        return {**estado.andamento.agora(), "na_fila": estado.na_fila}

    @app.get("/admin/fluxo/analitico")
    def fluxo_analitico(
        resposta: Response,
        consulta: int | None = None,
        pergunta: str | None = None,
        _quem: dict = Depends(exigir_admin),
    ):
        sem_cache(resposta)
        if consulta is not None:
            return {"analitico": analitico.ler(analitico.ARQUIVO(estado.cfg), consulta)}
        if pergunta is None:
            raise HTTPException(400, "diga ?consulta=<número do registro> ou ?pergunta=<id do gabarito>")
        gabarito = {
            q["id"]: q["pergunta"] for q in base.ler_jsonl(estado.cfg.dados / "laboratorio" / "perguntas.jsonl")
        }
        if pergunta not in gabarito:
            raise HTTPException(404, "pergunta desconhecida: use um id do gabarito, como p076")
        return {"analitico": analitico.analisar(gabarito[pergunta], estado.indice, [], embedder=estado.indice.embedder)}

    if estado.servicos is not None:  # ADR-0018: só quando a API foi subida pelo start.py

        @app.post("/admin/servicos/{nome}/{acao}")
        def servico(nome: str, acao: str, quem: dict = Depends(exigir_escrita)):
            try:  # síncrona, numa thread: a troca de modo espera a consulta
                return estado.servicos.agir(nome, acao, ator(quem))
            except KeyError:
                raise HTTPException(404, "ação desconhecida") from None

    @app.get("/admin/componentes")
    async def componentes_admin(resposta: Response, _: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        return await asyncio.to_thread(componentes, estado)

    # TCC 20: o frescor das fontes e o aviso de mudança (o webhook, para a fonte que o ofereça). As quatro fontes de
    # hoje não avisam: a recaptura diária pergunta, com o GET condicional (camadas/recaptura/recapturar.py).
    def recaptura():
        from lastrea.layers.recapture import recapture as recapturar  # noqa: PLC0415 (só quando o painel pede)

        return recapturar

    @app.get("/admin/frescor")
    async def frescor_admin(resposta: Response, _: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        r = await asyncio.to_thread(recaptura)
        return {"fontes": await asyncio.to_thread(r.situacao), "dias_de_frescor": r.DIAS_DE_FRESCOR}

    @app.post("/admin/fontes/{fonte}/avisar", status_code=202)
    def avisar_fonte(fonte: str, _: dict = Depends(exigir_admin_ou_chave)):
        r = recaptura()
        if fonte not in r.manifesto_congelado():
            raise HTTPException(404, f"fonte desconhecida: {fonte}")
        threading.Thread(target=r.executar, kwargs={"so": {fonte}}, daemon=True).start()
        return {
            "aceito": True,
            "fonte": fonte,
            "o_que": "a recaptura desta fonte começou; o resultado vai para "
            "recaptura_fontes e, se algo mudou, as unidades vão para a quarentena",
        }

    @app.get("/admin/metricas")
    def metricas_admin(
        resposta: Response,
        desde: str | None = Query(None, max_length=40),
        fuso: str | None = Query(None, max_length=6),
        _: dict = Depends(exigir_admin),
    ):
        sem_cache(resposta)
        # as métricas são da base do TCC: a Lastrea (automático) (21/11) fica no registro, mas fora delas (uma resposta da
        # internet ou do modelo sozinho contada como "entregue" distorceria o risco e a cobertura)
        linhas = [x for x in estado.registro.todas_com_etapas() if x["variante"] not in LIVRES]
        try:
            if desde:  # o "hoje" do Início: a 0h00 no fuso de quem olha
                linhas = metricas.a_partir(linhas, desde)
            tz = metricas.ler_fuso(fuso) if fuso else UTC  # "por dia": o dia de quem olha (13/11)
        except ValueError as e:
            raise HTTPException(400, str(e)) from None
        return {
            **metricas.calcular(linhas, controles_por_variante, estado.cfg.m, fuso=tz),
            "etapas": observabilidade.tempos_por_etapa(linhas),
        }

    @app.get("/admin/consultas")
    def consultas(
        resposta: Response,
        n: int = Query(50, ge=1, le=500),
        depois_de: int = Query(0, ge=0),
        _: dict = Depends(exigir_admin),
    ):
        sem_cache(resposta)
        linhas = []
        for r in estado.registro.ultimas(n, depois_de):
            gulosa = (r.get("detalhes") or {}).get("gulosa") or {}
            linhas.append(
                {**{c: r.get(c) for c in COLUNAS}, "barrado": None if r["entregou"] else gulosa.get("resposta")}
            )
        return {"consultas": linhas}

    @app.get("/admin/consultas/{ident}")
    def consulta(ident: int, resposta: Response, _: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        linha = estado.registro.uma(ident)
        if linha is None:
            raise HTTPException(404, f"não há consulta {ident} no registro")
        return detalhe(estado, linha)

    @app.get("/admin/consultas/{ident}/prov")
    def consulta_prov(ident: int, resposta: Response, _: dict = Depends(exigir_admin)):
        """O PROV da consulta (22/11): entidades, atividades, agentes e as relações do W3C (lineage/prov.py)."""
        sem_cache(resposta)
        linha = estado.registro.uma(ident)
        if linha is None:
            raise HTTPException(404, f"não há consulta {ident} no registro")
        return prov.da_consulta(linha, detalhe(estado, linha))

    @app.get("/admin/consultas/{ident}/amostras")
    def consulta_amostras(ident: int, resposta: Response, _: dict = Depends(exigir_admin)):
        """As amostras da consistência desta consulta e as contas (22/11; lineage/samples.py)."""
        sem_cache(resposta)
        linha = estado.registro.uma(ident)
        if linha is None:
            raise HTTPException(404, f"não há consulta {ident} no registro")
        return amostras.da_consulta(linha, analitico.ler(analitico.ARQUIVO(estado.cfg), ident), estado.cfg.tau)

    # o Analytics da Linhagem (22/11): o tempo de uma pergunta no experimento, medido (só lê a pasta congelada), e o
    # download de qualquer gráfico em CSV, XLSX ou PDF (observability/export.py)
    tempo_do_experimento = {}

    @app.get("/admin/analytics/tempo")
    def analytics_tempo(_: dict = Depends(exigir_admin)):
        if "t" not in tempo_do_experimento:
            tempo_do_experimento["t"] = tempos.do_experimento(
                Path(estado.cfg.codigo) / "dados" / "bronze" / "respostas.jsonl"
            )
        return tempo_do_experimento["t"]

    # os modelos de cada papel (22/11, decisão do Daniel; serving/models/roles.py): quem responde, quem gera as
    # perguntas de um estudo e quem confere o gabarito. Trocar quem responde remonta a chamada ao modelo (como a troca
    # de modo), e cada consulta grava o nome do modelo que a respondeu
    def instalados() -> list[str]:
        if not rede.atende(estado.cfg.ollama):  # desligado: nenhum, em 0,5 s (lastrea/rede.py)
            return []
        try:
            with urllib.request.urlopen(f"{estado.cfg.ollama}/api/tags", timeout=3) as r:
                return sorted({m.get("name") for m in json.loads(r.read()).get("models", []) if m.get("name")})
        except (OSError, ValueError, AttributeError):
            return []

    def situacao_dos_papeis(ja_instalados: list[str] | None = None) -> dict:
        """Com `ja_instalados`, não pergunta ao Ollama de novo: no Windows, cada pergunta a um Ollama desligado leva
        ~2 s (23/11), e a troca já perguntou para validar."""
        atuais = papeis.ler(papeis.ARQUIVO(estado.cfg))
        return {
            "papeis": atuais,
            "conhecidos": list(papeis.CONHECIDOS),
            "instalados": instalados() if ja_instalados is None else ja_instalados,
            "do_experimento": papeis.DO_EXPERIMENTO,
            "fora_do_experimento": atuais["responder"] != papeis.DO_EXPERIMENTO,
        }

    @app.get("/admin/modelos")
    def modelos_get(resposta: Response, _: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        return situacao_dos_papeis()

    @app.post("/admin/modelos")
    async def modelos_post(request: Request, quem: dict = Depends(exigir_escrita)):
        try:
            corpo = await request.json()
        except ValueError:
            corpo = None
        if not isinstance(corpo, dict):
            return JSONResponse({"erro": "mande um JSON: {papel, modelo}"}, 400)
        papel, modelo = corpo.get("papel"), corpo.get("modelo")
        ha = await asyncio.to_thread(instalados)
        if modelo not in ha and modelo not in papeis.CONHECIDOS:
            return JSONResponse(
                {"erro": f"o modelo {modelo!r} não está instalado no Ollama (ollama pull {modelo})"}, 400
            )
        try:
            papeis.gravar(papeis.ARQUIVO(estado.cfg), papel, modelo)
        except ValueError as erro:
            return JSONResponse({"erro": str(erro)}, 400)
        if papel == "responder" and modelo != estado.cfg.modelo:
            cfg = dataclasses.replace(estado.cfg, modelo=modelo)
            with estado.trava:  # espera a consulta em andamento terminar
                estado.cfg = cfg
                if estado.modo != "reprodução":
                    estado.chamar = analitico.montar_chamada(cfg)
                    estado.conversar = ollama.montar_conversa(cfg)
        estado.registro.auditar(ator(quem), "modelo_do_papel", papel, {"modelo": modelo})
        return situacao_dos_papeis(ha)

    # as Rodadas (23/11, doc 38c): uma etapa de estudo começa por aqui e termina sozinha (operations/rounds.py). O
    # painel só escolhe a etapa pelo nome: o comando vem da lista fechada do executor
    from lastrea.operations import rounds as rodadas  # noqa: PLC0415

    @app.get("/admin/rodadas")
    def rodadas_get(resposta: Response, _: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        banco = rodadas.Banco()
        atual = banco.rodando()
        return {"etapas": rodadas.situacao(banco), "rodando": atual and {"n": atual["n"], "etapa": atual["etapa"]}}

    @app.post("/admin/rodadas/{etapa}")
    def rodadas_iniciar(etapa: str, quem: dict = Depends(exigir_escrita)):
        if etapa not in rodadas.CATALOGO:
            return JSONResponse({"erro": f"não há a etapa {etapa!r}: só as da lista"}, 404)
        try:
            n = rodadas.iniciar(etapa, ator(quem))
        except rodadas.Ocupado as erro:
            return JSONResponse({"erro": f"{erro}: espere ela terminar ou cancele"}, 409)
        estado.registro.auditar(ator(quem), "rodada_iniciada", etapa, {"n": n})
        return {"n": n}

    @app.post("/admin/rodadas/cancelar/{n}")
    def rodadas_cancelar(n: int, quem: dict = Depends(exigir_escrita)):
        try:
            final = rodadas.cancelar(n)
        except KeyError:
            return JSONResponse({"erro": f"não há a rodada {n}"}, 404)
        estado.registro.auditar(ator(quem), "rodada_cancelada", final["etapa"], {"n": n})
        return {"n": n, "estado": final["estado"]}

    # o console SQL (22/11): as tabelas Delta do lakehouse local, só para consultar (layers/lakehouse/console.py). O
    # DuckDB é importado só aqui: se ele não carregar (no Windows, o Controle Inteligente de Aplicativos já bloqueou a
    # DLL de uma versão nova), o console avisa, e o resto da API segue no ar
    def console_sql():
        try:
            from lastrea.layers.lakehouse import console  # noqa: PLC0415

            return console
        except Exception as erro:  # noqa: BLE001 (ImportError, ou a DLL recusada pelo Windows)
            raise HTTPException(
                503, f"o console SQL precisa do DuckDB e do deltalake, que não carregaram: {erro}"
            ) from None

    @app.get("/admin/sql/tabelas")
    def sql_tabelas(_: dict = Depends(exigir_admin)):
        c = console_sql()
        return {"tabelas": c.tabelas(*c.pastas())}

    @app.post("/admin/sql")
    async def sql_consultar(request: Request, _: dict = Depends(exigir_admin)):
        c = console_sql()
        try:
            corpo = await request.json()
        except ValueError:
            corpo = None
        if not isinstance(corpo, dict):
            return JSONResponse({"erro": "mande um JSON: {consulta, versao}"}, 400)
        versao = corpo.get("versao")
        if versao is not None and (not isinstance(versao, int) or isinstance(versao, bool) or versao < 0):
            return JSONResponse({"erro": "a versão é um número inteiro, a partir de 0"}, 400)
        try:
            return await asyncio.to_thread(c.consultar, str(corpo.get("consulta") or ""), *c.pastas(), versao)
        except c.SemTabelas as erro:
            return JSONResponse({"erro": str(erro), "sem_tabelas": True}, 409)
        except c.Recusada as erro:
            return JSONResponse({"erro": str(erro)}, 400)

    @app.post("/admin/sql/exportar")
    async def sql_exportar(quem: dict = Depends(exigir_escrita)):
        c = console_sql()
        contagens = await asyncio.to_thread(c.lh.exportar, c.pastas()[0])
        estado.registro.auditar(ator(quem), "exportar_lakehouse", None, {"tabelas": len(contagens)})
        return {"tabelas": contagens}

    @app.post("/admin/analytics/exportar")
    async def analytics_exportar(request: Request, _: dict = Depends(exigir_admin)):
        try:
            corpo = await request.json()
        except ValueError:
            return JSONResponse({"erro": "mande um JSON: {formato, titulo, colunas, linhas}"}, 400)
        if not isinstance(corpo, dict):
            return JSONResponse({"erro": "mande um JSON: {formato, titulo, colunas, linhas}"}, 400)
        try:
            arquivo, tipo, nome = await asyncio.to_thread(
                exportacao.exportar,
                corpo.get("formato"),
                corpo.get("titulo"),
                corpo.get("colunas"),
                corpo.get("linhas"),
            )
        except ValueError as erro:
            return JSONResponse({"erro": str(erro)}, 400)
        return Response(
            arquivo,
            media_type=tipo,
            headers={"Content-Disposition": f'attachment; filename="{nome}"', "Cache-Control": "no-store"},
        )

    @app.get("/admin/usuarios")
    def usuarios(resposta: Response, _: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        por_email = {
            u["usuario"]: u
            for u in metricas.calcular(estado.registro.todas_leves(), controles_por_variante, estado.cfg.m)[
                "por_usuario"
            ]
        }
        banco = estado.cfg.webui_db
        try:
            contas = contas_do_chat.contas(banco)
        except contas_do_chat.ErroDeSenha as erro:
            return {
                "banco": str(banco),
                "acessivel": False,
                "erro": str(erro),
                "contas": [],
                "sem_conta": list(por_email.values()),
            }
        for c in contas:
            uso = por_email.get(c["email"], {})
            c.update(perguntas=uso.get("n", 0), entregues=uso.get("entregues", 0), ultima_pergunta=uso.get("ultima"))
        emails = {c["email"] for c in contas}
        return {
            "banco": str(banco),
            "acessivel": True,
            "contas": contas,
            "sem_conta": [u for e, u in por_email.items() if e not in emails],
        }

    @app.post("/admin/usuarios/senha-provisoria")
    async def senha_provisoria(request: Request, quem: dict = Depends(exigir_escrita)):
        try:
            corpo = await request.json()
        except ValueError:
            corpo = None
        email = str((corpo or {}).get("email", "")).strip().lower() if isinstance(corpo, dict) else ""
        if not email:
            return JSONResponse({"erro": 'mande {"email": "..."}'}, 400)
        try:
            papel = next(
                (
                    c["papel"]
                    for c in await asyncio.to_thread(contas_do_chat.contas, estado.cfg.webui_db)
                    if c["email"] == email
                ),
                None,
            )
        except contas_do_chat.ErroDeSenha as erro:
            return JSONResponse({"erro": str(erro)}, 400)
        if papel == "admin":  # M1: quem tem o painel não troca a do administrador
            return JSONResponse(
                {
                    "erro": "a senha de uma conta de administrador não se troca pelo painel: no terminal, "
                    "python -m lastrea.governance.access.password"
                },
                403,
            )
        nova = contas_do_chat.gerar_provisoria()
        try:
            copia = await asyncio.to_thread(contas_do_chat.redefinir, estado.cfg.webui_db, email, nova)
        except contas_do_chat.ErroDeSenha as erro:
            return JSONResponse({"erro": str(erro)}, 400)
        log.info("painel: senha provisória gerada para %s", governanca.pseudonimo(email))
        estado.registro.auditar(ator(quem), "senha_provisoria", email)
        return JSONResponse({"email": email, "senha": nova, "copia": str(copia)}, headers={"Cache-Control": "no-store"})

    @app.get("/admin/linhagem")
    def linhagem(request: Request, _: dict = Depends(exigir_admin)):
        arquivo = estado.cfg.linhagem
        if not arquivo.exists():
            return JSONResponse({"erro": f"não achei {arquivo}: rode python lineage/export_lineage.py"}, 404)
        marca = (arquivo.stat().st_mtime_ns, arquivo.stat().st_size)
        if cache_linhagem.get("marca") != marca:  # lido e comprimido uma vez (1,3 MB viram ~0,2 MB)
            cru = arquivo.read_bytes()
            cache_linhagem.update(marca=marca, cru=cru, gz=gzip.compress(cru, 6))
        cabecalhos = {"Cache-Control": "no-store", "Vary": "Accept-Encoding"}
        if "gzip" in request.headers.get("accept-encoding", ""):
            return Response(
                cache_linhagem["gz"], media_type="application/json", headers={**cabecalhos, "Content-Encoding": "gzip"}
            )
        return Response(cache_linhagem["cru"], media_type="application/json", headers=cabecalhos)

    # ------------------------------------------------------------------ observabilidade e governança (23/10)
    @app.get("/admin/saude")
    async def saude_admin(resposta: Response, _: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        dados = await asyncio.to_thread(dados_verificados)
        comp = await asyncio.to_thread(componentes, estado)
        lista = await asyncio.to_thread(avaliacoes)
        pol = dados["politica"]
        limite = governanca.limite_da_retencao(pol)
        leves, passaram, total = await asyncio.to_thread(
            lambda: (estado.registro.todas_leves(), estado.registro.contar_antes(limite), estado.registro.contar())
        )
        alertas = observabilidade.alertas(leves, comp, dados["ficha"], dados["verificacoes"], lista, pol)
        return {
            "alertas": [{**a, "diagnostico": diagnostico.sugerir_alerta(a)} for a in alertas],
            "verificacoes": [{**v, "diagnostico": diagnostico.sugerir_verificacao(v)} for v in dados["verificacoes"]],
            "falhas_em_ordem": diagnostico.priorizar_verificacoes(dados["verificacoes"]),  # TCC 20
            "ficha": dados["ficha"],
            "retencao": {
                "dias": pol["registro_de_consultas"]["retencao_dias"],
                "antes_de": limite,
                "passaram": passaram,
                "total": total,
            },
            "politica": {
                c: pol[c]
                for c in (
                    "versao",
                    "atualizada_em",
                    "curadoria",
                    "registro_de_consultas",
                    "eventos",
                    "auditoria",
                    "alertas",
                )
            },
            "eventos": {"arquivo": str(estado.cfg.eventos), "existe": estado.cfg.eventos.exists()},
        }

    @app.get("/admin/avaliacoes")
    async def avaliacoes_admin(resposta: Response, _: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        return retorno.resumo(await asyncio.to_thread(avaliacoes))

    @app.get("/admin/auditoria")
    def auditoria(resposta: Response, n: int = Query(100, ge=1, le=1000), _: dict = Depends(exigir_admin)):
        sem_cache(resposta)
        return {"acoes": estado.registro.auditoria(n)}

    async def email_do_pedido(request: Request) -> tuple[str, dict]:
        try:
            corpo = await request.json()
        except ValueError:
            corpo = None
        corpo = corpo if isinstance(corpo, dict) else {}
        return str(corpo.get("email", "")).strip().lower(), corpo

    @app.post("/admin/usuarios/exportar")
    async def exportar(request: Request, quem: dict = Depends(exigir_escrita)):
        email, _ = await email_do_pedido(request)
        if not email:
            return JSONResponse({"erro": 'mande {"email": "..."}'}, 400)
        saida = await asyncio.to_thread(governanca.exportar_titular, estado.registro, email, ator(quem))
        return JSONResponse(saida, headers={"Cache-Control": "no-store"})

    @app.post("/admin/usuarios/apagar")
    async def apagar(request: Request, quem: dict = Depends(exigir_escrita)):
        email, corpo = await email_do_pedido(request)
        if not email:
            return JSONResponse({"erro": 'mande {"email": "...", "confirmar": true}'}, 400)
        # sem a confirmação explícita (confirmar: true), só conta
        return await asyncio.to_thread(
            governanca.apagar_titular, estado.registro, email, ator(quem), corpo.get("confirmar") is True
        )

    @app.post("/admin/retencao")
    async def retencao(request: Request, quem: dict = Depends(exigir_escrita)):
        _, corpo = await email_do_pedido(request)
        return await asyncio.to_thread(
            governanca.aplicar_retencao,
            estado.registro,
            governanca.politica(),
            ator(quem),
            corpo.get("aplicar") is True,
        )
