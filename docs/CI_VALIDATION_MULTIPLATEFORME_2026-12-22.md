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
