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

## 6. Bugs connus et points à surveiller (audit du 2026-11-28)
Corrigés le 2026-11-29 (décision : « corrige ceux qu'il faut ») : B1 (un bloc ne descend jamais sous la hauteur de son contenu, `bApply`), B2 en partie (la disposition de Finances est mémorisée par onglet : clé `finance:budget` / `finance:pat`, via `vkey()` ; le décalage à la suppression d'un élément au milieu d'une liste reste possible), B3 (boutons de l'en-tête `.vh` actifs en mode blocs, et cliquer dessus ne quitte plus le mode), B4 (`paceErr` : allure/vitesse invalide = message), B5 (autre cardio sans allure : plus de distance inventée), B6 (bloc sans distance ni durée = message), B7 (avertissement « dépasse minuit », fin plafonnée à 23:59, modèle de données inchangé).
Restent : B8 (Cortex > 260 éléments), B9 (écran étroit, conçu ainsi), B10 (météo/géoloc selon la plateforme).

## 8. Collaboration Claude / ChatGPT (projet « Atlas »)
- Claude est l'**IA principale** d'ATLAS : il réalise toutes les tâches, y compris celles qui reviendraient normalement à ChatGPT (idées, visuels décrits, deuxième avis), si la situation l'exige. ChatGPT complète (brainstorming, images, relecture) mais ne remplace pas Claude.
- Les deux IA partagent un fichier de contexte commun (`CONTEXTE.md`, gardé hors de ce dépôt public car il contient des informations personnelles) et cette fiche de conception, ajoutés au projet « Atlas » de chaque outil.
- Passation entre IA : objectif, contexte utile, déjà fait, attendu, contraintes, format de réponse. Relecture croisée : chercher d'abord ce qui est faux ou fragile.
- Règle de désaccord : aucune des deux IA ne s'aligne sur l'avis de l'utilisateur ni sur celui de l'autre ; elle donne l'avis qu'elle juge le meilleur.
- Prochaine fonctionnalité prévue : **garde-robe** (vêtements enregistrés par l'utilisateur, tenue du jour proposée par l'IA selon la météo).

## 7. Journal des changements
| Date | Version publiée | Changement |
|---|---|---|
| 2026-11-28 | `1795887015-87b8` | Republication de l'original, `confirm()` remplacés par `askDel`, capacités `db` et `user` déclarées. |
| 2026-11-28 | `1795888649-d6d0` | « Second cerveau » → « Cortex » ; écran entièrement noir au zoom dans le Cortex, côté gauche compris. |
| 2026-11-28 | `1795890216-84cb` | Blocs déplaçables/redimensionnables dans les onglets (appui long), comme l'accueil. |
| 2026-11-28 | `1795891019-7367` | Programmes détaillés : choix du sport (course, natation, vélo, marche, cardio) avec blocs adaptés, durée et distance estimées. |
| 2026-11-28 | `1795891698-f24c` | Cortex : branches compactes qui grandissent avec leur contenu, vue d'ensemble complète sans zoomer. |
- 2026-11-29 : synchronisation Supabase ; export/import JSON ; option « Afficher le mot de passe » ; correction de B1 à B7 (voir §6).
- 2026-11-29 : administrateur = uniquement le compte `ADMIN_EMAIL` (julien.cln.2006@gmail.com) connecté via la synchronisation, ou propriétaire de l'artefact Claude ; avant, `detectAdmin` mettait `a=true` par défaut, donc tout visiteur du site était administrateur. Contrôle côté application seulement (n'est pas une sécurité serveur).
- 2026-11-29 : barre de navigation (plan Gratuit) : les espaces verrouillés ne s'empilent plus en 3 icônes superposées ; un cadenas par groupe (Plus, Atlas) avec pastille du nombre d'espaces et étiquette du plan (masquée sur téléphone) ; le clic ouvre toujours le menu radial. Sur téléphone, les icônes se partagent la largeur (plus d'icônes coupées).
- 2026-11-29 : étiquettes PLUS / ATLAS plus grandes et en gras sous chaque cadenas, aussi sur téléphone.
- 2026-11-29 : vérification avant extinction du Mac : site en ligne, `sw.js` en `atlas-v10` (identique au dépôt), manifest et service worker déclarés, syntaxe JS valide. Ajout de la section 8 (collaboration Claude / ChatGPT, projet « Atlas »).
