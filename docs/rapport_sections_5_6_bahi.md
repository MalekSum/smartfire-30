# Sections 5 et 6 : volet IA et expérimentations (brouillon Bahi, 20 décembre 2026)

Légende : [M] mesuré sur le jeu simulé, [I] mesure indicative (simulateur, jeu externe), [E] valeur d'une source externe. Sauf mention, les valeurs sont des moyennes sur 5 graines (1 à 5) sur le jeu de test.

## 5. Volet IA

### 5.1 Rôle des trois modèles

Chaque couche exécute un modèle adapté à ses ressources. L'Edge (ESP32) embarque une forêt aléatoire de 8 arbres de profondeur 6, exportée en C avec micromlgen. Le Fog exécute une forêt aléatoire de 100 arbres de profondeur 12. Le Cloud exécute un gradient boosting (HistGradientBoosting). Un détecteur à seuil (gaz ≥ 2000) sert de référence. Les modèles publiés sont décrits dans `models/registry.json` : Edge v1, Fog v2, Cloud v2.

### 5.2 Données et séparation

Le jeu est synthétique et suit les conventions du contrat commun (§4). Il contient 5 variables (t, h, gaz, flame, dt), échantillonnées à 1 Hz, et trois classes : normal, perturbation (cuisson, vapeur) et incendie (y compris le feu couvant). La graine 42 produit 82 829 lignes et 510 épisodes ; `python -m ia.make_dataset` le régénère à l'identique.

