# 6. Expérimentations : latence, réseau et robustesse (brouillon, Khelfa, mis à jour le 20 décembre 2026)
 
Partie réseau de la section 6, à intégrer par Bahi avec la qualité des modèles, l'énergie (Rabah) et le coût (Sid Ahmed).
Étiquettes : [M] mesuré, [I] indicatif (temps du simulateur Wokwi), [E] estimé par calcul.
 
## 6.x.1 Protocole
 
**Banc de mesure.** Mosquitto 2.1.4 local en mode sécurisé (Docker Desktop sous Windows), Fog et Cloud dans Docker,
tout sur le même PC. Le nœud Edge est l'émulateur Python (`tools/emulator.py`), qui publie des messages conformes au
contrat. Les outils de mesure se connectent en TLS sur le port 8883 (comptes `admin30` et `edge30`) ; le Fog se connecte
en interne sur le port 1883 (compte `fog30`). Le service Mosquitto de Windows est arrêté pendant les mesures. La même
configuration est gardée pour les quatre scénarios afin que les résultats soient comparables. Mesures du 20 décembre 2026.
 
**Latence aller-retour** (`tools/rtt_test.py`) : un seul processus publie une mesure sur `edge/capteurs` et attend la
réponse portant le même `seq` sur `fog/resultats` ; il n'y a donc pas de décalage entre deux horloges. 100 répétitions par
scénario, une mesure toutes les 0,5 s ; moyenne, écart-type, médiane et 95e centile par `tools/analyse_latence.py`.
Ce que mesure chaque scénario :
- S1 : Edge → broker → Fog → Cloud (REST) → Fog → broker → retour ;
- S2 et S4 : Edge → broker → Fog (décision ou confirmation par le modèle du Fog) → broker → retour ;
- S3 : le Fog ne fait que relayer la décision de l'Edge ; la valeur mesurée est donc l'aller-retour MQTT seul.
  La latence de décision locale de l'Edge est donnée par le firmware (`lat_ms`, `inf_us`, [I]).
 
**Volume de données** (`tools/net_volume.py`) : on compte ce que l'Edge envoie (`edge/capteurs`, `edge/alerte`,
`edge/statut`), sans l'instrumentation (`edge/metriques`) ni les commandes ; taille comptée = charge utile + topic +
4 octets d'en-tête MQTT (approximation). Profil standard : 300 s de situation normale puis 60 s d'incendie
(`--plan normal:300,incendie:60`, modèle Edge v1 chargé), fenêtre de comptage de 380 s pour inclure tout l'épisode.
Règle d'émission du contrat : en S1 et S2, chaque mesure ; en S3, un battement toutes les 10 s ; en S4, chaque seconde
sauf quand tout va bien (alors toutes les 10 s) ; les alertes partent en QoS 1 dès que l'Edge détecte un incendie (S3, S4).
 
**Robustesse** : on provoque une panne et on compte les messages perdus par les trous dans la suite `seq`
(`tools/seq_gaps.py`) ou on observe les statuts et messages retained.
 
## 6.x.2 Résultats
 
### Latence aller-retour [M] (`docs/resultats/latence.csv`, `latence_stats.csv`, figure `latence.png`)
 
| Scénario | n | Réponses | Moyenne (ms) | Écart-type (ms) | Médiane (ms) | p95 (ms) |
|---|---|---|---|---|---|---|
| S1 tout-Cloud | 100 | 100 | 72,01 | 265,81 | 23,38 | 48,85 |
| S2 Fog | 100 | 100 | 37,16 | 28,78 | 34,84 | 38,30 |
| S3 Edge (relais MQTT seul) | 100 | 100 | 3,28 | 4,81 | 2,46 | 4,41 |
| S4 hybride | 100 | 100 | 33,37 | 4,53 | 32,64 | 37,28 |
| S3 décision Edge (Wokwi) | [À COMPLÉTER, Rabah, [I]] | | | | | |
 
Figure `latence.png` : boîtes à moustaches (médiane, quartiles, valeurs isolées), échelle logarithmique. La moyenne et
l'écart-type sont gonflés par quelques valeurs isolées, gardées dans les données :
- S1 : les 4 premières mesures (1986, 1479, 1025 et 524 ms) diminuent d'environ 500 ms, l'intervalle entre deux envois :
  les 4 réponses sont arrivées presque ensemble, environ 2 s après le premier envoi. Effet de démarrage probable (première
  requête REST du Fog vers le Cloud) ; cause non établie. Sans ces 4 valeurs : moyenne 22,77 ms, écart-type 6,75 ms
  (calcul sur `latence.csv`, donné pour information).
- S2 : 101,29 ms (première mesure) et 311,58 ms (seq 1012) ; sans elles : moyenne 33,70 ms, écart-type 3,81 ms.
 
La médiane et le p95 sont donc les valeurs à retenir pour comparer les scénarios.
 
### Volume de données [M] (`docs/resultats/reseau.csv`)
 
