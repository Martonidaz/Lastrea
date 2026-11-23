"""O painel do administrador num navegador de verdade (Chromium, pelo Playwright), sem Ollama e sem rede.

    python tests/test_panel_browser.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; ~30 s)

Opcional: precisa do Playwright com o Chromium (pip install playwright; python -m playwright install chromium).
Sem eles, o teste avisa que foi pulado e termina em "tudo ok"; o lastrea/tests/test_system.py já confere os dados
do painel pela API. Aqui se confere o que só um navegador mostra:

  1. a página abre sem nenhum erro no console e sem nenhuma violação da política de conteúdo (CSP);
  2. a entrada pela conta de administrador do chat e pelo link de uso único do start.py;
  3. cada parte desenha o que deve: a visão geral, o fluxo (e uma consulta passo a passo, pelo teclado), as
     consultas, os usuários (e a senha provisória, com a confirmação), a governança (os alertas, a ficha das fontes,
     as verificações, exportar e apagar os dados de uma pessoa com confirmação, a trilha de auditoria, as métricas),
     a linhagem, as fontes, o passo a passo do experimento, o resultado e as conferências;
  4. XSS: uma pergunta, um valor e um nome com HTML aparecem como texto, e nenhum elemento é criado a partir deles.

Com LASTREA_TELAS=<pasta>, grava as telas (claro e escuro, computador e celular) nessa pasta, para olhar.
"""
import contextlib
import hashlib
import json
import os
import re
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
try:
    # Para esperar, só `expect` e seletores, nunca wait_for_function("..."): ele avalia o texto com eval a cada
    # tentativa, e a CSP do painel (sem 'unsafe-eval') o barra, como barraria um script injetado.
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    print("navegador: pulada (sem o Playwright: pip install playwright e python -m playwright install chromium)")
    print("tudo ok")
    sys.exit(0)

import bcrypt  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="painel-navegador-"))
CHAVE = "tcc-chave-do-teste-do-navegador"
LINK = "link-de-uso-unico-do-teste"
os.environ.update({"LASTREA_BANCO": str(TMP / "queries.sqlite"), "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
                   "LASTREA_LAKEHOUSE_TABELAS": str(TMP / "tables"), "LASTREA_LAKEHOUSE_HISTORICO": str(TMP / "history"),
                   "LASTREA_OLLAMA": "http://127.0.0.1:9", "LASTREA_PAINEL_LINK": LINK,
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest()})
sys.path.insert(0, str(RAIZ))

import uvicorn  # noqa: E402

from lastrea.api import app as modulo_app  # noqa: E402
from lastrea.configuration import carregar  # noqa: E402

XSS = '<img src=x onerror="window.__xss=1">'
MAL = '<b onmouseover="window.__xss=1">Mallory</b>'
# o painel é produto, não trabalho acadêmico (doc 26): nenhuma citação do texto do TCC na tela
REFERENCIA_AO_TEXTO = re.compile(r"\bTCC\b|Figura \d|Quadro \d|Tabela \d|Equação \d|seção \d")


def sem_referencia_ao_texto(texto, onde):
    achados = REFERENCIA_AO_TEXTO.findall(texto)
    assert not achados, f"{onde} cita o texto do TCC: {sorted(set(achados))}"

# o banco do chat, falso, com o administrador e uma conta de nome malicioso
with contextlib.closing(sqlite3.connect(TMP / "webui.db")) as con, con:
    con.executescript('CREATE TABLE "user" (id VARCHAR, name VARCHAR, email VARCHAR, role VARCHAR, created_at BIGINT, '
                      'last_active_at BIGINT); CREATE TABLE auth (id VARCHAR, email VARCHAR, password TEXT, active BOOLEAN, '
                      'mfa JSON, session_stamp TEXT);')
    for uid, nome, email, papel in (("u1", "Daniel", "admin@exemplo.com", "admin"), ("u2", MAL, "mal@exemplo.com", "user")):
        con.execute('INSERT INTO "user" VALUES (?,?,?,?,?,?)', (uid, nome, email, papel, 1760000000, 1760000000))
        con.execute("INSERT INTO auth VALUES (?,?,?,1,NULL,?)",
                    (uid, email, bcrypt.hashpw(b"senha-do-teste", bcrypt.gensalt(rounds=4)).decode(), "c-" + uid))

# a API de verdade, em modo reprodução, numa porta livre
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
estado = modulo_app.montar_estado(carregar(), reproducao=True)
# ADR-0018: como o start.py sobe, com os serviços; o chat é um dublê (um servidor que responde ao /health) e não há
# Ollama instalado (o painel tem de dizer isso, sem abrir nada)
sys.path.insert(0, str(RAIZ / "lastrea" / "operations"))
import services as servicos  # noqa: E402
DUBLE_CHAT = TMP / "chat_duble.py"
DUBLE_CHAT.write_text("import http.server, sys\nclass H(http.server.BaseHTTPRequestHandler):\n"
                      "    def do_GET(self):\n        self.send_response(200); self.end_headers(); self.wfile.write(b'{}')\n"
                      "    def log_message(self, *a): pass\n"
                      "http.server.HTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()\n", encoding="utf-8")
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA_CHAT = s.getsockname()[1]
estado.servicos = servicos.Servicos(estado, programa_chat=lambda: [sys.executable, str(DUBLE_CHAT), str(PORTA_CHAT)],
                                    url_chat=f"http://127.0.0.1:{PORTA_CHAT}", tem_ollama=lambda: False, espera_chat=20)
servidor = uvicorn.Server(uvicorn.Config(modulo_app.criar_app(estado), host="127.0.0.1", port=PORTA, log_level="warning"))
threading.Thread(target=servidor.run, daemon=True).start()
while not servidor.started:
    time.sleep(0.05)
BASE = f"http://127.0.0.1:{PORTA}"


def perguntar(pergunta, variante, email):
    pedido = urllib.request.Request(f"{BASE}/v1/chat/completions", method="POST", headers={
        "Authorization": f"Bearer {CHAVE}", "Content-Type": "application/json", "X-OpenWebUI-User-Email": email},
        data=json.dumps({"model": variante, "messages": [{"role": "user", "content": pergunta}]}).encode())
    return json.loads(urllib.request.urlopen(pedido, timeout=60).read())["choices"][0]["message"]["content"]


gabarito = {q["id"]: q["pergunta"] for q in map(json.loads, (RAIZ / "lastrea/frozen_experiment/dados/laboratorio/perguntas.jsonl").read_text(encoding="utf-8").splitlines())}
for pid, variante in (("p016", "base-com-controles"), ("p074", "base-com-controles"), ("p076", "base-so-validacao"),
                      ("p007", "base-sem-controles"), ("p012", "base-com-controles")):
    perguntar(gabarito[pid], variante, "admin@exemplo.com")
with contextlib.closing(sqlite3.connect(TMP / "queries.sqlite")) as con, con:   # uma consulta com HTML em tudo
    con.execute("INSERT INTO consultas (em, usuario, variante, pergunta, entregou, resposta, citacao, motivo, s, chamadas, "
                "segundos, detalhes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                ("2026-10-22T12:00:00+00:00", "mal@exemplo.com", "base-com-controles", "Qual " + XSS + "?", 0, None, None,
                 "validacao:sem_ancoragem", None, 1, 1.0, json.dumps({"tipo": "valor", "contexto": [], "busca": [],
                 "controles": {"validacao": {"aprovou": False, "motivo": "sem_ancoragem", "explicacao": XSS}},
                 "gulosa": {"status": "RESPONDE", "resposta": XSS, "citacao": "T9"}, "explicacao": XSS, "texto": XSS})))

TELAS = Path(os.environ["LASTREA_TELAS"]) if os.environ.get("LASTREA_TELAS") else None
# as abas e as sub-abas (doc 27, seção 6.4); a "Fila e recursos" entra na etapa 9
MAPA = {"inicio": ("Início", []),
        "visao": ("Visão geral", []),
        # 22/11 (Daniel): Consultas é uma sub-aba de Dados; as Camadas e os Portões foram para a Linhagem dos dados
        "dados": ("Dados", ["Fontes e frescor", "Consultas", "Console SQL"]),
        "operacao": ("Operação", ["Serviços", "Fila e recursos", "Configuração"]),
        "governanca": ("Governança", ["Usuários e acesso", "Dados pessoais", "Auditoria"]),
        "ajuda": ("Ajuda", [])}


def ir(p, aba, parte=None):
    """Abre a aba e, se ela tiver sub-abas, a sub-aba; espera a parte aparecer. O Fluxo da consulta e a Linhagem dos
    dados (21/11) saíram do menu: abrem pelo endereço, como o Fluxo 3D os abre."""
    p.click(f"#abas button[data-aba={aba}]")
    if parte in ("fluxo-consulta", "fluxo"):
        p.evaluate(f"location.hash = '{parte}'")
        expect(p.locator(f"#parte-{parte}")).to_be_visible()
        expect(p.locator("#voltar-fluxo")).to_be_hidden()          # não veio do Fluxo 3D: sem o botão de voltar
        return
    if parte:
        p.click(f"#subabas button[data-parte={parte}]")
    expect(p.locator(f"#parte-{parte or aba}")).to_be_visible()
    expect(p.locator(f"#abas button[data-aba={aba}]")).to_have_attribute("aria-current", "true")


# 0. o servidor, para a identidade e o Início (etapa 2c do doc 27):
#    - as duas fontes (licença OFL) servidas pela própria API, sem internet, com a licença ao lado;
#    - as contas a partir de uma hora (?desde=, com o fuso de quem olha): o "hoje" do Início. A consulta com HTML é
#      de 22/10, 12h00 em UTC, ou seja, 9h00 em Brasília: "desde 9h00 de Brasília" a inclui, e "desde 9h00min01s",
#      não. O registro grava em UTC; sem o fuso, o dia de quem olha à noite no Brasil viraria o dia seguinte;
#    - a mediana do tempo e o número de pessoas, no todo (o Início mostra os do dia).
def baixar(caminho, token=None):
    pedido = urllib.request.Request(BASE + caminho, headers={"Authorization": f"Bearer {token}"} if token else {})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return r.headers, r.read()


for nome in ("newsreader.woff2", "public_sans.woff2"):
    cabecalho, corpo = baixar(f"/admin/estatico/{nome}")
    assert cabecalho["content-type"] == "font/woff2" and corpo[:4] == b"wOF2", nome
licenca = baixar("/admin/estatico/fonts_ofl.txt")[1].decode("utf-8")
assert "SIL Open Font License" in licenca and "Newsreader" in licenca and "Public Sans" in licenca
TOKEN = json.loads(urllib.request.urlopen(urllib.request.Request(
    f"{BASE}/admin/entrar", method="POST", data=json.dumps({"chave": CHAVE}).encode(),
    headers={"Content-Type": "application/json"}), timeout=30).read())["token"]
