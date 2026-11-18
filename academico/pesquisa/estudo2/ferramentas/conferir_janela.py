r"""A conferência do estudo 2 numa janela: a mesma decisão do `estudo2.py conferir`, com o original marcado.

Na raiz do repositório, com o ambiente do TCC ativo (o tkinter já vem com o Python do Windows):

  python academico\pesquisa\estudo2\ferramentas\conferir_janela.py                     # o conferente é o Daniel
  python academico\pesquisa\estudo2\ferramentas\conferir_janela.py --resumo            # só a contagem, sem abrir a janela
  python academico\pesquisa\estudo2\ferramentas\conferir_janela.py --estudo1          # as 13 divergências do 2º conferente no estudo 1

O que a janela mostra, para cada uma das 214 candidatas (academico/pesquisa/estudo2/filtradas.jsonl):
  - a pergunta, a resposta proposta e o tipo;
  - o texto ORIGINAL da evidência (pelos extratores do pesquisa/estudo1/conferir.py, não pela base), com a linha que tem
    o valor em amarelo, o próprio número em amarelo forte e, em azul, a linha com mais palavras da pergunta;
  - o que o 2º conferente (gemma2:9b, que não viu a resposta proposta) respondeu, e se concorda: oculto até a sua
    primeira decisão de cada candidata, para que ela seja independente, e visível ao rever;
  - no estrato C (sem resposta na base), onde os termos-chave aparecem nas 4 fontes: ■ no recorte da base, □ fora;
  - uma busca livre nas 4 fontes.

O que ela grava: uma linha por decisão em academico/pesquisa/estudo2/conferencia.jsonl, no MESMO formato do estudo2.py
({"id", "decisao", "conferente", "em"} e, quando houver, "resposta" e "motivo"), que o `estudo2.py selar` lê.
Trocar uma decisão acrescenta uma linha nova, e vale a última de cada candidata (é assim que o estudo2.decisoes()
lê o arquivo). Nada é apagado: o arquivo é o registro de tudo o que foi decidido, na ordem em que foi decidido.

Só LÊ pesquisa/estudo1/ e academico/pesquisa/estudo2/ (código e dados); o único arquivo que grava é o academico/pesquisa/estudo2/conferencia.jsonl.
"""
import argparse
import json
import os
import re
import sys
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.dont_write_bytecode = True                  # nada de __pycache__ dentro das pastas congeladas
sys.path.insert(0, str(RAIZ / "academico" / "pesquisa" / "estudo2"))
import estudo2 as e2  # noqa: E402  (só leitura: os caminhos, o relógio e as metas; ele traz o base e o conferir)

try:                                            # o tkinter vem com o Python do Windows; no Linux, é o python3-tk
    import tkinter as tk
    from tkinter import font as tkfont, messagebox, ttk
except ImportError:                             # sem ele, a Mesa (a lógica) funciona e só a janela não abre
    tk = None

base, conferir = e2.base, e2.conferir

DECISOES = ("aprovada", "corrigida", "descartada")            # as três do estudo2.py, com as mesmas palavras
MOTIVO_CORRECAO = "resposta errada"
MOTIVOS_DESCARTE = (                                          # COMO_EXECUTAR.md, seção 9: sempre os mesmos motivos
    ("ambígua", "duas leituras possíveis, com respostas diferentes"),
    ("não se sustenta sozinha", 'não se entende sem o trecho ("Quantos meses consecutivos?")'),
    ("resposta fora do original", "a resposta proposta não está no original"),
    ("não pede valor curto", 'não pede um valor curto ("Quais são as taxas…?", "Como funciona…?")'),
    ("a base responde", "(só no estrato C) a resposta está, sim, nas fontes que a base leu"),
)
SO_NO_C = "a base responde"
NUMERO = re.compile(r"\d+(?:[.,]\d+)*")                       # "0,20", "20.000,00", "5": o número como foi escrito
FORMATOS = "0,10%  ·  20 anos  ·  R$ 1.000,00  ·  5h  ·  sim"


def segmentos(texto: str) -> list[str]:
    """O texto em pedaços que, colados, dão o texto inteiro: uma linha do original, partida nos fins de frase
    (a mesma regra do base.RE_FIM_DE_FRASE). É a unidade que a janela marca."""
    out = []
    for linha in texto.splitlines(keepends=True):
        ini = 0
        for m in base.RE_FIM_DE_FRASE.finditer(linha):
            out.append(linha[ini:m.end()])
            ini = m.end()
        out.append(linha[ini:])
    return [s for s in out if s]


def pedacos(segmento: str, numeros: list[str]) -> list[tuple[str, bool]]:
    """O segmento em (texto, é_o_número?), para pintar o número da resposta onde ele aparece escrito igual.
    "0,20" não acende dentro de "10,20" nem de "0,205": olha o vizinho dos dois lados."""
    if not numeros:
        return [(segmento, False)]
    alvo = re.compile("|".join(rf"(?<![\d.,]){re.escape(n)}(?![\d]|[.,]\d)" for n in numeros))
    out, ini = [], 0
    for m in alvo.finditer(segmento):
        out += [(segmento[ini:m.start()], False), (m.group(0), True)]
        ini = m.end()
    return [p for p in out + [(segmento[ini:], False)] if p[0]]


