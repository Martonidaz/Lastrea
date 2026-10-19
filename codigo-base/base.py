"""Base de conhecimento com controle de alucinação: Landing -> Bronze -> Silver -> Gold -> Serving.

Uma versão pequena da base interna da Cerebras (conectores que gravam fontes diferentes num esquema
único, busca híbrida com fusão por posição, resposta com citação), rodando num notebook sem GPU, e
acrescida do que o TCC mede: a resposta só é entregue se as amostras concordarem (entropia semântica)
e se passar na validação estrutural (formato, citação existente, valor presente no trecho citado).
Caso contrário, a base se abstém ("não encontrei").

  python base.py bronze dados\\landing\\pr-irpf-2026.pdf --fonte RFB-IRPF --tipo pdf_qa --nome "..." --url ... --vigencia AAAA-MM-DD
  python base.py silver                       fontes -> unidades de conhecimento num esquema único
  python base.py gold                         controle de qualidade + quarentena + embeddings
  python base.py perguntar "Qual a taxa de custódia do Tesouro Direto?"
  python base.py responder                    roda o conjunto de perguntas do laboratório (1 gulosa + M amostras)
  python base.py reproduzir                   refaz, na ordem do registro, chamadas gravadas e compara os textos
"""
import argparse
import hashlib
import html.parser
import json
import math
import os
import re
import time
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

DADOS = Path("dados")
OLLAMA = "http://localhost:11434"


def pasta(d: Path, camada: str) -> Path:
    p = d / camada
    p.mkdir(parents=True, exist_ok=True)
    return p


def ler_jsonl(caminho: Path) -> list[dict]:
    if not Path(caminho).exists():
        return []
    with open(caminho, encoding="utf-8") as f:
        return [json.loads(linha) for linha in f if linha.strip()]


def gravar_jsonl(caminho: Path, linhas: list[dict]) -> None:
    with open(caminho, "w", encoding="utf-8") as f:
        for linha in linhas:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")


