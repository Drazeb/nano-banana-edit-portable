# Nano Banana Edit

Skill outil — pont direct vers l'API **Gemini 2.5 Flash Image** (alias Nano Banana / NB2) pour retoucher des images depuis Claude Code, sans passer par l'interface web. Affiche les résultats dans un viewer HTML local avec auto-refresh + historique.

**Invocation** : `/nano-banana-edit`

**Statut** : outil partagé au niveau workspace `Claude Code/`, appelable depuis n'importe quel projet (BIG, LPG, Slides, Bot Chloé). Réutilise une seule installation et une seule clé API.

---

## RÈGLE OBLIGATOIRE — Analyse post-génération par comparaison stricte

**Après CHAQUE génération NB**, l'analyse du résultat doit être faite par **comparaison directe pixel-à-pixel avec la source**, jamais par inférence à partir du prompt.

**Anti-pattern à proscrire absolument** : « le prompt demandait X, donc je décris X comme acquis dans le résultat ». Cela produit des analyses faussement positives où l'orchestrateur invente des changements qui n'existent pas.

**Méthode obligatoire** :
1. Charger source et résultat à la même taille (1200px de large minimum)
2. Découper les 2 en zones identiques (au minimum 2 : moitié haute / moitié basse — idéalement 4-6 zones selon le besoin)
3. Lire chaque paire de crops source vs résultat
4. Décrire UNIQUEMENT les différences réellement observées entre les deux
5. Si aucune différence n'est observée sur une zone, le dire explicitement : « zone X : identique à la source »
6. NE PAS décrire ce qui était déjà présent dans la source comme s'il s'agissait d'un changement

**Format de rapport** :
| Zone | Source | Résultat | Différence observée |
|---|---|---|---|
| Foreground bas | description courte | description courte | quelle DIFFÉRENCE concrète |
| Mid-ground | … | … | identique / modifié de telle façon |
| etc. | | | |

**Pourquoi cette règle** : démontré empiriquement (projet Camille c3, mai 2026, itération palette B brouillard-phare-focus → v2). L'orchestrateur a affirmé des changements (« hills mieux définies », « brushwork plus marqué ») qui n'existaient pas dans le résultat. Cause : analyse en référence au prompt, pas au résultat. Détecté par l'utilisateur qui voyait l'image en grand et savait que rien n'avait changé.

**Conséquence pratique** : si NB Pro n'a apporté aucun changement réel (« itération à vide »), il faut le dire honnêtement et discuter d'une autre approche, pas inventer un succès.

---

## RÈGLE OBLIGATOIRE — 2 passes mono-objectif > 1 passe multi-objectif

**Avant tout appel**, identifier le nombre de tâches distinctes dans le prompt. Si > 1 → **décomposer en chaîne d'appels, un par tâche**.

Exemple correct : retoucher la palette ET restaurer le brushwork = 2 appels chaînés (passe 1 : palette → passe 2 : brushwork sur le résultat).

Exemple à éviter : combiner les 2 consignes en un seul prompt — le modèle hiérarchise mal, optimise pour la consigne dominante et néglige les autres.

**Pourquoi cette règle** : démontré empiriquement (projet Camille c3, mai 2026). La passe multi-objectif "hue shift + préservation brushwork" a produit la palette voulue mais lissé le brushwork. La passe mono-objectif suivante (restauration brushwork uniquement, sur la sortie de la passe 1) a parfaitement corrigé sans dégrader le reste.

**Structure d'un prompt mono-objectif** :
```
UNIQUEMENT [la tâche X précise].

ABSOLUTELY DO NOT CHANGE:
- [aspect 1 à préserver]
- [aspect 2 à préserver]
- [aspect 3 à préserver]
- ...

This is a [TÂCHE-TYPE]-ONLY operation, not a [autre tâche] change.
```

**Exception** : tâches très complémentaires et alignées sur la même intention (ex: "shift hue ET ajuster luminosité" sur la même zone) peuvent rester combinées. En cas de doute, séparer.

---

## RÈGLE OBLIGATOIRE — Tableau pré-génération

**Avant CHAQUE appel à `nb-edit.py`**, l'orchestrateur (Claude) doit afficher dans le chat un tableau récapitulatif et attendre une validation explicite :

