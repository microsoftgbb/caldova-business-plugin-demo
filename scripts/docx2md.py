import sys, zipfile, re
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def load_rels(z):
    rels = {}
    root = ET.fromstring(z.read("word/_rels/document.xml.rels"))
    for r in root.iter(PR + "Relationship"):
        rels[r.get("Id")] = (r.get("Target"), r.get("TargetMode"))
    return rels


def load_styles(z):
    names = {}
    try:
        root = ET.fromstring(z.read("word/styles.xml"))
    except KeyError:
        return names
    for s in root.iter(W + "style"):
        sid = s.get(W + "styleId")
        n = s.find(W + "name")
        names[sid] = n.get(W + "val") if n is not None else sid
    return names


def run_text(el, rels):
    out = []
    for node in el.iter():
        tag = node.tag
        if tag == W + "t":
            out.append(node.text or "")
        elif tag == W + "tab":
            out.append("\t")
        elif tag in (W + "br", W + "cr"):
            out.append("\n")
        elif tag == A + "blip":
            rid = node.get(R + "embed")
            tgt = rels.get(rid, ("?", None))[0]
            out.append(f" [IMAGE: {tgt.split('/')[-1]}] ")
    return "".join(out)


def para_text(p, rels):
    parts = []
    for child in p:
        if child.tag == W + "hyperlink":
            txt = run_text(child, rels)
            rid = child.get(R + "id")
            url = rels.get(rid, (None, None))[0] if rid else None
            anchor = child.get(W + "anchor")
            if url:
                parts.append(f"[{txt}]({url})")
            elif anchor:
                parts.append(f"[{txt}](#{anchor})")
            else:
                parts.append(txt)
        elif child.tag in (W + "r", W + "ins", W + "smartTag", W + "sdt", W + "fldSimple"):
            parts.append(run_text(child, rels))
    return "".join(parts)


def para_prefix(p, styles):
    ppr = p.find(W + "pPr")
    if ppr is None:
        return ""
    ps = ppr.find(W + "pStyle")
    sname = styles.get(ps.get(W + "val"), ps.get(W + "val")) if ps is not None else ""
    m = re.match(r"(?i)heading\s*(\d)", sname or "")
    if m:
        return "#" * (int(m.group(1)) + 1) + " "
    if (sname or "").lower() == "title":
        return "# "
    num = ppr.find(W + "numPr")
    if num is not None:
        lvl = num.find(W + "ilvl")
        level = int(lvl.get(W + "val")) if lvl is not None else 0
        return "  " * level + "- "
    if sname and "list" in sname.lower():
        return "- "
    return ""


def table_md(tbl, rels, styles):
    rows = []
    for tr in tbl.findall(W + "tr"):
        cells = []
        for tc in tr.findall(W + "tc"):
            texts = []
            for p in tc.iter(W + "p"):
                t = para_text(p, rels).strip()
                if t:
                    texts.append(para_prefix(p, styles).strip(" #") + (" " if para_prefix(p, styles) else "") + t if para_prefix(p, styles).startswith("-") else t)
            cells.append(" <br> ".join(texts).replace("|", "\\|"))
        rows.append(cells)
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
    for r in rows[1:]:
        lines.append("| " + " | ".join(r) + " |")
    return "\n".join(lines)


def comments(z):
    try:
        root = ET.fromstring(z.read("word/comments.xml"))
    except KeyError:
        return []
    out = []
    for c in root.iter(W + "comment"):
        txt = " ".join("".join(t.text or "" for t in p.iter(W + "t")) for p in c.iter(W + "p"))
        out.append(f"- ({c.get(W + 'author')}) {txt}")
    return out


def main(path):
    z = zipfile.ZipFile(path)
    rels = load_rels(z)
    styles = load_styles(z)
    body = ET.fromstring(z.read("word/document.xml")).find(W + "body")
    out = []
    for el in body:
        if el.tag == W + "p":
            t = para_text(el, rels)
            if t.strip():
                out.append(para_prefix(el, styles) + t.rstrip())
        elif el.tag == W + "tbl":
            out.append("\n" + table_md(el, rels, styles) + "\n")
        elif el.tag == W + "sdt":
            content = el.find(W + "sdtContent")
            if content is not None:
                for p in content.iter(W + "p"):
                    t = para_text(p, rels)
                    if t.strip():
                        out.append(para_prefix(p, styles) + t.rstrip())
    cm = comments(z)
    if cm:
        out.append("\n## [Document comments]\n" + "\n".join(cm))
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1])
