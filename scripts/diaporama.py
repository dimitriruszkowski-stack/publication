#!/usr/bin/env python3
"""Transforme un carrousel (posts/NN/slide*.jpg) en reel vertical 1080x1920 avec la musique signature.

Chaque slide reste ~4 s (5 s pour la 1re), fondu enchaîné de 0,4 s, fond de la couleur du slide.
Crée posts/NN/reel.mp4 et posts/NN/couverture.jpg (= slide 1). Les slides restent dans le dossier
(publier.py publie le reel dès que reel.mp4 existe). Usage : python scripts/diaporama.py 13 12 ...
"""
import glob, re, subprocess, sys, shutil
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MUSIQUE = ROOT / "musique" / "fond-energique.wav"
MUSIQUE_LUFS, CIBLE = -11.3, -14.0
XF = 0.4

for num in sys.argv[1:]:
    d = ROOT / "posts" / num
    slides = sorted(glob.glob(str(d / "slide*.jpg")), key=lambda p: int(re.search(r"slide(\d+)", p).group(1)))
    if not slides:
        print(f"{num} : pas de slides"); continue
    durees = [5.0] + [4.0] * (len(slides) - 1)
    if len(slides) == 1:
        durees = [6.0]
    r, g, b = Image.open(slides[0]).convert("RGB").getpixel((5, 5))
    fond = f"0x{r:02x}{g:02x}{b:02x}"
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for s, du in zip(slides, durees):
        cmd += ["-loop", "1", "-framerate", "30", "-t", f"{du + XF:.2f}", "-i", s]
    cmd += ["-stream_loop", "-1", "-i", str(MUSIQUE)]
    f = []
    for i in range(len(slides)):
        f.append(f"[{i}:v]scale=1080:-2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color={fond},setsar=1,format=yuv420p[v{i}]")
    cur, t = "v0", durees[0]
    for i in range(1, len(slides)):
        f.append(f"[{cur}][v{i}]xfade=transition=fade:duration={XF}:offset={t - XF / 2:.2f}[x{i}]")
        cur, t = f"x{i}", t + durees[i]
    total = sum(durees)
    n = len(slides)
    f.append(f"[{n}:a]volume={CIBLE - MUSIQUE_LUFS:.1f}dB,atrim=0:{total:.2f},afade=t=out:st={total - 1.5:.2f}:d=1.5[a]")
    cmd += ["-filter_complex", ";".join(f), "-map", f"[{cur}]", "-map", "[a]", "-t", f"{total:.2f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", "30", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", str(d / "reel.mp4")]
    subprocess.run(cmd, check=True)
    shutil.copy(slides[0], d / "couverture.jpg")
    print(f"✓ {num} : {n} slide(s), {total:.0f} s")
