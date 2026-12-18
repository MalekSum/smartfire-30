# Usage de l'IA – Khelfa Ahmed Toufik Rayane
Outil : Claude (Anthropic)

## Jalon 1
Usage : aide à la préparation du Jalon 1 (recherche de références), configuration Mosquitto de développement.
Vérifié / testé / modifié par moi : vérifier que retained fonctionne.

## Jalon 2 (déclaré le 26 nov 2026)
Usage : génération d'une première version des fichiers `tools/` (émulateur, rtt_test, net_volume, seq_gaps,
analyse_latence, security_tests.sh), de `fog/mosquitto/config/acl`, `mosquitto.secure.conf`, `gen_certs.sh`,
`make_passwd.sh`, de `docs/justification_mqtt.md` et du guide `docs/guide_khelfa.md`, à partir du brief et du contrat v1.0.
Test automatique par l'assistant : outils Python avec un faux broker en mémoire ; `gen_certs.sh` avec openssl.

Vérifié / testé / modifié par moi (À COMPLÉTER, ne cocher que ce qui est fait) :
- [ ] émulateur lancé contre le broker public, messages comparés au contrat section 4
- [ ] émulateur lancé contre le Mosquitto de Sid Ahmed, décisions visibles dans les logs du Fog
- [ ] broker sécurisé démarré, tests de sécurité 1 à 5 exécutés
- [ ] TLS (tests 6, 7) et capture Wireshark (test 8)
- [ ] modifications que j'ai faites au code généré : ...


-generated make_passwd.sh by claude :
What I checked myself is that is fonctionnal and modified so that it's work on Windows/Linux/Mac



## Mise à jour : sécurité Mosquitto et dépannage Windows (13 et 14 décembre 2026)
- Usage : make_passwd.sh, gen_certs.sh, acl, mosquitto.secure.conf et security_tests.sh ont été écrits par l'IA
  (voir plus haut). Les corrections liées à Windows ont été trouvées et testées par moi.
- Fichiers concernés : fog/mosquitto/make_passwd.sh, fog/mosquitto/config/acl, tools/security_tests.sh, tools/README.md
- Ce que j'ai vérifié moi-même :
  - broker sécurisé démarré dans Docker (Mosquitto 2.1.4), erreur « Unable to open pwfile » diagnostiquée dans docker compose logs ;
  - cause : le fichier passwd est créé avec des droits 600 appartenant à root, Mosquitto tourne en utilisateur mosquitto ;
  - correction que j'ai écrite : une ligne docker run ... chmod 644 à la fin de make_passwd.sh, plus export MSYS_NO_PATHCONV=1
    contre la réécriture de chemins de Git Bash ;
  - tests de sécurité 1 à 7 exécutés le 2026-12-14 : 7 réussis sur 7 (journal docs/resultats/securite_tests.log) ;
  - test 8 (Wireshark, ports 1883 et 8883) : [à compléter quand fait].


  ## Mise à jour : tests de sécurité sous Windows (14 et 18 décembre 2026)
- Usage : security_tests.sh écrit par l'IA ; après mes essais, l'IA a corrigé les tests 3, 4 et 5
  (écoute sans -C 1, recherche d'un message marqueur, test 4 fondé sur la non-livraison du message).
- Fichiers concernés : tools/security_tests.sh, tools/README.md
- Ce que j'ai vérifié moi-même :
  - tests 1 à 7 : 7 réussis sur 7 le 2026-12-14 à 05:07 (journal docs/resultats/securite_tests.log) ;
  - le 14 décembre à 08:23, les tests 4 et 5 ont échoué : test 4 avec Subscribed (mid: 1): 0, test 5 « rien reçu » ;
  - j'ai lancé les commandes à la main : edge30 reçoit un SUBACK 0 mais aucun message, fog30 reçoit bien les messages de l'émulateur ;
  - cause du test 5 : l'émulateur tournait en parallèle et le script s'arrêtait au premier message reçu (-C 1) ;
  - j'ai remplacé le script par la version corrigée et relancé les tests : résultat [7 sur 7 , réussi].
- Limites : la différence de code entre 05:07 (128) et 08:23 (0) pour le même broker n'est pas expliquée ;
  ce qui est prouvé est que le message n'est pas délivré à edge30.