"""O texto que o usuário comum lê no chat, em Markdown (o Open WebUI formata).

Escrito para o assessor, não para o engenheiro (Nielsen, heurística 2: a linguagem de quem usa). Os termos do TCC
(τ, s, V1 a V3) ficam no painel do administrador; aqui, cada controle diz o que conferiu em português simples, e só
o código da regra aparece entre parênteses, para o administrador achar o caso.

Entregue: o valor em negrito, a fonte (com o link oficial), a frase do trecho citado onde o valor aparece e o que
foi conferido antes de entregar.

Barrada: "Não encontrei", o porquê, **onde conferir na fonte** (o trecho mais próximo que a busca achou, sem
nenhum valor: a abstenção devolve o assessor à fonte, como diz o TCC) e o que a base cobre (Nielsen, heurística 9:
ajudar a reconhecer e a sair do erro). Nunca o valor que os controles barraram, que o usuário poderia tomar como
resposta.

Uma frase só por bloqueio (doc 21, M8): os bloqueios da validação (V1 a V3) usam a frase do próprio controle
congelado (controles/validacao.py), a mesma que o painel mostra. E a resposta do modelo é texto, não Markdown
(B27): os sinais que o Markdown interpreta são escapados, para que uma saída como "[clique](http://...)" ou "<img>"
apareça como texto, e não como link ou imagem."""

import re

from lastrea.frozen import base
from lastrea.gates.delivery.validation import EXPLICACAO, PEDIDO  # noqa: F401  (PEDIDO: uma fonte só, a do controle)

LIMITE_FRASE = 300  # caracteres da frase citada
RE_MARKDOWN = re.compile(r"([\\`*_{}\[\]<>()#+!|~])")  # os sinais que o Markdown (e o HTML) interpretam
RE_REGRA = re.compile(r"\s*\((regra [A-Z]\d)\)\s*$")


def escapar(texto: str) -> str:
    """O texto como texto: cada sinal do Markdown com uma barra antes, e as quebras de linha viram espaço (uma
    resposta curta não tem parágrafos; uma quebra abriria um título ou uma lista)."""
    return RE_MARKDOWN.sub(r"\\\1", " ".join(str(texto).split()))


def frase_com_valor(unidade: dict, resposta: str, tipo: str | None) -> str | None:
    """A frase do trecho citado em que o valor da resposta aparece: a prova que o usuário pode conferir. As
    frases são cortadas pela regra do código congelado (pontuação, espaço e maiúscula: base.RE_FIM_DE_FRASE)."""
    alvo = base.valores(resposta, tipo) if tipo else []
    if not alvo:
        return None
    for linha in base.conteudo(unidade).splitlines():
        for frase in base.RE_FIM_DE_FRASE.split(linha.strip()):
            if alvo[0] in base.valores(frase, tipo):
                return frase if len(frase) <= LIMITE_FRASE else frase[: LIMITE_FRASE - 1] + "…"
    return None


def cobertura(fontes: list[dict]) -> str:
    return (
        "A base responde perguntas de resposta curta (um percentual, um valor em reais, um prazo, um horário, "
        "um número, ou sim/não) sobre: " + "; ".join(f["nome"] for f in fontes) + "."
    )


def link_da_fonte(unidade: dict, fontes: list[dict]) -> str:
    """'[Nome da fonte](url oficial), título da unidade (id)'."""
    url = next((f["url"] for f in fontes if f["fonte"] == unidade["fonte"]), None)
    nome = f"[{unidade['nome_fonte']}]({url})" if url else unidade["nome_fonte"]
    return f"{nome}, {unidade['titulo']} ({unidade['id']})"


