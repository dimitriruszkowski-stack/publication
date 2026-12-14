#!/usr/bin/env python3
"""Génère programmer.html : la fiche à ouvrir sur le téléphone pour programmer
dans l'app Instagram les posts au statut « manuel » du calendrier."""
import csv
import html
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
PARIS, LA = ZoneInfo("Europe/Paris"), ZoneInfo("America/Los_Angeles")
JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]


def fmt(d):
    return f"{JOURS[d.weekday()]} {d.day}/{d.month} {d:%H:%M}"


rows = list(csv.DictReader((ROOT / "calendrier.csv").open(encoding="utf-8"), delimiter=";"))
rows = [r for r in rows if r["statut"] == "manuel" and r["quand"]]
cards = []
for i, r in enumerate(rows, 1):
    num = r["post"].zfill(2)
    d = ROOT / "posts" / num
    paris = datetime.strptime(r["quand"], "%Y-%m-%d %H:%M").replace(tzinfo=PARIS)
    la = paris.astimezone(LA)
    leg = (d / "legende.txt").read_text(encoding="utf-8").strip()
    medias = []
    if (d / "reel.mp4").exists():
        kind = "Reel"
        medias.append(f'<video src="posts/{num}/reel.mp4" controls playsinline preload="none" poster="posts/{num}/couverture.jpg"></video>'
                      f'<a class="dl" href="posts/{num}/reel.mp4" download="post{num}-reel.mp4">⬇︎ Vidéo</a>'
                      f'<a class="dl" href="posts/{num}/couverture.jpg" download="post{num}-couverture.jpg">⬇︎ Couverture</a>')
    else:
        slides = sorted(d.glob("slide*.jpg"), key=lambda p: int(p.stem[5:]))
        kind = "Image" if len(slides) == 1 else f"Carrousel {len(slides)} images"
        for s in slides:
            medias.append(f'<figure><img src="posts/{num}/{s.name}" loading="lazy"><figcaption>{s.stem[5:]}</figcaption></figure>')
    extra = " · <b>ajoute un son</b>" if kind == "Reel" else ""
    pin = " · <b>épingle-le ensuite</b>" if num == "01" else ""
    cards.append(f"""
<section id="p{num}">
  <h2>{i}. Post {num} · {kind}</h2>
  <p class="t">🇺🇸 <b>{fmt(la)}</b> (Los Angeles) · 🇫🇷 {fmt(paris)} (Paris){extra}{pin}</p>
  <div class="m">{''.join(medias)}</div>
  <textarea id="l{num}" readonly>{html.escape(leg)}</textarea>
  <button onclick="c('l{num}',this)">Copier la légende</button>
</section>""")

page = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>À programmer</title>
<style>body{{font:16px -apple-system,system-ui,sans-serif;margin:0;padding:12px;background:#111;color:#eee}}
section{{background:#1d1d1d;border-radius:12px;padding:12px;margin:0 0 18px}}h2{{margin:0 0 4px;font-size:18px;color:#e8c46a}}
.t{{margin:0 0 8px}}.m{{display:flex;gap:6px;overflow-x:auto}}figure{{margin:0;flex:0 0 46%}}img{{width:100%;border-radius:6px}}
figcaption{{text-align:center;font-size:13px}}video{{width:60%;border-radius:6px}}.dl{{display:inline-block;margin:6px 8px 0 0;color:#e8c46a}}
textarea{{width:100%;box-sizing:border-box;height:120px;margin-top:8px;background:#000;color:#eee;border:1px solid #444;border-radius:6px;font-size:14px}}
button{{width:100%;padding:12px;margin-top:6px;font-size:16px;border:0;border-radius:8px;background:#e8c46a;color:#111}}
.how{{font-size:14px;color:#bbb}}</style></head><body>
<h1>Posts à programmer dans Instagram</h1>
<p class="how">Pour chaque post : appui long sur chaque image → <b>Ajouter à Photos</b> (dans l'ordre 1, 2, 3…). Reel : touche « ⬇︎ Vidéo », puis Fichiers → Partager → Enregistrer la vidéo.
Dans Instagram : <b>+</b> → choisis les images dans l'ordre → Suivant → colle la légende → <b>Plus d'options</b> (ou Paramètres avancés) → <b>Programmer</b> → choisis la date et l'heure <b>de Los Angeles</b> indiquée.</p>
{''.join(cards)}
<script>function c(id,b){{const t=document.getElementById(id);navigator.clipboard.writeText(t.value).then(()=>{{b.textContent='Copié ✓'}},()=>{{t.select();document.execCommand('copy');b.textContent='Copié ✓'}})}}</script>
</body></html>"""
(ROOT / "programmer.html").write_text(page, encoding="utf-8")
print(f"{len(cards)} posts dans programmer.html")
