# SOW IA — Revue en lecture seule des privilèges du schéma TEST

Date: 2026-12-05
Projet inspecté: `SOWIA - TEST` (région `eu-west-1`, PostgreSQL 17.11)
Nature: requêtes de catalogue PostgreSQL uniquement.

## Périmètre et méthode

Le projet a été vérifié comme `ACTIVE_HEALTHY` avant lecture. Les requêtes n'ont interrogé que les catalogues système : privilèges de schéma, existence d'objets, ACL de fonctions, paramètres de fonctions et état RLS/grants de quelques tables. Aucune ligne métier, aucun utilisateur, aucun paiement, aucun secret et aucun contenu de document n'a été lu.

Aucune instruction DDL/DML, migration, fonction applicative ou modification de configuration n'a été exécutée.

## Résultats

### Privilèges du schéma `public`

| Rôle | USAGE | CREATE |
|---|---:|---:|
| `anon` | oui | non |
| `authenticated` | oui | non |
| `service_role` | oui | non |
| `postgres` | oui | oui |

Dans ce projet TEST, les rôles applicatifs examinés ne peuvent donc pas créer d'objets dans le schéma `public`. Cela réduit le risque de substitution d'objets par ces rôles pour les fonctions utilisant un chemin de recherche non vide. Ce constat est limité à ce projet TEST et à l'état du jour de l'audit ; il ne prouve rien sur la production ni sur d'autres schémas.

### Dépendances PayPal et grand livre

Les trois objets recherchés sont absents du catalogue TEST :

- `public.sowia_paypal_webhook_events` : absent ;
- `public.claim_sowia_paypal_webhook_event(text,text,text)` : absente ;
- `public.sowia_financial_transactions` : absente.

Ce résultat confirme qu'il ne faut pas traiter les tests PostgreSQL synthétiques ou le DDL de PR #181 comme une preuve de déploiement dans TEST. Aucun objet n'a été créé pour combler cet écart.

### Fonction de suppression de conversation d'agent

La fonction `public.sowia_delete_my_agent_conversation(uuid,uuid,text)` est présente avec :

- propriétaire `postgres` ;
- `SECURITY DEFINER` ;
- `search_path = pg_catalog` ;
- EXECUTE refusé à `anon` ;
- EXECUTE accordé à `authenticated` et `service_role`.

Son corps vérifié en lecture utilise `auth.uid()` comme identité, refuse une session non authentifiée, valide les identifiants et le workspace, vérifie l'accès professionnel pour le workspace professionnel, puis limite la suppression par `conversation_id`, `agent_id`, `user_id` dérivé de la session et `workspace_id`. Les tables sont qualifiées en `public.`; la fonction d'accès professionnel est appelée explicitement en `public.`.

Ce motif est cohérent avec une RPC propriétaire et limitée à l'utilisateur authentifié. Cela ne remplace pas des tests fonctionnels à deux comptes, et n'établit pas à lui seul la sécurité de toutes les fonctions ou tables.

Les fonctions `sowia_delete_my_conversation` et `claim_sowia_paypal_webhook_event` n'ont pas été retournées par la recherche exacte sur ce projet TEST.

### RLS sur les tables Night Exchange examinées

- `sowia_nex_deal_events` : RLS activé, non forcé ; SELECT refusé à `anon`, accordé à `authenticated` et `service_role`.
- `sowia_nex_ledger` : RLS activé, non forcé ; SELECT refusé à `anon`, accordé à `authenticated` et `service_role`.

Ces droits de table ne remplacent pas l'évaluation des politiques RLS par rôle et par ligne. Le contrôle précédent des politiques et des contraintes reste nécessaire ; aucune modification n'a été faite.

## Décisions et limites

1. Ne pas appliquer PR #181 ni les migrations PayPal à ce projet TEST dans le cadre de cet audit.
2. Ne pas conclure que les tables PayPal ou financières sont déployées : elles sont absentes du catalogue TEST examiné.
3. Ne pas déduire la configuration de production à partir de TEST.
4. Avant toute évolution d'une fonction `SECURITY DEFINER`, vérifier son propriétaire, son `search_path`, les privilèges d'exécution, les privilèges de schéma et les références d'objets dans chaque environnement cible.
5. Les tests à deux comptes, les tests de bout en bout PostgREST et l'inventaire complet des fonctions privilégiées restent à faire.

## Garantie de non-régression

- Aucun changement dans Supabase TEST ou production.
- Aucun SQL DDL/DML, aucune migration, aucun appel de fonction applicative.
- Aucun accès aux secrets ou clés.
- Aucun accès à la production.
- Aucun changement de `main`, Render, PayPal ou aux fonctionnalités de l'application.
- L'import PDF et les paramètres de déploiement restent intacts.


## Inventaire complémentaire des fonctions SECURITY DEFINER

Un inventaire du catalogue `pg_proc` a recensé 25 fonctions `SECURITY DEFINER` dans le schéma `public` du projet TEST :

- propriétaire `postgres` pour les 25 fonctions ;
- 23 ont `search_path = ''` ;
- 2 ont `search_path = pg_catalog` ;
- aucune n'a été trouvée avec `anon` autorisé, sauf la fonction trigger décrite ci-dessous ;
- les fonctions métier accessibles à `authenticated` ont un droit EXECUTE explicitement observé ; les fonctions internes réservées au serveur sont limitées à `service_role`.

### Exception de catalogue : `sowia_project_audit_insert()`

Cette fonction trigger présente un ACL qui indique EXECUTE pour PUBLIC (donc aussi `anon`). L'inspection de sa définition et de ses attaches a cependant établi :

- elle est déclarée `RETURNS trigger` et ne peut pas être invoquée comme une fonction ordinaire ;
- elle est attachée uniquement à des triggers `AFTER INSERT` ou `AFTER UPDATE OF status` sur `sowia_global_project_contributions` et `sowia_global_project_milestones` ;
- elle utilise `SECURITY DEFINER SET search_path = ''` et qualifie sa table cible en `public.` ;
- `anon` ne possède aucun droit INSERT ou UPDATE sur ces deux tables ;
- RLS est activé ; les policies INSERT sont réservées à `authenticated` et exigent que `contributor_id` ou `created_by` corresponde à `auth.uid()`, ainsi que `sowia_project_can_contribute(project_id)`.

**Évaluation :** le droit EXECUTE hérité de PUBLIC est un point d'hygiène ACL à examiner, mais les éléments lus ne démontrent pas un chemin d'appel direct depuis `anon` ni une vulnérabilité exploitable. Ne pas le qualifier de faille. Une révocation explicite de EXECUTE à PUBLIC peut être envisagée dans une migration séparée, après vérification des dépendances de triggers et des privilèges dans chaque environnement ; aucune modification n'a été appliquée.

### Interprétation

La majorité des fonctions privilégiées observées utilisent un chemin de recherche vide, ce qui est une configuration de durcissement favorable. Les fonctions qui utilisent `pg_catalog` doivent être relues individuellement pour confirmer que tous les objets applicatifs sont qualifiés, comme cela a été fait pour `sowia_delete_my_agent_conversation`.

Cet inventaire ne constitue pas un audit complet des corps des 25 fonctions, des privilèges de chaque table appelée, ni des environnements de production. Il s'agit d'une revue de catalogue et de quelques définitions ciblées.
