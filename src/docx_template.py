"""Dựng báo cáo trên file mẫu trình bày (giữ bìa, cam đoan, cảm ơn, mục lục, xác nhận, nhận xét).

Quy cách lấy từ file cũ:
  * Normal: Times New Roman 13, giãn dòng 1,5, cách sau 6pt; đoạn thân thụt đầu dòng 1 cm, căn đều.
  * Heading 1: đậm, căn giữa, sang trang mới; Heading 2: đậm; Heading 3: đậm nghiêng.
  * Gạch đầu dòng "-" (numId 5); danh sách a), b) (abstract của numId 12).
  * Chú thích bảng: "Bảng x.y. …" đậm, căn trái, ở TRÊN bảng; "Hình x.y. …" đậm nghiêng, căn giữa, ở DƯỚI hình.
  * "Ghi chú: …" thường; "Nguồn: …" nghiêng, cách trước 4pt sau 10pt.
  * Bảng: viền đơn 1pt, rộng 9071 twip, bố cục cố định, dòng tiêu đề đậm căn giữa và lặp lại, giãn dòng 1,15.
  * Công thức: tab giữa 4535, tab phải 9071, số công thức (x.y) ở lề phải.
"""
import copy
import re

import pandas as pd
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TEXT_W = 9071  # twip, bề rộng vùng chữ


def vn(x, nd=0):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    s = f"{x:,.{nd}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def pct(x, nd=1):
    return "–" if x is None or pd.isna(x) else vn(x * 100, nd) + "%"


def trieu(x, nd=1):
    return vn(x / 1e6, nd)


def _txt(el):
    return "".join(t.text or "" for t in el.iter(W + "t"))


def _sub(parent, tag, **attrs):
    el = OxmlElement(tag)
    for k, v in attrs.items():
        el.set(qn(k), str(v))
    parent.append(el)
    return el


