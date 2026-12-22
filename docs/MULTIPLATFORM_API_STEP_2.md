# SOW IA multiplatform API — étape 2

## Objectif

Ajouter une première lecture synchronisée de l'historique pour les futurs clients
web, tablette et ordinateur, sans changer l'application Android ni Streamlit.

## Route livrée

- `GET /v1/conversations?workspace=personal&limit=50`
- `workspace` accepte uniquement `personal` ou `professional`.
- `limit` est borné entre 1 et 100 (50 par défaut).
- Authentification obligatoire : `Authorization: Bearer <Supabase access token>`.
- La réponse contient seulement `session_id`, `title`, `created_at` et `updated_at`.

## Isolation et sécurité

1. Le jeton est validé par Supabase Auth.
2. Le même jeton utilisateur est transmis à PostgREST avec la clé publique/anon,
   afin que les politiques RLS restent actives.
3. La fonction existante `cloud_storage.list_conversations` filtre explicitement
   par identifiant utilisateur et espace de travail.
4. Aucun identifiant de propriétaire fourni par le navigateur n'est accepté.
5. Les erreurs de base de données ne sont pas divulguées au client.
6. La route est en lecture seule : aucune création, modification ou suppression.

## Tests

`python -m pytest -q tests/test_multiplatform_api.py`

Les tests couvrent l'authentification, la transmission du JWT à PostgREST,
les filtres d'espace de travail, la limitation du nombre de résultats et
l'absence de fuite de champs internes.

## Limites

Cette étape ne déploie pas l'API et ne connecte pas encore l'interface web,
iPadOS ou desktop. Elle ne modifie ni Android, ni les secrets de production,
ni les données existantes. Les routes de messages, mémoire et PDF feront l'objet
d'étapes séparées avec les contrôles d'accès correspondants.
