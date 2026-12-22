# SOW IA — relevé CI et sécurité multiplateforme (22 décembre 2026)

## Périmètre du relevé

Ce relevé concerne uniquement la branche `feature/multiplatform-distribution-foundation-2026-12-22` et les exécutions GitHub Actions déclenchées par la PR #584. Il ne constitue ni une validation de production ni un test sur appareils.

## Résultats CI observés

| Contrôle | Résultat observé | Portée |
|---|---|---|
| Tests PostgreSQL RLS synthétiques à deux comptes | Réussi | Le harnais isolé a terminé avec succès ; cela ne prouve pas l'isolation sur le projet Supabase de production. |
| Contrôle qualité Python | Échec | `pip-audit` a détecté CVE-2026-137940 sur Pillow 13.0.0. Les étapes suivantes ont été ignorées. |
| Vérification navigateur de la page déployée | En cours lors de la consultation | Aucun résultat final ne doit être annoncé avant la fin du workflow. |
| Tests Supabase réels avec deux comptes | Ignorés sur cette PR | Les secrets de comptes réels ne sont pas exposés au code de pull request. |

## Dépendance Pillow

L'audit identifie CVE-2026-137940 : les versions de Pillow antérieures à 13.1.0 sont concernées par un débordement entier dans les opérateurs ImageMath de division et modulo en mode entier. Le scénario décrit nécessite une image TIFF construite spécialement et un appel à ces opérateurs.

Au 22 décembre 2026, la version 13.1.0 est annoncée comme non publiée ; la feuille de route publique de Pillow prévoit sa sortie le 2 janvier 2027. Il ne faut donc pas remplacer arbitrairement le verrou par une version inexistante ni rétrograder vers une version antérieure qui comporte d'autres correctifs de sécurité.

Une recherche de code dans le dépôt n'a pas trouvé d'utilisation de `PIL.ImageMath`. Cette observation ne suffit pas à clore le risque : les flux d'import et les dépendances transitives doivent être revus, et l'audit doit être relancé dès qu'une version corrigée est disponible.

**Décision :** conserver le contrôle bloquant, ne pas ignorer la CVE dans la CI, ne pas modifier la dépendance de production à l'aveugle. Traiter ce point comme un blocage de livraison avant toute publication multiplateforme.

## Conséquences pour la livraison multiplateforme

- Aucun installateur Windows, macOS ou Linux n'est produit par cette étape.
- La compatibilité iPadOS/PWA n'est pas encore confirmée.
- Android `com.sowkeys.sowia`, son certificat de signature, sa fiche Google Play et la production restent hors périmètre des modifications.
- Les prochaines étapes restent : valider les parcours OAuth/PKCE et fichiers, établir les contrats serveur réellement déployés, puis construire et tester les paquets par système.

## Références techniques

- CVE-2026-137940 : https://security-tracker.debian.org/tracker/CVE-2026-137940
- Calendrier de version Pillow 13.1.0 : https://github.com/python-pillow/Pillow/issues/10276
- PR de travail : https://github.com/1826Sow/Sowia/pull/584


## Complément — vérification navigateur terminée

Le workflow navigateur a terminé en échec, mais ses diagnostics permettent de circonscrire le problème :

- La page de production Render a répondu sans erreur de navigation ni échec de requête relevé.
- Les six contrôles de langue (anglais, espagnol, chinois, allemand, arabe et français) ont réussi.
- Aucun message d'erreur console, aucune exception navigateur, aucune requête échouée et aucune réponse HTTP 4xx/5xx n'ont été relevés.
- L'assertion du formulaire français a échoué : le test attend le libellé exact « Adresse e-mail », alors que le code applicatif traduit ce champ « Votre adresse e-mail ». Le test signale aussi un seul élément `input` visible alors qu'il en attend au moins deux.
- Le test n'a pas soumis de formulaire et n'a pas vérifié une authentification réelle.

**Décision :** ne pas modifier le formulaire de production pour satisfaire un sélecteur de test potentiellement obsolète. Corriger le test pour reconnaître le libellé réel et inspecter le DOM du formulaire avant de conclure sur le nombre de champs. La vérification navigateur reste donc non validée tant que cette assertion n'est pas corrigée et rejouée.


## Mise à jour vérifiée après correction du contrôle navigateur

Dernière vérification sur le commit `f82cddb136c0bd39d1e11a665fb1b691f4e40841` :

| Contrôle | Résultat actualisé | Portée |
|---|---|---|
| Déploiement Render de préproduction | LIVE | Service gratuit `sowia-multiplatform-3pgv`, URL `https://sowia-multiplatform-3pgv.onrender.com`. Cela ne remplace pas le site de production historique. |
| Navigateur Playwright | Réussi | Le workflow `SOW IA live browser verification` a terminé avec succès sur l'URL de préproduction. Il vérifie l'écran d'accueil, les six langues et le formulaire français après ouverture du panneau. Aucun identifiant réel n'est soumis. |
| PostgreSQL RLS synthétique | Réussi | Le test isolé à deux comptes a terminé avec succès. |
| Audit des dépendances Python | Échec bloquant | `pip-audit` signale toujours CVE-2026-137940 sur Pillow 13.0.0. |
| Tests Supabase réels | Non exécutés sur la PR | Les identifiants réels ne sont pas transmis au code d'une pull request. |

