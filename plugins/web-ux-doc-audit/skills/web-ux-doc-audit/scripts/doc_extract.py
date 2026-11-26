#!/usr/bin/env python3
"""Read-only extraction of documentation into the results folder.

  doc_extract.py FILE --out DIR [--dpi 110] [--no-render]

PDF  -> DIR/text.md (=== Strona N ===), DIR/pages/page-NNN.png, index.json (chars per page)
DOCX -> DIR/text.md (headings as #, tables as Markdown), DIR/media/*
XLSX -> DIR/sheets/<sheet>.md (cell refs in the first column)
CSV  -> DIR/sheets/<name>.md
PNG/JPG/WEBP/GIF -> copied to DIR, size recorded
The source file is only opened for reading.
"""
import argparse
import csv
import json
import os
import re
import shutil
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def safe(name):
    return re.sub(r"[^\w\-. ]+", "_", name).strip()[:80] or "x"


def md_table(rows):
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    rows = [[(c or "").replace("|", "\\|").replace("\n", " ") for c in r] + [""] * (width - len(r)) for r in rows]
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
    lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(lines)


def do_pdf(path, outdir, dpi, render):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(path)
    pages, parts = [], []
    if render:
        os.makedirs(os.path.join(outdir, "pages"), exist_ok=True)
    for i, page in enumerate(doc, 1):
        text = page.get_text("text")
        parts.append(f"=== Strona {i} ===\n{text.strip()}\n")
        entry = {"page": i, "text_chars": len(text.strip()), "images": len(page.get_images())}
        if render:
            png = os.path.join(outdir, "pages", f"page-{i:03d}.png")
            page.get_pixmap(dpi=dpi).save(png)
            entry["png"] = os.path.relpath(png, outdir).replace("\\", "/")
        pages.append(entry)
    with open(os.path.join(outdir, "text.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    scanned = [p["page"] for p in pages if p["text_chars"] == 0]
    return {"type": "pdf", "pages": len(pages), "page_index": pages, "pages_without_text": scanned,
            "metadata": {k: v for k, v in (doc.metadata or {}).items() if v}}


def do_docx(path, outdir):
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(W + "body")
    lines = []

    def para_text(p):
        return "".join(t.text or "" for t in p.iter(W + "t"))

    for el in body:
        if el.tag == W + "p":
            txt = para_text(el).strip()
            if not txt:
                continue
            style = el.find(f"{W}pPr/{W}pStyle")
            sval = style.get(W + "val") if style is not None else ""
            m = re.search(r"(?:Heading|Nagwek|Nagłówek)\s*(\d)", sval or "", re.I)
            if m:
                lines.append("#" * int(m.group(1)) + " " + txt)
            elif el.find(f"{W}pPr/{W}numPr") is not None:
                lines.append("- " + txt)
            else:
                lines.append(txt)
            lines.append("")
        elif el.tag == W + "tbl":
            rows = [[" ".join(para_text(p) for p in tc.iter(W + "p")).strip() for tc in tr.iter(W + "tc")]
                    for tr in el.iter(W + "tr")]
            lines.append(md_table(rows))
            lines.append("")
    with open(os.path.join(outdir, "text.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    media = [n for n in z.namelist() if n.startswith("word/media/")]
    if media:
        os.makedirs(os.path.join(outdir, "media"), exist_ok=True)
        for n in media:
            with open(os.path.join(outdir, "media", safe(os.path.basename(n))), "wb") as f:
                f.write(z.read(n))
    return {"type": "docx", "paragraphs": sum(1 for l in lines if l), "media": len(media)}


def col_letter(idx):
    s = ""
    idx += 1
    while idx:
        idx, r = divmod(idx - 1, 26)
        s = chr(65 + r) + s
    return s


def col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def do_xlsx(path, outdir):
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(S + "si"):
            shared.append("".join(t.text or "" for t in si.iter(S + "t")))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels}
    os.makedirs(os.path.join(outdir, "sheets"), exist_ok=True)
    sheets = []
    for sh in wb.iter(S + "sheet"):
        name = sh.get("name")
        t = target[sh.get(R + "id")].lstrip("/")
        t = t if t.startswith("xl/") else "xl/" + t
        root = ET.fromstring(z.read(t))
        grid = {}
        maxc = 0
        for row in root.iter(S + "row"):
            rnum = int(row.get("r"))
            for c in row.iter(S + "c"):
                ref = c.get("r")
                ci = col_index(ref)
                v = c.find(S + "v")
                typ = c.get("t")
                if typ == "s" and v is not None:
                    val = shared[int(v.text)]
                elif typ == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(S + "t"))
                else:
                    val = v.text if v is not None else ""
                if val:
                    grid.setdefault(rnum, {})[ci] = val
                    maxc = max(maxc, ci)
        rows = [["#"] + [col_letter(i) for i in range(maxc + 1)]]
        for rnum in sorted(grid):
            rows.append([str(rnum)] + [grid[rnum].get(i, "") for i in range(maxc + 1)])
        fn = os.path.join(outdir, "sheets", safe(name) + ".md")
        with open(fn, "w", encoding="utf-8") as f:
            f.write(f"# Arkusz: {name}\n\n" + md_table(rows) + "\n")
        sheets.append({"sheet": name, "rows": len(rows) - 1, "file": os.path.relpath(fn, outdir).replace("\\", "/")})
    return {"type": "xlsx", "sheets": sheets}


def do_csv(path, outdir):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1250", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(text.splitlines(), dialect))
    rows = [["wiersz"] + rows[0]] + [[str(i)] + r for i, r in enumerate(rows[1:], 2)] if rows else rows
    os.makedirs(os.path.join(outdir, "sheets"), exist_ok=True)
    fn = os.path.join(outdir, "sheets", safe(os.path.splitext(os.path.basename(path))[0]) + ".md")
    with open(fn, "w", encoding="utf-8") as f:
        f.write(md_table(rows) + "\n")
    return {"type": "csv", "encoding": enc, "rows": max(0, len(rows) - 1), "file": os.path.relpath(fn, outdir).replace("\\", "/")}


def do_image(path, outdir):
    from PIL import Image
    dst = os.path.join(outdir, safe(os.path.basename(path)))
    shutil.copyfile(path, dst)
    with Image.open(dst) as im:
        w, h = im.size
    return {"type": "image", "file": os.path.basename(dst), "width": w, "height": h}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--dpi", type=int, default=110)
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(a.file):
        print(json.dumps({"ok": False, "error": f"file not found: {a.file}"}))
        sys.exit(1)
    os.makedirs(a.out, exist_ok=True)
    ext = os.path.splitext(a.file)[1].lower()
    try:
        if ext == ".pdf":
            res = do_pdf(a.file, a.out, a.dpi, not a.no_render)
        elif ext == ".docx":
            res = do_docx(a.file, a.out)
        elif ext in (".xlsx", ".xlsm"):
            res = do_xlsx(a.file, a.out)
        elif ext in (".csv", ".tsv"):
            res = do_csv(a.file, a.out)
        elif ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"):
            res = do_image(a.file, a.out)
        elif ext in (".doc", ".xls", ".ppt"):
            res = {"ok": False, "error": f"legacy binary format {ext}",
                   "fix": "Ask the user for .docx/.xlsx/.pdf export — do not convert the original in place."}
            print(json.dumps(res, ensure_ascii=False, indent=2))
            sys.exit(2)
        else:
            res = {"ok": False, "error": f"unsupported extension {ext}"}
            print(json.dumps(res, ensure_ascii=False, indent=2))
            sys.exit(2)
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        sys.exit(1)
    res.update({"ok": True, "source": os.path.abspath(a.file), "out": os.path.abspath(a.out)})
    with open(os.path.join(a.out, "index.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
