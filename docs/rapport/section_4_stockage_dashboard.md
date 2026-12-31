## 4. Implémentation : stockage et dashboard

### 4.1 Stockage dans le Cloud

Le Cloud est une API FastAPI qui écrit dans une base SQLite (fichier /data/cloud.db dans le conteneur). Les mesures arrivent par POST /api/mesures, envoyées par le Fog ; les écritures exigent l'en-tête X-API-Key lorsque la variable CLOUD_API_KEY est définie (le code ne vérifie rien si elle est vide, ce qui est le cas du fichier .env.example). Les autres routes sont /api/health, /api/infer, /api/modele/version, /api/modele/latest?couche=fog|cloud, /api/stats et /api/export?limit=.

Une table mesures contient une ligne par mesure : un identifiant auto-incrémenté, deux horodatages (ts, instant d'émission par l'Edge, et recu_at, instant de réception par le Cloud), le numéro de séquence seq, le mode (scénario), les capteurs (t, h, gaz, flame, dt, valid), les décisions (y_edge, a_seuil, y_fog, y_final, confirme) et les versions de modèle (mv_edge, mv_fog), ainsi qu'une colonne y_true, la vérité terrain, fournie par l'émulateur de mesures (tools/emulator.py) et utilisée pour le réentraînement et la dérive (ia/retrain.py). Elle est renseignée pour une minorité de lignes (S1 : 0 sur 871, S2 : 120 sur 658, S3 : 12 sur 58, S4 : 113 sur 5411, valeurs isolées du 19 décembre [M]) ; la base cumule probablement des essais de l'émulateur et des essais Wokwi, sans colonne source ; l'origine de chaque ligne n'est pas vérifiée (hypothèse), ces 6998 lignes ne doivent donc pas être présentées comme des mesures Wokwi. Un index porte sur ts. La valeur y_fog = -1 signifie que le Fog n'a pas fourni de décision.

Choix de SQLite : il suffit pour le volume du projet et il est reproductible (un fichier, aucun serveur à installer). Valeur isolée relevée le 19 décembre : 6998 lignes et un fichier de 475136 octets (environ 464 Kio, soit environ 68 octets par ligne en moyenne) [M]. C'est le cumul des essais conservés dans le volume (essais Wokwi et, probablement, essais de l'émulateur), tous scénarios mélangés ; ce n'est pas un volume représentatif d'une journée de fonctionnement.

Les deux horodatages servent à deux usages différents. Le numéro seq permet de contrôler la continuité des mesures sur une fenêtre d'essai ; il n'est pas unique sur toute la base (6998 lignes pour un seq maximal de 1832 le 19 décembre). L'écart recu_at - ts n'est pas utilisé comme latence : il a dérivé au cours d'une même journée (environ 40 s, puis 66 s, puis 198 s), cause non établie (hypothèses non vérifiées : horloge de l'Edge simulé, vitesse de Wokwi). Il sert seulement à voir si des mesures arrivent groupées après une coupure du Cloud (voir 3.5).

### 4.2 Dashboard Node-RED

Le dashboard utilise Node-RED Dashboard, déjà présent dans le docker-compose, qui lit les messages MQTT (broker public pour la démonstration). Il est accessible sur http://localhost:1880/ui et son flux est versionné dans fog/nodered/flows.json.

Il comporte 10 éléments répartis en 7 groupes (d'après fog/nodered/flows.json : 3 graphiques, 6 gabarits d'affichage et 1 sélecteur) :

| Groupe | Éléments |
|---|---|
| Capteurs (10 dernières minutes) | trois courbes : température (°C), humidité (%), gaz (ADC) |
| Décision | bloc décision |
| Compteurs | compteurs de statistiques |
| États | état Edge/Fog, état Cloud |
| Modèles | versions des modèles |
| Scénario | choix du scénario actif |
| Alertes | liste des alertes |

Correspondance avec le brief : le brief décrit 8 widgets (courbes, état de décision, compteurs, état Edge/Fog, état Cloud, versions des modèles, sélecteur de scénario, journal des alertes). Les trois courbes (température, humidité, gaz) y forment un seul widget « courbes » et correspondent à trois graphiques dans le flux, d'où 8 + 2 = 10 éléments. Le décompte vient du contenu de flows.json (3 graphiques, 6 gabarits, 1 sélecteur).

Captures du dashboard (dossier simulation/captures, légendes déduites des noms de fichiers) :

![Figure 4.1 : dashboard en état normal](../../simulation/captures/01_normal.png)

![Figure 4.2 : dashboard en perturbation](../../simulation/captures/02_perturbation.png)

![Figure 4.3 : dashboard en incendie](../../simulation/captures/03_incendie.png)

![Figure 4.4 : dashboard avec le Cloud hors ligne](../../simulation/captures/04_cloud_hors_ligne.png)

Remarques sur les captures : sur la figure 4.4, les compteurs et les versions de modèles ne s'affichent plus, mais la décision d'incendie confirmée par le Fog reste visible. Deux anomalies sont observées, sans cause établie : le statut Edge affiche « offline » sur les quatre vues alors que des mesures arrivent, et le panneau Alertes ne montre pas l'incendie affiché à 18:16.

Le compteur « fausses alarmes évitées » est calculé par l'API (GET /api/stats) comme le nombre de lignes où a_seuil = 1 (détecteur classique à seuil) et y_final vaut 0 ou 1 (décision finale sans incendie). Ce compteur utilise y_final selon la règle du contrat v1.1 : en S4, y_final = 2 seulement si y_edge = 2 et y_fog = 2, sinon la décision du Fog plafonnée à 1 (y_edge sans résultat du Fog) ; en S1 et S2, la décision qui fixe y_final est y_fog ; en S3, y_edge. Les mesures invalides (y_final = -1) sont exclues. Les lignes S4 enregistrées avant ce changement gardent l'ancienne règle (y_final = y_fog) ; les résultats S4 de la section 6 sont calculés hors ligne par Bahi avec la règle du contrat. Il compte des mesures, sans vérité terrain, et compare la décision finale au détecteur à seuil, pas à l'alarme locale de l'Edge. Il diffère donc de l'indicateur S4 de la section 6 (part des fausses alarmes de l'Edge annulées par le Fog).

### 4.3 Limites

- Les messages « retained » sont peu fiables sur le broker public : après un redémarrage de Node-RED, l'état du Fog s'est affiché « inconnu ».
- Le statut Edge s'affiche « offline » alors que les mesures arrivent, tant que l'onglet Wokwi n'est pas visible (cause non établie).
- Le dashboard a affiché par moments le Cloud « hors ligne » alors que /api/health répondait 200 (observé le 18 décembre, cause non établie).
- Après un redémarrage du PC, le dossier /models du conteneur Cloud peut être vide (erreur 500 sur /api/modele/version) ; on le corrige en recréant le conteneur Cloud (cause non établie).
- Le dashboard dépend du broker public pendant la démonstration ; la sécurité du broker est prouvée séparément sur un Mosquitto local.
