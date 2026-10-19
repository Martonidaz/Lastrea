"""Gera o PDF pelo LibreOffice e mede quanto de cada página está ocupado (texto e imagens)."""
import re
import subprocess
import sys
from pathlib import Path

pdf = Path("build/TCC_14_artigo.pdf")
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", "build", "build/TCC_14_artigo.docx"],
               capture_output=True, timeout=240)
out = subprocess.run(["pdftotext", "-bbox-layout", str(pdf), "-"], capture_output=True, text=True).stdout
pages = re.findall(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', out, re.S)
topo, util = 3 / 2.54 * 72, None
total = 0.0
linhas = []
for i, (w, h, body) in enumerate(pages, 1):
    base = float(h) - 2 / 2.54 * 72
    ys = [float(y) for y in re.findall(r'<block xMin="[\d.]+" yMin="[\d.]+" xMax="[\d.]+" yMax="([\d.]+)"', body)]
    frac = (max(ys) - topo) / (base - topo) if ys else 0
    linhas.append(f"p{i}: {100 * frac:3.0f}%")
print(" | ".join(linhas))
print(f"{len(pages)} páginas; a última ocupa {linhas[-1].split(': ')[1].strip()}")
