# ATLAS : fiche de conception

> Document de référence à relire en début de tâche et à mettre à jour après chaque changement (voir « Journal »).

## 1. Identité
- Application : ATLAS, « Personal Operating System ». Interface en français.
- Format : un seul fichier HTML (CSS et JS en ligne, environ 3 600 lignes). Aucune bibliothèque externe, sauf une feuille de style Google Fonts.
- Fichier de travail : `/home/claude/atlas/index.html`
- Original de l'utilisateur (intact) : `/mnt/user-data/uploads/e6710527-ATLAS___Personal_Operating_System.html`
- Artefact publié (privé) :
  - slug : `1c7a51c6-03c0-46c8-a7c3-3b15eede2dae`
  - URL : https://claude.ai/artifact/4WxiLENZrhcL86MEqgnG9B
  - version courante : `1795891698-f24c`
  - capacités déclarées : `db`, `user`
  - contrat : 0.2.99, icône « Chart »

## 1 bis. Hébergement GitHub Pages + PWA (en ligne)
- Dépôt : https://github.com/jujucln51-jpg/Atlas (public, branche `main`), cloné dans `/home/claude/atlas-repo`. Site : https://jujucln51-jpg.github.io/Atlas/ (Pages activé à la main : Settings > Pages > Deploy from a branch > main > / root).
- Fichiers : `index.html` (app + balises PWA), `manifest.webmanifest`, `sw.js` (cache hors-ligne, `VERSION` à changer à chaque mise en ligne), `icons/`, `.nojekyll`, `README.md`, `CONCEPTION.md`.
- Installation : Mac faite (Safari > Fichier > Ajouter au Dock). Téléphone : à faire (Safari > Partager > Sur l'écran d'accueil).
- Workflow : `git pull`, modifier `index.html`, incrémenter `VERSION` dans `sw.js`, commit (avec les lignes Co-Authored-By et Claude-Session), push sur `main`. Le site se met à jour en ~1 min.
- Sync Supabase ACTIVE et testée par l'utilisateur (projet `apdcwunulakkylcyspgm`, clé publishable dans `SB_KEY` ; ne jamais mettre la clé secrète ; GRANT select/insert/update à `authenticated` nécessaire ; confirmation e-mail active, Site URL = URL Pages) : table `atlas_state(user_id, data jsonb, updated_at bigint)` + RLS, auth e-mail/mot de passe via REST, `SB.sess.base` = dernier `updated_at` synchronisé ; l'autre appareil prime s'il a écrit depuis. Export/import JSON dans Paramètres > Données.
- Décisions en attente : synchronisation entre appareils (données dans le navigateur de chaque appareil), qui est « administrateur » hors artefact (`isAdmin`), quels bugs B1–B10 corriger.

## 2. Procédure de modification
1. Modifier `/home/claude/atlas/index.html` (Edit, ou script Python pour les remplacements multiples).
2. Vérifier la syntaxe JS (extraire le `<script>` et le passer à `new Function` avec node).
3. Republier avec `publish_files` (mode `patch`, `slug`, `base_version` = version courante), ou `edit_version` pour un petit remplacement de texte.
4. Noter la nouvelle version ci-dessus et ajouter une ligne au journal.

## 3. Contraintes de la plateforme (artefact)
- `alert`, `confirm`, `prompt` sont bloqués : utiliser `modal()` ou `askDel(msg, fn)`.
- Les capacités `db` et `user` doivent rester déclarées (`declare_capabilities`) après publication.
- La page utilise `db`, donc pas de miniature automatique (à définir par le menu Partager).
- Le CSP bloque `fetch` vers d'autres hôtes : la météo (Open-Meteo, géocodage, BigDataCloud) échoue proprement (`WXERR.net`) et la saisie manuelle reste possible. La géolocalisation peut être refusée.
- Le stockage navigateur sert de secours seulement.

## 4. Architecture
- **État** : un objet global `S`, sauvegardé dans localStorage `atlas.v1` et recopié dans `db` à `data/users/<userId>/atlas` (`dbDoc.set({json, updatedAt})`).
- **Capacités** : `claude.use('db')`, `claude.use('user')` ; `user.isOwner()` définit `isAdmin`.
- **Tableau de bord** : grille de 12 colonnes à widgets positionnés en absolu, avec glisser-déposer, redimensionnement, mode édition par appui long, bouton d'ajout flottant et bibliothèque de widgets.
- **Widgets** (registre `WT`) : calendar, sport, goal, goals, weather, tasks, habits, note, projects, brain, finance, notes, habit.
- **Vues** : dashboard, notes, brain, goals, calendar, finance, sport, habits, projects, settings, subs, office (admin).
  - brain (renommé « Cortex » partout dans l'interface ; l'identifiant interne reste `brain`) : graphe 3D à forces sur canvas (recherche, urgence, liens, panneau de création de notes, tâches, objectifs, événements et catégories).
  - finance : donut de budget, portefeuilles, planification du mois suivant.
  - sport : programmes, séances, estimateur de durée.
  - habits : fréquence, quantité, séries, carte de chaleur.
  - projects : modèles, assistant guidé, mode solo.
