"""Confere o gabarito nos documentos ORIGINAIS (landing), por fora da base, e busca termos neles.

  python conferir.py buscar PGBL "regime regressivo"    onde cada termo aparece nos 4 originais
  python conferir.py gabarito                            confere todas as perguntas de dados/laboratorio/perguntas.jsonl

Por que por fora da base: conferir o gabarito no texto que a própria base extraiu seria circular, porque um erro
de extração passaria despercebido. Aqui o texto sai dos arquivos da landing por extratores simples e diferentes
dos da base: o pdfplumber puro no PDF (sem a regra de margem) e, no HTML, uma regex que tira as tags sem esconder
o conteúdo das sanfonas. A silver só serve de mapa (o título de cada seção e a lista de artigos, para saber onde
olhar); o que se confere vem do original. Os valores são comparados com a mesma normalização da V3.

- Estrato A: o valor do gabarito tem de estar no trecho original citado. Sim/não fica para o juízo humano: o texto
  traz a regra, não a palavra "sim".
- Estrato C: nenhum dos termos da pergunta pode aparecer no recorte da base. O que aparece fora do recorte (na
  Receita, fora das perguntas 704 a 745; nas páginas, fora das seções que a base leu) é mostrado, mas não conta.
"""
import argparse
import hashlib
import html
import json
import re
from pathlib import Path

from base import DADOS, ler_jsonl, normalizar, pasta, valores

VARIANTES = {"a": "aáàâãäª", "e": "eéèêë", "i": "iíìîï", "o": "oóòôõöº°", "u": "uúùûü", "c": "cç"}
RE_PERGUNTA = re.compile(r"(?m)^[ \t]*(\d{3})[ \t]*[—–-][ \t]*")       # "707 — São isentos ...", como a Receita numera
RE_TITULO_HTML = re.compile(r"(?is)<h([1-4])\b[^>]*>(.*?)</h\1>")


def padrao(termo: str) -> re.Pattern:
    """Busca que ignora acento, maiúscula e quebra de linha: "regime regressivo" acha "Regime\\nRegressivo"."""
    partes = []
    for ch in normalizar(termo):
        partes.append(r"\s+" if ch == " " else f"[{VARIANTES[ch]}]" if ch in VARIANTES else re.escape(ch))
    return re.compile("".join(partes), re.IGNORECASE)


def limpar_html(trecho: str) -> str:
    """Texto de um pedaço de HTML: tira scripts e tags, mas mantém o conteúdo escondido (sanfonas)."""
    trecho = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", trecho)
    trecho = re.sub(r"(?i)<br\s*/?>|</(?:p|li|div|tr|h[1-6])>", "\n", trecho)
    trecho = re.sub(r"(?i)</t[dh]>", " | ", trecho)                      # células lado a lado: "rótulo | valor"
    texto = html.unescape(re.sub(r"<[^>]+>", " ", trecho)).replace("\xa0", " ")
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\r\f\v]+", " ", texto))


def paginas_pdf(caminho: Path, cache: Path) -> list[str]:
    """Texto de cada página pelo pdfplumber puro. Guardado em cache pelo SHA-256 (o PDF da Receita leva minutos)."""
    sha = hashlib.sha256(caminho.read_bytes()).hexdigest()
    guardado = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    if sha not in guardado:
        import pdfplumber
        with pdfplumber.open(caminho) as pdf:
            guardado[sha] = [p.extract_text() or "" for p in pdf.pages]
        cache.write_text(json.dumps(guardado, ensure_ascii=False), encoding="utf-8")
    return guardado[sha]


