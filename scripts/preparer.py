#!/usr/bin/env python3
"""Prépare les posts pour l'API Instagram (à lancer sur ton ordinateur, pas dans GitHub).

L'API n'accepte que le JPEG pour les images : ce script convertit les PNG en JPEG,
renomme les fichiers de façon uniforme et ajoute une piste audio muette aux Reels
(certains rejets de vidéo sans piste audio sont signalés ; c'est une précaution).

Usage :
    python scripts/preparer.py DOSSIER_SOURCE_DES_POSTS  [DOSSIER_SORTIE]
    (sortie par défaut : ./posts)

Structure produite pour chaque post NN :
    posts/NN/slide1.jpg, slide2.jpg...   (images ou carrousel)
    posts/NN/reel.mp4 + posts/NN/couverture.jpg   (reel)
    posts/NN/legende.txt
Dépendances : Pillow (pip install pillow) ; ffmpeg pour les reels.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image


def to_jpeg(src: Path, dst: Path) -> None:
    im = Image.open(src).convert("RGB")
    im.save(dst, "JPEG", quality=92, optimize=True, progressive=False)


def add_silent_audio(src: Path, dst: Path) -> None:
    has_audio = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
         "stream=index", "-of", "csv=p=0", str(src)],
        capture_output=True, text=True, check=True).stdout.strip()
    if has_audio:
        shutil.copy2(src, dst)
        return
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(src),
         "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
         "-movflags", "+faststart", str(dst)],
        check=True)


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src_root = Path(sys.argv[1])
    out_root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("posts")
    out_root.mkdir(parents=True, exist_ok=True)
    for d in sorted(p for p in src_root.iterdir() if p.is_dir() and re.fullmatch(r"\d+", p.name)):
        out = out_root / d.name
        out.mkdir(exist_ok=True)
        slides = sorted(d.glob("*slide*.png"), key=lambda p: int(re.search(r"slide(\d+)", p.name).group(1)))
        for i, s in enumerate(slides, 1):
            to_jpeg(s, out / f"slide{i}.jpg")
        for v in d.glob("*.mp4"):
            add_silent_audio(v, out / "reel.mp4")
        for c in d.glob("*couverture*.png"):
            to_jpeg(c, out / "couverture.jpg")
        shutil.copy2(d / "legende.txt", out / "legende.txt")
        print(f"{d.name}: {len(slides)} image(s){' + reel' if (out / 'reel.mp4').exists() else ''}")


if __name__ == "__main__":
    main()
