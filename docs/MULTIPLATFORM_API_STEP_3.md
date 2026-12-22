# SOW IA multiplatform API — étape 3

## Lecture des messages

La route `GET /v1/conversations/{session_id}/messages` expose l'historique
d'une conversation au client multiplateforme après authentification Supabase.

Paramètres :
- `workspace=personal|professional` (par défaut : `personal`)
- `limit=1..100` (par défaut : 30)
- En-tête obligatoire : `Authorization: Bearer <access token>`

La route réutilise `cloud_storage.get_history`, qui filtre les lignes par
identifiant de l'utilisateur authentifié, espace de travail et identifiant
de conversation. Le JWT utilisateur est transmis à PostgREST ; les politiques
RLS de Supabase restent donc actives.

La réponse ne contient que le rôle et le texte de chaque message. Les lignes
inattendues et champs internes sont écartés. Les erreurs d'accès à une
conversation absente ou appartenant à un autre compte ne révèlent pas son existence.

## Tests automatisés

Les tests couvrent l'authentification obligatoire, les paramètres, la limite
de résultats, la sélection propriétaire/espace/conversation, la réponse filtrée
et la dissimulation des erreurs privées.

## Périmètre

Route en lecture seule. Aucun envoi de message, appel de modèle, modification,
suppression, migration SQL ou déploiement n'est effectué. Android et production
restent inchangés. L'exécution réelle contre Supabase et le branchement des
interfaces restent à valider avant toute mise en service.
