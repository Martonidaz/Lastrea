"""Normalização de citações de dispositivos normativos para a métrica primária."""
import re
import unicodedata
from typing import NamedTuple


class Dispositivo(NamedTuple):
    norma: str | None
    artigo: str | None
    paragrafo: str | None      # número, "unico" ou "caput"
    inciso: str | None
    alinea: str | None


def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _preparar(citacao: str) -> str:
    return _sem_acento(citacao.lower()).replace("º", "o").replace("°", "o")


RE_NORMA = re.compile(r"\b(resolucao|res\.?|instrucao|icvm|rcvm)\s*(?:cvm\s*)?(?:n[o.]*\s*)?(\d+)")
# letra de artigo acrescido só com hífen COLADO: "5º-A", "10-A"; "art. 5º - a regra" não vira 5-A
RE_ARTIGO = re.compile(r"\bart(?:igo)?\.?\s*(\d+)\s*(?:o\b)?(?:-\s*([a-z])\b)?")
RE_ARTIGOS = re.compile(r"\barts\.?\s*((?:\d+\s*o?(?:-[a-z]\b)?\s*(?:,|\be\b)\s*)+\d+\s*o?(?:-[a-z]\b)?)")
RE_NUM_ARTIGO = re.compile(r"(\d+)\s*o?(?:-([a-z])\b)?")
RE_PARAGRAFO = re.compile(r"(?:§|paragrafo)\s*(unico|\d+)")
RE_CAPUT = re.compile(r"\bcaput\b")
RE_INCISO_EXPL = re.compile(r"\binc(?:iso)?s?\.?\s+([ivxlc]+)\b")     # "inciso IV", "inc. IV", em qualquer posição
RE_INCISO_VIRG = re.compile(r",\s*([ivxlc]+)\b(?!\s*/)")               # ", III" depois do artigo; não casa "c/c"
RE_ALINEA = re.compile(r"\balinea\s*[\"'“”‘’]?([a-z])\b")


def _norma(t: str) -> str | None:
    m = RE_NORMA.search(t)
    if not m:
        return None
    prefixo = "ICVM" if m.group(1) in ("instrucao", "icvm") else "RCVM"
    return f"{prefixo}{int(m.group(2))}"


def _artigo(numero: str, letra: str | None) -> str:
    return f"{int(numero)}" + (f"-{letra.upper()}" if letra else "")


def normalizar(citacao: str) -> Dispositivo:
    """'Resolução CVM nº 35, art. 5º, § 2º, inciso III' -> ('RCVM35', '5', '2', 'III', None).
    Aceita a ordem invertida ('inciso IV do art. 3º') e 'inc.'."""
    t = _preparar(citacao)
    artigo = RE_ARTIGO.search(t)
    paragrafo = RE_PARAGRAFO.search(t)
    inciso = RE_INCISO_EXPL.search(t) or (RE_INCISO_VIRG.search(t[artigo.end():]) if artigo else None)
    alinea = RE_ALINEA.search(t)
    if paragrafo:
        par = paragrafo.group(1) if paragrafo.group(1) == "unico" else str(int(paragrafo.group(1)))
    else:
        par = "caput" if RE_CAPUT.search(t) else None
    return Dispositivo(
        norma=_norma(t),
        artigo=_artigo(artigo.group(1), artigo.group(2)) if artigo else None,
        paragrafo=par,
        inciso=inciso.group(1).upper() if inciso else None,
        alinea=alinea.group(1) if alinea else None,
    )


def normalizar_varios(citacao: str) -> list[Dispositivo]:
    """'arts. 5º e 6º' (ou '5º, 6º e 7º') vira um Dispositivo por artigo; o resto, um só."""
    t = _preparar(citacao)
    plural = RE_ARTIGOS.search(t)
    if not plural:
        return [normalizar(citacao)]
    norma = _norma(t)
    return [Dispositivo(norma, _artigo(n, letra), None, None, None)
            for n, letra in RE_NUM_ARTIGO.findall(plural.group(1))]


def confere(citado: Dispositivo, referencia: Dispositivo) -> bool:
    """Acerto estrito: igual em todo nível que a REFERÊNCIA especifica.
    Exceção declarada: referência ao caput aceita citação do artigo sem parágrafo."""
    for nivel in Dispositivo._fields:
        esperado = getattr(referencia, nivel)
        obtido = getattr(citado, nivel)
        if nivel == "paragrafo" and esperado == "caput" and obtido is None:
            continue
        if esperado is not None and obtido != esperado:
            return False
    return True


def acerto_fundamentacao(citados: list[str], referencias: list[str]) -> int:
    """1 se TODO dispositivo de referência é coberto por algum citado (estrato B: dois ou mais)."""
    cit = [d for c in citados for d in normalizar_varios(c)]
    refs = [d for r in referencias for d in normalizar_varios(r)]
    return int(all(any(confere(c, r) for c in cit) for r in refs))
