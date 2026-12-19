#!/usr/bin/env python3
"""Relevé quotidien des performances Instagram de @lafeuilledor.2027.

Écrit :
  stats/AAAA-MM-JJ.csv   une ligne par média publié (cumul depuis la publication)
  stats/compte.csv       une ligne par jour : abonnés, nombre de posts, indicateurs du compte
  stats/permissions.txt  permissions accordées au jeton (diagnostic)

Bibliothèque standard uniquement. Jeton dans IG_ACCESS_TOKEN (secret GitHub).
Un indicateur refusé par l'API (droit manquant, type de média non compatible) reste vide
au lieu de faire échouer tout le relevé.
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publier import api, ErreurAPI, IG_USER_ID, lire_calendrier, FACEBOOK  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATS = ROOT / "stats"
TZ = ZoneInfo("Europe/Paris")

# Indicateurs par type de média (API v25). Les reels n'ont pas follows / profile_visits.
METRIQUES = {
    "REELS": ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
              "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"],
    "FEED": ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
             "follows", "profile_visits", "profile_activity"],
}
COLONNES = ["releve_utc", "post", "media_id", "type", "publie_le_paris", "heure_paris", "jour",
            "age_h", "views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
            "follows", "profile_visits", "profile_activity", "ig_reels_avg_watch_time_s",
            "ig_reels_video_view_total_time_s", "reels_skip_rate_pct", "duree_s", "visionnage_pct",
            "taux_engagement_pct", "lien", "legende_debut"]
JOURS = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]


def valeur(m):
    if "values" in m and m["values"]:
        return m["values"][0].get("value")
    return (m.get("total_value") or {}).get("value")


def insights_media(mid, metriques):
    """Demande tout d'un coup ; si l'API refuse, retombe sur une requête par indicateur."""
    try:
        r = api("GET", f"{mid}/insights", metric=",".join(metriques))
        return {m["name"]: valeur(m) for m in r.get("data", [])}, []
    except ErreurAPI:
        pass
    res, refus = {}, []
    for m in metriques:
        try:
            r = api("GET", f"{mid}/insights", metric=m)
            for d in r.get("data", []):
                res[d["name"]] = valeur(d)
        except ErreurAPI as e:
            refus.append(f"{m}: {str(e)[:160]}")
    return res, refus


def tous_les_medias():
    champs = "id,caption,media_type,media_product_type,timestamp,permalink,like_count,comments_count"
    out, apres = [], None
    while True:
        p = {"fields": champs, "limit": 50}
        if apres:
            p["after"] = apres
        r = api("GET", f"{IG_USER_ID}/media", **p)
        out += r.get("data", [])
        apres = (r.get("paging") or {}).get("cursors", {}).get("after")
        if not apres or not (r.get("paging") or {}).get("next"):
            return out


def permissions():
    lignes = []
    try:
        r = api("GET", "me/permissions")
        for p in r.get("data", []):
            lignes.append(f"{p.get('permission')}: {p.get('status')}")
    except ErreurAPI as e:
        lignes.append(f"me/permissions indisponible : {e}")
    return lignes


def compte(maintenant):
    info = api("GET", IG_USER_ID, fields="username,followers_count,follows_count,media_count")
    ligne = {"date_paris": maintenant.astimezone(TZ).strftime("%Y-%m-%d"),
             "releve_utc": maintenant.strftime("%Y-%m-%d %H:%M"),
             "abonnes": info.get("followers_count"), "abonnements": info.get("follows_count"),
             "posts": info.get("media_count")}
    # Indicateurs du compte sur les dernières 24 h (total_value).
    for m in ["reach", "views", "accounts_engaged", "total_interactions", "profile_links_taps",
              "follows_and_unfollows"]:
        try:
            r = api("GET", f"{IG_USER_ID}/insights", metric=m, period="day", metric_type="total_value")
            ligne[m + "_24h"] = valeur(r["data"][0]) if r.get("data") else ""
        except ErreurAPI as e:
            ligne[m + "_24h"] = ""
            print(f"  compte/{m} refusé : {str(e)[:160]}")
    return ligne


SKIP_OK = [True]  # passe à False dès le premier refus : une seule requête de test par relevé


def skip_rate(mid):
    """Taux de « swipe » dans les 3 premières s (reels_skip_rate), si l'API le fournit."""
    if not SKIP_OK[0]:
        return ""
    try:
        r = api("GET", f"{mid}/insights", metric="reels_skip_rate")
        for d in r.get("data", []):
            return valeur(d)
    except ErreurAPI as e:
        print("reels_skip_rate indisponible :", str(e)[:160])
        SKIP_OK[0] = False
    return ""


