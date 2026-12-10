# Compilation 16:9 de récits verticaux : visuel d'ouverture 2 s + intro, cartons de chapitre, récits sur fond flouté, carte de fin. 0 crédit.
# Usage : python3 outils/compilation.py outils/compilations/<nom>.json
# JSON : {"titre": [l1, l2], "sous_titre": "...", "recits": [{"fichier", "chapitre", "annee"}], "sortie": "compilations/x.mp4"}
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(sys.argv[1])); T = "/tmp/compil"; os.makedirs(T, exist_ok=True)
BEBAS = os.path.join(R, "medias/polices/BebasNeue-Regular.ttf")
INTER = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
if not os.path.exists(INTER): INTER = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
JAUNE = (215, 255, 58); W, H = 1920, 1080
F = lambda f, s: ImageFont.truetype(f, s)
def frame(path, t):
    o = f"{T}/f.png"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", path, "-frames:v", "1", o], check=True)
    return Image.open(o).convert("RGB")
def fond(imgs):
    c = Image.new("RGB", (W, H)); n = len(imgs); w = W // n
    for i, im in enumerate(imgs):
        k = max(w / im.width, H / im.height); im = im.resize((int(im.width * k) + 1, int(im.height * k) + 1))
        x0, y0 = (im.width - w) // 2, (im.height - H) // 2; c.paste(im.crop((x0, y0, x0 + w, y0 + H)), (i * w, 0))
    return c
def centre(d, y, txt, f, fill, stroke=6):
    bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke); d.text(((W - bb[2]) // 2, y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def pastille(d):
    d.rounded_rectangle((40, 36, 250, 86), 10, fill=JAUNE); d.text((58, 38), "LUCARNE", font=F(BEBAS, 46), fill=(14, 42, 31))
recits = cfg["recits"]; vign = [frame(r["fichier"], r.get("t_image", 12)) for r in recits]
# 1. ouverture choc (2 s, aussi image auto YouTube) puis intro
im = fond(vign).filter(ImageFilter.GaussianBlur(3)); im = Image.blend(im, Image.new("RGB", (W, H)), 0.35); d = ImageDraw.Draw(im)
centre(d, 330, cfg["titre"][0], F(BEBAS, 190), (255, 255, 255), 8); centre(d, 520, cfg["titre"][1], F(BEBAS, 190), JAUNE, 8); pastille(d)
im.save(f"{T}/choc.png")
im2 = im.copy(); d = ImageDraw.Draw(im2); centre(d, 760, cfg["sous_titre"], F(INTER, 52), (255, 255, 255), 4); im2.save(f"{T}/intro.png")
segs = []
def fixe(png, dur, nom):
    o = f"{T}/{nom}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", str(dur), "-i", png, "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=44100:cl=stereo",
                    "-vf", f"zoompan=z='1+0.0008*on':d=1:s={W}x{H}:fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "24", "-preset", "medium", "-c:a", "aac", "-b:a", "160k", "-shortest", o], check=True)
    segs.append(o)
fixe(f"{T}/choc.png", 2, "s0"); fixe(f"{T}/intro.png", 6, "s1")
for i, (r, v) in enumerate(zip(recits, vign), 1):
    c = v.resize((W, int(v.height * W / v.width))).crop((0, 400, W, 400 + H)).filter(ImageFilter.GaussianBlur(25))
    c = Image.blend(c, Image.new("RGB", (W, H)), 0.5); d = ImageDraw.Draw(c); pastille(d)
    centre(d, 300, f"HISTOIRE N°{i}", F(BEBAS, 90), JAUNE, 4); centre(d, 420, r["chapitre"], F(BEBAS, 170), (255, 255, 255), 6); centre(d, 640, r["annee"], F(INTER, 60), JAUNE, 3)
    c.save(f"{T}/ch{i}.png"); fixe(f"{T}/ch{i}.png", 2.5, f"ch{i}")
    o = f"{T}/r{i}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", r["fichier"], "-filter_complex",
                    f"[0:v]split[a][b];[a]scale={W}:-2,crop={W}:{H},boxblur=30:3,eq=brightness=-0.25[bg];[b]scale=-2:{H}[fg];[bg][fg]overlay=(W-w)/2:0,fps=30,format=yuv420p[v]",
                    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "24", "-preset", "medium", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", o], check=True)
    segs.append(o)
fin = fond(vign).filter(ImageFilter.GaussianBlur(20)); fin = Image.blend(fin, Image.new("RGB", (W, H)), 0.55); d = ImageDraw.Draw(fin); pastille(d)
centre(d, 330, "LUCARNE FOOT", F(BEBAS, 180), JAUNE, 6); centre(d, 560, "Abonne-toi : une histoire de foot folle chaque jour", F(INTER, 54), (255, 255, 255), 3)
centre(d, 660, "Laquelle t'a le plus marqué ? Dis-le en commentaire", F(INTER, 46), (255, 255, 255), 3); fin.save(f"{T}/fin.png"); fixe(f"{T}/fin.png", 8, "fin")
open(f"{T}/liste.txt", "w").write("".join(f"file '{s}'\n" for s in segs))
sortie = os.path.join(R, cfg["sortie"])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{T}/liste.txt", "-c", "copy", "-movflags", "+faststart", sortie], check=True)
# chapitres
t = 0.0; durs = [float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", s], capture_output=True, text=True).stdout) for s in segs]
print("0:00 Introduction"); t = durs[0] + durs[1]
for i, r in enumerate(recits):
    print(f"{int(t // 60)}:{int(t % 60):02d} {r['chapitre'].title()} ({r['annee']})"); t += durs[2 + 2 * i] + durs[3 + 2 * i]
print("total", round(sum(durs), 1), "s ;", os.path.getsize(sortie) // 1e6, "Mo")