def conferido(controles: dict) -> str:
    """O que cada controle aprovado conferiu, em português simples."""
    partes = []
    for nome, r in controles.items():
        if nome == "validacao":
            partes.append("o valor tem o formato que a pergunta pede e está no trecho citado da fonte")
        elif nome == "consistencia":
            partes.append(f"perguntado de novo, o modelo repetiu o mesmo valor em {r['iguais']} de {r['m']} vezes")
        elif nome == "papel":
            if r.get("regra") is None and r.get("explicacao", "").startswith("papel do valor conferido"):
                partes.append("o valor responde ao que a pergunta pede (início ou fim, faixa de prazo e assunto)")
        else:
            partes.append(r.get("explicacao", nome))
    return "; ".join(partes)


def porque(resultado, sem_base: bool = False) -> str:
    """Por que a resposta não foi entregue, em português simples, com o código da regra entre parênteses."""
    motivo, controles = resultado.motivo or "", resultado.controles
    if motivo == "nao_consta" and sem_base:  # o modelo sozinho não leu trecho nenhum (18/11)
        return "o modelo, sem a base, disse que não sabe"
    if motivo == "nao_consta":
        return "o modelo leu os trechos mais próximos da base e não achou a resposta neles"
    if motivo == "falha_tecnica":
        return "a resposta do modelo veio incompleta ou fora do formato; vale perguntar de novo"
    if motivo.startswith("validacao:"):  # a frase do controle congelado, a mesma do painel
        gravada = controles.get("validacao", {}).get("explicacao")
        if gravada:
            return gravada
        chave = motivo.split(":", 1)[1]
        chave = "formato_sem_tipo" if chave == "formato" and PEDIDO.get(resultado.tipo) is None else chave
        return EXPLICACAO[chave].format(pedido=PEDIDO.get(resultado.tipo))
    if motivo == "consistencia":
        c = controles.get("consistencia", {})
        return (
            f"perguntado de novo {c.get('m', 5)} vezes, o modelo só repetiu o mesmo valor em {c.get('iguais', 0)}; "
            "uma resposta que muda a cada tentativa não é confiável (a regra C, de consistência)"
        )
    if motivo.startswith("papel"):
        explicacao = controles.get("papel", {}).get("explicacao", resultado.explicacao)
        regra = RE_REGRA.search(explicacao)
        return RE_REGRA.sub("", explicacao) + (f" ({regra.group(1)})" if regra else "")
    return resultado.explicacao


def texto(resultado, fontes: list[dict], com_controles: bool, indice=None, sem_base: bool = False) -> str:
    """O texto que o usuário lê. `sem_base` (18/11): o modelo sozinho, sem a base; não há fonte a mostrar, e o texto
    diz isso, em vez de "o modelo não indicou um trecho válido"."""
    if not resultado.entregou:
        partes = ["**Não encontrei uma resposta confiável na base.**", f"Por quê: {porque(resultado, sem_base)}."]
        if indice is not None and resultado.contexto:
            mais_perto = indice.unidades[indice.pos[resultado.contexto[0]]]
            partes.append(
                f"Para conferir na fonte: o trecho mais próximo que a busca achou é "
                f"{link_da_fonte(mais_perto, fontes)}. Ele pode não ter a resposta."
            )
        partes.append(cobertura(fontes) + " Ajuda dizer o produto, o prazo ou a situação exata.")
        return "\n\n".join(partes)
    partes = [f"**{escapar(resultado.resposta)}**"]
    u = resultado.citacao
    if sem_base:
        partes.append(
            "Fonte: nenhuma. O modelo respondeu com o que sabe, sem a base: nada liga esta resposta a uma fonte."
        )
    elif u:
        partes.append("Fonte: " + link_da_fonte(u, fontes))
        frase = frase_com_valor(u, resultado.resposta, resultado.tipo)
        if frase:
            partes.append(f"> {frase}")
    else:
        partes.append("Fonte: o modelo não indicou um trecho válido.")
    if com_controles:
        partes.append(f"*Conferido antes de entregar: {conferido(resultado.controles)}.*")
    else:
        partes.append("*Sem controle: esta resposta não foi conferida. Esta variante serve só para comparar.*")
    return "\n\n".join(partes)
