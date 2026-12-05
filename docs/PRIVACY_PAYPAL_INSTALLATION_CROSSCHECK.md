# SOW IA — Contrôle croisé du parcours d'installation PayPal

Date: 2026-12-05
Référence: branche `feature/privacy-account-rights`

## Vérifications complémentaires

Les fichiers suivants ont été comparés :

- `supabase/schema.sql`
- `supabase_schema.sql`
- `supabase/FINALISATION_SOWIA.sql`
- `supabase/migrations/20261109000200_sowia_paypal_catalog.sql`
- `supabase/migrations/20261114000200_paypal_webhook_idempotency.sql`
- `supabase/migrations/20261114000300_paypal_webhook_processing_lease.sql`
- `docs/PAYPAL_SUBSCRIPTIONS_SETUP.md`
- `docs/PAYPAL_LIVE_ACTIVATION.md`
- `supabase/functions/paypal-webhook/index.ts`

## Résultats

### Entitlements

`supabase/schema.sql` contient bien une définition initiale de `public.sowia_entitlements`. Elle comprend notamment une clé primaire `user_id` liée à `auth.users` avec `ON DELETE CASCADE`, le statut, le fournisseur PayPal, l'identifiant de commande, le montant, la devise et la date de mise à jour. RLS est activé et une politique autorise uniquement la lecture de sa propre ligne par un utilisateur authentifié.

Cela confirme l'existence d'une définition versionnée dans le dépôt. Cela ne prouve pas qu'elle est déployée dans un projet Supabase donné.

### Webhook events

Aucun des fichiers SQL d'installation, de schéma global et de migrations examinés ne crée `public.sowia_paypal_webhook_events`.

Les migrations `20261114000200` et `20261114000300` l'utilisent comme table préexistante. La fonction Edge l'utilise également pour insérer un événement puis lire/modifier `processing_status`, `processing_started_at` et `processed_at`.

### Incohérence de documentation à résoudre

`docs/PAYPAL_SUBSCRIPTIONS_SETUP.md` demande d'appliquer la migration du catalogue PayPal puis de déployer le webhook. La migration du catalogue crée `sowia_paypal_catalog`, mais pas `sowia_paypal_webhook_events`.

Ainsi, l'ordre de mise en service documenté ne suffit pas, à lui seul, à démontrer que la table d'événements requise est créée. Il ne faut pas utiliser cette procédure comme preuve que le schéma du webhook est complet.

## Décision de sécurité

- Ne pas créer une table approximative à partir des seuls champs observés dans la fonction.
- Ne pas appliquer les migrations PayPal à un projet Supabase pour tenter de combler la lacune.
- Ne pas déployer ni redéployer la fonction.
- Obtenir le DDL faisant autorité depuis un historique SQL externe au dépôt, un export de schéma vérifié et expurgé, ou une source de sauvegarde contrôlée.
- Une fois le DDL retrouvé, vérifier PK/UNIQUE, types, nullabilité, contraintes, RLS, privilèges et rétention avant de concevoir les tests.

## État d'exécution

Inspection du code et des documents uniquement. Aucun SQL exécuté, aucun appel de paiement, aucun accès aux secrets, aucune modification Supabase, aucune publication ou fusion. La branche `main`, Render, les paramètres de production et le correctif PDF restent inchangés.
