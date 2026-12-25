# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Piezas del manual en Word (python-docx): estilos, recuadros, tablas, pasos, figuras e índice.

El índice es un campo TOC de Word ya relleno: se puede pulsar en el PDF y actualizar en Word.
Los números de página salen de una primera pasada (véase generar_manual.py).
"""
import json
import os
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

VERDE, VERDE_HEX, SUAVE = RGBColor(0x3F, 0x7D, 0x1E), "558B2F", "F1F8E9"
GRIS, NEGRO = RGBColor(0x55, 0x55, 0x55), RGBColor(0x22, 0x22, 0x22)
FONT, ANCHO = "Arial", 16.6
RECUADROS = {
    "nota": ("Nota", "EAF4FB", "2C7FB8"), "consejo": ("Consejo", SUAVE, VERDE_HEX),
    "atencion": ("Atención", "FFF4E5", "C77700"), "objetivo": ("Objetivo", SUAVE, VERDE_HEX),
    "observa": ("Qué observar", "F3F0FA", "6A51A3"), "reto": ("Reto", "FDEFF4", "B0336B"),
    "solucion": ("Solución del reto", "F5F5F5", "666666")}
TOKEN = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|«(?:[^«»]|«[^»]*»)+»)")


def compone(capturas, name, ancho, recorte=None, marcas=(), margen=16):
    """La captura ``name``, recortada y con sus marcas. ``ancho``, en cm, fija el cuerpo de los números."""
    im = Image.open(os.path.join(capturas, name + ".png")).convert("RGB")
    sitio = os.path.join(capturas, name + ".json")
    sitio = json.load(open(sitio, encoding="utf-8")) if os.path.exists(sitio) else {}
    donde = lambda k: sitio[k] if isinstance(k, str) else k
    x0 = y0 = 0
    if recorte:
        r = [donde(k) for k in recorte]
        x0, y0 = max(min(q[0] for q in r) - margen, 0), max(min(q[1] for q in r) - margen, 0)
        im = im.crop((x0, y0, min(max(q[0] + q[2] for q in r) + margen, im.width),
                      min(max(q[1] + q[3] for q in r) + margen, im.height)))
    draw, k = ImageDraw.Draw(im), im.width / ancho       # píxeles por centímetro
    radio, letra = .27 * k, ImageFont.truetype("Arial Bold.ttf", int(.36 * k))
    for n, m in enumerate(marcas, 1):
        x, y, w, h = donde(m)
        x, y = x - x0, y - y0
        draw.rounded_rectangle((x - 4, y - 4, x + w + 4, y + h + 4), .12 * k,
                               outline="#C2185B", width=max(int(.05 * k), 2))
    puestos = []
    for n, m in enumerate(marcas, 1):
        x, y, w, h = donde(m)
        cx = min(max(x - x0 + w - radio * .4, radio + 2), im.width - radio - 2)
        cy = min(max(y - y0 + radio * .2, radio + 2), im.height - radio - 2)
        while any(abs(cx - a) < 2 * radio and abs(cy - b) < 2 * radio for a, b in puestos):
            cx -= radio / 4                 # que ningún número tape a otro
        puestos.append((cx, cy))
        draw.ellipse((cx - radio, cy - radio, cx + radio, cy + radio), fill="#C2185B",
                     outline="white", width=max(int(.04 * k), 2))
        draw.text((cx, cy), str(n), font=letra, fill="white", anchor="mm")
    return im


class Manual:
    def __init__(self, capturas, trabajo, paginas):
        self.doc, self.capturas, self.trabajo = Document(), capturas, trabajo
        self.paginas, self.indice, self.figuras, self.alts = paginas, [], 0, []
        s = self.doc.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.2)
        zoom = self.doc.settings.element.find(qn("w:zoom"))
        if zoom is not None:                    # obligatorio, y la plantilla no lo trae
            zoom.set(qn("w:percent"), "100")
        s.top_margin, s.bottom_margin = Cm(2.2), Cm(2.0)
        st = self.doc.styles
        self._letra(st["Normal"], 10.5)
        lang = OxmlElement("w:lang")
        for a in ("w:val", "w:eastAsia"):
            lang.set(qn(a), "es-ES")
        st["Normal"].element.get_or_add_rPr().append(lang)
        st["Normal"].paragraph_format.space_after = Pt(5)
        st["Normal"].paragraph_format.line_spacing = 1.15
        for name, size, before, after in (("Heading 1", 20, 0, 10), ("Heading 2", 14, 14, 6),
                                          ("Heading 3", 11.5, 10, 4), ("Title", 30, 0, 6)):
            self._letra(st[name], size, True, NEGRO if name == "Heading 3" else VERDE)
            f = st[name].paragraph_format
            f.space_before, f.space_after, f.keep_with_next = Pt(before), Pt(after), True
        ppr = st["Title"].element.get_or_add_pPr()
        for b in ppr.findall(qn("w:pBdr")):
            ppr.remove(b)
        self._letra(st["List Bullet"], 10.5)
        st["List Bullet"].paragraph_format.space_after = Pt(3)

    # - texto -
    @staticmethod
    def _letra(style, size, bold=False, color=None):
        style.font.name, style.font.size, style.font.bold = FONT, Pt(size), bold
        if color is not None:
            style.font.color.rgb = color
        rpr = style.element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        for a in list(fonts.attrib):
            if "Theme" in a or "theme" in a:
                del fonts.attrib[a]
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            fonts.set(qn(a), FONT)

    @staticmethod
    def rico(p, text, size=None, color=None):
        """Texto con **negrita**, *cursiva*, `código` y «etiquetas de la interfaz»."""
        for part in TOKEN.split(text):
            if not part:
                continue
            mark, own = part[0], False
            if part.startswith("**"):
                r = p.add_run(part[2:-2])
                r.bold = True
            elif mark == "`":
                r, own = p.add_run(part[1:-1]), True
                r.font.name = "Courier New"
                r.font.color.rgb = RGBColor(0x8B, 0x1A, 0x1A)
            elif mark == "«":
                r, own = p.add_run(part), True
                r.bold = True
                r.font.color.rgb = VERDE
            elif mark == "*" and len(part) > 2:
                r = p.add_run(part[1:-1])
                r.italic = True
            else:
                r = p.add_run(part)
            if size:
                r.font.size = Pt(size - (1 if mark == "`" else 0))
            elif mark == "`":
                r.font.size = Pt(9.5)
            if color is not None and not own:
                r.font.color.rgb = color
        return p

    def p(self, text, centro=False, size=None, color=None, after=None, junto=False):
        p = self.rico(self.doc.add_paragraph(), text, size, color)
        if centro:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if after is not None:
            p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.keep_with_next = junto
        return p

    def lista(self, *items):
        for it in items:
            self.rico(self.doc.add_paragraph(style="List Bullet"), it)

    def titulo(self, nivel, text, indice=True, salto=None):
        p = self.doc.add_paragraph(style="Heading %d" % nivel)
        p.paragraph_format.page_break_before = nivel == 1 if salto is None else salto
        if nivel == 1:
            self._borde(p, "bottom", VERDE_HEX, 12)
        if indice and nivel < 3:
            name = "_Toc%06d" % (len(self.indice) + 1)
            for tag in ("w:bookmarkStart", "w:bookmarkEnd"):
                m = OxmlElement(tag)
                m.set(qn("w:id"), str(1000 + len(self.indice)))
                if tag.endswith("Start"):
                    m.set(qn("w:name"), name)
                    p._p.append(m)
                    p.add_run(text)
                else:
                    p._p.append(m)
            self.indice.append((nivel, text, name))
        else:
            p.add_run(text)
        return p

    h1 = lambda self, t, **k: self.titulo(1, t, **k)
    h2 = lambda self, t, **k: self.titulo(2, t, **k)
    h3 = lambda self, t, **k: self.titulo(3, t, **k)

    @staticmethod
    def _borde(p, side, color, size):
        bdr, el = OxmlElement("w:pBdr"), OxmlElement("w:" + side)
        for k, v in (("val", "single"), ("sz", size), ("space", 4), ("color", color)):
            el.set(qn("w:" + k), str(v))
        bdr.append(el)
        p._p.get_or_add_pPr().insert_element_before(
            bdr, "w:shd", "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr")

    # - tablas -
    @staticmethod
    def _celda(cell, fill=None, borde="FFFFFF", izquierda=None):
        pr = cell._tc.get_or_add_tcPr()
        b = OxmlElement("w:tcBorders")
        for side in ("top", "left", "bottom", "right"):
            el, gordo = OxmlElement("w:" + side), side == "left" and izquierda
            for k, v in (("val", "single"), ("sz", 36 if gordo else 4), ("space", 0),
                         ("color", izquierda if gordo else borde)):
                el.set(qn("w:" + k), str(v))
            b.append(el)
        pr.append(b)
        if fill:
            s = OxmlElement("w:shd")
            for k, v in (("val", "clear"), ("color", "auto"), ("fill", fill)):
                s.set(qn("w:" + k), v)
            pr.append(s)

    def _tabla(self, filas, anchos, margen=(50, 90)):
        t = self.doc.add_table(rows=filas, cols=len(anchos))
        t.alignment, t.autofit = WD_TABLE_ALIGNMENT.CENTER, False
        m = OxmlElement("w:tblCellMar")
        for side, v in zip(("top", "left", "bottom", "right"), margen * 2):
            el = OxmlElement("w:" + side)
            el.set(qn("w:w"), str(v))
            el.set(qn("w:type"), "dxa")
            m.append(el)
        pr = t._tbl.tblPr
        look = pr.find(qn("w:tblLook"))
        look.addprevious(m) if look is not None else pr.append(m)
        for g, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), anchos):
            g.set(qn("w:w"), str(int(w * 567)))
        return t

    @staticmethod
    def _cierra(t, anchos, entera=True):
        for row in t.rows:
            for c, w in zip(row.cells, anchos):
                c.width = Cm(w)
            if entera:
                row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))

    def _aire(self, pt=4):
        f = self.doc.add_paragraph().paragraph_format
        f.space_after, f.line_spacing = Pt(0), Pt(pt * 2)

    def tabla(self, cabecera, filas, anchos, size=9.5):
        t = self._tabla(1, anchos)
        for c, h in zip(t.rows[0].cells, cabecera):
            self._celda(c, VERDE_HEX, "BFBFBF")
            r = c.paragraphs[0].add_run(h)
            r.bold, r.font.size, r.font.color.rgb = True, Pt(size), RGBColor(255, 255, 255)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)
            c.paragraphs[0].paragraph_format.keep_with_next = True
        t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for k, fila in enumerate(filas):
            for c, v in zip(t.add_row().cells, fila):
                self._celda(c, "F6FAF2" if k % 2 else None, "BFBFBF")
                c.paragraphs[0].paragraph_format.space_after = Pt(0)
                self.rico(c.paragraphs[0], v, size)
        self._cierra(t, anchos)
        self._aire()

    def recuadro(self, tipo, *textos, titulo=None):
        label, fill, line = RECUADROS[tipo]
        t = self._tabla(1, [ANCHO], (100, 200))
        c = t.rows[0].cells[0]
        self._celda(c, fill, fill, line)
        p = c.paragraphs[0]
        r = p.add_run(titulo or label)
        r.bold, r.font.color.rgb = True, RGBColor.from_string(line)
        p.paragraph_format.space_after = Pt(3)
        for tx in textos:
            for it in (tx if isinstance(tx, (list, tuple)) else [tx]):
                q = c.add_paragraph(style="List Bullet" if it is not tx else None)
                self.rico(q, it).paragraph_format.space_after = Pt(3)
        self._cierra(t, [ANCHO])
        self._aire()

    def pasos(self, *items, desde=1):
        anchos = [.8, ANCHO - .8]
        t = self._tabla(0, anchos, (40, 80))
        for i, it in enumerate(items, desde):
            it, sub = it if isinstance(it, tuple) else (it, ())
            a, b = t.add_row().cells
            self._celda(a, VERDE_HEX)
            self._celda(b)
            q = a.paragraphs[0]
            q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = q.add_run(str(i))
            r.bold, r.font.size, r.font.color.rgb = True, Pt(11), RGBColor(255, 255, 255)
            self.rico(b.paragraphs[0], it).paragraph_format.space_after = Pt(1)
            for s in sub:
                self.rico(b.add_paragraph(style="List Bullet"), s
                          ).paragraph_format.space_after = Pt(1)
        self._cierra(t, anchos)
        self._aire()

    def ficha(self, n, titulo, nivel, minutos, datos):
        self.h2("Ejercicio %d. %s" % (n, titulo), salto=n > 1)
        anchos = [4.0, 3.8, 8.8]
        t = self._tabla(1, anchos, (50, 100))
        for c, (k, v) in zip(t.rows[0].cells, (("Nivel", nivel), ("Duración", minutos),
                                               ("Datos", datos))):
            self._celda(c, SUAVE)
            q = self.rico(c.paragraphs[0], "**%s:** %s" % (k, v), 9.5)
            q.paragraph_format.space_after = Pt(0)
        self._cierra(t, anchos)
        self._aire()

    def con_icono(self, filas):
        """[(icono, nombre, descripción)] con el icono a la izquierda."""
        anchos = [2.2, ANCHO - 2.2]
        t = self._tabla(0, anchos, (60, 100))
        for icono, nombre, desc in filas:
            a, b = t.add_row().cells
            self._celda(a)
            self._celda(b)
            a.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            self.dibujo(a.paragraphs[0], icono, 1.4, "Icono de " + nombre)
            r = b.paragraphs[0].add_run(nombre)
            r.bold, r.font.size, r.font.color.rgb = True, Pt(12), VERDE
            b.paragraphs[0].paragraph_format.space_after = Pt(1)
            self.rico(b.add_paragraph(), desc).paragraph_format.space_after = Pt(0)
        self._cierra(t, anchos)
        self._aire()

    # - figuras -
    @staticmethod
    def dibujo(p, path, ancho, alt):
        pic = p.add_run().add_picture(path, width=Cm(ancho))
        pic._inline.docPr.set("descr", alt)

    def _png(self, name):
        return os.path.join(self.capturas, name + ".png")

    def figura(self, name, pie, ancho=ANCHO - .6, recorte=None, marcas=(), margen=16, borde=True):
        """Captura ``name``. ``recorte`` y ``marcas`` nombran controles de su JSON (o llevan un
        rectángulo): ``recorte`` se queda con lo que los abarca y ``marcas`` les pone número."""
        im = compone(self.capturas, name, ancho, recorte, marcas, margen)
        if borde:
            ImageDraw.Draw(im).rectangle((0, 0, im.width - 1, im.height - 1), outline="#BDBDBD", width=2)
        self.figuras += 1
        path = os.path.join(self.trabajo, "fig%02d.png" % self.figuras)
        tope = int(ancho / 2.54 * 260)          # 260 ppp bastan para imprimir
        if im.width > tope:
            im = im.resize((tope, round(im.height * tope / im.width)), Image.LANCZOS)
        # MEDIANCUT deja en gris las líneas finas de color; MAXCOVERAGE solo, sin kmeans, tiñe los grises
        im = im.quantize(256, Image.Quantize.MAXCOVERAGE, 3, dither=Image.Dither.NONE)
        im.save(path, optimize=True)
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next, p.paragraph_format.space_after = True, Pt(2)
        limpio = re.sub(r"[*`«»]", "", pie)
        self.dibujo(p, path, ancho, limpio)
        q = self.rico(self.doc.add_paragraph(), "**Figura %d.** %s" % (self.figuras, pie), 9, GRIS)
        q.alignment, q.paragraph_format.space_after = WD_ALIGN_PARAGRAPH.CENTER, Pt(10)

    def leyenda(self, *filas):
        """Tabla que explica los números de la figura anterior."""
        self.tabla(["N.º", "Elemento", "Para qué sirve"],
                   [["**%d**" % i, *f] for i, f in enumerate(filas, 1)], [1.1, 4.7, 10.8], 9)

    def codigo(self, text):
        t = self._tabla(1, [ANCHO], (100, 160))
        c = t.rows[0].cells[0]
        self._celda(c, "F5F5F5", "DDDDDD")
        for i, line in enumerate(text.strip("\n").split("\n")):
            q = c.paragraphs[0] if i == 0 else c.add_paragraph()
            q.paragraph_format.space_after, q.paragraph_format.line_spacing = Pt(0), 1.0
            r = q.add_run(line)
            r.font.name, r.font.size = "Courier New", Pt(8.5)
        self._cierra(t, [ANCHO], False)
        self._aire()

    # - índice, cabecera y pie -
    @staticmethod
    def _campo(p, tipo, instr=None):
        r = OxmlElement("w:r")
        if instr:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = instr
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tipo)
        r.append(el)
        p.append(r)

    def pon_indice(self, antes):
        for i, (nivel, text, name) in enumerate(self.indice):
            p = self.doc.add_paragraph()
            f = p.paragraph_format
            f.tab_stops.add_tab_stop(Cm(ANCHO), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            f.left_indent = Cm(0 if nivel == 1 else .8)
            f.space_before, f.space_after = Pt(5 if nivel == 1 else 0), Pt(3 if nivel == 1 else 1)
            f.line_spacing = 1.0
            if i == 0:
                self._campo(p._p, "begin")
                self._campo(p._p, None, ' TOC \\o "1-2" \\h \\z \\u ')
                self._campo(p._p, "separate")
            r = p.add_run("%s\t%s" % (text, self.paginas.get(text, "–")))
            r.bold, r.font.size = nivel == 1, Pt(10.5 if nivel == 1 else 9.5)
            if nivel == 1:
                r.font.color.rgb = VERDE
            link = OxmlElement("w:hyperlink")
            link.set(qn("w:anchor"), name)
            link.set(qn("w:history"), "1")
            r._r.addprevious(link)
            link.append(r._r)
            if i == len(self.indice) - 1:
                self._campo(p._p, "end")
            antes.addprevious(p._p)
        antes.getparent().remove(antes)

    def cabecera_y_pie(self, text):
        s = self.doc.sections[0]
        s.different_first_page_header_footer = True
        p = s.header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        self.rico(p, text, 8.5, GRIS)
        self._borde(p, "bottom", "BFBFBF", 4)
        p = s.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._campo(p._p, "begin")
        self._campo(p._p, None, "PAGE")
        self._campo(p._p, "separate")
        r = p.add_run("1")
        r.font.size, r.font.color.rgb = Pt(9), GRIS
        self._campo(p._p, "end")
