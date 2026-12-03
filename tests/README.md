# Tests d'ATLAS

Tests de non-régression (Playwright + Chrome), sans dépendance au vrai Supabase.

    python3 -m pip install playwright
    python3 tests/test_atlas.py          # CHROME=/chemin/vers/chrome si besoin

- `test_atlas.py` : vues, blocs (non coupés, sans chevauchement), bugs B1 à B6, administrateur, export, navigation, synchronisation entre deux appareils.
- `mock_supabase.py` : faux serveur Supabase local (auth e-mail + table `atlas_state`).
- Piège connu : le service worker met en cache les requêtes GET d'autres hôtes ; en test, l'hôte du faux serveur doit contenir « supabase » (`supabase.localhost`), comme le vrai.

- `test_securite.py` : sécurité (XSS avec données piégées, CSP, import, mot de passe). `maj_csp.py` : à lancer après toute modification d'un `<script>` de `index.html` (recalcule les empreintes de la CSP).
- Les tests lancent Chrome avec `--no-proxy-server` et une règle de résolution pour `supabase.localhost` (indispensable si l'environnement impose un proxy).
