"""C3, o papel do valor (experimental, depois do TCC): o valor está no trecho citado, mas responde à pergunta?

É o erro dominante do TCC (seção 4.3): a validação aprova porque o valor está no trecho, e a consistência aprova
porque as cinco amostras repetem o mesmo valor, que, porém, responde a outra pergunta. Este controle confere o
papel do valor na frase da fonte com três regras, nesta ordem, e reprova pela primeira violada:

  R1 extremo   a pergunta pede um extremo (o início ou o fim de um intervalo, o mínimo ou o máximo) e, na frase
               da fonte, o valor é o outro: "a partir de que horas entra em manutenção?" com "das 5h às 9h30"
               não pode receber 9h30;
  R2 faixa     o valor vale para uma faixa de prazo (de 361 a 720 dias) que não contém a da pergunta (200 dias);
  R3 assunto   a pergunta trata de um assunto (JCP, ações, fundos, CDB, day trade...) de que o trecho citado
               não fala.

As regras são deliberadamente simples e auditáveis: cada reprovação diz qual regra a causou e por quê, sem
repetir o valor barrado. Não decidem o que é de outro controle: abstenção, sim ou não, citação inválida (V2) e
valor fora do trecho (V3) passam. E não são completas, nem podem ser: decidir em geral se uma frase sustenta
uma resposta não é um problema que regras resolvam (seção 4.3 do TCC). Os testes estão em
lastrea/tests/test_value_role.py (em C:\\Lastrea\\lastrea, a pasta do repositório), escritos antes deste arquivo.
"""
import re

from lastrea.frozen import base

# ---------------------------------------------------------------------------------------------------- o texto
# Tudo é comparado na forma normalizada do código congelado (minúsculas, sem acento) e com os números por
# extenso já em algarismos ("seis meses" vira "6 meses"), como na validação.


def _norm(texto: str) -> str:
    return base.por_extenso(base.normalizar(texto or ""))


RE_FIM_DE_ORACAO = re.compile(r"(?<=[.;!?])\s+|\n+")      # frases e itens de lista ("i. 22,5% ...; ii. 20% ...")


def _oracoes(t: str) -> list[tuple[int, int]]:
    """(início, fim) de cada oração do texto normalizado."""
    trechos, inicio = [], 0
    for m in RE_FIM_DE_ORACAO.finditer(t):
        trechos.append((inicio, m.start()))
        inicio = m.end()
    trechos.append((inicio, len(t)))
    return [(a, b) for a, b in trechos if b > a]


# ------------------------------------------------------------------------- os valores, com a posição no texto
# Os mesmos padrões e a mesma forma canônica de base.valores, mas com a posição de cada ocorrência.
_PADROES = {
    "percentual": r"(\d+(?:[.,]\d+)?)\s*(?:%|por cento)",
    "valor": r"(r\$\s*)?(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)\s*(mil|milhao|milhoes|bilhao|bilhoes)?\b"
             r"(\s*(?:de\s+)?reais)?",
    "prazo": r"(\d+)(?:\s*o\b)?\s*(?:\([^)]*\)\s*)?(dias? uteis|dias? util|dias? corridos?|dias?|meses|mes|anos?|horas?)\b",
    "horario": r"\b(\d{1,2})\s*(?:h|:)\s*(\d{2})?\b",
    "numero": r"\d+(?:[.,]\d+)?",
}


def _canonico(m: re.Match, tipo: str) -> str | None:
    if tipo == "percentual":
        return f"pct:{base._g(base._num(m.group(1)))}"
    if tipo == "valor":
        if not (m.group(1) or m.group(3) or m.group(4)):
            return None                                        # número solto não é valor em reais
        return f"brl:{base._g(base._num(m.group(2)) * base._MULT.get(m.group(3), 1))}"
    if tipo == "prazo":
        return f"prazo:{m.group(1)}:{base._unidade(m.group(2))}"
    if tipo == "horario":
        return f"hora:{int(m.group(1)):02d}:{int(m.group(2) or 0):02d}"
    return f"num:{base._g(base._num(m.group(0)))}"