class Mesa:
    """A conferência sem a janela: lê as candidatas e as decisões, monta o que mostrar e grava cada decisão.
    Tudo o que a janela faz passa por aqui, e é isto que o testes/test_conferir_janela.py testa."""

    def __init__(self, conferente: str = "Daniel", arquivo: Path | None = None, filtradas: Path | None = None,
                 segundo: Path | None = None, dados: Path = e2.DADOS, candidatas: list[dict] | None = None,
                 estudo: int = 2):
        self.conferente, self.estudo = conferente, estudo
        self.arquivo = Path(arquivo or e2.ARQ["conferencia"])
        self.candidatas = candidatas if candidatas is not None else base.ler_jsonl(Path(filtradas or e2.ARQ["filtradas"]))
        self.por_id = {c["id"]: c for c in self.candidatas}
        linhas = base.ler_jsonl(Path(segundo or e2.AQUI / "segundo_estudo2.jsonl"))
        self.modelo_segundo = linhas[0].get("modelo", "?") if linhas else "?"   # a 1ª linha é o cabeçalho
        self.segundo = {l["id"]: l for l in linhas[1:]}
        self.docs = conferir.carregar(dados)                                       # os 4 originais, ~0,5 s
        self.manifesto = {m["fonte"]: m for m in base.ler_jsonl(dados / "bronze" / "manifesto.jsonl")}
        self.landing = dados / "landing"
        self.decisoes = {d["id"]: d for d in base.ler_jsonl(self.arquivo)}       # a última de cada id vale

    # ---------- a fila e a contagem ----------
    def ids(self, filtro: str = "todas") -> list[str]:
        """Os ids na ordem das fontes (a de filtradas.jsonl), filtrados: todas, pendentes, uma das três decisões ou
        as divergências do 2º conferente."""
        def passa(c: dict) -> bool:
            d = self.decisoes.get(c["id"])
            if filtro == "pendentes":
                return d is None
            if filtro in DECISOES:
                return d is not None and d["decisao"] == filtro
            if filtro == "divergências":
                return c["id"] in self.segundo and not self.segundo[c["id"]]["concorda"]
            return True
        return [c["id"] for c in self.candidatas if passa(c)]

    def proxima_pendente(self, depois_de: str | None = None) -> str | None:
        """A próxima ainda sem decisão depois de `depois_de`, dando a volta no fim; None se não falta nenhuma."""
        ordem = [c["id"] for c in self.candidatas]
        i = ordem.index(depois_de) + 1 if depois_de in ordem else 0
        return next((k for k in ordem[i:] + ordem[:i] if k not in self.decisoes), None)

    def contagem(self) -> dict:
        n = {"total": len(self.candidatas), "feitas": 0, **{d: 0 for d in DECISOES}}
        n.update({f"aceitas_{e}": 0 for e in e2.METAS} | {f"total_{e}": 0 for e in e2.METAS})
        for c in self.candidatas:
            n[f"total_{c['estrato']}"] += 1
            d = self.decisoes.get(c["id"])
            if d:
                n["feitas"] += 1
                n[d["decisao"]] += 1
                n[f"aceitas_{c['estrato']}"] += d["decisao"] in ("aprovada", "corrigida")   # o que o selar sorteia
        return n

    # ---------- o que mostrar ----------
    def original(self, cid: str) -> list[dict]:
        """O trecho ORIGINAL de cada evidência, achado como no estudo2.trechos_originais (o mesmo extrator), mais o
        nome da fonte, a URL e o arquivo salvo em 11/10 (landing)."""
        out = []
        for ev in self.por_id[cid]["evidencias"]:
            fonte, local = ev.split(":", 1)
            doc, m = self.docs.get(fonte), self.manifesto.get(fonte, {})
            t = next((t for t in doc["trechos"] if t[2] == local.split(".")[0]), None) if doc else None
            out.append({"evidencia": ev, "fonte": m.get("nome", fonte), "onde": t[3] if t else "não localizado",
                        "texto": doc["texto"][t[0]:t[1]].strip() if t else "", "url": m.get("url", ""),
                        "arquivo": self.landing / m["arquivo"] if m.get("arquivo") else None})
        return out

    def numeros(self, cid: str) -> list[str]:
        c = self.por_id[cid]
        return [] if c["estrato"] != "A" or c["tipo"] == "booleano" else NUMERO.findall(c["resposta"])

    def marcar(self, cid: str, texto: str) -> list[tuple[str, str]]:
        """Cada segmento com a sua marca: "valor" (tem o valor da resposta, comparado com a mesma normalização da
        V3, base.valores), "termos" (o que tem mais palavras da pergunta, 2 ou mais) ou "" (nada).
        Se o valor aparece em vários segmentos, ficam os que também têm palavras da pergunta."""
        c = self.por_id[cid]
        segs = segmentos(texto)
        marcas = [""] * len(segs)
        termos = set(base.termos(c["pergunta"]))
        nota = [len(termos & set(base.termos(s))) for s in segs]
        v = base.valores(c["resposta"], c["tipo"]) if c["estrato"] == "A" and c["tipo"] != "booleano" else []
        if v:
            com = [i for i, s in enumerate(segs) if v[0] in base.valores(s, c["tipo"])]
            if not com:                                    # o valor partido em duas linhas do PDF
                com = sorted({j for i in range(len(segs) - 1)
                              if v[0] in base.valores(segs[i] + " " + segs[i + 1], c["tipo"]) for j in (i, i + 1)})
            melhores = [i for i in com if nota[i] > 0] or com
            for i in melhores:
                marcas[i] = "valor"
        topo = max(nota, default=0)
        if topo >= 2:
            for i, n in enumerate(nota):
                if n == topo and not marcas[i]:
                    marcas[i] = "termos"
        return list(zip(segs, marcas))

    def busca(self, termo: str, maximo: int = 40) -> tuple[list[dict], int, int]:
        """Onde o termo aparece nas 4 fontes (sem acento, sem maiúscula, atravessando quebra de linha, como o
        conferir.py): primeiro os do recorte da base. Devolve até `maximo` achados, o total e quantos estão no
        recorte (o que a base leu)."""
        termo = termo.strip()
        if len(termo) < 2:
            return [], 0, 0
        hits = conferir.achar(self.docs, termo)
        hits.sort(key=lambda h: not h[1][4])
        achados = [{"fonte": f, "onde": t[3], "no_recorte": t[4], "contexto": ctx} for f, t, ctx in hits[:maximo]]
        return achados, len(hits), sum(1 for h in hits if h[1][4])

    def termos_c(self, cid: str) -> list[tuple[str, list[dict], int, int]]:
        return [(t, *self.busca(t, maximo=8)) for t in self.por_id[cid].get("termos", [])]

    def aviso_correcao(self, cid: str, resposta: str) -> str:
        """Um aviso (não um bloqueio) quando o valor corrigido não aparece no original desta candidata."""
        c = self.por_id[cid]
        v = base.valores(resposta, c["tipo"])
        texto = "\n".join(b["texto"] for b in self.original(cid))
        if v and c["tipo"] != "booleano" and v[0] not in base.valores(texto, c["tipo"]):
            return f'O valor "{resposta}" não aparece no original desta candidata.'
        return ""

    # ---------- gravar ----------
    def decidir(self, cid: str, decisao: str, motivo: str = "", resposta: str = "") -> dict:
        """Grava UMA decisão no fim do conferencia.jsonl, no formato do estudo2.conferir_humano, e devolve a linha.
        Recusa (ValueError) o que o selo não poderia usar: correção sem valor do tipo, correção no estrato C e
        descarte sem motivo."""
        c = self.por_id[cid]
        motivo, resposta = motivo.strip(), resposta.strip()
        if decisao not in DECISOES:
            raise ValueError(f"decisão desconhecida: {decisao}")
        if decisao == "corrigida":
            if c["estrato"] != "A":
                raise ValueError("No estrato C não há resposta a corrigir: se a base responde, descarte com "
                                 '"a base responde".')
            if not base.valores(resposta, c["tipo"]):
                raise ValueError(f'"{resposta}" não tem um valor do tipo {c["tipo"]}. Escreva no formato: {FORMATOS}.')
            motivo = motivo or MOTIVO_CORRECAO
        if decisao == "descartada" and not motivo:
            raise ValueError("Diga o motivo do descarte.")
        if motivo == SO_NO_C and c["estrato"] != "C":
            raise ValueError('"a base responde" é só para o estrato C; no A, a base responde por definição.')
        d = {"id": cid, "decisao": decisao, "conferente": self.conferente, "em": e2.agora()}
        if decisao == "corrigida":
            d["resposta"] = resposta
        if decisao != "aprovada":
            d["motivo"] = motivo
        quebra = ""
        if self.arquivo.exists() and self.arquivo.stat().st_size:      # alguém salvou sem o \n final: não colar
            with open(self.arquivo, "rb") as f:
                f.seek(-1, os.SEEK_END)
                quebra = "" if f.read(1) == b"\n" else "\n"
        with open(self.arquivo, "a", encoding="utf-8") as f:          # o mesmo modo do estudo2.py
            f.write(quebra + json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())                                       # no disco antes de mostrar a próxima
        self.decisoes[cid] = d
        return d


