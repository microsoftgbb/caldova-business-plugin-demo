#!/usr/bin/env python3
"""Build the SharePoint Office files from Markdown/CSV sources (CANON §11).

    content/sharepoint/<site>/<Name>.docx.md   ->  build/office/<site>/<Name>.docx
    content/sharepoint/<site>/<Name>.pptx.md   ->  build/office/<site>/<Name>.pptx   (16:9)
    content/sharepoint/<site>/<Name>.xlsx/     ->  build/office/<site>/<Name>.xlsx
        (one sheet per "NN-Sheet Name.csv", ordered by NN)

Supported Markdown (CANON §11): one "# Title", "##"/"###" headings, paragraphs,
"- " bullets (indent two spaces to nest), "1. " numbered lists, pipe tables and
inline **bold** / *italic*. Slides are separated by a line containing only
"---", start with "# Slide title", and take speaker notes after a line that
reads exactly "Notes:". Anything outside the conventions is rendered on a
best-effort basis and reported as a warning.

Usage:
    python scripts/build_office.py --src content/sharepoint --out build/office [--clean] [--strict]
"""
from __future__ import annotations

import argparse
import copy
import csv
import re
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from pptx import Presentation
from pptx.dml.color import RGBColor as PptxRGB
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches
from pptx.util import Pt as PptxPt

ROOT = Path(__file__).resolve().parent.parent
AUTHOR = "Caldova"
FONT = "Calibri"
BRAND = (0x1F, 0x4E, 0x79)  # Caldova dark blue
GREY = (0x59, 0x59, 0x59)
OFFICE_SUFFIXES = {".docx", ".pptx", ".xlsx", ".pdf"}


# --------------------------------------------------------------------------- #
# Inline Markdown: **bold**, *italic*, ***both***, `code`, [link](url)
# --------------------------------------------------------------------------- #
@dataclass
class Run:
    text: str
    bold: bool = False
    italic: bool = False
    code: bool = False
    url: str | None = None


_INLINE = re.compile(
    r"(?P<esc>\\[\\`*_{}\[\]()#+\-.!|>~])"
    r"|(?P<code>`+)(?P<codetext>.+?)(?P=code)"
    r"|(?P<img>!?)\[(?P<ltext>[^\]]+)\]\((?P<url>[^)\s]+)(?:\s+\"[^\"]*\")?\)"
    r"|(?P<html><(?:/?[A-Za-z][A-Za-z0-9]*)(?:\s[^<>]*)?/?>)"
    r"|(?P<delim>\*{1,3})"
)


def parse_inline(text: str, issues: list[str] | None = None) -> list[Run]:
    """Split one line of Markdown into formatted runs (CommonMark-like emphasis)."""
    toks: list[dict] = []
    pos = 0
    for m in _INLINE.finditer(text):
        if m.start() > pos:
            toks.append({"t": "text", "s": text[pos:m.start()]})
        if m.group("esc"):
            toks.append({"t": "text", "s": m.group("esc")[1]})
        elif m.group("code"):
            toks.append({"t": "code", "s": m.group("codetext")})
        elif m.group("ltext") is not None:
            if m.group("img"):
                if issues is not None:
                    issues.append("image syntax is not supported; rendered its alt text")
                toks.append({"t": "text", "s": m.group("ltext"), "italic": True})
            else:
                toks.append({"t": "link", "s": m.group("ltext"), "url": m.group("url")})
        elif m.group("html"):
            tag = m.group("html")
            if issues is not None:
                issues.append(f"HTML is not supported: {tag}")
            if re.match(r"<br\s*/?>", tag, re.I):
                toks.append({"t": "text", "s": "\n"})
        else:
            d = m.group("delim")
            before = text[m.start() - 1] if m.start() > 0 else " "
            after = text[m.end()] if m.end() < len(text) else " "
            toks.append({
                "t": "delim", "s": d, "n": len(d),
                "open": not after.isspace(), "close": not before.isspace(),
            })
        pos = m.end()
    if pos < len(text):
        toks.append({"t": "text", "s": text[pos:]})

    # Pair delimiters of equal length; unmatched ones stay literal.
    stack: list[int] = []
    pairs: list[tuple[int, int, int]] = []
    for i, tok in enumerate(toks):
        if tok["t"] != "delim":
            continue
        matched = False
        if tok["close"]:
            for j in range(len(stack) - 1, -1, -1):
                if toks[stack[j]]["n"] == tok["n"]:
                    pairs.append((stack[j], i, tok["n"]))
                    del stack[j:]
                    matched = True
                    break
        if not matched and tok["open"]:
            stack.append(i)
    used = {i for a, b, _ in pairs for i in (a, b)}

    runs: list[Run] = []
    for i, tok in enumerate(toks):
        if tok["t"] == "delim" and i in used:
            continue
        bold = any(a < i < b and n in (2, 3) for a, b, n in pairs)
        italic = tok.get("italic", False) or any(a < i < b and n in (1, 3) for a, b, n in pairs)
        run = Run(tok["s"], bold, italic, tok["t"] == "code", tok.get("url"))
        if runs and (runs[-1].bold, runs[-1].italic, runs[-1].code, runs[-1].url) == (
            run.bold, run.italic, run.code, run.url
        ):
            runs[-1].text += run.text
        else:
            runs.append(run)
    return [r for r in runs if r.text]


