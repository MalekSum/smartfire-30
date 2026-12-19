# ia/ : volet intelligence artificielle (E7), Bensoula Abdelbahi



Tout se lance depuis la racine du dépôt, avec le venv actif : `python -m ia.<script>`.

Python 3.11 ; numpy 1.26.4, scikit-learn 1.5.2, joblib 1.4.2 (contrat §8). Installation : `pip install -r ia/requirements.txt`.

Données **synthétiques** (conventions du contrat §4), pas de mesures réelles. Tous les chiffres sont [M] sauf mention contraire.



## Scripts, dans l'ordre logique



| Script | Rôle | Sortie |
|---|---|---|
| `generator.py` | génère des épisodes (`episode(kind, n, rng)`, importé par l'émulateur) | DataFrame |
| `check_contract.py` | compare les plages générées au contrat §4 | `docs/resultats/check_contract_v1.txt` |
| `make_stubs.py`, `check_stubs.py` | modèles provisoires v0 | `models/*/model_*_v0.joblib`, `edge/model_stub.h` |
| `split.py`, `check_split.py` | découpage 70/15/15 **par épisode**, contrôles anti-fuite | n/a |
| `make_dataset.py` | écrit le jeu v1 (graine 42) | `data/dataset_v1.csv` |
| `notebooks/build_01_exploration.py` | construit et exécute le notebook | `notebooks/01_exploration.ipynb` |
| `metrics.py` | précision, rappel, F1, fausses alarmes, délai de détection | n/a |
| `train.py` | compare seuil, arbre, Edge, Fog, Cloud sur 5 graines | `docs/resultats/qualite.csv` |
| `compress.py` | balayage de compression de l'Edge | `compression_balayage.csv`, `taille_vs_f1.png` |
| `export_edge.py` | export C du modèle Edge et contrôle C/Python | `edge/model.h`, `edge/test_data.h`, `models/edge/model_edge_v1.joblib` |
| `publish_model.py` | met à jour `models/registry.json` | registre |
| `build_v1.py` | entraîne Fog et Cloud v1 (graine 42) et publie les 3 couches | `models/*/model_*_v1.joblib` |
| `drift.py` | distance KS sur les mesures normales (seuil 0,2) | rapport console |
| `retrain.py` | ré-entraînement après dérive, publication v2 | `models/fog`, `models/cloud` en v2 |



`compression_balayage.csv` n'est pas dans la liste du contrat §9 : c'est un fichier d'appui à `qualite.csv`.



## Principes



- Split par épisode : les secondes voisines sont quasi identiques, un split par ligne gonflerait les scores (fuite).

- `episode_id`, `kind`, `split` sont des métadonnées, jamais des features. Ordre des features : `[t, h, gaz, flame, dt]`.

- Hyperparamètres du brief non réglés ; tout réglage se décide sur `val`, le test sert aux chiffres finaux.

- Le C de micromlgen vote à raison d'un vote par arbre (vote dur) ; scikit-learn moyenne les probabilités (vote doux). Sur les 500 lignes de `test_data.h` : 0 écart entre le C et Python.



## Résultats (test, moyenne sur 5 graines)



| Modèle | F1 incendie | Fausses alarmes | Incendies manqués |
|---|---|---|---|
| Détecteur à seuil | 0,776 ± 0,055 | 0,101 | 0,169 |
| Arbre profondeur 4 | 0,960 ± 0,033 | 0,005 | 0,060 |
| Edge (8 arbres, prof. 6) | 0,971 ± 0,023 | 0,005 | 0,043 |
| Fog (100 arbres, prof. 12) | 0,968 ± 0,026 | 0,007 | 0,044 |
| Cloud (gradient boosting) | 0,963 ± 0,025 | 0,009 | 0,048 |



- Edge, arbre, Fog et Cloud ne sont pas classables : leurs écarts sont inférieurs à l'écart-type.

- Perte de compression (F1 incendie, Fog moins Edge) : -0,003 ± 0,006, soit aucune perte mesurable. Tailles joblib : 6 139 Ko contre 56 Ko.

- Edge déployé (graine 42) : 494/500 = 0,9880 sur `test_data.h`, que l'ESP32 simulé doit retrouver.

- Dérive (gaz +400) : KS 0,73 sur `gaz`, sous 0,13 ailleurs. Fog v1 F1 0,953, v2 0,968 sur données dérivées inconnues.



## Limites



Jeu synthétique facile à séparer ; seulement 6 épisodes `couvant` dans le test ; la vapeur reste sous `gaz` 2000 ; `y_true` n'existe qu'en simulation ; l'Edge compilé exige un nouveau firmware pour être mis à jour ; Flash/RAM de l'ESP32 non mesurées (compilation Wokwi, Rabah).

## Lecture des chiffres

- F1 incendie du tableau : moyenne sur 5 graines [M]. `models/registry.json` donne le F1 du modèle déployé, graine 42 seule [M] : les deux valeurs diffèrent, ce n'est pas une erreur.
- Taille de l'Edge : 56,0 Ko = moyenne de qualite.csv sur les graines 1 à 5 (de 51,2 à 61,7 Ko) [M] ; 50,8 Ko = modèle Edge déployé (graine 42), non compressé [M].
- Fog et Cloud déployés : fichiers `.joblib` compressés (`compress=3`) ; `taille_ko` du registre est celle du fichier compressé.
- Jeu de données : `data/dataset_v1_sample.csv` est un échantillon ; le jeu complet se régénère avec `python -m ia.make_dataset` (graine 42).
- Rejouer le ré-entraînement depuis zéro : `python -m ia.build_v1` (registre remis à la version 1) puis `python -m ia.retrain`.
- Nettoyage du Jalon 2 : `python -m ia.nettoyage`.
- Le notebook build_01_exploration.py lit data/dataset_v1.csv : lancer d'abord python -m ia.make_dataset.

## Analyses complémentaires (remarques du Dr Djerbi)

Script : `python -m ia.analyse_djerbi` (écrit `docs/resultats/confusion_par_type.csv` et `docs/resultats/sensibilite.csv`).

### Taux de flamme
Épisodes incendie, graine 42 [M] : 81,3 % sur les lignes étiquetées incendie, 84,2 % sur les 10 dernières secondes, 64,4 % sur toutes les lignes. Le générateur met `flame = 1` avec une probabilité de 0,85 à chaque seconde une fois la rampe au-dessus de 0,3 : le « environ 85 % » du contrat vaut donc pour le plateau, pas pour toutes les lignes étiquetées incendie.

### Confusion par type d'épisode
Jeu de test, graine 42, modèle Edge (8 arbres, profondeur 6) [M]. Détail complet : `confusion_par_type.csv`.

| Type (classe vraie) | Lignes | Edge prédit 0 / 1 / 2 | Seuil gaz >= 2000 prédit 2 |
|---|---|---|---|
| normal (0) | 4 791 | 4 784 / 7 / 0 | 0 |
| cuisson (1) | 1 336 | 26 / 1 256 / 54 | 485 |
| vapeur (1) | 1 638 | 54 / 1 584 / 0 | 0 |
| incendie (2) | 2 572 | 8 / 17 / 2 547 | 2 196 |
| couvant (2) | 817 | 0 / 39 / 778 | 665 |

Le détecteur à seuil donne l'alarme sur 36,3 % des lignes de cuisson (485 sur 1 336), l'Edge sur 4,0 % (54). Le seuil manque 14,6 % des lignes d'incendie et 18,6 % du feu couvant ; l'Edge en manque 1,0 % et 4,8 % (classées en perturbation). Le seuil ne se déclenche jamais sur la vapeur (gaz sous 2000 par construction du contrat).

### Sensibilité
5 graines, moyenne ± écart-type [M]. Entraînement sur données propres, test sur données dégradées.

| Variante | F1 incendie | Fausses alarmes | Incendies manqués |
|---|---|---|---|
| référence | 0,971 ± 0,023 | 0,005 ± 0,003 | 0,043 ± 0,045 |
| sans dt | 0,948 ± 0,029 | 0,002 ± 0,005 | 0,094 ± 0,053 |
| autre graine de génération | 0,956 ± 0,005 | 0,007 ± 0,004 | 0,064 ± 0,019 |
| bruit sur t, sigma 0,1 | 0,971 ± 0,023 | 0,005 ± 0,003 | 0,042 ± 0,045 |
| bruit sur t, sigma 0,3 | 0,968 ± 0,023 | 0,006 ± 0,004 | 0,044 ± 0,045 |
| bruit sur t, sigma 0,5 | 0,962 ± 0,021 | 0,010 ± 0,003 | 0,045 ± 0,042 |

Sans `dt`, la F1 baisse de 0,023 et les incendies manqués doublent. Le bruit sur `t` jusqu'à 0,5 °C change peu la F1 mais double les fausses alarmes. Limites : bruit seulement sur `t` (pas sur `h` ni `gaz`), valeurs de sigma choisies par hypothèse (fiche technique du DHT22 non vérifiée), jeu synthétique.

## Contrôle externe (indicatif)

Script : `python -m ia.external_check <fichier.csv>` (écrit `docs/resultats/external_check.csv`).

Source : « Indoor Fire Dataset with Distributed Multi-Sensor Nodes (Industrial Hall) », Mendeley Data, DOI 10.17632/yghykzm4km.1, fichier `test.csv` (305 304 lignes, 9 capteurs, un point toutes les 10 s). Licence : CC BY 4.0 (page Mendeley lue le 18 décembre 2026). Citation : P. V, « Indoor Fire Dataset with Distributed Multi-Sensor Nodes (Industrial Hall) », Mendeley Data, V1, 16 septembre 2024, doi: 10.17632/yghykzm4km.1.

AUC [I] de chaque variable seule, feu contre fond (253 327 lignes) et feu contre nuisance (13 829 lignes) :

| Variable | Feu / Fond | Feu / Nuisance |
|---|---|---|
| Température | 0,668 | 0,698 |
| Humidité | 0,302 | 0,653 |
| Pente de température | 0,496 | 0,500 |

Ce contrôle ne valide pas le modèle. Le jeu n'a ni capteur de gaz équivalent ni flamme, son pas est de 10 s (le modèle est conçu pour 1 Hz) et ses nuisances (éthanol, déodorant, laque) ne sont pas notre cuisson ni notre vapeur. Il montre seulement que la température et l'humidité varient avec le feu sur des mesures réelles. La pente à 10 s ne sépare pas les classes (AUC proche de 0,5) : ce résultat ne soutient pas la variable `dt` sur ce jeu et ne la contredit pas non plus, car le pas diffère. Le jeu synthétique reste notre seule base d'entraînement et de test.
