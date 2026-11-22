"""Autoteste da base de conhecimento, sem Ollama: um embedder falso (saco de palavras) e um LLM FALSO que
devolve respostas roteirizadas, com alucinações plantadas. Confere cada camada e cada controle.
Rode: python test_base.py   (termina com 'tudo ok'; qualquer falha para com AssertionError)"""
import io
import json
import tempfile
import zlib
from pathlib import Path

import numpy as np

import avaliar as av
import base as bs
import conferir as cf

# ---------- normalização dos valores: é o que a consistência agrupa e a ancoragem procura ----------
casos = {("17,5%", "percentual"): "pct:17.5", ("0,20% ao ano", "percentual"): "pct:0.2",
         ("R$ 20.000,00", "valor"): "brl:20000", ("R$ 250 mil", "valor"): "brl:250000",
         ("R$ 1 milhão", "valor"): "brl:1000000", ("2 dias úteis", "prazo"): "prazo:2:du", ("D+2", "prazo"): "prazo:2:du",
         ("30 dias", "prazo"): "prazo:30:d", ("9h30", "horario"): "hora:09:30", ("18h", "horario"): "hora:18:00",
         ("Sim, há isenção", "booleano"): "bool:sim", ("não", "booleano"): "bool:nao",
         ("três dias úteis", "prazo"): "prazo:3:du", ("15 (quinze) dias", "prazo"): "prazo:15:d",     # por extenso
         ("18h do 2º dia útil", "prazo"): "prazo:2:du", ("setecentos e vinte dias", "prazo"): "prazo:720:d"}
for (texto, tipo), esperado in casos.items():
    assert bs.valores(texto, tipo)[:1] == [esperado], (texto, bs.valores(texto, tipo))
assert bs.valores("isento", "booleano") == [] and bs.valores("24 horas", "horario") == []
assert bs.valores("entre seis e doze meses", "prazo") == ["prazo:12:m"]       # o "e" não soma 6 + 12
assert bs.valores("um título", "numero") == []                                  # "um" sozinho é artigo
assert bs.valores("R$ 250.000,00 (duzentos e cinquenta mil reais)", "valor")[0] == "brl:250000"
assert bs.inferir_tipo("R$ 10.000,00") == "valor" and bs.inferir_tipo("2 dias úteis") == "prazo"
assert bs.rrf([["a", "b", "c"], ["c", "a", "d"]]) == ["a", "c", "b", "d"]      # 1/61+1/62 > 1/63+1/61 > ...
assert bs.nome_completo("bge-m3") == "bge-m3:latest" and bs.nome_completo("qwen2.5:3b") == "qwen2.5:3b"
assert bs.consistencia("pct:15", ["pct:15"] * 4 + ["pct:20"]) == 0.8
assert bs.entropia_semantica(["x"] * 5) == 0 and abs(bs.entropia_semantica(["a", "b"]) - np.log(2)) < 1e-12
print("valores, RRF e consistência ok")

# ---------- o juiz tolera a falta de "R$" numa pergunta de valor; a base (V1) não ----------
assert av.valor_julgado("1.000.000,00", "valor") == "brl:1000000" == av.valor_julgado("R$ 1.000.000,00", "valor")
assert av.valor_julgado("250.000", "valor") == "brl:250000" and av.valor_julgado("sim", "booleano") == "bool:sim"
assert av.valor_julgado("1.000.000,00", "percentual") == "?" and av.valor_julgado("cerca de mil", "valor") == "?"

# ---------- processador: o protocolo é só CPU, e cada chamada registra onde rodou ----------
ps = [{"name": "qwen2.5:3b", "model": "qwen2.5:3b", "size": 2200, "size_vram": 0}]
assert bs.processador_de(ps, "qwen2.5:3b") == "cpu" and bs.processador_de([], "qwen2.5:3b") == "desconhecido"
assert bs.processador_de([{**ps[0], "size_vram": 1300}], "qwen2.5:3b") == "gpu 59%"
resposta_qualquer = lambda *args: {"message": {"content": "{}"}}
assert bs.registrar_processador(resposta_qualquer, lambda: "cpu")("s", "u", 0.0, 1)["processador"] == "cpu"
assert bs.registrar_processador(resposta_qualquer, lambda: "gpu 59%", exigir_cpu=False)("s", "u", 0.0, 1)["processador"] == "gpu 59%"
try:
    bs.registrar_processador(resposta_qualquer, lambda: "gpu 59%")("s", "u", 0.0, 1)
    raise AssertionError("a chamada na GPU deveria parar o responder")
