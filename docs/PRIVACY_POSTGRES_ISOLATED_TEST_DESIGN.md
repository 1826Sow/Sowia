# SOW IA — Conception des tests PostgreSQL isolés pour la fermeture de compte

Date : 2026-12-05
Branche : `feature/privacy-account-rights`
Statut : conception uniquement — aucun test destructif exécuté.

## 1. Objectif

Définir des tests reproductibles des contraintes qui peuvent empêcher ou encadrer la fermeture d'un compte SOW IA. Cette étape ne crée aucune fonctionnalité de suppression et ne change aucun schéma Supabase.

Les tests futurs doivent prouver les comportements de PostgreSQL, et non supposer qu'une action `ON DELETE` ou un trigger fonctionne comme attendu.

## 2. Environnement autorisé

- PostgreSQL local jetable ou conteneur éphémère, sans connexion réseau vers Supabase.
- Schéma isolé créé pour le test et détruit à la fin du processus.
- Comptes synthétiques A et B, UUID générés localement.
- Fixtures synthétiques uniquement : aucun email réel, paiement réel, document utilisateur, token, secret ou donnée de production.
- Aucun `service_role`, aucune clé Supabase, aucun accès Render.
- Les migrations nécessaires doivent être copiées/rejouées dans un environnement local uniquement après vérification de leur provenance et de leur dépendance. Ne jamais les appliquer au projet TEST pour fabriquer artificiellement un résultat.

Si l'environnement jetable ne reproduit pas fidèlement les contraintes et triggers observés, le résultat doit être étiqueté « modèle de test partiel », jamais « validation de production ».

## 3. Modèle minimal à reproduire

Le schéma de test doit couvrir les relations constatées sur SOWIA - TEST :

1. Utilisateurs synthétiques A et B.
2. Une donnée privée appartenant à A et une donnée privée appartenant à B.
3. Un objet partagé impliquant A et B.
4. Un enregistrement Night Exchange référencé par un utilisateur.
5. Une relation financière/trade protégée par une FK restrictive.
6. Un événement append-only.
7. Un événement d'audit qui référence un acteur.
8. Les triggers d'immutabilité et leurs actions référentielles exactes, y compris le cas `ON DELETE SET NULL` susceptible d'être bloqué par un trigger UPDATE.

Le schéma minimal doit reprendre les noms de colonnes, contraintes et triggers depuis les migrations réellement présentes dans le dépôt et comparer ces définitions au pré-vol du projet TEST. Les différences doivent être consignées avant d'interpréter un résultat.

## 4. Cas de test obligatoires

| ID | Scénario | Résultat attendu |
|---|---|---|
| PG-01 | Supprimer une donnée privée A | Seule la donnée A disparaît ; B reste intact |
| PG-02 | Tenter de supprimer une donnée de B en contexte A | Refus ou zéro ligne affectée selon la politique simulée |
| PG-03 | Supprimer A alors qu'un objet partagé A/B existe | Aucun effacement silencieux de l'objet partagé ; blocage ou décision explicite |
| PG-04 | Supprimer A alors qu'une FK financière est RESTRICT | Échec de contrainte, transaction annulée |
| PG-05 | Modifier/supprimer une ligne de registre immuable | Trigger refuse l'opération |
| PG-06 | Supprimer A avec un événement append-only référencé par A | Vérifier précisément si SET NULL déclenche un UPDATE rejeté ; transaction annulée si c'est le cas |
| PG-07 | Erreur après plusieurs opérations de prévisualisation | Aucun changement persistant après ROLLBACK |
| PG-08 | Rejouer deux fois le même scénario de simulation | Résultat de simulation stable, aucun effet de bord |
| PG-09 | Audit partagé avec acteur A | La règle de conservation/anonymisation doit être explicite ; pas de suppression automatique |
| PG-10 | Reprise après interruption simulée | État de demande explicite et idempotent, sans double traitement |

## 5. Règles d'implémentation des tests

- Chaque test utilise une transaction et termine par `ROLLBACK`, ou un schéma jetable reconstruit.
- Les tests doivent vérifier les lignes A et B avant et après chaque tentative.
- Les tests doivent vérifier SQLSTATE et contrainte/trigger attendu, pas seulement qu'une exception quelconque survient.
- Une tentative de suppression bloquée doit laisser toutes les lignes initiales intactes.
- Aucun trigger ne doit être désactivé, aucune contrainte ne doit être différée ou supprimée pour faire passer un test.
- Pas de `TRUNCATE` sur les tables réelles ou de test qui reproduisent les protections immuables.
- Aucun test n'appelle `auth.admin.deleteUser`, une RPC destructive, Storage remove, PayPal ou une API distante.
- Les tests de politique RLS réelle restent distincts des tests SQL de contraintes : une connexion PostgreSQL superuser locale ne prouve pas RLS. Les tests RLS devront utiliser des rôles et JWT simulés dans un environnement local Supabase, si celui-ci est disponible.

## 6. Écart de schéma PayPal à ne pas masquer

Le pré-vol du projet SOWIA - TEST n'a pas retourné `public.sowia_financial_transactions` ni ses triggers/politiques/privilèges. L'historique de migrations du projet TEST fourni ne comprend pas la migration `20261110000100_sowia_financial_ledger.sql` mentionnée dans le dépôt.

En conséquence :
- aucun test ne doit prétendre valider le ledger PayPal de production à partir de ce projet TEST ;
- ne pas appliquer la migration manquante au projet TEST pour faire disparaître l'écart ;
- la migration source et le schéma effectivement déployé doivent être rapprochés dans un environnement local jetable avant d'écrire le test financier correspondant ;
- les preuves de conservation légale et les durées de rétention restent à déterminer séparément.

## 7. Critères d'acceptation avant tout code de fermeture

- Schéma jetable sans secrets et sans réseau Supabase.
- Migrations sources et versions identifiées.
- Concordance documentée entre schéma simulé et contraintes du projet TEST.
- Cas PG-01 à PG-10 écrits et exécutés dans cet environnement.
- Preuve qu'un blocage FK/trigger n'efface aucune ligne et n'entraîne pas d'état partiel.
- Tests existants d'export et d'isolation non régressés.
- Revue séparée des règles juridiques de conservation, anonymisation et information utilisateur.

## 8. Hors périmètre explicite

Aucun effacement de compte, aucune modification RLS, aucune migration, aucun trigger ou FK modifié, aucun workflow CI élargi, aucune PR/merge, aucun déploiement, aucune modification de l'application ou du correctif PDF.