```
┌─ Avant appel NB ───────────────────────────────────────────┐
│ Image source     : {chemin} ({taille})                     │
│ Session          : {chemin session}                        │
│ Output           : edit-{n:03d}.png                        │
│                                                            │
│ Modèle           : {alias} ({nom complet})                 │
│ Image size       : {1K/2K/4K} (NB Pro)                     │
│ Aspect ratio     : {valeur ou "source"} (NB Pro)           │
│ Temperature      : {valeur}  (0=déterministe, 2=max créa)  │
│ Top-P            : {valeur}                                │
│ Top-K            : {valeur}                                │
│ Seed             : {valeur ou "aléatoire"}                 │
│ Candidates       : {n}      (nombre de variantes)          │
│ Thinking budget  : {valeur ou "auto"}  (NB Pro)            │
│ Safety           : {off/low/medium/high}                   │
│                                                            │
│ Prompt :                                                   │
│   {prompt complet en clair, ligne par ligne}              │
└────────────────────────────────────────────────────────────┘
J'envoie ? (réponds "ok" ou corrige paramètres/prompt)
```

L'utilisateur peut alors :
- Dire « ok » / « go » → l'orchestrateur lance l'appel
- Corriger le prompt (« remplace X par Y ») → l'orchestrateur affiche un nouveau tableau et redemande
- Changer la source (« non, pars de l'original ») → idem

**Pourquoi cette règle** : transparence + opportunité de correction avant la dépense API + traçabilité. Aucune génération en aveugle, jamais.

**Exception** : si l'orchestrateur exécute une rafale prédéterminée (ex: prompt validé + N variations), il peut grouper l'affichage en un seul tableau qui décrit la batch.

---

## GUIDE DE PROMPTING DÉTAILLÉ

Pour les cas non-standards (dosage brushwork, itérations subtiles, transferts de style, dérivés de librairie, zone-focus, etc.), **consulter** `ref/nb-prompting-guide.md` AVANT de rédiger le prompt. Ce guide consolide les leçons empiriques accumulées sur les projets passés (techniques qui marchent, pièges à éviter, formats de prompt éprouvés).

**Le guide inclut** :
- 10 sections de prompting (dosage brushwork, mono-objectif, itérations à vide, dérivés de librairie, multi-image, préservation composition, zone-focus, faisceau lumière, paramètres défaut, format de prompt)
- **Section 11 — Framework librairie d'images atmosphère** : méthodologie complète pour dériver 7 types de visuels secondaires depuis un hero, 5 axes universels de variation, hiérarchie d'intensité à 4 niveaux (uniforme / mono+accents / modéré / dramatique), patterns vale.legal vs GIC, pièges spécifiques, format de prompt atmosphère, naming convention

À consulter notamment pour : génération d'une librairie complète d'images cohérentes (hero + visuels secondaires + atmosphères) pour un style-tile / site web.

À mettre à jour à chaque nouvelle leçon apprise.

---

## QUAND L'UTILISER

À chaque fois qu'un workflow demande de **retoucher une image existante** : changer la couleur de fond, ajouter du grain, modifier les tons, retirer/ajouter un élément, recadrer, etc. Tout ce qu'on faisait avant manuellement sur l'interface web NB.

**Skills qui doivent passer par ce skill** (auto-invocation) :
- `/visual-prompt` — toutes les corrections NB2 du workflow MJ → NB2 → Recraft

Le skill **ne génère pas** d'image à partir de zéro. C'est un éditeur — il prend une image source + un prompt de transformation, et produit l'image éditée.

---

## INVOCATION ET PARAMÈTRES

### Paramètres obligatoires

| Paramètre | Description |
|---|---|
| `--image` | Chemin absolu vers le JPG/PNG à éditer (image 1) |
| `--prompt` | Instruction de transformation en anglais (recommandé) |
| `--ref-image` | (optionnel, répétable) Image(s) de référence supplémentaires (image 2, 3…). NB Pro les voit en plus de la principale et peut s'en inspirer (ex: texture, palette, style). Référer à elles dans le prompt comme "image 1", "image 2"… |

### Paramètres de session (optionnels)

| Paramètre | Défaut | Description |
|---|---|---|
| `--session` | `{cwd}/nb-sessions/{timestamp}/` | Dossier de session |
| `--name` | `edit-{n:03d}` | Préfixe du fichier de sortie |

### Paramètres API (optionnels, tous forwardés à l'API Gemini)

| Paramètre | Plage | Défaut | Effet |
|---|---|---|---|
| `--model` | `nb1` / `nb2` / `nb-pro` / `<full-id>` | **`nb-pro`** | NB1 = `gemini-2.5-flash-image` (rapide, moins cher, 1024px max) · NB2 = `gemini-3.1-flash-image-preview` (intermédiaire, 1024px max) · **NB Pro = `gemini-3-pro-image-preview` (défaut, qualité max, supporte 1K/2K/4K, thinking)** |
| `--temperature` | 0.0 – 2.0 | 1.0 | 0 = déterministe, 2 = max créativité |
| `--top-p` | 0.0 – 1.0 | 0.95 | Nucleus sampling |
| `--top-k` | 1 – 100 | 40 | Top-K sampling |
| `--seed` | int | aléatoire | Reproductibilité (même prompt+image+seed = même output) |
| `--candidate-count` | 1 – 4 | 1 | Nombre de variantes générées en un appel (coût × N) |
| `--thinking-budget` | 0 – 32k | model auto | Tokens de réflexion (NB Pro / Gemini 3 uniquement, ignoré ailleurs) |
| `--image-size` | `1K` / `2K` / `4K` | **`2K`** | Résolution de sortie. **NB Pro uniquement** (ignoré sur NB1/NB2 qui sortent à ~1024px fixe). |
| `--aspect-ratio` | `1:1` / `3:4` / `4:3` / `9:16` / `16:9` / `2:3` / `3:2` | preserve source | Ratio de sortie. **NB Pro uniquement**. Si omis, NB Pro garde le ratio de l'image d'entrée. |
| `--safety-level` | `off` / `low` / `medium` / `high` | `medium` | Filtres de contenu (4 catégories : harcèlement, haine, sexuel, dangereux) |

### Ce qui n'est PAS contrôlable via l'API

- **Taille de sortie** : NB renvoie ~1024 px sur le plus grand côté en gardant le ratio de l'image d'entrée. Pour une taille précise, redimensionner en post-process (`sips`).
- **Style preset** : les dropdowns « vivid », « natural » de l'UI AI Studio sont du prompt engineering UI-only — passer le style explicite dans le prompt.

### Exemple d'appel direct

```bash
python3 "{workspace}/.claude/skills/nano-banana-edit/lib/nb-edit.py" \
  --image /chemin/source.jpg \
  --prompt "Make the background dark navy. Keep everything else strictly identical." \
  --session /chemin/projet/nb-sessions/camille-c3 \
  --model nb-pro \
  --temperature 0.3 \
  --thinking-budget 4096 \
  --seed 42
```

### Fichiers de sortie

Chaque appel produit :
- `{name}.png` — l'image éditée
- `{name}.png.params.json` — sidecar JSON avec tous les params utilisés (audit / reproductibilité)
- `{name}.png.prompt.txt` — sidecar texte avec le prompt seul (compat / lecture rapide)
- Si `candidate-count > 1` : `{name}.cand-1.png`, `{name}.cand-2.png`, … (la canonique reste `{name}.png` = première variante)

---

## FLOW D'EXÉCUTION

1. **Création de la session** (premier appel) :
   - Crée le dossier `nb-sessions/{ts}/` (ou celui spécifié)
   - Copie `viewer.html` dans la session
   - Lance un serveur HTTP local sur un port libre (Python `http.server`, détaché)
   - Ouvre `http://localhost:PORT/viewer.html` dans le navigateur par défaut
   - Le viewer poll `manifest.json` toutes les 1.5s

2. **Appel API** :
   - Lit la clé `GEMINI_API_KEY` dans `{skill}/.env`
   - POST à `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`
   - Modèle par défaut : `gemini-3.1-flash-image-preview` (Nano Banana 2)
   - Alternative : `gemini-2.5-flash-image` (NB1, moins cher) via `NB_MODEL=...`

3. **Sauvegarde et notification** :
   - Image sauvée en `{session}/edit-{n:03d}.png`
   - Prompt sauvé en sidecar `edit-{n:03d}.png.prompt.txt`
   - Ajout d'une entrée dans `manifest.json`
   - Le viewer détecte le manifest et affiche automatiquement la nouvelle image

4. **Reprise** (appels suivants dans la même session) :
   - Détecte que le serveur HTTP est déjà actif (via `.server-port`)
   - Ne le relance pas
   - Append au manifest

---

## VIEWER HTML

3 panels :
- **Gauche** : historique de la session (chaque génération avec timestamp + début de prompt)
- **Centre** : image courante, zoom à la molette / drag pour pan / double-clic pour fit
- **Droite** : contrôles (zoom −/+, fit, 100%, ouvrir fichier) + métadonnées (filename, timestamp, prompt complet, image source)

**Raccourcis clavier** : `+` zoom in, `−` zoom out, `0` fit.

Le viewer **n'a aucun bouton "générer"** — toutes les générations sont déclenchées par Claude Code (donc par toi/orchestrateur), pas par l'utilisateur via UI. Le viewer est en lecture seule.

---

## ORGANISATION DES OUTPUTS

Convention : la session est créée **dans le projet appelant**, pas dans le skill.

Exemples :
- Depuis BIG : `Brand Identity Generator/.claude/skills/brand-identity/outputs/{brand-session}/nb/`
- Depuis Visual Prompt : `{cwd}/nb-sessions/{nom-projet}/` ou `{visual-prompt-session-dir}/nb/`
- Standalone : `{cwd}/nb-sessions/{timestamp}/`

Les sessions sont **persistantes** — elles restent sur disque après la fin de la conversation pour archivage et reprise.

---

## SÉCURITÉ ET CLÉ API

- **Clé** dans `{skill}/.env` (chmod 600, non versionné — exclu par le `.gitignore` workspace)
- **JAMAIS** écrire la clé dans un fichier versionné, un output console, un commit
- Si la clé est exposée (chat, log, repo public), **la régénérer immédiatement** sur [Google AI Studio](https://aistudio.google.com/app/apikey)
- Modèle par défaut payant (`gemini-3.1-flash-image-preview`) — la facturation Google Cloud doit être active sur le projet API

**Coût indicatif** :
- Nano Banana (`gemini-2.5-flash-image`) : ~$0.039 par image
- Nano Banana 2 (`gemini-3.1-flash-image-preview`) : ~$0.067 par image

---

## ERREURS COURANTES

| Erreur | Diagnostic | Fix |
|---|---|---|
| `HTTP 404 model not found` | Nom de modèle obsolète | Vérifier `MODEL` dans `lib/nb-api.py` ; lister via `https://generativelanguage.googleapis.com/v1beta/models?key=KEY` |
| `HTTP 429 quota exceeded, limit: 0` | Facturation pas activée | Activer sur Google Cloud Console > Billing |
| `HTTP 400 invalid prompt` | Prompt trop long ou caractères non encodés | Raccourcir / vérifier l'encodage UTF-8 |
| Viewer noir / images vides | Serveur HTTP pas démarré (CORS bloquant fetch en `file://`) | Le skill lance automatiquement `python3 -m http.server` ; vérifier que le port n'est pas pris |
| Timeout (120s) | API lente / image trop lourde | Réduire la résolution source (< 2 Mo recommandé) ; retry |

---

## STRUCTURE DU SKILL

```
nano-banana-edit/
├── SKILL.md              ← ce fichier
├── .env                  ← GEMINI_API_KEY (chmod 600, non versionné)
├── lib/
│   ├── nb-api.py         ← client API minimal (un appel = une image)
│   ├── nb-edit.py        ← orchestrateur (session + serveur + viewer + API)
│   └── viewer.html       ← template du viewer
└── ref/
    └── (vide pour l'instant — placeholder pour guides futurs)
```

---

## TEST DE BON FONCTIONNEMENT

```bash
cd /tmp && python3 "/Users/charlesbezard/Library/CloudStorage/GoogleDrive-charles.bezard@gmail.com/Mon Drive/Claude Code/.claude/skills/nano-banana-edit/lib/nb-edit.py" \
  --image /chemin/vers/n_importe_quelle_image.jpg \
  --prompt "Add a small red dot in the center of the image. Keep everything else strictly identical." \
  --session /tmp/test-nb
```

Comportement attendu :
- Le viewer s'ouvre dans le navigateur sur `http://localhost:RANDOM/viewer.html`
- 5-10s plus tard : l'image éditée apparaît dans le viewer
- Le fichier est dans `/tmp/test-nb/edit-001.png` avec son sidecar `.prompt.txt`
