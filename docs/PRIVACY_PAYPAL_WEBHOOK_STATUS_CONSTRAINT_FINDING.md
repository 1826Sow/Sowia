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

Le fichier `tests/integration/paypal_webhook_historical_constraint_probe.sql` reproduit désormais l'ordre complet pertinent : création initiale, remplacement du CHECK, fonction de claim, privilèges et cycle de vie.

Le probe a réussi dans un PostgreSQL 16 éphémère. Le workflow GitHub Actions n'utilise aucun secret applicatif, aucune connexion Supabase et aucun service PayPal.

- Run du cycle de vie corrigé : https://github.com/1826Sow/Sowia/actions/runs/47569169492
- Run combiné le plus récent, incluant cycle de vie, bail et concurrence : https://github.com/1826Sow/Sowia/actions/runs/47569897531
- Conclusion du run combiné : `success`.

## Résultats effectivement testés

1. Première réclamation : acceptée.
2. Doublon pendant traitement : refusé.
3. Événement en échec : réessayable dans le scénario RPC historique.
4. Événement terminé : non réclamable à nouveau.
5. Bail de traitement vieux de 11 minutes : repris une fois.
6. Bail frais : non repris immédiatement.
7. Vingt sessions PostgreSQL indépendantes exécutant la mise à jour conditionnelle équivalente au PATCH PostgREST du webhook : exactement une gagnante et 19 refusées.

**Précision :** le test à 20 sessions reproduit la condition SQL atomique du PATCH utilisé par l'Edge Function actuelle ; il ne réalise pas 20 appels HTTP PostgREST ni 20 exécutions de l'Edge Function. Il valide la propriété de concurrence de la mise à jour conditionnelle dans PostgreSQL.

## Ce qui reste à examiner

- PR #181 a été vérifiée ouverte et non fusionnée ; sa migration n'est donc pas considérée comme déployée.
- La migration de fondation n'était pas présente dans l'historique de migrations du projet SOWIA - TEST inspecté.
- Le schéma déployé en production n'a pas été vérifié.
- Le code actuel de `supabase/functions/paypal-webhook/index.ts` sur `main` n'appelle pas `claim_sowia_paypal_webhook_event`. Il utilise l'API REST : INSERT avec `resolution=ignore-duplicates`, puis PATCH conditionnel pour réclamer un événement `received` ou un événement `processing` dont le bail dépasse 10 minutes.
- La fonction historique utilise `SECURITY DEFINER SET search_path = public`. Ce point mérite une revue de durcissement distincte, sans supposer qu'il s'agit d'une vulnérabilité exploitable.
- Les tests synthétiques ne valident pas encore les échanges PostgREST réels, la concurrence inter-région, le comportement sous panne réseau réelle, la reprise après crash Edge Function ou la rétention légale.

## Décision de sécurité

Aucune conclusion de défaut CHECK n'est retenue contre la migration complète. Les tests synthétiques ciblés de cycle de vie, de bail et de concurrence sont réussis. **NO-GO maintenu** pour toute fusion ou migration tant que la cohérence entre la branche PR, le code Edge Function et les schémas déployés n'est pas établie.

Aucun changement n'a été appliqué à `main`, au PR #181, à Supabase, Render, aux secrets ou aux paiements. Aucun compte, événement réel ou donnée financière n'a été consulté. L'import PDF et les fonctionnalités existantes restent inchangés.


## SECURITY DEFINER — revue de durcissement isolée

Le DDL historique de PR #181 définit la fonction de claim avec `SECURITY DEFINER SET search_path = public`. Le corps actuellement examiné qualifie explicitement les objets applicatifs avec `public.`; la fonction intégrée `length` est fournie par `pg_catalog`. Les privilèges EXECUTE sont révoqués à `public`, `anon` et `authenticated`, puis accordés à `service_role`.

Cette lecture ne démontre pas une exploitation possible. Elle identifie néanmoins un durcissement prudent : fixer un `search_path` vide et qualifier explicitement les fonctions intégrées, afin de réduire la dépendance au chemin de résolution des noms dans une fonction privilégiée.

Un probe distinct a créé une copie synthétique de la fonction, sans remplacer le DDL historique, avec `SET search_path = ''`, références applicatives qualifiées et `pg_catalog.length/now`. Le test a vérifié :
- la configuration effective `search_path=""` ;
- le caractère `SECURITY DEFINER` ;
- l'absence de droit EXECUTE pour PUBLIC, `anon` et `authenticated` ;
- le droit EXECUTE pour `service_role` ;
- la première réclamation acceptée et le doublon refusé.

Résultat : **réussi** dans le PostgreSQL 16 éphémère, run GitHub Actions : https://github.com/1826Sow/Sowia/actions/runs/47570277835.

Ce test valide une variante durcie dans un banc d'essai synthétique. Il ne prouve pas que le changement est compatible avec tous les environnements hébergés, ni qu'il a été déployé. La migration de PR #181 n'a pas été modifiée ; aucune migration n'a été appliquée à Supabase. Avant toute adoption, il faut vérifier le propriétaire réel de la fonction, les privilèges de schéma et la compatibilité avec la version déployée, puis faire relire la modification comme changement séparé.
