# Justification des topics et des QoS (rapport, section 4.3)

Texte de départ à relire et à reformuler avec tes mots : tu dois pouvoir le défendre à l'oral.
Les topics, charges utiles et QoS sont fixés par le contrat v1.0 (section 5) ; ce document les justifie.

## Hiérarchie des topics
`m2i2a/equipe30/<couche>/<objet>`
- Le préfixe d'équipe évite les collisions sur un broker public partagé (phase Wokwi, option A).
- La couche en deuxième niveau (`edge/`, `fog/`) permet des ACL par couche (`edge/#`, `fog/#`).
- Le caractère générique `#` permet d'écouter un sous-arbre (ex. `edge/#` pour le Fog, `#` pour l'admin).

## Qualité de service
- **QoS 0 pour `edge/capteurs`** : une mesure perdue est remplacée une seconde plus tard ; le QoS 1
  doublerait l'échange de paquets (énergie et bande passante de l'ESP32). Mesuré par le test T5.
- **QoS 1 pour alertes, décisions, commandes et statuts** : livraison au moins une fois ; un doublon est
  sans conséquence car le traitement est idempotent grâce à `seq`.
- **Pas de QoS 2** : le surcoût de la double confirmation n'est pas justifié ici.

## Retained et Last Will
- **Retained** sur `edge/statut`, `fog/statut`, `edge/commande/mode`, `edge/commande/modele` : un nœud qui
  démarre ou se reconnecte connaît immédiatement le scénario actif et la version courante du modèle (test T6).
- **Last Will** sur les statuts : si le nœud ou le Fog tombe sans prévenir, le broker publie `offline` (tests T2, T4).
  Une déconnexion propre ne déclenche pas le Last Will : l'émulateur publie lui-même `offline` avant de partir.

## Point à remonter à Hammache / Rabah (note du brief)
La bibliothèque PubSubClient de l'ESP32 ne publie qu'en QoS 0. Rabah doit choisir entre le client `esp-mqtt`
(QoS 1 natif) et un QoS 1 applicatif (répétition de l'alerte jusqu'à la réponse du Fog). Khelfa documente
le choix retenu et teste que les alertes ne se perdent pas. **Choix retenu : à compléter.**

## Limites à citer (encadré « Limites de la simulation »)
- Broker public partagé en phase Wokwi : trafic visible de tous, aucun mot de passe, donc aucune donnée personnelle.
- Certificat TLS auto-signé : il chiffre le trafic mais n'authentifie pas le broker face à un tiers qui n'a pas notre CA ;
  pas de rotation des certificats.
- Mots de passe et ACL protègent l'accès au broker de l'équipe, pas le broker public.
- Les latences de l'émulateur sont [M] (mesurées sur PC) ; celles du Wokwi sont [I] (temps du simulateur).
