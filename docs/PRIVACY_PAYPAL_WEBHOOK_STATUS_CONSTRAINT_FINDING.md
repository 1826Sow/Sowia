# PayPal webhook — incompatibilité de statut détectée dans la migration historique

Date: 2026-12-05
Branche de revue: `feature/privacy-account-rights`

## Constat

La migration historique `supabase/migrations/202611090001_paypal_subscription_foundation.sql` (branche `feat/paypal-subscription-foundation`, PR #181) définit la contrainte de `processing_status` avec les seules valeurs :

- `received`
- `processed`
- `ignored`
- `failed`

Dans la même migration, la fonction `public.claim_sowia_paypal_webhook_event` tente pourtant d'insérer ou de mettre à jour le statut vers `processing`.

La fonction est donc incompatible avec sa propre contrainte : une première réclamation valide d'événement tente une valeur interdite et doit échouer par violation CHECK (SQLSTATE 23514).

## Contrôle des migrations ultérieures sur main

Les migrations actuelles examinées ne corrigent pas cette contrainte :

- `20261114000200_paypal_webhook_idempotency.sql` ajoute un index unique sur `event_id` et une colonne sur `sowia_subscriptions`.
- `20261114000300_paypal_webhook_processing_lease.sql` ajoute `processing_started_at`, effectue un backfill des lignes déjà en `processing`, et crée un index partiel.
- `20261116134500_remove_duplicate_paypal_webhook_event_index.sql` retire un index redondant.

Aucune de ces migrations examinées ne modifie la contrainte CHECK pour y ajouter `processing`. Le backfill qui recherche des lignes `processing` renforce le besoin de cette valeur, mais ne la rend pas autorisée.

## Vérification automatisée isolée

Un probe SQL a été ajouté :

- `tests/integration/paypal_webhook_historical_constraint_probe.sql`

Il reproduit la contrainte et la fonction issues de la migration historique, avec rôles synthétiques uniquement. Il vérifie :
1. RLS activé sur la table ;
2. absence de droits clients SELECT/INSERT ;
3. absence d'EXECUTE pour les rôles clients ;
4. EXECUTE autorisé au seul rôle serveur prévu ;
5. détection attendue de la violation CHECK lors de la première réclamation.

Workflow GitHub Actions ajouté :

- `.github/workflows/paypal-webhook-isolated-probe.yml`
- déclenchement uniquement sur push de `feature/privacy-account-rights`
- service PostgreSQL 16 éphémère ;
- aucun secret, aucune connexion Supabase, aucune clé PayPal ;
- pas de déploiement.

Run déclenché par le commit `83b9859d743608372e56751e12fff6931cb8f954` :
https://github.com/1826Sow/Sowia/actions/runs/47568949923

Au moment de la rédaction, le run est encore en cours d'initialisation du conteneur PostgreSQL. Aucun résultat de test n'est revendiqué tant que le run n'est pas terminé.

## Correction à concevoir — ne pas appliquer sans revue

La correction devra rendre le modèle de statuts cohérent. Options à comparer dans une migration additive dédiée :
- ajouter explicitement `processing` à la contrainte CHECK, avec un nom de contrainte stable et une stratégie compatible avec les environnements où la contrainte est déjà nommée différemment ;
- ou revoir la fonction et le modèle d'état pour ne jamais écrire une valeur non autorisée, tout en conservant une prise de verrou atomique et le traitement concurrent.

La première option semble cohérente avec l'intention du code et la migration de bail, mais elle ne doit pas être exécutée avant d'avoir confirmé le schéma réel de chaque environnement et testé la migration sur PostgreSQL jetable.

## Décision de sécurité

**NO-GO** pour fusionner ou déployer la migration historique ou le webhook tant que l'incompatibilité n'est pas corrigée et validée.

Aucun changement n'a été appliqué à `main`, au PR #181, à Supabase, Render, aux secrets ou aux paiements. Aucun compte, événement réel ou donnée financière n'a été consulté. L'import PDF et les fonctionnalités existantes restent inchangés.
