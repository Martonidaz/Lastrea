"""Autoteste do pipeline e da avaliação, sem LLM: um modelo FALSO devolve saídas com
alucinações plantadas, e conferimos se cada regra de CQ barra exatamente o que deve.
Percorre as camadas na ordem do dado (landing -> bronze -> silver -> gold -> serving) e o laboratório.
Rode: python test_grafo.py   (termina com 'tudo ok'; qualquer falha para com AssertionError)"""
import json
import os
import re
import tempfile
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import avaliar as av
import pipeline as pl


def recusa(acao) -> bool:
    """True se a ação parar com SystemExit (é assim que o pipeline se recusa a seguir)."""
    try:
        acao()
    except SystemExit:
        return True
    return False


# ---------- funções da silver: limpeza, divisão em artigos, conferência de sequência ----------
paginas = ["RESOLUÇÃO CVM Nº 50\nPágina 1 de 2\nArt. 1º Primeiro artigo, que regula-\nmenta algo.\nArt. 2º Segundo, conforme a\n"
           "Seção II do Capítulo IV.\nCAPÍTULO II – DISPOSIÇÕES FINAIS\nSeção I – Das Pessoas de que Tratam os Incisos I a III do art. 3º",
           "RESOLUÇÃO CVM Nº 50\nPágina 2 de 2\nArt. 3º Terceiro (Redação dada pela Resolução CVM nº 245, de 2026).\n"
           "I – inciso alterado;\n• Inciso I com redação dada pela Resolução CVM nº 179, de 14 de fevereiro de 2023.\n"
           "Assinado eletronicamente por FULANO DE TAL\nANEXO A\nArt. 1º do anexo"]
texto = pl.limpar(paginas)
assert "Página" not in texto and "RESOLUÇÃO CVM" not in texto, texto          # cabeçalho/rodapé saem
assert "regulamenta" in texto                                                      # hifenização desfeita
arts = pl.dividir_artigos(texto, "RCVM50", "Resolução CVM nº 50")
assert [a["id"] for a in arts] == ["RCVM50-art1", "RCVM50-art2", "RCVM50-art3"]   # anexo fica de fora
assert arts[1]["texto"] == "Art. 2º Segundo, conforme a Seção II do Capítulo IV."   # título sai; remissão a seção fica
assert "Redação dada" not in arts[2]["texto"] and "•" not in arts[2]["texto"]           # as duas formas de nota
assert arts[2]["alterado_por"] == ["RCVM179", "RCVM245"]                                    # viram metadado
assert "Assinado" not in arts[2]["texto"] and arts[2]["texto"].endswith("I – inciso alterado;")   # assinatura fora
assert arts[0]["alterado_por"] == []
assert pl.conferir_sequencia(arts) == []
assert pl.conferir_sequencia([{"id": "X-art1", "norma": "X", "artigo": "1"}, {"id": "X-art3", "norma": "X", "artigo": "3"},
                              {"id": "X-art3", "norma": "X", "artigo": "3"}]) == \
    ["sequência quebrada: art. 1 -> art. 3 (X)", "repetido: X-art3", "sequência quebrada: art. 3 -> art. 3 (X)"]
print("funções da silver ok")


# ---------- PDF: a redação revogada, que o consolidado mantém tachada, fica fora ----------
def pdf_com_tachado(caminho: Path) -> None:
    plt.rcParams["pdf.fonttype"] = 42                     # fonte TrueType: o texto do PDF continua extraível
    fig = plt.figure(figsize=(6, 1.6), dpi=72)            # 72 dpi: as coordenadas já saem em pontos
    velho = fig.text(0.05, 0.62, "Art. 1º Redação antiga, revogada pelo art. 9º.", fontsize=11)
    fig.text(0.05, 0.30, "Art. 1º Redação nova, conforme o art. 2º.", fontsize=11)
    fig.canvas.draw()
    caixa = velho.get_window_extent().transformed(fig.transFigure.inverted())
    meio = (caixa.y0 + caixa.y1) / 2                      # o risco corta a linha na altura do meio
    fig.add_artist(Rectangle((caixa.x0, meio - 0.004), caixa.width, 0.008, transform=fig.transFigure, color="black"))
    fig.savefig(caminho)
    plt.close(fig)


