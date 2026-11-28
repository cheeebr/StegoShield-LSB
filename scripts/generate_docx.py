#!/usr/bin/env python3
"""
Генератор документов Microsoft Word (.docx) по стандарту ГОСТ (Times New Roman 14pt,
полуторный интервал, поля 30/15/20/20 мм, абзацный отступ 1.25 см, таблицы с границами,
нативные формулы Word OMML для всех LaTeX-выражений) без сторонних Python-зависимостей.
"""

import os
import re
import zipfile
from xml.sax.saxutils import escape

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
</Types>
"""

RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""

DOC_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>
</Relationships>
"""

FOOTER_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr><w:jc w:val="center"/></w:pPr>
    <w:r>
      <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/></w:rPr>
      <w:fldChar w:fldCharType="begin"/>
    </w:r>
    <w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>
    <w:r><w:fldChar w:fldCharType="separate"/></w:r>
    <w:r><w:t>1</w:t></w:r>
    <w:r><w:fldChar w:fldCharType="end"/></w:r>
  </w:p>
</w:ftr>
"""

STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
        <w:sz w:val="28"/>
        <w:szCs w:val="28"/>
        <w:lang w:val="ru-RU"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:line="360" w:lineRule="auto" w:before="0" w:after="0"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:pPr>
      <w:jc w:val="both"/>
      <w:ind w:firstLine="709"/>
      <w:spacing w:line="360" w:lineRule="auto"/>
    </w:pPr>
  </w:style>
</w:styles>
"""


# ==============================================================================
# Рекурсивный парсер LaTeX -> нативный Office Math Markup Language (OMML)
# ==============================================================================

LATEX_SYMBOLS = {
    "cdot": "·",
    "times": "×",
    "pm": "±",
    "approx": "≈",
    "ge": "≥",
    "le": "≤",
    "to": "→",
    "leftrightarrow": "↔",
    "in": "∈",
    "dots": "…",
    "neg": "¬",
    "oplus": "⊕",
    "parallel": "‖",
    "chi": "χ",
    "alpha": "α",
    "nu": "ν",
    "mu": "μ",
    "sigma": "σ",
    "lfloor": "⌊",
    "rfloor": "⌋",
    "qquad": "    ",
    "quad": "  ",
    "bmod": " mod ",
    "log": "log",
    "{": "{",
    "}": "}",
    "&": "&",
    ",": " ",
    ";": " ",
    "!": "",
}


def omml_run(text: str, upright: bool = False, font_size: int = 28) -> str:
    if not text:
        return ""
    rpr_math = "<m:rPr><m:nor/></m:rPr>" if upright else ""
    rpr_word = (
        f'<w:rPr>'
        f'<w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math" w:cs="Cambria Math"/>'
        f'<w:sz w:val="{font_size}"/><w:szCs w:val="{font_size}"/>'
        f'</w:rPr>'
    )
    return f'<m:r>{rpr_math}{rpr_word}<m:t xml:space="preserve">{escape(text)}</m:t></m:r>'