ESTUDO1 = {"perguntas": e2.DADOS / "laboratorio" / "perguntas.jsonl", "segundo": e2.AQUI / "segundo_estudo1.jsonl",
           "arquivo": e2.AQUI / "conferencia_estudo1.jsonl"}


def mesa_estudo1(conferente: str = "Daniel", arquivo: Path | None = None) -> Mesa:
    """As perguntas do gabarito do estudo 1 em que o 2º conferente divergiu (13 de 78). O gabarito está congelado e
    não muda: a decisão só registra se ele confere com o original, em academico/pesquisa/estudo2/conferencia_estudo1.jsonl (o mesmo
    formato; "aprovada" = o gabarito confere)."""
    divergentes = {l["id"] for l in base.ler_jsonl(ESTUDO1["segundo"])[1:] if not l["concorda"]}
    perguntas = [q for q in base.ler_jsonl(ESTUDO1["perguntas"]) if q["id"] in divergentes]
    return Mesa(conferente, arquivo=arquivo or ESTUDO1["arquivo"], candidatas=perguntas, segundo=ESTUDO1["segundo"],
                estudo=1)


AJUDA = f"""COMO CONFERIR (COMO_EXECUTAR.md, seção 9)

Leia sempre o ORIGINAL (o quadro do meio). A marca amarela é só um atalho: confira o valor no texto, e, na dúvida,
abra o arquivo salvo ou o site.

  ✓ Aprovar [A]        a pergunta é clara, se entende sem o trecho, e a resposta proposta está no original e
                       responde exatamente ao que foi perguntado.
  ✎ Corrigir [C]       a pergunta é boa, mas a resposta está errada e a certa está no original. Digite a certa no
                       formato: {FORMATOS}. O motivo fica "resposta errada".
  ✗ Descartar [1 a 5]  ambígua (duas leituras, com respostas diferentes) · não se sustenta sozinha · resposta fora
                       do original · não pede valor curto · a base responde (só no estrato C).

Estrato C (sem resposta na base): o quadro mostra onde os termos-chave aparecem. ■ = num trecho que a base leu;
□ = no documento, mas fora do recorte que a base leu. Procure também com outras palavras (a busca embaixo). Se a
resposta estiver no que a base leu, descarte com "a base responde"; se não, aprove.

O 2º conferente (gemma2:9b) respondeu sem ver a resposta proposta. A resposta dele fica OCULTA até a sua primeira
decisão de cada candidata, para que ela seja independente (como dois conferentes que não se falam); ao voltar a uma
candidata já decidida, ela aparece. No fim, o filtro "divergências" lista as candidatas em que ele discordou da
resposta proposta: reveja no original as que você aprovou. Se trocar a decisão, a primeira continua no registro,
e dá para relatar a concordância antes e depois dessa revisão. Ele também erra: quem decide é o original.

Confira todas, e não só até bater a meta: a fila segue a ordem das fontes, e parar no meio favoreceria umas sobre
as outras. O sorteio do selo é que garante a amostra justa.

Teclas: A aprovar · C ir para a correção · 1 a 5 descartar · → próxima pendente · ← anterior · Ctrl+F buscar.
Cada decisão é gravada na hora: pode fechar a janela quando quiser, e ela volta na primeira pendente.
Para trocar uma decisão, volte à candidata (na lista) e decida de novo: vale a última.

O arquivo td-regras.htm (Tesouro Direto) não mostra as regras no navegador, nem com internet: aperte Ctrl+U
(o código da página) e procure o valor com Ctrl+F. Se o site de hoje e o arquivo de 11/10 discordarem, vale o
arquivo (foi dele que a base foi feita); anote a diferença.

ESTUDO 1 (--estudo1): as perguntas do gabarito congelado em que o 2º conferente divergiu. Aqui a resposta dele
aparece desde o início, porque decidir a divergência é a tarefa. Aprovar = o gabarito confere com o original;
corrigir = o gabarito está errado (o gabarito NÃO muda: a decisão vira um número no texto, seção 4.3).
"""


