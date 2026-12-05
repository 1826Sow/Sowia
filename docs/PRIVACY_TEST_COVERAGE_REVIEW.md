# SOW IA — Revue de couverture des tests pour les droits utilisateurs

Date : 2026-12-05
Branche examinée : `feature/privacy-account-rights`
Nature : revue statique en lecture seule du dépôt. Aucun test réseau ni test sur Supabase n'a été exécuté pendant cette revue.

## 1. Tests existants réutilisables

| Fichier | Couverture observée | Limites |
|---|---|---|
| `tests/test_personal_data_export.py` | Export JSON, identité requise, espace valide, filtres propriétaire/espace, PDF privé synthétique et sérialisation UTF-8 | Faux client uniquement ; ne prouve pas l'exhaustivité réelle ni les permissions RLS |
| `tests/test_agent_data_rights.py` | Mémoire privée filtrée par propriétaire/agent/espace ; refus d'une ligne absente ; RPC de suppression de conversation agent | Ne couvre pas la fermeture complète du compte |
| `tests/integration/test_supabase_two_user_isolation.py` | Sessions authentifiées A/B ; isolation SELECT, refus d'usurpation INSERT, refus de suppression croisée pour messages et mémoires | Test réseau opt-in ; tables limitées ; pas de test d'effacement du compte |
| `tests/integration/test_supabase_storage_two_user_isolation.py` | PDF privé : téléchargement propriétaire, refus d'accès/dépôt/suppression par B, nettoyage par A | Test réseau opt-in ; ne valide pas encore la suppression de tous les objets d'un compte |
| `tests/integration/test_sowia_project_register_rls.py` | Isolation propriétaire du registre projets, refus d'usurpation et de modification croisée | Pas de droit DELETE ; archive la ligne synthétique |
| `tests/integration/manual_professional_gate_two_account.sql` | Contrôle d'accès Professionnel avec transaction et ROLLBACK | Vérification manuelle ; pas un test de suppression |

## 2. Contrôles de sûreté déjà présents

- Les tests réseau refusent toute URL Supabase autre que le projet dédié de test `mrbmoavotzcuzvnhfjla`.
- Ils exigent une confirmation explicite de projet de test et deux comptes distincts.
- Ils utilisent des JWT de comptes de test et une clé publique ; aucun `service_role` n'est nécessaire.
- Les redirections HTTP sont désactivées.
- Les tests RLS sont marqués ignorés lorsque les variables de test manquent.
- Les données synthétiques sont nettoyées par le propriétaire lorsque le droit DELETE existe ; les projets sans droit DELETE sont archivés.
- Le workflow `.github/workflows/tests.yml` n'expose pas les secrets de test aux événements pull_request. Le job réel RLS est réservé aux pushes de confiance sur `main` ou `security/professional-access-gate`.

## 3. Lacunes pour la fermeture complète d'un compte

Aucun mécanisme de suppression globale du compte n'a été identifié dans les fichiers examinés. Les suppressions SQL existantes ciblent une conversation ou une conversation d'agent. L'export est partiel et ne couvre pas toutes les familles inventoriées.

Les tests existants ne démontrent donc pas encore :
- qu'un inventaire de suppression ne sélectionne que les lignes du propriétaire ;
- qu'une simulation complète ne modifie aucune donnée ;
- que tous les objets Storage du compte sont identifiés, sans suivre un préfixe trop large ;
- que les contenus collaboratifs ne sont pas supprimés pour les autres membres ;
- que les FK RESTRICT et triggers financiers provoquent un arrêt contrôlé ;
- que les paiements/abonnements sont traités sans double annulation ;
- que les sessions serveur, Auth, Android et WebView sont révoquées/nettoyées ;
- que le processus est idempotent après une interruption ;
- que les erreurs partielles sont visibles et reprenables ;
- qu'un export complet est fourni avant fermeture.

## 4. Séquence de tests à ajouter, sans toucher à la production

