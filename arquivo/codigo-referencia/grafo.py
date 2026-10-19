"""Orquestração em LangGraph: Coordenador, Recuperação, Geração e Monitoramento de Incerteza."""
from collections.abc import Callable
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from entropia import agrupar, entropia_normalizada
from geracao import ler


class Estado(TypedDict, total=False):
    pergunta: str
    config: str               # "B0" | "B1" | "B2" | "B3"
    fragmentos: list[dict]
    amostras: list[str]       # saídas brutas (JSON) do gerador
    agrupamentos: list[list[int]]
    se_norm: float
    resposta: dict            # saída lida da resposta entregue (ou da que seria entregue)
    decisao: str              # "entregar" | "abster_gerador" | "abster_entropia" | "falha_tecnica"


def texto_para_juiz(d: dict) -> str:
    """O juiz compara a resposta E os dispositivos citados."""
    return f"{d['resposta']} Fundamento: {'; '.join(d['dispositivos'])}"


def montar_grafo(recuperar: Callable[[str], list[dict]],
                 gerar: Callable[[str, list[dict], float, int], str],
                 juiz_para: Callable[[str], Callable[[str, str], bool]],
                 m: int, temperatura: float, theta: float, semente_base: int = 2026):
    """Dependências entram por parâmetro: no teste, funções falsas; no experimento, as reais."""

    def coordenador(estado: Estado) -> Estado:
        return {}                                        # só roteia; não altera o estado

    def rota_inicial(estado: Estado) -> str:
        return "geracao" if estado["config"] == "B0" else "recuperacao"

    def recuperacao(estado: Estado) -> Estado:
        return {"fragmentos": recuperar(estado["pergunta"])}

    def geracao(estado: Estado) -> Estado:
        frag = estado.get("fragmentos", [])
        if estado["config"] in ("B0", "B1"):             # amostra única, temperatura 0
            return {"amostras": [gerar(estado["pergunta"], frag, 0.0, semente_base)]}
        return {"amostras": [gerar(estado["pergunta"], frag, temperatura, semente_base + j)
                             for j in range(m)]}

    def rota_pos_geracao(estado: Estado) -> str:
        return "monitor" if estado["config"] in ("B2", "B3") else "decisao"

    def monitor(estado: Estado) -> Estado:
        lidas = [ler(a) for a in estado["amostras"]]
        textos = [texto_para_juiz(d) for d in lidas]
        grupos = agrupar(textos, juiz_para(estado["pergunta"]),
                         chaves=[d["status"] for d in lidas])
        maior = max(grupos, key=len)                     # 1º máximo: desempate determinístico
        return {"agrupamentos": grupos, "se_norm": entropia_normalizada(grupos),
                "resposta": lidas[maior[0]]}

    def decisao(estado: Estado) -> Estado:
        resposta = estado.get("resposta") or ler(estado["amostras"][0])
        if resposta["status"] == "FALHA":                 # JSON inválido ou cortado
            return {"resposta": resposta, "decisao": "falha_tecnica"}
        if resposta["status"] != "RESPONDE":
            return {"resposta": resposta, "decisao": "abster_gerador"}
        if estado["config"] == "B3" and estado["se_norm"] > theta:
            return {"resposta": resposta, "decisao": "abster_entropia"}
        return {"resposta": resposta, "decisao": "entregar"}

    g = StateGraph(Estado)
    for nome, fn in [("coordenador", coordenador), ("recuperacao", recuperacao),
                     ("geracao", geracao), ("monitor", monitor), ("decisao", decisao)]:
        g.add_node(nome, fn)
    g.add_edge(START, "coordenador")
    g.add_conditional_edges("coordenador", rota_inicial, ["recuperacao", "geracao"])
    g.add_edge("recuperacao", "geracao")
    g.add_conditional_edges("geracao", rota_pos_geracao, ["monitor", "decisao"])
    g.add_edge("monitor", "decisao")
    g.add_edge("decisao", END)
    return g.compile()
