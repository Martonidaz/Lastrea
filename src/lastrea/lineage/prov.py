"""O PROV de uma consulta (22/11, decisão do Daniel): a história de uma resposta no modelo do W3C.

O modelo PROV (MOREAU; MISSIER, 2013) organiza a proveniência em três tipos de elemento:
  - a ENTIDADE é uma coisa: a pergunta, um trecho, o contexto, a resposta do modelo, a resposta entregue;
  - a ATIVIDADE é uma ação com início e fim, que usa e gera entidades: a busca, a chamada ao modelo, um portão;
  - o AGENTE é quem responde pela atividade: a API da Lastrea, o modelo, quem perguntou.
As relações têm os nomes do PROV (RELACOES, abaixo, diz que tipo de elemento cada uma liga):
  used (a atividade usou a entidade), wasGeneratedBy (a entidade foi gerada pela atividade), wasDerivedFrom (a entidade
  veio de outra), wasAssociatedWith (a atividade foi feita pelo agente) e wasAttributedTo (a entidade é do agente).

Quem usa: a rota GET /admin/consultas/{id}/prov (admin_panel/routes.py), que o painel desenha no detalhe da consulta.
Tudo sai do registro da consulta (o que rodou de verdade, com o modelo e os embeddings gravados em `execucao`); nada é
recalculado. O e-mail de quem perguntou vira o pseudônimo (governança), e o valor barrado não entra: o PROV é para ver
o caminho, e o valor barrado fica só no registro.
"""

from lastrea.configuration import VARIANTES
from lastrea.governance import pseudonimo

RELACOES = {  # tipo: (o tipo do elemento de origem, o do elemento de destino)
    "used": ("atividade", "entidade"),
    "wasGeneratedBy": ("entidade", "atividade"),
    "wasDerivedFrom": ("entidade", "entidade"),
    "wasAssociatedWith": ("atividade", "agente"),
    "wasAttributedTo": ("entidade", "agente"),
}
PORTOES = {"validacao": "Validação (V1, V2, V3)", "papel": "Papel do valor (P)", "consistencia": "Consistência (C)"}


