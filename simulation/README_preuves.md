# Preuves du test de bout en bout (Wokwi, Fog, Cloud, dashboard)

Chaîne testée : Wokwi (edge30-wokwi) -> broker public broker.emqx.io:1883 -> Fog -> Cloud -> base SQLite -> dashboard Node-RED.

## Fichiers texte
- test_bout_en_bout_capteurs.txt : 3 messages edge/capteurs réels du Wokwi (seq 37 à 39, ts 1795892694 à 1795892696), enregistrés le 28 novembre 2026.
- test_bout_en_bout_resultats.txt : 3 messages fog/resultats (seq 61 à 63, ts 1796374454 à 1796374456, mode S4, y_fog = 1, mv_fog = 2), enregistrés le 4 décembre 2026.
- log_fog_bout_en_bout.txt : journal du service Fog (docker compose logs fog), 4 décembre 2026.

## Captures du tableau de bord (4 décembre 2026)
- 06_wokwi_normal.png, 07_wokwi_perturbation.png, 08_wokwi_incendie.png : les trois décisions en scénario S4.
- 09_wokwi_cloud_hors_ligne.png : Cloud coupé, compteurs et versions à « — », Edge et Fog toujours en ligne.
- 10_wokwi_edge_offline.png : simulation arrêtée, l'Edge passe à « offline » (Last Will).
- 11_wokwi_moniteur_serie.png : moniteur série du Wokwi pendant un incendie (alarme locale activée, alerte edge/alerte acquittée, confirmation du Fog).
Les captures 01 à 05 (tests avec des mesures publiées à la main) sont dans la PR du tableau de bord.

## Limites
- Les compteurs visibles sur les captures viennent d'un Wokwi laissé longtemps avec des curseurs fixes : ce ne sont pas des résultats de mesure.
- Pour que le statut de l'Edge reste « online », l'onglet Wokwi doit rester visible dans le navigateur (constat expérimental, cause exacte non établie).
- Les latences du Fog vues dans les messages sont des valeurs isolées : elles ne sont pas des mesures (il faut au moins 100 répétitions).

## Scénarios S1 à S4 (18 décembre 2026)
Enregistrements faits avec le Wokwi edge30-wokwi et le broker public broker.emqx.io:1883, un fichier de décisions Fog et un fichier de mesures Edge par scénario.

| Scénario | Décisions du Fog | Mesures de l'Edge | Ce que montrent les fichiers |
|---|---|---|---|
| S1 (tout-Cloud) | scenarios_S1.txt | scenarios_S1_capteurs.txt | src: cloud, y_edge = -1 |
| S2 (Fog) | scenarios_S2.txt | scenarios_S2_capteurs.txt | src: fog, y_edge = -1 |
| S3 (Edge) | scenarios_S3.txt | scenarios_S3_capteurs.txt | src: edge, y_fog = -1, y_edge = 1 |
| S4 (hybride) | scenarios_S4.txt | scenarios_S4_capteurs.txt | src: fog, y_fog = 1, y_edge = 1 |

Captures : 12_scenario_S2.png, 13_scenario_S3.png, 14_scenario_S1.png.

## S1 : coupure et reprise du Cloud
- scenarios_S1_cloud_coupe.txt : Cloud arrêté (docker compose stop cloud), le Fog publie y_fog = -1 au lieu de se taire.
- scenarios_S1_cloud_coupe_wokwi.txt : extrait recopié à la main du moniteur série Wokwi, avec la ligne « no result for >3 s: unknown decision -1 ».
- scenarios_S1_cloud_retour.txt : Cloud relancé, le Fog reprend avec src: cloud et y_fog différent de -1.
- 15_s1_cloud_coupe.png : dashboard « Cloud : hors ligne ». La ligne « no result for >3 s » n'y est pas visible : elle n'est que dans le fichier texte, à garder comme preuve.
- 16_s1_cloud_retour.png : reprise en S1, Cloud « en ligne ».
- 17_s4_final.png : retour en scénario S4.

