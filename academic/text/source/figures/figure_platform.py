"""As figuras novas do TCC 18 (doc 24, seção 6): a plataforma, o ciclo de DataOps, a linhagem de uma resposta e a
matriz de detecção.

  platform_map.png      Figura 1 (Introdução): o painel, as camadas, os portões entre elas, a saída do LLM de volta
                           à Bronze e as três faixas transversais (linhagem, observabilidade, governança);
  platform_dataops.png   Figura 3 (2.2): detectar → localizar → diagnosticar → sugerir → corrigir → verificar;
  platform_lineage.png  Figura 5 (3.2): a linhagem da pergunta p076 do teste, no modelo W3C PROV, com os valores
                           reais (fonte, SHA-256, unidade, posição na busca, chamada, resposta, portão, decisão),
                           lidos de lastrea/lineage/lineage.json;
  platform_matrix.png    Figura 7 (4.1): os 24 erros de RAG no teste, por tipo, pela etapa onde nasceram e pelo
                           portão que os barrou, lidos de lastrea/lineage/traceability.json.

O padrão das outras figuras: letra de 12 pt NA PÁGINA (cada figura é desenhada na largura em que entra, até 16,0 cm),
tons de cinza, TeX Gyre Termes. Uso: python figure_platform.py (grava .png a 600 dpi e .pdf e confere os números).
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon  # noqa: E402

from lastrea import paths  # noqa: E402

AQUI = Path(__file__).resolve().parent
LINHAGEM = paths.PACOTE / "lineage" / "lineage.json"
RASTREABILIDADE = paths.PACOTE / "lineage" / "traceability.json"
CM = 1 / 2.54
CLARO, MEDIO, ESCURO, TINTA = "#f2f2f2", "#d9d9d9", "#a6a6a6", "#262626"

plt.rcParams.update(
    {
        "font.family": "TeX Gyre Termes",
        "font.size": 12,
        "pdf.fonttype": 42,
        "axes.linewidth": 0.8,
        "lines.linewidth": 0.8,
    }
)


def tela(largura: float, altura: float):
    fig = plt.figure(figsize=(largura * CM, altura * CM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, largura)
    ax.set_ylim(0, altura)
    ax.axis("off")
    return fig, ax


def caixa(ax, x, y, w, h, texto="", fundo=CLARO, borda=TINTA, tracejada=False, negrito=False, raio=0.12, **kw):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle=f"round,pad=0,rounding_size={raio}",
            fc=fundo,
            ec=borda,
            lw=0.8,
            ls=(0, (3, 2)) if tracejada else "-",
        )
    )
    if texto:
        ax.text(
            x + w / 2,
            y + h / 2,
            texto,
            ha="center",
            va="center",
            linespacing=1.15,
            fontweight="bold" if negrito else "normal",
            **kw,
        )


def seta(ax, x1, y1, x2, y2, tracejada=False, curva=0.0):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>",
            color=TINTA,
            lw=0.8,
            mutation_scale=9,
            ls=(0, (3, 2)) if tracejada else "-",
            shrinkA=0,
            shrinkB=0,
            connectionstyle=f"arc3,rad={curva}",
        ),
    )


def losango(ax, cx, cy, r=0.22):
    ax.add_patch(
        Polygon([(cx, cy + r), (cx + r, cy), (cx, cy - r), (cx - r, cy)], closed=True, fc=ESCURO, ec=TINTA, lw=0.8)
    )


def gravar(fig, nome: str, largura: float) -> None:
    for ext, dpi in (("png", 600), ("pdf", None)):
        fig.savefig(AQUI / f"{nome}.{ext}", dpi=dpi)
    plt.close(fig)
    print(f"{nome}: {largura:.2f} cm de largura (use este valor no 4º campo da linha da figura no content.txt)")


# ---------------------------------------------------------------- Figura 1: o mapa da plataforma
def mapa() -> None:
    """TCC 21: o caminho do dado, da fonte ao usuário, com o portão de cada passagem; o registro embaixo, que todas as
    etapas alimentam; e o painel, que lê o registro."""
    L, H = 16.0, 8.2
    fig, ax = tela(L, H)
    ax.text(L / 2, 7.85, "Lastrea", ha="center", va="center", fontweight="bold", fontsize=13)

    # 1ª linha: as fontes e as camadas, com o portão de cada passagem
    nomes = ["Fontes\n(Receita, FGC,\nTesouro, B3)", "Landing", "Bronze", "Silver", "Gold", "Serving"]
    w0, w = 2.3, 1.75
    g = (L - 0.1 - w0 - 5 * w) / 5
    xs = [0.05] + [0.05 + w0 + g + i * (w + g) for i in range(5)]
    y, h = 5.75, 1.15
    for i, n in enumerate(nomes):
        caixa(
            ax,
            xs[i],
            y,
            w0 if i == 0 else w,
            h,
            n,
            fundo="white" if i == 0 else MEDIO,
            negrito=i > 0,
            fontsize=9 if i == 0 else 12,
        )
    portoes = [
        "arquivo igual\nao capturado?",
        "origem\nregistrada?",
        "formato e\nids certos?",
        "regra vigente?\nnada sumiu?",
        "índices\nconferidos?",
    ]
    for i, rotulo in enumerate(portoes):
        x_fim = xs[i] + (w0 if i == 0 else w)
        cx = x_fim + g / 2
        seta(ax, x_fim, y + h / 2, xs[i + 1], y + h / 2)
        losango(ax, cx, y + h / 2)
        ax.text(cx + (0.15 if i == 0 else 0), y - 0.55, rotulo, ha="center", va="center", fontsize=9, linespacing=1.1)

    # 2ª linha: o LLM lê os trechos da Serving; a resposta dele passa pelos portões da entrega antes do usuário
    yl, hl = 2.95, 1.15
    lx, lw_ = L - 4.75, 4.7
    caixa(
        ax,
        lx,
        yl,
        lw_,
        hl,
        "LLM local: lê a pergunta e\nos trechos e responde (a\nresposta ainda não é conferida)",
        fundo="white",
        fontsize=9,
    )
    seta(ax, xs[5] + w / 2, y, xs[5] + w / 2, yl + hl)
    px = lx - 1.1
    seta(ax, lx, yl + hl / 2, px + 0.3, yl + hl / 2)
    losango(ax, px, yl + hl / 2, r=0.3)
    ax.text(
        px + 0.4,
        yl - 0.05,
        "portões da entrega:\nV1–V3 (regras) e C (estatístico)",
        ha="left",
        va="top",
        fontsize=9,
        linespacing=1.1,
    )
    ux = px - 3.4
    seta(ax, px - 0.3, yl + hl / 2, ux + 1.9, yl + hl / 2)
    caixa(ax, ux, yl + 0.15, 1.9, hl - 0.3, "Usuário", fundo="white")
    ax.text(
        (ux + 1.9 + px - 0.3) / 2, yl + hl / 2 + 0.22, "aprovada", ha="center", va="center", fontsize=9, style="italic"
    )
    # reprovada: a resposta vai para a quarentena, com o motivo; o usuário recebe "Não encontrei"
    qy, qh = 0.35, 1.25
    qx, qw = px - 3.3, 6.6
    seta(ax, px, yl + hl / 2 - 0.3, px, qy + qh)
    ax.text(px - 0.12, (yl + qy + qh) / 2, "reprovada", ha="right", va="center", fontsize=9, style="italic")
    caixa(
        ax,
        qx,
        qy,
        qw,
        qh,
        "Quarentena: a resposta fica retida,\ncom o motivo; o usuário recebe\n“Não encontrei”",
        fundo=CLARO,
        fontsize=9,
    )
    gravar(fig, "plataforma_mapa", L)


# ---------------------------------------------------------------- Figura 3: o ciclo de DataOps
def dataops() -> None:
    L, H = 16.0, 3.35
    fig, ax = tela(L, H)
    w, h, g = 4.2, 1.15, 1.2
    xs = [0.55, 0.55 + w + g, 0.55 + 2 * (w + g)]
    cima = [("Detectar", "portões e alertas"), ("Localizar", "na linhagem"), ("Diagnosticar", "catálogo de falhas")]
    baixo = [("Verificar", "os mesmos portões"), ("Corrigir", "o engenheiro"), ("Sugerir", "o que fazer")]
    yc, yb = 2.1, 0.1
    for i, (a, b) in enumerate(cima):
        caixa(ax, xs[i], yc, w, h, "", fundo=CLARO)
        ax.text(xs[i] + w / 2, yc + h * 0.68, a, ha="center", va="center", fontweight="bold")
        ax.text(xs[i] + w / 2, yc + h * 0.3, b, ha="center", va="center")
    for i, (a, b) in enumerate(baixo):
        caixa(ax, xs[i], yb, w, h, "", fundo="white" if a == "Corrigir" else CLARO)
        ax.text(xs[i] + w / 2, yb + h * 0.68, a, ha="center", va="center", fontweight="bold")
        ax.text(xs[i] + w / 2, yb + h * 0.3, b, ha="center", va="center")
    for i in range(2):
        seta(ax, xs[i] + w, yc + h / 2, xs[i + 1], yc + h / 2)  # em cima, para a direita
        seta(ax, xs[i + 1], yb + h / 2, xs[i] + w, yb + h / 2)  # embaixo, para a esquerda
    seta(ax, xs[2] + w / 2, yc, xs[2] + w / 2, yb + h)  # diagnosticar → sugerir
    seta(ax, xs[0] + w / 2, yb + h, xs[0] + w / 2, yc)  # verificar → detectar
    gravar(fig, "plataforma_dataops", L)


# ---------------------------------------------------------------- Figura 5: a linhagem da p076, no modelo PROV
def entidade(ax, cx, cy, texto, w=3.7, h=1.2):
    ax.add_patch(Ellipse((cx, cy), w, h, fc=MEDIO, ec=TINTA, lw=0.8))
    ax.text(cx, cy, texto, ha="center", va="center", linespacing=1.1)


def atividade(ax, cx, cy, texto, w=3.0, h=1.0):
    caixa(ax, cx - w / 2, cy - h / 2, w, h, texto, fundo="white", raio=0.02)


def agente(ax, cx, cy, texto, w=2.6, h=0.75):
    ax.add_patch(
        Polygon(
            [
                (cx - w / 2, cy - h / 2),
                (cx + w / 2, cy - h / 2),
                (cx + w / 2, cy + h * 0.2),
                (cx, cy + h / 2 + 0.18),
                (cx - w / 2, cy + h * 0.2),
            ],
            closed=True,
            fc=ESCURO,
            ec=TINTA,
            lw=0.8,
        )
    )
    ax.text(cx, cy - 0.04, texto, ha="center", va="center")


def linhagem() -> None:
    d = json.loads(LINHAGEM.read_text(encoding="utf-8"))
    p = next(q for q in d["perguntas"] if q["id"] == "p076")
    fonte = {f["fonte"]: f for f in d["fontes"]}["TD"]
    gulosa = next(c for c in p["chamadas"] if c["execucao"] == "rag" and c["amostra"] == -1)
    ev = p["evidencia"][0]
    # confere os valores que a figura escreve
    assert p["conjunto"] == "teste" and p["gabarito"] == "18h"
    assert ev["id"] == "TD:s13.1" and ev["rotulo"] == "T2" and ev["pos_hibrida"] == 2
    assert gulosa["resposta"] == "9h30" and gulosa["citacao"] == "T2" and gulosa["temperatura"] == 0.0
    assert gulosa["semente"] == 2026 and gulosa["ordem_no_registro"] == 531
    assert p["validacao"]["V3"] == "falhou" and p["validacao"]["citado"]["id"] == "TD:s13.1"
    assert (
        p["decisao"]["entrega"]["G0"]
        and not p["decisao"]["entrega"]["G1"]
        and fonte["vigencia_conferida_em"] == "2026-10-11"
    )
    sha = fonte["sha256"][:8]

    L, H = 16.0, 5.85
    fig, ax = tela(L, H)
    cx = [2.0, 6.0, 10.0, 14.0]
    y1, y2 = 3.65, 1.62
    entidade(ax, cx[0], y1, f"fonte TD\nSHA {sha}…")
    atividade(ax, cx[1], y1, "ingestão\n11/10/2026")
    entidade(ax, cx[2], y1, "unidade\nTD:s13.1 = T2")
    atividade(ax, cx[3], y1, "busca híbrida\n2º lugar")
    atividade(ax, cx[3], y2, f"gulosa, T = 0\nchamada nº {gulosa['ordem_no_registro']}", w=3.2)
    entidade(ax, cx[2], y2, "“9h30”\ncita T2")
    atividade(ax, cx[1], y2, "portão V3\nancoragem")
    entidade(ax, cx[0], y2, "“Não encontrei”\nsem ancoragem", w=3.8)
    # as relações, na ordem do caminho
    seta(ax, cx[0] + 1.85, y1, cx[1] - 1.5, y1)
    seta(ax, cx[1] + 1.5, y1, cx[2] - 1.85, y1)
    seta(ax, cx[2] + 1.85, y1, cx[3] - 1.5, y1)
    seta(ax, cx[3], y1 - 0.5, cx[3], y2 + 0.5)
    seta(ax, cx[3] - 1.6, y2, cx[2] + 1.85, y2)
    seta(ax, cx[2] - 1.85, y2, cx[1] + 1.5, y2)
    seta(ax, cx[1] - 1.5, y2, cx[0] + 1.9, y2)
    # os agentes: quem responde pela atividade
    agente(ax, cx[1], 5.15, "extrator")
    ax.plot([cx[1], cx[1]], [4.78, y1 + 0.5], color=TINTA, lw=0.8, ls=(0, (1, 1.5)))
    agente(ax, cx[3], 0.42, "qwen2.5:3b")
    ax.plot([cx[3], cx[3]], [0.8, y2 - 0.5], color=TINTA, lw=0.8, ls=(0, (1, 1.5)))
    # a evidência: o valor certo estava no trecho citado (18h); o portão V3 viu que 9h30 não está nele
    ax.text(12.0, 5.15, "gabarito: 18h, que está em T2", ha="center", va="center", style="italic")
    gravar(fig, "plataforma_linhagem", L)


# ---------------------------------------------------------------- Figura 7: a matriz de detecção
def matriz() -> None:
    r = json.loads(RASTREABILIDADE.read_text(encoding="utf-8"))
    linhas = [
        ("valor_de_outra_pergunta", "valor de outra pergunta"),
        ("sim_nao_invertido", "sim e não invertidos"),
        ("barrado_V3", "valor ausente do trecho"),
        ("barrado_V1", "sem o formato pedido"),
        ("barrado_V2", "trecho fora do contexto"),
    ]
    etapas = [("busca", "busca"), ("leitura_do_modelo", "leitura"), ("decisao_de_responder_sem_base", "sem base")]
    portoes = ["V1", "V2", "V3", "C", "nenhum"]
    conta = {}
    for e in r["erros"]:
        conta[(e["tipo"], e["etapa"])] = conta.get((e["tipo"], e["etapa"]), 0) + 1
        conta[(e["tipo"], e["portao"])] = conta.get((e["tipo"], e["portao"]), 0) + 1
    assert (
        len(r["erros"]) == 24 and r["deteccao"]["barrados"] == 9 and r["localizacao"]["por_etapa"].get("busca", 0) == 0
    )

    L = 16.0
    rot, hl = 4.95, 0.6
    largura_e = [1.35, 1.6, 1.95]
    largura_p = [1.15, 1.15, 1.15, 1.15, 1.55]
    n = len(linhas) + 3
    H = n * hl + 0.1
    fig, ax = tela(L, H)
    topo = H - 0.05

    def celula(col_x, col_w, lin, texto, fundo="white", negrito=False):
        y = topo - (lin + 1) * hl
        ax.add_patch(plt.Rectangle((col_x, y), col_w, hl, fc=fundo, ec=TINTA, lw=0.5))
        ax.text(
            col_x + col_w / 2, y + hl / 2, texto, ha="center", va="center", fontweight="bold" if negrito else "normal"
        )

    xs_e = [rot + sum(largura_e[:i]) for i in range(3)]
    xs_p = [rot + sum(largura_e) + sum(largura_p[:i]) for i in range(5)]
    we_t, wp_t = sum(largura_e), sum(largura_p)
    # cabeçalho em dois andares
    y = topo - hl
    ax.add_patch(plt.Rectangle((0, y - hl), rot, 2 * hl, fc="white", ec=TINTA, lw=0.5))
    ax.text(0.15, y - hl / 2 + 0.02, "Tipo de erro (n)", ha="left", va="center", fontweight="bold")
    celula(rot, we_t, 0, "Onde nasceu", negrito=True)
    celula(rot + we_t, wp_t, 0, "Portão que barrou", negrito=True)
    for (_, t), x, we in zip(etapas, xs_e, largura_e, strict=True):
        celula(x, we, 1, t)
    for t, x, wp in zip(portoes, xs_p, largura_p, strict=True):
        celula(x, wp, 1, t)

    def tom(v):
        return "white" if v == 0 else (CLARO if v <= 2 else (MEDIO if v <= 8 else ESCURO))

    for i, (chave, nome) in enumerate(linhas):
        lin = i + 2
        total = sum(1 for e in r["erros"] if e["tipo"] == chave)
        yb = topo - (lin + 1) * hl
        ax.add_patch(plt.Rectangle((0, yb), rot, hl, fc="white", ec=TINTA, lw=0.5))
        ax.text(0.15, yb + hl / 2, f"{nome} ({total})", ha="left", va="center")
        for (k, _), x, we in zip(etapas, xs_e, largura_e, strict=True):
            v = conta.get((chave, k), 0)
            celula(x, we, lin, str(v) if v else "–", fundo=tom(v))
        for k, x, wp in zip(portoes, xs_p, largura_p, strict=True):
            v = conta.get((chave, k), 0)
            celula(x, wp, lin, str(v) if v else "–", fundo=tom(v))
    lin = len(linhas) + 2
    yb = topo - (lin + 1) * hl
    ax.add_patch(plt.Rectangle((0, yb), rot, hl, fc="white", ec=TINTA, lw=0.5))
    ax.text(0.15, yb + hl / 2, f"Total ({len(r['erros'])})", ha="left", va="center", fontweight="bold")
    for (k, _), x, we in zip(etapas, xs_e, largura_e, strict=True):
        celula(x, we, lin, str(r["localizacao"]["por_etapa"].get(k, 0)), negrito=True)
    for k, x, wp in zip(portoes, xs_p, largura_p, strict=True):
        celula(x, wp, lin, str(r["deteccao"]["por_portao"].get(k, 0)), negrito=True)
    gravar(fig, "plataforma_matriz", L)


if __name__ == "__main__":
    mapa()
    dataops()
    linhagem()
    matriz()