with tempfile.TemporaryDirectory() as tmp_pdf:
    d_pdf = Path(tmp_pdf)
    pdf = pl.pasta(d_pdf, "landing") / "norma.pdf"
    pdf_com_tachado(pdf)
    lido = "".join(pl.ler_paginas(pdf))
    assert "Redação nova" in lido and "revogada" not in lido, lido
    assert pl.ingerir(pdf, "RCVM1", "Resolução CVM nº 1", "https://exemplo", "2026-10-10", d_pdf)["extrator"] == pl.EXTRATOR
    assert pl.ingerir(pdf, "RCVM1", "Resolução CVM nº 1", "https://exemplo", "2026-10-10", d_pdf) is None
    so_vigente = [a["texto"] for a in pl.construir_silver(d_pdf)[0]]
    assert so_vigente == ["Art. 1º Redação nova, conforme o art. 2º."], so_vigente   # sem artigo repetido
    original, pl.EXTRATOR = pl.EXTRATOR, "extrator-de-teste"                         # outro jeito de ler o PDF:
    try:                                                                             # entra como nova versão
        assert pl.ingerir(pdf, "RCVM1", "Resolução CVM nº 1", "https://exemplo", "2026-10-10", d_pdf) is not None
    finally:
        pl.EXTRATOR = original
    assert len(pl.ler_jsonl(d_pdf / "bronze" / "manifesto.jsonl")) == 2
    assert [a["texto"] for a in pl.construir_silver(d_pdf)[0]] == so_vigente         # a silver usa a mais recente
print("PDF sem texto tachado ok")

# ---------- linha de base por regras ----------
t = ("Art. 10. Observar o disposto no art. 5º desta Resolução e nos arts. 7º a 9º da Resolução CVM nº 30, "
     "de 2021, e o art. 9º da Lei nº 9.613, de 1998. Parágrafo único. Aplica-se o caput.")
assert pl.remissoes_regex(t, "RCVM50", "10") == {("RCVM50", "5"), ("RCVM30", "7"), ("RCVM30", "8"),
                                                 ("RCVM30", "9"), ("LEI9613", "9")}
assert pl.remissoes_regex("Art. 3º Nos arts. 8º, inciso I, e 18 da Lei nº 6.385, e no § 2º do art. 5º-A.",
                          "RCVM50", "3") == {("LEI6385", "8"), ("LEI6385", "18"), ("RCVM50", "5-A")}
assert pl.remissoes_regex("Art. 4º Conforme o art. 12 da referida lei.", "RCVM50", "4") == set()  # anáfora
print("regex ok")

# ---------- corpus sintético + gabarito ----------
R50 = """Art. 1º Esta Resolução dispõe sobre PLD, nos termos da Lei nº 9.613, de 3 de março de 1998.
Art. 2º As pessoas mencionadas no art. 3º devem observar o disposto nos arts. 4º e 5º.
Art. 3º Sujeitam-se a esta Resolução as pessoas referidas no art. 9º da Lei nº 9.613, de 1998.
Art. 4º A política deve ser aprovada pela diretoria. Parágrafo único. O disposto no caput aplica-se aos assessores.
Art. 5º O cadastro observará o art. 2º da Resolução CVM nº 30, de 2021, e será atualizado a cada 3 anos.
Art. 6º Esta Resolução entra em vigor em 90 dias."""
R30 = """Art. 1º Esta Resolução dispõe sobre adequação.
Art. 2º O cliente é classificado conforme o art. 1º.
Art. 3º Aplica-se o disposto no art. 2º aos consultores."""
GABARITO = {"RCVM50-art1": "LEI9613:", "RCVM50-art2": "ESTA:3 | RCVM50:4 | Resolução CVM nº 50:5",
            "RCVM50-art3": "LEI9613:9", "RCVM50-art4": "-", "RCVM50-art5": "RCVM30:2", "RCVM50-art6": "-",
            "RCVM30-art1": "-", "RCVM30-art2": "RCVM30:1", "RCVM30-art3": "RCVM30:2"}

