"""Gera o PDF do TCC pelo LibreOffice e mede quanto de cada página está ocupado (o limite é 30 páginas desde 06/11/2026; o texto entregue não tem glossário).

    python medir.py                 build/TCC_18_artigo.docx -> build/TCC_18_artigo.pdf e a cópia ../TCC_18.pdf
    python medir.py --glossario     o mesmo com o glossário -> ../TCC_18_com_glossario.pdf

Rode depois do build.py (que gera o .docx). Precisa do LibreOffice: no Windows, o soffice é achado na pasta padrão
de instalação, mesmo fora do PATH. A medida usa o pdfplumber (requirements.txt da raiz): em cada página, a posição
mais baixa de texto ou de imagem, entre a margem de cima (3 cm) e a de baixo (2 cm); 100% é a página cheia.

O PDF daqui é o do LibreOffice. Para entregar, exporte o PDF pelo Word e confira as 30 páginas (academico/texto/LEIA-ME.md):
os dois quebram as linhas quase igual, mas não exatamente.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import pdfplumber

from build import COM_GLOSSARIO, COPIA, SAIDA

CM = 72 / 2.54                                         # pontos por centímetro (o PDF mede em pontos de 1/72")
PDF = SAIDA.with_suffix(".pdf")
COPIA_PDF = COPIA.with_suffix(".pdf")


def achar_soffice() -> str:
    """O executável do LibreOffice: o do PATH ou o da pasta padrão do Windows."""
    for nome in ("soffice", "libreoffice"):
        if caminho := shutil.which(nome):
            return caminho
    for pasta in (Path(r"C:\Program Files\LibreOffice\program"), Path(r"C:\Program Files (x86)\LibreOffice\program")):
        if (pasta / "soffice.exe").exists():
            return str(pasta / "soffice.exe")
    raise SystemExit("não achei o LibreOffice (soffice): instale-o (libreoffice.org) ou exporte o PDF pelo Word")


def gerar_pdf() -> None:
    if not SAIDA.exists():
        raise SystemExit(f"falta {SAIDA.name}: rode antes  python build.py{' --glossario' if COM_GLOSSARIO else ''}")
    if PDF.exists():
        PDF.unlink()                                   # para não medir um PDF velho se a conversão falhar
    subprocess.run([achar_soffice(), "--headless", "--convert-to", "pdf", "--outdir", str(SAIDA.parent), str(SAIDA)],
                   capture_output=True, timeout=240)
    if not PDF.exists():
        raise SystemExit("o LibreOffice não gerou o PDF (feche o Word ou o LibreOffice abertos e tente de novo)")


def medir() -> list[float]:
    """A fração ocupada de cada página: do topo útil (3 cm) até o ponto mais baixo de texto ou imagem."""
    fracoes = []
    with pdfplumber.open(PDF) as doc:
        for pagina in doc.pages:
            topo, base = 3 * CM, float(pagina.height) - 2 * CM
            fundos = [w["bottom"] for w in pagina.extract_words()] + [im["bottom"] for im in pagina.images]
            fracoes.append((max(fundos) - topo) / (base - topo) if fundos else 0.0)
    return fracoes


if __name__ == "__main__":
    gerar_pdf()
    fracoes = medir()
    print(" | ".join(f"p{i}: {100 * f:3.0f}%" for i, f in enumerate(fracoes, 1)))
    print(f"{len(fracoes)} páginas; a última ocupa {100 * fracoes[-1]:.0f}%")
    shutil.copy(PDF, COPIA_PDF)
    print(f"cópia: {COPIA_PDF}")
    if not COM_GLOSSARIO and len(fracoes) > 30:
        sys.exit("passou de 30 páginas: enxugue o conteudo.txt (o LEIA-ME de academico/texto/ diz onde é mais barato)")
