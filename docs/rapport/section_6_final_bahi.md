# 6. Expérimentations : comparaison des scénarios S1 à S4

Légende : [M] mesuré, [I] indicatif (temps du simulateur Wokwi), [E] estimé par calcul. Sauf mention, la qualité est la moyenne sur 5 graines (1 à 5) sur le jeu de test. La partie réseau (6.3) a été écrite avec Khelfa, l'énergie vient de Rabah.

## 6.1 Protocole

Quatre scénarios sont comparés. S1 : la décision est prise au Cloud (cloud_hgb). S2 : elle est prise au Fog (fog_rf). S3 : elle est prise à l'Edge (edge_rf), avec une confirmation sur deux décisions « incendie » de suite. S4 : l'Edge déclenche l'alarme locale (buzzer, LED) seul, avec la règle habituelle de deux décisions « incendie » de suite, puis la décision finale `y_final` est calculée avec le Fog (règle du contrat commun v1.1, `docs/contrat_commun_v1.1.md`, décidée par Malek) : `y_final` = 2 si `y_edge` = 2 et `y_fog` = 2, sinon la décision du Fog plafonnée à 1 ; sans résultat du Fog dans le délai, `y_final` = `y_edge` (mode dégradé). Une fausse alarme évitée est une alarme du détecteur à seuil que la décision finale n'a pas retenue (les mesures invalides, `valid = 0`, sont exclues, comme dans le contrat v1.1).

Chaque scénario est comparé sur la qualité (F1 incendie, fausses alarmes, délai de détection), la latence, le volume de données, la robustesse, l'énergie et le coût. La qualité vient de `ia/scenarios_qualite.py`. La latence et le volume viennent des mesures de Khelfa sur l'émulateur, l'énergie de l'estimation de Rabah. Le tout est réuni par `ia/scenarios_agregation.py` dans `docs/resultats/scenarios_synthese.csv`.

La règle de S4 est recalculée hors ligne à partir des décisions de l'Edge et du Fog sur les mêmes lignes de test. Comme demandé par Malek, la variante « le Fog décide seul » est gardée comme test de sensibilité. Le mode dégradé (pas de résultat du Fog) n'est pas simulé hors ligne. Dans le firmware actuel (confirmation de Rabah), le résultat du Fog est seulement journalisé : il n'annule pas l'alarme de l'Edge et ne modifie ni `fireStreak` ni `clearStreak`. L'alarme reste donc contrôlée par l'Edge seul (activation après deux décisions « incendie » de suite, désactivation après dix fenêtres sans incendie), et `y_final` est calculé hors ligne pour les chiffres de ce chapitre. Le service du Fog (`fog/service/service.py`) applique maintenant la même règle en ligne et enregistre `y_final` de cette façon ; ce service n'a pas servi à produire les chiffres de qualité.

## 6.2 Qualité [M]

| Scénario | F1 incendie | Fausses alarmes | Délai de détection (s) |
|---|---|---|---|
| Détecteur à seuil (gaz ≥ 2000) | 0,776 ± 0,055 | 0,101 | 21,2 |
| S1 Cloud | 0,963 ± 0,025 | 0,009 | 2,16 |
| S2 Fog | 0,968 ± 0,026 | 0,007 | 1,99 |
| S3 Edge | 0,971 ± 0,023 | 0,005 | 2,23 |
| S4 alarme locale (Edge seul, comme S3) | 0,971 ± 0,023 | 0,005 | 2,23 |
| S4 décision finale (Edge ET Fog) | 0,968 ± 0,023 | 0,004 | 2,41 |
| S4 variante « Fog seul » (sensibilité) | 0,968 ± 0,026 | 0,007 | 1,99 |

Les trois modèles sont bien meilleurs que le seuil, qui déclenche de fausses alarmes dans 10 % des cas contre moins de 1 % pour les modèles. Entre S1, S2 et S3, l'écart de F1 (0,963 à 0,971) est plus petit que la variation d'une graine à l'autre (environ 0,025) : ils détectent aussi bien.

Deux délais sont à distinguer en S4. L'alarme locale (buzzer, LED) vient de l'Edge seul : son délai est celui de S3, 2,23 s. L'alerte confirmée (décision finale « Edge ET Fog ») arrive plus tard : le chiffre de 2,41 s de la ligne « décision finale » est celui de l'alerte confirmée. Le contrat v1.1 distingue de la même façon les métriques de S4 : le délai de détection et les incendies manqués sont ceux de l'alarme locale, donc de l'Edge (2,23 s et 0,043, comme S3) ; les fausses alarmes sont celles de l'alerte confirmée, selon `y_final` (0,004). Les valeurs de la ligne « décision finale » pour le délai (2,41 s) et les incendies manqués (0,050) décrivent l'alerte confirmée.