| Scénario | Durée (s) | Messages reçus | dont mesures + alertes | Octets | Octets/min | Par rapport à S1 [E] |
|---|---|---|---|---|---|---|
| S1 | 380 | 360 | 360 + 0 | 79 158 | 12 499 | référence |
| S2 | 380 | 360 | 360 + 0 | 79 158 | 12 499 | identique |
| S3 | 380 | 70 | 36 + 34 | 11 683 | 1 845 | −85 % |
| S4 | 380 | 107 | 73 + 34 | 19 806 | 3 127 | −75 % |
 
- S1 et S2 donnent le même volume : dans les deux cas l'Edge envoie toutes ses mesures (seule la couche qui décide change).
- S3 et S4 réduisent fortement le volume, car l'Edge ne publie qu'une mesure toutes les 10 s en situation normale.
  S4 envoie plus que S3, car il publie chaque seconde dès que l'Edge voit autre chose que « normal ».
- Pour chaque scénario, le nombre de messages reçus est égal au nombre publié par l'émulateur : aucune perte.
  En particulier, les 34 alertes QoS 1 de S3 et les 34 de S4 sont toutes arrivées.
- Les octets par minute sont calculés sur la fenêtre de 380 s, qui contient environ 20 s sans émission ; pendant l'émission
  en S1 et S2 (une mesure par seconde), cela correspond à environ 13 200 octets par minute [E].
- Un premier essai en S2 avec une fenêtre de 360 s n'avait compté que 344 messages : l'émulateur avait démarré après le
  début du comptage. La fenêtre de 380 s a été retenue pour tous les scénarios.
 
### Robustesse [M] (`docs/resultats/robustesse.csv`)
 
| Test | Action | Résultat | Messages perdus | Reprise |
|---|---|---|---|---|
| T1 | arrêt du broker 30 s en incendie (S4 puis S1) | [À COMPLÉTER] | | |
| T2 | arrêt du Fog 20 s | `fog/statut` passe à `offline` (Last Will), puis `online` | 0 (pas de flux de mesures) | 1 s après le redémarrage |
| T3 | arrêt du Cloud | [À COMPLÉTER] | | |
| T4 | coupure de l'Edge | [À COMPLÉTER] | | |
| T5 | charge à 20 messages/s pendant 60 s (S2, QoS 0) | 1200 reçus sur 1200 | 0 | plus longue interruption 1 s |
| T6 | redémarrage de Mosquitto | mode S2 et version du modèle (retained) reçus immédiatement | 0 (pas de flux de mesures) | immédiate (relevé manuel) |
 
Pour T2, un premier essai avait noté 96 s : c'était la durée de toute la séquence (arrêt, attente, redémarrage) et non
le temps de reprise ; le test a été refait en notant l'heure du redémarrage.
 
## 6.x.3 Discussion (provisoire)
 
- **Latence.** Sur ce banc, tout tourne sur le même PC : il n'y a pas de temps de transmission réseau entre Edge, Fog et
  Cloud. Les écarts entre scénarios viennent surtout du temps de traitement de chaque couche. S1 (médiane 23,38 ms)
  paraît plus rapide que S2 (34,84 ms) ; une hypothèse est un temps de calcul plus long pour le modèle du Fog que pour celui
  du Cloud, mais la cause n'est pas mesurée séparément. Ce résultat ne doit pas être généralisé : dans un vrai déploiement,
  S1 ajouterait le trajet Internet vers le Cloud. S4 est proche de S2, car le Fog confirme avec le même modèle.
  S3 est le plus rapide (2,46 ms) parce que la décision ne demande pas de modèle au Fog ; la décision elle-même est prise
  sur l'Edge.
- **Bande passante.** S3 et S4 divisent le volume par environ 7 et 4 par rapport à S1, en gardant toutes les alertes :
  c'est l'argument principal en faveur du traitement à l'Edge.
- **Robustesse.** Aucun message perdu à 20 messages par seconde en local ; le Last Will et les messages retained jouent
  leur rôle lors d'un arrêt du Fog ou d'un redémarrage du broker. Les tests de coupure plus longs (T1, T3, T4) restent à faire.
- [À COMPLÉTER : lien avec la recommandation de placement (S4) après T1, T3, T4 et les mesures Wokwi.]
 
## Limites de la simulation (partie réseau)
 
- Toutes les mesures de l'émulateur sont faites sur un seul PC (broker, Fog, Cloud et outils sur la même machine) :
  elles ne comprennent pas le temps de transmission d'un vrai réseau Wi-Fi ou Internet.
- Les latences du Wokwi passent par le broker public, donc par Internet : elles ne sont pas comparables directement
  avec celles de l'émulateur et seront présentées séparément [I].
- `edge/metriques` est publié par le firmware depuis le 20 décembre (vérifié par Rabah) ; les valeurs [I] restent à capturer.
- La taille des messages ajoute une estimation de 4 octets d'en-tête MQTT, sans les en-têtes TCP et TLS ; une mesure au
  niveau TCP peut être faite avec Wireshark.
- Les horloges de Docker (WSL) et de Windows peuvent être décalées d'environ une minute, ce qui gêne la comparaison des
  horodatages entre journaux (sans effet sur la latence, mesurée par une seule horloge).
- Une seule série de 100 mesures par scénario ; les essais n'ont pas été répétés à d'autres moments.
 