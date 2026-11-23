"""O registro das consultas feitas pelo sistema: um banco SQLite em lastrea/data/queries.sqlite.

Cada linha guarda o necessário para auditar uma resposta: quando, quem perguntou (o e-mail que o Open WebUI
repassa, se repassar), a variante, a pergunta, a decisão, o valor entregue, a citação, o motivo do bloqueio,
a consistência e o tempo. O valor que os controles barraram fica só em `detalhes`, para o administrador: o
usuário comum nunca o recebe. É daqui que o painel do administrador tira o fluxo ao vivo, as consultas passo a
passo, o comportamento do modelo e o de cada usuário.

`detalhes` é um JSON com: o tipo pedido, o contexto lido (os ids, na ordem T1, T2...), o que a busca devolveu
(até 20 ids; as k primeiras são as "achadas", e as outras do contexto são vizinhas), cada controle com o
resultado e a explicação, a saída da gulosa e o texto que o usuário leu. As consultas gravadas antes de
22/10/2026 não têm a busca, a explicação nem o texto: o painel mostra o que houver.

Desde 23/10/2026, `detalhes` guarda também o tempo de cada etapa (busca, gulosa, amostras, controles) e a
execução: o modo (ao vivo ou reprodução), o modelo, o τ, M e k com que a resposta foi dada. Assim, cada resposta
pode ser refeita e explicada depois, mesmo que a configuração mude.

LGPD: a pergunta e o e-mail podem identificar uma pessoa. O arquivo fica só neste computador, fora da pasta
de dados do experimento e fora do Git (.gitignore). A política de dados (lastrea/domain/brokerage/data_policy.json) fixa
quanto tempo uma consulta fica guardada; `apagar_antes` aplica esse prazo, e `exportar_usuario` e
`apagar_usuario` atendem quem pedir os próprios dados (python -m lastrea.governance, ou o painel).

A tabela `auditoria` registra o que o administrador faz (entrar, gerar senha provisória, exportar ou apagar os
dados de alguém, aplicar a retenção): quem, quando, o quê e sobre quem. Ela não é apagada pela retenção, e quem
teve os dados apagados aparece nela só por um pseudônimo (o começo do SHA-256 do e-mail).

Apagar de verdade. Um DELETE do SQLite só marca as páginas como livres: os bytes da pergunta e do e-mail ficam
no arquivo até serem reaproveitados. Por isso `apagar_usuario` e `apagar_antes` rodam o VACUUM em seguida, que
reescreve o arquivo sem as páginas livres (doc 21, A10).

Todas as consultas SQL usam parâmetros (?), nunca texto colado: uma pergunta com aspas ou com
"'; DROP TABLE" é gravada como texto, sem virar comando (injeção de SQL)."""

import json
import sqlite3
import threading
from contextlib import closing
from datetime import UTC, datetime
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

ESQUEMA_AUDITORIA = """
CREATE TABLE IF NOT EXISTS auditoria (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    em        TEXT    NOT NULL,      -- quando (UTC, ISO 8601)
    quem      TEXT    NOT NULL,      -- o e-mail do administrador, ou "chave da API", "link do iniciar", "terminal"
    acao      TEXT    NOT NULL,      -- entrada, entrada_recusada, senha_provisoria, exportar, apagar, retencao
    alvo      TEXT,                  -- sobre quem ou o quê (pseudônimo, quando os dados da pessoa foram apagados)
    detalhe   TEXT                   -- JSON com o resto (quantas consultas, até que data...)
)"""

COLUNAS = (
    "em",
    "usuario",
    "variante",
    "pergunta",
    "entregou",
    "resposta",
    "citacao",
    "motivo",
    "s",
    "chamadas",
    "segundos",
    "detalhes",
)
LEVES = ("id", "em", "usuario", "variante", "entregou", "motivo", "s", "chamadas", "segundos")  # para as contas


