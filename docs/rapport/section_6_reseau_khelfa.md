# 6. Expérimentations : latence, réseau et robustesse (brouillon, Khelfa, mis à jour le 27 décembre 2026)
 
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
(`tools/seq_gaps.py`) ou on observe les statuts et messages retained. En S3 et S4, les trous de `seq` voulus par la
règle d'émission (une mesure toutes les 10 s quand `y_edge = 0`) ne sont pas des pertes : seuls comptent les numéros
manquants pendant l'émission continue. Pour T1, l'abonné de journalisation se reconnecte en boucle avec une session
persistante (QoS 1), afin d'enregistrer aussi ce qui arrive après le redémarrage du broker. T3 et T4 reprennent les
essais faits par Rabah avec le firmware sous Wokwi (fichiers de `simulation/`).
 
## 6.x.2 Résultats
 
### Latence aller-retour [M] (`docs/resultats/latence.csv`, `latence_stats.csv`, figure `latence.png`)
 
| Scénario | n | Réponses | Moyenne (ms) | Écart-type (ms) | Médiane (ms) | p95 (ms) |
|---|---|---|---|---|---|---|
| S1 tout-Cloud | 100 | 100 | 72,01 | 265,81 | 23,38 | 48,85 |
| S2 Fog | 100 | 100 | 37,16 | 28,78 | 34,84 | 38,30 |
| S3 Edge (relais MQTT seul) | 100 | 100 | 3,28 | 4,81 | 2,46 | 4,41 |
| S4 hybride | 100 | 100 | 33,37 | 4,53 | 32,64 | 37,28 |
| S3 décision Edge (Wokwi) [I] | 99 | 99 | 95,93 | 3,06 | 98,92 | 98,93 |
 
Figure `latence.png` : boîtes à moustaches (médiane, quartiles, valeurs isolées), échelle logarithmique. La moyenne et
l'écart-type sont gonflés par quelques valeurs isolées, gardées dans les données :
- S1 : les 4 premières mesures (1986, 1479, 1025 et 524 ms) diminuent d'environ 500 ms, l'intervalle entre deux envois :
  les 4 réponses sont arrivées presque ensemble, environ 2 s après le premier envoi. Effet de démarrage probable (première
  requête REST du Fog vers le Cloud) ; cause non établie. Sans ces 4 valeurs : moyenne 22,77 ms, écart-type 6,75 ms
  (calcul sur `latence.csv`, donné pour information).
- S2 : 101,29 ms (première mesure) et 311,58 ms (seq 1012) ; sans elles : moyenne 33,70 ms, écart-type 3,81 ms.
 
La médiane et le p95 sont donc les valeurs à retenir pour comparer les scénarios.
 
**Latence de décision de l'Edge [I]** (`edge/metriques`, firmware de Rabah sous Wokwi, broker public, capture du
22 décembre 2026 avec `METRICS_EVERY = 1`, remis à 10 ensuite). Définitions convenues avec Rabah : `lat_ms` = temps
entre la fin de l'acquisition et du prétraitement et la fin de la décision de l'Edge ; `inf_us` = durée de l'appel
`clf.predict()` seul (`esp_timer_get_time()`). Sur 99 messages en S3 : `lat_ms` entre 90,97 et 99,37 ms (médiane
98,92 ms) ; `inf_us` = 61 µs pour tous les messages. La capture comptait 100 messages, dont un premier en S4 (seq 6),
écarté ; la série S3 a donc 99 valeurs au lieu des 100 demandées par le contrat.
 
