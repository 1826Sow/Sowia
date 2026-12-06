# SOW IA — Historique Git de la table des événements PayPal

Date: 2026-12-05
Branche de documentation: `feature/privacy-account-rights`

## Résultat de l'inspection de l'historique

L'historique GitHub accessible a été examiné pour les commits qui introduisent et durcissent le webhook PayPal.

### Ce que l'historique confirme

- Le premier commit retrouvé qui ajoute la fonction Edge `paypal-webhook` est `cc0fe06734002faacae00790cb8fcc18b2f84caf`. Le code vérifie la signature PayPal et traite les événements, mais n'inclut pas de DDL créant `sowia_paypal_webhook_events`.
- Le commit `932a2887507400bb07fb308ac392a2e48f7b3260` ajoute une migration d'idempotence. Cette migration ajoute un champ à `sowia_subscriptions` et crée un index unique sur `sowia_paypal_webhook_events(event_id)`; elle ne crée pas la table.
- Le commit `86a932b3450cb7bded16e4ea1bb241c0be00015f` ajoute le bail de traitement `processing_started_at` et met à jour les événements déjà en cours. Il suppose donc que la table et le champ `processing_status` existent déjà.
- Le commit `6136bbc0bd269630147a7cd826500ce35f827782` supprime un index redondant sur cette table; il ne fournit pas son DDL initial.

### Conclusion technique

Dans l'historique et les migrations examinés, la fonction et les migrations ultérieures supposent l'existence de `sowia_paypal_webhook_events`, mais sa migration de création initiale n'a pas été retrouvée.

Cela peut signifier que la table a été créée manuellement dans un projet Supabase, par un script SQL non versionné, ou dans un artefact historique non présent dans les références inspectées. Ce sont des hypothèses, pas des faits établis.

Il serait dangereux de reconstruire son schéma à partir des seuls appels REST de la fonction : les colonnes, types, contraintes, index, politiques RLS, privilèges et règles de rétention doivent être connus avant tout test de suppression de compte.

## Prochaine source à vérifier

Pour lever le blocage, il faut obtenir une source faisant autorité :
1. un export de schéma sans données depuis un projet local/disposable connu ;
2. un ancien fichier SQL ou une sauvegarde de schéma conservée dans les artefacts du projet ;
3. ou un historique Supabase vérifiable montrant le SQL initial.

Ne pas demander ni utiliser une clé service_role. Ne pas interroger les lignes de production. Si un schéma est extrait d'un environnement, il doit être expurgé de toute donnée et tout secret.

## Sécurité

- Aucun déploiement, migration, SQL DDL/DML ou modification Supabase effectué.
- Aucun paiement, abonnement ou événement PayPal consulté.
- Aucun secret lu.
- Aucune modification du code applicatif.
- Branche `main`, Render, paramètres de production et import PDF inchangés.
