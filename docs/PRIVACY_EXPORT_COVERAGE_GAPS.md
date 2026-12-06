# Export personnel — couverture et lacunes confirmées

Date : 2026-12-05  
Branche : `feature/privacy-account-rights`

## Portée actuelle vérifiée dans le code

Le module `personal_data_export.py` produit un JSON UTF-8 pour un utilisateur authentifié et un espace `personal` ou `professional`. Il applique une allowlist fixe de tables et filtre les lignes par `user_id`; les tables autres que les préférences sont aussi filtrées par `workspace_id`. La pagination SQL est de 500 lignes.

Tables actuellement incluses :
- `sowia_conversations`
- `sowia_messages`
- `sowia_memory_items`
- `sowia_projects`
- `sowia_agents`
- `sowia_agent_memory_items`
- `sowia_agent_conversations`
- `sowia_agent_messages`
- `sowia_growth_leads`
- `sowia_user_preferences` (filtre propriétaire, sans filtre workspace)

Le module inclut également les PDF privés listés dans le bucket `sowia-files` sous le préfixe du propriétaire et l'espace sélectionné. Les limites actuelles sont 10 Mo par document et 50 Mo cumulés ; au-delà de 1 000 objets dans un préfixe ou de 50 Mo cumulés, l'export échoue plutôt que de produire silencieusement un export incomplet.

Le profil exporté se limite à l'identifiant et à l'adresse e-mail fournis par la session authentifiée. Les mots de passe, jetons, secrets, identifiants de paiement et données tierces sont explicitement exclus.

## Couverture non démontrée / lacunes

L'export n'est pas encore un export complet de toutes les données personnelles SOW IA. Les catégories suivantes ne figurent pas dans l'allowlist actuelle et doivent être cartographiées avant ajout :
- profil étendu, paramètres et préférences non linguistiques ;
- SOW IA GLOBAL : profils, connexions, messages privés, notifications, projets collaboratifs, membres, contributions, jalons, observations, alertes, analyses et audits ;
- Business Club : profils, demandes, réunions, notifications, opportunités et événements ;
- Night Exchange : offres, ordres, positions, portefeuilles, classes d'actions, transactions, propositions, missions et événements ;
- abonnements, droits d'accès, paiements et historique transactionnel personnel ;
- événements d'utilisation, statistiques, journaux de sécurité et journaux pertinents ;
- métadonnées et fichiers éventuels non PDF, si de tels traitements existent.

Cette liste est une liste de vérification issue de l'inventaire de schéma déjà réalisé ; elle ne signifie pas que chaque catégorie contient nécessairement des données personnelles pour chaque utilisateur. Les données d'autres membres, les éléments collaboratifs et les écritures financières immuables ne doivent pas être exportés sans règles de minimisation et de séparation des tiers.

## Tests automatisés

Le workflow GitHub Actions `47573438532` a exécuté avec succès les 4 tests existants de `tests/test_personal_data_export.py` :
- export limité au propriétaire et à l'espace ;
- rejet d'une identité absente ;
- rejet d'un espace inconnu ;
- sérialisation JSON UTF-8.

Les tests vérifient les filtres `user_id` et `workspace_id`, la récupération du PDF privé et les exclusions sensibles.

Run : https://github.com/1826Sow/Sowia/actions/runs/47573438532

## Prochaine étape sûre

Ne pas élargir automatiquement l'allowlist. Pour chaque catégorie supplémentaire, établir d'abord les colonnes, l'identité propriétaire, le périmètre workspace, les relations multi-utilisateurs, les règles RLS, les contraintes FK et les données de tiers. Ajouter ensuite une catégorie à la fois avec tests de non-divulgation A/B et pagination.

**Limites de cette revue :** revue statique du module et tests avec faux client ; aucun enregistrement réel n'a été lu, aucun export réel n'a été généré, aucune base hébergée ni aucun stockage hébergé n'a été modifié.


## Renforcement des tests de stockage — 2026-12-05

Trois tests de non-régression supplémentaires ont été ajoutés dans `tests/test_personal_data_export.py` :
- arrêt explicite si une liste Storage atteint la limite de 1 000 objets, afin de ne pas produire un export tronqué ;
- refus d'un chemin PDF qui ne commence pas par le préfixe du compte authentifié, sans téléchargement ;
- refus d'un contenu téléchargé qui ne possède pas une signature PDF valide.

Exécution du workflow après cet ajout : `47573714356` — en attente au moment de la rédaction. Ces tests sont écrits, mais ne sont pas déclarés réussis avant la fin du run.


## Résultat des tests renforcés et transparence de l'interface

Le run GitHub Actions `47573766291` s'est terminé avec succès. Les **8 tests** de `tests/test_personal_data_export.py` ont réussi, y compris le test de pagination (501 lignes synthétiques, pages 0–499 puis 500–999), le refus d'un chemin hors propriétaire, le rejet d'un contenu non-PDF et l'arrêt au seuil de 1 000 objets Storage.

Run : https://github.com/1826Sow/Sowia/actions/runs/47573766291

L'écran Paramètres de `app.py` a également été corrigé sur la branche de revue : il annonce maintenant explicitement que l'export actuel n'est pas exhaustif et nomme les familles qui restent à intégrer (GLOBAL, Business Club, Night Exchange, abonnements/paiements et certains journaux). Le libellé précédent « export complet » en cas d'erreur a été supprimé. Aucune logique de téléchargement ou de stockage n'a été modifiée.

Ces modifications sont sur `feature/privacy-account-rights` uniquement ; aucune fusion, publication ni mise en production.


Contrôle de non-régression après correction de la copie Paramètres : le run `47573865065` a de nouveau exécuté les 8 tests d'export et tous les probes SQL isolés avec succès. Cela vérifie que la modification de texte dans `app.py` n'a pas cassé le workflow automatisé ; ce n'est pas un test de déploiement de l'interface Streamlit.

Run : https://github.com/1826Sow/Sowia/actions/runs/47573865065