def plain(text: str) -> str:
    return "".join(r.text for r in parse_inline(text)).strip()


# --------------------------------------------------------------------------- #
# Block Markdown: headings, paragraphs, lists, tables, quotes, rules
# --------------------------------------------------------------------------- #
@dataclass
class Block:
    kind: str  # heading | para | item | table | quote | hr
    line: int
    text: str = ""
    level: int = 0  # heading level (1-6) or list nesting level (0-based)
    ordered: bool = False
    number: int = 1
    rows: list[list[str]] = field(default_factory=list)
    aligns: list[str] = field(default_factory=list)


_HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
_HR = re.compile(r"^ {0,3}([-*_])(?:\s*\1){2,}\s*$")
_BULLET = re.compile(r"^(\s*)([-*+])\s+(.*)$")
_NUMBERED = re.compile(r"^(\s*)(\d{1,9})[.)]\s+(.*)$")
_QUOTE = re.compile(r"^\s{0,3}>\s?(.*)$")
_DELIM_ROW = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")


def split_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def parse_blocks(lines: list[str], first_line: int, warn, keep_lines: bool = False) -> list[Block]:
    """Parse Markdown lines into blocks. ``warn(line_no, message)`` collects issues.

    ``keep_lines`` makes every plain-text line its own paragraph (used for slides).
    """
    blocks: list[Block] = []
    para: list[str] = []
    para_line = 0
    indents: list[int] = []  # list-nesting stack of indent widths
    last_item: Block | None = None
    blank_before = False

    def flush_para() -> None:
        nonlocal para
        if para:
            blocks.append(Block("para", para_line, text=" ".join(para).replace(" \n ", "\n")))
            para = []

    def end_list() -> None:
        nonlocal last_item
        indents.clear()
        last_item = None

    i = 0
    while i < len(lines):
        raw = lines[i].replace("\t", "    ").rstrip("\r\n")
        no = first_line + i
        stripped = raw.strip()
        if not stripped:
            flush_para()
            blank_before = True
            i += 1
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        hard_break = raw.endswith("  ") or raw.endswith("\\")
        if raw.endswith("\\"):
            stripped = stripped[:-1].rstrip()

        m_head = _HEADING.match(raw)
        m_bul = _BULLET.match(raw)
        m_num = _NUMBERED.match(raw)
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        is_table_start = "|" in stripped and "|" in nxt and "-" in nxt and bool(_DELIM_ROW.match(nxt))

        if m_head and indent <= 3:
            flush_para()
            end_list()
            blocks.append(Block("heading", no, text=m_head.group(2).strip(), level=len(m_head.group(1))))
        elif _HR.match(raw):
            flush_para()
            end_list()
            blocks.append(Block("hr", no))
        elif is_table_start or stripped.startswith("|"):
            flush_para()
            end_list()
            rows = [split_row(raw)]
            aligns: list[str] = []
            j = i + 1
            if is_table_start:
                aligns = [
                    "center" if c.startswith(":") and c.endswith(":") else "right" if c.endswith(":") else "left"
                    for c in split_row(lines[j])
                ]
                j += 1
            else:
                warn(no, "pipe table without a header separator row (|---|); first row used as header")
            while j < len(lines) and lines[j].strip() and "|" in lines[j]:
                rows.append(split_row(lines[j]))
                j += 1
            width = len(rows[0])
            for r_i, row in enumerate(rows):
                if len(row) != width:
                    warn(no + r_i, f"table row has {len(row)} cells, header has {width}; padded/truncated")
                    rows[r_i] = (row + [""] * width)[:width]
            aligns = (aligns + ["left"] * width)[:width]
            blocks.append(Block("table", no, rows=rows, aligns=aligns))
            i = j
            blank_before = False
            continue
        elif m_bul or m_num:
            flush_para()
            m = m_bul or m_num
            ind = len(m.group(1))
            while indents and ind < indents[-1]:
                indents.pop()
            if not indents or ind > indents[-1]:
                indents.append(ind)
            level = len(indents) - 1
            if m_bul and m.group(2) != "-":
                warn(no, f"bullet marker '{m.group(2)} ' used; CANON uses '- '")
            item = Block("item", no, text=m.group(3).strip(), level=level, ordered=bool(m_num),
                         number=int(m.group(2)) if m_num else 1)
            blocks.append(item)
            last_item = item
        elif _QUOTE.match(raw):
            flush_para()
            end_list()
            text = _QUOTE.match(raw).group(1).strip()
            if blocks and blocks[-1].kind == "quote" and not blank_before:
                blocks[-1].text += " " + text
            else:
                blocks.append(Block("quote", no, text=text))
        elif last_item is not None and (indent >= 2 or not blank_before):
            last_item.text += " " + stripped  # list-item continuation line
        else:
            end_list()
            if keep_lines:
                blocks.append(Block("para", no, text=stripped))
            else:
                if not para:
                    para_line = no
                para.append(stripped + (" \n" if hard_break else ""))
        blank_before = False
        i += 1
    flush_para()
    for b in blocks:
        b.text = b.text.rstrip("\\ \n")
    return blocks


def set_core_properties(cp, title: str) -> None:
    now = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    cp.title = title
    cp.author = AUTHOR
    cp.last_modified_by = AUTHOR
    cp.subject = ""
    cp.keywords = ""
    cp.comments = ""
    cp.category = ""
    cp.created = now
    cp.modified = now
    cp.revision = 1


