"""O texto do TCC (academic/text/source), sem gerar o .docx (academic/docs/21, M16): em menos de 2 s, confere o que costuma quebrar
quando se edita o content.txt à mão.

1. citações: toda citação tem referência e toda referência é citada (o check_citations.py sai com 1 se não);
2. marcação: cada bloco começa com uma marca que o build.py conhece; as seções são "1." a "5." (o padrão do TCC 7);
3. figuras: o arquivo de cada @figura existe e cabe na largura útil (16 cm); as figuras e tabelas são numeradas em
   sequência (1, 2, 3...), cada tipo por si;
4. glossário: o glossary.txt é o que o glossary_source.py gera hoje (ninguém editou o gerado à mão);
5. a Figura 5 do TCC 20 (Figura 8 do TCC 19; o arquivo fig3.png): os pontos do figure3.py são as consistências e os acertos das respostas validadas do teste."""

import ast
import json
import re
import subprocess
import sys

from lastrea import paths

RAIZ = paths.RAIZ  # a raiz do repositório (lastrea.paths, doc 38)
FONTE = paths.ACADEMICO / "text" / "source"
sys.dont_write_bytecode = True
texto = (FONTE / "content.txt").read_text(encoding="utf-8")

r = subprocess.run(
    [sys.executable, str(FONTE / "check_citations.py"), str(FONTE / "content.txt")], capture_output=True, text=True
)
assert r.returncode == 0, r.stdout
print("citações:", r.stdout.splitlines()[0])

marcas_conhecidas = set(re.findall(r'tipo (?:==|in) \(?"([a-z-]+)"', (FONTE / "build.py").read_text(encoding="utf-8")))
marcas_conhecidas |= set(
    re.findall(
        r'"([a-z-]+)"', " ".join(re.findall(r"tipo in \(([^)]*)\)", (FONTE / "build.py").read_text(encoding="utf-8")))
    )
)
usadas = set(re.findall(r"(?m)^@([a-z-]+)\s*$", texto))
assert usadas <= marcas_conhecidas, f"marcas que o build.py não conhece: {usadas - marcas_conhecidas}"
secoes = re.findall(r"(?m)^@secao(?:-nova-pagina)?\n(\d+)\. ", texto)
assert secoes == ["1", "2", "3", "4", "5"], secoes
print(f"marcação: {len(usadas)} marcas conhecidas; seções 1. a 5.")

figuras = re.findall(r"(?m)^@figura\n(\d+) \| [^|]+\| (\S+) \| ([\d.]+) \|", texto)
assert [int(n) for n, _, _ in figuras] == list(range(1, len(figuras) + 1)), figuras
for n, arquivo, largura in figuras:
    assert (FONTE / "figures" / arquivo).exists(), f"Figura {n}: {arquivo} não existe"
    assert float(largura) <= 16.0, f"Figura {n}: {largura} cm passa da largura útil"
for tipo in ("tabela", "quadro"):
    nums = [int(n) for n in re.findall(rf"(?m)^@tabela\n{tipo} \| (\d+) \|", texto)]
    assert nums == list(range(1, len(nums) + 1)), (tipo, nums)
print(f"figuras: {len(figuras)}, com arquivo e largura ok; tabelas e quadros numerados em sequência")

import glossary_source as glossario_fonte  # noqa: E402

assert (FONTE / "glossary.txt").read_text(encoding="utf-8") == glossario_fonte.gerar(), (
    "o glossary.txt não é o que o glossary_source.py gera: rode python glossary_source.py (em academic/text/source)"
)
print(f"glossário: {len(glossario_fonte.TERMOS)} termos, igual ao gerado")

# o dicionário TESTE do figure3.py, lido pela árvore sintática (não depende de como o código está formatado)
fig3 = ast.parse((FONTE / "figures" / "figure3.py").read_text(encoding="utf-8"))
TESTE_FIG3 = next(
    ast.literal_eval(no.value)
    for no in fig3.body
    if isinstance(no, ast.Assign) and any(isinstance(a, ast.Name) and a.id == "TESTE" for a in no.targets)
)
teste = {pid: s for pid, (s, _) in TESTE_FIG3.items()}
lin = json.loads((paths.PACOTE / "lineage" / "lineage.json").read_text(encoding="utf-8"))
validadas = {q["id"]: q for q in lin["perguntas"] if q["conjunto"] == "teste" and q["decisao"]["entrega"]["G1"]}
assert set(teste) == set(validadas), set(teste) ^ set(validadas)
for pid, s in teste.items():
    assert float(s) == validadas[pid]["consistencia"]["s"], pid
erradas = [pid for pid, (_, errada) in TESTE_FIG3.items() if errada == 1]
assert len(erradas) == sum(not q["decisao"]["acerto"]["G1"] for q in validadas.values()) == 16
print("Figura 5 (fig3.png): as 41 validadas do teste, 16 erradas, com a consistência da linhagem")
print("tudo ok")