## Analyse de la CVE Pillow — précision importante

Les avis publics consultés décrivent CVE-2026-137940 comme affectant Pillow jusqu'à la version 13.1.0 incluse ; ils ne permettent pas d'identifier une version corrigée publiée au moment de ce relevé. La phrase antérieure indiquant que 13.1.0 serait la version corrigée était donc inexacte : **ne pas mettre à jour vers 13.1.0 pour prétendre corriger cette CVE**. La CI reste volontairement bloquante.

Le code SOW IA utilise Pillow pour ouvrir, normaliser et convertir des images dans `image_pdf_tools.py`, mais l'inspection effectuée n'a pas trouvé d'appel à `PIL.ImageMath`. Le scénario CVE décrit dépend de l'exécution des opérateurs ImageMath de division/modulo entiers sur une image TIFF construite spécialement. L'absence d'appel identifié réduit la pertinence directe de ce scénario, mais ne remplace pas une version corrigée ni ne justifie de neutraliser l'audit.

Références : https://security-tracker.debian.org/tracker/CVE-2026-137940 et https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9

## Décision de livraison actualisée

Le socle Render et le test navigateur de préproduction sont validés. La distribution desktop et iPadOS n'est toujours pas livrée : aucune compilation ni validation sur appareil cible n'a été effectuée. La PR reste en brouillon, non fusionnée. L'application Android, sa signature et la production restent inchangées.


## Correction — statut exact de Pillow 13.1.0 (22 décembre 2026)

La consultation de l'avis officiel GitHub GHSA-rr9w-vmjp-9cg9 précise la plage affectée : Pillow **<= 13.0.0** ; la version indiquée comme corrigée est **13.1.0**. La formulation précédente qui incluait 13.1.0 dans la plage vulnérable était incorrecte.

Cependant, au moment de ce contrôle, PyPI ne publie encore que Pillow 13.0.0 et le dépôt Pillow annonce la sortie planifiée de 13.1.0 au 2 janvier 2027. La version corrigée est donc identifiée par l'avis amont, mais n'est pas encore installable depuis la distribution PyPI standard. Ne pas installer une version inexistante ou une préversion non vérifiée ; conserver le contrôle bloquant jusqu'à publication officielle et relancer les deux audits (requirements.txt et requirements.lock).

Références :
- Avis officiel Pillow : https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9
- Calendrier de sortie 13.1.0 : https://github.com/python-pillow/Pillow/issues/10276
- Version disponible sur PyPI : https://pypi.org/project/pillow/

## Résultat du contrôle responsive (commit 39d3f1e)

Le workflow navigateur 51015211721 a terminé avec succès. Les largeurs 390, 768, 1024 et 1366 px ont toutes passé les assertions de débordement horizontal et de présence du conteneur Streamlit. Ce contrôle porte sur l'affichage dans Chromium, pas sur des appareils physiques ni sur les flux complets d'authentification.

Le workflow suivant 51015219529 a échoué sur les assertions textuelles du formulaire de connexion, alors que les six langues ont été validées, que six champs étaient présents et visibles dans le DOM, et qu'aucune erreur console, exception de page, requête échouée ou réponse HTTP 4xx/5xx n'a été relevée. Le contrôle doit être corrigé pour identifier les champs par leur structure/accessibilité plutôt que par une chaîne de texte générique. Aucun changement de formulaire de production n'est justifié par cet échec de sélecteur.


## Garde de sécurité Pillow indépendante de pip-audit

Sur l'exécution qualité 51015747444, les commandes pip-audit ont bien échoué (leurs étapes sont configurées en continue-on-error pour laisser les tests s'exécuter ; leur outcome reste failure et le contrôle final bloque le job). Les 1 642 tests automatisés ont réussi, avec 4 tests ignorés ; la compilation Python a également réussi. En complément, la CI comporte désormais un contrôle de version indépendant : la contrainte directe de requirements.txt et le verrou requirements.lock doivent tous deux atteindre au moins 13.1.0. Ce contrôle reste bloquant, mais continue d'exécuter les tests et la compilation avant l'échec final. Il devra être levé uniquement après publication officielle de Pillow 13.1.0 sur PyPI, mise à jour des deux fichiers et réussite de l'audit et des tests.


## Contrôle navigateur corrigé — résultat confirmé (exécution 51015747496)

Le contrôle navigateur a terminé avec succès après remplacement du clic sur un titre Markdown statique par une inspection des champs et boutons réels du DOM.

- 4/4 largeurs validées : 390, 768, 1024 et 1366 px ; document et body conservent exactement la largeur du viewport, conteneur Streamlit visible.
- 6/6 langues validées : français, anglais, espagnol, chinois, allemand et arabe.
- Champs de connexion e-mail et mot de passe, bouton VALIDER et récupération du mot de passe détectés.
- Aucun échec de navigation, aucune erreur console/page, aucune requête échouée et aucune réponse HTTP 4xx/5xx.
- Aucun identifiant n'a été soumis ; ce test valide l'écran et les contrôles visibles, pas l'authentification de bout en bout.