### Phase 1 — tests unitaires sans réseau
Ajouter des tests de fonctions pures pour :
1. classifier une ligne en privée, partagée, financière ou système ;
2. vérifier qu'un plan de suppression contient toujours l'ID propriétaire attendu ;
3. refuser tout identifiant utilisateur fourni par le client qui diffère de l'identité authentifiée ;
4. refuser toute opération sur une famille non classifiée ;
5. s'assurer que les lignes financières immuables sont classées « conserver / revue », jamais « supprimer » ;
6. s'assurer que les données partagées nécessitent une règle dédiée ;
7. vérifier qu'un plan en mode simulation n'appelle aucune méthode DELETE, UPDATE, RPC destructive ou Storage remove ;
8. vérifier qu'une reprise du même identifiant de demande n'applique pas deux fois les mêmes actions.

### Phase 2 — tests Postgres isolés
Utiliser le harnais PostgreSQL/Supabase déjà présent dans `tests/integration/postgres`, si son bootstrap reproduit bien les contraintes et triggers concernés. Les tests doivent créer des utilisateurs fictifs A/B et des données synthétiques. Ils doivent vérifier :
- A ne lit, ne modifie ni ne supprime pas les lignes privées de B ;
- la suppression des données privées de A n'affecte aucune ligne de B ;
- une ligne collaborative A/B n'est pas supprimée sans règle de propriété explicite ;
- les FK NEX RESTRICT bloquent la suppression de l'identité tant que le traitement financier n'est pas résolu ;
- les triggers d'immutabilité continuent de refuser UPDATE/DELETE ;
- toute erreur entraîne rollback ou un état de demande reprenable et explicite.

### Phase 3 — tests réseau sur SOWIA - TEST uniquement
Ne pas activer de nouveaux tests réseau avant d'avoir une implémentation testée localement. Toute extension doit conserver :
- URL codée/validée strictement pour `mrbmoavotzcuzvnhfjla.supabase.co` ;
- confirmation dédiée ;
- deux comptes fictifs dédiés ;
- clé publishable/anon uniquement ;
- aucune redirection HTTP ;
- aucune variable de production ;
- aucun secret exposé sur pull_request ;
- nettoyage des seules données synthétiques appartenant au test.

Les tests réseau de suppression réelle ne doivent pas être créés tant que l'implémentation n'a pas un mode simulation, une liste blanche de tables et une stratégie explicite pour les données partagées/financières.

## 5. Point de vigilance CI

Le workflow de tests général déclenche les pushes sur `main`, `feat/**`, `fix/**` et `security/**`, ainsi que les pull requests vers `main`. La branche actuelle `feature/privacy-account-rights` ne correspond pas au motif `feat/**`. Il ne faut pas élargir le déclencheur uniquement pour ce travail sans décision séparée ; les tests peuvent être exécutés localement dans un environnement contrôlé ou via une branche de test explicitement prévue.

Le job Supabase réel ne s'exécute pas sur la branche documentaire actuelle. Un résultat absent ou ignoré ne doit jamais être présenté comme une validation de sécurité.

## 6. Décision de la revue

**État : couverture partielle, aucun test de fermeture complète du compte.**

La prochaine modification technique sûre est d'ajouter des tests unitaires purs pour le classificateur et le générateur de plan en mode simulation, après conception d'une interface qui ne possède aucun accès destructif. Aucun code de suppression globale, migration SQL, changement de workflow, modification de secrets ou appel réseau Supabase ne doit être ajouté à cette étape.

## 7. Actions interdites pendant cette phase

- Pas de test contre le projet de production `qegcopordeqjiechmbhg`.
- Pas de `service_role` dans les tests, le client, le workflow ou le dépôt.
- Pas de DELETE/UPDATE sur les données réelles.
- Pas de modification des politiques RLS, triggers, contraintes FK ou bucket Storage.
- Pas de modification des fonctions Auth ou de l'import PDF.
- Pas de changement de secrets GitHub, de paramètres Render ou de configuration Supabase.
- Pas de merge, PR ou déploiement sans autorisation explicite.


## 8. Première brique non destructive ajoutée

Deux fichiers isolés ont été ajoutés sur cette branche :
- `privacy_deletion_plan.py` : générateur pur d'un plan de revue en mode `dry_run_only`. Il ne possède aucun client réseau, aucune fonction SQL, aucun accès Storage/Auth/PayPal et aucune opération destructive.
- `tests/test_privacy_deletion_plan.py` : six tests couvrant la séparation des catégories, le refus d'un propriétaire différent, le refus d'une catégorie inconnue, les doublons, les identifiants de table invalides et un inventaire vide.