def da_consulta(linha: dict, detalhe: dict) -> dict:
    """O grafo PROV da consulta: {consulta, entidades, atividades, agentes, relacoes}. `linha` é a do registro (com
    `detalhes`); `detalhe`, o que a rota /admin/consultas/{id} devolve (o contexto com a fonte e o trecho citado)."""
    d = linha["detalhes"]
    ex = d.get("execucao") or {}
    v = next((x for x in VARIANTES if x.id == linha["variante"]), None)
    controles = d.get("controles") or {}
    entidades, atividades, agentes, relacoes = [], [], [], []

    def ent(i, rotulo, detalhe="", **extra):
        entidades.append({"id": i, "rotulo": rotulo, "detalhe": detalhe, **extra})

    def ati(i, rotulo, detalhe="", **extra):
        atividades.append({"id": i, "rotulo": rotulo, "detalhe": detalhe, **extra})

    def age(i, rotulo, detalhe="", **extra):
        agentes.append({"id": i, "rotulo": rotulo, "detalhe": detalhe, **extra})

    def r(tipo, de, para):
        relacoes.append({"tipo": tipo, "de": de, "para": para})

    # os agentes
    quem = pseudonimo(linha.get("usuario")) if linha.get("usuario") else None
    # na tela, "quem perguntou": o pseudônimo (pessoa:xxxx) fica num campo à parte, para quem administra (22/11)
    age(
        "pessoa",
        "quem perguntou" if quem else "quem perguntou (anônimo)",
        "a identidade fica protegida (um pseudônimo)" if quem else "o chat sem login não diz quem",
        pseudonimo=quem,
    )
    age("lastrea", "API da Lastrea", f"a variante {v.nome if v else linha['variante']}")
    age("modelo", ex.get("modelo") or "o modelo", "o modelo de linguagem, neste computador")

    # a pergunta e a recepção
    ent("pergunta", "a pergunta", linha["pergunta"])  # o texto inteiro aparece uma vez, no começo da história
    r("wasAttributedTo", "pergunta", "pessoa")
    ati("recepcao", "Recepção", "a API conferiu a chave e pôs a pergunta na fila")
    r("used", "recepcao", "pergunta")
    r("wasAssociatedWith", "recepcao", "lastrea")

    # a busca e o contexto (só nas variantes com a base)
    contexto = detalhe.get("contexto") or []
    if detalhe.get("busca"):
        age(
            "embeddings",
            ex.get("embed") or "o modelo de vetores",
            "transforma a pergunta e os trechos em vetores (a busca densa)",
        )
        ent(
            "indice",
            "o índice da base",
            "a camada Serving: a busca por palavras e por significado, feita antes, uma vez",
        )
        ati("busca", "Busca", f"as duas buscas e a fusão; os {len(contexto)} trechos do contexto")
        r("used", "busca", "pergunta")
        r("used", "busca", "indice")
        r("wasAssociatedWith", "busca", "lastrea")
        if v is None or v.recuperador in ("hibrida", "densa"):
            r("wasAssociatedWith", "busca", "embeddings")
        ent("contexto", f"Contexto ({len(contexto)} trechos)", "os trechos colados na instrução do modelo")
        r("wasGeneratedBy", "contexto", "busca")
        fontes = {}
        for t in contexto:
            if t.get("ausente"):
                continue
            # o rótulo em palavras ("trecho T2, de Regras do Tesouro Direto, Horários"); o identificador fica no detalhe
            ent(
                f"trecho:{t['id']}",
                f"trecho {t['rotulo']}, de {t.get('nome_fonte') or t['fonte']}"
                + (f": {t['titulo']}" if t.get("titulo") else ""),
                f"o trecho {t['id']} da base",
                fonte=t["fonte"],
            )
            r("wasDerivedFrom", "contexto", f"trecho:{t['id']}")
            fontes.setdefault(t["fonte"], t.get("nome_fonte") or t["fonte"])
            r("wasDerivedFrom", f"trecho:{t['id']}", f"fonte:{t['fonte']}")
        for f, nome in fontes.items():
            ent(f"fonte:{f}", nome, "o documento original, guardado na Landing com o SHA-256")

    # a chamada ao modelo: a gulosa
    ati("chamada", "Chamada ao modelo (T = 0)", "o modelo escolhe sempre a palavra mais provável")
    r("used", "chamada", "pergunta")
    if detalhe.get("busca"):
        r("used", "chamada", "contexto")
    r("wasAssociatedWith", "chamada", "modelo")
    ent("gulosa", "Resposta do modelo", "a primeira resposta, antes dos portões")
    r("wasGeneratedBy", "gulosa", "chamada")
    citado = detalhe.get("citado")
    if citado and not citado.get("ausente") and any(e["id"] == f"trecho:{citado['id']}" for e in entidades):
        r("wasDerivedFrom", "gulosa", f"trecho:{citado['id']}")

    # os portões, na ordem em que rodaram (os que rodaram estão em `controles`); as amostras antes da consistência
    for nome in (c for c in ("validacao", "papel", "consistencia") if c in controles):
        if nome == "consistencia":
            ati("amostragem", f"Amostras ({ex.get('m') or 5}, T = 0,7)", "o modelo sorteia entre as palavras prováveis")
            r("used", "amostragem", "pergunta")
            if detalhe.get("busca"):
                r("used", "amostragem", "contexto")
            r("wasAssociatedWith", "amostragem", "modelo")
            ent("amostras", "As amostras", "as respostas sorteadas, comparadas com a primeira")
            r("wasGeneratedBy", "amostras", "amostragem")
        c = controles[nome]
        ati(
            nome,
            PORTOES[nome],
            ("aprovou" if c.get("aprovou") else "barrou") + (f": {c['explicacao']}" if c.get("explicacao") else ""),
        )
        r("used", nome, "gulosa")
        if nome == "consistencia":
            r("used", nome, "amostras")
        elif detalhe.get("busca"):
            r("used", nome, "contexto")
        r("wasAssociatedWith", nome, "lastrea")

    # a entrega: a resposta, ou a abstenção com o motivo (sem o valor barrado)
    ati("entrega", "Entrega", f"registrada como a consulta nº {linha['id']}", quando=linha["em"])
    r("used", "entrega", "gulosa")
    r("wasAssociatedWith", "entrega", "lastrea")
    if linha["entregou"]:
        ent(
            "resposta",
            f"Resposta: {linha.get('resposta')}",
            "entregue ao usuário, com a fonte"
            if detalhe.get("busca")
            else "entregue ao usuário, sem fonte (o modelo sozinho)",
        )
        r("wasDerivedFrom", "resposta", "gulosa")
    else:
        motivo = d.get("explicacao") or linha.get("motivo") or "não entregue"
        ent("resposta", "Não encontrei", f"abstenção: {motivo}")
    r("wasGeneratedBy", "resposta", "entrega")
    r("wasAttributedTo", "resposta", "lastrea")
    return {
        "consulta": linha["id"],
        "entidades": entidades,
        "atividades": atividades,
        "agentes": agentes,
        "relacoes": relacoes,
    }