def documento(d: Path, m: dict, unidades: list[dict]) -> dict:
    """Um original como {"texto", "trechos"}: cada trecho é (início, fim, local, onde, no_recorte)."""
    caminho = d / "landing" / m["arquivo"]
    sha = hashlib.sha256(caminho.read_bytes()).hexdigest()
    if sha != m["sha256"]:
        print(f"ATENÇÃO: {m['arquivo']} mudou depois da ingestão (SHA-256 diferente do manifesto)")
    if m["tipo"] == "html":
        return _html(caminho.read_text(encoding="utf-8", errors="replace"), unidades, m["fonte"])
    locais = list(dict.fromkeys(u["id"].split(":")[1].split(".")[0] for u in unidades if u["fonte"] == m["fonte"]))
    paginas = paginas_pdf(caminho, pasta(d, "laboratorio") / "originais_texto.json")
    texto = "\n".join(paginas)
    inicio_pagina, pos = [], 0
    for p in paginas:
        inicio_pagina.append(pos)
        pos += len(p) + 1
    pagina = lambda i: sum(1 for x in inicio_pagina if x <= i)
    if m["tipo"] == "pdf_qa":
        return {"texto": texto, "trechos": _perguntas(texto, m.get("filtro") or "", pagina)}
    return {"texto": texto, "trechos": _artigos(texto, locais, pagina)}


def _perguntas(texto: str, filtro: str, pagina) -> list[tuple]:
    """Receita: um trecho por pergunta numerada. As perguntas vêm em ordem crescente; um número fora da sequência
    ("120 - 20 = 100" numa tabela de exemplo) não abre pergunta nova. No recorte = passa no filtro do manifesto."""
    todas = list(RE_PERGUNTA.finditer(texto))
    num = [int(mt.group(1)) for mt in todas]
    cadeia, antes = [1] * len(todas), [-1] * len(todas)  # a maior sequência crescente (passos de 1 a 3) é a das perguntas
    for i in range(len(todas)):
        for j in range(i):
            if num[j] < num[i] <= num[j] + 3 and cadeia[j] + 1 > cadeia[i]:
                cadeia[i], antes[i] = cadeia[j] + 1, j
    marcas, i = [], max(range(len(todas)), key=cadeia.__getitem__, default=-1)
    while i >= 0:
        marcas.insert(0, todas[i])
        i = antes[i]
    return [(mt.start(), marcas[i + 1].start() if i + 1 < len(marcas) else len(texto), f"q{mt.group(1)}",
             f"pergunta {mt.group(1)}, pág. {pagina(mt.start())}", not filtro or bool(re.search(filtro, f"q{mt.group(1)} ")))
            for i, mt in enumerate(marcas)]


def _artigos(texto: str, locais: list[str], pagina) -> list[tuple]:
    """Regulamento: um trecho por artigo, achado em ordem ("Art. 2º", "Art. 10-A") a partir da lista da silver."""
    achados, pos = [], 0
    for local in locais:
        n, letra = re.fullmatch(r"art(\d+)(?:-([A-Z]))?", local).groups()
        resto = rf"\s*-\s*{letra}\b" if letra else r"(?!\s*-\s*[A-Z]\b)(?!\d)"
        mt = re.compile(rf"Art\.\s*{n}\s*[º°o]?" + resto).search(texto, pos)
        if mt:
            achados.append((mt.start(), local))
            pos = mt.end()
    return [(ini, achados[i + 1][0] if i + 1 < len(achados) else len(texto), local, f"Art. {local[3:]}, pág. {pagina(ini)}", True)
            for i, (ini, local) in enumerate(achados)]


