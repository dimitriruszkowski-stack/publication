#!/usr/bin/env python3
"""Publie sur Instagram les posts du calendrier dont l'heure est passée.

API : Instagram API with Instagram Login (graph.instagram.com), publication en 2 temps
(conteneur puis media_publish). Aucune dépendance externe : bibliothèque standard Python 3.9+.

Modes (--mode) :
  dry-run   (défaut) vérifie tout sans rien envoyer à Instagram : fichiers, légende,
            URL publiques des médias, jeton et quota si le jeton est fourni.
  conteneur crée les conteneurs chez Instagram (Instagram télécharge les médias et
            les valide) mais NE PUBLIE PAS. Les conteneurs expirent seuls en 24 h.
  live      publie réellement.

Sélection :
  sans --post : le plus ancien post « a_publier » dont l'heure est passée (1 seul par exécution).
  --post 07   : ce post précis, quelle que soit sa date (refusé s'il est déjà publié).
  --tous      : en dry-run ou conteneur, vérifie tous les posts « a_publier » du calendrier.

Variables d'environnement :
  IG_ACCESS_TOKEN  jeton longue durée (secret GitHub)
  MEDIA_BASE_URL   URL publique du dossier qui contient posts/ (ex. https://compte.github.io/depot)
  IG_API_VERSION   version de l'API (défaut v25.0)
"""
import argparse
import csv
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CALENDRIER = ROOT / "calendrier.csv"
POSTS = ROOT / "posts"
TZ = ZoneInfo("Europe/Paris")
API_VERSION = os.environ.get("IG_API_VERSION", "v25.0")
# Jeton « IGA… » (connexion Instagram) -> graph.instagram.com ;
# jeton « EAA… » (connexion unifiée / Facebook Login for Business) -> graph.facebook.com.
_TOKEN = os.environ.get("IG_ACCESS_TOKEN", "")
_BASE_DEFAUT = "https://graph.facebook.com" if _TOKEN.startswith("EA") else "https://graph.instagram.com"
GRAPH = os.environ.get("IG_GRAPH_BASE", _BASE_DEFAUT) + f"/{API_VERSION}"
FACEBOOK = "graph.facebook.com" in GRAPH
IG_USER_ID = os.environ.get("IG_USER_ID", "17841459968326963")  # @lafeuilledor.2027
CHAMPS = ["quand", "post", "statut", "publie_le", "media_id", "lien", "note"]
# Article L49 du Code électoral : aucune propagande la veille ni le jour du scrutin.
# Présidentielle 2027 : tours fixés aux 18 avril et 2 mai 2027 ; l'outre-mer d'Amérique vote
# le samedi, donc on bloque aussi le vendredi. Aucune publication (live) ces jours-là, heure de Paris.
JOURS_BLOQUES = {"2027-04-16", "2027-04-17", "2027-04-18", "2027-04-30", "2027-05-01", "2027-05-02"}
RETARD_MAX = timedelta(hours=24)  # au-delà, on ne rattrape pas : un humain replanifie


class ErreurAPI(Exception):
    pass


# ---------------------------------------------------------------- calendrier
def lire_calendrier():
    with CALENDRIER.open(encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f, delimiter=";"))
    for l in lignes:
        for c in CHAMPS:
            l.setdefault(c, "")
            l[c] = (l[c] or "").strip()
        l["post"] = l["post"].zfill(2)
    return lignes


def ecrire_calendrier(lignes):
    with CALENDRIER.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CHAMPS, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)