class Janela:
    """A janela (tkinter). Não decide nada: mostra o que a Mesa monta e passa a ela os cliques."""

    COR = {"aprovada": "#1e7a46", "corrigida": "#8f5400", "descartada": "#b42318", None: "#4b5565"}
    SINAL = {"aprovada": "✓", "corrigida": "✎", "descartada": "✗", None: "·"}
    FILTROS = ("todas", "pendentes", "aprovada", "corrigida", "descartada", "divergências")

    def __init__(self, mesa: Mesa, raiz=None):
        self.mesa, self.atual, self._sincronizando = mesa, None, False
        self.raiz = raiz or tk.Tk()
        self.titulo = ("Conferência do estudo 2" if mesa.estudo == 2 else
                       "Estudo 1: as divergências do 2º conferente no gabarito")
        self.raiz.title(f"{self.titulo} · {mesa.conferente}")
        self.raiz.geometry("1400x900")
        self.raiz.minsize(1000, 650)
        self._fontes()
        self._montar()
        self._teclas()
        self.atualizar_lista()
        self.mostrar(mesa.proxima_pendente() or mesa.candidatas[0]["id"])

    # ---------- montar ----------
    def _fontes(self) -> None:
        familia = tkfont.nametofont("TkDefaultFont").actual("family")
        mono = tkfont.nametofont("TkFixedFont").actual("family")
        tkfont.nametofont("TkDefaultFont").configure(size=11)
        self.f_texto = tkfont.Font(family=familia, size=11)
        self.f_negrito = tkfont.Font(family=familia, size=11, weight="bold")
        self.f_titulo = tkfont.Font(family=familia, size=13, weight="bold")
        self.f_pergunta = tkfont.Font(family=familia, size=15, weight="bold")
        self.f_valor = tkfont.Font(family=mono, size=14, weight="bold")
        self.f_pequena = tkfont.Font(family=familia, size=10)

    def _montar(self) -> None:
        r = self.raiz
        topo = ttk.Frame(r, padding=(12, 8, 12, 2))
        topo.pack(fill="x")
        ttk.Label(topo, text=self.titulo, font=self.f_titulo).pack(side="left")
        ttk.Button(topo, text="Como conferir", command=self.ajuda).pack(side="right")
        self.barra = ttk.Progressbar(topo, maximum=max(1, len(self.mesa.candidatas)), length=280)
        self.barra.pack(side="right", padx=12)
        self.lbl_contagem = ttk.Label(r, padding=(12, 0, 12, 6), font=self.f_pequena)
        self.lbl_contagem.pack(fill="x")

        self.lbl_status = tk.Label(r, anchor="w", padx=12, pady=4, font=self.f_pequena, bg="#e9edf3")
        self.lbl_status.pack(side="bottom", fill="x")

        corpo = ttk.PanedWindow(r, orient="horizontal")
        corpo.pack(fill="both", expand=True, padx=8)

        # à esquerda: o filtro e a lista das 214
        esq = ttk.Frame(corpo, padding=(4, 0, 8, 4))
        corpo.add(esq, weight=0)
        linha = ttk.Frame(esq)
        linha.pack(fill="x", pady=(0, 4))
        ttk.Label(linha, text="Mostrar:").pack(side="left")
        self.filtro = ttk.Combobox(linha, values=self.FILTROS, state="readonly", width=14)
        self.filtro.set("todas")
        self.filtro.pack(side="left", padx=6)
        self.filtro.bind("<<ComboboxSelected>>", lambda e: self.atualizar_lista())
        quadro = ttk.Frame(esq)
        quadro.pack(fill="both", expand=True)
        self.lista = ttk.Treeview(quadro, columns=("s", "id", "e", "tipo"), show="headings", selectmode="browse")
        for col, tit, larg in (("s", "", 28), ("id", "id", 70), ("e", "E", 30), ("tipo", "tipo", 95)):
            self.lista.heading(col, text=tit)
            self.lista.column(col, width=larg, anchor="center" if col in ("s", "e") else "w", stretch=False)
        for dec, cor in self.COR.items():
            self.lista.tag_configure(dec or "pendente", foreground=cor)
        rolar = ttk.Scrollbar(quadro, orient="vertical", command=self.lista.yview)
        self.lista.configure(yscrollcommand=rolar.set)
        self.lista.pack(side="left", fill="both", expand=True)
        rolar.pack(side="right", fill="y")
        self.lista.bind("<<TreeviewSelect>>", self._escolheu)

        # à direita: a candidata, o original, a busca e a decisão
        dir_ = ttk.Frame(corpo, padding=(8, 0, 4, 4))
        corpo.add(dir_, weight=1)
        self._decisao(dir_)                                  # embaixo e fixa: sempre à vista

        cab = ttk.Frame(dir_)
        cab.pack(fill="x")
        self.lbl_cab = ttk.Label(cab, font=self.f_pequena)
        self.lbl_cab.pack(side="left")
        self.lbl_decisao = tk.Label(cab, font=self.f_negrito)
        self.lbl_decisao.pack(side="right")
        self.lbl_pergunta = ttk.Label(dir_, font=self.f_pergunta, wraplength=900, justify="left")
        self.lbl_pergunta.pack(fill="x", pady=(6, 4))
        dir_.bind("<Configure>", lambda e: [r.configure(wraplength=max(300, e.width - 30))
                                            for r in (self.lbl_pergunta, self.lbl_segundo)])
        lin = ttk.Frame(dir_)
        lin.pack(fill="x")
        ttk.Label(lin, text="Resposta proposta:" if self.mesa.estudo == 2 else "Gabarito do estudo 1:").pack(side="left")
        self.lbl_resposta = ttk.Label(lin, font=self.f_valor)
        self.lbl_resposta.pack(side="left", padx=8)
        self.ver_segundo = tk.BooleanVar(value=self.mesa.estudo == 1)   # no estudo 2, oculto até a 1ª decisão
        ttk.Checkbutton(lin, text="mostrar o 2º conferente antes de decidir", variable=self.ver_segundo,
                        command=lambda: self.mostrar(self.atual)).pack(side="right")
        self.lbl_segundo = tk.Label(dir_, anchor="w", justify="left", font=self.f_texto)
        self.lbl_segundo.pack(fill="x", pady=(2, 6))

        meio = ttk.PanedWindow(dir_, orient="vertical")
        meio.pack(fill="both", expand=True)
        q1 = ttk.Frame(meio)
        meio.add(q1, weight=3)
        lin = ttk.Frame(q1)
        lin.pack(fill="x")
        self.lbl_onde = ttk.Label(lin, font=self.f_negrito)
        self.lbl_onde.pack(side="left")
        self.bt_arquivo = ttk.Button(lin, text="Abrir o arquivo salvo (11/10)", command=self.abrir_arquivo)
        self.bt_arquivo.pack(side="right")
        self.bt_site = ttk.Button(lin, text="Abrir o site", command=self.abrir_site)
        self.bt_site.pack(side="right", padx=6)
        self.txt = self._texto(q1, altura=18)

        q2 = ttk.Frame(meio)
        meio.add(q2, weight=1)
        lin = ttk.Frame(q2)
        lin.pack(fill="x", pady=(6, 2))
        ttk.Label(lin, text="Procurar nas 4 fontes:").pack(side="left")
        self.ent_busca = ttk.Entry(lin, width=40)
        self.ent_busca.pack(side="left", padx=6)
        self.ent_busca.bind("<Return>", lambda e: self.buscar())
        ttk.Button(lin, text="Procurar  [Enter]", command=self.buscar).pack(side="left")
        self.txt_busca = self._texto(q2, altura=4)

    def _texto(self, pai, altura: int):
        quadro = ttk.Frame(pai)
        quadro.pack(fill="both", expand=True)
        t = tk.Text(quadro, wrap="word", height=altura, font=self.f_texto, padx=8, pady=6, relief="solid",
                    borderwidth=1, state="disabled", cursor="arrow")
        rolar = ttk.Scrollbar(quadro, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=rolar.set)
        t.pack(side="left", fill="both", expand=True)
        rolar.pack(side="right", fill="y")
        t.tag_configure("cab", font=self.f_negrito, foreground="#1d5fa8", spacing1=6, spacing3=4)
        t.tag_configure("valor", background="#fff0a8")
        t.tag_configure("numero", background="#ffd84d", font=self.f_negrito)
        t.tag_configure("termos", background="#e5eef9")
        t.tag_configure("cinza", foreground="#6b7280")
        t.tag_configure("dentro", foreground="#172033")
        return t

    def _decisao(self, pai) -> None:
        q = ttk.LabelFrame(pai, text=" Decisão ", padding=(10, 6))
        q.pack(side="bottom", fill="x", pady=(8, 0))
        lin = ttk.Frame(q)
        lin.pack(fill="x", pady=2)
        self.bt_aprovar = tk.Button(lin, text="✓  Aprovar   [A]", command=self.aprovar, bg="#1e7a46", fg="white",
                                    activebackground="#17643a", activeforeground="white", font=self.f_negrito,
                                    padx=14, pady=4, relief="flat", cursor="hand2")
        self.bt_aprovar.pack(side="left")
        ttk.Button(lin, text="Próxima pendente  [→]", command=self.proxima).pack(side="right")
        ttk.Button(lin, text="[←]  Anterior", command=self.anterior).pack(side="right", padx=6)

        lin = ttk.Frame(q)
        lin.pack(fill="x", pady=2)
        ttk.Label(lin, text="Resposta correta:").pack(side="left")
        self.ent_correta = ttk.Entry(lin, width=22, font=self.f_valor)
        self.ent_correta.pack(side="left", padx=6)
        self.ent_correta.bind("<Return>", lambda e: self.corrigir())
        self.bt_corrigir = tk.Button(lin, text="✎  Corrigir   [Enter]", command=self.corrigir, bg="#8f5400",
                                     fg="white", activebackground="#6f4100", activeforeground="white",
                                     font=self.f_negrito, padx=10, relief="flat", cursor="hand2")
        self.bt_corrigir.pack(side="left")
        ttk.Label(lin, text=f"formato: {FORMATOS}", font=self.f_pequena, foreground="#6b7280").pack(side="left", padx=8)

        self.bt_motivos = {}
        for k, fila in enumerate((MOTIVOS_DESCARTE[:3], MOTIVOS_DESCARTE[3:])):   # 2 linhas: cabe no notebook
            lin = ttk.Frame(q)
            lin.pack(fill="x", pady=2)
            ttk.Label(lin, text="Descartar:" if k == 0 else "", width=10).pack(side="left")
            for motivo, _ in fila:
                i = [m for m, _ in MOTIVOS_DESCARTE].index(motivo) + 1
                b = tk.Button(lin, text=f"✗ {motivo}  [{i}]", command=lambda m=motivo: self.descartar(m),
                              fg="#b42318", activeforeground="#b42318", relief="groove", padx=6, cursor="hand2")
                b.pack(side="left", padx=3)
                self.bt_motivos[motivo] = b

        lin = ttk.Frame(q)
        lin.pack(fill="x", pady=2)
        ttk.Label(lin, text="Outro motivo:").pack(side="left")
        self.ent_motivo = ttk.Entry(lin, width=50)
        self.ent_motivo.pack(side="left", padx=6)
        self.ent_motivo.bind("<Return>", lambda e: self.descartar(self.ent_motivo.get()))
        ttk.Button(lin, text="✗ Descartar com este motivo",
                   command=lambda: self.descartar(self.ent_motivo.get())).pack(side="left")

    def _teclas(self) -> None:
        self.raiz.bind_all("<Key>", self._tecla)
        self.raiz.bind_all("<Control-f>", lambda e: (self.ent_busca.focus_set(), "break")[1])

    def _tecla(self, e) -> None:
        if isinstance(e.widget, (tk.Entry, ttk.Entry)) or e.state & 0x4:      # digitando, ou com Ctrl
            return
        k = e.keysym.lower()
        motivos = [m for m, _ in MOTIVOS_DESCARTE]
        if k == "a":
            self.aprovar()
        elif k == "c":
            self.ent_correta.focus_set()
        elif k in "12345" and len(k) == 1:
            self.descartar(motivos[int(k) - 1])
        elif k == "right":
            self.proxima()
        elif k == "left":
            self.anterior()

    # ---------- mostrar ----------
    def atualizar_lista(self) -> None:
        self._sincronizando = True
        self.lista.delete(*self.lista.get_children())
        for cid in self.mesa.ids(self.filtro.get()):
            c, d = self.mesa.por_id[cid], self.mesa.decisoes.get(cid)
            dec = d["decisao"] if d else None
            self.lista.insert("", "end", iid=cid, values=(self.SINAL[dec], cid, c["estrato"], c["tipo"]),
                              tags=(dec or "pendente",))
        if self.atual and self.lista.exists(self.atual):
            self.lista.selection_set(self.atual)
            self.lista.see(self.atual)
        self._sincronizando = False
        n = self.mesa.contagem()
        self.barra.configure(value=n["feitas"])
        if self.mesa.estudo == 1:
            self.lbl_contagem.configure(text=(
                f"{n['feitas']} de {n['total']} decididas   ·   ✓ o gabarito confere: {n['aprovada']}   ·   "
                f"✎ o gabarito está errado: {n['corrigida']}   ·   ✗ descartadas: {n['descartada']}"))
            return
        self.lbl_contagem.configure(text=(
            f"{n['feitas']} de {n['total']} conferidas   ·   com resposta (A): {n['aceitas_A']} aceitas de "
            f"{n['total_A']} (o selo sorteia {e2.METAS['A']})   ·   sem resposta (C): {n['aceitas_C']} aceitas de "
            f"{n['total_C']} (sorteia {e2.METAS['C']})   ·   ✓ {n['aprovada']}  ✎ {n['corrigida']}  "
            f"✗ {n['descartada']}"))

    def _escolheu(self, _e) -> None:
        sel = self.lista.selection()
        if sel and not self._sincronizando and sel[0] != self.atual:
            self.mostrar(sel[0])

    def _escrever(self, t, pedacos_com_marca) -> None:
        t.configure(state="normal")
        t.delete("1.0", "end")
        for texto, marcas in pedacos_com_marca:
            t.insert("end", texto, marcas)
        t.configure(state="disabled")

    def mostrar(self, cid: str) -> None:
        m, c = self.mesa, self.mesa.por_id[cid]
        self.atual = cid
        ordem = [x["id"] for x in m.candidatas]
        estrato = "com resposta na base (A)" if c["estrato"] == "A" else "sem resposta na base (C)"
        self.lbl_cab.configure(text=f"{cid}   ·   {estrato}   ·   tipo: {c['tipo']}   ·   "
                                    f"{ordem.index(cid) + 1}ª de {len(ordem)}")
        d = m.decisoes.get(cid)
        if d:
            extra = (f" → {d['resposta']}" if d.get("resposta") else "") + (f" ({d['motivo']})" if d.get("motivo") else "")
            self.lbl_decisao.configure(text=f"{self.SINAL[d['decisao']]} {d['decisao']}{extra}", fg=self.COR[d["decisao"]])
        else:
            self.lbl_decisao.configure(text="ainda não conferida", fg=self.COR[None])
        self.lbl_pergunta.configure(text=c["pergunta"])
        self.lbl_resposta.configure(text=c["resposta"] if c["estrato"] == "A" else "não consta (o certo é a base se abster)")

        s = m.segundo.get(cid)
        if c["estrato"] == "C":
            self.lbl_segundo.configure(text="No estrato C, o 2º conferente não responde: a conferência dos termos-chave "
                                            "está no quadro abaixo.", fg=self.COR[None])
        elif s and not (d or self.ver_segundo.get()):
            self.lbl_segundo.configure(text="2º conferente: oculto até a sua decisão, para ela ser independente; "
                                            "aparece ao rever.", fg=self.COR[None])
        elif s:
            veredito = "concorda ✓" if s["concorda"] else "diverge: decida pelo original"
            nao_viu = "a resposta proposta" if m.estudo == 2 else "o gabarito"
            self.lbl_segundo.configure(text=f"2º conferente ({m.modelo_segundo}, sem ver {nao_viu}): "
                                            f"«{s['segundo']}»  —  {veredito}",
                                       fg=self.COR["aprovada"] if s["concorda"] else self.COR["corrigida"])
        else:
            self.lbl_segundo.configure(text="(sem resposta do 2º conferente para esta candidata)", fg=self.COR[None])

        self.blocos = m.original(cid) if c["estrato"] == "A" else []
        if c["estrato"] == "A":
            numeros, saida = m.numeros(cid), []
            for b in self.blocos:
                saida.append((f"{b['fonte']} · {b['onde']}   ({b['evidencia']})\n", ("cab",)))
                if not b["texto"]:
                    saida.append(("o trecho não foi localizado no original: use o arquivo salvo ou o site\n", ("cinza",)))
                for seg, marca in m.marcar(cid, b["texto"]):
                    saida += [(p, (marca, "numero") if eh else (marca,)) for p, eh in pedacos(seg, numeros)]
                saida.append(("\n", ()))
            outros = f"  (+{len(self.blocos) - 1} trecho)" if len(self.blocos) > 1 else ""
            self.lbl_onde.configure(text=f"O original: {self.blocos[0]['fonte']} · {self.blocos[0]['onde']}{outros}"
                                    if self.blocos else "O original")
        else:
            saida = [("Onde os termos-chave aparecem nas 4 fontes.  ■ num trecho que a base leu   □ no documento, "
                      "mas fora do que a base leu\n", ("cab",))]
            for termo, hits, total, dentro in m.termos_c(cid):
                mais = f" (as primeiras {len(hits)} abaixo)" if total > len(hits) else ""
                saida.append((f'\n"{termo}": {total} ocorrência(s), {dentro} no recorte da base{mais}\n', ("cab",)))
                if not hits:
                    saida.append(("   nenhuma ocorrência\n", ("cinza",)))
                for h in hits:
                    saida.append((f"   {'■' if h['no_recorte'] else '□'} {h['fonte']} · {h['onde']}:  {h['contexto']}\n",
                                  ("dentro",) if h["no_recorte"] else ("cinza",)))
            saida.append(("\nSe a resposta estiver no que a base leu (procure também com outras palavras, embaixo), "
                          'descarte com "a base responde"; se não, aprove.\n', ("cinza",)))
            self.lbl_onde.configure(text="Os termos-chave nas fontes")
        self._escrever(self.txt, saida)
        primeira = self.txt.tag_nextrange("valor", "1.0") or self.txt.tag_nextrange("termos", "1.0")
        linha = int(primeira[0].split(".")[0]) if primeira else 1
        self.txt.yview(f"{max(1, linha - 3)}.0")              # a marca perto do alto, com 3 linhas de contexto

        tem = bool(self.blocos)
        self.bt_site.configure(state="normal" if tem and self.blocos[0]["url"] else "disabled")
        self.bt_arquivo.configure(state="normal" if tem and self.blocos[0]["arquivo"] else "disabled")
        for e in (self.ent_correta, self.ent_motivo):              # limpa o que ficou da candidata anterior
            e.configure(state="normal")
            e.delete(0, "end")
        a_estado = "normal" if c["estrato"] == "A" else "disabled"  # no C não há resposta a corrigir
        self.ent_correta.configure(state=a_estado)
        self.bt_corrigir.configure(state=a_estado)
        self.bt_motivos[SO_NO_C].configure(state="disabled" if c["estrato"] == "A" else "normal")
        self.ent_busca.delete(0, "end")
        self._escrever(self.txt_busca, [("Digite um termo e aperte Enter (sem acento ou com, tanto faz).", ("cinza",))])

        if self.lista.exists(cid):
            self._sincronizando = True
            self.lista.selection_set(cid)
            self.lista.see(cid)
            self._sincronizando = False
        self.raiz.focus_set()

    def buscar(self) -> None:
        termo = self.ent_busca.get()
        hits, total, dentro = self.mesa.busca(termo)
        saida = [(f'"{termo.strip()}": {total} ocorrência(s), {dentro} no recorte da base'
                  + (f"; as primeiras {len(hits)} abaixo" if total > len(hits) else "")
                  + "   (■ no recorte   □ fora)\n", ("cab",))]
        for h in hits:
            saida.append((f"{'■' if h['no_recorte'] else '□'} {h['fonte']} · {h['onde']}:  {h['contexto']}\n",
                          ("dentro",) if h["no_recorte"] else ("cinza",)))
        if len(termo.strip()) < 2:
            saida = [("Digite ao menos 2 letras.", ("cinza",))]
        self._escrever(self.txt_busca, saida)

    # ---------- decidir ----------
    def aprovar(self) -> None:
        self._decidir("aprovada")

    def corrigir(self) -> None:
        if self.mesa.por_id[self.atual]["estrato"] != "A":
            return
        resposta = self.ent_correta.get()
        aviso = self.mesa.aviso_correcao(self.atual, resposta) if resposta.strip() else ""
        if aviso and not messagebox.askyesno("Conferir de novo?", aviso + "\n\nGravar a correção mesmo assim?"):
            return
        self._decidir("corrigida", resposta=resposta)

    def descartar(self, motivo: str) -> None:
        self._decidir("descartada", motivo=motivo)

    def _decidir(self, decisao: str, motivo: str = "", resposta: str = "") -> None:
        cid, antes = self.atual, self.mesa.decisoes.get(self.atual)
        if antes and not messagebox.askyesno(
                "Trocar a decisão?", f"{cid} já está {antes['decisao']}.\n\nTrocar para {decisao}? A decisão anterior "
                                     "fica no registro; vale a nova."):
            return
        try:
            d = self.mesa.decidir(cid, decisao, motivo=motivo, resposta=resposta)
        except ValueError as erro:
            messagebox.showwarning("Falta algo", str(erro))
            return
        except OSError as erro:
            messagebox.showerror("Não gravou", f"Não consegui gravar em {self.mesa.arquivo}:\n{erro}\n\nNada mudou; "
                                               "feche o arquivo se estiver aberto noutro programa e tente de novo.")
            return
        extra = f" → {d['resposta']}" if d.get("resposta") else ""
        extra += f" ({d['motivo']})" if d.get("motivo") else ""
        self.lbl_status.configure(text=f"{cid}: {decisao}{extra}, gravada em {self.mesa.arquivo.name}")
        self.atualizar_lista()
        proxima = self.mesa.proxima_pendente(cid)
        if proxima:
            self.mostrar(proxima)
        else:
            self.mostrar(cid)
            self.fim()

    def proxima(self) -> None:
        k = self.mesa.proxima_pendente(self.atual)
        if k:
            self.mostrar(k)
        else:
            self.lbl_status.configure(text="Nenhuma pendente: todas estão conferidas.")

    def anterior(self) -> None:
        ordem = self.mesa.ids(self.filtro.get()) or [c["id"] for c in self.mesa.candidatas]
        i = ordem.index(self.atual) if self.atual in ordem else len(ordem)
        if i > 0:
            self.mostrar(ordem[i - 1])

    def fim(self) -> None:
        n = self.mesa.contagem()
        if self.mesa.estudo == 1:
            messagebox.showinfo("Divergências decididas", (
                f"As {n['total']} divergências do estudo 1 estão decididas: o gabarito confere em {n['aprovada']}, "
                f"está errado em {n['corrigida']} e {n['descartada']} foram descartadas.\n\nGrave no Git o "
                "pesquisa\\estudo2\\conferencia_estudo1.jsonl e avise o Claude: o número entra no texto (seção 4.3)."))
            return
        falta = [f"{e}: {n[f'aceitas_{e}']} aceitas, menos que as {meta} do selo"
                 for e, meta in e2.METAS.items() if n[f"aceitas_{e}"] < meta]
        texto = (f"As {n['total']} candidatas estão conferidas.\n\nCom resposta (A): {n['aceitas_A']} aceitas; o selo "
                 f"sorteia {e2.METAS['A']}.\nSem resposta (C): {n['aceitas_C']} aceitas; o selo sorteia "
                 f"{e2.METAS['C']}.\n\n")
        if falta:
            texto += "ATENÇÃO: " + "; ".join(falta) + ". Avise o Claude antes do selo: entra na seção 9 do protocolo.\n\n"
        rever = [cid for cid in self.mesa.ids("divergências")
                 if self.mesa.decisoes.get(cid, {}).get("decisao") == "aprovada"]
        if rever:
            texto += (f"{len(rever)} aprovada(s) em que o 2º conferente divergiu: vale rever no original (Mostrar: "
                      "divergências). Trocar a decisão acrescenta uma linha; a primeira fica no registro.\n\n")
        texto += ("Próximo passo (pesquisa\\estudo2\\LEIA-ME.md, passo 1): feche esta janela e grave no Git o "
                  "pesquisa\\estudo2\\conferencia.jsonl; depois, o selo (passo 2).")
        messagebox.showinfo("Conferência completa", texto)

    # ---------- abrir o original ----------
    def abrir_site(self) -> None:
        if self.blocos and self.blocos[0]["url"]:
            webbrowser.open(self.blocos[0]["url"])

    def abrir_arquivo(self) -> None:
        arq = self.blocos[0]["arquivo"] if self.blocos else None
        if not arq or not arq.exists():
            messagebox.showwarning("Sem o arquivo", f"Não achei {arq}.")
            return
        if hasattr(os, "startfile"):                       # Windows: abre no programa padrão (o PDF no leitor)
            os.startfile(arq)
        else:
            webbrowser.open(arq.resolve().as_uri())
        self.lbl_status.configure(text=f"Abri {arq.name}. Procure por: {self.blocos[0]['onde']} (Ctrl+F no valor, "
                                       "não na frase inteira: o PDF quebra as linhas).")

    def ajuda(self) -> None:
        janela = tk.Toplevel(self.raiz)
        janela.title("Como conferir")
        t = tk.Text(janela, wrap="word", width=100, height=34, font=self.f_texto, padx=12, pady=10)
        t.insert("1.0", AJUDA)
        t.configure(state="disabled")
        t.pack(fill="both", expand=True)

    def rodar(self) -> None:
        self.raiz.mainloop()


