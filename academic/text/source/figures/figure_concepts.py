"""As figuras de conceito do TCC 17, Figuras 1, 2 e 5 (pedido do Daniel em 29/10/2026): cada uma desenha um mecanismo que o texto
descreve só em palavras.

  concept_search.png     seção 2.2: as duas buscas (BM25 e bge-m3) e a fusão pela posição (Equação 1), com os números
                     reais de uma pergunta do gabarito (p040), tirados de lastrea/frozen_experiment/dados/bronze/buscas.jsonl;
  concept_quality.png seção 2.4: restrições declarativas sobre um lote, quarentena, reconciliação e a citação como
                     chave estrangeira;
  concept_answer.png  seção 3.2: a resposta gulosa e as cinco amostras, da pergunta à entrega ou ao "Não encontrei",
                     com os valores reais de uma pergunta (p016), tirados de lastrea/frozen_experiment/dados/bronze/respostas.jsonl.

O mesmo padrão do figure_graphs.py: letra de 12 pt NA PÁGINA (cada figura é desenhada no tamanho em que entra, até
16,0 cm de largura), tons de cinza, TeX Gyre Termes, posições fixas (o `neato` só traça as setas).
Uso: python figure_concepts.py   (grava .png a 600 dpi e .pdf, e confere os números contra os dados congelados)."""

import json
import subprocess
from pathlib import Path

from lastrea import paths  # noqa: E402

AQUI = Path(__file__).resolve().parent
DADOS = paths.EXPERIMENTO / "dados"
LARGURA_UTIL_CM = 16.0
FONTE = "TeX Gyre Termes"
CABECALHO = f"""  graph [splines=true, outputorder=edgesfirst, pad=0.03];
  node  [shape=box, style="rounded,filled", fillcolor="#f2f2f2", color="#262626", penwidth=0.8,
         fontname="{FONTE}", fontsize=12, height=0.4, margin="0.05,0.03"];
  edge  [color="#262626", penwidth=0.8, arrowsize=0.6, fontname="{FONTE}", fontsize=12];"""
SEM_BORDA = 'shape=plaintext, style="", margin=0'
PONTO = "shape=point, width=0, height=0"


def busca_real(pid: str) -> dict:
    """As listas que o experimento gravou para a pergunta (a última busca registrada dela)."""
    linhas = [
        json.loads(linha)
        for linha in (DADOS / "bronze" / "buscas.jsonl").read_text(encoding="utf-8").splitlines()
        if linha
    ]
    return [r for r in linhas if r["pergunta_id"] == pid][-1]


def respostas_reais(pid: str) -> list[dict]:
    """A gulosa (amostra −1) e as cinco amostras da execução com a base, na ordem."""
    linhas = [
        json.loads(linha)
        for linha in (DADOS / "bronze" / "respostas.jsonl").read_text(encoding="utf-8").splitlines()
        if linha
    ]
    rag = {r["amostra"]: r for r in linhas if r["pergunta_id"] == pid and r["execucao"] == "rag"}
    return [json.loads(rag[a]["conteudo"]) for a in sorted(rag)]


# ---------------------------------------------------------------- 2.2: as duas buscas e a fusão
NOMES = {
    "B3-TD:s01": "Tarifas (B3)",
    "B3-TD:s02": "Taxa de custódia (B3)",
    "TD:s14.2": "Como resgatar",
    "TD:s07.1": "Títulos disponíveis (1/2)",
    "TD:s07.2": "Títulos disponíveis (2/2)",
    "TD:s10.3": "Limites de aplicação",
    "TD:s11": "Como investir",
}
EVIDENCIA = "TD:s07.2"  # a unidade que responde à p040 ("6 meses"), segundo o gabarito


def tabela(titulo: str, linhas: list[tuple], destaque: str, colunas: int = 2) -> str:
    """Um rótulo HTML do Graphviz: título e uma linha por trecho; a evidência em negrito, com fundo cinza."""
    corpo = []
    for celulas, chave in linhas:
        fundo = ' BGCOLOR="#d9d9d9"' if chave == destaque else ""
        tds = "".join(
            f'<TD{fundo} ALIGN="{"RIGHT" if i == 0 else "LEFT"}">{"<B>" + c + "</B>" if chave == destaque else c}</TD>'
            for i, c in enumerate(celulas)
        )
        corpo.append(f"<TR>{tds}</TR>")
    return (
        f'<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="1">'
        f'<TR><TD COLSPAN="{colunas}"><I>{titulo}</I></TD></TR>{"".join(corpo)}</TABLE>>'
    )


