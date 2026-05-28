# Nano Banana Pro — Guide de prompting

Recueil empirique des techniques de prompting NB Pro (`gemini-3-pro-image-preview`), accumulé sur le projet Camille c3 (mai 2026) et étendu à mesure des usages futurs.

À consulter **avant chaque génération qui sort des cas standards** (recalibrage simple, transfert de style). Permet d'éviter de réapprendre les pièges déjà documentés.

---

## 1. Dosage du brushwork

### Problème observé
Quand on demande à NB Pro un sujet "painterly" sans préciser l'intensité, il tend à livrer du **post-impressionniste extrême** (Van Gogh « Nuit étoilée » avec swirls très marqués), même si la source est plus posée.

### Solutions empiriques

| Si tu veux | À INCLURE dans le prompt | À ÉVITER dans le prompt |
|---|---|---|
| Brushwork mesuré (Constable/Sargent) | "match the SAME LEVEL of brushwork visibility as the reference image", "restrained, mature painterly style", "Constable, John Singer Sargent, Caspar David Friedrich", "measured brushwork, NOT expressionist" | "Van Gogh", "Starry Night", "impasto", "swirling brushwork", "thick brush strokes" |
| Brushwork riche et expressif | "visible thick oil strokes", "swirling Van Gogh-style", "impasto ridges" | — |
| Brushwork moyen (entre les deux) | "visible brush marks throughout", "matching the painterly intensity of the SKY of the reference image" (référer à une zone précise comme étalon) | — |

### Règle clé : référents émotionnels > descripteurs techniques
**Citer un peintre** est plus efficace que de décrire le dosage : "like Constable" porte le bon registre, là où "subtle brushwork" est trop abstrait pour NB.

### Règle clé : "match the SKY of the reference image"
Référer à une **zone spécifique de l'image source** est plus efficace que des qualificatifs abstraits. NB peut visuellement extraire le bon niveau d'une zone et le propager.

---

## 2. Mono-objectif vs multi-objectif

### Règle absolue : 1 prompt = 1 consigne
Si la retouche demande plusieurs choses (palette ET brushwork ET composition), **décomposer en N appels chaînés**, jamais combiner.

### Pourquoi
NB Pro hiérarchise mal les consignes multiples. Il optimise pour la dominante et néglige les autres. Démontré sur Camille c3 : passe multi-objectif "hue shift + préservation brushwork" → bonne palette mais brushwork lissé. Passe mono-objectif suivante "restaure brushwork uniquement" → corrigé.

### Format prompt mono-objectif
```
UNIQUEMENT [la tâche X précise].

ABSOLUTELY DO NOT CHANGE:
- [aspect 1 à préserver]
- [aspect 2 à préserver]
- ...

This is a [TÂCHE-TYPE]-ONLY operation.
```

---

## 3. Itérations à vide

### Problème observé
NB Pro retourne parfois un résultat **quasi-identique à la source** alors qu'on lui a demandé une modification. C'est particulièrement fréquent pour les retouches subtiles de couleur ou de définition.

### Détection
Méthode obligatoire : **comparaison stricte source vs résultat zone par zone** (voir SKILL.md règle obligatoire). Ne jamais inférer du prompt.

### Remèdes
Si itération à vide :
1. **Reformuler avec verbes d'action forts** : « REPAINT », « ELIMINATE », « REMOVE » au lieu de « unify », « blend », « shift »
2. **Spécifier des cibles précises** : valeurs hex, hue degrees, ratios de saturation — pas des qualificatifs vagues
3. **Préciser la zone et l'action**: « repaint the entire sky zone (above the distant hill ridges) to a uniform #EDE6D6 » > « unify the sky »
4. **Augmenter le thinking budget** : 8192 → 12288 sur les retouches difficiles

### Exemple validé (Camille c3 palette B sky)
- Échec : "unify the sky color"
- Réussite : "REPAINT the entire sky zone in ONE uniform tone matching #EDE6D6. ELIMINATE all near-white cool zones. The ONLY variation allowed should be in the brushwork texture, NOT in the hue."

---

## 4. Dérivés de librairie (sujets nouveaux depuis un hero)

### Règle : sujets naturels uniquement (paysage)
Quand on dérive une librairie de visuels depuis un hero painterly de paysage, **rester dans les éléments naturels** : eau, ciel, brume, terre, végétation.

**À éviter** : sujets architecturaux (brique, maçonnerie, pierre taillée, mur, fenêtre). Démontré : la consigne "macro lighthouse stonework" a produit une image fantasy château médiéval AI-slop, même avec consigne palette/style stricte.