Avec la règle « Edge ET Fog », le F1 est de 0,968 contre 0,971 pour S3, et les fausses alarmes de 0,004 contre 0,005. Ces écarts (environ 0,003 et 0,0007) sont plus petits que l'écart-type sur les 5 graines (0,023 pour le F1, 0,004 pour les fausses alarmes) : ils ne sont pas mesurables. Nous ne pouvons donc pas dire que S4 réduit les fausses alarmes de S3 (l'hypothèse H6 n'est pas conclue). La part d'incendies manqués passe de 0,043 à 0,050 parce que la décision finale exige l'accord des deux modèles. Le Fog annule en moyenne 20,5 % (± 12,1) des fausses alarmes de l'Edge et 0,7 % de ses vraies alarmes. Comme l'alarme locale vient de l'Edge seul, S4 ne réduit pas les fausses alarmes au buzzer par rapport à S3 : il ne réduit que les fausses alertes confirmées, et cette réduction n'est pas mesurable ici, car l'Edge n'en produit déjà presque pas sur ce jeu synthétique facile. Les fausses alarmes confirmées (deux décisions de suite) sont de 0,003 pour S3 et pour S4. La variante « Fog seul » (sensibilité) donne les mêmes résultats que S2.

## 6.3 Latence, volume, énergie et robustesse

### Synthèse

Latence aller-retour [M], 100 mesures par scénario sur l'émulateur. On retient la médiane et le 95e centile, car la moyenne est gonflée par quelques valeurs de démarrage.

| Scénario | Médiane (ms) | p95 (ms) |
|---|---|---|
| S1 | 23,4 | 48,9 |
| S2 | 34,8 | 38,3 |
| S3 (relais MQTT seul) | 2,5 | 4,4 |
| S4 | 32,6 | 37,3 |

Pour S3, la décision est prise sur l'Edge : sous Wokwi, elle prend environ 99 ms (médiane 98,9 ms, 99 valeurs) [I], mesurée à l'intérieur de l'Edge (de la fin du prétraitement à la fin de la décision, sans trajet réseau). Ce chiffre ne se compare pas aux précédents : c'est un temps du simulateur, et non un aller-retour mesuré sur le PC.

