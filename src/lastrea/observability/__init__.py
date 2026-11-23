"""Observabilidade da Lastrea em uso: saber, sem abrir o código, o que o sistema está fazendo, quanto demora cada
parte e quando algo foge do normal.

Duas peças, cada uma para uma pergunta (o /metrics, para o Prometheus, saiu em 22/11: nada no TCC o usava):

  eventos     "o que aconteceu?"  Uma linha JSON por consulta em lastrea/data/events.jsonl (o log estruturado):
              quando, o número da consulta no registro, a variante, a decisão, o motivo, as chamadas ao modelo, o
              tempo de cada etapa e a execução (modo, modelo, τ). A pessoa aparece só por um pseudônimo, e a pergunta
              não aparece: um log costuma ser copiado para outros lugares, e não deve levar dados pessoais.
  alertas     "o que precisa de atenção agora?"  Regras simples sobre as últimas consultas e os componentes, com os
              limites em lastrea/domain/brokerage/data_policy.json ("alertas"): o modelo fora do ar, falhas técnicas, "Não
              encontrei" demais, lentidão, fonte vencida, verificação de dados falhando, avaliações negativas.

Por que esses limites. "Não encontrei" acima de 60% nas últimas 20: no teste do TCC, o artefato se absteve em 34 de
74 perguntas (46%), com 27% delas sem resposta na base; bem acima disso, as perguntas provavelmente saíram do que a
base cobre. O p90 do artefato acima de 240 s: no experimento, a média foi de 134 s (estudo 07). São pontos de
partida, para ajustar com o uso; o importante é que estejam escritos, e não na cabeça de alguém.

Nada aqui muda uma decisão: só lê o registro e os componentes."""

import json
import threading
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from lastrea.governance import pseudonimo

ETAPAS = ("busca", "gulosa", "amostras", "controles")


class Eventos:
    """O log estruturado: uma linha JSON por evento, acrescentada no fim do arquivo (nunca reescrito)."""

    def __init__(self, arquivo: Path):
        self.arquivo = Path(arquivo)
        self.trava = threading.Lock()

    def escrever(self, evento: dict) -> None:
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        linha = json.dumps(evento, ensure_ascii=False, separators=(",", ":"))
        with self.trava, open(self.arquivo, "a", encoding="utf-8") as f:
            f.write(linha + "\n")


def evento(consulta_id: int, resultado, variante: str, usuario: str | None, execucao: dict) -> dict:
    """O evento de uma consulta: tudo o que a operação precisa, nada que identifique a pessoa ou a pergunta."""
    return {
        "em": datetime.now(UTC).isoformat(timespec="seconds"),
        "tipo": "consulta",
        "consulta": consulta_id,
        "variante": variante,
        "entregou": bool(resultado.entregou),
        "motivo": resultado.motivo,
        "chamadas": resultado.chamadas,
        "segundos": round(resultado.segundos, 3),
        "etapas": getattr(resultado, "etapas", {}),
        "s": resultado.s,
        "pessoa": pseudonimo(usuario),
        **execucao,
    }


