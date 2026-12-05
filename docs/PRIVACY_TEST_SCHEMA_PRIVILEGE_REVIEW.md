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


## Lecture ciblée des fonctions privilégiées accessibles à authenticated

Une lecture statique supplémentaire a porté sur les fonctions privilégiées exposées à `authenticated`. Les éléments ci-dessous décrivent les définitions observées dans TEST, sans les exécuter.

- Les fonctions de consommation de crédits/actions, d'historique d'agent, de suppression de conversation, de connexion GLOBAL, de projets GLOBAL et de transitions Night Exchange référencent `auth.uid()` dans leur logique d'identité ou d'autorisation.
- Les deux fonctions de suppression/gestion d'agent vérifient explicitement l'identité de session avant les opérations protégées ; la fonction de suppression de conversation limite les critères au propriétaire dérivé de `auth.uid()`.
- `sowia_nex_create_deal` dérive l'acteur de `auth.uid()`, vérifie l'accès Premium, vérifie que l'application initiatrice approuvée appartient à l'acteur, que la contrepartie appartient à un autre utilisateur, et applique une clé d'idempotence bornée.
- `sowia_nex_transition_deal` dérive aussi l'acteur de `auth.uid()`, verrouille le deal, vérifie la participation de l'acteur, valide les transitions et traite les répétitions par clé d'idempotence.
- `sowia_admin_set_global_id_verification` ne référence pas `auth.uid()`, mais vérifie les claims `app_metadata.role = admin` ou `app_metadata.sowia_admin = true` avant toute modification. Elle valide également le statut et exige une référence de preuve non vide pour le statut `verified`. L'ACL observé refuse EXECUTE à `anon` et autorise `authenticated` ; le contrôle de rôle repose donc sur les claims signés du JWT et doit rester réservé à une attribution serveur de `app_metadata`.
- `sowia_has_professional_access` dérive l'utilisateur de `auth.uid()`, retourne `false` sans session, vérifie l'entitlement et bloque l'accès récurrent tant que le drapeau de révocation n'est pas présent. Elle contient une instruction SQL dynamique, mais le SQL est une chaîne statique et la valeur utilisateur est transmise par paramètre lié `USING current_user_id`, pas concaténée dans le texte SQL.

### Limites de cette lecture

Cette revue ne remplace pas des tests d'autorisation avec deux utilisateurs synthétiques A/B. Elle ne confirme pas la provenance opérationnelle des claims administrateur, la configuration Auth complète, ni les droits de chaque table appelée. Le résultat de recherche catalogue précédent ne doit pas être interprété comme une preuve qu'aucune fonction ne contient de SQL dynamique : `sowia_has_professional_access` en contient une occurrence paramétrée et liée.


## Harness synthétique d'isolation RLS A/B

Un test séparé a été ajouté dans `tests/integration/rls_two_account_isolation_harness.sql` et intégré au workflow GitHub Actions exécuté sur PostgreSQL 16 éphémère.

Le scénario crée uniquement des tables `harness_*` et deux identités UUID synthétiques. Il simule `auth.uid()` à partir du paramètre de session JWT de test et vérifie :
- visibilité privée limitée au propriétaire ;
- absence de lecture des données privées de l'autre compte ;
- lecture d'un enregistrement explicitement partagé au participant ;
- impossibilité pour le participant de supprimer un enregistrement dont il n'est pas propriétaire ;
- suppression possible de sa propre donnée privée ;
- intégrité finale des lignes restantes.

**Important :** ce test valide le comportement de politiques RLS synthétiques, pas les politiques réelles de SOW IA. Les policies exactes du schéma TEST doivent encore être exercées avec deux utilisateurs de test dédiés et des appels PostgREST authentifiés. Aucune identité ni donnée réelle n'a été créée ou utilisée.

### Historique de vérification

- Premier essai du nouveau test : échec avant l'exécution des assertions, car le probe PayPal précédent avait déjà créé les rôles PostgreSQL `anon` et `authenticated` dans le même conteneur. Ce n'était pas un échec de sécurité RLS.
- Correctif appliqué : le harness crée désormais ces rôles uniquement s'ils n'existent pas déjà.
- Nouvelle exécution après correctif : GitHub Actions run `47570951325`, statut en cours au moment de la rédaction. Résultat final à confirmer avant de considérer le test réussi.
- Les étapes précédentes de ce workflow (cycle PayPal synthétique et 20 revendications concurrentes) avaient réussi avant l'échec de démarrage du harness RLS.

Aucune modification de code applicatif, de migration Supabase, de politique RLS hébergée ou de données de production.


### Correction du scénario de visibilité partagée

