"""abridged-beats.py: pairs each short text in src/data/abridged.json with images from its final vignette.

A text is cut into beats: each beat starts at a sentence and shows one to three images from the
vignette (the files under public/images/vignettes that its .mdoc uses), or a quote, or nothing
(a title card). A quote is a paragraph of the text that is shown on screen instead of an image, not read
(SHOWN lists those paragraphs; ("quote", n) shows the nth of them). Writes src/data/abridged-beats.json, keyed by the text's vignette slugs joined by +.
Run from the repo root after re-importing the doc: python3 scripts/abridged-beats.py
Beats are matched by sentence number, so if a student rewrites a text, check its starts again
(the script prints each beat's first words)."""
import json, re, glob, sys
from PIL import Image

# Dan's text is one paragraph he reads; the three quotes after it are his images.
SHOWN = {"pushing-the-discourse": [1, 2, 3]}
BEATS = {
    "pushing-the-discourse": [(0, ("quote", 2)), (5, ("quote", 1)), (8, ("quote", 3))],
    "housing-lower-manhattan": [(0, ["torben-01.jpg"]), (2, ["torben-02.jpg", "torben-04.jpg"]), (3, ["torben-03.jpg", "torben-06.jpg"]), (4, ["torben-05.jpg"]), (5, ["torben-10.jpg"]), (6, ["torben-14.jpg"]), (7, ["torben-15.jpg"])],
    "one-name-many-centers": [(0, ["julia-1.jpg"]), (4, ["julia-2.jpg", "julia-3.jpg"]), (7, ["julia-4.jpg", "julia-5.jpg"]), (11, ["julia-6.jpg"]), (17, ["julia-2.jpg", "julia-3.jpg"]), (19, ["julia-6.jpg"])],
    "performing-chinatown": [(0, ["sara-1.jpg"]), (4, ["sara-2.jpg"]), (6, ["sara-3.jpg"])],
    "on-the-jail-lineage": [(0, ["matt-01.jpg"]), (2, ["matt-03.jpg"]), (3, ["matt-04.jpg"]), (4, ["matt-07.jpg"]), (5, ["matt-06.jpg"])],
    "threshold-of-the-jail": [(0, ["molly-d-6.jpg"]), (3, ["molly-d-7.jpg"]), (4, ["molly-d-5.jpg"]), (6, ["molly-d-8.jpg"])],
    "on-prison-abolition": [(0, ["matt-09.jpg"]), (4, ["matt-08.jpg"]), (6, ["matt-10.jpg"])],
    "cost-of-community": [(0, ["molly-d-2.jpg"]), (1, ["molly-d-3.jpg"]), (3, ["molly-d-1.jpg"]), (5, ["molly-d-4.jpg"])],
    "appreciating-land-declining-use": [(0, ["sara-5.jpg"]), (2, ["sara-4.jpg"]), (4, ["sara-6.jpg"]), (5, ["sara-7.jpg"]), (6, ["sara-8.jpg"])],
    "re-branding-space-nyc": [(0, ["matt-11.jpg"]), (2, ["matt-13.jpg"]), (3, ["matt-12.jpg"]), (4, ["matt-14.jpg"]), (6, ["matt-13.jpg"]), (7, ["matt-15.jpg"])],
    "80-wooster-street": [(0, ["jay-03.jpg"]), (1, ["jay-13.jpg"]), (2, ["jay-14.jpg"]), (3, ["jay-15.jpg"]), (4, ["jay-12.jpg"]), (5, ["jay-23.png"]), (6, ["jay-19.jpg"]), (8, ["jay-05.jpg"])],
    "making-value-losing-space": [(0, ["julia-9.jpg"]), (2, ["julia-8.jpg"]), (4, ["julia-10.jpg"]), (5, ["julia-12.jpg"]), (13, ["julia-11.jpg"]), (18, ["julia-7.jpg"])],
    "profitable-thing-other-thing": [(0, ["rhoda-1.jpg"]), (2, ["rhoda-3.jpg", "rhoda-2.jpg"]), (3, ["rhoda-5.jpg"]), (4, ["rhoda-4.jpg"]), (6, ["rhoda-6.jpg", "rhoda-7.jpg"])],
    "elastic-on-demand-architecture+different-scales-shared-adaptability": [(0, ["lewis-20.jpg", "lewis-19.jpg"]), (2, ["lewis-09.png"]), (5, ["lewis-11.png", "lewis-10.png"]), (7, ["lewis-12.png"]), (9, ["lewis-05.jpg"]), (10, ["lewis-01.png"]), (11, ["lewis-07.jpg"]), (13, ["lewis-17.jpg", "lewis-18.jpg"]), (16, ["lewis-02.jpg", "lewis-03.jpg"])],
    "not-not-a-gallery": [(0, ["kaela-19.jpg"]), (2, ["kaela-01.png", "kaela-02.png", "kaela-03.png"]), (4, ["kaela-04.jpg"]), (5, ["kaela-09.jpg", "kaela-10.jpg"]), (6, ["kaela-08.jpg", "kaela-11.jpg"])],
    "funding-radio-across-scales": [(0, ["kaela-rhoda-6.png"]), (1, ["kaela-rhoda-1.jpg"]), (2, ["kaela-rhoda-2.jpg"]), (3, ["kaela-rhoda-3.jpg"]), (4, ["kaela-rhoda-4.jpg"]), (6, ["kaela-rhoda-5.jpg"]), (7, ["kaela-rhoda-1.jpg", "kaela-rhoda-2.jpg", "kaela-rhoda-3.jpg"])],
    "radio-space-fm": [(0, ["issa-03.jpg"]), (3, ["issa-02.jpg"]), (4, ["issa-09.jpg", "issa-08.jpg"]), (5, ["issa-05.png"]), (6, ["issa-01.png"])],
    "radio-space-pirate": [(0, ["issa-11.jpg"]), (2, ["issa-12.jpg"]), (3, ["issa-10.png", "issa-13.jpg"]), (4, ["issa-14.png"]), (5, ["issa-15.jpg"]), (6, ["issa-16.png"])],
    "space-for-tv": [(0, ["elias-tv-02.jpg"]), (3, ["elias-tv-01.jpg"]), (5, ["elias-tv-05.jpg"]), (6, ["elias-tv-03.png", "elias-tv-04.jpg"]), (7, ["elias-tv-06.jpg"]), (8, ["elias-tv-08.jpg"]), (10, ["elias-tv-07.jpg", "elias-tv-09.jpg"]), (11, ["elias-tv-11.jpg", "elias-tv-12.jpg"])],
    "radio-space-boiler-room": [(0, ["issa-19.jpg"]), (2, ["issa-23.jpg"]), (3, ["issa-17.png"]), (4, ["issa-18.jpg"]), (5, ["issa-25.jpg", "issa-24.jpg"]), (6, ["issa-20.jpg"])],
    "radio-space-twitch": [(0, ["issa-31.jpg"]), (3, ["issa-30.png"])],
    "built-for-the-feed": [(0, ["molly-m-5.jpg"]), (7, ["molly-m-4.jpg"]), (10, ["molly-m-4.jpg"])],
}

