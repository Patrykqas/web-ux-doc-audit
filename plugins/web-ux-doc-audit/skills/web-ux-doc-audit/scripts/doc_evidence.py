#!/usr/bin/env python3
"""Make "how it should be" evidence images from documentation (read-only on sources).

  doc_evidence.py pdf-page --pdf FILE --page N --out PNG [--rect x0,y0,x1,y1] [--search "phrase"] [--crop] [--dpi 130]
  doc_evidence.py crop     --image FILE --out PNG [--rect x0,y0,x1,y1] [--mark x0,y0,x1,y1]
  doc_evidence.py text-card --text "..." --source "file, page/section" --out PNG [--title "..."]

pdf-page: --rect is in PDF points (as in page.get_text('words')); --search outlines every hit.
          --crop cuts the image to the marked area (+ margin) instead of the whole page.
crop:     --rect cuts (pixels); --mark draws a red outline (pixels in the original image).
"""
import argparse
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
import textwrap

RED = (225, 29, 72)


def box(s):
    return tuple(float(v) for v in s.split(","))


def font(size, bold=False):
    from PIL import ImageFont
    names = ["segoeuib.ttf" if bold else "segoeui.ttf", "arialbd.ttf" if bold else "arial.ttf",
             "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"]
    for n in names:
        for d in ("C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu", "/Library/Fonts", ""):
            try:
                return ImageFont.truetype(os.path.join(d, n) if d else n, size)
            except OSError:
                continue
    return ImageFont.load_default()


def pdf_page(a):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(a.pdf)
    if not 1 <= a.page <= len(doc):
        raise ValueError(f"page {a.page} out of range 1..{len(doc)}")
    page = doc[a.page - 1]
    rects = []
    if a.search:
        rects += list(page.search_for(a.search))
    if a.rect:
        rects.append(fitz.Rect(*box(a.rect)))
    scale = a.dpi / 72
    pix = page.get_pixmap(dpi=a.dpi)
    from PIL import Image, ImageDraw
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    dr = ImageDraw.Draw(im)
    for r in rects:
        dr.rectangle([r.x0 * scale - 4, r.y0 * scale - 4, r.x1 * scale + 4, r.y1 * scale + 4], outline=RED, width=4)
    if a.crop and rects:
        m = 60
        x0 = max(0, min(r.x0 for r in rects) * scale - m)
        y0 = max(0, min(r.y0 for r in rects) * scale - m)
        x1 = min(im.width, max(r.x1 for r in rects) * scale + m)
        y1 = min(im.height, max(r.y1 for r in rects) * scale + m)
        im = im.crop((int(x0), int(y0), int(x1), int(y1)))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    im.save(a.out)
    return {"out": a.out, "page": a.page, "marks": len(rects),
            "search_hits": len(page.search_for(a.search)) if a.search else None, "size": im.size}


def crop(a):
    from PIL import Image, ImageDraw
    im = Image.open(a.image).convert("RGB")
    if a.mark:
        ImageDraw.Draw(im).rectangle(box(a.mark), outline=RED, width=4)
    if a.rect:
        im = im.crop(tuple(int(v) for v in box(a.rect)))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    im.save(a.out)
    return {"out": a.out, "size": im.size}


def text_card(a):
    from PIL import Image, ImageDraw
    W, pad = 900, 32
    f_title, f_body, f_src = font(22, True), font(20), font(16)
    title = a.title or "Dokumentacja"
    body = []
    for para in a.text.replace("\\n", "\n").split("\n"):
        body += textwrap.wrap(para, 78) or [""]
    src = textwrap.wrap("Źródło: " + a.source, 95)
    h = pad * 2 + 34 + len(body) * 30 + 18 + len(src) * 22 + 10
    im = Image.new("RGB", (W, h), (248, 250, 252))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, h - 1], outline=(203, 213, 225), width=2)
    d.rectangle([0, 0, 8, h], fill=(37, 99, 235))
    y = pad
    d.text((pad, y), title, font=f_title, fill=(15, 23, 42))
    y += 34
    for line in body:
        d.text((pad, y), line, font=f_body, fill=(30, 41, 59))
        y += 30
    y += 18
    for line in src:
        d.text((pad, y), line, font=f_src, fill=(100, 116, 139))
        y += 22
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    im.save(a.out)
    return {"out": a.out, "size": im.size}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pdf-page")
    p.add_argument("--pdf", required=True); p.add_argument("--page", type=int, required=True)
    p.add_argument("--out", required=True); p.add_argument("--rect"); p.add_argument("--search")
    p.add_argument("--crop", action="store_true"); p.add_argument("--dpi", type=int, default=130)
    c = sub.add_parser("crop")
    c.add_argument("--image", required=True); c.add_argument("--out", required=True)
    c.add_argument("--rect"); c.add_argument("--mark")
    t = sub.add_parser("text-card")
    t.add_argument("--text", required=True); t.add_argument("--source", required=True)
    t.add_argument("--out", required=True); t.add_argument("--title")
    a = ap.parse_args()
    try:
        res = {"pdf-page": pdf_page, "crop": crop, "text-card": text_card}[a.cmd](a)
        res["ok"] = True
        print(json.dumps(res, ensure_ascii=False, indent=2))
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
