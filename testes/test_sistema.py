"""Autoteste do sistema (a Lastrea em uso), sem Ollama e sem rede. Rode na raiz do repositório:

  python testes/test_sistema.py
  python testes/test_sistema.py --codigo C:\\...\\experimento --dados C:\\...\\experimento\\dados

1. Equivalência: as 106 perguntas passam pelo caminho de resposta do sistema com as respostas GRAVADAS do
   modelo (o modo reprodução, sistema/modelos/gravado.py, devolve para cada mensagem, temperatura e semente o texto gravado na
   bronze) e com as listas gravadas da busca densa (vetorizar a pergunta pediria o Ollama). O sistema tem de
   montar exatamente o contexto e a mensagem gravados e decidir igual ao `avaliar.julgar` do experimento nas
   quatro combinações de controles: RAG (nenhum), RAG+V (validação), RAG+C (consistência) e RAG+C+V (os dois),
   que no código do experimento se chamam G0, G1, A1 e A3. E, sem o
   gabarito, com o tipo pedido tirado da pergunta, como no chat.
2. Contratos: as buscas e os controles dos registros cumprem o contrato; uma busca nova entra sem mudar o
   caminho de resposta; as variantes só usam nomes que existem.
3. Chave: geração, hash, comparação e o comando que grava os dois .env.
4. API (precisa de fastapi e httpx: pip install -r requirements.txt): a chave é exigida; os modelos;
   a resposta com a citação; o "não encontrei" sem o valor barrado; o streaming com sinal de vida; as tarefas
   do Open WebUI sem chamar o LLM; o Ollama fora do ar; o modo reprodução; o registro no SQLite; o painel do
   administrador (só leitura, com a chave).

Termina em "tudo ok"; qualquer falha para com AssertionError. Confere no fim que a pasta dados não mudou.
"""
import argparse
import contextlib
import hashlib
import io
import json
import logging
import os
import shutil
import sys
import tempfile
import time
import urllib.error
import warnings
from pathlib import Path

# o Starlette avisa que o cliente de teste vai trocar de biblioteca (httpx2); o aviso não afeta o teste
warnings.filterwarnings("ignore", message=".*httpx2.*")

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent                                             # a raiz do repositório (a que contém sistema/)
p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument("--codigo", type=Path, default=RAIZ / "experimento")
p.add_argument("--dados", type=Path)
a = p.parse_args()
CODIGO, DADOS = a.codigo.resolve(), (a.dados or a.codigo / "dados").resolve()
TMP = Path(tempfile.mkdtemp(prefix="sistema-teste-"))
CHAVE = "tcc-chave-so-do-teste"
TAU = json.loads((DADOS / "laboratorio" / "tau.json").read_text(encoding="utf-8"))["tau"]

# A configuração do teste vence a do sistema/.env (o ambiente vence o arquivo): o código e os dados pedidos,
# um banco temporário, a chave do teste e um Ollama num endereço onde não há nada (nenhuma chamada real escapa).
os.environ.update({"LASTREA_CODIGO": str(CODIGO), "LASTREA_DADOS": str(DADOS),
                   "LASTREA_BANCO": str(TMP / "consultas.sqlite"), "LASTREA_OLLAMA": "http://127.0.0.1:9",
                   "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
                   "LASTREA_TAU": str(TAU), "LASTREA_M": "5", "LASTREA_K": "5",
                   "LASTREA_WEBUI_DB": str(TMP / "webui.db")})
sys.path.insert(0, str(RAIZ))
logging.getLogger("lastrea").addHandler(logging.NullHandler())       # os erros simulados não poluem a saída

from sistema import busca as registro_buscas  # noqa: E402
from sistema import controles as registro_controles  # noqa: E402
from sistema.acesso import chave_api  # noqa: E402
from sistema.acesso.__main__ import main as gravar_chaves  # noqa: E402
from sistema.configuracao import VARIANTES, carregar, ler_env  # noqa: E402
from sistema.congelado import base  # noqa: E402
from sistema.modelos.gravado import ForaDaGravacao, Gravacao  # noqa: E402
from sistema.resposta import tipo_pedido  # noqa: E402
from sistema.resposta.responder import responder  # noqa: E402

