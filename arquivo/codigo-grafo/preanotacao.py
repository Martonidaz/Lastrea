"""Laboratório: pré-anotação do gabarito. Para cada artigo da silver, gera o texto, as menções destacadas
(por regras, independentes do LLM), as candidatas das regras com o trecho de onde cada uma saiu e, para
cada trecho, as armadilhas conhecidas (anexo, coordenação, intervalo, parte de artigo) com uma recomendação.
É o arquivo que a página do Anotador de remissões carrega; a decisão final de cada candidata é humana.
Uso: python preanotacao.py dados anotacao.json RCVM50-art1,RCVM50-art2,...   (ids do piloto, opcional)"""
import hashlib
import json
import re
import sys
from pathlib import Path

import pipeline as pl

TIPOS = [  # (tipo, padrão) — a ordem decide quem fica com um trecho sobreposto
    ("norma", r"\b(?:Lei(?:\s+Complementar)?|Decreto(?:-Lei)?|Resolu[çc][ãa]o(?:\s+Conjunta)?(?:\s+(?:CVM|CMN|BCB))?"
              r"|Instru[çc][ãa]o(?:\s+CVM)?|Circular(?:\s+BCB)?|Delibera[çc][ãa]o(?:\s+CVM)?)\s+(?:n[º°o.]*\s*)?\d[\d.]*\d\b"),
    ("artigo", r"\b(?:arts?\.|artigos?)\s*\d+\s*[º°o]?(?:-[A-Z]\b)?"
               r"(?:(?:\s*,\s*|\s+e\s+|\s+a\s+)\d+\s*[º°o]?(?:-[A-Z]\b)?)*"),
    ("anexo", r"\bAnexos?\s+[A-Z]\b"),
    ("estrutura", r"\b(?:Cap[íi]tulo|CAP[ÍI]TULO|[Ss]e[çc][ãa]o|[Ss]ubse[çc][ãa]o)\s+[IVXLC]+\b"),
    ("parte", r"§+\s*\d+\s*[º°o]?|\b[Pp]ar[áa]grafo [úu]nico\b|\bcaput\b"
              r"|\bincisos?\s+[IVXLC]+\b(?:\s*(?:,|e|a)\s*[IVXLC]+\b)*|\bal[íi]neas?\s+[“\"]?[a-z]\b[”\"]?"),
    ("propria", r"\b(?:desta|nesta|da presente|a presente|presente)\s+(?:Resolu[çc][ãa]o|norma|Instru[çc][ãa]o)\b"
                r"|\b(?:deste|neste)\s+artigo\b"),
    ("generica", r"\bregulamenta[çc][ãa]o (?:espec[íi]fica|em vigor|vigente)\b|\blegisla[çc][ãa]o (?:nacional )?"
                 r"(?:vigente|aplic[áa]vel|em vigor)\b|\bresolu[çc][õo]es (?:sancionat[óo]rias )?do CSNU\b"),
]

# Armadilhas, olhando o texto em volta do trecho da candidata.
RE_ANEXO_DEPOIS = re.compile(r"\s*,?\s*(?:d|n)[oa]s?\s+Anexos?\s+[A-Z]\b")                 # "art. 1º do Anexo B"
RE_COORD_DEPOIS = re.compile(r"\s*,?\s*e\s+[^;]{0,50}?\barts?\.\s*\d+\s*[º°o]?\s*,?\s*d[aeo]s?\s+"
                             r"(?:Lei|Decreto|Resolu|Instru|Circular|Delibera|Medida)")      # "art. 2º e ... art. 31 da Lei X"
RE_PARTE_ANTES = re.compile(r"(?:\bincisos?\b|§|\bpar[áa]grafo\b|\bal[íi]neas?\b|\bcaput\b)[^;.]{0,45}?\b[dn][oa]s?\s*$")
RE_INTERVALO = re.compile(r"\d+\s*[º°o]?\s+(?:a|ao|até)\s+\d+")
RE_LISTA = re.compile(r"\d+\s*[º°o]?\s*(?:,|\be\b)\s*\d+")


def mencoes(texto: str) -> list[list]:
    ocupado = [False] * len(texto)
    achadas = []
    for tipo, padrao in TIPOS:
        for m in re.finditer(padrao, texto):
            if any(ocupado[m.start():m.end()]):
                continue
            for k in range(m.start(), m.end()):
                ocupado[k] = True
            achadas.append([m.start(), m.end(), tipo])
    return sorted(achadas)