tudo = json.loads(baixar("/admin/metricas", TOKEN)[1])
assert tudo["pessoas"] == len(tudo["por_usuario"]) == 2, tudo["por_usuario"]
tempos = sorted(c["segundos"] for c in json.loads(baixar("/admin/consultas?n=500", TOKEN)[1])["consultas"])
assert tudo["segundos_mediana"] == tempos[-(-len(tempos) // 2) - 1], (tudo["segundos_mediana"], tempos)   # o teto de n/2
desde = lambda iso: json.loads(baixar("/admin/metricas?desde=" + urllib.parse.quote(iso), TOKEN)[1])  # noqa: E731
assert desde("2026-10-22T09:00:00-03:00")["total"] == tudo["total"]
assert desde("2026-10-22T09:00:01-03:00")["total"] == tudo["total"] - 1
assert desde("2026-10-22T12:00:01+00:00")["total"] == tudo["total"] - 1      # o mesmo instante, escrito em UTC
assert desde("2026-10-22T09:00:01-03:00")["pessoas"] == 1                     # só o admin perguntou depois
for ruim in ("ontem", "2026-10-22T09:00:00"):                                 # sem o fuso, a hora seria ambígua
    try:
        baixar("/admin/metricas?desde=" + urllib.parse.quote(ruim), TOKEN)
        raise AssertionError(f"aceitou desde={ruim}")
    except urllib.error.HTTPError as e:
        assert e.code == 400, (ruim, e.code)
# 13/11 (P1 do academic/docs/28): "Consultas por dia" no fuso de quem olha (?fuso=, o mesmo "±HH:MM" do fim do ?desde=). Antes,
# o dia era o do texto em UTC, e uma consulta depois das 21h de Brasília caía no dia seguinte. A consulta com HTML
# (22/10, 12h00 em UTC) é de 22/10 em Brasília e de 23/10 num fuso de +12:00 (meia-noite em ponto).
por_dia = lambda fuso: {d["dia"]: d["n"] for d in json.loads(baixar("/admin/metricas?fuso=" + urllib.parse.quote(fuso), TOKEN)[1])["por_dia"]}  # noqa: E731
consultas_em = [c["em"] for c in json.loads(baixar("/admin/consultas?n=500", TOKEN)[1])["consultas"]]
for fuso in ("-03:00", "+12:00"):
    esperado = {}
    for em in consultas_em:                                     # o dia de cada consulta, convertido aqui no teste
        dia = datetime.fromisoformat(em).astimezone(timezone(timedelta(hours=int(fuso[:3])))).date().isoformat()
        esperado[dia] = esperado.get(dia, 0) + 1
    assert por_dia(fuso) == esperado, (fuso, por_dia(fuso), esperado)
assert "2026-10-22" in por_dia("-03:00") and "2026-10-22" not in por_dia("+12:00") and "2026-10-23" in por_dia("+12:00")
for ruim in ("-3", "ontem", "+15:00"):
    try:
        baixar("/admin/metricas?fuso=" + urllib.parse.quote(ruim), TOKEN)
        raise AssertionError(f"aceitou fuso={ruim}")
    except urllib.error.HTTPError as e:
        assert e.code == 400, (ruim, e.code)
HOJE_EM_BRASILIA = datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y")
# a quarentena com o que o painel precisa para uma frase legível (08/11): a fonte, o título e o texto da unidade, e
# não só o código ("FGC:art11") e o motivo ("revogada")
retidas = {q["id"]: q for q in json.loads(baixar("/admin/estado", TOKEN)[1])["quarentena"]}
assert retidas["FGC:art11"] == {"id": "FGC:art11", "motivo": "revogada", "nome_fonte": "Regulamento do FGC",
                                "titulo": "Art. 11", "texto": "Art. 11. [revogado pela Resolução CMN nº 5.279 de 22/01/2026]"}, retidas
assert retidas["B3-TD:s04"]["motivo"] == "curta" and retidas["B3-TD:s04"]["nome_fonte"] == "Tarifas do Tesouro Direto (B3)"

problemas = []
pedidos = []                                                    # os endereços que o painel pediu à API
with sync_playwright() as pw:
    navegador = pw.chromium.launch()

    def nova_pagina(**opcoes):
        if TELAS:                                                 # as telas gravadas em boa resolução (13/11)
            opcoes.setdefault("device_scale_factor", 2)
        pagina = navegador.new_context(**opcoes).new_page()
        pagina.on("request", lambda r: pedidos.append(r.url))
        pagina.on("console", lambda m: problemas.append(f"console: {m.text}") if m.type in ("error", "warning") else None)
        pagina.on("pageerror", lambda e: problemas.append(f"erro: {e}"))
        pagina.on("dialog", lambda d: (problemas.append(f"diálogo: {d.message}"), d.dismiss()))
        return pagina

    # 1. sem entrar: só o formulário. O sistema pede o tema claro, e o painel fica escuro mesmo assim (só escuro, a
    # pedido do Daniel em 08/11); o fuso é o de Brasília, para o "hoje" do Início
    p = nova_pagina(viewport={"width": 1366, "height": 900}, color_scheme="light", timezone_id="America/Sao_Paulo")
    p.goto(f"{BASE}/admin")
    p.wait_for_selector("#entrada:not([hidden])")
    assert p.is_hidden("#app") and "Consultas" not in p.inner_text("body")
    sem_referencia_ao_texto(p.text_content("#entrada"), "a entrada")
    assert "mesma conta" not in p.text_content("#entrada") and "Open WebUI" not in p.text_content("#entrada"), \
        "a entrada não diz de onde vem a conta (08/11)"
    assert p.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(15, 20, 27)", "a entrada também é escura"
    assert p.locator("#entrada svg.medalha").count() == 1
    # o login do chat voltou (22/11): a entrada abre na conta de administrador do chat; a chave da API é a alternativa
    expect(p.locator("#form-conta")).to_be_visible()
    expect(p.locator("#form-chave")).to_be_hidden()
    expect(p.locator("#email")).to_be_focused()
    expect(p.locator("#alternar-entrada")).to_have_text("Entrar com a chave da API")
    p.fill("#email", "admin@exemplo.com")
    p.fill("#senha", "errada")
    p.click("#form-conta button")
    expect(p.locator("#erro-entrada")).to_contain_text("errados")
    p.fill("#senha", "senha-do-teste")
    p.click("#form-conta button")
    p.wait_for_selector("#app:not([hidden])")
    expect(p.locator("#parte-inicio")).to_be_visible()                 # a primeira tela depois da entrada é o Início

    # 1a. a identidade aprovada (doc 27, seção 6.1): o fundo #0F141B com o sistema pedindo o claro; as letras servidas
    # pela própria API (Newsreader nos títulos, Public Sans no resto); e o contraste de cada cor de texto com cada
    # fundo em que ela aparece, pela fórmula da WCAG 2.x: pelo menos 4,5:1.
    assert p.evaluate("matchMedia('(prefers-color-scheme: light)').matches"), "o contexto pede o tema claro"
    assert p.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(15, 20, 27)"
    carregadas = p.evaluate("document.fonts.ready.then(() => [...document.fonts].filter(f => f.status === 'loaded')"
                            ".map(f => f.family.replaceAll('\"', '')))")
    assert {"Newsreader", "Public Sans"} <= set(carregadas), carregadas
    assert p.evaluate("getComputedStyle(document.querySelector('#parte-inicio h1')).fontFamily").startswith("Newsreader")
    assert p.evaluate("getComputedStyle(document.body).fontFamily").startswith('"Public Sans"')

    def luminancia(hexa):
        """A luminância relativa da WCAG: cada canal (0 a 255) vira 0 a 1, sai da curva do sRGB (a "gama") e entra
        com o peso que o olho dá a ele (o verde pesa mais: 0,7152)."""
        canais = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        lineares = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
        return 0.2126 * lineares[0] + 0.7152 * lineares[1] + 0.0722 * lineares[2]

    def contraste(a, b):
        """(a mais clara + 0,05) / (a mais escura + 0,05): de 1:1 (iguais) a 21:1 (preto no branco)."""
        clara, escura = sorted((luminancia(a), luminancia(b)), reverse=True)
        return (clara + 0.05) / (escura + 0.05)

    cor = p.evaluate("""() => { const s = getComputedStyle(document.documentElement), o = {};
        for (const n of ['fundo', 'superficie', 'tela', 'elevado', 'texto', 'texto-2', 'suave', 'acento', 'link',
                         'sobre-acento', 'certo', 'atencao', 'erro']) o[n] = s.getPropertyValue('--' + n).trim().toLowerCase();
        return o; }""")
    assert cor["fundo"] == "#0f141b" and cor["acento"] == "#7aa7ff" and cor["texto"] == "#e8edf3", cor
    for texto in ("texto", "texto-2", "suave", "acento", "link", "certo", "atencao", "erro"):
        for fundo in ("fundo", "superficie", "tela", "elevado"):
            assert contraste(cor[texto], cor[fundo]) >= 4.5, f"{texto} sobre {fundo}: {contraste(cor[texto], cor[fundo]):.2f}:1"
    assert contraste(cor["sobre-acento"], cor["acento"]) >= 4.5, "o texto do botão principal"
    # 13/11 (P3): os livros da estante na cor da situação; o texto deles (#F3F6F9) também com pelo menos 4,5:1
    livro_cor = p.evaluate("""() => { const s = getComputedStyle(document.documentElement), o = {};
        for (const n of ['em-dia', 'revisar', 'vencida', 'sem-regra']) o[n] = s.getPropertyValue('--livro-' + n).trim().toLowerCase();
        return o; }""")
    for n, c in livro_cor.items():
        assert re.fullmatch(r"#[0-9a-f]{6}", c) and contraste("#f3f6f9", c) >= 4.5, f"o livro {n}: {c}"
    print(f"identidade: o pior contraste é {min(contraste(cor[t], cor[f]) for t in ('texto', 'texto-2', 'suave', 'acento', 'link', 'certo', 'atencao', 'erro') for f in ('fundo', 'superficie', 'tela', 'elevado')):.2f}:1")

    # 1b. o cabeçalho (etapa 1 do doc 27): só API, Modelo, Chat e Fila, cada um com o ponto de cor E um ícone (nunca
    # só a cor); o detalhe aparece ao passar o mouse e também com o foco do teclado; sem "ao vivo" e sem rótulos.
    # O "atualizado às" foi para a dica da API. Ele é preenchido depois que as métricas chegam: o expect espera
    # (antes, o teste lia na hora e falhava com a máquina ocupada; reproduzido atrasando /admin/metricas em 1,5 s).
    estados = p.locator("#saude .estado")
    expect(estados).to_have_count(4)
    assert [e.strip() for e in estados.locator(".nome").all_inner_texts()] == ["API", "Modelo", "Chat", "Fila"]
    for i in range(4):
        e = estados.nth(i)
        assert e.evaluate("e => e.tagName") == "BUTTON", "cada estado é um botão de verdade (teclado e leitor de tela)"
        assert e.locator(".ponto").count() == 1 and e.locator(".icone").inner_text().strip() in ("✓", "✗", "!", "–")
        dica = e.get_attribute("aria-describedby")
        assert dica and p.locator(f"#{dica}[role=tooltip]").count() == 1, "a dica é a descrição do botão"
        expect(p.locator(f"#{dica}")).to_be_hidden()
    servico = {n: p.locator(f"#saude .estado[data-servico={n}]") for n in ("api", "modelo", "chat", "fila")}
    assert "ok" in servico["api"].get_attribute("class") and "erro" in servico["chat"].get_attribute("class")
    assert "neutro" in servico["modelo"].get_attribute("class") and "ok" in servico["fila"].get_attribute("class")
    expect(p.locator("#atualizado")).to_have_text(re.compile(r"atualizado às \d\d:\d\d:\d\d"))
    servico["chat"].hover()
    expect(p.locator("#dica-chat")).to_be_visible()
    expect(p.locator("#dica-chat")).to_contain_text("Fora do ar")
    p.keyboard.press("Escape")                                                   # a dica se fecha sem tirar o mouse
    expect(p.locator("#dica-chat")).to_be_hidden()
    p.mouse.move(0, 400)
    servico["fila"].focus()
    expect(p.locator("#dica-fila")).to_be_visible()
    expect(p.locator("#dica-fila")).to_contain_text("ninguém esperando")
    assert "não usado neste modo" in p.text_content("#dica-modelo").lower() and "demonstração" in p.text_content("#dica-modelo")
    # 08/11, 20h47: o próprio estado do Modelo diz que está no modo demonstração (e não só a dica); o oposto se chama
    # "execução" (e não "ao vivo")
    expect(servico["modelo"].locator(".modo")).to_be_visible()
    expect(servico["modelo"].locator(".modo")).to_have_text("demonstração")
    assert "ao vivo" not in p.text_content("#saude")
    topo = p.inner_text(".topo")
    assert p.locator("#ao-vivo").count() == 0 and "ao vivo" not in topo and "Administração" not in topo
    assert "consultas" not in topo, "o número de consultas sai do cabeçalho: está na visão geral"
    sem_referencia_ao_texto(p.text_content(".topo"), "o cabeçalho")
    if TELAS:
        p.screenshot(path=str(TELAS / "0_cabecalho_dica.png"), clip={"x": 0, "y": 0, "width": 1366, "height": 260})
    # o desenho do cabeçalho (doc 27, seção 6.2): o símbolo (a medalha) e o nome à esquerda, levando ao Início; os
    # quatro estados numa cápsula centralizada; à direita, só a inicial da conta, que abre um cartão com o e-mail, o
    # papel e o Sair (no clique e no teclado; o Esc fecha e devolve o foco)
    marca = p.locator("#marca")
    assert marca.evaluate("e => e.tagName") == "BUTTON" and marca.get_attribute("aria-label") == "Lastrea, ir ao Início"
    assert marca.locator("svg.medalha").count() == 1 and "Lastrea" in marca.inner_text()
    assert p.evaluate("getComputedStyle(document.querySelector('#saude')).borderRadius") == "999px", "a cápsula"
    caixa = p.locator("#saude").bounding_box()
    assert abs(caixa["x"] + caixa["width"] / 2 - 683) <= 24, f"a cápsula fora do centro: {caixa}"
    conta = p.locator("#conta")
    assert conta.inner_text().strip() == "D" and conta.get_attribute("aria-label") == "Daniel (admin@exemplo.com): a sua conta"
    expect(conta).to_have_attribute("aria-expanded", "false")
    expect(p.locator("#cartao-conta")).to_be_hidden()
    conta.click()
    expect(conta).to_have_attribute("aria-expanded", "true")
    expect(p.locator("#cartao-conta")).to_be_visible()
    expect(p.locator("#cartao-conta")).to_contain_text("Daniel")
    expect(p.locator("#cartao-conta")).to_contain_text("admin@exemplo.com")
    expect(p.locator("#cartao-conta")).to_contain_text("administrador")
    expect(p.locator("#cartao-conta #sair")).to_be_visible()
    p.keyboard.press("Escape")
    expect(p.locator("#cartao-conta")).to_be_hidden()
    assert p.evaluate("document.activeElement.id") == "conta", "o Esc devolve o foco à inicial"
    assert p.locator("#quem").count() == 0, "o e-mail saiu do cabeçalho: está no cartão da conta"
    assert "python " not in p.text_content("#saude"), "nenhum comando de terminal nas dicas do topo (08/11)"
    marca.focus()

    # 1c. as abas, na horizontal no alto (a barra lateral saiu): a primeira é o Início, com a casa; cada uma tem o
    # ícone e o nome; as sub-abas aparecem só nas abas que têm mais de uma; uma parte visível por vez; cada aba volta
    # à última sub-aba aberta. Os nomes: no Início, à vista; nas outras, só os ícones (o nome fica na dica e no
    # leitor de tela), e o botão "nomes" os mostra; a escolha fica guardada (doc 27, seção 6.2)
    assert p.locator(".trilha").count() == 0, "a barra lateral saiu: as abas ficam no alto"
    assert p.locator("#abas button[data-aba]").evaluate_all("bs => bs.map(b => b.dataset.aba)") == list(MAPA)
    assert "M3 11 12 4l9 7" in p.locator("#abas button[data-aba=inicio] svg").inner_html(), "a casa"
    for aba, (nome, subs) in MAPA.items():
        b = p.locator(f"#abas button[data-aba={aba}]")
        assert b.locator("svg").count() == 1 and b.locator(".rotulo").text_content().strip() == nome, aba
        assert b.get_attribute("aria-label") == nome and b.get_attribute("title") == nome, aba
        b.click()
        expect(b).to_have_attribute("aria-current", "true")
        assert p.locator("#abas button[aria-current=true]").count() == 1
        if subs:
            expect(p.locator("#subabas")).to_be_visible()
            assert [s.strip() for s in p.locator("#subabas button").all_inner_texts()] == subs, aba
            expect(p.locator("#subabas button").first).to_have_attribute("aria-current", "true")
        else:
            expect(p.locator("#subabas")).to_be_hidden()
        assert p.locator("section.parte:visible").count() == 1, aba
    sem_referencia_ao_texto(p.text_content("#abas") + p.text_content("#subabas"), "as abas")
    ir(p, "dados", "consultas")
    expect(p.locator("#parte-fontes")).to_be_hidden()
    expect(p.locator("#subabas button[data-parte=consultas]")).to_have_attribute("aria-current", "true")
    expect(p.locator("#subabas button[data-parte=fontes]")).to_have_attribute("aria-current", "false")
    ir(p, "visao")
    p.click("#abas button[data-aba=dados]")
    expect(p.locator("#parte-consultas")).to_be_visible()                        # voltou à última sub-aba de Dados
    assert p.locator("#abas button[data-aba=consultas], #parte-camadas, #parte-portoes").count() == 0
    ir(p, "inicio")
    expect(p.locator("#abas .rotulo").first).to_be_visible()                     # no Início, com os nomes
    expect(p.locator("#nomes-abas")).to_be_hidden()
    servico["api"].click()                                                        # o estado do topo leva aos serviços
    expect(p.locator("#parte-servicos")).to_be_visible()
    expect(p.locator("#abas button[data-aba=operacao]")).to_have_attribute("aria-current", "true")
    nomes = p.locator("#nomes-abas")
    expect(nomes).to_have_attribute("aria-pressed", "false")                     # fora do Início, só os ícones
    expect(p.locator("#abas .rotulo").first).to_be_hidden()
    if TELAS:
        p.screenshot(path=str(TELAS / "0b_abas_so_icones.png"), clip={"x": 0, "y": 0, "width": 1366, "height": 200})
    nomes.click()
    expect(nomes).to_have_attribute("aria-pressed", "true")
    expect(p.locator("#abas .rotulo").first).to_be_visible()
    p.reload()
    p.wait_for_selector("#app:not([hidden])")
    expect(p.locator("#nomes-abas")).to_have_attribute("aria-pressed", "true")   # guardado
    expect(p.locator("#abas .rotulo").first).to_be_visible()
    expect(p.locator("#parte-servicos")).to_be_visible()                          # e a parte também
    p.click("#nomes-abas")
    expect(p.locator("#abas .rotulo").first).to_be_hidden()
    p.click("#marca")                                                             # o símbolo leva ao Início
    expect(p.locator("#parte-inicio")).to_be_visible()

    # 1d. o Início (doc 27, seção 6.2): a página de relatório, com as consultas de hoje no fuso de quem olha (as 5 do
    # admin; a com HTML é de 22/10). O título conta as consultas e as coisas para conferir; "O que fazer, em ordem"
    # traz os alertas da origem para a entrega, cada um com a ação e os "Detalhes técnicos"; a estante, as quatro
    # fontes (a que pede atenção sobe e ganha uma etiqueta); os números do dia somam o total
    saude = json.loads(baixar("/admin/saude", TOKEN)[1])
    expect(p.locator("#inicio-quando")).to_have_text(re.compile(r"^[a-zçá]+(-feira)?, \d{1,2} de [a-zç]+ de \d{4}, às \d\dh\d\d$"))
    n = len(saude["alertas"])
    coisas = "nada para conferir" if n == 0 else "uma coisa para você conferir" if n == 1 else f"{n} coisas para você conferir"
    expect(p.locator("#inicio-titulo")).to_have_text(f"5 consultas hoje, e {coisas}.")
    expect(p.locator("#inicio-resumo")).to_contain_text("saíram com a fonte")
    itens = p.locator("#inicio-fazer > li")
    expect(itens).to_have_count(n)
    ORDEM = ["fontes", "fluxo", "servicos", "visao", "consultas"]     # da origem para a entrega
    ondes = itens.evaluate_all("ls => ls.map(l => l.dataset.onde)")
    assert ondes == sorted(ondes, key=ORDEM.index), ondes
    chat = itens.filter(has_text="O chat não responde")
    expect(chat).to_have_count(1)
    expect(chat.locator("details summary")).to_have_text("Detalhes técnicos")
    expect(chat.locator("details")).not_to_have_attribute("open", "")
    chat.locator("details summary").click()
    expect(chat.locator("details dl")).to_contain_text("Causa provável")
    # o formato profissional (08/11): o que aconteceu, o impacto e como resolver (verificar de novo); o comando de
    # terminal saiu da tela: o terminal vai ser um console de verdade no painel, numa etapa própria
    expect(chat).to_contain_text("O Open WebUI não respondeu em http://127.0.0.1:3000.")
    expect(chat).to_contain_text("Impacto: os usuários não conseguem enviar perguntas")
    assert p.locator("#parte-inicio .comando").count() == 0 and "Pelo terminal" not in p.inner_text("#parte-inicio"), "o comando saiu da tela (08/11)"
    assert not re.search(r"python |ollama list", p.inner_text("#parte-inicio")), "nenhum comando de terminal na tela, nem na sugestão"
    with p.expect_response(re.compile(r"/admin/componentes")):
        chat.locator("[data-verificar]").click()
    assert not re.search(r"de pé|\bnuma?\b|passo \d", p.inner_text("#parte-inicio")), "termos informais no Início"
    livros = p.locator("#estante .livro")
    expect(livros).to_have_count(len(saude["ficha"]))
    pedem = [f for f in saude["ficha"] if f["situacao"] != "em dia"]
    expect(p.locator("#estante .etiqueta")).to_have_count(len(pedem))
    for f in saude["ficha"]:
        expect(livros.filter(has_text=f["nome"])).to_have_count(1)
    linhas = p.locator("#inicio-numeros tr")
    expect(linhas).to_have_count(5)
    expect(linhas.first).to_have_text(re.compile(r"Consultas, de 1 pessoa\s*5"))
    partes = [int(re.search(r"(\d+)$", linhas.nth(i).inner_text().strip()).group(1)) for i in (1, 2, 3)]
    assert sum(partes) == 5, f"entregues + barradas + sem base = {partes}"
    expect(linhas.nth(4)).to_have_text(re.compile(r"^Tempo por consulta\s*[\d,]+ (s|min)"))
    expect(p.locator("#inicio-continuar a[href='http://127.0.0.1:3000']")).to_have_attribute("rel", "noopener")
    sem_referencia_ao_texto(p.inner_text("#parte-inicio"), "o Início")
    assert "experimento" not in p.inner_text("#parte-inicio").lower()
    assert not re.search(r"gabarito|gulosa", p.inner_text("#parte-inicio"), re.I), "termo de dentro no Início"   # 2e
    # 13/11 (P3, a 2e). Decisões do Daniel: o livro inteiro na cor do estado; o domínio, um campo novo da política de
    # dados, agrupa e filtra a estante. O domínio de cada fonte vem da ficha (/admin/saude)
    assert {f["fonte"]: f["dominio"] for f in saude["ficha"]} == {
        "B3-TD": "Tesouro Direto", "FGC": "Garantia de depósitos", "RFB-IRPF": "Imposto de renda", "TD": "Tesouro Direto"}, saude["ficha"]
    grupos = p.locator("#estante .grupo-dominio")
    assert grupos.locator(".nome-dominio").all_inner_texts() == ["Garantia de depósitos", "Imposto de renda", "Tesouro Direto"]
    expect(grupos.filter(has_text="Tesouro Direto").locator(".livro")).to_have_count(2)
    # a cor é a do estado, sempre com o ícone e a palavra: livros no mesmo estado têm a mesma cor, qualquer que seja a
    # fonte, e estados diferentes têm cores diferentes
    icone = {"em dia": "✓ em dia", "revisar em breve": "! revisar", "vencida": "✕ vencida", "sem regra": "– sem prazo"}
    cores = {}
    for f in saude["ficha"]:
        livro = livros.filter(has_text=f["nome"])
        expect(livro).to_have_attribute("data-situacao", f["situacao"])
        expect(livro.locator(".rodape")).to_contain_text(icone[f["situacao"]])
        cores.setdefault(f["situacao"], set()).add(livro.evaluate("b => getComputedStyle(b).backgroundColor"))
        # o formato de cada fonte e o prazo com o ano quando ele não é o de agora (o IRPF vale até 11/10/2027: sem o
        # ano, "seg 11/10" parecia uma data já passada)
        expect(livro).to_contain_text("PDF" if f["formato"].startswith("pdf") else "página da web")
        a, m, d = f["revisar_ate"].split("-")
        expect(livro.locator(".rodape")).to_contain_text(f"{d}/{m}" + ("" if int(a) == date.today().year else f"/{a}"))
    assert all(len(c) == 1 for c in cores.values()) and len({min(c) for c in cores.values()}) == len(cores), cores
    # filtrar por domínio: os chips da estante; o filtro vale também em Dados › Fontes e fica guardado
    p.locator("#filtro-dominio button", has_text="Tesouro Direto").click()
    expect(p.locator("#filtro-dominio button", has_text="Tesouro Direto")).to_have_attribute("aria-pressed", "true")
    expect(p.locator("#estante .livro:visible")).to_have_count(2)
    ir(p, "dados", "fontes")
    expect(p.locator("#filtro-dominio-fontes button", has_text="Tesouro Direto")).to_have_attribute("aria-pressed", "true")
    expect(p.locator("#cartoes-fontes .fonte:visible")).to_have_count(2)
    expect(p.locator("#ficha-fontes tbody tr:visible")).to_have_count(2)
    p.locator("#filtro-dominio-fontes button", has_text="Todos").click()
    expect(p.locator("#cartoes-fontes .fonte:visible")).to_have_count(4)
    ir(p, "inicio")
    expect(p.locator("#estante .livro:visible")).to_have_count(4)
    # as seções recolhem pelo título (a escolha fica guardada) e o título fica preso abaixo do topo ao rolar
    secoes = p.locator("#parte-inicio details.secao")
    expect(secoes).to_have_count(3)
    expect(p.locator("#parte-inicio details.secao[open]")).to_have_count(3)
    estante = p.locator("#secao-estante")
    estante.evaluate("d => window.scrollTo(0, d.getBoundingClientRect().top + window.scrollY + 80)")
    alto = p.evaluate("parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--alto'))")
    topo = estante.locator(":scope > summary").evaluate("s => s.getBoundingClientRect().top")
    assert abs(topo - alto) <= 2, f"o título da estante não ficou preso abaixo do topo ({topo} px, o topo tem {alto} px)"
    p.evaluate("window.scrollTo(0, 0)")
    estante.locator(":scope > summary").click()
    expect(estante).not_to_have_attribute("open", "")
    for _ in range(50):          # o "toggle" chega logo depois do clique: espera a escolha ser guardada antes de recarregar
        if "secao-estante" in (p.evaluate("localStorage.getItem('lastrea:secoes-fechadas')") or ""):
            break
        p.wait_for_timeout(50)
    else:
        raise AssertionError("a seção recolhida não foi guardada")
    p.reload()
    p.wait_for_selector("#app:not([hidden])")
    expect(p.locator("#secao-estante")).not_to_have_attribute("open", "")         # guardada depois de recarregar
    p.locator("#secao-estante > summary").click()
    expect(p.locator("#secao-estante")).to_have_attribute("open", "")
    if TELAS:
        p.evaluate("window.scrollTo(0, 0)")
        p.screenshot(path=str(TELAS / "0c_inicio.png"), full_page=True)
    chat.locator("[data-ir]").click()                                             # a ação leva aonde resolver
    expect(p.locator("#parte-servicos")).to_be_visible()
    ir(p, "inicio")
    p.locator("#estante .livro").first.click()                                    # um livro leva à ficha das fontes
    expect(p.locator("#parte-fontes")).to_be_visible()

    # 2. a visão geral (os serviços foram para Operação › Serviços)
    ir(p, "visao")
    assert p.locator("#parte-visao #componentes").count() == 0
    assert "6" in p.inner_text("#numeros-visao") and p.locator("#grafico-dias svg path.s1").count() >= 1
    # 2a. os números, assertivos (08/11): "Entregues" com o percentual e a divisão do resto, somando 100%; as chamadas
    # ao modelo com a média por consulta e as evitadas explicadas; o tempo de todas as consultas, e não do "artefato"
    numeros = p.inner_text("#numeros-visao")
    assert "artefato" not in numeros.lower() and "curto-circuito" not in numeros, numeros
    entregues = p.locator("#numeros-visao .numero", has_text="Respostas entregues com a fonte").inner_text()
    assert f"{tudo['entregues']} de {tudo['total']} consultas" in entregues, entregues
    assert sum(int(x) for x in re.findall(r"(\d+)%", entregues)) == 100, f"as partes não somam 100%: {entregues}"
    # 08/11, 20h47: as notas enxutas, só o necessário. As chamadas com a média por consulta (inteira); a diferença
    # entre consulta e chamada e as evitadas ficam na dica do cartão e no Fluxo da consulta. O tempo sem "a mediana",
    # com a nota só do modo: "modo demonstração" ou "modo execução"
    chamadas = p.locator("#numeros-visao .numero", has_text="Chamadas ao modelo")
    assert re.fullmatch(r"média de \d+ por consulta", chamadas.locator(".nota").inner_text().strip()), chamadas.inner_text()
    assert "Uma consulta é uma pergunta" in chamadas.get_attribute("title") and "evitadas" in chamadas.get_attribute("title")
    tempo = p.locator("#numeros-visao .numero", has_text="Tempo por consulta")
    expect(tempo).to_have_count(1)
    assert tempo.locator(".r").inner_text().strip() == "Tempo por consulta"
    assert tempo.locator(".nota").inner_text().strip() == "modo demonstração"
    # o título encostado no alerta (uma linha de espaço a menos) e o cartão "Consultas" do tamanho do que mostra
    h2 = p.locator("#parte-visao h2").bounding_box()
    alerta = p.locator("#alertas").bounding_box()
    assert alerta["y"] - (h2["y"] + h2["height"]) <= 12, f"espaço entre o título e o alerta: {alerta['y'] - h2['y'] - h2['height']:.0f} px"
    cartoes = p.locator("#numeros-visao .numero")
    assert cartoes.nth(0).bounding_box()["width"] <= 0.6 * cartoes.nth(1).bounding_box()["width"], "o cartão Consultas largo demais"
    # as barras de cada dia lado a lado, para comparar (08/11): todas partem da mesma linha, e nenhuma "entregues" fica
    # embaixo de uma "não entregues"
    barras = p.locator("#grafico-dias svg path.s1, #grafico-dias svg path.s2").evaluate_all(
        "ps => ps.map(e => { const b = e.getBBox(); return {c: e.getAttribute('class'), x0: b.x, x1: b.x + b.width, fundo: b.y + b.height}; })")
    assert len({round(b["fundo"]) for b in barras}) == 1, f"empilhadas: {barras}"
    assert all(a["x1"] <= b["x0"] or b["x1"] <= a["x0"] for a in barras for b in barras if a["c"] != b["c"]), barras
    # 13/11 (P1): os dias no fuso de quem olha (aqui, Brasília). Todo pedido do resumo leva o fuso; na tabela, as 5
    # consultas feitas agora ficam no dia de hoje em Brasília, mesmo depois das 21h (quando em UTC já é amanhã)
    resumo = [u for u in pedidos if "/admin/metricas" in u and "desde=" not in u]
    assert resumo and all("fuso=-03%3A00" in u for u in resumo), resumo
    linhas_dia = p.locator("#grafico-dias tbody tr").evaluate_all("ts => ts.map(t => [...t.cells].slice(0, 2).map(c => c.textContent))")
    assert ["22/10/2026", "1"] in linhas_dia and [HOJE_EM_BRASILIA, "5"] in linhas_dia, linhas_dia
    # 08/11, terceira rodada: a visão geral enxuta. Sem o subtítulo; o cartão "Consultas" sem a nota; "Respostas
    # entregues com a fonte"; ficam os números, as consultas por dia e a avaliação dos usuários; os cartões de detalhe
    # foram para as suas abas
    assert p.locator("#parte-visao .cabeca-parte p").count() == 0, "o subtítulo da visão geral saiu"
    consultas_ = p.locator("#numeros-visao .numero").first
    assert consultas_.locator(".r").inner_text() == "Consultas" and consultas_.locator(".nota").count() == 0
    assert p.locator("#parte-visao .painel > h3").all_inner_texts() == ["Consultas por dia", "Avaliação dos usuários"]
    for cartao, parte in (("#motivos", "consultas"), ("#tempos", "fila"), ("#etapas", "fila"), ("#fc-etapas", "fluxo-consulta"),
                          ("#verificacoes", "fluxo"), ("#camadas", "fluxo"), ("#cartoes-fontes", "fontes")):
        assert p.locator(f"#parte-{parte} {cartao}").count() == 1, f"{cartao} devia estar em {parte}"
    assert p.locator("#grafico-s, #serving-etapas").count() == 0, "o gráfico da consistência e a lista viraram o fluxograma"
    assert not re.search("[\U0001F44D\U0001F44E]", p.inner_text("#parte-visao")), "emojis na visão geral"
    sem_referencia_ao_texto(p.inner_text("#parte-visao"), "a visão geral")
    expect(p.locator("#alertas .alerta")).to_have_count(1)                      # o chat está fora: um alerta de atenção
    assert "O chat não responde" in p.inner_text("#alertas") and p.locator("#alertas .alerta.atencao").count() == 1
    expect(p.locator("#alertas .alerta")).to_contain_text("Impacto: os usuários não conseguem enviar perguntas")
    assert p.locator("#parte-visao .comando").count() == 0 and "Pelo terminal" not in p.inner_text("#parte-visao"), "o comando saiu da tela (08/11)"
    assert not re.search(r"python |ollama list", p.inner_text("#parte-visao")), "nenhum comando de terminal na tela, nem na sugestão"
    expect(p.locator("#alertas .alerta [data-verificar]")).to_have_count(1)
    assert not re.search(r"de pé|\bnuma?\b|passo \d", p.inner_text("#parte-visao")), "termos informais na visão geral"
    assert "Ninguém avaliou" in p.inner_text("#retorno")
    if TELAS:
        p.screenshot(path=str(TELAS / "1_visao.png"), full_page=True)

    # 2a2. Consultas › Todas: por que não foi entregue, com o motivo de cada barrada e não só o nome do portão (antes,
    # "C · consistência entre amostras" parecia dizer que a consistência foi o problema)
    ir(p, "dados", "consultas")
    expect(p.locator("#parte-consultas .painel > h3", has_text="Por que não foi entregue")).to_have_count(1)
    motivos = p.inner_text("#motivos")
    assert "C · consistência entre amostras" not in motivos and "Barrada na consistência" in motivos, motivos
    assert "Barrada na validação (V3)" in motivos and "Sem base" in motivos, motivos
    colunas = [c.strip() for c in p.locator("#tabela-consultas thead th").all_inner_texts()]
    assert "resposta" in colunas and "valor" not in colunas, colunas                      # 08/11, 20h47

    # 2a3. Operação › Fila e recursos: a fila agora, o tempo e as chamadas por variante e onde o tempo vai
    ir(p, "operacao", "fila")
    expect(p.locator("#fila-agora")).to_contain_text("na fila")
    assert p.locator("#tempos tbody tr").count() == 3
    # 08/11, 20h47: sem o "máximo", e o p90 explicado no próprio cabeçalho (e a mediana também)
    cabecalho = p.inner_text("#tempos thead")
    assert "máximo" not in cabecalho and "9 em cada 10" in cabecalho and "metade" in cabecalho, cabecalho
    # "Onde o tempo vai", refeito: uma barra por variante, com as etapas nomeadas como no Fluxo da consulta e na
    # ordem em que acontecem; no modo demonstração, o aviso de que os tempos só valem no modo execução
    expect(p.locator("#etapas .tempo-variante")).to_have_count(3)
    legenda = p.inner_text("#etapas .legenda")
    posicoes = [legenda.find(n) for n in ("Recuperação", "Geração", "Validações", "Consistência")]
    assert -1 not in posicoes and posicoes == sorted(posicoes), legenda
    # no modo demonstração, a barra fica vazia (os tempos não são do modelo) e cada variante lista as etapas por que
    # passa: a RAG+C+V, as quatro
    assert p.locator("#etapas .tempo-variante").first.locator(".partes-tempo li").count() == 4
    assert not re.search(r"\d+%", p.inner_text("#etapas")), "no modo demonstração, nenhuma porcentagem de tempo"
    expect(p.locator("#etapas")).to_contain_text("modo demonstração")
    expect(p.locator("#etapas")).to_contain_text("modo execução")
    sem_referencia_ao_texto(p.inner_text("#parte-fila"), "a fila e os recursos")

    # 2a4. Consultas › Fluxo da consulta (08/11, 20h47): o fluxograma pedido. Da pergunta ao destino, nesta ordem; a
    # base de conhecimento ao lado da recuperação; o que não existe nesta fase, tracejado e "desligado nesta fase"; as
    # três validações em sequência; o destino em dois, liberada ou retida, cada um com o seu registro
    ir(p, "dados", "fluxo-consulta")
    nos = p.locator("#fc-etapas > li")
    assert nos.evaluate_all("ls => ls.map(l => l.dataset.no)") == [
        "pergunta", "recepcao", "fila", "recuperacao", "contextualizacao", "geracao", "validacoes", "consistencia", "destino"]
    expect(p.locator("#fc-etapas [data-no=recuperacao] [data-no=base]")).to_have_count(1)
    desligados = p.locator("#fc-etapas .desligado")
    expect(desligados).to_have_count(2)                                  # várias máquinas na fila e a base externa
    for i in range(2):
        expect(desligados.nth(i)).to_contain_text("desligado nesta fase")
    portoes = [t.strip()[:2] for t in p.locator("#fc-etapas [data-no=validacoes] .portao").all_inner_texts()]
    assert portoes[:3] == ["V1", "V2", "V3"], portoes
    for destino in ("liberada", "retida"):
        expect(p.locator(f"#fc-etapas [data-no={destino}]")).to_contain_text("Registro")
    retida = p.inner_text("#fc-etapas [data-no=retida]")
    for motivo in ("Sem base", "Falha técnica", "V1", "V2", "V3", "Consistência"):
        assert motivo in retida, (motivo, retida)
    # o seletor de variante acende o caminho: o que a variante não usa fica apagado. As cinco do pedido. 18/11 (Fluxo 3D,
    # etapa 1; decisão 1 A do Daniel): o modelo puro e a RAG+C entraram no chat, e o painel as lê da API: o modelo puro é
    # a variante sem busca. Os botões que o painel inventava para elas ("llm" e "rag-c", "fora do chat") não aparecem mais
    def apagadas():
        return set(p.locator("#fc-etapas .pulada[data-no]").evaluate_all("es => es.map(e => e.dataset.no)"))
    caminho = {"modelo-sozinho": {"recuperacao", "base", "contextualizacao", "validacoes", "consistencia"},
               "base-sem-controles": {"validacoes", "consistencia"}, "base-so-validacao": {"consistencia"},
               "base-so-consistencia": {"validacoes"}, "base-com-controles": set()}
    for v, esperado in caminho.items():
        p.click(f"#fc-variantes button[data-fcv={v}]")
        expect(p.locator(f"#fc-variantes button[data-fcv={v}]")).to_have_attribute("aria-pressed", "true")
        assert apagadas() == esperado, (v, apagadas())
        expect(p.locator("#fc-aviso")).to_be_hidden()                    # todas estão no chat: nenhum aviso
    expect(p.locator("#fc-variantes button[data-fcv=modelo-sozinho]")).to_contain_text("LLM")
    expect(p.locator("#fc-variantes button[data-fcv=base-so-consistencia]")).to_contain_text("RAG+C")
    # 13/11 (P1, decisão C do Daniel): a variante com o papel do valor se chama RAG+C+V+P, e não "experimental"
    expect(p.locator("#fc-variantes button[data-fcv=base-com-papel]")).to_contain_text("RAG+C+V+P")
    assert "experimental" not in p.inner_text("#fc-variantes").lower()
    for falso in ("llm", "rag-c"):
        expect(p.locator(f"#fc-variantes button[data-fcv={falso}]")).to_have_count(0)
    assert "fora do chat" not in p.inner_text("#fc-variantes")
    # o modelo puro, escolhido: o fluxograma tem números (ele está no chat), e "sem números" não aparece em etapa nenhuma
    p.click("#fc-variantes button[data-fcv=modelo-sozinho]")
    assert "sem números" not in p.inner_text("#fc-etapas")
    p.click("#fc-variantes button[data-fcv=base-com-controles]")
    expect(p.locator("#fc-aviso")).to_be_hidden()
    contas = tudo["fluxo"]["base-com-controles"]                         # RAG+C+V, a última escolhida
    expect(p.locator("#fc-etapas [data-no=liberada] .n").first).to_have_text(str(contas["entregues"]))
    expect(p.locator("#fc-etapas [data-no=retida] .n").first).to_have_text(str(contas["perguntas"] - contas["entregues"]))
    # a explicação fica ao lado da etapa, e não lá embaixo: no computador, um painel à direita que acompanha a rolagem
    p.click("#fc-etapas button[data-ver=recuperacao]")
    expect(p.locator("#fc-lado")).to_contain_text("BM25")
    expect(p.locator("#fc-lado")).to_contain_text("RRF")
    no = p.locator("#fc-etapas button[data-ver=recuperacao]").bounding_box()
    lado = p.locator("#fc-lado").bounding_box()
    assert lado["x"] >= no["x"] + no["width"], f"a explicação não está ao lado: {lado} {no}"
    p.click("#fc-etapas button[data-ver=liberada]")
    lado = p.locator("#fc-lado").bounding_box()
    assert 0 <= lado["y"] < 900, f"a explicação saiu da tela ao clicar no destino: {lado}"
    expect(p.locator("#fc-lado")).to_contain_text("tabela")
    p.click("#fc-etapas button[data-ver=consistencia]")
    expect(p.locator("#fc-lado")).to_contain_text("de 5")              # a concordância em "k de 5", e não em s
    if TELAS:
        p.screenshot(path=str(TELAS / "1d_fluxo_da_consulta.png"), full_page=True)
    # acompanhar uma consulta: a p074 (RAG+C+V) passou nas validações e parou na consistência (0 de 5 amostras
    # repetiram); vai para retida, com o valor barrado, que só o administrador vê
    expect(p.locator("#fc-exemplos button")).not_to_have_count(0)
    id074 = p.evaluate("[...document.querySelectorAll('#fc-consulta option')].find(o => o.textContent.includes('Quantos dias úteis antes')).value")
    p.select_option("#fc-consulta", id074)
    expect(p.locator("#fc-etapas [data-no=consistencia]")).to_have_class(re.compile(r"\bparou\b"))
    expect(p.locator("#fc-etapas [data-no=validacoes]")).to_have_class(re.compile(r"\bpassou\b"))
    expect(p.locator("#fc-etapas [data-no=retida]")).to_have_class(re.compile(r"\bescolhido\b"))
    expect(p.locator("#fc-etapas [data-no=liberada]")).to_have_class(re.compile(r"\bpulada\b"))
    p.click("#fc-etapas button[data-ver=consistencia]")
    expect(p.locator("#fc-lado")).to_contain_text("0 de 5")
    p.click("#fc-etapas button[data-ver=retida]")
    expect(p.locator("#fc-lado")).to_contain_text("2 dias úteis")
    if TELAS:
        p.screenshot(path=str(TELAS / "1e_fluxo_acompanhando.png"), full_page=True)
    p.click("#fc-parar")
    expect(p.locator("#fc-prov")).to_be_hidden()                                 # sem consulta, sem PROV
    expect(p.locator("#fc-etapas .parou")).to_have_count(0)
    sem_referencia_ao_texto(p.inner_text("#parte-fluxo-consulta"), "o fluxo da consulta")
    assert not re.search(r"de pé|\bnuma?\b|gulosa|gabarito|artefato", p.inner_text("#parte-fluxo-consulta")), "termos de dentro no fluxo"

    # 2b. Operação › Configuração: os parâmetros e as variantes (as camadas foram para Dados; os algoritmos, 22/11, para o
    # Analytics da Linhagem)
    ir(p, "operacao", "config")
    expect(p.locator("#variantes tbody tr")).not_to_have_count(0)
    expect(p.locator("#variantes")).to_contain_text("Base com controles e papel do valor (RAG+C+V+P)")   # 13/11 (P1)
    # 12/11, 22h13 (aprovado pelo Daniel): as descrições das variantes e dos controles sem termos de dentro
    # ("artefato", "gulosa") e sem os nomes antigos dos controles (C1, C2 e C3, que viraram C, V e P em 29/10)
    assert not re.search(r"artefato|gulosa|\bC[123]\b|experimental", p.inner_text("#parte-config"), re.I), p.inner_text("#parte-config")
    assert "qwen2.5:3b" in p.inner_text("#parametros") and p.locator("#algoritmos").count() == 0
    # 22/11 (decisão do Daniel): os modelos de cada papel; trocar quem responde avisa que fica fora do experimento
    expect(p.locator("#papeis select[data-papel]")).to_have_count(3)
    expect(p.locator("#papel-responder")).to_have_value("qwen2.5:3b")
    expect(p.locator("#papel-gerar")).to_have_value("gemma2:9b")
    expect(p.locator("#papel-conferir")).to_have_value("mistral:7b")
    p.select_option("#papel-responder", "llama3.1:8b")
    expect(p.locator("#papeis .aviso-papel")).to_contain_text("fora do experimento")
    p.select_option("#papel-responder", "qwen2.5:3b")
    expect(p.locator("#papeis .aviso-papel")).to_have_count(0)
    assert "demonstração" in p.inner_text("#parametros") and "reprodução" not in p.inner_text("#parametros")
    assert p.locator("#parte-visao #parametros").count() == 0 and p.locator("#parte-config #camadas").count() == 0
    sem_referencia_ao_texto(p.inner_text("#parte-config"), "a configuração")
    if TELAS:
        p.screenshot(path=str(TELAS / "1b_configuracao.png"), full_page=True)

    # 2c. Dados › Camadas (08/11): o fluxo das camadas, da captura à consulta, cada uma com o que faz e para quê; a
    # quarentena entre a silver e a gold, explicando 112 − 2 = 110, com as unidades retidas em frases (e não
    # "B3-TD:s04:curta"). Cada camada recolhe e expande sozinha, na ordem do fluxo: começam recolhidas (o nome e o
    # número à vista), o engenheiro abre as que quiser, e "Expandir todas" abre todas. Sem o subtítulo.
    # 22/11 (Daniel): as camadas e os portões ficam na Linhagem dos dados, o detalhe da base na Linhagem
    ir(p, "dados", "fluxo")
    # 08/11, 20h47: a função de cada camada com os nomes pedidos, e os números com o que contam ("trechos", e não
    # "unidades", "publicadas" ou "indexadas")
    assert [t.strip() for t in p.locator("#camadas .etapa-camada .funcao").all_inner_texts()] == [
        "Extração", "Conversão", "Padronização", "Validação", "Consolidação", "Disponibilização"]
    assert [t.strip() for t in p.locator("#camadas .etapa-camada summary .v").all_inner_texts()] == [
        "4 arquivos originais", "350 páginas convertidas em texto", "112 trechos padronizados", "2 trechos retidos",
        "110 trechos aprovados", "110 trechos pesquisáveis"]
    etapas = p.locator("#camadas .etapa-camada")
    assert etapas.evaluate_all("es => es.map(e => e.dataset.camada)") == ["landing", "bronze", "silver", "quarentena", "gold", "serving"]
    expect(p.locator("#camadas .etapa-camada details[open]")).to_have_count(0)
    expect(p.locator("#camadas [data-camada=bronze] .faz")).to_be_hidden()
    p.click("#camadas [data-camada=bronze] summary")
    expect(p.locator("#camadas [data-camada=bronze] .faz")).to_be_visible()
    expect(p.locator("#camadas [data-camada=silver] .faz")).to_be_hidden()      # só a que ele abriu
    p.click("#camadas-todas")
    expect(p.locator("#camadas .etapa-camada details[open]")).to_have_count(6)
    for camada in ("landing", "bronze", "silver", "quarentena", "gold", "serving"):
        caixa = p.locator(f"#camadas .etapa-camada[data-camada={camada}]")
        assert caixa.locator(".faz").inner_text().strip() and caixa.locator(".para").inner_text().strip(), camada
    camadas = p.inner_text("#camadas")
    assert "landing e bronze" not in camadas and "Na quarentena" not in camadas and "B3-TD:s04" not in camadas, camadas
    assert "unidade" not in camadas and "publicadas" not in camadas and "indexadas" not in camadas, camadas
    expect(p.locator("#camadas [data-camada=quarentena]")).to_contain_text("Em quarentena")
    expect(p.locator("#camadas [data-camada=quarentena]")).to_contain_text("112 − 2 = 110")
    expect(p.locator("#camadas .retidas")).to_contain_text("Regulamento do FGC, Art. 11")
    expect(p.locator("#camadas .retidas")).to_contain_text("revogado")
    expect(p.locator("#camadas .retidas")).to_contain_text("curto demais")
    assert "Por fonte" not in p.inner_text("#parte-fluxo"), "o \"Por fonte\" foi para Fontes e frescor"
    assert not re.search(r"de pé|\bnuma?\b", p.inner_text("#camadas")), "termos informais nas camadas"
    sem_referencia_ao_texto(p.inner_text("#camadas"), "as camadas")
    p.click("#camadas-todas")                                                     # e recolhe todas de novo
    expect(p.locator("#camadas .etapa-camada details[open]")).to_have_count(0)

    # 2c2. Dados › Portões (08/11, uma aba própria): as verificações automáticas, com o contexto que as separa da
    # quarentena e o resumo legível da quarentena
    expect(p.locator("#verificacoes")).to_contain_text("10 de 10 verificações aprovadas")
    expect(p.locator("#verificacoes")).to_contain_text("diferentes da quarentena")
    expect(p.locator("#verificacoes")).to_contain_text("2 retidas, todas com o motivo: 1 curta, 1 revogada")
    assert "B3-TD:s04" not in p.inner_text("#verificacoes") and "São testes dos dados" not in p.inner_text("#verificacoes")
    sem_referencia_ao_texto(p.inner_text("#verificacoes"), "os portões")
    if TELAS:
        p.screenshot(path=str(TELAS / "1c_camadas.png"), full_page=True)

    # 3. Consultas › Linhagem dos dados (P2 do academic/docs/28, 13/11, desenho aprovado pelo Daniel): só a linhagem dos dados.
    # As camadas em fluxo, com a função de cada uma (os nomes de Dados › Camadas); ao clicar numa camada (ou Enter
    # nela), os arquivos dela: o tamanho, o SHA-256, quem o gravou e de onde veio. O passo a passo de uma consulta saiu
    # daqui (está no Fluxo da consulta), e com ele os termos de dentro e os comandos de terminal.
    ir(p, "dados", "fluxo")
    camadas = p.locator("#lin-camadas button[data-camada]")
    expect(camadas).to_have_count(7)
    assert camadas.evaluate_all("bs => bs.map(b => b.dataset.camada)") == [
        "landing", "bronze", "silver", "gold", "quarentena", "serving", "consultas"]
    for camada, funcao, conta in (("landing", "Extração", "4 arquivos originais"), ("bronze", "Conversão", "350 páginas em texto"),
                                  ("silver", "Padronização", "112 trechos"), ("gold", "Consolidação", "110 trechos aprovados"),
                                  ("quarentena", "Validação", "2 trechos retidos"), ("serving", "Disponibilização", "110 trechos pesquisáveis")):
        expect(p.locator(f"#lin-camadas [data-camada={camada}]")).to_contain_text(funcao)
        expect(p.locator(f"#lin-camadas [data-camada={camada}]")).to_contain_text(conta)
    expect(p.locator("#lin-retrato")).to_contain_text("sex 16/10, 00h59")             # o retrato da base, no fuso de quem olha
    # ao abrir, a primeira camada: os 4 originais, cada um conferido, com a data da captura no fuso de quem olha
    expect(p.locator("#lin-camadas [data-camada=landing]")).to_have_attribute("aria-pressed", "true")
    lado = p.locator("#lin-lado")
    expect(lado.locator(".arquivo")).to_have_count(4)
    expect(lado).to_contain_text("b3-tarifas-tesouro-direto.htm")
    expect(lado.get_by_text("confere com o original")).to_have_count(4)
    expect(lado).to_contain_text("dom 11/10, 22h24")
    p.click("#lin-camadas [data-camada=bronze]")
    expect(p.locator("#lin-camadas [data-camada=bronze]")).to_have_attribute("aria-pressed", "true")
    expect(p.locator("#lin-camadas [data-camada=landing]")).to_have_attribute("aria-pressed", "false")
    expect(lado.locator("h3")).to_contain_text("Bronze")
    expect(lado.locator(".arquivo")).to_have_count(2)
    for texto in ("manifesto.jsonl", "paginas.jsonl", "SHA-256", "gravado por", "Conversão", "vem de", "350 páginas"):
        expect(lado).to_contain_text(texto)
    expect(lado.locator(".fora")).to_contain_text("fora desta cópia")   # o que não existe aqui aparece tracejado
    sha = lado.locator("button[data-copiar]").first.get_attribute("data-copiar")
    assert re.fullmatch(r"[0-9a-f]{64}", sha or ""), sha                                   # o botão copia o SHA-256 inteiro
    p.locator("#lin-camadas [data-camada=serving]").focus()                                # pelo teclado
    p.keyboard.press("Enter")
    expect(lado).to_contain_text("embeddings.npy")
    expect(lado).to_contain_text("110 vetores de 1.024 números")
    expect(lado).to_contain_text("indice.json")
    p.click("#lin-camadas [data-camada=quarentena]")
    expect(lado).to_contain_text("quarentena.jsonl")
    expect(lado).to_contain_text("revogado")                              # os 2 retidos, cada um com o motivo
    expect(lado).to_contain_text("curto demais")
    p.click("#lin-camadas [data-camada=gold]")
    expect(lado).to_contain_text("110 trechos")
    tela = p.inner_text("#parte-fluxo")
    assert not re.search(r"python |\.py\b|base\.py|executar|operacao", tela), "comando de terminal na linhagem"
    assert not re.search(r"de pé|\bnuma?\b|gulosa|gabarito|artefato|laborat|experimento|buscas\.jsonl|respostas\.jsonl", tela, re.I), tela
    sem_referencia_ao_texto(tela, "a linhagem dos dados")
    assert p.locator("#tela-fluxo, #sel-consulta, #toc-fluxo").count() == 0                # o fluxograma antigo saiu
    if TELAS:
        p.screenshot(path=str(TELAS / "2_linhagem.png"), full_page=True)
    p.click("#lin-camadas [data-camada=consultas]")                       # o fim da linhagem leva ao Fluxo da consulta
    expect(p.locator("#parte-fluxo-consulta")).to_be_visible()
    # 22/11: o detalhe fica em Dados: as sub-abas aparecem, nenhuma marcada (o detalhe não é uma delas)
    expect(p.locator("#subabas")).to_be_visible()
    expect(p.locator("#subabas button[aria-current=true]")).to_have_count(0)

    # 4. as consultas: a linha com HTML vira texto; clicar numa linha abre o fluxo
    ir(p, "dados", "consultas")
    p.wait_for_selector("#tabela-consultas tr.linha-c")
    assert p.locator("#tabela-consultas tr.linha-c").count() == 6
    assert XSS in p.inner_text("#tabela-consultas") and p.locator("img[src=x]").count() == 0
    sem_referencia_ao_texto(p.inner_text("#parte-consultas"), "as consultas")
    p.click("#tabela-consultas tr.linha-c >> nth=0")                             # a mais nova: a do HTML
    # 08/11, 20h47: a linha abre o Fluxo da consulta acompanhando a consulta (barrada na V3: parou nas validações)
    expect(p.locator("#parte-fluxo-consulta")).to_be_visible()
    expect(p.locator("#subabas button[aria-current=true]")).to_have_count(0)      # o detalhe, dentro de Dados (22/11)
    expect(p.locator("#fc-etapas [data-no=validacoes]")).to_have_class(re.compile(r"\bparou\b"))
    p.click("#fc-etapas button[data-ver=retida]")
    expect(p.locator("#fc-lado")).to_contain_text(XSS)
    assert p.locator("img[src=x]").count() == 0
    # 22/11 (decisões do Daniel): o PROV da consulta acompanhada, contado como uma história, para quem não é da área:
    # um passo por atividade (quem fez, o que usou e o que gerou), a cadeia da resposta até a fonte, e os nomes do
    # padrão W3C só num bloco fechado, no fim; nenhum identificador nem nome em inglês à vista
    expect(p.locator("#fc-prov")).to_be_visible()
    expect(p.locator("#fc-prov h3").first).to_have_text("A proveniência: a história desta resposta")
    expect(p.locator("#fc-prov .prov-passo").first).to_be_visible()
    assert p.locator("#fc-prov .prov-passo").count() >= 3
    for termo in ("feita por", "usou", "Entidade", "Atividade", "Agente", "quem perguntou"):
        expect(p.locator("#fc-prov")).to_contain_text(termo)
    expect(p.locator("#fc-prov .prov-cadeia")).to_have_count(1)
    expect(p.locator("#fc-prov details.prov-w3c")).to_have_count(1)
    visivel = p.inner_text("#fc-prov")
    assert not re.search(r"\bused\b|wasGeneratedBy|wasDerivedFrom|wasAssociatedWith|wasAttributedTo|pessoa:|T\d{2}:\d{2}:\d{2}", visivel), visivel
    p.click("#fc-prov details.prov-w3c summary")                                 # quem quiser, abre os nomes do padrão
    expect(p.locator("#fc-prov details.prov-w3c")).to_contain_text("wasGeneratedBy")
    expect(p.locator("#fc-prov")).to_contain_text(XSS)                           # a pergunta com HTML, como texto
    assert p.locator("img[src=x]").count() == 0 and p.locator("#fc-prov b[onmouseover]").count() == 0
    sem_referencia_ao_texto(p.inner_text("#fc-prov"), "o PROV")
    assert not re.search(r"\bgulosa\b|\bnuma?\b|gabarito|artefato", p.inner_text("#fc-prov")), "termos de dentro no PROV"
    if TELAS:
        p.locator("#fc-prov").screenshot(path=str(TELAS / "1f_prov.png"))
    p.click("#fc-parar")

    # 4b. Dados › Console SQL (22/11, pedido do Daniel): as tabelas Delta, em SQL. Sem as tabelas, o aviso; o botão as
    # exporta; a consulta mostra o resultado; uma que muda algo é recusada, com o motivo; Ctrl+Enter roda; baixar
    ir(p, "dados", "sql")
    expect(p.locator("#sql-lista")).to_contain_text("Ainda não há tabelas")
    p.click("#sql-exportar")
    expect(p.locator('#sql-lista details[data-tabela="gold_metricas"]')).to_have_count(1, timeout=60_000)
    p.click("#sql-rodar")
    expect(p.locator("#sql-resultado tr")).to_have_count(6)                    # o cabeçalho e as 5 configurações
    expect(p.locator("#sql-resultado th")).to_have_text(["configuracao", "risco", "revocacao"])
    expect(p.locator("#sql-info")).to_contain_text("5 linhas")
    p.fill("#sql-consulta", "DROP TABLE gold_metricas")
    p.locator("#sql-consulta").press("Control+Enter")
    expect(p.locator("#sql-erro")).to_contain_text("só consultas")
    p.click('#sql-exemplos button:has-text("uma tabela")')                    # DESCRIBE gold_unidades
    expect(p.locator("#sql-resultado")).to_contain_text("texto")
    p.click('#sql-lista details[data-tabela="lab_perguntas"] summary button')  # o nome da tabela consulta as 50 primeiras
    expect(p.locator("#sql-resultado tr")).to_have_count(51)
    with p.expect_download() as baixado:
        p.click('#sql-baixar [data-sql-baixar="csv"]')
    assert baixado.value.suggested_filename == "resultado-do-console-sql.csv"
    sem_referencia_ao_texto(p.inner_text("#parte-sql"), "o console SQL")
    if TELAS:
        p.screenshot(path=str(TELAS / "4b_console_sql.png"), full_page=True)

    # 5. os usuários: o nome com HTML vira texto; a senha provisória pede confirmação e aparece uma vez
    ir(p, "governanca", "usuarios")
    p.wait_for_selector("#tabela-usuarios button[data-senha]")
    assert MAL in p.inner_text("#tabela-usuarios") and p.locator("#tabela-usuarios b").count() == 0
    p.click("#tabela-usuarios button[data-senha='mal@exemplo.com']")
    p.click("#tabela-usuarios button[data-senha-sim='mal@exemplo.com']")
    p.wait_for_selector("#senha-gerada code")
    provisoria = p.inner_text("#senha-gerada code")
    assert re.fullmatch(r"[A-Za-z2-9]{4}-[A-Za-z2-9]{4}-[A-Za-z2-9]{4}", provisoria), provisoria
    from lastrea.governance.access import password as contas_do_chat
    assert contas_do_chat.conferir(TMP / "webui.db", "mal@exemplo.com", provisoria)
    sem_referencia_ao_texto(p.inner_text("#parte-usuarios"), "os usuários")
    # 22/11 (Daniel): Usuários e acesso enxuto: a tabela e uma nota curta, sem os dois cartões de explicação
    assert p.locator("#parte-usuarios .painel h3").count() == 0 and "três caminhos" not in p.inner_text("#parte-usuarios")
    if TELAS:
        p.screenshot(path=str(TELAS / "4_usuarios.png"), full_page=True)

    # 5b. Governança › Dados pessoais: o botão "Dados" de uma conta leva para lá, com o e-mail; exportar e apagar,
    # com confirmação; a retenção
    p.click("#tabela-usuarios button[data-titular='mal@exemplo.com']")
    expect(p.locator("#parte-dados-pessoais")).to_be_visible()
    expect(p.locator("#subabas button[data-parte=dados-pessoais]")).to_have_attribute("aria-current", "true")
    assert p.input_value("#titular-email") == "mal@exemplo.com"
    expect(p.locator("#retencao")).to_contain_text("Nada a apagar")
    with p.expect_download() as baixado:
        p.click("#titular-exportar")
    exportado = json.loads(Path(baixado.value.path()).read_text(encoding="utf-8"))
    assert exportado["email"] == "mal@exemplo.com" and len(exportado["consultas"]) == 1
    assert baixado.value.suggested_filename == "lastrea-dados-mal-exemplo-com.json"
    p.click("#titular-apagar")                                                   # primeiro, só conta e pede confirmação
    p.wait_for_selector("#titular-resultado [data-apagar-nao]")
    p.click("#titular-resultado [data-apagar-nao]")
    expect(p.locator("#titular-resultado")).to_contain_text("nada foi apagado")
    p.click("#titular-apagar")
    p.click("#titular-resultado [data-apagar-sim]")
    expect(p.locator("#titular-resultado")).to_contain_text("apagado")
    p.fill("#titular-email", "isto não é e-mail")
    p.click("#titular-exportar")
    expect(p.locator("#titular-resultado")).to_contain_text("Escreva um e-mail")
    sem_referencia_ao_texto(p.inner_text("#parte-dados-pessoais"), "os dados pessoais")
    if TELAS:
        p.screenshot(path=str(TELAS / "5_dados_pessoais.png"), full_page=True)

    # 5c. Governança › Auditoria: a trilha (quem apagou aparece só pelo pseudônimo) e a política
    ir(p, "governanca", "auditoria")
    expect(p.locator("#auditoria")).to_contain_text("apagou os dados")
    assert "mal@exemplo.com" not in p.inner_text("#auditoria") and "pessoa:" in p.inner_text("#auditoria")
    expect(p.locator("#politica")).to_contain_text("Os limites dos alertas")
    sem_referencia_ao_texto(p.inner_text("#parte-auditoria"), "a auditoria")
    assert p.locator("#parte-governanca, #alertas-gov").count() == 0, "a governança virou três sub-abas"

    # 5d. Operação › Serviços: os componentes de pé (o cartão do /metrics saiu em 22/11, com o endereço)
    ir(p, "operacao", "servicos")
    expect(p.locator("#parte-servicos #componentes .componente")).to_have_count(5)
    assert p.locator("#ver-metricas, #metricas-texto").count() == 0 and "Prometheus" not in p.inner_text("#parte-servicos")
    sem_referencia_ao_texto(p.inner_text("#parte-servicos"), "os serviços")
    assert "experimento" not in p.inner_text("#parte-servicos").lower(), "os serviços falam do produto, não do experimento"
    # 08/11: sem "de pé"; o endereço com o rótulo e honesto (http, só nesta máquina; o https vira uma etapa própria);
    # o modo de demonstração explicado; o chat com as contas, o diagnóstico e o comando; o registro com o banco
    servicos = p.inner_text("#parte-servicos")
    assert not re.search(r"de pé|\bnuma?\b|passo \d", servicos), "termos informais nos serviços"
    assert "Endereço: http://127.0.0.1:8000 (só nesta máquina)" in servicos and "Endereço: http://127.0.0.1:3000 (só nesta máquina)" in servicos
    def cartao(nome):                                  # o cartão pelo nome exato ("a API" aparece no texto de outros)
        return p.locator("#componentes .componente").filter(has=p.get_by_text(nome, exact=True))
    expect(cartao("A API")).to_contain_text("Modo: demonstração")
    expect(cartao("O chat")).to_contain_text(re.compile(r"\d+ (conta cadastrada|contas cadastradas) no chat"))
    assert p.locator("#parte-servicos .comando").count() == 0 and "Pelo terminal" not in p.inner_text("#parte-servicos"), "o comando saiu da tela (08/11)"
    # 08/11: o registro diz onde fica e qual é o banco; o caminho do arquivo só ao passar o mouse
    registro = cartao("O registro")
    expect(registro).to_contain_text("Armazenamento: local (nesta máquina)")
    expect(registro).to_contain_text("Banco: SQLite")
    expect(registro).to_contain_text(re.compile(r"Nome do banco: \S+"))
    assert ".sqlite" not in registro.inner_text() and "/tmp" not in registro.inner_text(), registro.inner_text()
    assert ".sqlite" in registro.locator("[title]").first.get_attribute("title")
    expect(cartao("A linhagem")).to_contain_text("carregada corretamente")
    # 5e. ADR-0018 (18/11): os botões dos serviços. A execução sem o Ollama é recusada, com o motivo; sem o Ollama
    # instalado, o painel diz onde baixar; o chat liga, aparece "Desligar" e desliga; tudo vai para a auditoria
    expect(cartao("O modelo")).to_contain_text("ligue o Ollama e passe a API para o modo execução")
    cartao("A API").get_by_role("button", name="Passar para o modo execução").click()
    expect(cartao("A API")).to_contain_text("Último pedido: a execução precisa do Ollama no ar")
    expect(cartao("A API")).to_contain_text("Modo: demonstração")
    cartao("O modelo").get_by_role("button", name="Ligar o Ollama").click()
    expect(cartao("O modelo")).to_contain_text("não está instalado neste computador")
    if TELAS:
        p.screenshot(path=str(TELAS / "5d_servicos.png"), full_page=True)
    cartao("O chat").get_by_role("button", name="Ligar o chat").click()
    expect(cartao("O chat").get_by_role("button", name="Desligar o chat")).to_be_visible(timeout=30000)
    if TELAS:
        p.screenshot(path=str(TELAS / "5e_servicos_chat_ligado.png"), full_page=True)
    cartao("O chat").get_by_role("button", name="Desligar o chat").click()
    expect(cartao("O chat").get_by_role("button", name="Ligar o chat")).to_be_visible(timeout=30000)
    expect(cartao("O chat")).to_contain_text("Último pedido: desligado")
    # a internet da Lastrea (automático), 21/11: desligada por padrão; o botão liga e desliga
    expect(cartao("O modelo")).to_contain_text("A internet (Lastrea automático): desligada")
    cartao("O modelo").get_by_role("button", name="Ligar a internet").click()
    expect(cartao("O modelo")).to_contain_text("A internet (Lastrea automático): ligada")
    assert estado.internet is True
    cartao("O modelo").get_by_role("button", name="Desligar a internet").click()
    expect(cartao("O modelo")).to_contain_text("A internet (Lastrea automático): desligada")
    assert estado.internet is False
    feitas = {a["alvo"] for a in estado.registro.auditoria(50) if a["acao"] == "servico"}
    assert feitas == {"modo/execucao", "ollama/ligar", "chat/ligar", "chat/desligar", "internet/ligar", "internet/desligar"}, feitas

    # 6. Dados › Fontes e frescor: a ficha de cada fonte (dono, vigência), os cartões e as 112 unidades
    ir(p, "dados", "fontes")
    expect(p.locator("#ficha-fontes tbody tr")).to_have_count(4)
    assert p.locator("#cartoes-fontes .fonte").count() == 4
    # 08/11: sem o subtítulo e sem a nota do prazo; o "Por fonte" veio das camadas e funciona como elas: cada fonte
    # recolhida (o nome e as unidades à vista), aberta no clique; sem a tabela repetida
    assert p.locator("#parte-fontes .cabeca-parte p").count() == 0, "o subtítulo das fontes saiu"
    assert "O prazo de cada fonte" not in p.inner_text("#parte-fontes")
    # 08/11, 20h47: "Por fonte" e "Por frescor"; 13/11 (P3): cada uma recolhe pelo título, preso abaixo do topo ao rolar
    assert p.locator("#parte-fontes details.secao > summary h3").all_inner_texts() == ["Por fonte", "Por frescor"]
    assert p.locator("#parte-fontes details.secao > summary").first.evaluate("s => getComputedStyle(s).position") == "sticky"
    expect(p.locator("#cartoes-fontes .fonte details[open]")).to_have_count(0)
    p.locator("#cartoes-fontes .fonte summary").first.click()
    expect(p.locator("#cartoes-fontes .fonte details[open]")).to_have_count(1)
    expect(p.locator("#cartoes-fontes .fonte details[open]")).to_contain_text("SHA-256")
    fgc = p.locator("#cartoes-fontes .fonte", has_text="Regulamento do FGC")
    fgc.locator("summary").click()                                     # a retida pelo artigo, e não pelo capítulo
    expect(fgc.locator("details")).to_contain_text("Art. 11 (CAPÍTULO IV")
    assert p.locator("#grade-unidades, #ficha-unidade, #metricas").count() == 0, "o mapa das unidades saiu (08/11)"
    # os nomes do texto na tela (academic/history/raiz/CONTEXT.md; doc 21, A8): nenhuma chave dos dados à vista
    restos = re.findall(r"\b(?:B0|G0|G1|A1|A3|C1|C2|C3)\b|estrato", p.inner_text("#parte-fontes"))
    assert not restos, f"chaves dos dados à vista: {sorted(set(restos))}"
    sem_referencia_ao_texto(p.inner_text("#parte-fontes"), "as fontes")
    # 13/11 (P3, a 2e): as datas por extenso ("dom 11/10"), com a hora quando o dado a tem (a captura); nenhuma data no
    # formato de máquina; nenhum termo de dentro
    tela_f = p.inner_text("#parte-fontes")
    assert not re.search(r"\b\d{4}-\d{2}-\d{2}\b", tela_f), "data no formato de máquina nas fontes"
    assert not re.search(r"gabarito|gulosa", tela_f, re.I), "termo de dentro nas fontes"
    expect(p.locator("#ficha-fontes")).to_contain_text("dom 11/10")                      # a vigência conferida (o dia)
    expect(fgc.locator("details")).to_contain_text(re.compile(r"capturado em\s*\w{3} \d{2}/\d{2}(/\d{4})?, \d{2}h\d{2}"))
    if TELAS:
        p.screenshot(path=str(TELAS / "6_fontes.png"), full_page=True)
    assert p.locator("#parte-linhagem").count() == 0, "a linhagem é o próprio fluxograma (O caminho)"
    # 6b. o experimento saiu do painel (etapa 2 do doc 27): o passo a passo, as perguntas e resultado e as conferências
    # continuam em pesquisa/ e no python lineage/explore.py; o painel mostra a versão final do projeto
    for saiu in ("passos", "perguntas", "sobre"):
        assert p.locator(f"#parte-{saiu}").count() == 0 and p.locator(f"button[data-parte={saiu}]").count() == 0, saiu
    assert "experimento" not in (p.text_content("#abas") + p.text_content("#subabas")).lower()
    ir(p, "ajuda")
    # 22/11 (Daniel): a ajuda explica só como usar o painel: saíram "Os comandos" e "Onde está cada coisa"
    ajuda = p.inner_text("#parte-ajuda")
    assert "Os comandos" not in ajuda and "Onde está cada coisa" not in ajuda and "python " not in ajuda, ajuda
    assert "Consultas" in ajuda and "Linhagem" in ajuda and p.locator("#parte-ajuda table").count() == 0
    sem_referencia_ao_texto(p.inner_text("#parte-ajuda"), "a ajuda")
    p.click("#conta")                                                          # o Sair fica no cartão da conta
    p.click("#sair")
    p.wait_for_selector("#entrada:not([hidden])")

    # 13/11 (P4): nenhum termo de dentro em parte alguma do painel (regra 10 do academic/docs/28). Os blocos <pre> ficam de
    # fora (o JSON bruto que o painel mostra para quem quer conferir)
    for sec in p.locator("section.parte").all():
        txt = sec.evaluate("s => { const c = s.cloneNode(true); c.querySelectorAll('pre').forEach(x => x.remove()); return c.textContent; }")
        achados = re.findall(r"[^.\n]{0,50}\b(?:artefato|gulosa|gabarito)\b[^.\n]{0,30}", txt, re.I)
        assert not achados, f"termo de dentro em #{sec.get_attribute('id')}: {achados}"

    # 7. o link de uso único (o do start.py) entra sem formulário, uma vez só; e o celular, no escuro
    p = nova_pagina(viewport={"width": 390, "height": 860}, color_scheme="dark")
    p.goto(f"{BASE}/admin#entrada={LINK}")
    p.wait_for_selector("#app:not([hidden])")
    assert "entrada=" not in p.url
    expect(p.locator("#componentes .componente")).to_have_count(5)
    expect(p.locator("#parte-inicio")).to_be_visible()                # o Início também no celular
    expect(p.locator("#estante .livro").first).to_be_visible()
    largura = p.evaluate("document.documentElement.scrollWidth")
    assert largura <= 390, f"a página rola de lado no celular ({largura} px); a estante rola dentro da caixa dela"
    if TELAS:
        p.screenshot(path=str(TELAS / "8a_celular_inicio.png"), full_page=True)
    ir(p, "governanca", "dados-pessoais")                     # as sub-abas mais longas: rolam dentro da barra, não a página
    largura = p.evaluate("document.documentElement.scrollWidth")
    assert largura <= 390, f"a página rola de lado no celular com as sub-abas ({largura} px)"
    p.reload()                                       # ao abrir, a barra rola sozinha até a aba atual (a da direita)
    p.wait_for_selector("#app:not([hidden])")
    expect(p.locator("#parte-dados-pessoais")).to_be_visible()
    caixa = p.locator("#abas button[aria-current=true]").bounding_box()
    assert caixa and caixa["x"] >= 0 and caixa["x"] + caixa["width"] <= 390, f"a aba atual fora da tela: {caixa}"
    ir(p, "dados", "fluxo-consulta")                      # no celular, a explicação abre logo abaixo da etapa
    p.click("#fc-etapas button[data-ver=geracao]")
    expect(p.locator("#fc-etapas [data-no=geracao] #fc-lado")).to_have_count(1)
    expect(p.locator("#fc-lado")).to_contain_text("Temperatura 0")
    largura = p.evaluate("document.documentElement.scrollWidth")
    assert largura <= 390, f"a página rola de lado no celular no fluxo da consulta ({largura} px)"
    if TELAS:
        p.screenshot(path=str(TELAS / "8c_celular_fluxo_da_consulta.png"), full_page=True)
    ir(p, "dados", "fluxo")                               # 13/11 (P2): a linhagem no celular, os arquivos abaixo da camada
    p.click("#lin-camadas [data-camada=bronze]")
    expect(p.locator("#lin-camadas [data-camada=bronze] + #lin-lado")).to_have_count(1)
    expect(p.locator("#lin-lado")).to_contain_text("manifesto.jsonl")
    p.click("#lin-camadas [data-camada=serving]")                  # e muda de lugar quando outra camada é escolhida
    expect(p.locator("#lin-camadas [data-camada=serving] + #lin-lado")).to_have_count(1)
    largura = p.evaluate("document.documentElement.scrollWidth")
    assert largura <= 390, f"a página rola de lado no celular na linhagem ({largura} px)"
    if TELAS:
        p.screenshot(path=str(TELAS / "9_linhagem_celular.png"), full_page=True)
    ir(p, "dados", "fontes")                                  # 13/11 (P3): no celular, a ficha das fontes em cartões
    expect(p.locator("#ficha-fontes tbody tr").first).to_have_css("display", "block")
    expect(p.locator("#ficha-fontes td[data-rotulo='revisar até']")).to_have_count(4)
    assert p.evaluate("(e => e.scrollWidth <= e.clientWidth + 1)(document.querySelector('#ficha-fontes'))"), "a ficha rola de lado no celular"
    largura = p.evaluate("document.documentElement.scrollWidth")
    assert largura <= 390, f"a página rola de lado no celular nas fontes ({largura} px)"
    if TELAS:
        p.screenshot(path=str(TELAS / "8d_celular_fontes.png"), full_page=True)
    ir(p, "governanca", "dados-pessoais")
    if TELAS:
        p.screenshot(path=str(TELAS / "8b_celular_subabas.png"))
        ir(p, "visao")
        p.screenshot(path=str(TELAS / "8_celular_escuro.png"), full_page=True)
    p2 = nova_pagina(viewport={"width": 1000, "height": 700})
    p2.goto(f"{BASE}/admin#entrada={LINK}")
    p2.wait_for_selector("#entrada:not([hidden])")
    assert "já foi usado" in p2.inner_text("#erro-entrada")
    assert p.evaluate("window.__xss") is None and p2.evaluate("window.__xss") is None
    navegador.close()

servidor.should_exit = True
esperados = [x for x in problemas if "401" in x or "Unauthorized" in x]       # o link usado de novo responde 401: esperado
# o console SQL recusa o DROP com 400 e o motivo (22/11): exatamente um 400, e nenhum outro
quatrocentos = [x for x in problemas if "status of 400" in x]
assert len(quatrocentos) == 1, quatrocentos
esperados += quatrocentos
outros = [x for x in problemas if x not in esperados]
assert not outros, "\n".join(outros)
print("navegador: a página, a entrada (conta e link de uso único), o cabeçalho (API, Modelo, Chat e Fila, com a dica no "
      "mouse e no teclado), nenhuma citação do texto do TCC, as 6 abas e as sub-abas (os nomes recolhem e ficam "
      "guardados; o experimento saiu), o fluxo pelo teclado, a "
      "senha provisória, os alertas, exportar e apagar os dados de uma pessoa (com confirmação), o celular no escuro "
      "sem rolar de lado; nenhum erro no console, nenhuma violação da CSP, nenhum XSS")
print("tudo ok")