La première exécution après correction du bootstrap a atteint les assertions RLS et a échoué sur un défaut du jeu de données synthétique : l'enregistrement déclaré « non lié à B » appartenait en réalité à B, ce qui rendait sa visibilité correcte selon la policy propriétaire-ou-participant. Ce n'était pas une anomalie du moteur RLS.

Le fixture a été corrigé : la troisième ligne partagée appartient désormais au compte fictif C et est destinée à C uniquement. B ne doit donc pas la voir. Le scénario A/B/C reste entièrement synthétique.

Nouvelle exécution déclenchée par le commit `82bdb69b648145649c9ec06440b4fcc83e64fd3c` : **réussie** (GitHub Actions run `47571108260`). Les étapes du workflow, y compris le harness A/B, les 20 revendications concurrentes et le probe SECURITY DEFINER, sont toutes terminées avec succès.


### Résultat final du contrôle combiné

Le workflow GitHub Actions `47571108260` est terminé avec la conclusion `success`. Les étapes suivantes ont toutes réussi dans le conteneur PostgreSQL 16 éphémère :

- reproduction du cycle de vie historique PayPal et de la contrainte de statut ;
- 20 sessions PostgreSQL concurrentes : un seul gagnant pour la revendication d'un événement synthétique ;
- harness RLS synthétique A/B/C : cloisonnement des lignes privées, visibilité d'un partage autorisé, refus de suppression par un participant non propriétaire et suppression de sa propre ligne ;
- probe de durcissement SECURITY DEFINER : `search_path` vide, références qualifiées, EXECUTE limité et comportement idempotent.

Ce succès valide les fixtures synthétiques et le fonctionnement du harness. Il ne valide pas les politiques réelles SOW IA via PostgREST et ne constitue pas un test de production. Les tests A/B sur le schéma hébergé TEST restent à planifier avec deux comptes jetables dédiés et une authentification contrôlée.


## Alertes Supabase Security Advisor — analyse ciblée

Le contrôle Supabase Security Issues du projet TEST a retourné un rapport complet avec les éléments suivants. Les constats ci-dessous ont été vérifiés dans les catalogues ; aucun correctif n'a été appliqué.

### 1. Vue `sowia_global_profiles_public` — alerte critique générique SECURITY DEFINER