### Mécanisme
NB Pro associe automatiquement « stonework » / « masonry » / « brick » à des iconographies fantasy château (mossy, weathered). Activation involontaire d'un sous-registre.

### Exception
Le sujet principal du hero (le phare lui-même) reste OK en close-up — c'est le sujet de la marque. Mais éviter d'extrapoler vers des détails architecturaux invented (brique, mur intérieur).

---

## 5. Multi-image input pour transfert de texture / style

### Quand utiliser
Pour transférer une caractéristique précise (texture, brushwork density) d'une image vers une autre. L'API accepte plusieurs `inline_data` parts via `--ref-image`.

### Pattern
```
--image <image_principale_a_editer>
--ref-image <image_de_reference_caracteristique>
```

Prompt format :
> « Image 1 [main]: description courte. Image 2 [reference]: description courte de ce dont on veut hériter. Task: produce image 1 with the [caractéristique de image 2], keeping image 1's [autres caractéristiques]. »

### Piège
**Risque de contamination chromatique** : si la ref image a une palette différente, NB peut tirer la palette de la ref. Toujours préciser explicitement « keep image 1's exact colors, DO NOT pull toward image 2's palette ».

---

## 6. Préservation de la composition

### Règle : préciser la composition à préserver
Pour toute retouche qui n'est PAS un changement de composition, lister explicitement chaque élément à conserver dans une section "ABSOLUTELY DO NOT CHANGE" :

```
ABSOLUTELY DO NOT CHANGE:
- The composition (positions of [liste précise])
- The mini lighthouse silhouette
- The luminance distribution
- The aspect ratio and resolution
```

### Piège
Si on omet cette section, NB Pro peut "réinterpréter" la composition (déplacer le phare, élargir la rivière, etc.). Surtout vrai quand on demande des modifications de mood ou de palette.

---

## 7. Zone-focus (modification d'une zone seulement)

### Limite observée
Les consignes textuelles « lower half only », « only the sky », « do not change the upper half » ne sont **pas vraiment respectées** par NB Pro. Il retouche globalement avec une harmonisation qui touche aussi les zones censées rester intactes.

### Remèdes
1. Pour une vraie retouche localisée → **outil externe avec masque** (Photoshop, Photopea inpainting)
2. Si on insiste sur NB → formuler comme une instruction globale propagée d'une zone à l'autre : « propagate the brushwork quality of the sky to all zones » (plutôt que « modify the lower half only »)
3. Anticiper que la modification touchera l'ensemble malgré la consigne

---

## 8. Faisceau lumière / accent dans un visuel

### Règle : choisir la couleur du faisceau en fonction du fond, pas seulement de la palette

Le faisceau lumière doit **CONTRASTER** avec le fond pour être visible :
- Fond sombre (palette nocturne) → faisceau **chaud saturé** (amber `#FFB05A`, or `#D9A218`)
- Fond clair (palette diurne / morning) → faisceau **clair vers blanc** (cream pâle `#FFFCF5`) ou bien **plus saturé que le fond** pour ressortir

### Format gradient typique
```
linearGradient beam:
  0%   stop-color #COULEUR_BRILLANTE  opacity 1
  40%  stop-color #COULEUR_MID        opacity 0.6
  100% stop-color #COULEUR_FOND       opacity 0
```

L'opacité dégressive donne la fade naturelle vers la pointe.

---

## 9. Modèle et paramètres par défaut

### Défauts éprouvés
- `--model nb-pro` (qualité max, supporte image-size + thinking)
- `--image-size 2K`
- `--temperature 0.3-0.45` selon la liberté créative voulue (0.3 = fidélité max, 0.5 = sujet nouveau)
- `--seed 42` (reproductibilité)
- `--thinking-budget 8192` (raisonnement modéré, suffisant pour la plupart des cas)
- `--candidate-count 1` (économie ; augmenter à 2-3 pour explorer des variantes en un appel)

### Quand monter le thinking budget
- Retouches subtiles de couleur (16384+)
- Compositions nouvelles complexes (12288+)
- Si itération à vide observée précédemment

---

## 10. Format de prompt recommandé

Structure éprouvée :