# O que o modelo falso "vê" (chaves: (artigo, norma citada, artigo citado)); freq = em quantas
# das 5 amostras a remissão aparece; gulosa = se aparece na extração com T = 0.
CERTAS = {("RCVM50-art1", "Lei nº 9.613", ""): 5, ("RCVM50-art2", "ESTA", "3"): 5, ("RCVM50-art2", "ESTA", "4"): 5,
          ("RCVM50-art2", "ESTA", "5"): 2, ("RCVM50-art3", "Lei nº 9.613", "9"): 5,
          ("RCVM50-art5", "Resolução CVM nº 30", "2"): 5, ("RCVM30-art2", "ESTA", "1"): 5,
          ("RCVM30-art3", "ESTA", "2"): 4}
ALUCINADAS = {("RCVM50-art3", "ESTA", "9"): 3,                  # norma trocada: art. 9 desta (não existe)
              ("RCVM50-art5", "Resolução CVM nº 30", "3"): 1,   # plausível: existe e o '3' está no texto
              ("RCVM50-art6", "ESTA", "90"): 1}                 # número do texto lido como artigo
SO_NA_GULOSA = {("RCVM50-art1", "ESTA", "1"), ("RCVM50-art3", "Código Penal", "")}   # autorremissão, formato
NA_GULOSA_TAMBEM = {("RCVM50-art5", "Resolução CVM nº 30", "3"), ("RCVM50-art6", "ESTA", "90")}


