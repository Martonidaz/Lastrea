"""Baixar um gráfico do Analytics em CSV, XLSX ou PDF (22/11, pedido do Daniel: "qualquer um dos gráficos").

A página manda o que o gráfico desenhou, como uma tabela (o título, as colunas e as linhas), e recebe o arquivo. Os
três formatos têm o mesmo conteúdo:

  csv   separado por ";" e com vírgula decimal, em UTF-8 com a marca do início (BOM): o Excel em português abre
        direto, com os acentos certos. Um texto que começa com =, +, - ou @ ganha um apóstrofo na frente, para o Excel
        não o executar como fórmula (a "injeção de fórmulas", CWE-1236);
  xlsx  uma planilha (openpyxl), com os números como números e os textos marcados como texto (um "=1+1" fica escrito,
        não calculado);
  pdf   o gráfico (as colunas de números contra a primeira, se ela for de números; senão, barras da primeira coluna
        de números) e a tabela, em páginas A4 deitadas (matplotlib, sem tela).

Os limites protegem a API de um pedido enorme: até 30 colunas, 5.000 linhas e 5.000 caracteres por célula (o texto
de uma fonte cabe). Um verdadeiro ou falso sai como "sim" ou "não" no CSV e no PDF, e como lógico no XLSX."""

import csv
import io
import re
import unicodedata

FORMATOS = {
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf",
}
MAX_COLUNAS, MAX_LINHAS, MAX_CELULA, MAX_TITULO = 30, 5000, 5000, 120
PERIGOSOS = ("=", "+", "-", "@")
LINHAS_POR_PAGINA = 32


def nome_do_arquivo(titulo: str, formato: str) -> str:
    """ "Risco e cobertura (41 respostas)" -> "risco-e-cobertura-41-respostas.csv": sem acento, sem espaço."""
    sem_acento = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    return (re.sub(r"[^a-z0-9]+", "-", sem_acento.lower()).strip("-") or "grafico") + f".{formato}"


def _conferir(formato, titulo, colunas, linhas) -> None:
    if formato not in FORMATOS:
        raise ValueError(f"formato desconhecido: {formato!r} (só csv, xlsx ou pdf)")
    if not isinstance(titulo, str) or len(titulo) > MAX_TITULO:
        raise ValueError("o título tem de ser um texto de até 120 caracteres")
    if (
        not isinstance(colunas, list)
        or not 1 <= len(colunas) <= MAX_COLUNAS
        or not all(isinstance(c, str) for c in colunas)
    ):
        raise ValueError("as colunas: de 1 a 30 nomes")
    if not isinstance(linhas, list) or len(linhas) > MAX_LINHAS:
        raise ValueError("as linhas: até 5.000")
    for linha in linhas:
        if not isinstance(linha, list) or len(linha) != len(colunas):
            raise ValueError("cada linha tem de ter uma célula por coluna")
        for c in linha:
            if not (c is None or isinstance(c, (bool, int, float, str))) or (
                isinstance(c, str) and len(c) > MAX_CELULA
            ):
                raise ValueError("cada célula: um número, sim ou não, um texto de até 5.000 caracteres ou vazia")


def _numero_br(x) -> str:
    return repr(x if isinstance(x, int) or not float(x).is_integer() else int(x)).replace(".", ",")


def _csv(colunas, linhas) -> bytes:
    saida = io.StringIO()
    w = csv.writer(saida, delimiter=";", lineterminator="\r\n")
    w.writerow(colunas)
    for linha in linhas:
        w.writerow(
            [
                ""
                if c is None
                else ("sim" if c else "não")
                if isinstance(c, bool)
                else _numero_br(c)
                if isinstance(c, (int, float))
                else ("'" + c if c.startswith(PERIGOSOS) else c)
                for c in linha
            ]
        )
    return ("﻿" + saida.getvalue()).encode("utf-8")


