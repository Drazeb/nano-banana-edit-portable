# Nano Banana Edit

> Skill Claude Code — pont direct vers l'API **Gemini 2.5 Flash Image** (alias Nano Banana / NB2) pour retoucher des images depuis Claude Code, sans passer par l'interface web.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Skill **outil partagé** au niveau workspace, appelable depuis n'importe quel projet Claude Code (notamment [BIG-portable](https://github.com/Drazeb/BIG-portable) via `/visual-prompt`, ou seul pour des retouches ad hoc). Réutilise une seule installation et une seule clé API Gemini pour tous tes projets.

Sortie : viewer HTML local avec auto-refresh + historique session + sidecars de traçabilité.

## Quick start

```bash
# 1. Clone le repo
git clone https://github.com/Drazeb/nano-banana-edit-portable.git ~/repos/nano-banana-edit-portable

# 2. Configure ta clé API Gemini
cd ~/repos/nano-banana-edit-portable
cp .env.example .env
# Édite .env et remplace `your-key-here` par ta vraie clé
# (obtenir une clé : https://aistudio.google.com/app/apikey — free tier disponible)

# 3. Test rapide depuis un autre projet
cd ~/repos/BIG-portable  # ou tout autre repo Claude Code
claude
/nano-banana-edit
```

## Prerequisites

| Dépendance | Comment installer | Pourquoi |
|---|---|---|
| **macOS** | (déjà là) | Le skill utilise `open` pour ouvrir le viewer |
| **[Claude Code](https://claude.ai/code)** | Via l'app Claude | Le skill tourne dedans |
| **Git** | `brew install git` | Pour cloner + recevoir les mises à jour |
| **Python 3** | `brew install python` | `nb-edit.py` (orchestrateur) + `nb-api.py` (appel API) |
| **Clé API Gemini** | https://aistudio.google.com/app/apikey (gratuit pour démarrer) | L'API Gemini Image est l'unique upstream — sans clé, le skill ne fait rien |

## Setting up your Gemini API key

1. Va sur [Google AI Studio](https://aistudio.google.com/app/apikey) (gratuit, pas de carte bancaire requise pour démarrer)
2. Clique "Create API key" → copie la clé (commence par `AIza...`)
3. Dans le repo cloné :
   ```bash
   cp .env.example .env
   ```
4. Édite `.env` et remplace `your-key-here` par ta clé réelle :
   ```
   GEMINI_API_KEY=AIzaSyXXXXXXXXXXXXXXXXXXXXXXXX
   ```
5. **NE JAMAIS commiter `.env`.** Le `.gitignore` du repo l'exclut déjà, mais si jamais tu vois `git status` mentionner `.env`, vérifie deux fois avant d'add.

Si tu pousses accidentellement ta clé, **révoque-la immédiatement** sur https://aistudio.google.com/app/apikey et regénère-en une nouvelle.

## Comment ça s'invoque

Le skill est **appelé automatiquement par d'autres skills** quand ils ont besoin d'une retouche NB2 :

- Depuis BIG-portable, `/visual-prompt` invoque `/nano-banana-edit` pour toutes les corrections NB2 (couleur de fond, grain, tons, clair-obscur, retouche ciblée)
- Depuis SPG-portable (à venir), `/generate-mini-deck` peut l'invoquer pour calibrer les visuels des slides

Tu peux aussi l'invoquer **directement** dans Claude Code pour une retouche ad hoc :

```
/nano-banana-edit
```

Et fournir une image source + un prompt de transformation en langage naturel.

## Skills disponibles

| Skill | Invocation | Rôle |
|---|---|---|
| **nano-banana-edit** | `/nano-banana-edit` | Primitive d'édition d'image via API Gemini : 1 image source + 1 prompt → 1 image éditée. Viewer HTML local pour suivre les itérations en direct. |

## Modèles supportés

| Alias | Modèle Gemini | Caractéristiques |
|---|---|---|
| `nb1` | `gemini-2.5-flash-image` | Rapide, moins cher, 1024px max |
| `nb2` | `gemini-3.1-flash-image-preview` | Intermédiaire, 1024px max |
| **`nb-pro` (défaut)** | `gemini-3-pro-image-preview` | Qualité max, supporte 1K/2K/4K, thinking budget |

Sélection via `--model` au lancement (voir SKILL.md).

## Architecture interne

| Fichier | Rôle |
|---|---|
| `.claude/skills/nano-banana-edit/SKILL.md` | Spec complète du skill (16K) — règles obligatoires, paramètres, flow d'exécution |
| `.claude/skills/nano-banana-edit/lib/nb-edit.py` | Orchestrateur Python : crée la session, lance le serveur HTTP du viewer, appelle nb-api.py |
| `.claude/skills/nano-banana-edit/lib/nb-api.py` | Appel direct à l'API Gemini (urllib stdlib uniquement) |
| `.claude/skills/nano-banana-edit/lib/viewer.html` | Viewer HTML auto-refresh pour suivre les itérations |
| `.claude/skills/nano-banana-edit/ref/nb-prompting-guide.md` | Guide consolidé de prompting NB — 11 sections de techniques éprouvées + framework librairie atmosphère §11 (7 types × 4 niveaux d'intensité) |

## Lien avec BIG et autres outils

`nano-banana-edit` est conçu comme **outil workspace partagé** — il sert tous les projets Claude Code qui ont besoin de retouches NB2.

Conventions de chemins :

```bash
~/repos/nano-banana-edit-portable/    # ce repo
~/repos/BIG-portable/                 # Brand Identity Generator (utilise /visual-prompt → /nano-banana-edit)
~/repos/SPG-portable/                 # Slide Presentation Generator (peut l'utiliser)
```

Cloner les 3 côte à côte permet d'utiliser tous les skills de l'écosystème sans configuration supplémentaire.

## Mises à jour

```bash
cd ~/repos/nano-banana-edit-portable
git pull
```

Watch le repo GitHub pour recevoir les notifs de release.

## Contributing

Voir [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

[MIT](LICENSE) — utilisez, modifiez, distribuez librement, en gardant le copyright.

## Maintainer

Created and maintained by [Charles Bezard](https://github.com/Drazeb).
Built with [Claude Code](https://claude.ai/code).
