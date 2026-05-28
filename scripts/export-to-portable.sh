#!/usr/bin/env bash
#
# export-to-portable.sh — Sync filtré du skill nano-banana-edit (workspace shared)
# vers ce repo portable.
#
# ⚠ CRITIQUE : ce repo est PUBLIC. Le fichier `.env` du sandbox contient
# `GEMINI_API_KEY=<clé réelle de Charles>`. TRIPLE protection contre la fuite :
#
#   1. RSYNC_EXCLUDES exclut explicitement `.env` et `.env.*`
#   2. `.gitignore` du repo portable exclut `.env`
#   3. Vérification post-sync via grep — alerte si "AIza..." ou "GEMINI_API_KEY=<valeur réelle>"
#      détecté dans le portable hors `.env.example`
#
# Si une clé fuit malgré tout : révoquer immédiatement sur
# https://aistudio.google.com/app/apikey et regénérer.
#
# Usage :
#   ./scripts/export-to-portable.sh             # dry-run par défaut (sûr)
#   ./scripts/export-to-portable.sh --apply     # exécute le sync pour de vrai
#   ./scripts/export-to-portable.sh --apply --verbose

set -euo pipefail

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────

SANDBOX="/Users/charlesbezard/Library/CloudStorage/GoogleDrive-charles.bezard@gmail.com/Mon Drive/Claude Code"
PORTABLE="$HOME/repos/nano-banana-edit-portable"

# Skills à inclure (un seul ici — c'est le skill workspace shared lui-même)
SKILLS_TO_PORT=(
  "nano-banana-edit"
)

# Anonymisation des marques clientes utilisées comme cas d'étude.
# Pseudonymes synchronisés avec BIG-portable et SPG-portable.
CLIENT_ANONYMIZATIONS=(
  "Les Alchimistes:Atelier Vermeil"
  "Alchimistes:Vermeil"
  "Jacques:Camille"
  "ChargePilot:VoltaPilot"
  "Chargepilot:Voltapilot"
)

# Pas de fichiers racine à porter (le skill se suffit à lui-même + on a notre
# propre LICENSE, README, CONTRIBUTING, CLAUDE.md à la racine du portable)
ROOT_FILES_TO_PORT=()

# Pas de dossiers racine à porter
ROOT_DIRS_TO_PORT=()

# Pas d'overrides "version publique" pour ce repo
PUBLIC_OVERRIDES=()
RSYNC_EXTRA_EXCLUDES_FROM_OVERRIDES=()

# ⚠ Exclusions critiques sécurité — ne JAMAIS modifier sans réflexion
RSYNC_EXCLUDES=(
  # ─── SECRETS — ne JAMAIS commiter ────────────────────────────────────
  ".env"
  ".env.local"
  ".env.*"
  "*.key"
  "*.pem"
  "credentials.json"
  "*-api-key*"

  # ─── .env.example est maintenu manuellement dans le portable ─────────
  # (pas dans le sandbox vu que Charles n'en a pas besoin localement)
  # → on l'exclut du rsync pour que --delete ne le supprime pas
  ".env.example"

  # macOS
  ".DS_Store"

  # Sessions outputs (jamais portées)
  "nb-sessions/"
  "outputs/"

  # Backups internes du sandbox
  "*.bak"
  "*.bak-pre-*"
  "*.backup"

  # Fichiers temporaires
  ".tmp-*"
  "*.tmp"
  "*.swp"

  # Python
  "__pycache__/"
  "*.pyc"
  ".pytest_cache/"

  # Node
  "node_modules/"

  # Logs
  "*.log"
)

# Couleurs terminal
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

# ─────────────────────────────────────────────────────────────────────────────
# PARSING DES ARGUMENTS
# ─────────────────────────────────────────────────────────────────────────────

APPLY=0
VERBOSE=0
for arg in "$@"; do
  case "$arg" in
    --apply) APPLY=1 ;;
    --verbose) VERBOSE=1 ;;
    -h|--help)
      grep -E '^# ' "$0" | head -20
      exit 0
      ;;
    *)
      echo "Argument inconnu : $arg"
      exit 1
      ;;
  esac
done

# ─────────────────────────────────────────────────────────────────────────────
# CHECKS PRÉALABLES
# ─────────────────────────────────────────────────────────────────────────────

if [ ! -d "$SANDBOX" ]; then
  echo -e "${RED}❌ Sandbox introuvable :${NC} $SANDBOX"
  exit 1
fi

