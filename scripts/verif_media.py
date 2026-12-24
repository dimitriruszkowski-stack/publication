"""Vérification ponctuelle de médias publiés (lecture seule) : statut, insights."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from publier import api, ErreurAPI  # noqa: E402

for mid in sys.argv[1:]:
    print(f"== {mid}")
    try:
        print(api("GET", mid, fields="media_type,media_product_type,timestamp,permalink,like_count,comments_count,is_shared_to_feed"))
    except ErreurAPI as e:
        print("  erreur média :", e)
    try:
        print("  collaborateurs :", api("GET", f"{mid}/collaborators"))
    except ErreurAPI as e:
        print("  collaborateurs : erreur", e)
    for m in ["views", "reach", "likes", "shares", "saved", "ig_reels_avg_watch_time"]:
        try:
            r = api("GET", f"{mid}/insights", metric=m)
            print(" ", m, [v.get("values") or v.get("total_value") for v in r.get("data", [])])
        except ErreurAPI as e:
            print(" ", m, "erreur :", e)
    try:
        r = api("GET", f"{mid}/comments", fields="text,timestamp,like_count,replies{text}", limit=50)
        for c in r.get("data", []):
            print("  commentaire :", c.get("timestamp"), c.get("like_count"), "|", (c.get("text") or "").replace("\n", " ")[:200])
            for rep in (c.get("replies") or {}).get("data", []):
                print("    réponse :", (rep.get("text") or "").replace("\n", " ")[:200])
    except ErreurAPI as e:
        print("  commentaires : erreur", e)