def modelo_falso(chamadas: list):
    def chamar(usuario: str, temperatura: float, semente: int) -> dict:
        chamadas.append(1)
        m = re.match(r"\[Resolução CVM nº (\d+), art\. (\d+)\]", usuario)
        art_id = f"RCVM{m.group(1)}-art{m.group(2)}"
        amostra = semente - 2027                                  # extrair usa semente = 2026 + amostra + 1
        if art_id == "RCVM50-art6" and amostra == 4:
            return {"message": {"content": '{"remissoes": [{"norma": "ES'}, "done_reason": "length"}
        rems = []
        for tabela in (CERTAS, ALUCINADAS):
            for (i, n, a), freq in tabela.items():
                if i == art_id and (amostra < freq if amostra >= 0 else (tabela is CERTAS or (i, n, a) in NA_GULOSA_TAMBEM)):
                    rems.append({"norma": n, "artigo": a})
        if amostra < 0:
            rems += [{"norma": n, "artigo": a} for (i, n, a) in SO_NA_GULOSA if i == art_id]
        return {"message": {"content": json.dumps({"remissoes": rems}, ensure_ascii=False)}, "done_reason": "stop"}
    return chamar


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)

    # ---------- fonte -> landing: grava o arquivo como veio, mas recusa o que não é PDF ----------
    fonte = Path(tmp) / "fonte"
    fonte.mkdir()
    (fonte / "erro.pdf").write_text("<html>Página não encontrada</html>", encoding="utf-8")
    (fonte / "norma.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")
    assert recusa(lambda: pl.baixar((fonte / "erro.pdf").as_uri(), d))      # página de erro com nome de PDF
    assert recusa(lambda: pl.baixar((fonte / "nao_existe.pdf").as_uri(), d))
    assert pl.baixar((fonte / "norma.pdf").as_uri(), d).read_bytes() == b"%PDF-1.4\n%%EOF\n"
    assert recusa(lambda: pl.baixar((fonte / "norma.pdf").as_uri(), d))     # não sobrescreve a landing
    print("fonte -> landing ok")

    # ---------- landing -> bronze: registro com SHA-256; o mesmo arquivo não entra duas vezes ----------
    landing = pl.pasta(d, "landing")
    for norma, nome, txt in (("RCVM50", "Resolução CVM nº 50", R50), ("RCVM30", "Resolução CVM nº 30", R30)):
        (landing / f"{norma}.txt").write_text(txt, encoding="utf-8")
        assert pl.ingerir(landing / f"{norma}.txt", norma, nome, "https://exemplo", "2026-10-10", d)["paginas"] == 1
    assert pl.ingerir(landing / "RCVM50.txt", "RCVM50", "Resolução CVM nº 50", "https://exemplo", "2026-10-10", d) is None
    assert len(pl.ler_jsonl(d / "bronze" / "manifesto.jsonl")) == 2
    assert len(pl.ler_jsonl(d / "bronze" / "paginas.jsonl")) == 2         # nada duplicado
    print("landing -> bronze ok")

    # ---------- bronze -> silver: um registro por artigo; reconstruir dá o mesmo resultado ----------
    artigos, problemas = pl.construir_silver(d)
    assert len(artigos) == 9 and problemas == [], problemas
    disp = (d / "silver" / "dispositivos.jsonl").read_bytes()
    assert pl.construir_silver(d)[0] == artigos and (d / "silver" / "dispositivos.jsonl").read_bytes() == disp
    assert pl.ler_jsonl(d / "silver" / "candidatas.jsonl") == []          # ainda não há resposta do LLM
    print("bronze -> silver ok")

    # ---------- laboratório: regras + rascunho do gabarito, que nunca é reescrito ----------
    gab_txt = d / "laboratorio" / "gabarito.txt"
    assert pl.linha_de_base(d) == (9, 9) and "?? LEI9613:\n" in gab_txt.read_text(encoding="utf-8")
    blocos = {i: f"### {i}\n(texto)\n== {v}\n\n" for i, v in GABARITO.items()}
    gab_txt.write_text("".join(b for i, b in blocos.items() if i != "RCVM30-art3") + "### RCVM99-art1\n?? X:1",
                       encoding="utf-8")                                 # anotação parcial, sem \n no fim
    assert pl.linha_de_base(d) == (9, 1)                                 # só entra o artigo que faltava
    assert gab_txt.read_text(encoding="utf-8").endswith(
        "?? X:1\n### RCVM30-art3\nArt. 3º Aplica-se o disposto no art. 2º aos consultores.\n?? RCVM30:2\n\n")
    gab_txt.write_text("".join(blocos.values()) + "### RCVM99-art1\n?? X:1\n", encoding="utf-8")   # anotação completa
    assert pl.linha_de_base(d) == (9, 0)
    print("linha de base e gabarito ok")

    # ---------- extração: a resposta do LLM entra na bronze; retomável ----------
    chamadas, saida, auditoria = [], d / "bronze" / "extracoes.jsonl", {"modelo": "falso", "digest": "x"}
    assert pl.extrair(artigos, modelo_falso(chamadas), 5, saida, auditoria) == 9 * 6   # 1 gulosa + 5 amostras
    assert pl.extrair(artigos, modelo_falso(chamadas), 5, saida, auditoria) == 0       # nada a refazer
    antiga = {"id": "RCVM50-art1", "amostra": 0, "prompt_sha": "instrucao_antiga", "modelo": "falso",
              "conteudo": '{"remissoes": [{"norma": "Lei nº 1.111", "artigo": "7"}]}', "done_reason": "stop"}
    saida.write_text(json.dumps(antiga) + "\n" + saida.read_text(encoding="utf-8"), encoding="utf-8")
    assert len(pl.ler_jsonl(saida)) == 9 * 6 + 1 and len(pl.extracoes_vigentes(saida)) == 9 * 6
    assert pl.extrair(artigos, modelo_falso(chamadas), 5, saida, auditoria) == 0       # versão vigente completa
    mudado = [dict(artigos[0], texto=artigos[0]["texto"] + " Texto corrigido.")] + artigos[1:]
    assert pl.extrair(mudado, modelo_falso(chamadas), 5, saida, auditoria) == 6       # texto novo: só ele é refeito
    assert len(pl.extracoes_vigentes(saida, artigos)) == 9 * 6                         # cada resposta fica ligada
    assert len(pl.extracoes_vigentes(saida, mudado)) == 9 * 6                          # ao texto que o modelo leu
    assert recusa(lambda: pl.publicar_gold(d, 0.6, "teste"))               # a silver ainda não tem candidatas
    assert recusa(lambda: pl.exportar_serving(d))                          # e a gold ainda não existe
    print("extração retomável ok")

    # ---------- silver: candidatas conformadas; cada alucinação plantada cai na regra certa ----------
    pl.construir_silver(d)
    linhas = pl.ler_jsonl(d / "silver" / "candidatas.jsonl")
    assert linhas == pl.candidatos(artigos, pl.extracoes_vigentes(saida, artigos))[0]   # o laboratório recalcula igual
    assert ("RCVM50-art1", "LEI1111", "7") not in {(l["fonte"], l["norma"], l["artigo"]) for l in linhas}
    assert json.loads((d / "silver" / "falhas_tecnicas.json").read_text(encoding="utf-8")) == {"amostra": 1}
    motivo = {(l["fonte"], l["norma"], l["artigo"]): l["motivo"] for l in linhas}
    assert motivo[("RCVM50-art1", "RCVM50", "1")] == "autorremissao"
    assert motivo[("RCVM50-art3", "?codigo penal", "")] == "formato"
    assert motivo[("RCVM50-art3", "RCVM50", "9")] == "alvo_inexistente"   # integridade referencial
    assert motivo[("RCVM50-art6", "RCVM50", "90")] == "alvo_inexistente"
    assert motivo[("RCVM50-art5", "RCVM30", "3")] is None                 # passa: só a consistência barra
    assert next(l["m"] for l in linhas if l["fonte"] == "RCVM50-art6") == 4   # saída cortada não conta
    dividir_original = pl.dividir_artigos                                 # texto novo na bronze (reingestão):
    pl.dividir_artigos = lambda *x: [dict(a, texto=a["texto"] + " (v2)") for a in dividir_original(*x)]
    try:                                                                  # as respostas antigas deixam de valer e
        pl.construir_silver(d)                                            # as candidatas ficam vazias, não velhas
        assert pl.ler_jsonl(d / "silver" / "candidatas.jsonl") == []
    finally:
        pl.dividir_artigos = dividir_original
    pl.construir_silver(d)
    assert pl.ler_jsonl(d / "silver" / "candidatas.jsonl") == linhas
    print("validação estrutural ok")

    # ---------- gold: só publica a partir da silver atual; publicadas + quarentena = candidatas ----------
    velho = saida.stat().st_mtime - 10
    os.utime(d / "silver" / "candidatas.jsonl", (velho, velho))           # silver mais velha que a bronze
    assert recusa(lambda: pl.publicar_gold(d, 0.6, "teste"))
    pl.construir_silver(d)
    resumo = pl.publicar_gold(d, 0.6, "teste")
    assert resumo == {"candidatas": 11, "publicadas": 7, "quarentena": 4,
                      "motivos": {"alvo_inexistente": 2, "consistencia_abaixo_de_tau": 2}}, resumo
    a3 = pl.configuracoes(linhas, 0.6)["A3"]
    assert {(e["fonte"], e["norma"], e["artigo"]) for e in pl.ler_jsonl(d / "gold" / "arestas.jsonl")} == \
        {(f, n, a) for f, ks in a3.items() for n, a in ks}                 # a gold é a configuração A3
    print("gold ok:", resumo)

    # ---------- serving: CSVs e script do Neo4j ----------
    servido = pl.exportar_serving(d)
    assert servido == {"arestas": 7, "dispositivos": 10, "alteracoes": 0}, servido
    assert len((d / "serving" / "contem.csv").read_text(encoding="utf-8").splitlines()) == 1 + 10   # 9 + LEI9613-art9
    assert (d / "serving" / "carregar.cypher").read_text(encoding="utf-8").count("MERGE") == 6
    print("serving ok:", servido)

    # ---------- laboratório: configurações e métricas contra o gabarito ----------
    gab = av.ler_gabarito(gab_txt, {a["id"]: a["norma"] for a in artigos})
    assert "RCVM99-art1" not in gab and gab["RCVM50-art2"] == {("RCVM50", "3"), ("RCVM50", "4"), ("RCVM50", "5")}
    ids = sorted(gab)
    cfg = {"REGEX": {r["id"]: {tuple(x) for x in r["remissoes"]} for r in pl.ler_jsonl(d / "laboratorio" / "regex.jsonl")},
           **pl.configuracoes(linhas, 0.6)}
    vp_fp_fn = {k: tuple(int(x) for x in av.contagens(cfg[k], gab, ids).sum(axis=0)) for k in cfg}
    # Contas feitas à mão (ver comentários das tabelas CERTAS e ALUCINADAS):
    assert vp_fp_fn == {"REGEX": (8, 0, 0), "G0": (8, 4, 0), "G1": (8, 1, 0), "A0": (8, 3, 0),
                        "A1": (7, 1, 1), "A2": (8, 1, 0), "A3": (7, 0, 1)}, vp_fp_fn
    vazio = av.diferenca(np.array([[0.0, 0, 1]]), np.array([[1.0, 0, 0]]), av.reamostras(1, b=50))
    assert np.isnan(vazio["P"]["ic95"][0]) and av.fmt_p(vazio["P"]["p_unilateral"]) == "—"   # 0/0 não quebra
    p, r, f1 = av.prf(np.array([7.0, 0, 1]))
    assert (p, r) == (1.0, 0.875) and abs(f1 - 2 * 0.875 / 1.875) < 1e-12
    print("configurações e métricas ok:", vp_fp_fn)

    # ---------- avaliação completa no modo piloto ----------
    res = av.avaliar(d, "piloto", 0.6, figura=True)
    assert res["n_artigos"] == 9 and res["n_arestas_gabarito"] == 8
    assert res["configuracoes"]["A3"]["P"][0] == 1.0
    assert abs(res["H1_A3_vs_G0"]["P"]["delta"] - (1 - 8 / 12)) < 1e-12
    assert res["taxonomia"] == {"barradas_pelo_cq": {"alvo_inexistente": 2, "baixa_consistencia": 1},
                                "publicadas_mesmo_erradas": {}}, res["taxonomia"]
    h2 = res["H2_consistencia_todas"]
    assert h2["n_candidatas"] == 11 and h2["G"] > 0.5, h2
    assert (d / "laboratorio" / "risco_cobertura_piloto.png").exists()
    print(av.tabela_md(res))

    # ---------- divisão e calibração ----------
    div = av.dividir(artigos, 0.3, 2026)
    assert div == av.dividir(artigos, 0.3, 2026)                      # mesma semente, mesma divisão
    assert len(div["validacao"]) == 3 and len(div["teste"]) == 6 and not set(div["validacao"]) & set(div["teste"])
    piloto = frozenset({"RCVM50-art1", "RCVM50-art2", "RCVM30-art3", "RCVM50-art6"})
    div_p = av.dividir(artigos, 0.3, 2026, piloto)
    assert piloto <= set(div_p["validacao"]) and not piloto & set(div_p["teste"])   # o piloto nunca vai ao teste
    assert len(div_p["validacao"]) == 4 and len(div_p["teste"]) == 5
    (d / "laboratorio" / "divisao.json").write_text(json.dumps(div), encoding="utf-8")
    cal = av.calibrar(d)
    assert cal["tau"] in (0.2, 0.4, 0.6, 0.8, 1.0)
    print("divisão e calibração ok: τ =", cal["tau"])

print("tudo ok")
