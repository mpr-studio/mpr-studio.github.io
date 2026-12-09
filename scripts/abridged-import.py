"""abridged.py <doc.json> <out.json> <img dir> <img url prefix>: the "Short vignettes" tab of Final Review Texts
-> a list of {theme, number, title, authors, paragraphs, images:[{src, w, h}]}, images downloaded and resized."""
import json, sys, os, re, subprocess, urllib.request
doc, out, imgdir, prefix = sys.argv[1:5]
t = open(doc).read(); d = json.loads(t[t.find("{"):])
tab = next(x for x in d["tabs"] if x["tabProperties"]["title"] == "Short vignettes")["documentTab"]
objs = tab.get("inlineObjects", {})
os.makedirs(imgdir, exist_ok=True)
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48]
items, theme, num, cur = [], None, None, None
for el in tab["body"]["content"]:
    p = el.get("paragraph")
    if not p: continue
    st = p.get("paragraphStyle", {}).get("namedStyleType", "")
    txt = "".join(e.get("textRun", {}).get("content", "") for e in p["elements"]).strip()
    txt = re.sub(r"(?<=[a-z][.?!])(?=[A-Z][a-z])", " ", txt)  # "boutique.Mancuso": a lost paragraph break
    ids = [e["inlineObjectElement"]["inlineObjectId"] for e in p["elements"] if "inlineObjectElement" in e]
    if st == "HEADING_1":
        m = re.match(r"(\d+)\.\s*(.*)", txt); num, theme = int(m.group(1)), m.group(2); cur = None; continue
    if st == "HEADING_2":
        cur = {"theme": theme, "number": num, "title": txt, "authors": "", "paragraphs": [], "images": []} if txt else None
        if cur: items.append(cur)
        continue
    if not cur: continue
    if txt and not cur["authors"] and not cur["paragraphs"] and len(txt.split()) <= 4:
        cur["authors"] = txt; continue
    if txt: cur["paragraphs"].append(txt)
    for oid in ids:
        props = objs[oid]["inlineObjectProperties"]["embeddedObject"]
        uri = props["imageProperties"]["contentUri"]
        n = len(cur["images"]) + 1
        base = f"{len(items):02d}-{slug(cur['title'])}-{n}"
        raw = os.path.join(imgdir, base + ".src")
        urllib.request.urlretrieve(uri, raw)
        jpg = os.path.join(imgdir, base + ".jpg")
        ow = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", raw], capture_output=True, text=True).stdout.split()
        big = max(int(ow[-3]), int(ow[-1])) > 2400   # only ever shrink
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", *(["-Z", "2400"] if big else []), raw, "--out", jpg], check=True, capture_output=True)
        os.remove(raw)
        wh = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", jpg], capture_output=True, text=True).stdout.split()
        cur["images"].append({"src": prefix + base + ".jpg", "w": int(wh[-3]), "h": int(wh[-1])})
json.dump(items, open(out, "w"), ensure_ascii=False, indent=1)
for it in items: print(it["number"], it["title"], "|", it["authors"], "|", len(it["paragraphs"]), "par,", sum(len(p.split()) for p in it["paragraphs"]), "words,", len(it["images"]), "img")