def _ocorrencias(t: str, tipo: str) -> list[tuple[int, int, str]]:
    """(início, fim, valor canônico) de cada valor do tipo no texto normalizado."""
    out = []
    for m in re.finditer(_PADROES[tipo], t):
        c = _canonico(m, tipo)
        if c:
            out.append((m.start(), m.end(), c))
    return out


# ---------------------------------------------------------------------------------- R1: o extremo pedido
PEDE = (
    ("inicio", r"\ba partir de que\b|\bdesde que hora|\bque horas? (?:comeca|inicia|abre)\b|\bquando (?:comeca|abre|inicia)\b"),
    ("fim", r"\bate que (?:hora|horas|horario|dia)\b|\bate quando\b|\bque horas? (?:termina|fecha|encerra)\b"),
    ("min", r"(?<!salario )(?<!salarios )\bminim[oa]s?\b|\bpelo menos\b"),   # "salário mínimo" não é extremo
    ("max", r"\bmaxim[oa]s?\b|\bate quant[oa]s?\b"),
)
OPOSTO = {"inicio": "fim", "fim": "inicio", "min": "max", "max": "min"}
NOME = {"inicio": "o início", "fim": "o fim", "min": "o mínimo", "max": "o máximo"}
RE_ABRE_INTERVALO = re.compile(r"(?:\bdas?|\bde|\bentre)\s*$")
RE_LIGA_INTERVALO = re.compile(r"^\s*(?:as|ate|a|e)\s*$")


def _stem(termo: str) -> str:
    """Radical grosseiro, para "aplicar" encontrar "aplicacoes" e "resgate", "resgates"."""
    return termo[:5] if len(termo) >= 5 else termo.rstrip("s")


def _sobreposicao(pergunta: str, oracao: str) -> int:
    p = {_stem(x) for x in base.termos(pergunta)}
    return len(p & {_stem(x) for x in base.termos(oracao)})


def _papel_no_intervalo(t, oracao, ocorrencias, alvo) -> str | None:
    """'inicio'/'fim' se a ocorrência alvo abre ou fecha um intervalo ("das 5h às 9h30", "entre 8 e 16") ou
    vem depois de "a partir das" ou de "até as"; 'min'/'max' se a oração a rotula ("o limite máximo ... é de
    R$ 2.000.000,00"); senão None."""
    a, b = oracao
    dentro = [o for o in ocorrencias if a <= o[0] < b]
    for i, (s1, e1, _) in enumerate(dentro[:-1]):
        s2, e2, _ = dentro[i + 1]
        if RE_LIGA_INTERVALO.match(t[e1:s2]) and RE_ABRE_INTERVALO.search(t[max(a, s1 - 8):s1]):
            if alvo[0] == s1:
                return "inicio"
            if alvo[0] == s2:
                return "fim"
    perto = t[max(a, alvo[0] - 15):alvo[0]]
    if re.search(r"\ba partir d[aeo]s?\s*$", perto):    # "a partir das 18h": o valor marca um início
        return "inicio"
    if re.search(r"\bate (?:as\s*)?$", perto):            # "até as 18h": o valor marca um fim
        return "fim"
    antes = re.sub(r"salarios?[- ]minimos?", "", t[max(a, alvo[0] - 80):alvo[0]])
    if re.search(r"\bmaxim", antes):
        return "max"
    if re.search(r"\bminim", antes):
        return "min"
    return None


