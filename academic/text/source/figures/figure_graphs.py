"""Figuras 3 e 4 do TCC 17 (1 e 2 no TCC 16), mais simples que a antiga Figura 1 (pedido do Daniel em 24/10/2026):
  fig1.png: a visão geral da Lastrea como grafo (os dados em cima, a resposta no meio, o laboratório embaixo);
  fig2.png: o fluxograma de uma pergunta, do texto da pergunta até a entrega ou o "Não encontrei".
Os nomes dos arquivos ficaram os de antes; o número de cada figura no texto está no content.txt. As figuras 1, 2 e 5
do TCC 17 são as de conceito (figure_concepts.py), e a 6, a de risco e cobertura (figure3.py, fig3.png).
Em 29/10, as alturas foram comprimidas (as posições verticais × 0,79 na visão geral e × 0,87 no fluxograma) para o
texto caber nas 25 páginas com as figuras novas; a letra continua em 12 pt.

Padrão: letra de 12 pt NA PÁGINA, como o corpo do texto. Por isso cada figura é desenhada no tamanho em que entra
(no máximo 16,0 cm = 6,3 pol, a largura útil da página) e o content.txt a insere com a largura natural dela
(o build.py não reduz nem amplia). Tons de cinza (imprime em P&B), fonte TeX Gyre Termes (o desenho da Times).
Cada caixa tem a posição fixada à mão (pos="x,y!", em polegadas); o `neato`, do Graphviz, só traça as setas.
Uso: python figure_graphs.py -> fig1/fig2 .png (600 dpi) e .pdf, e imprime a largura de cada uma em cm."""

import subprocess
from pathlib import Path

AQUI = Path(__file__).resolve().parent
LARGURA_UTIL_CM = 16.0
CABECALHO = """  graph [splines=true, outputorder=edgesfirst, pad=0.03];
  node  [shape=box, style="rounded,filled", fillcolor="#f2f2f2", color="#262626", penwidth=0.8,
         fontname="TeX Gyre Termes", fontsize=12, height=0.4, margin="0.05,0.03"];
  edge  [color="#262626", penwidth=0.8, arrowsize=0.6, fontname="TeX Gyre Termes", fontsize=12];"""
TITULO = 'shape=plaintext, style="", fontname="TeX Gyre Termes Italic", fontsize=12, margin=0'
PONTO = "shape=point, width=0, height=0"

# Visão geral: três faixas. Em cima, o pipeline que constrói a base (fontes -> ... -> Gold). No meio, o caminho de
# uma pergunta (Pergunta -> busca na Serving -> LLM -> controles -> entrega ou "Não encontrei"). Embaixo, tracejado,
# o laboratório que mediu tudo e devolveu ao artefato um único valor, o limiar τ. As colunas ficam a 1,25 pol uma da
# outra (x = 0,55; 1,80; 3,05; 4,30; 5,55), para as cinco caixas de cada faixa caberem nos 6,3 pol da página.
VISAO_GERAL = f"""digraph visao {{
{CABECALHO}
  t1 [label="Construção da base", {TITULO}, pos="0.66,2.41!"];
  fontes  [label="4 fontes\\npúblicas", fillcolor="#ffffff", width=1.05, pos="0.55,1.94!"];
  landing [label="Landing\\narquivos\\nsalvos", width=1.05, pos="1.80,1.94!"];
  bronze  [label="Bronze\\nmanifesto e\\nSHA-256", width=1.05, pos="3.05,1.94!"];
  silver  [label="Silver\\n112\\nunidades", width=1.05, pos="4.30,1.94!"];
  gold    [label="Gold\\n110\\npublicadas", width=1.05, pos="5.55,1.94!"];
  quar    [label="2 em\\nquarentena", fillcolor="#d9d9d9", width=1.05, pos="5.55,2.69!"];

  t2 [label="Resposta a uma pergunta", {TITULO}, pos="0.86,1.29!"];
  pergunta [label="Pergunta", shape=ellipse, fillcolor="#ffffff", width=1.05, pos="0.55,0.77!"];
  serving  [label="Serving\\nbusca\\nhíbrida", width=1.05, pos="1.80,0.77!"];
  llm      [label="LLM local\\nQwen2.5-3B", width=1.05, pos="3.05,0.77!"];
  ctrl     [label="Controles\\nV1 a V3\\ne C", penwidth=1.6, width=1.05, pos="4.30,0.77!"];
  ok       [label="Resposta\\ncom citação", shape=ellipse, fillcolor="#ffffff", width=1.1, pos="5.55,1.05!"];
  nao      [label="“Não\\nencontrei”", shape=ellipse, fillcolor="#d9d9d9", width=1.1, pos="5.55,0.48!"];

  t3  [label="Laboratório de avaliação", {TITULO}, pos="0.88,0.10!"];
  gab [label="Gabarito\\n106 perguntas", fillcolor="#ffffff", style="rounded,dashed,filled", width=1.25, pos="1.80,-0.32!"];
  ava [label="Avaliação\\nprecisão e revocação", fillcolor="#ffffff", style="rounded,dashed,filled", width=1.75, pos="3.50,-0.32!"];

  c1 [{PONTO}, pos="5.55,1.48!"];  c2 [{PONTO}, pos="1.80,1.48!"];
  fontes -> landing -> bronze -> silver -> gold;
  gold -> quar [style=dashed];
  gold -> c1 [arrowhead=none];  c1 -> c2 [arrowhead=none, label="índices"];  c2 -> serving;
  pergunta -> serving -> llm -> ctrl;
  ctrl -> ok;
  ctrl -> nao;
  gab -> ava [style=dashed];
  ava -> ctrl [style=dashed, label="τ "];
}}"""