## Limites de la simulation (causes non établies)
- Les messages retained du broker public ne sont pas fiables (l'Edge est reparti seul en S1 puis en S4 à des moments différents).
- La vitesse du Wokwi varie d'une session à l'autre.
- Le Fog accuse des retards après un changement de mode.
- Des « result ignored » apparaissent côté Edge.
- La résolution DNS a échoué une fois dans le Wokwi.
- La latence du Fog augmente nettement quand le Cloud est coupé. Ce sont des valeurs isolées, pas des mesures (il faut au moins 100 répétitions).
- Le bloc Décision du dashboard garde la dernière décision connue quand le Cloud est coupé : ce n'est pas une décision active.
- Le sélecteur de scénario du dashboard a été vu une fois désynchronisé du mode actif.
- Toutes les preuves passent par un broker public partagé : le trafic y est visible de tous.

## Livraison du modèle Fog par REST (19 décembre 2026)
- preuve_fog_modele_rest.txt : après un redémarrage du Fog, le Cloud journalise GET /api/modele/version et GET /api/modele/latest?couche=fog (code 200) et le Fog affiche « Modèle Fog chargé, version 2 ».
- Constat du même jour : le Cloud a répondu par une erreur 500 (registry.json introuvable dans /models) tant que son conteneur n'a pas été recréé. Le Fog a gardé son modèle en mémoire et a continué à décider. La cause du dossier vide n'est pas établie.
- Observation non expliquée : le Fog a chargé le modèle deux fois en quelques secondes après son redémarrage.

## Arrêt du Fog : Last Will (19 décembre 2026)
- test_fog_offline.txt : abonnement à fog/statut lancé avant l'arrêt du Fog (docker compose stop fog). On lit « offline » (Last Will) à l'arrêt, puis « online » au redémarrage.
- Un premier essai, abonné après l'arrêt, a donné « Timed out » : le broker public n'a pas redonné de message retained (cause non établie).

## Coupure du Cloud en S4 : tampon du Fog (19 décembre 2026)
- test_buffer_cloud_s4_v2.txt : Cloud arrêté 31 s en S4 (10:50:39 à 10:51:10 UTC). 25 mesures Edge vues sur le broker pendant la coupure (seq 465 à 491, étendue de 27 numéros), 25 présentes en base après le retour du Cloud. Seuls les comptes ont été comparés dans ce test, pas les ensembles de seq. Le retard recu_at - ts va de 66 à 92 s. Un seul essai (valeur isolée).
- test_buffer_cloud_s4_r1.txt (script simulation/test_buffer_cloud.sh) : Cloud arrêté 31 s (11:09:57 à 11:10:28 UTC). 21 seq vus sur le broker (1497 à 1518, étendue de 22 numéros), 21 en base, ensembles identiques. recu_at est étalé sur 0 s alors que les ts s'étalent sur 21 s : les 21 mesures sont arrivées en base dans la même seconde, ce qui est compatible avec un envoi groupé du tampon du Fog au retour du Cloud. Deux essais au total, ce n'est pas une statistique. Le seq absent de l'étendue n'est ni sur le broker ni en base : cause non établie (QoS 0 Edge vers Fog ?).
- Le retard absolu recu_at - ts ne sert pas de latence : il a dérivé au cours de la journée (environ 40 s, puis 66 s, puis 198 s), cause non établie (horloge de l'Edge simulé et vitesse de Wokwi). L'écart max - min ne se compare pas non plus à la durée de la coupure.
- test_buffer_cloud_s4.txt, test_buffer_cloud_s4_base.txt, test_buffer_cloud_s4_detail.txt : premier essai, non concluant (retard constant, pas de saut visible). Conservé pour transparence.
- Observation : 29 mesures manquantes sur 429 (seq 45 à 473) dans la base du 19 décembre, cause non établie (mesures Edge vers Fog en QoS 0).