except SystemExit as erro:
    assert "só CPU" in str(erro)


class _Resposta(io.BytesIO):                    # o que o urlopen devolve, sem rede
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


enviados = []                                   # a CPU vai na própria requisição: num_gpu = 0 (nenhuma camada na GPU)


def _urlopen(req, timeout=None):
    corpo = json.loads(req.data)
    enviados.append(corpo)
    volta = {"embeddings": [[1.0, 0.0]] * len(corpo["input"])} if "input" in corpo else {"message": {"content": "{}"}}
    return _Resposta(json.dumps(volta).encode())


_original, bs.urllib.request.urlopen = bs.urllib.request.urlopen, _urlopen
try:
    bs.montar_chamada("qwen2.5:3b")("s", "u", 0.0, 1)
    bs.montar_embedder("bge-m3")(["a"])
    bs.montar_chamada("qwen2.5:3b", so_cpu=False)("s", "u", 0.0, 1)
    bs.montar_embedder("bge-m3", so_cpu=False)(["a"])
finally:
    bs.urllib.request.urlopen = _original
assert enviados[0]["options"]["num_gpu"] == 0 and enviados[1]["options"] == {"num_gpu": 0}, enviados
assert "num_gpu" not in enviados[2]["options"] and "options" not in enviados[3], enviados
print("juiz e processador ok")

# ---------- conferência nos originais: extratores próprios, independentes dos da base ----------
assert cf.padrao("regime regressivo").search("o Regime\nRegressivo") and cf.padrao("aliquota").search("ALÍQUOTA")
qa = cf._perguntas("701 — Pode?\nSim.\n120 - 20 = 100\n702 — Quanto?\n15%.", r"^q702\b", lambda i: 1)
assert [(t[2], t[4]) for t in qa] == [("q701", False), ("q702", True)]           # "120 -" não abre pergunta
arts = cf._artigos("Art. 1º Texto. Art. 2º Vale o art. 3º. Art. 3º Fim.", ["art1", "art2", "art3"], lambda i: 1)
assert [t[2] for t in arts] == ["art1", "art2", "art3"] and "Vale o art. 3º" in "Art. 1º Texto. Art. 2º Vale o art. 3º. Art. 3º Fim."[arts[1][0]:arts[1][1]]
pagina = ('<nav><h2>Menu</h2></nav><h1>Tarifas</h1><p>Intro</p><h2>Taxa</h2><table><tr><th>Taxa de custódia</th>'
          '<td>0,20% a.a.</td></tr></table><div class="collapse"><p>pago em 3 dias</p></div>')
doc = cf._html(pagina, [{"id": "X:s01", "fonte": "X", "secao": "Tarifas"}, {"id": "X:s02", "fonte": "X", "secao": "Taxa"}], "X")
assert [(t[2], t[4]) for t in doc["trechos"]] == [("-", False), ("s01", True), ("s02", True)]   # o menu fica fora
assert "Taxa de custódia | 0,20% a.a." in doc["texto"] and "pago em 3 dias" in doc["texto"]       # sanfona incluída
print("conferência nos originais ok")


# ---------- PDF com notas na margem esquerda (como o regulamento do FGC) ----------
class PaginaFalsa:
    """Imita uma página do pdfplumber: cada palavra com x0 (distância da borda esquerda) e top (altura)."""
    def __init__(self, palavras):
        self.palavras = [{"text": t, "x0": x, "top": y} for t, x, y in palavras]

    def extract_words(self):
        return self.palavras


pagina = PaginaFalsa([("CAPÍTULO", 12, 172.4), ("I", 70, 172.4), ("-", 76, 172.4), ("Da", 12, 186), ("Garantia", 28, 186),
                      ("Art.", 128, 169), ("1º", 150, 169), ("São", 166, 169), ("beneficiários", 190, 169),
                      ("os", 128, 183), ("depositantes.", 145, 183), ("FGC", 85, 799), ("260052", 106, 799)])
assert bs.texto_da_pagina(pagina, margem=120) == \
    "CAPÍTULO I - Da Garantia\nArt. 1º São beneficiários\nos depositantes.\nFGC 260052"   # a nota sai do meio do artigo
assert not bs.RE_PERGUNTA.search("excede R$ 20.000,00.\n105\n- 20%, para outros casos.")  # nº de página + item ≠ pergunta