# --------------------------------------------------------------------------- #
# Word (*.docx.md)
# --------------------------------------------------------------------------- #
def _style_font(style, size=None, bold=None, italic=None, color=None) -> None:
    """Set an explicit font on a style; theme-font attributes would otherwise win."""
    style.font.name = FONT
    rfonts = style.element.get_or_add_rPr().find(qn("w:rFonts"))
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rfonts.attrib.pop(qn(attr), None)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    if color is not None:
        style.font.color.rgb = RGBColor(*color)


def _new_document():
    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width, section.page_height = Cm(21.0), Cm(29.7)  # A4
    section.left_margin = section.right_margin = Cm(2.2)
    section.top_margin = section.bottom_margin = Cm(2.2)
    styles = doc.styles
    _style_font(styles["Normal"], size=11)
    styles["Normal"].paragraph_format.space_after = Pt(6)
    styles["Normal"].paragraph_format.line_spacing = 1.1
    _style_font(styles["Title"], size=24, color=BRAND)
    for name, size, color, before, after in (
        ("Heading 1", 15, BRAND, 16, 6),
        ("Heading 2", 12.5, BRAND, 12, 4),
        ("Heading 3", 11, GREY, 10, 2),
    ):
        _style_font(styles[name], size=size, bold=True, color=color)
        styles[name].paragraph_format.space_before = Pt(before)
        styles[name].paragraph_format.space_after = Pt(after)
    _style_font(styles["Intense Quote"], color=BRAND)
    return doc


def _add_hyperlink(paragraph, url: str, text: str, bold: bool, italic: bool, size=None) -> None:
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    if bold:
        rpr.append(OxmlElement("w:b"))
    if italic:
        rpr.append(OxmlElement("w:i"))
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    rpr.append(color)
    if size is not None:
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(size.pt * 2)))
        rpr.append(sz)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    rpr.append(underline)
    run.append(rpr)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    run.append(t)
    link.append(run)
    paragraph._p.append(link)


def _add_runs(paragraph, text: str, warn, line: int, *, bold=False, size=None, font=None) -> None:
    issues: list[str] = []
    for chunk in parse_inline(text, issues):
        for k, part in enumerate(chunk.text.split("\n")):
            if k:
                paragraph.add_run().add_break()
            if not part:
                continue
            if chunk.url:
                _add_hyperlink(paragraph, chunk.url, part, chunk.bold or bold, chunk.italic, size)
                continue
            run = paragraph.add_run(part)
            if chunk.bold or bold:
                run.bold = True
            if chunk.italic:
                run.italic = True
            if chunk.code:
                run.font.name = "Consolas"
            elif font:
                run.font.name = font
            if size is not None:
                run.font.size = size
    for msg in issues:
        warn(line, msg)


class _ListNumbering:
    """Give every numbered list its own numbering definition so it restarts at its first number.

    python-docx's "List Number" styles share one definition, so separate lists would continue
    each other's numbering. A cloned w:abstractNum per list restarts in every renderer.
    """

    def __init__(self, doc):
        self.doc = doc
        self.numbering = doc.part.numbering_part.element
        self.active: dict[int, int] = {}
        self.created = 0

    def reset(self) -> None:
        self.active.clear()

    def _new_list(self, style_name: str, start: int) -> int:
        base_num_id = self.doc.styles[style_name].element.pPr.numPr.numId.val
        abstract_id = self.numbering.num_having_numId(base_num_id).abstractNumId.val
        abstracts = self.numbering.xpath("./w:abstractNum")
        source = next(a for a in abstracts if a.get(qn("w:abstractNumId")) == str(abstract_id))
        clone = copy.deepcopy(source)
        new_id = max(int(a.get(qn("w:abstractNumId"))) for a in abstracts) + 1
        clone.set(qn("w:abstractNumId"), str(new_id))
        self.created += 1
        for nsid in clone.findall(qn("w:nsid")):
            nsid.set(qn("w:val"), f"{0x6CA10000 + self.created:08X}")
        for el in clone.findall(qn("w:tmpl")):
            clone.remove(el)
        for lvl in clone.findall(qn("w:lvl")):
            for el in lvl.findall(qn("w:pStyle")):
                lvl.remove(el)
            if lvl.get(qn("w:ilvl")) == "0" and lvl.find(qn("w:start")) is not None:
                lvl.find(qn("w:start")).set(qn("w:val"), str(start))
        abstracts[-1].addnext(clone)  # abstractNum elements must precede num elements
        return self.numbering.add_num(new_id).numId

    def item(self, paragraph, level: int, ordered: bool, style_name: str, start: int) -> None:
        for lvl in [k for k in self.active if k > level or (k == level and not ordered)]:
            del self.active[lvl]
        if not ordered:
            # Explicit numPr (same definition as the style) so every renderer indents nested bullets.
            num_pr = paragraph._p.get_or_add_pPr().get_or_add_numPr()
            num_pr.get_or_add_ilvl().val = 0
            num_pr.get_or_add_numId().val = self.doc.styles[style_name].element.pPr.numPr.numId.val
            return
        if level not in self.active:
            self.active[level] = self._new_list(style_name, start)
        num_pr = paragraph._p.get_or_add_pPr().get_or_add_numPr()
        num_pr.get_or_add_ilvl().val = 0
        num_pr.get_or_add_numId().val = self.active[level]