Composition de `lat_ms` (expliquée par Rabah à partir du firmware) : la mesure va de la fin du prétraitement, juste avant
le dépôt de l'échantillon dans la file `qSample`, à la fin de `applyDecision()` dans `taskInfer`. Cette tâche lit la file
sans attendre puis se met en veille avec une période de 100 ms (`vTaskDelayUntil`) : `lat_ms` contient donc surtout
l'attente de l'échantillon jusqu'au prochain réveil de `taskInfer` (jusqu'à 100 ms), plus l'ordonnancement FreeRTOS,
l'inférence (61 µs) et `applyDecision()`. Il ne contient ni aller-retour MQTT ni attente du Fog. L'alternance entre environ
92,95 et 98,93 ms (49 et 50 valeurs) viendrait du décalage de phase entre `taskAcq` (période 1000 ms) et `taskInfer`
(100 ms), qui ne sont pas synchronisées ; une trace temporelle plus fine serait nécessaire pour le confirmer. Ces valeurs
sont des temps du simulateur [I] : elles ne se comparent pas directement aux allers-retours [M] mesurés sur le PC.
 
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
| T1 | arrêt du broker 31 s pendant un incendie (S4), émulateur [M] | mesures QoS 0 envoyées pendant la coupure perdues ; alertes QoS 1 gardées par le client puis livrées en bloc | 43 mesures (seq 39 à 81) ; 0 alerte (88 sur 88) | 13 s après le redémarrage du broker |
| T2 | arrêt du Fog 20 s [M] | `fog/statut` passe à `offline` (Last Will), puis `online` | 0 (pas de flux de mesures) | 1 s après le redémarrage |
| T3 | arrêt du Cloud 31 s (S4), Wokwi et broker public [M] | le Fog garde les mesures en tampon et les renvoie au retour du Cloud | 0 : 21 seq vus sur le broker, 21 en base (essai v2 : 25 sur 25) | toutes arrivées dans la même seconde après le retour |
| T3 | arrêt du Cloud (S1), Wokwi | le Fog publie `y_fog = -1` au lieu de se taire, puis reprend avec `src: cloud` | non compté | non mesuré |
| T4 | coupure Wi-Fi de 15 s de l'Edge, sans redémarrage, Wokwi [I] | alarme locale activée hors ligne ; alerte gardée dans `qAlert` puis acquittée (PUBACK, QoS 1) après la synchro NTP | 0 alerte ; 33 mesures non publiées (19 en file pendant la coupure, 14 avant la synchro NTP) | alerte acquittée environ 18 s après le retour du Wi-Fi [I] |
| T5 | charge à 20 messages/s pendant 60 s (S2, QoS 0) [M] | 1200 reçus sur 1200 | 0 | plus longue interruption 1 s |
| T6 | redémarrage de Mosquitto [M] | mode S2 et version du modèle (retained) reçus immédiatement | 0 (pas de flux de mesures) | immédiate (relevé manuel) |
 
Sources : `docs/resultats/robustesse.csv` ; T1 : journal `logs/test_t1.log` (non versionné) ; T3 :
`simulation/test_buffer_cloud_s4_r1.txt`, `test_buffer_cloud_s4_v2.txt`, `scenarios_S1_cloud_coupe.txt`,
`scenarios_S1_cloud_retour.txt` ; T4 : `simulation/recovery-test.txt`, `mode-degrade-offline.txt` (essais de Rabah).
 
T1 en détail : broker arrêté de 07:50:56 à 07:51:27 le 22 décembre 2026. L'émulateur a tenté 95 publications de mesures
(son compteur inclut celles faites pendant la coupure) ; 52 ont été reçues, les 43 manquantes sont exactement celles de
la coupure. Les 44 alertes de la coupure (seq 38 à 81) sont arrivées toutes à 07:51:40, avec jusqu'à 43 s de retard.
T4 en détail (vérifié par Rabah dans `edge/smartfire_edge.ino`) : une mesure sans horodatage valide (`ts = 0`, NTP pas
encore synchronisé) est retirée de la file sans être publiée, car le contrat exige un `ts` epoch ; les 19 mesures en file
pendant la coupure (seq 0 à 18) et les 14 produites avant la synchro NTP (seq 19 à 32) sont donc perdues. L'alerte, elle,
est remise en tête de file tant que NTP n'est pas prêt, puis publiée et acquittée à seq 33.
 
