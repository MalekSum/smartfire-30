# SmartFire : informations de chaque membre pour la remise finale

Ce fichier rassemble ce dont Malek a besoin pour construire le ZIP `SEI2027_Equipe-30.zip`, le Gantt final et le
dossier de modèles du prof. Chacun remplit **sa partie** dans une petite pull request (branche
`docs/<prenom>-remise-finale`), relue par un autre membre. Délai : **samedi 2 janvier 2027, [heure à fixer par Malek]**.

Règles :
- Les chemins sont ceux du dépôt GitHub (`main`). Aucun fichier secret : pas de `.env`, `passwd`, `certs/`, `.key`, `.pem`.
- Pour le Gantt, les dates sont au format `JJ/MM/2026`. Les dates réelles **déjà déclarées** dans nos Gantt des
  Jalons 1, 2 et 3 restent la base : on ne les remplace pas. On utilise `git log`, les journaux ou les captures
  seulement pour vérifier une date en cas de doute, ou pour compléter une date jamais remplie (par exemple une fin
  réelle après le Jalon 3). Aucune date de mémoire sans trace : si vous ne savez pas, écrivez « à vérifier ».

Ce qui n'est **pas** demandé ici :
- les déclarations d'usage de l'IA : elles sont déjà dans `docs/usage_ia_<prenom>.md` ;
- l'Annexe E (tâches réalisées et commits) : Malek la remplit à partir de GitHub et du Gantt. Seul le **pourcentage
  de contribution** de chacun est fixé ensemble (total 100 %).

---

## 1. Fichiers pour le ZIP (par dossier)

Rappel des dossiers obligatoires (cahier des charges, 7.1) : 00_Equipe, 01_Rapport, 02_Code_Source,
03_Simulation, 04_Donnees, 05_Planification, 06_Presentation (après les examens, confirmation écrite par prof ), 07_Video.

### Khelfa (communication et sécurité)

| Dossier du ZIP | Fichiers (chemin dans le dépôt) |
|---|---|
| 00_Equipe | `docs/usage_ia_khelfa.md` |
| 01_Rapport | `docs/rapport/section_4_2_khelfa.md` (section 4.2) ; `docs/rapport/section_6_reseau_khelfa.md` (détail réseau pour la section 6) ; `docs/justification_mqtt.md` (annexe possible) |
| 02_Code_Source | `tools/` (emulator.py, common.py, rtt_test.py, net_volume.py, seq_gaps.py, analyse_latence.py, security_tests.sh, requirements.txt, emulator.env.example, README.md, postman/) ; `fog/mosquitto/` (make_passwd.sh, gen_certs.sh, config/mosquitto.conf, config/mosquitto.dev.conf, config/mosquitto.secure.conf, config/acl, config/passwd.example) ; à la racine : `docker-compose.secure.yml`, `.env.example`, `.env.secure.example`, `.env.wokwi.example` |
| 03_Simulation | journal du broker `docs/resultats/mosquitto_logs.txt` ; tests de sécurité `docs/resultats/securite_tests.log` et captures `docs/resultats/securite/captures/01_...png` à `14_...png` ; capture réseau `docs/resultats/securite/pcap/capture_1883.pcapng` et `capture_8883.pcapng` ; mesures `docs/resultats/latence.csv`, `latence_stats.csv`, `latence.png`, `reseau.csv`, `robustesse.csv`, `rest_tests.txt` |
| À ne pas mettre | `fog/mosquitto/config/passwd`, `fog/mosquitto/config/certs/`, `.env`, `.env.secure`, `tools/emulator.env` |

### Rabah (firmware, RTOS, Wokwi)