def _col_weights(rows: list[list[str]]) -> list[int]:
    return [min(max(max(len(plain(r[c])) for r in rows), 4), 40) for c in range(len(rows[0]))]


def _add_word_table(doc, block: Block, usable_width: int, warn) -> None:
    rows = block.rows
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = doc.styles["Light Grid Accent 1"]
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    look = table._tbl.tblPr.find(qn("w:tblLook"))
    if look is not None:  # emphasise the header row only (no first-column / vertical banding)
        look.set(qn("w:val"), "0420")
        look.set(qn("w:firstColumn"), "0")
        look.set(qn("w:noVBand"), "1")
    weights = _col_weights(rows)
    widths = [int(usable_width * w / sum(weights)) for w in weights]
    align = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT}
    for c_i, column in enumerate(table.columns):
        column.width = widths[c_i]
    for r_i, row in enumerate(rows):
        for c_i, value in enumerate(row):
            cell = table.cell(r_i, c_i)
            cell.width = widths[c_i]
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.alignment = align[block.aligns[c_i]]
            _add_runs(p, value, warn, block.line + r_i, bold=(r_i == 0), size=Pt(10), font=FONT)
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)
    doc.add_paragraph()  # breathing space after the table


def _add_rule(doc) -> None:
    p = doc.add_paragraph()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for key, val in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "BFBFBF")):
        bottom.set(qn(key), val)
    borders.append(bottom)
    p._p.get_or_add_pPr().append(borders)


def build_docx(src: Path, dst: Path, warn) -> str:
    lines = src.read_text(encoding="utf-8-sig").splitlines()
    blocks = parse_blocks(lines, 1, warn)
    doc = _new_document()
    section = doc.sections[0]
    usable = section.page_width - section.left_margin - section.right_margin

    titles = [b for b in blocks if b.kind == "heading" and b.level == 1]
    if not titles:
        warn(1, "no '# Title' line; the file name is used as the document title")
    else:
        if blocks[0] is not titles[0]:
            warn(blocks[0].line, "content before the '# Title' line")
        for extra in titles[1:]:
            warn(extra.line, "more than one '# Title'; extra ones are rendered as Heading 1")
    title = plain(titles[0].text) if titles else src.name[: -len(".docx.md")]

    numbering = _ListNumbering(doc)
    counts = {"heading": 0, "paragraph": 0, "list item": 0, "table": 0}
    for b in blocks:
        if b.kind != "item":
            numbering.reset()
        if b.kind == "heading":
            if titles and b is titles[0]:
                style = "Title"
            else:
                if b.level >= 4:
                    warn(b.line, f"'{'#' * b.level}' heading is outside CANON (use ## or ###); rendered as Heading 3")
                style = {1: "Heading 1", 2: "Heading 1", 3: "Heading 2"}.get(b.level, "Heading 3")
                counts["heading"] += 1
            _add_runs(doc.add_paragraph(style=style), b.text, warn, b.line)
        elif b.kind == "para":
            _add_runs(doc.add_paragraph(), b.text, warn, b.line)
            counts["paragraph"] += 1
        elif b.kind == "item":
            if b.level > 2:
                warn(b.line, "list nested deeper than 3 levels; flattened to level 3")
            level = min(b.level, 2)
            style = ("List Number" if b.ordered else "List Bullet") + ("" if level == 0 else f" {level + 1}")
            p = doc.add_paragraph(style=style)
            _add_runs(p, b.text, warn, b.line)
            numbering.item(p, level, b.ordered, style, b.number)
            counts["list item"] += 1
        elif b.kind == "table":
            _add_word_table(doc, b, usable, warn)
            counts["table"] += 1
        elif b.kind == "quote":
            _add_runs(doc.add_paragraph(style="Intense Quote"), b.text, warn, b.line)
            counts["paragraph"] += 1
        elif b.kind == "hr":
            _add_rule(doc)

    set_core_properties(doc.core_properties, title)
    dst.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(dst))
    return ", ".join(f"{n} {k}{'s' if n != 1 else ''}" for k, n in counts.items() if n) or "empty"


# --------------------------------------------------------------------------- #
# PowerPoint (*.pptx.md), 16:9
# --------------------------------------------------------------------------- #
SLIDE_W, SLIDE_H = Emu(12192000), Emu(6858000)  # 13.333 in x 7.5 in
CONTENT_LEFT, CONTENT_TOP = Inches(0.7), Inches(1.65)
CONTENT_W = SLIDE_W - 2 * CONTENT_LEFT
CONTENT_BOTTOM = SLIDE_H - Inches(0.65)
_NOTES = re.compile(r"^\**Notes:\**\s*(.*)$")


def _widescreen(prs) -> None:
    """Switch to 16:9 and stretch master/layout placeholders that have explicit positions."""
    factor = SLIDE_W / prs.slide_width
    prs.slide_width, prs.slide_height = SLIDE_W, SLIDE_H
    shapes = list(prs.slide_master.shapes)
    for layout in prs.slide_layouts:
        shapes.extend(layout.shapes)
    for shape in shapes:
        if getattr(shape._element, "xfrm", None) is not None:
            shape.left, shape.width = int(shape.left * factor), int(shape.width * factor)