import avaliar  # noqa: E402  (o laboratório congelado: o juiz do experimento)


def impressao(pasta: Path) -> str:
    """Um hash de todos os arquivos da pasta (nome + conteúdo): se qualquer byte mudar, muda."""
    h = hashlib.sha256()
    for f in sorted(x for x in pasta.rglob("*") if x.is_file()):
        h.update(str(f.relative_to(pasta)).encode())
        h.update(f.read_bytes())
    return h.hexdigest()


antes = impressao(DADOS)


# ---------------------------------------------------------------- 1. equivalência com o experimento
perguntas, unidades, vigentes = avaliar.carregar(DADOS)
julgadas = {linha["id"]: linha for linha in avaliar.julgar(perguntas, vigentes, unidades, TAU)}
assert len(perguntas) == len(julgadas) == 106

info = json.loads((DADOS / "gold" / "indice.json").read_text(encoding="utf-8"))
indice_sha = info["ids_sha"] + "-" + info["digest_embed"][:12]
buscas = {r["pergunta_id"]: r for r in base.ler_jsonl(DADOS / "bronze" / "buscas.jsonl") if r["indice_sha"] == indice_sha}
# O modo reprodução (modelos/gravado.py): a busca densa e o LLM devolvem o que o experimento gravou. Se o
# sistema montar uma mensagem diferente da gravada, não há o que devolver (ForaDaGravacao) e o teste para:
# é assim que o teste prova que o contexto e a mensagem são os do experimento.
gravacao = Gravacao(DADOS)
gold = base.ler_jsonl(DADOS / "gold" / "unidades.jsonl")
indice = base.Indice(gold, np.zeros((len(gold), 1), np.float32), embedder=None)     # vetores não são usados
indice.densa = gravacao.densa
buscas_reg, controles_reg = registro_buscas.montar(indice), registro_controles.montar()
# as chaves são os códigos do experimento (no texto: G0 = RAG, G1 = RAG+V, A1 = RAG+C, A3 = RAG+C+V)
CONJUNTOS = {"G0": [], "G1": ["validacao"], "A1": ["consistencia"], "A3": ["validacao", "consistencia"]}
chamadas = dict.fromkeys(CONJUNTOS, 0)
for q in perguntas:
    j, gravada, rag = julgadas[q["id"]], buscas[q["id"]], vigentes[(q["id"], "rag")]
    for nome in ("bm25", "densa", "hibrida"):                  # as três buscas devolvem as listas gravadas
        assert buscas_reg[nome].buscar(q["pergunta"], 20) == gravada[nome], (q["id"], nome)
    for config, nomes in CONJUNTOS.items():
        antes_chamadas = gravacao.chamadas
        r = responder(q["pergunta"], indice, buscas_reg["hibrida"], [controles_reg[n] for n in nomes],
                      gravacao.chamar, TAU, m=5, k=5, tipo=q["tipo"])
        chamadas[config] += gravacao.chamadas - antes_chamadas
        assert r.contexto == rag[-1]["contexto"], (q["id"], config)
        assert r.entregou == j["entrega"][config], (q["id"], config, r.motivo)
        if r.entregou:
            assert base.canonico(r.gulosa, q["tipo"]) == j["valor"], (q["id"], config)
        if "validacao" in nomes and j["motivo"]:
            assert r.motivo == f"validacao:{j['motivo']}", (q["id"], config, r.motivo)
        if r.s is not None:
            assert r.s == j["s"], (q["id"], config)
experimento = 6 * len(perguntas)                               # o experimento fez sempre 1 gulosa + 5 amostras
assert chamadas["G0"] == chamadas["G1"] == len(perguntas) and chamadas["A3"] < chamadas["A1"] < experimento, chamadas
print(f"equivalência: 106 perguntas × 4 combinações de controles decidem igual ao experimento, com o contexto e a "
      f"mensagem gravados; o artefato (RAG+C+V) com {chamadas['A3']} chamadas ao LLM, contra {experimento} no experimento")
