# SOW IA multiplatform API — étape 5 : mémoire et projets

## Routes ajoutées

- `GET /v1/memories?workspace=personal|professional` : lit les notes mémoire du compte et de l'espace.
- `POST /v1/memories?workspace=personal|professional` : ajoute une note JSON `{"content":"...","project_id":null}`.
- `DELETE /v1/memories/{memory_id}?workspace=...` : supprime une note appartenant au compte et à l'espace.
- `GET /v1/projects?limit=...` : liste les projets collaboratifs GLOBAL accessibles à l'utilisateur.

## Garanties

- Jeton Supabase Bearer obligatoire sur chaque route.
- Clé publique/anon uniquement ; JWT utilisateur transmis à PostgREST et Storage.
- Les opérations mémoire réutilisent exclusivement `list_memories`, `add_memory` et `delete_memory` de `cloud_storage.py`, qui imposent l'identifiant utilisateur et l'espace.
- La validation existante limite une note à 1 000 caractères et vérifie que le projet lié appartient au même utilisateur et au même espace.
- La liste de projets réutilise `list_global_projects` et ses règles RLS ; la réponse est limitée à une liste blanche de champs.
- Les limites de résultats sont bornées côté serveur.
- Aucun identifiant utilisateur fourni par le client n'est utilisé comme autorité.

## Tests

`tests/test_multiplatform_sync_api.py` couvre l'authentification, le cloisonnement des espaces,
les réponses filtrées, la validation des notes, la suppression et les limites de projets.

## Périmètre exact

Les points d'accès backend sont prêts à être vérifiés. Ils ne constituent pas encore
une interface de synchronisation visible dans l'application, ni une synchronisation
automatique en arrière-plan. Les projets exposés ici sont les projets collaboratifs
GLOBAL existants ; les projets personnels de l'ancienne interface ne disposent pas
d'une API générique identifiée dans le stockage actuel. Aucune table ni migration
n'a été inventée.

Aucun déploiement n'est effectué et l'application Android reste inchangée.