def _split_slides(lines: list[str]) -> list[tuple[int, list[str]]]:
    chunks: list[tuple[int, list[str]]] = []
    current: list[str] = []
    start = 1
    for no, line in enumerate(lines, 1):
        if line.strip() == "---":
            chunks.append((start, current))
            current, start = [], no + 1
        else:
            current.append(line)
    chunks.append((start, current))
    return [(s, c) for s, c in chunks if any(x.strip() for x in c)]


def _parse_slide(start: int, lines: list[str], warn):
    first = next(i for i, x in enumerate(lines) if x.strip())
    m = re.match(r"^#\s+(.*?)\s*#*\s*$", lines[first].strip())
    if m:
        title, body_start = m.group(1), first + 1
    else:
        warn(start + first, "slide does not start with '# Slide title'")
        title, body_start = "", first
    body: list[str] = []
    notes: list[str] = []
    in_notes = False
    for j in range(body_start, len(lines)):
        nm = _NOTES.match(lines[j].strip())
        if not in_notes and nm:
            in_notes = True
            if lines[j].strip() != "Notes:":
                warn(start + j, "speaker notes marker should be a line reading exactly 'Notes:'")
                if nm.group(1):
                    notes.append(nm.group(1))
            continue
        (notes if in_notes else body).append(lines[j])
    return title, body, start + body_start, "\n".join(notes).strip()


def _no_bullet(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_pr.set("marL", "0")
    p_pr.set("indent", "0")
    p_pr.append(p_pr.makeelement(qn("a:buNone"), {}))


def _bullet_char(paragraph, level: int) -> None:
    """Explicit bullet for text boxes, which (unlike body placeholders) have none by default."""
    p_pr = paragraph._p.get_or_add_pPr()
    p_pr.set("marL", str(int(Inches(0.3 + 0.35 * level))))
    p_pr.set("indent", str(int(-Inches(0.25))))
    p_pr.append(p_pr.makeelement(qn("a:buFont"), {"typeface": "Arial"}))
    p_pr.append(p_pr.makeelement(qn("a:buChar"), {"char": "\u2022" if level % 2 == 0 else "\u2013"}))


def _auto_number(paragraph, start: int) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    attrs = {"type": "arabicPeriod"}
    if start != 1:
        attrs["startAt"] = str(start)
    p_pr.append(p_pr.makeelement(qn("a:buAutoNum"), attrs))


def _pptx_runs(paragraph, text: str, size: int, warn, line: int, *, bold=False, color=None) -> None:
    issues: list[str] = []
    for chunk in parse_inline(text, issues):
        run = paragraph.add_run()
        run.text = chunk.text.replace("\n", "\v")
        run.font.size = PptxPt(size)
        if chunk.bold or bold:
            run.font.bold = True
        if chunk.italic:
            run.font.italic = True
        if chunk.code:
            run.font.name = "Consolas"
        if chunk.url:
            run.hyperlink.address = chunk.url
        if color is not None:
            run.font.color.rgb = PptxRGB(*color)
    for msg in issues:
        warn(line, msg)


def _fill_text(text_frame, blocks: list[Block], warn, *, bullets=True, align=None, sizes=None,
               explicit_bullets=False) -> None:
    n = len(blocks)
    base = 24 if n <= 5 else 22 if n <= 7 else 20 if n <= 9 else 18
    if sum(len(b.text) for b in blocks) > 650:
        base -= 2
    sizes = sizes or [base, base - 4, base - 6, base - 6, base - 6]
    text_frame.clear()
    text_frame.word_wrap = True
    run_start: dict[int, int] = {}  # nesting level -> startAt of the open numbered run
    for k, b in enumerate(blocks):
        p = text_frame.paragraphs[0] if k == 0 else text_frame.add_paragraph()
        level = min(b.level, 4) if b.kind == "item" else 0
        p.space_after = PptxPt(6)
        if align is not None:
            p.alignment = align
        if b.kind == "item" and b.ordered:
            for lv in [x for x in run_start if x > level]:
                del run_start[lv]
        else:
            for lv in [x for x in run_start if x >= level]:
                del run_start[lv]
        if b.kind == "item" and bullets:
            p.level = level
            if b.ordered:
                _auto_number(p, run_start.setdefault(level, b.number))
            elif explicit_bullets:
                _bullet_char(p, level)
        else:
            _no_bullet(p)
        _pptx_runs(p, b.text, sizes[min(level, len(sizes) - 1)], warn, b.line, bold=(b.kind == "heading"))


def _style_title(shape, text: str, warn, line: int, *, size: int, align) -> None:
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    _pptx_runs(p, text, size, warn, line, bold=True, color=BRAND)


def _remove_shape(shape) -> None:
    el = shape._element
    el.getparent().remove(el)


def _add_box(slide, left, top, width, height, text="", *, fill=None, size=10, color=GREY, bold=False, align=PP_ALIGN.LEFT):
    if fill is not None:
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
        shape.fill.solid()
        shape.fill.fore_color.rgb = PptxRGB(*fill)
        shape.line.fill.background()
        shape.shadow.inherit = False
    else:
        shape = slide.shapes.add_textbox(left, top, width, height)
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.1)
    if text:
        p = tf.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = text
        run.font.size = PptxPt(size)
        run.font.bold = bold
        run.font.color.rgb = PptxRGB(*color)
    return shape


