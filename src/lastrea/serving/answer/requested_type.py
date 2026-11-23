"""Que tipo de valor a pergunta pede: percentual, valor (em reais), prazo, horário, sim/não ou número?

No experimento, o tipo vinha do gabarito, e a regra V1 conferia se a resposta era um valor DO TIPO PEDIDO
("1.000.000,00" sem "R$" não é um valor em reais). No chat não há gabarito, e tirar o tipo da própria
resposta esvazia a V1: toda resposta tem o tipo dela mesma. Estas regras olham a pergunta: a palavra
interrogativa (qual, quanto, quantos, como, "até que", "a partir de que"...) e o substantivo logo depois dela,
o foco ("qual a ALÍQUOTA", "quantos DIAS", "até que HORÁRIO"). Sem palavra interrogativa, a pergunta é de sim
ou não ("Um CDB é coberto pelo FGC?"); com uma que não pede valor ("como funciona?"), o tipo fica em aberto.

São regras simples, escritas olhando as 106 perguntas do gabarito; por isso a taxa de acerto medida nelas
(no lastrea/tests/test_system.py) é otimista. Uma pergunta que as regras não reconhecem dá None, e o pipeline usa o
tipo que a resposta expressa, como o `perguntar` congelado."""

import re

from lastrea.frozen import base

# a palavra interrogativa, um verbo de ligação e um artigo opcionais, e o foco (texto já normalizado)
INTERROGATIVA = re.compile(
    r"\b(?P<palavra>qual|quais|quantos|quantas|quanto|quanta|como|onde|quando"
    r"|(?:de|em|a|ate|com|por|para) que)\b"
    r"(?:\s+(?:e|foi|era|sera|seria)\b)?(?:\s+(?:o|a|os|as)\b)?(?:\s+(?P<foco>[a-z0-9-]+))?"
)
# o foco -> o tipo, comparando o começo da palavra ("dia" vale para "dias"); a primeira lista que casar vence
FOCOS = (
    ("prazo", ("prazo", "dia", "mes", "ano", "semana", "periodicidade", "tempo", "carencia")),
    (
        "percentual",
        (
            "aliquota",
            "taxa",
            "percentual",
            "porcentagem",
            "rentabilidade",
            "rendimento",
            "margem",
            "indice",
            "iof",
            "multa",
            "juro",
        ),
    ),
    (
        "valor",
        ("valor", "teto", "limite", "ganho", "lucro", "prejuizo", "preco", "custo", "montante", "quantia", "saldo"),
    ),
    ("numero", ("vez", "digito", "salario", "idade", "codigo", "numero", "fracao", "quantidade")),
)


def classificar(pergunta: str) -> str | None:
    m = INTERROGATIVA.search(base.normalizar(pergunta))
    if not m:
        return "booleano"
    palavra, foco = m.group("palavra"), m.group("foco") or ""
    if palavra in ("quanto", "quanta"):  # "até quanto", "quanto custa": um valor; "quanto tempo": prazo
        return "prazo" if foco == "tempo" else "valor"
    if foco.startswith("hora"):  # "que horas" pede um horário; "quantas horas", um prazo
        return "prazo" if palavra.startswith("quant") else "horario"
    for tipo, raizes in FOCOS:
        if foco.startswith(raizes):
            return tipo
    return "numero" if palavra.startswith("quant") else None
