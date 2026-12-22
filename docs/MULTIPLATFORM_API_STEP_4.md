# SOW IA multiplatform API — étape 4 : documents PDF

## Routes ajoutées

- `GET /v1/documents?workspace=personal|professional` : liste des PDF du compte et de l'espace demandé.
- `POST /v1/documents?workspace=personal|professional` : import multipart avec le champ `file`.
- `GET /v1/documents/download?workspace=personal|professional&path=...` : téléchargement du PDF.

## Sécurité et limites

- Toutes les routes exigent un jeton Supabase Bearer validé côté serveur.
- Le client Supabase utilise uniquement la clé publique/anon.
- Le JWT utilisateur est transmis aux requêtes PostgREST et Storage. Avec la version verrouillée `supabase-py 2.34.1`, l'en-tête partagé des services est fixé avant l'initialisation du client Storage.
- Les fonctions existantes de `document_storage.py` sont réutilisées : chemin sous l'identifiant du compte, espace contrôlé, validation du PDF, limite de 10 Mo et 500 pages, refus des PDF chiffrés.
- Les imports multipart exigent une taille de requête déclarée et sont plafonnés à 10 Mo de contenu PDF (avec marge multipart).
- Les noms affichés masquent le préfixe aléatoire du stockage.
- Les téléchargements refusent les chemins d'un autre utilisateur ou d'un autre espace.
- Aucun endpoint de suppression n'est exposé.
- Le téléchargement renvoie le type MIME PDF et l'en-tête anti-sniffing.

## Tests

- `tests/test_multiplatform_documents_api.py` couvre l'authentification,
  la liste, l'import, la validation PDF, le téléchargement, les en-têtes et le refus
  des chemins étrangers.
- `tests/test_multiplatform_api.py` vérifie également la transmission du JWT
  utilisateur aux services PostgREST et Storage.

## Limites

Cette étape fournit les points d'accès backend. Elle ne branche pas encore les
interfaces web/tablette/ordinateur, ne déploie pas l'API et ne modifie pas
l'application Android ni la production. La validation CI doit réussir avant
toute mise en service. Les routes mémoire et projets seront traitées séparément.
