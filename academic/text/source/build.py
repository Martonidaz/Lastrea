"""Monta o TCC (a versão é a constante VERSAO, hoje 22) em .docx sobre o pacote do TCC 11, copiando a formatação de cada tipo de bloco.

Entrada: content.txt (marcação descrita no cabeçalho do arquivo), eq/*.png e as figuras de fig/ (fig1 a fig3 e conceito_*).
Saída:   build/TCC_18_artigo.docx e a cópia que vale, ../TCC_18.docx (na pasta tcc)
         com --glossario: build/TCC_18_com_glossario.docx e ../TCC_18_com_glossario.docx
Depois:  python measure.py (o PDF e as 25 páginas) e python check_citations.py
"""

from __future__ import annotations

import re
import shutil
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from lxml import etree
from PIL import Image

BASE = Path(__file__).resolve().parent
MODELO = BASE / "modelo11"
PKG = BASE / "build" / "pkg"
VERSAO = 24  # o número do TCC: muda o nome dos arquivos gerados
# python build.py --glossario  -> o mesmo documento com o GLOSSÁRIO (glossary.txt) depois das referências
COM_GLOSSARIO = "--glossario" in sys.argv
SAIDA = BASE / "build" / f"tcc_{VERSAO}_{'with_glossary' if COM_GLOSSARIO else 'article'}.docx"
COPIA = BASE.parent / (f"tcc_{VERSAO}_with_glossary.docx" if COM_GLOSSARIO else f"tcc_{VERSAO}.docx")
SE_MEDIA = "e3b30ddc761f65986e96b389afc75a27a4e920fe.png"  # Eq. da entropia semântica do TCC 11 (reaproveitada)
EMU_POR_PX_600DPI = 1524  # mesma escala das equações do TCC 11
TITULO_DOC = (
    "LASTREA: BASE DE CONHECIMENTO COM CONTROLE DE QUALIDADE DE DADOS PARA MITIGAR ALUCINAÇÕES DE MODELOS DE LINGUAGEM"
)
AUTOR = "Daniel Marton Barbosa"

# ----------------------------------------------------------------------------------------------
# Formatação de caractere (idêntica à do TCC 11: Times New Roman, b/i explícitos)
# ----------------------------------------------------------------------------------------------
RF = (
    '<w:rFonts w:ascii="Times New Roman" w:cs="Times New Roman" '
    'w:eastAsia="Times New Roman" w:hAnsi="Times New Roman"/>'
)


def rpr(b=False, i=False, sz=24, sc=False, va=None, hl=False) -> str:
    s = RF
    s += "<w:b/><w:bCs/>" if b else '<w:b w:val="false"/><w:bCs w:val="false"/>'
    s += "<w:i/><w:iCs/>" if i else '<w:i w:val="false"/><w:iCs w:val="false"/>'
    if sc:
        s += "<w:smallCaps/>"
    s += f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
    if hl:
        s += '<w:highlight w:val="yellow"/>'
    if va:
        s += f'<w:vertAlign w:val="{va}"/>'
    return f"<w:rPr>{s}</w:rPr>"