def _xlsx(titulo, colunas, linhas) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    livro = Workbook()
    folha = livro.active
    folha.title = (re.sub(r"[\[\]:*?/\\]", " ", titulo)[:31]).strip() or "grafico"
    folha.append(colunas)
    for c in folha[1]:
        c.font = Font(bold=True)
    for i, linha in enumerate(linhas, start=2):
        for j, valor in enumerate(linha, start=1):
            celula = folha.cell(row=i, column=j)
            celula.value = valor
            if isinstance(valor, str):
                celula.data_type = "s"  # texto, sempre: nunca uma fórmula
    saida = io.BytesIO()
    livro.save(saida)
    return saida.getvalue()


def _pdf(titulo, colunas, linhas) -> bytes:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    e_numero = lambda c: isinstance(c, (int, float)) and not isinstance(c, bool)  # noqa: E731
    numerica = [
        j
        for j in range(len(colunas))
        if linhas
        and all(e_numero(item[j]) or item[j] is None for item in linhas)
        and any(e_numero(item[j]) for item in linhas)
    ]
    saida = io.BytesIO()
    with PdfPages(saida) as pdf:
        if numerica:
            fig, ax = plt.subplots(figsize=(11.69, 8.27))
            if 0 in numerica and len(numerica) > 1:  # linhas: cada coluna de números contra a primeira
                xs = [item[0] for item in linhas]
                for j in numerica[1:]:
                    ax.plot(
                        xs, [item[j] for item in linhas], marker="o" if len(linhas) <= 50 else None, label=colunas[j]
                    )
                ax.set_xlabel(colunas[0])
                ax.legend()
            else:  # barras: a primeira coluna de números, por linha
                j = numerica[0]
                rotulos = (
                    [str(item[0]) for item in linhas] if 0 not in numerica else [str(i + 1) for i in range(len(linhas))]
                )
                ax.bar(range(len(linhas)), [item[j] or 0 for item in linhas])
                ax.set_xticks(
                    range(len(linhas)),
                    rotulos,
                    rotation=45 if len(linhas) > 6 else 0,
                    ha="right" if len(linhas) > 6 else "center",
                )
                ax.set_ylabel(colunas[j])
            ax.set_title(titulo)
            ax.grid(alpha=0.3)
            fig.tight_layout()
            pdf.savefig(fig)
            plt.close(fig)

        def celula(c) -> str:
            if c is None:
                return ""
            if isinstance(c, bool):
                return "sim" if c else "não"
            if isinstance(c, float):
                return f"{c:.4g}".replace(".", ",")
            return str(c)[:120]

        texto = [[celula(c) for c in item] for item in linhas]
        for inicio in range(0, max(len(texto), 1), LINHAS_POR_PAGINA):
            fig, ax = plt.subplots(figsize=(11.69, 8.27))
            ax.axis("off")
            ax.set_title(titulo if inicio == 0 else f"{titulo} (continuação)")
            parte = texto[inicio : inicio + LINHAS_POR_PAGINA] or [[""] * len(colunas)]
            tabela = ax.table(cellText=parte, colLabels=colunas, loc="upper center", cellLoc="left")
            tabela.auto_set_font_size(False)
            tabela.set_fontsize(8)
            pdf.savefig(fig)
            plt.close(fig)
    return saida.getvalue()


def exportar(formato: str, titulo: str, colunas: list, linhas: list) -> tuple[bytes, str, str]:
    """(o arquivo, o tipo dele, o nome para baixar). ValueError se o pedido passa dos limites."""
    _conferir(formato, titulo, colunas, linhas)
    arquivo = {
        "csv": lambda: _csv(colunas, linhas),
        "xlsx": lambda: _xlsx(titulo, colunas, linhas),
        "pdf": lambda: _pdf(titulo, colunas, linhas),
    }[formato]()
    return arquivo, FORMATOS[formato], nome_do_arquivo(titulo, formato)
