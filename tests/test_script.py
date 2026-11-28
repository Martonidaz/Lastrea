"""O roteiro da apresentação (academic/docs/16) é um contrato: o que ele promete é o que a Lastrea faz (P4 do academic/docs/28, 13/11/2026).

    python tests/test_script.py          (em C:\\Lastrea\\lastrea, a pasta do repositório; cerca de 10 s)

Um roteiro desatualizado faz a apresentação travar na frente da banca: um comando que não existe mais, uma aba que
mudou de nome, uma resposta que não é a que aparece. Este teste lê o academic/docs/16 e confere:
  1. cada pergunta da tabela "As perguntas" está entre as 106, escrita exatamente igual, com a resposta certa dela;
  2. cada linha da tabela "O que cada variante responde" é o que a API responde no modo demonstração (o mesmo caminho
     do passo 3 com --reproducao): o valor em negrito, ou o "Não encontrei" com a regra que barrou;
  3. cada sugestão do chat citada existe (lastrea/chat/open_webui.py, SUGESTOES);
  4. cada comando aponta para um arquivo que existe (lastrea\\operations\\..., lastrea\\tests\\...);
  5. cada lugar do painel citado como **Aba › Sub-aba** (em negrito) existe (panel.html e panel.js).
"""

import hashlib
import json
import logging
import os
import re
import tempfile
import warnings
from pathlib import Path

from lastrea import paths

warnings.filterwarnings("ignore", message=".*httpx2.*")
RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
DADOS = paths.EXPERIMENTO / "dados"
ROTEIRO = (paths.ACADEMICO / "docs" / "16_demo_script.md").read_text(encoding="utf-8")
TMP = Path(tempfile.mkdtemp(prefix="roteiro-teste-"))
CHAVE = "tcc-chave-so-do-teste-do-roteiro"
os.environ.update(
    {
        "LASTREA_CODIGO": str(paths.EXPERIMENTO),
        "LASTREA_DADOS": str(DADOS),
        "LASTREA_BANCO": str(TMP / "queries.sqlite"),
        "LASTREA_OLLAMA": "http://127.0.0.1:9",
        "LASTREA_CHAVE_API_SHA256": hashlib.sha256(CHAVE.encode()).hexdigest(),
        "LASTREA_TAU": "0.4",
        "LASTREA_M": "5",
        "LASTREA_K": "5",
        "LASTREA_WEBUI_DB": str(TMP / "webui.db"),
    }
)
logging.getLogger("lastrea").addHandler(logging.NullHandler())

from lastrea.chat.open_webui import SUGESTOES  # noqa: E402
from lastrea.configuration import VARIANTES, carregar  # noqa: E402


def tabela(titulo: str) -> list[list[str]]:
    """As linhas (sem o cabeçalho) da primeira tabela Markdown depois do título "## <titulo>" ou "### <titulo>"."""
    m = re.search(r"^#{2,3} " + re.escape(titulo) + r"\s*$", ROTEIRO, re.M)
    assert m, f'o roteiro não tem a seção "{titulo}"'
    linhas = []
    for linha in ROTEIRO[m.end() :].splitlines():
        if linha.startswith("|"):
            linhas.append([c.strip() for c in linha.strip().strip("|").split("|")])
        elif linhas:
            break
    assert len(linhas) > 2, f'a seção "{titulo}" não tem tabela'
    return linhas[2:]  # sem o cabeçalho e sem a linha |---|


# 1. as perguntas: exatamente como no gabarito
gabarito = {
    q["id"]: q
    for q in map(json.loads, (DADOS / "laboratorio" / "perguntas.jsonl").read_text(encoding="utf-8").splitlines())
}
perguntas = {}
for pid, texto, certa in tabela("As perguntas"):
    assert pid in gabarito, f"{pid} não está entre as 106"
    assert texto == gabarito[pid]["pergunta"], (
        f"{pid}: escrita diferente do gabarito\n  roteiro:  {texto}\n  gabarito: {gabarito[pid]['pergunta']}"
    )
    esperada = gabarito[pid]["resposta"] or "a base não tem a resposta"
    assert certa == esperada, f"{pid}: a resposta certa é {esperada!r}, e o roteiro diz {certa!r}"
    perguntas[pid] = texto
print(f"roteiro: {len(perguntas)} perguntas, escritas como no gabarito e com a resposta certa")

# 2. o que cada variante responde: a API no modo demonstração
from fastapi.testclient import TestClient  # noqa: E402

from lastrea.api import app as modulo_app  # noqa: E402

