# Extrait vertical 9:16 (Shorts / TikTok) tiré d'un documentaire 16:9 déjà rendu, sans config du moteur.
# Usage : python3 outils/documentaires/extrait_doc.py outils/documentaires/extraits/<nom>.json
# JSON : source (mp4 16:9), segments [[début, fin], ...], texte (narration du passage, balises [..] tolérées),
#        choc [ligne1, ligne2] (titre géant des 2 premières secondes), accroche [petit, gros, petit] (bandeau du haut),
#        sortie (mp4). Sous-titres : phrases réparties au prorata des caractères, recalées sur les creux de la voix.
# Pas de renvoi vers YouTube à l'écran (règle TikTok du 02/12/2026).
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = lambda p: p if os.path.isabs(p) else os.path.join(RACINE, p)
cfg = json.load(open(sys.argv[1]))
SEGMENTS = cfg["segments"]; source = P(cfg["source"]); sortie = P(cfg["sortie"])
W, H, FPS = 1080, 1920, 30
VH = 608; VY = 660
CHOC = 2.0; FIN = 3.0
DUREE = sum(b - a for a, b in SEGMENTS)
BEBAS = P("medias/polices/BebasNeue-Regular.ttf"); INTER = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
if not os.path.exists(INTER): INTER = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
JAUNE = (215, 255, 58); VERT = (14, 42, 31)
def police(f, s): return ImageFont.truetype(f, s)

# --- creux de la voix (bande 300-3000 Hz) dans le passage monté ---
def creux():
    out, acc = [], 0.0
    for a, b in SEGMENTS:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", source, "-af", "highpass=f=300,lowpass=f=3000",
                              "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
        x = np.frombuffer(raw, np.int16).astype(float) / 32768; h = 800
        e = np.array([np.sqrt(np.mean(x[i:i + h] ** 2)) for i in range(0, len(x) - h, h)])
        db = 20 * np.log10(e + 1e-9); thr = np.percentile(db, 50) - 12; low = db < thr
        i = 0
        while i < len(low):
            if low[i]:
                j = i
                while j < len(low) and low[j]: j += 1
                if (j - i) * 0.05 >= 0.25: out.append((acc + i * 0.05, acc + j * 0.05))
                i = j
            else: i += 1
        acc += b - a
    return out
CREUX = creux()
deb_voix = CREUX[0][1] if CREUX and CREUX[0][0] < 0.1 else 0.2
fin_voix = DUREE - cfg.get("marge_fin", 0.6)

# --- sous-titres ---
texte = cfg["texte"]
morceaux = []  # (texte, poids, pause_avant)
for bout in re.split(r"(\[pause\])", texte):
    if bout == "[pause]": morceaux.append((None, 0, 0)); continue
    bout = re.sub(r"\[[^\]]*\]", "", bout).replace("\n", " ").strip()
    for ph in re.split(r"(?<=[.!?…])\s+", bout):
        if ph.strip(): morceaux.append((ph.strip(), len(ph), 0))
phr, pause = [], 0.0
for t, n, _ in morceaux:
    if t is None: pause += 0.8; continue
    phr.append([t, n, pause]); pause = 0.0
PAUSE_PH = 0.35
tot_c = sum(p[1] for p in phr); tot_p = sum(p[2] for p in phr) + PAUSE_PH * (len(phr) - 1)
k = (fin_voix - deb_voix - tot_p) / tot_c
t = deb_voix; starts = []
for i, (txt, n, pz) in enumerate(phr):
    t += pz + (PAUSE_PH if i else 0); starts.append(t); t += n * k
# recalage : début de phrase sur la fin de creux la plus proche (± 1,2 s)
fins_creux = [b for a, b in CREUX]
for i in range(1, len(starts)):
    proches = [c for c in fins_creux if abs(c - starts[i]) < 1.2 and c > starts[i - 1] + 0.6]
    if proches: starts[i] = min(proches, key=lambda c: abs(c - starts[i]))
subs = []
for i, (txt, n, pz) in enumerate(phr):
    a = starts[i]; z = (starts[i + 1] - 0.1) if i + 1 < len(phr) else fin_voix
    mots = txt.split(); m = max(1, round(len(mots) / 7 + 0.49)); kk = -(-len(mots) // m)
    parts = [" ".join(mots[j:j + kk]) for j in range(0, len(mots), kk)]
    tc = sum(len(p) for p in parts); u = a
    for p in parts:
        d = (z - a) * len(p) / tc; subs.append((u, u + d - 0.05, p)); u += d

def calque_haut():
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((60, 120, 300, 186), 14, fill=JAUNE)
    d.text((80, 122), "LUCARNE", font=police(BEBAS, 62), fill=VERT)
    y = 250; acc = cfg["accroche"]
    for i, (txt, f, col) in enumerate([(acc[0], police(INTER, 50), (255, 255, 255)), (acc[1], police(BEBAS, 170), JAUNE),
                                        (acc[2], police(INTER, 44), (255, 255, 255))]):
        s = f.size
        while d.textlength(txt, font=f) > W - 80: s -= 6; f = police(f.path, s)
        tw = d.textlength(txt, font=f); d.text(((W - tw) / 2, y), txt, font=f, fill=col, stroke_width=3, stroke_fill=(0, 0, 0))
        y += [62, 176, 0][i]
    return c
HAUT = calque_haut()

def calque_sub(txt):
    c = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(c); f = police(INTER, 62)
    lignes, cur = [], ""
    for m in txt.split():
        essai = (cur + " " + m).strip()
        if d.textlength(essai, font=f) > 960 and cur: lignes.append(cur); cur = m
        else: cur = essai
    lignes.append(cur); y = 10
    for l in lignes[:3]:
        tw = d.textlength(l, font=f); d.text(((W - tw) / 2, y), l, font=f, fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0)); y += 78
    return c