| Dossier du ZIP | Fichiers (chemin dans le dépôt) |
|---|---|
| 00_Equipe | `docs/usage_ia_rabah.md` |
| 01_Rapport | [section 4.1 : chemin] |
| 02_Code_Source | [dossier `edge/` : fichiers à inclure] |
| 03_Simulation | [fichier des liens publics Wokwi] ; [`diagram.json`, sketch] ; [captures du moniteur série] ; [captures Wokwi] ; [preuve de concordance PC / simulateur] |
| À ne pas mettre | [fichiers de configuration avec identifiants, s'il y en a] |

### Sid Ahmed (architecture, Docker, Fog, Cloud, tableau de bord)

| Dossier du ZIP | Fichiers (chemin dans le dépôt) |
|---|---|
| 00_Equipe | `docs/usage_ia_sidahmed.md` |
| 01_Rapport | [section 3 : chemin] ; [section 4.3 : chemin] ; [schémas : chemins] |
| 02_Code_Source | [`fog/service/`, `fog/nodered/`, `cloud/`, `docker-compose.yml`, README racine : fichiers à inclure] |
| 03_Simulation | [journaux Docker] ; [captures du tableau de bord] ; [preuve de bout en bout] |
| À ne pas mettre | [par exemple `flows_cred.json`, base SQLite de test] |

### Bahi (intelligence artificielle, expérimentations)

| Dossier du ZIP | Fichiers (chemin dans le dépôt) |
|---|---|
| 00_Equipe | `docs/usage_ia_bahi.md` |
| 01_Rapport | [section 5 : chemin] ; [section 6 : chemin] ; [figures : chemins] |
| 02_Code_Source | [`ia/`, `models/`, notebooks, requirements : fichiers à inclure] |
| 04_Donnees | [jeu de données ou script de génération] ; [description des variables et de la méthode] |
| À ne pas mettre | [gros fichiers à remplacer par un lien, si besoin] |

### Malek (chef de projet)

| Dossier du ZIP | Fichiers (chemin dans le dépôt) |
|---|---|
| 00_Equipe | [`docs/usage_ia_hammache.md` : **n'existe pas encore dans le dépôt**] ; fiche d'équipe et Annexe E ; dossier de modèles rempli |
| 01_Rapport | rapport PDF assemblé ; [sections 1, 2, 7, 8, références] |
| 02_Code_Source | README racine ; [script de construction du ZIP] |
| 05_Planification | Gantt initial (Jalon 1) en PDF et .xlsx, après correction du numéro d'équipe en case D2 (« 29 » → « 30 ») ; Gantt final « prévu contre réalisé » en PDF et .xlsx, avec l'onglet des écarts |
| 07_Video | fichier texte avec le lien public de la vidéo (Drive) |

---

## 2. Informations pour le Gantt final (« prévu contre réalisé »)

Le Gantt final part du fichier du Jalon 1 (lignes WP1) et de celui du Jalon 2. Les dates prévues restent celles du
Gantt déjà remis (Jalon 2) : on ne les modifie pas. Pour chacune de **vos** tâches, donnez
le début réel, la fin réelle, l'avancement et, si la fin réelle dépasse la fin prévue, la cause de l'écart et la leçon
retenue (onglet « Écarts »).

| ID | Tâche | Responsable(s) | Début prévu | Fin prévue | Début réel | Fin réelle | % | Cause de l'écart |
|---|---|---|---|---|---|---|---|---|
| 2.1 | Exigences et contraintes embarquées | Malek | 16/11 | 22/11 | | | | |
| 2.2 | Architecture Edge–Fog–Cloud et flux | Sid Ahmed, Malek | 16/11 | 29/11 | | | | |
| 2.3 | Capteurs, cartes, outils et comptes | toute l'équipe | 16/11 | 22/11 | | | | |
| 3.1 | Acquisition et prétraitement | Rabah | 22/11 | 01/12 | | | | |
| 3.2 | Tâches FreeRTOS, files, interruption | Rabah | 29/11 | 06/12 | | | | |
| 4.1 | Broker MQTT sous Docker | Khelfa, Sid Ahmed | 29/11 | 06/12 | 29/11 | 06/12 | 100 | – |
| 4.2 | Topics, QoS, interface REST | Khelfa | 07/12 | 13/12 | 29/11 | 22/12 | 100 | tests REST faits avec la robustesse (22/12), après la sécurité |
| 4.3 | Authentification, ACL, TLS | Khelfa | 07/12 | 20/12 | 04/12 | 20/12 | 100 | – |
| 5.1 | Base de données Fog/Cloud | Sid Ahmed | 07/12 | 15/12 | | | | |
| 5.2 | Tableau de bord Node-RED | Sid Ahmed | 13/12 | 20/12 | | | | |
| 6.1 | Jeu de données et découpage sans fuite | Bahi | 22/11 | 06/12 | | | | |
| 6.2 | Modèle de référence et modèle avancé | Bahi | 07/12 | 13/12 | | | | |
| 6.3 | Compression et export Edge | Bahi, Rabah | 13/12 | 20/12 | | | | |
| 6.4 | Déploiement des modèles Edge/Fog/Cloud | Bahi, Rabah, Sid Ahmed | 21/12 | 26/12 | | | | |
| 7.1 | Banc de mesure latence, réseau, énergie, robustesse | Khelfa, Rabah, Sid Ahmed | 27/12 | 29/12 | 04/12 | 22/12 | 100 | commencé en avance (outils prêts au Jalon 2) ; partie Khelfa terminée le 22/12 |
| 7.2 | Étude comparative S1 à S4 | Bahi, équipe | 29/12 | 31/12 | | | | |
| 8.1 | Rédaction du rapport | toute l'équipe | 13/12 | 02/01 | | | | |
| 8.2 | README, nettoyage, ZIP et liste de contrôle | Malek | 28/12 | 03/01 | | | | |
| 8.3 | Vidéo de démonstration | toute l'équipe | 30/12 | 02/01 | | | | |
| 10.1 | Diaporama et répétition | toute l'équipe | 27/12 | 09/01 | | | | reporté après les examens (confirmation écrite du prof à joindre) |

Attention : un essai de remplissage des tâches 4.1 à 6.4 à partir de l'historique Git a donné des dates qui ne
correspondent pas toujours à celles du Gantt du Jalon 2 (par exemple, tâche 4.1 : 29/11 au 06/12 au Jalon 2, mais des
commits dès le 15/11). On garde les dates déclarées aux jalons ; en cas de désaccord, le responsable choisit la date
qu'il peut prouver et l'indique dans la colonne « Cause de l'écart ».

---

## 3. Informations pour le dossier de modèles du prof

Fichier `Modeles_a_completer_Equipe_Solution_Comparatif_AIoT_M2_I2A.docx`, rempli par Malek. Chacun donne :

**Tableau 1 (composition et missions)** : groupe, matricule, e-mail, rôle principal, missions principales, livrables
dont il est responsable.

**Matrice des responsabilités** : une lettre par ligne (R réalise, A valide et répond du résultat, C consulté,
I informé). Malek fixe le seul A de chaque ligne.

**Tableau 2.2 (fonctionnalités)** : pour chaque fonctionnalité que vous avez réalisée, une ligne : fonctionnalité,
description courte, couche, exigence (E1 à E8), priorité (M, S ou C), état (Simulé), preuve (chemin du fichier).

**Tableau 2.3 (caractéristiques techniques)** : les lignes de votre domaine, avec la valeur, l'unité, la source
(fichier de `docs/resultats/`) et l'étiquette [M], [I] ou [E].

| Ligne du tableau 2.3 | Qui la remplit |
|---|---|
| Carte et microcontrôleur, capteurs, fréquence d'échantillonnage, tâches FreeRTOS et priorités | Rabah |
| Protocoles, topics et QoS ; mécanisme de sécurité ; latence S1/S2/S3 | Khelfa |
| Conteneurs (système, CPU, RAM) ; base de données et tableau de bord | Sid Ahmed |
| Modèles Edge, Fog et Cloud (type, taille, RAM, F1, temps d'inférence) | Bahi (temps d'inférence Edge avec Rabah) |

### Khelfa

- **Tableau 1** : groupe [à compléter] ; matricule [à compléter] ; e-mail [à compléter] ; rôle : communication et
  broker ; missions : broker Mosquitto (deux modes), topics et QoS, sécurité (mots de passe, ACL, TLS), tests REST,
  émulateur et outils de mesure, essais de robustesse T1 à T6 ; livrables : `fog/mosquitto/`,
  `docker-compose.secure.yml`, `tools/`, résultats réseau et sécurité, section 4.2 et partie réseau de la section 6.
- **Matrice** : E1 I · E2 C · E3 I · E4 C · E5 R · E6 C · E7 (IA) I · E7 (étude comparative) R · E8 R · Gantt C ·
  Rapport R · Vidéo C.
- **Tableau 2.2** :

| Fonctionnalité | Description | Couche | Exigence | Priorité | État | Preuve |
|---|---|---|---|---|---|---|
| Broker sécurisé | Mosquitto avec comptes, ACL et TLS sur 8883 | Fog | E5 | M | Simulé | `docs/resultats/securite_tests.log` |
| Choix du scénario à distance | commande MQTT retained `edge/commande/mode` (S1 à S4) | Edge / Fog | E5, E7 | M | Simulé | `docs/justification_mqtt.md` |
| Alertes fiables | alertes en QoS 1, aucune perdue pendant les coupures | Edge / Fog | E5 | M | Simulé | `docs/resultats/robustesse.csv` |
| API REST protégée | écritures refusées sans clé `X-API-Key` | Cloud | E5 | M | Simulé | `docs/resultats/rest_tests.txt`, `tools/postman/` |
| Nœud Edge émulé | émulateur Python pour les tests de masse, de charge et de sécurité | Edge | E8 | S | Simulé | `tools/emulator.py` |

- **Tableau 2.3** : voir `lignes_tableaux_khelfa.md` (protocoles et QoS, sécurité, latence).

### Rabah

- **Tableau 1** : groupe [ ] ; matricule [ ] ; e-mail [ ] ; rôle [ ] ; missions [ ] ; livrables [ ].
- **Matrice** : [une lettre par ligne].
- **Tableau 2.2** : [vos lignes].
- **Tableau 2.3** : [vos lignes].

### Sid Ahmed

- **Tableau 1** : groupe [ ] ; matricule [ ] ; e-mail [ ] ; rôle [ ] ; missions [ ] ; livrables [ ].
- **Matrice** : [une lettre par ligne].
- **Tableau 2.2** : [vos lignes].
- **Tableau 2.3** : [vos lignes].

### Bahi

- **Tableau 1** : groupe [ ] ; matricule [ ] ; e-mail [ ] ; rôle [ ] ; missions [ ] ; livrables [ ].
- **Matrice** : [une lettre par ligne].
- **Tableau 2.2** : [vos lignes].
- **Tableau 2.3** : [vos lignes].

### Malek

- **Tableau 1** : groupe [ ] ; matricule [ ] ; e-mail [ ] ; rôle : chef de projet ; missions [ ] ; livrables [ ].
- **Matrice** : [une lettre par ligne, et le A de chaque ligne].
- **Fiche d'identité (2.1)** : [à remplir] ; cocher « Recherche ».
- **Tableau 3** : colonne « Notre solution », synthèse (3.3) et références (3.4) ; les colonnes A à D viennent des
  membres (voir le message du groupe).

---

## 4. Pourcentages de contribution (Annexe E)

À fixer ensemble, total 100 %.

| Membre | Contribution (%) |
|---|---|
| Hammache Abdelmalek | |
| Ferguene Sid Ahmed | |
| Chafai Rabah | |
| Khelfa Ahmed Toufik Rayane | |
| Bensoula Abdelbahi | |
| **Total** | **100** |