estado = modulo_app.montar_estado(carregar(), reproducao=True)
cliente = TestClient(modulo_app.criar_app(estado), base_url="http://127.0.0.1:8000")
id_da_variante = {v.nome: v.id for v in VARIANTES}
REGRA = {
    "V1": "(regra V1)",
    "V2": "(regra V2)",
    "V3": "(regra V3)",
    "C": "(a regra C, de consistência)",
    "R1": "(regra R1)",
    "R2": "(regra R2)",
    "R3": "(regra R3)",
    "sem base": "não achou a resposta",
}
casos = tabela("O que cada variante responde")
for pid, nome, responde in casos:
    assert pid in perguntas, f'{pid} está em "O que cada variante responde", mas não em "As perguntas"'
    assert nome in id_da_variante, f"a variante {nome!r} não existe no chat; as que existem: {sorted(id_da_variante)}"
    r = cliente.post(
        "/v1/chat/completions",
        headers={"Authorization": f"Bearer {CHAVE}"},
        json={"model": id_da_variante[nome], "messages": [{"role": "user", "content": perguntas[pid]}]},
    )
    assert r.status_code == 200, r.text
    texto = r.json()["choices"][0]["message"]["content"]
    barrada = re.fullmatch(r"Não encontrei \((.+)\)", responde)
    if barrada:
        assert texto.startswith("**Não encontrei"), (
            f'{pid} em {nome}: o roteiro diz "{responde}", e a resposta é {texto[:80]!r}'
        )
        assert REGRA[barrada.group(1)] in texto, (
            f"{pid} em {nome}: esperava {REGRA[barrada.group(1)]!r} em {texto[:200]!r}"
        )
    else:
        valor = re.fullmatch(r"\*\*(.+?)\*\*.*", responde)
        assert valor, f'{pid} em {nome}: "{responde}" não é nem **valor** nem Não encontrei (regra)'
        assert texto.startswith(f"**{valor.group(1)}**"), (
            f"{pid} em {nome}: o roteiro diz {valor.group(1)!r}, e a resposta é {texto[:80]!r}"
        )
        if "conferido" in responde:
            assert "Conferido antes de entregar" in texto, f"{pid} em {nome}: a resposta não diz que foi conferida"
print(f"roteiro: as {len(casos)} respostas prometidas são as que a API dá no modo demonstração")

# 3. as sugestões do chat citadas pelo título
titulos = {s["title"][0] for s in SUGESTOES}
citadas = set(re.findall(r"sugestão \"([^\"]+)\"", ROTEIRO))
assert citadas and citadas <= titulos, f"sugestões que o chat não tem: {sorted(citadas - titulos)}"
print(f"roteiro: as {len(citadas)} sugestões citadas existem no chat")

# 4. os comandos: cada arquivo citado existe
caminhos = set(
    re.findall(r"\b((?:tests|src|academic)\\[\w\\]+\.py)\b", ROTEIRO)
)  # 23/11: a partir da raiz do repositório (doc 38)
assert caminhos, "o roteiro não cita nenhum comando"
faltam = sorted(c for c in caminhos if not (RAIZ / c.replace("\\", "/")).exists())
assert not faltam, f"comandos que apontam para arquivos que não existem: {faltam}"
assert "executar\\" not in ROTEIRO, "a pasta executar\\ virou lastrea\\operations\\ (29/10)"
for velho in ("operacao\\", "testes\\", "plataforma\\", "OneDrive"):  # 18/11: os nomes de antes e a pasta antiga
    assert velho not in ROTEIRO, (
        f"o roteiro ainda cita {velho!r} (desde 23/11: a partir de C:\\Lastrea\\lastrea, doc 38)"
    )
assert "python -m lastrea" in ROTEIRO and "python start.py" not in ROTEIRO, (
    "desde 23/11 (doc 38), a Lastrea sobe com python -m lastrea, e o painel liga o resto"
)
assert not re.search(r"step[1-5]_|start_api|start_chat|open_browser", ROTEIRO), "os cinco passos saíram (ADR-0018)"
print(f"roteiro: os {len(caminhos)} arquivos dos comandos existem; a Lastrea sobe com python -m lastrea")

# 5. os lugares do painel: "Aba › Sub-aba"
html = (paths.PACOTE / "admin_panel" / "static" / "panel.html").read_text(encoding="utf-8")
js = (paths.PACOTE / "admin_panel" / "static" / "panel.js").read_text(encoding="utf-8")
nome_da_aba = dict(re.findall(r'data-aba="([^"]+)"[^>]*title="([^"]+)"', html))
bloco = re.search(r"const ABAS = \{(.+?)\n\};", js, re.S).group(1)
lugares = set()
for aba, subs in re.findall(r"^\s*(\w+): \[(.+)\],?$", bloco, re.M):
    for _, sub in re.findall(r"\['([^']+)', '([^']+)'\]", subs):
        lugares.add(f"{nome_da_aba[aba]} › {sub}")
citados = set(re.findall(r"\*\*([^*\n]+? › [^*\n]+?)\*\*", ROTEIRO))  # o roteiro os escreve em negrito
assert citados, "o roteiro não cita nenhum lugar do painel"
fora = sorted(c for c in citados if c not in lugares)
assert not fora, f"lugares do painel que não existem: {fora}; os que existem: {sorted(lugares)}"
print(f"roteiro: os {len(citados)} lugares do painel citados existem")
print("tudo ok")