Propriétés observées :
- `security_barrier=true` ;
- `security_invoker=false` (la vue s'exécute avec les privilèges de son propriétaire `postgres`) ;
- SELECT accordé à `authenticated`, pas à `anon` ;
- la vue ne projette que `public_id`, `display_name`, `app_name`, `organization`, `country`, `languages`, `website`, `short_description`, `verification_status`, `professional_sectors`, `specialties` ;
- filtre : `is_published = true` et `verification_status <> 'suspended'`.

La table source `sowia_global_profiles` a RLS activé et non forcé. Ses politiques observées autorisent la lecture de la table aux propriétaires de leur profil et aux administrateurs (claims `app_metadata`). La vue, en tant que vue SECURITY DEFINER, contourne ces politiques pour exposer le sous-ensemble public filtré aux utilisateurs authentifiés.

**Évaluation :** le lint critique correspond à un vrai contournement de RLS au niveau de la vue, mais le but apparent est un annuaire GLOBAL de profils explicitement publiés. Le risque ne peut donc pas être qualifié de fuite avérée à partir du seul lint : les colonnes exposées sont un ensemble public limité, la vue exclut les profils non publiés et suspendus, et aucun SELECT anonyme n'est accordé. Il reste toutefois essentiel de confirmer que chaque colonne projetée est bien destinée à être publique et que les champs descriptifs ne contiennent pas de données confidentielles. Une bascule aveugle vers `security_invoker=true` risque de casser l'annuaire, car les politiques RLS de la table source ne donnent pas aux autres membres accès aux profils d'autrui. Ne pas modifier sans concevoir et tester une alternative qui préserve le besoin métier sans exposer la table source.

Documentation Supabase signalée par le conseiller : https://supabase.com/docs/guides/database/database-linter?lint=0010_security_definer_view

### 2. Fonction trigger `sowia_project_audit_insert()` — ACL PUBLIC

Constats :
- fonction `RETURNS trigger`, `SECURITY DEFINER`, propriétaire `postgres`, `search_path = ''` ;
- ACL actuelle : EXECUTE accordé à `PUBLIC` et `service_role` ;
- attachée uniquement à trois triggers : INSERT sur les contributions, INSERT sur les jalons, UPDATE du statut des jalons ;
- `anon` n'a aucun droit d'écriture sur les tables source ; les policies d'insertion sont réservées à `authenticated` et vérifient l'identité via `auth.uid()` ainsi que l'appartenance/capacité de contribution.

**Évaluation :** l'ACL PUBLIC est un droit trop large pour une fonction privilégiée et déclenche un avertissement Supabase. Comme la fonction est une fonction trigger, un appel RPC direct ne peut pas l'exécuter comme une fonction ordinaire ; toutefois, il est préférable de supprimer l'EXECUTE inutile à PUBLIC/anon/authenticated et de garder le droit serveur requis. La révocation du droit EXECUTE n'empêche normalement pas les triggers déjà créés de déclencher leur fonction : PostgreSQL vérifie le privilège au moment de la création du trigger, pas à chaque événement. Ce point fait l'objet d'un probe synthétique CI avant toute proposition de migration.

Documentation Supabase signalée : https://supabase.com/docs/guides/database/database-linter?lint=0028_anon_security_definer_function_executable

### 3. Protection contre les mots de passe compromis désactivée

Le conseiller Auth indique que la vérification des mots de passe compromis via HaveIBeenPwned est désactivée. C'est un durcissement recommandé, mais l'activation doit être planifiée avec une vérification des versions Auth, des règles de mot de passe, du parcours de réinitialisation et des effets sur les connexions existantes. Aucune configuration Auth n'a été changée.

Documentation Supabase : https://supabase.com/docs/guides/auth/password-security#password-strength-and-leaked-password-protection

### 4. Fonctions SECURITY DEFINER exécutables par authenticated

Le conseiller signale 21 fonctions accessibles à `authenticated`. Ce constat est informatif, pas une vulnérabilité en soi : plusieurs RPC sont précisément des opérations applicatives destinées à l'utilisateur connecté. Elles doivent néanmoins conserver les contrôles d'identité `auth.uid()`, les contrôles de rôle/entitlement, les validations de paramètres, les références qualifiées et un `search_path` sûr. Les fonctions administratives et les fonctions serveur-only doivent être distinguées des RPC utilisateur ; ne pas révoquer en bloc, car cela casserait des fonctionnalités.

## Nouveau test synthétique de durcissement ACL des triggers

Ajout de `tests/integration/trigger_function_acl_isolation_probe.sql` et d'une étape correspondante dans le workflow CI isolé. Le test crée une fonction trigger SECURITY DEFINER synthétique, accorde d'abord EXECUTE à PUBLIC, crée le trigger, révoque EXECUTE à PUBLIC/anon/authenticated, conserve le droit service_role, puis vérifie que le trigger continue de s'exécuter sur INSERT.

Résultat attendu : confirmer en PostgreSQL 16 éphémère que la révocation d'EXECUTE ne casse pas le déclenchement du trigger. Le résultat réel doit être vérifié dans GitHub Actions avant d'envisager une migration.

## Mesures de protection

- Aucun changement sur le projet Supabase TEST ou production.
- Aucun changement de vue, fonction, ACL, policy RLS, Auth ou mot de passe.
- Aucun compte de test ni donnée métier créé.
- Aucune migration appliquée.
- La correction éventuelle sera proposée comme migration additive distincte, après validation du probe et revue des dépendances.


### Résultat du probe ACL des fonctions trigger

Le workflow combiné GitHub Actions `47571447954` est terminé avec la conclusion `success`. L'étape `Run trigger function ACL isolation probe` a réussi, de même que les étapes précédentes du workflow (cycle PayPal synthétique, 20 revendications concurrentes, isolation RLS A/B/C et durcissement SECURITY DEFINER).

Cela confirme dans PostgreSQL 16 éphémère que la révocation de EXECUTE à PUBLIC/anon/authenticated n'empêche pas un trigger déjà créé d'exécuter sa fonction. Ce résultat autorise à préparer une migration de durcissement candidate pour revue, mais **n'autorise pas son application** sur Supabase TEST ou production. Il faudra encore vérifier le DDL exact, l'ACL actuelle dans l'environnement cible, l'absence de dépendances d'appel direct et les éventuels impacts PostgREST.


## Migration candidate — ACL du trigger d'audit GLOBAL

La source de création de `sowia_project_audit_insert()` a été retrouvée dans `supabase_global_collaboration.sql`. Elle crée une fonction `SECURITY DEFINER` avec `search_path = ''`, utilisée uniquement par les trois triggers répertoriés plus haut. La fonction écrit dans `sowia_global_project_audit` et enregistre `auth.uid()` comme acteur.

Une migration additive candidate a été ajoutée à la branche de revue :
- `supabase/migrations/20261205000100_restrict_sowia_project_audit_trigger_execute.sql`
- instruction unique : `REVOKE ALL ... FROM PUBLIC, anon, authenticated`
- elle préserve le propriétaire `postgres`, les triggers déjà créés et le droit `EXECUTE` existant de `service_role`.
- la même révocation a été ajoutée à la fin de `supabase_global_collaboration.sql`, après la création des trois triggers, pour aligner le script de configuration initiale.

Le probe CI `tests/integration/trigger_function_acl_isolation_probe.sql` exécute **la migration candidate exacte** contre une fonction trigger synthétique, vérifie la suppression des droits directs pour `anon` et `authenticated`, la conservation de `service_role`, puis vérifie que le trigger continue d'écrire son événement d'audit.

**Résultat :** workflow GitHub Actions `47571768308` terminé avec `success` ; les cinq étapes de contrôle, dont le probe de migration exact, ont réussi. Voir https://github.com/1826Sow/Sowia/actions/runs/47571768308.

**Statut :** migration préparée sur la branche isolée uniquement. Elle n'a pas été appliquée au projet Supabase TEST ni à la production.

## Complément d'analyse — vue de l'annuaire GLOBAL

Le DDL source a été retrouvé dans `supabase_global_directory.sql`. Il définit explicitement la vue comme un annuaire à champs publics autorisés, avec commentaire SQL indiquant qu'aucun identifiant de compte, moyen de contact ou justificatif de vérification n'est exposé.

La définition réellement déployée dans TEST correspond à cette intention :
- champs exposés : `public_id`, `display_name`, `app_name`, `organization`, `country`, `languages`, `website`, `short_description`, `verification_status`, `professional_sectors`, `specialties` ;
- filtre obligatoire : `is_published = true` et `verification_status <> 'suspended'` ;
- `security_barrier=true`, `security_invoker=false`, propriétaire `postgres` ;
- SELECT autorisé à `authenticated`, non à `anon`.

Le code Python `sowia_global_directory.py` normalise les mêmes champs et exclut les profils non publiés ou suspendus. Le mode SECURITY DEFINER est donc intentionnel pour permettre aux utilisateurs authentifiés de consulter des profils d'autres membres alors que la table source est protégée par RLS propriétaire. Le simple passage à `security_invoker=true` risquerait de casser la fonction annuaire. Aucun élément observé ne prouve une fuite de champs privés : le linter relève le mode de sécurité, tandis que le DDL et son commentaire documentent une projection publique limitée. La revue métier doit néanmoins confirmer que les membres comprennent que la publication rend ces champs visibles aux autres utilisateurs authentifiés.


## Nouveau probe — interaction FK ON DELETE SET NULL / audit append-only

L'inventaire du schéma TEST avait révélé une relation de type `ON DELETE SET NULL` vers `sowia_nex_deal_events.actor_user_id`, alors que la table d'événements possède un trigger qui rejette UPDATE et DELETE avec SQLSTATE `42501`.

Un test isolé a été ajouté :
- `tests/integration/immutable_event_fk_set_null_probe.sql`
- parent utilisateur et événement d'audit synthétiques ;
- FK `ON DELETE SET NULL` ;
- trigger append-only synthétique qui refuse toute modification ;
- tentative de suppression du parent dans un sous-bloc transactionnel ;
- assertions que la suppression est bloquée et que les deux lignes restent intactes.

Le test est ajouté au workflow PostgreSQL éphémère. **Résultat :** run GitHub Actions `47571891236` terminé avec `success`, y compris l'étape `Run immutable audit FK SET NULL interaction probe`. Voir https://github.com/1826Sow/Sowia/actions/runs/47571891236. Le test confirme que le trigger append-only bloque l'action FK `SET NULL` et que parent et événement restent intacts dans la transaction. Ce résultat valide le mécanisme synthétique, pas une tentative de suppression dans le projet TEST.


### Conséquence pour la conception de suppression de compte

Le catalogue du projet TEST confirme la combinaison exacte : `sowia_nex_deal_events.actor_user_id` référence `auth.users(id)` avec `ON DELETE SET NULL`, tandis que `sowia_nex_reject_event_mutation()` bloque UPDATE et DELETE sur la table d'événements avec SQLSTATE `42501`.

Le probe synthétique réussi démontre pourquoi une suppression Auth standard peut échouer sur cette relation : le mécanisme FK tente de mettre à NULL la référence de l'acteur, ce qui déclenche le garde append-only. Ne pas désactiver le trigger ni contourner la contrainte. La conception de fermeture doit prévoir une conservation contrôlée de l'identité pseudonymisée ou une stratégie d'audit séparée, après analyse juridique et revue de l'intégrité de la piste d'audit. Aucun changement de schéma n'est autorisé par ce résultat.