```
[Préambule de style général]
Generate a new oil painting in [style intensity], matching the painterly intensity of [reference zone].

[Sujet précis]
Subject — [nom court du sujet]:
- [détail 1]
- [détail 2]
- [composition]
- [palette / mood]

[Critères critiques]
CRITICAL — [aspect important]:
- [contrainte 1]
- [contrainte 2]
- [anti-pattern à éviter]

[Préservations]
ABSOLUTELY DO NOT CHANGE:
- [liste détaillée]

[Tradition picturale]
Painterly tradition: [3-4 peintres référents].

[Format]
16:9 landscape format. Banner/transition use.
```

---

## 11. Framework librairie d'images atmosphère / dérivés depuis un hero

Méthodologie validée empiriquement pour construire une **librairie cohérente de visuels** à partir d'une image hero painterly. Permet d'alimenter un style-tile complet (sections hero + transitions + bandeaux atmosphère + détails) avec une patte stylistique unifiée.

### 11.1 Patterns observés sur les sites élite painterly

| Pattern | Site de référence | Caractéristiques | Coût |
|---|---|---|---|
| **Mono-visuel persistant** | vale.legal | 1 seul grand visuel painterly étalé sur toute la page en parallaxe | 1 image |
| **Multi-visuel cohérent** | generalintelligencecompany.com (GIC) | Hero principal + 3-5 visuels secondaires + diagrammes vectoriels, tous même patte | 5-7 images + schémas |

**Quand utiliser quoi** :
- Mono-visuel : marque avec un message unique contemplatif, landing page simple
- Multi-visuel : marque qui se décline (sections produit, équipe, témoignages, process)

Pour les marques qui ont besoin de structure narrative à plusieurs sections, **le pattern GIC est généralement plus adapté**.

### 11.2 Les 5 axes universels de variation

À partir du hero comme anchor, dériver des visuels secondaires en jouant sur 1-2 axes par variation :

| Axe | Variations | Exemple Camille |
|---|---|---|
| **Échelle** | Panoramique → Wide → Mid → Close-up → Macro | Vallée aérienne → Phare entier → Lanterne → Lentille |
| **Angle / POV** | Aerial · Eye-level · Low · Overhead · First-person | Vue aérienne (hero) → vue depuis le sommet du phare |
| **Moment** | Aube · Jour · Crépuscule · Nuit · Tempête | Nuit (hero) → Misty morning · Tempête · Sunrise |
| **Sujet / objet** | Sujet principal · Sub-narratif · Détail matière · Atmosphère pure | Phare → Vague sous lune → Brume entre collines |
| **Abstraction** | Figuratif riche → Figuratif simple → Semi-abstrait → Texture pure → Schéma | Hero → Macro halo abstrait → Schéma signalisation maritime |

### 11.3 Framework opérationnel : 7 types de visuels dérivables

À partir d'un hero painterly de paysage, dériver :

| # | Visuel | Axe travaillé | NB faisabilité |
|---|---|---|---|
| **1** | **Hero panoramique** (anchor) | — | (déjà existant) |
| **2** | **Close-up du sujet principal** (eye-level) | Échelle + angle | ✅ Bon |
| **3** | **Macro abstrait du sujet** (lumière, détail flou) | Échelle macro + abstraction | ✅ Bon — formuler comme abstrait, sans architecture identifiable |
| **4** | **Atmosphère pure** sans sujet identifiable (brume, vague, ciel) | Sujet (mood pur) | ✅ Bon |
| **5** | **Texture matière** naturelle (rocher, eau, mousse) | Échelle macro + détail | ⚠️ **EVITER les sujets architecturaux** (brique, pierre taillée, mur) → glisse vers fantasy château AI-slop. Privilégier matière naturelle uniquement |
| **6** | **Schéma vectoriel** (style Fig.1 papier scientifique) | Abstraction max | ❌ Hors NB — utiliser Figma / Illustrator / GPT SVG |
| **7** | **Variante temporelle** (autre moment du même paysage) | Moment | ✅ Mais ATTENTION POV — préciser explicitement si c'est « vue depuis » vs « vue de » (cf section 11.5) |

### 11.4 Hiérarchie d'intensité pour les atmosphères

Pour un même sujet (ex: ciel painterly), produire **plusieurs versions d'intensité** permet de couvrir tous les usages dans un style-tile :

| Niveau | Caractère | Usage style-tile |
|---|---|---|
| **N1 — Uniforme** | Quasi monochromatique, mono-tone, brushwork seul comme variation | Section content calme, fond derrière texte, bandeau silencieux |
| **N2 — Mono + accents subtils** | Mono-tone dominant + touches éparpillées d'une 2e couleur palette (CTA / accent) | Sections où on veut un rappel chromatique discret |
| **N3 — Variation modérée** | 2-3 tons de la palette, contraste modéré | Transition intermédiaire, fond légèrement plus présent |
| **N4 — Variation forte** | Multi-tons, contraste fort, mood dramatique | Section accroche / "vision" / hero secondaire |

