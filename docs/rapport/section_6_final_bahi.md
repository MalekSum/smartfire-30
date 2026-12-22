6. Expérimentations : comparaison des scénarios S1 à S4 (version Bahi, 22 décembre 2026)

Légende : [M] mesuré, [I] indicatif (temps du simulateur Wokwi), [E] estimé par calcul. Sauf mention, la qualité est la moyenne sur 5 graines (1 à 5) sur le jeu de test.

6.1 Protocole

Quatre scénarios sont comparés. S1 : la décision est prise au Cloud (cloud_hgb). S2 : elle est prise au Fog (fog_rf). S3 : elle est prise à l'Edge (edge_rf), avec une confirmation sur plusieurs mesures consécutives (deux décisions « incendie » de suite). S4 : l'Edge déclenche l'alarme locale, puis le Fog donne la décision finale. En S4, le Fog confirme si sa classe est 2. Une fausse alarme évitée est une alarme du détecteur à seuil que la décision finale n'a pas retenue.

Chaque scénario est comparé sur la qualité (F1 incendie, fausses alarmes, délai de détection), la latence, le volume de données, la robustesse, l'énergie et le coût. La qualité vient du script ia/scenarios_qualite.py. La latence et le volume viennent des mesures de Khelfa sur l'émulateur, l'énergie de l'estimation de Rabah, et tout est réuni par ia/scenarios_agregation.py dans docs/resultats/scenarios_synthese.csv.

Un point reste à confirmer avec Malek : la règle de décision finale de S4. Dans mes calculs, la décision finale est celle du Fog seul. Les résultats de qualité de S4 sont donc identiques à ceux de S2 par construction. Si la règle retenue est « l'Edge et le Fog sont tous les deux d'accord », il faudra recalculer cette ligne.

6.2 Résultats de qualité [M]

Scénario | F1 incendie | Fausses alarmes | Délai de détection (s)
Détecteur à seuil (gaz ≥ 2000) | 0,776 | 0,101 | 21,2
S1 Cloud | 0,963 ± 0,025 | 0,009 | 2,16
S2 Fog | 0,968 ± 0,026 | 0,007 | 1,99
S3 Edge | 0,971 ± 0,023 | 0,005 | 2,23
S4 hybride (règle Fog seul, à confirmer) | 0,968 ± 0,026 | 0,007 | 1,99

Les trois modèles font nettement mieux que le seuil, qui évite pourtant déjà beaucoup de fausses alarmes de la cuisson (le seuil en déclenche 10 %, contre 0,5 à 0,9 % pour les modèles). Entre S1, S2 et S3, les écarts de F1 (0,963 à 0,971) sont plus petits qu'un écart-type (environ 0,025) : on ne peut pas dire qu'un scénario détecte mieux qu'un autre sur ce jeu. En S4, le Fog annule en moyenne 20,5 % (± 12,1) des fausses alarmes de l'Edge et 0,7 % de ses vraies alarmes. Le Fog n'améliore donc pas de façon nette la qualité de l'Edge sur ces données, ce qui est cohérent avec un jeu synthétique facile.

6.3 Latence, volume et robustesse

Les détails (protocole, tableaux complets, T1 à T6) sont dans la sous-section de Khelfa ci-dessous. Voici ce qui compte pour la comparaison.

Latence aller-retour [M], 100 mesures par scénario sur l'émulateur, médiane et 95e centile (la moyenne est gonflée par quelques valeurs de démarrage) :

Scénario | Médiane (ms) | p95 (ms)
S1 | 23,4 | 48,9
S2 | 34,8 | 38,3
S3 (relais MQTT seul) | 2,5 | 4,4
S4 | 32,6 | 37,3

Pour S3, la décision elle-même est prise sur l'Edge. Sous Wokwi, avec le broker public, elle prend environ 99 ms (médiane 98,9 ms, 99 valeurs) [I]. Les deux chiffres ne se comparent pas : le premier est un aller-retour sur le même PC, le second est un temps du simulateur passant par Internet.

Volume de données [M], sur 380 s (300 s normales puis 60 s d'incendie) :

Scénario | Octets par minute | Par rapport à S1
S1 | 12 499 | référence
S2 | 12 499 | identique
S3 | 1 845 | environ 7 fois moins
S4 | 3 127 | environ 4 fois moins

Énergie [E] : estimation de la charge de l'ESP32 seul à 3,3 V, d'après la fiche technique (v5.3) et des durées d'émission et de réception supposées (50 et 20 ms). Les capteurs, les LED, le buzzer et le régulateur ne sont pas comptés. S1 et S2 : 1 154 mAh par jour ; S3 : 977 ; S4 : 979. Ce sont des estimations, pas des mesures sur la carte.

Robustesse. Quand le broker est coupé 31 s pendant un incendie en S4 (T1), les 43 mesures périodiques envoyées en QoS 0 sont perdues, mais les 88 alertes envoyées en QoS 1 arrivent toutes, en bloc à la reprise. C'est le comportement voulu par le contrat : une mesure perdue est remplacée une seconde plus tard, une alerte ne doit pas se perdre. Le tampon du Fog évite les pertes entre le Fog et le Cloud (T3), et l'Edge garde son alarme locale hors ligne (T4).

[Ici : coller la sous-section de Khelfa, docs/rapport/section_6_reseau_khelfa.md, intitulée « Latence, réseau et robustesse », sans répéter les tableaux ci-dessus.]

6.4 Discussion et recommandation provisoire

La qualité est équivalente entre les trois couches, donc le choix se fait sur le reste. S3 est le meilleur sur la latence, le volume et l'énergie. Il reste pourtant limité : l'Edge décide seul, sans confirmation d'un modèle plus gros, et un nouveau modèle demande de reflasher le firmware. S1 et S2 coûtent le même volume et la même énergie, et leur latence est plus élevée. S4 garde l'alarme locale de l'Edge (autonomie hors ligne, volume réduit de 75 % par rapport à S1) et ajoute la confirmation du Fog pour un volume 1,7 fois supérieur à S3 et une énergie quasi identique.

Si la règle finale de S4 est confirmée et si le coût (Sid Ahmed) ne change pas la conclusion, S4 est le choix le plus défendable : il combine l'autonomie de S3 et la confirmation du Fog, au prix d'un surcoût modeste. Cette recommandation est provisoire, car elle dépend de la règle de S4 et du coût par scénario, qui ne sont pas encore définitifs.

6.5 Limites

Les mesures de l'émulateur sont faites sur un seul PC, sans temps de transmission réseau réel. Les temps du Wokwi passent par le broker public et ne se comparent pas à ceux de l'émulateur. L'énergie est une estimation du SoC seul. La qualité vient d'un jeu synthétique facile, et les écarts entre scénarios sont dans la marge d'erreur. La règle finale de S4 est à confirmer. Le rechargement du modèle par le Fog se fait au plus 30 s après la publication, plus le temps de téléchargement (le délai est écrit en dur dans le code). Le coût par scénario n'est pas encore intégré.
