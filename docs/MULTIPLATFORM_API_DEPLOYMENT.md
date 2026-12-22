# Déploiement API SOW IA — préproduction isolée

Ce Blueprint décrit un service API distinct de l'interface Streamlit existante.

## Garde-fous
- Service Render **Free**, région Frankfurt.
- Branche de fonctionnalité uniquement.
- Auto-deploy désactivé.
- Ne modifie pas le service Streamlit ni le site statique.
- Aucun secret n'est stocké dans Git : SUPABASE_URL et SUPABASE_ANON_KEY sont des variables manuelles.
- Aucun service-role key ni clé Groq/OpenAI n'est transmis à l'API.
- L'API valide chaque JWT Supabase et s'appuie sur les politiques RLS existantes.

## Préparation et activation
Le fichier render-api.yaml doit être planifié dans Render et relu avant toute approbation. La création du Blueprint seule ne déploie rien. Après approbation explicite, renseigner les deux variables secrètes dans Render, puis déclencher manuellement le premier déploiement.

## Intégration de l'interface web
Le client `api/client.py` transmet uniquement le jeton d'accès de la session Supabase active dans l'en-tête Bearer. Il n'embarque aucune clé service_role. Dans la préproduction Streamlit, l'URL de l'API est sélectionnée automatiquement uniquement lorsque `SOWIA_PUBLIC_URL` correspond exactement à l'URL de préproduction ; en production, une URL explicite `SOWIA_MULTIPLATFORM_API_URL` est nécessaire.

Les listes de conversations, l'historique de session, les mémoires, les projets, la liste des PDF et le téléchargement des PDF utilisent l'API partagée lorsque celle-ci est configurée. L'ajout et la suppression de mémoire passent également par l'API. En cas d'indisponibilité de l'API, l'interface revient au chemin Supabase existant ; l'utilisateur n'est pas bloqué. Les opérations d'import et de suppression de PDF restent sur le chemin Supabase existant.

## Contrôle
- Processus : uvicorn api.main:app
- Health check : GET /health
- Le client partagé est `api/client.py` ; ses tests sont dans `tests/test_multiplatform_api_client.py`.
- Les clients desktop natifs ne sont pas encore livrés ; la PWA est le point d'accès installable multi-OS.