if [ ! -d "$PORTABLE" ]; then
  echo -e "${RED}❌ Portable introuvable :${NC} $PORTABLE"
  exit 1
fi

if [ ! -d "$PORTABLE/.git" ]; then
  echo -e "${RED}❌ Le portable n'est pas un repo git${NC}"
  exit 1
fi

# ─────────────────────────────────────────────────────────────────────────────
# CONSTRUCTION DES OPTIONS RSYNC
# ─────────────────────────────────────────────────────────────────────────────

RSYNC_OPTS=(
  --archive
  --delete
  --human-readable
)

if [ "$APPLY" -eq 0 ]; then
  RSYNC_OPTS+=(--dry-run)
fi

if [ "$VERBOSE" -eq 1 ]; then
  RSYNC_OPTS+=(--verbose)
else
  RSYNC_OPTS+=(--itemize-changes)
fi

for exclude in "${RSYNC_EXCLUDES[@]}"; do
  RSYNC_OPTS+=(--exclude="$exclude")
done

# ─────────────────────────────────────────────────────────────────────────────
# BANNER
# ─────────────────────────────────────────────────────────────────────────────

echo
echo -e "${BOLD}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BOLD}║  nano-banana-edit (workspace shared) → portable repo         ║${NC}"
echo -e "${BOLD}╚══════════════════════════════════════════════════════════════╝${NC}"
echo
echo -e "  Sandbox  : ${BLUE}$SANDBOX${NC}"
echo -e "  Portable : ${BLUE}$PORTABLE${NC}"
echo

if [ "$APPLY" -eq 0 ]; then
  echo -e "${YELLOW}  ⚠ Mode DRY-RUN (aucun fichier modifié)${NC}"
  echo -e "${YELLOW}    Pour exécuter pour de vrai : ./scripts/export-to-portable.sh --apply${NC}"
else
  echo -e "${GREEN}  ✓ Mode APPLY (les fichiers vont être copiés)${NC}"
fi
echo

# ─────────────────────────────────────────────────────────────────────────────
# SYNC DES SKILLS
# ─────────────────────────────────────────────────────────────────────────────

echo -e "${BOLD}── Sync des skills ──${NC}"
for skill in "${SKILLS_TO_PORT[@]}"; do
  SRC="$SANDBOX/.claude/skills/$skill/"
  DST="$PORTABLE/.claude/skills/$skill/"

  if [ ! -d "$SRC" ]; then
    echo -e "  ${YELLOW}⚠ $skill — absent du sandbox, skip${NC}"
    continue
  fi

  echo -e "  ${BLUE}→${NC} $skill"
  mkdir -p "$DST"
  rsync "${RSYNC_OPTS[@]}" "$SRC" "$DST" | sed 's/^/      /'
done
echo

# ─────────────────────────────────────────────────────────────────────────────
# ANONYMISATION DES MARQUES CLIENTES
# ─────────────────────────────────────────────────────────────────────────────
# Convention synchronisée avec BIG-portable / SPG-portable : tout fichier
# porté qui mentionne un nom de marque cliente DOIT être anonymisé. Voir
# CLIENT_ANONYMIZATIONS en tête de script.

