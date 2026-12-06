# Correction — définition initiale retrouvée pour les événements PayPal

Date: 2026-12-05
Projet: SOW IA
Branche de travail documentaire: `feature/privacy-account-rights`

## Correction du constat précédent

Le constat selon lequel la définition initiale de `public.sowia_paypal_webhook_events` n'avait pas été retrouvée est désormais corrigé.

La définition a été retrouvée dans une branche GitHub historique, `feat/paypal-subscription-foundation`, au sein du PR **#181 — « Préparer le schéma aux abonnements PayPal récurrents »**.

- PR: https://github.com/1826Sow/Sowia/pull/181
- Fichier: `supabase/migrations/202611090001_paypal_subscription_foundation.sql`
- Branche source: `feat/paypal-subscription-foundation`
- Le PR est encore ouvert et non fusionné au moment de l'inspection.
- Le fichier n'est pas présent dans l'arborescence actuelle de `main`.

## DDL initial retrouvé

La migration crée la table avec :

- `event_id text primary key`
- `event_type text not null`
- `resource_id text`
- `received_at timestamptz not null default now()`
- `processed_at timestamptz`
- `processing_status text not null default 'received'`
- contrainte initiale de statut: `received`, `processed`, `ignored`, `failed`

Elle active RLS et révoque les droits de `anon` et `authenticated` sur la table.

La même migration étend `sowia_entitlements`, crée un index unique partiel sur `paypal_subscription_id`, puis ajoute une fonction `claim_sowia_paypal_webhook_event` en `SECURITY DEFINER`. L'exécution de cette fonction est révoquée à `public`, `anon` et `authenticated`, puis accordée à `service_role`.

## Correspondance avec les migrations présentes sur main

Les migrations versionnées sur `main` qui suivent utilisent cette table comme préexistante :

- `20261114000200_paypal_webhook_idempotency.sql` ajoute un index unique sur `event_id` (redondant sur le plan logique avec la clé primaire de la migration historique, à vérifier dans le contexte exact de déploiement).
- `20261114000300_paypal_webhook_processing_lease.sql` ajoute `processing_started_at`, met à jour les événements déjà en cours et crée un index partiel pour les événements en traitement.
- `20261116134500_remove_duplicate_paypal_webhook_event_index.sql` retire l'index redondant.

La structure initiale retrouvée, complétée par la migration de bail, correspond aux champs utilisés par la version actuelle du webhook dans `main`.

## Point de vigilance majeur : historique ≠ déploiement

Le PR #181 étant ouvert et non fusionné, sa migration n'est pas intégrée à `main`. La retrouver dans une branche ne prouve pas qu'elle a été exécutée dans un projet Supabase.

Le contrôle en lecture seule du projet Supabase TEST effectué précédemment n'a pas trouvé la table `sowia_paypal_webhook_events`, et l'historique des migrations de ce projet ne contient pas cette migration de fondation. Cette absence doit rester explicitement prise en compte.

Aucune conclusion n'est faite sur l'état du projet Supabase de production. Il n'a pas été inspecté dans ce travail.

## Revue de sécurité à effectuer avant tout usage

La migration historique doit être traitée comme une source de conception à examiner, pas comme une instruction à appliquer immédiatement.

Points à vérifier avant un éventuel harness PostgreSQL isolé :
1. Le rôle effectif des privilèges par défaut sur la table, en complément des révocations `anon` et `authenticated`.
2. Le choix `SECURITY DEFINER` et le `search_path = public`; envisager une configuration vide et des références pleinement qualifiées après revue de compatibilité.
3. Les permissions exactes de `service_role` et l'absence d'exécution par les rôles clients.
4. La cohérence de la contrainte de statut initiale avec les migrations ultérieures qui ajoutent `processing`.
5. L'idempotence, les événements échoués, les baux périmés et les livraisons concurrentes.
6. La rétention des reçus de webhook et leur traitement lors d'une demande de suppression de compte.

## Décision et état d'exécution

La source de la DDL initiale est retrouvée. Le blocage « DDL introuvable » est levé au niveau de la recherche Git, mais le blocage de validation/déploiement reste actif tant que la provenance de déploiement et les tests isolés ne sont pas établis.

- Aucun cherry-pick ou merge du PR #181.
- Aucun changement de `main`.
- Aucun SQL exécuté.
- Aucune migration appliquée.
- Aucun accès aux données de paiement.
- Aucun secret consulté.
- Aucun déploiement, paiement ou remboursement.
- Supabase, Render, paramètres de production et import PDF inchangés.

**Prochaine étape sûre:** vérifier les permissions et la fonction RPC de cette migration dans un PostgreSQL jetable, avec des rôles et données synthétiques uniquement, après confirmation d'un environnement réellement isolé.