for pedido in (lambda: gravacao.chamar(base.PROMPT, "PERGUNTA: uma que ninguém gravou", 0.0, 2026),
               lambda: gravacao.densa("uma pergunta fora do gabarito", 20)):
    try:
        pedido()
        raise AssertionError("a gravação respondeu o que não gravou")
    except ForaDaGravacao:
        pass

# No chat não há gabarito: o tipo pedido sai das regras de sistema/resposta/tipo_pedido.py. Elas foram escritas
# olhando estas mesmas perguntas, então os números abaixo são otimistas; servem para notar se uma mudança nas
# regras piora alguma coisa. A diferença que sobra é a p084 ("Qual o CUSTO de aquisição...": as regras pedem um
# valor em reais; o gabarito, o número 0).
tipos_iguais = [q["id"] for q in perguntas if tipo_pedido.classificar(q["pergunta"]) == q["tipo"]]
decisoes_iguais = []
for q in perguntas:
    r = responder(q["pergunta"], indice, buscas_reg["hibrida"],
                  [controles_reg["validacao"], controles_reg["consistencia"]], gravacao.chamar, TAU)
    decisoes_iguais += [q["id"]] * (r.entregou == julgadas[q["id"]]["entrega"]["A3"])
assert len(tipos_iguais) == len(decisoes_iguais) == 105 and "p084" not in decisoes_iguais
print("sem o gabarito, como no chat: o tipo pedido tirado da pergunta bate com o gabarito em 105 de 106, e o "
      "artefato (RAG+C+V) decide igual ao experimento em 105 de 106 (só a p084 muda)")

# ---------------------------------------------------------------- 2. contratos e registros
for nome, busca in buscas_reg.items():
    assert busca.nome == nome and busca.descricao and callable(busca.buscar)
for nome, controle in controles_reg.items():
    assert controle.nome == nome and controle.descricao and callable(controle.avaliar)
    assert isinstance(controle.precisa_amostras, bool)
assert len({v.id for v in VARIANTES}) == len(VARIANTES)
for v in VARIANTES:
    assert v.recuperador in registro_buscas.REGISTRO and all(c in registro_controles.REGISTRO for c in v.controles)


class SoUmaUnidade:
    """Uma busca de brinquedo, criada aqui: o caminho de resposta aceita qualquer classe que cumpra o contrato."""
    nome, descricao = "so-uma", "devolve sempre a mesma unidade"

    def buscar(self, pergunta, n=20):
        return ["TD:s13.1"]


def llm_fixo(sistema, usuario, temperatura, semente):
    return {"message": {"content": '{"status": "RESPONDE", "resposta": "18h", "citacao": "T1"}'}, "done_reason": "stop"}


r = responder("A partir de que horas a aplicação aparece no extrato?", indice, SoUmaUnidade(),
              list(controles_reg.values()), llm_fixo, TAU)
assert r.contexto[0] == "TD:s13.1" and r.entregou and r.resposta == "18h" and r.s == 1.0 and r.chamadas == 6, r
print(f"contratos: {len(buscas_reg)} buscas e {len(controles_reg)} controles nos registros (o do papel do valor é "
      "experimental); uma busca nova entra sem mudar o caminho de resposta")

# ---------------------------------------------------------------- 3. chave da API e os .env
k1, k2 = chave_api.gerar(), chave_api.gerar()
assert k1 != k2 and k1.startswith(chave_api.PREFIXO) and len(k1) > 40
h1 = chave_api.resumo(k1)
assert len(h1) == 64 and chave_api.confere(k1, h1) and not chave_api.confere(k2, h1)
assert not chave_api.confere("", h1) and not chave_api.confere(None, h1) and not chave_api.confere(k1, "")
pasta = TMP / "sistema"
(pasta / "chat").mkdir(parents=True)
(pasta / "chat" / ".env.exemplo").write_text("# OAuth do Google\nGOOGLE_CLIENT_ID=\nOPENAI_API_KEY=\n",
                                                          encoding="utf-8")