class LatexToOmml:
    def __init__(self, src: str, font_size: int = 28):
        self.src = src
        self.pos = 0
        self.n = len(src)
        self.font_size = font_size

    def peek(self) -> str:
        return self.src[self.pos] if self.pos < self.n else ""

    def skip_ws(self) -> None:
        while self.pos < self.n and self.src[self.pos].isspace():
            self.pos += 1

    def read_group(self) -> str:
        """Читает аргумент в {...} либо один токен."""
        self.skip_ws()
        if self.pos >= self.n:
            return ""
        if self.src[self.pos] == "{":
            self.pos += 1
            depth = 1
            start = self.pos
            while self.pos < self.n and depth > 0:
                ch = self.src[self.pos]
                if ch == "\\" and self.pos + 1 < self.n:
                    self.pos += 2
                    continue
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        content = self.src[start:self.pos]
                        self.pos += 1
                        return content
                self.pos += 1
            return self.src[start:self.pos]
        if self.src[self.pos] == "\\":
            return self.read_command_raw()
        ch = self.src[self.pos]
        self.pos += 1
        return ch

    def read_command_name(self) -> str:
        """Читает имя команды после '\\'."""
        assert self.src[self.pos] == "\\"
        self.pos += 1
        if self.pos >= self.n:
            return ""
        if not self.src[self.pos].isalpha():
            ch = self.src[self.pos]
            self.pos += 1
            return ch
        start = self.pos
        while self.pos < self.n and self.src[self.pos].isalpha():
            self.pos += 1
        return self.src[start:self.pos]

    def read_command_raw(self) -> str:
        start = self.pos
        self.read_command_name()
        return self.src[start:self.pos]

    def parse_subexpr(self, text: str) -> str:
        return LatexToOmml(text, self.font_size).parse()

    def read_delim_char(self) -> str:
        self.skip_ws()
        if self.pos >= self.n:
            return ""
        if self.src[self.pos] == "\\":
            cmd = self.read_command_name()
            return LATEX_SYMBOLS.get(cmd, cmd)
        ch = self.src[self.pos]
        self.pos += 1
        return "" if ch == "." else ch

    def parse_until_right(self) -> tuple[str, str]:
        """Парсит содержимое между \\left... и \\right..."""
        items: list[str] = []
        while self.pos < self.n:
            if self.src.startswith("\\right", self.pos):
                self.pos += len("\\right")
                end_chr = self.read_delim_char()
                return "".join(items), end_chr
            atom = self.parse_atom_with_scripts()
            if atom:
                items.append(atom)
        return "".join(items), ""

    def parse_cases(self) -> str:
        end_tag = "\\end{cases}"
        end_idx = self.src.find(end_tag, self.pos)
        if end_idx == -1:
            body = self.src[self.pos:]
            self.pos = self.n
        else:
            body = self.src[self.pos:end_idx]
            self.pos = end_idx + len(end_tag)

        raw_rows = [r.strip() for r in body.split("\\\\") if r.strip()]
        rows_xml = []
        for row in raw_rows:
            cols = [c.strip() for c in row.split("&")]
            if len(cols) == 1:
                cols.append("")
            cells_xml = "".join(f"<m:e>{self.parse_subexpr(c)}</m:e>" for c in cols)
            rows_xml.append(f"<m:mr>{cells_xml}</m:mr>")

        matrix_xml = (
            '<m:m>'
            '<m:mPr><m:mcs><m:mc><m:mcPr><m:count m:val="2"/><m:mcJc m:val="left"/></m:mcPr></m:mc></m:mcs></m:mPr>'
            f'{"".join(rows_xml)}'
            '</m:m>'
        )
        return (
            '<m:d>'
            '<m:dPr><m:begChr m:val="{"/><m:endChr m:val=""/></m:dPr>'
            f'<m:e>{matrix_xml}</m:e>'
            '</m:d>'
        )

    def parse_single_atom(self) -> str:
        if self.pos >= self.n:
            return ""
        ch = self.src[self.pos]

        if ch.isspace():
            self.pos += 1
            return ""

        if ch == "{":
            inner = self.read_group()
            return self.parse_subexpr(inner)

        if ch == "}":
            self.pos += 1
            return ""

        if ch == "\\":
            cmd = self.read_command_name()
            if cmd == "frac":
                num = self.read_group()
                den = self.read_group()
                return (
                    f"<m:f><m:num>{self.parse_subexpr(num)}</m:num>"
                    f"<m:den>{self.parse_subexpr(den)}</m:den></m:f>"
                )
            if cmd == "sqrt":
                arg = self.read_group()
                return (
                    '<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr>'
                    f"<m:deg/><m:e>{self.parse_subexpr(arg)}</m:e></m:rad>"
                )
            if cmd == "text":
                txt = self.read_group()
                return omml_run(txt, upright=True, font_size=self.font_size)
            if cmd == "mathbb":
                arg = self.read_group().strip()
                bb_map = {"E": "𝔼", "R": "ℝ", "N": "ℕ", "Z": "ℤ"}
                return omml_run(bb_map.get(arg, arg), upright=True, font_size=self.font_size)
            if cmd == "hat":
                arg = self.read_group()
                return (
                    '<m:acc><m:accPr><m:chr m:val="̂"/></m:accPr>'
                    f"<m:e>{self.parse_subexpr(arg)}</m:e></m:acc>"
                )
            if cmd == "mathbin":
                arg = self.read_group().strip()
                if arg == "\\&":
                    arg = "&"
                return omml_run(f" {arg} ", upright=True, font_size=self.font_size)
            if cmd == "left":
                beg_chr = self.read_delim_char()
                inner_xml, end_chr = self.parse_until_right()
                return (
                    f'<m:d><m:dPr><m:begChr m:val="{escape(beg_chr)}"/>'
                    f'<m:endChr m:val="{escape(end_chr)}"/></m:dPr>'
                    f"<m:e>{inner_xml}</m:e></m:d>"
                )
            if cmd == "begin":
                env = self.read_group().strip()
                if env == "cases":
                    return self.parse_cases()
                return ""
            if cmd == "sum":
                sub_xml = ""
                sup_xml = ""
                for _ in range(2):
                    self.skip_ws()
                    if self.peek() == "_":
                        self.pos += 1
                        sub_xml = self.parse_subexpr(self.read_group())
                    elif self.peek() == "^":
                        self.pos += 1
                        sup_xml = self.parse_subexpr(self.read_group())
                # Забираем следующий атом как тело суммы
                body_xml = self.parse_atom_with_scripts()
                sub_hide = '<m:subHide m:val="1"/>' if not sub_xml else ""
                sup_hide = '<m:supHide m:val="1"/>' if not sup_xml else ""
                return (
                    '<m:nary>'
                    f'<m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/>{sub_hide}{sup_hide}</m:naryPr>'
                    f"<m:sub>{sub_xml}</m:sub><m:sup>{sup_xml}</m:sup><m:e>{body_xml}</m:e>"
                    "</m:nary>"
                )
            if cmd in LATEX_SYMBOLS:
                sym = LATEX_SYMBOLS[cmd]
                upright = cmd in ("log", "bmod", "cdot", "times", "pm", "approx", "ge", "le", "to", "in")
                return omml_run(sym, upright=upright, font_size=self.font_size)
            return omml_run(cmd, upright=True, font_size=self.font_size)

        # Обычные символы (цифры, знаки, переменные)
        self.pos += 1
        if ch in "+-=<>:,()[]|/'":
            if ch in "+-=<>":
                return omml_run(f" {ch} ", upright=True, font_size=self.font_size)
            return omml_run(ch, upright=True, font_size=self.font_size)
        if ch.isdigit() or ch == ".":
            num = ch
            while self.pos < self.n and (self.src[self.pos].isdigit() or self.src[self.pos] == "."):
                num += self.src[self.pos]
                self.pos += 1
            return omml_run(num, upright=True, font_size=self.font_size)
        return omml_run(ch, upright=False, font_size=self.font_size)

    def parse_atom_with_scripts(self) -> str:
        base = self.parse_single_atom()
        if not base:
            return ""

        sub_xml = None
        sup_xml = None
        while True:
            self.skip_ws()
            if self.peek() == "_":
                self.pos += 1
                sub_xml = self.parse_subexpr(self.read_group())
            elif self.peek() == "^":
                self.pos += 1
                sup_xml = self.parse_subexpr(self.read_group())
            elif self.peek() == "'":
                self.pos += 1
                sup_xml = omml_run("′", upright=True, font_size=self.font_size)
            else:
                break

        if sub_xml is not None and sup_xml is not None:
            return f"<m:sSubSup><m:e>{base}</m:e><m:sub>{sub_xml}</m:sub><m:sup>{sup_xml}</m:sup></m:sSubSup>"
        if sub_xml is not None:
            return f"<m:sSub><m:e>{base}</m:e><m:sub>{sub_xml}</m:sub></m:sSub>"
        if sup_xml is not None:
            return f"<m:sSup><m:e>{base}</m:e><m:sup>{sup_xml}</m:sup></m:sSup>"
        return base

    def parse(self) -> str:
        out: list[str] = []
        while self.pos < self.n:
            part = self.parse_atom_with_scripts()
            if part:
                out.append(part)
        return "".join(out)


