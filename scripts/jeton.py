#!/usr/bin/env python3
"""Vérifie le jeton Instagram et le renouvelle si possible.

- Toujours : teste que le jeton fonctionne (GET /me).
- Si --renouveler : appelle refresh_access_token (jeton âgé d'au moins 24 h et non expiré),
  écrit le nouveau jeton dans le fichier indiqué par --sortie (jamais dans les logs).
- Sinon, si JETON_CREE_LE (AAAA-MM-JJ) est fourni : échoue quand le jeton a plus de 50 jours,
  pour que GitHub t'envoie un email d'alerte avant l'expiration (60 jours).
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

VERSION = os.environ.get("IG_API_VERSION", "v25.0")


def get(url, params):
    try:
        with urllib.request.urlopen(f"{url}?{urllib.parse.urlencode(params)}", timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"✗ HTTP {e.code} : {e.read().decode(errors='replace')[:300]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--renouveler", action="store_true")
    ap.add_argument("--sortie")
    a = ap.parse_args()
    token = os.environ.get("IG_ACCESS_TOKEN") or sys.exit("IG_ACCESS_TOKEN non défini")

    if token.startswith("EA"):
        # Jeton de la connexion unifiée (Facebook Login for Business)
        ig = os.environ.get("IG_USER_ID", "17841459968326963")
        moi = get(f"https://graph.facebook.com/{VERSION}/{ig}", {"fields": "username", "access_token": token})
        print(f"✓ jeton valide pour @{moi.get('username')}")
        info = get(f"https://graph.facebook.com/{VERSION}/debug_token",
                   {"input_token": token, "access_token": token}).get("data", {})
        exp = int(info.get("expires_at") or 0)
        if exp == 0:
            print("✓ jeton sans date d'expiration : rien à renouveler")
        else:
            jours = (date.fromtimestamp(exp) - date.today()).days
            print(f"Jeton valable encore {jours} jours.")
            if jours <= 10:
                sys.exit("✗ Jeton à régénérer dans les 10 jours (Meta for Developers > API Instagram > Générer un token).")
        return

    moi = get(f"https://graph.instagram.com/{VERSION}/me", {"fields": "username", "access_token": token})
    print(f"✓ jeton valide pour @{moi.get('username')}")

    if a.renouveler:
        r = get("https://graph.instagram.com/refresh_access_token",
                {"grant_type": "ig_refresh_token", "access_token": token})
        jours = int(r.get("expires_in", 0)) // 86400
        print(f"✓ jeton renouvelé, valable {jours} jours")
        if a.sortie:
            with open(a.sortie, "w") as f:
                f.write(r["access_token"])
        return

    cree = os.environ.get("JETON_CREE_LE", "").strip()
    if cree:
        age = (date.today() - date.fromisoformat(cree)).days
        print(f"Jeton créé le {cree}, âge {age} jours (expiration à 60 jours).")
        if age >= 50:
            sys.exit("✗ Jeton à renouveler dans les 10 jours : suis la section « Renouveler le jeton » du guide.")
    else:
        print("JETON_CREE_LE non renseigné : impossible d'estimer l'expiration.")


if __name__ == "__main__":
    main()