def heure(l):
    return datetime.strptime(l["quand"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)


# ---------------------------------------------------------------- post local
ABONNE_TOI = "🍂 Abonne-toi à @lafeuilledor.2027 : un démontage chiffré par jour."


def ajouter_abonne_toi(t):
    """Ajoute la ligne d'abonnement à toute légende qui ne l'a pas (règle Dimitri, 16/12/2026) :
    sous la ligne 👉, sinon avant « Sources : », sinon à la fin."""
    if "Abonne-toi" in t:
        return t
    lignes = t.split("\n")
    i = next((k + 1 for k, l in enumerate(lignes) if l.startswith("👉")), None)
    if i is None:
        i = next((k for k, l in enumerate(lignes) if l.startswith("Sources")), None)
        if i is not None:
            lignes[i:i] = [ABONNE_TOI, ""]
            return "\n".join(lignes)
        return t + "\n\n" + ABONNE_TOI
    lignes.insert(i, ABONNE_TOI)
    return "\n".join(lignes)


def decrire_post(num):
    d = POSTS / num
    if not d.is_dir():
        raise ValueError(f"dossier posts/{num} introuvable")
    legende = ajouter_abonne_toi((d / "legende.txt").read_text(encoding="utf-8").strip())
    # Option : posts/NN/collaborateurs.txt (1 compte par ligne, sans @, 3 max) -> invitation collab.
    fc = d / "collaborateurs.txt"
    collab = [l.strip().lstrip("@") for l in fc.read_text(encoding="utf-8").splitlines()
              if l.strip() and not l.startswith("#")] if fc.exists() else []
    slides = sorted(d.glob("slide*.jpg"), key=lambda p: int(re.search(r"\d+", p.stem).group()))
    reel = d / "reel.mp4"
    if reel.exists():
        couv = d / "couverture.jpg"
        return {"num": num, "type": "reel", "legende": legende, "collab": collab,
                "fichiers": [reel] + ([couv] if couv.exists() else [])}
    if not slides:
        raise ValueError(f"posts/{num} : aucune image slideN.jpg ni reel.mp4")
    if len(slides) > 10:
        raise ValueError(f"posts/{num} : {len(slides)} images, le carrousel API est limité à 10")
    return {"num": num, "type": "image" if len(slides) == 1 else "carrousel",
            "legende": legende, "collab": collab, "fichiers": slides}


def verifier_post(p):
    """Contrôles locaux : renvoie la liste des problèmes (vide si OK)."""
    pb = []
    t = p["legende"]
    if len(t) > 2200:
        pb.append(f"légende trop longue ({len(t)} > 2200 caractères)")
    if len(re.findall(r"(?<!\w)#\w+", t)) > 30:
        pb.append("plus de 30 hashtags")
    if len(p.get("collab", [])) > 3:
        pb.append("plus de 3 collaborateurs invités")
    if len(re.findall(r"(?<![\w/])@[\w.]+", t)) > 20:
        pb.append("plus de 20 mentions @")
    for f in p["fichiers"]:
        taille = f.stat().st_size
        if f.suffix == ".jpg":
            if taille > 8 * 1024 * 1024:
                pb.append(f"{f.name} dépasse 8 Mo")
            if f.read_bytes()[:3] != b"\xff\xd8\xff":
                pb.append(f"{f.name} n'est pas un vrai JPEG")
        if f.suffix == ".mp4" and taille > 300 * 1024 * 1024:
            pb.append(f"{f.name} dépasse 300 Mo")
    return pb


def url_publique(f):
    base = os.environ.get("MEDIA_BASE_URL", "").rstrip("/")
    if not base:
        raise ValueError("MEDIA_BASE_URL non défini")
    rel = f.relative_to(ROOT).as_posix()
    return f"{base}/{urllib.parse.quote(rel)}"


def verifier_url(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "verif-publication"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        return e.code, ""


# ---------------------------------------------------------------- API
def api(methode, chemin, **params):
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    if not token:
        raise ErreurAPI("IG_ACCESS_TOKEN non défini")
    params["access_token"] = token
    data = urllib.parse.urlencode(params).encode()
    url = f"{GRAPH}/{chemin}"
    if methode == "GET":
        req = urllib.request.Request(f"{url}?{data.decode()}")
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        corps = e.read().decode(errors="replace")
        try:
            err = json.loads(corps)["error"]
            msg = f"{err.get('message')} (code {err.get('code')}, sous-code {err.get('error_subcode')})"
        except Exception:
            msg = corps[:500]
        raise ErreurAPI(f"{methode} {chemin} → HTTP {e.code} : {msg}") from None


def attendre_conteneur(cid, max_s=600):
    debut = time.time()
    while True:
        r = api("GET", cid, fields="status_code,status")
        code = r.get("status_code")
        if code in ("FINISHED", "PUBLISHED"):
            return
        if code in ("ERROR", "EXPIRED"):
            raise ErreurAPI(f"conteneur {cid} en état {code} : {r.get('status')}")
        if time.time() - debut > max_s:
            raise ErreurAPI(f"conteneur {cid} toujours {code} après {max_s} s")
        time.sleep(20)


def creer_conteneurs(ig_id, p):
    """Crée le(s) conteneur(s) et renvoie l'id du conteneur à publier.

    Si Instagram refuse le conteneur alors que des collaborateurs sont invités,
    on recommence une fois sans invitation : le post sort quand même, sans collab."""
    if not p.get("collab"):
        return _creer_conteneurs(ig_id, p, {})
    try:
        return _creer_conteneurs(ig_id, p, {"collaborators": json.dumps(p["collab"])})
    except ErreurAPI as e:
        print(f"  ⚠ conteneur refusé avec les collaborateurs {p['collab']} ({e}) : nouvel essai sans invitation")
        return _creer_conteneurs(ig_id, p, {})


def _creer_conteneurs(ig_id, p, extra):
    if p["type"] == "reel":
        params = {"media_type": "REELS", "video_url": url_publique(p["fichiers"][0]),
                  "caption": p["legende"], "share_to_feed": "true", **extra}
        if len(p["fichiers"]) > 1:
            params["cover_url"] = url_publique(p["fichiers"][1])
        cid = api("POST", f"{ig_id}/media", **params)["id"]
        attendre_conteneur(cid)
        return cid
    if p["type"] == "image":
        cid = api("POST", f"{ig_id}/media", image_url=url_publique(p["fichiers"][0]),
                  caption=p["legende"], **extra)["id"]
        attendre_conteneur(cid, 120)
        return cid
    enfants = []
    for f in p["fichiers"]:
        enfants.append(api("POST", f"{ig_id}/media", image_url=url_publique(f),
                           is_carousel_item="true")["id"])
    for e in enfants:
        attendre_conteneur(e, 120)
    cid = api("POST", f"{ig_id}/media", media_type="CAROUSEL",
              children=",".join(enfants), caption=p["legende"], **extra)["id"]
    attendre_conteneur(cid, 120)
    return cid


def empreinte(texte):
    t = unicodedata.normalize("NFKC", texte or "")
    return re.sub(r"\s+", " ", t).strip()[:80]


def deja_publie(ig_id, p):
    """Garde-fou anti-doublon : cherche la légende parmi les 30 dernières publications."""
    r = api("GET", f"{ig_id}/media", fields="id,caption,permalink,timestamp", limit="30")
    cible = empreinte(p["legende"])
    for m in r.get("data", []):
        if empreinte(m.get("caption")) == cible:
            return m
    return None


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["dry-run", "conteneur", "live"], default="dry-run")
    ap.add_argument("--post")
    ap.add_argument("--tous", action="store_true")
    a = ap.parse_args()
    if a.tous and a.mode == "live":
        sys.exit("--tous est interdit en mode live (un seul post par exécution).")

    lignes = lire_calendrier()
    maintenant = datetime.now(TZ)
    modifie = False

    if a.mode == "live" and f"{maintenant:%Y-%m-%d}" in JOURS_BLOQUES:
        print(f"⛔ {maintenant:%Y-%m-%d} : veille ou jour de scrutin (art. L49 du Code électoral), aucune publication.")
        return

    if a.post:
        cibles = [l for l in lignes if l["post"] == a.post.zfill(2)]
        if not cibles:
            sys.exit(f"post {a.post} absent du calendrier")
        if cibles[0]["statut"] == "publie":
            sys.exit(f"post {a.post} déjà marqué publié ({cibles[0]['lien']})")
        cibles = cibles[:1]
    else:
        a_faire = sorted((l for l in lignes if l["statut"] == "a_publier"), key=heure)
        if a.tous:
            cibles = a_faire
        else:
            dus = [l for l in a_faire if heure(l) <= maintenant]
            for l in dus:
                if maintenant - heure(l) > RETARD_MAX:
                    l["statut"], l["note"] = "en_retard", f"non publié (prévu {l['quand']}), à replanifier"
                    print(f"⚠ post {l['post']} en retard de plus de 24 h : marqué en_retard")
                    modifie = True
            cibles = [l for l in dus if l["statut"] == "a_publier"][:1]

    if not cibles:
        print(f"Rien à publier à {maintenant:%Y-%m-%d %H:%M} (heure de Paris).")
        prochains = sorted((l for l in lignes if l["statut"] == "a_publier"), key=heure)[:3]
        for l in prochains:
            print(f"  prochain : post {l['post']} le {l['quand']}")
        if modifie and a.mode == "live":
            ecrire_calendrier(lignes)
        return

    token = bool(os.environ.get("IG_ACCESS_TOKEN"))
    ig_id = None
    if token:
        if FACEBOOK:
            ig_id = IG_USER_ID
            moi = api("GET", ig_id, fields="username")
        else:
            moi = api("GET", "me", fields="user_id,username")
            ig_id = moi.get("user_id") or moi["id"]
        quota = api("GET", f"{ig_id}/content_publishing_limit", fields="quota_usage,config")
        q = (quota.get("data") or [{}])[0]
        print(f"Compte @{moi.get('username')} · quota utilisé sur 24 h : "
              f"{q.get('quota_usage')} / {q.get('config', {}).get('quota_total', '?')}")
    elif a.mode != "dry-run":
        sys.exit("IG_ACCESS_TOKEN requis pour les modes conteneur et live.")

    echecs = 0
    for l in cibles:
        num = l["post"]
        try:
            p = decrire_post(num)
            pb = verifier_post(p)
            print(f"\n— post {num} ({p['type']}, {len(p['fichiers'])} fichier(s)), prévu {l['quand']}")
            print("  légende : " + p["legende"].splitlines()[0][:90])
            if os.environ.get("MEDIA_BASE_URL"):
                for f in p["fichiers"]:
                    u = url_publique(f)
                    st, ct = verifier_url(u)
                    ok = st == 200
                    print(f"  {'✓' if ok else '✗'} {u} → {st} {ct}")
                    if not ok:
                        pb.append(f"{f.name} inaccessible à son URL publique (HTTP {st})")
            else:
                print("  (MEDIA_BASE_URL absent : URL publiques non vérifiées)")
            if pb:
                raise ValueError(" ; ".join(pb))
            if a.mode == "dry-run":
                print("  ✓ prêt (dry-run : rien envoyé à Instagram)")
                continue
            if a.mode == "live":
                m = deja_publie(ig_id, p)
                if m:
                    print(f"  ⚠ déjà en ligne ({m.get('permalink')}) : je marque publié sans republier")
                    l.update(statut="publie", publie_le=m.get("timestamp", ""), media_id=m["id"],
                             lien=m.get("permalink", ""), note="détecté comme déjà publié")
                    modifie = True
                    continue
            cid = creer_conteneurs(ig_id, p)
            if a.mode == "conteneur":
                print(f"  ✓ conteneur {cid} validé par Instagram (non publié, expire dans 24 h)")
                continue
            try:
                mid = api("POST", f"{ig_id}/media_publish", creation_id=cid)["id"]
            except ErreurAPI:
                time.sleep(30)
                m = deja_publie(ig_id, p)  # media_publish peut échouer après avoir publié
                if not m:
                    raise
                mid = m["id"]
            lien = api("GET", mid, fields="permalink").get("permalink", "")
            l.update(statut="publie", publie_le=datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
                     media_id=mid, lien=lien, note="")
            modifie = True
            print(f"  ✓ PUBLIÉ : {lien}")
        except (ErreurAPI, ValueError, OSError) as e:
            echecs += 1
            print(f"  ✗ post {num} : {e}")
            if a.mode == "live":
                l["statut"], l["note"] = "erreur", str(e)[:300]
                modifie = True

    if modifie and a.mode == "live":
        ecrire_calendrier(lignes)
    if echecs:
        sys.exit(f"\n{echecs} post(s) en échec.")


if __name__ == "__main__":
    main()