def _r1(pergunta_n, t, oracoes, ocorrencias, alvos) -> dict | None:
    pede = next((nome for nome, padrao in PEDE if re.search(padrao, pergunta_n)), None)
    if pede is None:
        return None
    papeis = []                                          # (sobreposição com a pergunta, papel) de cada ocorrência
    for alvo in alvos:
        oracao = next((o for o in oracoes if o[0] <= alvo[0] < o[1]), (0, len(t)))
        papel = _papel_no_intervalo(t, oracao, ocorrencias, alvo)
        papeis.append((_sobreposicao(pergunta_n, t[oracao[0]:oracao[1]]), papel))
    familia = {pede, OPOSTO[pede]}
    if pede in {"inicio", "fim"}:                        # início e fim valem para intervalos; mínimo e máximo também
        papeis = [(s, {"min": "inicio", "max": "fim"}.get(p, p)) for s, p in papeis]
    else:
        papeis = [(s, {"inicio": "min", "fim": "max"}.get(p, p)) for s, p in papeis]
    com_papel = [(s, p) for s, p in papeis if p in familia]
    if not com_papel:
        return None
    melhor = max(s for s, _ in com_papel)                # a ocorrência na oração que mais fala do assunto
    escolhidos = {p for s, p in com_papel if s == melhor}
    if pede in escolhidos:
        return None
    return {"regra": "R1", "motivo": "extremo",
            "explicacao": f"a pergunta pede {NOME[pede]}, e, no trecho citado, o valor da resposta é "
                          f"{NOME[OPOSTO[pede]]} (regra R1)"}


# ----------------------------------------------------------------------------------- R2: a faixa de prazo
DIAS = {"dia": 1, "dias": 1, "mes": 30, "meses": 30, "ano": 360, "anos": 360}
_U = r"(dias?|meses|mes|anos?)"


def _dias(n: str, unidade: str | None) -> int:
    return int(n) * DIAS.get(unidade or "dias", 1)


def _faixa_da_pergunta(p: str) -> tuple[float, float] | None:
    """O prazo de que a pergunta fala, como intervalo em dias: "com 200 dias" -> (200, 200); "até 180 dias" ->
    (180, 180), o limite da faixa pedida; "acima de 6 meses" -> (181, 181), o primeiro dia depois dele."""
    m = re.search(rf"\bde (\d+) {_U}?\s*(?:a|ate) (\d+) {_U}", p)
    if m:
        unidade = m.group(2) or m.group(4)
        return _dias(m.group(1), unidade), _dias(m.group(3), m.group(4))
    m = re.search(rf"\b(?:acima de|mais de|superior a) (\d+) {_U}", p)
    if m:
        d = _dias(m.group(1), m.group(2)) + 1
        return d, d
    m = re.search(rf"\bate (\d+) {_U}", p)
    if m:
        d = _dias(m.group(1), m.group(2))
        return d, d
    m = re.search(rf"\bcom (\d+) {_U}|\b(\d+) {_U} de aplicac", p)
    if m:
        d = _dias(m.group(1) or m.group(3), m.group(2) or m.group(4))
        return d, d
    return None


def _faixa_do_valor(oracao: str) -> tuple[float, float] | None:
    """A faixa de prazo a que o valor se aplica, na sua oração: "prazo de até 180 dias", "prazo de 181 dias até
    360 dias", "prazo de 12 meses e um dia até 24 meses", "prazo acima de 720 dias"."""
    m = re.search(rf"\bprazo de (\d+) {_U}( e (?:um|1) dia)? ate (\d+) {_U}", oracao)
    if m:
        return _dias(m.group(1), m.group(2)) + (1 if m.group(3) else 0), _dias(m.group(4), m.group(5))
    m = re.search(rf"\bprazo (?:de )?ate (\d+) {_U}", oracao)
    if m:
        return 0, _dias(m.group(1), m.group(2))
    m = re.search(rf"\bprazo (?:acima de|superior a) (\d+) {_U}", oracao)
    if m:
        return _dias(m.group(1), m.group(2)), float("inf")
    return None


def _r2(pergunta_n, t, oracoes, alvos) -> dict | None:
    q = _faixa_da_pergunta(pergunta_n)
    if q is None:
        return None
    faixas = []
    for alvo in alvos:
        a, b = next((o for o in oracoes if o[0] <= alvo[0] < o[1]), (0, len(t)))
        faixas.append(_faixa_do_valor(t[alvo[0]:b]) or _faixa_do_valor(t[a:b]))
    if any(f is None or (f[0] <= q[0] and q[1] <= f[1]) for f in faixas):
        return None                                      # alguma ocorrência vale para o prazo da pergunta
    return {"regra": "R2", "motivo": "faixa",
            "explicacao": "no trecho citado, o valor da resposta vale para uma faixa de prazo que não é a da "
                          "pergunta (regra R2)"}