def latex_to_omml_inline(latex: str, font_size: int = 28) -> str:
    inner = LatexToOmml(latex.strip(), font_size=font_size).parse()
    return f"<m:oMath>{inner}</m:oMath>"


def make_display_equation_paragraph(latex: str, font_size: int = 28) -> str:
    inner = LatexToOmml(latex.strip(), font_size=font_size).parse()
    return (
        '<w:p>'
        '<w:pPr><w:jc w:val="center"/><w:spacing w:before="100" w:after="100" w:line="360" w:lineRule="auto"/></w:pPr>'
        f'<m:oMathPara><m:oMath>{inner}</m:oMath></m:oMathPara>'
        '</w:p>'
    )


def render_inline_runs(text: str, base_bold: bool = False, font_size: int = 28) -> str:
    """Конвертирует $формулы$, **жирный** (включая формулы внутри него) и `код` в WordprocessingML + OMML."""
    tokens = re.split(r"(\$[^$]+\$|\*\*.*?\*\*|`[^`]+`)", text)
    runs = []
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("$") and tok.endswith("$") and len(tok) > 2:
            runs.append(latex_to_omml_inline(tok[1:-1], font_size=font_size))
            continue

        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            # Рекурсивно обрабатываем формулы и код внутри жирного фрагмента
            runs.append(render_inline_runs(tok[2:-2], base_bold=True, font_size=font_size))
            continue

        is_bold = base_bold
        is_code = False
        content = tok
        if tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
            is_code = True
            content = tok[1:-1]

        font = "Consolas" if is_code else "Times New Roman"
        sz = font_size - 4 if is_code else font_size
        bold_xml = "<w:b/>" if is_bold else ""
        runs.append(
            f'<w:r><w:rPr>'
            f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>'
            f'{bold_xml}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
            f'</w:rPr><w:t xml:space="preserve">{escape(content)}</w:t></w:r>'
        )
    return "".join(runs)


