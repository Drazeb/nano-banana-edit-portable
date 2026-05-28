# Contributing

Merci de l'intérêt que vous portez à ce projet.

## Statut du projet

Ce projet est principalement maintenu par [Charles Bezard](https://github.com/Drazeb). Il évolue activement et la roadmap est dirigée par les usages internes.

Ce skill est un **outil partagé** : il est invoqué par d'autres skills (notamment `/visual-prompt` dans BIG-portable) et peut aussi être invoqué seul pour des retouches d'images ad hoc via l'API Gemini.

Les pull requests externes sont les bienvenues, mais merci d'ouvrir une issue de discussion **avant** d'investir du temps sur un changement non trivial.

## Signaler un bug

Ouvrez une [issue GitHub](../../issues) avec :

- Description du comportement observé vs attendu
- Modèle utilisé (`nb1` / `nb2` / `nb-pro` / autre)
- Le prompt complet envoyé à l'API (en anonymisant si besoin)
- Résultat de `python3 lib/nb-edit.py --help` pour la version
- Votre environnement : macOS version, Python version, version de Claude Code

## Proposer une amélioration

1. Ouvrez d'abord une issue **"discussion"** décrivant l'idée
2. Attendez un retour avant de coder
3. Une fois validé, ouvrez la PR contre `main` avec :
   - Conventional Commits (`feat:`, `fix:`, `refactor:`, `docs:`, etc.)
   - Description claire du **pourquoi**
   - Si la PR ajoute une leçon empirique sur l'API NB, mettre à jour `ref/nb-prompting-guide.md`

## Style

- Commentaires de code en français OK
- Le `SKILL.md` doit rester concis — externaliser dans `ref/` si une section dépasse ~50 lignes
- Pas d'ajout de dépendances Python sans discussion (le projet n'utilise que la stdlib + urllib aujourd'hui)
- Respecter les patterns critiques : tableau pré-génération obligatoire avant chaque appel, mode mono-objectif par défaut, analyse post-génération par comparaison stricte source vs résultat

## ⚠ Sécurité — clé API Gemini

**Ne JAMAIS commiter de `.env` contenant une clé API réelle.**

Le `.gitignore` du projet exclut déjà `.env` et `*.key`, mais une vérification manuelle s'impose avant chaque push :

```bash
grep -r "AIza\|GEMINI_API_KEY=[a-zA-Z]" . --include="*" | grep -v ".env.example" | grep -v "/\.git/"
```

Si cette commande retourne quoi que ce soit hors `.env.example` et la documentation, **NE PAS PUSH**. Investiguer et nettoyer avant.

Si une clé fuite quand même malgré les protections, **révoquer immédiatement** la clé sur https://aistudio.google.com/app/apikey et en regénérer une nouvelle. Puis nettoyer l'historique git si nécessaire.

## Tests

Pas de suite automatisée. Validation manuelle :
- Test d'un appel simple avec une image de test connue
- Vérification que le viewer HTML s'ouvre bien
- Vérification que les sidecars `.params.json` + `.prompt.txt` sont écrits
