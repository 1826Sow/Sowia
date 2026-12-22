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

## Contrôle
- Processus : uvicorn api.main:app
- Health check : GET /health
- Interface Streamlit actuelle : inchangée, toujours servie par le Dockerfile racine.
