# ATLAS : fiche de conception (version détaillée)

> Document de référence **à relire en début de toute tâche** sur ATLAS et **à mettre à jour après chaque changement** (§15 Journal + les sections touchées). Il est écrit pour qu'une IA (Claude, ChatGPT) ou une personne qui reprend le projet sans historique puisse travailler sans rien casser. Dernière mise à jour complète : 2026-11-29 (site en version service worker `atlas-v14`) ; section IA (§17) ajoutée le 2026-12-01.
> Ce fichier est dans un dépôt **public** : n'y mettre aucune donnée personnelle ni secret (voir §11). Le contexte personnel de l'utilisateur est dans un fichier séparé, `CONTEXTE.md`, qui n'est pas dans ce dépôt.

## 0. Lecture rapide (checklist de reprise)
1. Lire ce fichier en entier (au moins §1, §2, §3, §11, §13, §14) puis le `CONTEXTE.md` fourni par l'utilisateur.
2. Se placer dans une copie à jour du dépôt : `git pull` (ou re-cloner, voir §3.1). **Le dépôt GitHub est la seule source de vérité.** Les dossiers de travail `/home/claude/atlas` et `/home/claude/atlas-site` sont éphémères et peuvent être périmés ou absents.
3. Avant toute modification : lancer les tests (`python3 tests/test_atlas.py`, §12) pour connaître l'état de départ ; après : relancer, corriger, puis publier (§3.2).
4. Ne jamais accepter, stocker ni recopier un secret (clé `sb_secret_…`, `service_role`, mot de passe). Seule la clé « publishable » de Supabase est publique par conception (§8, §11).
5. Mettre à jour le Journal (§15) et pousser. Résumer à l'utilisateur ce qui change pour lui, en français, étape par étape, car il découvre le Mac, GitHub et Supabase (voir `CONTEXTE.md`).

## 1. Identité et état actuel
- **Produit** : ATLAS, « Personal Operating System ». Application web personnelle, interface en **français** : accueil à widgets, Notes, Cortex (graphe de connaissances 3D), Objectifs, Calendrier, Finances, Sport, Habitudes, Projets, Paramètres, Abonnement ; Bureau d'agents IA réservé à l'administrateur (V3, maquette).
- **Format** : un seul fichier `index.html` (≈ 4 000 lignes, ≈ 410 Ko, CSS et JS en ligne, JavaScript sans framework ni build). Seule ressource externe : une feuille de style Google Fonts. Plus : `manifest.webmanifest`, `sw.js`, `icons/`.
- **Hébergement** : GitHub Pages, dépôt public `https://github.com/jujucln51-jpg/Atlas` (branche `main`, dossier racine). **Adresse du site** : `https://jujucln51-jpg.github.io/Atlas/`. Mise en ligne automatique 1 à 2 minutes après un push sur `main`. Pages a été activé à la main par l'utilisateur (Settings > Pages > Deploy from a branch > main > / (root)) ; l'API refuse de le faire depuis l'environnement de Claude.
- **Installation (PWA)** : faite sur le Mac (Safari > Fichier > Ajouter au Dock) et sur le téléphone (Safari > Partager > Sur l'écran d'accueil). Une app installée est liée à l'adresse du site : changer d'adresse oblige à réinstaller et fait perdre les données locales de l'appareil (récupérables par la synchronisation ou une sauvegarde).
- **Synchronisation** : active entre téléphone et Mac via Supabase (§8), avec export/import JSON en secours (§8.6).
- **Administrateur** : uniquement le compte `julien.cln.2006@gmail.com` connecté dans Paramètres > Synchronisation (§9).
- **Ancien artefact Claude** (privé, abandonné comme source) : slug `1c7a51c6-03c0-46c8-a7c3-3b15eede2dae`, URL `https://claude.ai/artifact/4WxiLENZrhcL86MEqgnG9B`, dernière version publiée `1795891698-f24c`, capacités `db` et `user`. Il n'est plus mis à jour (il ne contient ni PWA, ni synchro Supabase, ni les corrections B1–B7, ni la barre de navigation actuelle). Ne pas le republier sans demande explicite ; le fichier original de l'utilisateur (avant toute reprise) était `ATLAS___Personal_Operating_System.html`, joint à la conversation initiale.
- **Dernier état de test connu** : `python3 tests/test_atlas.py` → 52 contrôles, 0 échec (2026-12-01).

## 2. Où vit quoi
| Élément | Emplacement | Remarque |
|---|---|---|
| Code de l'app | `index.html` (dépôt) | seule source de vérité du code |
| Installation et hors-ligne | `manifest.webmanifest`, `sw.js`, `icons/` (192, 512, maskable, apple-touch) | `VERSION` dans `sw.js` à incrémenter à chaque mise en ligne |
| Fiche de conception | `CONCEPTION.md` (dépôt) | ce fichier |
| Tests | `tests/` (dépôt) | §12 |
| Contexte personnel et règles de collaboration | `CONTEXTE.md` | **hors dépôt** (données personnelles), donné par l'utilisateur aux IA |
| Données utilisateur | `localStorage` (`atlas.v1`) de chaque appareil + table Supabase `atlas_state` | §4.1, §8 |
| Session de synchronisation | `localStorage` (`atlas.sb`) | jeton d'accès, jeton de rafraîchissement, e-mail, identifiant, `base` |
| Projet Supabase | `https://apdcwunulakkylcyspgm.supabase.co` | URL et clé publishable dans `index.html` (`SB_URL`, `SB_KEY`) |

