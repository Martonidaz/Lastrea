"""C2, a validação estrutural: V1 a resposta é um valor do tipo pedido; V2 a citação aponta para um trecho que
o modelo leu; V3 o valor está no trecho citado.

A DECISÃO é a do `base.validar` congelado: reprova pela primeira regra violada (é o que o experimento mediu, e o
lastrea/tests/test_system.py confere nas 106 perguntas). O RELATÓRIO, desde o TCC 20, traz todas as regras violadas
(`violacoes`): no padrão "parar no primeiro erro", o engenheiro corrigiria um defeito e só na pergunta seguinte
descobriria o outro. A V3 depende das outras duas (ela precisa de um valor, que vem da V1, e de um trecho citado,
que vem da V2); quando uma delas falha, a V3 vem como "não conferida", com aquilo de que depende. O teste é o
lastrea/tests/test_violations.py: nas 106 perguntas, a primeira violação do relatório é o motivo do `base.validar`."""
import re

from lastrea.frozen import base

PEDIDO = {"percentual": "um percentual", "valor": "um valor em reais", "prazo": "um prazo", "horario": "um horário",
          "booleano": "sim ou não", "numero": "um número"}
EXPLICACAO = {
    "formato": "a pergunta pede {pedido}, e a resposta do modelo não veio nesse formato (regra V1)",
    "formato_sem_tipo": "a resposta do modelo não é um valor curto (percentual, valor, prazo, horário, número ou "
                        "sim/não) (regra V1)",
    "citacao_inexistente": "a resposta não cita nenhum dos trechos que o modelo leu (regra V2)",
    "sem_ancoragem": "o valor da resposta não aparece no trecho que ela cita (regra V3)",
    "nao_conferida": "a regra V3 não pôde ser conferida, porque depende de {depende} (confira-a depois de corrigir)",
}
RE_ROTULO = re.compile(r"\s*\[?T(\d+)\]?\s*", re.IGNORECASE)     # a mesma leitura do `base.validar`


def violacoes(saida: dict | None, tipo: str | None, contexto: list[dict]) -> list[dict]:
    """Todas as regras violadas, na ordem V1, V2, V3: [{regra, motivo, depende_de?}]. Lista vazia = aprovada (ou o
    modelo não respondeu, o que já é abstenção). As regras são as mesmas do `base.validar`, uma a uma."""
    if saida is None or saida["status"] != "RESPONDE":
        return []
    tipo = tipo or "numero"
    lista = []
    v = base.valores(saida["resposta"], tipo)
    if not v:
        lista.append({"regra": "V1", "motivo": "formato"})
    rotulo = RE_ROTULO.fullmatch(saida.get("citacao", ""))
    citado = contexto[int(rotulo.group(1)) - 1] if rotulo and 1 <= int(rotulo.group(1)) <= len(contexto) else None
    if citado is None:
        lista.append({"regra": "V2", "motivo": "citacao_inexistente"})
    if tipo != "booleano":                                       # sim/não não tem valor a ancorar
        bloqueios = [x["regra"] for x in lista]
        if bloqueios:
            lista.append({"regra": "V3", "motivo": "nao_conferida", "depende_de": bloqueios})
        elif v[0] not in base.valores(base.conteudo(citado), tipo):
            lista.append({"regra": "V3", "motivo": "sem_ancoragem"})
    return lista


def explicar(x: dict, tipo: str | None) -> str:
    chave = "formato_sem_tipo" if x["motivo"] == "formato" and tipo is None else x["motivo"]
    return EXPLICACAO[chave].format(pedido=PEDIDO.get(tipo), depende=" e ".join(x.get("depende_de", [])))


class Validacao:
    nome = "validacao"
    descricao = "Validação (V): o formato do valor (V1), a citação existe (V2) e o valor está no trecho citado (V3)"
    precisa_amostras = False                 # olha só a resposta gulosa: decide antes de qualquer amostra

    def avaliar(self, gulosa, amostras, tipo, contexto, tau, pergunta=""):
        motivo = base.validar(gulosa, tipo or "numero", contexto)   # a decisão: a do experimento
        todas = [{**x, "explicacao": explicar(x, tipo)} for x in violacoes(gulosa, tipo, contexto)]
        if motivo is None:
            return True, {"motivo": None, "explicacao": "formato, citação e ancoragem conferidos", "violacoes": todas}
        return False, {"motivo": motivo, "explicacao": todas[0]["explicacao"], "violacoes": todas}
