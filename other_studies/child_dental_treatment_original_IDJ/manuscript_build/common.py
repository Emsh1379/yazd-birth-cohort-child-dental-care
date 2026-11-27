import re, docx
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
FONT = 'Times New Roman'
def new_doc(line_numbers=True, spacing=2.0):
    d = Document(); st = d.styles['Normal']; st.font.name = FONT; st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
    pf = st.paragraph_format; pf.line_spacing = spacing; pf.space_after = Pt(0); pf.space_before = Pt(0)
    for s in ('Heading 1', 'Heading 2', 'Heading 3'):
        h = d.styles[s]; h.font.name = FONT; h.font.color.rgb = RGBColor(0, 0, 0); h.font.bold = True
        h.font.size = Pt(13 if s == 'Heading 1' else 12); h.font.italic = (s == 'Heading 3')
        rpr = h.element.get_or_add_rPr(); rf = rpr.find(qn('w:rFonts'))
        if rf is None: rf = OxmlElement('w:rFonts'); rpr.append(rf)
        for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'): rf.set(qn(a), FONT)
        for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
            if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
        h.paragraph_format.space_before = Pt(12); h.paragraph_format.space_after = Pt(6); h.paragraph_format.line_spacing = spacing
        h.paragraph_format.keep_with_next = True
    sec = d.sections[0]; sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    for m in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'): setattr(sec, m, Cm(2.5))
    if line_numbers:
        ln = OxmlElement('w:lnNumType'); ln.set(qn('w:countBy'), '1'); ln.set(qn('w:restart'), 'continuous'); ln.set(qn('w:distance'), '283')
        sec._sectPr.insert(0, ln) if False else sec._sectPr.append(ln)
        # schema order: lnNumType must precede pgNumType/cols; move before pgMar? place after pgMar
        pgMar = sec._sectPr.find(qn('w:pgMar')); pgMar.addnext(ln)
    add_page_number(sec)
    return d
def add_page_number(sec):
    p = sec.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(); f1 = OxmlElement('w:fldChar'); f1.set(qn('w:fldCharType'), 'begin'); r._r.append(f1)
    r2 = p.add_run(); it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = 'PAGE'; r2._r.append(it)
    r3 = p.add_run(); f2 = OxmlElement('w:fldChar'); f2.set(qn('w:fldCharType'), 'end'); r3._r.append(f2)
    for rr in (r, r2, r3): rr.font.name = FONT; rr.font.size = Pt(10)
def runs(p, text, size=None, bold=False, italic=False):
    """text may contain **bold**, _i_italic_i_, ^sup^ markup"""
    for part in re.split(r'(\*\*.+?\*\*|\^[^^]+\^|_i_.+?_i_)', text):
        if not part: continue
        b, i, sup = bold, italic, False
        if part.startswith('**'): part = part[2:-2]; b = True
        elif part.startswith('^'): part = part[1:-1]; sup = True
        elif part.startswith('_i_'): part = part[3:-3]; i = True
        r = p.add_run(part); r.bold = b; r.italic = i; r.font.superscript = sup
        if size: r.font.size = Pt(size)
    return p
def para(d, text, align='justify', bold=False, size=None, spacing=None, after=0, indent=False, keep=False):
    p = d.add_paragraph(); runs(p, text, size, bold)
    p.alignment = {'justify': WD_ALIGN_PARAGRAPH.JUSTIFY, 'left': WD_ALIGN_PARAGRAPH.LEFT, 'center': WD_ALIGN_PARAGRAPH.CENTER}[align]
    if spacing: p.paragraph_format.line_spacing = spacing
    p.paragraph_format.space_after = Pt(after)
    if keep: p.paragraph_format.keep_with_next = True
    return p
