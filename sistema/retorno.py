"""O retorno dos usuários: as avaliações (👍 ou 👎, com o motivo e o comentário) que cada pessoa deu às respostas
no chat, lidas do banco do Open WebUI e ligadas à consulta do registro que gerou a resposta.

Por que isto existe. A base da Cerebras, a referência do TCC, é medida pelo uso: quantas perguntas recebe e se
as respostas ajudam. O TCC mede a Lastrea contra um gabarito, que só existe no laboratório; em uso, o sinal de
qualidade que sobra é o de quem pergunta. Uma resposta avaliada com 👎 é uma candidata a erro: o administrador a
abre no painel (a consulta passo a passo), confere na fonte e, se o erro se confirmar, ela vira uma pergunta do
próximo gabarito, como o TCC propõe para medir as melhorias.

Como a ligação é feita. O Open WebUI guarda cada avaliação na tabela `feedback` (data: rating, model_id, reason,
comment; meta: chat_id, message_id) e o texto de cada mensagem na tabela `chat_message` (ou, nas versões que não a
têm, dentro do JSON da conversa, na tabela `chat`). O registro da Lastrea guarda o texto que o usuário leu. Se os
dois textos são iguais, a avaliação é daquela consulta. Antes de comparar, sai o bloco
<details type="reasoning">...</details> que o Open WebUI guarda no começo da mensagem quando a resposta veio com o
andamento ao vivo (reasoning_content): o usuário viu esse bloco recolhido, mas ele não é a resposta.

Só leitura: o banco do chat é aberto em modo somente leitura (mode=ro), e nada aqui o altera. Conferido com o
Open WebUI 0.12.3; uma versão sem a tabela `feedback` devolve uma lista vazia."""
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


RE_RACIOCINIO = re.compile(r"<details\b[^>]*>.*?</details>", re.DOTALL | re.IGNORECASE)


def resposta_lida(conteudo: str | None) -> str:
    """O texto da resposta, sem os blocos recolhidos de andamento que o chat guarda junto."""
    return RE_RACIOCINIO.sub("", conteudo or "").strip()


def _tabelas(con) -> set[str]:
    return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


def _json(valor):
    if isinstance(valor, (dict, list)) or valor is None:
        return valor or {}
    try:
        return json.loads(valor)
    except (TypeError, ValueError):
        return {}


def _nota(valor) -> int | None:
    """+1 (👍), -1 (👎) ou None. O Open WebUI grava 1 ou -1 (às vezes como texto)."""
    try:
        n = float(valor)
    except (TypeError, ValueError):
        return None
    return 1 if n > 0 else -1 if n < 0 else None


def _texto_da_mensagem(con, tabelas: set, meta: dict) -> str | None:
    mensagem, conversa = meta.get("message_id"), meta.get("chat_id")
    if mensagem and "chat_message" in tabelas:
        r = con.execute("SELECT content FROM chat_message WHERE id = ?", (mensagem,)).fetchone()
        if r and r[0]:
            return r[0]
    if mensagem and conversa and "chat" in tabelas:
        r = con.execute("SELECT chat FROM chat WHERE id = ?", (conversa,)).fetchone()
        if r:
            m = _json(r[0]).get("history", {}).get("messages", {}).get(mensagem) or {}
            return m.get("content")
    return None


def avaliacoes(webui_db: Path, textos: dict[str, int] | None = None) -> list[dict]:
    """As avaliações, da mais antiga para a mais nova: {em, email, variante, nota, motivo, comentario, consulta}.
    `textos` é o mapa texto lido -> id da consulta (Registro.textos); sem ele, `consulta` fica None."""
    banco = Path(webui_db)
    if not banco.exists():
        return []
    textos = textos or {}
    with closing(sqlite3.connect(banco.as_uri() + "?mode=ro", uri=True)) as con:
        tabelas = _tabelas(con)
        if "feedback" not in tabelas:
            return []
        emails = dict(con.execute('SELECT id, email FROM "user"').fetchall()) if "user" in tabelas else {}
        linhas = con.execute("SELECT user_id, data, meta, created_at FROM feedback "
                             "WHERE type = 'rating' OR type IS NULL ORDER BY created_at").fetchall()
        saida = []
        for usuario, data, meta, criado in linhas:
            data, meta = _json(data), _json(meta)
            nota = _nota(data.get("rating"))
            if nota is None:
                continue
            texto = _texto_da_mensagem(con, tabelas, meta)
            saida.append({"em": datetime.fromtimestamp(int(criado or 0), timezone.utc).isoformat(timespec="seconds"),
                          "email": emails.get(usuario), "variante": data.get("model_id"), "nota": nota,
                          "motivo": data.get("reason") or None, "comentario": data.get("comment") or None,
                          "consulta": textos.get(resposta_lida(texto))})
    return saida


def resumo(lista: list[dict], n: int = 20) -> dict:
    """Quantas 👍 e 👎 por variante, e as n mais recentes (a mais nova primeiro)."""
    por_variante = {}
    for a in lista:
        v = por_variante.setdefault(a["variante"] or "?", {"positivas": 0, "negativas": 0})
        v["positivas" if a["nota"] > 0 else "negativas"] += 1
    return {"total": len(lista), "por_variante": por_variante, "ultimas": list(reversed(lista[-n:]))}
