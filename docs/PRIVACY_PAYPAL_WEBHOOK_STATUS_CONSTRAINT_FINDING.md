# PayPal webhook — correction du premier diagnostic sur la contrainte de statut

Date: 2026-12-05
Branche de revue: `feature/privacy-account-rights`

## Correction importante

Le premier probe SQL avait reproduit la définition initiale de la table `sowia_paypal_webhook_events`, mais avait omis la suite de la migration historique `supabase/migrations/202611090001_paypal_subscription_foundation.sql` (branche `feat/paypal-subscription-foundation`, PR #181).

Or cette même migration remplace ensuite la contrainte CHECK et inclut explicitement `processing` :

```sql
check (processing_status in ('received', 'processing', 'processed', 'ignored', 'failed'))
```

La fonction `claim_sowia_paypal_webhook_event` qui écrit `processing` est donc cohérente avec la migration complète. Le premier probe avait une fixture incomplète et son diagnostic de violation CHECK était erroné.

## Action corrective sur la branche de revue

Le fichier `tests/integration/paypal_webhook_historical_constraint_probe.sql` a été corrigé pour reproduire l'ordre complet pertinent :
1. création initiale de la table avec le CHECK initial ;
2. remplacement de la contrainte par la version qui autorise `processing` ;
3. création de la fonction de claim et configuration des privilèges ;
4. vérification de la première réclamation, du doublon pendant traitement, de la reprise après statut `failed` et du statut terminal `processed`.

Le nouveau test a été exécuté avec succès dans un PostgreSQL 16 éphémère via le workflow :
https://github.com/1826Sow/Sowia/actions/workflows/paypal-webhook-isolated-probe.yml

Run corrigé : https://github.com/1826Sow/Sowia/actions/runs/47569169492 (conclusion `success`). Il vérifie la première réclamation, le refus du doublon pendant traitement, la reprise après `failed` et le refus de retraiter un événement `processed`. Le précédent run, qui reproduisait la fixture incomplète, est conservé comme trace historique mais ne doit pas être interprété comme un défaut de la migration complète.

## Ce qui reste à examiner

- Le statut exact de PR #181 : elle est ouverte et non fusionnée selon la vérification précédente.
- La migration de fondation n'est pas présente dans l'historique de migrations du projet SOWIA - TEST inspecté.
- Le schéma déployé en production n'a pas été vérifié.
- Le code actuel de `supabase/functions/paypal-webhook/index.ts` sur `main` a été inspecté : il n'appelle pas `claim_sowia_paypal_webhook_event`. Il gère l'idempotence directement via l'API REST Supabase : INSERT avec `resolution=ignore-duplicates`, puis PATCH conditionnel atomique pour réclamer un événement `received` ou un événement `processing` dont le bail dépasse 10 minutes. Il lit `processing_status` pour traiter les doublons déjà `processed`. Le RPC de la PR #181 n'est donc pas le chemin de réclamation utilisé par ce fichier Edge Function.
- La fonction historique utilise `SECURITY DEFINER SET search_path = public`. Ce point mérite une revue de durcissement distincte, sans supposer qu'il s'agit d'une vulnérabilité exploitable.
- Le probe synthétique ciblé est passé : https://github.com/1826Sow/Sowia/actions/runs/47569169492. Les tests de concurrence réelle multi-session, de bail de traitement, de reprise après crash et de rétention restent à exécuter.

## Décision de sécurité

Aucune conclusion de défaut CHECK n'est retenue contre la migration complète. **NO-GO maintenu** pour toute fusion ou migration tant que la cohérence entre la branche PR, le code Edge Function et les schémas déployés n'est pas établie.

Aucun changement n'a été appliqué à `main`, au PR #181, à Supabase, Render, aux secrets ou aux paiements. Aucun compte, événement réel ou donnée financière n'a été consulté. L'import PDF et les fonctionnalités existantes restent inchangés.