Volume de données [M], sur 380 s (300 s normales, puis 60 s d'incendie) :

| Scénario | Octets par minute | Par rapport à S1 |
|---|---|---|
| S1 | 12 499 | référence |
| S2 | 12 499 | identique |
| S3 | 1 845 | environ 7 fois moins |
| S4 | 3 127 | environ 4 fois moins |

Énergie [E] : estimation de la charge de l'ESP32 seul à 3,3 V, d'après la fiche technique (v5.3) et des durées d'émission et de réception supposées (50 et 20 ms). Les capteurs, les LED, le buzzer et le régulateur ne sont pas comptés. S1 et S2 : 1 154 mAh par jour ; S3 : 977 ; S4 : 979 (situation normale, `y_edge` = 0). Ce sont des estimations, pas des mesures sur la carte.

Coût [E] (Sid Ahmed, `docs/resultats/cout_scenarios.csv`, version finale) : 20 685 DA de matériel plus 687 DA par mois de Cloud, soit 28 929 DA la première année. Le chiffre est le même pour S1, S2, S3 et S4, car le coût compte le système tel qu'il est construit (mêmes composants dans les quatre cas). Les fils de liaison et les alimentations ne sont pas comptés, et le réseau Wi-Fi est supposé existant. Le Cloud est chiffré au forfait mensuel (VPS) et le volume du Fog vers le Cloud n'a pas été mesuré à part, donc le coût Cloud ne varie pas avec le scénario.

### 6.3.1 Banc de mesure et protocole (Khelfa)

Mosquitto 2.1.4 tourne en local en mode sécurisé (Docker Desktop sous Windows), avec le Fog et le Cloud dans Docker, sur le même PC. Le nœud Edge est l'émulateur Python (`tools/emulator.py`), qui publie des messages conformes au contrat. Les outils de mesure se connectent en TLS sur le port 8883, le Fog en interne sur le port 1883. Le service Mosquitto de Windows est arrêté pendant les mesures. La même configuration sert pour les quatre scénarios, pour que les résultats soient comparables. Mesures du 20 décembre 2026.

Latence (`tools/rtt_test.py`) : un seul processus publie une mesure sur `edge/capteurs` et attend la réponse du même `seq` sur `fog/resultats`, donc il n'y a pas de décalage entre deux horloges. 100 répétitions par scénario, une mesure toutes les 0,5 s. Ce que mesure chaque scénario :

- S1 : Edge, broker, Fog, Cloud (REST), Fog, broker, retour.
- S2 et S4 : Edge, broker, Fog (décision ou confirmation par le modèle du Fog), broker, retour.
- S3 : le Fog ne fait que relayer la décision de l'Edge, donc la valeur mesurée est l'aller-retour MQTT seul. La latence de décision de l'Edge est donnée par le firmware (`lat_ms`, `inf_us` [I]).

Volume (`tools/net_volume.py`) : on compte ce que l'Edge envoie (`edge/capteurs`, `edge/alerte`, `edge/statut`), sans l'instrumentation ni les commandes. La taille comptée est la charge utile, plus le topic, plus 4 octets d'en-tête MQTT (approximation). Règle d'émission du contrat : en S1 et S2, chaque mesure ; en S3, un battement toutes les 10 s ; en S4, chaque seconde sauf quand tout va bien (alors toutes les 10 s). Les alertes partent en QoS 1 dès que l'Edge détecte un incendie.

Robustesse : on provoque une panne, puis on compte les messages perdus par les trous dans la suite `seq` (`tools/seq_gaps.py`) ou on observe les statuts et les messages retained. En S3 et S4, les trous voulus par la règle d'émission ne sont pas des pertes. T3 et T4 reprennent les essais de Rabah avec le firmware sous Wokwi.

### 6.3.2 Détails des mesures (Khelfa)

Valeurs isolées de latence. En S1, les 4 premières mesures (1986, 1479, 1025 et 524 ms) sont arrivées presque ensemble : effet de démarrage probable, cause non établie. Sans elles, la moyenne passe de 72,01 ms à 22,77 ms. En S2, deux valeurs isolées (101,29 et 311,58 ms) ; sans elles, la moyenne est de 33,70 ms. C'est pourquoi la médiane et le p95 servent à comparer.

Latence de décision de l'Edge [I] (firmware de Rabah sous Wokwi, broker public, capture du 22 décembre 2026). `lat_ms` est le temps entre la fin de l'acquisition et du prétraitement et la fin de la décision ; `inf_us` est la durée de l'appel `clf.predict()` seul. Sur 99 messages en S3 : `lat_ms` entre 90,97 et 99,37 ms, `inf_us` de 61 µs pour tous les messages. L'inférence ne représente donc qu'une toute petite part de `lat_ms`. Le reste est surtout l'attente de l'échantillon jusqu'au prochain réveil de la tâche d'inférence (période de 100 ms), plus l'ordonnancement FreeRTOS et la mise à jour de l'alarme (explication de Rabah) ; `lat_ms` ne contient ni aller-retour MQTT ni attente du Fog. L'alternance entre environ 93 et 99 ms viendrait du décalage de phase entre la tâche d'acquisition (1000 ms) et celle d'inférence (100 ms), à confirmer par une trace plus fine.

Volume. S1 et S2 donnent le même volume, car l'Edge envoie toutes ses mesures dans les deux cas. S3 et S4 le réduisent, car l'Edge ne publie qu'une mesure toutes les 10 s en situation normale. S4 envoie plus que S3, car il publie chaque seconde dès que l'Edge voit autre chose que « normal ». Aucun message n'est perdu : les 34 alertes QoS 1 de S3 et les 34 de S4 sont toutes arrivées.

Robustesse [M] sauf mention :

| Test | Action | Résultat | Messages perdus | Reprise |
|---|---|---|---|---|
| T1 | broker arrêté 31 s pendant un incendie (S4), émulateur | mesures QoS 0 perdues ; alertes QoS 1 gardées puis livrées en bloc | 43 mesures ; 0 alerte (88 sur 88) | 13 s après le redémarrage du broker |
| T2 | Fog arrêté 20 s | `fog/statut` passe à offline (Last Will), puis online | 0 (pas de flux) | 1 s |
| T3 | Cloud arrêté 31 s (S4), Wokwi, broker public | le Fog garde les mesures en tampon et les renvoie | 0 : 21 vues sur le broker, 21 en base | toutes dans la même seconde au retour |
| T3 | Cloud arrêté (S1), Wokwi | le Fog publie `y_fog = -1` au lieu de se taire | non compté | non mesuré |
| T4 | coupure Wi-Fi de 15 s de l'Edge, Wokwi [I] | alarme locale hors ligne ; alerte gardée puis acquittée (QoS 1) après la synchro NTP | 0 alerte ; 33 mesures non publiées | environ 18 s [I] |
| T5 | 20 messages par seconde pendant 60 s (S2, QoS 0) | 1200 reçus sur 1200 | 0 | interruption maximale 1 s |
| T6 | redémarrage de Mosquitto | mode S2 et version du modèle (retained) reçus tout de suite | 0 (pas de flux) | immédiate |

T1 en détail : broker arrêté de 07:50:56 à 07:51:27 le 22 décembre 2026. L'émulateur a tenté 95 publications, 52 ont été reçues, et les 43 manquantes sont exactement celles de la coupure. Les 44 alertes de la coupure sont arrivées toutes à 07:51:40, avec jusqu'à 43 s de retard. T4 en détail (vérifié par Rabah dans `smartfire_edge.ino`) : une mesure sans horodatage valide (`ts = 0`, NTP pas encore synchronisé) est retirée de la file sans être publiée, car le contrat exige un `ts` valide. Les 19 mesures en file pendant la coupure et les 14 produites avant la synchro NTP sont donc perdues, tandis que l'alerte est gardée en tête de file puis acquittée.

Pour comparaison, sur le broker public, la base Wokwi du 19 décembre montre 29 mesures manquantes sur 429 en QoS 0 (observation de Rabah, cause non établie) : la perte en QoS 0 dépend du réseau.

Deux essais ont été refaits après une première interprétation erronée : T1 (trous de `seq` voulus par S4 comptés à tort comme pertes) et T2 (96 s notées au lieu du vrai temps de reprise).

## 6.4 Discussion et recommandation provisoire

Qualité. La qualité est indiscernable entre les scénarios : les écarts de F1 et de fausses alarmes sont plus petits que l'écart-type sur 5 graines, et S4 avec la règle « Edge ET Fog » ne fait pas mieux que S3 sur ce jeu. L'hypothèse H6 n'est donc pas conclue, et le choix se fait sur le reste.

Latence. Sur ce banc, tout tourne sur le même PC, donc il n'y a pas de temps de transmission réseau : les écarts viennent du traitement de chaque couche. S1 (23,4 ms) paraît plus rapide que S2 (34,8 ms). Une hypothèse est un calcul plus long pour le modèle du Fog, mais cela n'est pas mesuré à part, et dans un vrai déploiement S1 ajouterait le trajet Internet vers le Cloud. S3 est le plus rapide (2,5 ms), car le Fog ne calcule rien (c'est l'aller-retour MQTT seul ; la décision elle-même est prise sur l'Edge, environ 99 ms [I]), et S4 est proche de S2, car le Fog confirme avec le même modèle.

Volume et énergie. S3 et S4 divisent le volume par environ 7 et 4 par rapport à S1 tout en gardant les alertes, et consomment moins (977 et 979 contre 1 154 mAh par jour [E]). Le volume est mesuré [M], mais l'énergie est seulement estimée (ESP32 seul, durées supposées) : cet écart est à nuancer. Le volume et la latence sont les arguments mesurés en faveur du traitement à l'Edge.

Coût. Il est identique pour les quatre scénarios (28 929 DA la première année [E]) : il ne permet pas de les départager, et le choix repose sur la latence, le volume et l'énergie. Si le Cloud était facturé selon le trafic reçu, S3 et S4 coûteraient moins, mais ce calcul n'a pas été fait.

Robustesse. En T1, toutes les mesures périodiques (QoS 0) sont perdues pendant la coupure du broker, mais toutes les alertes (QoS 1) arrivent, avec un retard égal à la coupure plus la reconnexion. C'est voulu par le contrat : une mesure perdue est remplacée une seconde plus tard, une alerte ne doit pas se perdre. Le tampon du Fog (T3) évite les pertes entre Fog et Cloud, et l'Edge garde son alarme locale et son alerte hors ligne (T4).

Recommandation provisoire. La qualité mesurée est la même pour les quatre scénarios. S1 et S2 perdent la décision pendant une coupure, puisqu'elle est prise hors de l'Edge (`robustesse.csv`, hypothèse H1 : en S1, le Fog publie `y_fog = -1` quand le Cloud est coupé, T3). S3 et S4 gardent l'alarme sans réseau (T4, Wokwi [I]). Le choix se fait donc entre S3 et S4.

S3 est meilleur sur la latence et sur le volume [M], sans différence de qualité mesurable, donc il suffit si l'objectif est la sobriété : 1 845 octets par minute contre 3 127 pour S4 et 12 499 pour S1 et S2 [M] (`reseau.csv`), 977 mAh par jour contre 979 et 1 154, estimation à nuancer [E] (`energie.csv`), latence médiane de 2,5 ms [M]. Le coût est identique pour les quatre scénarios, 28 929 DA la première année [E] (`cout_scenarios.csv`). S4 apporte une confirmation par un second modèle et une supervision centralisée : c'est un apport qualitatif, non démontré par la qualité mesurée. Cette recommandation reste provisoire, car elle repose sur un jeu synthétique facile où l'Edge ne fait déjà presque aucune erreur.

## 6.5 Limites de la simulation

Hypothèses. Le jeu de données est synthétique (1 Hz, mesures toutes valides) et vient de notre propre générateur. Le broker, le Fog et le Cloud tournent ensemble sur un seul PC. Le Wi-Fi est supposé existant et le Cloud facturé au forfait. Le gaz de Wokwi est étalonné à deux points vers l'échelle du jeu de données. L'énergie est calculée pour l'ESP32 seul, avec des durées d'émission et de réception supposées (50 ms et 20 ms). Le Fog vérifie la version du modèle toutes les 30 s (délai écrit en dur) : le rechargement se fait donc jusqu'à 30 s après la publication, plus le temps de téléchargement.

Étiquetage. Chaque chiffre porte [M] (mesuré), [I] (temps du simulateur Wokwi) ou [E] (estimé) et renvoie à un fichier de `docs/resultats/`. Les temps de Wokwi sont mesurés dans l'Edge, sans trajet réseau : ils sont présentés à part et ne se comparent pas aux allers-retours de l'émulateur. T3 et T4 viennent de Wokwi (broker public), T1, T2, T5 et T6 de l'émulateur sur le broker local sécurisé : les deux bancs ne sont pas identiques, et l'émulateur n'a ni file locale ni alarme physique.

Écarts attendus avec le réel (attendus, non mesurés). Sur un vrai réseau, les latences de S1, S2 et S4 augmentent du temps de transmission, que nos mesures ne contiennent pas. L'énergie réelle sera plus haute que notre estimation, car les capteurs (dont le chauffage du MQ-2) et les pertes de l'alimentation ne sont pas comptés. Avec de vraies mesures de cuisson et de vapeur, la qualité sera sans doute plus basse que sur un jeu synthétique facile où l'Edge ne fait déjà presque aucune erreur. La taille des messages ajoute 4 octets d'en-tête MQTT estimés, sans les en-têtes TCP et TLS.

Menaces à la validité. Nous avons 5 graines seulement, et les écarts de qualité entre scénarios sont plus petits que l'écart-type : nous ne concluons donc pas sur leur ordre. La latence vient d'une seule série de 100 mesures par scénario (99 en S3 sous Wokwi), non répétée à d'autres moments. Le modèle est évalué sur des données produites par le même générateur que celles de l'entraînement, ce qui avantage les trois couches. La règle de S4 (contrat v1.1) est évaluée hors ligne : le mode dégradé (Fog injoignable, `y_final = y_edge`) et le cas `valid = 0` (`y_final = -1`, mesure exclue des métriques d'alarme) ne sont pas simulés. Le service du Fog (`fog/service/service.py`) applique la même règle en ligne depuis la fin décembre, mais il n'a pas été rejoué sur le jeu de test, et les mesures de latence et de volume sont antérieures à ce changement ; il ne modifie ni le modèle du Fog ni la règle d'émission de l'Edge, donc les mesures réseau restent valables. Dans le firmware actuel, le résultat du Fog est seulement journalisé. Le coût, identique pour les quatre scénarios (fils de liaison et alimentations non comptés), ne départage pas les scénarios.

Passage au matériel réel. Il faudrait refaire sur un ESP32 réel : la latence de l'Edge et de la décision finale avec le vrai Wi-Fi, la consommation avec un appareil de mesure, l'étalonnage du MQ-2, du DHT22 et du capteur de flamme, et la comparaison S1 à S4 sur des mesures collectées dans de vraies situations de cuisson, de vapeur et d'incendie contrôlé. Le contrat de messages et l'architecture resteraient les mêmes ; les modèles seraient réévalués, et sans doute ré-entraînés, sur ces données réelles.
