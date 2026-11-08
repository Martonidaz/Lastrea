"""O painel do administrador num navegador de verdade (Chromium, pelo Playwright), sem Ollama e sem rede.

    python testes/test_painel_navegador.py          (na raiz do repositório; ~30 s)

Opcional: precisa do Playwright com o Chromium (pip install playwright; python -m playwright install chromium).
Sem eles, o teste avisa que foi pulado e termina em "tudo ok"; o testes/test_sistema.py já confere os dados
do painel pela API. Aqui se confere o que só um navegador mostra:

  1. a página abre sem nenhum erro no console e sem nenhuma violação da política de conteúdo (CSP);
  2. a entrada pela conta de administrador do chat e pelo link de uso único do passo 3;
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
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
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
os.environ.update({"LASTREA_BANCO": str(TMP / "consultas.sqlite"), "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
                   "LASTREA_OLLAMA": "http://127.0.0.1:9", "LASTREA_PAINEL_LINK": LINK,
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest()})
sys.path.insert(0, str(RAIZ))

import uvicorn  # noqa: E402

from plataforma.api import app as modulo_app  # noqa: E402
from plataforma.configuracao import carregar  # noqa: E402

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


gabarito = {q["id"]: q["pergunta"] for q in map(json.loads, (RAIZ / "pesquisa/estudo1/dados/laboratorio/perguntas.jsonl").read_text(encoding="utf-8").splitlines())}
for pid, variante in (("p016", "base-com-controles"), ("p074", "base-com-controles"), ("p076", "base-so-validacao"),
                      ("p007", "base-sem-controles"), ("p012", "base-com-controles")):
    perguntar(gabarito[pid], variante, "admin@exemplo.com")
with contextlib.closing(sqlite3.connect(TMP / "consultas.sqlite")) as con, con:   # uma consulta com HTML em tudo
    con.execute("INSERT INTO consultas (em, usuario, variante, pergunta, entregou, resposta, citacao, motivo, s, chamadas, "
                "segundos, detalhes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                ("2026-10-22T12:00:00+00:00", "mal@exemplo.com", "base-com-controles", "Qual " + XSS + "?", 0, None, None,
                 "validacao:sem_ancoragem", None, 1, 1.0, json.dumps({"tipo": "valor", "contexto": [], "busca": [],
                 "controles": {"validacao": {"aprovou": False, "motivo": "sem_ancoragem", "explicacao": XSS}},
                 "gulosa": {"status": "RESPONDE", "resposta": XSS, "citacao": "T9"}, "explicacao": XSS, "texto": XSS})))

TELAS = Path(os.environ["LASTREA_TELAS"]) if os.environ.get("LASTREA_TELAS") else None
# as abas e as sub-abas (etapa 2 do doc 27, seção 6.4); "Início" (etapa 6) e "Fila e recursos" (etapa 9) entram depois
MAPA = {"visao": ("Visão geral", []),
        "dados": ("Dados", ["Fontes e frescor", "Camadas e portões"]),
        "consultas": ("Consultas", ["Todas", "O caminho"]),
        "operacao": ("Operação", ["Serviços", "Configuração"]),
        "governanca": ("Governança", ["Usuários e acesso", "Dados pessoais", "Auditoria"]),
        "ajuda": ("Ajuda", [])}


def ir(p, aba, parte=None):
    """Abre a aba e, se ela tiver sub-abas, a sub-aba; espera a parte aparecer."""
    p.click(f"#abas button[data-aba={aba}]")
    if parte:
        p.click(f"#subabas button[data-parte={parte}]")
    expect(p.locator(f"#parte-{parte or aba}")).to_be_visible()
    expect(p.locator(f"#abas button[data-aba={aba}]")).to_have_attribute("aria-current", "true")



problemas = []
with sync_playwright() as pw:
    navegador = pw.chromium.launch()

    def nova_pagina(**opcoes):
        pagina = navegador.new_context(**opcoes).new_page()
        pagina.on("console", lambda m: problemas.append(f"console: {m.text}") if m.type in ("error", "warning") else None)
        pagina.on("pageerror", lambda e: problemas.append(f"erro: {e}"))
        pagina.on("dialog", lambda d: (problemas.append(f"diálogo: {d.message}"), d.dismiss()))
        return pagina

    # 1. sem entrar: só o formulário
    p = nova_pagina(viewport={"width": 1366, "height": 900})
    p.goto(f"{BASE}/admin")
    p.wait_for_selector("#entrada:not([hidden])")
    assert p.is_hidden("#app") and "Consultas" not in p.inner_text("body")
    sem_referencia_ao_texto(p.text_content("#entrada"), "a entrada")
    p.fill("#email", "admin@exemplo.com")
    p.fill("#senha", "errada")
    p.click("#form-conta button")
    expect(p.locator("#erro-entrada")).to_contain_text("errados")
    p.fill("#senha", "senha-do-teste")
    p.click("#form-conta button")
    p.wait_for_selector("#app:not([hidden])")
    assert p.inner_text("#quem") == "admin@exemplo.com"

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
    assert "respostas gravadas" in p.text_content("#dica-modelo").lower()
    topo = p.inner_text(".topo")
    assert p.locator("#ao-vivo").count() == 0 and "ao vivo" not in topo and "Administração" not in topo
    assert "consultas" not in topo, "o número de consultas sai do cabeçalho: está na visão geral"
    sem_referencia_ao_texto(p.text_content(".topo"), "o cabeçalho")
    if TELAS:
        p.screenshot(path=str(TELAS / "0_cabecalho_dica.png"), clip={"x": 0, "y": 0, "width": 1366, "height": 260})
    p.locator("#sair").focus()

    # 1c. as abas, na horizontal no alto (a barra lateral saiu): cada uma com o ícone e o nome; as sub-abas aparecem só
    # nas abas que têm mais de uma; uma parte visível por vez; cada aba volta à última sub-aba aberta; o botão
    # "nomes" recolhe os nomes (fica só o ícone, com o nome na dica e para o leitor de tela) e a escolha fica guardada
    assert p.locator(".trilha").count() == 0, "a barra lateral saiu: as abas ficam no alto"
    assert p.locator("#abas button[data-aba]").evaluate_all("bs => bs.map(b => b.dataset.aba)") == list(MAPA)
    for aba, (nome, subs) in MAPA.items():
        b = p.locator(f"#abas button[data-aba={aba}]")
        assert b.locator("svg").count() == 1 and b.locator(".rotulo").inner_text().strip() == nome, aba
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
    ir(p, "dados", "camadas")
    expect(p.locator("#parte-fontes")).to_be_hidden()
    expect(p.locator("#subabas button[data-parte=camadas]")).to_have_attribute("aria-current", "true")
    expect(p.locator("#subabas button[data-parte=fontes]")).to_have_attribute("aria-current", "false")
    ir(p, "visao")
    p.click("#abas button[data-aba=dados]")
    expect(p.locator("#parte-camadas")).to_be_visible()                          # voltou à última sub-aba de Dados
    servico["api"].click()                                                        # o estado do topo leva aos serviços
    expect(p.locator("#parte-servicos")).to_be_visible()
    expect(p.locator("#abas button[data-aba=operacao]")).to_have_attribute("aria-current", "true")
    nomes = p.locator("#nomes-abas")
    expect(nomes).to_have_attribute("aria-pressed", "true")
    nomes.click()
    expect(nomes).to_have_attribute("aria-pressed", "false")
    expect(p.locator("#abas .rotulo").first).to_be_hidden()
    p.reload()
    p.wait_for_selector("#app:not([hidden])")
    expect(p.locator("#nomes-abas")).to_have_attribute("aria-pressed", "false")  # guardado
    expect(p.locator("#abas .rotulo").first).to_be_hidden()
    expect(p.locator("#parte-servicos")).to_be_visible()                          # e a parte também
    if TELAS:
        p.screenshot(path=str(TELAS / "0b_abas_recolhidas.png"), clip={"x": 0, "y": 0, "width": 1366, "height": 200})
    p.click("#nomes-abas")
    expect(p.locator("#abas .rotulo").first).to_be_visible()

    # 2. a visão geral (os serviços foram para Operação › Serviços)
    ir(p, "visao")
    assert p.locator("#parte-visao #componentes").count() == 0
    assert "6" in p.inner_text("#numeros-visao") and p.locator("#grafico-dias svg path.s1").count() >= 1
    assert "V3" in p.inner_text("#motivos") and p.locator("#tempos tbody tr").count() == 3
    sem_referencia_ao_texto(p.inner_text("#parte-visao"), "a visão geral")
    expect(p.locator("#alertas .alerta")).to_have_count(1)                      # o chat está fora: um alerta de atenção
    assert "o chat não responde" in p.inner_text("#alertas") and p.locator("#alertas .alerta.atencao").count() == 1
    assert p.locator("#etapas tbody tr").count() == 3 and "os tempos não valem" in p.inner_text("#etapas")  # reprodução
    assert "Ninguém avaliou" in p.inner_text("#retorno")
    if TELAS:
        p.screenshot(path=str(TELAS / "1_visao.png"), full_page=True)

    # 2b. Operação › Configuração: os parâmetros, as variantes e os algoritmos (as camadas foram para Dados)
    ir(p, "operacao", "config")
    expect(p.locator("#variantes tbody tr")).not_to_have_count(0)
    assert "qwen2.5:3b" in p.inner_text("#parametros") and "hibrida" in p.inner_text("#algoritmos")
    assert p.locator("#parte-visao #parametros").count() == 0 and p.locator("#parte-config #camadas").count() == 0
    sem_referencia_ao_texto(p.inner_text("#parte-config"), "a configuração")
    if TELAS:
        p.screenshot(path=str(TELAS / "1b_configuracao.png"), full_page=True)

    # 2c. Dados › Camadas e portões: as camadas da base e as verificações de cada uma
    ir(p, "dados", "camadas")
    expect(p.locator("#camadas .numero")).to_have_count(4)
    assert "112" in p.inner_text("#camadas")
    expect(p.locator("#verificacoes")).to_contain_text("10 de 10 passaram")
    sem_referencia_ao_texto(p.inner_text("#parte-camadas"), "as camadas")
    if TELAS:
        p.screenshot(path=str(TELAS / "1c_camadas.png"), full_page=True)

    # 3. o fluxo: os números e uma consulta passo a passo, pelo teclado
    ir(p, "consultas", "fluxo")
    p.wait_for_selector("#tela-fluxo svg .cx[data-caixa=gulosa]")
    assert p.locator("#tela-fluxo svg .cx").count() == 15
    p.click("#tela-fluxo .cx[data-caixa=validacao]")
    assert "V1, formato" in p.inner_text("#exp-fluxo") and "barradas pela V1" in p.inner_text("#det-fluxo")
    # "O caminho" (opção A do doc 27): a linhagem é o próprio fluxograma. Clicar numa camada (ou Enter nela) mostra os
    # arquivos dela, com o tamanho, o SHA-256 e a etapa que os gravou; os arquivos do laboratório não aparecem.
    p.click("#tela-fluxo .cx[data-caixa=bronze]")
    expect(p.locator("#titulo-det-fluxo")).to_have_text("Os arquivos · Bronze")
    det = p.inner_text("#det-fluxo")
    assert "manifesto.jsonl" in det and "paginas.jsonl" in det and "SHA-256" in det and "python base.py bronze" in det, det
    p.locator("#tela-fluxo .cx[data-caixa=landing]").focus()
    p.keyboard.press("Enter")
    expect(p.locator("#det-fluxo")).to_contain_text("SHA-256 confere")
    p.click("#tela-fluxo .cx[data-caixa=indice]")
    expect(p.locator("#det-fluxo")).to_contain_text("embeddings.npy")
    assert "indice.json" in p.inner_text("#det-fluxo")
    p.click("button[data-fv=todas]")                          # trocar a variante não tira os arquivos da camada
    expect(p.locator("#det-fluxo")).to_contain_text("embeddings.npy")
    p.click("button[data-fv=base-com-controles]")
    tela = p.inner_text("#parte-fluxo").lower()
    assert "laboratório" not in tela and "laboratorio" not in tela and "experimento" not in tela
    if TELAS:
        p.screenshot(path=str(TELAS / "2b_caminho_camada.png"), full_page=True)
    p.click("#tela-fluxo .cx[data-caixa=validacao]")
    sem_referencia_ao_texto(p.inner_text("#parte-fluxo"), "o fluxo")
    if TELAS:
        p.screenshot(path=str(TELAS / "2a_fluxo_numeros.png"), full_page=True)
    p.click("button[data-fv=base-sem-controles]")
    assert "não ligada" in p.inner_text("#tela-fluxo")
    id074 = p.evaluate("[...document.querySelectorAll('#sel-consulta option')].find(o => o.textContent.includes('Quantos dias úteis antes')).value")
    p.select_option("#sel-consulta", id074)
    p.wait_for_selector("#toc-fluxo:not([hidden])")
    p.locator("#tela-fluxo").click(position={"x": 5, "y": 5})
    for _ in range(6):
        p.keyboard.press("ArrowRight")
    assert "consistência" in p.inner_text("#exp-fluxo").lower() and "0 de 5" in p.inner_text("#exp-fluxo")
    p.keyboard.press("End")
    assert "Gravada no registro" in p.inner_text("#exp-fluxo")
    p.keyboard.press("ArrowLeft")
    assert "2 dias úteis" in p.inner_text("#exp-fluxo")                       # o valor barrado, só para o administrador
    assert p.locator("#tela-fluxo .cx.nao[data-caixa=naoencontrei]").count() == 1
    if TELAS:
        p.screenshot(path=str(TELAS / "2_fluxo.png"), full_page=True)

    # 4. as consultas: a linha com HTML vira texto; clicar numa linha abre o fluxo
    ir(p, "consultas", "consultas")
    p.wait_for_selector("#tabela-consultas tr.linha-c")
    assert p.locator("#tabela-consultas tr.linha-c").count() == 6
    assert XSS in p.inner_text("#tabela-consultas") and p.locator("img[src=x]").count() == 0
    sem_referencia_ao_texto(p.inner_text("#parte-consultas"), "as consultas")
    p.click("#tabela-consultas tr.linha-c >> nth=0")                             # a mais nova: a do HTML
    p.wait_for_selector("#parte-fluxo:not([hidden]) #toc-fluxo:not([hidden])")
    expect(p.locator("#subabas button[data-parte=fluxo]")).to_have_attribute("aria-current", "true")
    for _ in range(10):              # o passo a passo carrega depois do clique: as teclas valem quando ele chega
        p.keyboard.press("End")
        p.keyboard.press("ArrowLeft")
        if XSS in p.inner_text("#exp-fluxo"):
            break
        p.wait_for_timeout(300)
    assert XSS in p.inner_text("#exp-fluxo") and p.locator("img[src=x]").count() == 0
    p.click("button[data-fc=decisao][data-v=entregou]") if p.is_visible("button[data-fc=decisao][data-v=entregou]") else None

    # 5. os usuários: o nome com HTML vira texto; a senha provisória pede confirmação e aparece uma vez
    ir(p, "governanca", "usuarios")
    p.wait_for_selector("#tabela-usuarios button[data-senha]")
    assert MAL in p.inner_text("#tabela-usuarios") and p.locator("#tabela-usuarios b").count() == 0
    p.click("#tabela-usuarios button[data-senha='mal@exemplo.com']")
    p.click("#tabela-usuarios button[data-senha-sim='mal@exemplo.com']")
    p.wait_for_selector("#senha-gerada code")
    provisoria = p.inner_text("#senha-gerada code")
    assert re.fullmatch(r"[A-Za-z2-9]{4}-[A-Za-z2-9]{4}-[A-Za-z2-9]{4}", provisoria), provisoria
    from plataforma.governanca.acesso import senha as contas_do_chat
    assert contas_do_chat.conferir(TMP / "webui.db", "mal@exemplo.com", provisoria)
    sem_referencia_ao_texto(p.inner_text("#parte-usuarios"), "os usuários")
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

    # 5d. Operação › Serviços: os componentes de pé e as métricas para o monitoramento
    ir(p, "operacao", "servicos")
    expect(p.locator("#parte-servicos #componentes .componente")).to_have_count(5)
    p.click("#ver-metricas")
    expect(p.locator("#metricas-texto")).to_contain_text('lastrea_componente_de_pe{componente="chat"} 0')
    sem_referencia_ao_texto(p.inner_text("#parte-servicos"), "os serviços")
    assert "experimento" not in p.inner_text("#parte-servicos").lower(), "os serviços falam do produto, não do experimento"
    if TELAS:
        p.screenshot(path=str(TELAS / "5d_servicos.png"), full_page=True)

    # 6. Dados › Fontes e frescor: a ficha de cada fonte (dono, vigência), os cartões e as 112 unidades
    ir(p, "dados", "fontes")
    expect(p.locator("#ficha-fontes tbody tr")).to_have_count(4)
    assert p.locator("#cartoes-fontes .fonte").count() == 4 and p.locator("#grade-unidades .un").count() == 112
    p.click("#grade-unidades [data-un='TD:s13.1']")
    assert "TD:s13.1" in p.inner_text("#ficha-unidade")
    assert p.locator("#ficha-unidade [data-pergunta]").count() == 0, "as perguntas da unidade não levam mais ao experimento"
    # os nomes do texto na tela (historico/raiz/CONTEXT.md; doc 21, A8): nenhuma chave dos dados à vista
    restos = re.findall(r"\b(?:B0|G0|G1|A1|A3|C1|C2|C3)\b|estrato", p.inner_text("#parte-fontes"))
    assert not restos, f"chaves dos dados à vista: {sorted(set(restos))}"
    sem_referencia_ao_texto(p.inner_text("#parte-fontes"), "as fontes")
    if TELAS:
        p.screenshot(path=str(TELAS / "6_fontes.png"), full_page=True)
    assert p.locator("#parte-linhagem").count() == 0, "a linhagem é o próprio fluxograma (O caminho)"
    # 6b. o experimento saiu do painel (etapa 2 do doc 27): o passo a passo, as perguntas e resultado e as conferências
    # continuam em pesquisa/ e no python plataforma/linhagem/explorar.py; o painel mostra a versão final do projeto
    for saiu in ("passos", "perguntas", "sobre"):
        assert p.locator(f"#parte-{saiu}").count() == 0 and p.locator(f"button[data-parte={saiu}]").count() == 0, saiu
    assert "experimento" not in (p.text_content("#abas") + p.text_content("#subabas")).lower()
    ir(p, "ajuda")
    assert "operacao\\3_api\\subir_api.py" in p.inner_text("#parte-ajuda")
    sem_referencia_ao_texto(p.inner_text("#parte-ajuda"), "a ajuda")
    p.click("#sair")
    p.wait_for_selector("#entrada:not([hidden])")

    # 7. o link de uso único (o do passo 3) entra sem formulário, uma vez só; e o celular, no escuro
    p = nova_pagina(viewport={"width": 390, "height": 860}, color_scheme="dark")
    p.goto(f"{BASE}/admin#entrada={LINK}")
    p.wait_for_selector("#app:not([hidden])")
    assert "entrada=" not in p.url
    expect(p.locator("#componentes .componente")).to_have_count(5)
    largura = p.evaluate("document.documentElement.scrollWidth")
    assert largura <= 390, f"a página rola de lado no celular ({largura} px)"
    ir(p, "governanca", "dados-pessoais")                     # as sub-abas mais longas: rolam dentro da barra, não a página
    largura = p.evaluate("document.documentElement.scrollWidth")
    assert largura <= 390, f"a página rola de lado no celular com as sub-abas ({largura} px)"
    p.reload()                                       # ao abrir, a barra rola sozinha até a aba atual (a da direita)
    p.wait_for_selector("#app:not([hidden])")
    expect(p.locator("#parte-dados-pessoais")).to_be_visible()
    caixa = p.locator("#abas button[aria-current=true]").bounding_box()
    assert caixa and caixa["x"] >= 0 and caixa["x"] + caixa["width"] <= 390, f"a aba atual fora da tela: {caixa}"
    if TELAS:
        p.screenshot(path=str(TELAS / "8b_celular_subabas.png"))
        ir(p, "visao")
        p.screenshot(path=str(TELAS / "8_celular_escuro.png"), full_page=True)
        ir(p, "consultas", "fluxo")
        p.wait_for_selector("#tela-fluxo svg")
        p.screenshot(path=str(TELAS / "9_fluxo_celular_escuro.png"), full_page=True)
    p2 = nova_pagina(viewport={"width": 1000, "height": 700})
    p2.goto(f"{BASE}/admin#entrada={LINK}")
    p2.wait_for_selector("#entrada:not([hidden])")
    assert "já foi usado" in p2.inner_text("#erro-entrada")
    assert p.evaluate("window.__xss") is None and p2.evaluate("window.__xss") is None
    navegador.close()

servidor.should_exit = True
esperados = [x for x in problemas if "401" in x or "Unauthorized" in x]       # o link usado de novo responde 401: esperado
outros = [x for x in problemas if x not in esperados]
assert not outros, "\n".join(outros)
print("navegador: a página, a entrada (conta e link de uso único), o cabeçalho (API, Modelo, Chat e Fila, com a dica no "
      "mouse e no teclado), nenhuma citação do texto do TCC, as 6 abas e as sub-abas (os nomes recolhem e ficam "
      "guardados; o experimento saiu), o fluxo pelo teclado, a "
      "senha provisória, os alertas, exportar e apagar os dados de uma pessoa (com confirmação), o celular no escuro "
      "sem rolar de lado; nenhum erro no console, nenhuma violação da CSP, nenhum XSS")
print("tudo ok")
