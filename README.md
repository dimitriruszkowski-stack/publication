# Publication automatique Instagram · @lafeuilledor.2027

Ce dépôt publie tout seul les posts de `posts/` aux dates de `calendrier.csv`, via l'API officielle d'Instagram (Instagram API with Instagram Login, Graph API v25.0). Coût : 0 €. GitHub Actions vérifie le calendrier toutes les 15 minutes et publie au maximum un post par passage.

## Ce qui est automatisé, ce qui ne l'est pas
| | Automatique | Manuel (toi, sur le téléphone) |
|---|---|---|
| Images et carrousels (jusqu'à 10 slides) avec légende | ✓ | |
| Reels avec légende et couverture | ✓ possible, mais **sans son** | ✓ par défaut (statut `manuel`) |
| Son tendance sur un Reel | ✗ l'API ne donne pas accès à la bibliothèque musicale | ✓ |
| Épingler un post | ✗ pas d'endpoint | ✓ |
| Commentaires, réponses | ✗ volontairement exclu (risque de blocage) | ✓ |

Les Reels sont en `manuel` dans le calendrier : à l'heure prévue, tu les publies depuis l'app avec un son. Si tu préfères qu'ils partent seuls (muets), remplace `manuel` par `a_publier` sur leur ligne.

## Contenu
```
calendrier.csv                 ← le planning, à modifier directement sur GitHub
posts/NN/                      ← slide1.jpg… ou reel.mp4 + couverture.jpg, et legende.txt
scripts/publier.py             ← publication (modes dry-run / conteneur / live)
scripts/jeton.py               ← vérification et renouvellement du jeton
scripts/preparer.py            ← conversion PNG → JPEG pour de nouveaux posts (sur ton ordi)
.github/workflows/publier.yml  ← planification toutes les 15 min + bouton « Run workflow »
.github/workflows/jeton.yml    ← contrôle du jeton chaque lundi
.nojekyll                      ← nécessaire pour GitHub Pages
```

---

# Guide de mise en place (≈ 45 min, une seule fois)

## Étape 0 · Deux décisions d'anonymat, à prendre avant de commencer
1. **Le dépôt doit être public** : Instagram va chercher chaque image à une URL publique, et GitHub Pages n'est gratuit que pour les dépôts publics. Conséquences : (a) le nom du compte GitHub apparaît dans l'URL et sur la page du dépôt ; (b) les posts **futurs** sont visibles dans le dépôt avant leur publication (par quelqu'un qui le trouverait).
   → **Crée un compte GitHub dédié**, avec l'adresse email du compte Instagram, et un nom neutre (ex. `feuille-dor-2027`). N'utilise pas ton compte GitHub perso.
2. **Meta exige un compte Facebook pour créer une app développeur.** Le lien entre ce compte Facebook et le compte Instagram n'est visible que de Meta, pas du public. Un faux compte Facebook créé pour l'occasion est souvent suspendu par Meta, ce qui casserait l'app : le plus fiable est d'utiliser ton compte Facebook réel.

## Étape 1 · Vérifier le compte Instagram
- Le compte doit être **professionnel** (Créateur ou Entreprise). C'est déjà fait si tu as suivi `guide-creation-compte.md` (étape 12).
- **Aucune Page Facebook n'est nécessaire** avec cette méthode (Instagram Login).

## Étape 2 · Créer le dépôt GitHub
1. Connecté au compte GitHub dédié : **+** (en haut à droite) → **New repository** → nom `publication` → **Public** → **Create repository**.
2. Envoie le contenu du dossier `depot/` (décompresse `depot.zip`). Le plus simple : **GitHub Desktop** (gratuit) → *Clone* du dépôt vide → copie les fichiers dedans → *Commit to main* → *Push origin*.
   - Si tu passes par le site (**Add file → Upload files**, glisser-déposer) : le dossier `.github` et le fichier `.nojekyll` sont **cachés** sur Mac (Cmd + Maj + . dans le Finder pour les voir) et sur Windows (Affichage → Éléments masqués). Vérifie ensuite sur GitHub que `.github/workflows/publier.yml` existe.
3. **Settings → Pages** → *Source* : **Deploy from a branch** → branche `main`, dossier `/ (root)` → **Save**. Attends 1 à 2 minutes.
4. **Test** : ouvre `https://<compte>.github.io/publication/posts/12/slide1.jpg` dans un navigateur. Tu dois voir le visuel du post 12. Si c'est une page 404, attends encore 2 minutes, puis vérifie l'étape 3.

## Étape 3 · Créer l'app Meta et obtenir le jeton
Les libellés des écrans Meta changent souvent : si un intitulé diffère, prends l'équivalent le plus proche.
1. Va sur **developers.facebook.com** → connecte-toi avec Facebook → accepte de devenir développeur si c'est demandé.
2. **Mes apps → Créer une app**. Nom : neutre (ex. `Publication FD`). Cas d'usage : **« Gérer les messages et le contenu sur Instagram »** (ou « Autre » puis type **Business** si ce choix n'apparaît pas, puis ajoute le produit **Instagram**).
3. Dans le tableau de bord de l'app : **Instagram → Configuration de l'API avec connexion Instagram** (« API setup with Instagram login »).
4. Section **« Générer des jetons d'accès »** → **Ajouter un compte** → connecte-toi avec **@lafeuilledor.2027** → autorise les permissions (au minimum `instagram_business_basic` et `instagram_business_content_publish`).
   - Si Meta demande d'abord d'ajouter le compte comme testeur : **Rôles de l'app → Rôles → Testeurs Instagram → Ajouter** `lafeuilledor.2027`, puis dans l'app Instagram : **Paramètres → Apps et sites web → Invitations de testeur → Accepter**. Reviens ensuite à l'étape 4.
5. Clique **Générer le jeton** à côté du compte → copie le jeton (longue chaîne commençant souvent par `IG`). **Note la date du jour** : le jeton est valable 60 jours.
6. **Ne passe pas l'app en mode « Live » et ne demande aucune vérification (App Review)** : l'accès standard suffit pour publier sur un compte que tu gères.

> Le jeton donne le droit de publier sur le compte. Ne le colle nulle part ailleurs que dans le secret GitHub de l'étape 4 (pas dans un fichier, pas dans un message).

## Étape 4 · Brancher le jeton dans GitHub
Dépôt → **Settings → Secrets and variables → Actions**.
- Onglet **Secrets** → **New repository secret** :
  - `IG_ACCESS_TOKEN` = le jeton de l'étape 3.
- Onglet **Variables** → **New repository variable** (une par une) :
  - `MEDIA_BASE_URL` = `https://<compte>.github.io/publication` (sans `/` final)
  - `MODE_PUBLICATION` = `dry-run`
  - `JETON_CREE_LE` = la date de l'étape 3.5, au format `2026-12-14`

## Étape 5 · Tester sans rien publier (obligatoire)
Onglet **Actions** → (si GitHub le demande : *I understand my workflows, go ahead and enable them*) → **Publier sur Instagram** → **Run workflow**.
1. **Test 1 · dry-run** : mode `dry-run`, case *tous* cochée → **Run workflow**. Ouvre l'exécution → étape *Publier (ou vérifier)*.
   ✅ Attendu : `Compte @lafeuilledor.2027 · quota utilisé…`, puis pour chaque post des lignes `✓ https://… → 200 image/jpeg` et `✓ prêt`.
2. **Test 2 · conteneur** : mode `conteneur`, case *tous* cochée. Instagram télécharge et valide chaque média, mais **rien n'est publié** (les conteneurs disparaissent seuls en 24 h). Les Reels prennent 1 à 3 min chacun.
   ✅ Attendu : `✓ conteneur … validé par Instagram (non publié…)` pour chaque post. Vérifie sur le téléphone que le profil n'a pas bougé.
3. **Relecture humaine** : relis `calendrier.csv` (dates, ordre) et chaque `legende.txt` une dernière fois. Après publication, une légende ne se corrige que dans l'app, et un post supprimé reste visible dans les captures.
4. **Mise en production** : passe la variable `MODE_PUBLICATION` à `live`. À partir de là, chaque post `a_publier` part à son heure (avec 5 à 30 min de retard possible, GitHub ne garantit pas l'heure exacte).
   ✅ Comment savoir que ça marche : après la première heure prévue, la ligne du post dans `calendrier.csv` passe en `publie` avec le lien du post, et le post apparaît sur le profil.

**Arrêt d'urgence** : remets `MODE_PUBLICATION` à `dry-run` (effet immédiat au passage suivant), ou **Actions → Publier sur Instagram → ··· → Disable workflow**.

## Utilisation courante

### Modifier le calendrier
Sur GitHub : clique `calendrier.csv` → crayon ✏️ → modifie → **Commit changes**. Une ligne = un post :
```
quand;post;statut;publie_le;media_id;lien;note
2026-12-22 12:00;15;a_publier;;;;
```
- `quand` : `AAAA-MM-JJ HH:MM`, **heure de Paris**.
- `statut` :
  - `a_publier` : partira automatiquement.
  - `manuel` : le robot l'ignore, c'est toi qui publies (Reels avec son).
  - `publie` : rempli par le robot, avec la date, l'identifiant et le lien.
  - `erreur` : la publication a échoué, la raison est dans `note`. Le robot ne réessaie pas tout seul : corrige, puis remets `a_publier`.
  - `en_retard` : l'heure est dépassée de plus de 24 h (robot arrêté, par ex.). Change la date et remets `a_publier`.
  - tout autre mot (ex. `ignore`) : le post est mis de côté.
- Le calendrier fourni démarre le **mardi 15 décembre 2026 à 12 h** (lancement de 9 posts espacés de 15 min, dans l'ordre de `00-INDEX.md`), puis 4 posts par semaine jusqu'au 9 janvier. **Si tu as déjà publié certains posts à la main**, passe leur ligne en `publie` (ou supprime-la) avant de mettre `MODE_PUBLICATION` à `live`. Le robot a aussi un garde-fou : il ne republie pas une légende identique à l'une des 30 dernières publications du compte.

### Publier un post précis tout de suite
**Actions → Publier sur Instagram → Run workflow** → mode `live`, post `07` → **Run workflow**.

### Ajouter un nouveau post
1. Crée le dossier `posts/22/` avec `slide1.jpg`, `slide2.jpg`… (JPEG obligatoire, format 4:5 conseillé : 1080 × 1350) ou `reel.mp4` + `couverture.jpg`, et `legende.txt` (2 200 caractères et 30 hashtags maximum).
   Tes visuels sont en PNG ? `python scripts/preparer.py DOSSIER_DES_PNG posts` les convertit (ou demande-le à Claude).
2. Ajoute la ligne dans `calendrier.csv`.
3. Envoie les fichiers **au moins 10 minutes avant** l'heure prévue, pour laisser GitHub Pages les mettre en ligne.

## Renouveler le jeton (tous les 60 jours au plus)
Le workflow **Jeton Instagram** tourne chaque lundi.
- **Option A, automatique (recommandée)** : crée un jeton GitHub qui a le droit de modifier le secret.
  GitHub → photo de profil → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token** → *Repository access* : **Only select repositories** → `publication` → *Permissions* : **Secrets → Read and write** → expiration : 1 an → **Generate**. Ajoute-le dans le dépôt comme secret `GH_PAT`.
  Chaque lundi, le jeton Instagram est alors renouvelé pour 60 jours et le secret mis à jour. Seule échéance restante : le `GH_PAT` lui-même, dans un an.
- **Option B, manuelle** : sans `GH_PAT`, le workflow vérifie seulement le jeton et **échoue à partir de 50 jours** (GitHub t'envoie un email). Retourne alors à l'étape 3.5 (*Générer le jeton*), remplace le secret `IG_ACCESS_TOKEN` et mets à jour `JETON_CREE_LE`.

## En cas d'échec
GitHub t'envoie un email quand une exécution échoue. Ouvre-la : la ligne `✗` donne la raison renvoyée par Instagram.
| Message | Cause probable | Action |
|---|---|---|
| `code 190` ou *access token* | jeton expiré ou révoqué | régénérer (étape 3.5) |
| `→ 404` sur une URL, ou Instagram ne peut pas télécharger le média | fichier absent, GitHub Pages pas encore à jour, mauvais `MEDIA_BASE_URL` | ouvrir l'URL dans un navigateur, corriger, remettre `a_publier` |
| *aspect ratio* | image hors du format 4:5 à 1,91:1 | recadrer en 1080 × 1350 |
| quota `100 / 100` | plus de 100 publications API en 24 h | attendre |
| conteneur `ERROR` sur un Reel | format vidéo refusé | ré-encoder en H.264, 30 i/s, 9:16 (ou publier à la main) |

Si GitHub désactive le workflow planifié (cela arrive après 60 jours sans aucune activité sur un dépôt public), réactive-le dans **Actions**.

## Références (vérifiées le 11 déc. 2026)
- Publication de contenu : https://developers.facebook.com/docs/instagram-platform/content-publishing/ (JPEG uniquement, carrousel ≤ 10, 100 publications API par 24 h glissantes)
- Paramètres de `/media` : https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media (légende ≤ 2 200 caractères, 30 hashtags ; Reels MP4 H.264, 3 s à 15 min)
- Instagram Login, sans Page Facebook : https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login
- Renouvellement du jeton : https://developers.facebook.com/documentation/instagram-platform/reference/refresh_access_token
- Versions de la Graph API (v27.0 la plus récente, v25.0 utilisée ici et toujours prise en charge) : https://developers.facebook.com/documentation/development/graph-api/changelog
