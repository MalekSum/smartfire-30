# SmartFire-30 : détection d'incendie AIoT (Edge, Fog, Cloud)

Équipe 30, M2 I2A, UMBB, module Systèmes Embarqués et IoT, 2026-2027.

Un ESP32 simulé (Wokwi) mesure température, humidité, gaz et flamme. Le Fog (Docker) infère et affiche un tableau de bord. Le Cloud (FastAPI + SQLite) stocke les mesures et sert les modèles. Scénarios : S1 tout-Cloud, S2 Fog, S3 Edge, S4 hybride (défaut).

## Prérequis
Git, Docker avec Docker Compose, un navigateur. Aucun matériel physique ni Python local. Sous Windows, lancer les commandes dans WSL.

## Lancement avec Wokwi (broker public)
Depuis la racine du dépôt :

    cp .env.wokwi.example .env
    docker compose up -d --build --force-recreate
    for i in $(seq 1 30); do curl -sf http://localhost:8000/api/health >/dev/null && break; sleep 2; done

Le premier build est long (environ 43 min, une seule mesure sur notre PC).

1. Ouvrir https://wokwi.com/projects/482672501293512705 et démarrer la simulation (garder l'onglet visible).
2. Ouvrir le tableau de bord : http://localhost:1880/ui

## Vérifications

    curl http://localhost:8000/api/health
    curl http://localhost:8000/api/modele/version
    curl http://localhost:8000/api/stats

Attendu : {"ok":true}, puis {"edge":1,"fog":2,"cloud":2}. Avec la simulation lancée, "total" augmente.

## Sans Wokwi (broker local et émulateur)

    cp .env.example .env
    docker compose up -d --force-recreate
    for i in $(seq 1 30); do curl -sf http://localhost:8000/api/health >/dev/null && break; sleep 2; done
    docker compose run --rm --no-deps -v "$PWD":/repo -w /repo -e MQTT_HOST=mosquitto fog sh -c "pip install -q pandas==3.0.6 && python -m tools.emulator --kind incendie --n 120"
    curl http://localhost:8000/api/stats

Attendu : "120 mesures publiées", et "total" augmente. Dans ce mode, le tableau de bord (réglé sur le broker public) n'affiche pas ces mesures.

## Dépannage
Erreur 500 sur /api/modele/version après un redémarrage (dossier /models vide) :

    docker compose up -d --force-recreate cloud

Arrêt : docker compose stop. Ne pas utiliser "down -v" (efface la base et le tableau de bord).

## Documentation détaillée
- fog/README.md, cloud/README.md : services et API
- edge/README.md : firmware
- ia/README.md : données, entraînement, évaluation
- tools/README.md : sécurité (comptes, ACL, TLS) et mesures
- docs/resultats/ : résultats

## Limites de la simulation
- **Hypothèses** : capteurs simulés (Wokwi) ou émulés ; données d'entraînement synthétiques ; réseau via le broker public broker.emqx.io ou un Mosquitto local.
- **Étiquettes** : [M] mesuré, [I] indicatif (simulateur), [E] estimé par calcul (énergie, coût).
- **Écarts attendus sur du matériel réel** : temps d'inférence, consommation, bruit et dérive des capteurs, qualité du réseau.
- **Menaces à la validité** : données synthétiques, peu de répétitions, latence réseau mesurée avec l'émulateur, broker public partagé et sans authentification.
- **Passage au réel** : câbler les capteurs sur un ESP32, calibrer le MQ-2, collecter des données réelles, réentraîner, mesurer la latence et la consommation, garder TLS et l'authentification actifs par défaut (mode sécurisé déjà disponible : docker-compose.secure.yml, voir tools/README.md).
