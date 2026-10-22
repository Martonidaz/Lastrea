"""O registro das consultas feitas pelo sistema: um banco SQLite em sistema/dados/consultas.sqlite.

Cada linha guarda o necessário para auditar uma resposta: quando, quem perguntou (o e-mail que o Open WebUI
repassa, se repassar), a variante, a pergunta, a decisão, o valor entregue, a citação, o motivo do bloqueio,
a consistência e o tempo. O valor que os controles barraram fica só em `detalhes`, para o administrador: o
usuário comum nunca o recebe. É daqui que o painel do administrador tira o fluxo ao vivo, as consultas passo a
passo, o comportamento do modelo e o de cada usuário.

`detalhes` é um JSON com: o tipo pedido, o contexto lido (os ids, na ordem T1, T2...), o que a busca devolveu
(até 20 ids; as k primeiras são as "achadas", e as outras do contexto são vizinhas), cada controle com o
resultado e a explicação, a saída da gulosa e o texto que o usuário leu. As consultas gravadas antes de
22/10/2026 não têm a busca, a explicação nem o texto: o painel mostra o que houver.

LGPD: a pergunta e o e-mail podem identificar uma pessoa. O arquivo fica só neste computador, fora da pasta
de dados do experimento e fora do Git (.gitignore); apague-o ao fim da demonstração se não for mais usado.

Todas as consultas SQL usam parâmetros (?), nunca texto colado: uma pergunta com aspas ou com
"'; DROP TABLE" é gravada como texto, sem virar comando (injeção de SQL)."""
import json
import sqlite3
import threading
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS consultas (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    em        TEXT    NOT NULL,      -- quando (UTC, ISO 8601)
    usuario   TEXT,                  -- e-mail repassado pelo Open WebUI, ou NULL
    variante  TEXT    NOT NULL,      -- base-com-controles, base-so-validacao, base-sem-controles
    pergunta  TEXT    NOT NULL,
    entregou  INTEGER NOT NULL,      -- 1 = respondeu; 0 = "não encontrei"
    resposta  TEXT,                  -- o valor entregue (NULL se barrado)
    citacao   TEXT,                  -- id da unidade citada na resposta entregue
    motivo    TEXT,                  -- por que não entregou (NULL se entregou)
    s         REAL,                  -- consistência, se a variante a calculou
    chamadas  INTEGER NOT NULL,      -- chamadas ao LLM
    segundos  REAL    NOT NULL,
    detalhes  TEXT    NOT NULL       -- JSON: contexto lido, busca, controles, saída gulosa, texto
)"""

COLUNAS = ("em", "usuario", "variante", "pergunta", "entregou", "resposta", "citacao", "motivo", "s",
           "chamadas", "segundos", "detalhes")
LEVES = ("id", "em", "usuario", "variante", "entregou", "motivo", "s", "chamadas", "segundos")   # para as contas


class Registro:
    def __init__(self, caminho: Path):
        self.caminho = Path(caminho)
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.trava = threading.Lock()              # uma escrita por vez, mesmo com pedidos simultâneos
        with self._conectar() as con, con:
            con.execute(ESQUEMA)

    def _conectar(self):
        """Uma conexão por operação. Uso: `with self._conectar() as con, con:` — o `closing` fecha a conexão no
        fim; o segundo `con` faz commit se deu tudo certo e rollback se deu erro."""
        return closing(sqlite3.connect(self.caminho))

    def registrar(self, resultado, variante: str, usuario: str | None, texto: str | None = None) -> int:
        linha = {
            "em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "usuario": usuario, "variante": variante,
            "pergunta": resultado.pergunta, "entregou": int(resultado.entregou),
            "resposta": resultado.resposta if resultado.entregou else None,
            "citacao": resultado.citacao["id"] if resultado.entregou and resultado.citacao else None,
            "motivo": resultado.motivo, "s": resultado.s, "chamadas": resultado.chamadas,
            "segundos": round(resultado.segundos, 2),
            "detalhes": json.dumps({"tipo": resultado.tipo, "contexto": resultado.contexto,
                                    "busca": getattr(resultado, "busca", []), "controles": resultado.controles,
                                    "gulosa": resultado.gulosa, "explicacao": resultado.explicacao, "texto": texto},
                                   ensure_ascii=False),
        }
        # os nomes das colunas são constantes deste arquivo; os valores vão só como parâmetros (?)
        sql = f"INSERT INTO consultas ({', '.join(COLUNAS)}) VALUES ({', '.join('?' * len(COLUNAS))})"
        with self.trava, self._conectar() as con, con:
            return con.execute(sql, [linha[c] for c in COLUNAS]).lastrowid

    def ultimas(self, n: int = 50, depois_de: int = 0) -> list[dict]:
        """As n consultas mais recentes (a mais nova primeiro); com `depois_de`, só as de id maior (o painel
        pergunta assim, de tempos em tempos, o que chegou de novo)."""
        with self._conectar() as con:
            con.row_factory = sqlite3.Row
            linhas = con.execute("SELECT * FROM consultas WHERE id > ? ORDER BY id DESC LIMIT ?",
                                 (depois_de, n)).fetchall()
        return [{**dict(r), "detalhes": json.loads(r["detalhes"])} for r in linhas]

    def uma(self, ident: int) -> dict | None:
        with self._conectar() as con:
            con.row_factory = sqlite3.Row
            r = con.execute("SELECT * FROM consultas WHERE id = ?", (ident,)).fetchone()
        return {**dict(r), "detalhes": json.loads(r["detalhes"])} if r else None

    def contar(self) -> int:
        with self._conectar() as con:
            return con.execute("SELECT COUNT(*) FROM consultas").fetchone()[0]

    def todas_leves(self) -> list[dict]:
        """Todas as consultas, sem a pergunta e os detalhes: o que as contas do painel precisam."""
        with self._conectar() as con:
            con.row_factory = sqlite3.Row
            linhas = con.execute(f"SELECT {', '.join(LEVES)} FROM consultas ORDER BY id").fetchall()
        return [dict(r) for r in linhas]