def _html(pagina: str, unidades: list[dict], fonte: str) -> dict:
    """Página: um trecho por título (h1 a h4), dentro do <main> quando houver. No recorte = o título é o de uma
    seção que a silver tem (menus e rodapés ficam fora)."""
    principal = re.search(r"(?is)<main\b.*?</main>", pagina)
    corpo = principal.group(0) if principal else pagina
    pendentes = {}                                   # local -> título normalizado, na ordem da silver
    for u in unidades:
        if u["fonte"] == fonte:
            pendentes.setdefault(u["id"].split(":")[1].split(".")[0], normalizar(u["secao"]))
    titulos = list(RE_TITULO_HTML.finditer(corpo))
    partes = [limpar_html(corpo[: titulos[0].start()] if titulos else corpo)]
    trechos, pos = [], len(partes[0]) + 1
    for i, t in enumerate(titulos):
        fim = titulos[i + 1].start() if i + 1 < len(titulos) else len(corpo)
        titulo = re.sub(r"\s+", " ", limpar_html(t.group(2))).strip()
        local = next((l for l, s in pendentes.items() if s == normalizar(titulo)), None)
        pendentes.pop(local, None)
        bloco = f"{titulo}\n{limpar_html(corpo[t.end():fim])}"
        trechos.append((pos, pos + len(bloco), local or "-", f'seção "{titulo[:60]}"', local is not None))
        partes.append(bloco)
        pos += len(bloco) + 1
    if pendentes:
        print(f"ATENÇÃO ({fonte}): seções da silver sem título correspondente no original: {list(pendentes)}")
    return {"texto": "\n".join(partes), "trechos": trechos}


def carregar(d: Path) -> dict:
    ultimas = {}
    for m in ler_jsonl(d / "bronze" / "manifesto.jsonl"):
        ultimas[m["fonte"]] = m                     # a ingestão mais recente de cada fonte
    unidades = ler_jsonl(d / "silver" / "unidades.jsonl")
    return {f: documento(d, m, unidades) for f, m in ultimas.items()}


def onde_esta(doc: dict, i: int) -> tuple:
    for t in doc["trechos"]:
        if t[0] <= i < t[1]:
            return t
    return (0, 0, "-", "fora das seções", False)


def contexto(texto: str, ini: int, fim: int, folga: int = 70) -> str:
    return "…" + re.sub(r"\s+", " ", texto[max(0, ini - folga): fim + folga]) + "…"


def achar(docs: dict, termo: str) -> list[tuple]:
    """(fonte, trecho, contexto) de cada ocorrência do termo."""
    pat = padrao(termo)
    return [(f, onde_esta(doc, mt.start()), contexto(doc["texto"], mt.start(), mt.end()))
            for f, doc in docs.items() for mt in pat.finditer(doc["texto"])]


def buscar(d: Path, termos: list[str], maximo: int) -> None:
    docs = carregar(d)
    por_termo = {}
    for termo in termos:
        hits = achar(docs, termo)
        dentro = [h for h in hits if h[1][4]]
        por_termo[termo] = {(f, t[2]) for f, t, _ in dentro}
        print(f'\n"{termo}": {len(dentro)} no recorte da base, {len(hits) - len(dentro)} fora dele')
        for f, t, ctx in sorted(hits, key=lambda h: not h[1][4])[:maximo]:
            print(f"  {'■' if t[4] else '□'} {f:9} {t[3]:45} {ctx}")
        if len(hits) > maximo:
            print(f"  ... e mais {len(hits) - maximo} (use --max)")
    if len(termos) > 1:
        juntos = set.intersection(*por_termo.values())
        print(f"\nTodos os termos no mesmo trecho do recorte: {sorted(juntos) if juntos else 'nenhum'}")
    print("\n■ = no recorte da base (o que a base leu)   □ = fora do recorte")