def sentences(paragraphs):
    out = []
    for p in paragraphs:
        p = re.sub(r"(?<=[a-z][.?!])(?=[A-Z][a-z])", " ", p)  # "boutique.Mancuso": a lost paragraph break
        out += [s for s in re.split(r"(?<=[.!?”\"])\s+(?=[A-Z“\"])", p) if s.strip()]
    return out

figs = {}
for f in glob.glob("src/content/vignettes/*.mdoc"):
    t = open(f).read()
    for m in re.finditer(r"\{%\s*figura\b(.*?)/%\}", t, re.S):
        a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        figs[a["src"].split("/")[-1]] = {"slug": f.split("/")[-1][:-5], "src": a["src"], "alt": a.get("alt", ""), "pie": a.get("pie", "")}

data = json.load(open("src/data/abridged.json"))
out, bad = {}, 0
for it in data:
    key = "+".join(it["vignettes"]); plan = BEATS.get(key)
    if plan is None: print("NO PLAN for", key); bad += 1; continue
    shown = [it["paragraphs"][i] for i in SHOWN.get(key, [])]
    ss = sentences([q for i, q in enumerate(it["paragraphs"]) if i not in SHOWN.get(key, [])]); beats = []
    print(f"\n{it['title']} ({len(ss)} sentences)")
    for k, (start, imgs) in enumerate(plan):
        end = plan[k + 1][0] if k + 1 < len(plan) else len(ss)
        if start >= len(ss): print(f"  ! beat {k} starts at s{start}, past the end"); bad += 1; continue
        b = {"text": " ".join(ss[start:end]), "images": []}
        if isinstance(imgs, tuple): b["quote"] = shown[imgs[1] - 1]
        else:
            for name in imgs:
                g = figs.get(name)
                if not g or g["slug"] not in it["vignettes"]: print(f"  ! {name} is not in {key}"); bad += 1; continue
                w, h = Image.open("public" + g["src"]).size
                b["images"].append({"src": g["src"], "w": w, "h": h, "alt": g["alt"], "pie": g["pie"]})
        beats.append(b)
        print(f"  s{start:<2} {', '.join(imgs) if isinstance(imgs, list) else 'quote ' + str(imgs[1]):44} {b['text'][:70]}")
    out[key] = beats
json.dump(out, open("src/data/abridged-beats.json", "w"), ensure_ascii=False, indent=1)
print(f"\n{sum(len(v) for v in out.values())} beats in {len(out)} texts; {bad} problems")
sys.exit(1 if bad else 0)
