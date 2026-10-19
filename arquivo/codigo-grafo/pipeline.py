"""Artefato do TCC: pipeline que constrói o grafo de remissões entre normativos com um LLM
e aplica controle de qualidade (CQ) em duas camadas antes de publicar cada aresta.

Camadas (dados/<camada>/), na ordem em que o dado anda:
  landing  PDFs exatamente como baixados da CVM (nunca editados)
  bronze   imutável, só acrescenta: manifesto.jsonl (URL, captura, vigência, SHA-256), paginas.jsonl
           (texto bruto por página) e extracoes.jsonl (respostas brutas do LLM, com modelo, digest,
           prompt, semente). O LLM é tratado como uma segunda fonte de dados, e não confiável.
  silver   dispositivos.jsonl (um registro por artigo, limpo) e candidatas.jsonl (remissões
           normalizadas, com frequência entre amostras e o resultado da validação V1–V4)
  gold     arestas.jsonl (publicadas: V1–V4 ok e s(k) >= τ) e quarentena.jsonl (o resto, com o motivo)
  serving  CSVs + carregar.cypher para o Neo4j (carga idempotente com MERGE)
O laboratório de avaliação (gabarito, regras, métricas) fica à parte, em dados/laboratorio/.

CQ das arestas extraídas pelo LLM:
  1. consistência: a mesma remissão precisa aparecer em pelo menos τ·M das M amostras;
  2. validação estrutural: formato, autorremissão, ancoragem no texto e integridade
     referencial (o artigo citado existe na silver?) — a "chave estrangeira" do grafo.

Só biblioteca padrão, exceto `pdfplumber` (leitura do PDF). Uso: python pipeline.py --help
"""
import argparse
import csv
import hashlib
import json
import os
import re
import time
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

DADOS = Path("dados")


def pasta(d: Path, camada: str) -> Path:
    p = d / camada
    p.mkdir(parents=True, exist_ok=True)
    return p


def gravar_jsonl(caminho: Path, linhas: list[dict]) -> None:
    with open(caminho, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in linhas)

# ----------------------------------------------------------------------------------------
# Normalização: TODA comparação de texto passa por aqui. Sem isso, "nº", "n°" e "no" seriam
# três coisas diferentes, e acento/maiúscula viraria falso erro de extração.
# ----------------------------------------------------------------------------------------


def normalizar(s: str) -> str:
    s = s.replace("º", "o").replace("°", "o").replace("ª", "a")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


# Menção a norma: "resolucao cvm no 35", "lei no 9.613", "circular no 3.978", "decreto-lei no 2.848".
RE_NORMA = re.compile(
    r"\b(lei complementar|lei|decreto-lei|decreto|resolucao conjunta|resolucao|res\.?|instrucao|deliberacao|circular)"
    r"(?:\s+(cvm|cmn|bcb))?\s*(?:n[o.]*|numero)?\s*(\d{1,3}(?:\.\d{3})+|\d+)\b")
PREFIXO = {("resolucao", "cvm"): "RCVM", ("instrucao", "cvm"): "ICVM", ("deliberacao", "cvm"): "DCVM",
           ("resolucao", "cmn"): "RCMN", ("resolucao", "bcb"): "RBCB", ("circular", "bcb"): "CBCB",
           ("circular", None): "CBCB", ("resolucao conjunta", None): "RCONJ", ("lei", None): "LEI",
           ("lei complementar", None): "LC", ("decreto", None): "DEC", ("decreto-lei", None): "DL"}
RE_ID_NORMA = re.compile(r"^[A-Z]+\d+$")          # forma canônica: RCVM50, LEI9613


def id_norma(m: re.Match) -> str | None:
    """Match de RE_NORMA -> id canônico ('RCVM50'). Tipo/órgão desconhecido -> None."""
    tipo = "resolucao" if m.group(1).startswith("res") and m.group(1) != "resolucao conjunta" else m.group(1)
    prefixo = PREFIXO.get((tipo, m.group(2)))
    return f"{prefixo}{int(m.group(3).replace('.', ''))}" if prefixo else None


def norma_de(texto: str, norma_atual: str) -> str | None:
    """Converte o campo 'norma' devolvido pelo LLM (ou anotado à mão) no id canônico."""
    if RE_ID_NORMA.match(texto.strip()):
        return texto.strip()
    t = normalizar(texto)
    if t in ("", "esta", "esta resolucao", "esta norma", "esta instrucao", "esta lei"):
        return norma_atual
    m = RE_NORMA.search(t)
    return id_norma(m) if m else None


RE_NUM_ART = re.compile(r"(\d+)\s*o?(?:-([a-z])\b)?")


def artigo_de(texto: str) -> str | None:
    """'5º-A', 'art. 5', '10' -> '5-A', '5', '10'; '' -> '' (remissão à norma inteira)."""
    t = normalizar(texto)
    if t == "":
        return ""
    m = re.search(r"\bart\w*\.?\s*(\d+)\s*o?(?:-([a-z])\b)?", t) or RE_NUM_ART.search(t)
    return (m.group(1).lstrip("0") or "0") + (f"-{m.group(2).upper()}" if m.group(2) else "") if m else None


# ----------------------------------------------------------------------------------------
# LANDING e BRONZE: o arquivo chega intacto; a bronze registra QUAL versão foi usada.
# ----------------------------------------------------------------------------------------


def baixar(url: str, d: Path = DADOS) -> Path:
    """Fonte -> landing: grava o arquivo exatamente como recebido (sem nenhuma transformação)."""
    destino = pasta(d, "landing") / url.rstrip("/").split("/")[-1]
    if destino.exists():
        raise SystemExit(f"{destino} já existe na landing: renomeie o antigo se quiser baixar de novo")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (pesquisa academica)"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            conteudo = r.read()
    except OSError as erro:                       # HTTPError e URLError herdam de OSError
        raise SystemExit(f"o download falhou ({erro}): baixe pelo navegador e salve o arquivo em {destino.parent}")
    if destino.suffix.lower() == ".pdf" and not conteudo.startswith(b"%PDF"):   # página de erro disfarçada
        raise SystemExit(f"a URL não devolveu um PDF (começa com {conteudo[:40]!r}): "
                         f"baixe pelo navegador e salve o arquivo em {destino.parent}")
    destino.write_bytes(conteudo)
    return destino


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):      # 1 MiB por vez: não carrega tudo
            h.update(bloco)
    return h.hexdigest()