with contextlib.redirect_stdout(io.StringIO()):
    gravar_chaves(pasta)
    env1, web1 = ler_env(pasta / ".env"), ler_env(pasta / "chat" / ".env")
    gravar_chaves(pasta)                                       # de novo: troca a chave, mantém o segredo das sessões
env2, web2 = ler_env(pasta / ".env"), ler_env(pasta / "chat" / ".env")
assert chave_api.confere(web1["OPENAI_API_KEY"], env1["LASTREA_CHAVE_API_SHA256"])
assert chave_api.confere(web2["OPENAI_API_KEY"], env2["LASTREA_CHAVE_API_SHA256"])
assert web2["OPENAI_API_KEY"] != web1["OPENAI_API_KEY"] and web2["WEBUI_SECRET_KEY"] == web1["WEBUI_SECRET_KEY"]
texto_env = (pasta / "chat" / ".env").read_text(encoding="utf-8")
assert texto_env.count("OPENAI_API_KEY=") == 1 and "# OAuth do Google" in texto_env and "GOOGLE_CLIENT_ID=" in texto_env
assert k1 not in (pasta / ".env").read_text(encoding="utf-8")
# um .env de antes de 22/10 (PLATAFORMA_...): a chave nova sai com o nome novo, e a linha antiga some
(pasta / ".env").write_text("# comentário\nPLATAFORMA_CHAVE_API_SHA256=hash-antigo\nPLATAFORMA_PORTA=8123\n", encoding="utf-8")
with contextlib.redirect_stdout(io.StringIO()):
    gravar_chaves(pasta)
env3 = ler_env(pasta / ".env")
assert "PLATAFORMA_CHAVE_API_SHA256" not in env3 and env3["PLATAFORMA_PORTA"] == "8123" and "# comentário" in (pasta / ".env").read_text(encoding="utf-8")
assert chave_api.confere(ler_env(pasta / "chat" / ".env")["OPENAI_API_KEY"], env3["LASTREA_CHAVE_API_SHA256"])
os.environ["PLATAFORMA_PORTA"] = "8123"                        # o nome antigo ainda vale, se o novo não estiver
assert carregar().porta == 8123
os.environ["LASTREA_PORTA"] = "8124"                           # e o novo vence o antigo
assert carregar().porta == 8124
del os.environ["PLATAFORMA_PORTA"], os.environ["LASTREA_PORTA"]
print("chave: aleatória, guardada só como hash, comparada em tempo constante; os .env gravados e regravados; "
      "os nomes antigos (PLATAFORMA_) ainda valem")

# o iniciar_chat: o .env vence o terminal, os três padrões e o lugar dos dados (fora do repositório)
from sistema.chat import iniciar_chat  # noqa: E402

(TMP / "chat.env").write_text("OPENAI_API_KEY=chave-x\nWEBUI_NAME=Outro nome\n", encoding="utf-8")
local_antes = os.environ.get("LOCALAPPDATA")
os.environ["LOCALAPPDATA"], os.environ["OPENAI_API_KEY"] = str(TMP / "local"), "a-do-terminal"
amb = iniciar_chat.ambiente(TMP / "chat.env")
assert amb["OPENAI_API_KEY"] == "chave-x" and amb["WEBUI_NAME"] == "Outro nome" and amb["RAG_EMBEDDING_ENGINE"] == "ollama"
assert Path(amb["DATA_DIR"]) == TMP / "local" / "tcc-open-webui" / "dados" == iniciar_chat.caminhos()["dados"]
assert iniciar_chat.comando(Path("open-webui"))[1:] == ["serve", "--host", "127.0.0.1", "--port", "3000"]
del os.environ["OPENAI_API_KEY"]
if local_antes is None:
    del os.environ["LOCALAPPDATA"]