def figura_busca() -> str:
    r = busca_real("p040")
    lex, den = r["bm25"], r["densa"]
    nota = {d: sum(1 / (60 + lista.index(d) + 1) for lista in (lex, den) if d in lista) for d in set(lex) | set(den)}
    fusao = sorted(nota, key=lambda d: (-nota[d], d))
    assert fusao[:5] == r["hibrida"][:5], "a fusão refeita aqui tem de ser a que o experimento gravou"
    assert lex.index(EVIDENCIA) + 1 == 6 and den.index(EVIDENCIA) + 1 == 1 and fusao.index(EVIDENCIA) + 1 == 3
    lin_lex = [((f"{i}.", NOMES[d]), d) for i, d in enumerate(lex[:6], 1)]
    lin_den = [((f"{i}.", NOMES[d]), d) for i, d in enumerate(den[:6], 1)]
    lin_rrf = []
    for i, d in enumerate(fusao[:5], 1):
        pl, pd = lex.index(d) + 1, den.index(d) + 1
        conta = f"1/(60+{pl}) + 1/(60+{pd}) = {nota[d]:.5f}".replace(".", ",")
        lin_rrf.append(((f"{i}.", NOMES[d], conta), d))
    return f"""digraph busca {{
{CABECALHO}
  pergunta [label="“Com que periodicidade o Tesouro Prefixado\ncom juros semestrais paga juros?” (resposta: 6 meses)",
            fillcolor="#ffffff", pos="3.10,4.45!"];
  lex [label={tabela("Busca lexical (BM25):<BR/>termos em comum, pesados pela raridade", lin_lex, EVIDENCIA)},
       width=2.95, pos="1.50,3.05!"];
  den [label={tabela("Busca densa (bge-m3):<BR/>cosseno entre os vetores", lin_den, EVIDENCIA)},
       width=2.95, pos="4.70,3.05!"];
  rrf [label={tabela("Fusão pela posição (Equação 1, k = 60): os 5 primeiros vão ao modelo", lin_rrf, EVIDENCIA, 3)},
       width=5.6, pos="3.10,0.95!"];
  n1 [label="a evidência em 6º:\nfora dos 5 primeiros", {SEM_BORDA}, pos="0.75,1.92!"];
  n2 [label="a evidência em 1º", {SEM_BORDA}, pos="5.45,1.92!"];
  pergunta -> lex; pergunta -> den; lex -> rrf; den -> rrf;
}}"""


# ---------------------------------------------------------------- 2.4: restrições, quarentena e reconciliação
def figura_qualidade() -> str:
    return f"""digraph qualidade {{
{CABECALHO}
  lote  [label="Lote de\\nentrada\\n(n registros)", fillcolor="#ffffff", width=1.0, pos="0.55,1.55!"];
  regras [label=<<TABLE BORDER="0" CELLSPACING="0" CELLPADDING="2">
    <TR><TD><I>Restrições declarativas,</I></TD></TR><TR><TD><I>antes da publicação</I></TD></TR>
    <TR><TD ALIGN="LEFT">• exatidão: o valor confere?</TD></TR>
    <TR><TD ALIGN="LEFT">• completude: falta algo?</TD></TR>
    <TR><TD ALIGN="LEFT">• integridade referencial:</TD></TR>
    <TR><TD ALIGN="LEFT">   a chave aponta para algo que existe?</TD></TR></TABLE>>,
    penwidth=1.6, width=2.55, pos="2.60,1.55!"];
  pub  [label="Publicado\\n(p registros)", fillcolor="#ffffff", width=1.5, pos="5.25,2.20!"];
  quar [label="Quarentena (q registros,\\ncada um com o motivo)", fillcolor="#d9d9d9", width=1.95, pos="5.25,0.90!"];
  rec  [label="Reconciliação: n = p + q (nada some sem aviso)", {SEM_BORDA}, pos="3.10,0.48!"];
  lote -> regras [label="n"];
  regras -> pub [label="aprovado: p"];
  regras -> quar [label="reprovado: q"];

  fk [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3">
    <TR><TD COLSPAN="2"><I>Resposta</I></TD></TR>
    <TR><TD>valor</TD><TD>0,20%</TD></TR>
    <TR><TD>citação</TD><TD PORT="c" BGCOLOR="#d9d9d9">T3</TD></TR></TABLE>>,
    shape=plaintext, style="", pos="1.05,-0.22!"];
  pk [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3">
    <TR><TD COLSPAN="2"><I>Trechos do contexto</I></TD></TR>
    <TR><TD>T1</TD><TD>…</TD></TR><TR><TD>T2</TD><TD>…</TD></TR>
    <TR><TD PORT="t" BGCOLOR="#d9d9d9">T3</TD><TD>“… taxa de 0,20% ao ano …”</TD></TR></TABLE>>,
    shape=plaintext, style="", pos="4.35,-0.22!"];
  nota [label="a citação é uma chave estrangeira:\\nse T3 não existisse, a resposta seria reprovada",
        {SEM_BORDA}, pos="3.10,-1.02!"];
  fk:c -> pk:t [label=" aponta para"];
}}"""