def remissoes_com_trechos(texto: str, norma_atual: str, artigo_atual: str) -> dict:
    """Mesma lógica de pl.remissoes_regex, guardando de onde cada remissão saiu."""
    t = pl.normalizar(texto)
    assert len(t) == len(texto), "a normalização mudou o tamanho do texto"
    achadas, consumidas = {}, set()
    for m in pl.RE_ART.finditer(t):
        pos, numeros = m.end(), []
        while True:
            n = pl.RE_NUM_ART.match(t, pos)
            if not n:
                break
            numeros.append((int(n.group(1)), n.group(2)))
            pos = pl.RE_QUALIF.match(t, n.end()).end()
            sep = pl.RE_SEP.match(t, pos)
            if not sep:
                break
            if sep.group(1) in ("a", "ao", "ate"):
                fim = pl.RE_NUM_ART.match(t, sep.end())
                ini_num = numeros[-1][0]
                if numeros[-1][1] is None and fim.group(2) is None and 0 < int(fim.group(1)) - ini_num < 50:
                    numeros += [(k, None) for k in range(ini_num + 1, int(fim.group(1)) + 1)]
                else:
                    numeros.append((int(fim.group(1)), fim.group(2)))
                pos = pl.RE_QUALIF.match(t, fim.end()).end()
                sep = pl.RE_SEP.match(t, pos)
                if not sep:
                    break
            pos = sep.end()
        if not numeros:
            continue
        norma, fim_trecho = norma_atual, pos
        liga = pl.RE_LIGA.match(t, pos)
        if liga and (nm := pl.RE_NORMA.match(t, liga.end())):
            norma, fim_trecho = pl.id_norma(nm), nm.end()
            consumidas.add(nm.span())
        elif liga and pl.RE_ANAFORA.match(t, liga.end()):
            continue
        for numero, letra in numeros:
            chave = (norma, f"{numero}" + (f"-{letra.upper()}" if letra else ""))
            achadas.setdefault(chave, []).append([m.start(), fim_trecho])
    for nm in pl.RE_NORMA.finditer(t):
        if nm.span() not in consumidas:
            achadas.setdefault((pl.id_norma(nm), ""), []).append(list(nm.span()))
    return {k: v for k, v in achadas.items()
            if k[0] is not None and not (k[0] == norma_atual and k[1] in ("", artigo_atual))}


def armadilhas(texto: str, ini: int, fim: int, norma_alvo: str, norma_atual: str) -> list[str]:
    """Códigos das armadilhas do trecho; a página traduz cada código numa dica."""
    trecho, depois, antes = texto[ini:fim], texto[fim:fim + 90], texto[max(0, ini - 70):ini]
    dicas = []
    if RE_ANEXO_DEPOIS.match(depois):
        dicas.append("anexo")
    if norma_alvo == norma_atual and RE_COORD_DEPOIS.match(depois):
        dicas.append("coordenacao")
    if RE_INTERVALO.search(trecho):
        dicas.append("intervalo")
    elif RE_LISTA.search(trecho):
        dicas.append("lista")
    if RE_PARTE_ANTES.search(antes):
        dicas.append("parte")
    return dicas


def recomendacao(dicas_por_trecho: list[list[str]]) -> str:
    """'sim' se algum trecho é remissão comum; 'verificar' se só há trechos ambíguos; 'nao' se todos caem em regra de exclusão."""
    def um(d):
        return "nao" if "anexo" in d else "verificar" if "coordenacao" in d else "sim"
    recs = {um(d) for d in dicas_por_trecho}
    return "sim" if "sim" in recs else "verificar" if "verificar" in recs else "nao"


def main() -> None:
    dados, saida = Path(sys.argv[1]), Path(sys.argv[2])
    piloto = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set()
    caminho = dados / "silver" / "dispositivos.jsonl"
    artigos = pl.ler_jsonl(caminho)
    nomes = {a["norma"]: a["nome_norma"] for a in artigos}
    out = []
    for a in artigos:
        rems = remissoes_com_trechos(a["texto"], a["norma"], a["artigo"])
        oficial = pl.remissoes_regex(a["texto"], a["norma"], a["artigo"])
        assert set(rems) == oficial, (a["id"], set(rems) ^ oficial)       # mesmas sugestões do pipeline
        candidatas = []
        for n, art in sorted(oficial, key=lambda k: (k[0] != a["norma"], k[0], int(re.sub(r"\D", "", k[1]) or 0), k[1])):
            trechos = [[i, f, armadilhas(a["texto"], i, f, n, a["norma"])] for i, f in rems[(n, art)]]
            cand = {"rem": f"{n}:{art}", "rec": recomendacao([t[2] for t in trechos]), "trechos": trechos}
            for i, f, dicas in trechos:          # coordenação: a norma do fim da frase é a leitura alternativa
                if "coordenacao" in dicas and (nm := pl.RE_NORMA.search(pl.normalizar(a["texto"][f:f + 120]))):
                    cand["alternativa"] = f"{pl.id_norma(nm)}:{art}"
            candidatas.append(cand)
        for nm in pl.RE_NORMA.finditer(pl.normalizar(a["texto"])):
            if (i := pl.id_norma(nm)) and i not in nomes:
                nomes[i] = re.sub(r"\s+", " ", a["texto"][nm.start():nm.end()])
        out.append({"id": a["id"], "norma": a["norma"], "artigo": a["artigo"], "piloto": a["id"] in piloto,
                    "sha": pl.sha12(a["texto"]), "texto": a["texto"], "mencoes": mencoes(a["texto"]),
                    "candidatas": candidatas})
    pacote = {"gerado_de": {"silver_sha": hashlib.sha256(caminho.read_bytes()).hexdigest()[:12],
                            "extrator": pl.EXTRATOR},
              "cabecalho": pl.CABECALHO_GABARITO, "normas": nomes, "artigos": out}
    saida.write_text(json.dumps(pacote, ensure_ascii=False), encoding="utf-8")
    print(f"{len(out)} artigos · {sum(len(x['candidatas']) for x in out)} candidatas · "
          f"{sum(len(x['mencoes']) for x in out)} menções · {saida.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
