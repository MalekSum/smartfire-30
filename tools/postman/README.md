# Collection Postman : API Cloud SmartFire-30 (E5)

Tests de l'API REST du Cloud (contrat v1.1, section 6), en complément des commandes curl de
`docs/resultats/rest_tests.txt`.

| Fichier | Rôle |
|---|---|
| `smartfire30_api.postman_collection.json` | 8 requêtes avec tests automatiques (statut HTTP, champs attendus) |
| `smartfire30_local.postman_environment.example.json` | variables `baseUrl` et `apiKey` (vide) |

**Aucune clé dans Git :** `apiKey` reste vide dans le fichier commité. On la remplit seulement dans
Postman, en local, avec la valeur `CLOUD_API_KEY` de son `.env`.

## Utilisation

1. Démarrer la pile avec la clé définie : `CLOUD_API_KEY` renseignée dans `.env`, puis `docker compose up -d`.
   Sans clé définie, l'API accepte toute écriture et les requêtes 07 et 08 ne renvoient pas 401.
2. Postman, **Import** : les deux fichiers JSON.
3. **Environments**, « SmartFire-30 local (exemple) » : mettre la clé dans `apiKey` (colonne *Current value*),
   puis sélectionner cet environnement en haut à droite.
4. Clic droit sur la collection, **Run collection**, **Run**.

## Résultat attendu

| N° | Requête | Attendu |
|---|---|---|
| 01 | `GET /api/health` | 200, `{"ok":true}` |
| 02 | `GET /api/modele/version` | 200, clés `edge`, `fog`, `cloud` |
| 03 | `GET /api/stats` | 200, champ `total` |
| 04 | `GET /api/export?limit=10` | 200 |
| 05 | `POST /api/infer` avec clé | 200, champ `y` |
| 06 | `POST /api/mesures` avec clé | 200 |
| 07 | `POST /api/infer` sans clé | 401 |
| 08 | `POST /api/mesures` sans clé | 401 |

La requête 06 ajoute une mesure de test (`id` = `edge30-emul`) dans la base : à lancer sur la base
de test, pas juste avant la démo.