La séparation se fait **par épisode** (357 pour l'entraînement, 76 pour la validation, 77 pour le test). Les lignes d'un même épisode sont corrélées : un découpage par ligne ferait fuir l'information et gonflerait les scores.

### 5.3 Résultats [M]

| Modèle | F1 incendie | Fausses alarmes |
|---|---|---|
| Détecteur à seuil (gaz ≥ 2000) | 0,776 | 0,101 |
| Edge (8 arbres, profondeur 6) | 0,971 | 0,005 |
| Fog (100 arbres, profondeur 12) | 0,968 | 0,007 |
| Cloud (gradient boosting) | 0,963 | 0,009 |

Le gaz seul donne une exactitude équilibrée de 0,806, contre 0,970 avec les 5 variables. La compression de la forêt du Fog vers l'Edge coûte −0,003 ± 0,006 de F1. Les scores élevés viennent d'un jeu synthétique facile ; ils ne se transposent pas tels quels à des mesures réelles.

### 5.4 Tailles et exécution sur l'ESP32

- Fichiers du dépôt (`compress=3`, prédictions identiques) : Fog 8 528,8 → 2 389,2 Ko, Cloud 3 175,1 → 1 399,8 Ko [M].
- Edge : environ 51 Ko pour le modèle déployé (graine 42, 50,8 Ko) et environ 56 Ko en moyenne sur 5 graines [M]. Ce sont deux mesures de la même grandeur sur des échantillons différents.
- Firmware complet (Arduino IDE 2.3.10, ESP32 Dev Module, core ESP32 3.3.12), mesure unique faite après l'étalonnage du gaz : Flash 1 066 877 o (81 %), RAM globale 52 044 o (15 %) [M]. Surcoût du chemin d'inférence, par différence de deux compilations (avec et sans) : 6 924 o de Flash et aucune variation de la RAM globale (pile non mesurée).
- Simulation ESP32 (Rabah) : rejeu des 500 vecteurs de test (sans étalonnage, car déjà à l'échelle du modèle) : 494 prédictions justes sur 500 (98,80 %), identique à Python ; inférence moyenne 51,12 µs [I]. Le simulateur ne remplace pas une carte réelle.

### 5.5 Analyses complémentaires (remarques du Dr Djerbi)

Script : `python -m ia.analyse_djerbi`, résultats dans `docs/resultats/confusion_par_type.csv` et `sensibilite.csv` (graine 42 pour la confusion, 5 graines pour la sensibilité) [M].

**Taux de flamme.** Le contrat annonce « environ 85 % ». Mesuré sur les épisodes d'incendie : 84,2 % sur les 10 dernières secondes, 81,3 % sur l'ensemble des lignes étiquetées incendie, 64,4 % sur toutes les lignes. Le générateur met `flame = 1` avec une probabilité de 0,85 à chaque seconde une fois la rampe au-dessus de 0,3 ; le chiffre du contrat vaut donc pour le plateau seulement.

**Confusion par type d'épisode.** Sur la cuisson (1 336 lignes), le seuil déclenche l'alarme sur 485 lignes (36,3 %) et l'Edge sur 54 (4,0 %). Le seuil manque 14,6 % des lignes d'incendie et 18,6 % du feu couvant ; l'Edge en manque 1,0 % et 4,8 %, qu'il classe en perturbation. Le seuil ne se déclenche jamais sur la vapeur, dont le gaz reste sous 2000 par construction.

**Sensibilité** (entraînement sur données propres, test sur données dégradées) :

| Variante | F1 incendie | Fausses alarmes | Incendies manqués |
|---|---|---|---|
| référence | 0,971 | 0,005 | 0,043 |
| sans dt | 0,948 | 0,002 | 0,094 |
| autre graine de génération | 0,956 | 0,007 | 0,064 |
| bruit sur t, sigma 0,3 | 0,968 | 0,006 | 0,044 |
| bruit sur t, sigma 0,5 | 0,962 | 0,010 | 0,045 |

Sans `dt`, les incendies manqués doublent. Un bruit de 0,5 °C sur `t` change peu la F1 mais double les fausses alarmes. Limites : le bruit n'est ajouté que sur `t`, et les valeurs de sigma sont des hypothèses.

### 5.6 Dérive, ré-entraînement et démonstration en ligne

**Hors ligne.** Une dérive de +400 sur le gaz donne une statistique de Kolmogorov-Smirnov (KS) de 0,744, au-dessus du seuil de 0,2 [M]. Le ré-entraînement (version 2) gagne sur les données dérivées et perd environ 0,025 de F1 sur l'ancien jeu de test (une graine) [M].

**En ligne** (20 décembre 2026, pile Docker locale : Mosquitto, Fog, Cloud, Node-RED ; scénario S2 ; émulateur de Khelfa) [M]. Deux séries de 300 mesures normales à 1 Hz, la seconde avec `--derive gaz:400`. Comparaison des deux séries d'après l'export du Cloud : gaz moyen de 227,24 à 627,24, KS = 1,000 ; pour t, h, flame et dt, KS entre 0,000 et 0,014. La dérive est détectée sur le gaz et sur lui seul. Limite : les deux séries viennent du même émulateur, la comparaison est donc contrôlée.

Le script `ia.drift --url`, qui compare aux données d'entraînement, signale aussi t et h en dérive (KS de 0,512 et 0,929 à 0,938) **sans dérive injectée** : un épisode unique de 5 minutes ne représente pas la population d'entraînement (gaz normal du jeu : médiane 383, de 58 à 800 [M]). Un détecteur en ligne doit donc prendre sa référence sur le déploiement lui-même et non sur la population d'entraînement.

**Rechargement du Fog.** Le Fog interroge `/api/modele/version` toutes les 30 s (valeur écrite en dur dans `service.py`) et recharge à chaud quand la version du Fog change. Six essais (même modèle republié sous la version 3, puis 2, en alternance) : 21,6 ; 29,6 ; 30,2 ; 30,1 ; 29,5 ; 30,1 s, soit une moyenne de 28,5 s et un maximum de 30,2 s [M]. La mesure est faite sur le poste et inclut l'interrogation des journaux (environ 1 s). L'objectif « moins de 30 s » n'est donc **pas garanti** : trois essais sur six le dépassent de peu. Un intervalle réglable (par exemple 10 s) le garantirait ; la modification n'est pas faite à la date de ce document.

**Versions en service.** `/api/modele/version` renvoie `{"edge":1,"fog":2,"cloud":2}` ; le Fog journalise « Modèle Fog chargé, version 2 » ; l'export du Cloud porte `mv_fog = 2` [M]. Preuves : `docs/resultats/jalon3_preuves_ia.md`.

### 5.7 Contrôle externe sur des mesures réelles [I]

Jeu : « Indoor Fire Dataset with Distributed Multi-Sensor Nodes (Industrial Hall) », P. V, Mendeley Data, V1, 16 septembre 2024, doi: 10.17632/yghykzm4km.1, licence CC BY 4.0 (page consultée le 18 décembre 2026). 305 304 lignes, 9 capteurs, un point toutes les 10 s.

AUC de chaque variable seule, feu contre fond puis feu contre nuisance : température 0,668 et 0,698 ; humidité 0,302 et 0,653 ; pente de température 0,496 et 0,500. Ce contrôle **ne valide pas le modèle** : le jeu n'a ni capteur de gaz équivalent ni flamme, son pas est de 10 s (le modèle est conçu pour 1 Hz) et ses nuisances ne sont pas notre cuisson ni notre vapeur. La pente à 10 s ne sépare pas les classes, ce qui ne soutient ni ne contredit `dt` sur ce jeu.

### Limites de la simulation

- Jeu synthétique fondé sur le contrat ; bruit simplifié (sensibilité testée sur `t` seulement).
- `y_true` n'existe qu'en simulation ; il n'y a pas de vérité terrain sur le terrain.
- 6 épisodes de feu couvant seulement dans le test ; la vapeur reste toujours sous un gaz de 2000.
- Préchauffage et dérive thermique du MQ-2 non simulés.
- Le capteur de gaz de Wokwi lit au minimum 843 [I], au-dessus du maximum du gaz normal du contrat (800 [M]) : la classe « normal » est inatteignable sans étalonnage. Le firmware applique donc un étalonnage à deux points, **hors ligne et avec des constantes** (BRUT_PROPRE = 843 et BRUT_MAX = 4041, moyennes de 20 lectures Wokwi ; REF_CLEAN = 383 et REF_MAX = 4095, valeurs du jeu v1, graine 42 [M]), sans modifier `model.h` ni ré-entraîner ; ce n'est pas une mesure faite au démarrage. Vérification à trois niveaux : 843 donne 383 (classe 0), 2420 donne 2213 (classe 1), 4041 donne 4095 (classe 2). C'est un changement de contrat (v1.1, étalonnage de la ligne de base du capteur), une limite de la simulation (le capteur simulé ne couvre pas l'échelle du contrat) et un point de passage au réel (ligne de base propre à chaque MQ-2, préchauffage, dérive).
- Le contrat simule `t` jusqu'à environ 117 °C ; la plage du DHT22 est plus faible d'après sa fiche technique (à vérifier avant de conclure).
- Une seule graine pour le modèle déployé ; le tableau est sur 5 graines.
- Le modèle Edge compilé impose un nouveau firmware pour changer de version.
- Performance simulée n'est pas validation terrain : le passage au réel exige des mesures sur capteurs physiques.

## 6. Expérimentations (brouillon, à compléter)

### 6.1 Protocole

Quatre scénarios : S1 (décision au Cloud, `cloud_hgb`), S2 (décision au Fog, `fog_rf`), S3 (décision à l'Edge, `edge_rf`, avec confirmation sur plusieurs mesures) et S4 (alarme locale de l'Edge, puis décision finale du Fog). En S4, le Fog confirme si sa classe est 2 ; une fausse alarme évitée est une alarme du seuil que la décision finale n'a pas retenue. Chaque scénario est évalué sur la qualité (F1 incendie, fausses alarmes, incendies manqués), la latence, la robustesse, l'énergie et le coût.

### 6.2 Résultats

Les preuves de simulation (captures et journaux des scénarios S1 à S4, coupures du Cloud et du Fog) sont dans `simulation/`. Les mesures de latence, réseau, robustesse, énergie et coût ne sont pas encore dans le dépôt à la date de ce brouillon : cette section sera complétée avec `latence.csv`, `reseau.csv`, `robustesse.csv`, `energie.csv` et `cout.csv`, puis avec le `qualite.csv` final. Aucune recommandation n'est écrite avant ces chiffres.