def duree(num):
    """Durée du fichier reel.mp4 du dépôt (s), lue dans l'atome mvhd (sans ffprobe)."""
    f = ROOT / "posts" / str(num) / "reel.mp4"
    if not f.exists():
        return ""
    try:
        import struct
        b = f.read_bytes()
        i = b.find(b"mvhd")
        if i < 0:
            return ""
        v = b[i + 4]
        if v == 1:
            ts, d = struct.unpack(">IQ", b[i + 24:i + 36])
        else:
            ts, d = struct.unpack(">II", b[i + 16:i + 24])
        return round(d / ts, 1) if ts else ""
    except Exception:
        return ""


def main():
    STATS.mkdir(exist_ok=True)
    maintenant = datetime.now(timezone.utc)
    perms = permissions()
    (STATS / "permissions.txt").write_text(
        f"relevé {maintenant:%Y-%m-%d %H:%M} UTC · API {'graph.facebook.com' if FACEBOOK else 'graph.instagram.com'}\n"
        + "\n".join(perms) + "\n", encoding="utf-8")
    print("Permissions du jeton :", "; ".join(perms))

    num_par_id = {l["media_id"]: l["post"] for l in lire_calendrier() if l.get("media_id")}
    medias = tous_les_medias()
    print(f"{len(medias)} médias sur le compte")

    lignes, tous_refus = [], set()
    for m in medias:
        type_ = "REELS" if m.get("media_product_type") == "REELS" else "FEED"
        ins, refus = insights_media(m["id"], METRIQUES[type_])
        for r in refus:
            tous_refus.add(r.split(":")[0] + " (" + type_ + ")")
        pub = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
        pub_p = pub.astimezone(TZ)
        reach = ins.get("reach") or 0
        inter = ins.get("total_interactions")
        if inter is None:
            inter = (m.get("like_count") or 0) + (m.get("comments_count") or 0)
        ms = lambda k: round(ins[k] / 1000, 1) if isinstance(ins.get(k), (int, float)) else ""
        lignes.append({
            "releve_utc": maintenant.strftime("%Y-%m-%d %H:%M"),
            "post": num_par_id.get(m["id"], "?"),
            "media_id": m["id"],
            "type": "REEL" if type_ == "REELS" else ("CARROUSEL" if m.get("media_type") == "CAROUSEL_ALBUM" else "IMAGE"),
            "publie_le_paris": pub_p.strftime("%Y-%m-%d %H:%M"),
            "heure_paris": pub_p.strftime("%H"),
            "jour": JOURS[pub_p.weekday()],
            "age_h": round((maintenant - pub).total_seconds() / 3600, 1),
            "views": ins.get("views", ""), "reach": ins.get("reach", ""),
            "likes": ins.get("likes", m.get("like_count", "")),
            "comments": ins.get("comments", m.get("comments_count", "")),
            "shares": ins.get("shares", ""), "saved": ins.get("saved", ""),
            "total_interactions": ins.get("total_interactions", ""),
            "follows": ins.get("follows", ""), "profile_visits": ins.get("profile_visits", ""),
            "profile_activity": ins.get("profile_activity", "") if not isinstance(ins.get("profile_activity"), dict) else json.dumps(ins["profile_activity"]),
            "ig_reels_avg_watch_time_s": ms("ig_reels_avg_watch_time"),
            "ig_reels_video_view_total_time_s": ms("ig_reels_video_view_total_time"),
            "reels_skip_rate_pct": skip_rate(m["id"]) if type_ == "REELS" else "",
            "duree_s": "", "visionnage_pct": "",
            "taux_engagement_pct": round(100 * inter / reach, 1) if reach else "",
            "lien": m.get("permalink", ""),
            "legende_debut": (m.get("caption") or "").replace("\n", " ")[:80],
        })
    for l in lignes:
        if l["type"] == "REEL" and l["post"] != "?":
            d = duree(l["post"])
            l["duree_s"] = d
            w_ = l["ig_reels_avg_watch_time_s"]
            if d and isinstance(w_, (int, float)):
                l["visionnage_pct"] = round(100 * w_ / d)
    lignes.sort(key=lambda l: l["publie_le_paris"])
    jour = maintenant.astimezone(TZ).strftime("%Y-%m-%d")
    with (STATS / f"{jour}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES, delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    if tous_refus:
        print("⚠ Indicateurs refusés :", ", ".join(sorted(tous_refus)))

    c = compte(maintenant)
    fc = STATS / "compte.csv"
    anciennes = []
    if fc.exists():
        with fc.open(encoding="utf-8", newline="") as f:
            anciennes = [l for l in csv.DictReader(f, delimiter=";") if l["date_paris"] != c["date_paris"]]
    with fc.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(c.keys()), delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(anciennes + [c])
    print(f"✓ stats/{jour}.csv ({len(lignes)} médias) · abonnés : {c['abonnes']}")


if __name__ == "__main__":
    main()