# --------------------------------------------------------------------------------------- R3: o assunto
# Assuntos que distinguem uma regra de outra na corretora. Se a pergunta trata de um deles, o trecho citado
# tem de tratar também (no título, na seção ou no texto). A lista é curta de propósito: cresce com as fontes.
ASSUNTOS = {
    "ações e bolsa": r"\bacoes\b|\bbolsas? de valores\b|\bem bolsa\b|\bmercados? a vista\b",  # mesmo assunto
    "fundos": r"\bfundos?\b|\bquotas?\b|\bcotas?\b|\bcotistas?\b",
    "juros sobre capital próprio": r"\bjcp\b|juros sobre (?:o )?capital proprio",
    "day trade": r"\bday ?trade\b",
    "come-cotas": r"\bcome ?-?cotas\b",
    "DARF": r"\bdarf\b",
    "CDB": r"\bcdb\b",
    "multa": r"\bmultas?\b",
    "fundo imobiliário": r"\bfii\b|fundos? imobiliarios?",
    "fundo de índice": r"\betf\b|fundos? de indice",
    "Tesouro Renda+": r"\brenda ?\+|\brenda mais\b",
    "previdência": r"\bprevidencia\b|\bpgbl\b|\bvgbl\b",
    "poupança": r"\bpoupanca\b",
    "LCI e LCA": r"\blci\b|\blca\b",
    "debêntures": r"\bdebentures?\b",
    "criptoativos": r"\bcripto",
}


def _r3(pergunta_n, unidade) -> dict | None:
    fonte = _norm(" ".join(unidade.get(c) or "" for c in ("nome_fonte", "secao", "titulo", "texto")))
    for assunto, padrao in ASSUNTOS.items():
        if re.search(padrao, pergunta_n) and not re.search(padrao, fonte):
            return {"regra": "R3", "motivo": "assunto",
                    "explicacao": f"a pergunta trata de {assunto}, e o trecho citado não fala disso (regra R3)"}
    return None


# ------------------------------------------------------------------------------------------- o controle
APROVADO = {"regra": None, "motivo": None, "explicacao": "papel do valor conferido (extremo, faixa e assunto)"}
FORA = {"regra": None, "motivo": None, "explicacao": "papel do valor: nada a conferir"}


class Papel:
    nome = "papel"
    descricao = "Papel do valor (P): o papel do valor na frase da fonte, extremo (R1), faixa (R2) e assunto (R3); fora do protocolo"
    precisa_amostras = False                 # olha só a resposta gulosa e o trecho citado

    def avaliar(self, gulosa, amostras, tipo, contexto, tau, pergunta=""):
        if not gulosa or gulosa.get("status") != "RESPONDE" or not pergunta:
            return True, FORA
        tipo = tipo or base.inferir_tipo(gulosa["resposta"])
        if tipo in (None, "booleano"):
            return True, FORA
        rotulo = re.fullmatch(r"\s*\[?T(\d+)\]?\s*", gulosa.get("citacao") or "", re.IGNORECASE)
        if not rotulo or not 1 <= int(rotulo.group(1)) <= len(contexto):
            return True, FORA                    # citação inválida: é a V2 que barra
        unidade = contexto[int(rotulo.group(1)) - 1]
        valor = base.valores(gulosa["resposta"], tipo)
        t = _norm(f"{unidade.get('titulo') or ''}\n{unidade.get('texto') or ''}")
        ocorrencias = _ocorrencias(t, tipo)
        alvos = [o for o in ocorrencias if valor and o[2] == valor[0]]
        if not alvos:
            return True, FORA                    # valor fora do trecho: é a V3 que barra
        p = _norm(pergunta)
        oracoes = _oracoes(t)
        for regra in (lambda: _r1(p, t, oracoes, ocorrencias, alvos), lambda: _r2(p, t, oracoes, alvos),
                      lambda: _r3(p, unidade)):
            reprovacao = regra()
            if reprovacao:
                return False, reprovacao
        return True, APROVADO
