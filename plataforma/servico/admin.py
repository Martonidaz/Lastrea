"""O painel do administrador, só leitura: o primeiro passo da pendência 22.

Uma página em /admin e dois endpoints que ela consulta, com a mesma chave da API:

  /admin/estado     o que a Lastrea está usando: os parâmetros congelados, as variantes, as buscas e os controles
                    registrados, as camadas (quantas unidades em cada uma e o que ficou na quarentena) e as fontes;
  /admin/consultas  as últimas consultas do registro (o SQLite), com a decisão, o motivo e o valor barrado.

Só leitura de propósito: incluir fontes, mudar camadas ou trocar algoritmos é a etapa seguinte (README da
plataforma, seção 7). A página não guarda nada no servidor: a chave fica só na aba do navegador
(sessionStorage) e vai no cabeçalho Authorization de cada pedido. As perguntas do registro foram digitadas por
usuários: a página as mostra como texto (textContent), nunca como HTML, para que uma pergunta com <script> não
vire código na página do administrador (XSS). Segunda linha de defesa, a política de conteúdo (CSP): o navegador
só roda o script e o estilo que estão no arquivo (conferidos pelo hash SHA-256 de cada um) e só fala com a
própria API; um script injetado, mesmo que escapasse do textContent, não rodaria.
"""
import base64
import hashlib
import re
from pathlib import Path

from fastapi import Depends, Query
from fastapi.responses import HTMLResponse

from ..banco.camadas import ArmazenamentoLocal
from ..configuracao import NOME, VARIANTES

PAGINA = Path(__file__).with_name("admin.html").read_text(encoding="utf-8").replace("{{NOME}}", NOME)


def _hash(bloco: str) -> str:
    """O hash de um bloco <script> ou <style>, no formato da CSP: 'sha256-<base64>'."""
    return "'sha256-" + base64.b64encode(hashlib.sha256(bloco.encode("utf-8")).digest()).decode() + "'"


SCRIPT, ESTILO = (re.search(rf"<{tag}>(.*?)</{tag}>", PAGINA, re.S).group(1) for tag in ("script", "style"))
CABECALHOS = {"Content-Security-Policy": f"default-src 'none'; script-src {_hash(SCRIPT)}; style-src {_hash(ESTILO)}; "
                                         "connect-src 'self'; base-uri 'none'; form-action 'none'; "
                                         "frame-ancestors 'none'",
              "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff"}
COLUNAS = ("em", "usuario", "variante", "pergunta", "entregou", "resposta", "citacao", "motivo", "s", "chamadas",
           "segundos")


def estado_do_sistema(estado) -> dict:
    """Tudo o que o painel mostra sobre a configuração, lido da configuração e dos registros da gold. A silver
    é a soma: a gold reparte cada unidade da silver entre publicada e quarentena (a reconciliação do base.py)."""
    armazenamento = ArmazenamentoLocal(estado.cfg.dados)
    publicadas, quarentena = armazenamento.indice_info()["unidades"], armazenamento.quarentena()
    return {
        "sistema": NOME,
        "modo": estado.modo,
        "parametros": {"modelo": estado.cfg.modelo, "embeddings": estado.cfg.embed, "tau": estado.cfg.tau,
                       "amostras": estado.cfg.m, "trechos": estado.cfg.k, "so_cpu": estado.cfg.so_cpu},
        "variantes": [{"id": v.id, "nome": v.nome, "busca": v.recuperador, "controles": list(v.controles)}
                      for v in VARIANTES],
        "buscas": {nome: r.descricao for nome, r in estado.recuperadores.items()},
        "controles": {nome: c.descricao for nome, c in estado.controles.items()},
        "camadas": {"fontes": len(estado.fontes), "unidades": publicadas + len(quarentena),
                    "publicadas": publicadas, "quarentena": len(quarentena)},
        "quarentena": [{"id": u.get("id"), "motivo": u.get("motivo")} for u in quarentena],
        "fontes": estado.fontes,
    }


def registrar(app, estado, exigir_chave) -> None:
    """Acrescenta a página e os dois endpoints ao app da API."""

    @app.get("/admin", response_class=HTMLResponse)
    def pagina():
        return HTMLResponse(PAGINA, headers=CABECALHOS)

    @app.get("/admin/estado", dependencies=[Depends(exigir_chave)])
    def estado_admin():
        return estado_do_sistema(estado)

    @app.get("/admin/consultas", dependencies=[Depends(exigir_chave)])
    def consultas(n: int = Query(50, ge=1, le=500)):
        linhas = []
        for r in estado.registro.ultimas(n):
            gulosa = (r.get("detalhes") or {}).get("gulosa") or {}
            linhas.append({**{c: r.get(c) for c in COLUNAS},
                           "barrado": None if r["entregou"] else gulosa.get("resposta")})
        return {"consultas": linhas}
