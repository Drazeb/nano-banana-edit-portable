# Nano Banana Edit — Instructions Claude Code

## Projet

Skill Claude Code partagé au niveau workspace. Sert de **primitive d'édition d'image** via l'API Gemini Image (alias Nano Banana / NB2). Invoqué par d'autres skills (notamment `/visual-prompt` dans BIG, `/generate-mini-deck` dans SPG) pour toute retouche d'image cible (couleur de fond, grain, tons, clair-obscur, ajout/retrait d'élément, recadrage, etc.).

Le skill **ne génère pas** d'image à partir de zéro — c'est un éditeur. Il prend une image source + un prompt de transformation et produit l'image éditée.

Invocation : `/nano-banana-edit`

## Structure du repo

```
nano-banana-edit-portable/
├── README.md                 ← Onboarding (setup clé API Gemini)
├── LICENSE                   ← MIT
├── CONTRIBUTING.md           ← Comment signaler bug / proposer + ⚠ sécurité clé API
├── CLAUDE.md                 ← Ce fichier
├── .env.example              ← Template pour configurer GEMINI_API_KEY
├── .gitignore                ← Exclut strictement .env et clés API
├── docs/
│   └── internal/             ← Logs de construction (vide pour l'instant)
├── scripts/
│   └── export-to-portable.sh ← Sync sandbox → portable avec triple protection clé API
└── .claude/skills/nano-banana-edit/
    ├── SKILL.md              ← Spec complète + règles obligatoires + paramètres
    ├── lib/
    │   ├── nb-edit.py        ← Orchestrateur Python
    │   ├── nb-api.py         ← Appel API Gemini (urllib stdlib)
    │   └── viewer.html       ← Viewer HTML auto-refresh
    └── ref/
        └── nb-prompting-guide.md  ← Guide prompting consolidé (11 sections + §11 framework atmosphère)
```

## Patterns techniques critiques

À respecter dans toute modification du skill :

- **Tableau pré-génération obligatoire** : avant chaque appel API, afficher un récap (image source / session / modèle / paramètres / prompt complet) et attendre validation explicite. Jamais de génération en aveugle.
- **2 passes mono-objectif > 1 passe multi-objectif** : décomposer toute tâche complexe en chaîne d'appels, 1 par tâche. Le modèle hiérarchise mal le multi-objectif.
- **Analyse post-génération par comparaison stricte** : décrire UNIQUEMENT les différences observées source vs résultat, jamais en référence au prompt. Anti-pattern : "le prompt demandait X, donc je décris X comme acquis dans le résultat" → produit des analyses faussement positives.
- **Verbes d'action forts pour les itérations à vide** : si NB ne fait rien (delta trop petit), utiliser REPAINT, ELIMINATE, etc. + valeurs hex précises.
- **Sujets architecturaux interdits pour les dérivés de paysage** : "stonework", "brick", "masonry" activent fantasy château. Privilégier matière naturelle (eau, ciel, brume, terre, végétation).
- **Multi-image input** : contamination palette possible — toujours préciser "DO NOT pull toward image 2's palette".

## Conventions de code

- **Commit messages** : Conventional Commits
- **Langue** : prompts en anglais (NB préfère), commentaires de code en français OK
- **Dépendances Python** : stdlib uniquement (urllib pour l'API). Pas d'ajout sans discussion.

## ⚠ Sécurité — clé API Gemini

**RÈGLE ABSOLUE** : ne JAMAIS commiter de `.env` contenant une clé API réelle.

Triple protection en place :
1. **`.gitignore`** exclut `.env`, `.env.*` (sauf `.env.example`), `*.key`, `*.pem`
2. **`scripts/export-to-portable.sh`** exclut explicitement ces patterns du rsync
3. **Vérification post-sync** : grep `AIza[A-Za-z0-9_-]{30,}` sur tout le repo après chaque sync. Si match hors `.env.example` → STOP, ne pas push, révoquer la clé.

Avant tout `git push` après modification, vérifier manuellement :

```bash
grep -rln "AIza[A-Za-z0-9_-]\{30,\}" . --include="*" | grep -v "/\.git/" | grep -v "\.env\.example"
```

Cette commande doit retourner 0 résultat. Sinon, **NE PAS PUSH** et révoquer la clé immédiatement sur https://aistudio.google.com/app/apikey.

## Outils externes du pipeline

- **API Gemini** (Google AI Studio) — l'unique upstream. Free tier disponible pour démarrer. Clé API obtenue sur https://aistudio.google.com/app/apikey
- **Python 3** (stdlib) — urllib pour les appels HTTP, json pour les payloads
- **Navigateur** — pour le viewer HTML local (auto-ouvert par le skill)

## Setup initial pour un nouveau user

```bash
git clone https://github.com/Drazeb/nano-banana-edit-portable.git ~/repos/nano-banana-edit-portable
cd ~/repos/nano-banana-edit-portable
cp .env.example .env
# Éditer .env avec une vraie clé Gemini
```

Le skill est ensuite invocable depuis n'importe quel projet Claude Code via `/nano-banana-edit` (s'il est dans le PATH Claude Code workspace shared).

Pour un démarrage rapide complet, voir [`README.md`](README.md).