else:
    os.environ["LOCALAPPDATA"] = local_antes
print("iniciar_chat: o .env vence o terminal; os padrões e a pasta de dados fora do repositório")

# ---------------------------------------------------------------- 4. a API
try:
    from fastapi.testclient import TestClient
except ImportError:                                            # sem fastapi/httpx: só a API fica de fora
    TestClient = None

if TestClient is None:
    print("api: pulada (instale com: pip install -r requirements.txt)")
else:
    from sistema.api import app as modulo_app

    cfg = carregar()
    estado = modulo_app.montar_estado(cfg, reproducao=True)     # o mesmo caminho do `iniciar --reproducao`
    gravada = estado.chamar.__self__                            # o objeto Gravacao por trás do método
    assert estado.modo == "reprodução" and len(estado.fontes) == 4 and sum(f["unidades"] for f in estado.fontes) == 110
    cliente = TestClient(modulo_app.criar_app(estado))
    H = {"Authorization": f"Bearer {CHAVE}"}
    texto_de = {q["id"]: q["pergunta"] for q in perguntas}

    def chat(modelo, pergunta, **extra):
        r = cliente.post("/v1/chat/completions", headers={**H, **extra.pop("headers", {})},
                         json={"model": modelo, "messages": [{"role": "user", "content": pergunta}], **extra})
        assert r.status_code == 200, r.text
        return r.json()["choices"][0]["message"]["content"]

    assert cliente.get("/").json()["saude"] == "/saude"          # a raiz aponta para onde ir, sem pedir chave
    saude = cliente.get("/saude")
    assert saude.status_code == 200 and saude.json()["unidades"] == 110 and saude.json()["modo"] == "reprodução"
    for cabecalho in ({}, {"Authorization": "Bearer errada"}, {"Authorization": f"Basic {CHAVE}"}):
        assert cliente.get("/v1/models", headers=cabecalho).status_code == 401
        assert cliente.post("/v1/chat/completions", headers=cabecalho, json={}).status_code == 401
    modelos = cliente.get("/v1/models", headers=H).json()["data"]
    assert [m["id"] for m in modelos] == [v.id for v in VARIANTES] and modelos[0]["name"].endswith("· gravado")
    r = cliente.post("/v1/chat/completions", headers=H, json={"model": "gpt-4", "messages": []})
    assert r.status_code == 404 and "base-com-controles" in r.json()["error"]["message"]

    # p076: o modelo respondeu 9h30 citando um trecho sem esse valor; a V3 barra (o certo é 18h)
    for modelo in ("base-com-controles", "base-so-validacao"):
        t = chat(modelo, texto_de["p076"])
        assert t.startswith("Não encontrei") and "regra V3" in t and "9h30" not in t and "Regras do Tesouro" in t, t
    t = chat("base-sem-controles", texto_de["p076"])
    assert t.startswith("**9h30**") and "Sem controle" in t, t
    # p074: a validação aprova "2 dias úteis" (errado; o certo é 4), e a consistência barra (0 de 5 amostras)
    t = chat("base-so-validacao", texto_de["p074"])
    assert t.startswith("**2 dias úteis**") and "Conferido: formato, citação e ancoragem conferidos" in t, t
    t = chat("base-com-controles", texto_de["p074"])
    assert t.startswith("Não encontrei") and "0 de 5 amostras" in t and "2 dias" not in t, t
    # p007: o FGCoop não está na base; sem controle, o modelo inventa "250.000"; a V1 barra (pede valor em reais)
    assert chat("base-sem-controles", texto_de["p007"]).startswith("**250.000**")
    t = chat("base-com-controles", texto_de["p007"])
    assert "a pergunta pede um valor em reais" in t and "250" not in t, t
    # p016 e p001: entregues, com a fonte oficial, a linha do trecho e a consistência
    t = chat("base-com-controles", texto_de["p016"])
    assert t.startswith("**0,20%**") and "\n> A taxa de custódia de 0,2% ao ano é calculada" in t and "5 de 5" in t, t
    assert "Essa taxa é aplicada" not in t, t                  # só a frase com o valor, não o parágrafo
    t = chat("base-com-controles", texto_de["p001"], headers={"X-OpenWebUI-User-Email": "usuaria@exemplo.com"})
    assert t.startswith("**sim**") and "Fonte: [Perguntas e Respostas IRPF 2026](https://" in t and "5 de 5" in t, t
    # p012: o modelo se absteve
    assert "o modelo não achou a resposta nos trechos da base" in chat("base-com-controles", texto_de["p012"])
    # conteúdo em partes (o formato com anexos)
    r = cliente.post("/v1/chat/completions", headers=H, json={"model": "base-sem-controles", "messages": [
        {"role": "user", "content": [{"type": "text", "text": texto_de["p076"]}, {"type": "image_url"}]}]})
    assert r.json()["choices"][0]["message"]["content"].startswith("**9h30**")
    # uma pergunta sem gravação, no modo reprodução
    assert chat("base-com-controles", "Qual a cor do logotipo do FGC?").startswith("Modo reprodução")

    # streaming: papel, texto, fim e [DONE]; com o modelo lento, linhas de sinal de vida no meio
    chamar = estado.chamar
    modulo_app.ESPERA_KEEPALIVE, estado.chamar = 0.05, lambda *x: (time.sleep(0.03), chamar(*x))[1]
    pedido = {"model": "base-com-controles", "stream": True, "messages": [{"role": "user", "content": texto_de["p001"]}]}
    with cliente.stream("POST", "/v1/chat/completions", headers=H, json=pedido) as r:
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
        linhas = [linha for linha in r.iter_lines() if linha]
    estado.chamar, modulo_app.ESPERA_KEEPALIVE = chamar, 10
    dados = [json.loads(linha[6:]) for linha in linhas if linha.startswith("data: {")]
    assert linhas[-1] == "data: [DONE]" and any(linha.startswith(": ") for linha in linhas)
    assert dados[0]["choices"][0]["delta"]["role"] == "assistant" and dados[-1]["choices"][0]["finish_reason"] == "stop"
    texto_em_partes = "".join(d["choices"][0]["delta"].get("content", "") for d in dados)
    assert texto_em_partes == chat("base-com-controles", texto_de["p001"])

    # tarefas de fundo do Open WebUI e pergunta longa: respondidas sem chamar o LLM e sem registro
    n_registros, n_chamadas = len(estado.registro.ultimas(1000)), gravada.chamadas
    titulo = chat("base-com-controles", '### Task:\nGenerate a concise title.\nJSON format: { "title": "..." }')
    assert json.loads(titulo) == {"title": "Consulta à base"}
    sugestoes = chat("base-com-controles", '### Task:\nSuggest follow-ups. JSON format: { "follow_ups": [] }')
    assert json.loads(sugestoes) == {"follow_ups": []}
    assert "mais de 2000 caracteres" in chat("base-com-controles", "a" * 2001)
    assert gravada.chamadas == n_chamadas and len(estado.registro.ultimas(1000)) == n_registros

    # /perguntar e /fontes
    r = cliente.post("/perguntar", headers=H, json={"pergunta": texto_de["p074"], "variante": "base-so-validacao"}).json()
    assert r["entregou"] and r["resposta"] == "2 dias úteis" and r["citacao"]["id"] and r["chamadas"] == 1, r
    r = cliente.post("/perguntar", headers=H, json={"pergunta": texto_de["p074"]}).json()
    assert not r["entregou"] and r["motivo"] == "consistencia" and r["s"] == 0.0 and "2 dias" not in json.dumps(r), r
    assert cliente.post("/perguntar", headers=H, json={"variante": "base-com-controles"}).status_code == 400
    assert [f["fonte"] for f in cliente.get("/fontes", headers=H).json()["fontes"]] == ["B3-TD", "FGC", "RFB-IRPF", "TD"]

    # Ollama fora do ar (no modo ao vivo): uma mensagem clara no chat, nada registrado
    def ollama_fechado(*_):
        raise urllib.error.URLError("conexão recusada")
    estado.chamar, n_registros = ollama_fechado, len(estado.registro.ultimas(1000))
    assert "o Ollama não respondeu" in chat("base-com-controles", texto_de["p001"])
    assert cliente.post("/perguntar", headers=H, json={"pergunta": texto_de["p001"]}).status_code == 503
    assert len(estado.registro.ultimas(1000)) == n_registros
    estado.chamar = chamar

    # o registro: cada consulta, com o valor barrado guardado só para o administrador
    linhas = estado.registro.ultimas(1000)
    barrada = next(x for x in linhas if x["variante"] == "base-com-controles" and x["pergunta"] == texto_de["p074"])
    assert not barrada["entregou"] and barrada["resposta"] is None and barrada["motivo"] == "consistencia"
    assert barrada["detalhes"]["gulosa"]["resposta"] == "2 dias úteis" and barrada["chamadas"] == 6
    assert any(x["usuario"] == "usuaria@exemplo.com" and x["entregou"] and x["citacao"] for x in linhas)
    print(f"api: chave exigida, 3 variantes, resposta com fonte, 'não encontrei' sem o valor barrado, streaming, "
          f"tarefas sem LLM, Ollama fora do ar, modo reprodução e {len(linhas)} consultas no SQLite")

    # o painel do administrador (sistema/painel/): a página abre sem chave e não traz dado nenhum; os dados
    # vêm de /admin/estado e /admin/consultas, que exigem a chave
    pagina = cliente.get("/admin")
    assert pagina.status_code == 200 and "<title>Lastrea · administrador</title>" in pagina.text, pagina.text[:200]
    assert "{{NOME}}" not in pagina.text and texto_de["p074"] not in pagina.text
    csp = pagina.headers["content-security-policy"]
    assert "script-src 'sha256-" in csp and "unsafe-inline" not in csp and "frame-ancestors 'none'" in csp, csp
    for caminho in ("/admin/estado", "/admin/consultas"):
        for cabecalho in ({}, {"Authorization": "Bearer errada"}):
            assert cliente.get(caminho, headers=cabecalho).status_code == 401
    adm = cliente.get("/admin/estado", headers=H).json()
    camadas = adm["camadas"]
    assert adm["sistema"] == "Lastrea" and adm["modo"] == "reprodução" and adm["parametros"]["tau"] == TAU
    assert camadas["fontes"] == 4 and camadas["publicadas"] == 110 == sum(f["unidades"] for f in adm["fontes"])
    assert camadas["unidades"] == camadas["publicadas"] + camadas["quarentena"] == 110 + len(adm["quarentena"])
    assert [v["id"] for v in adm["variantes"]] == [v.id for v in VARIANTES]
    assert set(adm["buscas"]) == set(registro_buscas.REGISTRO) and set(adm["controles"]) == set(registro_controles.REGISTRO)
    assert cliente.get("/admin/consultas?n=0", headers=H).status_code == 422
    consultas_adm = cliente.get("/admin/consultas?n=500", headers=H).json()["consultas"]
    assert len(consultas_adm) == len(linhas) and all("detalhes" not in x for x in consultas_adm)
    barrada = next(x for x in consultas_adm if x["variante"] == "base-com-controles" and x["pergunta"] == texto_de["p074"])
    assert barrada["barrado"] == "2 dias úteis" and barrada["resposta"] is None and barrada["motivo"] == "consistencia"
    assert all(x["barrado"] is None for x in consultas_adm if x["entregou"])
    print(f"admin: página sem dados e com CSP; estado e consultas só com a chave; {camadas['publicadas']} publicadas "
          f"+ {camadas['quarentena']} na quarentena; o valor barrado aparece só aqui")

assert impressao(DADOS) == antes, "a pasta dados mudou durante o teste"
print("pasta dados intacta")
shutil.rmtree(TMP, ignore_errors=True)                          # o banco e os .env do teste
print("tudo ok")