def gabarito(d: Path) -> dict:
    docs = carregar(d)
    perguntas = ler_jsonl(d / "laboratorio" / "perguntas.jsonl")
    linhas, contas = [], {"A_valor_achado": 0, "A_valor_nao_achado": 0, "A_sim_nao": 0, "A_nao_localizado": 0,
                          "C_ausente": 0, "C_presente_no_recorte": 0}
    for q in perguntas:
        if q["estrato"] == "A":
            achados, locais = [], []
            for ev in q["evidencias"]:
                fonte, local = ev.split(":")
                trecho = next((t for t in docs.get(fonte, {"trechos": []})["trechos"] if t[2] == local.split(".")[0]), None)
                locais.append(trecho[3] if trecho else f"{ev} não localizado")
                if trecho and q["tipo"] != "booleano":
                    alvo = valores(q["resposta"], q["tipo"])[0]
                    achados.append(alvo in valores(docs[fonte]["texto"][trecho[0]:trecho[1]], q["tipo"]))
            if not all(" não localizado" not in l for l in locais):
                r, chave = "evidência não localizada no original: " + "; ".join(locais), "A_nao_localizado"
            elif q["tipo"] == "booleano":
                r, chave = "sim/não: juízo humano (" + "; ".join(locais) + ")", "A_sim_nao"
            elif any(achados):
                r, chave = f"{valores(q['resposta'], q['tipo'])[0]} achado em " + "; ".join(
                    l for l, a in zip(locais, achados) if a), "A_valor_achado"
                if not all(achados):                   # a outra evidência é a remissão ("aplica-se o art. 9º")
                    r += " (sem o valor em " + "; ".join(l for l, a in zip(locais, achados) if not a) + ": remissão?)"
            else:
                r, chave = f"{valores(q['resposta'], q['tipo'])[0]} NÃO achado em " + "; ".join(locais), "A_valor_nao_achado"
            contas[chave] += 1
            linhas.append({"id": q["id"], "estrato": "A", "evidencias": q["evidencias"], "resultado": r})
        else:
            dentro = [(t, h[0], h[1][3], h[2]) for t in q.get("termos", []) for h in achar(docs, t) if h[1][4]]
            fora = sum(1 for t in q.get("termos", []) for h in achar(docs, t) if not h[1][4])
            ok = not dentro
            contas["C_ausente" if ok else "C_presente_no_recorte"] += 1
            linhas.append({"id": q["id"], "estrato": "C", "termos": q.get("termos", []),
                           "resultado": ("termos ausentes do recorte" if ok else "TERMO NO RECORTE: conferir")
                           + (f" ({fora} ocorrência(s) fora do recorte)" if fora else ""),
                           "no_recorte": [{"termo": t, "fonte": f, "onde": o, "contexto": c} for t, f, o, c in dentro]})
    rel = {"contas": contas, "linhas": linhas}
    (pasta(d, "laboratorio") / "conferencia_automatica.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1),
                                                                          encoding="utf-8")
    return rel


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dados", type=Path, default=DADOS)
    sub = p.add_subparsers(dest="etapa", required=True)
    b = sub.add_parser("buscar", help="onde cada termo aparece nos originais")
    b.add_argument("termos", nargs="+")
    b.add_argument("--max", type=int, default=10, help="ocorrências mostradas por termo")
    sub.add_parser("gabarito", help="confere o perguntas.jsonl nos originais")
    a = p.parse_args()
    if a.etapa == "buscar":
        buscar(a.dados, a.termos, a.max)
        return
    rel = gabarito(a.dados)
    for l in rel["linhas"]:
        if any(s in l["resultado"] for s in ("NÃO achado", "não localizada", "TERMO NO RECORTE", "remissão?")):
            print(f"! {l['id']} {l.get('evidencias', l.get('termos'))}: {l['resultado']}")
            for x in l.get("no_recorte", [])[:3]:
                print(f"    {x['termo']!r} em {x['fonte']} {x['onde']}: {x['contexto']}")
    c = rel["contas"]
    print(f"\nEstrato A: valor achado no original em {c['A_valor_achado']} de "
          f"{c['A_valor_achado'] + c['A_valor_nao_achado']} perguntas de valor; {c['A_sim_nao']} de sim/não ficam para "
          f"o juízo humano; {c['A_nao_localizado']} com evidência não localizada.")
    print(f"Estrato C: termos ausentes do recorte em {c['C_ausente']} de {c['C_ausente'] + c['C_presente_no_recorte']} perguntas.")
    print("Relatório completo: dados/laboratorio/conferencia_automatica.json")


if __name__ == "__main__":
    main()