# ---------------------------------------------------------------- 3.2: a gulosa e as amostras
def figura_resposta() -> str:
    resp = respostas_reais("p016")
    gulosa, amostras = resp[0], resp[1:]
    assert len(amostras) == 5 and gulosa["resposta"] == "0,20%" and gulosa["citacao"] == "T3"
    iguais = sum(a["resposta"] == gulosa["resposta"] for a in amostras)
    assert iguais == 5
    caixas = "\n".join(
        f'  a{i} [label="{a["resposta"]}", fillcolor="#ffffff", width=0.58, pos="{1.20 + 0.62 * i:.2f},0.70!"];'
        for i, a in enumerate(amostras)
    )
    juntar = " ".join(f"a{i} -> c [arrowhead=none];" for i in range(5))
    s_txt = str(iguais / 5).replace(".", ",")
    # Compacta (29/10): os quatro passos descem pelo meio; as saídas ficam à direita. Cabe abaixo do fluxograma.
    return f"""digraph resposta {{
{CABECALHO}
  p    [label="Pergunta e\\n5 trechos\\n(T1 a T5)", fillcolor="#ffffff", width=0.85, pos="0.43,2.52!"];
  g    [label="1. Gulosa, temperatura 0 (sempre a palavra\\nmais provável): “0,20%”, cita T3;\\na única que pode ser entregue",
        penwidth=1.6, width=2.9, pos="2.45,2.52!"];
  v    [label="2. Validação da gulosa: V1 formato,\\nV2 o trecho T3 existe, V3 “0,20%” está em T3", width=2.9, pos="2.45,1.72!"];
  am   [label="3. Cinco amostras, temperatura 0,7, uma semente cada:\\nsó conferem a gulosa; nunca são entregues", {SEM_BORDA}, pos="2.45,1.16!"];
{caixas}
  c    [label="4. Consistência: {iguais} de 5 repetem “0,20%”:\\ns(x) = {s_txt} ≥ τ = 0,4", width=2.9, pos="2.45,0.04!"];
  ok   [label="Entrega a gulosa:\\n“0,20%”, com a fonte", shape=ellipse, fillcolor="#ffffff", width=1.6, pos="5.15,-0.20!"];
  nao  [label="“Não encontrei”\\n(o motivo fica\\nno registro)", shape=ellipse, fillcolor="#d9d9d9", width=1.4, pos="5.30,1.72!"];
  q1 [{PONTO}, pos="4.20,0.16!"];
  r1 [label="respondeu", {SEM_BORDA}, pos="1.97,2.07!"];   r2 [label="aprovada", {SEM_BORDA}, pos="2.00,1.43!"];
  r3 [label="não consta", {SEM_BORDA}, pos="4.30,2.40!"];  r4 [label="reprovada", {SEM_BORDA}, pos="4.27,1.56!"];
  r5 [label="não", {SEM_BORDA}, pos="4.38,0.48!"];        r6 [label="sim", {SEM_BORDA}, pos="4.08,-0.29!"];
  p -> g;
  g -> v;
  v -> am;
  {juntar}
  c -> ok;
  g -> nao;
  v -> nao;
  c -> q1 [arrowhead=none];  q1 -> nao;
}}"""


def gerar(nome: str, fonte_dot: str) -> float:
    for fmt, extra in (("png", ["-Gdpi=600"]), ("pdf", [])):
        r = subprocess.run(
            ["neato", f"-T{fmt}", *extra, "-o", str(AQUI / f"{nome}.{fmt}")],
            input=fonte_dot.encode("utf-8"),
            capture_output=True,
        )
        if r.returncode:
            raise SystemExit(r.stderr.decode())
    largura = int((AQUI / f"{nome}.png").read_bytes()[16:20].hex(), 16) / 600 * 2.54
    assert largura <= LARGURA_UTIL_CM, f"{nome} tem {largura:.2f} cm: passa da largura útil da página"
    print(f"ok: {nome} ({largura:.2f} cm de largura)")
    return largura


if __name__ == "__main__":
    gerar("conceito_busca", figura_busca())
    gerar("conceito_qualidade", figura_qualidade())
    gerar("conceito_resposta", figura_resposta())