def ingerir(arquivo: Path, norma: str, nome: str, url: str, vigencia: str, d: Path = DADOS) -> dict | None:
    """Landing -> bronze: registra o arquivo e guarda o texto bruto de cada página, sem limpeza.
    Idempotente: o mesmo arquivo lido do mesmo jeito (SHA-256 + extrator) não entra duas vezes; devolve None.
    Se o jeito de ler mudar (EXTRATOR), o arquivo entra de novo como nova versão, e a silver passa a usá-la.
    O manifesto é gravado por último: ele é o "commit" da ingestão."""
    assert RE_ID_NORMA.match(norma), "use o id canônico, ex.: RCVM50"
    b = pasta(d, "bronze")
    sha = sha256_arquivo(arquivo)
    extrator = "texto" if arquivo.suffix.lower() == ".txt" else EXTRATOR
    if any(x["sha256"] == sha and x.get("extrator", "pypdf") == extrator for x in ler_jsonl(b / "manifesto.jsonl")):
        return None
    paginas = ler_paginas(arquivo)
    with open(b / "paginas.jsonl", "a", encoding="utf-8") as f:
        f.writelines(json.dumps({"sha256": sha, "extrator": extrator, "norma": norma, "pagina": i + 1, "texto": t},
                                ensure_ascii=False) + "\n" for i, t in enumerate(paginas))
    entrada = {"norma": norma, "nome": nome, "url": url, "arquivo": arquivo.name, "paginas": len(paginas),
               "capturado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "sha256": sha, "extrator": extrator, "vigencia_conferida_em": vigencia}
    with open(b / "manifesto.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
    return entrada


def ler_jsonl(caminho: Path) -> list[dict]:
    if not Path(caminho).exists():
        return []
    with open(caminho, encoding="utf-8") as f:
        return [json.loads(linha) for linha in f if linha.strip()]


# ----------------------------------------------------------------------------------------
# SILVER: texto limpo, um registro por artigo, com conferência de qualidade.
# ----------------------------------------------------------------------------------------

# Notas editoriais do texto consolidado não são remissões normativas: saem do texto do artigo e
# viram o metadado `alterado_por`. Aparecem de dois jeitos: entre parênteses, "(Redação dada pela
# Resolução ...)", ou, nos consolidados da CVM, em linha própria com marcador:
# "• Inciso I com redação dada pela Resolução CVM nº 245, de 1º de julho de 2026."
_ALTERACAO = r"(?:reda[çc][ãa]o dada|inclu[íi]d[oa]|revogad[oa]|acrescid[oa]|renumerad[oa])"
RE_NOTA_EDITORIAL = re.compile(
    rf"\((?:{_ALTERACAO}|vide|vig[êe]ncia)[^)]*\)|^[ \t]*•[^\n]*{_ALTERACAO}[^\n]*$",
    re.IGNORECASE | re.MULTILINE)
RE_INICIO_ARTIGO = re.compile(r"(?m)^\s*Art\.\s*(\d+)\s*[º°o]?\s*(?:-\s*([A-Z])\b)?\s*\.?")
RE_FIM_NORMATIVO = re.compile(r"(?m)^\s*(?:ANEXO\b|Assinado eletronicamente)")   # anexos e assinatura ficam fora
# Título de divisão ("CAPÍTULO III – RESPONSABILIDADES", "Seção II – Análise de Operações"): começa a linha e tem
# travessão depois do número romano. A remissão no meio do texto ("conforme Seção II do Capítulo IV") não tem.
RE_TITULO = re.compile(r"(?m)^[ \t]*(?:T[ÍI]TULO|CAP[ÍI]TULO|Se[çc][ãa]o|Subse[çc][ãa]o)\s+[IVXLC]+\s*[–—-]\s")


EXTRATOR = "pdfplumber-sem-tachado-v1"      # como o PDF vira texto; mudar aqui cria nova versão na bronze


def ler_paginas(caminho: Path) -> list[str]:
    """PDF -> uma string por página, SEM o texto tachado. O consolidado da CVM mantém a redação revogada
    riscada ao lado da nova; o risco é um traço fino que corta o caractere na altura do meio (sublinhado
    fica embaixo, não no meio). Aceita .txt (uma página só) como plano B se o PDF vier ruim."""
    if caminho.suffix.lower() == ".txt":
        return [caminho.read_text(encoding="utf-8")]
    import pdfplumber                                  # import tardio: só esta etapa precisa dele
    paginas = []
    with pdfplumber.open(str(caminho)) as pdf:
        for pagina in pdf.pages:
            riscos = [r for r in pagina.lines + pagina.rects if r["bottom"] - r["top"] < 2.5 and r["x1"] - r["x0"] > 5]

            def tachado(obj: dict) -> bool:
                if obj.get("object_type") != "char":
                    return False
                meio, centro, altura = (obj["top"] + obj["bottom"]) / 2, (obj["x0"] + obj["x1"]) / 2, obj["bottom"] - obj["top"]
                return any(r["x0"] <= centro <= r["x1"] and abs((r["top"] + r["bottom"]) / 2 - meio) < 0.35 * altura
                           for r in riscos)

            paginas.append(pagina.filter(lambda o: not tachado(o)).extract_text() or "")
    return paginas


def limpar(paginas: list[str]) -> str:
    """Remove cabeçalho/rodapé repetido e hifenização de quebra de linha."""
    def molde(linha: str) -> str:              # "Página 3 de 40" e "Página 4 de 40" -> "pagina # de #"
        return re.sub(r"\d+", "#", normalizar(linha))

    conta = Counter(m for p in paginas for m in {molde(l) for l in p.splitlines() if l.strip()})
    # Linha curta que se repete em 2+ páginas e em metade delas ou mais = cabeçalho/rodapé.
    repetidas = {m for m, n in conta.items() if n >= max(2, len(paginas) / 2) and len(m) < 120}
    texto = "\n".join(l for p in paginas for l in p.splitlines() if molde(l) not in repetidas)
    return re.sub(r"(\w)-\n([a-zà-ú])", r"\1\2", texto)   # "regula-\nmentação" -> "regulamentação"


def dividir_artigos(texto: str, norma: str, nome: str) -> list[dict]:
    """Um registro por artigo, do 'Art. N' até o próximo artigo (ou até o primeiro ANEXO ou a assinatura).
    Os títulos de capítulo e seção que ficam entre dois artigos saem: não são texto do artigo de cima.
    As notas do texto consolidado ("Redação dada pela Resolução CVM nº 245...") saem do texto,
    mas não se perdem: viram o campo `alterado_por`, que alimenta a análise de impacto no grafo."""
    fim_normativo = RE_FIM_NORMATIVO.search(texto)
    texto = texto[: fim_normativo.start()] if fim_normativo else texto
    inicios = list(RE_INICIO_ARTIGO.finditer(texto))
    artigos = []
    for i, m in enumerate(inicios):
        fim = inicios[i + 1].start() if i + 1 < len(inicios) else len(texto)
        numero = m.group(1).lstrip("0") + (f"-{m.group(2)}" if m.group(2) else "")
        bruto = texto[m.start():fim]
        titulo = RE_TITULO.search(bruto)                 # do título até o próximo "Art." é tudo título
        bruto = bruto[: titulo.start()] if titulo else bruto
        alteradoras = {id_norma(n) for nota in RE_NOTA_EDITORIAL.findall(bruto)
                       for n in RE_NORMA.finditer(normalizar(nota))} - {None}
        artigos.append({"id": f"{norma}-art{numero}", "norma": norma, "nome_norma": nome, "artigo": numero,
                        "texto": re.sub(r"\s+", " ", RE_NOTA_EDITORIAL.sub("", bruto)).strip(),
                        "alterado_por": sorted(alteradoras)})
    return artigos


def construir_silver(d: Path = DADOS) -> tuple[list[dict], list[str]]:
    """Bronze -> silver: um registro limpo por artigo e, se já houver extrações do LLM, as remissões
    candidatas conformadas. Reconstrói tudo a partir da bronze (que é imutável): rodar de novo dá o mesmo."""
    b, s = pasta(d, "bronze"), pasta(d, "silver")
    paginas = {(p["sha256"], p.get("extrator", "pypdf"), p["pagina"]): p["texto"]   # repetidas colapsam
               for p in ler_jsonl(b / "paginas.jsonl")}
    vigentes = {}                               # norma -> entrada mais recente do manifesto (arquivo + extrator)
    for doc in ler_jsonl(b / "manifesto.jsonl"):
        vigentes[doc["norma"]] = doc
    artigos, problemas = [], []
    for doc in vigentes.values():
        extrator = doc.get("extrator", "pypdf")
        textos = [t for (sha, ext, _), t in sorted(paginas.items()) if sha == doc["sha256"] and ext == extrator]
        if len(textos) != doc["paginas"]:
            problemas.append(f"{doc['norma']}: {len(textos)} páginas na bronze, {doc['paginas']} no manifesto")
        novos = dividir_artigos(limpar(textos), doc["norma"], doc["nome"])
        for x in novos:
            x["_fonte_sha256"] = doc["sha256"]
        artigos += novos
        problemas += conferir_sequencia(novos)
    gravar_jsonl(s / "dispositivos.jsonl", artigos)
    extracoes = extracoes_vigentes(b / "extracoes.jsonl", artigos)
    # Sem resposta vigente, as candidatas ficam vazias: um arquivo velho aqui pareceria atual para o gold.
    linhas, falhas = candidatos(artigos, extracoes) if extracoes else ([], {})
    gravar_jsonl(s / "candidatas.jsonl", linhas)
    (s / "falhas_tecnicas.json").write_text(json.dumps(falhas), encoding="utf-8")
    return artigos, problemas


def conferir_sequencia(artigos: list[dict]) -> list[str]:
    """CQ da silver: 1, 2, 3... sem lacuna nem repetição (letras '5-A' são permitidas).
    Lacuna = artigo perdido na extração; repetição = texto citado ou versão revogada embutida."""
    problemas, vistos, anterior = [], set(), 0
    for a in artigos:
        if a["id"] in vistos:
            problemas.append(f"repetido: {a['id']}")
        vistos.add(a["id"])
        n = int(a["artigo"].split("-")[0])
        if "-" not in a["artigo"] and n != anterior + 1:
            problemas.append(f"sequência quebrada: art. {anterior} -> art. {n} ({a['norma']})")
        anterior = max(anterior, n)
    return problemas


# ----------------------------------------------------------------------------------------
# LINHA DE BASE: extração por regras (expressões regulares). Serve também de pré-anotação
# do gabarito, que você revisa à mão.
# ----------------------------------------------------------------------------------------

RE_ART = re.compile(r"\b(?:arts?|artigos?)\b\.?\s*")
RE_SEP = re.compile(r"\s*(?:,\s*)?(e|a|ao|ate|,)\s*(?=\d)")   # separador seguido de número: ", e 18"
RE_QUALIF = re.compile(r"(?:\s*,?\s*(?:§+\s*\d+o?|paragrafos?\s+(?:unico|\d+o?)|caput|"
                       r"incisos?\s+[ivxlc]{1,6}\b(?:\s*(?:,|e|a)\s*[ivxlc]{1,6}\b)*|"
                       r"alineas?\s+\"?[a-z]\b\"?|[ivxlc]{1,6}\b(?!\s*/)))*")
RE_LIGA = re.compile(r"\s*,?\s*(?:d[aeo]s?|n[ao]s?)\s+")
RE_ANAFORA = re.compile(r"(?:referid|mesm|citad|mencionad|aludid)[ao]s?\s+(?:resolucao|instrucao|lei|norma|circular)")


def remissoes_regex(texto: str, norma_atual: str, artigo_atual: str) -> set[tuple[str, str]]:
    """Devolve {(norma, artigo)}; artigo '' = remissão à norma inteira. Exclui autorremissões."""
    t = normalizar(texto)
    achadas, consumidas = set(), set()          # consumidas: spans de norma já ligados a um artigo
    for m in RE_ART.finditer(t):
        pos, numeros = m.end(), []
        while True:                             # lista: "arts. 5o, 6o e 8o a 10"; "art. 8o, inciso i, e 18"
            n = RE_NUM_ART.match(t, pos)
            if not n:
                break
            numeros.append((int(n.group(1)), n.group(2)))
            pos = RE_QUALIF.match(t, n.end()).end()
            sep = RE_SEP.match(t, pos)
            if not sep:
                break
            if sep.group(1) in ("a", "ao", "ate"):          # intervalo: 8 a 10 -> 8, 9, 10
                fim = RE_NUM_ART.match(t, sep.end())
                ini_num = numeros[-1][0]
                if numeros[-1][1] is None and fim.group(2) is None and 0 < int(fim.group(1)) - ini_num < 50:
                    numeros += [(k, None) for k in range(ini_num + 1, int(fim.group(1)) + 1)]
                else:
                    numeros.append((int(fim.group(1)), fim.group(2)))
                pos = RE_QUALIF.match(t, fim.end()).end()
                sep = RE_SEP.match(t, pos)
                if not sep:
                    break
            pos = sep.end()
        if not numeros:
            continue
        norma = norma_atual                                # sem norma explícita: a própria
        liga = RE_LIGA.match(t, pos)
        if liga and (nm := RE_NORMA.match(t, liga.end())):
            norma = id_norma(nm)
            consumidas.add(nm.span())
        elif liga and RE_ANAFORA.match(t, liga.end()):
            continue                                       # "da referida lei": regra não resolve
        for numero, letra in numeros:
            achadas.add((norma, f"{numero}" + (f"-{letra.upper()}" if letra else "")))
    for nm in RE_NORMA.finditer(t):                        # normas citadas sem artigo
        if nm.span() not in consumidas:
            achadas.add((id_norma(nm), ""))
    return {(n, a) for n, a in achadas
            if n is not None and not (n == norma_atual and a in ("", artigo_atual))}


# ----------------------------------------------------------------------------------------
# LLM: extração estruturada via Ollama (HTTP local, sem biblioteca extra).
# ----------------------------------------------------------------------------------------

PROMPT = """Você é um extrator de remissões normativas. Receberá o texto de UM artigo de um normativo brasileiro, identificado no cabeçalho entre colchetes.

Liste as remissões que esse texto faz a OUTROS artigos ou a OUTRAS normas:
- remissões explícitas ("art. 5º", "arts. 7º a 9º", "Resolução CVM nº 30", "Lei nº 9.613, de 1998");
- remissões a artigos da mesma norma sem o nome dela ("o disposto no art. 12"): use norma "ESTA".

NÃO inclua:
- o próprio artigo nem as partes dele (caput, parágrafos, incisos, alíneas): o texto recebido não é uma lista de remissões;
- menções genéricas sem dispositivo identificável ("regulamentação específica", "legislação aplicável");
- a própria norma inteira ("esta Resolução").

Para cada remissão, devolva apenas:
- norma: o nome da norma citada como aparece no texto (ex.: "Resolução CVM nº 30"), ou "ESTA";
- artigo: só o número do artigo citado (ex.: "5", "10-A"), ou "" se a remissão for à norma inteira.

Remissão a vários artigos ("arts. 7º a 9º") vira um item por artigo. Cada remissão aparece uma única vez.
Se não houver remissões, devolva a lista vazia. Não invente remissões que não estejam no texto.

Exemplo (texto inventado):
[Resolução Exemplo nº 1, art. 7]
Art. 7º O intermediário deve: I – observar o art. 99 desta Resolução; II – manter cadastro nos termos da Lei Exemplo nº 1.234; e III – cumprir o disposto neste artigo. Parágrafo único. Aplica-se o inciso I aos agentes.
Resposta: {"remissoes": [{"norma": "ESTA", "artigo": "99"}, {"norma": "Lei Exemplo nº 1.234", "artigo": ""}]}"""

# O exemplo usa identificadores que não existem no corpus: se o modelo o copiar, a validação barra (V1 ou V3/V4).
# maxItems/maxLength viram gramática no Ollama: a saída não cresce sem limite nem estoura o limite de tokens.
ESQUEMA = {"type": "object", "required": ["remissoes"], "properties": {"remissoes": {
    "type": "array", "maxItems": 25, "items": {
        "type": "object", "required": ["norma", "artigo"],
        "properties": {"norma": {"type": "string", "maxLength": 80}, "artigo": {"type": "string", "maxLength": 12}}}}}}
PROMPT_SHA = hashlib.sha256((PROMPT + json.dumps(ESQUEMA, sort_keys=True)).encode()).hexdigest()[:12]


def montar_chamada(modelo: str, url: str = "http://localhost:11434", num_ctx: int = 4096,
                   num_predict: int = 1024):
    """Devolve chamar(texto_usuario, temperatura, semente) -> resposta crua do Ollama (dict)."""

    def chamar(texto_usuario: str, temperatura: float, semente: int) -> dict:
        corpo = {"model": modelo, "stream": False, "format": ESQUEMA,
                 "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": texto_usuario}],
                 "options": {"temperature": temperatura, "seed": semente,
                             "num_ctx": num_ctx, "num_predict": num_predict}}
        req = urllib.request.Request(f"{url}/api/chat", data=json.dumps(corpo).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=1800) as r:   # CPU lenta: tolerância alta
            return json.loads(r.read())

    return chamar