La fonction exige que chaque ligne d'inventaire soit explicitement rattachée au propriétaire demandé. Elle refuse les catégories inconnues au lieu de deviner. Les lignes privées sont seulement « candidates à une revue manuelle » ; les données partagées sont mises en revue dédiée ; les lignes financières sont conservées / soumises à revue légale ; les données système sont soumises à revue de conservation.

**Vérification locale du comportement :** six contrôles ciblés exécutés sur la logique du module ont réussi. Cette vérification ciblée ne remplace pas l'exécution de la suite pytest du dépôt dans son environnement CI verrouillé. Aucun test réseau Supabase n'a été lancé.

Cette brique n'est pas branchée à l'application et ne déclenche aucun effacement. Elle ne constitue pas encore une fonctionnalité de fermeture de compte.


## 9. Pré-vol SQL en lecture seule pour les contraintes de fermeture

Ajout de `tests/integration/account_deletion_preflight_readonly.sql`. Ce script ne contient que des lectures des catalogues PostgreSQL : présence/RLS des tables ciblées, définition des clés étrangères et de leurs actions ON DELETE, définitions des triggers et fonctions associées, politiques RLS et privilèges des rôles clients. Il ne crée aucun objet temporaire et n'exécute aucun DML/DDL.

**Limite importante :** la documentation du dépôt décrit des tests d'intégration Supabase réels, mais aucun harnais PostgreSQL local réutilisable n'a été trouvé aux chemins examinés. Le projet de test n'a pas été interrogé. Ce script est donc un outil de collecte préalable, pas un test exécuté ni une preuve de conformité. Il doit être exécuté manuellement uniquement dans le projet dédié SOW IA - TEST, puis ses résultats doivent être examinés avant d'écrire des tests transactionnels.

**Rectification du statut de l'étape précédente :** six tests unitaires ont été écrits, mais leur exécution réelle n'a pas été effectuée dans cette session. Leur présence et leur contenu ont été vérifiés sur GitHub ; ils ne doivent pas être décrits comme « réussis » tant qu'une exécution pytest réelle ne l'a pas confirmé.


## 10. Pré-vol réel exécuté sur SOW IA - TEST (lecture seule)

Le projet Supabase a été identifié par son nom `SOWIA - TEST`, région `eu-west-1`, état `ACTIVE_HEALTHY`. Les requêtes suivantes ont été exécutées via l'outil SQL du projet de test et n'ont utilisé que des SELECT sur les catalogues PostgreSQL et l'historique des migrations. Aucune ligne applicative n'a été lue, créée, modifiée ou supprimée.

### Résultats constatés

- Les tables observées `sowia_messages`, `sowia_memory_items`, `sowia_projects` et les tables Night Exchange recensées ont RLS activé. `FORCE ROW LEVEL SECURITY` est à false pour les tables retournées ; il ne faut donc pas confondre RLS activé et RLS forcé.
- Les politiques des conversations, mémoires et projets combinent des règles propriétaire basées sur `auth.uid()` avec la barrière Professional pour l'espace professionnel. Les tables Night Exchange ont des règles de lecture conditionnées par propriétaire/participant et, selon la table, par le droit Professional.
- Les privilèges listés pour les rôles `anon` et `authenticated` ne montrent aucun droit `anon` sur les tables Night Exchange examinées. `authenticated` n'a que SELECT sur les registres/positions/actions de marché examinés, avec INSERT/SELECT sur les événements de deal selon leurs politiques dédiées.
- Les tables `sowia_nex_ledger`, `sowia_nex_revenue_ledger` et `sowia_nex_trades` ont des triggers bloquant UPDATE/DELETE ; les deux registres et les trades bloquent aussi TRUNCATE. `sowia_nex_deal_events` est append-only (UPDATE/DELETE refusés).
- Plusieurs références Night Exchange vers `auth.users` sont `ON DELETE RESTRICT` : notamment les utilisateurs liés aux trades, aux deals, aux missions, aux événements de vérification, au ledger et aux classes de parts. Le ledger renvoie aussi vers les trades avec RESTRICT.
- Des références d'audit GLOBAL vers `auth.users` utilisent le comportement par défaut NO ACTION (ex. acteur d'audit, utilisateur ayant invité un membre, créateur de jalon) ; elles peuvent empêcher la suppression de l'utilisateur tant qu'elles existent.
- Point de vigilance supplémentaire : `sowia_nex_deal_events.actor_user_id` est déclaré `ON DELETE SET NULL`, mais la table possède un trigger qui rejette UPDATE et DELETE. L'action référentielle SET NULL peut donc elle-même être bloquée par le trigger. Cela doit être reproduit dans un environnement jetable avant toute conception de fermeture de compte ; ne pas neutraliser le trigger.

