#!/usr/bin/env python3
"""Affiche l'horodatage Unix du prochain post « a_publier » du calendrier (rien s'il n'y en a pas)."""
import csv
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

f = Path(__file__).resolve().parent.parent / "calendrier.csv"
lignes = [l for l in csv.DictReader(f.open(encoding="utf-8"), delimiter=";") if l["statut"] == "a_publier"]
if lignes:
    q = min(datetime.strptime(l["quand"], "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("Europe/Paris")) for l in lignes)
    print(int(q.timestamp()))