def digest_modelo(modelo: str, url: str = "http://localhost:11434") -> str:
    """Identificador imutável dos pesos (o nome 'qwen2.5:3b' pode apontar para outro arquivo amanhã)."""
    try:
        with urllib.request.urlopen(f"{url}/api/tags", timeout=30) as r:
            modelos = json.loads(r.read())["models"]
    except OSError as erro:                       # URLError herda de OSError: Ollama fechado ou não instalado
        raise SystemExit(f"o Ollama não respondeu em {url} ({erro}). Ele é um aplicativo, não um pacote do pip: "
                         "instale pelo ollama.com/download ou abra-o pelo menu Iniciar e tente de novo")
    for m in modelos:
        if m["name"] == modelo or m["model"] == modelo:
            return m["digest"]
    raise SystemExit(f"modelo {modelo} não encontrado no Ollama: rode `ollama pull {modelo}`")


def reparar_cauda(caminho: Path) -> None:
    """Queda no meio da escrita deixa a última linha cortada: descarta-a para ser refeita."""
    if caminho.exists():
        dados = caminho.read_bytes()
        if dados and not dados.endswith(b"\n"):
            caminho.write_bytes(dados[: dados.rfind(b"\n") + 1])


def mensagem(artigo: dict) -> str:
    """O que o modelo lê de cada artigo: cabeçalho com a norma e o número, e o texto."""
    return f"[{artigo['nome_norma']}, art. {artigo['artigo']}]\n{artigo['texto']}"