def _percentil(valores: list[float], p: float) -> float | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    k = max(0, min(len(ordenados) - 1, -(-p * len(ordenados) // 100) - 1))
    return ordenados[int(k)]


def tempos_por_etapa(linhas: list[dict]) -> dict:
    """Para cada variante: a mediana e o p90 de cada etapa (só as consultas que passaram por ela) e quanto do
    tempo total cada etapa ocupa. As consultas gravadas antes de 23/10/2026 não têm as etapas e ficam de fora."""
    por_variante = defaultdict(lambda: defaultdict(list))
    for r in linhas:
        for etapa, seg in (r.get("etapas") or {}).items():
            por_variante[r["variante"]][etapa].append(seg)
    saida = {}
    for variante, etapas in por_variante.items():
        total = sum(sum(v) for v in etapas.values()) or 1.0
        saida[variante] = {
            e: {"n": len(v), "mediana": _percentil(v, 50), "p90": _percentil(v, 90), "fracao": round(sum(v) / total, 3)}
            for e, v in etapas.items()
        }
    return saida


def alertas(
    linhas: list[dict],
    componentes: dict,
    ficha: list[dict],
    verificacoes: list[dict],
    avaliacoes: list[dict],
    pol: dict,
    artefato: str = "base-com-controles",
) -> list[dict]:
    """O que precisa de atenção agora, os críticos primeiro. Cada alerta, no formato do painel (08/11):

    nivel     "crítico" (algo deixou de funcionar) ou "atenção" (funciona, mas pede um olhar);
    titulo    a frase curta ("o chat não responde"): o catálogo de diagnóstico casa pelo começo dela;
    detalhe   o que aconteceu, com os números e os endereços;
    impacto   o que isso muda para quem usa;
    comando   o comando de terminal que resolve, quando há um (desde 18/11, o Ollama e o chat se ligam pelo painel);
    onde      a parte do painel em que se vê e se resolve."""
    lim, saida = pol["alertas"], []

    def alerta(nivel: str, titulo: str, detalhe: str, impacto: str, onde: str, comando: str | None = None) -> None:
        saida.append(
            {"nivel": nivel, "titulo": titulo, "detalhe": detalhe, "impacto": impacto, "onde": onde, "comando": comando}
        )

    def data(iso: str | None) -> str:  # "2026-10-11" -> "11/10/2026"
        return "/".join(reversed(iso.split("-"))) if iso else "—"

    modelo, chat = componentes.get("modelo", {}), componentes.get("chat", {})
    inte = componentes.get("integridade", {})
    if not inte.get("ok", True):
        partes = [
            f"{nome}: {x.get('erro') or 'diferente do conferido'}"
            for nome, x in inte.items()
            if isinstance(x, dict) and not x.get("ok")
        ]
        alerta(
            "crítico",
            "o código ou os modelos diferem da versão congelada",
            f"A versão em execução não confere com a registrada ({'; '.join(partes)}).",
            "As respostas podem diferir das que foram validadas.",
            "servicos",
        )
    if not modelo.get("ok", True):
        alerta(
            "crítico",
            "o modelo não responde",
            f"O Ollama não respondeu em {modelo.get('endereco') or 'http://127.0.0.1:11434'}, ou falta um dos "
            "modelos (o de respostas ou o de embeddings).",
            "As perguntas recebem uma mensagem de erro em vez da resposta.",
            "servicos",
        )  # ADR-0018: o botão em Operação › Serviços liga
    if not chat.get("ok", True):
        alerta(
            "atenção",
            "o chat não responde",
            f"O Open WebUI não respondeu em {chat.get('endereco') or 'http://127.0.0.1:3000'}.",
            "Os usuários não conseguem enviar perguntas; a API e este painel continuam funcionando.",
            "servicos",
        )  # ADR-0018: o botão em Operação › Serviços liga
    for v in verificacoes:
        if not v["ok"]:
            nome = v["nome"][:1].upper() + v["nome"][1:]
            alerta(
                "crítico",
                f"verificação de dados falhou ({v['camada']})",
                f"{nome}: {v['detalhe'].rstrip('.')}.",
                "A base em uso pode não ser a que foi conferida.",
                "linhagem",
            )  # 23/11: os portões, no cartão da base
    for f in ficha:
        if f["situacao"] == "vencida":
            alerta(
                "atenção",
                f"fonte vencida: {f['nome']}",
                f"A vigência foi conferida em {data(f['conferida_em'])}, e o prazo para a nova conferência terminou "
                f"em {data(f['revisar_ate'])}. Fonte: {f['url']}.",
                "As respostas podem citar uma regra que mudou no site da fonte.",
                "fontes",
            )
        elif f["situacao"] == "revisar em breve":
            alerta(
                "atenção",
                f"fonte a revisar: {f['nome']}",
                f"O prazo para conferir a vigência termina em {data(f['revisar_ate'])} (faltam {f['faltam_dias']} dias).",
                "Nenhum por enquanto: é um lembrete para conferir a fonte no site.",
                "fontes",
            )
    ultimas = linhas[-lim["ultimas_consultas"] :]
    falhas = sum(1 for r in ultimas if r["motivo"] == "falha_tecnica")
    if falhas >= lim["falhas_tecnicas_critico"]:
        alerta(
            "crítico",
            f"{falhas} falhas técnicas nas últimas {len(ultimas)} consultas",
            "O modelo devolveu respostas cortadas ou fora do formato (o registro está em lastrea/data/ollama.log).",
            "Essas consultas terminaram sem resposta.",
            "consultas",
        )
    elif falhas >= lim["falhas_tecnicas_atencao"]:
        alerta(
            "atenção",
            f"{falhas} falha técnica nas últimas {len(ultimas)} consultas",
            "Uma resposta do modelo veio cortada ou fora do formato.",
            "Essa consulta terminou sem resposta.",
            "consultas",
        )
    com_controles = [r for r in ultimas if r["variante"] != "base-sem-controles"]
    if len(com_controles) >= 10:
        taxa = sum(not r["entregou"] for r in com_controles) / len(com_controles)
        if taxa > lim["nao_encontrei_max"]:
            alerta(
                "atenção",
                f"'Não encontrei' em {taxa:.0%} das últimas consultas",
                f"O limite da política é {lim['nao_encontrei_max']:.0%}: as perguntas podem estar fora do que a base "
                "cobre, ou um portão está barrando demais.",
                'Os usuários recebem "não encontrei" com mais frequência que o esperado.',
                "consultas",
            )
    tempos = [r["segundos"] for r in ultimas if r["variante"] == artefato]
    p90 = _percentil(tempos, 90)
    if len(tempos) >= 5 and p90 > lim["p90_artefato_s"]:
        alerta(
            "atenção",
            f"respostas lentas: p90 de {p90:.0f} s",
            f"Nove em cada dez das últimas respostas com os controles levaram até {p90:.0f} s; o limite da política "
            f"é {lim['p90_artefato_s']} s.",
            "Os usuários esperam mais que o previsto; outro programa pode estar usando o processador.",
            "visao",
        )
    recentes = avaliacoes[-lim["ultimas_consultas"] :]
    if len(recentes) >= 5:
        negativas = sum(a["nota"] < 0 for a in recentes) / len(recentes)
        if negativas > lim["avaliacoes_negativas_max"]:
            alerta(
                "atenção",
                f"{negativas:.0%} das últimas avaliações são negativas",
                f"O limite da política é {lim['avaliacoes_negativas_max']:.0%}; os comentários estão na visão geral.",
                "Os usuários não estão satisfeitos com parte das respostas.",
                "visao",
            )
    return sorted(saida, key=lambda a: a["nivel"] != "crítico")
