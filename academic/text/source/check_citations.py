"""Confere citações × referências no content.txt: toda citação tem referência e toda referência é citada.
Chave de comparação: (primeiro sobrenome ou entidade, ano com letra)."""

import re
import sys
import unicodedata
from pathlib import Path

txt = Path(sys.argv[1] if len(sys.argv) > 1 else "content.txt").read_text(encoding="utf-8")
corpo, refs = txt.split("@secao-ref", 1)
corpo = re.sub(r"(?m)^#.*$", "", corpo)
corpo = re.sub(r"\{\{|\}\}|\*|~|\^", "", corpo)
LETRA = r"[^\W\d_]"


def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^A-Z0-9]", "", s.upper())


chaves_ref = {}
for bloco in refs.split("@ref")[1:]:
    linha = re.sub(r"\{\{|\}\}|\*", "", " ".join(bloco.split()))
    autor = re.sub(r"\s*\([^)]*\)$", "", re.match(r"(.+?)[,.]", linha).group(1))  # "CVM (Brasil)" -> "CVM"
    sem_acesso = re.split(r"\. (?:Disponível em|DOI):", linha)[0]
    sem_acesso = re.sub(r"Publicado originalmente em \d{4}\.?", "", sem_acesso)
    sem_acesso = re.sub(r"\bv\. \d+", "", sem_acesso)  # volume de série (LNCS v. 1973)
    ano = re.findall(r"\b(1[89]\d\d|20\d\d)([a-z]?)\b", sem_acesso)[-1]
    chaves_ref[(norm(autor), "".join(ano))] = linha[:70]

cit = set()
# entre parênteses: (A; B; C, 2020), (A et al., 2020), (CVM, 2021c, 2026), (A, 2020; B et al., 2021), (A, [2024?])
for m in re.finditer(r"\(([^()]*\d{4}[a-z]?[^()]*)\)", corpo):
    for c in re.finditer(
        rf"((?:[^\W_]|[ \-])+?)(?: et al\.)?(?:; (?:{LETRA}|[ \-])+?)*, ((?:\[?\d{{4}}[a-z]?\??\]?(?:, )?)+)",
        m.group(1),
    ):
        if c.group(1).strip().isupper():
            for ano in re.findall(r"\d{4}[a-z]?", c.group(2)):
                cit.add((norm(c.group(1).strip()), ano))
# no texto: Autor (2020), Autor et al. (2020), Autor e Autor (2020), Autor, Autor e Autor (2020)
for m in re.finditer(
    rf"\b([A-Z]{LETRA}+(?:-[A-Z]{LETRA}+)?)(?: et al\.|(?:, [A-Z]{LETRA}+)* e [A-Z]{LETRA}+(?:-[A-Z]{LETRA}+)?)? \((\d{{4}}[a-z]?)",
    corpo,
):
    cit.add((norm(m.group(1)), m.group(2)))

sem_ref = sorted(c for c in cit if c not in chaves_ref)
nao_citadas = sorted(k for k in chaves_ref if k not in cit)
print(f"{len(cit)} citações distintas · {len(chaves_ref)} referências")
print("CITADAS SEM REFERÊNCIA:", sem_ref or "nenhuma")
print("REFERÊNCIAS NÃO CITADAS:", nao_citadas or "nenhuma")
sys.exit(1 if sem_ref or nao_citadas else 0)  # o verify.py (lastrea/tests/test_text.py) depende disto
