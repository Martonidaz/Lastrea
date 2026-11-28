"""A vitrine: o que fica atrás do link público do painel. É um repasse pequeno (porta 8010) entre o túnel da internet
e a API (127.0.0.1:8000), que deixa passar SÓ o que o painel de leitura usa:

  GET  /admin, /admin/estatico/panel.js e .css     a página
  GET  /admin/estado, componentes, metricas, consultas, consultas/N, usuarios, linhagem, saude, avaliacoes,
       auditoria                                    os dados (a API os devolve sem e-mails: admin_panel/read_only.py)
  POST /admin/entrar  com {"leitura": código}       a entrada, e SÓ com o código de leitura
  POST /admin/sair                                  a saída

Todo o resto recebe 404: a API do chat (/v1), o /perguntar e as ações do administrador (senha,
exportar, apagar, retenção). Mesmo quem soubesse a senha do administrador ou a chave da API não entraria por aqui:
a vitrine recusa qualquer entrada que não seja o código de leitura. É a segunda trava; a primeira é a própria API,
que dá à sessão de leitura o papel "leitor" e recusa as ações com 403 (defesa em profundidade).

Por que um repasse, e não abrir a porta 8000 no túnel: a 8000 também atende o chat (/v1) e a entrada do
administrador. Pela vitrine, a internet só alcança a parte de ler."""

import json
import re

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from starlette.middleware.gzip import GZipMiddleware

API = "http://127.0.0.1:8000"
PORTA = 8010
LEITURA_GET = re.compile(
    r"^/admin(/(estatico/(panel\.(js|css)|tema\.js)|estado|componentes|metricas|consultas(/\d+)?|usuarios|"
    r"linhagem|saude|avaliacoes|auditoria))?$"
)
REPASSA = (
    "content-type",
    "cache-control",
    "content-security-policy",
    "referrer-policy",
    "x-content-type-options",
    "retry-after",
    "vary",
    "www-authenticate",
)


def permitido(metodo: str, caminho: str, corpo: bytes = b"") -> bool:
    """A regra inteira da vitrine, numa função (o teste a confere caso a caso)."""
    if metodo == "GET":
        return bool(LEITURA_GET.match(caminho))
    if metodo == "POST" and caminho == "/admin/sair":
        return True
    if metodo == "POST" and caminho == "/admin/entrar":
        try:
            dados = json.loads(corpo or b"null")
        except ValueError:
            return False
        return isinstance(dados, dict) and set(dados) == {"leitura"} and isinstance(dados["leitura"], str)
    return False


def criar_vitrine(api: str = API, transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    app = FastAPI(title="Lastrea, painel só de leitura", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(GZipMiddleware, minimum_size=1000)  # a linhagem (1,3 MB) vai comprimida pelo túnel
    cliente = httpx.AsyncClient(base_url=api, timeout=120, transport=transport)

    @app.get("/")
    def raiz():
        return RedirectResponse("/admin")

    @app.api_route("/{caminho:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
    async def repassar(caminho: str, request: Request):
        caminho = "/" + caminho
        corpo = await request.body() if request.method == "POST" else b""
        if not permitido(request.method, caminho, corpo):
            if request.method == "POST" and caminho == "/admin/entrar":
                return JSONResponse(
                    {
                        "erro": "pelo link público, só se entra com o link de leitura (o painel completo "
                        "fica só no computador do administrador)"
                    },
                    403,
                )
            return JSONResponse({"erro": "não disponível no painel público"}, 404)
        cabecalhos = {"Accept-Encoding": "identity"}  # a vitrine comprime; a API manda o texto puro
        for nome in ("authorization", "content-type", "accept"):
            if nome in request.headers:
                cabecalhos[nome] = request.headers[nome]
        try:
            r = await cliente.request(
                request.method, caminho, params=request.query_params, content=corpo or None, headers=cabecalhos
            )
        except httpx.HTTPError:
            return JSONResponse(
                {
                    "erro": "a Lastrea não está respondendo agora (o computador dela pode estar "
                    "desligado): tente mais tarde"
                },
                503,
            )
        return Response(
            r.content, status_code=r.status_code, headers={k: v for k, v in r.headers.items() if k.lower() in REPASSA}
        )

    return app