class Registro:
    def __init__(self, caminho: Path):
        self.caminho = Path(caminho)
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.trava = threading.Lock()  # uma escrita por vez, mesmo com pedidos simultâneos
        with self._conectar() as con, con:
            con.execute(ESQUEMA)
            con.execute(ESQUEMA_AUDITORIA)

    def _conectar(self):
        """Uma conexão por operação. Uso: `with self._conectar() as con, con:` — o `closing` fecha a conexão no
        fim; o segundo `con` faz commit se deu tudo certo e rollback se deu erro."""
        return closing(sqlite3.connect(self.caminho))

    def registrar(
        self, resultado, variante: str, usuario: str | None, texto: str | None = None, execucao: dict | None = None
    ) -> int:
        linha = {
            "em": datetime.now(UTC).isoformat(timespec="seconds"),
            "usuario": usuario,
            "variante": variante,
            "pergunta": resultado.pergunta,
            "entregou": int(resultado.entregou),
            "resposta": resultado.resposta if resultado.entregou else None,
            "citacao": resultado.citacao["id"] if resultado.entregou and resultado.citacao else None,
            "motivo": resultado.motivo,
            "s": resultado.s,
            "chamadas": resultado.chamadas,
            "segundos": round(resultado.segundos, 2),
            "detalhes": json.dumps(
                {
                    "tipo": resultado.tipo,
                    "contexto": resultado.contexto,
                    "busca": getattr(resultado, "busca", []),
                    "controles": resultado.controles,
                    "gulosa": resultado.gulosa,
                    "explicacao": resultado.explicacao,
                    "texto": texto,
                    "etapas": getattr(resultado, "etapas", {}),
                    "execucao": execucao or {},
                },
                ensure_ascii=False,
            ),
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
            linhas = con.execute(
                "SELECT * FROM consultas WHERE id > ? ORDER BY id DESC LIMIT ?", (depois_de, n)
            ).fetchall()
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

    def todas_com_etapas(self) -> list[dict]:
        """As colunas leves e o tempo de cada etapa (que fica em `detalhes`): o que a observabilidade usa."""
        with self._conectar() as con:
            con.row_factory = sqlite3.Row
            linhas = con.execute(f"SELECT {', '.join(LEVES)}, detalhes FROM consultas ORDER BY id").fetchall()
        saida = []
        for r in linhas:
            d = dict(r)
            d["etapas"] = (json.loads(d.pop("detalhes")) or {}).get("etapas") or {}
            saida.append(d)
        return saida

    def textos(self, n: int = 2000) -> dict[str, list[dict]]:
        """O texto que o usuário leu -> as consultas que o produziram ({id, em, usuario}), nas n mais recentes: liga
        a avaliação (👍/👎) que o usuário deu no chat à consulta que a gerou (lastrea/observability/feedback.py). Uma lista, e não
        um id só: numa demonstração, duas pessoas fazem a mesma pergunta e leem o mesmo texto (doc 21, M6)."""
        mapa: dict[str, list[dict]] = {}
        for r in reversed(self.ultimas(n)):
            texto = (r["detalhes"] or {}).get("texto")
            if texto:
                mapa.setdefault(texto.strip(), []).append({"id": r["id"], "em": r["em"], "usuario": r["usuario"]})
        return mapa

    # ------------------------------------------------------------------------------------- governança (LGPD)
    def contar_antes(self, limite: str) -> int:
        """Quantas consultas são anteriores a `limite` (data ISO, UTC): as que a retenção apagaria."""
        with self._conectar() as con:
            return con.execute("SELECT COUNT(*) FROM consultas WHERE em < ?", (limite,)).fetchone()[0]

    def apagar_antes(self, limite: str) -> int:
        """Apaga as consultas anteriores a `limite` (o prazo de retenção da política de dados), e o analítico delas."""
        with self.trava:
            with self._conectar() as con, con:
                ids = {i for (i,) in con.execute("SELECT id FROM consultas WHERE em < ?", (limite,))}
                apagadas = con.execute("DELETE FROM consultas WHERE em < ?", (limite,)).rowcount
            self._compactar()
            self._apagar_analitico(ids)
        return apagadas

    def _apagar_analitico(self, ids: set[int]) -> None:
        """O analítico do Fluxo 3D (servico/analitico.py, 18/11) mora ao lado deste banco e guarda os termos de cada
        pergunta: as consultas que saem do registro saem dele também (LGPD e retenção)."""
        if ids:
            from lastrea.serving import analytics as analitico  # aqui dentro: o registro não depende da Serving

            analitico.apagar(self.caminho.parent / analitico.NOME, ids)

    def _compactar(self) -> None:
        """O VACUUM: reescreve o arquivo sem as páginas que o DELETE deixou livres (os bytes apagados somem do disco).
        Fora de uma transação (o SQLite não aceita VACUUM dentro de uma)."""
        with self._conectar() as con:
            con.execute("VACUUM")

    def exportar_usuario(self, email: str) -> list[dict]:
        """Tudo o que o registro guarda de uma pessoa (o direito de acesso da LGPD, art. 18), sem os detalhes
        internos da busca e dos controles, que não são dados dela."""
        with self._conectar() as con:
            con.row_factory = sqlite3.Row
            linhas = con.execute(
                "SELECT id, em, usuario, variante, pergunta, entregou, resposta, citacao, motivo, "
                "detalhes FROM consultas WHERE lower(trim(usuario)) = lower(?) ORDER BY id",
                ((email or "").strip(),),
            ).fetchall()
        saida = []
        for r in linhas:
            d = dict(r)
            d["texto_recebido"] = (json.loads(d.pop("detalhes")) or {}).get("texto")
            saida.append(d)
        return saida

    def apagar_usuario(self, email: str, pseudonimo: str | None = None) -> int:
        """Apaga todas as consultas de uma pessoa (o direito de eliminação da LGPD, art. 18). Com o `pseudonimo`,
        troca também o e-mail dela na trilha de auditoria (um "exportar" de antes, uma entrada recusada) pelo
        pseudônimo: a trilha continua contando o que aconteceu, sem dizer a quem."""
        email = (email or "").strip()
        with self.trava:
            with self._conectar() as con, con:
                ids = {
                    i
                    for (i,) in con.execute("SELECT id FROM consultas WHERE lower(trim(usuario)) = lower(?)", (email,))
                }
                apagadas = con.execute("DELETE FROM consultas WHERE lower(trim(usuario)) = lower(?)", (email,)).rowcount
                if pseudonimo:
                    for coluna in ("alvo", "quem"):
                        con.execute(
                            f"UPDATE auditoria SET {coluna} = ? WHERE lower({coluna}) = lower(?)", (pseudonimo, email)
                        )
            self._compactar()
            self._apagar_analitico(ids)
        return apagadas

    def auditar(self, quem: str, acao: str, alvo: str | None = None, detalhe: dict | None = None) -> int:
        linha = (
            datetime.now(UTC).isoformat(timespec="seconds"),
            quem or "?",
            acao,
            alvo,
            json.dumps(detalhe or {}, ensure_ascii=False),
        )
        with self.trava, self._conectar() as con, con:
            return con.execute(
                "INSERT INTO auditoria (em, quem, acao, alvo, detalhe) VALUES (?, ?, ?, ?, ?)", linha
            ).lastrowid

    def auditoria(self, n: int = 100) -> list[dict]:
        """As n ações mais recentes do administrador (a mais nova primeiro)."""
        with self._conectar() as con:
            con.row_factory = sqlite3.Row
            linhas = con.execute("SELECT * FROM auditoria ORDER BY id DESC LIMIT ?", (n,)).fetchall()
        return [{**dict(r), "detalhe": json.loads(r["detalhe"] or "{}")} for r in linhas]
