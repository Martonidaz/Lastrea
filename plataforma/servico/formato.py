"""O texto que o usuário comum lê no chat, em Markdown (o Open WebUI formata).

Entregue: o valor em negrito, a fonte (com o link oficial), a frase do trecho citado onde o valor aparece e,
em itálico, o que os controles conferiram. Barrada: "Não encontrei", o motivo e o que a base cobre — sem o
valor que os controles barraram, que o usuário poderia tomar como resposta."""
from ..nucleo.congelado import base

LIMITE_FRASE = 300      # caracteres da frase citada


def frase_com_valor(unidade: dict, resposta: str, tipo: str | None) -> str | None:
    """A frase do trecho citado em que o valor da resposta aparece: a prova que o usuário pode conferir. As
    frases são cortadas pela regra do código congelado (pontuação, espaço e maiúscula: base.RE_FIM_DE_FRASE)."""
    alvo = base.valores(resposta, tipo) if tipo else []
    if not alvo:
        return None
    for linha in base.conteudo(unidade).splitlines():
        for frase in base.RE_FIM_DE_FRASE.split(linha.strip()):
            if alvo[0] in base.valores(frase, tipo):
                return frase if len(frase) <= LIMITE_FRASE else frase[:LIMITE_FRASE - 1] + "…"
    return None


def cobertura(fontes: list[dict]) -> str:
    return ("A base responde perguntas de resposta curta (um percentual, um valor em reais, um prazo, um horário, "
            "um número, ou sim/não) sobre: " + "; ".join(f["nome"] for f in fontes) + ".")


def texto(resultado, fontes: list[dict], com_controles: bool) -> str:
    if not resultado.entregou:
        return (f"Não encontrei na base uma resposta confiável para essa pergunta.\n\n"
                f"Motivo: {resultado.explicacao}.\n\n{cobertura(fontes)}")
    partes = [f"**{resultado.resposta}**"]
    u = resultado.citacao
    if u:
        url = next((f["url"] for f in fontes if f["fonte"] == u["fonte"]), None)
        nome = f"[{u['nome_fonte']}]({url})" if url else u["nome_fonte"]
        partes.append(f"Fonte: {nome}, {u['titulo']} ({u['id']})")
        frase = frase_com_valor(u, resultado.resposta, resultado.tipo)
        if frase:
            partes.append(f"> {frase}")
    else:
        partes.append("Fonte: o modelo não indicou um trecho válido.")
    partes.append(f"*Conferido: {resultado.explicacao}.*" if com_controles else
                  "*Sem controle: esta resposta não foi conferida (variante só para comparação).*")
    return "\n\n".join(partes)