### Écart de schéma à résoudre avant les tests financiers

La table `public.sowia_financial_transactions` n'apparaît pas dans l'inventaire réel des tables du projet TEST ni dans les résultats de triggers/politiques/privilèges. L'historique de migrations du projet TEST commence à `20261116123012` et ne contient pas la migration du dépôt `20261110000100_sowia_financial_ledger.sql`. Le ledger financier PayPal décrit dans le dépôt n'est donc pas démontré comme déployé dans ce projet TEST. Il est interdit de conclure que ses triggers ou sa FK sont actifs dans TEST, et aucune migration n'a été appliquée pour combler cet écart.

### Décision technique

Ne pas implémenter encore de suppression complète de compte ni de tests destructifs sur les données Night Exchange. La fermeture Auth doit être bloquée proprement lorsqu'un utilisateur est référencé par un historique financier, un registre immuable, un événement append-only ou un audit partagé, jusqu'à ce qu'une règle de conservation/anonymisation validée juridiquement et techniquement existe. Les tests de suppression devront utiliser un schéma jetable isolé avec données synthétiques, vérifier explicitement les échecs FK/trigger, les SET NULL bloqués et la reprise idempotente ; ils ne devront jamais contourner ces protections.

**Portée :** pré-vol réel en lecture seule sur le projet TEST uniquement. Aucun test multi-comptes, aucun test de suppression, aucun DDL/DML, aucun changement de migration, aucun accès au projet de production et aucun déploiement n'ont été effectués.


## 11. Conception des tests PostgreSQL isolés

Ajout de `docs/PRIVACY_POSTGRES_ISOLATED_TEST_DESIGN.md`. Le document définit un environnement local jetable sans réseau Supabase, des utilisateurs synthétiques A/B, dix scénarios PG-01 à PG-10, les assertions transactionnelles et les critères de rapprochement entre migrations sources et schéma observé. Il intègre les risques constatés lors du pré-vol réel, notamment les FK RESTRICT, les registres immuables, le cas `SET NULL` potentiellement bloqué par un trigger UPDATE et l'absence de `sowia_financial_transactions` dans le projet TEST.

Ce livrable est une conception, pas une exécution de tests. Aucun conteneur PostgreSQL n'a été lancé et aucune donnée Supabase n'a été modifiée.


## 12. Harnais FK des objets partagés — exécuté

Le probe `tests/integration/shared_data_fk_behavior_probe.sql` est désormais exécuté dans le workflow PostgreSQL jetable. Le run `47573234760` est terminé avec succès ; toutes les étapes du job sont vertes, y compris les 12 tests unitaires de fermeture, l'isolation RLS synthétique, les probes de concurrence, ACL, FK immuable et durcissement SECURITY DEFINER.

Le probe partagé confirme quatre comportements SQL synthétiques : NOT NULL refuse la nullification d'un participant ; SET NULL sur un reviewer nullable conserve la ligne ; NO ACTION bloque la suppression d'un invitant référencé ; CASCADE supprime l'objet bilatéral complet. Ce dernier comportement impose un blocage de fermeture Auth tant qu'une règle sûre n'est pas définie.

Run : https://github.com/1826Sow/Sowia/actions/runs/47573234760

**Limite :** tests PostgreSQL synthétiques uniquement. Aucun test de suppression via Supabase/PostgREST, aucune donnée métier hébergée modifiée et aucun déploiement.
