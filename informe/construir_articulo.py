"""Arma `informe/articulo.docx` desde `informe/articulo.md` y las figuras de `informe/figuras/`.

Uso, desde `proyecto_poal/` (python-docx no es dependencia del proyecto, se agrega solo para
esta corrida):

    uv run python informe/generar_figuras.py          # si cambiaron las tablas
    uv run --with python-docx python informe/construir_articulo.py

Formato: portada simple (título, ramo, equipo, profesor, fecha), Calibri 11 justificado, títulos
numerados (la numeración viene del .md), tablas con borde negro y número de página al pie.

Markdown que entiende (el mismo que usa el artículo): `#` título, `##` y `###` secciones,
párrafos, listas con `- `, tablas con `|`, imágenes `![Figura N. leyenda](ruta)`, comentarios
HTML (se omiten) y, dentro del texto, **negrita**, *cursiva* y `código`.
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

CARPETA = Path(__file__).resolve().parent
ENTRADA = CARPETA / "articulo.md"
SALIDA = CARPETA / "articulo.docx"

FUENTE = "Calibri"
PORTADA = {
    "subtitulo": "Informe final del proyecto de curso",
    "ramo": "Minería de Datos (CC234)",
    "universidad": "Universidad de Tarapacá",
    "equipo": "Equipo 2: Andrea Navia, Ignacio Garrido y Juan Meneses",
    "profesor": "Profesor: Roberto Espinosa",
    "fecha": "Arica, 10 de diciembre de 2026",
}
ANCHO_FIGURA = Cm(16)
ANCHO_UTIL = Cm(16.5)
TOKENS = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)")


# --------------------------------------------------------------------------- formato base


def _fuente_run(run, tam=None, negrita=None, cursiva=None, mono=False):
    nombre = "Consolas" if mono else FUENTE
    run.font.name = nombre
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), nombre)
    if tam:
        run.font.size = Pt(tam)
    if negrita is not None:
        run.bold = negrita
    if cursiva is not None:
        run.italic = cursiva


def _estilos(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FUENTE
    normal.font.size = Pt(11)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FUENTE)
    pf = normal.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.space_after = Pt(6)
    pf.line_spacing = 1.15
    for nombre, tam, antes in (("Heading 1", 14, 14), ("Heading 2", 12, 10), ("Title", 20, 0)):
        st = doc.styles[nombre]
        st.font.name = FUENTE
        st.font.size = Pt(tam)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        rpr = st.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(attr), FUENTE)
        for tema in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
            if rfonts.get(qn(tema)) is not None:
                del rfonts.attrib[qn(tema)]
        st.paragraph_format.space_before = Pt(antes)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        st.paragraph_format.keep_with_next = True


def _pagina(doc: Document) -> None:
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)  # carta
    sec.left_margin = sec.right_margin = Cm(2.5)
    sec.top_margin = sec.bottom_margin = Cm(2.5)
    sec.different_first_page_header_footer = True  # la portada no lleva número
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    _fuente_run(run, tam=10)
    for tipo, texto in (("begin", None), (None, "PAGE"), ("end", None)):
        if tipo:
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), tipo)
            run._r.append(fld)
        else:
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = texto
            run._r.append(instr)


def _bordes_negros(tabla) -> None:
    tbl_pr = tabla._tbl.tblPr
    bordes = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{lado}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), "000000")
        bordes.append(b)
    tbl_pr.append(bordes)


# --------------------------------------------------------------------------- contenido


def _texto(parrafo, texto: str, tam=None, cursiva_base=False) -> None:
    """Agrega `texto` al párrafo interpretando **negrita**, *cursiva* y `código`."""
    for parte in TOKENS.split(texto):
        if not parte:
            continue
        if parte.startswith("**") and parte.endswith("**"):
            _fuente_run(parrafo.add_run(parte[2:-2]), tam, negrita=True, cursiva=cursiva_base)
        elif parte.startswith("`") and parte.endswith("`"):
            _fuente_run(parrafo.add_run(parte[1:-1]), (tam or 11) - 1, mono=True)
        elif parte.startswith("*") and parte.endswith("*") and len(parte) > 2:
            _fuente_run(parrafo.add_run(parte[1:-1]), tam, cursiva=True)
        else:
            _fuente_run(parrafo.add_run(parte), tam, cursiva=cursiva_base)


def _portada(doc: Document, titulo: str) -> None:
    for _ in range(6):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _fuente_run(p.add_run(titulo), 20, negrita=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    _fuente_run(p.add_run(PORTADA["subtitulo"]), 13, cursiva=True)
    for _ in range(6):
        doc.add_paragraph()
    for clave in ("ramo", "universidad", "equipo", "profesor", "fecha"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(4)
        _fuente_run(p.add_run(PORTADA[clave]), 12, negrita=clave == "ramo")
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    _fuente_run(p.add_run(titulo), 15, negrita=True)


def _celdas(linea: str) -> list[str]:
    return [c.strip() for c in linea.strip().strip("|").split("|")]


def _tabla(doc: Document, filas: list[list[str]]) -> None:
    n_col = len(filas[0])
    tabla = doc.add_table(rows=len(filas), cols=n_col)
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    _bordes_negros(tabla)
    tam = 9 if n_col <= 5 else 8.5
    # anchos proporcionales al texto más largo de cada columna, ocupando todo el ancho útil
    largo = [max(len(f[j]) if j < len(f) else 0 for f in filas) for j in range(n_col)]
    peso = [max(12, min(l, 60)) ** 0.75 for l in largo]
    anchos = [ANCHO_UTIL * w / sum(peso) for w in peso]
    tabla.autofit = False
    for j, col in enumerate(tabla.columns):
        col.width = int(anchos[j])  # gridCol: LibreOffice usa este ancho
    for i, fila in enumerate(filas):
        for j in range(n_col):
            celda = tabla.cell(i, j)
            celda.width = int(anchos[j])
            p = celda.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            texto = fila[j] if j < len(fila) else ""
            if i == 0:
                _fuente_run(p.add_run(texto.replace("**", "")), tam, negrita=True)
                sombra = OxmlElement("w:shd")
                sombra.set(qn("w:val"), "clear")
                sombra.set(qn("w:fill"), "E7E6E6")
                celda._tc.get_or_add_tcPr().append(sombra)
            else:
                _texto(p, texto, tam)
    # repetir el encabezado si la tabla cruza de página
    trpr = tabla.rows[0]._tr.get_or_add_trPr()
    enc = OxmlElement("w:tblHeader")
    enc.set(qn("w:val"), "true")
    trpr.append(enc)


def _figura(doc: Document, leyenda: str, ruta: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(CARPETA / ruta), width=ANCHO_FIGURA)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(10)
    m = re.match(r"(Figura \d+\.)\s*(.*)", leyenda)
    if m:
        _fuente_run(p.add_run(m.group(1) + " "), 9.5, negrita=True)
        _texto(p, m.group(2), 9.5)
    else:
        _texto(p, leyenda, 9.5)


def construir(entrada: Path = ENTRADA, salida: Path = SALIDA) -> Path:
    md = entrada.read_text(encoding="utf-8")
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)  # comentarios de trazabilidad
    lineas = md.splitlines()

    doc = Document()
    _estilos(doc)
    _pagina(doc)

    i, parrafo, en_referencias = 0, [], False

    def vaciar():
        if parrafo:
            texto = " ".join(x.strip() for x in parrafo)
            p = doc.add_paragraph()
            if texto.startswith("Fuente"):  # pie de tabla
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(10)
                _texto(p, texto, 9, cursiva_base=False)
            elif re.match(r"\*\*Tabla \d+\.\*\*", texto):  # leyenda sobre la tabla
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(4)
                _texto(p, texto, 9.5)
            elif en_referencias:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.left_indent = Cm(0.75)
                p.paragraph_format.first_line_indent = Cm(-0.75)
                _texto(p, texto, 10)
            else:
                _texto(p, texto)
            parrafo.clear()

    while i < len(lineas):
        linea = lineas[i]
        s = linea.strip()
        if s.startswith("# ") and not s.startswith("## "):
            vaciar()
            _portada(doc, s[2:].strip())
        elif s.startswith("### "):
            vaciar()
            doc.add_heading(s[4:].strip(), level=2)
        elif s.startswith("## "):
            vaciar()
            en_referencias = s[3:].strip().lower() == "referencias"
            doc.add_heading(s[3:].strip(), level=1)
        elif s.startswith("|"):
            vaciar()
            bloque = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                bloque.append(lineas[i])
                i += 1
            filas = [_celdas(b) for b in bloque if not re.match(r"^\|[\s:|-]+\|?$", b.strip())]
            _tabla(doc, filas)
            continue
        elif s.startswith("!["):
            vaciar()
            m = re.match(r"!\[(.*)\]\((.*)\)", s)
            _figura(doc, m.group(1), m.group(2))
        elif s.startswith("- "):
            vaciar()
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(3)
            _texto(p, s[2:])
        elif not s:
            vaciar()
        else:
            parrafo.append(s)
        i += 1
    vaciar()
    doc.save(salida)
    return salida


if __name__ == "__main__":
    print("escrito", construir())