# Fluxograma: a pergunta entra em cima (na horizontal) e desce pelas três decisões. Cada "não" vai para o mesmo
# "Não encontrei", à esquerda; à direita, uma nota diz o que cada decisão confere.
SIM = 'shape=plaintext, style="", margin=0'
NOTA = 'shape=note, style="filled", fillcolor="#ffffff", color="#7f7f7f", margin="0.06,0.03"'
DECISAO = 'shape=diamond, style="filled", fillcolor="#ffffff", margin="0.01,0.01", width=1.75, height=0.8'
FLUXO = f"""digraph fluxo {{
{CABECALHO}
  pergunta [label="Pergunta", shape=ellipse, fillcolor="#ffffff", width=1.0, pos="0.52,3.35!"];
  busca    [label="Busca híbrida\\n(5 trechos)", pos="1.95,3.35!"];
  ler      [label="O LLM lê e\\nresponde", pos="3.30,3.35!"];

  d0 [label="O modelo\\nrespondeu?", {DECISAO}, pos="3.30,2.44!"];
  d1 [label="Validação\\nV1 a V3", {DECISAO}, penwidth=1.6, pos="3.30,1.44!"];
  d2 [label="Consistência\\nC", {DECISAO}, pos="3.30,0.43!"];
  entrega [label="Entrega a resposta\\ncom a citação", shape=ellipse, fillcolor="#ffffff", width=1.9, pos="3.30,-0.39!"];
  nao [label="“Não encontrei”\\n(o motivo fica\\nno registro)", shape=ellipse, fillcolor="#d9d9d9", width=1.55, pos="0.90,1.44!"];

  n0 [label="Pode dizer que\\no assunto não consta", {NOTA}, pos="5.30,2.44!"];
  n1 [label="V1: formato do valor\\lV2: trecho citado existe\\lV3: valor está no trecho\\l", {NOTA}, pos="5.30,1.44!"];
  n2 [label="≥ 2 de 5 amostras\\lrepetem o valor\\l(s ≥ τ = 0,4)\\l", {NOTA}, width=1.8, pos="5.30,0.43!"];

  pergunta -> busca -> ler -> d0;
  s0 [label="sim", {SIM}, pos="3.52,1.95!"];  s1 [label="sim", {SIM}, pos="3.52,0.95!"];
  s2 [label="sim", {SIM}, pos="3.52,-0.03!"];
  d0 -> d1;  d1 -> d2;  d2 -> entrega;
  d0 -> nao [label="não "];
  d1 -> nao [label="não"];
  d2 -> nao [label="não "];
  edge [style=dotted, arrowhead=none, color="#7f7f7f"];
  d0 -> n0; d1 -> n1; d2 -> n2;
}}"""


def gerar(nome: str, fonte_dot: str) -> None:
    for fmt, extra in (("png", ["-Gdpi=600"]), ("pdf", [])):
        subprocess.run(
            ["neato", f"-T{fmt}", *extra, "-o", str(AQUI / f"{nome}.{fmt}")],
            input=fonte_dot.encode("utf-8"),
            check=True,
            stderr=subprocess.DEVNULL,
        )
    largura = int((AQUI / f"{nome}.png").read_bytes()[16:20].hex(), 16) / 600 * 2.54  # largura do PNG (IHDR)
    assert largura <= LARGURA_UTIL_CM, f"{nome} tem {largura:.2f} cm: passa da largura útil da página"
    print(f"ok: {nome} ({largura:.2f} cm de largura; use esse valor no content.txt para a letra ficar em 12 pt)")


if __name__ == "__main__":
    gerar("fig1", VISAO_GERAL)
    gerar("fig2", FLUXO)