def sha12(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def extrair(artigos: list[dict], chamar, m: int, saida: Path, auditoria: dict,
            temperatura: float = 0.7, semente: int = 2026) -> int:
    """Para cada artigo: 1 extração gulosa (amostra -1, T = 0) + M amostras (T > 0).
    Retomável: o que já está em `saida` não é refeito. Devolve quantas chamadas fez."""
    reparar_cauda(saida)
    texto_atual = {a["id"]: sha12(mensagem(a)) for a in artigos}
    feitos = {(r["id"], r["amostra"]) for r in ler_jsonl(saida)     # só conta o que foi feito com este protocolo
              if r.get("prompt_sha") == PROMPT_SHA and r.get("modelo") == auditoria["modelo"]
              and r.get("texto_sha") == texto_atual.get(r["id"])}   # e sobre o texto atual do artigo
    chamadas = 0
    with open(saida, "a", encoding="utf-8") as f:
        for a in artigos:
            usuario = mensagem(a)
            for amostra in range(-1, m):
                if (a["id"], amostra) in feitos:
                    continue
                t_amostra = 0.0 if amostra < 0 else temperatura
                t0 = time.perf_counter()
                r = chamar(usuario, t_amostra, semente + amostra + 1)
                chamadas += 1
                f.write(json.dumps({
                    "id": a["id"], "amostra": amostra, "temperatura": t_amostra, "semente": semente + amostra + 1,
                    "conteudo": r.get("message", {}).get("content", ""), "done_reason": r.get("done_reason"),
                    "segundos": round(time.perf_counter() - t0, 2), "prompt_sha": PROMPT_SHA,
                    "texto_sha": sha12(usuario), **{k: r.get(k) for k in METRICAS_OLLAMA},
                    "em": datetime.now(timezone.utc).isoformat(timespec="seconds"), **auditoria,
                }, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())                     # grava no disco já: queda não perde nada
    return chamadas


# Contagens de tokens e tempos (em nanossegundos) que o Ollama devolve em cada resposta: custo computacional.
METRICAS_OLLAMA = ("prompt_eval_count", "eval_count", "load_duration", "prompt_eval_duration", "eval_duration",
                   "total_duration")


def extracoes_vigentes(caminho: Path, artigos: list[dict] | None = None) -> list[dict]:
    """A bronze guarda as respostas de todas as versões do protocolo (instrução + esquema + modelo).
    Vale a versão da extração mais recente: trocar a instrução não apaga a história, só deixa de usá-la.
    Com `artigos`, vale também só a resposta dada ao texto ATUAL de cada artigo (linhagem texto -> resposta)."""
    registros = ler_jsonl(caminho)
    if not registros:
        return []
    ultimo = registros[-1]
    vigentes = [r for r in registros if r.get("prompt_sha") == ultimo.get("prompt_sha")
                and r.get("modelo") == ultimo.get("modelo")]
    if artigos is not None:
        texto_atual = {a["id"]: sha12(mensagem(a)) for a in artigos}
        vigentes = [r for r in vigentes if r.get("texto_sha") == texto_atual.get(r["id"])]
    return vigentes


def ler_saida(registro: dict) -> list[dict] | None:
    """Saída do LLM -> lista de remissões. Cortada (length) ou JSON inválido -> None (falha
    técnica: conta à parte, NÃO como 'nenhuma remissão')."""
    if registro.get("done_reason") == "length":
        return None
    try:
        rems = json.loads(registro["conteudo"])["remissoes"]
        assert isinstance(rems, list) and all(isinstance(x, dict) for x in rems)
        return rems
    except (json.JSONDecodeError, KeyError, AssertionError, TypeError):
        return None


# ----------------------------------------------------------------------------------------
# CONTROLE DE QUALIDADE: validação estrutural + consistência entre amostras.
# ----------------------------------------------------------------------------------------

def validar(norma: str | None, artigo: str | None, fonte: dict, existentes: set[str],
            normas_corpus: set[str]) -> str | None:
    """Primeira regra violada, ou None se a aresta passa. A ordem é a de custo: barato primeiro."""
    if norma is None or artigo is None:
        return "formato"                                        # V1: não vira id canônico
    if norma == fonte["norma"] and artigo in ("", fonte["artigo"]):
        return "autorremissao"                                  # V2: aponta para si mesma
    tokens = set(re.findall(r"\d+", normalizar(fonte["texto"]).replace(".", "")))
    if artigo and artigo.split("-")[0] not in tokens:
        return "sem_ancoragem"                                  # V3: número não está no texto
    if norma != fonte["norma"] and re.sub(r"\D", "", norma) not in tokens:
        return "sem_ancoragem"
    if norma in normas_corpus and artigo and f"{norma}-art{artigo}" not in existentes:
        return "alvo_inexistente"                               # V4: integridade referencial
    return None


def chave(rem: dict, fonte: dict) -> tuple[str, str]:
    """Remissão crua -> (norma, artigo). Formato irrecuperável vira chave '?...' (nunca casa
    com o gabarito: em configuração sem CQ, conta como aresta errada)."""
    norma, artigo = norma_de(str(rem.get("norma", "")), fonte["norma"]), artigo_de(str(rem.get("artigo", "")))
    if norma is None or artigo is None:
        return ("?" + normalizar(str(rem.get("norma", "")))[:40], normalizar(str(rem.get("artigo", "")))[:10])
    return (norma, artigo)


def candidatos(artigos: list[dict], registros: list[dict]) -> tuple[list[dict], dict]:
    """Uma linha por (artigo-fonte, remissão) vista na gulosa ou em alguma amostra, com
    frequência, M efetivo e o motivo de rejeição estrutural (None = passa)."""
    existentes = {a["id"] for a in artigos}
    normas_corpus = {a["norma"] for a in artigos}
    por_artigo = defaultdict(list)
    for r in registros:
        por_artigo[r["id"]].append(r)
    linhas, falhas = [], Counter()
    for a in artigos:
        gulosa, amostras = set(), []
        for r in por_artigo.get(a["id"], []):
            rems = ler_saida(r)
            if rems is None:
                falhas["gulosa" if r["amostra"] < 0 else "amostra"] += 1
                continue
            chaves = {chave(x, a) for x in rems}
            if r["amostra"] < 0:
                gulosa = chaves
            else:
                amostras.append(chaves)
        freq = Counter(k for ch in amostras for k in ch)      # em quantas amostras cada chave aparece
        for k in sorted(gulosa | set(freq)):
            norma = None if k[0].startswith("?") else k[0]
            artigo = None if norma is None else k[1]
            linhas.append({"fonte": a["id"], "norma": k[0], "artigo": k[1], "freq": freq[k],
                           "m": len(amostras), "na_gulosa": k in gulosa,
                           "motivo": validar(norma, artigo, a, existentes, normas_corpus)})
    return linhas, dict(falhas)


def configuracoes(linhas: list[dict], tau: float) -> dict[str, dict[str, set]]:
    """As configurações comparadas: cada uma é {artigo-fonte: {(norma, artigo)}}.
    G = gulosa (1 extração, T = 0); A = M amostras; V = validação; C = consistência >= tau."""
    cfg = {c: defaultdict(set) for c in ("G0", "G1", "A0", "A1", "A2", "A3")}
    for l in linhas:
        k, passa = (l["norma"], l["artigo"]), l["motivo"] is None
        consistente = l["m"] > 0 and l["freq"] / l["m"] >= tau
        if l["na_gulosa"]:
            cfg["G0"][l["fonte"]].add(k)                       # LLM "puro"
            if passa:
                cfg["G1"][l["fonte"]].add(k)                   # gulosa + validação
        if l["freq"] > 0:
            cfg["A0"][l["fonte"]].add(k)                       # união das amostras, sem CQ
            if consistente:
                cfg["A1"][l["fonte"]].add(k)                   # só consistência
            if passa:
                cfg["A2"][l["fonte"]].add(k)                   # só validação
            if passa and consistente:
                cfg["A3"][l["fonte"]].add(k)                   # artefato completo
    return cfg


# ----------------------------------------------------------------------------------------
# GOLD: publicação com controle de qualidade. SERVING: carga no Neo4j.
# ----------------------------------------------------------------------------------------


def exigir_atual(derivado: Path, origem: Path, etapa: str) -> None:
    """Como o `make`: a camada seguinte só anda se o arquivo derivado existir e for mais novo que a origem."""
    if not derivado.exists() or (origem.exists() and derivado.stat().st_mtime < origem.stat().st_mtime):
        raise SystemExit(f"{derivado} ausente ou mais velho que {origem.name}: rode `python pipeline.py {etapa}` antes")


def publicar_gold(d: Path, tau: float, lote: str) -> dict:
    """Silver -> gold: publica as candidatas aprovadas (V1–V4 ok e s(k) >= tau) e põe as demais em
    quarentena, com o motivo. Nada é descartado: aprovadas + quarentena = candidatas (reconciliação)."""
    s, g, b = pasta(d, "silver"), pasta(d, "gold"), pasta(d, "bronze")
    cand, ext = s / "candidatas.jsonl", b / "extracoes.jsonl"
    if not ext.exists():
        raise SystemExit("ainda não há respostas do LLM na bronze: rode `extrair` e depois `silver`")
    exigir_atual(cand, ext, "silver")
    linhas = [l for l in ler_jsonl(cand) if l["freq"] > 0]      # só as vistas em alguma amostra
    aprovadas, quarentena = [], []
    for l in linhas:
        reg = {"fonte": l["fonte"], "norma": l["norma"], "artigo": l["artigo"],
               "consistencia": round(l["freq"] / l["m"], 3), "tau": tau, "lote": lote}
        if l["motivo"] is None and l["freq"] / l["m"] >= tau:
            aprovadas.append(reg)
        else:
            quarentena.append({**reg, "motivo": l["motivo"] or "consistencia_abaixo_de_tau"})
    gravar_jsonl(g / "arestas.jsonl", aprovadas)
    gravar_jsonl(g / "quarentena.jsonl", quarentena)
    gravadas = len(ler_jsonl(g / "arestas.jsonl")) + len(ler_jsonl(g / "quarentena.jsonl"))
    assert gravadas == len(linhas), "reconciliação silver -> gold falhou: aresta sumiu entre camadas"
    return {"candidatas": len(linhas), "publicadas": len(aprovadas), "quarentena": len(quarentena),
            "motivos": dict(Counter(q["motivo"] for q in quarentena))}


CYPHER = """// Copie os CSVs para a pasta import do banco (Neo4j Desktop: ... > Open folder > Import).
CREATE CONSTRAINT norma_id IF NOT EXISTS FOR (n:Norma) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT dispositivo_id IF NOT EXISTS FOR (d:Dispositivo) REQUIRE d.id IS UNIQUE;
LOAD CSV WITH HEADERS FROM 'file:///normas.csv' AS l
  MERGE (n:Norma {id: l.id}) SET n.nome = l.nome, n.no_corpus = (l.no_corpus = 'true');
LOAD CSV WITH HEADERS FROM 'file:///dispositivos.csv' AS l
  MERGE (d:Dispositivo {id: l.id}) SET d.norma = l.norma, d.artigo = l.artigo, d.no_corpus = (l.no_corpus = 'true');
LOAD CSV WITH HEADERS FROM 'file:///contem.csv' AS l
  MATCH (n:Norma {id: l.norma}), (d:Dispositivo {id: l.dispositivo}) MERGE (n)-[:CONTEM]->(d);
LOAD CSV WITH HEADERS FROM 'file:///remete.csv' AS l WITH l WHERE l.alvo_tipo = 'Dispositivo'
  MATCH (f:Dispositivo {id: l.fonte}), (a:Dispositivo {id: l.alvo})
  MERGE (f)-[r:REMETE_A]->(a) SET r.consistencia = toFloat(l.consistencia), r.lote = l.lote;
LOAD CSV WITH HEADERS FROM 'file:///remete.csv' AS l WITH l WHERE l.alvo_tipo = 'Norma'
  MATCH (f:Dispositivo {id: l.fonte}), (a:Norma {id: l.alvo})
  MERGE (f)-[r:REMETE_A]->(a) SET r.consistencia = toFloat(l.consistencia), r.lote = l.lote;
LOAD CSV WITH HEADERS FROM 'file:///alteracoes.csv' AS l
  MATCH (d:Dispositivo {id: l.dispositivo}), (n:Norma {id: l.norma_alteradora}) MERGE (d)-[:ALTERADO_POR]->(n);
"""


def exportar_serving(d: Path) -> dict:
    """Gold -> serving: nós (normas, dispositivos), arestas publicadas e alterações, em CSV, mais o
    script Cypher idempotente (MERGE: carregar duas vezes não duplica nada)."""
    exigir_atual(pasta(d, "gold") / "arestas.jsonl", pasta(d, "silver") / "candidatas.jsonl", "gold --tau <τ>")
    artigos = ler_jsonl(pasta(d, "silver") / "dispositivos.jsonl")
    arestas = ler_jsonl(pasta(d, "gold") / "arestas.jsonl")
    sv = pasta(d, "serving")
    nomes = {a["norma"]: a["nome_norma"] for a in artigos}
    alteracoes = [[a["id"], n] for a in artigos for n in a.get("alterado_por", [])]
    normas, dispositivos, remete = dict(nomes), {a["id"]: (a["norma"], a["artigo"], True) for a in artigos}, []
    for _, n in alteracoes:
        normas.setdefault(n, n)
    for e in arestas:
        normas.setdefault(e["norma"], e["norma"])
        alvo = f"{e['norma']}-art{e['artigo']}" if e["artigo"] else e["norma"]
        if e["artigo"]:
            dispositivos.setdefault(alvo, (e["norma"], e["artigo"], False))   # artigo de norma fora do corpus
        remete.append([e["fonte"], alvo, "Dispositivo" if e["artigo"] else "Norma", e["consistencia"], e["lote"]])

    def gravar(nome, cabecalho, linhas_csv):
        with open(sv / nome, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(cabecalho)
            w.writerows(linhas_csv)

    gravar("normas.csv", ["id", "nome", "no_corpus"], [[n, nome, str(n in nomes).lower()] for n, nome in sorted(normas.items())])
    gravar("dispositivos.csv", ["id", "norma", "artigo", "no_corpus"],
           [[i, n, a, str(c).lower()] for i, (n, a, c) in sorted(dispositivos.items())])
    gravar("contem.csv", ["norma", "dispositivo"], [[n, i] for i, (n, _, _) in sorted(dispositivos.items())])
    gravar("remete.csv", ["fonte", "alvo", "alvo_tipo", "consistencia", "lote"], remete)
    gravar("alteracoes.csv", ["dispositivo", "norma_alteradora"], alteracoes)
    (sv / "carregar.cypher").write_text(CYPHER, encoding="utf-8")
    assert len(remete) == len(arestas), "reconciliação gold -> serving falhou"
    return {"arestas": len(remete), "dispositivos": len(dispositivos), "alteracoes": len(alteracoes)}


CABECALHO_GABARITO = """# GABARITO — revise cada artigo e troque '??' por '==' quando ele estiver conferido.
# Só as linhas '==' entram na avaliação. Formato: NORMA:ARTIGO separados por ' | '.
#   RCVM50:12      remissão ao art. 12 da Res. CVM 50
#   LEI9613:       remissão à Lei 9.613 inteira (artigo vazio)
#   -              o artigo não faz remissão nenhuma
#   RCVM50:2       "parágrafo único do art. 2º" e "inciso III do art. 2º" também viram o artigo (RCVM50:2)
# Não anote: o próprio artigo nem as partes dele (incisos, alíneas, parágrafos), a própria norma inteira,
# os anexos ("Anexo B") nem menções genéricas ("regulamentação específica"). Intervalo vira um item por artigo.

"""


def linha_de_base(d: Path) -> tuple[int, int]:
    """Laboratório: remissões por regras (configuração REGEX) e rascunho do gabarito, com a sugestão das
    regras marcada '??'. O gabarito nunca é reescrito: só ganha, no fim, os artigos que ainda não tem
    (quando entra uma norma nova). Devolve (artigos na silver, artigos acrescentados ao gabarito)."""
    artigos = ler_jsonl(pasta(d, "silver") / "dispositivos.jsonl")
    lab = pasta(d, "laboratorio")
    rems = {x["id"]: sorted(remissoes_regex(x["texto"], x["norma"], x["artigo"])) for x in artigos}
    gravar_jsonl(lab / "regex.jsonl", [{"id": i, "remissoes": r} for i, r in rems.items()])
    caminho = lab / "gabarito.txt"
    atual = caminho.read_text(encoding="utf-8-sig") if caminho.exists() else ""
    ja_anotados = set(re.findall(r"(?m)^### (\S+)", atual))
    novos = [x for x in artigos if x["id"] not in ja_anotados]
    if caminho.exists() and not novos:
        return len(artigos), 0
    with open(caminho, "a", encoding="utf-8") as gab:              # "a": só acrescenta no fim
        if not atual:
            gab.write(CABECALHO_GABARITO)
        elif not atual.endswith("\n"):
            gab.write("\n")                                        # não gruda na última linha anotada
        for x in novos:
            sugestao = " | ".join(f"{n}:{art}" for n, art in rems[x["id"]]) or "-"
            gab.write(f"### {x['id']}\n{x['texto']}\n?? {sugestao}\n\n")
    return len(artigos), len(novos)


# ----------------------------------------------------------------------------------------
# Linha de comando
# ----------------------------------------------------------------------------------------


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--dados", type=Path, default=DADOS)
    sub = p.add_subparsers(dest="etapa", required=True)
    la = sub.add_parser("landing", help="baixa um arquivo da fonte para dados/landing (opcional: pode salvar à mão)")
    la.add_argument("url")
    b = sub.add_parser("bronze", help="ingere um arquivo da landing: manifesto + texto bruto por página")
    b.add_argument("arquivo", type=Path)
    b.add_argument("--norma", required=True, help="id canônico, ex.: RCVM50")
    b.add_argument("--nome", required=True, help='ex.: "Resolução CVM nº 50"')
    b.add_argument("--url", required=True)
    b.add_argument("--vigencia", required=True, help="data em que você conferiu a vigência (AAAA-MM-DD)")
    sub.add_parser("silver", help="bronze -> artigos limpos (+ remissões candidatas, se já houver extrações)")
    sub.add_parser("regex", help="laboratório: linha de base por regras + rascunho do gabarito")
    e = sub.add_parser("extrair", help="silver -> LLM -> bronze: 1 extração gulosa + M amostras por artigo")
    e.add_argument("--modelo", default="qwen2.5:3b")
    e.add_argument("--m", type=int, default=5)
    e.add_argument("--temperatura", type=float, default=0.7)
    e.add_argument("--limite", type=int, help="só os N primeiros artigos (piloto)")
    e.add_argument("--url", default="http://localhost:11434")
    g = sub.add_parser("gold", help="silver -> gold: publica as aprovadas e põe o resto em quarentena")
    g.add_argument("--tau", type=float, required=True, help="limiar de consistência calibrado na validação")
    sub.add_parser("serving", help="gold -> serving: CSVs + script Cypher para o Neo4j")
    a = p.parse_args()
    d = a.dados

    if a.etapa == "landing":
        destino = baixar(a.url, d)
        print(f"{destino} ({destino.stat().st_size // 1024} KB) · sha256 {sha256_arquivo(destino)[:16]}…")

    elif a.etapa == "bronze":
        if pasta(d, "landing").resolve() not in a.arquivo.resolve().parents:
            print("aviso: o arquivo não está em dados/landing; a regra do pipeline é tudo entrar pela landing")
        entrada = ingerir(a.arquivo, a.norma, a.nome, a.url, a.vigencia, d)
        print(json.dumps(entrada, ensure_ascii=False, indent=2) if entrada else "já ingerido (mesmo SHA-256): nada a fazer")

    elif a.etapa == "silver":
        artigos, problemas = construir_silver(d)
        print(f"{len(artigos)} artigos: {dict(Counter(x['norma'] for x in artigos))}")
        print("CQ da silver:", "ok" if not problemas else "\n  " + "\n  ".join(problemas))
        n_cand = len(ler_jsonl(d / "silver" / "candidatas.jsonl"))
        print(f"candidatas: {n_cand} · falhas técnicas: {(d / 'silver' / 'falhas_tecnicas.json').read_text(encoding='utf-8')}")
        if n_cand == 0 and ler_jsonl(d / "bronze" / "extracoes.jsonl"):
            print("as respostas do LLM na bronze são de outro texto, prompt ou modelo: rode `extrair` para o texto atual")

    elif a.etapa == "regex":
        n, novos = linha_de_base(d)
        print(f"regex.jsonl: {n} artigos · gabarito.txt: {novos} artigos novos para anotar (os já anotados ficam como estão)")

    elif a.etapa == "extrair":
        artigos = ler_jsonl(d / "silver" / "dispositivos.jsonl")[: a.limite]
        auditoria = {"modelo": a.modelo, "digest": digest_modelo(a.modelo, a.url)}
        saida = pasta(d, "bronze") / "extracoes.jsonl"
        n = extrair(artigos, montar_chamada(a.modelo, a.url), a.m, saida, auditoria, a.temperatura)
        print(f"{n} chamadas novas em {saida}. Agora rode `silver` para conformar as remissões.")

    elif a.etapa == "gold":
        lote = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        print(json.dumps(publicar_gold(d, a.tau, lote), ensure_ascii=False, indent=2))

    elif a.etapa == "serving":
        print(json.dumps(exportar_serving(d), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
