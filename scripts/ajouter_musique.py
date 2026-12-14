#!/usr/bin/env python3
"""Ajoute la musique de fond (musique/fond-energique.wav) aux reels.

- Reel sans voix (piste muette) : musique seule, ~-14 LUFS.
- Reel avec voix (extraits de meeting) : musique ~20 dB sous la voix.
Vidéo copiée telle quelle, audio réencodé en AAC, moov en tête (faststart).
Usage : python scripts/ajouter_musique.py 01 14 25 ...
Un fichier posts/NN/.musique marque les reels déjà traités (pas de double mixage).
"""
import json, subprocess, sys, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUSIQUE = ROOT / "musique" / "sounds-good-mixkit-1077.mp3"  # « Sounds Good », Michael Ramir C. (Mixkit, licence gratuite)
MUSIQUE_LUFS = -16.6


def voix_interdite(num):
    return 25 <= int(num) <= 35


def lufs(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn",
                          "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    for line in out.splitlines()[::-1]:
        line = line.strip()
        if line.startswith("I:"):
            return float(line.split()[1])
    return -70.0


def duree(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout)


for num in sys.argv[1:]:
    d = ROOT / "posts" / num
    reel, marque = d / "reel.mp4", d / ".musique"
    if voix_interdite(num):
        print(f"{num} : reel de meeting, son d'origine seul (règle de Dimitri)"); continue
    if not reel.exists():
        print(f"{num} : pas de reel"); continue
    if marque.exists():
        print(f"{num} : déjà traité"); continue
    voix = lufs(reel)
    dur = duree(reel)
    if voix < -50:
        cible, mode = -14.0, "musique seule"
        filtre = (f"[1:a]volume={cible - MUSIQUE_LUFS:.1f}dB,alimiter=limit=0.89:level=false,atrim=0:{dur:.2f},"
                  f"afade=t=out:st={max(0, dur - 1.5):.2f}:d=1.5[a]")
    else:
        cible, mode = voix - 20, f"sous la voix ({voix:.1f} LUFS)"
        filtre = (f"[1:a]volume={cible - MUSIQUE_LUFS:.1f}dB,alimiter=limit=0.89:level=false,atrim=0:{dur:.2f},"
                  f"afade=t=out:st={max(0, dur - 1.5):.2f}:d=1.5[m];"
                  f"[0:a][m]amix=inputs=2:duration=first:normalize=0[a]")
    tmp = d / "reel.tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(reel), "-stream_loop", "-1", "-i", str(MUSIQUE),
                    "-filter_complex", filtre, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest",
                    "-movflags", "+faststart", str(tmp)], check=True)
    shutil.move(tmp, reel)
    marque.write_text(json.dumps({"musique": MUSIQUE.name, "mode": mode}) + "\n")
    print(f"✓ {num} : {mode}, résultat {lufs(reel):.1f} LUFS")