def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement('w:shd'); s.set(qn('w:val'), 'clear'); s.set(qn('w:color'), 'auto'); s.set(qn('w:fill'), hexcolor); tcPr.append(s)
def borders(table, top=True):
    """three-line table: top and bottom rule, rule under header"""
    tbl = table._tbl; tblPr = tbl.tblPr
    b = OxmlElement('w:tblBorders')
    for e in ('top', 'bottom'):
        x = OxmlElement(f'w:{e}'); x.set(qn('w:val'), 'single'); x.set(qn('w:sz'), '8'); x.set(qn('w:color'), '000000'); b.append(x)
    for e in ('left', 'right', 'insideH', 'insideV'):
        x = OxmlElement(f'w:{e}'); x.set(qn('w:val'), 'nil'); b.append(x)
    tblPr.append(b)
def cell_border_bottom(cell):
    tcPr = cell._tc.get_or_add_tcPr(); bd = OxmlElement('w:tcBorders'); x = OxmlElement('w:bottom')
    x.set(qn('w:val'), 'single'); x.set(qn('w:sz'), '6'); x.set(qn('w:color'), '000000'); bd.append(x); tcPr.append(bd)
def table(d, header, rows, widths, size=9, bold_rows=(), italic_rows=(), header_rows=1, align_first='left', rule_rows=()):
    """header: list of lists (multi header rows allowed) ; rows: list of lists of str"""
    if header and not isinstance(header[0], list): header = [header]
    t = d.add_table(rows=len(header) + len(rows), cols=len(widths)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False; borders(t)
    allrows = header + rows
    for i, row in enumerate(allrows):
        for j, w in enumerate(widths):
            c = t.cell(i, j); c.width = Cm(w)
            txt = row[j] if j < len(row) else ''
            p = c.paragraphs[0]; p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            runs(p, txt, size, bold=(i < len(header)) or (i - len(header) in bold_rows), italic=(i - len(header) in italic_rows))
            if i == len(header) - 1 or (i - len(header)) in rule_rows: cell_border_bottom(c)
        if i < len(header):
            trPr = t.rows[i]._tr.get_or_add_trPr(); th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th)
    # set grid widths (LibreOffice/Word read tblGrid)
    grid = t._tbl.tblGrid
    for j, gc in enumerate(grid.findall(qn('w:gridCol'))): gc.set(qn('w:w'), str(int(widths[j] / 2.54 * 1440)))
    tw = OxmlElement('w:tblW'); tw.set(qn('w:w'), str(int(sum(widths) / 2.54 * 1440))); tw.set(qn('w:type'), 'dxa')
    old_tw = t._tbl.tblPr.find(qn('w:tblW'))
    if old_tw is not None: t._tbl.tblPr.remove(old_tw)
    t._tbl.tblPr.append(tw)
    lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); t._tbl.tblPr.append(lay)
    for j, w in enumerate(widths):
        for c in t.columns[j].cells: c.width = Cm(w)
    return t
def merge_row(t, i, text, size=9, bold=True, italic=False):
    r = t.rows[i]; a = r.cells[0].merge(r.cells[-1])
    for p in a.paragraphs[1:]: p._p.getparent().remove(p._p)
    p = a.paragraphs[0]
    for rr in p.runs: rr._r.getparent().remove(rr._r)
    runs(p, text, size, bold, italic); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
def page_break(d):
    d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
def landscape_section(d):
    from docx.enum.section import WD_SECTION
    s = d.add_section(WD_SECTION.NEW_PAGE); s.orientation = WD_ORIENT.LANDSCAPE; s.page_width, s.page_height = Cm(29.7), Cm(21.0); return s
def portrait_section(d):
    from docx.enum.section import WD_SECTION
    s = d.add_section(WD_SECTION.NEW_PAGE); s.orientation = WD_ORIENT.PORTRAIT; s.page_width, s.page_height = Cm(21.0), Cm(29.7); return s
f = lambda r, d=2: f'{r[0]:.{d}f} ({r[1]:.{d}f}–{r[2]:.{d}f})'