def _add_slide_table(slide, block: Block, top, warn):
    rows = block.rows
    n_rows, n_cols = len(rows), len(rows[0])
    size = 16 if n_rows <= 5 and n_cols <= 4 else 14 if n_rows <= 8 and n_cols <= 6 else 12
    row_h = Inches({16: 0.5, 14: 0.42, 12: 0.36}[size])
    shape = slide.shapes.add_table(n_rows, n_cols, CONTENT_LEFT, top, CONTENT_W, row_h * n_rows)
    table = shape.table
    weights = _col_weights(rows)
    widths = [int(CONTENT_W * w / sum(weights)) for w in weights]
    widths[-1] = CONTENT_W - sum(widths[:-1])
    for c_i, w in enumerate(widths):
        table.columns[c_i].width = w
    align = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
    for r_i, row in enumerate(rows):
        table.rows[r_i].height = row_h
        for c_i, value in enumerate(row):
            cell = table.cell(r_i, c_i)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = align[block.aligns[c_i]]
            _pptx_runs(p, value, size, warn, block.line + r_i, bold=(r_i == 0))
    if top + row_h * n_rows > CONTENT_BOTTOM:
        warn(block.line, "table may overflow the slide; consider fewer rows or shorter cells")
    return shape


def build_pptx(src: Path, dst: Path, warn) -> str:
    lines = src.read_text(encoding="utf-8-sig").splitlines()
    prs = Presentation()
    _widescreen(prs)
    slides = _split_slides(lines)
    if not slides:
        raise ValueError("no slides found")
    deck_title = ""
    with_notes = 0
    for index, (start, slide_lines) in enumerate(slides):
        title, body, body_line, notes = _parse_slide(start, slide_lines, warn)
        deck_title = deck_title or plain(title)
        blocks = parse_blocks(body, body_line, warn, keep_lines=True)
        tables = [b for b in blocks if b.kind == "table"]
        texts = [b for b in blocks if b.kind not in ("table", "hr")]
        items = [b for b in texts if b.kind == "item"]
        if len(items) > 6:
            warn(start, f"slide {index + 1} has {len(items)} bullets (CANON max 6)")
        if len(tables) > 1:
            warn(tables[1].line, f"slide {index + 1} has {len(tables)} tables (CANON: one table per slide)")
        for t in tables:
            if len(t.rows) - 1 > 7:
                warn(t.line, f"slide {index + 1} table has {len(t.rows) - 1} data rows (CANON max 7)")
        if tables and texts and index > 0:
            warn(start, f"slide {index + 1} mixes text and a table (CANON: bullets or one table)")
        if index > 0:
            for b in texts:
                if b.kind != "item":
                    warn(b.line, f"slide {index + 1}: {b.kind} text outside a bullet list; rendered without a bullet")

        if index == 0:
            slide = prs.slides.add_slide(prs.slide_layouts[0])  # Title Slide
            _style_title(slide.shapes.title, title, warn, start, size=40, align=PP_ALIGN.CENTER)
            subtitle = slide.placeholders[1]
            if texts:
                _fill_text(subtitle.text_frame, texts, warn, bullets=False, align=PP_ALIGN.CENTER,
                           sizes=[20, 18, 16, 16, 16])
            else:
                _remove_shape(subtitle)
            top = Inches(5.2)
            for t in tables:
                top += _add_slide_table(slide, t, top, warn).height + Inches(0.2)
            _add_box(slide, 0, SLIDE_H - Inches(0.55), SLIDE_W, Inches(0.55), "Caldova",
                     fill=BRAND, size=14, color=(0xFF, 0xFF, 0xFF), bold=True)
        else:
            text_only = bool(texts) and not tables
            slide = prs.slides.add_slide(prs.slide_layouts[1 if text_only else 5])
            _style_title(slide.shapes.title, title, warn, start, size=30, align=PP_ALIGN.LEFT)
            top = CONTENT_TOP
            if text_only:
                _fill_text(slide.placeholders[1].text_frame, texts, warn)
            elif texts:
                height = Inches(0.45) * len(texts) + Inches(0.2)
                box = slide.shapes.add_textbox(CONTENT_LEFT, top, CONTENT_W, height)
                _fill_text(box.text_frame, texts, warn, sizes=[18, 16, 14, 14, 14], explicit_bullets=True)
                top += height
            for t in tables:
                top += _add_slide_table(slide, t, top, warn).height + Inches(0.2)
            _add_box(slide, 0, 0, SLIDE_W, Inches(0.12), fill=BRAND)
            _add_box(slide, CONTENT_LEFT, SLIDE_H - Inches(0.5), Inches(6), Inches(0.35), "Caldova")
            _add_box(slide, SLIDE_W - CONTENT_LEFT - Inches(1), SLIDE_H - Inches(0.5), Inches(1), Inches(0.35),
                     str(index + 1), align=PP_ALIGN.RIGHT)
        if notes:
            slide.notes_slide.notes_text_frame.text = "\n".join(plain(x) if x.strip() else "" for x in notes.split("\n"))
            with_notes += 1

    set_core_properties(prs.core_properties, deck_title or src.name[: -len(".pptx.md")])
    dst.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(dst))
    return f"{len(slides)} slides, {with_notes} with notes"