def sha12(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def normalizar(s: str) -> str:
    """Minúsculas, sem acento, "º" -> "o", espaços colapsados: a forma em que tudo é comparado."""
    s = s.replace("º", "o").replace("°", "o").replace("ª", "a")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


# ----------------------------------------------------------------------------------------
# LANDING + BRONZE: o arquivo como veio, o manifesto e o texto bruto. Nada aqui interpreta.
# ----------------------------------------------------------------------------------------

TIPOS = ("pdf_qa", "pdf_artigos", "html")     # um conector por formato de fonte (silver)
EXTRATOR = "pdfplumber-v1"                    # como o PDF vira texto; mudar aqui cria nova versão na bronze


def _linhas(palavras: list[dict]) -> list[tuple[float, str]]:
    """Palavras do PDF -> linhas (topo, texto): mesma altura (até 3 pontos de diferença) = mesma linha."""
    linhas = []
    for w in sorted(palavras, key=lambda w: w["top"]):
        if linhas and w["top"] - linhas[-1][0] <= 3:
            linhas[-1][1].append(w)
        else:
            linhas.append((w["top"], [w]))
    return [(topo, " ".join(w["text"] for w in sorted(ws, key=lambda w: w["x0"]))) for topo, ws in linhas]


def texto_da_pagina(pagina, margem: float = 0) -> str:
    """Texto de uma página de PDF. Sem `margem`, o do pdfplumber. Com `margem` (coordenada x, em pontos):
    a página tem notas na margem esquerda (o regulamento do FGC põe "CAPÍTULO I - Da Garantia Ordinária"
    ao lado do Art. 1º, e o pdfplumber mistura as duas colunas na mesma linha). Então as palavras que
    começam antes da margem são separadas do corpo, as linhas seguidas da margem viram uma nota só, e a
    nota entra como linha própria logo antes da linha do corpo mais próxima dela na altura (a nota pode
    estar uns pontos abaixo da linha do artigo, porque a fonte da margem é outra)."""
    if not margem:
        return pagina.extract_text() or ""
    palavras = pagina.extract_words()
    corpo = _linhas([w for w in palavras if w["x0"] >= margem])
    notas = []                                           # [topo da 1ª linha, texto, topo da última linha]
    for topo, texto in _linhas([w for w in palavras if w["x0"] < margem]):
        if notas and topo - notas[-1][2] <= 20:          # linha logo abaixo da anterior: mesma nota
            notas[-1][1] += " " + texto
            notas[-1][2] = topo
        else:
            notas.append([topo, texto, topo])
    saida = []
    for i, (topo, texto) in enumerate(corpo):
        seguinte = corpo[i + 1][0] if i + 1 < len(corpo) else topo + 20      # depois da última: o rodapé
        while notas and notas[0][0] < (topo + seguinte) / 2:   # mais perto desta linha que da seguinte
            saida.append(notas.pop(0)[1])
        saida.append(texto)
    return "\n".join(saida + [n[1] for n in notas])


def ler_paginas(caminho: Path, margem: float = 0) -> list[str]:
    """PDF -> uma string por página; HTML e TXT -> uma página com o conteúdo bruto (o conector do HTML
    precisa das marcações, então elas ficam)."""
    if caminho.suffix.lower() in (".txt", ".html", ".htm"):
        return [caminho.read_text(encoding="utf-8", errors="replace")]
    import pdfplumber                                  # import tardio: só a ingestão de PDF precisa dele
    with pdfplumber.open(str(caminho)) as pdf:
        return [texto_da_pagina(p, margem) for p in pdf.pages]


def ingerir(arquivo: Path, fonte: str, tipo: str, nome: str, url: str, vigencia: str, d: Path = DADOS,
            filtro: str = "", margem: float = 0) -> dict | None:
    """Landing -> bronze. O manifesto é um registro: cada ingestão é uma linha, e a silver usa a mais
    recente de cada fonte. Repetir a última ingestão de uma fonte não faz nada; mudar o filtro, o nome ou a
    vigência acrescenta uma linha. O texto de um arquivo (SHA-256 + extrator) é guardado uma vez só.
    `filtro` (expressão regular sobre "local seção" da unidade, ex.: "q706 operacoes em bolsa - isencao")
    fica no manifesto: a silver só aproveita as unidades que casam com ele, e quem lê o manifesto sabe o
    que ficou de fora. `margem` faz parte do extrator (muda o texto extraído)."""
    assert tipo in TIPOS, f"tipo deve ser um de {TIPOS}"
    b = pasta(d, "bronze")
    sha = sha256_arquivo(arquivo)
    extrator = ("texto" if arquivo.suffix.lower() in (".txt", ".html", ".htm") else
                EXTRATOR + (f"-margem{margem:g}" if margem else ""))
    entrada = {"fonte": fonte, "tipo": tipo, "nome": nome, "arquivo": arquivo.name, "url": url,
               "vigencia_conferida_em": vigencia, "filtro": filtro, "sha256": sha, "extrator": extrator}
    manifesto = ler_jsonl(b / "manifesto.jsonl")
    ultima = next((m for m in reversed(manifesto) if m["fonte"] == fonte), None)
    if ultima and {k: ultima.get(k) for k in entrada} == entrada:
        return None                                       # a mesma ingestão de novo: nada a fazer
    ja_lido = next((m for m in manifesto if m["sha256"] == sha and m["extrator"] == extrator), None)
    if ja_lido:
        n_paginas = ja_lido["paginas"]                    # o texto já está na bronze: só o manifesto ganha linha
    else:
        paginas = ler_paginas(arquivo, margem)
        n_paginas = len(paginas)
        with open(b / "paginas.jsonl", "a", encoding="utf-8") as f:
            for i, texto in enumerate(paginas, 1):
                f.write(json.dumps({"sha256": sha, "extrator": extrator, "pagina": i, "texto": texto},
                                   ensure_ascii=False) + "\n")
    entrada.update(paginas=n_paginas, capturado_em=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    with open(b / "manifesto.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
    return entrada


# ----------------------------------------------------------------------------------------
# SILVER: um conector por formato; todos gravam a mesma "unidade de conhecimento":
#   {id, fonte, nome_fonte, secao, titulo, texto, ordem, vigencia}
# A unidade segue primeiro a estrutura da fonte (uma pergunta, um artigo, uma seção); só depois, se passar
# de LIMITE_UNIDADE caracteres, é dividida em partes, cortadas no fim de um bloco ou de uma frase.
# ----------------------------------------------------------------------------------------

def limpar(paginas: list[str]) -> str:
    """Remove cabeçalho/rodapé repetido (inclusive o número da página), a hifenização de fim de linha e o
    pontilhado das tabelas de exemplo ("Prêmio pago..........R$ 2.000,00"), que só gastaria contexto."""
    def molde(linha: str) -> str:
        return re.sub(r"\d+", "#", normalizar(linha))
    conta = Counter(m for p in paginas for m in {molde(l) for l in p.splitlines() if l.strip()})
    repetidas = {m for m, n in conta.items() if len(paginas) > 1 and n >= max(2, len(paginas) / 2) and len(m) < 120}
    texto = "\n".join(l for p in paginas for l in p.splitlines() if molde(l) not in repetidas)
    texto = re.sub(r"\.{4,}", " ... ", texto)
    return re.sub(r"(\w)-\n([a-zà-ú])", r"\1\2", texto)


def maiuscula(linha: str) -> bool:
    letras = [c for c in linha if c.isalpha()]
    return len(letras) >= 6 and sum(c.isupper() for c in letras) / len(letras) > 0.85


RE_PERGUNTA = re.compile(r"(?m)^[ \t]*(\d{3})[ \t]*[—–-][ \t]*")  # "612 — Como é tributado ...?"
RE_RETORNO = re.compile(r"(?im)^[ \t]*retorno ao sum[áa]rio[ \t]*$")


def unidades_pdf_qa(texto: str, fonte: str) -> list[dict]:
    """Perguntas e respostas numeradas (formato da Receita): uma unidade por pergunta, com a resposta.
    A seção é o último título em maiúsculas antes da pergunta (o título que ocupa duas linhas vira um só)."""
    texto = RE_RETORNO.sub("", texto)
    inicios = list(RE_PERGUNTA.finditer(texto))
    secoes, fim_do_titulo = [], -2                        # [(posição, título)]; onde acabou o último título
    for m in re.finditer(r"(?m)^.+$", texto):
        if maiuscula(m.group(0)):
            if secoes and m.start() == fim_do_titulo + 1:     # linha logo abaixo de outro título: continuação
                secoes[-1] = (secoes[-1][0], f"{secoes[-1][1]} {m.group(0).strip()}")
            else:
                secoes.append((m.start(), m.group(0).strip()))
            fim_do_titulo = m.end()
    out = []
    for i, m in enumerate(inicios):
        fim = inicios[i + 1].start() if i + 1 < len(inicios) else len(texto)
        bloco = texto[m.end():fim]
        corte = bloco.find("?")
        pergunta = bloco[: corte + 1] if 0 <= corte < 400 else bloco.split("\n", 1)[0]
        resposta = bloco[len(pergunta):]
        secao = next((s for pos, s in reversed(secoes) if pos < m.start()), "")
        resposta = "\n".join(l for l in resposta.splitlines() if not maiuscula(l) or len(l) > 120)
        out.append({"local": f"q{m.group(1)}", "secao": secao, "titulo": re.sub(r"\s+", " ", pergunta).strip(),
                    "texto": re.sub(r"\s+", " ", resposta).strip()})
    return out


RE_INICIO_ARTIGO = re.compile(r"(?m)^[ \t]*Art\.[ \t]*(\d+)[ \t]*[º°o]?[ \t]*(?:-[ \t]*([A-Z])\b)?[ \t]*\.?")
RE_TITULO = re.compile(r"(?m)^[ \t]*(?:T[ÍI]TULO|CAP[ÍI]TULO|Se[çc][ãa]o|Subse[çc][ãa]o)\s+[IVXLC]+\b.*$")
_ALTERACAO = r"(?:reda[çc][ãa]o dada|inclu[íi]d[oa]|acrescid[oa]|renumerad[oa])"
RE_NOTA = re.compile(rf"\((?:{_ALTERACAO}|vide|vig[êe]ncia)[^)]*\)", re.IGNORECASE)
RE_REVOGACAO = re.compile(r"\((revogad[oa][^)]*)\)", re.IGNORECASE)
# começo de dispositivo numa linha: artigo, parágrafo (seguido de maiúscula: "§ 3º será contado" é só uma
# referência que caiu no começo da linha), parágrafo único, inciso ("VIII - ") ou alínea ("a) ")
RE_DISPOSITIVO = re.compile(r"(?m)^[ \t]*(Art\.[ \t]*\d+[ \t]*[º°o]?(?:[ \t]*-[ \t]*[A-Z]\b)?\.?|§[ \t]*\d+[ \t]*[º°o]?(?=[ \t]+[A-ZÀ-Ú])"
                            r"|Par[áa]grafo [úu]nico\.?|[IVXLC]+[ \t]*[-–](?=[ \t])|[a-z]\)(?=[ \t]))")


def tirar_revogados(texto: str) -> str:
    """O dispositivo revogado (do seu começo até a nota "(Revogado pela ...)") sai do texto e fica só a
    marca: "§ 5º [revogado pela Resolução CMN nº 5.279 de 22/01/2026]". A nota de revogação é dado, não
    ruído: apagá-la sem apagar o texto faria a base servir uma regra que não vale mais."""
    while m := RE_REVOGACAO.search(texto):
        comecos = list(RE_DISPOSITIVO.finditer(texto, 0, m.start()))
        ini, rotulo = (comecos[-1].start(), comecos[-1].group(1)) if comecos else (m.start(), "")
        marca = re.sub(r"\s+", " ", m.group(1))
        texto = f"{texto[:ini]}{rotulo} [{marca[0].lower()}{marca[1:]}]{texto[m.end():]}"
    return texto


def unidades_pdf_artigos(texto: str, fonte: str) -> list[dict]:
    """Regulamento dividido em artigos: uma unidade por artigo; a seção é o último CAPÍTULO/Seção visto.
    Os títulos saem do texto do artigo de cima (são do artigo de baixo), as notas de alteração somem e o
    que foi revogado vira só a marca de revogação."""
    texto = tirar_revogados(texto)
    inicios = list(RE_INICIO_ARTIGO.finditer(texto))
    out, secao = [], ""
    antes = texto[: inicios[0].start()] if inicios else ""
    for t in RE_TITULO.finditer(antes):
        secao = t.group(0).strip()
    for i, m in enumerate(inicios):
        fim = inicios[i + 1].start() if i + 1 < len(inicios) else len(texto)
        bruto = texto[m.start():fim]
        titulos = list(RE_TITULO.finditer(bruto))
        corpo = RE_TITULO.sub("", bruto)                                  # o título sai; o texto fica todo
        numero = m.group(1).lstrip("0") + (f"-{m.group(2)}" if m.group(2) else "")
        out.append({"local": f"art{numero}", "secao": secao, "titulo": f"Art. {numero}",
                    "texto": re.sub(r"\s+", " ", RE_NOTA.sub("", corpo)).strip()})
        if titulos:
            secao = " · ".join(t.group(0).strip() for t in titulos)    # vale para os artigos seguintes
    return out


class _LeitorHTML(html.parser.HTMLParser):
    """Blocos de texto de uma página: (nível do título ou 0, texto). Cada linha de tabela vira um bloco
    que se sustenta sozinho ("Situação: Manter até o vencimento; Taxa de Custódia: 0,00%"). Ficam de fora
    o menu, o cabeçalho e o rodapé do site, scripts, formulários e a trilha "Home > Produtos > ...".
    Os botões NÃO ficam de fora: no site do Tesouro, o título de cada regra é um botão que abre a regra."""
    IGNORAR = {"title", "script", "style", "noscript", "svg", "nav", "header", "footer", "form", "select",
               "iframe", "template"}
    BLOCOS = {"p", "li", "dd", "dt", "blockquote", "div", "section", "article", "summary", "br"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocos, self.buf, self.nivel = [], [], 0
        self.ignorar = None          # [tag que abriu o trecho ignorado, quantas dessa tag estão abertas]
        self.tabelas = []            # pilha de tabelas abertas: {legenda, linhas}; linha = [(é <th>?, texto)]
        self.celula = None           # [é <th>?, pedaços de texto] da célula aberta

    def _fechar(self):
        texto = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        if texto:
            self.blocos.append((self.nivel, texto))
        self.buf, self.nivel = [], 0

    def handle_starttag(self, tag, attrs):
        if self.ignorar:                                    # dentro de um trecho ignorado: só conta
            if tag == self.ignorar[0]:                      # a mesma tag aberta de novo lá dentro
                self.ignorar[1] += 1
            return
        marcas = " ".join(v or "" for k, v in attrs if k in ("class", "id", "aria-label")).lower().split()
        if tag in self.IGNORAR or "breadcrumb" in marcas or "breadcrumbs" in marcas:
            self.ignorar = [tag, 1]
        elif tag == "table":
            self._fechar()
            legenda = ""                 # parágrafo curto logo antes da tabela ("Tesouro Educa+") = nome dela
            if self.blocos and self.blocos[-1][0] == 0 and len(self.blocos[-1][1]) <= 80 \
                    and not self.blocos[-1][1].endswith((".", ";")):
                legenda = self.blocos.pop()[1].rstrip(":").strip()
            self.tabelas.append({"legenda": legenda, "linhas": []})
        elif self.tabelas and tag == "tr":
            self.tabelas[-1]["linhas"].append([])
        elif self.tabelas and tag in ("td", "th"):
            self.celula = [tag == "th", []]
        elif self.celula is not None and tag in self.BLOCOS:
            self.celula[1].append(" ")                      # <br> ou <li> dentro da célula: só um espaço
        elif tag in ("h1", "h2", "h3", "h4"):
            self._fechar()
            self.nivel = int(tag[1])
        elif tag in self.BLOCOS and not self.tabelas:
            self._fechar()

    def handle_endtag(self, tag):
        if self.ignorar:
            if tag == self.ignorar[0]:
                self.ignorar[1] -= 1
                if not self.ignorar[1]:
                    self.ignorar = None
            return
        if tag in ("td", "th") and self.celula is not None:
            if self.tabelas and self.tabelas[-1]["linhas"]:
                texto = re.sub(r"\s+", " ", "".join(self.celula[1])).strip()
                self.tabelas[-1]["linhas"][-1].append((self.celula[0], texto))
            self.celula = None
        elif tag == "table" and self.tabelas:
            tabela = self.tabelas.pop()                     # cada linha leva o nome da tabela: se sustenta sozinha
            self.blocos += [(0, f"{tabela['legenda']} — {t}" if tabela["legenda"] else t)
                            for t in linhas_de_tabela(tabela["linhas"])]
        elif tag in ("h1", "h2", "h3", "h4") or (tag in self.BLOCOS and not self.tabelas):
            self._fechar()

    def handle_data(self, data):
        if self.ignorar:
            return
        if self.celula is not None:
            self.celula[1].append(data)
        elif not self.tabelas:
            self.buf.append(data)


def linhas_de_tabela(linhas: list[list[tuple[bool, str]]]) -> list[str]:
    """Uma tabela -> um texto por linha, "cabeçalho: valor; cabeçalho: valor". O cabeçalho é a 1ª linha
    se ela for toda de <th> ou, numa tabela de 3 ou mais linhas do mesmo tamanho, se ela só tiver textos
    curtos (muitos sites usam <td> no cabeçalho). Linha com rótulo em <th> e valor em <td>: "rótulo: valor"."""
    linhas = [l for l in linhas if any(t for _, t in l)]
    if not linhas:
        return []
    cab, primeira = None, linhas[0]
    if len(primeira) > 1 and (all(th for th, _ in primeira) or (
            len(linhas) >= 3 and len({len(l) for l in linhas}) == 1 and all(len(t) <= 40 for _, t in primeira))):
        cab, linhas = [t for _, t in primeira], linhas[1:]
    out = []
    for linha in linhas:
        if cab and len(linha) == len(cab):
            out.append("; ".join(f"{c}: {t}" if c else t for c, (_, t) in zip(cab, linha) if t))
            continue
        rotulo = " ".join(t for th, t in linha if th and t)
        valor = "; ".join(t for th, t in linha if not th and t)
        out.append(f"{rotulo}: {valor}" if rotulo and valor else rotulo or valor)
    return out


def unidades_html(pagina: str, fonte: str) -> list[dict]:
    """Uma unidade por seção da página: cada título (h1 a h4) abre uma seção. Se houver <main>, só ele
    entra; e o que vem antes do primeiro <h1> com texto (menu, "Voltar", atalhos de acessibilidade) fica
    de fora. Um bloco por linha: é onde o corte de unidades longas (silver) prefere cortar."""
    corpo = re.search(r"(?is)<main\b.*?</main>", pagina)
    leitor = _LeitorHTML()
    leitor.feed(corpo.group(0) if corpo else pagina)
    leitor._fechar()
    blocos = leitor.blocos
    inicio = next((i for i, (nivel, _) in enumerate(blocos) if nivel == 1), 0)
    secoes = []                                           # [título, [blocos de texto]]
    for nivel, texto in blocos[inicio:]:
        if nivel or not secoes:
            secoes.append([texto if nivel else "", [] if nivel else [texto]])
        else:
            secoes[-1][1].append(texto)
    return [{"local": f"s{k:02d}", "secao": titulo, "titulo": titulo, "texto": "\n".join(textos)}
            for k, (titulo, textos) in enumerate((s for s in secoes if s[1]), 1)]


CONECTORES = {"pdf_qa": unidades_pdf_qa, "pdf_artigos": unidades_pdf_artigos, "html": unidades_html}

LIMITE_UNIDADE = 1200         # caracteres: unidade maior que isso é dividida em partes (ver `partir`)
RE_FIM_DE_BLOCO = re.compile(r"\n+")                                       # parágrafo, item, linha de tabela
RE_FIM_DE_FRASE = re.compile(r"(?<=[^.][.;!?])[ \t]+(?=[A-ZÀ-Ú§(“\"•])")   # pontuação + espaço + maiúscula
#                                    ^ "..." (reticências, pontilhado) não é fim de frase


def partir(texto: str, limite: int = LIMITE_UNIDADE) -> list[str]:
    """Texto acima do limite -> partes de até `limite` caracteres, de tamanho parecido. Corta, nesta ordem
    de preferência: no fim de um bloco (não separa a linha de uma tabela), no fim de uma frase ou, se não
    houver nenhum dos dois, no último espaço. Uma parte nunca fica com menos de 1/4 do limite (a não ser a
    última). Ponto seguido de número ("art. 2º") não é fim de frase."""
    if len(texto) <= limite:
        return [texto]
    blocos = [m.end() for m in RE_FIM_DE_BLOCO.finditer(texto)]
    frases = [m.end() for m in RE_FIM_DE_FRASE.finditer(texto)]
    partes, ini = [], 0
    while len(texto) - ini > limite:
        resta = len(texto) - ini
        alvo = resta / -(-resta // limite)               # tamanho de cada parte, se o resto fosse dividido igual
        janela = range(ini + limite // 4, ini + limite + 1)               # onde o corte pode cair
        cabem = [c for c in blocos if c in janela] or [c for c in frases if c in janela]
        espaco = texto.rfind(" ", ini + limite // 4, ini + limite)
        fim = min(cabem, key=lambda c: abs(c - ini - alvo)) if cabem else espaco if espaco > ini else ini + limite
        partes.append(texto[ini:fim].strip())
        ini = fim
    return [p for p in partes + [texto[ini:].strip()] if p]


def construir_silver(d: Path = DADOS) -> tuple[list[dict], dict]:
    """Bronze -> silver: cada fonte (a entrada mais recente do manifesto) passa pelo seu conector; o filtro
    da fonte escolhe as unidades; a unidade longa vira partes (id "q725.1", "q725.2"...), cada uma com o
    título e a seção da unidade inteira. Reconstrói tudo a partir da bronze: rodar de novo dá o mesmo resultado."""
    b, s = pasta(d, "bronze"), pasta(d, "silver")
    paginas = defaultdict(list)
    for p in ler_jsonl(b / "paginas.jsonl"):
        paginas[(p["sha256"], p["extrator"])].append((p["pagina"], p["texto"]))
    vigentes = {}
    for m in ler_jsonl(b / "manifesto.jsonl"):
        vigentes[m["fonte"]] = m
    unidades, resumo = [], {}
    for fonte, m in sorted(vigentes.items()):
        textos = [t for _, t in sorted(set(paginas[(m["sha256"], m["extrator"])]))]
        assert len(textos) == m["paginas"], f"{fonte}: {len(textos)} páginas na bronze, {m['paginas']} no manifesto"
        bruto = textos[0] if m["tipo"] == "html" else limpar(textos)
        achadas = CONECTORES[m["tipo"]](bruto, fonte)
        filtro = re.compile(m["filtro"], re.IGNORECASE) if m.get("filtro") else None
        aproveitadas = [u for u in achadas if not filtro or filtro.search(f"{u['local']} {normalizar(u['secao'])}")]
        n_antes = len(unidades)
        for u in aproveitadas:
            partes = partir(u["texto"])
            for k, parte in enumerate(partes, 1):
                local = f"{u['local']}.{k}" if len(partes) > 1 else u["local"]
                unidades.append({"id": f"{fonte}:{local}", "fonte": fonte, "nome_fonte": m["nome"],
                                 "ordem": len(unidades) - n_antes, "vigencia": m["vigencia_conferida_em"],
                                 "_fonte_sha256": m["sha256"], "secao": u["secao"], "titulo": u["titulo"],
                                 "texto": parte})
        resumo[fonte] = {"encontradas": len(achadas), "aproveitadas": len(aproveitadas),
                         "unidades": len(unidades) - n_antes}
    ids = Counter(u["id"] for u in unidades)
    repetidos = [i for i, n in ids.items() if n > 1]
    assert not repetidos, f"ids repetidos na silver (a estrutura da fonte tem números duplicados?): {repetidos[:5]}"
    gravar_jsonl(s / "unidades.jsonl", unidades)
    return unidades, resumo


# ----------------------------------------------------------------------------------------
# GOLD: só publica a unidade que passa no controle de qualidade; o resto vai para a quarentena, com o
# motivo. Publicadas + quarentena = silver (reconciliação). Depois, os embeddings das publicadas.
# ----------------------------------------------------------------------------------------

RE_SO_REVOGADO = re.compile(r"\s*Art\.[^\[]{0,12}\[revogad[oa][^\]]*\]\s*")


def motivo_quarentena(u: dict, vistos: set) -> str | None:
    """Primeira regra violada, ou None se a unidade passa."""
    texto = u["texto"]
    if RE_SO_REVOGADO.fullmatch(texto):
        return "revogada"                                  # o artigo inteiro foi revogado: existe, mas não vale
    if len(texto) < 40:
        return "curta"                                     # título solto, linha de menu
    letras = sum(c.isalpha() for c in texto)
    if letras / len(texto) < 0.5:
        return "texto_quebrado"                            # extração de PDF que virou sopa de símbolos
    chave = normalizar(texto)
    if chave in vistos:
        return "duplicada"                                 # mesma regra copiada em duas fontes: fica a primeira
    vistos.add(chave)
    return None


def conteudo(u: dict) -> str:
    """O que a unidade diz: o título (a pergunta, o artigo) + o texto. É onde a validação procura o valor."""
    novo = u["titulo"] and u["titulo"] != u["secao"] and u["titulo"] not in u["texto"]
    return f"{u['titulo']}\n{u['texto']}" if novo else u["texto"]


def texto_para_embedding(u: dict) -> str:
    """O que se indexa e o que o modelo lê: um cabeçalho de contexto (fonte · seção) + o conteúdo. A parte 3
    de um artigo ("§ 3º O total dos créditos...") não diz que é do FGC; o cabeçalho diz."""
    cabecalho = " · ".join(x for x in (u["nome_fonte"], u["secao"]) if x)
    return f"{cabecalho}\n{conteudo(u)}"


# O experimento roda só na CPU (doc 12, nota 1). num_gpu é o número de camadas do modelo que o Ollama põe na
# GPU; com 0, nenhuma: o Ollama carrega o modelo só na CPU, qualquer que seja a configuração do Windows. Um
# modelo que já estava carregado de outro jeito (por um `ollama run` no terminal, por exemplo) é recarregado.
SO_CPU = {"num_gpu": 0}


def montar_embedder(modelo: str, url: str = OLLAMA, lote: int = 16, so_cpu: bool = True):
    """Devolve embedder(textos) -> matriz (n, d) com linhas de norma 1, pelo /api/embed do Ollama."""
    def embedder(textos: list[str]) -> np.ndarray:
        vetores = []
        for i in range(0, len(textos), lote):
            corpo = {"model": modelo, "input": textos[i:i + lote], **({"options": SO_CPU} if so_cpu else {})}
            req = urllib.request.Request(f"{url}/api/embed", data=json.dumps(corpo).encode("utf-8"),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=1800) as r:
                vetores += json.loads(r.read())["embeddings"]
        e = np.asarray(vetores, dtype=np.float32)
        return e / np.linalg.norm(e, axis=1, keepdims=True)
    return embedder


def nome_completo(modelo: str) -> str:
    """O Ollama guarda todo modelo com uma etiqueta: quem pede "bge-m3" recebe "bge-m3:latest"."""
    return modelo if ":" in modelo else modelo + ":latest"


def digest_modelo(modelo: str, url: str = OLLAMA) -> str:
    """Identificador imutável dos pesos (o nome do modelo pode apontar para outro arquivo amanhã)."""
    try:
        with urllib.request.urlopen(f"{url}/api/tags", timeout=30) as r:
            modelos = json.loads(r.read())["models"]
    except OSError as erro:
        raise SystemExit(f"o Ollama não respondeu em {url} ({erro}): abra o aplicativo e tente de novo")
    for m in modelos:
        if nome_completo(modelo) in (m["name"], m["model"]):
            return m["digest"]
    raise SystemExit(f"modelo {modelo} não encontrado no Ollama: rode `ollama pull {modelo}`")


def exigir_atual(derivado: Path, origem: Path, etapa: str) -> None:
    """Como o `make`: a camada seguinte só anda se o derivado existir e for mais novo que a origem."""
    if not derivado.exists() or (origem.exists() and derivado.stat().st_mtime < origem.stat().st_mtime):
        raise SystemExit(f"{derivado} ausente ou mais velho que {origem.name}: rode `python base.py {etapa}` antes")


def publicar_gold(d: Path, embedder, auditoria: dict) -> dict:
    s, g = pasta(d, "silver"), pasta(d, "gold")
    exigir_atual(s / "unidades.jsonl", pasta(d, "bronze") / "manifesto.jsonl", "silver")
    unidades = ler_jsonl(s / "unidades.jsonl")
    vistos, publicadas, quarentena = set(), [], []
    for u in unidades:
        motivo = motivo_quarentena(u, vistos)
        (quarentena if motivo else publicadas).append({**u, "motivo": motivo} if motivo else u)
    assert len(publicadas) + len(quarentena) == len(unidades), "reconciliação silver -> gold falhou"
    e = embedder([texto_para_embedding(u) for u in publicadas]) if publicadas else np.zeros((0, 1), np.float32)
    gravar_jsonl(g / "unidades.jsonl", publicadas)
    gravar_jsonl(g / "quarentena.jsonl", quarentena)
    np.save(g / "embeddings.npy", e)
    indice = {**auditoria, "unidades": len(publicadas), "dimensao": int(e.shape[1]),
              "ids_sha": sha12("\n".join(u["id"] for u in publicadas))}
    (g / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"publicadas": len(publicadas), "quarentena": dict(Counter(q["motivo"] for q in quarentena))}


# ----------------------------------------------------------------------------------------
# SERVING, 1/2: busca híbrida. BM25 acha o termo exato ("come-cotas"); a densa acha o mesmo sentido
# com outras palavras. As duas listas são fundidas pela POSIÇÃO (RRF, k = 60), não pela nota.
# ----------------------------------------------------------------------------------------

PARADAS = set("a o e de da do das dos em no na nos nas um uma uns umas para por com sem que se ao aos as os "
              "ou como qual quais quanto quanta e eh ser sao foi pelo pela pelos pelas sua seu suas seus "
              "isso este esta esse essa ele ela eles elas nao mais muito ja tem ter ha".split())


def termos(texto: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+(?:[.,][0-9]+)*", normalizar(texto)) if t not in PARADAS]


ORCAMENTO_CONTEXTO = 6000     # caracteres de trechos por pergunta (~1.800 tokens): cabe em num_ctx = 4096 com
                              # a instrução e a resposta, e um modelo de 3B ainda lê tudo com atenção


class Indice:
    """Unidades publicadas + BM25 (calculado na carga, é rápido para milhares de unidades) + embeddings."""
    K1, B = 1.2, 0.75

    def __init__(self, unidades: list[dict], embeddings: np.ndarray, embedder):
        self.unidades, self.e, self.embedder = unidades, embeddings, embedder
        self.pos = {u["id"]: i for i, u in enumerate(unidades)}
        self.docs = [Counter(termos(texto_para_embedding(u))) for u in unidades]
        self.tam = np.array([sum(c.values()) for c in self.docs], dtype=float)
        self.media = float(self.tam.mean()) if len(self.tam) else 0.0
        df = Counter(t for c in self.docs for t in c)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    @classmethod
    def carregar(cls, d: Path, embedder) -> "Indice":
        g = d / "gold"
        exigir_atual(g / "unidades.jsonl", d / "silver" / "unidades.jsonl", "gold")
        return cls(ler_jsonl(g / "unidades.jsonl"), np.load(g / "embeddings.npy"), embedder)

    def bm25(self, pergunta: str, n: int) -> list[str]:
        q = set(termos(pergunta))
        notas = np.zeros(len(self.docs))
        for i, c in enumerate(self.docs):
            for t in q & c.keys():
                f = c[t]
                notas[i] += self.idf[t] * f * (self.K1 + 1) / (f + self.K1 * (1 - self.B + self.B * self.tam[i] / self.media))
        ordem = [i for i in np.argsort(-notas, kind="stable") if notas[i] > 0]
        return [self.unidades[i]["id"] for i in ordem[:n]]

    def densa(self, pergunta: str, n: int) -> list[str]:
        q = self.embedder([pergunta])[0]
        sims = self.e @ q
        return [self.unidades[i]["id"] for i in np.argsort(-sims, kind="stable")[:n]]

    def buscar(self, pergunta: str, k: int = 5, n: int = 20) -> dict:
        """As três listas (para medir cada busca no laboratório) e o contexto: até k achadas da fusão +
        vizinhas, dentro do orçamento de caracteres."""
        l_bm25, l_densa = self.bm25(pergunta, n), self.densa(pergunta, n)
        hibrida = rrf([l_bm25, l_densa])[:n]
        return {"bm25": l_bm25, "densa": l_densa, "hibrida": hibrida, "contexto": self.expandir(hibrida[:k])}

    def expandir(self, ids: list[str], orcamento: int = ORCAMENTO_CONTEXTO) -> list[str]:
        """Como a Cerebras faz na wiki: a unidade vizinha da mesma seção entra junto (a regra costuma
        continuar no parágrafo ou na parte seguinte). Tudo dentro do orçamento de caracteres: primeiro as
        achadas, na ordem da busca (a 1ª entra sempre); depois, se sobrar espaço, as vizinhas, cada uma
        logo depois da sua achada."""
        def tam(i: str) -> int:
            return len(texto_para_embedding(self.unidades[self.pos[i]]))
        achadas, total = [], 0
        for i in ids:
            if achadas and total + tam(i) > orcamento:
                break
            achadas.append(i)
            total += tam(i)
        out = []
        for i in achadas:
            out.append(i)
            u = self.unidades[self.pos[i]]
            for viz in (self.pos[i] - 1, self.pos[i] + 1):
                if 0 <= viz < len(self.unidades):
                    v = self.unidades[viz]
                    if (v["fonte"] == u["fonte"] and v["secao"] == u["secao"] and v["id"] not in out
                            and v["id"] not in achadas and total + tam(v["id"]) <= orcamento):
                        out.append(v["id"])
                        total += tam(v["id"])
        return out


def rrf(listas: list[list[str]], k: int = 60) -> list[str]:
    """Reciprocal Rank Fusion: nota(d) = Σ 1/(k + posição de d em cada lista), posição a partir de 1."""
    nota = defaultdict(float)
    for lista in listas:
        for pos, i in enumerate(lista, 1):
            nota[i] += 1.0 / (k + pos)
    return sorted(nota, key=lambda i: (-nota[i], i))


# ----------------------------------------------------------------------------------------
# SERVING, 2/2: resposta com citação. 1 resposta gulosa (T = 0) + M amostras (T = 0,7), todas gravadas
# na bronze: a resposta do LLM é uma fonte de dados não confiável, como no grafo.
# ----------------------------------------------------------------------------------------

PROMPT = """Você é a base de conhecimento de uma corretora de valores. Responda à PERGUNTA usando SOMENTE os TRECHOS numerados que vêm depois dela.
Responda em JSON com três campos:
- status: "RESPONDE" se algum trecho contém a resposta; "NAO_CONSTA" se nenhum trecho contém.
- resposta: só o valor pedido, o mais curto possível: um percentual ("17,5%"), um valor ("R$ 20.000,00"), um prazo ("2 dias úteis"), um horário ("9h30"), "sim" ou "não". Vazio se NAO_CONSTA.
- citacao: o rótulo do trecho que contém a resposta, como "T2". Vazio se NAO_CONSTA.
Não use conhecimento de fora dos trechos. Se os trechos não dizem o que a pergunta pede, responda NAO_CONSTA."""

PROMPT_SEM_BASE = """Responda à PERGUNTA sobre investimentos no Brasil com o que você sabe.
Responda em JSON com três campos:
- status: "RESPONDE" se você sabe a resposta; "NAO_CONSTA" se não sabe.
- resposta: só o valor pedido, o mais curto possível: um percentual ("17,5%"), um valor ("R$ 20.000,00"), um prazo ("2 dias úteis"), um horário ("9h30"), "sim" ou "não". Vazio se NAO_CONSTA.
- citacao: deixe vazio."""

ESQUEMA = {"type": "object", "required": ["status", "resposta", "citacao"], "properties": {
    "status": {"type": "string", "enum": ["RESPONDE", "NAO_CONSTA"]},
    "resposta": {"type": "string", "maxLength": 60},
    "citacao": {"type": "string", "maxLength": 8}}}
PROMPT_SHA = sha12(PROMPT + PROMPT_SEM_BASE + json.dumps(ESQUEMA, sort_keys=True))
METRICAS_OLLAMA = ("prompt_eval_count", "eval_count", "load_duration", "prompt_eval_duration", "eval_duration",
                   "total_duration")


def mensagem(pergunta: str, unidades: list[dict]) -> str:
    """O texto que o modelo lê: a pergunta e os trechos rotulados T1, T2... (rótulo curto: um modelo de 3B
    copia "T2" sem errar; copiar um identificador longo seria outra fonte de erro)."""
    if not unidades:
        return f"PERGUNTA: {pergunta}"
    trechos = "\n\n".join(f"[T{k}] {texto_para_embedding(u)}" for k, u in enumerate(unidades, 1))
    return f"PERGUNTA: {pergunta}\n\nTRECHOS:\n{trechos}"


def montar_chamada(modelo: str, url: str = OLLAMA, num_ctx: int = 4096, num_predict: int = 128, so_cpu: bool = True):
    """Devolve chamar(sistema, usuario, temperatura, semente) -> resposta crua do Ollama (dict)."""
    def chamar(sistema: str, usuario: str, temperatura: float, semente: int) -> dict:
        corpo = {"model": modelo, "stream": False, "format": ESQUEMA,
                 "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
                 "options": {"temperature": temperatura, "seed": semente, "num_ctx": num_ctx, "num_predict": num_predict,
                             **(SO_CPU if so_cpu else {})}}
        req = urllib.request.Request(f"{url}/api/chat", data=json.dumps(corpo).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=1800) as r:
            return json.loads(r.read())
    return chamar


def processador_de(carregados: list[dict], modelo: str) -> str:
    """Onde o modelo está, a partir da lista de /api/ps: "cpu", "gpu 100%" ou a parte na GPU ("gpu 59%")."""
    for m in carregados:
        if nome_completo(modelo) in (m.get("name"), m.get("model")):
            vram = m.get("size_vram") or 0
            return "cpu" if not vram else f"gpu {vram / m['size']:.0%}"
    return "desconhecido"


def processador(modelo: str, url: str = OLLAMA) -> str:
    """O mesmo que a coluna PROCESSOR do `ollama ps`."""
    try:
        with urllib.request.urlopen(f"{url}/api/ps", timeout=30) as r:
            return processador_de(json.loads(r.read()).get("models", []), modelo)
    except OSError:
        return "desconhecido"


def registrar_processador(chamar, onde, exigir_cpu: bool = True):
    """Envolve `chamar`: cada resposta leva o processador em que rodou (`onde()` o consulta). O protocolo do
    experimento é só CPU (doc 12, nota 1): trocar de processador muda a aritmética e, com ela, respostas.
    Com `exigir_cpu`, a primeira chamada fora da CPU para tudo ANTES de ser gravada."""
    def chamar_registrando(*args):
        r = chamar(*args)
        r["processador"] = onde()
        if exigir_cpu and r["processador"] != "cpu":
            raise SystemExit(f"o modelo rodou em '{r['processador']}', e o protocolo é só CPU: nada foi gravado. "
                             "Rode `ollama stop qwen2.5:3b` e de novo este comando; se repetir, siga o passo 0 do README.")
        return r
    return chamar_registrando


def descarregar(modelo: str, url: str = OLLAMA) -> None:
    """Tira o modelo da memória, como o `ollama stop`: a chamada seguinte recomeça com o cache vazio."""
    req = urllib.request.Request(f"{url}/api/generate", data=json.dumps({"model": modelo, "keep_alive": 0}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        r.read()


def _json_ou_none(texto: str):
    try:
        return json.loads(texto)
    except (json.JSONDecodeError, TypeError):
        return None


def reproduzir(d: Path, indice: "Indice", chamar, auditoria: dict, n: int = 3, descarregar=None) -> list[dict]:
    """Auditoria de reprodutibilidade (doc 12, nota 1): refaz, NA ORDEM DO REGISTRO, todas as chamadas (gulosa,
    amostras e sem base) das n primeiras perguntas respondidas, com a mesma mensagem, temperatura e semente, e
    compara o texto devolvido com o gravado. A ordem importa: o Ollama reaproveita o começo da mensagem anterior
    (cache), e ler a mensagem em outra divisão muda a ordem das somas em ponto flutuante. `descarregar()` tira o
    modelo da memória antes, para começar como o piloto começou. Não grava nada: o registro não muda."""
    perguntas = {q["id"]: q for q in ler_jsonl(d / "laboratorio" / "perguntas.jsonl")}
    regs = [r for r in ler_jsonl(d / "bronze" / "respostas.jsonl") if r["pergunta_id"] in perguntas
            and r.get("prompt_sha") == PROMPT_SHA and r.get("digest") == auditoria["digest"]]
    escolhidas = set(list(dict.fromkeys(r["pergunta_id"] for r in regs))[:n])
    ultima = {}                                   # (pergunta, execução, amostra) -> (posição no registro, registro)
    for pos, r in enumerate(regs):
        if r["pergunta_id"] in escolhidas:
            ultima[(r["pergunta_id"], r["execucao"], r["amostra"])] = (pos, r)
    if descarregar and ultima:
        descarregar()
    saida = []
    for _, r in sorted(ultima.values(), key=lambda x: x[0]):
        item = {k: r[k] for k in ("pergunta_id", "execucao", "amostra")} | {"gravada_em": r.get("em"), "antes": r["conteudo"]}
        if any(i not in indice.pos for i in r["contexto"]):
            saida.append({**item, "resultado": "contexto fora do índice atual"})
            continue
        contexto = [indice.unidades[indice.pos[i]] for i in r["contexto"]]
        usuario = mensagem(perguntas[r["pergunta_id"]]["pergunta"], contexto)
        if sha12(usuario) != r["mensagem_sha"]:
            saida.append({**item, "resultado": "mensagem diferente da gravada"})
            continue
        sistema = PROMPT if r["execucao"] == "rag" else PROMPT_SEM_BASE
        novo = chamar(sistema, usuario, r["temperatura"], r["semente"])
        agora = novo.get("message", {}).get("content", "")
        j_antes, j_agora = _json_ou_none(r["conteudo"]), _json_ou_none(agora)
        resultado = ("idêntica" if agora == r["conteudo"] else
                     "só espaços" if j_agora is not None and j_agora == j_antes else "diferente")
        saida.append({**item, "processador": novo.get("processador"), "agora": agora, "resultado": resultado})
    return saida


def reparar_cauda(caminho: Path) -> None:
    """Queda no meio da escrita deixa a última linha cortada: descarta-a para ser refeita."""
    if caminho.exists():
        dados = caminho.read_bytes()
        if dados and not dados.endswith(b"\n"):
            caminho.write_bytes(dados[: dados.rfind(b"\n") + 1])


def responder(perguntas: list[dict], indice: Indice, chamar, m: int, d: Path, auditoria: dict,
              temperatura: float = 0.7, semente: int = 2026, sem_base: bool = True) -> int:
    """Para cada pergunta: a busca (gravada em bronze/buscas.jsonl, para medir a recuperação) e, sobre o
    contexto achado, 1 resposta gulosa + M amostras (bronze/respostas.jsonl). Com `sem_base`, também a
    resposta gulosa sem contexto (configuração B0). Retomável: o que já foi feito com o mesmo protocolo,
    modelo e texto lido não é refeito."""
    b = pasta(d, "bronze")
    saida, buscas = b / "respostas.jsonl", b / "buscas.jsonl"
    reparar_cauda(saida)
    reparar_cauda(buscas)
    feitos = {(r["pergunta_id"], r["execucao"], r["amostra"], r["mensagem_sha"]) for r in ler_jsonl(saida)
              if r.get("prompt_sha") == PROMPT_SHA and r.get("modelo") == auditoria["modelo"]}
    ja_buscadas = {(r["pergunta_id"], r["indice_sha"]) for r in ler_jsonl(buscas)}
    chamadas = 0
    with open(saida, "a", encoding="utf-8") as f, open(buscas, "a", encoding="utf-8") as fb:
        for q in perguntas:
            achado = indice.buscar(q["pergunta"])
            if (q["id"], auditoria["indice_sha"]) not in ja_buscadas:
                fb.write(json.dumps({"pergunta_id": q["id"], "indice_sha": auditoria["indice_sha"],
                                     **{k: achado[k] for k in ("bm25", "densa", "hibrida")}}, ensure_ascii=False) + "\n")
            contexto = [indice.unidades[indice.pos[i]] for i in achado["contexto"]]
            planos = [("rag", PROMPT, mensagem(q["pergunta"], contexto), [u["id"] for u in contexto], a)
                      for a in range(-1, m)]
            if sem_base:
                planos.append(("sem_base", PROMPT_SEM_BASE, mensagem(q["pergunta"], []), [], -1))
            for execucao, sistema, usuario, ids, amostra in planos:
                if (q["id"], execucao, amostra, sha12(usuario)) in feitos:
                    continue
                t = 0.0 if amostra < 0 else temperatura
                t0 = time.perf_counter()
                r = chamar(sistema, usuario, t, semente + amostra + 1)
                chamadas += 1
                f.write(json.dumps({
                    "pergunta_id": q["id"], "execucao": execucao, "amostra": amostra, "temperatura": t,
                    "semente": semente + amostra + 1, "contexto": ids, "mensagem_sha": sha12(usuario),
                    "conteudo": r.get("message", {}).get("content", ""), "done_reason": r.get("done_reason"),
                    "segundos": round(time.perf_counter() - t0, 2), "prompt_sha": PROMPT_SHA,
                    "processador": r.get("processador"), **{k: r.get(k) for k in METRICAS_OLLAMA},
                    "em": datetime.now(timezone.utc).isoformat(timespec="seconds"), **auditoria,
                }, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
    return chamadas


# ----------------------------------------------------------------------------------------
# CONTROLE DA RESPOSTA. Valores normalizados (C1 agrupa por eles) e as regras V1–V3 (C2).
# ----------------------------------------------------------------------------------------

_MULT = {"mil": 1e3, "milhao": 1e6, "milhoes": 1e6, "bilhao": 1e9, "bilhoes": 1e9}
_EXTENSO = {"zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6,
            "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "quatorze": 14,
            "catorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19,
            "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70,
            "oitenta": 80, "noventa": 90, "cem": 100, "cento": 100, "duzentos": 200, "trezentos": 300,
            "quatrocentos": 400, "quinhentos": 500, "seiscentos": 600, "setecentos": 700, "oitocentos": 800,
            "novecentos": 900}
_PALAVRA = "|".join(sorted(_EXTENSO, key=len, reverse=True))
# uma sequência de números por extenso ligados por "e"; não começa em "um"/"uma" (artigo: "um título") nem
# no "cento" de "por cento"
RE_EXTENSO = re.compile(rf"(?<!por )\b(?!uma?\b)(?:{_PALAVRA})(?:\s+e\s+(?:{_PALAVRA}))*\b")


def por_extenso(t: str) -> str:
    """Número escrito por extenso -> algarismos, em texto já normalizado: "tres dias uteis" -> "3 dias uteis",
    "setecentos e vinte dias" -> "720 dias". O "e" só junta quando forma um número (centena + dezena,
    dezena + unidade): "entre seis e doze meses" vira "entre 6 e 12 meses", não "18 meses"."""
    def trocar(m: re.Match) -> str:
        grupos = []                                        # [soma, último termo] de cada número formado
        for v in (_EXTENSO[p] for p in re.split(r"\s+e\s+", m.group(0))):
            ultimo = grupos[-1][1] if grupos else None
            if ultimo is not None and (ultimo >= 100 > v or (ultimo >= 20 and ultimo % 10 == 0 and v < 10)):
                grupos[-1] = [grupos[-1][0] + v, v]
            else:
                grupos.append([v, v])
        return " e ".join(str(soma) for soma, _ in grupos)
    return RE_EXTENSO.sub(trocar, t)


def _num(s: str) -> float:
    """'20.000,00' -> 20000.0; '17,5' -> 17.5; '0.2' -> 0.2 (ponto só é milhar se vier em grupos de 3)."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", s):
        s = s.replace(".", "")
    return float(s.replace(",", "."))


def _g(x: float) -> str:
    return f"{x:.12g}"                                       # 1000000.0 -> "1000000"; 17.5 -> "17.5"


def _unidade(u: str) -> str:
    """'dias uteis' -> 'du' (dia útil e dia corrido são coisas diferentes em liquidação), 'meses' -> 'm'..."""
    return "du" if "util" in u or "uteis" in u else "d" if u.startswith("dia") else u[0]


def valores(texto: str, tipo: str) -> list[str]:
    """Todos os valores de um tipo num texto, na forma canônica (ex.: 'pct:17.5', 'brl:20000').
    Serve para a resposta (o primeiro valor) e para a ancoragem (o valor está no trecho citado?)."""
    t = por_extenso(normalizar(texto))
    if tipo == "percentual":
        return [f"pct:{_g(_num(m))}" for m in re.findall(r"(\d+(?:[.,]\d+)?)\s*(?:%|por cento)", t)]
    if tipo == "valor":
        out = []
        for m in re.finditer(r"(r\$\s*)?(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)\s*(mil|milhao|milhoes|bilhao|bilhoes)?\b"
                             r"(\s*(?:de\s+)?reais)?", t):
            if m.group(1) or m.group(3) or m.group(4):
                out.append(f"brl:{_g(_num(m.group(2)) * _MULT.get(m.group(3), 1))}")
        return out
    if tipo == "prazo":
        out = [f"prazo:{n}:du" for n in re.findall(r"\bd\s*\+\s*(\d+)\b", t)]
        out += [f"prazo:{n}:{_unidade(u)}" for n, u in          # "2 dias", "2 (dois) dias", "2o dia util"
                re.findall(r"(\d+)(?:\s*o\b)?\s*(?:\([^)]*\)\s*)?(dias? uteis|dias? util|dias? corridos?|dias?|meses|mes|anos?|horas?)\b", t)]
        return out
    if tipo == "horario":
        return [f"hora:{int(h):02d}:{int(mm or 0):02d}" for h, mm in re.findall(r"\b(\d{1,2})\s*(?:h|:)\s*(\d{2})?\b", t)]
    if tipo == "numero":
        return [f"num:{_g(_num(m))}" for m in re.findall(r"\d+(?:[.,]\d+)?", t)]
    if tipo == "booleano":
        m = re.match(r"\s*(sim|nao)\b", t)
        return [f"bool:{m.group(1)}"] if m else []
    raise ValueError(f"tipo desconhecido: {tipo}")


TIPOS_RESPOSTA = ("percentual", "valor", "prazo", "horario", "booleano", "numero")


def inferir_tipo(resposta: str) -> str | None:
    """Sem gabarito (uso interativo): o primeiro tipo cujo valor a resposta inteira expressa."""
    for tipo in TIPOS_RESPOSTA:
        if valores(resposta, tipo):
            return tipo
    return None


def ler_saida(registro: dict) -> dict | None:
    """JSON da resposta, ou None se cortado/inválido (falha técnica, contada à parte)."""
    if registro.get("done_reason") == "length":
        return None
    try:
        r = json.loads(registro["conteudo"])
        assert r["status"] in ("RESPONDE", "NAO_CONSTA") and isinstance(r["resposta"], str)
        assert isinstance(r.get("citacao", ""), str)
        return r
    except (json.JSONDecodeError, KeyError, AssertionError, TypeError):
        return None


def canonico(saida: dict | None, tipo: str) -> str:
    """A classe da resposta para a consistência: o valor normalizado, 'abstencao' ou '?' (fora do formato)."""
    if saida is None:
        return "?falha"
    if saida["status"] == "NAO_CONSTA":
        return "abstencao"
    v = valores(saida["resposta"], tipo)
    return v[0] if v else "?" + normalizar(saida["resposta"])[:40]


def consistencia(gulosa: str, amostras: list[str]) -> float:
    """s: fração das M amostras que dão a mesma resposta que a gulosa (0 se não houver amostra válida)."""
    return sum(a == gulosa for a in amostras) / len(amostras) if amostras else 0.0


def entropia_semantica(amostras: list[str]) -> float:
    """H = -Σ p(c) ln p(c) sobre as classes de significado (aqui, o valor normalizado)."""
    n = len(amostras)
    return float(-sum((k / n) * math.log(k / n) for k in Counter(amostras).values())) if n else 0.0


def validar(saida: dict | None, tipo: str, contexto: list[dict]) -> str | None:
    """C2. Primeira regra violada, ou None. Só se aplica a respostas (NAO_CONSTA já é abstenção)."""
    if saida is None or saida["status"] != "RESPONDE":
        return None
    v = valores(saida["resposta"], tipo)
    if not v:
        return "formato"                                       # V1: não é um valor do tipo pedido
    rotulo = re.fullmatch(r"\s*\[?T(\d+)\]?\s*", saida.get("citacao", ""), re.IGNORECASE)
    if not rotulo or not 1 <= int(rotulo.group(1)) <= len(contexto):
        return "citacao_inexistente"                           # V2: integridade (o trecho citado existe?)
    citado = contexto[int(rotulo.group(1)) - 1]
    if tipo != "booleano" and v[0] not in valores(conteudo(citado), tipo):
        return "sem_ancoragem"                                 # V3: o valor não está no trecho citado
    return None


def decidir(gulosa: dict | None, amostras: list[dict | None], tipo: str, contexto: list[dict], tau: float) -> dict:
    """Aplica os dois controles à resposta gulosa e devolve o que cada configuração faria com ela."""
    c_g = canonico(gulosa, tipo)
    c_a = [canonico(a, tipo) for a in amostras]
    s = consistencia(c_g, c_a)
    motivo = validar(gulosa, tipo, contexto)
    responde = gulosa is not None and gulosa["status"] == "RESPONDE"
    return {"valor": c_g, "responde": responde, "motivo": motivo, "s": s, "entropia": entropia_semantica(c_a),
            "entrega": {"G0": responde, "G1": responde and motivo is None, "A1": responde and s >= tau - 1e-9,
                        "A3": responde and motivo is None and s >= tau - 1e-9}}


# ----------------------------------------------------------------------------------------
# Linha de comando
# ----------------------------------------------------------------------------------------

def auditoria_atual(d: Path, modelo: str, embed: str, url: str) -> dict:
    indice = json.loads((d / "gold" / "indice.json").read_text(encoding="utf-8"))
    return {"modelo": modelo, "digest": digest_modelo(modelo, url), "indice_sha": indice["ids_sha"] + "-" + indice["digest_embed"][:12]}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--dados", type=Path, default=DADOS)
    p.add_argument("--url", default=OLLAMA)
    p.add_argument("--embed", default="bge-m3", help="modelo de embeddings no Ollama")
    p.add_argument("--modelo", default="qwen2.5:3b")
    sub = p.add_subparsers(dest="etapa", required=True)
    b = sub.add_parser("bronze", help="ingere um arquivo da landing: manifesto + texto bruto")
    b.add_argument("arquivo", type=Path)
    b.add_argument("--fonte", required=True, help="id curto, ex.: RFB-IRPF")
    b.add_argument("--tipo", required=True, choices=TIPOS)
    b.add_argument("--nome", required=True, help='ex.: "Perguntas e Respostas IRPF 2026"')
    b.add_argument("--url", dest="url_fonte", required=True)
    b.add_argument("--vigencia", required=True, help="data em que você conferiu a fonte (AAAA-MM-DD)")
    b.add_argument("--filtro", default="", help='expressão regular sobre "local seção" da unidade: só as que '
                   'casam entram na silver (ex.: "^q7(0[4-9]|[1-3][0-9]|4[0-5]) " = perguntas 704 a 745)')
    b.add_argument("--margem", type=float, default=0, help="PDF com notas na margem esquerda: palavras que "
                   "começam antes desta coordenada x (em pontos) são notas, não corpo (o FGC usa 120)")
    sub.add_parser("silver", help="bronze -> unidades de conhecimento")
    sub.add_parser("gold", help="silver -> controle de qualidade, quarentena e embeddings")
    pg = sub.add_parser("perguntar", help="uma pergunta, com a resposta, a citação e os controles")
    pg.add_argument("pergunta")
    pg.add_argument("--tau", type=float, help="limiar de consistência (padrão: laboratorio/tau.json, ou 0,6)")
    rs = sub.add_parser("responder", help="roda as perguntas do laboratório e grava tudo na bronze")
    rs.add_argument("--m", type=int, default=5)
    rs.add_argument("--limite", type=int, help="só as N primeiras perguntas (piloto)")
    rs.add_argument("--sem-base", action=argparse.BooleanOptionalAction, default=True)
    rp = sub.add_parser("reproduzir", help="refaz, na ordem do registro, as chamadas das primeiras perguntas")
    rp.add_argument("--n", type=int, default=3, help="quantas perguntas (todas as chamadas de cada, ~2,5 min por pergunta)")
    for sp in (pg, rs, rp):
        sp.add_argument("--permitir-gpu", action="store_true",
                        help="deixa o Ollama usar a GPU; só para medir à parte: o experimento é só CPU (doc 12, nota 1)")
    a = p.parse_args()
    d = a.dados

    if a.etapa == "bronze":
        entrada = ingerir(a.arquivo, a.fonte, a.tipo, a.nome, a.url_fonte, a.vigencia, d, a.filtro, a.margem)
        print(json.dumps(entrada, ensure_ascii=False, indent=1) if entrada else
              "a última ingestão desta fonte já é exatamente esta: nada a fazer")
    elif a.etapa == "silver":
        unidades, resumo = construir_silver(d)
        print(f"{len(unidades)} unidades: {json.dumps(resumo, ensure_ascii=False)}")
    elif a.etapa == "gold":
        auditoria = {"modelo_embed": a.embed, "digest_embed": digest_modelo(a.embed, a.url)}
        print(json.dumps(publicar_gold(d, montar_embedder(a.embed, a.url), auditoria), ensure_ascii=False))
    elif a.etapa in ("perguntar", "responder", "reproduzir"):
        so_cpu = not a.permitir_gpu
        indice = Indice.carregar(d, montar_embedder(a.embed, a.url, so_cpu=so_cpu))
        auditoria = auditoria_atual(d, a.modelo, a.embed, a.url)
        chamar = registrar_processador(montar_chamada(a.modelo, a.url, so_cpu=so_cpu),
                                       lambda: processador(a.modelo, a.url),
                                       exigir_cpu=so_cpu and a.etapa != "perguntar")
        if a.etapa == "reproduzir":
            res = reproduzir(d, indice, chamar, auditoria, a.n, descarregar=lambda: descarregar(a.modelo, a.url))
            for x in res:
                rotulo = ("sem base" if x["execucao"] == "sem_base" else
                          "gulosa" if x["amostra"] < 0 else f"amostra {x['amostra'] + 1}")
                print(f"{x['pergunta_id']}  {rotulo:<9}  {x.get('processador') or '-':<8}  {x['resultado']}")
                if x["resultado"] == "diferente":
                    antes, agora = (_json_ou_none(x[k]) or {} for k in ("antes", "agora"))
                    print(f"      gravada: {antes.get('status')} {antes.get('resposta')!r} {antes.get('citacao')}"
                          f"\n      agora:   {agora.get('status')} {agora.get('resposta')!r} {agora.get('citacao')}")
            conta = Counter(x["resultado"] for x in res)
            datas = sorted({(x["gravada_em"] or "")[:10] for x in res} - {""})
            print(f"{conta['idêntica']}/{len(res)} idênticas; {conta['só espaços']} só com espaços diferentes no JSON; "
                  f"{conta['diferente']} com conteúdo diferente (gravadas em {', '.join(datas)})" if res else
                  "nenhuma resposta gravada com este protocolo e este modelo: rode o piloto antes")
            return
        if a.etapa == "responder":
            perguntas = ler_jsonl(d / "laboratorio" / "perguntas.jsonl")[: a.limite]
            # começa do modelo recém-carregado, como o piloto: com o mesmo histórico de chamadas, o motor dá
            # as mesmas respostas (21/21 no `reproduzir` de 15/10), e a rodada pode ser refeita chamada a chamada
            try:
                descarregar(a.modelo, a.url)
            except OSError as erro:
                raise SystemExit(f"o Ollama não respondeu em {a.url} ({erro}): abra o aplicativo e tente de novo")
            n = responder(perguntas, indice, chamar, a.m, d, auditoria, sem_base=a.sem_base)
            print(f"{n} chamadas novas em {d / 'bronze' / 'respostas.jsonl'}")
            return
        tau_json = d / "laboratorio" / "tau.json"
        tau = a.tau if a.tau is not None else json.loads(tau_json.read_text())["tau"] if tau_json.exists() else 0.6
        q = {"id": "consulta-" + sha12(a.pergunta), "pergunta": a.pergunta}
        responder([q], indice, chamar, 5, d, auditoria, sem_base=False)
        regs = [r for r in ler_jsonl(d / "bronze" / "respostas.jsonl")
                if r["pergunta_id"] == q["id"] and r["execucao"] == "rag" and r["prompt_sha"] == PROMPT_SHA]
        ultimo = regs[-1]["mensagem_sha"]
        regs = [r for r in regs if r["mensagem_sha"] == ultimo]
        gulosa = ler_saida(next(r for r in regs if r["amostra"] == -1))
        contexto = [indice.unidades[indice.pos[i]] for i in regs[0]["contexto"]]
        tipo = inferir_tipo(gulosa["resposta"]) if gulosa and gulosa["status"] == "RESPONDE" else None
        dec = decidir(gulosa, [ler_saida(r) for r in regs if r["amostra"] >= 0], tipo or "numero", contexto, tau)
        if gulosa and dec["entrega"]["A3"] and tipo:
            citado = contexto[int(re.search(r"\d+", gulosa["citacao"]).group()) - 1]
            print(f"{gulosa['resposta']}\nFonte: {citado['nome_fonte']}, {citado['titulo']} [{citado['id']}]"
                  f"\n(consistência {dec['s']:.0%} das amostras · τ = {tau})")
        else:
            por_que = ("o modelo não achou nos trechos" if not dec["responde"] else
                       f"barrada: {dec['motivo']}" if dec["motivo"] else f"consistência {dec['s']:.0%} < τ = {tau}")
            print(f"Não encontrei na base uma resposta confiável ({por_que}).")


if __name__ == "__main__":
    main()