SUBS = [(a, z, calque_sub(t)) for a, z, t in subs]

def choc(fr, t):
    # 2 premières secondes : image plein cadre recadrée en 9:16 + titre géant (sert aussi d'image d'aperçu)
    s = H / fr.height; big = fr.resize((int(fr.width * s), H), Image.LANCZOS)
    zoom = 1.0 + 0.06 * t / CHOC; bw, bh = int(W / zoom), int(H / zoom)
    x0 = (big.width - bw) // 2 + int(cfg.get("choc_x", 0) * big.width); x0 = max(0, min(big.width - bw, x0)); y0 = (H - bh) // 2
    im = big.crop((x0, y0, x0 + bw, y0 + bh)).resize((W, H))
    im = Image.fromarray((np.asarray(im) * 0.55).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((60, 120, 300, 186), 14, fill=JAUNE); d.text((80, 122), "LUCARNE", font=police(BEBAS, 62), fill=VERT)
    lignes = cfg["choc"]; y = 700
    for i, txt in enumerate(lignes):
        s = 230; f = police(BEBAS, s)
        while d.textlength(txt, font=f) > W - 90: s -= 8; f = police(BEBAS, s)
        tw = d.textlength(txt, font=f)
        d.text(((W - tw) / 2, y), txt, font=f, fill=JAUNE if i == len(lignes) - 1 else (255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
        y += s * 0.95
    return im

def carte_fin(fond):
    im = fond.copy(); d = ImageDraw.Draw(im)
    for txt, f, col, y in [("LUCARNE FOOT", police(BEBAS, 150), JAUNE, 760), ("Une histoire de foot", police(INTER, 58), (255, 255, 255), 930),
                           ("chaque jour", police(INTER, 58), (255, 255, 255), 1005), ("ABONNE-TOI", police(BEBAS, 110), JAUNE, 1110)]:
        tw = d.textlength(txt, font=f); d.text(((W - tw) / 2, y), txt, font=f, fill=col, stroke_width=4, stroke_fill=(0, 0, 0))
    return im

# --- 1) découpe ---
tmp = sortie + ".seg.mkv"; fc = []; n = len(SEGMENTS)
for i, (a, b) in enumerate(SEGMENTS):
    fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}]")
    fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.12,afade=t=out:st={b - a - 0.3}:d=0.3[a{i}]")
fc.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", source, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                       "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-c:a", "pcm_s16le", tmp])
wav = sortie + ".wav"
subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"apad=pad_dur={FIN},loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", wav])

# --- 2) composition ---
lec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", tmp, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
ecr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", sortie], stdin=subprocess.PIPE)
def composer(fr, t, st=True):
    fond = fr.resize((192, 108)).resize((int(H * 16 / 9), H), Image.BILINEAR)
    x0 = (fond.width - W) // 2; fond = fond.crop((x0, 0, x0 + W, H)).filter(ImageFilter.GaussianBlur(18))
    fond = Image.fromarray((np.asarray(fond) * 0.35).astype(np.uint8))
    fond.paste(fr.resize((W, VH), Image.LANCZOS), (0, VY))
    im = fond.convert("RGBA"); im.alpha_composite(HAUT)
    if st:
        for a, z, c in SUBS:
            if a <= t < z: im.alpha_composite(c, (0, VY + VH + 60)); break
    d = ImageDraw.Draw(im); d.rectangle((0, H - 12, int(W * min(1, t / DUREE)), H), fill=JAUNE)
    return im.convert("RGB")
taille = 1920 * 1080 * 3; k = 0; dernier = None
while True:
    raw = lec.stdout.read(taille)
    if len(raw) < taille: break
    fr = Image.frombytes("RGB", (1920, 1080), raw); t = k / FPS
    im = choc(fr, t) if t < CHOC else composer(fr, t)
    if CHOC <= t < CHOC + 0.2: im = Image.blend(choc(fr, CHOC), im, (t - CHOC) / 0.2)
    ecr.stdin.write(im.tobytes()); dernier = fr; k += 1
base = composer(Image.fromarray((np.asarray(dernier) * 0.45).astype(np.uint8)), 0, False); fin = carte_fin(base)
for j in range(int(FIN * FPS)): ecr.stdin.write(Image.blend(base, fin, min(1, j / 8)).tobytes())
ecr.stdin.close(); ecr.wait(); lec.wait()
for f in (tmp, wav): os.remove(f)
print("ok", sortie, f"{DUREE + FIN:.1f} s", len(subs), "sous-titres", "creux:", [round(b, 1) for a, b in CREUX])
for a, z, tx in subs: print(f"  {a:6.2f}-{z:6.2f} {tx}")
