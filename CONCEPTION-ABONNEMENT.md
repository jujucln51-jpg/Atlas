# ATLAS : fiche de conception « abonnement » (abonnements, essai, IA intégrée)

> **Fiche à utiliser dès que l'on travaille sur les abonnements, l'essai gratuit, les paiements ou l'IA intégrée d'ATLAS.** Elle complète la fiche principale `CONCEPTION.md` (code, synchronisation Supabase, sécurité, journal), qu'il faut aussi lire : les numéros de section précédés de « CONCEPTION.md » renvoient à cette fiche principale. Créée le 2026-12-01 (auparavant §17 de `CONCEPTION.md`). Toute modification de cette fiche est notée dans le Journal de `CONCEPTION.md` (§15).
> Dépôt **public** : aucune donnée personnelle ni secret ici (pas de clé d'API, pas de clé de service).

> **Statut : conception seulement, rien n'est codé ni déployé.** Cette fiche sert de référence le jour où les abonnements et l'IA sont mis en place (IA d'abord pour la garde-robe, CONCEPTION.md §13.2). Les prix des modèles ont été relevés le **2026-12-01** : ils changent souvent, **les revérifier avant de coder** (pages de prix officielles des fournisseurs).

## 1. Modèle économique (décisions de Julien et points ouverts)
- **Trois formules** (déjà dans `PLANS`, CONCEPTION.md §5) : **Gratuit**, **Plus** à 6,99 €/mois, **ATLAS** à 10,99 €/mois.
- **Essai** : décision de Julien, **1 mois gratuit sur la formule ATLAS**, puis abonnement payant (10,99 €/mois ou formule annuelle), **résiliable à tout moment**.
- Règles à respecter pour cet essai (obligations et bonnes pratiques en France/UE) : prix et date de premier prélèvement **affichés clairement à l'inscription** (« Gratuit 30 jours, puis 10,99 €/mois, résiliable à tout moment ») ; **rappel par e-mail ~3 jours avant la fin de l'essai** ; **résiliation en quelques clics** depuis l'app (exigence légale française de résiliation simple). Le modèle ne doit **pas reposer sur l'oubli** des utilisateurs : cela produit remboursements, contestations bancaires (frais) et avis négatifs.
- Points ouverts (suggestions de Claude, **non décidées**) :
  - Prix annuel : 120 €/an ne fait économiser que 9 % (10,99 × 12 = 131,88 €) ; l'usage courant est ≈ 2 mois offerts, soit **99 à 109 €/an**.
  - Carte bancaire demandée à l'essai : au tout début (recherche des 10 premiers utilisateurs), un essai **sans carte** maximise les inscriptions ; passer à l'essai avec carte quand l'app attire du monde régulièrement.
  - Tant que l'IA n'est pas intégrée, 10,99 € est difficile à justifier : prévoir un **prix fondateur** plus bas pour les premiers clients (conservé à vie).
- Prérequis avant tout encaissement : statut légal (micro-entreprise), Stripe, CGV, mentions légales, politique de confidentialité (CONCEPTION.md §11 et §13.2).
- Revenu net réel par abonné (commission Stripe ≈ 1,5 % + 0,25 € pour une carte européenne, à revérifier) : Plus ≈ **6,64 €**, ATLAS ≈ **10,58 €** par mois.

## 2. Architecture générale : trois étages
1. **Étage 0, moteur de règles local (gratuit, hors-ligne)** : dans `index.html`, sans IA. Exemples : température → épaisseur, pluie → imperméable, couleurs compatibles, pas deux fois la même tenue dans la semaine. Disponible pour **toutes les formules**, y compris Gratuit. Il sert aussi de **secours** si l'IA est indisponible ou si le quota est épuisé.
2. **Étage 1, IA « légère » côté serveur** : un petit modèle bon marché (§3) pour les demandes structurées (« propose ma tenue du jour », « décris ce vêtement à partir de la photo »).
3. **Étage 2, gros modèle (plus tard, rarement)** : seulement si une fonction l'exige vraiment (ex. agents du Bureau). Jamais par défaut : il coûte 20 à 40 fois plus cher.

Principe : **l'IA n'est appelée que lorsqu'elle apporte quelque chose que les règles ne savent pas faire**.

## 3. Choix des modèles (prix relevés le 2026-12-01, en dollars par million de tokens)
| Rôle | Modèle (identifiant API) | Entrée | Sortie | Images | Pourquoi |
|---|---|---|---|---|---|
| **Principal** | Claude Haiku 5.5 (`claude-haiku-5-5`) | 0,10 $ | 0,50 $ | oui | Le moins cher des grands fournisseurs, rapide, lit les photos. **Attention** : ce prix vaut pour une requête de **moins de 100 000 tokens** ; au-delà, tout coûte 5 fois plus (0,50 $ / 2,50 $). Les requêtes d'ATLAS font ≈ 1 000 à 5 000 tokens : aucun risque si on respecte §4. |
| **Secours** (autre fournisseur) | GPT-6 Luna (`gpt-6-luna`, OpenAI) | 0,10 $ | 0,50 $ | oui | Même prix affiché, utile si Anthropic est en panne ou change ses prix. C'est un modèle « qui raisonne » : ses tokens de réflexion sont en général facturés comme de la sortie, donc coût réel **moins prévisible**, à mesurer avant de l'utiliser en principal. |
| Alternative | Gemini 3.5 Flash-Lite (Google) | 0,30 $ | 2,50 $ | oui | Plus cher en sortie (×5). Google propose une offre gratuite, mais **ne pas l'utiliser avec les données ou photos des utilisateurs** (les conditions de l'offre gratuite peuvent permettre l'usage des données pour améliorer les produits : à vérifier, risque RGPD). Gemini 3.1 Flash-Lite (0,25 $ / 1,50 $) est annoncé en fin de vie le 7 mai 2027 : ne pas construire dessus. |
| Gros modèle (étage 2) | Claude Sonnet 5.5 | 2,00 $ | 10,00 $ | oui | Seulement pour des tâches complexes futures. 20 fois Haiku 5.5. |

**Décision proposée : Claude Haiku 5.5 en principal, GPT-6 Luna prêt en secours.** Le code serveur doit passer par un **adaptateur** (une fonction par fournisseur, choix du modèle par variable d'environnement) pour changer de modèle sans toucher à l'app.

## 4. Coût réel d'une demande (calcul à refaire si le prompt change)
Règle simple : **coût en micro-dollars (µ$) = tokens d'entrée × prix d'entrée + tokens de sortie × prix de sortie** (avec les prix « par million », 1 token × 0,10 = 0,10 µ$).

| Demande | Entrée | Sortie | Coût avec Haiku 5.5 |
|---|---|---|---|
| Tenue du jour (garde-robe résumée ≈ 60 vêtements + météo + consignes) | ≈ 3 000 tokens | ≈ 300 tokens | 300 + 150 = **≈ 450 µ$ (0,00045 $)** |
| Analyse d'une photo de vêtement (image réduite à 1 024 px de côté) | ≈ 1 400 tokens | ≈ 150 tokens | 140 + 75 = **≈ 215 µ$ (0,0002 $)** |

- Une image coûte environ `largeur × hauteur / 750` tokens chez Claude ; Haiku 5.5 utilise un palier « haute résolution » (une photo 2 000 × 1 500 coûte ≈ 2,5 fois plus qu'avec Haiku 4.5). **Toujours réduire la photo dans l'app avant l'envoi** (1 024 px de côté max, JPEG qualité ≈ 0,8) : moins de tokens, envoi plus rapide, moins de stockage.
- **Exemple sur un mois** pour un abonné ATLAS très actif : 3 tenues/jour × 30 = 90 demandes ≈ 0,04 $, + 50 photos ≈ 0,01 $ → **≈ 0,05 $/mois**, soit moins de 1 % des 10,58 € nets. Avec ce modèle, **le coût de l'IA est faible** ; les quotas servent surtout à **se protéger des abus et des bugs** (boucle infinie, compte piraté, utilisateur qui automatise des milliers de demandes).
- Les vrais coûts fixes à surveiller quand l'app grandira : plan payant Supabase (de l'ordre de 25 $/mois, à revérifier), nom de domaine, commission Stripe.

## 5. Quotas par formule (proposition, à valider par Julien)
| Formule | Tenues IA / jour | Analyses photo / mois | Plafond de coût IA / mois | Hors quota |
|---|---|---|---|---|
| Gratuit | 0 | 0 | 0 $ | moteur de règles (§2) |
| Plus | 3 | 30 | 0,20 $ | moteur de règles |
| ATLAS (et essai) | 10 | 150 | 1,00 $ | moteur de règles |
| Administrateur | 50 | 500 | 5,00 $ | — |

- **Deux limites cumulées** : un nombre de demandes (compréhensible pour l'utilisateur : « Il te reste 7 tenues aujourd'hui ») **et** un plafond de coût en µ$ (protection absolue, même si un prompt devient plus long que prévu).
- Plafond ATLAS 1 $ ≈ 0,90 € ≤ 9 % du revenu net : même dans le pire cas, l'abonné reste rentable. Règle générale : **le plafond IA d'une formule ne doit jamais dépasser 20 à 30 % de son revenu net**.
- À l'épuisement : réponse claire (« Quota du jour atteint, voici une proposition du moteur ATLAS ») + bascule automatique sur l'étage 0. Jamais d'erreur sèche.

## 6. Intégration avec Supabase
### Pourquoi un serveur est obligatoire
- La **clé d'API** du fournisseur d'IA est un **secret**. Le dépôt est **public** et l'app tourne dans le navigateur : une clé dans `index.html` serait lisible par tous et utilisable sans limite aux frais de Julien. Elle vit **uniquement** dans les secrets d'une **Edge Function** Supabase (petite fonction serveur en TypeScript).
- Le **comptage** doit être fait côté serveur : un compteur dans l'app serait contournable.
- Le **plan** de l'utilisateur doit être lu côté serveur : aujourd'hui `S.plan` est modifiable dans le navigateur (CONCEPTION.md §5, bug B12). La fonction IA ne doit **jamais** croire le plan envoyé par l'app.
- La fonction n'accepte que des **tâches prévues** (`outfit`, `tag_photo`), avec un prompt **construit par le serveur**. Jamais de texte libre transmis tel quel au modèle : sinon n'importe qui pourrait utiliser ATLAS comme un chatbot gratuit payé par Julien.

### Schéma d'un appel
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

### SQL à exécuter (éditeur SQL de Supabase, le jour venu)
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

### Edge Function `ai` (modèle de code à adapter, non déployé)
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

### Côté app (`index.html`)
- Nouvelle fonction `aiCall(task, payload)` : `fetch(SB_URL + '/functions/v1/ai', { method: 'POST', headers: { Authorization: 'Bearer ' + jeton (via sbToken()), apikey: SB_KEY, 'Content-Type': 'application/json' }, body })`.
- Si non connecté, `quota:false`, erreur réseau ou 502 → **moteur de règles** (étage 0) avec un message clair.
- Afficher le quota restant (lecture de `ai_usage` autorisée par RLS, ou renvoyé par la fonction).
- Photos : réduction dans un `<canvas>` (1 024 px max, JPEG 0,8) avant envoi ; stockage dans un bucket **privé** Supabase Storage `wardrobe`, un dossier par `user_id`, avec règles RLS de stockage limitant chaque compte à son dossier.
- Ajouter `api.anthropic.com` n'est pas nécessaire dans `sw.js` : l'app n'appelle jamais le fournisseur directement, seulement Supabase (déjà exclu du cache).

## 7. Filets de sécurité financiers (à mettre en place avant d'ouvrir l'IA)
1. **Limite de dépense mensuelle** dans la console du fournisseur (Anthropic Console : limite et alertes de dépense) : commencer à **10 $/mois**. Même avec un bug dans le comptage, la facture ne peut pas exploser.
2. **Crédits prépayés** plutôt qu'une facturation sans plafond, si le fournisseur le propose.
3. **`max_tokens` plafonné** dans chaque appel (500) et taille de prompt contrôlée (< 10 000 tokens, très loin du seuil de 100 000 au-delà duquel Haiku 5.5 coûte 5 fois plus).
4. **Contrôle d'origine (CORS)** limité au site ATLAS et **tâches fermées** (§6).
5. Requête de suivi du coût total (§6) consultée régulièrement par l'admin (plus tard : un widget dans le Bureau).

## 8. Confidentialité (RGPD)
- Les données envoyées à l'IA (description de la garde-robe, météo, photos de vêtements) partent chez un fournisseur américain : à mentionner dans la **politique de confidentialité**, avec la finalité. Envoyer **le minimum** (pas de nom, pas d'e-mail, pas de visage : demander des photos du vêtement seul).
- Vérifier les conditions du fournisseur choisi sur la réutilisation des données envoyées par API (les offres API payantes des grands fournisseurs excluent en général l'entraînement sur ces données ; **à confirmer** dans leurs conditions au moment de l'intégration). Éviter les offres gratuites pour des données d'utilisateurs (§3).
- Suppression du compte → suppression de `profiles`, `ai_usage` (cascade) et des photos du bucket.

## 9. Étapes d'intégration (ordre recommandé)
| Étape | Contenu | Qui | Coût |
|---|---|---|---|
| 0 | Garde-robe dans ATLAS (`S.wardrobe[]`, saisie, synchro) + **moteur de règles** local | Claude | 0 € |
| 1 | Tables `profiles` et `ai_usage`, fonctions `ai_try_consume` / `ai_record` (§6) | Julien exécute le SQL fourni | 0 € |
| 2 | Compte Anthropic, crédits prépayés, limite de dépense, clé d'API ajoutée **directement** dans Supabase (Edge Functions > Secrets, nom `ANTHROPIC_API_KEY`) — la clé n'est jamais collée dans une conversation | Julien | quelques $ de crédit |
| 3 | Edge Function `ai`, tâche `outfit` seulement, testée sur le compte admin | Claude écrit, Julien déploie (étapes pas à pas) | ≈ 0 € |
| 4 | Côté app : `aiCall`, affichage du quota, repli sur le moteur de règles ; tests avec un faux serveur (`page.route`) dans `tests/` | Claude | 0 € |
| 5 | Photos : bucket privé, réduction des images, tâche `tag_photo` | Claude + Julien (bucket) | ≈ 0 € |
| 6 | Ouverture aux formules Plus/ATLAS : seulement **après** Stripe + webhook qui remplit `profiles.plan` (CONCEPTION.md §13.2) | les deux | Stripe |

Tant que l'étape 6 n'est pas faite, l'IA reste **réservée au compte administrateur** (plan `admin` dans `profiles`).