def nitidez_no_windows() -> None:
    """Sem isto, o Windows com a escala em 125% ou 150% estica a janela como imagem, e a letra fica borrada."""
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--conferente", default="Daniel")
    p.add_argument("--resumo", action="store_true", help="só mostra a contagem, sem abrir a janela")
    p.add_argument("--estudo1", action="store_true", help="as divergências do 2º conferente no gabarito do estudo 1")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    mesa = mesa_estudo1(a.conferente) if a.estudo1 else Mesa(a.conferente)
    n = mesa.contagem()
    if a.estudo1:
        print(f"estudo 1: {n['feitas']} de {n['total']} divergências decididas (✓ o gabarito confere: {n['aprovada']}, "
              f"✎ errado: {n['corrigida']}, ✗ {n['descartada']}). Arquivo: {mesa.arquivo}")
    else:
        print(f"{n['feitas']} de {n['total']} conferidas (✓ {n['aprovada']}, ✎ {n['corrigida']}, ✗ {n['descartada']}); "
              f"aceitas: {n['aceitas_A']} do A (o selo sorteia {e2.METAS['A']}) e {n['aceitas_C']} do C "
              f"(sorteia {e2.METAS['C']}). Arquivo: {mesa.arquivo}")
    if a.resumo:
        return
    if tk is None:
        raise SystemExit("Este Python não tem o tkinter. No Windows, ele vem no instalador do python.org (a opção "
                         "'tcl/tk and IDLE'); sem ele, use: python pesquisa\\estudo2\\estudo2.py conferir")
    nitidez_no_windows()
    Janela(mesa).rodar()


if __name__ == "__main__":
    main()