def make_paragraph(text: str, align: str = "both", first_line: int = 709,
                   bold: bool = False, before: int = 0, after: int = 0,
                   font_size: int = 28, page_break_before: bool = False) -> str:
    pb = "<w:pageBreakBefore/>" if page_break_before else ""
    ind = f'<w:ind w:firstLine="{first_line}"/>' if first_line > 0 else ""
    return (
        f'<w:p><w:pPr>{pb}<w:jc w:val="{align}"/>{ind}'
        f'<w:spacing w:before="{before}" w:after="{after}" w:line="360" w:lineRule="auto"/>'
        f'</w:pPr>{render_inline_runs(text, base_bold=bold, font_size=font_size)}</w:p>'
    )


def make_table(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    col_count = max(len(r) for r in rows)
    total_width = 9355  # ~165 мм (210 - 30 - 15) в twips
    col_w = total_width // max(1, col_count)

    tbl_borders = (
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '</w:tblBorders>'
    )

    xml_rows = []
    for r_idx, row in enumerate(rows):
        cells = []
        is_header = (r_idx == 0)
        for c_idx in range(col_count):
            val = row[c_idx] if c_idx < len(row) else ""
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="EAEFF5"/>' if is_header else ""
            p_xml = make_paragraph(val, align="left", first_line=0, bold=is_header, font_size=22)
            cells.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{col_w}" w:type="dxa"/>{shd}</w:tcPr>{p_xml}</w:tc>'
            )
        xml_rows.append(f'<w:tr>{"".join(cells)}</w:tr>')

    return (
        f'<w:tbl><w:tblPr><w:tblW w:w="{total_width}" w:type="dxa"/>{tbl_borders}</w:tblPr>'
        f'{"".join(xml_rows)}</w:tbl>'
        f'<w:p><w:pPr><w:spacing w:before="0" w:after="120"/></w:pPr></w:p>'
    )


def markdown_to_body_xml(md_text: str) -> str:
    lines = md_text.splitlines()
    blocks = []
    i = 0
    seen_h2 = 0

    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        # Таблица Markdown
        if stripped.startswith("|") and "|" in stripped[1:]:
            table_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row_str = lines[i].strip().strip("|")
                parts = [p.strip().replace("\\|", "|") for p in row_str.split("|")]
                if not all(re.fullmatch(r"[:\- ]+", p or "-") for p in parts):
                    table_rows.append(parts)
                i += 1
            blocks.append(make_table(table_rows))
            continue

        # Выделенные формулы $$...$$
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            blocks.append(make_display_equation_paragraph(stripped[2:-2]))
            i += 1
            continue

        # Заголовки
        if stripped.startswith("# "):
            blocks.append(make_paragraph(stripped[2:].strip(), align="center", first_line=0,
                                         bold=True, before=120, after=200, font_size=32))
        elif stripped.startswith("## "):
            seen_h2 += 1
            blocks.append(make_paragraph(stripped[3:].strip(), align="left", first_line=0,
                                         bold=True, before=240, after=120, font_size=30,
                                         page_break_before=(seen_h2 > 1)))
        elif stripped.startswith("### "):
            blocks.append(make_paragraph(stripped[4:].strip(), align="left", first_line=0,
                                         bold=True, before=180, after=80, font_size=28))
        elif stripped.startswith("- "):
            blocks.append(make_paragraph("— " + stripped[2:].strip(), align="both", first_line=709))
        else:
            blocks.append(make_paragraph(stripped, align="both", first_line=709))
        i += 1

    sect_pr = (
        '<w:sectPr>'
        '<w:footerReference w:type="default" r:id="rId2"/>'
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1134" w:right="850" w:bottom="1134" w:left="1701" w:header="708" w:footer="708" w:gutter="0"/>'
        '</w:sectPr>'
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W_NS}" xmlns:m="{M_NS}" xmlns:r="{R_NS}">'
        f'<w:body>{"".join(blocks)}{sect_pr}</w:body></w:document>'
    )


def build_docx(md_path: str, docx_path: str) -> None:
    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()

    doc_xml = markdown_to_body_xml(md_text)
    os.makedirs(os.path.dirname(docx_path), exist_ok=True)
    with zipfile.ZipFile(docx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", RELS_XML)
        zf.writestr("word/_rels/document.xml.rels", DOC_RELS_XML)
        zf.writestr("word/styles.xml", STYLES_XML)
        zf.writestr("word/footer1.xml", FOOTER_XML)
        zf.writestr("word/document.xml", doc_xml)
    print(f"[OK] Сформирован документ Word (ГОСТ + OMML): {docx_path}")


if __name__ == "__main__":
    from generate_tz_complete import generate_tz_docx
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    generate_tz_docx(os.path.join(root, "docs", "TZ_Individual.docx"))
    build_docx(os.path.join(root, "docs", "Explanatory_Note.md"),
               os.path.join(root, "docs", "Explanatory_Note.docx"))
