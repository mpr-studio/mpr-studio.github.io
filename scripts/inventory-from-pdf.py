"""inventory_from_pdf.py <inventory.pdf> <out.json> <img dir> <url prefix>: the inventory PDF (from the
Apps Script) -> one object per row with its fields and its four images (photo, pl, fe, se), in their own
colors. The drawings keep their whole square: the white around a drawing is what carries its row's scale.
Rows and columns come from where each image and text block sits on the page. Also writes 1024 px copies
in <img dir>/sm/ for the page; the full files open in the viewer."""
import sys, json, os, re, io
import pymupdf
from PIL import Image, ImageChops
pdf, out, imgdir, prefix = sys.argv[1:5]
os.makedirs(imgdir, exist_ok=True)
doc = pymupdf.open(pdf)
COLS = [("photo", 165), ("pl", 273), ("fe", 381), ("se", 489)]
def trim(im, ink_below=235, band=.04):
    # The drawing's lines are pixels darker than ink_below. A frame (an artboard edge, softened by JPEG)
    # shows up as rows or columns near the border that are mostly ink: those are dropped first.
    import numpy as np
    rgb = im.convert("RGB"); g = np.asarray(rgb.convert("L")); h, w = g.shape
    ink = g < ink_below
    bw, bh = max(2, int(w * band)), max(2, int(h * band))
    for c in list(range(bw)) + list(range(w - bw, w)):
        if ink[:, c].sum() > .5 * h: ink[:, c] = False
    for r in list(range(bh)) + list(range(h - bh, h)):
        if ink[r, :].sum() > .5 * w: ink[r, :] = False
    cols = np.where(ink.sum(0) >= 2)[0]; rows = np.where(ink.sum(1) >= 2)[0]
    if not len(cols) or not len(rows): return rgb
    pad = int(.01 * max(w, h))
    out = rgb.crop((cols[0], rows[0], cols[-1] + 1, rows[-1] + 1)); out._box = [int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1]
    return out
objects = []
for pno in range(1, len(doc)):
    page = doc[pno]
    # Six rows a page, about 108 pt tall from y = 14; the fields are text lines left of the images.
    band = lambda y: int((y - 14) // 108.3)
    rows = {}
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            x0, y0 = line["bbox"][0], line["bbox"][1]
            text = "".join(s["text"] for s in line["spans"]).strip()
            if x0 > 160 or ":" not in text: continue
            k, _, v = text.partition(":")
            rows.setdefault(band(y0), {"fields": {}, "files": {}})["fields"][k.strip()] = v.strip()
    order = sorted(rows)
    for img in page.get_images(full=True):
        xref = img[0]
        for r in page.get_image_rects(xref):
            row = rows.setdefault(band((r.y0 + r.y1) / 2), {"fields": {}, "files": {}})
            col = min(COLS, key=lambda c: abs(c[1] - r.x0))[0]
            # The image with its transparency (a PDF keeps it as a separate mask), laid on white, in its own colors.
            pix = pymupdf.Pixmap(doc, xref)
            if img[1]: pix = pymupdf.Pixmap(pix, pymupdf.Pixmap(doc, img[1]))
            if pix.colorspace and pix.colorspace.n not in (1, 3): pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            mode = {1: "L", 2: "LA", 3: "RGB", 4: "RGBA"}[pix.n]
            im = Image.frombytes(mode, (pix.width, pix.height), pix.samples)
            if im.mode in ("LA", "RGBA"):
                bg = Image.new("RGB", im.size, "white"); bg.paste(im.convert("RGBA"), mask=im.getchannel("A")); im = bg
            box = None
            if col != "photo":
                t = trim(im); box = getattr(t, "_box", None)
            n = len(objects) + sorted(rows).index(band((r.y0 + r.y1) / 2)) + 1
            name = f"{n:02d}-{col}.jpg" if col == "photo" else f"{n:02d}-{col}.png"
            path = os.path.join(imgdir, name)
            if col == "photo": im.convert("RGB").save(path, "JPEG", quality=85)
            else: im.convert("RGB").save(path, "PNG", optimize=True)
            row["files"][col] = {"src": prefix + name, "w": im.width, "h": im.height, **({"ink": box} if box else {})}
    for k in sorted(rows):
        objects.append({"fields": rows[k]["fields"], "files": rows[k]["files"]})
json.dump(objects, open(out, "w"), ensure_ascii=False, indent=1)
os.makedirs(os.path.join(imgdir, "sm"), exist_ok=True)
for name in sorted(os.listdir(imgdir)):
    if not name.endswith((".png", ".jpg")): continue
    im = Image.open(os.path.join(imgdir, name)); im.thumbnail((1024, 1024), Image.LANCZOS)
    if name.endswith(".png"): im.convert("RGB").quantize(64).save(os.path.join(imgdir, "sm", name), optimize=True)
    else: im.convert("RGB").save(os.path.join(imgdir, "sm", name), quality=82, optimize=True)
for i, o in enumerate(objects, 1):
    print(i, o["fields"].get("Object"), "|", o["fields"].get("Height"), o["fields"].get("Length"), o["fields"].get("Width"), "|", " ".join(f"{k}:{v['w']}x{v['h']}" for k, v in o["files"].items()))