if [ "$APPLY" -eq 1 ] && [ ${#CLIENT_ANONYMIZATIONS[@]} -gt 0 ]; then
  echo -e "${BOLD}── Anonymisation des marques clientes ──${NC}"

  TARGET_FILES=$(find "$PORTABLE" \
    -type f \
    \( -name "*.md" -o -name "*.html" -o -name "*.py" -o -name "*.mjs" \
       -o -name "*.js" -o -name "*.css" -o -name "*.sh" -o -name "*.json" \
       -o -name "*.txt" -o -name "*.yml" -o -name "*.yaml" \) \
    -not -path "$PORTABLE/.git/*" \
    -not -path "$PORTABLE/scripts/export-to-portable.sh" \
    2>/dev/null)

  TOTAL_REPLACEMENTS=0

  for mapping in "${CLIENT_ANONYMIZATIONS[@]}"; do
    REAL="${mapping%%:*}"
    FAKE="${mapping##*:}"

    REAL_LOWER=$(echo "$REAL" | tr '[:upper:]' '[:lower:]')
    REAL_UPPER=$(echo "$REAL" | tr '[:lower:]' '[:upper:]')
    FAKE_LOWER=$(echo "$FAKE" | tr '[:upper:]' '[:lower:]')
    FAKE_UPPER=$(echo "$FAKE" | tr '[:lower:]' '[:upper:]')

    echo -e "  ${BLUE}→${NC} $REAL → $FAKE (+ variantes lower/UPPER)"

    COUNT=0
    while IFS= read -r file; do
      [ -z "$file" ] && continue
      MATCHES=$(perl -pi -e "
        BEGIN { \$c=0; }
        \$c += s/\Q$REAL\E/$FAKE/g;
        \$c += s/\Q$REAL_LOWER\E/$FAKE_LOWER/g;
        \$c += s/\Q$REAL_UPPER\E/$FAKE_UPPER/g;
        END { print STDERR \$c if \$c > 0; }
      " "$file" 2>&1 1>/dev/null || true)
      if [ -n "$MATCHES" ]; then
        COUNT=$((COUNT + MATCHES))
      fi
    done <<< "$TARGET_FILES"

    if [ "$COUNT" -gt 0 ]; then
      echo -e "      ${GREEN}✓${NC} $COUNT remplacements"
      TOTAL_REPLACEMENTS=$((TOTAL_REPLACEMENTS + COUNT))
    else
      echo -e "      (aucune occurrence)"
    fi
  done

  echo -e "  ${BOLD}Total : $TOTAL_REPLACEMENTS remplacements${NC}"
  echo
fi

# ─────────────────────────────────────────────────────────────────────────────
# CHECKS POST-SYNC (uniquement en mode apply)
# ─────────────────────────────────────────────────────────────────────────────

if [ "$APPLY" -eq 1 ]; then
  echo -e "${BOLD}── Vérifications post-sync ──${NC}"

  # 1. ⚠ CRITIQUE — Aucune clé API Gemini n'a fui
  echo -ne "  Aucune clé Gemini exposée... "
  LEAKS=$(grep -rln "AIza[A-Za-z0-9_-]\{30,\}" "$PORTABLE" 2>/dev/null \
    | grep -v "/\.git/" \
    | grep -v "/\.env\.example" \
    || true)
  if [ -z "$LEAKS" ]; then
    echo -e "${GREEN}✓${NC}"
  else
    echo -e "${RED}✗ FUITE DÉTECTÉE — NE PAS PUSH${NC}"
    echo -e "  ${RED}Fichiers compromis :${NC}"
    echo "$LEAKS" | sed 's/^/    /'
    echo -e "  ${RED}→ Révoquer la clé immédiatement sur https://aistudio.google.com/app/apikey${NC}"
    exit 1
  fi

  # 2. Aucun .env réel n'a été porté
  echo -ne "  Aucun .env réel exposé... "
  ENV_LEAKS=$(find "$PORTABLE" -name ".env" -not -path "$PORTABLE/.git/*" 2>/dev/null || true)
  if [ -z "$ENV_LEAKS" ]; then
    echo -e "${GREEN}✓${NC}"
  else
    echo -e "${RED}✗${NC}"
    echo "$ENV_LEAKS" | sed 's/^/    /'
    exit 1
  fi

  # 3. .env.example bien présent
  echo -ne "  .env.example présent... "
  if [ -f "$PORTABLE/.env.example" ]; then
    echo -e "${GREEN}✓${NC}"
  else
    echo -e "${YELLOW}⚠ .env.example absent — à créer manuellement${NC}"
  fi

  # 4. Aucun .bak parasite
  echo -ne "  Aucun fichier *.bak-pre-*... "
  BAKS=$(find "$PORTABLE" -name "*.bak-pre-*" 2>/dev/null || true)
  if [ -z "$BAKS" ]; then
    echo -e "${GREEN}✓${NC}"
  else
    echo -e "${RED}✗${NC}"
    echo "$BAKS" | sed 's/^/    /'
  fi

  # 5. Taille raisonnable
  echo -ne "  Taille du repo... "
  SIZE=$(du -sh "$PORTABLE" | cut -f1)
  echo -e "${BLUE}$SIZE${NC}"

  echo
  echo -e "${BOLD}── Prochaines étapes ──${NC}"
  echo -e "  ${BLUE}cd $PORTABLE${NC}"
  echo -e "  ${BLUE}git status${NC}             # voir les changements"
  echo -e "  ${BLUE}git diff${NC}               # détail des modifs"
  echo -e "  ${BLUE}git add -A${NC}             # stager"
  echo -e "  ${BLUE}git commit -m \"...\"${NC}    # committer"
  echo -e "  ${BLUE}git push${NC}               # publier sur GitHub"
  echo
fi