# --------------------------------------------------------------------------- #
# Excel (*.xlsx/ folder of NN-Sheet Name.csv)
# --------------------------------------------------------------------------- #
_NUMBER = re.compile(
    r"^(?P<cur>[€$£])?(?P<sign>[-+])?(?P<cur2>[€$£])?"
    r"(?P<int>\d{1,3}(?:,\d{3})+|\d+)(?P<frac>\.\d+)?(?P<pct>%)?$"
)
_ID_TOKENS = {"id", "ids", "code", "ref", "reference", "sku", "phone", "zip", "postcode", "iban", "vat"}
_ID_LAST_TOKENS = {"no", "nr", "num", "number"}
_DATE_TOKENS = {"date", "dated", "until", "month", "year", "fy", "period", "quarter", "timestamp"}


def _text_column(header: str) -> bool:
    """IDs and dates stay text, judged from the column header."""
    if "#" in header:
        return True
    tokens = [t.lower() for t in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", header)]
    if not tokens:
        return False
    return bool(set(tokens) & (_ID_TOKENS | _DATE_TOKENS)) or tokens[-1] in _ID_LAST_TOKENS


def coerce_cell(raw: str, text_column: bool):
    """Return (value, number_format). Numeric-looking cells become numbers; IDs/dates stay text."""
    value = raw.strip()
    if not value:
        return None, None
    if text_column:
        return raw, None
    m = _NUMBER.match(value.replace(" ", "") if value[0] in "€$£" else value)
    if not m or (m.group("cur") and m.group("cur2")) or (m.group("pct") and (m.group("cur") or m.group("cur2"))):
        return raw, None
    digits = m.group("int").replace(",", "")
    if len(digits) > 1 and digits.startswith("0"):  # leading zeros => identifier
        return raw, None
    if len(digits) + len((m.group("frac") or "")[1:]) > 15:  # beyond Excel precision
        return raw, None
    frac = m.group("frac") or ""
    number: float | int = float(digits + frac) if frac else int(digits)
    if m.group("sign") == "-":
        number = -number
    decimals = len(frac) - 1 if frac else 0
    cur = m.group("cur") or m.group("cur2")
    if m.group("pct"):
        return number / 100, "0%" if not decimals else "0." + "0" * decimals + "%"
    if cur:
        return number, f'"{cur}"#,##0' + ("." + "0" * decimals if decimals else "")
    if "," in m.group("int") or (isinstance(number, int) and abs(number) >= 1000):
        return number, "#,##0" + ("." + "0" * decimals if decimals else "")
    return number, None


def _display_width(value, fmt) -> int:
    if isinstance(value, (int, float)):
        if fmt and "%" in fmt:
            return len(f"{value * 100:.2f}") + 1
        return len(f"{value:,}") + (1 if fmt and fmt.startswith('"') else 0)
    return max((len(part) for part in str(value).split("\n")), default=0)


def build_xlsx(src_dir: Path, dst: Path, warn) -> str:
    entries = []
    for path in sorted(src_dir.iterdir()):
        if path.name.startswith("."):
            continue
        if path.suffix.lower() != ".csv":
            warn(0, f"ignored non-CSV file in workbook folder: {path.name}")
            continue
        m = re.match(r"^(\d+)-(.+)$", path.stem)
        if m:
            entries.append(((0, int(m.group(1)), path.stem), m.group(2).strip(), path))
        else:
            warn(0, f"{path.name}: CSV name should be 'NN-Sheet Name.csv'; sheet placed last")
            entries.append(((1, 0, path.stem), path.stem, path))
    if not entries:
        raise ValueError("workbook folder contains no CSV files")

    wb = Workbook()
    wb.remove(wb.active)
    header_font = Font(bold=True, color="1F1F1F")
    header_fill = PatternFill("solid", fgColor="DDEBF7")
    header_border = Border(bottom=Side(style="thin", color="8EA9DB"))
    used_names: set[str] = set()
    details = []
    for _, sheet_name, path in sorted(entries, key=lambda e: e[0]):
        clean = re.sub(r"[\[\]:*?/\\]", "-", sheet_name)[:31] or "Sheet"
        if clean != sheet_name:
            warn(0, f"sheet name '{sheet_name}' adjusted to '{clean}' (Excel limits)")
        base, n = clean, 2
        while clean.lower() in used_names:
            clean = f"{base[:27]} ({n})"
            n += 1
        used_names.add(clean.lower())
        ws = wb.create_sheet(title=clean)

        with path.open(newline="", encoding="utf-8-sig") as fh:
            rows = [r for r in csv.reader(fh)]
        while rows and not any(c.strip() for c in rows[-1]):
            rows.pop()
        if not rows:
            warn(0, f"{path.name} is empty")
            details.append(f"{clean} [0 rows]")
            continue
        headers = rows[0]
        text_cols = [_text_column(h) for h in headers]
        widths: dict[int, int] = {}
        for r_i, row in enumerate(rows, 1):
            if r_i > 1 and len(row) != len(headers):
                warn(0, f"{path.name} row {r_i} has {len(row)} cells, header has {len(headers)}")
            for c_i, raw in enumerate(row, 1):
                cell = ws.cell(row=r_i, column=c_i)
                if r_i == 1:
                    value, fmt = raw.strip(), None
                    cell.font, cell.fill, cell.border = header_font, header_fill, header_border
                    cell.alignment = Alignment(vertical="center")
                else:
                    value, fmt = coerce_cell(raw, text_cols[c_i - 1] if c_i <= len(text_cols) else False)
                cell.value = value
                if isinstance(value, str) and value.startswith("="):
                    cell.data_type = "s"  # never let CSV text become a formula
                if fmt:
                    cell.number_format = fmt
                width = _display_width(value, fmt) if value is not None else 0
                if width > 60:
                    cell.alignment = Alignment(wrap_text=True, vertical="top")
                widths[c_i] = max(widths.get(c_i, 0), width)
        for c_i, width in widths.items():
            ws.column_dimensions[get_column_letter(c_i)].width = min(max(width + 2, 8), 62)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        n_rows = len(rows) - 1
        details.append(f"{clean} [{n_rows} row{'s' if n_rows != 1 else ''}]")

    wb.properties.title = dst.stem
    wb.properties.creator = AUTHOR
    wb.properties.lastModifiedBy = AUTHOR
    dst.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(dst))
    return f"{len(details)} sheets: " + ", ".join(details)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _show(path: Path) -> str:
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def _discover(src: Path, out: Path):
    jobs, skipped = [], []
    for path in sorted(src.rglob("*")):
        rel = path.relative_to(src)
        if any(part.startswith(".") for part in rel.parts):
            continue
        if any(parent.name.endswith(".xlsx") for parent in rel.parents if parent != Path(".")):
            continue  # inside a workbook folder; handled with the folder
        if path.is_dir():
            if path.name.endswith(".xlsx"):
                jobs.append(("xlsx", path, out / rel))
            continue
        name = path.name
        if name.endswith(".docx.md"):
            jobs.append(("docx", path, out / rel.parent / name[:-3]))
        elif name.endswith(".pptx.md"):
            jobs.append(("pptx", path, out / rel.parent / name[:-3]))
        elif path.suffix.lower() in OFFICE_SUFFIXES:
            jobs.append(("copy", path, out / rel))
        else:
            skipped.append(rel)
    return jobs, skipped


