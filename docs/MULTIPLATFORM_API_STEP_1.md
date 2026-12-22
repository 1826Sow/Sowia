# SOW IA multiplatform API — étape 1

## Objectif

Créer une frontière serveur indépendante de Streamlit pour les futurs clients web,
iPadOS, Android et desktop. Cette première tranche ne migre pas encore les écrans,
les conversations ni les documents.

## Endpoints livrés

- `GET /health` : santé technique publique, sans données personnelles.
- `GET /v1/me` : exige `Authorization: Bearer <Supabase access token>`.
  Le jeton est validé auprès de Supabase Auth via la clé publishable/anon du projet.
  La réponse expose uniquement l'identifiant et l'e-mail du compte validé.

## Sécurité

- Aucun secret Groq/OpenAI n'est envoyé au client.
- Aucun rôle ou identifiant utilisateur n'est accepté depuis le corps de la requête.
- Aucun décodage JWT local non vérifié : validation Auth distante obligatoire.
- Les erreurs du fournisseur ne sont pas renvoyées au navigateur.
- CORS est fermé par défaut ; renseigner `SOWIA_ALLOWED_ORIGINS` avec une liste
  séparée par des virgules lors du déploiement dédié.
- La clé Supabase service_role n'est ni lue ni acceptée.

## Configuration et exécution locale

Variables serveur : `SUPABASE_URL`, `SUPABASE_ANON_KEY`.
Origines navigateur : `SOWIA_ALLOWED_ORIGINS` (facultatif, fermé par défaut).

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

Tests ciblés : `python -m pytest -q tests/test_multiplatform_api.py`.

## Limites explicites

Cette étape ne fournit pas encore de routes de chat, historique, mémoire, projets
ou PDF. Ces routes doivent réutiliser les contrôles RLS et les validations existantes
dans `cloud_storage.py` et `document_storage.py`, après tests d'intégration.
Le serveur Streamlit, l'application Android et les services de production ne sont
pas modifiés par cette étape.