Un premier essai avait été mal interprété (trous de `seq` voulus par S4 comptés comme pertes, et abonné arrêté avec le
broker) : il a été refait.
 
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
- **Robustesse.** La différence entre QoS 0 et QoS 1 se voit nettement en T1 : pendant une coupure du broker, toutes
  les mesures périodiques (QoS 0) sont perdues, alors que toutes les alertes (QoS 1) arrivent, avec un retard égal à la
  durée de la coupure plus la reconnexion (13 s ici). C'est le comportement voulu par le contrat : la mesure perdue est
  remplacée une seconde plus tard, l'alerte ne doit pas se perdre. Le tampon du Fog (T3) évite les pertes entre Fog et
  Cloud ; l'Edge garde son alarme locale et son alerte hors ligne (T4) ; le Last Will et les messages retained jouent
  leur rôle lors d'un arrêt du Fog ou d'un redémarrage du broker (T2, T6). Aucun message perdu à 20 messages par seconde
  en local (T5), alors que sur le broker public, la base Wokwi du 19 décembre montre 29 mesures manquantes sur 429 en
  QoS 0 (observation de Rabah, cause non établie) : la perte en QoS 0 dépend du réseau.
- **Placement.** Règle finale de S4 retenue par Malek (contrat v1.1) : l'alarme locale (buzzer, LED) vient de l'Edge
  seul ; `y_final` = 2 seulement si `y_edge` = 2 et `y_fog` = 2, sinon la décision du Fog plafonnée à 1 ; sans résultat
  du Fog dans le délai, `y_final` = `y_edge` (mode dégradé). Dans le firmware actuel, le résultat du Fog est seulement
  journalisé : il n'annule pas une alarme déjà active (confirmé par Rabah). Depuis la PR #63, le Fog
  enregistre `y_final` selon cette règle (`service.py`) ; les chiffres de qualité restent ceux de l'évaluation hors ligne
  (Bahi).
  Les mesures réseau restent valables avec cette règle : la latence S4 mesurée est celle de la confirmation par le Fog,
  et le volume ne dépend que de la règle d'émission de l'Edge. Côté réseau, S3 et S4 sont les meilleurs choix : ils
  gardent l'autonomie de l'Edge (alarme hors ligne, T4) et réduisent le volume de 85 % et 75 % par rapport à S1 ; S4
  coûte 1,7 fois le volume de S3 pour ajouter la confirmation du Fog. Partout, la même règle se vérifie : les alertes ne
  se perdent pas (QoS 1 et file prioritaire), les mesures périodiques peuvent se perdre (T1 : 43, T4 : 33), ce qui est
  accepté par le contrat. La recommandation finale est dans la section 6 finale (Bahi) : S3 suffit si l'objectif est la
  sobriété ; S4 apporte une confirmation par un second modèle et une supervision centralisée (apport qualitatif, non
  démontré par la qualité mesurée).
 
## Limites de la simulation (partie réseau)
 
- Toutes les mesures de l'émulateur sont faites sur un seul PC (broker, Fog, Cloud et outils sur la même machine) :
  elles ne comprennent pas le temps de transmission d'un vrai réseau Wi-Fi ou Internet.
- Les latences du Wokwi [I] sont des temps du simulateur mesurés dans l'Edge, sans trajet réseau : elles ne sont pas
  comparables directement avec les allers-retours de l'émulateur et sont présentées séparément.
- Latence de l'Edge [I] : 99 valeurs en S3 sous Wokwi (au lieu de 100), temps du simulateur, cadence de métriques
  temporairement mise à 1 pour la capture.
- La taille des messages ajoute une estimation de 4 octets d'en-tête MQTT, sans les en-têtes TCP et TLS ; une mesure au
  niveau TCP peut être faite avec Wireshark.
- Les horloges de Docker (WSL) et de Windows peuvent être décalées d'environ une minute, ce qui gêne la comparaison des
  horodatages entre journaux (sans effet sur la latence, mesurée par une seule horloge).
- Une seule série de 100 mesures par scénario ; les essais n'ont pas été répétés à d'autres moments.
- L'émulateur n'a ni file locale ni alarme physique : la file d'attente et l'alarme hors ligne de l'Edge (T4) sont
  prouvées avec le firmware sous Wokwi, avec le broker public et la vitesse variable du simulateur [I].
- T3 a été fait sous Wokwi avec le broker public, T1, T2, T5 et T6 avec l'émulateur sur le broker local sécurisé :
  les deux bancs ne sont pas identiques.