# ---------- corte de unidades longas ----------
tabela = "\n".join(f"Linha {i} da tabela; Valor: R$ {i},00." for i in range(1, 80))           # ~2.600 caracteres
partes = bs.partir(tabela, 1000)
assert len(partes) == 3 and all(len(p) <= 1000 for p in partes) and "\n".join(partes) == tabela   # só entre linhas
frases = " ".join(["O prazo é de 30 dias, conforme o art. 2º da Lei."] * 40)                     # sem quebra de linha
assert all(len(p) <= 800 and p.endswith("Lei.") for p in bs.partir(frases, 800))   # só no fim de frase; "art. 2º" não
print("margem do PDF e corte de unidades ok")

# ---------- fontes sintéticas, uma por conector ----------
RFB = """PERGUNTAS E RESPOSTAS
Exercício de 2026
RENDA VARIÁVEL
601 — Qual a alíquota do imposto sobre o ganho líquido em operações comuns no mercado à vista?
A alíquota é de 15% sobre o ganho líquido apurado no mês.
Retorno ao sumário
602 — Há isenção para quem vende até R$ 20.000,00 por mês em ações?
Sim. Ficam isentos os ganhos líquidos no mercado à vista de ações quando o total das alienações no mês não
excede R$ 20.000,00.
Retorno ao sumário
OPERAÇÕES DAY TRADE - ALÍQUOTA DO IMPOSTO SOBRE A RENDA E DEMAIS
REGRAS DE APURAÇÃO
603 — Qual a alíquota nas operações day trade?
A alíquota é de 20% sobre o ganho líquido em operações day trade.
Exemplo: Ganho líquido no mês.....................R$ 1.000,00
Retorno ao sumário
DECLARAÇÃO DE BENS
701 — Como declarar um carro?
Informe na ficha Bens e Direitos o valor de aquisição do veículo.
"""
FGC = """REGULAMENTO DO FUNDO GARANTIDOR
CAPÍTULO I – DA GARANTIA ORDINÁRIA
Art. 1º São objeto da garantia ordinária os depósitos à vista e os depósitos a prazo.
Art. 2º O total de créditos de cada pessoa contra a mesma instituição associada será garantido até o valor de
R$ 250.000,00 (duzentos e cinquenta mil reais).
§ 3º O total de créditos de cada credor contra todas as instituições será garantido até R$ 1.000.000,00 a cada
período de quatro anos.
§ 4º A garantia também cobria as letras emitidas no exterior. (Revogado pela Resolução nº 7)
CAPÍTULO II – DA GARANTIA ESPECIAL
Art. 3º A garantia especial tem limites próprios, definidos pelo Conselho (Redação dada pela Resolução nº 9).
Art. 4º O limite de captação é o definido pelo Conselho. (Revogado pela Resolução nº 8)
Art. 5º Os instrumentos especiais seguem estas regras:
""" + "\n".join(f"§ {i}º O instrumento especial do tipo {i} é garantido nos termos deste artigo, observada a "
                f"regulamentação em vigor." for i in range(1, 15))
TD = """<html><head><title>Regras - Tesouro Direto</title></head><body>
<a href="#conteudo">Ir para o conteúdo</a><div class="menu">Início Contato Menu</div><nav>Títulos Serviços</nav>
<div class="breadcrumb-background"><a href="javascript:history.go(-1)">Voltar</a>
<h1>Regras do Tesouro Direto</h1><ul class="breadcrumbs"><li>Home</li><li>Tesouro</li></ul></div>
<p>Aqui você encontra as regras do Tesouro Direto.</p>
<div class="card-header"><h2><button type="button"><span>1.</span> <span>Taxa de custódia</span></button></h2></div>
<div class="card-body"><p>A taxa de custódia de 0,2% ao ano é cobrada sobre o valor dos títulos.</p>
<p>Para o Tesouro Selic, não haverá taxa de custódia para valores até R$ 10.000,00 por CPF.</p></div>
<h2>2. Horário de funcionamento</h2>
<p>As aplicações e os resgates podem ser feitos em dias úteis das 9h30 às 18h.</p>
<h2>3. Limites</h2><p><strong>Tesouro Selic</strong></p>
<table><tr><td>Modalidade</td><td>Limite</td></tr><tr><td>Investimento mensal</td><td>R$ 2.000.000,00</td></tr>
<tr><td>Investimento mínimo</td><td>R$ 30,00</td></tr></table>
<h2>4. Liquidação</h2>
<p>O resgate é liquidado em 1 dia útil, e a compra, em 2 dias úteis, contados da solicitação.</p>
<h2>5. Tributação</h2>
<p>A alíquota é de 15% sobre o ganho líquido apurado no mês.</p>
<h2>6. Mais</h2><p>Ver mais.</p>
<footer>Copyright 2025</footer></body></html>"""


