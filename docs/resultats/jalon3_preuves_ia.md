# Preuves IA du Jalon 3 (Bahi, 20 décembre 2026)

Toutes les valeurs sont mesurées [M] sur la pile Docker locale de Bahi (Mosquitto de développement sans mot de passe via un `docker-compose.override.yml` local, Fog, Cloud, Node-RED). Les captures d'écran sont dans `docs/resultats/captures_j3/`.

## 1. Modèles sur plusieurs couches

```
docker compose logs fog | Select-String "version"
Modèle Fog chargé, version 2

curl.exe -s http://localhost:8000/api/modele/version
{"edge":1,"fog":2,"cloud":2}
```

Ligne d'export du Cloud (mode S2) : `y_fog = 0`, `y_final = 0`, `mv_edge = 1`, `mv_fog = 2`, `y_true = 0` (émulateur uniquement).

## 2. Démonstration de dérive en ligne

Mode S2 imposé, émulateur : `python -m tools.emulator --kind normal --n 300 --mode S2 --no-statut`, puis le même avec `--derive gaz:400`. Comparaison des deux séries (`ia/derive_compare_runs.py`, référence = lignes 1 à 320 de l'export, nouvelle série = 300 lignes suivantes) :

| Variable | Moyenne référence | Moyenne avec dérive | KS |
|---|---|---|---|
| t | 24,13 | 24,12 | 0,010 |
| h | 63,28 | 63,29 | 0,011 |
| gaz | 227,24 | 627,24 | 1,000 |
| flame | 0,00 | 0,00 | 0,000 |
| dt | 0,00 | 0,00 | 0,014 |

`python -m ia.drift --url http://localhost:8000` (comparaison à la population d'entraînement) : après la référence, t KS 0,512, h 0,929, gaz 0,695 ; après la série avec dérive, t 0,512, h 0,938, gaz 0,270. Ces valeurs signalent une dérive sur t et h sans qu'elle ait été injectée : un épisode unique ne représente pas la population d'entraînement. La lecture fiable est la comparaison des deux séries ci-dessus.

## 3. Rechargement du Fog (`ia/mesure_rechargement_fog.py`)

Le Fog interroge `/api/modele/version` toutes les 30 s (valeur fixe dans le code) et recharge à chaud quand la version du Fog change.

| Essai | Version publiée | Délai de rechargement |
|---|---|---|
| 1 | 3 | 21,6 s |
| 2 | 2 | 29,6 s |
| 3 | 3 | 30,2 s |
| 4 | 2 | 30,1 s |
| 5 | 3 | 29,5 s |
| 6 | 2 | 30,1 s |

Moyenne 28,5 s, minimum 21,6 s, maximum 30,2 s. L'objectif « moins de 30 s » n'est pas garanti : trois essais sur six le dépassent de peu. Après l'essai, le registre est remis à la version 2 (`/api/modele/version` : `{"edge":1,"fog":2,"cloud":2}`) et `git restore` laisse `models/registry.json` identique à Git.

## 4. Limites

- Les séries d'émulateur ne sont pas des mesures de capteurs réels ; `y_true` n'existe que dans l'émulateur.
- La comparaison à deux séries est contrôlée (même émulateur).
- La mesure de rechargement inclut environ 1 s d'interrogation des journaux Docker.