def esc(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


PLACEHOLDER = re.compile(r"(\[VALOR\]|\[VALUE\])")


def inline(texto: str, **base) -> list[tuple[str, dict]]:
    """Marcação → lista de (texto, formato). **b** *i* ~sub~ ^sup^ {{realce}}; \\ escapa."""
    ini = dict(b=False, i=False, sub=False, sup=False, hl=False, sc=False)
    ini.update(base)
    st, runs, buf = dict(ini), [], []

    def flush():
        if buf:
            runs.append(("".join(buf), dict(st)))
            buf.clear()

    j, n = 0, len(texto)
    while j < n:
        c = texto[j]
        if c == "\\" and j + 1 < n:
            buf.append(texto[j + 1])
            j += 2
            continue
        if texto.startswith("**", j):
            flush()
            st["b"] = not st["b"]
            j += 2
            continue
        if c == "*":
            flush()
            st["i"] = not st["i"]
            j += 1
            continue
        if c == "~":
            flush()
            st["sub"] = not st["sub"]
            j += 1
            continue
        if c == "^":
            flush()
            st["sup"] = not st["sup"]
            j += 1
            continue
        if texto.startswith("{{", j):
            flush()
            st["hl"] = True
            j += 2
            continue
        if texto.startswith("}}", j):
            flush()
            st["hl"] = ini["hl"]
            j += 2
            continue
        buf.append(c)
        j += 1
    flush()
    for k in ("b", "i", "sub", "sup", "hl"):
        if st[k] != ini[k]:
            raise SystemExit(f"marcação desbalanceada ({k}) em: {texto[:90]}…")
    out = []
    for t, f in runs:
        for parte in PLACEHOLDER.split(t):
            if parte:
                g = dict(f)
                if PLACEHOLDER.fullmatch(parte):
                    g["hl"] = True
                out.append((parte, g))
    return out


def runs_xml(runs, sz=24) -> str:
    xs = []
    for t, f in runs:
        va = "subscript" if f["sub"] else "superscript" if f["sup"] else None
        xs.append(f'<w:r>{rpr(f["b"], f["i"], sz, f["sc"], va, f["hl"])}<w:t xml:space="preserve">{esc(t)}</w:t></w:r>')
    return "".join(xs)


def p(ppr: str, runs_or_xml, sz=24) -> str:
    corpo = runs_or_xml if isinstance(runs_or_xml, str) else runs_xml(runs_or_xml, sz)
    return f"<w:p><w:pPr>{ppr}</w:pPr>{corpo}</w:p>"


# ----------------------------------------------------------------------------------------------
# Formatação de parágrafo
#   primeira página: TCC 7 (título em versalete 14 pt à esquerda; resumo/abstract em 11 pt)
#   corpo: TCC 11 (12 pt, entrelinha 1,5, justificado), sem o recuo da 1ª linha, como no TCC 7 (desde 26/10)
# ----------------------------------------------------------------------------------------------
PP = {
    "titulo": '<w:spacing w:after="240" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/>',
    "autor": '<w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="right"/>',
    "vazio": '<w:spacing w:after="0" w:line="240"/>',
    "resumo_titulo": '<w:keepNext/><w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="both"/>',
    "resumo": '<w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="both"/>',
    "palavras": '<w:spacing w:before="240" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="both"/>',  # a linha em branco do TCC 7
    "secao": (
        '<w:keepNext/><w:spacing w:before="280" w:after="140" w:line="360" w:lineRule="auto"/>'
        '<w:jc w:val="left"/><w:outlineLvl w:val="0"/>'
    ),
    "secao_np": (
        '<w:keepNext/><w:pageBreakBefore/><w:spacing w:before="280" w:after="140" w:line="360" '
        'w:lineRule="auto"/><w:jc w:val="left"/><w:outlineLvl w:val="0"/>'
    ),
    "subsecao": (
        '<w:keepNext/><w:spacing w:before="220" w:after="110" w:line="360" w:lineRule="auto"/>'
        '<w:jc w:val="left"/><w:outlineLvl w:val="1"/>'
    ),
    "p": '<w:spacing w:after="0" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/>',  # sem recuo, como no TCC 7
    "alinea": '<w:spacing w:after="120" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="708"/><w:jc w:val="both"/>',
    "hipotese": '<w:spacing w:after="120" w:line="360" w:lineRule="auto"/><w:ind w:left="708"/><w:jc w:val="both"/>',
    "lista": (
        '<w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'
        '<w:spacing w:after="100" w:line="360" w:lineRule="auto"/><w:ind w:left="708" w:hanging="283"/>'
        '<w:jc w:val="both"/>'
    ),
    "leg_eq": '<w:keepNext/><w:spacing w:before="160" w:after="60" w:line="360" w:lineRule="auto"/><w:jc w:val="left"/>',
    "leg_tab": '<w:keepNext/><w:spacing w:before="200" w:after="80" w:line="360" w:lineRule="auto"/><w:jc w:val="left"/>',
    "img_eq": '<w:keepNext/><w:spacing w:before="80" w:after="80" w:line="360" w:lineRule="auto"/><w:jc w:val="center"/>',
    "img_fig": '<w:keepNext/><w:spacing w:before="80" w:after="80" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>',
    "fonte": '<w:spacing w:after="160" w:line="360" w:lineRule="auto"/><w:jc w:val="left"/>',
    "fonte_antes_nota": '<w:keepNext/><w:spacing w:after="0" w:line="360" w:lineRule="auto"/><w:jc w:val="left"/>',
    "nota": '<w:spacing w:after="160" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/>',
    "ref": '<w:spacing w:after="160" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/>',
    "glossario": '<w:spacing w:after="120" w:line="240" w:lineRule="auto"/><w:jc w:val="both"/>',
    "celula": '<w:keepNext/><w:spacing w:after="0" w:line="240"/><w:jc w:val="{al}"/>',
}


def ingles(par_xml: str) -> str:
    """Marca os runs do abstract como inglês (revisão ortográfica e hifenização corretas no Word)."""
    return par_xml.replace("</w:rPr></w:r>", '<w:lang w:val="en-US"/></w:rPr></w:r>')


def rotulo(label: str, texto: str, sz=24, i=False) -> list:
    """'Fonte: ' em negrito + texto normal (padrão do TCC 11)."""
    return [(label, dict(b=True, i=i, sub=False, sup=False, hl=False, sc=False))] + inline(texto, i=i)


# ----------------------------------------------------------------------------------------------
# Imagens
# ----------------------------------------------------------------------------------------------
class Midia:
    def __init__(self):
        self.rels: list[tuple[str, str]] = []  # (rId, alvo)
        self.copias: list[tuple[Path, str]] = []
        self.prox_rid = 20
        self.prox_id = 1

    def registrar(self, origem: Path | None, alvo: str) -> str:
        rid = f"rId{self.prox_rid}"
        self.prox_rid += 1
        self.rels.append((rid, alvo))
        if origem is not None:
            self.copias.append((origem, alvo))
        return rid

    def drawing(self, rid: str, cx: int, cy: int, nome: str, descr: str) -> str:
        did = self.prox_id
        self.prox_id += 1
        A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
        PIC = 'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
        return (
            f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{did}" name="{esc(nome)}" descr="{esc(descr)}"/>'
            f'<wp:cNvGraphicFramePr><a:graphicFrameLocks {A} noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic {A}><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic {PIC}><pic:nvPicPr><pic:cNvPr id="{did}" name="{esc(nome)}" descr="{esc(descr)}"/>'
            f'<pic:cNvPicPr><a:picLocks noChangeAspect="1" noChangeArrowheads="1"/></pic:cNvPicPr></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:srcRect/><a:stretch><a:fillRect/></a:stretch>'
            f'</pic:blipFill><pic:spPr bwMode="auto"><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/>'
            f'</a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            f"</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>"
        )


# ----------------------------------------------------------------------------------------------
# Tabelas e quadros
# ----------------------------------------------------------------------------------------------
def tabela_xml(tipo: str, larguras: list[int], alinh: list[str], linhas: list[list[str]], n_cab: int = 1) -> str:
    """Células: "^^" continua a de cima (mesclagem vertical); "<<" continua a da esquerda (horizontal).
    As n_cab primeiras linhas são cabeçalho (negrito, fundo cinza, repetidas em nova página)."""
    total = sum(larguras)
    if tipo == "quadro":  # quadro: bordas fechadas
        bord = (
            '<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        )
    else:  # tabela: laterais abertas (igual ao TCC 11)
        bord = (
            '<w:top w:val="single" w:sz="6"/><w:left w:val="none"/><w:bottom w:val="single" w:sz="6"/>'
            '<w:right w:val="none"/><w:insideH w:val="single" w:sz="2"/><w:insideV w:val="none"/>'
        )
    xs = [
        f'<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="{total}"/><w:tblBorders>{bord}</w:tblBorders>'
        f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>'
        + "".join(f'<w:gridCol w:w="{w}"/>' for w in larguras)
        + "</w:tblGrid>"
    ]
    mar = (
        '<w:tcMar><w:top w:type="dxa" w:w="30"/><w:left w:type="dxa" w:w="100"/>'
        '<w:bottom w:type="dxa" w:w="30"/><w:right w:type="dxa" w:w="100"/></w:tcMar>'
    )
    for li, linha in enumerate(linhas):
        if len(linha) != len(larguras):
            raise SystemExit(f"linha com {len(linha)} células (esperado {len(larguras)}): {linha}")
        cab = li < n_cab
        xs.append("<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if cab else "") + "</w:trPr>")
        celulas = []  # [ci, texto, largura, colunas] com as mesclas horizontais
        for ci, (cel, w) in enumerate(zip(linha, larguras, strict=True)):
            if cel == "<<":
                celulas[-1][2] += w
                celulas[-1][3] += 1
            else:
                celulas.append([ci, cel, w, 1])
        for ci, cel, w, span in celulas:
            continua = cel == "^^"
            inicia = not continua and li + 1 < len(linhas) and linhas[li + 1][ci] == "^^"
            vm = '<w:vMerge w:val="restart"/>' if inicia else "<w:vMerge/>" if continua else ""
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>' if cab else ""
            va = '<w:vAlign w:val="center"/>' if (inicia or cab) else ""
            al = "left" if cab and alinh[ci] == "left" else alinh[ci]
            ppr = PP["celula"].format(al=al)
            texto = "" if continua else cel
            corpo = runs_xml(inline(texto, b=cab), sz=24) if texto else ""
            gs = f'<w:gridSpan w:val="{span}"/>' if span > 1 else ""
            al = "center" if span > 1 else al
            ppr = PP["celula"].format(al=al)
            xs.append(
                f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{w}"/>{gs}{vm}{shd}{mar}{va}</w:tcPr>'
                f"<w:p><w:pPr>{ppr}</w:pPr>{corpo}</w:p></w:tc>"
            )
        xs.append("</w:tr>")
    xs.append("</w:tbl>")
    return "".join(xs)


# ----------------------------------------------------------------------------------------------
# Leitura do conteúdo
# ----------------------------------------------------------------------------------------------
def ler_blocos(caminho: Path) -> list[tuple[str, list[str]]]:
    blocos, atual = [], None
    for bruta in caminho.read_text(encoding="utf-8").splitlines():
        linha = bruta.rstrip()
        if linha.startswith("#") and not linha.startswith("#!"):
            continue
        if linha.startswith("@"):
            atual = (linha[1:].strip(), [])
            blocos.append(atual)
        elif linha.strip() == "":
            continue
        else:
            if atual is None:
                raise SystemExit(f"texto fora de bloco: {linha[:60]}")
            atual[1].append(linha)
    return blocos


def montar_corpo(blocos, midia: Midia) -> str:
    out = []
    for idx, (tipo, linhas) in enumerate(blocos):
        texto = " ".join(linhas)
        prox = blocos[idx + 1][0] if idx + 1 < len(blocos) else ""
        if tipo == "titulo":
            out.append(p(PP["titulo"], inline(texto, b=True, sc=True), sz=28))
        elif tipo == "autor":
            rot, nome = [x.strip() for x in texto.split("|")]
            out.append(
                p(
                    PP["autor"],
                    [(rot + " ", dict(b=True, i=False, sub=False, sup=False, hl=False, sc=True))]
                    + inline(nome, sc=True),
                )
            )
        elif tipo == "vazio":  # linha em branco de 11 pt (marca de parágrafo com o tamanho do resumo)
            out.append(p(PP["vazio"] + '<w:rPr><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>', ""))
        elif tipo == "resumo-titulo":
            out.append(p(PP["resumo_titulo"], inline(texto, b=True), sz=22))
        elif tipo == "abstract-titulo":
            out.append(ingles(p(PP["resumo_titulo"], inline(texto, b=True, i=True), sz=22)))
        elif tipo == "resumo":
            out.append(p(PP["resumo"], inline(texto), sz=22))
        elif tipo == "abstract":
            out.append(ingles(p(PP["resumo"], inline(texto, i=True), sz=22)))
        elif tipo == "palavras":
            rot, kw = [x.strip() for x in texto.split("|")]
            out.append(p(PP["palavras"], rotulo(rot + " ", kw), sz=22))
        elif tipo == "keywords":
            rot, kw = [x.strip() for x in texto.split("|")]
            out.append(ingles(p(PP["palavras"], rotulo(rot + " ", kw, i=True), sz=22)))
        elif tipo in ("secao", "secao-ref"):
            out.append(p(PP["secao"], inline(texto, b=True)))
        elif tipo == "secao-nova-pagina":
            out.append(p(PP["secao_np"], inline(texto, b=True)))
        elif tipo == "subsecao":
            out.append(p(PP["subsecao"], inline(texto, b=True)))
        elif tipo == "p":
            out.append(p(PP["p"], inline(texto)))
        elif tipo == "alinea":
            out.append(p(PP["alinea"], inline(texto)))
        elif tipo == "hipotese":
            out.append(p(PP["hipotese"], inline(texto)))
        elif tipo == "lista":
            out.append(p(PP["lista"], inline(texto)))
        elif tipo == "termo":  # glossário: "Termo | definição" -> **Termo:** definição
            nome, definicao = [x.strip() for x in texto.split(" | ", 1)]
            out.append(p(PP["glossario"], inline(nome + ": ", b=True) + inline(definicao), sz=22))
        elif tipo == "ref":
            out.append(p(PP["ref"], inline(texto), sz=20))
        elif tipo == "nota":
            out.append(p(PP["nota"], rotulo("Nota: ", texto)))
        elif tipo == "equacao":
            num, titulo, arq, fonte, alt = [x.strip() for x in texto.split(" | ")]
            if arq == "SE":  # imagem original do TCC 11, se ainda for usada
                origem, alvo = MODELO / "word" / "media" / SE_MEDIA, f"media/{SE_MEDIA}"
                px = Image.open(origem).size
            else:
                origem, alvo = BASE / "equations" / arq, f"media/{arq}"
                px = Image.open(origem).size
            rid = midia.registrar(origem, alvo)
            cx, cy = px[0] * EMU_POR_PX_600DPI, px[1] * EMU_POR_PX_600DPI
            out.append(p(PP["leg_eq"], rotulo(f"Equação {num}: ", titulo)))
            out.append(p(PP["img_eq"], midia.drawing(rid, cx, cy, f"Equação {num}", alt)))
            out.append(p(PP["fonte"], rotulo("Fonte: ", fonte)))
        elif tipo == "figura":
            num, titulo, arq, larg_cm, fonte, alt = [x.strip() for x in texto.split(" | ")]
            origem = BASE / "figures" / arq
            w, h = Image.open(origem).size
            cx = int(float(larg_cm) * 360000)
            cy = int(cx * h / w)
            rid = midia.registrar(origem, f"media/{arq}")
            out.append(p(PP["leg_tab"], rotulo(f"Figura {num}: ", titulo)))
            out.append(p(PP["img_fig"], midia.drawing(rid, cx, cy, f"Figura {num}", alt)))
            out.append(p(PP["fonte"], rotulo("Fonte: ", fonte)))
        elif tipo == "figura-vazia":
            # reserva a altura real da figura que ainda será gerada, para a contagem de páginas não enganar
            num, titulo, aviso, altura_cm, fonte = [x.strip() for x in texto.split(" | ")]
            folga = max(80, int((float(altura_cm) * 567 - 280) / 2))  # 1 cm = 567 twips; 1 linha ~ 280
            out.append(p(PP["leg_tab"], rotulo(f"Figura {num}: ", titulo)))
            out.append(
                p(
                    PP["img_fig"].replace('w:before="80" w:after="80"', f'w:before="{folga}" w:after="{folga}"'),
                    inline(aviso),
                )
            )
            out.append(p(PP["fonte"], rotulo("Fonte: ", fonte)))
        elif tipo == "tabela":
            cab = [x.strip() for x in linhas[0].split(" | ")]
            tp, num, titulo, specs, fonte = cab[:5]
            n_cab = int(cab[5].split("=")[1]) if len(cab) > 5 else 1  # 6º campo opcional: "cab=2"
            nome = "Quadro" if tp == "quadro" else "Tabela"
            larg, alinh = [], []
            for s in specs.split(","):
                s = s.strip()
                alinh.append("center" if s.endswith("c") else "left")
                larg.append(int(s.rstrip("c")))
            rows = [[c.strip() for c in item.split(" | ")] for item in linhas[1:]]
            out.append(p(PP["leg_tab"], rotulo(f"{nome} {num}: ", titulo)))
            out.append(tabela_xml(tp, larg, alinh, rows, n_cab))
            out.append(p(PP["fonte_antes_nota"] if prox == "nota" else PP["fonte"], rotulo("Fonte: ", fonte)))
        else:
            raise SystemExit(f"bloco desconhecido: @{tipo}")
    return "".join(out)


# ----------------------------------------------------------------------------------------------
# Pacote
# ----------------------------------------------------------------------------------------------
def montar():
    if not MODELO.exists():  # primeira execução: desempacota o .docx do TCC 11
        with zipfile.ZipFile(BASE / "template" / "tcc_11_full_article.docx") as z:
            z.extractall(MODELO)
    if PKG.exists():
        shutil.rmtree(PKG)
    shutil.copytree(MODELO, PKG)
    word = PKG / "word"

    midia = Midia()
    blocos = ler_blocos(BASE / "content.txt") + (ler_blocos(BASE / "glossary.txt") if COM_GLOSSARIO else [])
    corpo = montar_corpo(blocos, midia)

    # document.xml: mantém a raiz (namespaces) e a seção (margens, cabeçalho com número de página)
    doc = (word / "document.xml").read_text(encoding="utf-8")
    raiz = doc[: doc.index("<w:body>") + len("<w:body>")]
    sect = re.search(r"<w:sectPr\b.*?</w:sectPr>", doc, re.S).group(0)
    (word / "document.xml").write_text(raiz + corpo + sect + "</w:body></w:document>", encoding="utf-8")

    # mídia: remove todas as imagens do TCC 11 e copia só as que este documento usa
    for f in (word / "media").iterdir():
        f.unlink()
    for origem, alvo in midia.copias:
        shutil.copy(origem, word / alvo)

    # relações: estilos, numeração, notas, configurações, cabeçalho e fontes; sem comentários
    rels = etree.parse(str(word / "_rels" / "document.xml.rels"))
    rr = rels.getroot()
    ns_rel = "http://schemas.openxmlformats.org/package/2006/relationships"
    for r in list(rr):
        t = r.get("Type")
        if t.endswith("/image") or t.endswith("/comments"):
            rr.remove(r)
    for rid, alvo in midia.rels:
        e = etree.SubElement(rr, f"{{{ns_rel}}}Relationship")
        e.set("Id", rid)
        e.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image")
        e.set("Target", alvo)
    rels.write(str(word / "_rels" / "document.xml.rels"), xml_declaration=True, encoding="UTF-8", standalone=True)
    (word / "comments.xml").unlink()
    (word / "_rels" / "comments.xml.rels").unlink()
    ct = (PKG / "[Content_Types].xml").read_text(encoding="utf-8")
    ct = re.sub(r'<Override[^>]*PartName="/word/comments.xml"/>', "", ct)
    (PKG / "[Content_Types].xml").write_text(ct, encoding="utf-8")

    # idioma padrão: português do Brasil (o TCC 11 não declarava idioma nos estilos)
    est = (word / "styles.xml").read_text(encoding="utf-8")
    if "<w:lang " not in est.split("</w:docDefaults>")[0]:
        est = est.replace(
            '<w:szCs w:val="24"/></w:rPr></w:rPrDefault>',
            '<w:szCs w:val="24"/><w:lang w:val="pt-BR" w:eastAsia="pt-BR" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>',
            1,
        )
        assert "<w:lang " in est.split("</w:docDefaults>")[0], "não achei o rPrDefault esperado em styles.xml"
        (word / "styles.xml").write_text(est, encoding="utf-8")

    # propriedades
    agora = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    core = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        f'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        f'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f"<dc:title>{esc(TITULO_DOC)}</dc:title><dc:creator>{AUTOR}</dc:creator>"
        f"<cp:lastModifiedBy>{AUTOR}</cp:lastModifiedBy><cp:revision>{VERSAO}</cp:revision>"
        f"<dc:language>pt-BR</dc:language>"
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{agora}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{agora}</dcterms:modified></cp:coreProperties>'
    )
    (PKG / "docProps" / "core.xml").write_text(core, encoding="utf-8")

    # conferência de boa formação de todas as partes XML
    for f in PKG.rglob("*"):
        if f.suffix in (".xml", ".rels"):
            etree.parse(str(f))

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    if SAIDA.exists():
        SAIDA.unlink()
    with zipfile.ZipFile(SAIDA, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(PKG / "[Content_Types].xml", "[Content_Types].xml")
        for f in sorted(PKG.rglob("*")):
            if f.is_file() and f.name != "[Content_Types].xml":
                z.write(f, f.relative_to(PKG).as_posix())
    print(f"ok: {SAIDA} ({SAIDA.stat().st_size // 1024} KB, {len(midia.rels)} imagens)")
    shutil.copy(SAIDA, COPIA)  # a cópia que vale fica na pasta tcc, fora de build (que o Git ignora)
    print(f"cópia: {COPIA}")


if __name__ == "__main__":
    montar()