- **Thèmes** (`THEMES`) : noir, ivoire, minuit, émeraude, bordeaux, marbre (shaders WebGL), verre, aurore. Effets de curseur : comète, traîne, étoiles, rideau.
- **Formules** : `PLAN_RANK`, `VIEW_TIER`, `WIDGET_TIER` (free, plus, atlas, admin), avec aperçu admin.
- **Citations** : tableau `QUOTES`, rotation quotidienne (changement à 5 h), édition admin.
- **Météo** : Open-Meteo plus géocodage via `fetch` ; ville par défaut Nice, 14°.

- **Blocs modifiables des autres onglets** (même geste que l'accueil) : code juste avant `viewDash`, préfixe `b*`.
  - Vues concernées (`BV`) : notes, calendar, sport, goals, habits, projects, finance, settings. Pas le Cortex, le bureau ni les abonnements.
  - Un « bloc » = enfant direct de `#view` (hors `.vh`), ou enfant d'un conteneur `cols/gg/hst/hbg/pgm` (rendu en `display:contents` quand la disposition est active). Clé de bloc : `index:première-classe`.
  - Disposition stockée dans `S.vl[vue][clé] = {x,y,w,h}` (grille 12 colonnes, case = 24 px de haut, espace 16 px). Initialisée à partir de la position réelle des blocs.
  - Appui long (560 ms) sur un bloc → mode `bedit` (classe `body.bedit`, barre `#bbar` avec Réinitialiser / Terminé). Déplacement : glisser le bloc. Redimensionnement : coin bas droit. Réutilise `resolve()` de l'accueil.
  - Sans modification, la vue reste en flux naturel (la disposition est supprimée si rien n'a bougé). Un `MutationObserver` sur `#view` réapplique la disposition après chaque rendu (`bApply`).
  - Écran étroit (≤ 760 px) : désactivé, les blocs restent empilés.
  - Test automatisé possible avec Playwright + `/usr/bin/google-chrome` (voir `/tmp/t.py`, non conservé).

- **Programmes détaillés multi-sports** (`workoutForm`, `wkEst`, `segCalc`, `PRS`) :
  - Un programme (`S.workouts[]`) a un champ `sport` : gym (défaut, ancien format), run, swim, bike, walk, cardio. `exercises[]` contient soit des exercices (séries, répét., repos), soit des blocs d'endurance.
  - Bloc d'endurance : `kind`, `reps` (1 = d'un coup), cible `tg` ('d' distance `dv`+`du` / 't' durée `tv`+`tu` s/min/h), `pace` (allure /km ou /100 m ; vitesse km/h pour le vélo), `zone` Z1 à Z5, récup `rt` ('t' secondes / 'd' mètres) + `rv` + `rs` (trot, marche, arrêt), natation : `stroke` et `equip`, `dp` dénivelé, `note`, `name` (titre généré).
  - Estimation : durée et distance (allure par défaut 6:00/km course, 12:00/km marche, 2:12/100 m natation, 25 km/h vélo, signalée comme supposée). Les affichages (séances, widget accueil, listes) passent par `wkCount`, `wkMeta`, `wkLine`, `wkIc`.
  - Formulaire : puces de sport, boutons de blocs prédéfinis (fractionné court/long, 30/30, côtes, 10 × 50 m, sortie 100 km, sortie 3 h…), puces de distances rapides (course, natation). Chaque sport garde sa liste en mémoire pendant l'édition.

- **Cortex : disposition compacte** (`bnBuild`, `bnStep`, constante `RP`) :
  - Longueur des liens calculée par branche (`e.l`) : feuille→catégorie `38+9√n`, catégorie→catégorie `100+24(√n1+√n2)` ; chaque catégorie a un rayon `bs` qui sert à les empêcher de se chevaucher.
  - Répulsion à trois niveaux (`RP` = catégorie/catégorie 230, catégorie/feuille 45, feuille/feuille 12), gravité en z renforcée (`.02`) pour aplatir le réseau.
  - Les feuilles sont visibles dès le cadrage global tant qu'il y a ≤ 260 éléments (`leafAll`) ; au-delà elles apparaissent au zoom 1,15. Étiquettes des feuilles à partir du zoom 1,9.
  - Testé avec 12, 60 et 160 fiches : tout reste visible d'un coup d'œil, les branches grossissent avec leur contenu.

## 5. Écarts par rapport à l'original
- Ajout de `askDel(msg, fn)` (basé sur `modal()`) avant la section « formulaires métier ».
- Quatre `confirm()` remplacés par `askDel` : suppression d'un point (objectif), d'un programme détaillé (`workoutForm`), d'une fiche (`viewBrainList`, `data-bdel`), d'un projet (`projDetail`, `#pdel`).
- « Second cerveau » renommé en « Cortex » (textes, navigation, widget, recherche, plan atlas). Identifiants internes (`brain`, `bn-*`) inchangés.
- Vue Cortex plein écran : règle CSS d'origine cassée (liste de sélecteurs coupée) qui laissait `#amb` et `.planet` visibles. Elle masque maintenant `#amb`, `.planet`, `.foil`, `#fxc` (effets de curseur) en mode `bn-full`. La barre latérale est noire, sans flou ni bordure. En zoom profond (`bn-deep`, hors survol du bord gauche), la scène passe à `left:0` et tout l'écran est noir.
- Rien d'autre n'a été changé.

## 6. Bugs connus et points à surveiller (audit du 2026-11-28, version `1795891698-f24c`)
Rien n'est corrigé : chaque point attend la décision de l'utilisateur (« exécute » ou « laisse »).

| N° | Gravité | Constat | Correction proposée |
|---|---|---|---|
| B1 | moyenne | **Bloc figé qui grossit** : la taille d'un bloc est fixée à l'entrée en modification. Si le contenu augmente après (notes, séances, habitudes), il est coupé avec un défilement interne. Mesuré : bloc « liste de notes » 64 px de haut pour 463 px de contenu. | Hauteur minimale = hauteur du contenu (le bloc grandit tout seul). |
| B2 | faible | **Disposition par position** : Budget et Patrimoine (Finances) partagent la même disposition. Supprimer un objectif ou une habitude au milieu décale aussi les emplacements des suivants (non testé, déduit du code). | Clé par onglet et par identifiant de l'élément. |
| B3 | faible | En modification, les boutons de l'en-tête (ex. « Nouvelle habitude ») ne répondent pas, sans explication. | Les laisser actifs, ou les griser. |
| B4 | faible | **Allure** : « 28 km/h » est ignoré sans message (calcul avec 25 km/h) ; « 330 » est accepté comme 330 min/km (3 300 min). | Contrôle de saisie avec message. |
| B5 | faible | **Autre cardio** : la distance est estimée avec une allure inventée de 5:00/km (rameur 20 min → 4 km), ce qui est trompeur. | Pas de distance sans allure ou distance saisie. |
| B6 | faible | Un bloc d'endurance sans distance ni durée est supprimé sans message à l'enregistrement. | Message d'erreur. |
| B7 | faible (ancien) | L'heure de fin d'une séance est plafonnée à 23:59 (vélo de 7 h à 18:00). | Autoriser le passage minuit, ou avertir. |
| B8 | info | Cortex : au-delà de 260 éléments, les points ne s'affichent qu'en zoomant ; avec 300 fiches sans catégorie, des traits partent hors écran. | À traiter seulement si cela arrive. |
| B9 | info | Écran étroit (≤ 760 px) : blocs non déplaçables (comme l'accueil). | Conçu ainsi. |
| B10 | info | Météo en ligne, géolocalisation et miniature de galerie indisponibles dans l'aperçu. | Dépend de la plateforme. |

Vérifié sans erreur : ouverture des 12 vues, 8 thèmes, mode blocs dans 8 onglets (aucun chevauchement), création de programmes pour les 5 sports, ancien programme de musculation, aperçu de séance, widget accueil, recherche, zoom noir du Cortex, retour hors du Cortex, affichage mobile 390 px, aucune erreur JavaScript.
Non vérifié : rendu réel sur téléphone, avec vos vraies données, geste d'appui long à la main.

## 7. Journal des changements
| Date | Version publiée | Changement |
|---|---|---|
| 2026-11-28 | `1795887015-87b8` | Republication de l'original, `confirm()` remplacés par `askDel`, capacités `db` et `user` déclarées. |
| 2026-11-28 | `1795888649-d6d0` | « Second cerveau » → « Cortex » ; écran entièrement noir au zoom dans le Cortex, côté gauche compris. |
| 2026-11-28 | `1795890216-84cb` | Blocs déplaçables/redimensionnables dans les onglets (appui long), comme l'accueil. |
| 2026-11-28 | `1795891019-7367` | Programmes détaillés : choix du sport (course, natation, vélo, marche, cardio) avec blocs adaptés, durée et distance estimées. |
| 2026-11-28 | `1795891698-f24c` | Cortex : branches compactes qui grandissent avec leur contenu, vue d'ensemble complète sans zoomer. |
