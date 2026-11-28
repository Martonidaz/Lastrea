"""Autoteste do sistema (a Lastrea em uso), sem Ollama e sem rede. Rode em C:\\Lastrea\\lastrea, a pasta do repositório:

  python tests/test_system.py
  python tests/test_system.py --codigo C:\\...\\experimento --dados C:\\...\\experimento\\dados

1. Equivalência: as 106 perguntas passam pelo caminho de resposta do sistema com as respostas GRAVADAS do
   modelo (o modo reprodução, lastrea/serving/models/recorded.py, devolve para cada mensagem, temperatura e semente o
   texto gravado na bronze) e com as listas gravadas da busca densa (vetorizar a pergunta pediria o Ollama). O
   sistema tem de montar exatamente o contexto e a mensagem gravados e decidir igual ao `avaliar.julgar` do
   experimento nas quatro combinações de controles: RAG (nenhum), RAG+V (validação), RAG+C (consistência) e
   RAG+C+V (os dois), que no código do experimento se chamam G0, G1, A1 e A3. E, sem o gabarito, com o tipo
   pedido tirado da pergunta, como no chat.
2. Contratos: as buscas e os controles dos registros cumprem o contrato; uma busca nova entra sem mudar o
   caminho de resposta; as variantes só usam nomes que existem.
3. Chave e configuração: geração, hash, comparação e o comando que grava os dois .env; os nomes LASTREA_ e os
   antigos (PLATAFORMA_), que ainda valem; o ambiente que o chat/open_webui.py passa ao Open WebUI.
4. API (precisa de fastapi e httpx: pip install -r requirements.txt): a chave é exigida; os modelos;
   a resposta com a citação; o "não encontrei" sem o valor barrado; o streaming com sinal de vida; as tarefas
   do Open WebUI sem chamar o LLM; o Ollama fora do ar; o modo reprodução; o registro no SQLite.
5. Painel do administrador, pela API, com um banco do chat falso: a entrada (conta de administrador, chave,
   link de uso único), a trava depois de 5 erros, a sessão de 12 horas e o sair; os números do fluxo de cada
   variante; uma consulta passo a passo; os usuários e a senha provisória; a linhagem comprimida.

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
import sqlite3
import tempfile
import time
import urllib.error
import warnings
from pathlib import Path

# o Starlette avisa que o cliente de teste vai trocar de biblioteca (httpx2); o aviso não afeta o teste
warnings.filterwarnings("ignore", message=".*httpx2.*")

import numpy as np

from lastrea import paths

AQUI = Path(__file__).resolve().parent
RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument("--codigo", type=Path, default=paths.EXPERIMENTO)
p.add_argument("--dados", type=Path)
a = p.parse_args()
CODIGO, DADOS = a.codigo.resolve(), (a.dados or a.codigo / "dados").resolve()
TMP = Path(tempfile.mkdtemp(prefix="sistema-teste-"))
CHAVE = "tcc-chave-so-do-teste"
TAU = json.loads((DADOS / "laboratorio" / "tau.json").read_text(encoding="utf-8"))["tau"]

# A configuração do teste vence a do lastrea/.env (o ambiente vence o arquivo): o código e os dados pedidos,
# um banco temporário, a chave do teste e um Ollama num endereço onde não há nada (nenhuma chamada real escapa).
os.environ.update(
    {
        "LASTREA_CODIGO": str(CODIGO),
        "LASTREA_DADOS": str(DADOS),
        "LASTREA_BANCO": str(TMP / "queries.sqlite"),
        "LASTREA_OLLAMA": "http://127.0.0.1:9",
        "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
        "LASTREA_TAU": str(TAU),
        "LASTREA_M": "5",
        "LASTREA_K": "5",
        "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
    }
)
logging.getLogger("lastrea").addHandler(logging.NullHandler())  # os erros simulados não poluem a saída

from lastrea.configuration import VARIANTES, carregar, ler_env  # noqa: E402
from lastrea.frozen import base, importar  # noqa: E402

avaliar = importar("avaliar")  # o laboratório congelado: o juiz do experimento
from lastrea.gates import delivery as registro_controles  # noqa: E402
from lastrea.governance.access import api_key as chave_api  # noqa: E402
from lastrea.governance.access.__main__ import main as gravar_chaves  # noqa: E402
from lastrea.serving import search as registro_buscas  # noqa: E402
from lastrea.serving.answer import requested_type as tipo_pedido  # noqa: E402
from lastrea.serving.answer.respond import responder  # noqa: E402
from lastrea.serving.models.recorded import ForaDaGravacao, Gravacao  # noqa: E402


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
buscas = {
    r["pergunta_id"]: r for r in base.ler_jsonl(DADOS / "bronze" / "buscas.jsonl") if r["indice_sha"] == indice_sha
}
# O modo reprodução (modelos/gravado.py): a busca densa e o LLM devolvem o que o experimento gravou. Se o
# sistema montar uma mensagem diferente da gravada, não há o que devolver (ForaDaGravacao) e o teste para:
# é assim que o teste prova que o contexto e a mensagem são os do experimento.
gravacao = Gravacao(DADOS)
gold = base.ler_jsonl(DADOS / "gold" / "unidades.jsonl")
indice = base.Indice(gold, np.zeros((len(gold), 1), np.float32), embedder=None)  # vetores não são usados
indice.densa = gravacao.densa
buscas_reg, controles_reg = registro_buscas.montar(indice), registro_controles.montar()
# as chaves são os códigos do experimento (no texto: G0 = RAG, G1 = RAG+V, A1 = RAG+C, A3 = RAG+C+V)
CONJUNTOS = {"G0": [], "G1": ["validacao"], "A1": ["consistencia"], "A3": ["validacao", "consistencia"]}
chamadas = dict.fromkeys(CONJUNTOS, 0)
for q in perguntas:
    j, gravada, rag = julgadas[q["id"]], buscas[q["id"]], vigentes[(q["id"], "rag")]
    for nome in ("bm25", "densa", "hibrida"):  # as três buscas devolvem as listas gravadas
        assert buscas_reg[nome].buscar(q["pergunta"], 20) == gravada[nome], (q["id"], nome)
    for config, nomes in CONJUNTOS.items():
        antes_chamadas = gravacao.chamadas
        r = responder(
            q["pergunta"],
            indice,
            buscas_reg["hibrida"],
            [controles_reg[n] for n in nomes],
            gravacao.chamar,
            TAU,
            m=5,
            k=5,
            tipo=q["tipo"],
        )
        chamadas[config] += gravacao.chamadas - antes_chamadas
        assert r.contexto == rag[-1]["contexto"], (q["id"], config)
        assert r.entregou == j["entrega"][config], (q["id"], config, r.motivo)
        if r.entregou:
            assert base.canonico(r.gulosa, q["tipo"]) == j["valor"], (q["id"], config)
        if "validacao" in nomes and j["motivo"]:
            assert r.motivo == f"validacao:{j['motivo']}", (q["id"], config, r.motivo)
        if r.s is not None:
            assert r.s == j["s"], (q["id"], config)
experimento = 6 * len(perguntas)  # o experimento fez sempre 1 gulosa + 5 amostras
assert chamadas["G0"] == chamadas["G1"] == len(perguntas) and chamadas["A3"] < chamadas["A1"] < experimento, chamadas
print(
    f"equivalência: 106 perguntas × 4 combinações de controles decidem igual ao experimento, com o contexto e a "
    f"mensagem gravados; o artefato (RAG+C+V) com {chamadas['A3']} chamadas ao LLM, contra {experimento} no experimento"
)
# 18/11 (Fluxo 3D, etapa 1; autorizado pelo Daniel em 18/11): o LLM puro (B0 no experimento, "Modelo sozinho (LLM)"
# no chat) decide igual ao experimento nas 106. Ele não busca nada: uma chamada com o PROMPT_SEM_BASE, só a pergunta,
# T = 0 e semente 2026; entrega se o modelo disse RESPONDE (a regra do B0 no avaliar.julgar). A saída lida tem de ser a
# mesma que o experimento gravou para a execução "sem_base".
from lastrea.serving.answer.without_base import responder_sem_base  # noqa: E402

b0_entregues = 0
for q in perguntas:
    antes_chamadas = gravacao.chamadas
    r = responder_sem_base(q["pergunta"], gravacao.chamar)
    sem = vigentes[(q["id"], "sem_base")][-1]
    assert r.entregou == julgadas[q["id"]]["entrega"]["B0"], (q["id"], r.motivo)
    assert r.gulosa == base.ler_saida(sem) and r.contexto == [] and r.busca == [] and r.citacao is None, q["id"]
    assert r.chamadas == 1 == gravacao.chamadas - antes_chamadas and r.s is None and r.controles == {}, q["id"]
    b0_entregues += r.entregou
assert b0_entregues == sum(j["entrega"]["B0"] for j in julgadas.values())
print(
    f"equivalência: o LLM puro (B0) decide igual ao experimento nas 106, com a saída gravada; entregou {b0_entregues}"
)
for pedido in (
    lambda: gravacao.chamar(base.PROMPT, "PERGUNTA: uma que ninguém gravou", 0.0, 2026),
    lambda: gravacao.densa("uma pergunta fora do gabarito", 20),
):
    try:
        pedido()
        raise AssertionError("a gravação respondeu o que não gravou")
    except ForaDaGravacao:
        pass

# No chat não há gabarito: o tipo pedido sai das regras de lastrea/serving/answer/requested_type.py. Elas foram escritas
# olhando estas mesmas perguntas, então os números abaixo são otimistas; servem para notar se uma mudança nas
# regras piora alguma coisa. A diferença que sobra é a p084 ("Qual o CUSTO de aquisição...": as regras pedem um
# valor em reais; o gabarito, o número 0).
tipos_iguais = [q["id"] for q in perguntas if tipo_pedido.classificar(q["pergunta"]) == q["tipo"]]
decisoes_iguais = []
for q in perguntas:
    r = responder(
        q["pergunta"],
        indice,
        buscas_reg["hibrida"],
        [controles_reg["validacao"], controles_reg["consistencia"]],
        gravacao.chamar,
        TAU,
    )
    decisoes_iguais += [q["id"]] * (r.entregou == julgadas[q["id"]]["entrega"]["A3"])
assert len(tipos_iguais) == len(decisoes_iguais) == 105 and "p084" not in decisoes_iguais
print(
    "sem o gabarito, como no chat: o tipo pedido tirado da pergunta bate com o gabarito em 105 de 106, e o "
    "artefato (RAG+C+V) decide igual ao experimento em 105 de 106 (só a p084 muda)"
)

# ---------------------------------------------------------------- 2. contratos e registros
for nome, busca in buscas_reg.items():
    assert busca.nome == nome and busca.descricao and callable(busca.buscar)
for nome, controle in controles_reg.items():
    assert controle.nome == nome and controle.descricao and callable(controle.avaliar)
    assert isinstance(controle.precisa_amostras, bool)
assert len({v.id for v in VARIANTES}) == len(VARIANTES)
for v in VARIANTES:  # recuperador None = sem busca (o LLM puro, 18/11)
    assert (v.recuperador is None or v.recuperador in registro_buscas.REGISTRO) and all(
        c in registro_controles.REGISTRO for c in v.controles
    ), v.id
# as cinco do TCC no chat (18/11, a P5 do academic/docs/27): o nome na tela segue o padrão das que já existiam
por_id = {v.id: v for v in VARIANTES}
assert VARIANTES[0].id == "base-com-controles" and VARIANTES[1].id == "base-so-validacao"  # o padrão e o test_fila
assert por_id["modelo-sozinho"].nome == "Modelo sozinho (LLM)" and por_id["modelo-sozinho"].recuperador is None
assert por_id["modelo-sozinho"].controles == ()
assert por_id["base-so-consistencia"].nome == "Base só com consistência (RAG+C)"
assert por_id["base-so-consistencia"].controles == ("consistencia",)


class SoUmaUnidade:
    """Uma busca de brinquedo, criada aqui: o caminho de resposta aceita qualquer classe que cumpra o contrato."""

    nome, descricao = "so-uma", "devolve sempre a mesma unidade"

    def buscar(self, pergunta, n=20):
        return ["TD:s13.1"]


def llm_fixo(sistema, usuario, temperatura, semente):
    return {"message": {"content": '{"status": "RESPONDE", "resposta": "18h", "citacao": "T1"}'}, "done_reason": "stop"}


r = responder(
    "A partir de que horas a aplicação aparece no extrato?",
    indice,
    SoUmaUnidade(),
    list(controles_reg.values()),
    llm_fixo,
    TAU,
)
assert r.contexto[0] == "TD:s13.1" and r.entregou and r.resposta == "18h" and r.s == 1.0 and r.chamadas == 6, r
print(
    f"contratos: {len(buscas_reg)} buscas e {len(controles_reg)} controles nos registros (o do papel do valor é "
    "experimental); uma busca nova entra sem mudar o caminho de resposta"
)

# ---------------------------------------------------------------- 3. chave da API e os .env
k1, k2 = chave_api.gerar(), chave_api.gerar()
assert k1 != k2 and k1.startswith(chave_api.PREFIXO) and len(k1) > 40
h1 = chave_api.resumo(k1)
assert len(h1) == 64 and chave_api.confere(k1, h1) and not chave_api.confere(k2, h1)
assert not chave_api.confere("", h1) and not chave_api.confere(None, h1) and not chave_api.confere(k1, "")
pasta = TMP / "plataforma"
pasta.mkdir(parents=True)
(pasta / ".env.chat.example").write_text("# OAuth do Google\nGOOGLE_CLIENT_ID=\nOPENAI_API_KEY=\n", encoding="utf-8")
with contextlib.redirect_stdout(io.StringIO()):
    gravar_chaves(pasta)
    env1, web1 = ler_env(pasta / ".env"), ler_env(pasta / ".env.chat")
    gravar_chaves(pasta)  # de novo: troca a chave, mantém o segredo das sessões
env2, web2 = ler_env(pasta / ".env"), ler_env(pasta / ".env.chat")
assert chave_api.confere(web1["OPENAI_API_KEY"], env1["LASTREA_CHAVE_API_SHA256"])
assert chave_api.confere(web2["OPENAI_API_KEY"], env2["LASTREA_CHAVE_API_SHA256"])
assert web2["OPENAI_API_KEY"] != web1["OPENAI_API_KEY"] and web2["WEBUI_SECRET_KEY"] == web1["WEBUI_SECRET_KEY"]
texto_env = (pasta / ".env.chat").read_text(encoding="utf-8")
assert texto_env.count("OPENAI_API_KEY=") == 1 and "# OAuth do Google" in texto_env and "GOOGLE_CLIENT_ID=" in texto_env
assert k1 not in (pasta / ".env").read_text(encoding="utf-8")
# um .env de antes de 22/10 (PLATAFORMA_...): a chave nova sai com o nome novo, e a linha antiga some
(pasta / ".env").write_text(
    "# comentário\nPLATAFORMA_CHAVE_API_SHA256=hash-antigo\nPLATAFORMA_PORTA=8123\n", encoding="utf-8"
)
with contextlib.redirect_stdout(io.StringIO()):
    gravar_chaves(pasta)
env3 = ler_env(pasta / ".env")
assert (
    "PLATAFORMA_CHAVE_API_SHA256" not in env3
    and env3["PLATAFORMA_PORTA"] == "8123"
    and "# comentário" in (pasta / ".env").read_text(encoding="utf-8")
)
assert chave_api.confere(ler_env(pasta / ".env.chat")["OPENAI_API_KEY"], env3["LASTREA_CHAVE_API_SHA256"])
os.environ["PLATAFORMA_PORTA"] = "8123"  # o nome antigo ainda vale, se o novo não estiver
assert carregar().porta == 8123
os.environ["LASTREA_PORTA"] = "8124"  # e o novo vence o antigo
assert carregar().porta == 8124
del os.environ["PLATAFORMA_PORTA"], os.environ["LASTREA_PORTA"]
print(
    "chave: aleatória, guardada só como hash, comparada em tempo constante; os .env gravados e regravados; "
    "os nomes antigos (PLATAFORMA_) ainda valem"
)

# o open_webui: o .env vence o terminal, os três padrões e o lugar dos dados (fora do repositório)
from lastrea.chat import open_webui  # noqa: E402

(TMP / "chat.env").write_text("OPENAI_API_KEY=chave-x\nWEBUI_NAME=Outro nome\n", encoding="utf-8")
local_antes = os.environ.get("LOCALAPPDATA")
os.environ["LOCALAPPDATA"], os.environ["OPENAI_API_KEY"] = str(TMP / "local"), "a-do-terminal"
amb = open_webui.ambiente(TMP / "chat.env")
assert (
    amb["OPENAI_API_KEY"] == "chave-x" and amb["WEBUI_NAME"] == "Outro nome" and amb["RAG_EMBEDDING_ENGINE"] == "ollama"
)
assert Path(amb["DATA_DIR"]) == TMP / "local" / "tcc-open-webui" / "dados" == open_webui.caminhos()["dados"]
# o chat abre pelo Python do ambiente dele, sem o atalho open-webui.exe (21/11: o Controle Inteligente de Aplicativos
# do Windows 11 bloqueia esse atalho sem assinatura, WinError 4551; o python.exe do ambiente abre)
assert open_webui.comando(Path("python.exe")) == [
    "python.exe",
    "-c",
    "from open_webui import app; app()",
    "serve",
    "--host",
    "127.0.0.1",
    "--port",
    "3000",
]
assert "open_webui" not in open_webui.caminhos() and not any(
    "open-webui" in x for x in open_webui.comando(Path("python.exe"))
)
# 27/11: o Controle Inteligente de Aplicativos passou a bloquear também o python.exe do ambiente (um lançador de 46 KB,
# sem assinatura, WinError 4551). No Windows, o chat abre pelo Python de verdade (o `home` do pyvenv.cfg), com a
# variável __PYVENV_LAUNCHER__ apontando o ambiente: é o que o lançador faz por dentro. Sem o pyvenv.cfg, ou fora do
# Windows, nada muda.
_venv = TMP / "venv_do_chat"
(_venv / "Scripts").mkdir(parents=True)
(_home := TMP / "python312").mkdir()
(_home / "python.exe").write_bytes(b"")
_lancador = _venv / "Scripts" / "python.exe"
assert open_webui.abrir(_lancador, windows=True) == (_lancador, {})  # ainda sem o pyvenv.cfg
(_venv / "pyvenv.cfg").write_text(f"home = {_home}\nversion_info = 3.12\n", encoding="utf-8")
assert open_webui.abrir(_lancador, windows=True) == (_home / "python.exe", {"__PYVENV_LAUNCHER__": str(_lancador)})
assert open_webui.abrir(_lancador, windows=False) == (_lancador, {})
_gab = {
    q["pergunta"]: q["id"]
    for q in map(
        json.loads, (paths.EXPERIMENTO / "dados/laboratorio/perguntas.jsonl").read_text(encoding="utf-8").splitlines()
    )
}
# as sugestões são os quatro casos da demonstração (chat/README.md, seção 7), e têm uma fonte só: o código
assert [_gab[x["content"]] for x in json.loads(amb["DEFAULT_PROMPT_SUGGESTIONS"])] == ["p016", "p074", "p076", "p007"]
assert "DEFAULT_PROMPT_SUGGESTIONS" not in "\n".join(
    item
    for item in (paths.RAIZ / ".env.chat.example").read_text(encoding="utf-8").splitlines()
    if not item.startswith("#")
)
assert all(len(x["title"]) == 2 for x in json.loads(amb["DEFAULT_PROMPT_SUGGESTIONS"]))  # o formato do Open WebUI
assert json.loads(amb["WEBUI_BANNERS"])[0]["id"] == "lastrea-escopo" and "Não encontrei" in amb["WEBUI_BANNERS"]
# 22/11 (decisão do Daniel): o login voltou, o padrão do Open WebUI. O sem login (21/11) deixava o cookie de uma conta
# guardada dar 401 no /api/config ("Backend Open WebUI necessário"); agora o open_webui.py não mexe no WEBUI_AUTH
assert "WEBUI_AUTH" not in amb and not hasattr(open_webui, "arquivar_contas"), amb.get("WEBUI_AUTH")
(TMP / "chat-sem-login.env").write_text("WEBUI_AUTH=False\n", encoding="utf-8")
assert open_webui.ambiente(TMP / "chat-sem-login.env")["WEBUI_AUTH"] == "False"  # o .env ainda decide, se alguém quiser
assert "WEBUI_AUTH" not in (paths.RAIZ / ".env.chat.example").read_text(encoding="utf-8")
del os.environ["OPENAI_API_KEY"]
if local_antes is None:
    del os.environ["LOCALAPPDATA"]
else:
    os.environ["LOCALAPPDATA"] = local_antes
print(
    "open_webui: o .env vence o terminal; os padrões (com o aviso do escopo e os 4 casos da demonstração) e a pasta de dados fora do repositório; o login, o padrão do Open WebUI"
)

# ---------------------------------------------------------------- 4. a API
try:
    from fastapi.testclient import TestClient
except ImportError:  # sem fastapi/httpx: só a API fica de fora
    TestClient = None

if TestClient is None:
    print("api: pulada (instale com: pip install -r requirements.txt)")
else:
    from lastrea.api import app as modulo_app

    cfg = carregar()
    estado = modulo_app.montar_estado(cfg, reproducao=True)  # o mesmo caminho do passo 3 com --reproducao
    gravada = estado.chamar.__self__  # o objeto Gravacao por trás do método
    assert estado.modo == "reprodução" and len(estado.fontes) == 4 and sum(f["unidades"] for f in estado.fontes) == 110
    cliente = TestClient(modulo_app.criar_app(estado), base_url="http://127.0.0.1:8000")  # o Host da API (B25)
    H = {"Authorization": f"Bearer {CHAVE}"}
    texto_de = {q["id"]: q["pergunta"] for q in perguntas}

    def chat(modelo, pergunta, **extra):
        r = cliente.post(
            "/v1/chat/completions",
            headers={**H, **extra.pop("headers", {})},
            json={"model": modelo, "messages": [{"role": "user", "content": pergunta}], **extra},
        )
        assert r.status_code == 200, r.text
        return r.json()["choices"][0]["message"]["content"]

    assert cliente.get("/").json()["saude"] == "/saude"  # a raiz aponta para onde ir, sem pedir chave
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
        assert t.startswith("**Não encontrei") and "(regra V3)" in t and "9h30" not in t and "Regras do Tesouro" in t, t
        assert "Para conferir na fonte" in t and "(TD:s13.2)" in t and "τ" not in t, t  # onde conferir, sem jargão
    t = chat("base-sem-controles", texto_de["p076"])
    assert t.startswith("**9h30**") and "Sem controle" in t, t
    # p074: a validação aprova "2 dias úteis" (errado; o certo é 4), e a consistência barra (0 de 5 amostras)
    t = chat("base-so-validacao", texto_de["p074"])
    assert t.startswith("**2 dias úteis**") and "Conferido antes de entregar: o valor tem o formato" in t, t
    t = chat("base-com-controles", texto_de["p074"])
    assert (
        t.startswith("**Não encontrei")
        and "o mesmo valor em 0" in t
        and "(a regra C, de consistência)" in t
        and "2 dias" not in t
    ), t
    assert "s =" not in t and "τ" not in t, t  # os termos do TCC ficam no painel
    # p007: o FGCoop não está na base; sem controle, o modelo inventa "250.000"; a V1 barra (pede valor em reais)
    assert chat("base-sem-controles", texto_de["p007"]).startswith("**250.000**")
    t = chat("base-com-controles", texto_de["p007"])
    assert "a pergunta pede um valor em reais" in t and "250" not in t, t
    # p016 e p001: entregues, com a fonte oficial, a linha do trecho e a consistência
    t = chat("base-com-controles", texto_de["p016"])
    assert (
        t.startswith("**0,20%**")
        and "\n> A taxa de custódia de 0,2% ao ano é calculada" in t
        and "em 5 de 5 vezes" in t
    ), t
    assert "Essa taxa é aplicada" not in t, t  # só a frase com o valor, não o parágrafo
    t = chat("base-com-controles", texto_de["p001"], headers={"X-OpenWebUI-User-Email": "usuaria@exemplo.com"})
    assert t.startswith("**sim**") and "Fonte: [Perguntas e Respostas IRPF 2026](https://" in t and "5 de 5" in t, t
    # p012: o modelo se absteve
    assert "o modelo leu os trechos mais próximos da base e não achou a resposta neles" in chat(
        "base-com-controles", texto_de["p012"]
    )
    # a variante experimental com o papel do valor (C3): o erro sistemático da p104 (17,5% para 200 dias) é barrado
    # pela regra da faixa, sem mostrar o valor; uma resposta certa passa pelos três controles
    t = chat("base-com-papel", texto_de["p104"])
    assert t.startswith("**Não encontrei") and "(regra R2)" in t and "17,5" not in t, t
    t = chat("base-com-papel", texto_de["p016"])
    assert t.startswith("**0,20%**") and "o valor responde ao que a pergunta pede" in t, t
    # 18/11 (Fluxo 3D, etapa 1): a p032 (2 dias úteis), que o experimento acertou nas cinco configurações, responde o
    # mesmo valor nas cinco variantes do TCC; só muda o caminho. O LLM puro diz que não há fonte, e a RAG+C confere só a
    # consistência
    for modelo in (
        "modelo-sozinho",
        "base-sem-controles",
        "base-so-validacao",
        "base-so-consistencia",
        "base-com-controles",
    ):
        t = chat(modelo, texto_de["p032"])
        assert t.startswith("**2 dias úteis**"), (modelo, t)
    t = chat("modelo-sozinho", texto_de["p032"])
    assert "Fonte: nenhuma" in t and "nada liga esta resposta a uma fonte" in t and "Conferido" not in t, t
    assert "trecho válido" not in t, t
    t = chat("base-so-consistencia", texto_de["p032"])
    assert "em 5 de 5 vezes" in t and "o valor tem o formato" not in t, t  # o C sim, a V não
    t = chat("base-so-consistencia", texto_de["p074"])  # o C barra a p074, como na RAG+C+V
    assert t.startswith("**Não encontrei") and "(a regra C, de consistência)" in t and "2 dias" not in t, t
    sem_resposta = next(
        q["id"]
        for q in perguntas
        if (base.ler_saida(vigentes[(q["id"], "sem_base")][-1]) or {}).get("status") == "NAO_CONSTA"
    )
    t = chat("modelo-sozinho", texto_de[sem_resposta])  # o modelo sozinho disse que não sabe
    assert t.startswith("**Não encontrei") and "sem a base, disse que não sabe" in t and "trechos" not in t, (
        sem_resposta,
        t,
    )
    # conteúdo em partes (o formato com anexos)
    r = cliente.post(
        "/v1/chat/completions",
        headers=H,
        json={
            "model": "base-sem-controles",
            "messages": [
                {"role": "user", "content": [{"type": "text", "text": texto_de["p076"]}, {"type": "image_url"}]}
            ],
        },
    )
    assert r.json()["choices"][0]["message"]["content"].startswith("**9h30**")
    # uma pergunta sem gravação, no modo reprodução. 13/11 (P1, autorizado pelo Daniel): o chat fala como o painel,
    # "modo demonstração" e "modo execução"; por dentro, a API continua chamando os modos de reprodução e ao vivo
    t = chat("base-com-controles", "Qual a cor do logotipo do FGC?")
    assert (
        t.startswith("Modo demonstração:") and "modo execução" in t and "ao vivo" not in t and "reprodução" not in t
    ), t

    # streaming: papel, texto, fim e [DONE]; com o modelo lento, linhas de sinal de vida no meio
    chamar = estado.chamar
    modulo_app.ESPERA_KEEPALIVE, estado.chamar = 0.05, lambda *x: (time.sleep(0.12), chamar(*x))[1]

    def em_streaming(pid):
        pedido = {
            "model": "base-com-controles",
            "stream": True,
            "messages": [{"role": "user", "content": texto_de[pid]}],
        }
        with cliente.stream("POST", "/v1/chat/completions", headers=H, json=pedido) as r:
            assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
            linhas = [linha for linha in r.iter_lines() if linha]
        dados = [json.loads(linha[6:]) for linha in linhas if linha.startswith("data: {")]
        texto = "".join(d["choices"][0]["delta"].get("content", "") for d in dados)
        andamento = "".join(d["choices"][0]["delta"].get("reasoning_content", "") for d in dados)
        return linhas, dados, texto, andamento

    linhas, dados, texto_em_partes, andamento = em_streaming("p001")
    assert linhas[-1] == "data: [DONE]" and any(linha.startswith(": ") for linha in linhas)
    assert dados[0]["choices"][0]["delta"]["role"] == "assistant" and dados[-1]["choices"][0]["finish_reason"] == "stop"
    # o andamento vai à parte (reasoning_content, o bloco recolhível do Open WebUI), em ordem, e não muda a resposta
    passos = [
        "Buscando a pergunta nas 110 unidades",
        "Achei",
        "O modelo respondeu",
        "Conferindo o formato",
        "Perguntando de novo, 5 vezes",
        "Tentativa 1 de 5",
        "Tentativa 5 de 5",
        "Comparando as tentativas",
    ]
    assert all(p in andamento for p in passos), andamento
    assert [andamento.index(p) for p in passos] == sorted(andamento.index(p) for p in passos), andamento
    _, _, texto_074, andamento_074 = em_streaming("p074")  # barrada: o andamento não revela o valor barrado
    estado.chamar, modulo_app.ESPERA_KEEPALIVE = chamar, 10
    assert "2 dias" not in andamento_074 and "2 dias" not in texto_074 and texto_074.startswith("**Não encontrei")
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
    r = cliente.post(
        "/perguntar", headers=H, json={"pergunta": texto_de["p074"], "variante": "base-so-validacao"}
    ).json()
    assert r["entregou"] and r["resposta"] == "2 dias úteis" and r["citacao"]["id"] and r["chamadas"] == 1, r
    r = cliente.post("/perguntar", headers=H, json={"pergunta": texto_de["p074"]}).json()
    assert not r["entregou"] and r["motivo"] == "consistencia" and r["s"] == 0.0 and "2 dias" not in json.dumps(r), r
    assert cliente.post("/perguntar", headers=H, json={"variante": "base-com-controles"}).status_code == 400
    assert [f["fonte"] for f in cliente.get("/fontes", headers=H).json()["fontes"]] == [
        "B3-TD",
        "FGC",
        "RFB-IRPF",
        "TD",
    ]

    # Ollama fora do ar (no modo ao vivo). TCC 20, a degradação graciosa (api/app.py; lastrea/tests/test_queue.py): uma das
    # 106 perguntas sai da gravação do experimento, com o aviso de que o modelo está fora do ar, e fica registrada
    # como resposta da reserva; uma pergunta fora das 106 recebe a mensagem clara, e nada é registrado.
    def ollama_fechado(*_):
        raise urllib.error.URLError("conexão recusada")

    estado.chamar, n_registros = ollama_fechado, len(estado.registro.ultimas(1000))
    texto_reserva = chat("base-com-controles", texto_de["p001"])
    assert "o Ollama não respondeu" in texto_reserva and "gravada no experimento" in texto_reserva, texto_reserva
    assert estado.registro.ultimas(1)[0]["detalhes"]["execucao"]["reserva"] is True
    assert len(estado.registro.ultimas(1000)) == n_registros + 1
    r = cliente.post("/perguntar", headers=H, json={"pergunta": "Qual a cor do céu em Marte?"})
    assert r.status_code == 503 and "fora do ar" in r.json()["error"]["message"], r.text
    assert len(estado.registro.ultimas(1000)) == n_registros + 1
    estado.chamar, estado.modelo_fora_ate = chamar, 0.0  # o Ollama voltou; fecha o disjuntor

    # o registro: cada consulta, com o valor barrado guardado só para o administrador
    linhas = estado.registro.ultimas(1000)
    barrada = next(x for x in linhas if x["variante"] == "base-com-controles" and x["pergunta"] == texto_de["p074"])
    assert not barrada["entregou"] and barrada["resposta"] is None and barrada["motivo"] == "consistencia"
    assert barrada["detalhes"]["gulosa"]["resposta"] == "2 dias úteis" and barrada["chamadas"] == 6
    assert any(x["usuario"] == "usuaria@exemplo.com" and x["entregou"] and x["citacao"] for x in linhas)
    print(
        f"api: chave exigida, {len(VARIANTES)} variantes (a do papel do valor barra a p104 pela faixa), resposta com fonte, 'não encontrei' sem o valor barrado, streaming, "
        f"tarefas sem LLM, Ollama fora do ar, modo reprodução e {len(linhas)} consultas no SQLite"
    )

    # ------------------------------------------------------------ 5. o painel do administrador (lastrea/admin_panel/)
    import dataclasses
    import gzip
    import re
    import sqlite3

    import bcrypt

    from lastrea.admin_panel import sessions as modulo_sessoes
    from lastrea.governance.access import password as contas_do_chat

    # a página: abre sem entrar e sem dado nenhum; só roda o script dela, servido pela própria API
    pagina = cliente.get("/admin")
    assert pagina.status_code == 200 and "<title>Lastrea · painel do administrador</title>" in pagina.text, pagina.text[
        :200
    ]
    assert texto_de["p074"] not in pagina.text and "usuaria@exemplo.com" not in pagina.text
    # só arquivos da própria API, nenhum script embutido; o tema.js (28/11, o tema claro) vem antes, sem defer, para
    # a página já nascer no tema escolhido
    assert re.findall(r"<script[^>]*>", pagina.text) == [
        '<script src="/admin/estatico/tema.js">',
        '<script src="/admin/estatico/panel.js" defer>',
    ], "script embutido na página"
    csp = pagina.headers["content-security-policy"]
    politica = dict(p.strip().split(" ", 1) for p in csp.split(";"))
    assert (
        politica["script-src"] == "'self'"
        and politica["default-src"] == "'none'"
        and politica["frame-ancestors"] == "'none'"
    ), csp
    assert politica["connect-src"] == "'self'" and "unsafe" not in politica["style-src"], csp
    for nome, tipo in (("panel.js", "javascript"), ("panel.css", "css")):
        r = cliente.get(f"/admin/estatico/{nome}")
        assert (
            r.status_code == 200
            and tipo in r.headers["content-type"]
            and "script-src 'self'" in r.headers["content-security-policy"]
        )
    for ruim in ("routes.py", "..%2Frotas.py", "panel.html", "x.js"):
        assert cliente.get(f"/admin/estatico/{ruim}").status_code == 404, ruim

    # sem entrar, nenhum dado; a chave da API no cabeçalho também não: ela só serve para entrar (M1, lote 6)
    DADOS_ADMIN = (
        "/admin/estado",
        "/admin/componentes",
        "/admin/metricas",
        "/admin/consultas",
        "/admin/consultas/1",
        "/admin/usuarios",
        "/admin/linhagem",
    )
    for caminho in DADOS_ADMIN:
        for cabecalho in ({}, {"Authorization": "Bearer errada"}, {"Authorization": f"Basic {CHAVE}"}, H):
            assert cliente.get(caminho, headers=cabecalho).status_code == 401, (caminho, cabecalho)
    assert cliente.post("/admin/usuarios/senha-provisoria", json={"email": "x@y"}).status_code == 401
    SC = {"Authorization": "Bearer " + cliente.post("/admin/entrar", json={"chave": CHAVE}).json()["token"]}
    adm = cliente.get("/admin/estado", headers=SC).json()
    camadas = adm["camadas"]
    assert adm["sistema"] == "Lastrea" and adm["modo"] == "reprodução" and adm["parametros"]["tau"] == TAU
    assert camadas["fontes"] == 4 and camadas["publicadas"] == 110 == sum(f["unidades"] for f in adm["fontes"])
    assert camadas["unidades"] == camadas["publicadas"] + camadas["quarentena"] == 110 + len(adm["quarentena"])
    assert [v["id"] for v in adm["variantes"]] == [v.id for v in VARIANTES] and adm["quem"]["nome"] == "chave da API"
    assert set(adm["buscas"]) == set(registro_buscas.REGISTRO) and set(adm["controles"]) == set(
        registro_controles.REGISTRO
    )

    # o banco do chat, falso, com as tabelas do Open WebUI 0.12.3: um administrador e uma usuária comum
    with contextlib.closing(sqlite3.connect(cfg.webui_db)) as con, con:
        con.executescript(
            'CREATE TABLE "user" (id VARCHAR, name VARCHAR, email VARCHAR, role VARCHAR, '
            "created_at BIGINT, last_active_at BIGINT); CREATE TABLE auth (id VARCHAR, email VARCHAR, "
            "password TEXT, active BOOLEAN, mfa JSON, session_stamp TEXT);"
        )
        for uid, nome, email, papel, texto in (
            ("u1", "Daniel", "admin@exemplo.com", "admin", "senha-do-admin"),
            ("u2", "Usuária", "usuaria@exemplo.com", "user", "senha-da-usuaria"),
        ):
            con.execute('INSERT INTO "user" VALUES (?,?,?,?,?,?)', (uid, nome, email, papel, 1760000000, 1760000000))
            con.execute(
                "INSERT INTO auth VALUES (?,?,?,1,NULL,?)",
                (uid, email, bcrypt.hashpw(texto.encode(), bcrypt.gensalt(rounds=4)).decode(), "carimbo-" + uid),
            )

    # a entrada: a conta de administrador do chat; um usuário comum não entra; a senha errada conta como erro
    relogio = [1000.0]
    estado.sessoes.relogio = lambda: relogio[0]  # um relógio que o teste faz andar
    entrar = lambda corpo: cliente.post("/admin/entrar", json=corpo)  # noqa: E731
    r = entrar({"email": "ADMIN@exemplo.com", "senha": "senha-do-admin"})
    assert r.status_code == 200 and r.json()["email"] == "admin@exemplo.com" and len(r.json()["token"]) > 40, r.text
    S = {"Authorization": f"Bearer {r.json()['token']}"}
    assert cliente.get("/admin/estado", headers=S).json()["quem"] == {
        "nome": "Daniel",
        "email": "admin@exemplo.com",
        "como": "conta do chat",
        "papel": "admin",
    }
    assert entrar({"email": "usuaria@exemplo.com", "senha": "senha-da-usuaria"}).status_code == 403
    # a conta automática do chat sem login tem a senha "admin", escrita no código do Open WebUI: nunca entra no painel
    with contextlib.closing(sqlite3.connect(cfg.webui_db)) as con, con:
        con.execute('INSERT INTO "user" VALUES (?,?,?,?,?,?)', ("u0", "User", "admin@localhost", "admin", 1, 1))
        con.execute(
            "INSERT INTO auth VALUES (?,?,?,1,NULL,?)",
            ("u0", "admin@localhost", bcrypt.hashpw(b"admin", bcrypt.gensalt(rounds=4)).decode(), "carimbo-u0"),
        )
    r = entrar({"email": "admin@localhost", "senha": "admin"})
    assert r.status_code == 403 and "link" in r.json()["erro"] and "chave" in r.json()["erro"], r.text
    with contextlib.closing(sqlite3.connect(cfg.webui_db)) as con, con:  # fora, para os testes de contas abaixo
        con.execute('DELETE FROM "user" WHERE id = ?', ("u0",))
        con.execute("DELETE FROM auth WHERE id = ?", ("u0",))
    # e a consulta de quem usa o chat sem login fica anônima no registro (o Open WebUI repassa o e-mail da conta automática)
    assert (
        modulo_app.email_do_cabecalho("admin@localhost") is None
        and modulo_app.email_do_cabecalho("A@b.com") == "a@b.com"
    )
    assert entrar({"chave": "errada"}).status_code == 401
    assert entrar({"link": "nao-existe"}).status_code == 401
    assert entrar({"email": "x", "senha": "y"}).status_code == 401  # erros em outras contas não travam esta
    for _ in range(5):  # 5 erros na mesma conta em menos de 1 min
        assert entrar({"email": "admin@exemplo.com", "senha": "errada"}).status_code == 401
    r = entrar({"email": "admin@exemplo.com", "senha": "senha-do-admin"})  # travado: nem a senha certa entra
    assert r.status_code == 429 and "espere" in r.json()["erro"] and 0 < int(r.headers["retry-after"]) <= 61
    relogio[0] += 61  # passou um minuto: destrava
    assert entrar({"chave": CHAVE}).status_code == 200
    estado.sessoes.aceitar_link("link-do-iniciar")  # o link de uso único
    assert (
        entrar({"link": "link-do-iniciar"}).status_code == 200
        and entrar({"link": "link-do-iniciar"}).status_code == 401
    )
    estado.sessoes.aceitar_link("link-velho")
    relogio[0] += modulo_sessoes.DURACAO_LINK + 1
    assert entrar({"link": "link-velho"}).status_code == 401  # venceu em 10 minutos
    assert entrar({}).status_code == 401 and cliente.post("/admin/entrar", content=b"x").status_code == 400
    cfg_real = estado.cfg  # sem o banco do chat: 503, e a dica da chave
    estado.cfg = dataclasses.replace(cfg_real, webui_db=TMP / "nao-existe.db")
    r = entrar({"email": "admin@exemplo.com", "senha": "senha-do-admin"})
    assert r.status_code == 503 and "chave da API" in r.json()["erro"]
    estado.cfg = cfg_real
    relogio[0] = 1000.0 + modulo_sessoes.DURACAO + 100  # a sessão do Daniel venceu (12 h)
    assert cliente.get("/admin/estado", headers=S).status_code == 401
    estado.sessoes.erros.clear()
    S = {"Authorization": "Bearer " + entrar({"email": "admin@exemplo.com", "senha": "senha-do-admin"}).json()["token"]}
    assert cliente.post("/admin/sair", headers=S).json() == {"ok": True}
    assert cliente.get("/admin/estado", headers=S).status_code == 401  # saiu: a sessão acabou
    S = {"Authorization": "Bearer " + entrar({"email": "admin@exemplo.com", "senha": "senha-do-admin"}).json()["token"]}
    print(
        "painel, entrada: conta de administrador do chat (comum recusada), chave, link de uso único, 5 erros na mesma "
        "conta travam 1 min, sessão de 12 h, sair; sem o banco do chat, a dica da chave"
    )

    # as consultas e uma consulta passo a passo
    linhas = estado.registro.ultimas(1000)
    assert cliente.get("/admin/consultas?n=0", headers=S).status_code == 422
    consultas_adm = cliente.get("/admin/consultas?n=500", headers=S).json()["consultas"]
    assert len(consultas_adm) == len(linhas) and all("detalhes" not in x and x["id"] for x in consultas_adm)
    assert cliente.get(f"/admin/consultas?depois_de={consultas_adm[0]['id']}", headers=S).json() == {"consultas": []}
    barrada = next(
        x for x in consultas_adm if x["variante"] == "base-com-controles" and x["pergunta"] == texto_de["p074"]
    )
    assert barrada["barrado"] == "2 dias úteis" and barrada["resposta"] is None and barrada["motivo"] == "consistencia"
    assert all(x["barrado"] is None for x in consultas_adm if x["entregou"])
    d = cliente.get(f"/admin/consultas/{barrada['id']}", headers=S).json()
    assert (
        d["barrado"] == "2 dias úteis"
        and d["controles"]["consistencia"]["s"] == 0.0
        and d["texto"].startswith("**Não encontrei")
    )
    assert (
        "2 dias" not in d["texto"]
        and len(d["busca"]) == 20
        and [t["rotulo"] for t in d["contexto"]] == [f"T{k}" for k in range(1, len(d["contexto"]) + 1)]
    )
    assert {t["papel"] for t in d["contexto"]} <= {"achada", "vizinha"} and sum(
        t["papel"] == "achada" for t in d["contexto"]
    ) <= 5
    assert all(t["conteudo"] for t in d["contexto"]) and d["citado"]["rotulo"] == d["gulosa"]["citacao"].strip("[]")
    entregue = next(
        x for x in consultas_adm if x["variante"] == "base-com-controles" and x["pergunta"] == texto_de["p016"]
    )
    d = cliente.get(f"/admin/consultas/{entregue['id']}", headers=S).json()
    assert (
        d["entregou"] and "0,2%" in d["citado"]["frase"] and d["texto"].startswith("**0,20%**") and d["barrado"] is None
    )
    assert cliente.get("/admin/consultas/999999", headers=S).status_code == 404

    # as contas do registro: cada caixa do fluxo e os totais, conferidos por invariantes
    m = cliente.get("/admin/metricas", headers=S).json()
    assert (
        m["total"] == len(linhas)
        and m["entregues"] + m["nao_encontrei"] == m["total"] == m["fluxo"]["todas"]["perguntas"]
    )
    assert m["chamadas"] == sum(x["chamadas"] for x in linhas) and sum(m["motivos"].values()) == m["nao_encontrei"]
    for v in (v for v in VARIANTES if not v.livre):  # a Lastrea (automático) fica fora das métricas (21/11)
        f = m["fluxo"][v.id]
        bv = f["barrou_V1"] + f["barrou_V2"] + f["barrou_V3"]
        assert f["perguntas"] == f["respondeu"] + f["absteve"] + f["falha"] == m["por_variante"][v.id]["n"], (v.id, f)
        assert f["validacao"] == (f["respondeu"] if "validacao" in v.controles else 0), (v.id, f)
        assert f["amostras"] == (f["respondeu"] - bv - f["barrou_papel"] if "consistencia" in v.controles else 0), (
            v.id,
            f,
        )
        assert (
            f["entregues"]
            == f["respondeu"] - bv - f["barrou_papel"] - f["barrou_consistencia"]
            == m["por_variante"][v.id]["entregues"]
        ), (v.id, f)
        assert f["barrou_papel"] == 0 or "papel" in v.controles, (v.id, f)
    a3 = m["fluxo"]["base-com-controles"]
    assert a3["absteve"] >= 1 and a3["barrou_V1"] >= 1 and a3["barrou_V3"] >= 1 and a3["barrou_consistencia"] >= 1, a3
    assert (
        m["chamadas_poupadas"]
        == sum(6 - x["chamadas"] for x in linhas if x["variante"] in ("base-com-controles", "base-com-papel"))
        > 0
    )
    assert sum(d["n"] for d in m["por_dia"]) == m["total"] and sum(u["n"] for u in m["por_usuario"]) == m["total"]
    assert {u["usuario"] for u in m["por_usuario"]} == {x["usuario"] for x in linhas}
    print(
        f"painel, dados: {len(linhas)} consultas; o fluxo de cada variante fecha (respondeu = conferidas + barradas; "
        f"entregues = o que passou); a consulta passo a passo traz a busca, os trechos, a frase citada e o texto lido; "
        f"o curto-circuito poupou {m['chamadas_poupadas']} chamadas"
    )

    # os usuários e a senha provisória
    u = cliente.get("/admin/usuarios", headers=S).json()
    assert u["acessivel"] and [c["email"] for c in u["contas"]] == ["admin@exemplo.com", "usuaria@exemplo.com"]
    assert (
        next(c for c in u["contas"] if c["email"] == "usuaria@exemplo.com")["perguntas"]
        == sum(x["usuario"] == "usuaria@exemplo.com" for x in linhas)
        >= 1
    )
    assert all(s["usuario"] != "usuaria@exemplo.com" for s in u["sem_conta"])
    r = cliente.post("/admin/usuarios/senha-provisoria", headers=S, json={"email": "Usuaria@Exemplo.com"})
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store", r.text
    nova = r.json()["senha"]
    assert contas_do_chat.conferir(cfg.webui_db, "usuaria@exemplo.com", nova) and not contas_do_chat.conferir(
        cfg.webui_db, "usuaria@exemplo.com", "senha-da-usuaria"
    )
    assert Path(r.json()["copia"]).exists()
    assert cliente.post("/admin/usuarios/senha-provisoria", headers=S, json={"email": "ninguem@x"}).status_code == 400
    assert cliente.post("/admin/usuarios/senha-provisoria", headers=S, json={}).status_code == 400
    estado.cfg = dataclasses.replace(cfg_real, webui_db=TMP / "nao-existe.db")
    u = cliente.get("/admin/usuarios", headers=S).json()
    assert (
        not u["acessivel"]
        and "não achei o banco do chat" in u["erro"]
        and sum(s["n"] for s in u["sem_conta"]) == len(linhas)
    )
    estado.cfg = cfg_real

    # quem está de pé, e a linhagem do experimento (comprimida quando o navegador aceita)
    c = cliente.get("/admin/componentes", headers=S).json()
    assert (
        c["api"]["ok"]
        and c["modelo"]["ok"]
        and "reprodução" in c["modelo"]["nota"]
        and c["registro"]["consultas"] == len(linhas)
    )
    assert c["integridade"]["ok"] and c["integridade"]["base_py"]["ok"], c["integridade"]  # o base.py é o congelado
    assert c["chat"]["banco_existe"] and c["chat"]["contas"] == 2 and c["linhagem"]["ok"]
    r = cliente.get("/admin/linhagem", headers={**S, "Accept-Encoding": "gzip"})
    assert r.status_code == 200 and len(r.json()["perguntas"]) == 106 and r.headers["cache-control"] == "no-store"
    cru = cliente.get("/admin/linhagem", headers={**S, "Accept-Encoding": "identity"})
    assert cru.json() == r.json() and len(gzip.compress(cru.content)) < len(cru.content) / 3
    print(
        "painel, usuários e componentes: as contas do chat com as perguntas de cada uma, a senha provisória (a "
        "antiga deixa de valer, cópia do banco antes), quem está de pé e a linhagem comprimida"
    )

    # ----------------------------------------------------------------- observabilidade (23/10)
    import sqlite3
    from datetime import date

    from lastrea import governance as governanca
    from lastrea import observability as observabilidade
    from lastrea.layers import ArmazenamentoLocal

    d = estado.registro.uma(entregue["id"])["detalhes"]
    assert set(d["etapas"]) == {"busca", "gulosa", "amostras", "controles"} and min(d["etapas"].values()) >= 0, d[
        "etapas"
    ]
    assert d["execucao"]["modo"] == "reprodução" and d["execucao"]["tau"] == estado.cfg.tau
    assert d["execucao"]["controles"] == ["validacao", "consistencia"] and d["execucao"]["modelo"] == estado.cfg.modelo
    bruto = estado.cfg.eventos.read_text(encoding="utf-8")
    eventos = [json.loads(x) for x in bruto.splitlines()]
    assert len(eventos) == len(linhas) and {e["consulta"] for e in eventos} == {x["id"] for x in linhas}
    assert "usuaria@exemplo.com" not in bruto and texto_de["p001"] not in bruto  # nem o e-mail nem a pergunta
    assert any((e["pessoa"] or "").startswith("pessoa:") for e in eventos) and all("etapas" in e for e in eventos)
    m = cliente.get("/admin/metricas", headers=S).json()
    assert m["etapas"]["base-com-controles"]["gulosa"]["n"] >= 1
    assert abs(sum(e["fracao"] for e in m["etapas"]["base-com-controles"].values()) - 1) < 0.01
    # 22/11 (decisão do Daniel): o /metrics (o texto para o Prometheus) saiu: nada no TCC o usava
    assert cliente.get("/metrics", headers=S).status_code == 404 and not hasattr(observabilidade, "prometheus")

    # o retorno dos usuários: uma avaliação 👎 no banco do chat, ligada à consulta pelo texto que o usuário leu
    texto_lido = d["texto"]
    with contextlib.closing(sqlite3.connect(estado.cfg.webui_db)) as con, con:
        con.executescript(
            "CREATE TABLE feedback (id TEXT, user_id TEXT, version INTEGER, type TEXT, data JSON, meta JSON, "
            "snapshot JSON, created_at INTEGER, updated_at INTEGER); "
            "CREATE TABLE chat_message (id TEXT, chat_id TEXT, content TEXT);"
        )
        andamento = '<details type="reasoning" done="true" duration="3">\n<summary>Pensou por 3 s</summary>\n> Buscando...\n</details>\n'
        con.execute("INSERT INTO chat_message VALUES ('m1', 'c1', ?)", (andamento + texto_lido,))  # como o chat guarda
        uid = con.execute('SELECT id FROM "user" WHERE email = ?', ("admin@exemplo.com",)).fetchone()[0]
        con.execute(
            "INSERT INTO feedback VALUES ('f1', ?, 0, 'rating', ?, ?, NULL, 1761000000, 1761000000)",
            (
                uid,
                json.dumps(
                    {
                        "rating": -1,
                        "model_id": "base-com-controles",
                        "reason": "Não ajudou",
                        "comment": "conferir na fonte",
                    }
                ),
                json.dumps({"chat_id": "c1", "message_id": "m1"}),
            ),
        )
    av = cliente.get("/admin/avaliacoes", headers=S).json()
    assert av["total"] == 1 and av["por_variante"] == {"base-com-controles": {"positivas": 0, "negativas": 1}}, av
    assert av["ultimas"][0]["consulta"] == entregue["id"] and av["ultimas"][0]["email"] == "admin@exemplo.com"
    assert av["ultimas"][0]["ambigua"] is False
    print(
        "observabilidade: o tempo de cada etapa e a execução de cada consulta no registro; o log estruturado, uma linha "
        "por consulta, sem e-mail nem pergunta; a avaliação 👎 do chat ligada à consulta"
    )

    # ----------------------------------------------------------------- governança (23/10)
    g = cliente.get("/admin/saude", headers=S).json()
    assert [f["fonte"] for f in g["ficha"]] == ["B3-TD", "FGC", "RFB-IRPF", "TD"] and all(
        f["dono"] and f["revisar_ate"] for f in g["ficha"]
    )
    assert len(g["verificacoes"]) == 10 and all(v["ok"] for v in g["verificacoes"]), g[
        "verificacoes"
    ]  # + o hash dos ids (A9)
    assert g["retencao"]["dias"] == 180 and g["retencao"]["passaram"] == 0 and g["retencao"]["total"] == len(linhas)
    assert all(a["nivel"] in ("crítico", "atenção") for a in g["alertas"])
    pol = governanca.politica()
    futura = governanca.ficha_das_fontes(ArmazenamentoLocal(estado.cfg.dados), pol, date(2027, 2, 1))
    assert {f["fonte"]: f["situacao"] for f in futura} == {
        "B3-TD": "vencida",
        "FGC": "vencida",
        "RFB-IRPF": "em dia",
        "TD": "vencida",
    }
    falha = [{"camada": "Landing", "nome": "x", "ok": False, "detalhe": "y"}]
    al = observabilidade.alertas([], {"modelo": {"ok": False}, "chat": {"ok": True}}, futura, falha, [], pol)
    assert [a["nivel"] for a in al[:2]] == ["crítico", "crítico"] and sum(
        a["titulo"].startswith("fonte vencida") for a in al
    ) == 3
    lentas = [
        {"variante": "base-com-controles", "entregou": 0, "motivo": "consistencia", "segundos": 300} for _ in range(12)
    ]
    al = observabilidade.alertas(lentas, {}, [], [], [{"nota": -1}] * 5, pol)
    assert {a["titulo"].split(" ")[0] for a in al} >= {"'Não", "respostas", "100%"}, (
        al
    )  # "respostas lentas" (08/11, com o aval do Daniel)
    copia = TMP / "dados_adulterados"  # um byte trocado num original
    shutil.copytree(estado.cfg.dados, copia)
    original = copia / "landing" / "td-regras.htm"
    original.write_bytes(original.read_bytes() + b" ")
    v = governanca.verificacoes(ArmazenamentoLocal(copia))
    assert [x["ok"] for x in v if x["camada"] == "Landing"] == [False] and "td-regras.htm" in v[0]["detalhe"]
    assert all(x["ok"] for x in v if x["camada"] != "Landing")

    # LGPD: exportar e apagar as consultas de uma pessoa; a retenção; e a trilha de auditoria
    n = sum(x["usuario"] == "usuaria@exemplo.com" for x in linhas)
    r = cliente.post("/admin/usuarios/exportar", headers=S, json={"email": "Usuaria@Exemplo.com"}).json()
    assert len(r["consultas"]) == n >= 1 and all(
        c["usuario"] == "usuaria@exemplo.com" and c["texto_recebido"] for c in r["consultas"]
    )
    r = cliente.post("/admin/usuarios/apagar", headers=S, json={"email": "usuaria@exemplo.com"}).json()
    assert r == {"email": "usuaria@exemplo.com", "seriam_apagadas": n, "apagadas": 0}  # sem confirmar, só conta
    r = cliente.post(
        "/admin/usuarios/apagar", headers=S, json={"email": "usuaria@exemplo.com", "confirmar": True}
    ).json()
    assert (
        r["apagadas"] == n
        and estado.registro.exportar_usuario("usuaria@exemplo.com") == []
        and "Open WebUI" in r["aviso"]
    )
    with contextlib.closing(sqlite3.connect(estado.cfg.banco)) as con, con:  # uma consulta de 2025
        con.execute("UPDATE consultas SET em = '2025-01-01T00:00:00+00:00' WHERE id = (SELECT MIN(id) FROM consultas)")
    assert cliente.post("/admin/retencao", headers=S, json={}).json()["passaram"] == 1  # sem aplicar, só conta
    assert cliente.post("/admin/retencao", headers=S, json={"aplicar": True}).json()["apagadas"] == 1
    acoes = cliente.get("/admin/auditoria", headers=S).json()["acoes"]
    assert {"entrada", "entrada_recusada", "senha_provisoria", "exportar", "apagar", "retencao"} <= {
        a["acao"] for a in acoes
    }
    apagou = next(a for a in acoes if a["acao"] == "apagar")
    assert (
        apagou["alvo"].startswith("pessoa:")
        and "usuaria" not in apagou["alvo"]
        and apagou["quem"] == "admin@exemplo.com"
    )
    assert apagou["detalhe"] == {"consultas": n} and cliente.get("/admin/auditoria").status_code == 401
    assert "usuaria@exemplo.com" not in json.dumps(acoes)  # o "exportar" de antes também virou pseudônimo
    assert next(a for a in acoes if a["acao"] == "exportar")["alvo"] == apagou["alvo"]
    print(
        "governança: a ficha das fontes com dono e vigência (vencida vira alerta), 10 verificações de dados por camada "
        "(um byte trocado na landing é pego), exportar e apagar os dados de uma pessoa, a retenção de 180 dias e a "
        "trilha de auditoria, com pseudônimo para quem teve os dados apagados"
    )

assert impressao(DADOS) == antes, "a pasta dados mudou durante o teste"
print("pasta dados intacta")
shutil.rmtree(TMP, ignore_errors=True)  # o banco e os .env do teste
print("tudo ok")