**Workflow recommandé** : générer **N4 d'abord** (le plus expressif), puis dériver N3, N2, N1 par passes successives de **mono-objectif uniformisation** ou de **mono-objectif réduction de contraste**. Plus rapide que de générer chaque niveau de zéro.

### 11.5 Pièges spécifiques aux atmosphères

| Piège | Mécanisme | Antidote |
|---|---|---|
| **Sujet architectural → fantasy château** | "macro stonework", "brick", "masonry" activent l'imaginaire donjon | Sujets naturels uniquement (eau, ciel, brume, terre, végétation) |
| **"depuis le X" interprété comme "vue de X"** | NB voit le mot et fait apparaître le X dans le cadre au lieu d'adopter son POV | Formuler explicitement : "first-person view FROM, looking outward, we do NOT see X" |
| **Variation temporelle → recolorisation seule** | "même paysage à l'aube" produit juste un shift chromatique sans vrai changement narratif | Préciser ce qu'on veut voir de DIFFÉRENT (point de vue, autre élément narratif) |
| **Multi-image input → contamination palette** | Si la ref a une palette différente, NB pull la palette de la ref | Toujours préciser "DO NOT pull toward image 2's palette, keep image 1's exact colors" |
| **Itération atmosphère sur le même mood** | NB ne fait rien (itération à vide) si le delta est petit | Verbes d'action forts (REPAINT, ELIMINATE) + valeurs hex précises |

### 11.6 Format de prompt atmosphère

Structure éprouvée pour générer un visuel atmosphère cohérent avec un hero :

```
Generate a new oil painting in a hand-painted painterly style, matching the painterly intensity of the SKY of the reference image (not photo-smooth, not Van Gogh-extreme).

Subject — [type d'atmosphère, ex: macro abstract halo, mist between hills, river surface macro]:
- [3-5 détails du sujet précis, ancrés dans l'univers du hero]
- [composition / point de vue]
- [palette / mood spécifique]

CRITICAL — style calibration:
- Match the SAME LEVEL of brushwork visibility as the reference image
- Painterly tradition: Constable / John Singer Sargent / Caspar David Friedrich [adapter selon le mood]
- NOT Van Gogh's Starry Night extreme, NOT post-impressionist

Same palette as reference, same nocturne/diurne mood, same atmospheric depth.

[Aspect ratio approprié : 16:9 paysage pour bandeau, 1:1 pour card, 3:4 pour hero alternatif]
```

### 11.7 Naming convention recommandé

Pour la traçabilité d'une librairie atmosphère :

```
visuel-atmosphere-{paletteID}-{niveau-intensité}.png
```

Exemples :
- `visuel-atmosphere-paletteB-uniforme.png` (N1)
- `visuel-atmosphere-paletteB-parchemin-bordeaux.png` (N2 — variante explicite)
- `visuel-atmosphere-paletteB-doux.png` (N3)
- `visuel-atmosphere-paletteB-dramatique.png` (N4)

Permet à la session style-tile d'alterner librement entre niveaux pour rythmer le scroll.

---

## Annexe — Leçons par projet

### Camille c3 (mai 2026)
- **3 versions hero** générées depuis la même V3 (forest green V8, palette A bleu marine V14, palette B cream skybrush)
- **Librairie de 6 visuels secondaires** dérivés via mono-objectif (close-up phare, rivière macro, ciel nocturne macro, brouillard macro, halo abstrait macro, vue first-person depuis le phare)
- **4 versions d'intensité atmosphère palette B** : uniforme (N1) / parchemin-bordeaux (N2) / doux (N3) / dramatique (N4) — démontre l'efficacité du framework hiérarchique
- **2-3 itérations à vide** identifiées et résolues par reformulation directive (verbes d'action, hex précis)
- **Limites NB Pro identifiées** : retouches topographiques précises (élever une crête pour cacher la moitié d'un sujet) — NB ne sait pas exécuter
- **Multi-image input** : marche pour transférer le brushwork mais risque de contaminer palette / composition — à utiliser avec précaution
- Démontré que NB Pro peut générer des sujets vraiment nouveaux (close-up, macro abstrait) en gardant la patte stylistique, à condition de bien formuler

---

## Dernière mise à jour
2026-05-12 (Camille c3 — sanctuarisation framework librairie atmosphère + 4 niveaux d'intensité)
