"""survey-media.py [folder id]: the students' photographs and videos of the space, from the Drive folder
Survey › Site Photos (and its subfolders), into the survey page's albums.

Photographs: turned upright, location and all other metadata dropped, saved as JPEG at 2400 px and
800 px (the album's thumbnail) in public/images/survey/. Videos: 720p H.264 MP4 with a poster frame,
in public/survey-videos/ for now (long or heavy videos belong on the media host, like the broadcasts).
Writes src/data/survey-photos.json and src/data/survey-videos.json, credited to whoever uploaded each file.
Files already converted are skipped, so it can run again as uploads come in.
Needs gws (signed in to the account that sees the studio Drive), Pillow, pillow-heif for iPhone HEIC, ffmpeg.
Run from the repo root: python3 scripts/survey-media.py"""
import json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageOps

FOLDER = sys.argv[1] if len(sys.argv) > 1 else "1ZT9ZkngSELlSqfMzeVgM5klVjonqeXdv"
IMG_DIR, VID_DIR = "public/images/survey", "public/survey-videos"
try:
    from pillow_heif import register_heif_opener; register_heif_opener()
except ImportError:
    pass

def gws(*args):
    out = subprocess.run(["gws", *args], capture_output=True, text=True, check=True).stdout
    return json.loads(out[out.find("{"):])

def walk(folder):
    q = {"q": f"'{folder}' in parents and trashed=false", "pageSize": 1000,
         "fields": "files(id,name,mimeType,createdTime,imageMediaMetadata(time),videoMediaMetadata(durationMillis),owners(displayName),lastModifyingUser(displayName))"}
    for f in gws("drive", "files", "list", "--params", json.dumps(q)).get("files", []):
        if f["mimeType"] == "application/vnd.google-apps.folder": yield from walk(f["id"])
        else: yield f

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]
os.makedirs(IMG_DIR, exist_ok=True); os.makedirs(VID_DIR, exist_ok=True)
photos, videos = [], []
with tempfile.TemporaryDirectory() as tmp:
    for f in sorted(walk(FOLDER), key=lambda f: (f.get("imageMediaMetadata", {}).get("time") or f["createdTime"])):
        who = (f.get("owners") or [{}])[0].get("displayName") or f.get("lastModifyingUser", {}).get("displayName", "")
        base = f"{slug(os.path.splitext(f['name'])[0])}-{f['id'][:6]}"
        kind = f["mimeType"].split("/")[0]
        if kind not in ("image", "video"): print("skip", f["name"], f["mimeType"]); continue
        src = os.path.join(tmp, f["id"])
        if kind == "image":
            big, sm = f"{IMG_DIR}/{base}.jpg", f"{IMG_DIR}/{base}-sm.jpg"
            if not os.path.exists(sm):
                subprocess.run(["gws", "drive", "files", "get", "--params", json.dumps({"fileId": f["id"], "alt": "media"}), "-o", os.path.basename(src)], check=True, capture_output=True, cwd=tmp)  # gws only writes inside its working folder
                im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")  # upright; saving without exif= drops GPS and the rest
                for path, edge, q in ((big, 2400, 85), (sm, 800, 80)):
                    c = im.copy(); c.thumbnail((edge, edge), Image.LANCZOS); c.save(path, quality=q, optimize=True, progressive=True)
            w, h = Image.open(big).size
            photos.append({"src": "/" + big.removeprefix("public/"), "sm": "/" + sm.removeprefix("public/"), "w": w, "h": h, "by": who})
        else:
            mp4, poster = f"{VID_DIR}/{base}.mp4", f"{VID_DIR}/{base}.jpg"
            if not os.path.exists(mp4):
                subprocess.run(["gws", "drive", "files", "get", "--params", json.dumps({"fileId": f["id"], "alt": "media"}), "-o", os.path.basename(src)], check=True, capture_output=True, cwd=tmp)  # gws only writes inside its working folder
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map_metadata", "-1", "-vf", "scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)'",
                                "-c:v", "libx264", "-crf", "26", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", mp4], check=True)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", mp4, "-frames:v", "1", "-q:v", "4", poster], check=True)
            probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", mp4], capture_output=True, text=True).stdout)
            s = probe["streams"][0]
            videos.append({"src": "/" + mp4.removeprefix("public/"), "poster": "/" + poster.removeprefix("public/"), "w": s["width"], "h": s["height"], "by": who})
        print(kind, f["name"], "←", who)
json.dump(photos, open("src/data/survey-photos.json", "w"), ensure_ascii=False, indent=1)
json.dump(videos, open("src/data/survey-videos.json", "w"), ensure_ascii=False, indent=1)
print(f"{len(photos)} photographs, {len(videos)} videos")