def _clean(out: Path, src: Path) -> int:
    protected = {Path("/"), Path.home().resolve(), ROOT}
    if out in protected or src == out or out in src.parents:
        raise SystemExit(f"Refusing to --clean {out}: it is not a dedicated build folder.")
    removed = 0
    if out.is_dir():
        for path in sorted(out.rglob("*"), reverse=True):
            if path.is_file() and path.suffix.lower() in OFFICE_SUFFIXES:
                path.unlink()
                removed += 1
            elif path.is_dir() and not any(path.iterdir()):
                path.rmdir()
    return removed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Convert content/sharepoint/** (Markdown + CSV) into Word, PowerPoint and Excel files "
        "under build/office/<site-folder>/, following CANON §11.",
    )
    ap.add_argument("--src", type=Path, default=ROOT / "content" / "sharepoint",
                    help="source root with one folder per site (default: content/sharepoint)")
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "office",
                    help="output root (default: build/office)")
    ap.add_argument("--clean", action="store_true",
                    help="first delete previously built .docx/.pptx/.xlsx/.pdf files under --out")
    ap.add_argument("--strict", action="store_true",
                    help="exit with status 1 if any convention warning is reported")
    args = ap.parse_args(argv)
    src, out = args.src.resolve(), args.out.resolve()
    if not src.is_dir():
        print(f"error: source folder not found: {_show(src)}", file=sys.stderr)
        return 2

    print(f"Building Office files: {_show(src)} -> {_show(out)}")
    if args.clean:
        print(f"  cleaned {_clean(out, src)} previously built file(s)")
    jobs, skipped = _discover(src, out)
    built: dict[str, int] = {}
    n_warn = n_err = 0
    for kind, path, dst in jobs:
        rel = path.relative_to(src)
        messages: list[str] = []

        def warn(line: int, msg: str) -> None:
            messages.append(f"line {line}: {msg}" if line else msg)

        if len(rel.parts) == 1:
            warn(0, "file is not inside a site folder; it will not be uploaded by seed_m365.py")
        try:
            if kind == "docx":
                summary = build_docx(path, dst, warn)
            elif kind == "pptx":
                summary = build_pptx(path, dst, warn)
            elif kind == "xlsx":
                summary = build_xlsx(path, dst, warn)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, dst)
                summary = "copied as-is"
        except Exception as exc:  # report and keep building the rest
            n_err += 1
            print(f"  FAIL  {rel}: {type(exc).__name__}: {exc}")
            continue
        built[kind] = built.get(kind, 0) + 1
        print(f"  {kind:<5} {_show(dst)}  ({summary})")
        for msg in messages:
            print(f"        ! {msg}")
        n_warn += len(messages)
    for rel in skipped:
        print(f"  skip  {rel} (not a .docx.md, .pptx.md, .xlsx/ folder or Office file)")

    total = sum(built.values())
    kinds = ", ".join(f"{n} {k}" for k, n in built.items()) or "nothing"
    print(f"Built {total} file(s) ({kinds}); {n_warn} warning(s), {n_err} error(s).")
    if n_err or (args.strict and n_warn):
        return 1
    return 0 if total else 1


if __name__ == "__main__":
    sys.exit(main())