class TemplateReport:
    def __init__(self, template_path):
        self.doc = Document(str(template_path))
        self.body = self.doc.element.body
        self.chuong = 0
        self.n_bang = self.n_hinh = self.n_ct = 0
        self.ds_bang, self.ds_hinh = [], []
        self._bm = 9000
        self.anchor = None
        self._letter_abs = self._abstract_of("12")
        # theo dõi bảng/hình đã được nhắc tới trong lời văn; bảng/hình chưa nhắc sẽ được dẫn ở đoạn văn kế tiếp cùng mục
        self._da_dan, self._cho_dan, self.chua_dan = set(), [], []

    def _ghi_dan(self, text):
        self._da_dan.update(re.findall(r"(?:Bảng \d+-\d+|Hình \d+\.\d+)(?![\d])", text))

    def _het_muc(self):
        self.chua_dan += [l for l in self._cho_dan if l not in self._da_dan]
        self._cho_dan = []

    # ---------- tìm & xoá khối ----------
    def find_h1(self, text):
        for el in self.body:
            if el.tag == W + "p":
                st = el.find(f"{W}pPr/{W}pStyle")
                if st is not None and st.get(W + "val") == "Heading1" and _txt(el).strip().upper().startswith(text.upper()):
                    return el
        raise KeyError(text)

    def clear_between(self, start_el, end_el, include_start=False):
        """Xoá các phần tử nằm giữa start_el và end_el (giữ ngắt section nếu có)."""
        els, on = [], False
        for el in list(self.body):
            if el is start_el:
                on = True
                if include_start:
                    els.append(el)
                continue
            if el is end_el:
                break
            if on:
                els.append(el)
        for el in els:
            if el.tag == W + "p" and el.find(f"{W}pPr/{W}sectPr") is not None:
                for ch in list(el):
                    if ch.tag != W + "pPr":
                        el.remove(ch)
                continue
            self.body.remove(el)

    def set_anchor(self, el):
        self.anchor = el

    def _put(self, el):
        self.anchor.addprevious(el)
        return el

    # ---------- đoạn văn ----------
    def _p(self, style=None, jc=None, ind_first=None, ind_left=None, ind_hanging=None, ind_right=None,
           before=None, after=None, line=None, keep_next=False, keep_lines=False, page_break=False, tabs=None, num=None):
        p = OxmlElement("w:p")
        ppr = _sub(p, "w:pPr")
        if style:
            _sub(ppr, "w:pStyle", **{"w:val": style})
        if keep_next:
            _sub(ppr, "w:keepNext")
        if keep_lines:
            _sub(ppr, "w:keepLines")
        if page_break:
            _sub(ppr, "w:pageBreakBefore")
        if num:
            n = _sub(ppr, "w:numPr"); _sub(n, "w:ilvl", **{"w:val": 0}); _sub(n, "w:numId", **{"w:val": num})
        if tabs:
            t = _sub(ppr, "w:tabs")
            for kind, pos in tabs:
                _sub(t, "w:tab", **{"w:val": kind, "w:pos": pos})
        if any(v is not None for v in (before, after, line)):
            sp = _sub(ppr, "w:spacing")
            if before is not None: sp.set(qn("w:before"), str(before))
            if after is not None: sp.set(qn("w:after"), str(after))
            if line is not None: sp.set(qn("w:line"), str(line)); sp.set(qn("w:lineRule"), "auto")
        if any(v is not None for v in (ind_first, ind_left, ind_hanging, ind_right)):
            ind = _sub(ppr, "w:ind")
            if ind_left is not None: ind.set(qn("w:left"), str(ind_left))
            if ind_right is not None: ind.set(qn("w:right"), str(ind_right))
            if ind_first is not None: ind.set(qn("w:firstLine"), str(ind_first))
            if ind_hanging is not None: ind.set(qn("w:hanging"), str(ind_hanging))
        if jc:
            _sub(ppr, "w:jc", **{"w:val": jc})
        return p

    @staticmethod
    def _run(p, text, bold=False, italic=False, size=None, sub=False, sup=False):
        r = _sub(p, "w:r")
        if bold or italic or size or sub or sup:
            rpr = _sub(r, "w:rPr")
            if bold: _sub(rpr, "w:b"); _sub(rpr, "w:bCs")
            if italic: _sub(rpr, "w:i"); _sub(rpr, "w:iCs")
            if sub or sup: _sub(rpr, "w:vertAlign", **{"w:val": "subscript" if sub else "superscript"})
            if size: _sub(rpr, "w:sz", **{"w:val": int(size * 2)}); _sub(rpr, "w:szCs", **{"w:val": int(size * 2)})
        parts = text.split("\t")
        for i, part in enumerate(parts):
            if i:
                _sub(r, "w:tab")
            t = _sub(r, "w:t"); t.text = part; t.set(qn("xml:space"), "preserve")
        return r

    def _rich(self, p, text, italic=False, size=None, bold=False):
        for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
            if not part:
                continue
            if part.startswith("**"):
                self._run(p, part[2:-2], bold=True, italic=italic, size=size)
            elif part.startswith("*"):
                self._run(p, part[1:-1], italic=True, bold=bold, size=size)
            else:
                self._run(p, part, italic=italic, size=size, bold=bold)

    def page_break(self):
        pass

    def h1(self, text, new_page=True, number=True):
        if number and text.upper().startswith("CHƯƠNG"):
            self.chuong += 1; self.n_bang = self.n_hinh = self.n_ct = 0
        self._het_muc()
        p = self._p(style="Heading1", jc="center", page_break=True)
        self._run(p, text)
        return self._put(p)

    def h2(self, text):
        self._het_muc()
        p = self._p(style="Heading2"); self._run(p, text); return self._put(p)

    def h3(self, text):
        self._het_muc()
        p = self._p(style="Heading3"); self._run(p, text); return self._put(p)

    def p(self, text, indent=True, align="justify", italic=False, bold_prefix=None, size=None, space_after=None, keep_next=False):
        jc = {"justify": "both", "center": "center", "left": None, "right": "right"}[align]
        self._ghi_dan(text)
        can = [l for l in self._cho_dan if l not in self._da_dan]
        if can:   # dẫn bảng/hình vừa trình bày ở câu đầu của đoạn văn kế tiếp
            k, sau = len(text.rstrip()), 0
            for i, ch in enumerate(text):   # dấu câu đầu tiên nằm ngoài ngoặc đơn
                sau += (ch == "(") - (ch == ")")
                if sau == 0 and ch in ".:;" and (i + 1 == len(text) or text[i + 1].isspace()):
                    k = i; break
            text = text[:k] + " (" + "; ".join(can) + ")" + text[k:]
            self._da_dan.update(can)
        self._cho_dan = []
        p = self._p(jc=jc, ind_first=567 if indent else None, keep_next=keep_next)
        if bold_prefix:
            self._run(p, bold_prefix, bold=True)
        self._rich(p, text, italic=italic, size=size)
        return self._put(p)

    def bullets(self, items, style=None):
        for it in items:
            p = self._p(num=5, after=0, jc="both")
            self._rich(p, it)
            self._put(p)
        p = self.body  # khoảng cách sau danh sách do đoạn kế tiếp đảm nhiệm

    def _abstract_of(self, num_id):
        n = self.doc.part.numbering_part.element
        for x in n.findall(W + "num"):
            if x.get(W + "numId") == num_id:
                return x.find(W + "abstractNumId").get(W + "val")
        return None

    def numbered(self, items):
        """Danh sách a), b)… bắt đầu lại từ a) cho mỗi danh sách (như file cũ)."""
        n = self.doc.part.numbering_part.element
        new_id = max(int(x.get(W + "numId")) for x in n.findall(W + "num")) + 1
        num = _sub(n, "w:num", **{"w:numId": new_id})
        _sub(num, "w:abstractNumId", **{"w:val": self._letter_abs})
        ov = _sub(num, "w:lvlOverride", **{"w:ilvl": 0}); _sub(ov, "w:startOverride", **{"w:val": 1})
        for it in items:
            p = self._p(num=new_id, jc="both")
            self._rich(p, it)
            self._put(p)

    def equation(self, text, label=None):
        self.n_ct += 1
        lab = f"({self.chuong}.{self.n_ct})"
        p = self._p(tabs=[("center", 4535), ("right", TEXT_W)], before=60)
        self._run(p, "\t" + text + "\t" + lab)
        return self._put(p)

    def ref(self, text):
        """Tài liệu tham khảo: thụt treo 720 twip như file cũ, tên sách/tạp chí in nghiêng."""
        p = self._p(ind_left=720, ind_hanging=720)
        self._rich(p, text)
        self._put(p)

    def note(self, text):
        p = self._p(keep_next=True, keep_lines=True, after=0, jc="both")
        self._rich(p, text)
        self._put(p)

    def source(self, text=None, whole_italic=False):
        text = text or "Nguồn: Em tính toán từ dữ liệu bán hàng KiotViet của cửa hàng BHS Đại Phúc (07/2025 – 08/2026)."
        p = self._p(keep_lines=True, jc="both")
        if whole_italic:
            self._run(p, text, italic=True)
        else:
            head, _, rest = text.partition(":")
            self._run(p, head + ": ", italic=True); self._run(p, rest.strip())
        self._put(p)

    # ---------- bookmark cho danh mục bảng/hình ----------
    def _bookmark(self, p):
        self._bm += 1
        name = f"_RefDM{self._bm}"
        ppr = p.find(W + "pPr")
        bs = OxmlElement("w:bookmarkStart"); bs.set(qn("w:id"), str(self._bm)); bs.set(qn("w:name"), name)
        be = OxmlElement("w:bookmarkEnd"); be.set(qn("w:id"), str(self._bm))
        ppr.addnext(bs); p.append(be)
        return name

    # ---------- bảng ----------
    def table(self, df: pd.DataFrame, title, widths=None, font=None, source=True, note=None, align_num=True, header_fill=None, co_chu_toi_da=13):
        self.n_bang += 1
        cap = f"Bảng {self.chuong}-{self.n_bang}. {title}" if self.chuong else f"Bảng PL {self.n_bang}. {title}"
        c = self._p(keep_next=True)
        self._run(c, cap, bold=True)
        self._put(c)
        self.ds_bang.append((cap, self._bookmark(c)))
        if self.chuong and f"Bảng {self.chuong}-{self.n_bang}" not in self._da_dan:
            self._cho_dan.append(f"Bảng {self.chuong}-{self.n_bang}")
        ncol = len(df.columns)
        # cỡ chữ trong bảng như file cũ (13pt); chỉ thu nhỏ khi không đủ chỗ cho từ dài nhất của mỗi cột
        cols = [[str(c)] + ["" if (v is None or (isinstance(v, float) and pd.isna(v))) else str(v).strip("*") for v in df.iloc[:, j]]
                for j, c in enumerate(df.columns)]
        longest_word = [max(len(w) for s in col for w in (s.split() or [""])) for col in cols]
        p90 = []
        for col in cols:
            ls = sorted(len(s) for s in col[1:]) or [len(col[0])]
            p90.append(ls[int(len(ls) * 0.9) - 1 if len(ls) > 1 else 0])
        PAD = 260
        for font in (13,):  # quy định: mọi văn bản cỡ 13, kể cả trong bảng
            cw = font * 12.5  # bề rộng một ký tự Times New Roman (twip), dư cho chữ hoa đậm và dấu tiếng Việt
            mn = [lw * cw + PAD for lw in longest_word]
            de = [max(m, min(p, 45) * cw + PAD) for m, p in zip(mn, p90)]
            if sum(mn) <= TEXT_W and (font <= 11 or sum(de) <= TEXT_W * 1.6 or ncol <= 4):
                break
        if sum(mn) > TEXT_W:
            print(f"[CẢNH BÁO] bảng tràn ngang ở cỡ 13: {title} – cần {int(sum(mn))} > {TEXT_W} twip; từ dài: "
                  + ", ".join(f"{c}={lw}" for c, lw in zip(df.columns, longest_word)))
        if sum(de) <= TEXT_W:
            ws = [d * TEXT_W / sum(de) for d in de]
        else:
            extra = TEXT_W - sum(mn)
            gap = [d - m for d, m in zip(de, mn)]
            ws = [m + (extra * g / sum(gap) if sum(gap) > 0 else 0) for m, g in zip(mn, gap)]
        ws = [int(w) for w in ws]
        ws[-1] += TEXT_W - sum(ws)
        def bang_moi():
            tbl = OxmlElement("w:tbl")
            tp = _sub(tbl, "w:tblPr")
            _sub(tp, "w:tblW", **{"w:w": TEXT_W, "w:type": "dxa"})
            bd = _sub(tp, "w:tblBorders")
            for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
                _sub(bd, f"w:{side}", **{"w:val": "single", "w:sz": 8, "w:space": 0, "w:color": "000000"})
            _sub(tp, "w:tblLayout", **{"w:type": "fixed"})
            cm = _sub(tp, "w:tblCellMar")
            for side, v in (("top", 40), ("left", 90), ("bottom", 40), ("right", 90)):
                _sub(cm, f"w:{side}", **{"w:w": v, "w:type": "dxa"})
            g = _sub(tbl, "w:tblGrid")
            for w in ws:
                _sub(g, "w:gridCol", **{"w:w": w})
            return tbl

        # Ước lượng chiều cao từng dòng (pt) để chia bảng dài thành các phần vừa một trang.
        # Quy định của Khoa: bảng sang trang thì ghi "(còn tiếp)" cuối trang trước và lặp lại tên bảng ở trang sau.
        def cao(vals):
            dong = 1
            for j, v in enumerate(vals):
                s = "" if (v is None or (isinstance(v, float) and pd.isna(v))) else str(v).strip("*")
                cpl = max(1, int((ws[j] - 180) / 120))  # số ký tự mỗi dòng, ước lượng dư (chữ 13pt)
                dong = max(dong, sum(max(1, -(-len(x) // cpl)) for x in (s.split("\n") or [""])))
            return dong * 16.5 + 4.5
        h_dau = cao(list(df.columns))
        phan, cur, h = [], [], h_dau
        GIOI_HAN = 560  # pt cho một phần (trang A4 lề 2 cm còn ~730 pt, chừa tên bảng, nguồn, đoạn văn đi kèm)
        for _, r in df.iterrows():
            hr = cao(list(r))
            if cur and h + hr > GIOI_HAN:
                phan.append(cur); cur, h = [], h_dau
            cur.append(list(r)); h += hr
        phan.append(cur)

        tbl = None

        def row(vals, header=False, cuoi=False):
            tr = _sub(tbl, "w:tr")
            trp = _sub(tr, "w:trPr"); _sub(trp, "w:cantSplit")
            if header:
                _sub(trp, "w:tblHeader")
            for j, v in enumerate(vals):
                tc = _sub(tr, "w:tc")
                tcp = _sub(tc, "w:tcPr"); _sub(tcp, "w:tcW", **{"w:w": ws[j], "w:type": "dxa"})
                if header:
                    _sub(tcp, "w:vAlign", **{"w:val": "center"})
                s = "" if (v is None or (isinstance(v, float) and pd.isna(v))) else str(v)
                is_num = align_num and not header and bool(re.fullmatch(r"[-–+]?[\d.,]+%?( tr)?|–", s.strip()))
                p = self._p(keep_next=(header or not cuoi), keep_lines=True, after=0, line=276,
                            jc="center" if header else ("right" if is_num else None))
                bold = header or (s.startswith("**") and s.endswith("**"))
                self._run(p, s.strip("*"), bold=bold)
                tc.append(p)
        for k, rows_k in enumerate(phan):
            if k > 0:
                ct = self._p(jc="right", after=0)
                self._run(ct, "(còn tiếp)", italic=True)
                self._put(ct)
                c2 = self._p(keep_next=True, page_break=True)
                self._run(c2, cap + " (tiếp theo)", bold=True)
                self._put(c2)
            tbl = bang_moi()
            row(list(df.columns), header=True)
            for i, r in enumerate(rows_k):
                row(r, cuoi=(i == len(rows_k) - 1))
            self._put(tbl)
        if note:
            self.note("Ghi chú: " + note)
        if source:
            self.source(source if isinstance(source, str) else None)
        return tbl

    # ---------- hình ----------
    def figure(self, path, title, width=15.5, source=True):
        self.n_hinh += 1
        cap = f"Hình {self.chuong}.{self.n_hinh}. {title}" if self.chuong else f"Hình PL {self.n_hinh}. {title}"
        # dùng API python-docx để nhúng ảnh rồi di chuyển đoạn tới vị trí neo
        para = self.doc.add_paragraph()
        para.add_run().add_picture(str(path), width=Cm(width))
        p = para._p
        ppr = p.get_or_add_pPr()
        _sub(ppr, "w:keepNext")
        _sub(ppr, "w:spacing", **{"w:before": 120, "w:after": 60, "w:line": 240, "w:lineRule": "auto"})
        _sub(ppr, "w:jc", **{"w:val": "center"})
        self._put(p)
        c = self._p(keep_next=True, after=0, jc="center")
        self._run(c, cap, bold=True, italic=True)
        self._put(c)
        self.ds_hinh.append((cap, self._bookmark(c)))
        if self.chuong and f"Hình {self.chuong}.{self.n_hinh}" not in self._da_dan:
            self._cho_dan.append(f"Hình {self.chuong}.{self.n_hinh}")
        if source:
            self.source(source if isinstance(source, str) else
                        "Nguồn: Em tính toán từ dữ liệu bán hàng KiotViet của cửa hàng BHS Đại Phúc (07/2025 – 08/2026).")
        return f"Hình {self.chuong}.{self.n_hinh}"

    def next_table(self):
        self._da_dan.add(f"Bảng {self.chuong}-{self.n_bang + 1}")
        return f"Bảng {self.chuong}-{self.n_bang + 1}"

    def next_fig(self):
        self._da_dan.add(f"Hình {self.chuong}.{self.n_hinh + 1}")
        return f"Hình {self.chuong}.{self.n_hinh + 1}"

    # ---------- danh mục bảng / hình (có PAGEREF để Word tự điền số trang) ----------
    def fill_list(self, heading_text, next_heading_text, entries):
        h = self.find_h1(heading_text); nxt = self.find_h1(next_heading_text)
        self.clear_between(h, nxt)
        self.set_anchor(nxt)
        for cap, bm in entries:
            p = self._p(tabs=[("right", TEXT_W)], after=0, ind_right=500)
            self._run(p, cap + "\t")
            for kind, txt in (("begin", None), ("instr", f" PAGEREF {bm} \\h "), ("separate", None), ("text", "1"), ("end", None)):
                r = _sub(p, "w:r")
                if kind == "instr":
                    it = _sub(r, "w:instrText"); it.text = txt; it.set(qn("xml:space"), "preserve")
                elif kind == "text":
                    t = _sub(r, "w:t"); t.text = txt
                else:
                    _sub(r, "w:fldChar", **{"w:fldCharType": kind})
            self._put(p)

    def ensure_page_break(self, heading_text):
        ppr = self.find_h1(heading_text).find(W + "pPr")
        if ppr.find(W + "pageBreakBefore") is None:
            st = ppr.find(W + "pStyle")
            el = OxmlElement("w:pageBreakBefore")
            (st.addnext(el) if st is not None else ppr.insert(0, el))

    def fill_abbrev(self, rows):
        """Làm lại bảng chữ viết tắt (3 cột) dựa trên bảng mẫu của file cũ."""
        h = self.find_h1("DANH MỤC CÁC KÝ HIỆU")
        tbl = h.getnext()
        while tbl.tag != W + "tbl":
            tbl = tbl.getnext()
        trs = tbl.findall(W + "tr")
        tmpl = trs[1]
        for tr in trs[1:]:
            tbl.remove(tr)
        for vals in rows:
            tr = copy.deepcopy(tmpl)
            for tc, v in zip(tr.findall(W + "tc"), vals):
                ps = tc.findall(W + "p")
                for extra in ps[1:]:
                    tc.remove(extra)
                p = ps[0]
                for r in p.findall(W + "r"):
                    p.remove(r)
                self._run(p, v)
            tbl.append(tr)

    def replace_text(self, old, new):
        for t in self.body.iter(W + "t"):
            if t.text and old in t.text:
                t.text = t.text.replace(old, new)

    def save(self, path):
        self.doc.save(str(path))
