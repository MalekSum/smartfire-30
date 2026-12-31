# Déclaration d'usage de l'IA : Bensoula Abdelbahi

Document exigé par le contrat §11. Mis à jour le 06/12/2026.

## Outil
Claude (Anthropic), assistant conversationnel utilisé via l'interface web, en plusieurs conversations successives reliées par un document de passation. Aucun autre outil d'IA générative.

## Usage
- Explication des concepts (split par épisode, forêts aléatoires, métriques, compression, dérive, export C).
- Code et commandes proposés par Claude à partir du contrat v1.0 et du brief 05. Je n'ai pas écrit ce code moi-même : je l'ai enregistré, exécuté, puis envoyé les sorties à Claude pour vérification.
- Analyse des sorties de commandes et propositions de corrections.
- Aide à la rédaction (README, messages aux membres de l'équipe, cette déclaration).

## Fichiers concernés

| Fichier | Rôle | Part de l'IA |
|---|---|---|
| `ia/generator.py`, `ia/check_contract.py` | générateur d'épisodes et contrôle des plages du contrat §4 | code proposé, corrigé sur proposition de Claude après le contrôle des plages |
| `ia/make_stubs.py`, `ia/check_stubs.py` | modèles provisoires v0 et leur contrôle | code proposé |
| `ia/requirements-runtime.txt`, `ia/requirements.txt` | versions figées | versions du contrat §8, relevées par `pip freeze` |
| `ia/split.py`, `ia/check_split.py` | split par épisode et contrôles anti-fuite | code proposé |
| `ia/make_dataset.py`, `data/dataset_v1_sample.csv`, `data/README.md` | jeu de données v1 et sa documentation | code et rédaction proposés |
| `ia/notebooks/build_01_exploration.py`, `01_exploration.ipynb` | exploration des données | code proposé |
| `ia/metrics.py`, `ia/train.py`, `docs/resultats/qualite.csv` | métriques et comparaison des modèles sur 5 graines | code proposé, résultats produits par mon exécution [M] |
| `ia/compress.py`, `docs/resultats/compression_balayage.csv`, `taille_vs_f1.png` | compression du modèle Edge | code proposé, résultats produits par mon exécution [M] |
| `ia/export_edge.py`, `edge/model.h`, `edge/test_data.h`, `models/edge/model_edge_v1.joblib` | export C et contrôle C/Python | code proposé, résultats produits par mon exécution [M] |
| `ia/publish_model.py`, `ia/build_v1.py`, `models/registry.json`, modèles v1 et v2 | publication des modèles | code proposé |
| `ia/drift.py`, `ia/retrain.py` | dérive et ré-entraînement | code proposé |
| `ia/analyse_djerbi.py`, `docs/resultats/confusion_par_type.csv`, `docs/resultats/sensibilite.csv` | taux de flamme, confusion par type d'épisode, sensibilité | code proposé, résultats produits par mon exécution [M] |
| `ia/external_check.py`, `docs/resultats/external_check.csv` | contrôle indicatif sur le jeu Mendeley Industrial Hall (AUC de t, h, pente) | code proposé, résultats produits par mon exécution [I] ; licence CC BY 4.0 |
| `ia/derive_compare_runs.py`, `ia/mesure_rechargement_fog.py`, `docs/resultats/jalon3_preuves_ia.md` | démo de dérive en ligne et mesure du rechargement du Fog | code proposé, résultats produits par mon exécution [M] |
| `ia/scenarios_qualite.py`, `docs/resultats/scenarios_qualite.csv` | qualité par scénario S1 à S4 (5 graines, jeu de test) ; S4 est donne en alarme locale, en decision finale Edge ET Fog (contrat v1.1) et en variante Fog seul | code proposé, résultats produits par mon exécution [M] |
| `ia/scenarios_agregation.py` | Fusionne qualite, latence, reseau et energie de S1 a S4 | `python -m ia.scenarios_agregation` | `docs/resultats/scenarios_synthese.csv` et `.png` |
| `ia/nettoyage.py`, `ia/README.md` | nettoyage du Jalon 2 et description du volet IA | code et rédaction proposés |
| `docs/usage_ia_bahi.md` | cette déclaration | rédaction proposée |

## Ce que j'ai fait moi-même
- Créer les fichiers, exécuter chaque commande et chaque script, et envoyer les sorties à Claude pour vérification.
- Lire les sorties et décider de la suite, par exemple garder le modèle strictement dans le périmètre du contrat v1.0 (sans l'élargir à d'autres lieux) et avancer étape par étape.
- Toutes les opérations Git : branches, commits, pushs, pull requests, résolution du conflit de rebase sur `.gitignore`.
- Demander à Rabah les mesures de l'ESP32 simulé (précision, Flash, RAM) et les consigner.

## Ce que je n'ai pas fait
Je n'ai pas modifié le code à la main : tout changement de code a été proposé par Claude puis exécuté par moi.

## Vérifications exécutées [M]
- Versions numpy 1.26.4, scikit-learn 1.5.2, joblib 1.4.2 (contrat §8).
- Contrôle des plages, `check_split` (aucun épisode partagé entre train, val et test), aller-retour du CSV.
- Code C exporté : interface `Eloquent::ML::Port::RandomForest`, 0 écart avec Python sur les 500 lignes de `test_data.h`.
- ESP32 simulé (mesure de Rabah) : 494 bonnes réponses sur 500, soit 98,80 %, égal à la valeur Python.
- Modèles du registre rechargés après compression, prédictions identiques ; dépôt hors `.git` de 11,4 Mo.

## Limites connues
- Le jeu de données est synthétique : les scores élevés ne prouvent rien sur de vrais capteurs.
- Flash et RAM mesurées pour le firmware complet (1 042,3 Kio et 47,8 Kio, Arduino IDE) ; la part du modèle seul reste à isoler.
- Je dois pouvoir expliquer chaque ligne de `generator.py`, `train.py` et `metrics.py` à l'oral.