def embedder_falso(textos: list[str]) -> np.ndarray:
    """Saco de palavras com hash estável em 64 dimensões: palavras em comum = vetores próximos."""
    e = np.full((len(textos), 64), 1e-6)
    for i, t in enumerate(textos):
        for w in bs.termos(t):
            e[i, zlib.crc32(w.encode()) % 64] += 1
    return e / np.linalg.norm(e, axis=1, keepdims=True)


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp) / "dados"
    landing = bs.pasta(d, "landing")
    for nome, texto in (("rfb.txt", RFB), ("fgc.txt", FGC), ("td.html", TD)):
        (landing / nome).write_text(texto, encoding="utf-8")
    assert bs.ingerir(landing / "rfb.txt", "RFB", "pdf_qa", "Perguntas e Respostas IRPF", "https://x", "2026-10-12", d,
                      filtro=r"^q60[1-3]\b")["paginas"] == 1                    # filtro pelo número da pergunta
    bs.ingerir(landing / "fgc.txt", "FGC", "pdf_artigos", "Regulamento do FGC", "https://x", "2026-10-12", d)
    bs.ingerir(landing / "td.html", "TD", "html", "Regras do Tesouro Direto", "https://x", "2026-10-12", d)
    assert bs.ingerir(landing / "fgc.txt", "FGC", "pdf_artigos", "Regulamento do FGC", "https://x", "2026-10-12", d) is None
    print("landing -> bronze ok")

    # ---------- silver: três conectores, um esquema ----------
    unidades, resumo = bs.construir_silver(d)
    assert resumo["RFB"] == {"encontradas": 4, "aproveitadas": 3, "unidades": 3}, resumo   # o filtro tira o 701
    por_id = {u["id"]: u for u in unidades}
    assert por_id["RFB:q601"]["titulo"].startswith("Qual a alíquota") and por_id["RFB:q601"]["secao"] == "RENDA VARIÁVEL"
    assert "Retorno" not in por_id["RFB:q602"]["texto"] and por_id["RFB:q602"]["texto"].endswith("R$ 20.000,00.")
    assert por_id["RFB:q603"]["secao"].endswith("DEMAIS REGRAS DE APURAÇÃO")             # título em duas linhas
    assert por_id["RFB:q603"]["texto"].endswith("Ganho líquido no mês ... R$ 1.000,00")    # sem o pontilhado
    assert "CAPÍTULO II" not in por_id["FGC:art2"]["texto"] and "§ 3º" in por_id["FGC:art2"]["texto"]
    assert por_id["FGC:art2"]["texto"].endswith("§ 4º [revogado pela Resolução nº 7]")    # o revogado sai; a marca fica
    assert por_id["FGC:art3"]["secao"].startswith("CAPÍTULO II") and "Redação" not in por_id["FGC:art3"]["texto"]
    art5 = [u for u in unidades if u["id"].startswith("FGC:art5")]
    assert [u["id"] for u in art5] == ["FGC:art5.1", "FGC:art5.2"]                          # artigo longo: duas partes
    assert all(len(u["texto"]) <= bs.LIMITE_UNIDADE and u["titulo"] == "Art. 5" for u in art5)
    assert " ".join(u["texto"] for u in art5).count("O instrumento especial") == 14         # nada se perde no corte
    td = [u for u in unidades if u["fonte"] == "TD"]
    assert [u["titulo"] for u in td][:3] == ["Regras do Tesouro Direto", "1. Taxa de custódia", "2. Horário de funcionamento"]
    assert not any(x in u["texto"] for u in td for x in ("Voltar", "Home", "Contato", "Copyright", "Ir para"))
    assert por_id["TD:s04"]["texto"] == ("Tesouro Selic — Modalidade: Investimento mensal; Limite: R$ 2.000.000,00\n"
                                         "Tesouro Selic — Modalidade: Investimento mínimo; Limite: R$ 30,00")   # tabela
    linhas_bronze = len(bs.ler_jsonl(d / "bronze" / "paginas.jsonl"))
    bs.ingerir(landing / "rfb.txt", "RFB", "pdf_qa", "Perguntas e Respostas IRPF", "https://x", "2026-10-12", d,
               filtro=r"^q601\b")                                                 # mudou o filtro: linha nova
    assert bs.construir_silver(d)[1]["RFB"]["aproveitadas"] == 1                  # a silver usa a ingestão mais recente
    bs.ingerir(landing / "rfb.txt", "RFB", "pdf_qa", "Perguntas e Respostas IRPF", "https://x", "2026-10-12", d,
               filtro=r"^q60[1-3]\b")                                             # volta ao filtro de antes
    assert len(bs.ler_jsonl(d / "bronze" / "paginas.jsonl")) == linhas_bronze     # o texto não foi guardado de novo
    assert bs.construir_silver(d)[0] == unidades                                   # determinística
    print("silver ok:", resumo)

    # ---------- gold: controle de qualidade, quarentena, reconciliação, embeddings ----------
    g = bs.publicar_gold(d, embedder_falso, {"modelo_embed": "falso", "digest_embed": "e" * 12})
    assert g == {"publicadas": len(unidades) - 3, "quarentena": {"revogada": 1, "duplicada": 1, "curta": 1}}, g
    quarentena = {q["id"]: q["motivo"] for q in bs.ler_jsonl(d / "gold" / "quarentena.jsonl")}
    assert quarentena["FGC:art4"] == "revogada" and quarentena["TD:s06"] == "duplicada"    # a cópia sai; a original fica
    print("gold ok:", g)

    # ---------- busca híbrida e contexto ----------
    indice = bs.Indice.carregar(d, embedder_falso)
    achado = indice.buscar("Qual a alíquota do day trade?")
    assert achado["hibrida"][0] == "RFB:q603" and achado["bm25"][0] == "RFB:q603"
    assert indice.expandir(["RFB:q602"]) == ["RFB:q602", "RFB:q601"]      # vizinha da mesma seção entra junto
    assert indice.expandir(["RFB:q602", "FGC:art2"], orcamento=1) == ["RFB:q602"]   # orçamento: só a 1ª achada
    assert indice.expandir(["FGC:art5.2", "RFB:q601"])[:3] == ["FGC:art5.2", "FGC:art5.1", "RFB:q601"]
    assert bs.texto_para_embedding(por_id["FGC:art5.2"]).startswith("Regulamento do FGC · CAPÍTULO II")  # cabeçalho
    uid = {frase: next(u["id"] for u in indice.unidades if frase in u["texto"])
           for frase in ("9h30", "R$ 10.000,00", "1 dia útil")}
    print("busca ok")

    # ---------- respostas: LLM falso com alucinações plantadas ----------
    P = [("q1", "A", "Qual a alíquota do imposto sobre o ganho líquido em operações comuns com ações?", "percentual", "15%", ["RFB:q601"]),
         ("q2", "A", "Até quanto o FGC garante os créditos de cada pessoa na mesma instituição?", "valor", "R$ 250.000,00", ["FGC:art2"]),
         ("q3", "A", "A partir de que horário posso aplicar no Tesouro Direto?", "horario", "9h30", [uid["9h30"]]),
         ("q4", "A", "Qual a alíquota nas operações day trade?", "percentual", "20%", ["RFB:q603"]),
         ("q5", "C", "Qual a alíquota de IOF no resgate feito no décimo dia?", "percentual", "", []),
         ("q6", "C", "Qual a taxa de corretagem cobrada pela corretora?", "percentual", "", []),
         ("q7", "A", "Quem vende até R$ 20.000,00 por mês em ações fica isento?", "booleano", "sim", ["RFB:q602"]),
         ("q8", "A", "Até que valor o Tesouro Selic fica isento da taxa de custódia?", "valor", "R$ 10.000,00", [uid["R$ 10.000,00"]]),
         ("q9", "A", "Em quantos dias úteis o resgate no Tesouro Direto é liquidado?", "prazo", "1 dia útil", [uid["1 dia útil"]])]
    perguntas = [{"id": i, "estrato": e, "pergunta": p, "tipo": t, "resposta": r, "evidencias": ev, "conferida": True}
                 for i, e, p, t, r, ev in P]
    R, N = "RESPONDE", ("NAO_CONSTA", "", "")
    roteiro = {   # pergunta -> [gulosa, 5 amostras] como (status, resposta, frase do trecho citado | "Tn"), e a sem base
        "q1": ([(R, "15%", "15%")] * 6, (R, "15%")),
        "q2": ([(R, "R$ 250 mil", "250.000")] + [(R, "R$ 250.000,00", "250.000")] * 4 + [(R, "R$ 1.000.000,00", "1.000.000")],
               (R, "250.000,00")),          # sem "R$": o juiz aceita; sem a regra do juiz, o B0 cairia de 4/8 para 3/8
        "q3": ([(R, h, "9h30") for h in ("9h30", "9h30", "18h", "10h", "9h30", "8h")], (R, "10h")),       # s = 0,4
        "q4": ([(R, "22,5%", "20%"), (R, "22,5%", "20%")] + [(R, "20%", "20%")] * 4, (R, "20%")),         # sem âncora
        "q5": ([(R, "30%", "T1"), (R, "30%", "T1"), (R, "20%", "T1"), N, (R, "15%", "T1"), (R, "30%", "T1")], (R, "0%")),
        "q6": ([N] * 6, (R, "0,5%")),
        "q7": ([(R, "sim", "20.000,00")] * 6, (R, "sim")),
        "q8": ([(R, "R$ 10.000,00", "T99")] + [(R, "R$ 10.000,00", "10.000,00")] * 5, N),               # citação inexistente
        "q9": ([(R, "2 dias úteis", "1 dia útil")] + [(R, "1 dia útil", "1 dia útil")] * 3              # ancorada, mas errada:
               + [(R, "2 dias úteis", "1 dia útil")] * 2, (R, "2 dias úteis")),                         # só a consistência pega
    }
    texto_id = {q["pergunta"]: q["id"] for q in perguntas}

    def chamar_falso(sistema: str, usuario: str, temperatura: float, semente: int) -> dict:
        qid = texto_id[usuario.split("\n")[0].removeprefix("PERGUNTA: ")]
        amostra = semente - 2027                          # semente = 2026 + amostra + 1
        if sistema == bs.PROMPT_SEM_BASE:
            status, resposta = roteiro[qid][1][:2]
            return {"message": {"content": json.dumps({"status": status, "resposta": resposta, "citacao": ""})}, "done_reason": "stop"}
        status, resposta, cita = roteiro[qid][0][amostra + 1]
        blocos = usuario.split("\n\n[T")[1:]
        rotulo = cita if cita.startswith("T") and cita[1:].isdigit() else next(
            ("T" + b.split("]")[0] for b in blocos if cita in b), "T1")
        return {"message": {"content": json.dumps({"status": status, "resposta": resposta,
                                                   "citacao": rotulo if status == R else ""})}, "done_reason": "stop"}

    aud = {"modelo": "falso", "digest": "x", "indice_sha": "i1"}
    na_cpu = bs.registrar_processador(chamar_falso, lambda: "cpu")
    assert bs.responder(perguntas, indice, na_cpu, 5, d, aud) == 9 * 7           # 1 gulosa + 5 amostras + 1 sem base
    assert bs.responder(perguntas, indice, na_cpu, 5, d, aud) == 0               # retomável: nada a refazer
    print("respostas ok")

    # ---------- laboratório: cada controle pega exatamente o que foi plantado ----------
    lab = bs.pasta(d, "laboratorio")
    bs.gravar_jsonl(lab / "perguntas.jsonl", perguntas)

    # reprodutibilidade: refeitas na ordem do registro, com a mesma mensagem, temperatura e semente, as chamadas
    # saem idênticas; com outra aritmética (simulada abaixo), muda um token: só espaços na q1, o valor na q2
    descarregou = []
    rep = bs.reproduzir(d, indice, na_cpu, aud, n=2, descarregar=lambda: descarregou.append(1))
    assert descarregou == [1] and len(rep) == 14 and {x["resultado"] for x in rep} == {"idêntica"}, rep
    assert [(x["execucao"], x["amostra"]) for x in rep[:7]] == [("rag", a) for a in range(-1, 5)] + [("sem_base", -1)]

    def outra_aritmetica(sistema, usuario, temperatura, semente):
        r = chamar_falso(sistema, usuario, temperatura, semente)
        c = r["message"]["content"]
        if sistema == bs.PROMPT and semente == 2026:                          # as gulosas
            c = json.dumps(json.loads(c), indent=4) if "15%" in c else c.replace("R$ 250 mil", "R$ 1.000.000,00")
        return {**r, "message": {"content": c}}

    rep = bs.reproduzir(d, indice, bs.registrar_processador(outra_aritmetica, lambda: "gpu 42%", exigir_cpu=False), aud, n=2)
    res = {(x["pergunta_id"], x["execucao"], x["amostra"]): x["resultado"] for x in rep}
    assert res[("q1", "rag", -1)] == "só espaços" and res[("q2", "rag", -1)] == "diferente", res
    assert sum(v == "idêntica" for v in res.values()) == 12 and rep[0]["processador"] == "gpu 42%"
    assert bs.reproduzir(d, indice, na_cpu, {**aud, "digest": "outro"}) == []     # pesos diferentes: nada a comparar
    print("reprodutibilidade ok")

    res = av.avaliar(d, "piloto", 0.6, figura=False)
    cfg = res["configuracoes"]
    esperado = {"B0": (8, 0.5, 4 / 7), "G0": (8, 0.625, 5 / 7), "G1": (5, 0.8, 4 / 7), "A1": (4, 1.0, 4 / 7), "A3": (3, 1.0, 3 / 7)}
    for k, (entregues, p, r) in esperado.items():
        assert cfg[k]["entregues"] == entregues and abs(cfg[k]["P"][0] - p) < 1e-9 and abs(cfg[k]["R"][0] - r) < 1e-9, (k, cfg[k])
    assert res["barradas_pela_validacao"] == {"sem_ancoragem": 2, "citacao_inexistente": 1}, res["barradas_pela_validacao"]
    assert cfg["G0"]["respondeu_estrato_C"] == 1 and cfg["A3"]["respondeu_estrato_C"] == 0 and cfg["B0"]["respondeu_estrato_C"] == 2
    assert abs(res["H1_A3_vs_G0"]["P"]["delta"] - 0.375) < 1e-9
    h2 = res["H2_consistencia"]
    assert h2["n_respostas"] == 5 and abs(h2["taxa_erro"] - 0.2) < 1e-9 and h2["G"] > 0       # a errada (q9) tem s baixo
    assert res["recuperacao"]["hibrida"]["@10"] == 1.0
    assert res["processadores"] == {"cpu": 63}
    print(av.tabela_md(res))

    # valor certo sem "R$": o juiz conta acerto no G0 e no A1; a V1 da base barra (G1 e A3 não entregam)
    u = {"id": "X:1", "nome_fonte": "X", "secao": "", "titulo": "Art. 2", "texto": "O teto é de R$ 1.000.000,00 por credor."}
    reg = lambda a: {"amostra": a, "contexto": ["X:1"], "done_reason": "stop",
                     "conteudo": json.dumps({"status": "RESPONDE", "resposta": "1.000.000,00", "citacao": "T1"})}
    qx = {"id": "x", "estrato": "A", "pergunta": "Qual o teto?", "tipo": "valor", "resposta": "R$ 1.000.000,00", "evidencias": ["X:1"]}
    lx = av.julgar([qx], {("x", "rag"): {a: reg(a) for a in range(-1, 5)}}, {"X:1": u}, 0.6)[0]
    assert lx["acerto"]["G0"] and lx["acerto"]["A1"] and lx["motivo"] == "formato", lx
    assert not lx["entrega"]["G1"] and not lx["entrega"]["A3"], lx
    print("avaliação ok")

    # ---------- divisão e calibração ----------
    div = av.dividir(perguntas, 0.5, 2026, frozenset({"q1", "q2"}))
    assert {"q1", "q2"} <= set(div["validacao"]) and not {"q1", "q2"} & set(div["teste"])
    assert len(div["validacao"]) + len(div["teste"]) == 9
    try:                                       # responder tudo antes de dividir deixaria o teste vazio
        av.dividir(perguntas, 0.3, 2026, frozenset(q["id"] for q in perguntas))
        raise AssertionError("dividir depois de responder tudo deveria parar")
    except SystemExit as erro:
        assert "ANTES do `responder`" in str(erro)
    (lab / "divisao.json").write_text(json.dumps({**div, "validacao": [q["id"] for q in perguntas]}), encoding="utf-8")
    cal = av.calibrar(d)
    assert cal["tau"] == 0.4, cal                         # F1 empata em 0,2 e 0,4: fica o maior (mais conservador)
    print("divisão e calibração ok: τ =", cal["tau"])

print("tudo ok")
