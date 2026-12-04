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