## 3. Procédures
### 3.1 Obtenir une copie de travail (Claude)
- Si le dépôt n'est pas encore attaché à la session : outil `mcp__claude-code-remote__add_repo` avec `owner: jujucln51-jpg`, `repo: Atlas`, `access: push`, puis exécuter la commande de clonage qu'il renvoie. (Sinon : `git clone https://github.com/jujucln51-jpg/Atlas.git`.)
- Réglage git local : nom « Claude », e-mail `noreply@anthropic.com`.
- Le `git push` affiche « This repository moved » (le dépôt s'appelait `atlas` en minuscules avant de devenir `Atlas`) : c'est sans conséquence.
- Le shell de l'environnement n'a pas accès au site publié ni à Internet en général (liste blanche) : on ne peut pas vérifier le site en ligne depuis là. La vérification en ligne se fait côté utilisateur (ouvrir l'adresse, fermer/rouvrir l'app).

### 3.2 Modifier et publier
1. `git pull` (l'utilisateur ou une autre IA a pu pousser).
2. Modifier `index.html` (Edit pour un remplacement unique ; script Python pour plusieurs remplacements, avec `assert` sur la présence de chaque ancre).
3. **Syntaxe JS** : extraire le plus grand `<script>…</script>` et le passer à `node -e "new Function(code)"`.
4. **Tests** : `python3 tests/test_atlas.py` (doit afficher 0 échec). Ajouter un test pour chaque nouveau comportement important.
5. Incrémenter `VERSION` dans `sw.js` (`atlas-vN` → `atlas-vN+1`) : sans cela, les appareils gardent l'ancienne version en cache.
6. Mettre à jour `CONCEPTION.md` (sections touchées + Journal §15).
7. `git add -A && git commit` avec, en fin de message, les deux lignes d'attribution **fournies par la session en cours** (de la forme `Co-Authored-By: Claude <modèle> <noreply@anthropic.com>` et `Claude-Session: https://claude.ai/code/session_…`), puis `git push`.
8. Dire à l'utilisateur d'attendre ≈ 1 minute puis de **fermer et rouvrir** l'app (le service worker récupère `index.html` en priorité réseau : un rechargement suffit parfois, deux ouvertures sont sûres).
9. Retour arrière si besoin : `git revert <commit>` puis push (ne jamais réécrire l'historique).

### 3.3 Actions que seul l'utilisateur peut faire
Activer/changer GitHub Pages, créer ou régler les comptes (Supabase, Google Cloud, Stripe, vendeur de domaine), saisir des identifiants ou des moyens de paiement, régénérer des clés. Claude fournit les étapes pas à pas (l'utilisateur est débutant) et ne les exécute pas à sa place.

## 4. Architecture du code
### 4.1 État (source unique de vérité)
- Objet global `S`, créé par `seed()`, complété par `migrate()` à chaque chargement, sauvegardé par `save()` dans `localStorage` clé `atlas.v1` (`S.updatedAt = Date.now()` à chaque `save()`).
- Clés de `S` (état de départ) : `v`, `updatedAt`, `name`, `theme`, `fx{cursor,planet,ambient,glass,glassT}`, `plan` (free/plus/atlas), `events[]`, `programs[]` (séances hebdomadaires : `sessions[{id,day,title,start,end,workoutId}]`), `activeProgram`, `goals[]` (`id,title,unit,cat,start,current,target,due,priority,history`), `tasks[]` (`id,title,done,subs,imp`), `habits[]` (`id,name,link,log,freq`), `notes[]` (`id,text,ts,brain`), `sessionDone`, `weather{mode,city,lat,lon,temp,cond,fc,ts}`, `layout[]` (widgets de l'accueil), `vl{}` (dispositions des blocs des autres onglets, §6.2), `qEdits{}`, `qs{}` (citations du jour), `fin{income,cats,wallets,extras,moved,v2}`, `brain{cats,cards,links}` (Cortex), `workouts[]` (programmes détaillés, §6.3), `projects[]`, `preview` (aperçu d'un plan par l'administrateur), `wv2`, `wx7`.
- Toute nouvelle donnée doit être ajoutée avec une valeur par défaut dans `migrate()` (jamais supposer qu'une clé existe sur un ancien état).
- Dans l'ancien artefact, l'état était aussi copié dans la capacité `db` (`claude.use('db')`) ; ce code (`dbDoc`) existe encore, gardé par `window.claude&&claude.use`, et ne sert plus hors artefact.

### 4.2 Plan du fichier (ancres = commentaires de section)
`/* ---------- utils ---------- */` → `state` → `synchronisation entre appareils (Supabase)` → `selectors / dérivés` → `sports` → `modal` → `formulaires métier` → `météo` → `widgets` → `tâches, habitudes, notes` → `Finances et patrimoine` → `Bureau` → `Cortex` + `Cortex : réseau 3D` → `grille` (widgets de l'accueil) → `recherche` → `navigation / vues` (`NAV`, `VIEW_TIER`, `renderNav`, `go`, `viewLocked`) → pointeur, fonds animés, WebGL (thèmes Marbre, Verre, Aurore) → `QUOTES` et citation du jour → `blocs déplaçables des autres onglets` → `viewDash` et les autres `view*` → `init` (`go('dashboard');wxRefresh();detectAdmin();`) → enregistrement du service worker (dernière balise `<script>`).

### 4.3 Conventions et pièges de code
- Helpers courants : `$`, `$$`, `esc()` (échappement HTML obligatoire pour tout texte utilisateur), `uid()`, `clamp`, `ymd`, `ic(nom)` (icône SVG), `modal(titre, champs, onOk, options)`, `sheet()`, `askDel(message, fn)` (suppression avec confirmation).
- **`alert`, `confirm`, `prompt` sont proscrits** (bloqués dans l'artefact d'origine et mauvais en PWA) : utiliser `modal` / `askDel`.
- Les vues sont des fonctions `view*(el)` qui réécrivent `#view` ; la navigation passe par `go(id)`. Tout `innerHTML` doit passer par `esc()`.
- Les identifiants internes gardent leurs anciens noms (`brain` pour le Cortex, préfixe `bn-` côté CSS/JS du Cortex).
- Les `let`/`const` de haut niveau sont inaccessibles avant leur ligne (zone morte temporelle) : le code de synchro utilise `var` et des fonctions pour pouvoir être appelé par `save()` très tôt.

## 5. Navigation, vues, plans
- `NAV` (ordre) : dashboard, notes, brain (Cortex), goals, calendar, finance, sport, habits, projects, settings ; `office` (Bureau) pour l'administrateur.
- Paliers (`VIEW_TIER`) : **free** = dashboard, notes, goals, calendar, habits, settings, subs ; **plus** = sport, projects ; **atlas** = brain (Cortex), finance ; **admin** = office. `WIDGET_TIER` pour les widgets (ex. météo et tâches = plus). Thèmes par palier : Noir et Ivoire gratuits ; Minuit, Émeraude, Bordeaux = plus ; Marbre, Verre liquide, Aurore = atlas.
- `effPlan()` = `S.preview || 'admin'` pour l'administrateur, sinon `S.plan || 'free'`. `canUse(palier)` compare via `PLAN_RANK` (free 0, plus 1, atlas 2, admin 3). Un visiteur est en plan **free** : les espaces plus/atlas sont verrouillés.
- **Paiements : maquette seulement.** Les plans Plus (6,99 €/mois) et Atlas (10,99 €/mois) sont affichés (`PLANS`), mais aucun paiement réel n'existe : `S.plan` est modifiable côté client. Voir §13 pour la suite et §17.1 pour le modèle économique (essai d'un mois sur ATLAS, quotas d'IA par formule).
- **Barre de navigation** (`renderNav`) : colonne à gauche sur ordinateur, barre en bas sur écran ≤ 760 px. Espaces accessibles : un bouton chacun. Espaces verrouillés : **un seul cadenas par groupe de palier** (`lockedGroups()` → bouton `.lkst`), avec une pastille du nombre d'espaces et l'étiquette en gras PLUS / ATLAS ; le clic ouvre un menu en arc (`openRad`/`#rad`) listant les espaces du groupe. Sur téléphone, les icônes se partagent la largeur (`flex:1 1 0`, 30 à 46 px) ; l'étiquette reste visible. (Avant le 2026-11-29, les espaces verrouillés s'empilaient en 3 icônes superposées : retirées volontairement, ne pas les remettre.)
- **Bureau** (`viewOffice`) : maquette « V3 » réservée à l'administrateur. Depuis le 2026-12-01, **chaque agent de `OFFICE_AGENTS` est assis directement à son poste** (`.of-seat.on` : icône, nom, mission, pastille « En veille · V3 ») ; un dernier poste reste libre (pointillés) pour l'« agent sur mesure ». Il n'y a plus de catalogue séparé « Agents que tu pourras recruter » (classes `.of-cat`/`.of-ag` supprimées) : ne pas le remettre. Grille de 4 postes par ligne sur ordinateur. Ajouter un agent = ajouter une entrée à `OFFICE_AGENTS`, il prend automatiquement un poste.

## 6. Modules fonctionnels
### 6.1 Accueil (dashboard)
Grille de 12 colonnes, widgets positionnés en absolu (`S.layout[]`), glisser-déposer, redimensionnement, mode édition par appui long, bouton flottant d'ajout, bibliothèque. Registre `WT` : calendar, sport, goal, goals, weather, tasks, habits, note, projects, brain, finance, notes, habit. Salutation (« Bonsoir/Bonjour, prénom »), citation du jour (`QUOTES`, rotation à 5 h sans doublon avant la fin du cycle, édition réservée à l'admin), recherche globale (⌘K).

- **Zoom des widgets (2026-12-01)** : section `zoom des widgets` juste avant `recherche`. Un clic sur un widget relié à un onglet (`WVIEW` : calendar, sport, goal/goals, habits/habit, note/notes, projects, brain, finance), sur une zone vide ou sur un de ses liens `data-go` / `data-pj`, appelle `zoomGo(élément, vue)` au lieu de `go`. Classe `.zl` (curseur main, léger enfoncement au clic) ajoutée par `renderGrid` hors mode modification et hors widget verrouillé. Déroulé : un **fantôme** (copie de `#view`, classe `.zgh`, `position:fixed`, z-index 1) grossit ×1,3 depuis le centre du widget, devient flou et disparaît, ses autres widgets s'écartent (90 px, petite rotation) ; `go(vue)` rend le nouvel onglet dans `#view` (z-index 2), révélé par un `clip-path: inset(... round)` qui part de la forme exacte du widget jusqu'à tout `#view` ; fond `--bg` pendant 55 % de l'animation ; les 10 premiers enfants de la vue arrivent en cascade avec un ressort. Courbes : `ZE` = `cubic-bezier(.16,1,.3,1)`, `ZS` = `cubic-bezier(.34,1.56,.64,1)`. Durée 720 ms (560 ms et sans flou sur écran tactile). Web Animations API (`element.animate`), propriétés `translate`/`scale`/`rotate` séparées pour ne pas écraser les `transform` existants (inclinaison `.tilt`). Retour sur l'accueil depuis cet onglet (`zBack`, appelé par `go` → `zoomBackIn(vue précédente)`) : la grille recule de ×1,3 vers ×1, les widgets reviennent de l'extérieur, le widget d'origine fait un « pop ». Désactivé si `prefers-reduced-motion`, en mode modification, ou vers un onglet verrouillé (`go` direct). Indépendant du drapeau `smooth` des thèmes : actif dans tous les thèmes.
- **Barre façon Dock (2026-12-01)** : sur ordinateur (`hover:hover`, `pointer:fine`, > 760 px), les boutons de `#nav` (`.nb`, `.logo`, `.av`) grossissent selon leur distance verticale au curseur : `--mg = 1 + 0,3 × max(0, 1 − d/110)`, appliqué par la propriété CSS `scale` ; l'infobulle `.tip` est contre-réduite (`scale: 1/--mg`). Rien sur téléphone (pas de survol).

### 6.2 Blocs déplaçables des autres onglets (même geste que l'accueil)
- Code juste avant `viewDash`, préfixe `b*`. Vues concernées (`BV`) : notes, calendar, sport, goals, habits, projects, finance, settings. Exclus : Cortex, Bureau, Abonnement.
- Un **bloc** = enfant direct de `#view` (hors `.vh` en-tête et `.brz`), ou enfant d'un conteneur de `BWRAP` (`cols`, `gg`, `hst`, `hbg`, `pgm`, rendus en `display:contents` quand la disposition est active). Clé de bloc : `index:première-classe`.
- Disposition : `S.vl[clé de vue][clé de bloc] = {x,y,w,h}` en cases (12 colonnes ; case = `BRH` 24 px de haut + espace `BG` 16 px). **Clé de vue** = `vkey()` : le nom de la vue, sauf Finances où c'est `finance:budget` ou `finance:pat` (une disposition par sous-onglet).
- Appui long 560 ms sur un bloc → mode `bedit` (`body.bedit`, barre `#bbar` : Réinitialiser / Terminé). Glisser = déplacer, coin bas droit = redimensionner ; `resolve()` (celui de l'accueil) évite les chevauchements.
- Sans modification, la vue reste en flux naturel (la disposition est supprimée si rien n'a bougé, drapeau `bDirty`). Un `MutationObserver` sur `#view` réapplique la disposition (`bApply`) après chaque rendu.
- **Un bloc ne descend jamais sous la hauteur de son contenu** : `bApply` mesure `scrollHeight` et agrandit `p.h` si besoin (bug B1 corrigé).
- Les boutons de l'en-tête (`.vh`) restent actifs en mode blocs et ne le quittent pas (B3 corrigé) ; le contenu des blocs, lui, ne répond plus aux clics.
- Écran étroit (≤ 760 px) : désactivé, blocs empilés (par conception).
- Limite connue (B2 partiel) : la clé de bloc dépend de la position ; supprimer un élément au milieu d'une liste peut décaler les dispositions suivantes.

### 6.3 Sport
- Programme hebdomadaire (`S.programs[].sessions[]`) : séance = jour, titre, début, fin, `workoutId` (programme détaillé lié, choisi par son nom avec un champ à saisie assistée) ; `sessionForm` estime la durée du programme lié (`wkEst`) et règle la fin. Si la séance dépasse minuit, la fin est plafonnée à 23:59 avec un avertissement (le modèle de données ne gère pas le passage de minuit, B7).
- **Programmes détaillés** (`S.workouts[]`, `workoutForm`, `segCalc`, `wkEst`, `wkLine`, `PRS`) : champ `sport` ∈ gym (défaut, ancien format), run, swim, bike, walk, cardio. Musculation : `exercises[{id,name,sets,reps,rest}]`. Endurance : blocs `{kind, reps (1 = d'un coup), tg ('d' distance dv+du | 't' durée tv+tu en s/min/h), pace, zone Z1–Z5, rt ('t' secondes | 'd' mètres) + rv + rs (trot, marche, arrêt), stroke et equip (natation), dp (dénivelé), note, name (titre généré)}`.
- Estimation durée/distance : allures par défaut 6:00/km (course), 12:00/km (marche), 2:12/100 m (natation, selon la nage), 25 km/h (vélo) ; signalées comme « supposées ». **Autre cardio sans allure : aucune distance inventée** (B5 corrigé).
- **Validation** (`paceErr(sport, texte)`) : course/marche/cardio en min/km (« 5:30 », « 5,5 »), natation en min/100 m, vélo en km/h ; « 28 km/h » en course, « 330 » ou du texte → message d'erreur (B4 corrigé). Un bloc sans distance ni durée bloque l'enregistrement avec un message (B6 corrigé).
- Formulaire : puces de sport, blocs prédéfinis (fractionné court/long, 30/30, côtes, 10 × 50 m, sortie 100 km, sortie 3 h…), distances rapides ; chaque sport garde sa liste pendant l'édition.

### 6.4 Cortex (graphe de connaissances 3D)
- Vue `brain` (affichée « Cortex » partout ; anciennement « Second cerveau »). Réseau 3D à forces sur canvas : fiches (notes, tâches, objectifs, événements) et catégories reliées ; modes graphe et liste ; création/édition de fiches et de catégories ; recherche, urgence, liens.
- Disposition compacte (`bnBuild`, `bnStep`, constante `RP`) : longueur des liens par branche (feuille→catégorie `38+9√n`, catégorie→catégorie `100+24(√n1+√n2)`), rayon `bs` par catégorie pour éviter les chevauchements, répulsion à 3 niveaux (`RP` = catégorie/catégorie 230, catégorie/feuille 45, feuille/feuille 12), gravité z `.02` pour aplatir le réseau. Les feuilles sont visibles dès le cadrage global tant qu'il y a ≤ 260 éléments (`leafAll`), au-delà elles apparaissent au zoom 1,15 ; étiquettes à partir du zoom 1,9. Testé avec 12, 60 et 160 fiches.
- Plein écran (`bn-full`) : masque `#amb`, `.planet`, `.foil`, `#fxc` ; la barre latérale devient noire ; en zoom profond (`bn-deep`, hors survol du bord gauche) la scène passe à `left:0` et **tout l'écran est noir**, barre gauche comprise.

### 6.5 Finances, Habitudes, Projets, Objectifs, Calendrier, Notes
- **Tâches facultatives (Projets, 2026-12-01)** : champ `t.opt` (booléen, `false` par défaut, aucune migration nécessaire). Une tâche facultative s'affiche avec une pastille « Facultative » et une case en pointillés, après les obligatoires de sa phase ; elle se coche normalement mais **ne compte pas dans l'avancement** (`pjReq`, `pjPct`). Exception : un projet qui n'a que des facultatives les compte (sinon il resterait bloqué à 0 %). Le compteur `pjCount` affiche « x sur y tâches · a / b facultatives ». Réglage : case « Facultative » dans la saisie rapide du projet (`#pq`) et champ « Dans le projet » (Obligatoire / Facultative) dans `taskForm`.
- **Finances** (`viewFinance`, `finTab` budget | pat) : revenu, catégories de budget (donut), portefeuilles, extras, planification du mois suivant (`finMonth`).
- **Habitudes** : fréquence, quantité, séries, carte de chaleur ; lien possible avec le sport. **Tâches** : sous-tâches, importance.
- **Projets** : modèles, assistant guidé, mode solo, suggestions. **Objectifs** : valeur de départ/actuelle/cible, historique, priorité. **Calendrier** : événements, séances. **Notes** : liste, lien vers le Cortex.

### 6.6 Thèmes et effets
`THEMES` : noir, ivoire, minuit, émeraude, bordeaux, marbre (shaders WebGL), verre (liquide), aurore. Options : arc lumineux de l'accueil, fonds animés, « verre liquide » transversal avec curseur d'intensité, curseurs (auto, comète, traîne, étoiles, rideau). `curTheme()`, `applyTheme()`, variables CSS (`--bg`, `--card`, `--txt`, …). Un utilisateur sans le palier du thème est ramené à Noir (`enforcePlan`).

### 6.7 Météo
Open-Meteo + géocodage via `fetch` (ville par défaut Nice) ; position, ville ou saisie manuelle (`weatherForm`) ; repli propre si le réseau échoue. Le service worker ne met jamais ces requêtes en cache.

### 6.8 Google Agenda (synchronisation dans les deux sens, 2026-12-01)
- **But** : un événement ajouté sur l'iPhone (dans le calendrier Google, affiché par l'app Calendrier d'Apple) apparaît dans ATLAS, et inversement. Pas d'accès direct à iCloud : aucune API web, il faudrait stocker un mot de passe Apple côté serveur (refusé).
- **Code** : section `Google Agenda` juste après la synchronisation Supabase. Connexion par **Google Identity Services** (`gcConnect`, script `accounts.google.com/gsi/client` chargé à la demande), portée `calendar.events`, agenda `primary`. Jeton d'accès d'**1 h**, propre à chaque appareil, dans `localStorage` `atlas.gc` (`on`, `tok`, `exp`, `seen`), **jamais dans `S`** (donc jamais envoyé à Supabase).
- **Identifiant client** : constante `GC_CLIENT` (déclarée avec `let` pour les tests). Vide = fonction masquée. Ce n'est pas un secret ; le « code secret du client » ne doit jamais être demandé ni stocké. Origine JavaScript autorisée côté Google : `https://jujucln51-jpg.github.io`. Projet Google Cloud en mode « test » avec le Gmail de l'utilisateur comme utilisateur test (sinon refus de connexion).
- **Données** : `e.gid` (id Google), `e.gup` (`updated` Google connu), `e.gdirty` (modifié dans ATLAS), `e.allDay` (journée entière : `start` 00:00, `end` 23:59, affiché « Toute la journée » via `evHours`). Suppressions ATLAS : `S.gdel` (ids Google). Ces champs voyagent avec `S` dans Supabase : un appareil non connecté à Google peut modifier/supprimer, un appareil connecté l'enverra.
- **Algorithme `gcSync`** : 1) envoyer : suppressions `S.gdel`, créations (événements sans `gid` dans la fenêtre), modifications (`gdirty`) ; 2) recevoir : `events.list` `singleEvents=true` (récurrences dépliées, chaque occurrence = un événement ATLAS), `showDeleted=true`, fenêtre **−30 j / +400 j** ; créer, mettre à jour (si `updated` a changé et pas de modification locale en attente), supprimer (annulé ou absent de la fenêtre). Un événement modifié des deux côtés : **ATLAS gagne** (sa version est envoyée avant la lecture).
- **Anti-doublon** : un nouvel événement reçoit l'id Google `gcIdFor(id)` = `atl` + code hexadécimal de son id ATLAS (alphabet base32hex accepté par Google). Si deux appareils l'envoient, Google répond 409 : l'appareil adopte l'id et envoie une modification.
- **Déclencheurs** : 2,5 s après le chargement, retour sur l'app (si > 1 min), toutes les 5 min, 2,5 s après toute modification d'événement (`gcTouch`, `gcGone`, `gcSchedule` dans `eventForm` et le formulaire du Cortex). Bouton dans l'en-tête du Calendrier (`gcBadge`) et panneau « Google Agenda » dans Paramètres (`gcPanel`).
- **Limites** : jeton expiré après 1 h → bouton « Reconnecter Google » (Safari bloque la fenêtre Google sans geste de l'utilisateur). Amélioration possible : fonction serveur Supabase avec jeton de rafraîchissement (nécessite le code secret côté serveur). Événements créés dans un calendrier **iCloud** : non synchronisés (régler le calendrier par défaut de l'iPhone sur Google). Seul l'agenda principal est lu. Importance (`imp`) et catégorie Cortex non envoyées à Google. Événements sur plusieurs jours : ramenés à leur premier jour (fin 23:59).

## 7. PWA et service worker
- `manifest.webmanifest` : `start_url` et `scope` relatifs (indispensable sous `/Atlas/`), icônes 192/512/maskable. Balises Apple (`apple-mobile-web-app-*`, `apple-touch-icon`) dans `index.html`. Enregistrement du service worker uniquement en http(s), au chargement.
- `sw.js` : cache nommé `VERSION`. **`index.html` et la navigation : réseau d'abord**, cache en secours hors-ligne ; autres fichiers (icônes, polices) : cache d'abord. **Contourne le cache** pour `open-meteo`, `bigdatacloud`, `supabase`, `google` et `gstatic` (regex sur le nom d'hôte) : indispensable pour que la synchro lise toujours des données fraîches. Les requêtes non-GET ne sont pas interceptées.
- À chaque changement de `index.html`, incrémenter `VERSION`.

## 8. Synchronisation entre appareils (Supabase)
### 8.1 Pourquoi
GitHub Pages ne sert que des fichiers statiques : sans serveur, chaque navigateur a ses propres données. Supabase fournit comptes (e-mail + mot de passe) et base Postgres, appelés directement en REST depuis l'app (aucune bibliothèque).

### 8.2 Configuration serveur (déjà faite ; à refaire seulement pour un nouveau projet)
SQL à exécuter dans l'éditeur SQL de Supabase :
```sql
create table if not exists public.atlas_state (
  user_id uuid primary key references auth.users(id) on delete cascade,
  data jsonb not null,
  updated_at bigint not null
);
alter table public.atlas_state enable row level security;
create policy "lire ses donnees" on public.atlas_state for select to authenticated using (auth.uid() = user_id);
create policy "creer ses donnees" on public.atlas_state for insert to authenticated with check (auth.uid() = user_id);
create policy "modifier ses donnees" on public.atlas_state for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
grant usage on schema public to authenticated;
grant select, insert, update on public.atlas_state to authenticated;
```
- **Les `grant` sont indispensables** : sans eux, l'erreur est « permission denied for table atlas_state » même avec les règles RLS. Les règles RLS limitent chaque compte à sa propre ligne.
- Réglages Supabase constatés : la confirmation par e-mail est **active** (l'interrupteur « Confirm email » n'est pas visible dans le tableau de bord de l'utilisateur) : à la création d'un compte, il faut cliquer sur le lien reçu par e-mail avant de pouvoir se connecter. La « Site URL » (Authentication > URL Configuration) doit valoir l'adresse du site ; l'utilisateur n'a pas confirmé l'avoir réglée. Mot de passe : 6 caractères minimum.
- L'utilisateur a supprimé la clé secrète (`sb_secret_…`) qu'il avait collée par erreur dans une conversation. **Ne jamais utiliser ni redemander de clé secrète.**

### 8.3 Code (section « synchronisation entre appareils »)
- Constantes `SB_URL`, `SB_KEY` (clé **publishable** `sb_publishable_…`, publique par conception) ; vide = panneau masqué (`sbOn()`).
- Session `SB.sess = {at, rt, exp, email, uid, base}` dans `localStorage` `atlas.sb` (ou `sessionStorage` si « Rester connecté » est décoché) ; `base` = `updated_at` de la dernière version synchronisée avec le serveur.
- Fonctions : `sbAuth` (inscription `signup`, connexion `token?grant_type=password`, rafraîchissement), `sbToken` (voir §8.7), `sbRest` (requêtes REST avec `cache:'no-store'`), `sbPull`, `sbPush`, `sbSchedule`, `sbApply`, `sbSync`, `sbChoose`, `sbLogin`, `syncPanel`/`syncWire` (interface dans Paramètres), `sbErr` (messages d'erreur en français).
- Ligne unique par compte : `atlas_state(user_id, data = S entier, updated_at = S.updatedAt)`, écriture par `POST …?on_conflict=user_id` avec `Prefer: resolution=merge-duplicates`.

### 8.4 Règles de synchronisation
- **Envoi** : chaque `save()` appelle `sbSchedule()` (envoi différé de 2,5 s, ignoré pendant 2 s après une réception pour éviter les envois parasites).
- **Avant d'envoyer** (`sbPush`) : relire le serveur ; si `updated_at` du serveur > `base` (un autre appareil a écrit), on **reprend ses données** au lieu de les écraser (sauf en cours de saisie/édition : on garde `dirty` et on réessaie).
- **Réception** (`sbSync`) : au démarrage (1,5 s), au retour sur l'onglet (`visibilitychange`), au `focus`, au retour réseau (`online`), et à la demande (« Synchroniser maintenant »), avec un minimum de 8 s entre deux synchros. Si le serveur est plus récent que `base` et qu'on n'est pas en train d'éditer, on applique (`sbApply` → `migrate()`, thème, navigation, rendu).
- **Première connexion** : si le compte n'a aucune donnée, on envoie celles de l'appareil ; si identiques, rien ; sinon fenêtre de choix « Utiliser les données du compte » / « Garder les données de cet appareil » (le second écrase le serveur).
- **Limite assumée** : « dernier écrivain gagne ». Deux appareils modifiés hors ligne en même temps : la version synchronisée en second remplace l'autre côté serveur/au prochain pull, sans fusion fine.
- **Hors ligne** : l'app marche avec `localStorage` ; les envois reprennent au retour réseau.

### 8.5 Pièges rencontrés
- Un `<input minlength=6>` empêche l'envoi du formulaire avant tout appel réseau (le test doit utiliser un mot de passe de ≥ 6 caractères).
- Le service worker mettait en cache les GET vers le serveur de test : l'hôte du faux serveur doit contenir « supabase » (`supabase.localhost`).
- Un `save()` incident (rendu d'une vue) après réception ne doit pas repartir en envoi : d'où le délai de silence `SB.mute`.

### 8.7 Maintien de connexion (« Rester connecté »)
- Case **« Rester connecté sur cet appareil »**, cochée par défaut, dans le formulaire de Paramètres > Synchronisation. Réglage propre à l'appareil : `localStorage` `atlas.keep` (`'0'` = session limitée). Coché : la session vit dans `localStorage` (survit à la fermeture de l'app) ; décoché : dans `sessionStorage` (déconnexion à la fermeture de la fenêtre). Après une connexion, l'app demande `navigator.storage.persist()` pour limiter l'effacement des données par le navigateur.
- Le jeton d'accès dure ≈ 1 h ; `sbToken()` le rafraîchit avec le jeton de rafraîchissement dès qu'il reste moins de 60 s. **Un seul rafraîchissement à la fois** (promesse partagée `sbRefreshing`) : Supabase invalide un jeton de rafraîchissement déjà utilisé, deux appels simultanés déconnectaient l'utilisateur. Si le rafraîchissement échoue parce qu'un autre onglet de l'app l'a déjà fait, on reprend sa session. **Déconnexion uniquement si le serveur refuse définitivement le jeton** (erreur 4xx hors 408/429, drapeau `e.definitive`) ; une panne réseau ou serveur conserve la session.
- `sbSession()` conserve `base` (avant le 2026-11-29 elle le remettait à 0 à chaque rafraîchissement, ce qui pouvait faire écraser des modifications locales par les données du serveur).
- Limite : si Supabase impose une durée de vie maximale des sessions ou une expiration par inactivité (réglages du projet, plans payants), l'utilisateur devra se reconnecter ; l'app le dit (« Session expirée : reconnecte-toi »). Les Safari « site web » non installés peuvent aussi effacer leurs données après des jours sans usage ; l'app installée sur l'écran d'accueil/Dock y échappe en général.

### 8.6 Export / import (secours)
Paramètres > Données : **Exporter une sauvegarde** (fichier `atlas-AAAA-MM-JJ.json` = `S`), **Importer une sauvegarde** (valide la présence de `events[]` et `layout[]`, demande confirmation, remplace `S`, `migrate()`), « Afficher mes données (JSON) », « Tout réinitialiser ». Utile aussi avant tout changement d'adresse du site.

## 9. Accès administrateur
- Constante `ADMIN_EMAIL = 'julien.cln.2006@gmail.com'`. `detectAdmin()` : administrateur si `SB.sess.email` (insensible à la casse) vaut `ADMIN_EMAIL`, ou si l'app tourne dans l'ancien artefact Claude et que `claude.use('user').isOwner()` est vrai. Recalculé à la connexion, à la déconnexion et à l'expiration de session. Un non-administrateur voit `S.preview` remis à zéro.
- Avant le 2026-11-29, `detectAdmin` valait `true` par défaut : **tout visiteur du site était administrateur** (corrigé).
- **Limite** : contrôle côté application seulement, contournable par un utilisateur technique (le code est public et `S.plan` est local). Pour des fonctions réellement sensibles (Bureau d'agents IA, paiements), il faudra un contrôle côté serveur : rôle stocké en base, règles RLS, fonctions serveur (§13).

## 10. Contraintes de l'environnement de Claude
- Shell : réseau limité à une liste blanche (GitHub, registres de paquets) ; `WebFetch` ne peut pas ouvrir le site publié ni le tableau de bord Supabase ; Playwright + `/usr/bin/google-chrome` (`--no-sandbox`) disponible. Les installations de paquets peuvent être refusées selon les réglages du compte.
- Scripts de test temporaires dans `/tmp` : non conservés → utiliser `tests/` du dépôt.
- Ne pas saisir d'identifiants, de moyens de paiement ni de clés à la place de l'utilisateur ; ne pas créer de comptes pour lui.

## 11. Sécurité et confidentialité
- Dépôt **public** : tout le code, cette fiche, l'e-mail administrateur, l'URL du projet Supabase et la clé publishable sont lisibles par tous. C'est acceptable parce que la clé publishable est faite pour être publique et que la table est protégée par RLS ; mais **aucune donnée personnelle, aucun secret** ne doit entrer dans le dépôt. Un dépôt privé avec Pages exige un abonnement GitHub payant.
- Les données de l'utilisateur (notes, finances, objectifs…) sont dans son navigateur et dans sa ligne `atlas_state` (lisible par lui seul via RLS ; l'administrateur du projet Supabase peut évidemment les voir dans le tableau de bord).
- Mots de passe : jamais stockés par l'app (Supabase les gère) ; case « Afficher le mot de passe » dans le formulaire.
- RGPD / mentions légales / CGV : **non rédigés** ; nécessaires avant toute ouverture à d'autres utilisateurs ou tout paiement (§13).

## 12. Tests (`tests/`)
- `python3 tests/test_atlas.py` (Playwright + Chrome ; variable `CHROME` si le chemin diffère) : ouverture des 11 vues sans erreur JS ; blocs des 8 onglets non coupés et sans chevauchement après passage en mode modification ; B1 (25 notes), B3, B4, B5, B6 ; administrateur (visiteur, autre compte, compte admin, déconnexion) ; Bureau (chaque agent à son poste, un poste libre, pas de catalogue séparé) ; Google Agenda avec un faux Google (`page.route` : import heure et journée entière, envoi, pas de doublon, modification et suppression dans les deux sens, 409 entre deux appareils, jeton expiré) ; grille du Calendrier sur téléphone ; tâches facultatives (hors avancement, cas « seulement des facultatives », ordre et pastille) ; export ; navigation (aucun chevauchement, 2 cadenas) ; zoom des widgets (ouverture, retour, désactivé en mode modification) et barre façon Dock ; synchronisation entre deux « appareils » avec un faux Supabase (`mock_supabase.py` : création de compte, mauvais mot de passe, choix des données, réception d'une modification).
- Non couvert : rendu sur vrai téléphone, geste d'appui long à la main, Cortex avec de vraies données, vraie synchro Supabase, installation PWA, WebGL des thèmes.
- Toute correction de bug doit s'accompagner d'un test dans ce fichier.

## 13. Bugs connus, décisions en attente, projets
### 13.1 Bugs et limites
| N° | Statut | Détail |
|---|---|---|
| B1 | corrigé 2026-11-29 | blocs figés qui grossissent |
| B2 | partiel | Finances a une disposition par sous-onglet ; le décalage lors de la suppression d'un élément au milieu d'une liste reste possible (clé par position) |
| B3 | corrigé | boutons d'en-tête en mode blocs |
| B4 | corrigé | validation des allures |
| B5 | corrigé | autre cardio sans distance inventée |
| B6 | corrigé | bloc sans valeur → message |
| B7 | atténué | fin de séance plafonnée à 23:59, avertissement affiché ; passage de minuit non géré dans le modèle |
| B8 | ouvert (info) | Cortex > 260 éléments : feuilles visibles seulement au zoom ; avec ~300 fiches sans catégorie, des traits partent hors écran |
| B9 | par conception | écran ≤ 760 px : blocs non déplaçables |
| B10 | dépend de la plateforme | météo en ligne, géolocalisation selon les autorisations |
| B11 | limite connue | synchro « dernier écrivain gagne » (§8.4) |
| B12 | limite connue | contrôle administrateur côté client uniquement (§9) |
| B13 | corrigé 2026-12-01 | Calendrier sur téléphone : la grille du mois débordait à droite (cases à hauteur minimale + `1fr`) ; corrigé par `minmax(0,1fr)` et cases plus basses ≤ 760 px |
| B14 | limite connue | Google Agenda : jeton d'1 h, reconnexion manuelle ensuite (§6.8) |

### 13.2 Décisions et sujets mis de côté par l'utilisateur
- **Nom de domaine** : l'utilisateur veut une adresse plus « vraie » (genre `atlas.com`) à la place de `jujucln51-jpg.github.io/Atlas/`. Mis de côté (« on verra plus tard »). Faits établis : le nom « Atlas » est très utilisé par d'autres produits de productivité (apps de tâches/habitudes/calendrier, projets « Atlas OS »), donc `atlas.com` et variantes courtes sont improbables ; pistes : `atlas-julien.app`, `monatlas.fr`, `atlas-perso.app`, ou un autre nom plus distinctif ; prix indicatif 8–20 €/an. Disponibilité à vérifier chez un vendeur de domaines (impossible depuis l'environnement de Claude). Conséquences d'un changement : fichier `CNAME` dans le dépôt, DNS chez le vendeur, réglage Pages, Site URL de Supabase, **réinstallation des apps** et données locales perdues sur l'appareil (synchro/export avant).
- **Nom du produit** : vérifier les marques (INPI, EUIPO) avant une exploitation commerciale ; envisager un nom plus distinctif.
- **Paiements réels** : l'utilisateur n'a pas de statut d'entrepreneur ni de structure légale ; mis de côté. Plan technique si repris : Stripe Checkout (abonnements Plus/Atlas, mode test d'abord), fonction serveur Supabase recevant le webhook et inscrivant le plan dans une table protégée, l'app lisant le plan depuis le serveur (supprimer le contrôle local `S.plan`), portail client Stripe ; côté utilisateur : compte Stripe, statut légal (ex. micro-entreprise), TVA, CGV, mentions légales, RGPD, droit de rétractation. Commission Stripe de l'ordre de 1,5 % + quelques centimes pour les cartes européennes (à revérifier).
- **Prochaine fonctionnalité demandée : garde-robe** — l'utilisateur enregistre ses vêtements ; une IA l'aide à choisir sa tenue selon la météo (objectif : un bon look). Points de conception à trancher : (a) données `S.wardrobe[]` (vêtement, catégorie, couleurs, chaleur/imperméabilité, photo facultative) synchronisées comme le reste ; (b) la météo existe déjà (`S.weather`, `fc` sur 3 jours) ; (c) un moteur de règles local (température, pluie, combinaison couleurs/catégories) est gratuit et hors-ligne ; (d) une vraie IA exige un appel à une API de modèle depuis une fonction serveur (clé secrète côté serveur, jamais dans le code public) avec un coût par usage et une limite par compte ; (e) les photos demandent un stockage (Supabase Storage) et un soin RGPD. Recommandation : commencer par le moteur de règles + saisie des vêtements, puis ajouter l'IA côté serveur. **Conception complète de l'IA (modèles, coûts, quotas, Supabase) : §17.**
- Objectif de l'utilisateur à 6 mois : rendre ATLAS fonctionnel, rentable et autonome.

## 14. Leçons et pièges (à ne pas refaire)
- Les `confirm()` natifs ne fonctionnent pas dans l'artefact : `askDel`.
- Dans le Cortex, la loi de répulsion est `base/d` (pas `1/d²`) : des constantes trop fortes donnent des réseaux immenses ; toujours retester avec 12, 60 et 160 fiches.
- Après un glisser en mode blocs, le `click` suivant ferme le mode : le drapeau `bLast` (horodatage) l'évite.
- Dans `modal`, le premier `.mdl` de la page peut être un formulaire du profil : cibler `.ov .mdl` dans les tests.
- L'API GitHub Pages est bloquée par le proxy de l'environnement (403) : c'est l'utilisateur qui l'active.
- Une clé secrète a été collée dans une conversation : refuser, demander la clé publishable, conseiller de supprimer l'ancienne.
- Le panneau de synchro est masqué si `SB_URL`/`SB_KEY` sont vides.
- Le service worker peut servir une ancienne version : toujours incrémenter `VERSION`.
- L'interface de Supabase change : décrire les étapes par leurs libellés, demander une capture en cas de doute.

## 15. Journal des changements
| Date | Version / commit | Changement |
|---|---|---|
| 2026-11-28 | artefact `1795887015-87b8` | Republication de l'original, `confirm()` remplacés par `askDel`, capacités `db` et `user` déclarées. |
| 2026-11-28 | `1795888649-d6d0` | « Second cerveau » → « Cortex » ; écran entièrement noir au zoom dans le Cortex, côté gauche compris. |
| 2026-11-28 | `1795890216-84cb` | Blocs déplaçables/redimensionnables dans les autres onglets (appui long). |
| 2026-11-28 | `1795891019-7367` | Programmes détaillés multi-sports (course, natation, vélo, marche, cardio). |
| 2026-11-28 | `1795891698-f24c` | Cortex compact : branches qui grandissent avec leur contenu. Audit des bugs B1–B10. |
| 2026-11-28 | `3a47e2f` | Migration GitHub Pages + PWA : dépôt `Atlas`, manifeste, service worker, icônes. |
| 2026-11-28 | `c01a466` | Export / import de sauvegarde (Paramètres > Données). |
| 2026-11-29 | `95a7326`, `6fb7fcb` | Synchronisation Supabase (code puis activation avec l'URL et la clé publishable). |
| 2026-11-29 | `9563c12` | Case « Afficher le mot de passe ». |
| 2026-11-29 | `f0d2537` | Corrections B1 à B7 (blocs, allures, autre cardio, minuit, Finances par onglet). |
| 2026-11-29 | `65d0776` | Accès administrateur réservé à `julien.cln.2006@gmail.com` (avant : tout visiteur était administrateur). |
| 2026-11-29 | `745927a`, `0d6137b` | Barre de navigation : un cadenas par groupe verrouillé avec étiquette PLUS / ATLAS (fin des icônes superposées), icônes visibles sur téléphone. |
| 2026-11-29 | `18e2f30` | Fiche : collaboration Claude/ChatGPT, vérification du site (`sw.js` en `atlas-v10`). |
| 2026-11-29 | `b30dc89` | **Maintien de connexion** : case « Rester connecté », rafraîchissement unique du jeton, session conservée en cas de panne, `base` préservée ; 7 contrôles ajoutés (32 au total) ; service worker `atlas-v11`. |
| 2026-11-29 | `4befb53` | Fiche réécrite en version détaillée ; ajout de `tests/` (25 contrôles, 32 depuis le maintien de connexion) ; décisions mises de côté consignées (§13). |
| 2026-11-29 | `5f73a9c` | Règle : ChatGPT demande confirmation avant toute action GitHub. |
| 2026-12-01 | `6d29c14` | **Bureau** : les agents sont installés directement dans les postes (6 postes occupés + 1 poste libre « sur mesure »), suppression du catalogue séparé ; 1 contrôle ajouté (33) ; service worker `atlas-v12`. |
| 2026-12-01 | `40e7ab6` | **Tâches facultatives** dans les projets (`t.opt`) : hors avancement, pastille, case dans la saisie rapide et le formulaire ; 3 contrôles ajoutés (36) ; service worker `atlas-v13`. |
| 2026-12-01 | `4288aa6` | **Synchronisation Google Agenda** dans les deux sens (§6.8), en attente de l'ID client (`GC_CLIENT` vide = masquée) ; journée entière ; correction B13 (grille du mois sur téléphone) ; 11 contrôles ajoutés (47) ; service worker `atlas-v14`. |
| 2026-12-01 | `f286567` | **Zoom des widgets** (la caméra plonge dans le widget pour ouvrir son onglet, retour en zoom arrière) et **barre façon Dock** sur ordinateur (§6.1) ; 5 contrôles ajoutés (52) ; service worker `atlas-v15`. |
| 2026-12-01 | (ce commit) | Fiche : **§17 IA intégrée** (conception seulement) : modèle économique (3 formules, essai d'1 mois sur ATLAS), choix des modèles (Claude Haiku 5.5 principal, GPT-6 Luna secours), coût par demande, quotas par formule, tables et fonctions SQL (testées sur Postgres 16 : quotas, plafond de coût, droits refusés à l'app), Edge Function, filets de sécurité, RGPD, étapes. Aucun changement de code. |

## 16. Collaboration Claude / ChatGPT (projet « Atlas »)
- Claude est l'**IA principale** d'ATLAS : il réalise toutes les tâches, y compris celles qui reviendraient normalement à ChatGPT (idées, visuels décrits, deuxième avis), si la situation l'exige. ChatGPT complète (brainstorming, relecture, idées visuelles) mais ne remplace pas Claude. À ce jour, seul Claude a un accès en écriture au dépôt (via la session connectée à GitHub) ; tout changement proposé par ChatGPT est repris par Claude dans le dépôt, avec test et entrée au Journal. **ChatGPT doit demander la confirmation explicite de l'utilisateur avant toute action sur GitHub**, ne touche jamais directement `main` (pull requests ou lecture seule), et toute idée est d'abord soumise à Claude pour validation et avis critique.
- Les deux IA partagent le fichier de contexte `CONTEXTE.md` (hors dépôt) et cette fiche de conception, ajoutés au projet « Atlas » de chaque outil. En cas de divergence, **le dépôt GitHub fait foi** pour le code et cette fiche pour l'état du projet.
- Passation entre IA : objectif, contexte utile, ce qui est déjà fait, résultat attendu, contraintes, format de réponse. Relecture croisée : chercher d'abord ce qui est faux ou fragile.
- Règle de désaccord : aucune IA ne s'aligne sur l'avis de l'utilisateur ni sur celui de l'autre ; elle donne l'avis qu'elle juge le meilleur, même contraire.
- Pédagogie : expliquer ce qu'on fait et pourquoi, pour que l'utilisateur dépende de moins en moins de l'IA.

## 17. IA intégrée : modèle économique, choix des modèles, quotas et intégration Supabase (conception, 2026-12-01)
> **Statut : conception seulement, rien n'est codé ni déployé.** Cette section sert de référence le jour où l'IA est ajoutée (d'abord pour la garde-robe, §13.2). Les prix des modèles ont été relevés le **2026-12-01** : ils changent souvent, **les revérifier avant de coder** (pages de prix officielles des fournisseurs).

### 17.1 Modèle économique (décisions de Julien et points ouverts)
- **Trois formules** (déjà dans `PLANS`, §5) : **Gratuit**, **Plus** à 6,99 €/mois, **ATLAS** à 10,99 €/mois.
- **Essai** : décision de Julien, **1 mois gratuit sur la formule ATLAS**, puis abonnement payant (10,99 €/mois ou formule annuelle), **résiliable à tout moment**.
- Règles à respecter pour cet essai (obligations et bonnes pratiques en France/UE) : prix et date de premier prélèvement **affichés clairement à l'inscription** (« Gratuit 30 jours, puis 10,99 €/mois, résiliable à tout moment ») ; **rappel par e-mail ~3 jours avant la fin de l'essai** ; **résiliation en quelques clics** depuis l'app (exigence légale française de résiliation simple). Le modèle ne doit **pas reposer sur l'oubli** des utilisateurs : cela produit remboursements, contestations bancaires (frais) et avis négatifs.
- Points ouverts (suggestions de Claude, **non décidées**) :
  - Prix annuel : 120 €/an ne fait économiser que 9 % (10,99 × 12 = 131,88 €) ; l'usage courant est ≈ 2 mois offerts, soit **99 à 109 €/an**.
  - Carte bancaire demandée à l'essai : au tout début (recherche des 10 premiers utilisateurs), un essai **sans carte** maximise les inscriptions ; passer à l'essai avec carte quand l'app attire du monde régulièrement.
  - Tant que l'IA n'est pas intégrée, 10,99 € est difficile à justifier : prévoir un **prix fondateur** plus bas pour les premiers clients (conservé à vie).
- Prérequis avant tout encaissement : statut légal (micro-entreprise), Stripe, CGV, mentions légales, politique de confidentialité (§11, §13.2).
- Revenu net réel par abonné (commission Stripe ≈ 1,5 % + 0,25 € pour une carte européenne, à revérifier) : Plus ≈ **6,64 €**, ATLAS ≈ **10,58 €** par mois.

### 17.2 Architecture générale : trois étages
1. **Étage 0, moteur de règles local (gratuit, hors-ligne)** : dans `index.html`, sans IA. Exemples : température → épaisseur, pluie → imperméable, couleurs compatibles, pas deux fois la même tenue dans la semaine. Disponible pour **toutes les formules**, y compris Gratuit. Il sert aussi de **secours** si l'IA est indisponible ou si le quota est épuisé.
2. **Étage 1, IA « légère » côté serveur** : un petit modèle bon marché (§17.3) pour les demandes structurées (« propose ma tenue du jour », « décris ce vêtement à partir de la photo »).
3. **Étage 2, gros modèle (plus tard, rarement)** : seulement si une fonction l'exige vraiment (ex. agents du Bureau). Jamais par défaut : il coûte 20 à 40 fois plus cher.

Principe : **l'IA n'est appelée que lorsqu'elle apporte quelque chose que les règles ne savent pas faire**.

### 17.3 Choix des modèles (prix relevés le 2026-12-01, en dollars par million de tokens)
| Rôle | Modèle (identifiant API) | Entrée | Sortie | Images | Pourquoi |
|---|---|---|---|---|---|
| **Principal** | Claude Haiku 5.5 (`claude-haiku-5-5`) | 0,10 $ | 0,50 $ | oui | Le moins cher des grands fournisseurs, rapide, lit les photos. **Attention** : ce prix vaut pour une requête de **moins de 100 000 tokens** ; au-delà, tout coûte 5 fois plus (0,50 $ / 2,50 $). Les requêtes d'ATLAS font ≈ 1 000 à 5 000 tokens : aucun risque si on respecte §17.4. |
| **Secours** (autre fournisseur) | GPT-6 Luna (`gpt-6-luna`, OpenAI) | 0,10 $ | 0,50 $ | oui | Même prix affiché, utile si Anthropic est en panne ou change ses prix. C'est un modèle « qui raisonne » : ses tokens de réflexion sont en général facturés comme de la sortie, donc coût réel **moins prévisible**, à mesurer avant de l'utiliser en principal. |
| Alternative | Gemini 3.5 Flash-Lite (Google) | 0,30 $ | 2,50 $ | oui | Plus cher en sortie (×5). Google propose une offre gratuite, mais **ne pas l'utiliser avec les données ou photos des utilisateurs** (les conditions de l'offre gratuite peuvent permettre l'usage des données pour améliorer les produits : à vérifier, risque RGPD). Gemini 3.1 Flash-Lite (0,25 $ / 1,50 $) est annoncé en fin de vie le 7 mai 2027 : ne pas construire dessus. |
| Gros modèle (étage 2) | Claude Sonnet 5.5 | 2,00 $ | 10,00 $ | oui | Seulement pour des tâches complexes futures. 20 fois Haiku 5.5. |

**Décision proposée : Claude Haiku 5.5 en principal, GPT-6 Luna prêt en secours.** Le code serveur doit passer par un **adaptateur** (une fonction par fournisseur, choix du modèle par variable d'environnement) pour changer de modèle sans toucher à l'app.

### 17.4 Coût réel d'une demande (calcul à refaire si le prompt change)
Règle simple : **coût en micro-dollars (µ$) = tokens d'entrée × prix d'entrée + tokens de sortie × prix de sortie** (avec les prix « par million », 1 token × 0,10 = 0,10 µ$).

| Demande | Entrée | Sortie | Coût avec Haiku 5.5 |
|---|---|---|---|
| Tenue du jour (garde-robe résumée ≈ 60 vêtements + météo + consignes) | ≈ 3 000 tokens | ≈ 300 tokens | 300 + 150 = **≈ 450 µ$ (0,00045 $)** |
| Analyse d'une photo de vêtement (image réduite à 1 024 px de côté) | ≈ 1 400 tokens | ≈ 150 tokens | 140 + 75 = **≈ 215 µ$ (0,0002 $)** |

- Une image coûte environ `largeur × hauteur / 750` tokens chez Claude ; Haiku 5.5 utilise un palier « haute résolution » (une photo 2 000 × 1 500 coûte ≈ 2,5 fois plus qu'avec Haiku 4.5). **Toujours réduire la photo dans l'app avant l'envoi** (1 024 px de côté max, JPEG qualité ≈ 0,8) : moins de tokens, envoi plus rapide, moins de stockage.
- **Exemple sur un mois** pour un abonné ATLAS très actif : 3 tenues/jour × 30 = 90 demandes ≈ 0,04 $, + 50 photos ≈ 0,01 $ → **≈ 0,05 $/mois**, soit moins de 1 % des 10,58 € nets. Avec ce modèle, **le coût de l'IA est faible** ; les quotas servent surtout à **se protéger des abus et des bugs** (boucle infinie, compte piraté, utilisateur qui automatise des milliers de demandes).
- Les vrais coûts fixes à surveiller quand l'app grandira : plan payant Supabase (de l'ordre de 25 $/mois, à revérifier), nom de domaine, commission Stripe.

### 17.5 Quotas par formule (proposition, à valider par Julien)
| Formule | Tenues IA / jour | Analyses photo / mois | Plafond de coût IA / mois | Hors quota |
|---|---|---|---|---|
| Gratuit | 0 | 0 | 0 $ | moteur de règles (§17.2) |
| Plus | 3 | 30 | 0,20 $ | moteur de règles |
| ATLAS (et essai) | 10 | 150 | 1,00 $ | moteur de règles |
| Administrateur | 50 | 500 | 5,00 $ | — |

- **Deux limites cumulées** : un nombre de demandes (compréhensible pour l'utilisateur : « Il te reste 7 tenues aujourd'hui ») **et** un plafond de coût en µ$ (protection absolue, même si un prompt devient plus long que prévu).
- Plafond ATLAS 1 $ ≈ 0,90 € ≤ 9 % du revenu net : même dans le pire cas, l'abonné reste rentable. Règle générale : **le plafond IA d'une formule ne doit jamais dépasser 20 à 30 % de son revenu net**.
- À l'épuisement : réponse claire (« Quota du jour atteint, voici une proposition du moteur ATLAS ») + bascule automatique sur l'étage 0. Jamais d'erreur sèche.

### 17.6 Intégration avec Supabase
#### Pourquoi un serveur est obligatoire
- La **clé d'API** du fournisseur d'IA est un **secret**. Le dépôt est **public** et l'app tourne dans le navigateur : une clé dans `index.html` serait lisible par tous et utilisable sans limite aux frais de Julien. Elle vit **uniquement** dans les secrets d'une **Edge Function** Supabase (petite fonction serveur en TypeScript).
- Le **comptage** doit être fait côté serveur : un compteur dans l'app serait contournable.
- Le **plan** de l'utilisateur doit être lu côté serveur : aujourd'hui `S.plan` est modifiable dans le navigateur (§5, B12). La fonction IA ne doit **jamais** croire le plan envoyé par l'app.
- La fonction n'accepte que des **tâches prévues** (`outfit`, `tag_photo`), avec un prompt **construit par le serveur**. Jamais de texte libre transmis tel quel au modèle : sinon n'importe qui pourrait utiliser ATLAS comme un chatbot gratuit payé par Julien.

#### Schéma d'un appel
```
App ATLAS ──(jeton de connexion Supabase)──▶ Edge Function « ai »
   1. vérifie le jeton → identifiant de l'utilisateur
   2. lit son plan dans public.profiles (côté serveur)
   3. réserve une demande : public.ai_try_consume(...) → refus si quota atteint
   4. construit le prompt, appelle Claude Haiku 5.5 (clé secrète, max_tokens plafonné)
   5. lit usage.input_tokens / usage.output_tokens dans la réponse
   6. enregistre le coût réel : public.ai_record(...)
   7. renvoie le résultat + quota restant ──▶ App (affiche, ou repli sur l'étage 0)
```

#### SQL à exécuter (éditeur SQL de Supabase, le jour venu)
```sql
-- Plan de chaque compte, côté serveur (rempli à la main par l'admin, puis par le webhook Stripe)
create table if not exists public.profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  plan text not null default 'free' check (plan in ('free','plus','atlas','trial','admin')),
  trial_ends_at timestamptz
);
alter table public.profiles enable row level security;
create policy "lire son profil" on public.profiles for select to authenticated using (auth.uid() = user_id);
grant select on public.profiles to authenticated;  -- lecture seule : l'utilisateur ne peut PAS changer son plan

-- Consommation IA par compte et par jour
create table if not exists public.ai_usage (
  user_id uuid references auth.users(id) on delete cascade,
  day date not null default current_date,
  outfit int not null default 0,
  photo int not null default 0,
  in_tok bigint not null default 0,
  out_tok bigint not null default 0,
  cost_micro bigint not null default 0,  -- coût en micro-dollars
  primary key (user_id, day)
);
alter table public.ai_usage enable row level security;
create policy "lire sa conso" on public.ai_usage for select to authenticated using (auth.uid() = user_id);
grant select on public.ai_usage to authenticated;  -- aucune écriture possible depuis l'app

-- Réserve une demande de façon atomique (pas de double comptage si deux appels arrivent ensemble)
create or replace function public.ai_try_consume(
  p_user uuid, p_task text, p_max_day int, p_max_month_photo int, p_max_month_cost bigint
) returns boolean language plpgsql security definer set search_path = public as $$
declare d int; mp int; mc bigint;
begin
  insert into ai_usage(user_id, day) values (p_user, current_date) on conflict do nothing;
  perform 1 from ai_usage where user_id = p_user and day = current_date for update;  -- verrou
  select coalesce(sum(photo),0), coalesce(sum(cost_micro),0) into mp, mc
    from ai_usage where user_id = p_user and day >= date_trunc('month', current_date);
  if mc >= p_max_month_cost then return false; end if;
  if p_task = 'outfit' then
    select outfit into d from ai_usage where user_id = p_user and day = current_date;
    if d >= p_max_day then return false; end if;
    update ai_usage set outfit = outfit + 1 where user_id = p_user and day = current_date;
  elsif p_task = 'tag_photo' then
    if mp >= p_max_month_photo then return false; end if;
    update ai_usage set photo = photo + 1 where user_id = p_user and day = current_date;
  else
    return false;
  end if;
  return true;
end $$;

-- Enregistre le coût réel après la réponse du modèle
create or replace function public.ai_record(p_user uuid, p_in bigint, p_out bigint, p_cost bigint)
returns void language sql security definer set search_path = public as $$
  update ai_usage set in_tok = in_tok + p_in, out_tok = out_tok + p_out, cost_micro = cost_micro + p_cost
  where user_id = p_user and day = current_date;
$$;

-- Seule la fonction serveur (rôle service) peut appeler ces deux fonctions
revoke execute on function public.ai_try_consume(uuid,text,int,int,bigint) from public, anon, authenticated;
revoke execute on function public.ai_record(uuid,bigint,bigint,bigint) from public, anon, authenticated;
grant execute on function public.ai_try_consume(uuid,text,int,int,bigint) to service_role;
grant execute on function public.ai_record(uuid,bigint,bigint,bigint) to service_role;
```
- Pour donner un plan à la main en attendant Stripe : `insert into public.profiles(user_id, plan) values ('<uuid>', 'atlas') on conflict (user_id) do update set plan = excluded.plan;` (uuid visible dans Authentication > Users).
- Coût total du mois (suivi par l'admin) : `select sum(cost_micro)/1e6 as dollars from public.ai_usage where day >= date_trunc('month', current_date);`

#### Edge Function `ai` (modèle de code à adapter, non déployé)
Fichier `supabase/functions/ai/index.ts`. `SUPABASE_URL` et la clé de service sont **fournies automatiquement** par Supabase aux Edge Functions (noms exacts des variables à vérifier dans la doc Supabase au moment du déploiement) : la clé de service ne doit **jamais** apparaître dans le dépôt, dans `index.html` ni dans une conversation. Seule `ANTHROPIC_API_KEY` est ajoutée par Julien dans les secrets.
```ts
import { createClient } from "jsr:@supabase/supabase-js@2";

const ORIGIN = "https://jujucln51-jpg.github.io";           // CORS : seul le site ATLAS
const MODEL = Deno.env.get("AI_MODEL") ?? "claude-haiku-5-5";
const PRICE = { in: 0.10, out: 0.50 };                       // $ / million de tokens = µ$ / token (revérifier)
const LIMITS: Record<string, { day: number; photo: number; cost: number }> = {
  free:  { day: 0,  photo: 0,   cost: 0 },
  plus:  { day: 3,  photo: 30,  cost: 200_000 },             // 0,20 $
  atlas: { day: 10, photo: 150, cost: 1_000_000 },           // 1,00 $
  trial: { day: 10, photo: 150, cost: 1_000_000 },
  admin: { day: 50, photo: 500, cost: 5_000_000 },
};
const cors = {
  "Access-Control-Allow-Origin": ORIGIN,
  "Access-Control-Allow-Headers": "authorization, apikey, content-type",
};
const json = (b: unknown, s = 200) =>
  new Response(JSON.stringify(b), { status: s, headers: { ...cors, "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);

  // 1. Qui appelle ? (jeton de connexion envoyé par l'app)
  const jwt = (req.headers.get("Authorization") ?? "").replace("Bearer ", "");
  const { data: { user } } = await db.auth.getUser(jwt);
  if (!user) return json({ error: "non connecté" }, 401);

  // 2. Plan lu côté serveur (jamais celui envoyé par l'app)
  const { data: prof } = await db.from("profiles").select("plan, trial_ends_at").eq("user_id", user.id).maybeSingle();
  let plan = prof?.plan ?? "free";
  if (plan === "trial" && prof?.trial_ends_at && new Date(prof.trial_ends_at) < new Date()) plan = "free";
  const lim = LIMITS[plan] ?? LIMITS.free;

  // 3. Tâche prévue uniquement + réservation du quota
  const { task, payload } = await req.json();
  if (task !== "outfit" && task !== "tag_photo") return json({ error: "tâche inconnue" }, 400);
  const { data: ok } = await db.rpc("ai_try_consume", {
    p_user: user.id, p_task: task, p_max_day: lim.day, p_max_month_photo: lim.photo, p_max_month_cost: lim.cost,
  });
  if (!ok) return json({ quota: false });                    // l'app bascule sur le moteur de règles

  // 4. Prompt construit par le serveur, sortie plafonnée
  const content = task === "outfit"
    ? [{ type: "text", text: buildOutfitPrompt(payload) }]   // garde-robe résumée + météo, < 10 000 tokens
    : [{ type: "image", source: { type: "base64", media_type: "image/jpeg", data: payload.image } },
       { type: "text", text: TAG_PROMPT }];
  const r = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: {
      "x-api-key": Deno.env.get("ANTHROPIC_API_KEY")!,
      "anthropic-version": "2023-06-01",
      "content-type": "application/json",
    },
    body: JSON.stringify({ model: MODEL, max_tokens: 500, messages: [{ role: "user", content }] }),
  });
  if (!r.ok) return json({ error: "ia indisponible" }, 502);  // l'app bascule sur le moteur de règles
  const out = await r.json();

  // 5-6. Coût réel enregistré
  const tin = out.usage.input_tokens, tout = out.usage.output_tokens;
  await db.rpc("ai_record", { p_user: user.id, p_in: tin, p_out: tout,
    p_cost: Math.ceil(tin * PRICE.in + tout * PRICE.out) });

  // 7. Résultat
  return json({ quota: true, text: out.content?.[0]?.text ?? "" });
});
// buildOutfitPrompt et TAG_PROMPT : à écrire avec la fonction garde-robe (demander une réponse JSON courte).
```
Limite connue de ce modèle : si l'appel au fournisseur échoue après la réservation, la demande est comptée sans coût. Acceptable (au pire une demande perdue pour l'utilisateur) ; améliorable plus tard par une fonction `ai_refund`.

#### Côté app (`index.html`)
- Nouvelle fonction `aiCall(task, payload)` : `fetch(SB_URL + '/functions/v1/ai', { method: 'POST', headers: { Authorization: 'Bearer ' + jeton (via sbToken()), apikey: SB_KEY, 'Content-Type': 'application/json' }, body })`.
- Si non connecté, `quota:false`, erreur réseau ou 502 → **moteur de règles** (étage 0) avec un message clair.
- Afficher le quota restant (lecture de `ai_usage` autorisée par RLS, ou renvoyé par la fonction).
- Photos : réduction dans un `<canvas>` (1 024 px max, JPEG 0,8) avant envoi ; stockage dans un bucket **privé** Supabase Storage `wardrobe`, un dossier par `user_id`, avec règles RLS de stockage limitant chaque compte à son dossier.
- Ajouter `api.anthropic.com` n'est pas nécessaire dans `sw.js` : l'app n'appelle jamais le fournisseur directement, seulement Supabase (déjà exclu du cache).

### 17.7 Filets de sécurité financiers (à mettre en place avant d'ouvrir l'IA)
1. **Limite de dépense mensuelle** dans la console du fournisseur (Anthropic Console : limite et alertes de dépense) : commencer à **10 $/mois**. Même avec un bug dans le comptage, la facture ne peut pas exploser.
2. **Crédits prépayés** plutôt qu'une facturation sans plafond, si le fournisseur le propose.
3. **`max_tokens` plafonné** dans chaque appel (500) et taille de prompt contrôlée (< 10 000 tokens, très loin du seuil de 100 000 au-delà duquel Haiku 5.5 coûte 5 fois plus).
4. **Contrôle d'origine (CORS)** limité au site ATLAS et **tâches fermées** (§17.6).
5. Requête de suivi du coût total (§17.6) consultée régulièrement par l'admin (plus tard : un widget dans le Bureau).

### 17.8 Confidentialité (RGPD)
- Les données envoyées à l'IA (description de la garde-robe, météo, photos de vêtements) partent chez un fournisseur américain : à mentionner dans la **politique de confidentialité**, avec la finalité. Envoyer **le minimum** (pas de nom, pas d'e-mail, pas de visage : demander des photos du vêtement seul).
- Vérifier les conditions du fournisseur choisi sur la réutilisation des données envoyées par API (les offres API payantes des grands fournisseurs excluent en général l'entraînement sur ces données ; **à confirmer** dans leurs conditions au moment de l'intégration). Éviter les offres gratuites pour des données d'utilisateurs (§17.3).
- Suppression du compte → suppression de `profiles`, `ai_usage` (cascade) et des photos du bucket.

### 17.9 Étapes d'intégration (ordre recommandé)
| Étape | Contenu | Qui | Coût |
|---|---|---|---|
| 0 | Garde-robe dans ATLAS (`S.wardrobe[]`, saisie, synchro) + **moteur de règles** local | Claude | 0 € |
| 1 | Tables `profiles` et `ai_usage`, fonctions `ai_try_consume` / `ai_record` (§17.6) | Julien exécute le SQL fourni | 0 € |
| 2 | Compte Anthropic, crédits prépayés, limite de dépense, clé d'API ajoutée **directement** dans Supabase (Edge Functions > Secrets, nom `ANTHROPIC_API_KEY`) — la clé n'est jamais collée dans une conversation | Julien | quelques $ de crédit |
| 3 | Edge Function `ai`, tâche `outfit` seulement, testée sur le compte admin | Claude écrit, Julien déploie (étapes pas à pas) | ≈ 0 € |
| 4 | Côté app : `aiCall`, affichage du quota, repli sur le moteur de règles ; tests avec un faux serveur (`page.route`) dans `tests/` | Claude | 0 € |
| 5 | Photos : bucket privé, réduction des images, tâche `tag_photo` | Claude + Julien (bucket) | ≈ 0 € |
| 6 | Ouverture aux formules Plus/ATLAS : seulement **après** Stripe + webhook qui remplit `profiles.plan` (§13.2) | les deux | Stripe |

Tant que l'étape 6 n'est pas faite, l'IA reste **réservée au compte administrateur** (plan `admin` dans `profiles`).
