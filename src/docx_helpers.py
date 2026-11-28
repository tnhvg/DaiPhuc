"""Hàm tiện ích dựng báo cáo Word theo định dạng khoá luận (A4, Times New Roman 13, giãn dòng 1,3)."""
import re

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"


def vn(x, nd=0):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    s = f"{x:,.{nd}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def pct(x, nd=1):
    return "–" if x is None or pd.isna(x) else vn(x * 100, nd) + "%"


def trieu(x, nd=1):
    return vn(x / 1e6, nd)


class Report:
    def __init__(self):
        self.doc = Document()
        self.chuong = 0
        self.n_bang = 0
        self.n_hinh = 0
        self.ds_bang, self.ds_hinh = [], []
        self._setup()

    # ---------- định dạng ----------
    def _setup(self):
        d = self.doc
        for s in d.sections:
            s.page_height, s.page_width = Cm(29.7), Cm(21)
            s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(3), Cm(2), Cm(2.5), Cm(2.5)
        st = d.styles["Normal"]
        st.font.name = FONT; st.font.size = Pt(13)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        pf = st.paragraph_format; pf.line_spacing = 1.3; pf.space_after = Pt(6); pf.space_before = Pt(0)
        for lv, size in [(1, 14), (2, 13), (3, 13)]:
            h = d.styles[f"Heading {lv}"]
            h.font.name = FONT; h.font.size = Pt(size); h.font.bold = True; h.font.italic = (lv == 3)
            h.font.color.rgb = RGBColor(0, 0, 0)
            rpr = h.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
            if rf is None:
                rf = OxmlElement("w:rFonts"); rpr.append(rf)
            for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                rf.set(qn(a), FONT)
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if rf.get(qn(a)) is not None:
                    del rf.attrib[qn(a)]
            h.paragraph_format.space_before = Pt(12 if lv == 1 else 8); h.paragraph_format.space_after = Pt(6)
            h.paragraph_format.keep_with_next = True; h.paragraph_format.line_spacing = 1.3
            if lv == 1:
                h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._page_number()

    def _page_number(self):
        p = self.doc.sections[0].footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._field(p, "PAGE")

    @staticmethod
    def _field(p, instr):
        r = p.add_run(); f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin"); r._r.append(f1)
        r2 = p.add_run(); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr; r2._r.append(it)
        r3 = p.add_run(); f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate"); r3._r.append(f2)
        r4 = p.add_run("Nhấn chuột phải → Update Field để cập nhật mục lục" if "TOC" in instr else "1")
        r5 = p.add_run(); f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end"); r5._r.append(f3)

    # ---------- khối nội dung ----------
    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def center(self, text, size=13, bold=False, italic=False, space_after=6, upper=False):
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text.upper() if upper else text); r.font.size = Pt(size); r.bold = bold; r.italic = italic
        return p

    def h1(self, text, new_page=True, number=True):
        if new_page:
            self.page_break()
        if number and text.upper().startswith("CHƯƠNG"):
            self.chuong += 1; self.n_bang = 0; self.n_hinh = 0
        return self.doc.add_heading(text, level=1)

    def h2(self, text):
        return self.doc.add_heading(text, level=2)

    def h3(self, text):
        return self.doc.add_heading(text, level=3)

    def p(self, text, indent=True, align="justify", italic=False, bold_prefix=None, size=None, space_after=6):
        p = self.doc.add_paragraph()
        p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER, "left": WD_ALIGN_PARAGRAPH.LEFT,
                       "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
        if indent:
            p.paragraph_format.first_line_indent = Cm(1)
        p.paragraph_format.space_after = Pt(space_after)
        if bold_prefix:
            r = p.add_run(bold_prefix); r.bold = True
            if size: r.font.size = Pt(size)
        self._rich(p, text, italic, size)
        return p

    @staticmethod
    def _rich(p, text, italic=False, size=None):
        """**đậm** và *nghiêng* kiểu markdown đơn giản."""
        for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
            if not part:
                continue
            if part.startswith("**"):
                r = p.add_run(part[2:-2]); r.bold = True
            elif part.startswith("*"):
                r = p.add_run(part[1:-1]); r.italic = True
            else:
                r = p.add_run(part)
            if italic: r.italic = True
            if size: r.font.size = Pt(size)

    def bullets(self, items, style="List Bullet"):
        for it in items:
            p = self.doc.add_paragraph(style=style)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; p.paragraph_format.space_after = Pt(3)
            self._rich(p, it)

    def numbered(self, items):
        for i, it in enumerate(items, 1):
            p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.space_after = Pt(3)
            self._rich(p, f"({i}) {it}")

    def equation(self, text, label=None):
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text); r.italic = True; r.font.name = "Cambria Math"
        if label:
            p.add_run(f"\t\t({label})")
        return p

    def note(self, text):
        p = self.doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
        r = p.add_run(text); r.italic = True; r.font.size = Pt(11)

    def source(self, text="Nguồn: Tác giả tính toán từ dữ liệu bán hàng KiotViet của cửa hàng BHS Đại Phúc (07/2025 – 08/2026)."):
        p = self.doc.add_paragraph(); p.paragraph_format.space_after = Pt(10)
        r = p.add_run(text); r.italic = True; r.font.size = Pt(11)

    # ---------- bảng ----------
    def table(self, df: pd.DataFrame, title, widths=None, font=10.5, source=True, note=None, align_num=True, header_fill="D9E2F3"):
        self.n_bang += 1
        cap = f"Bảng {self.chuong}.{self.n_bang}. {title}" if self.chuong else f"Bảng PL.{self.n_bang}. {title}"
        self.ds_bang.append(cap)
        c = self.doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraph_format.keep_with_next = True; c.paragraph_format.space_before = Pt(6)
        r = c.add_run(cap); r.bold = True; r.font.size = Pt(12)
        t = self.doc.add_table(rows=1, cols=len(df.columns))
        t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, col in enumerate(df.columns):
            cell = t.rows[0].cells[j]; cell.text = ""
            pp = cell.paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            rr = pp.add_run(str(col)); rr.bold = True; rr.font.size = Pt(font)
            self._shade(cell, header_fill)
        self._repeat_header(t.rows[0])
        for _, row in df.iterrows():
            cells = t.add_row().cells
            for j, v in enumerate(row):
                cells[j].text = ""
                pp = cells[j].paragraphs[0]; pp.paragraph_format.space_after = Pt(0); pp.paragraph_format.line_spacing = 1.1
                s = "" if (v is None or (isinstance(v, float) and pd.isna(v))) else str(v)
                is_num = align_num and bool(re.fullmatch(r"[-–+]?[\d.,]+%?( tr)?|–", s.strip()))
                pp.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_num else WD_ALIGN_PARAGRAPH.LEFT
                bold = s.startswith("**") and s.endswith("**")
                rr = pp.add_run(s.strip("*") if bold else s); rr.font.size = Pt(font); rr.bold = bold
        for row in t.rows:
            for cell in row.cells:
                for pp in cell.paragraphs:
                    pp.paragraph_format.space_after = Pt(0); pp.paragraph_format.line_spacing = 1.1
        if widths:
            for row in t.rows:
                for j, w in enumerate(widths):
                    row.cells[j].width = Cm(w)
        if note:
            self.note("Ghi chú: " + note)
        if source:
            self.source(source if isinstance(source, str) else
                        "Nguồn: Tác giả tính toán từ dữ liệu bán hàng KiotViet của cửa hàng BHS Đại Phúc (07/2025 – 08/2026).")
        return t

    @staticmethod
    def _shade(cell, hexcolor):
        tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcolor); tcPr.append(sh)

    @staticmethod
    def _repeat_header(row):
        trPr = row._tr.get_or_add_trPr(); el = OxmlElement("w:tblHeader"); el.set(qn("w:val"), "true"); trPr.append(el)

    # ---------- hình ----------
    def figure(self, path, title, width=15.5, source=True):
        self.n_hinh += 1
        cap = f"Hình {self.chuong}.{self.n_hinh}. {title}" if self.chuong else f"Hình PL.{self.n_hinh}. {title}"
        self.ds_hinh.append(cap)
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Cm(width))
        c = self.doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER; c.paragraph_format.space_after = Pt(2)
        r = c.add_run(cap); r.bold = True; r.font.size = Pt(12)
        if source:
            s = self.doc.add_paragraph(); s.alignment = WD_ALIGN_PARAGRAPH.CENTER; s.paragraph_format.space_after = Pt(10)
            rr = s.add_run(source if isinstance(source, str) else "Nguồn: Tác giả tính toán từ dữ liệu bán hàng KiotViet của cửa hàng BHS Đại Phúc.")
            rr.italic = True; rr.font.size = Pt(11)
        return f"Hình {self.chuong}.{self.n_hinh}"

    def next_table(self):
        return f"Bảng {self.chuong}.{self.n_bang + 1}"

    def next_fig(self):
        return f"Hình {self.chuong}.{self.n_hinh + 1}"

    def toc(self):
        p = self.doc.add_paragraph(); self._field(p, 'TOC \\o "1-3" \\h \\z \\u')

    def placeholder(self, key):
        """Chèn đoạn đánh dấu để sau này thay bằng danh mục bảng/hình."""
        p = self.doc.add_paragraph(f"[[{key}]]")
        return p

    def fill_list(self, key, items):
        for p in self.doc.paragraphs:
            if p.text == f"[[{key}]]":
                p.text = ""
                anchor = p
                for it in items:
                    new = OxmlElement("w:p"); anchor._p.addnext(new)
                    from docx.text.paragraph import Paragraph
                    para = Paragraph(new, anchor._parent); para.paragraph_format.space_after = Pt(3)
                    para.add_run(it).font.size = Pt(12)
                    anchor = para
                return

    def save(self, path):
        self.doc.save(path)
